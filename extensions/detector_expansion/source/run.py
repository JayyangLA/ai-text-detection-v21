"""Independent, official-direction RADAR/SuperAnnotate evaluation on archived B2.1 texts."""
from pathlib import Path
import os, sys
EXT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(EXT/'cache/python_deps'))
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
import argparse, collections, gc, hashlib, importlib.util, json, math, platform, time, types
from datetime import datetime, timezone
import numpy as np

BASE=EXT.parents[1]
sys.path.insert(0,str(BASE))
from portability import validate_archived_inputs
RESULT=EXT/'results'
VIEWS=['native_full','primary','matched']
CONDS=['D','R','M','RM']
SEEDS=[1729,2718]

def now():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf8').splitlines() if s]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()
def hashed(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8');os.replace(tmp,p)
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def original_hashes():
    paths=list(BASE.glob('*.py'))+[BASE/'config.json',BASE/'PROTOCOL.md']
    for name in ['data','development','results']:
        paths += [p for p in (BASE/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    paths += list((BASE/'output/ppt/v11').rglob('*.pptx'))+list((BASE/'output/ppt/v11').rglob('*.md'))
    return {p.relative_to(BASE).as_posix():sha(p) for p in sorted(set(paths))}

def protocol():
    path=EXT/'protocol.json'
    if path.exists():return read(path)
    manifest=read(EXT/'model_manifest.json')
    p={'created_before_inference_utc':now(),'analysis_status':'post-hoc extension after original B2.1 results',
       'models':{k:{'repo':v['repo'],'revision':v['revision']} for k,v in manifest['models'].items()},
       'direction':'Official AI-positive scores only; no development-selected sign, no test-selected detector exclusion',
       'radar_score':'exp(log_softmax(logits)[:,0]) float32; AI-positive',
       'superannotate_score':'sigmoid(single logit) float32; official preprocessing, sentence chunks, unweighted mean of chunk probabilities',
       'native_rules':{'radar':{'cutoff':0.5,'operator':'>','origin':'Argmax of official two-class probabilities; tie defined as no AI alert'},
                       'superannotate':{'cutoff':0.7,'operator':'>','origin':'Study mapping: official generated or probably-generated -> AI alert; preserve all five original categories'}},
       'calibration':'Per detector and view, 100 independent human calibration texts, rank ceil(101*0.95)=96, strict score>cutoff; target 5%, report actual test FPR',
       'views':{'native_full':'Full archived answer, native tokenizer max512; RADAR truncates; SuperAnnotate preprocesses and uses official sentence-chunk arithmetic',
                'primary':'Exact archived decoded GPT2 prefix <=128 tokens; then native detector processing',
                'matched':'Exact archived common-shortest GPT2 prefix; then native detector processing'},
       'arithmetic':'FP32, no quantization, eval/inference_mode, CUDA, batch1, TF32 disabled; sequential model loads',
       'bootstrap':{'replicates':2000,'seed':20261020,'unit':'100 question blocks preserving shared human, all conditions and both seeds',
                    'estimator':'Mean of per-seed metrics; AUROC includes all cross-class pairs; ties half',
                    'intervals':'Percentile 95% marginal exploratory; calibration thresholds fixed, calibration/selection uncertainty excluded',
                    'contrasts':['R-D','M-D','RM-R','RM-M','M-R','RM-D','interaction'],
                    'multiplicity_sensitivity':'Bonferroni percentile intervals within the seven contrasts per metric/detector/view/rule; not across all detectors/views/rules'},
       'fnr':'1-TPR; missed AI alert includes uncertain SuperAnnotate category, not necessarily explicit human classification',
       'original_sha256':original_hashes()}
    write(path,p);return p

def category(p):
    return 'generated' if p>0.9 else 'probably_generated' if p>0.7 else 'uncertain' if p>0.3 else 'probably_human' if p>0.1 else 'human'

def load_model(name,manifest):
    import torch
    from transformers import RobertaConfig,RobertaForSequenceClassification,RobertaModel,RobertaTokenizer,RobertaTokenizerFast
    from safetensors.torch import load_file
    path=BASE/'dependencies/models/detector_expansion'/name
    for fn,h in manifest['models'][name]['sha256'].items():
        assert sha(path/fn)==h,('Checkpoint changed',name,fn)
    if name=='radar':
        model=RobertaForSequenceClassification(RobertaConfig.from_json_file(path/'config.json'))
        state=torch.load(path/'pytorch_model.bin',map_location='cpu',weights_only=True,mmap=True)
        tok=RobertaTokenizerFast.from_pretrained(path,local_files_only=True)
    else:
        cfg=read(path/'config.json')
        class SuperAnnotate(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.roberta=RobertaModel(RobertaConfig.from_json_file(BASE/'dependencies/models/detector_expansion/roberta_large_config.json'),add_pooling_layer=False)
                self.dropout=torch.nn.Dropout(cfg['classifier_dropout'])
                self.dense=torch.nn.Linear(self.roberta.config.hidden_size,cfg['num_labels'])
            def forward(self,**inputs):
                x=self.roberta(**inputs).last_hidden_state[:,0,:]
                return self.dense(self.dropout(x))
        model=SuperAnnotate();state=load_file(path/'model.safetensors',device='cpu')
        tok=RobertaTokenizer.from_pretrained(path,local_files_only=True,do_lower_case=True)
    # Legacy transformers persisted these fixed buffers; modern versions do not.
    removed=[]
    for key in list(state):
        if key not in model.state_dict() and key in ['roberta.embeddings.position_ids','roberta.embeddings.token_type_ids']:
            removed.append(key);del state[key]
    model.load_state_dict(state,strict=True);del state;gc.collect()
    return model.eval().to('cuda'),tok,removed

def split_super(text,tok):
    if len(tok.encode(text))<512:return [text]
    from nltk.tokenize import sent_tokenize
    chunks=[];cur='';count=0
    for sentence in sent_tokenize(text):
        size=len(tok.encode(sentence))
        if count+size>512:chunks.append(cur.strip());cur=sentence;count=size
        else:count+=size;cur+=' '+sentence
    chunks.append(cur.strip());return chunks

def score(selected):
    import torch,transformers
    import nltk
    nltk.data.path.insert(0,str(EXT/'cache/nltk_data'))
    p=protocol();manifest=read(EXT/'model_manifest.json')
    torch.set_num_threads(4);torch.manual_seed(20261020)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    inputs=rows(BASE/'results/scores.jsonl');assert len(inputs)==1100
    assert len({r['sample_id'] for r in inputs})==1100
    pre=module('official_sa_preprocessing',EXT/'source/upstream/preprocessing.py').preprocessing_text
    environment={'python':sys.version,'executable':sys.executable,'torch':torch.__version__,'transformers':transformers.__version__,
      'numpy':np.__version__,'gpu':torch.cuda.get_device_name(),'platform':platform.platform(),'dtype':'float32','tf32':False}
    write(RESULT/'environment.json',environment)
    for name in selected:
        signature=hashed({'protocol':p,'manifest':manifest,'code':sha(Path(__file__)),'environment':environment})
        dest=RESULT/(name+'_scores.jsonl');cachepath=EXT/'cache'/(name+'_inference.json')
        if dest.exists():
            assert read(RESULT/(name+'_score_manifest.json'))['signature']==signature,'Existing score run differs'
            print('Reusing completed',name,flush=True);continue
        cache=read(cachepath) if cachepath.exists() else {'signature':signature,'values':{}}
        assert cache['signature']==signature,'Partial cache signature differs'
        started=time.monotonic();model,tok,removed=load_model(name,manifest)
        torch.cuda.reset_peak_memory_stats()
        output=[];audit={'state_dict_strict':True,'legacy_constant_buffers_removed':removed,'reference_max_logit_error':0.,'reference_tokenizer_equal':True}
        # Verify custom SuperAnnotate inference against upstream forward on the same weights.
        if name=='superannotate':
            lossname='generated_text_detector.utils.model.bce_smoothed_loss'
            sys.modules[lossname]=module(lossname,EXT/'source/upstream/bce_smoothed_loss.py')
            reference=module('official_sa_classifier',EXT/'source/upstream/roberta_classifier.py').RobertaClassifier
            from transformers import RobertaTokenizerFast
            fast=RobertaTokenizerFast.from_pretrained(BASE/'dependencies/models/detector_expansion'/name,local_files_only=True)
        with torch.inference_mode():
            for i,r in enumerate(inputs):
                out={k:r[k] for k in ['sample_id','task_id','split','condition','seed','label']};out['views']={}
                for view in VIEWS:
                    submitted=r['final_text'] if view=='native_full' else r['views'][view]['observed_text']
                    assert submitted and isinstance(submitted,str)
                    text=pre(submitted) if name=='superannotate' else submitted
                    chunks=split_super(text,tok) if name=='superannotate' else [text]
                    details=[];probs=[]
                    for chunk in chunks:
                        fullids=tok.encode(chunk,add_special_tokens=True)
                        tokens=tok(chunk,padding=True,truncation=True,max_length=512,return_token_type_ids=(name=='superannotate'),return_tensors='pt')
                        key=hashed({k:v.tolist() for k,v in tokens.items()})
                        if key not in cache['values']:
                            batch=tokens.to('cuda')
                            logits=model(**batch).logits if name=='radar' else model(**batch)
                            prob=torch.nn.functional.log_softmax(logits,-1)[:,0].exp().item() if name=='radar' else torch.sigmoid(logits).item()
                            assert math.isfinite(prob) and 0<=prob<=1
                            cache['values'][key]={'score':prob,'logits':logits.squeeze(0).tolist()}
                            if name=='superannotate' and len(cache['values'])<=12:
                                ref=reference.forward(model,**batch)[1]
                                error=float((logits-ref).abs().max());assert error<1e-6
                                audit['reference_max_logit_error']=max(audit['reference_max_logit_error'],error)
                                assert fast.encode(chunk)==fullids,'Fast/slow tokenizer mismatch'
                        val=cache['values'][key];probs.append(val['score'])
                        details.append({'text':chunk,'input_sha256':key,'tokens_before_truncation':len(fullids),
                          'model_tokens':int(tokens.input_ids.shape[-1]),'truncated':len(fullids)>512,**val})
                    # Upstream report uses float32 tensor sum/mean, not a float64 logit aggregate.
                    prob=float(sum(torch.tensor(probs,dtype=torch.float32))/len(probs)) if name=='superannotate' else probs[0]
                    out['views'][view]={'submitted_text_sha256':hashlib.sha256(submitted.encode()).hexdigest(),
                      'processed_text':text,'preprocessing_changed':text!=submitted,'score':prob,'chunks':details,
                      'native_category':category(prob) if name=='superannotate' else ('AI' if prob>0.5 else 'human')}
                output.append(out)
                if (i+1)%50==0:
                    write(cachepath,cache);print(name,i+1,'/',len(inputs),'unique forwards',len(cache['values']),'seconds',round(time.monotonic()-started,1),flush=True)
        write(cachepath,cache)
        tmp=dest.with_suffix('.jsonl.tmp');tmp.write_text(''.join(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n' for x in output),encoding='utf8');os.replace(tmp,dest)
        audit.update(unique_forward_inputs=len(cache['values']),rows=len(output),elapsed_seconds=time.monotonic()-started,
          peak_gpu_allocated_bytes=torch.cuda.max_memory_allocated(),peak_gpu_reserved_bytes=torch.cuda.max_memory_reserved())
        write(RESULT/(name+'_score_manifest.json'),{'signature':signature,'completed_utc':now(),'score_sha256':sha(dest),'audit':audit})
        print('Completed',name,json.dumps(audit),flush=True)
        del model;gc.collect();torch.cuda.empty_cache()
    assert original_hashes()==p['original_sha256'],'Original experiment changed'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['freeze','score']);ap.add_argument('--detector',choices=['radar','superannotate','all'],default='all');args=ap.parse_args()
    if args.stage=='freeze':print(json.dumps(protocol(),ensure_ascii=False)[:1300])
    else:score(['radar','superannotate'] if args.detector=='all' else [args.detector])
if __name__=='__main__':main()
