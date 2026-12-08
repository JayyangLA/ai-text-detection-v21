# B2.1 自动质量评价补充方案（2026-10-28）

按用户决定，本轮不进行人工盲评；先前 40 题 /160 条人工评价计划保留为历史方案，不标记为完成。自动评价不冒充真人标注。

只读取既有 results/test_generations.jsonl 的 800 条成功回答：100 题 × D/R/M/RM × seeds 1729/2718。不重新生成，不利用评分挑选、删掉或改写答案，不修改既有检测规则和检测结果。

使用 Google ASQA 官方代码 commit 5e94f7eebadda87651f57c4c1856247b3bf00756、官方 GCS roberta-squad checkpoint。输入为完整 final_text，而非检测器的 128-token 前缀；每个明确子问题单独进行抽取式问答。max_seq_length=384、doc_stride=128、n_best_size=20、max_answer_length=30、SQuAD2 null_score_diff_threshold=0，与官方调用和 Transformers 默认后处理一致。模型只见子问题与候选回答，不见参考短答案或检索证据。

按条件和 seed 分别调用原版官方评分：QA-EM、QA-F1、QA-Hit、STR-EM、ROUGE-Lsum、DR（ovscore=sqrt(QA-F1 × ROUGE-Lsum)）；ROUGE 使用官方公开 dev 的两份人类长答案，固定 NumPy 随机种子。主表先分 seed 算再平均。

额外按问题整块 bootstrap 2,000 次，保留四条件和两个 seed，报告 QA-EM/QA-F1 的 R-D、M-D、RM-R、RM-M、交互差值及边际 95% 区间；不校正多项比较。自动评价是看过检测结果后新增的探索分析，不能伪装成原实验预注册。

保留逐样本与逐子问题预测、空答案、token 窗口、模型/源码/输入哈希、环境和核验。两份参考仅用于评价，未输入原生成器。QA 与词面匹配都是代理指标，不是全面事实核查，不能据此确认质量保持不变或所有主张正确。

新增 source/results/cache；报告和 PPT 使用独立 v02 交付目录，旧版保留。大型模型仅存 shared_models/asqa_roberta_squad，原始数据仍指向 route_b/data/raw/ASQA.json。
