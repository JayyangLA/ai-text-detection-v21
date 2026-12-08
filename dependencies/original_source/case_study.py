"""A reproducible illustrative case, selected by task hash rather than detector outcome."""
from common import ROOT,config,read_json,read_jsonl,stable_hash
from review_tools import validate_review,revision_feedback

def main():
    c=config();tasks=[t for t in read_jsonl(ROOT/'data/tasks.jsonl') if t['split']=='test']
    t=min(tasks,key=lambda t:stable_hash(['case-before-scores',c['selection_seed'],t['task_id']]))
    seed=c['generation_seeds'][0]
    rows={r['condition']:r for r in read_jsonl(ROOT/'results/final_results.jsonl') if r['task_id']==t['task_id'] and r['seed']==seed}
    ret=next(r for r in read_jsonl(ROOT/'data/retrieval.jsonl') if r['task_id']==t['task_id'])
    manifest=read_json(ROOT/'results/test_manifest.json');run=ROOT/'runs'/manifest['run_signature']
    lines=['# B2.1 一道题的完整流转例子','',
        '选题规则固定哈希，不按 detector 分数选例。此例用于理解流程，不是人工质量评价或代表性准确率样本。',
        '',f'题目 ID：`{t["task_id"]}`；seed：{seed}。','',t['question'],'',
        '## 同题的三段 BM25 资料','']
    for p in ret['passages']:
        lines += [f'### rank {p["rank"]}: {p["title"]}（ID {p["id"]}，BM25 {p["bm25_score"]}）','',p['text'],'',f'来源：{p["source_url"]}','']
    for cond in ['D','R','M','RM']:
        r=rows[cond];lines += [f'## {cond} 最终回答','',r['final_text'],'',
            f'完整回答 {len(r["final_text"].split())} 词，detector 实际观察 {r["detection_tokens"]} 个 GPT-2 token；生成状态 {r["generation_status"]}。','',
            '| 方法 | 分数 | 校准阈值 | 判定（1=AI） |','|---|---:|---:|---:|']
        for d,v in r['detectors'].items():lines.append(f'| {d} | {v["score"]:.5f} | {v["threshold"]:.5f} | {v["prediction"]} |')
        if cond in ['M','RM']:
            review=read_json(run/'stages'/f'{r["stage_keys"][1]}.json')
            draft=read_json(run/'stages'/f'{r["stage_keys"][0]}.json')['final_text']
            validated=validate_review(review['final_text'],draft,review['finish_reason'])
            lines += ['',f'### {cond} 原始 Reviewer 输出','',review['final_text'],'',
                '### 校验后实际传给改稿步骤的反馈','',revision_feedback(validated),'',
                '只有校验后反馈进入改稿。原始意见仍留档；通过格式、引用和长度检查不代表事实正确。']
        lines += ['']
    lines += ['## 如何解释此例','',
        'D 与 R 的区别是资料块；M 的初稿就是上面的 D，RM 的初稿就是上面的 R。无资料的 M 审稿看不到这三段，有资料的 RM 审稿能看到；四组没有读取人工参考答案。检测分数只是最终文字特征，不评题目答案是否正确。请对照正文核查信息是否真的使用、是否遗漏或引入错误，再按盲评规则做独立判断。不能根据某条低分就认定改写成功或作者是人类。']
    (ROOT/'CASE_STUDY_ZH.md').write_text('\n'.join(lines)+'\n',encoding='utf8');print('Illustrative task:',t['task_id'])

if __name__=='__main__':main()
