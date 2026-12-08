"""Independent reconstruction of stage isolation, coverage, thresholds and rank AUROC."""
import json
import argparse
import math
from collections import Counter
from pathlib import Path
from common import ROOT, config, digest, now, read_json, read_jsonl, stable_hash, write_json
from review_tools import validate_review,revision_feedback,length_report
from portability import frozen_path, verify_portable_code

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gpt2-path',default=str(ROOT/'dependencies/models/gpt2'))
    args=parser.parse_args()
    verify_portable_code()
    c=config();tasks=read_jsonl(ROOT/'data/tasks.jsonl');tm={t['task_id']:t for t in tasks}
    retrieval={r['task_id']:r for r in read_jsonl(ROOT/'data/retrieval.jsonl')}
    manifest=read_json(ROOT/'results/test_manifest.json');run=ROOT/'runs'/manifest['run_signature']
    frozen=read_json(run/'manifest.json');checks=0
    def check(ok,label):
        nonlocal checks
        checks+=1
        if not ok:raise AssertionError(label)
    for path,value in frozen['inputs']['files'].items():check(digest(frozen_path(path).read_bytes())==value,'Frozen generation input changed: '+path)
    check(read_json(ROOT/'development/gate.json')['run_signature']==manifest['run_signature'],'Development/formal signature differs')
    for split in ['dev','test']:
        gen=read_jsonl(ROOT/f'results/{split}_generations.jsonl')
        seeds=[c['dev_seed']] if split=='dev' else c['generation_seeds']
        expected={f'{t["task_id"]}:{cond}:{s}' for t in tasks if t['split']==split for cond in c['conditions'] for s in seeds}
        check(len(gen)==len(expected) and {g['sample_id'] for g in gen}==expected,'Generation coverage/uniqueness')
        for g in gen:
            check(g['text_sha256']==digest(g['final_text']),'Final text hash')
            stages=[read_json(run/'stages'/f'{key}.json') for key in g['stage_keys']]
            check([s['stage'] for s in stages]==(['writer'] if g['condition'] in ['D','R'] else ['writer','reviewer','revision']),'Stage order/one revision')
            check(stages[-1]['final_text']==g['final_text'],'Actual final response link')
            for i,s in enumerate(stages):
                msg=s['request']['messages'];user=msg[1]['content'];body=json.dumps(msg,ensure_ascii=False)
                check(tm[g['task_id']]['human_text'] not in body,'Human reference leaked')
                check(tm[g['task_id']]['question'] in user,'Question missing')
                check(s['request']['model']==c['model']['id'] and s['returned_model']==c['model']['id'],'Model identity')
                check(s['seed']==g['seed'] and s['request']['seed']==g['seed'],'Seed')
                check(s['input_truncated'] is False,'Hidden truncation')
                check(s['request']['enable_thinking'] is False,'Unexpected thinking mode')
                check(bool(g['retrieved_doc_ids'])==(g['condition'] in ['R','RM']),'Evidence condition')
                if g['condition'] in ['R','RM']:
                    for p in retrieval[g['task_id']]['passages']:check(p['text'] in user,'Evidence missing from actual request')
                else:
                    check('<reference_passages>\n(none)\n</reference_passages>' in user,'No-RAG evidence isolation')
                if i:check(stages[0]['final_text'] in user,'Draft not communicated')
                if i==2:
                    validated=validate_review(stages[1]['final_text'],stages[0]['final_text'],stages[1]['finish_reason'])
                    check(revision_feedback(validated) in user,'Validated feedback/tool report not communicated')
                    check(g['review_validation']==validated,'Validation record mismatch')
                    check(validated['forwarded_word_count']<=80,'Forwarded feedback budget')
                    check(validated['length_report']==length_report(stages[0]['final_text']),'Incorrect program count')
            if g['condition'] in ['M','RM']:
                original=next(r for r in gen if r['task_id']==g['task_id'] and r['seed']==g['seed'] and r['condition']==g['shared_initial_with'])
                check(original['stage_keys'][0]==g['stage_keys'][0],'Draft sharing')
    scores=read_jsonl(ROOT/'results/scores.jsonl');sm={r['sample_id']:r for r in scores}
    check(len(scores)==1100 and len(sm)==1100,'1100 scored texts')
    # Decode and verify actual detector prefixes independently of analysis.py.
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(args.gpt2_path,local_files_only=True)
    grouped={}
    for r in scores:grouped.setdefault(r['task_id'],[]).append(len(tok.encode(r['final_text'],add_special_tokens=False)))
    for r in scores:
        ids=tok.encode(r['final_text'],add_special_tokens=False)
        for name,v in r['views'].items():
            n=min(len(ids),128) if name=='primary' else min(128,*grouped[r['task_id']])
            check(v['tokens']==n,'Detector input length')
            if v['detection_status']=='success':check(v['observed_text']==tok.decode(ids[:n],clean_up_tokenization_spaces=False),'Detector observed text')
    metrics=read_json(ROOT/'results/metrics.json')
    gate=read_json(ROOT/'development/detector_gate.json')
    calls=read_jsonl(ROOT/'results/api_calls.jsonl')
    check(gate['created_utc']<min(r['started_utc'] for r in calls if r['split']=='test'),'Detector rule not frozen before formal calls')
    def score_value(r,view,det):
        base=det.removeprefix('calibrated_')
        return r['views'][view]['scores'][base]*(gate['rules'][base]['sign'] if det.startswith('calibrated_') else 1)
    import numpy as np
    from scipy.stats import rankdata
    for comp in metrics['comparisons']:
        det,view=comp['detector'],comp['view'];cut=sorted(score_value(r,'primary',det) for r in scores if r['split']=='calibration')[95]
        check(comp['threshold']==cut,'Independent calibration rank96')
        tids=comp['test_task_ids'];human=np.array([score_value(sm[t+':human'],view,det) for t in tids]);n=len(tids)
        for seed in c['generation_seeds']:
            for cond in c['conditions']:
                ai=np.array([score_value(sm[f'{t}:{cond}:{seed}'],view,det) for t in tids])
                ranks=rankdata(np.r_[human,ai],method='average');auc=(ranks[n:].sum()-n*(n+1)/2)/(n*n)
                actual=comp['per_seed'][str(seed)][cond]
                check(abs(auc-actual['auroc'])<1e-12,'Rank AUROC differs')
                check(int((ai>cut).sum())==actual['tp'],'TP differs')
                check(int((human>cut).sum())==actual['fp'],'FP differs')
        v=comp['mean_over_seeds']
        for metric in ['auroc','tpr','mean_score']:
            expected={'R-D':v['R'][metric]-v['D'][metric],'M-D':v['M'][metric]-v['D'][metric],
                      'RM-R':v['RM'][metric]-v['R'][metric],'interaction':v['RM'][metric]-v['R'][metric]-v['M'][metric]+v['D'][metric],
                      'RM-M':v['RM'][metric]-v['M'][metric]}
            for contrast,value in expected.items():check(abs(value-comp['contrasts'][contrast][metric]['estimate'])<1e-12,'Contrast mismatch')
    final=read_jsonl(ROOT/'results/final_results.jsonl')
    check(len(final)==900 and len({r['sample_id'] for r in final})==900,'Final JSONL900 unique texts')
    for r in final:
        check(r['text_sha256']==digest(r['final_text']),'JSONL final hash')
        for d in r['detectors'].values():check(d['prediction']==int(d['score']>d['threshold']) if d['score'] is not None else d['prediction'] is None,'Final prediction')
    b1=set(t['task_id'] for t in read_jsonl(ROOT/'dependencies/data/previous_selection/tasks.jsonl'))
    b1|={t['task_id'] for t in read_jsonl(ROOT/'dependencies/data/previous_b20_tasks.jsonl')}
    check(not b1&{t['task_id'] for t in tasks if t['split']=='test'},'New test overlaps B1')
    score_manifest=read_json(ROOT/'results/scores.manifest.json')
    for p,sha in score_manifest['inputs']['files'].items():check(digest(frozen_path(p).read_bytes())==sha,'Scorer dependency changed '+p)
    check(score_manifest['scores_sha256']==digest((ROOT/'results/scores.jsonl').read_bytes()),'Score file hash')
    check(Counter({r['cache_key']:r['split'] for r in calls}.values())=={'dev':120,'test':1200},'Unique stage coverage')
    check(all(1<=r['attempt']<=3 for r in calls),'Retry bound')
    check(all('Authorization' not in json.dumps(r) for r in calls),'Authentication header logged')
    report={'status':'passed','checks':checks,'created_utc':now(),'final_test_texts':900,'scored_texts':1100,
        'stage_requests':len(calls),'method':'independent rank AUROC, calibration order statistic, stage/prompt/input/hash reconstruction',
        'hashes':{p:digest((ROOT/p).read_bytes()) for p in ['config.json','results/final_results.jsonl','results/metrics.json','results/scores.jsonl']}}
    write_json(ROOT/'build/verification/independent.json',report);print(json.dumps(report,indent=2))

if __name__=='__main__':main()
