"""New B2 questions: exclude entire known B1 source clusters before selection."""
from collections import Counter,defaultdict
from common import *
def main():
    c=config()
    raw=read_json(B1/'raw/ASQA.json')['dev']
    b1=read_jsonl(B1/'previous_selection/tasks.jsonl')
    candidates=[]
    for task_id,r in raw.items():
        human=r['annotations'][0]['long_answer'].strip()
        if 40<=len(human.split())<=120:
            candidates.append({'task_id':task_id,'question':r['ambiguous_question'],'human_text':human,
                'human_words':len(human.split()),'annotation_index':0,'qa_pairs':r['qa_pairs'],'source':'ASQA official public dev'})
    parent=list(range(len(candidates)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(i,j):
        a,b=find(i),find(j);parent[max(a,b)]=min(a,b)
    seen={};qsets=[]
    for i,r in enumerate(candidates):
        w=normalized(r['human_text']).split()
        keys=['q:'+normalized(r['question']),'a:'+normalized(r['human_text'])]+['w:'+' '.join(w[k:k+12]) for k in range(len(w)-11)]
        for k in keys:
            if k in seen:union(i,seen[k])
            seen[k]=i
        tokens=set(normalized(r['question']).split())
        for j,t in enumerate(qsets):
            if len(tokens&t)/max(1,len(tokens|t))>=.9:union(i,j)
        qsets.append(tokens)
    groups=defaultdict(list)
    for i,r in enumerate(candidates):groups[find(i)].append(r)
    b2=read_jsonl(ROOT/'dependencies/data/previous_b20_tasks.jsonl')
    old_ids={t['task_id'] for t in b1+b2}
    available=[g for g in groups.values() if not old_ids.intersection(r['task_id'] for r in g)]
    representatives=[]
    for group in available:
        group.sort(key=lambda r:stable_hash(['B21-representative',c['selection_seed'],r['task_id']]))
        r=group[0];r['group_members']=[x['task_id'] for x in group];representatives.append(r)
    representatives.sort(key=lambda r:stable_hash(['B21-new-test',c['selection_seed'],r['task_id']]))
    if len(representatives)<c['test_tasks']:raise ValueError('Insufficient unseen clusters')
    tasks=[]
    for t in b1:
        if t['split'] in ['dev','calibration']:
            tasks.append({**t,'b1_reused':True})
    tasks += [{**r,'split':'test','b1_reused':False} for r in representatives[:c['test_tasks']]]
    corpus=read_jsonl(B1/'previous_selection/corpus.jsonl')
    # Remove exact full selected human answers from passage bodies; do not remove
    # legitimate shorter source overlap. Generation never sees annotations.
    answers=[normalized(t['human_text']) for t in tasks]
    prefix_index=defaultdict(list)
    for a in answers:prefix_index[' '.join(a.split()[:8])].append(a)
    kept=[];removed=[]
    for d in corpus:
        body=normalized(d['text']);words=body.split();possible=set()
        for i in range(max(0,len(words)-7)):possible.update(prefix_index.get(' '.join(words[i:i+8]),[]))
        if any(a in body for a in possible):removed.append(d['id'])
        else:kept.append(d)
    index=IndexedBM25([{'id':d['id'],'text':d['title']+'\n'+d['text']} for d in kept],**{k:c['retriever'][k] for k in ['k1','b']})
    docs={d['id']:d for d in kept};retrieval=[]
    for t in tasks:
        hits=index.search(t['question'],c['retriever']['top_k'])
        retrieval.append({'task_id':t['task_id'],'split':t['split'],'query':t['question'],
            'passages':[{**docs[h['id']],'rank':i+1,'bm25_score':h['score']} for i,h in enumerate(hits)],'no_hit':not hits})
    dest=ROOT/'data'
    write_jsonl(dest/'tasks.jsonl',tasks);write_jsonl(dest/'corpus.jsonl',kept);write_jsonl(dest/'retrieval.jsonl',retrieval)
    write_json(dest/'splits.json',{s:[r['task_id'] for r in tasks if r['split']==s] for s in ['dev','calibration','test']})
    write_json(dest/'audit.json',{'created_utc':now(),'all_eligible_questions':len(candidates),'clusters':len(groups),
        'unseen_clusters_after_excluding_b1':len(available),'counts':dict(Counter(t['split'] for t in tasks)),
        'prior_unique_task_count':len(old_ids),'new_test_overlap_prior':len(old_ids & {t['task_id'] for t in tasks if t['split']=='test'}),'corpus_documents':len(kept),
        'complete_reference_passages_removed':removed,'all_retrieval_no_hit':sum(r['no_hit'] for r in retrieval),
        'sources':{'asqa':digest((B1/'raw/ASQA.json').read_bytes()),'b1_tasks':digest((B1/'previous_selection/tasks.jsonl').read_bytes()),
                   'b1_corpus':digest((B1/'previous_selection/corpus.jsonl').read_bytes())},
        'files_sha256':{p.name:digest(p.read_bytes()) for p in dest.glob('*.jsonl')},
        'test_selection':'Entire B1/B2-related clusters excluded; hash order independent of model/detector scores',
        'implementation_sha256':dependency_hashes()})
    print('B2 data ready:',Counter(t['split'] for t in tasks),'corpus',len(kept),'unseen candidates',len(available))
if __name__=='__main__':main()
