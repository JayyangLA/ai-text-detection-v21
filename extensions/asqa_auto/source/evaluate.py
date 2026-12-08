"""Offline ASQA official checkpoint/scorer, modern inference adapter; never generates text."""
from pathlib import Path
import os,sys,json,hashlib,time,platform,importlib.metadata
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT.parents[1];B21=BASE
sys.path[:0]=[str(ROOT/'cache/python_deps'),str(ROOT/'source/vendor')]
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',NLTK_DATA=str(ROOT/'cache/nltk_data'))
import numpy as np
import nltk
# Original scorer calls nltk.download at import. Check local resource, suppress only that download.
nltk.data.path.insert(0,str(ROOT/'cache/nltk_data'))
nltk.data.find('tokenizers/punkt');nltk.data.find('tokenizers/punkt_tab/english')
original_download=nltk.download
def local_resource(name,*a,**kw):
 assert name=='punkt';nltk.data.find('tokenizers/punkt');return True
nltk.download=local_resource
import scoring as official
nltk.download=original_download
from utils_qa import postprocess_qa_predictions
from rouge_score import rouge_scorer
RESULTS=ROOT/'results';CACHE=ROOT/'cache';RESULTS.mkdir(parents=True,exist_ok=True)
CONDS=['D','R','M','RM'];SEEDS=[1729,2718]
def save(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def jsonl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def snapshot():
 paths=[p for d in ['results','data','runs','development','report','output'] for p in (B21/d).rglob('*') if p.is_file()]
 paths += [p for p in B21.iterdir() if p.is_file()]
 paths += [BASE/'dependencies/data/raw/ASQA.json']
 return {str(p.relative_to(BASE)):sha(p) for p in sorted(set(paths))}
class Rows(list):
 def __getitem__(self,key):return [r[key] for r in self] if isinstance(key,str) else super().__getitem__(key)
def main():
 start=time.monotonic();initial=snapshot();snapfile=RESULTS/'portable_inputs_sha256.json'
 if snapfile.exists():
  assert json.loads(snapfile.read_text(encoding='utf8'))==initial,'Portable input snapshot changed'
 else:save(snapfile,initial)
 rows=jsonl(B21/'results/test_generations.jsonl');raw=json.loads((BASE/'dependencies/data/raw/ASQA.json').read_text(encoding='utf8'))['dev']
 assert len(rows)==800 and len({r['sample_id'] for r in rows})==800
 ids=sorted({r['task_id'] for r in rows});assert len(ids)==100
 assert {(r['task_id'],r['condition'],r['seed']) for r in rows}=={(i,c,s) for i in ids for c in CONDS for s in SEEDS}
 assert all(r['generation_status']=='success' and hashlib.sha256(r['final_text'].encode()).hexdigest()==r['text_sha256'] for r in rows)
 subset={i:raw[i] for i in ids};assert all(len(a['annotations'])>=2 and a['qa_pairs'] for a in subset.values())
 examples=Rows();lookup={}
 for r in rows:
  for j,qa in enumerate(raw[r['task_id']]['qa_pairs']):
   uid=r['sample_id']+'_'+str(j);examples.append({'id':uid,'question':qa['question'].lstrip(),'context':r['final_text']})
   lookup[uid]={'sample_id':r['sample_id'],'task_id':r['task_id'],'condition':r['condition'],'seed':r['seed'],'subquestion_index':j,'short_answers':qa['short_answers']}
 save(RESULTS/'qa_inputs.json',examples)
 import torch,transformers
 from transformers import AutoTokenizer,AutoModelForQuestionAnswering
 torch.manual_seed(20261028);torch.set_num_threads(4)
 modelpath=BASE/'dependencies/models/asqa_roberta_squad'
 tok=AutoTokenizer.from_pretrained(modelpath,local_files_only=True,use_fast=True)
 enc=tok(examples['question'],examples['context'],truncation='only_second',max_length=384,stride=128,return_overflowing_tokens=True,return_offsets_mapping=True,padding='max_length')
 features=[]
 for k,example_idx in enumerate(enc['overflow_to_sample_mapping']):
  seq=enc.sequence_ids(k)
  features.append({'example_id':examples[example_idx]['id'],'offset_mapping':[o if seq[j]==1 else None for j,o in enumerate(enc['offset_mapping'][k])]})
 save(RESULTS/'features.json',features)
 cachekey=hashlib.sha256(json.dumps({'input':sha(RESULTS/'qa_inputs.json'),'tokenizer':sha(modelpath/'tokenizer.json'),'weights':sha(modelpath/'pytorch_model.bin'),'adapter':sha(Path(__file__)),'transformers':transformers.__version__,'torch':torch.__version__},sort_keys=True).encode()).hexdigest()
 meta=CACHE/'logits_meta.json';logfile=CACHE/'logits.npz';batch=2;device='cuda' if torch.cuda.is_available() else 'cpu'
 valid=meta.exists() and json.loads(meta.read_text())['cache_key']==cachekey
 if valid:
  logits=np.load(logfile);starts=logits['start'];ends=logits['end'];done=int(logits['done'])
 else:starts=np.zeros((len(features),384),dtype=np.float32);ends=np.zeros_like(starts);done=0
 print(f'800 answers; {len(examples)} subquestions; {len(features)} token windows; resume={done}; {device}',flush=True)
 if done<len(features):
  model=AutoModelForQuestionAnswering.from_pretrained(modelpath,local_files_only=True,torch_dtype=torch.float32,attn_implementation='eager').to(device).eval()
  last=time.monotonic()
  with torch.inference_mode():
   for k in range(done,len(features),batch):
    inp={name:torch.tensor(enc[name][k:k+batch],device=device) for name in ['input_ids','attention_mask']}
    output=model(**inp);end=min(k+batch,len(features));starts[k:end]=output.start_logits.cpu().numpy();ends[k:end]=output.end_logits.cpu().numpy()
    if end%100==0 or end==len(features):
     np.savez(logfile,start=starts,end=ends,done=end);save(meta,{'cache_key':cachekey,'completed':end})
     print(f'QA windows {end}/{len(features)}; elapsed {time.monotonic()-start:.0f}s',flush=True)
  del model
  if device=='cuda':torch.cuda.empty_cache()
 preds=postprocess_qa_predictions(examples,features,(starts,ends),version_2_with_negative=True,n_best_size=20,max_answer_length=30,null_score_diff_threshold=0,output_dir=str(RESULTS))
 assert set(preds)==set(lookup)
 scorer=rouge_scorer.RougeScorer(['rougeLsum'],use_stemmer=True);per=[];subrows=[]
 def sent(s):return '\n'.join(nltk.sent_tokenize(s.lower()))
 for r in rows:
  qas=raw[r['task_id']]['qa_pairs'];em=[];f1=[];null=[];str_em=[]
  for j,q in enumerate(qas):
   uid=r['sample_id']+'_'+str(j);p=preds[uid];e=max(official._compute_exact(a,p) for a in q['short_answers']);f=max(official._compute_f1(a,p) for a in q['short_answers'])
   em.append(e);f1.append(f);null.append(p=='');str_em.append(any(official.normalize_answer(a) in official.normalize_answer(r['final_text']) for a in q['short_answers']))
   subrows.append(dict(lookup[uid],question=q['question'],prediction=p,exact_match=e,f1=f,is_null=p==''))
  rouge=max(scorer.score(sent(a['long_answer']),sent(r['final_text']))['rougeLsum'].fmeasure for a in raw[r['task_id']]['annotations'][:2])
  per.append({k:r[k] for k in ['sample_id','task_id','condition','seed','text_sha256']}|{'QA-EM':100*float(np.mean(em)),'QA-F1':100*float(np.mean(f1)),'QA-Hit':100*int(all(em)),'str_em':100*float(np.mean(str_em)),'rougeLsum':100*rouge,'subquestions':len(qas),'null_count':sum(null)})
 for name,items in [('per_answer.jsonl',per),('per_subquestion.jsonl',subrows)]:
  (RESULTS/name).write_text(''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in items),encoding='utf8')
 official_groups={}
 for seed in SEEDS:
  official_groups[str(seed)]={}
  for c in CONDS:
   group=[r for r in rows if r['condition']==c and r['seed']==seed]
   hypothesis={'answers':{r['task_id']:r['final_text'] for r in group},'qa':{r['task_id']+'_'+str(j):preds[r['sample_id']+'_'+str(j)] for r in group for j in range(len(raw[r['task_id']]['qa_pairs']))}}
   folder=RESULTS/'official'/f'{c}_{seed}';save(folder/'predictions.json',hypothesis['answers']);save(folder/'qa_predictions.json',hypothesis['qa'])
   np.random.seed(20261028);scores=official.compute_all_scores(hypothesis,subset,regime='eval')
   for key in ['QA-EM','QA-F1','QA-Hit','str_em']:
    assert np.isclose(scores[key],np.mean([r[key] for r in per if r['condition']==c and r['seed']==seed]),atol=1e-9),key
   save(folder/'scores.json',scores);official_groups[str(seed)][c]=scores
 means={c:{k:float(np.mean([official_groups[str(s)][c][k] for s in SEEDS])) for k in official_groups[str(SEEDS[0])][c]} for c in CONDS}
 contrasts={};rng=np.random.default_rng(20261028);indices=rng.integers(0,len(ids),size=(2000,len(ids)))
 for metric in ['QA-EM','QA-F1','QA-Hit']:
  vals={c:np.array([np.mean([r[metric] for r in per if r['task_id']==i and r['condition']==c]) for i in ids]) for c in CONDS}
  diffs={'R-D':vals['R']-vals['D'],'M-D':vals['M']-vals['D'],'RM-R':vals['RM']-vals['R'],'RM-M':vals['RM']-vals['M'],'interaction':vals['RM']-vals['R']-vals['M']+vals['D']}
  contrasts[metric]={name:{'estimate_pp':float(x.mean()),'ci95_pp':np.quantile(x[indices].mean(axis=1),[.025,.975]).tolist()} for name,x in diffs.items()}
 summary={'human_evaluation_performed':False,'new_answers_generated':0,'n_answers':800,'n_questions':100,'n_qa_predictions':len(preds),'n_token_windows':len(features),'seeds':SEEDS,'official_per_seed':official_groups,'mean_over_seeds':means,'paired_question_bootstrap':{'replicates':2000,'seed':20261028,'multiple_comparison_adjustment':False,'contrasts':contrasts},'rouge_note':'Official score is ROUGE-Lsum BootstrapAggregator mid (1000 resamples), best of two references, NumPy seed 20261028; DR=geometric mean of group QA-F1 and ROUGE. Per-answer rougeLsum is unaggregated F1, not an official per-answer DR.','null_subquestions':{c:sum(r['is_null'] for r in subrows if r['condition']==c) for c in CONDS}}
 save(RESULTS/'summary.json',summary)
 assert snapshot()==initial,'Original B2.1 input mutated'
 manifest={'status':'complete','human_evaluation_performed':False,'elapsed_seconds':time.monotonic()-start,'device':torch.cuda.get_device_name(0) if device=='cuda' else 'CPU','dtype':'float32','attention':'eager','batch_size':batch,'python':sys.version,'packages':{n:importlib.metadata.version(n) for n in ['torch','transformers','numpy','nltk','rouge-score','absl-py','tokenizers']},'source_sha256':sha(Path(__file__)),'input_sha256':sha(B21/'results/test_generations.jsonl'),'frozen_files_verified':len(initial),'cache_key':cachekey,'qa_coverage_complete':True,'official_per_answer_aggregation_checks_passed':True,'inference_adapter':'Local modern Transformers forwards + unmodified HF v4.17.0 run_qa postprocessing; original ASQA scorer unmodified; cached nltk import download suppressed.'}
 save(RESULTS/'run_manifest.json',manifest);print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
