"""Separate original evidence hashes from relocated runnable code hashes."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def frozen_path(relative):
    key='route_b21/'+relative
    if relative.startswith('../'):key=relative[3:]
    mapping=json.loads((ROOT/'dependencies/original_paths.json').read_text(encoding='utf8'))
    if key not in mapping:raise FileNotFoundError('No supplied original evidence: '+key)
    return ROOT/mapping[key]
def verify_portable_code():
    items=json.loads((ROOT/'dependencies/portable_code_sha256.json').read_text(encoding='utf8'))
    for rel,h in items.items():
        if digest(ROOT/rel)!=h:raise ValueError('Portable code changed: '+rel)
    return len(items)
def validate_archived_inputs(expected):
    checked=0;omitted=[]
    for rel,h in expected.items():
        try:p=frozen_path(rel)
        except FileNotFoundError:
            if rel.startswith('output/ppt/'):
                omitted.append(rel);continue
            raise
        if digest(p)!=h:
            versions=json.loads((ROOT/'dependencies/original_versions.json').read_text(encoding='utf8'))
            alternate=versions.get('route_b21/'+rel,{}).get(h)
            if alternate is None or digest(ROOT/alternate)!=h:raise ValueError('Original evidence changed: '+rel)
        checked+=1
    print('Original scientific inputs verified:',checked,'; omitted presentation artifacts:',len(omitted))
    return {'verified':checked,'omitted_presentation_artifacts':omitted}
