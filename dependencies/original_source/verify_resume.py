"""Replay all real cached workflows offline, forbidding any HTTP transport."""
from common import ROOT,config,digest,now,read_json,read_jsonl,write_json
from experiment import APIClient,run_unit

def main():
    c=config();tasks=read_jsonl(ROOT/'data/tasks.jsonl')
    retrieval={r['task_id']:r for r in read_jsonl(ROOT/'data/retrieval.jsonl')}
    manifest=read_json(ROOT/'results/test_manifest.json');directory=ROOT/'runs'/manifest['run_signature']
    calls=ROOT/'results/api_calls.jsonl';before=digest(calls.read_bytes());count=0
    def forbidden(*args,**kwargs):raise AssertionError('Offline resume attempted an HTTP request')
    for split in ['dev','test']:
        client=APIClient(c,directory,split,transport=forbidden,interval=0)
        actual={r['sample_id']:r for r in read_jsonl(ROOT/f'results/{split}_generations.jsonl')}
        for t in tasks:
            if t['split']!=split:continue
            for seed in ([c['dev_seed']] if split=='dev' else c['generation_seeds']):
                for r in run_unit(client,t,retrieval[t['task_id']],seed):
                    if r!=actual[r['sample_id']]:raise AssertionError('Resume output differs from original')
                    count+=1
    if digest(calls.read_bytes())!=before:raise AssertionError('Resume changed API ledger')
    write_json(ROOT/'results/resume_verification.json',{'status':'passed','created_utc':now(),'exact_final_rows_replayed':count,
        'api_transport_calls':0,'api_ledger_unchanged':True,'method':'All actual dev/test workflows replayed from stage cache with HTTP transport forbidden'})
    print('Offline resume passed:',count,'identical final rows; zero API calls')

if __name__=='__main__':main()
