"""Restore only pinned checkpoint files with exact archived hashes. No remote code."""
import argparse
import hashlib
import json
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parent
REPOS={
 'gpt2':('openai-community/gpt2','607a30d783dfa663caf39e06633721c8d4cfcd7e',ROOT.parent/'route_a/models/gpt2'),
 'roberta':('openai-community/roberta-base-openai-detector','6cba99c003b711c7fe94f8a3aa2be35a792cb6fa',Path.home()/'.cache/huggingface/hub/models--roberta-base-openai-detector/snapshots/6cba99c003b711c7fe94f8a3aa2be35a792cb6fa'),
 'desklib':('desklib/ai-text-detector-v1.01','5fdea974cd4287c61674951ec78803aa274e2fb7',ROOT/'models/desklib')}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(2**20),b''):h.update(block)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--family',choices=list(REPOS)+['all'],default='all');a=p.parse_args()
 expected=json.loads((ROOT/'development/detector_gate.json').read_text(encoding='utf8'))['models']
 for family in REPOS if a.family=='all' else [a.family]:
  repo,revision,dest=REPOS[family];dest.mkdir(parents=True,exist_ok=True)
  for name,digest in expected[family].items():
   target=dest/name
   if target.exists() and sha(target)==digest:continue
   if target.exists():raise ValueError('Existing model file differs; preserve it and restore into a separate copy: '+str(target))
   if name=='download_manifest.json':raise FileNotFoundError('Restore the archived download_manifest.json from the reproducibility ZIP')
   part=dest/(name+'.partial');h=hashlib.sha256()
   with requests.get(f'https://huggingface.co/{repo}/resolve/{revision}/{name}',stream=True,timeout=(30,120)) as r:
    r.raise_for_status()
    with part.open('wb') as f:
     for chunk in r.iter_content(2**20):f.write(chunk);h.update(chunk)
   if h.hexdigest()!=digest:raise ValueError('Downloaded hash differs: '+name)
   part.replace(target);print('Restored',family,name,flush=True)
 print('All requested pinned files verified')
if __name__=='__main__':main()
