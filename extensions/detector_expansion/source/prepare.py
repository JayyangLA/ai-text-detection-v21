"""Download pinned public checkpoints and audited upstream sources into this project."""
from pathlib import Path
import concurrent.futures, hashlib, json, os, time
from datetime import datetime, timezone
import requests

EXT = Path(__file__).resolve().parents[1]
BASE = EXT.parents[1]
MODELS = BASE / 'dependencies/models' / 'detector_expansion'
REPOS = {'radar': 'TrustSafeAI/RADAR-Vicuna-7B', 'superannotate': 'SuperAnnotate/ai-detector'}

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(8*1024*1024), b''): h.update(b)
    return h.hexdigest()

def download(url, dest, expected_size=None, expected_sha=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and (expected_size is None or dest.stat().st_size == expected_size):
        if expected_sha is None or sha(dest) == expected_sha: return
    tmp = dest.with_name(dest.name + '.partial')
    for attempt in range(5):
        try:
            offset = tmp.stat().st_size if tmp.exists() else 0
            with requests.get(url, headers={'Range': f'bytes={offset}-'} if offset else {}, stream=True, timeout=(30, 90)) as r:
                r.raise_for_status()
                mode = 'ab' if offset and r.status_code == 206 else 'wb'
                total = offset if mode == 'ab' else 0
                report = time.monotonic()
                with tmp.open(mode) as f:
                    for block in r.iter_content(4*1024*1024):
                        f.write(block); total += len(block)
                        if time.monotonic() - report > 20:
                            print(dest.name, round(total/1e6), 'MB downloaded', flush=True); report=time.monotonic()
            if expected_size is not None and tmp.stat().st_size != expected_size: raise ValueError('File size mismatch')
            if expected_sha is not None and sha(tmp) != expected_sha: raise ValueError('SHA256 mismatch')
            os.replace(tmp, dest)
            print('Downloaded', dest.name, dest.stat().st_size, flush=True)
            return
        except Exception as e:
            print('Download retry', dest.name, attempt, type(e).__name__, str(e)[:180], flush=True)
            if attempt == 4: raise
            time.sleep(2)

def main():
    existing=EXT/'model_manifest.json'
    if existing.exists():
        manifest=json.loads(existing.read_text(encoding='utf8'))
        for name, model in manifest['models'].items():
            base_url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}"
            for filename, checksum in model['sha256'].items():
                download(f"{base_url}/{filename}", MODELS / name / filename, expected_sha=checksum)
        base_revision = manifest['base_config_revision']
        download(
            f"https://huggingface.co/FacebookAI/roberta-large/resolve/{base_revision}/config.json",
            MODELS / 'roberta_large_config.json',
            expected_sha=manifest['base_config_sha256'],
        )
        for filename in ('roberta_classifier.py', 'bce_smoothed_loss.py', 'preprocessing.py'):
            entry = manifest['upstream'][filename]
            download(entry['url'], EXT / 'source/upstream' / filename, expected_sha=entry['sha256'])
        print('Pinned model files ready', flush=True)
        return
    metadata = {}
    jobs = []
    for name, repo in REPOS.items():
        path = MODELS/name
        meta_file = path/'upstream_metadata.json'
        if meta_file.exists(): meta=json.loads(meta_file.read_text(encoding='utf8'))
        else:
            r=requests.get('https://huggingface.co/api/models/'+repo+'?blobs=true',timeout=45);r.raise_for_status();meta=r.json()
            path.mkdir(parents=True,exist_ok=True);meta_file.write_text(json.dumps(meta,indent=2),encoding='utf8')
        files = []
        for entry in meta['siblings']:
            fn=entry['rfilename']
            if fn.endswith(('.json','.txt','.model','.safetensors','.bin')) or fn in ('README.md','LICENSE'):
                if fn == '.gitattributes': continue
                files.append(fn)
                jobs.append(('https://huggingface.co/'+repo+'/resolve/'+meta['sha']+'/'+fn,path/fn,entry.get('size'),entry.get('lfs',{}).get('sha256')))
        metadata[name]={'repo':repo,'revision':meta['sha'],'path':str(path),'files':files}
    # Architecture only: no redundant base-model weights.
    base_meta=requests.get('https://huggingface.co/api/models/FacebookAI/roberta-large',timeout=45).json()
    jobs.append(('https://huggingface.co/FacebookAI/roberta-large/resolve/'+base_meta['sha']+'/config.json',MODELS/'roberta_large_config.json',None,None))
    upstream=EXT/'source'/'upstream'
    upstream_files={
      'roberta_classifier.py':'https://raw.githubusercontent.com/superannotateai/generated_text_detector/v1.1.0/generated_text_detector/utils/model/roberta_classifier.py',
      'bce_smoothed_loss.py':'https://raw.githubusercontent.com/superannotateai/generated_text_detector/v1.1.0/generated_text_detector/utils/model/bce_smoothed_loss.py',
      'preprocessing.py':'https://raw.githubusercontent.com/superannotateai/generated_text_detector/v1.1.0/generated_text_detector/utils/preprocessing.py'}
    jobs += [(u,upstream/fn,None,None) for fn,u in upstream_files.items()]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda args:download(*args),jobs))
    for v in metadata.values():
        v['sha256']={fn:sha(Path(v['path'])/fn) for fn in v['files']}
    manifest={'created_utc':datetime.now(timezone.utc).isoformat(),'models':metadata,
      'base_config_revision':base_meta['sha'],'base_config_sha256':sha(MODELS/'roberta_large_config.json'),
      'upstream':{fn:{'url':u,'sha256':sha(upstream/fn)} for fn,u in upstream_files.items()}}
    (EXT/'model_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print('Model manifest complete',flush=True)

if __name__=='__main__':main()
