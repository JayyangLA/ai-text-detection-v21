# v21 五检测器提交 JSONL（v03）

[submission_final_results.jsonl](results/submission_final_results.jsonl) 包含900条正式测试记录（800 AI＋100 human），其中 `label=1` 的800条为 AI 答案。UTF-8，一行一个JSON对象。`sample_id` 唯一，`task_id`/`condition`/`seed` 对齐实验身份，`final_text` 是完整回答，`text_sha256` 校验原文。每条记录保留v02原身份、题目、回答和生成元数据。

## 主结果：detectors

五个键：`fast_gpt2`、`roberta`、`desklib`、`radar`、`superannotate`。全部取已归档的primary视图，即相同GPT-2解码前缀（最多128 token）；各检测器仍按其官方处理方式编码或预处理。`submitted_text_sha256` 核验送入检测流程的原文前缀；RADAR/SA的processed_text与input_chunks保留实际预处理和模型输入。该视图的输入文本在顶层detector_observed_text。

每个检测器：`score` 原方向分数；`threshold` 对应阈值；`prediction`=int(score>threshold)，1表示报警为AI；`operator` 为 `>`；`prediction_rule` 说明规则。共同使用独立100个人类校准文本确定的目标5%FPR阈值；目标不保证测试集恰好5%。

- Fast-GPT2、RoBERTa、Desklib的score/threshold/prediction与原正式文件相同。前两者原方向在开发集出现失配，因此其 `development_oriented` 单独保存sign、定向score、threshold和prediction；只在开发集D组确定方向，不用测试集选择方向。Desklib同样保留该字段，sign=+1。
- RADAR与SuperAnnotate的score均为官方AI概率，不反转方向。顶层threshold使用该视图human_calibrated_5pct规则；`native_alert` 另存原生报警映射阈值及prediction（RADAR>0.5；SA>0.7）。SA的五档类别另见native_category。不能把原生规则与人类校准规则的预测混为同一指标。

## 其他视图与辅助分数

`additional_detector_views.matched` 为等长度前缀视图，含五者；`additional_detector_views.native_full` 仅含RADAR/SA，它们实际对完整答案运行过推理。旧三者没有完整答案检测结果，因此不填充或推测。

`auxiliary_scores.likelihood_gpt2` 和 `development_oriented_likelihood_gpt2` 保留原辅助分数与对应阈值预测；它们不是新增独立检测器。原文件中的calibrated_*键已分层保存到对应development_oriented字段，并非额外模型。

## 来源与复核

原三者取results/scores.jsonl、development/detector_gate.json与原results/final_results.jsonl；RADAR/SA取extensions/detector_expansion/results/*_scores.jsonl及rules.json。合并按sample_id做精确一一连接，核对task_id、split、condition、seed、label，以及完整回答和primary/matched输入哈希。发现重复、缺失、错配、非有限分数立即失败。

原始结果与manifest保持不动。派生文件为results/submission_final_results.jsonl及submission_ai_test_outputs.jsonl；统一入口run.py export-results可重建，run.py verify可离线核对。所有分数来自已有运行，没有新推理或API调用。
