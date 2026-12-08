"""Frozen local detection and question-level paired factorial evaluation."""
from __future__ import annotations
import argparse
import json
import math
import platform
import time
from collections import defaultdict, Counter
from pathlib import Path
from common import ROOT, config, curvature, digest, model_fingerprint, ngram_overlap, normalized, now, prediction, read_json, read_jsonl, stable_hash, threshold, write_json, write_jsonl,dependency_hashes

DETECTORS=['fast_gpt2','roberta','desklib','likelihood_gpt2']
CONDS=['D','R','M','RM']

def samples():
    tasks=read_jsonl(ROOT/'data/tasks.jsonl')
    return ([{'sample_id':r['task_id']+':human','task_id':r['task_id'],'split':r['split'],'condition':'human','seed':None,'label':0,
              'final_text':r['human_text'],'generation_status':'human_reference'} for r in tasks]
            +read_jsonl(ROOT/'results/dev_generations.jsonl')+read_jsonl(ROOT/'results/test_generations.jsonl'))

def score(args):
    from detectors import score as score_all
    return score_all('all',args.device)


def auc(h,a):
    import numpy as np
    return float(np.mean((a[:,None]>h[None,:])+.5*(a[:,None]==h[None,:])))

def basic(h,a,cut):
    import numpy as np
    from sklearn.metrics import f1_score
    hp=np.array([prediction(v,cut) for v in h]);ap=np.array([prediction(v,cut) for v in a])
    def wilson(k,n):
        z=1.959963984540054;p=k/n;den=1+z*z/n
        mid=(p+z*z/(2*n))/den;half=z*((p*(1-p)/n+z*z/(4*n*n))**.5)/den
        return [max(0.,mid-half),min(1.,mid+half)]
    return {'n':len(h),'auroc':auc(h,a),'tpr':float(ap.mean()),'fpr':float(hp.mean()),'tp':int(ap.sum()),'fp':int(hp.sum()),
            'tpr_ci95_wilson':wilson(int(ap.sum()),len(ap)),'fpr_ci95_wilson':wilson(int(hp.sum()),len(hp)),
            'macro_f1':float(f1_score([0]*len(h)+[1]*len(a),list(hp)+list(ap),average='macro',zero_division=0)),
            'mean_score':float(a.mean())}

def contrasts(v):
    # Condition axis is D,R,M,RM. Last axis preserves metric order.
    return {'R-D':v[1]-v[0],'M-D':v[2]-v[0],'RM-R':v[3]-v[1],
            'interaction':(v[3]-v[1])-(v[2]-v[0]),'RM-M':v[3]-v[2]}

def evaluate(args):
    import numpy as np
    manifest=read_json(ROOT/'results/scores.manifest.json')
    if digest((ROOT/'results/scores.jsonl').read_bytes())!=manifest['scores_sha256']:
        raise ValueError('Archived score file changed; refuse evaluation')
    for p,sha in manifest['inputs']['files'].items():
        if digest((ROOT/p).read_bytes())!=sha:raise ValueError('Frozen scorer dependency changed: '+p)
    c=config();rows=read_jsonl(ROOT/'results/scores.jsonl'); tasks=read_jsonl(ROOT/'data/tasks.jsonl')
    gate=read_json(ROOT/'development/detector_gate.json')
    active=DETECTORS+['calibrated_'+d for d in DETECTORS]
    for r in rows:
        for v in r['views'].values():
            if v['detection_status']=='success':
                for d in DETECTORS:v['scores']['calibrated_'+d]=gate['rules'][d]['sign']*v['scores'][d]
    gen=read_jsonl(ROOT/'results/test_generations.jsonl');seeds=c['generation_seeds'];comparisons=[];cutoffs={}
    for detector in active:
        calibration=[r['views']['primary']['scores'][detector] for r in rows if r['split']=='calibration' and r['views']['primary']['detection_status']=='success']
        if len(calibration)!=100:raise ValueError('Exactly 100 human calibration scores required')
        cutoffs[detector]=threshold(calibration,c['target_fpr'])
        base=detector.removeprefix('calibrated_')
        expected_cutoff=gate['rules'][base]['signed_cutoff' if detector.startswith('calibrated_') else 'original_cutoff']
        if abs(cutoffs[detector]-expected_cutoff)>1e-6:raise ValueError('Calibration changed since development freeze')
    for view in ['primary','matched']:
        by=defaultdict(dict)
        for r in rows:
            if r['split']=='test' and r['views'][view]['detection_status']=='success':
                by[r['task_id']][(r['condition'],r['seed'])]=r
        expected={('human',None)}|{(cond,s) for cond in CONDS for s in seeds}
        complete={tid:v for tid,v in by.items() if set(v)==expected};ids=sorted(complete)
        if not ids:raise ValueError('No common complete question blocks')
        for detector in active:
            cut=cutoffs[detector]
            h=np.array([complete[t][('human',None)]['views'][view]['scores'][detector] for t in ids])
            a=np.array([[[complete[t][(cond,s)]['views'][view]['scores'][detector] for cond in CONDS] for s in seeds] for t in ids])
            per={str(s):{cond:basic(h,a[:,si,ci],cut) for ci,cond in enumerate(CONDS)} for si,s in enumerate(seeds)}
            aggregate={cond:{k:float(np.mean([per[str(s)][cond][k] for s in seeds])) for k in ['auroc','tpr','fpr','macro_f1','mean_score']} for cond in CONDS}
            observed=np.array([[aggregate[cond][k] for k in ['auroc','tpr','mean_score']] for cond in CONDS])
            point=contrasts(observed);draws={k:[] for k in point};rng=np.random.default_rng(c['selection_seed'])
            for _ in range(c['bootstrap_replicates']):
                ix=rng.integers(0,len(ids),len(ids));sh,sa=h[ix],a[ix]
                v=np.array([[np.mean([auc(sh,sa[:,si,ci]) for si in range(len(seeds))]),
                            float((sa[:,:,ci]>cut).mean()) if cut is not None else 0.,float(sa[:,:,ci].mean())] for ci in range(4)])
                for name,delta in contrasts(v).items():draws[name].append(delta)
            contrasts_out={name:{metric:{'estimate':float(point[name][mi]),'ci95':np.quantile(np.array(draws[name])[:,mi],[.025,.975]).tolist()} for mi,metric in enumerate(['auroc','tpr','mean_score'])} for name in point}
            for value in contrasts_out.values():
                interval=value['tpr']['ci95']
                value['tpr']['degenerate_bootstrap']=interval[0]==interval[1]
                if interval[0]==interval[1]:
                    value['tpr']['interpretation']='Empirical bootstrap is degenerate; not proof of a precisely zero population difference. See per-seed binomial intervals.'
            comparisons.append({'view':view,'detector':detector,'threshold':cut,'calibration_n':100,'complete_test_tasks':len(ids),
                'excluded_incomplete_tasks':c['test_tasks']-len(ids),'test_task_ids':ids,'per_seed':per,'mean_over_seeds':aggregate,
                'contrasts':contrasts_out,'bootstrap_replicates':c['bootstrap_replicates'],
                'bootstrap_unit':'question, retaining human and all 4 conditions x 2 seeds; fixed cutoff; aggregate means over seeds'})
    retrieval={r['task_id']:r for r in read_jsonl(ROOT/'data/retrieval.jsonl')};taskmap={t['task_id']:t for t in tasks}
    diagnostics={}
    for cond in CONDS:
        subset=[g for g in gen if g['condition']==cond];words=[g['word_count'] for g in subset]
        overlaps=[ngram_overlap(g['final_text'],'\n'.join(p['text'] for p in retrieval[g['task_id']]['passages'])) for g in subset]
        coverage=[sum(any(normalized(alias) in normalized(g['final_text']) for alias in qa['short_answers']) for qa in taskmap[g['task_id']]['qa_pairs'])/len(taskmap[g['task_id']]['qa_pairs']) for g in subset]
        diagnostics[cond]={'n':len(subset),'success':sum(g['generation_status']=='success' for g in subset),
            'within_40_120_words':sum(40<=w<=120 for w in words),'word_median':float(np.median(words)),
            'word_q10_q90':np.quantile(words,[.1,.9]).tolist(),'output_capped':sum(g['finish_reason']=='length' for g in subset),
            'mean_5gram_retrieval_overlap':float(np.mean(overlaps)),'short_answer_alias_coverage_mean':float(np.mean(coverage)),
            'workflow_latency_median_seconds':float(np.median([g['workflow_latency_seconds'] for g in subset]))}
    calls=read_jsonl(ROOT/'results/api_calls.jsonl');probe=read_jsonl(ROOT/'development/api_probe_usage.jsonl')
    costs={'actual_stage_requests':len(calls),'successful_stage_requests':sum(r['status']=='success' for r in calls),
        'by_split':{s:{'requests':sum(r['split']==s for r in calls),'cost_rmb_estimate':sum(r['estimated_cost_rmb'] for r in calls if r['split']==s)} for s in ['dev','test']},
        'probe_requests':len(probe),'probe_cost_rmb_estimate':sum(r['cost_estimate_rmb'] for r in probe),
        'total_cost_rmb_estimate_no_discounts':sum(r['estimated_cost_rmb'] for r in calls)+sum(r['cost_estimate_rmb'] for r in probe),
        'billing_uncertain_requests':sum(r['billing_uncertain'] for r in calls),'prompt_tokens':sum(r.get('usage',{}).get('prompt_tokens',0) for r in calls),
        'completion_tokens':sum(r.get('usage',{}).get('completion_tokens',0) for r in calls),
        'sum_request_latency_seconds':sum(r['latency_seconds'] for r in calls),'gpu_rental_rmb':0,
        'note':'Published 2/12 RMB per million prompt/completion tokens; account invoice may include free quota/cache discounts. Shared drafts counted once.'}
    status={f'{cond}:{s}':dict(Counter(r['views']['primary']['detection_status'] for r in rows if r['split']=='test' and r['condition']==cond and r['seed']==s)) for cond in CONDS for s in seeds}
    result={'experiment_id':'B2.1','created_utc':now(),'comparisons':comparisons,'diagnostics':diagnostics,'test_detection_status':status,'costs':costs,
        'detector_rules':gate['rules'],'original_vs_calibrated':'Separate operating rules on the same detectors; not independent detector families',
        'quality_annotation_status':__import__('material_data').quality_status(ROOT)['english'],
        'warnings':['Matched view uses shortest text among human and all eight AI answers; cutoff remains primary calibration cutoff.',
        'Two seeds per question are dependent; confidence intervals resample questions.', 'B2.0 and B2.1 use different test questions; their difference is not a causal estimate of the reviewer correction.',
        'No correction for multiple contrasts; intervals are exploratory marginal 95% intervals.']}
    write_json(ROOT/'results/metrics.json',result)
    primary=next(r for r in comparisons if r['view']=='primary');included=set(primary['test_task_ids'])
    final=[]
    for r in rows:
        if r['split']!='test':continue
        view=r['views']['primary']
        final.append({**{k:v for k,v in r.items() if k not in ('views','run_signature')},'question':taskmap[r['task_id']]['question'],
            'generator_model':c['model']['id'] if r['label'] else None,'detection_status':view['detection_status'],'detection_tokens':view['tokens'],
            'detector_observed_text':view.get('observed_text'),'included_in_complete_question_analysis':r['task_id'] in included,
            'detectors':{d:{'score':view.get('scores',{}).get(d),'threshold':cutoffs[d],
                'prediction':prediction(view['scores'][d],cutoffs[d]) if view.get('scores',{}).get(d) is not None else None} for d in active}})
    write_jsonl(ROOT/'results/final_results.jsonl',sorted(final,key=lambda r:r['sample_id']))
    print('Evaluated',len(final),'test texts;',len(included),'complete questions',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['score','evaluate'])
    p.add_argument('--gpt2-path',default=str(ROOT.parent/'route_a/models/gpt2'))
    p.add_argument('--roberta-path',default=str(Path.home()/'.cache/huggingface/hub/models--roberta-base-openai-detector/snapshots/6cba99c003b711c7fe94f8a3aa2be35a792cb6fa'))
    p.add_argument('--device',default='cuda');args=p.parse_args();globals()[args.stage](args)

if __name__=='__main__':main()
