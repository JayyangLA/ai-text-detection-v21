"""Single B21 entry point. Default verification is fully offline."""
from pathlib import Path
import argparse,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['verify','analyze','prepare','generate','restore-models','export-results']);a,rest=p.parse_known_args()
    env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1')
    def run(args):
        result=subprocess.run([sys.executable,'-B',*args],cwd=ROOT,env=env)
        if result.returncode:raise SystemExit(result.returncode)
    if a.command=='verify':
        if rest:p.error('verify accepts no additional arguments')
        from portability import verify_portable_code
        n=verify_portable_code()
        for args in [['-m','unittest','discover','-s','tests','-v'],['verify.py'],['verify_resume.py'],['verify_quality.py'],['merge_results.py','--verify']]:run(args)
        print(json.dumps({'status':'passed','portable_code_files':n,'inference_performed':False,'new_API_calls':0}))
    elif a.command=='export-results':run(['merge_results.py',*rest])
    elif a.command=='analyze':run(['analysis.py','evaluate',*rest])
    elif a.command=='prepare':run(['prepare.py',*rest])
    elif a.command=='generate':run(['experiment.py',*rest])
    else:run(['restore_models.py',*rest])
if __name__=='__main__':main()
