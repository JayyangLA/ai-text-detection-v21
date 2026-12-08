"""Three real local detectors, one frozen dev-only direction calibration."""
import argparse
import gc
import json
import math
import platform
from collections import defaultdict
from pathlib import Path
from common import *

DETECTORS=['fast_gpt2','roberta','desklib','likelihood_gpt2']

def fingerprint(path):
    return {p.name:digest(p.read_bytes()) for p in sorted(Path(path).iterdir())
            if p.is_file() and p.suffix in ('.json','.safetensors','.txt','.model')}

def input_rows(phase):
    tasks=read_jsonl(ROOT/'data/tasks.jsonl')
    humans=[{'sample_id':t['task_id']+':human','task_id':t['task_id'],'split':t['split'],
             'condition':'human','seed':None,'label':0,'final_text':t['human_text'],
             'generation_status':'human_reference'} for t in tasks if phase=='all' or t['split']!='test']
    generated=read_jsonl(ROOT/'results/dev_generations.jsonl')
    if phase=='all': generated+=read_jsonl(ROOT/'results/test_generations.jsonl')
    return humans+generated

def score(phase,device='cuda'):
    import torch,transformers
    from transformers import AutoTokenizer,AutoModelForCausalLM,AutoModelForSequenceClassification,AutoConfig,AutoModel,PreTrainedModel
    torch.set_num_threads(4)
    gp=ROOT.parent/'route_a/models/gpt2'
    rp=Path.home()/'.cache/huggingface/hub/models--roberta-base-openai-detector/snapshots/6cba99c003b711c7fe94f8a3aa2be35a792cb6fa'
    dp=ROOT/'models/desklib'
    models={name:fingerprint(p) for name,p in [('gpt2',gp),('roberta',rp),('desklib',dp)]}
    impl={**dependency_hashes(),'detectors.py':digest(Path(__file__).read_bytes())}
    rows=input_rows(phase)
    inputs={'files':impl,'models':models,'torch':torch.__version__,'transformers':transformers.__version__,
            'dtype':'float32','device':device,'rows_sha256':stable_hash(rows),'phase':phase}
    sig=stable_hash(inputs)
    dest=ROOT/'results'/('scores_dev.jsonl' if phase=='dev' else 'scores.jsonl')
    manifest=dest.with_suffix('.manifest.json')
    if dest.exists():
        if read_json(manifest)['signature']!=sig:raise ValueError('Scorer/inputs changed; refuse stale score cache')
        print('Complete score cache reused',phase,flush=True)
        return read_jsonl(dest)
    if phase=='all':
        gate=read_json(ROOT/'development/detector_gate.json')
        if gate['models']!=models or gate['implementation']!=impl:raise ValueError('Detector changed since development gate')
    tok=AutoTokenizer.from_pretrained(gp,local_files_only=True)
    ids={r['sample_id']:tok.encode(r['final_text'],add_special_tokens=False) for r in rows}
    grouped=defaultdict(list)
    for r in rows:grouped[r['task_id']].append(len(ids[r['sample_id']]))
    output=[]
    for r in rows:
        original=ids[r['sample_id']]
        views={}
        for view,n in [('primary',min(len(original),128)),('matched',min(128,*grouped[r['task_id']]))]:
            status='generation_failure' if r['generation_status'] not in ('success','human_reference') else 'too_short' if n<16 else 'success'
            views[view]={'tokens':n,'detection_status':status}
            if status=='success':
                views[view].update(observed_text=tok.decode(original[:n],clean_up_tokenization_spaces=False),
                                   truncated=len(original)>n,scores={})
        output.append({**r,'views':views,'text_sha256':digest(r['final_text']),'run_signature':sig})
    cache=ROOT/'build/detection_cache'/sig
    cache.mkdir(parents=True,exist_ok=True)
    for family in ['gpt2','roberta','desklib']:
        cachepath=cache/(family+'.json')
        if cachepath.exists():
            values=read_json(cachepath)
        else:
            if family=='gpt2':
                model=AutoModelForCausalLM.from_pretrained(gp,local_files_only=True,dtype=torch.float32).eval().to(device)
            elif family=='roberta':
                rtok=AutoTokenizer.from_pretrained(rp,local_files_only=True)
                model=AutoModelForSequenceClassification.from_pretrained(rp,local_files_only=True,dtype=torch.float32).eval().to(device)
                labels={v.lower():int(k) for k,v in model.config.id2label.items()}
                assert set(labels)=={'fake','real'}
            else:
                class Desklib(PreTrainedModel):
                    config_class=AutoConfig
                    base_model_prefix='model'
                    def __init__(self,c):
                        super().__init__(c)
                        self.model=AutoModel.from_config(c,trust_remote_code=False)
                        self.classifier=torch.nn.Linear(c.hidden_size,1)
                        self.post_init()
                    def forward(self,input_ids,attention_mask,**kwargs):
                        hidden=self.model(input_ids=input_ids,attention_mask=attention_mask).last_hidden_state
                        mask=attention_mask.unsqueeze(-1).expand(hidden.size()).float()
                        pooled=(hidden*mask).sum(1)/mask.sum(1).clamp_min(1e-9)
                        return self.classifier(pooled)
                rtok=AutoTokenizer.from_pretrained(dp,local_files_only=True,trust_remote_code=False)
                model=Desklib.from_pretrained(dp,local_files_only=True,trust_remote_code=False,dtype=torch.float32).eval().to(device)
            values={}
            with torch.inference_mode():
                for i,r in enumerate(output):
                    for name,v in r['views'].items():
                        if v['detection_status']!='success':continue
                        key=stable_hash([r['sample_id'],v['tokens']])
                        if key in values:continue
                        if family=='gpt2':
                            x=torch.tensor([ids[r['sample_id']][:v['tokens']]],device=device)
                            z,ll=curvature(model(input_ids=x,use_cache=False).logits[:,:-1],x[:,1:])
                            value={'fast_gpt2':float(z.item()),'likelihood_gpt2':float(ll.item())}
                        else:
                            batch=rtok(v['observed_text'],return_tensors='pt',truncation=False).to(device)
                            if batch.input_ids.shape[-1]>512:raise ValueError('Encoder input overflow')
                            result=model(**batch)
                            value={'roberta':float((result.logits[0,labels['fake']]-result.logits[0,labels['real']]).item())} if family=='roberta' else {'desklib':float(result.item())}
                        if not all(math.isfinite(x) for x in value.values()):raise ValueError('Nonfinite score')
                        values[key]=value
                    if (i+1)%50==0:print('Scoring',phase,family,i+1,'/',len(output),flush=True)
            write_json(cachepath,values)
            del model
            gc.collect()
            if device=='cuda':torch.cuda.empty_cache()
        for r in output:
            for v in r['views'].values():
                if v['detection_status']=='success':
                    v['scores'].update(values[stable_hash([r['sample_id'],v['tokens']])])
    write_jsonl(dest,output)
    write_json(manifest,{'signature':sig,'inputs':inputs,'rows':len(output),'completed_utc':now(),'scores_sha256':digest(dest.read_bytes())})
    return output

def preflight(device):
    from experiment import signature
    rows=score('dev',device)
    manifest=read_json(ROOT/'results/scores_dev.manifest.json')
    c=config();rules={}
    for d in DETECTORS:
        human=[r['views']['primary']['scores'][d] for r in rows if r['split']=='dev' and r['condition']=='human']
        ai=[r['views']['primary']['scores'][d] for r in rows if r['split']=='dev' and r['condition']=='D']
        auc=sum((a>h)+.5*(a==h) for a in ai for h in human)/(len(ai)*len(human))
        sign=-1 if auc<.5 else 1
        cal=[r['views']['primary']['scores'][d] for r in rows if r['split']=='calibration']
        rules[d]={'dev_direct_auroc_original':auc,'sign':sign,'dev_direct_auroc_signed':auc if sign==1 else 1-auc,
                  'original_cutoff':threshold(cal),'signed_cutoff':threshold([sign*x for x in cal]),
                  'dev_screen_above_0_6':max(auc,1-auc)>.6}
    gate={'passed':True,'created_utc':now(),'generation_signature':stable_hash(signature(c)),
          'dev_generation_sha256':digest((ROOT/'results/dev_generations.jsonl').read_bytes()),
          'implementation':manifest['inputs']['files'],'models':manifest['inputs']['models'],
          'rules':rules,'selection':'sign from Direct development AUROC only; independent human calibration; all detectors retained'}
    path=ROOT/'development/detector_gate.json'
    if path.exists():
        old=read_json(path)
        if {k:v for k,v in old.items() if k!='created_utc'}!={k:v for k,v in gate.items() if k!='created_utc'}:
            raise ValueError('Cannot change frozen detector rule')
    else:write_json(path,gate)
    print(json.dumps(rules,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['preflight','score']);p.add_argument('--device',default='cuda')
    a=p.parse_args()
    preflight(a.device) if a.stage=='preflight' else score('all',a.device)
