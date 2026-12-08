"""B2 shared operations, reusing frozen B1 arithmetic and BM25."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
B1=ROOT/'dependencies/data'
sys.path.insert(0,str(ROOT/'dependencies/shared'))
from core import (IndexedBM25,curvature,digest,model_fingerprint,ngram_overlap,normalized,
                  prediction,read_json,read_jsonl,stable_hash,threshold,write_json,write_jsonl)
from datetime import datetime,timezone
def now():return datetime.now(timezone.utc).isoformat()
def config(path=None):return read_json(path or ROOT/'config.json')
def dependency_hashes():
    """Hash implementations, not just the files that import them."""
    paths=['common.py','review_tools.py','prepare.py','config.json',
           'dependencies/shared/core.py','dependencies/shared/retriever.py']
    return {p:digest((ROOT/p).read_bytes()) for p in paths}
def append(path,obj):
    import json
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a',encoding='utf8') as f:
        f.write(json.dumps(obj,ensure_ascii=False,allow_nan=False)+'\n');f.flush()
