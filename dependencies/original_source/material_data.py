"""Shared, truthful annotation status for report, slides and rebuilds."""
import json
from pathlib import Path

def quality_status(root):
    path=Path(root)/'results/human_quality.json'
    if not path.exists():
        return {'status':'pending','english':'Human factual-quality ratings are pending; no quality improvement is established.',
                'chinese':'人工质量评分待本人完成；尚不能断言回答质量提高。','table':[]}
    q=json.loads(path.read_text(encoding='utf8'))
    remaining=sum(v['pending_n']+v['missing_rows'] for c in q['conditions'].values() for v in c.values())
    status='complete' if remaining==0 and q['provided_rows']==q['expected_rows'] else 'partial'
    rows=[]
    for cond,vals in q['conditions'].items():
        for metric,v in vals.items():
            rows.append({'condition':cond,'metric':metric,**v})
    return {'status':status,'english':f"Human review is {status}: {q['provided_rows']}/{q['expected_rows']} records supplied; missing and uncertain ratings are reported separately.",
            'chinese':f"人工评价状态：{status}；已提供 {q['provided_rows']}/{q['expected_rows']} 条记录，不确定与缺失单列。",
            'table':rows,'summary':q}
