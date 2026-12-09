# AI Text Detection v21 · 检索、审阅与文本检测

在 ASQA 上，Desklib 和 SuperAnnotate 对检索后生成的答案，比对审阅后改写的答案分别多漏检 **12.5** 和 **15.5 个百分点**。这两个检测器在审阅流程中加入检索后也漏检更多。先检索再加审阅时，两者的额外漏检增量区间均包含零。

## 实验设计

固定 ASQA 的 100 道测试题和生成器 Qwen3.6 Plus，每题用 seed 1729 和 2718 运行四种流程，共 800 份 AI 答案。每种流程使用同一组 100 份测试人类答案作为参照。

| 流程 | Writer 与 Reviewer 如何配合 |
| --- | --- |
| **D 直接写作** | Writer 根据问题起草，初稿作为最终答案。 |
| **R 检索后写作** | BM25 取前三段证据，Writer 根据问题和证据起草。 |
| **M 审阅后改写** | Reviewer 审阅 D 的同题同 seed 初稿，Writer 根据通过结构检查的反馈改写一轮。 |
| **RM 检索后审阅** | Reviewer 审阅 R 的同题同 seed 初稿，Writer 结合相同检索证据改写一轮。 |

## 分析方法

AUROC 衡量检测分数区分人类与 AI 答案的能力，FNR 衡量固定阈值下 AI 答案的漏检率，FPR 衡量测试人类答案的误报率。主结果使用每份答案开头至多 128 个 GPT-2 token。每个检测器用另 100 份独立人类答案校准阈值，目标校准 FPR 为 5%，随后四组共用该阈值。

Fast-GPT2、RoBERTa 沿用开发集冻结的反向评分规则。Desklib、RADAR 和 SuperAnnotate 沿用官方分数方向。RADAR 和 SuperAnnotate 是在同一批归档答案上的后续检测扩展。主结果取两个 seed 的指标平均值，配对差值按 100 个题块做 2,000 次 bootstrap，区间为逐项 95% 区间。

## 五检测器主结果

每个流程列为 **AUROC / FNR**。测试 FPR 单列，因同一检测器对四组使用相同的人类参照和阈值。

| 检测器 | D | R | M | RM | 测试 FPR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Desklib | 0.9807 / 6.5% | 0.9200 / 24.0% | 0.9636 / 11.5% | 0.8986 / 30.0% | 8.0% |
| SuperAnnotate | 0.9694 / 8.5% | 0.9229 / 28.0% | 0.9513 / 12.5% | 0.8996 / 33.0% | 7.0% |
| Fast-GPT2 | 0.6342 / 87.0% | 0.7305 / 73.5% | 0.7419 / 72.0% | 0.7907 / 60.5% | 6.0% |
| RoBERTa | 0.7871 / 59.0% | 0.8135 / 51.0% | 0.8445 / 45.0% | 0.8398 / 47.5% | 8.0% |
| RADAR | 0.4349 / 98.5% | 0.3891 / 98.0% | 0.4126 / 98.5% | 0.3862 / 97.5% | 4.0% |

## 主要结论

v21 最终演示第 11–17 页关注 Desklib 和 SuperAnnotate。下表按演示的三个直接比较列出漏检率变化，单位为百分点，方括号内为按题配对的 95% 区间。

| 对比 | Desklib ΔFNR | SuperAnnotate ΔFNR |
| --- | ---: | ---: |
| R − M | +12.5 [+5.0, +20.5] | +15.5 [+6.0, +24.5] |
| RM − M | +18.5 [+10.5, +26.0] | +20.5 [+12.0, +29.0] |
| RM − R | +6.0 [−0.5, +13.0] | +5.0 [−1.0, +11.0] |

以下图表来自最终版 PPT 第 11–15 页。主讲图展示 Desklib 和 SuperAnnotate，五个检测器的结果见上方主表。

**单独检索的漏检增幅大于单独审阅。** 相对 D，R 使两者的 FNR 增加 17.5 和 19.5 个百分点，M 增加 5.0 和 4.0 个百分点。直接比较 R 与 M，两者的 FNR 差值区间也都高于零。

![加入检索后，Desklib 和 SuperAnnotate 的 AUROC、FNR 变化](docs/results/d-to-r.png)

从 D 到 R，左图显示两者的 AUROC 都下降，右图显示漏检率由 6.5% 和 8.5% 分别升到 24.0% 和 28.0%。

![加入审阅后，Desklib 和 SuperAnnotate 的 AUROC、FNR 变化](docs/results/d-to-m.png)

从 D 到 M，两者的 AUROC 也下降，漏检率分别升到 11.5% 和 12.5%。两张图以同一组 D 结果为基线。

![检索相对审阅的漏检率增量，Desklib 为 12.5 个百分点，SuperAnnotate 为 15.5 个百分点](docs/results/r-vs-m.png)

直接比较 R 与 M，两者的漏检率分别高出 12.5 和 15.5 个百分点。对应的按题配对区间见上表。

**审阅流程加入检索后，漏检进一步增加。** 从 M 到 RM，两者的 FNR 变化区间均高于零，AUROC 分别下降 6.50 和 5.17 个百分点。

![加入检索后，两检测器的漏检率增量分别为 18.5 和 20.5 个百分点，95% 配对区间均高于零](docs/results/m-to-rm.png)

右图的两个配对区间都在零线右侧。左图显示，从 M 到 RM，两者的 AUROC 点估计都降至约 0.90。

**检索流程加入审阅后，额外漏检增量仍不明确。** 从 R 到 RM 时，两者的额外 FNR 变化区间均包含零。

![加入审阅后，两检测器的漏检率增量分别为 6.0 和 5.0 个百分点，95% 配对区间均包含零](docs/results/r-to-rm.png)

右图的两个点估计都在零线右侧，横线表示的 95% 配对区间都跨过零线。

**变化方向取决于检测器和评分规则。** 在开发集冻结的反向规则下，Fast-GPT2 和 RoBERTa 的 R、M 两组 AUROC 点估计都高于 D，FNR 点估计都低于 D。RADAR 的官方方向在四组 AUROC 都低于 0.5，校准后漏检率仍为 97.5%–98.5%。

主表及配对数值取自 v21 五检测器综合报告 v04 的统一结果归档。 [汇总结果](results/unified_results.json) · [900 条正式结果](results/submission_final_results.jsonl) · [结果字段](FINAL_RESULTS_SCHEMA.md)

## 核心实现

| 环节 | 入口 |
| --- | --- |
| ASQA 题目筛选、BM25 检索、四流程生成和结构化审阅 | [prepare.py](prepare.py) · [experiment.py](experiment.py) · [review_tools.py](review_tools.py) |
| Fast-GPT2、RoBERTa、Desklib 评分和统计 | [detectors.py](detectors.py) · [analysis.py](analysis.py) |
| RADAR 和 SuperAnnotate 权重准备、评分 | [prepare.py](extensions/detector_expansion/source/prepare.py) · [run.py](extensions/detector_expansion/source/run.py) |

在仓库根目录安装 [Python 依赖](requirements.txt)。已有分数可用 `python analysis.py evaluate` 汇总原三检测器指标，该命令会更新本地统计结果。原三检测器按 [模型恢复脚本](restore_models.py) 准备权重。检测扩展使用 CUDA，并通过 `python -m nltk.downloader punkt_tab` 准备 SuperAnnotate 分句资源。生成需要设置 `DASHSCOPE_API_KEY`。 [目录导航](WORKSPACE_PATHS.md)
