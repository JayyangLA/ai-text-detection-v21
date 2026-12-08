"""Post-hoc R-M AUROC contrast; no generation/inference or frozen-file writes."""
from pathlib import Path
import json, hashlib, csv
from datetime import datetime, timezone
import numpy as np

BASE=Path(__file__).resolve().parents[3]
EXT=Path(__file__).resolve().parents[1]
RESULT=EXT/'results'; RESULT.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
paths=[BASE/'results/scores.jsonl',BASE/'results/metrics.json',BASE/'config.json',BASE/'development/detector_gate.json',BASE/'results/scores.manifest.json']
hashes={p.relative_to(BASE).as_posix():sha(p) for p in paths}
assert hashes['results/scores.jsonl']==read(paths[-1])['scores_sha256']
cfg=read(paths[2]);gate=read(paths[3]);arch=read(paths[1])
rows=[json.loads(s) for s in paths[0].read_text(encoding='utf8').splitlines() if s]
seeds=cfg['generation_seeds']; conds=['D','R','M','RM'];B=cfg['bootstrap_replicates']
def auc(h,a):return float(np.mean((a[:,None]>h[None,:])+.5*(a[:,None]==h[None,:])))
def rank_auc(h,a):
    h=np.sort(h);return float(np.mean((np.searchsorted(h,a,side='left')+np.searchsorted(h,a,side='right'))/(2*len(h))))
def contrasts(v):return {'R-D':v[1]-v[0],'M-D':v[2]-v[0],'RM-R':v[3]-v[1],'RM-M':v[3]-v[2],'interaction':v[3]-v[1]-v[2]+v[0],'R-M':v[1]-v[2]}
out=[];verified=0;drawfile={}
for view in ['primary','matched']:
    by={}
    for r in rows:
        if r['split']=='test':
            assert r['views'][view]['detection_status']=='success'
            block=by.setdefault(r['task_id'],{});key=(r['condition'],r['seed']);assert key not in block;block[key]=r
    expected={('human',None)}|{(c,s) for c in conds for s in seeds}
    assert len(by)==100 and all(set(b)==expected for b in by.values())
    ids=sorted(by)
    for det in ['desklib','fast_gpt2','roberta']:
        sign=gate['rules'][det]['sign']
        h=np.array([by[t]['human',None]['views'][view]['scores'][det]*sign for t in ids])
        a=np.array([[[by[t][c,s]['views'][view]['scores'][det]*sign for c in conds] for s in seeds] for t in ids])
        assert np.isfinite(h).all() and np.isfinite(a).all()
        def calc(h,a):return np.array([[auc(h,a[:,s,c]) for c in range(4)] for s in range(len(seeds))])
        per=calc(h,a);obs=per.mean(axis=0)
        for s in range(2):
            for c in range(4):assert abs(per[s,c]-rank_auc(h,a[:,s,c]))<1e-12
        archived=next(x for x in arch['comparisons'] if x['view']==view and x['detector']=='calibrated_'+det)
        assert ids==archived['test_task_ids']
        for c,name in enumerate(conds):assert abs(obs[c]-archived['mean_over_seeds'][name]['auroc'])<1e-12
        rng=np.random.default_rng(cfg['selection_seed']); draws={k:[] for k in contrasts(obs)}
        for _ in range(B):
            ix=rng.integers(0,len(ids),len(ids));v=calc(h[ix],a[ix]).mean(axis=0)
            delta=contrasts(v)
            assert abs(delta['R-M']-(delta['R-D']-delta['M-D']))<1e-12
            for k,value in delta.items():draws[k].append(value)
        for k in archived['contrasts']:
            assert np.allclose(np.quantile(draws[k],[.025,.975]),archived['contrasts'][k]['auroc']['ci95'],atol=1e-12,rtol=0)
            verified+=1
        delta=contrasts(obs)['R-M'];interval=np.quantile(draws['R-M'],[.025,.975]);conservative=np.quantile(draws['R-M'],[.05/6,1-.05/6])
        r={'view':view,'detector':det,'frozen_sign':sign,'n_questions':len(ids),'auroc':dict(zip(conds,map(float,obs))),
           'R_minus_M':float(delta),'ci95':interval.tolist(),'R_minus_M_pp':float(delta*100),'ci95_pp':(interval*100).tolist(),
           'ci98_333_bonferroni_3_detectors_pp':(conservative*100).tolist(),
           'per_seed_R_minus_M':{str(s):float(per[i,1]-per[i,2]) for i,s in enumerate(seeds)},
           'raw_direction_R_minus_M':float(delta*sign),'raw_direction_ci95':sorted((interval*sign).tolist())}
        out.append(r);drawfile[view+'_'+det]=np.array(draws['R-M'])
        print(json.dumps(r,ensure_ascii=False),flush=True)
assert all(sha(BASE/p)==v for p,v in hashes.items())
result={'created_utc':datetime.now(timezone.utc).isoformat(),'analysis':'post-hoc direct R-M comparison','bootstrap_replicates':B,'bootstrap_rng_seed':cfg['selection_seed'],
 'unit':'question block; shared human answer and all four conditions x both seeds resampled together',
 'estimator':'mean of per-seed AUROCs; R minus M; AI-positive frozen development directions',
 'interpretation':'Negative: R has lower separation than M; not an absolute-effect or evasion-rate comparison.',
 'multiplicity':'95% marginal exploratory intervals; 98.333% Bonferroni percentile sensitivity within each 3-detector view. Not adjusted for historical analyses or across both views.',
 'scope':'conditional on fixed generator, frozen direction rules, and these two seeds; no population-of-generators inference',
 'input_sha256':hashes,'verification':{'archived_contrast_intervals_reproduced':verified,'rank_auc_crosscheck':True,'all_100_blocks_complete':True,'input_hashes_unchanged':True},'comparisons':out}
(RESULT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
np.savez_compressed(RESULT/'bootstrap_draws.npz',**drawfile)
with (RESULT/'comparisons.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['view','detector','R_auroc','M_auroc','R-M_pp','ci95_low_pp','ci95_high_pp','bonf_low_pp','bonf_high_pp'])
    for r in out:w.writerow([r['view'],r['detector'],r['auroc']['R'],r['auroc']['M'],r['R_minus_M_pp'],*r['ci95_pp'],*r['ci98_333_bonferroni_3_detectors_pp']])
print('Verified archived contrast intervals:',verified)
