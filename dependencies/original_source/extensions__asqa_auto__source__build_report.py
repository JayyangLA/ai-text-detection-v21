from pathlib import Path
import json,shutil,hashlib,re
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT.parents[2];B21=BASE/'route_b21'
S=json.loads((ROOT/'results/summary.json').read_text(encoding='utf8'));M=S['mean_over_seeds'];C=S['paired_question_bootstrap']['contrasts']
CONDS=['D','R','M','RM']
report=B21/'output/report/v02';src=report/'source';out=report/'deliverables';src.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
def fmt(x):return f'{x:.2f}'
def interval(v):return '['+', '.join(f'{n:+.2f}' for n in v)+']'
def delta(metric,contrast):
 v=C[metric][contrast];return f"{v['estimate_pp']:+.2f} pp, 95\\% interval {interval(v['ci95_pp'])}"
tex=(B21/'report/b21_report.tex').read_text(encoding='utf8')
abstract=f"Official ASQA automatic evaluation reuses all 800 answers: QA-EM is {fmt(M['D']['QA-EM'])}/{fmt(M['R']['QA-EM'])}/{fmt(M['M']['QA-EM'])}/{fmt(M['RM']['QA-EM'])} for D/R/M/RM. This follow-up assesses reference-answer coverage; no human evaluation was performed."
tex=tex.replace('Human factual-quality ratings are pending; no quality improvement is established.',abstract,1)
abstract_compact=r'''We study whether fixed-corpus retrieval and one review/revision round change AI text detection. A controlled harness compares four workflows on 100 ASQA questions with two seeds, retaining all 800 AI answers and 100 human references. Program-computed length checks and validated feedback repair observed pilot faults. Three detectors use development-only direction choices and independently calibrated thresholds frozen before test generation; original directions remain reported. Desklib recall decreases from 93.5\% for direct answers to 76.0\% with retrieval and 70.0\% with retrieval plus review, at 8\% observed human false positives. The historical detectors respond differently after development orientation. A subsequent official ASQA evaluation reuses every full answer. QA-EM is 19.38/23.59/19.17/22.96 for D/R/M/RM. Retrieval has the highest point estimates, but the paired QA-EM difference interval includes zero. Review shows no clear automatic-quality benefit. No human evaluation was performed. These findings concern one generator and short English answers, not universal evasion, verified factual correctness or role specialization beyond equal computation.'''
tex=re.sub(r'\\begin\{abstract\}.*?\\end\{abstract\}',lambda _:r'\begin{abstract}'+'\n'+abstract_compact+'\n'+r'\end{abstract}',tex,flags=re.S)
quality=r'''\subsection{ASQA automatic quality evaluation}
\textbf{No human evaluation was performed.} On 28 October 2026 we replaced the planned optional blind-rating exercise with this automatic follow-up, after detection results were available. The original protocol and 800 generated answers remain unchanged. This is exploratory analysis, not a prospectively frozen quality hypothesis.

We use the official ASQA scorer and released \texttt{roberta-squad} extractive QA checkpoint \citep{asqa,asqacode}. For each disambiguated subquestion, the reader receives that question and the complete generated answer, without gold short answers or retrieved evidence. The 800 answers yield 2,936 reader inputs; all fit one 384-token window. We use stride 128, maximum answer length 30, twenty best candidate spans and SQuAD2 null threshold zero. An offline modern-Transformers inference adapter uses the unchanged v4.17.0 \texttt{run\_qa} postprocessor. The checkpoint is float32; this is a pinned adaptation of the official procedure, not a claim of bitwise equivalence to an unspecified historical environment. The QA reader is separate from our similarly named RoBERTa AI detector.

QA-EM measures exact short-answer matches after official normalization, allowing reference aliases. QA-F1 measures token overlap. Both average subquestions within a question, then questions equally. QA-Hit requires all subquestions to match exactly. ROUGE-Lsum uses lowercased, sentence-separated answers and the better of the two official human reference answers, with stemming. We retain the official bootstrap-median aggregate (1,000 resamples, NumPy seed 20261028). The official disambiguation--ROUGE score is
\begin{equation}
\mathrm{DR}=\sqrt{\mathrm{QA\mbox{-}F1}\times\mathrm{ROUGE\mbox{-}Lsum}}.
\end{equation}
Each metric is computed separately for each seed and then averaged; DR is computed before averaging seeds. These full-answer quality inputs differ from the 128-token detector inputs. Evaluation references never enter generation.
@TABLE@

@FINDINGS@
@PAIRS@
For uncertainty, we average the two seed scores within each question and bootstrap 100 question blocks 2,000 times, preserving all conditions. Intervals are exploratory marginal 95\% intervals without multiplicity adjustment. Failure to exclude zero is not equivalence or a demonstrated absence of quality loss. Original alias diagnostics use a different normalizer and are not renamed official STR-EM.

These scores assess reference coverage and wording, not every factual claim, readability or evidence attribution. The extractive reader can miss correct paraphrases or extract a correct-looking span from a wrong assertion. References are finite and historical. No human judgments or annotator agreement are reported. Low detector recall together with a higher automatic score does not prove human-level quality or universal evasion.

'''
values='\n'.join(' & '.join([c]+[fmt(M[c][k]) for k in ['QA-EM','QA-F1','QA-Hit','rougeLsum','ovscore','str_em']])+r' \\' for c in CONDS)
table=r'''\begin{table*}[t]\centering\small
\begin{tabular}{lrrrrrr}\toprule
Group & QA-EM & QA-F1 & QA-Hit & ROUGE-Lsum & DR & STR-EM\\\midrule
'''+values+r'''
\bottomrule\end{tabular}
\caption{Official ASQA automatic scores, all on a 0--100 scale; 200 existing answers per condition, 100 paired questions and two seeds. No human evaluation was performed.\label{tab:quality}}
\end{table*}'''
pvals='\n'.join(' & '.join([name,metric,f"{C[metric][name]['estimate_pp']:+.2f}",interval(C[metric][name]['ci95_pp'])])+r' \\' for metric in ['QA-EM','QA-F1'] for name in ['R-D','M-D','RM-R','RM-M','interaction'])
pairs=r'''\begin{table*}[t]\centering\small
\begin{tabular}{llrr}\toprule
Contrast & Metric & Difference (pp) & 95\% interval\\\midrule
'''+pvals+r'''
\bottomrule\end{tabular}
\caption{Exploratory automatic-quality contrasts. Interactions equal RM--R--M+D. Question blocks keep both seeds and all conditions together.\label{tab:qualitypairs}}
\end{table*}'''
findings=f"Table~\\ref{{tab:quality}} gives every condition. Retrieval alone changes QA-EM by {delta('QA-EM','R-D')}; review without retrieval by {delta('QA-EM','M-D')}; review with retrieval by {delta('QA-EM','RM-R')}. QA-F1 contrasts and interaction are also reported in Table~\\ref{{tab:qualitypairs}}. Desklib recall falls from 93.5\\% in D to 76.0\\% in R and 70.0\\% in RM, while QA-EM follows the values above. The two outcomes describe different properties and do not identify a causal mechanism connecting quality to detectability."
quality=quality.replace('@TABLE@',table).replace('@FINDINGS@',findings).replace('@PAIRS@',pairs)
quality=quality.replace('For uncertainty,', 'R has the highest point estimates of QA-EM, QA-F1, ROUGE-Lsum and DR. However, every reported QA-EM and QA-F1 contrast interval includes zero. Review shows no clear automatic-quality benefit. QA-Hit is only 3--4 across conditions, so complete reference coverage remains limited under this reader; we do not certify overall answer quality.\n\nFor uncertainty,')
a=tex.index(r'\subsection{Human quality evaluation}');b=tex.index(r'\subsection{Resources and reproducibility}',a)
tex=tex[:a]+quality+tex[b:]
tex=tex.replace('No GPU rental is used.', 'No GPU rental is used. The added quality pass runs locally on an RTX 3050 Laptop GPU, without new generator requests or paid model-judge calls. Source, checkpoint, inputs and per-subquestion predictions are hashed and archived.')
tex=tex.replace('Pending or partial human ratings limit quality conclusions.','No human evaluation was performed; automatic reference-based scores limit quality conclusions. The quality analysis was added after detection results and is not preregistered.')
tex=tex.replace('Human evaluation is supplied only by an actual annotator.','No human evaluation was performed. The quality results are produced by an automatic extractive reader and the official ASQA scorer, not human ratings.')
tex=re.sub(r'\\section\*\{Assistance and Data Use\}.*?\\bibliography',lambda _:r'\section*{Assistance and Data Use}'+'\nCodex assisted implementation, auditing and drafting. No human evaluation was performed. Data and models are attributed; source licenses still apply. Course submission, video recording and attendance remain student responsibilities.\n'+r'\bibliography',tex,flags=re.S)
assert 'pending' not in tex.lower() and '@TABLE@' not in tex
(src/'b21_report.tex').write_text(tex,encoding='utf8')
for name in ['acl.sty','acl_natbib.bst']:
 shutil.copy2(B21/'report'/name,src/name)
bib=(B21/'report/references.bib').read_text(encoding='utf8')
bib+='''\n@misc{asqacode,
 author = {{Google Research}},
 title = {{ASQA}: Official evaluation implementation and released {RoBERTa} reader},
 year = {2026},
 howpublished = {\\url{https://github.com/google-research/language/tree/master/language/asqa}},
 note = {Accessed 28 October 2026; pinned commit and checkpoint hashes in supplement.}
}\n'''
(src/'references.bib').write_text(bib,encoding='utf8')
lines=['# B2.1：800 份既有答案的 ASQA 官方自动质量评价','', '**本轮未进行人工评价，未重新生成答案，也未用新评分筛选答案。** 原检测实验保留不变；本轮是看到检测结果后增加的探索性质量分析。','',
'D＝直接回答；R＝固定语料 BM25 检索后回答；M＝直接回答后审稿并修改一次；RM＝检索回答后审稿并修改一次。每组 200 份回答，来自相同的 100 题与两个 seed。','',
'| 条件 | QA-EM | QA-F1 | QA-Hit | ROUGE-Lsum | DR | STR-EM |','|---|---:|---:|---:|---:|---:|---:|']
for c in CONDS:lines.append('| '+' | '.join([c]+[fmt(M[c][k]) for k in ['QA-EM','QA-F1','QA-Hit','rougeLsum','ovscore','str_em']])+' |')
lines+=['','以上分数均为 0–100，先按 seed 评分，再平均。QA-EM 是“每道原题中，明确子问题的参考短答案有多少被正确抽出”，不是整篇回答正确率。QA-F1 允许部分词语匹配；QA-Hit 要求一道原题的全部子问题都精确命中。ROUGE-Lsum 衡量与两份人类参考长答案的措辞匹配，取较好的一份。DR＝√(QA-F1×ROUGE-Lsum)，不是 √(QA-EM×ROUGE)。STR-EM 只检查参考别名是否出现在文本中。','',
'## 这次结果说明什么','',
'1. **R 的点估计最好，但还不能说检索明确提高了质量。** R 相比 D 的 QA-EM 增加 4.22 个百分点，95% 区间为 [−0.55, 9.13]；QA-F1 也向上，但区间跨 0。准确表达是“本批样本中检索组分数更高，差异仍有不确定性”。',
'2. **审稿没有显示明确质量收益。** M 相比 D 的 QA-EM 为 −0.21；RM 相比 R 为 −0.63，QA-F1 为 −1.03。相关区间均跨 0。不能说审稿必然有害，也不能说多加一轮审稿就更好；DR 的排序也是 R > RM > M ≈ D。',
'3. **回答的参考信息覆盖仍然有限。** QA-EM 只有约 19–24，QA-Hit 只有 3–4，即各组 200 份回答中仅 6/7/8/7 份通过了全部子问题的精确匹配。这是该自动阅读器下的结果，不是“只有这些回答符合人类标准”。短回答要求、受限检索池、参考缺漏及阅读器误差都可能影响分数，本轮没有区分这些原因。',
'4. **项目可以报告自动质量评价，但不宜写“更难检测且质量不下降”。** Desklib 检出率下降有原检测实验支持；质量是否保持需要等效性/非劣效检验等额外设计，当前区间跨 0 不能作为证明。四组 QA-EM/QA-F1 的全部列示对比均未排除 0，也没有明确模块协同证据。',
'',
'## 配对比较','', '| 指标 | 比较 | 差值（百分点） | 95% 区间 |','|---|---|---:|---|']
for metric in ['QA-EM','QA-F1']:
 for name,v in C[metric].items():lines.append(f"| {metric} | {name} | {v['estimate_pp']:+.2f} | {interval(v['ci95_pp'])} |")
lines+=['','按题整体重采样 2,000 次，同时保留四条件和两个 seed；区间未做多项比较校正。区间跨 0 表示本样本不足以确定变化方向，不能说两者一样好，也不能证明没有质量下降。交互项是 RM−R−M+D，不能仅凭 RM 的绝对分数判断模块协同。','',
'## 与检测结果一起读','', '| 条件 | QA-EM | Desklib AUROC | Desklib 检出率 |','|---|---:|---:|---:|']
det=json.loads((B21/'results/metrics.json').read_text(encoding='utf8'));des=next(x for x in det['comparisons'] if x['view']=='primary' and x['detector']=='calibrated_desklib')['mean_over_seeds']
for c in CONDS:lines.append(f"| {c} | {M[c]['QA-EM']:.2f} | {des[c]['auroc']:.4f} | {100*des[c]['tpr']:.1f}% |")
lines+=['','这里的 Desklib 人类误报率各组都是 8%。质量评价读完整回答；检测器只读原先冻结的至多 128 个 GPT-2 token 前缀。两张表可以描述同一批输出的两个表现，但不能据此断言“质量提升导致检测失效”。Fast-GPT2、原 RoBERTa 检测器的变化方向与 Desklib 不同，原报告中三种检测器的结果全部保留。','',
'## 方法与限制','',
'- 使用官方 ASQA roberta-squad 权重与官方评分代码，不是用另一种模型替代后仍称官方结果。QA 阅读器和原来的 RoBERTa AI 检测器是两个不同模型。',
'- 800 份完整回答展开为 2,936 个子问题输入；2,936 个 token 窗口，无窗口溢出。参考短答案仅参与评分，不进入阅读器输入。两份官方长参考仅参与评价，不进入生成。',
'- 官方源码固定到 commit 5e94f7eebadda87651f57c4c1856247b3bf00756，官方 checkpoint 对象代次、MD5 与 SHA-256 均有记录。采用现代 Transformers 前向计算适配器，以及未修改的 v4.17.0 run_qa 后处理；不声称与原作者未固定版本的历史环境逐位一致。',
'- 官方 ROUGE 的汇总取 BootstrapAggregator 中点（bootstrap 均值的中位数），固定随机种子 20261028。它和逐答案 F1 的简单平均可能略有差别；主表使用官方汇总，不用近似实现替换。',
'- QA-EM/QA-F1 先在原题内部平均子问题，再平均原题；不会让子问题较多的原题权重更大。逐答案汇总已与原版官方函数对齐核验。',
'- 这不是逐句事实核查。模型可能漏掉正确同义表达，也可能从有错误关系的句子里抽到正确名字。参考答案及历史资料也可能不完整。不能凭这些指标证明所有事实正确、写作更自然或人类偏好更高。',
'- 未进行人工评价，没有人工评分、盲评完成率或标注者一致性结果。自动指标不是虚构的人类评价；旧盲评工具作为历史计划保留。','',
'## 文件与复现','',
'- `results/summary.json`：每个 seed、条件均值与配对区间。',
'- `results/per_answer.jsonl`、`per_subquestion.jsonl`：全部 800 条答案与 2,936 个子问题预测。',
'- `results/official/`：8 个条件/seed 的官方输入、QA 预测、分数。',
'- `results/run_manifest.json`、`frozen_inputs_sha256.json`：运行环境和原始实验不变核验。',
'- `source/assets.json`：官方源码及模型来源、版本、哈希。大模型仅存工作区 `shared_models/asqa_roberta_squad`。',
'- 使用现有 harness Python：`python source/evaluate.py`。依赖装在 `cache/python_deps`；NLTK 资源在 `cache/nltk_data`。首次取得资源运行 `source/download_assets.py`，再按 README 安装依赖。离线重跑会校验输入和缓存后复用 QA logits。',
'', '[ASQA 官方评价说明](https://github.com/google-research/language/tree/5e94f7eebadda87651f57c4c1856247b3bf00756/language/asqa)；[ASQA 论文](https://aclanthology.org/2022.emnlp-main.566/)。','']
(ROOT/'deliverables').mkdir(exist_ok=True)
(ROOT/'deliverables/B21_ASQA自动评价分析.md').write_text('\n'.join(lines),encoding='utf8')
(report/'CHANGELOG.md').write_text('# v02 更新\n\n复用 v01 检测结果和 ACL 报告格式。以实际 ASQA 自动评分替换人工评价待完成段落，补充指标、配对区间、方法与局限；明确未进行人工评价。原报告、原数据、原检测配置不覆盖。\n',encoding='utf8')
print('Report source and Chinese results written',report)
