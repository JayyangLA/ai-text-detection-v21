# B2.1 六分钟讲稿（英文与中文对照）

第 1–8 页主讲，第 9–10 页备用。时间是排练目标，需本人实际计时。

## 1. Retrieval, review and AI text detection

[0:00–0:35] My project asks how the workflow used to write an answer changes AI text detection. I built a harness that holds the questions and generator fixed, then switches retrieval and review on or off. After finding execution problems in the pilot, I corrected the review step and tested on new questions. The result is detector-dependent: the same workflow can make one detector stronger and another weaker.

项目研究生成流程怎样影响检测。我固定题目和模型，控制检索、审稿两个开关。修复试验中的问题后，用新题重新测试。不同检测器对相同流程的反应方向并不一致。

## 2. Two switches produce four workflows

[0:35–1:25] D writes directly, while R gives the Writer three fixed BM25 passages. M starts from the exact D draft, gets a Reviewer critique, and revises once. RM does the same from R with the same evidence. Every role uses the same dated Qwen model. Sharing the initial drafts means six actual calls per question and seed. The detector sees only the final answer. We never choose an answer using detector feedback. The review comparison includes extra computation, so it cannot establish that multiple roles beat an equal-call single-role baseline.

D 直接写；R 加三段 BM25 资料；M 对 D 的原始初稿审稿并改一轮；RM 对 R 做同样处理。共享初稿后每题每 seed 六次调用。全部角色用同一日期版模型，检测器只看最终答案。审稿包含额外计算，不能据此证明角色分工优于等调用量的单角色流程。

## 3. A program checks length before revision

[1:25–2:05] The pilot Reviewer sometimes gave false length advice. In this version a program counts words, and the Reviewer returns structured content suggestions with exact draft quotations. The validator blocks missing quotations, explicit length advice and excess feedback. It passes accepted suggestions and the real count to revision. All four hundred formal reviews completed as JSON. Thirteen issue items were rejected and no forwarded feedback exceeded eighty words. These checks verify structure and counts. Human review is still needed to judge whether a suggestion is factually right.

旧 Reviewer 会错误判断字数。新版让程序数词，Reviewer 只输出带原文引用的结构化内容建议；校验器过滤不实引用、长度建议和超量反馈。400 次审稿全部完整解析，过滤 13 项问题，转发最多 78 词。格式通过仍不等于事实正确。

## 4. Detector rules freeze before the new test

[2:05–2:50] I use twenty development questions, one hundred separate human calibration answers, and one hundred test questions outside every previously used duplicate cluster. Three detectors cover probability-based and supervised methods. I choose score direction using Direct development labels only, then calibrate a threshold from the hundred human answers. I freeze the rules before generating the new test answers. All original directions remain in the report. Each detector reads the same answer prefix, at most one hundred twenty-eight GPT-2 tokens. The five-percent calibration target does not guarantee a five-percent error rate on new humans.

20 道开发题、100 人类校准答案、100 新测试题。三个检测器涵盖概率和监督分类方法。只用 Direct 开发答案确定方向，再用独立人类样本定阈值，正式生成前冻结。原方向结果另报。全部检测器读相同前缀，最多 128 GPT-2 token。5% 校准目标不保证新数据误报率等于 5%。

## 5. Workflow effects depend on the detector

[2:50–3:45] This chart shows AUROC under the rules frozen on development data. Each value averages the two seed results. Fast-GPT2 and RoBERTa generally rank these answers better after retrieval or review. Desklib moves in the other direction: Direct has AUROC point nine eight one, while retrieval plus review has point eight nine nine. Desklib recall falls from ninety-three point five percent to seventy percent at its shared cutoff. Its human false-positive rate is eight percent. This remains substantial detection, and the opposite trends rule out a simple claim that adding modules always makes text less detectable.

图中为开发集定向后的 AUROC，两 seed 分别算再平均。Fast 和 RoBERTa 在加入模块后大体提高；Desklib 相反，D 约 0.981，RM 约 0.899，同一阈值下检出率从 93.5% 降至 70%，人类误报率 8%。结果不能概括为加模块就普遍难检测。

## 6. Paired intervals quantify workflow differences

[3:45–4:35] Here are the Desklib contrasts in AUROC percentage points. Retrieval lowers the metric in this sample, and review also lowers it both with and without retrieval. The interaction asks whether the review effect changes when retrieval is present. Its interval includes zero, so I do not claim a demonstrated interaction. I resample complete questions two thousand times, keeping the shared human and all eight AI answers together. This preserves the pairing. These are exploratory intervals with a fixed calibration cutoff and no multiple-comparison correction. Length matching makes the review-with-retrieval interval include zero, so that particular effect is sensitive to input length. The report supplies every detector.

表格列出 Desklib 的配对差值。检索和两种情形的审稿都降低其 AUROC；交互项区间跨零，因此不声称存在确定交互。按完整问题组重采样 2,000 次，保留同题所有答案，固定阈值且不做多重校正。等长度输入下 RM−R 的区间跨零，该项结论依赖输入长度；全部结果见报告。

## 7. Execution is complete, quality review is pending

[4:35–5:20] Every final answer meets the allowed word range, and no formal stage hit its token cap. Actual accounting contains 1320 stage requests at an estimated 2.97 RMB. This uses recorded tokens and list prices, not the account invoice. Human factual-quality ratings are pending; no quality improvement is established. Forty questions provide one hundred sixty anonymous answers for ratings of relevance, factual support and completeness. Missing or uncertain ratings stay separate. Automatic length and answer-alias checks do not establish factual quality.

1320 次真实阶段调用，估算 2.97 元。全部答案长度合规、无阶段触顶。人工质量评分待本人完成；尚不能断言回答质量提高。 已准备 40 题共 160 条匿名答案，相关性、事实支持、完整性分别评分，缺失和不确定单列。

## 8. A controlled result with a clear scope

[5:20–6:00] The harness now separates retrieval and review while preserving the actual messages and outputs. The main result is that workflow changes affect detectors differently. The new classifier still detects most answers, despite lower recall with retrieval and review. The study covers one generator and short English factual answers. Review adds computation, and human quality judgments determine whether the changed answers are better. The code, stage logs and nine hundred final test records support independent checks. Thank you.

本项目实现了可追溯的检索乘审稿实验。核心发现是不同检测器的变化方向不同，新增分类器在检索和审稿下检出率降低，但仍能识别多数输出。范围限一个模型和短英文事实问答。审稿增加调用，答案质量需人工判断。代码、调用与 900 条结果均可复核。

## 9. Original directions reveal historical mismatch

Backup. These are the unmodified detector directions on the same new texts. The two historical detectors have AUROCs below point five. This means their ranking direction disagrees with the current labels, rather than showing that their scores contain no information. I chose the alternative signs only on the development set and kept both sets of results. Desklib retains its original positive direction.

备用：图为原始方向。两个历史检测器 AUROC 低于 0.5，表示方向失配，不等于完全无信息。新方向只在开发集确定，两套结果都保留；Desklib 不翻转。

## 10. Sources and reproducibility

Backup. The public ASQA data supplies human references. ALCE supplies the restricted passage pool. Fast-DetectGPT and the two classifier model cards document detector methods. The supplied package pins hashes and includes actual calls, detector prefixes, independent verification and an offline replay. Codex assisted implementation and drafting. Human ratings, recording and course submission remain the student’s work.

备用：ASQA 提供人工答案，ALCE 提供受限语料池，论文和模型卡说明检测器。复核包包含哈希、真实调用、检测前缀及离线回放。实现与写作使用 Codex 辅助；人工打分、录像和课程提交需本人完成。
