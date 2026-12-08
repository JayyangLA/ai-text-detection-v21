from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cache/python_deps'))
import nltk
dest=ROOT/'cache/nltk_data';dest.mkdir(parents=True,exist_ok=True)
for resource in ['punkt','punkt_tab']:
 if not nltk.download(resource,download_dir=str(dest)):raise RuntimeError(resource)
