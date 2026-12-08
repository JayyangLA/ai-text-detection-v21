# B2.1 correction protocol

Prepared on 2026-10-20 before this version's development/formal generation.
B2.0 is an immutable prior experiment. Its test results informed this correction;
B2.1 uses 100 new ASQA questions from clusters untouched by B1 or B2.0.
Reuse the 20 development questions and 100 independent human calibration answers.
Do not claim the revisions were prespecified for B2.0.

Four conditions D/R/M/RM, two formal seeds 1729/2718, identical dated API model,
temperature and output instructions as B2.0. Share D/M and R/RM initial drafts.
RAG uses fixed BM25 top-3 from the archived raw passage pool; remove any exact
complete new reference matches by the predefined rule and record resulting count.
No human reference, detector output or annotation reaches any generation role.

The correction is structured content-only review plus a deterministic length tool.
Reviewer returns JSON issues with an exact draft quote and suggestion. Accept at
most three issues and at most 80 whitespace words across accepted quotes/suggestions.
Quarantine malformed, unanchored, length/format advice and excess items; retain all
raw outputs and rejection reasons. Program computes word count, allowed 40–120 and
preferred 70–90 intervals. Revision receives accepted advice and program report.
No claim that content advice has been fact-checked. Reviewer output cap is 512 tokens.
Incomplete reviewer responses are not forwarded as reliable content advice.
No quality retries; at most three technical transport attempts. One revision only.
Dev gate: all final outputs complete, >=18/20 length-compliant per condition,
all reviewer JSON parseable and complete, accepted feedback <=80 words.

Before test generation, score development answers with the two archived detectors
and one pinned Desklib DeBERTa-v3-large detector. Desklib's single logit is AI-positive,
using the publisher's attention-mask mean pooling and linear head. No remote code.
Same decoded GPT-2 prefix (<=128 tokens, min16) goes to every detector. Original
directions remain reported regardless of performance. Separately, choose a sign for
each detector using ONLY the Direct development AUROC (negative if <0.5, positive
otherwise). Human-only 100-answer calibration independently sets rank96 upper cutoff
for the signed score. Freeze detector fingerprints/signs/cutoffs before new test calls.
No search over detectors based on test results; retain all candidates, including failures.
Resource failure of the added model must be disclosed rather than replaced silently.

Report original-direction and development-calibrated metrics separately. These are
different operating rules, not two independent detector families. Score primary and
common-shortest-length sensitivity views; primary calibration cutoffs reused for
matched view without matched-view FPR guarantee. Per-seed metrics then means; 2,000
question-block bootstrap repetitions preserve all seeds/conditions and shared human.
Contrasts R-D, M-D, RM-R and (RM-R)-(M-D); RM-M secondary. Marginal intervals exploratory,
not adjusted for multiplicity. Include per-seed Wilson binomial intervals for recall/FPR;
flag degenerate bootstrap differences when every observed prediction is identical.
No interpretation of a [0,0] empirical bootstrap interval as proof of zero population effect.

Only entire workflow effects can be claimed. No equal-compute single-role control is
included; therefore no claim of superiority of role specialization. Quality annotation
uses 40 frozen questions /160 blinded final answers; real human ratings remain pending
until entered, never replaced by model ratings. Human-quality report and slides must
consume the validated summary dynamically and preserve missing/uncertain denominators.

Historical B2 cost counts toward the existing overall RMB100 cap. This version retains
development <=5 and formal <=30 RMB ceilings, conservative estimated costs and raw usage.
No GPU rental is authorized by this protocol. Local detector inference and public model
download are used. New API generation uses the already authorized ordinary API account.

Sources: https://github.com/baoguangsheng/fast-detect-gpt ;
https://huggingface.co/desklib/ai-text-detector-v1.01 ;
https://help.aliyun.com/zh/model-studio/qwen-api-via-openai-chat-completions/
