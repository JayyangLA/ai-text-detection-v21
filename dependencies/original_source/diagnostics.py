"""Stage-level execution and deterministic review diagnostics, no invented ratings."""
from collections import Counter
from common import *
from review_tools import *

def main():
    ledger=read_jsonl(ROOT/'results/api_calls.jsonl')
    final=read_jsonl(ROOT/'results/test_generations.jsonl')
    stages={}
    for split in ['dev','test']:
        stages[split]={}
        for stage in ['writer','reviewer','revision']:
            rows=[r for r in ledger if r['split']==split and r['stage']==stage]
            stages[split][stage]={'requests':len(rows),'statuses':dict(Counter(r['status'] for r in rows)),
                                  'finish_reasons':dict(Counter(r.get('finish_reason') for r in rows)),
                                  'output_capped':sum(r.get('finish_reason')=='length' for r in rows)}
    reviews=[r['review_validation'] for r in final if 'review_validation' in r]
    reasons=Counter(x['reason'] for r in reviews for x in r['rejected_issues'])
    old=read_jsonl(ROOT.parent/'route_b2/results/api_calls.jsonl')
    old_reviews=[r for r in old if r['split']=='test' and r['stage']=='reviewer']
    result={'created_utc':now(),'stage_summary':stages,'formal_review_validation':{
        'n':len(reviews),'parse_status':dict(Counter(r['parse_status'] for r in reviews)),
        'accepted_issue_counts':dict(Counter(len(r['accepted_issues']) for r in reviews)),
        'feedback_over_80':sum(r['forwarded_word_count']>80 for r in reviews),
        'maximum_forwarded_words':max((r['forwarded_word_count'] for r in reviews),default=0),
        'rejected_issues':dict(reasons),
        'claims':'Program count/quote/schema checks only; acceptance does not certify factual truth.'},
        'b20_stage_baseline':{'reviewer_n':len(old_reviews),'reviewer_over80':sum(r['word_count']>80 for r in old_reviews),
                             'reviewer_capped':sum(r['finish_reason']=='length' for r in old_reviews)},
        'quality_status':__import__('material_data').quality_status(ROOT)['english']}
    write_json(ROOT/'results/stage_diagnostics.json',result)
    print(result['formal_review_validation'])
if __name__=='__main__':main()
