"""Rebuild ACL report and shared presentation data from verified results."""
import json
import shutil
from pathlib import Path
from material_data import quality_status

ROOT=Path(__file__).resolve().parent
load=lambda p:json.loads((ROOT/p).read_text(encoding='utf8'))
CONDS=['D','R','M','RM']
NAMES={'fast_gpt2':'Fast-GPT2','roberta':'RoBERTa','desklib':'Desklib'}

def esc(x):
    return str(x).replace('\\',r'\textbackslash{}').replace('&',r'\&').replace('%',r'\%').replace('_',r'\_').replace('#',r'\#')

def table(header,rows,columns,caption,wide=False):
    env='table*' if wide else 'table'
    return '\\begin{'+env+'}[t]\n\\centering\\small\n\\begin{tabular}{'+columns+'}\\toprule\n'+header+'\\\\\\midrule\n'+'\n'.join(' & '.join(map(str,r))+r' \\' for r in rows)+'\n\\bottomrule\\end{tabular}\n\\caption{'+caption+'}\n\\end{'+env+'}\n'

def main():
    m=load('results/metrics.json');gate=load('development/detector_gate.json');stage=load('results/stage_diagnostics.json')
    primary={r['detector']:r for r in m['comparisons'] if r['view']=='primary'}
    matched={r['detector']:r for r in m['comparisons'] if r['view']=='matched'}
    q=quality_status(ROOT);cost=m['costs'];review=stage['formal_review_validation']
    report=ROOT/'report';out=ROOT/'output';report.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
    for name in ['acl.sty','acl_natbib.bst','ACL_STYLE_REVISION.txt','references.bib']:
        if not (report/name).exists():
            shutil.copyfile(ROOT.parent/'route_b2/report'/name,report/name)
    if '@misc{desklib,' not in (report/'references.bib').read_text(encoding='utf8'):
      with (report/'references.bib').open('a',encoding='utf8') as f:
        f.write('\n@misc{desklib,title={Desklib AI Text Detector v1.01: Model Card},author={{Desklib}},year={2026},url={https://huggingface.co/desklib/ai-text-detector-v1.01},note={Accessed 2026-10-20; revision 5fdea974cd4287c61674951ec78803aa274e2fb7}}\n')
    mainrows=[];rawrows=[];effects=[];lengthrows=[];operating=[]
    for d,name in NAMES.items():
        for cond in CONDS:
            v=primary['calibrated_'+d]['mean_over_seeds'][cond]
            mainrows.append([name,cond,f"{v['auroc']:.3f}",f"{100*v['tpr']:.1f}",f"{100*v['fpr']:.1f}",f"{v['macro_f1']:.3f}"])
            raw=primary[d]['mean_over_seeds'][cond]
            rawrows.append([name,cond,f"{raw['auroc']:.3f}",f"{100*raw['tpr']:.1f}",f"{100*raw['fpr']:.1f}"])
        rule=gate['rules'][d]
        operating.append([name,f"{rule['dev_direct_auroc_original']:.3f}",str(rule['sign']),f"{rule['signed_cutoff']:.3f}"])
        for contrast in ['R-D','M-D','RM-R','interaction']:
            v=primary['calibrated_'+d]['contrasts'][contrast]['auroc'];w=matched['calibrated_'+d]['contrasts'][contrast]['auroc']
            ci=lambda a:'['+', '.join(f'{100*x:.2f}' for x in a)+']'
            effects.append([name,contrast,f"{100*v['estimate']:+.2f}",ci(v['ci95'])])
            lengthrows.append([name,contrast,f"{100*w['estimate']:+.2f}",ci(w['ci95'])])
    n=primary['fast_gpt2']['complete_test_tasks']
    cap=sum(s['output_capped'] for s in stage['stage_summary']['test'].values())
    rejected=sum(review['rejected_issues'].values())
    dq=primary['calibrated_desklib']['mean_over_seeds']
    finding='; '.join(f"{c}: AUROC {dq[c]['auroc']:.3f}, TPR {100*dq[c]['tpr']:.1f}\\%" for c in CONDS)
    tex=r'''\documentclass[11pt]{article}
\usepackage[final]{acl}
\usepackage{times,latexsym,microtype,inconsolata,graphicx,booktabs,amsmath}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}
\title{Retrieval and Structured Review in AI Text Detection:\\A Controlled Four-Workflow Evaluation}
\author{Jay\\CISC7021 Course Project}
\begin{document}\maketitle
\begin{abstract}
We evaluate retrieval and one review/revision round while holding questions and a dated API generator fixed. A prior pilot exposed unreliable reviewer length claims and reversed rankings from historical detectors. We preserve that experiment and evaluate a corrected workflow on 100 new ASQA questions, with two generation seeds, independent human calibration, and three detectors spanning probability-based and supervised approaches. Program-computed length checks and validated structured feedback replace unverified length advice. All 800 AI test answers are retained alongside 100 human references. Detector orientation is chosen using Direct development answers only, then frozen before new test generation; original directions remain reported. The complete analysis retains @N@ questions. The added Desklib detector gives @FINDING@. @QUALITY@ Findings concern these workflows and short English answers, not universal undetectability or superiority of multiple roles over equal computation.
\end{abstract}
\section{Introduction and Related Work}
Text generation increasingly combines retrieval, writing and revision. An AI text detector trained on one generation process may encounter another distribution. Following the detection survey of \citet{survey}, we study a narrow question: how do fixed retrieval evidence and one role-based review round change final-answer detector behavior? We distinguish detection performance from factual quality and preserve unsuccessful or unchanged outcomes.

Fast-DetectGPT \citep{fast} uses conditional probability curvature; DetectRL \citep{detectrl} emphasizes realistic evaluation conditions. ASQA \citep{asqa} provides ambiguous factual questions with human long answers, and ALCE \citep{alce} supplies retrieval passages. Direct, retrieval and rewriting modes already appear in related detection work \citep{huang2026}; we claim neither the first such comparison nor a new detector. Our contribution is an auditable four-workflow implementation, a correction informed by observed execution errors, and paired evaluation with explicitly separated detector operating rules.

The earlier B2.0 used the same API model but different test questions. It revealed reviewer word-count errors and nearly zero recall from two historical detectors. B2.1 was designed after examining those results. We therefore exclude every previously used test cluster and retain the old experiment unchanged. Differences between B2.0 and B2.1 are not causal estimates of the reviewer correction because their question sets differ.
\section{Data and Experimental Design}
We use the first human long-answer annotation from ASQA public development data, keeping 40--120 whitespace words. Exact normalized question/answer matches, shared twelve-word answer windows and question-token Jaccard similarity at least .9 define approximate duplicate clusters. Of 948 questions, 640 qualify and form 635 clusters. Excluding all clusters touched by B1/B2 leaves 265 candidates; fixed hash order selects 100 new test questions. Twenty development and 100 independent human-calibration questions are reused. This is an internal public-data partition, not ASQA's withheld official test. Grouping does not eliminate all semantic or pretraining overlap.

The fixed pool contains 9,202 deduplicated raw Wikipedia passages originating from non-oracle ALCE GTR top-ten results across the public ASQA questions. It is a question-conditioned restricted pool, not full-Wikipedia retrieval. Seven complete-reference-containing passages were removed in B1; the same rule finds no additional B2.1 matches. No generated summaries, oracle answers or reference aliases enter retrieval or prompts. BM25 indexes titles and passage bodies, with $k_1=1.5$, $b=.75$, top three and the question as query. Every retained passage, score, rank and source URL is logged; live URLs do not pin historical page revisions.

All four conditions use \texttt{qwen3.6-plus-2026-04-02}, ordinary Beijing API, thinking disabled, temperature .7 and requested seeds 1729/2718 \citep{apiqwen}. Cloud seeds do not guarantee reproducible weights or bitwise outputs. D writes directly; R writes with retrieval; M reviews the D draft and revises once; RM does the same with the R draft and identical retrieved evidence. This shared-draft design uses six actual calls per question/seed. Final answers target 70--90 words within an allowed 40--120 range, with the same prose instructions. All roles receive the question, but no human answer, reference aliases, detector feedback or quality labels.
\section{Structured Review and Execution Controls}
The reviewer returns JSON containing zero to three exact draft quotations and associated content suggestions. A deterministic validator rejects malformed entries, quotations absent from the draft, explicit length/format advice, excess issues and feedback beyond an eighty-word forwarding budget. The original API response and each rejection reason remain archived. The revision receives accepted content advice and a program-computed word count, allowed range and preferred range. Accepted advice is not certified factual truth; the writer is instructed to check it against available evidence. The lexical filter does not guarantee rejection of every paraphrased format claim.

Writer and revision output caps are 256 tokens; the structured reviewer cap is 512. An incomplete review is quarantined rather than forwarded as complete feedback. Only technical transport failures permit bounded retries; answers are never regenerated until a detector score or content judgment looks favorable. The development gate requires all twenty questions in every condition to complete, at least eighteen length-compliant outputs per condition, and complete parseable reviews. All final development answers met the allowed range.

The configuration and actual implementation dependencies, including imported curvature and BM25 code, are hashed. Stage caches include actual messages, model, condition, stage, seed and parent keys. Changing dependencies invalidates reuse. Full responses, token usage, finish reasons, failure states and latency are retained. This distinguishes a successful HTTP request from valid feedback, reliable facts or a completed answer.
\section{Detection and Statistical Evaluation}
Three detectors cover two method families: analytic Fast-DetectGPT with a GPT-2 124M proxy; the historical RoBERTa GPT-2-output classifier \citep{robertacard}; and Desklib's DeBERTa-v3-large classifier \citep{desklib}. Desklib uses attention-mask-weighted mean pooling and a linear AI-positive logit, matching its published architecture. Local float32 inference uses fixed checkpoint fingerprints without remote Python code. Its model-card benchmark claims do not establish performance on our data.

Every detector receives the same decoded first at most 128 GPT-2 tokens of the final answer, with a sixteen-token minimum. Neither the question nor the generation trace is a detection feature. For the same GPT-2 scoring/reference model, the curvature statistic is
\begin{equation}
z=\frac{\sum_t[\log p(x_t\mid x_{<t})-\mu_t]}{\sqrt{\sum_t\sigma_t^2}},
\end{equation}
where $\mu_t$ and $\sigma_t^2$ are vocabulary-distribution moments of conditional log probability. Mean GPT-2 log likelihood is auxiliary, not an additional independent detector family.

\paragraph{Two operating rules.} Original detector directions are always reported. Separately, a sign is selected from Direct development AUROC only: negative below .5 and positive otherwise. This adaptation uses labeled development examples and is not a zero-shot orientation rule. One independent calibration threshold per signed detector is the ascending 96th of 100 human scores, predicting AI only when strictly greater. Original-direction thresholds use the same quantile in the original direction. Signs, weights and thresholds were frozen before new test requests. All detectors are retained regardless of development results; calibration is never condition-specific. Table~\ref{tab:orientation} reports the actual rule choices.
@ORIENTATION@

\paragraph{Pairing and uncertainty.} Each test question contributes a human answer and eight AI answers. Primary comparisons use common complete questions and retain every raw test row regardless of eligibility. Metrics are computed per seed and then averaged. We use 2,000 question-level bootstrap resamples retaining all conditions, seeds and the human reference, with fixed calibration cutoffs. Main contrasts are R-D, M-D, RM-R and $(RM-R)-(M-D)$; RM-M is secondary. Marginal intervals are not multiplicity-adjusted. Per-seed Wilson intervals for TPR/FPR remain available when all observed decisions are identical. A degenerate bootstrap difference interval $[0,0]$ is not proof of a precisely zero population effect.

A sensitivity view truncates all nine texts to their common shortest length, capped at 128. It reuses primary human-calibration cutoffs and therefore carries no matched-view false-positive guarantee. We also report length, source five-gram overlap, short-answer alias coverage, stage completeness and actual usage. Word overlap and aliases are not verified factual accuracy.
\section{Results}
The complete analysis retains @N@/100 questions. Table~\ref{tab:main} reports the development-oriented operating rules, while Table~\ref{tab:original} preserves original-direction performance. These are different rules applied to the same scores, not independent replications. For Desklib, @FINDING@. Desklib retains substantial detection ability, but retrieval and review reduce its AUROC. In contrast, both historical detectors increase AUROC for R-D and M-D under their development-oriented rules. Thus workflow effects depend on the detector and operating rule. The experiment does not support a universal evasion claim.
@MAIN@
@ORIGINAL@
@EFFECTS@

Table~\ref{tab:effects} gives all main paired AUROC contrasts for all three detectors. Their sign must be interpreted in the corresponding frozen scoring direction. An interval spanning zero leaves the direction uncertain. The interaction measures whether the review difference changes with retrieval; a positive value is not automatically evidence of beneficial cooperation. Results under the original historical directions can reflect rank reversal, so lower AUROC alone is not synonymous with lower absolute separability. Per-seed results and matched-length contrasts are retained in the supplementary results JSON; matching length cannot identify factual quality or a unique causal mechanism.

In the matched-length view, Desklib R-D and M-D remain negative, but RM-R is @MATCHEDRM@ AUROC percentage points. Thus the review-with-retrieval difference does not have a stable nonzero interval across both input views. Interaction conclusions also depend on the view. This sensitivity limits claims about a mechanism beyond changes in the observed text.

\subsection{Output and reviewer diagnostics}
All @COMPLIANT@/800 final test answers satisfy 40--120 words. There are @CAP@ token-cap events across all 1,200 formal stages. All @REVIEWS@ reviewer responses parse as complete JSON; @REJECTED@ issues were rejected by the validator. The maximum forwarded substantive feedback is @MAXWORDS@ words, with @OVERBUDGET@ over-budget cases. @NOISSUES@ reviews forward no content issue, which may mean no problem was found or that all proposed advice was rejected. The raw and accepted forms are both stored, so an empty review is not disguised as a correction.
@DIAGNOSTICS@

B2.0's formal reviewer outputs included 245/400 above its eighty-word instruction and two capped responses. A strict string screen found 86 explicit over-120-word claims whose drafts were actually within range. The new pipeline assigns counting to a program and separates accepted content advice from length constraints. These observations explain the engineering correction; different test questions prevent treating the cross-version rates as an isolated causal quality improvement.

\subsection{Human quality evaluation}
@QUALITY@ A fixed hash sample selects forty test questions and one seed per question, twenty per seed, giving 160 anonymous answers. The rubric covers relevance, factual support and completeness on 0--2 scales with an uncertain option. Existing references and old passages may themselves be incomplete or wrong. Ratings require an annotator identifier and evidence notes; missing and uncertain values are not imputed. A single annotator does not support inter-rater agreement. The report consumes actual validated ratings and question-paired summaries when supplied, rather than replacing them with model scores.
@HUMANTABLE@
@HUMANPAIRS@
\subsection{Resources and reproducibility}
There are @CALLS@ actual stage requests in this version. Usage-based estimated API cost is RMB @COST@ before account-specific discounts; the ledger counts shared drafts once and historical costs toward the overall budget. Estimates are not invoices. No GPU rental is used. Final JSONL contains 900 test texts with provenance, full answer, observed detector prefix and all operating-rule predictions. Independent verification reconstructs stage communication, calibration ranks, prefixes, rank AUROC, contrasts and sample coverage; offline cache replay forbids HTTP calls. Neither test counts nor cache replay are additional research observations.
\section{Limitations and Conclusion}
This is one API generator, a restricted historical corpus, short English ASQA answers, twenty development questions and two seeds. Public-data pretraining overlap, provider changes and residual semantic duplicates remain possible. Development direction selection has uncertainty; bootstrap intervals condition on the observed calibration set and omit multiplicity control. The Desklib candidate was selected as a follow-up to B2.0's detector mismatch, so the new-data protocol is a correction study, not evidence of an untouched original hypothesis.

Reviewer suggestions remain fallible even after structural validation. Adding review adds computation; without an equal-call single-role control we cannot claim that role specialization itself is superior. Pending or partial human ratings limit quality conclusions. We do not infer human authorship, factual truth or originality from any detector score.

The implemented harness supports a controlled retrieval-by-review evaluation, with actual inputs and outputs, failure-aware stages and reproducible paired analysis. Deterministic checks repair specific execution faults, while independent development calibration and an additional detector reveal whether historical-rule failure generalizes. Workflow effects must be interpreted together with detector choice, uncertainty and answer quality.
\section*{Assistance and Data Use}
Codex assisted implementation, auditing and drafting. Human evaluation is supplied only by an actual annotator. Data and model sources are attributed; code licenses do not automatically license all source text. Course submission, a public video and presentation attendance remain student tasks. Source corpora and credentials are not publicly uploaded by this workflow.
\bibliography{references}
\end{document}
'''
    substitutions={
        '@N@':str(n),'@FINDING@':finding,'@QUALITY@':esc(q['english']),
        '@MATCHEDRM@':f"{100*matched['calibrated_desklib']['contrasts']['RM-R']['auroc']['estimate']:.2f} (95\\% interval "+str([round(100*x,2) for x in matched['calibrated_desklib']['contrasts']['RM-R']['auroc']['ci95']])+')',
        '@HUMANPAIRS@':table('Dimension & Contrast & Pairs & Difference & 95\\% interval',[[metric.replace('factual_support','support'),name,v['n_pairs'],'-' if v['mean_difference'] is None else f"{v['mean_difference']:.2f}",'-' if v['ci95'] is None else str([round(x,2) for x in v['ci95']])] for metric,comparisons in q.get('summary',{}).get('paired_comparisons',{}).items() for name,v in comparisons.items()],'llrrr','Actual human ratings: paired differences on the 0--2 scale; only jointly numeric pairs.',True) if q['table'] else '',
        '@ORIENTATION@':table('Detector & Dev D AUC & Sign & Cutoff',operating,'lrrr','Development-only direction choice and human-calibrated signed cutoff.\\label{tab:orientation}'),
        '@MAIN@':table('Detector & Group & AUC & TPR (\\%) & FPR (\\%) & Macro F1',mainrows,'llrrrr','Development-oriented operating rules on new questions; means over two seeds.\\label{tab:main}',True),
        '@ORIGINAL@':table('Detector & Group & AUC & TPR (\\%) & FPR (\\%)',rawrows,'llrrr','Original directions retained on the same B2.1 texts.\\label{tab:original}',True),
        '@EFFECTS@':table('Detector & Contrast & $\\Delta$AUC (pp) & 95\\% interval',effects,'llrr','Paired differences under development-oriented rules. Intervals condition on cutoffs.\\label{tab:effects}',True),
        '@DIAGNOSTICS@':table('Group & Median words & Compliant & Alias (\\%)',[[c,str(m['diagnostics'][c]['word_median']),str(m['diagnostics'][c]['within_40_120_words'])+'/200',f"{100*m['diagnostics'][c]['short_answer_alias_coverage_mean']:.1f}"] for c in CONDS],'lrrr','Automatic output diagnostics; alias coverage is not factual accuracy.'),
        '@HUMANTABLE@':table('Group & Dimension & Mean & Rated & Unsure & Missing',[[x['condition'],x['metric'].replace('factual_support','support'),'-' if x['mean'] is None else f"{x['mean']:.2f}",x['rated_n'],x['uncertain_n'],x['pending_n']+x['missing_rows']] for x in q['table']],'llrrrr','Actual entered human ratings, with explicit denominators.',True) if q['table'] else '',
        '@COMPLIANT@':str(sum(x['within_40_120_words'] for x in m['diagnostics'].values())),
        '@CAP@':str(cap),'@REVIEWS@':str(review['parse_status'].get('valid',0)),
        '@REJECTED@':str(rejected),'@MAXWORDS@':str(review['maximum_forwarded_words']),
        '@OVERBUDGET@':str(review['feedback_over_80']),'@NOISSUES@':str(review['accepted_issue_counts'].get('0',0)),
        '@CALLS@':str(cost['actual_stage_requests']),'@COST@':f"{cost['total_cost_rmb_estimate_no_discounts']:.4f}"}
    for key,value in substitutions.items():tex=tex.replace(key,value)
    if '@' in tex:raise ValueError('Unresolved report token')
    (report/'b21_report.tex').write_text(tex,encoding='utf8')
    bundle={'metrics':m,'stage':stage,'quality':q,'names':NAMES,'gate':gate}
    (ROOT/'build/material_data.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2),encoding='utf8')
    lines=['# B2.1 实际结果','',q['chinese'],'','原始检测方向与开发集确定的方向分别报告。所有正式题均未参与 B1/B2.0 测试。','',
           '| 检测器（开发定向） | 条件 | AUROC | TPR | 人类 FPR |','|---|---|---:|---:|---:|']
    for d,name in NAMES.items():
        for c in CONDS:
            v=primary['calibrated_'+d]['mean_over_seeds'][c]
            lines.append(f"| {name} | {c} | {v['auroc']:.4f} | {v['tpr']:.1%} | {v['fpr']:.1%} |")
    lines+=['',f"正式审稿 {review['n']} 条；转发反馈超 80 词：{review['feedback_over_80']}；最大转发 {review['maximum_forwarded_words']} 词；过滤问题项 {rejected} 个。",
            f"正式阶段触及输出上限 {cap} 次。此版本实际阶段调用 {cost['actual_stage_requests']} 次，估算费用 {cost['total_cost_rmb_estimate_no_discounts']:.4f} 元，不是控制台账单。",
            '', '局限：结构合法不等于事实正确；未做等调用量单角色对照，不能断言角色分工更好；方向选择仅用 20 道开发题，存在不确定性。人工评分未完成时不能宣称质量提升。',
            '原方向结果、每个 seed、全部对比与区间见 results/metrics.json。退化的 TPR bootstrap 区间不能解释成总体差异精确为零。']
    (ROOT/'RESULTS_ZH.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print('Material sources rebuilt; annotation status:',q['status'])

if __name__=='__main__':main()
