"""Verify archived ASQA answer alignment and arithmetic without QA weights."""
from pathlib import Path
import json,hashlib,math
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf8').splitlines() if s.strip()]
def main():
    ext=ROOT/'extensions/asqa_auto';a={r['sample_id']:r for r in rows(ROOT/'results/test_generations.jsonl')}
    per=rows(ext/'results/per_answer.jsonl');sub=rows(ext/'results/per_subquestion.jsonl');inputs=read(ext/'results/qa_inputs.json');pred=read(ext/'results/predictions.json');s=read(ext/'results/summary.json')
    assert len(a)==len(per)==800 and len(sub)==len(inputs)==len(pred)==2936
    assert {r['sample_id'] for r in per}==set(a)
    raw=read(ROOT/'dependencies/data/raw/ASQA.json')['dev']
    for r in per:assert r['text_sha256']==hashlib.sha256(a[r['sample_id']]['final_text'].encode()).hexdigest()
    for x in inputs:
        sid,j=x['id'].rsplit('_',1);r=a[sid]
        assert x['context']==r['final_text'] and x['question']==raw[r['task_id']]['qa_pairs'][int(j)]['question'].lstrip()
        assert pred[x['id']]=='' or pred[x['id']] in x['context']
    for seed in ['1729','2718']:
        for c in ['D','R','M','RM']:
            block=[r for r in per if r['seed']==int(seed) and r['condition']==c];assert len(block)==100
            scores=s['official_per_seed'][seed][c]
            for k in ['QA-EM','QA-F1','QA-Hit','str_em']:assert math.isclose(sum(r[k] for r in block)/100,scores[k],abs_tol=1e-9)
            assert math.isclose(scores['ovscore'],math.sqrt(scores['QA-F1']*scores['rougeLsum']),abs_tol=1e-9)
            for k in scores:assert math.isclose(s['mean_over_seeds'][c][k],sum(s['official_per_seed'][t][c][k] for t in ['1729','2718'])/2,abs_tol=1e-9)
    print('ASQA: 800 answer alignments, 2936 QA inputs/predictions and summary arithmetic passed')
    from portability import validate_archived_inputs
    ext=ROOT/'extensions/detector_expansion';validate_archived_inputs(read(ext/'protocol.json')['original_sha256'])
    for name in ['radar','superannotate']:
        scored=rows(ext/'results'/(name+'_scores.jsonl'));assert len(scored)==1100 and len({r['sample_id'] for r in scored})==1100
        for r in scored:
            if r['sample_id'] in a:assert r['views']['native_full']['submitted_text_sha256']==a[r['sample_id']]['text_sha256']
    print('RADAR/SuperAnnotate: 1100 records each, original answer hashes passed')
if __name__=='__main__':main()
