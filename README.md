# AI Text Detection v21 · ASQA 检索与审阅对照

AI Text Detection v21 原名 Route B21（B2.1）。项目基于 ASQA，比较直接写作、检索、审阅及其组合，用五个检测器评估生成文本。仓库以课程提交包 v03 为基础，从仓库根目录运行命令。 [工作区导航](WORKSPACE_PATHS.md)

## 提交

- 源码、必要共用依赖、数据和真实结果均收录于本仓库。
- Final Results：[submission_final_results.jsonl](results/submission_final_results.jsonl)，900行（800份AI最终回答＋100份人类参考）；只需模型输出时使用 [submission_ai_test_outputs.jsonl](results/submission_ai_test_outputs.jsonl)，800行。回答原文与身份字段保持不变，检测结果已整合为五个检测器。
- 包内提交文件为 `results/submission_final_results.jsonl` 与 `results/submission_ai_test_outputs.jsonl`。原始冻结结果仍保存在 `results/final_results.jsonl` 和 `results/test_generations.jsonl`，用于历史复核。`final_text` 是完整回答；`detector_observed_text` 是检测器实际输入；`sample_id` 对齐其他逐样本文件。

## 目录

`dependencies/shared/` 保存共用计算函数和BM25；`dependencies/data/` 保存原始ASQA、旧题索引和筛选所需检索池；`dependencies/models/gpt2/` 保存小型tokenizer；`dependencies/previous_run/` 仅保存历史预算核对输入；`dependencies/original_source/` 保存冻结源码原件，以核验原manifest。顶层没有其他路线目录。

`data/` 是B21的220题、9202段语料和检索快照；`results/`、`runs/`、`development/` 保留原始数据与结果，未修改任何测量值或历史manifest。`extensions/` 包含对相同答案的ASQA自动评价、RADAR/SuperAnnotate检测和R/M配对分析。其他新生成试跑不在本包中。

## 离线运行

先按 `requirements.txt` 准备Python环境；实际环境版本见 `environment.json`。在仓库根目录运行（也支持传入run.py的绝对路径，当前目录可以任意）：

```powershell
python run.py verify
```

该命令核验重定位后的源码哈希，执行15项单元测试、原独立检测统计核验、880份回答的阶段缓存重放、ASQA对齐与算术及新增检测器原文对齐检查。缓存重放明确禁止HTTP；不调用生成服务、不加载检测/QA模型。新核验记录写入 `build/verification/`，历史结果保持原样。

从已有分数重算检测统计（会更新本解压副本的metrics与final_results，请在另一个解压副本操作）：

```powershell
python run.py analyze
```

重建输入：`python run.py prepare`；它会更新本解压副本data。生成及模型恢复分别由 `run.py generate --help`、`run.py restore-models --help` 查看参数。新生成、真实检测推理与QA推理需要API配置或额外模型权重，未在本次迁移中执行。原冻结缓存与新路径源码拥有不同签名，完整新实验需在新副本运行，不应强行混合新旧manifest。

## 来源与修改

本包只改提交副本的路径和核验适配。`migration/file_map.csv` 记录原路径、包内路径与原SHA256；`migration/path_changes.patch` 展示路径修改。活动源码哈希与冻结源码哈希分别校验，未重写原实验manifest来掩盖源码变化。旧完整工作区的报告/PPT构建及核验脚本保存在original_source中，课程包不附幻灯片资产，不作为运行入口。

历史说明在 `docs/historical/`；其中旧路径、人工评分计划和材料入口按原文保留，以本README为当前操作说明。使用自动评价的决定见ASQA `PROTOCOL_ADDENDUM.md`；未进行人工评价。原数据来源、版本、许可证头与下载出处在data/audit.json及各扩展source/assets.json、protocol.json和源码快照中保留。权重和大下载缓存未附。

## 五检测器结果整合

每条提交记录的 `detectors` 恰含 Fast-GPT2、RoBERTa、Desklib、RADAR、SuperAnnotate。主结果均使用primary视图；分数方向、阈值和预测规则均显式保存。开发集定向版本在对应检测器的development_oriented字段中，GPT-2 likelihood单列auxiliary_scores，不作为第六个检测器。matched视图保留五者，native_full只保留实际运行过该视图的RADAR/SA两者。详见 [FINAL_RESULTS_SCHEMA.md](FINAL_RESULTS_SCHEMA.md)。

`python run.py export-results` 从归档分数重新合并提交JSONL；`python run.py verify` 还会核对合并文件的逐样本元数据、原文/输入哈希、原始分数、阈值、方向和预测，禁止缺失或重复ID。没有重新运行推理。
