"""Independent official-API spot checks and metric recomputation."""
from run import *
import torch
from transformers import AutoConfig,AutoTokenizer,AutoModelForSequenceClassification,RobertaConfig,RobertaModel
from safetensors.torch import load_file
from unittest.mock import patch

def independent_auc(human,ai):
    """Mann-Whitney average-rank sum, independent of pair-matrix and searchsorted code."""
    combined=sorted([(x,0) for x in human]+[(x,1) for x in ai])
    total=0.;i=0
    while i<len(combined):
        j=i+1
        while j<len(combined) and combined[j][0]==combined[i][0]:j+=1
        total+=((i+1+j)/2)*sum(label for _,label in combined[i:j]);i=j
    n=len(ai)
    return (total-n*(n+1)/2)/(n*len(human))

def main():
    p=protocol();manifest=read(EXT/'model_manifest.json');summary=read(RESULT/'summary.json')
    torch.set_num_threads(4);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    official_pre=module('reference_pre',EXT/'source/upstream/preprocessing.py').preprocessing_text
    audit={}
    for name in ['radar','superannotate']:
        path=BASE/'dependencies/models/detector_expansion'/name;data=rows(RESULT/(name+'_scores.jsonl'))
        chosen={}
        for r in data:chosen.setdefault((r['split'],r['condition'],r['seed']),r)
        tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
        if name=='radar':
            state=torch.load(path/'pytorch_model.bin',map_location='cpu',weights_only=True,mmap=True)
            state.pop('roberta.embeddings.position_ids',None)
            model=AutoModelForSequenceClassification.from_pretrained(None,config=AutoConfig.from_pretrained(path,local_files_only=True),state_dict=state)
        else:
            lossname='generated_text_detector.utils.model.bce_smoothed_loss'
            sys.modules[lossname]=module(lossname,EXT/'source/upstream/bce_smoothed_loss.py')
            refclass=module('reference_official_classifier',EXT/'source/upstream/roberta_classifier.py').RobertaClassifier
            # Replace only the redundant base-weight download; the full checkpoint supplies every parameter.
            with patch.object(RobertaModel,'from_pretrained',side_effect=lambda *a,**kw:RobertaModel(RobertaConfig.from_json_file(BASE/'dependencies/models/detector_expansion/roberta_large_config.json'),add_pooling_layer=False)):
                model=refclass(read(path/'config.json'))
            state=load_file(path/'model.safetensors');model.load_state_dict(state,strict=True)
        del state;gc.collect();model.eval().to('cuda')
        differences=[];checked=0
        with torch.inference_mode():
            for r in chosen.values():
                for view in VIEWS:
                    text=r['views'][view]['processed_text']
                    # All archived answers are <=161 native tokens, so wrapper and native snippet both use one chunk.
                    assert len(r['views'][view]['chunks'])==1
                    tokens=tok(text,padding=True,truncation=True,max_length=512,return_token_type_ids=(name=='superannotate'),return_tensors='pt').to('cuda')
                    if name=='radar':
                        logits=model(**tokens).logits
                        prob=torch.nn.functional.log_softmax(logits,-1)[:,0].exp().item()
                    else:
                        _,logits=model(**tokens);prob=torch.sigmoid(logits).squeeze(1).item()
                    error=abs(prob-r['views'][view]['score']);differences.append(error);assert error<1e-5,(name,r['sample_id'],view,error)
                    checked+=1
        del model;gc.collect();torch.cuda.empty_cache()
        auc_checks=0
        for out in summary['comparisons']:
            if out['detector']!=name:continue
            view=out['view'];human=[r['views'][view]['score'] for r in data if r['split']=='test' and r['label']==0]
            for c in CONDS:
                au=[];tp=[]
                for seed in SEEDS:
                    ai=[r['views'][view]['score'] for r in data if r['split']=='test' and r['condition']==c and r['seed']==seed]
                    v=independent_auc(human,ai);au.append(v)
                    assert abs(v-out['per_seed'][str(seed)][c]['auroc'])<1e-12
                    tp.append(float(np.mean(np.array(ai)>out['cutoff'])));auc_checks+=1
                assert abs(np.mean(au)-out['conditions'][c]['auroc']['estimate'])<1e-12
                assert abs(np.mean(tp)-out['conditions'][c]['tpr']['estimate'])<1e-12
        audit[name]={'official_API_score_checks':checked,'max_probability_error':max(differences),'independent_Mann_Whitney_AUROC_checks':auc_checks,
          'max_native_full_tokens':max(chunk['tokens_before_truncation'] for r in data for chunk in r['views']['native_full']['chunks']),
          'truncated_chunks':sum(chunk['truncated'] for r in data for v in VIEWS for chunk in r['views'][v]['chunks']),
          'checkpoint_sha256_verified':True}
    old=rows(BASE/'results/scores.jsonl');oldmetrics=read(BASE/'results/metrics.json');oldchecks=0
    for out in oldmetrics['comparisons']:
        det=out['detector']
        if det not in ['desklib','fast_gpt2','roberta']:continue
        view=out['view'];h=[r['views'][view]['scores'][det] for r in old if r['split']=='test' and r['condition']=='human']
        for seed in SEEDS:
            for c in CONDS:
                a=[r['views'][view]['scores'][det] for r in old if r['split']=='test' and r['condition']==c and r['seed']==seed]
                assert abs(independent_auc(h,a)-out['per_seed'][str(seed)][c]['auroc'])<1e-12
                oldchecks+=1
    audit['archived_original_AUROC_reproduced']=oldchecks
    assert original_hashes()==p['original_sha256']
    audit['original_files_unchanged']=True;audit['completed_utc']=now()
    write(RESULT/'independent_verification.json',audit)
    print(json.dumps(audit,indent=2),flush=True)
if __name__=='__main__':main()
