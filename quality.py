"""Prepare blinded human review; never invent ratings. Plain HTML/JSONL, no API."""
import argparse
import html
import json
from pathlib import Path
from common import ROOT,config,now,read_jsonl,stable_hash,write_json,write_jsonl

def prepare():
    c=config();tasks=[t for t in read_jsonl(ROOT/'data/tasks.jsonl') if t['split']=='test']
    tasks.sort(key=lambda t:stable_hash([c['selection_seed'],'blind-quality',t['task_id']]))
    tasks=tasks[:c['quality_review_tasks']]
    gen={(r['task_id'],r['condition'],r['seed']):r for r in read_jsonl(ROOT/'results/test_generations.jsonl')}
    ret={r['task_id']:r for r in read_jsonl(ROOT/'data/retrieval.jsonl')};rows=[];mapping=[]
    for i,t in enumerate(tasks):
        seed=c['generation_seeds'][i%2]
        conditions=sorted(c['conditions'],key=lambda cond:stable_hash(['blind-order',t['task_id'],cond,c['selection_seed']]))
        for j,cond in enumerate(conditions):
            rid=f'Q{i+1:02d}-{chr(65+j)}';g=gen[(t['task_id'],cond,seed)]
            rows.append({'review_id':rid,'question':t['question'],'answer':g['final_text'],'human_reference':t['human_text'],
                'disambiguated_questions':[qa['question'] for qa in t['qa_pairs']],
                'available_source_passages':[{k:p[k] for k in ['title','text','source_url']} for p in ret[t['task_id']]['passages']],
                'relevance':None,'factual_support':None,'completeness':None,'evidence_notes':'','annotator_id':'','annotation_status':'pending'})
            mapping.append({'review_id':rid,'sample_id':g['sample_id'],'task_id':t['task_id'],'condition':cond,'seed':seed})
    dest=ROOT/'quality_review'
    if (dest/'blind_template.jsonl').exists() and read_jsonl(dest/'blind_template.jsonl')!=rows:
        raise ValueError('Different annotation inputs already exist; use a new version rather than overwrite reviews')
    write_jsonl(dest/'blind_template.jsonl',rows)
    write_json(ROOT/'build/quality_mapping_private.json',mapping)
    body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>B2.1 匿名质量评价</title>
<style>body{font:18px/1.7 system-ui;max-width:1000px;margin:40px auto;padding:0 24px;color:#183347}article{border-top:1px solid #bbc9ce;padding:28px 0}label{margin-right:24px}select,input,textarea,button{font:inherit}textarea{display:block;width:95%;height:85px}summary{cursor:pointer}button{margin:12px 18px 12px 0;padding:8px}#bar{position:sticky;top:0;background:white;border-bottom:1px solid #aaa;padding:12px}p{white-space:pre-wrap}</style>
<h1>B2.1 匿名回答质量评价</h1><p>请先阅读 RUBRIC_ZH.md。每项 0、1、2 分；证据不足可选“不确定”。参考答案和检索资料可能过时或不完整，不能机械当作唯一真相。请记录核查依据。页面不发送网络请求。</p>
<div id="bar"><label>标注者代号 <input id="who" placeholder="例如 student01"></label><button id="save">保存进度</button><button id="export">导出评价 JSONL</button><label>恢复文件 <input id="load" type="file" accept=".jsonl"></label><span id="progress"></span></div><main id="main"></main>
<script>const original=__DATA__;let rows=structuredClone(original);const storageKey='B2.1-quality-'+__HASH__;
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
try{const saved=JSON.parse(localStorage.getItem(storageKey)||'null');if(saved&&saved.length===rows.length)rows=saved}catch{}
document.getElementById('who').value=rows[0].annotator_id||'';
function render(){document.getElementById('main').innerHTML=rows.map((r,i)=>`<article><h2>${esc(r.review_id)}　${esc(r.question)}</h2><p>${esc(r.answer)}</p><details><summary>查看人工参考与证据（均可能不完备）</summary><h3>人工参考</h3><p>${esc(r.human_reference)}</p><h3>需覆盖的解释</h3><p>${esc(r.disambiguated_questions.join('\\n'))}</p>${r.available_source_passages.map(p=>`<h3>${esc(p.title)}</h3><p>${esc(p.text)}</p><a target="_blank" rel="noreferrer" href="${esc(p.source_url)}">原始页面</a>`).join('')}</details><p>${[['relevance','相关性'],['factual_support','事实支持'],['completeness','完整性']].map(([k,n])=>`<label>${n} <select data-i="${i}" data-k="${k}">${[['','待评'],['0','0'],['1','1'],['2','2'],['uncertain','不确定']].map(([v,l])=>`<option value="${v}" ${String(r[k]??'')===v?'selected':''}>${l}</option>`).join('')}</select></label>`).join('')}</p><textarea data-i="${i}" data-k="evidence_notes" placeholder="判断依据、错误位置、核查来源">${esc(r.evidence_notes)}</textarea></article>`).join('');update()}
function update(){document.getElementById('progress').textContent=rows.filter(r=>['relevance','factual_support','completeness'].every(k=>r[k]!==null)).length+'/'+rows.length+' 条已评价'}
document.getElementById('main').addEventListener('input',ev=>{const el=ev.target;if(!el.dataset.k)return;const r=rows[+el.dataset.i];r[el.dataset.k]=el.tagName==='SELECT'?(el.value===''?null:el.value==='uncertain'?'uncertain':+el.value):el.value;update()});
function collect(){const who=document.getElementById('who').value.trim();rows.forEach(r=>{r.annotator_id=who;r.annotation_status=['relevance','factual_support','completeness'].every(k=>r[k]!==null)?'completed':'pending'});return rows}
document.getElementById('save').onclick=()=>{try{localStorage.setItem(storageKey,JSON.stringify(collect()));alert('已保存本机进度；请另外导出文件留底')}catch{alert('本机存储不可用，请导出文件')}};
document.getElementById('export').onclick=()=>{const blob=new Blob([collect().map(r=>JSON.stringify(r)).join('\\n')+'\\n'],{type:'application/jsonl;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='completed_reviews.jsonl';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
document.getElementById('load').onchange=async ev=>{try{const imported=(await ev.target.files[0].text()).trim().split(/\\r?\\n/).map(JSON.parse);const by=new Map(imported.map(r=>[r.review_id,r]));if(by.size!==original.length||original.some(r=>!by.has(r.review_id)||by.get(r.review_id).answer!==r.answer))throw Error('题目或答案不匹配');rows=original.map(r=>({...r,...by.get(r.review_id)}));document.getElementById('who').value=rows[0].annotator_id||'';render()}catch(err){alert('无法恢复：'+err.message)}};render();</script></html>'''
    body=body.replace('__DATA__',json.dumps(rows,ensure_ascii=False).replace('</','<\\/')).replace('__HASH__',json.dumps(stable_hash([r['review_id']+r['answer'] for r in rows])))
    (dest/'blind_review.html').write_text(body,encoding='utf8')
    (dest/'RUBRIC_ZH.md').write_text('''# B2.1 人工盲评规则

状态：待本人实际评价。40 道固定随机题，每题同一 seed 的四份匿名答案，共 160 条；两个 seed 各占 20 题。不要在打分前读取 build/quality_mapping_private.json 的条件对应关系。

打开 blind_review.html，无需安装或联网；可保存本机进度和导出 JSONL。页面本机存储不能代替导出备份。也可直接编辑 blind_template.jsonl。导出 completed_reviews.jsonl 后运行 `python route_b21/quality.py summarize --reviews <文件路径>`，脚本会检查答案和评分，生成真实汇总。

每条答案分别评价：
- 相关性：0=基本答非所问；1=部分相关或明显偏离；2=直接回答问题。
- 事实支持：0=主要主张与可核查证据矛盾；1=有混合、重要细节错误或重要主张缺依据；2=核查的重要主张获支持且未发现实质错误。现有材料不足以判断时选 uncertain，不能把“没看到反证”当满分。
- 完整性：0=关键解释基本未覆盖；1=覆盖部分解释但遗漏重要内容；2=覆盖题目主要解释并清楚区分。

在 evidence_notes 中记录错误句、支持依据、核查链接或不确定原因。人工参考与 Wikipedia 片段不一定完整或最新，必要时自行查原始可靠来源并注明，不为凑齐评分强行判正确。评价题目语境下的事实，留意旧题的时间背景。

先独立评价每条，不比较哪个更像 AI。只有一位标注者时明确报告单人评价，不计算多人一致性。部分未评和 uncertain 要保留，按指标披露实际分母；不要补成 0 或 2。自动 alias coverage 和 detector 结果不能填入人工评分。
''',encoding='utf8')
    print('Prepared',len(rows),'blinded records; all ratings null')

def summarize(path):
    rows=read_jsonl(path);original={r['review_id']:r for r in read_jsonl(ROOT/'quality_review/blind_template.jsonl')}
    mapping={r['review_id']:r for r in json.loads((ROOT/'build/quality_mapping_private.json').read_text(encoding='utf8'))}
    if len({r['review_id'] for r in rows})!=len(rows):raise ValueError('Duplicate review IDs')
    out={}
    for r in rows:
        if r['review_id'] not in original or r['answer']!=original[r['review_id']]['answer']:raise ValueError('Review/input mismatch')
        if any(r.get(k)!=original[r['review_id']].get(k) for k in ['question','human_reference','disambiguated_questions','available_source_passages']):
            raise ValueError('Annotation evidence/question modified')
        for metric in ['relevance','factual_support','completeness']:
            if not (r[metric] is None or (type(r[metric]) is int and r[metric] in (0,1,2)) or r[metric]=='uncertain'):raise ValueError('Invalid rating')
            if r[metric] is not None and any(not isinstance(r.get(k),str) or not r[k].strip() for k in ['annotator_id','evidence_notes']):raise ValueError('Rated entries require annotator and evidence notes')
    for cond in ['D','R','M','RM']:
        subset=[r for r in rows if mapping[r['review_id']]['condition']==cond];out[cond]={}
        for metric in ['relevance','factual_support','completeness']:
            values=[r[metric] for r in subset if type(r[metric]) is int]
            out[cond][metric]={'rated_n':len(values),'mean':sum(values)/len(values) if values else None,'uncertain_n':sum(r[metric]=='uncertain' for r in subset),'pending_n':sum(r[metric] is None for r in subset),'missing_rows':40-len(subset)}
    import numpy as np
    by_task={}
    for r in rows:
        mp=mapping[r['review_id']]
        by_task.setdefault(mp['task_id'],{})[mp['condition']]=r
    paired={}
    for metric in ['relevance','factual_support','completeness']:
        paired[metric]={}
        for label,left,right in [('R-D','R','D'),('M-D','M','D'),('RM-R','RM','R')]:
            differences=[g[left][metric]-g[right][metric] for g in by_task.values()
                         if left in g and right in g and type(g[left][metric]) is int and type(g[right][metric]) is int]
            if differences:
                values=np.asarray(differences);rng=np.random.default_rng(config()['selection_seed'])
                boot=[float(values[rng.integers(0,len(values),len(values))].mean()) for _ in range(2000)]
                paired[metric][label]={'n_pairs':len(values),'mean_difference':float(values.mean()),
                                      'ci95':np.quantile(boot,[.025,.975]).tolist()}
            else:paired[metric][label]={'n_pairs':0,'mean_difference':None,'ci95':None}
    from common import digest
    report={'created_utc':now(),'provided_rows':len(rows),'expected_rows':160,'annotators':sorted({r.get('annotator_id','') for r in rows}-{''}),
            'conditions':out,'paired_comparisons':paired,'annotation_source':str(path),'annotation_sha256':digest(Path(path).read_bytes()),
            'completed_metrics':sum(type(r[k]) is int for r in rows for k in ['relevance','factual_support','completeness']),
            'note':'Actual entered ratings only; one annotator unless stated. Paired question bootstrap; uncertain/missing excluded with explicit denominators.'}
    write_json(ROOT/'results/human_quality.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','summarize']);p.add_argument('--reviews');a=p.parse_args()
    prepare() if a.stage=='prepare' else summarize(a.reviews)
