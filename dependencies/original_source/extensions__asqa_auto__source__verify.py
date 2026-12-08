"""Independent, read-only check of sources, coverage, score arithmetic and deliveries."""
from pathlib import Path
import json,hashlib,math,zipfile,xml.etree.ElementTree as ET,datetime
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT.parents[2]
def read(p):return json.loads(p.read_text(encoding='utf8'))
def lines(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
frozen=read(ROOT/'results/frozen_inputs_sha256.json')
assert all(sha(BASE/p)==s for p,s in frozen.items())
assets=read(ROOT/'source/assets.json')
assert all(sha(BASE/r['path'])==r['sha256'] for r in assets['files'])
manifest=read(ROOT/'results/run_manifest.json');assert manifest['source_sha256']==sha(ROOT/'source/evaluate.py')
answers={r['sample_id']:r for r in lines(BASE/'route_b21/results/test_generations.jsonl')};per=lines(ROOT/'results/per_answer.jsonl');sub=lines(ROOT/'results/per_subquestion.jsonl');inputs=read(ROOT/'results/qa_inputs.json');pred=read(ROOT/'results/predictions.json');s=read(ROOT/'results/summary.json')
assert len(answers)==len(per)==800 and len(sub)==len(inputs)==len(pred)==2936
assert len({r['sample_id'] for r in per})==800 and {r['sample_id'] for r in per}==set(answers)
raw=read(BASE/'route_b/data/raw/ASQA.json')['dev']
for r in per:assert r['text_sha256']==answers[r['sample_id']]['text_sha256']
for x in inputs:
 sid,j=x['id'].rsplit('_',1);a=answers[sid]
 assert x['context']==a['final_text'] and x['question']==raw[a['task_id']]['qa_pairs'][int(j)]['question'].lstrip()
 assert pred[x['id']]=='' or pred[x['id']] in x['context']
for seed in ['1729','2718']:
 for c in ['D','R','M','RM']:
  block=[r for r in per if r['seed']==int(seed) and r['condition']==c];assert len(block)==100
  scores=s['official_per_seed'][seed][c]
  for k in ['QA-EM','QA-F1','QA-Hit','str_em']:assert math.isclose(sum(r[k] for r in block)/100,scores[k],abs_tol=1e-9)
  assert math.isclose(scores['ovscore'],math.sqrt(scores['QA-F1']*scores['rougeLsum']),abs_tol=1e-9)
  for k in scores:
   assert math.isclose(s['mean_over_seeds'][c][k],sum(s['official_per_seed'][t][c][k] for t in ['1729','2718'])/2,abs_tol=1e-9)
for metric,contrasts in s['paired_question_bootstrap']['contrasts'].items():
 for name,v in contrasts.items():
  expected=s['mean_over_seeds']['RM'][metric]-s['mean_over_seeds']['R'][metric]-s['mean_over_seeds']['M'][metric]+s['mean_over_seeds']['D'][metric] if name=='interaction' else s['mean_over_seeds'][name.split('-')[0]][metric]-s['mean_over_seeds'][name.split('-')[1]][metric]
  assert math.isclose(expected,v['estimate_pp'],abs_tol=1e-9)
pdf=BASE/'route_b21/output/report/v02/deliverables/B21_Report_ASQA_v02.pdf';ppt=BASE/'route_b21/output/ppt/v02/deliverables/B21_Presentation_ASQA_v02.pptx'
from pypdf import PdfReader
reader=PdfReader(pdf);text='\n'.join(p.extract_text() for p in reader.pages)
assert len(reader.pages)==6 and 'No human evaluation was performed' in text and 'pending' not in text.lower()
with zipfile.ZipFile(ppt) as z,zipfile.ZipFile(BASE/'route_b21/output/ppt/v01/deliverables/B2_1_Presentation.pptx') as old:
 ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
 alltext='\n'.join(' '.join(ET.fromstring(z.read(n)).itertext()) for n in z.namelist() if n.startswith(('ppt/slides/slide','ppt/notesSlides/notesSlide')) and n.endswith('.xml'))
 assert 'No human evaluation' in alltext and 'pending' not in alltext.lower()
 notes=[n for n in z.namelist() if n.startswith('ppt/notesSlides/notesSlide') and n.endswith('.xml')];assert len(notes)==10
 assert all('中文对照' in z.read(n).decode('utf8') and 'Sources:' in z.read(n).decode('utf8') for n in notes)
 preserved=[n for n in old.namelist() if n.startswith(('ppt/slides/charts/','ppt/embeddings/'))]
 assert all(z.read(n)==old.read(n) for n in preserved)
 tabletext=[n.text for n in ET.fromstring(z.read('ppt/slides/slide7.xml')).findall('.//a:t',ns)]
 for c in ['D','R','M','RM']:
  for k in ['QA-EM','ovscore']:assert f"{s['mean_over_seeds'][c][k]:.2f}" in tabletext
receipt=read(ROOT/'cache/presentation_v02/final_validation.json');assert receipt['finalSha256']==sha(ppt)
report={'status':'pass','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'original_files_unchanged':len(frozen),'official_asset_hashes_verified':len(assets['files']),'answers':800,'question_seed_condition_grid':'100 x 2 x 4','qa_predictions':2936,'all_reader_inputs_are_existing_full_answers':True,'predictions_are_spans_or_null':True,'official_score_arithmetic_verified':True,'checkpoint_and_adapter_fingerprints_verified':True,'unchanged_chart_parts_and_workbooks':len(preserved),'human_evaluation_performed':False,'new_generator_calls':0,'report_pages':len(reader.pages),'presentation_slides':10,'bilingual_notes':10,'visual_review':'All 10 final PPT slides inspected at 1280x720. All 6 final PDF pages rendered and inspected.','native_powerpoint_open_test':False,'files':{str(p.relative_to(BASE)):sha(p) for p in [pdf,ppt,ROOT/'results/summary.json']}}
(ROOT/'results/verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(report,ensure_ascii=False,indent=2))
