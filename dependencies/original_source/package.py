"""Package one consistent B2.1 delivery; no credentials or heavy checkpoints."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;OUT=ROOT/'output'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def create_zip(path,files):
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(set(files)):
   if not p.is_file():raise FileNotFoundError(p)
   z.write(p,p.relative_to(BASE).as_posix())
 with zipfile.ZipFile(path) as z:
  if z.testzip() is not None:raise ValueError('ZIP CRC failure')
def main():
 OUT.mkdir(exist_ok=True)
 verification=json.loads((ROOT/'results/verification.json').read_text(encoding='utf8'))
 for p,digest in verification['hashes'].items():
  if sha(ROOT/p)!=digest:raise ValueError('Rerun verification after changes: '+p)
 copies={'report/b21_report.pdf':'B2_1_Report.pdf','results/final_results.jsonl':'B2_1_Results.jsonl',
 'FIXES_ZH.md':'B2_1_修正说明.md','RESULTS_ZH.md':'B2_1_实验结果.md','CASE_STUDY_ZH.md':'B2_1_单题流程示例.md',
 'PRESENTATION_SCRIPT_BILINGUAL.md':'B2_1_双语讲稿.md','results/verification.json':'B2_1_Verification.json'}
 for src,dest in copies.items():shutil.copyfile(ROOT/src,OUT/dest)
 required=[OUT/'B2_1_Presentation.pptx']
 for p in required:
  if not p.exists():raise FileNotFoundError(p)
 source=[p for p in ROOT.iterdir() if p.is_file() and p.suffix in ('.py','.mjs','.ps1','.md','.json','.txt')]
 source += [p for p in (ROOT/'tests').iterdir() if p.suffix in ('.py','.mjs')]
 source += [BASE/'route_b/core.py',BASE/'harness_demo/retriever.py']
 source += [ROOT/'report'/n for n in ['acl.sty','acl_natbib.bst','ACL_STYLE_REVISION.txt','references.bib']]
 create_zip(OUT/'B2_1_Code.zip',source)
 inputs=[p for d in ['data','results','runs','quality_review','development'] for p in (ROOT/d).rglob('*') if p.is_file() and p.suffix in ('.json','.jsonl','.md','.html')]
 inputs += [ROOT/'build/quality_mapping_private.json',ROOT/'models/desklib/download_manifest.json',ROOT/'report/b21_report.tex']
 inputs += [BASE/'route_b'/p for p in ['data/raw/ASQA.json','data/raw/asqa_eval_gtr_top100.json','data/raw/ALCE_REVISION.txt','data/processed/tasks.jsonl','data/processed/corpus.jsonl']]
 inputs += [BASE/'route_b2'/p for p in ['data/tasks.jsonl','results/api_calls.jsonl','development/api_probe_usage.jsonl'] if (BASE/'route_b2'/p).exists()]
 inputs += [p for p in (BASE/'route_a/models/gpt2').iterdir() if p.suffix in ('.json','.txt')]
 inputs += [p for p in (BASE/'notes').glob('project_b2_*20261020.*')]
 create_zip(OUT/'B2_1_Reproducibility.zip',source+inputs)
 (OUT/'README_FIRST.md').write_text('''# B2.1 阅读顺序

1. B2_1_修正说明.md：每项问题怎样处理、验证证据和仍需本人完成的工作。
2. B2_1_实验结果.md：真实结果与限制。完整统计在复核包 route_b21/results/metrics.json。
3. B2_1_Report.pdf、B2_1_Presentation.pptx、B2_1_双语讲稿.md：5 页 ACL 报告、10 页可编辑 PPT（8 主讲+2 备用）及讲稿。当前人工质量评分待完成，尚不是已完成全部课程提交的状态。
4. B2_1_Results.jsonl：900 条正式文本；B2_1_Code.zip：代码；B2_1_Reproducibility.zip：数据、真实调用、缓存、分数、统计、匿名评分页及依赖。不含大模型权重和密钥。

先完成匿名评价，再阅读单题流程示例，以免知道评分条件。导入真实评分与重建方法见复核包 route_b21/README.md。

B2.0 原文件保留。B2.1 是新问题上的修正实验，不能把版本差值称为修复的因果效果。录像、公开视频链接、课程提交由学生完成。费用为 token 用量估算，不是账单。没有公共上传。
''',encoding='utf8')
 files=[p for p in OUT.iterdir() if p.is_file() and p.name not in ['SHA256SUMS.json','B2_1_Delivery.zip']]
 manifest={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)}
 (OUT/'SHA256SUMS.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 with zipfile.ZipFile(OUT/'B2_1_Delivery.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(files+[OUT/'SHA256SUMS.json']):z.write(p,p.name)
 with zipfile.ZipFile(OUT/'B2_1_Delivery.zip') as z:
  if z.testzip() is not None:raise ValueError('Delivery CRC failure')
  for name,v in manifest.items():
   if hashlib.sha256(z.read(name)).hexdigest()!=v['sha256']:raise ValueError('Delivery hash mismatch: '+name)
 print('Packaged',len(files),'consistent files; delivery and nested ZIP CRCs verified')
if __name__=='__main__':main()
