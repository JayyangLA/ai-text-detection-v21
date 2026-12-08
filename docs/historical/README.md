# B2.1：修复后的检索 × 审稿实验

原 B2.0 保留在 `../route_b2`，本目录是独立的新实验。先看 `RESULTS_ZH.md` 和 `FIXES_ZH.md`。D=直接写，R=BM25 后写，M=D 初稿审稿改写，RM=R 初稿审稿改写。

已完成 20 道开发题、100 人类校准题、100 新测试题，两个正式 seed。测试题排除了 B1/B2.0 使用过的整个近重复组。800 AI 答案与 100 人类答案构成 900 行正式 JSONL。共有 1,320 次真实阶段调用，三个本地检测器，原方向和开发定向结果分别保留。GPT-2 likelihood 是辅助分数，不是第四种独立方法。

## 最常用的操作

从工作区根目录运行，或把下列相对路径改成实际位置。复核现有结果不需要 API，也不需要大模型权重：

```powershell
python -B -m unittest discover -s route_b21/tests -v
python -B route_b21/analysis.py evaluate
python -B route_b21/verify.py
python -B route_b21/verify_resume.py
```

`verify.py` 只需 GPT-2 tokenizer；复核包已包含其小文件。`analysis.py evaluate` 重算统计但不重新推理。`verify_resume.py` 禁止 HTTP，检查真实缓存输出一致性。`environment.json` 记录实际库版本。复核代码依赖 `route_b/core.py` 和 `harness_demo/retriever.py`，解压时保留目录结构。

## 人工评分与材料更新

打开 `quality_review/blind_review.html`，先读同目录 `RUBRIC_ZH.md`。40 题 × 四份匿名答案，共 160 条。可以分批保存进度。评分前不要打开 `build/quality_mapping_private.json` 或单题流程示例。

导出的真实评分文件另存，勿覆盖原始模板。然后运行：

```powershell
python -B route_b21/quality.py summarize --reviews '你的 completed_reviews.jsonl 路径'
python -B route_b21/build_materials.py
```

汇总会检查题目、答案、证据、评分类型和依据，按同题配对比较，缺失、不确定与有效分母单列。报告/PPT 消费真实汇总，不会自动假设质量提高。`rebuild.ps1` 可重算统计、验证、编译报告、更新 PPT 和打包；它需要本机 TeX Live 和随 Codex 安装的 Artifact Tool，参数见脚本。仅更新材料没有生成 API 调用。完成后仍应检查排版并实际计时。

## 重新推理或重新生成

本轮权重不放进 ZIP。`restore_models.py` 按已归档哈希下载固定文件，可按 `--family gpt2`、`roberta`、`desklib` 分别恢复。GPT-2 在 `route_a/models/gpt2`，RoBERTa 在用户 Hugging Face 缓存的固定 snapshot，Desklib 在 `route_b21/models/desklib`。为避免改变冻结的签名，推理脚本保留这些固定位置。

```powershell
python -B route_b21/restore_models.py --family desklib
python -B route_b21/detectors.py preflight
python -B route_b21/detectors.py score
```

已有完整分数时 scorer 复用缓存。真正重推应在解压副本中移走 `results/scores.jsonl`、对应 manifest 和 `build/detection_cache`，保留开发关卡；不要删除唯一的原始结果。实际库、权重、设备改变时签名可能不同，不能混用新旧分数。

生成脚本 `run_generation.ps1` 使用已配置的 `DASHSCOPE_API_KEY`，不打印密钥。先 dev，再 `detectors.py preflight`，最后 test。正式调用前要求开发关卡和检测规则已经冻结。现在缓存完整，直接复核无需再次付费；新提示、新问题或新模型请另建实验目录，不能回写已冻结 manifest。

## 文件说明

- `PROTOCOL.md`、`config.json`：生成前冻结的设计。
- `review_tools.py`：程序计数、JSON/原文引用/反馈预算校验。
- `data/`：真实题目、固定语料、BM25 结果和数据审计。
- `runs/`、`results/api_calls.jsonl`：实际请求、响应、父步骤、返回模型、结束原因、token 和成本。
- `development/detector_gate.json`：正式生成前确定的方向与阈值。
- `results/scores.jsonl`：1,100 条开发/校准/测试文本的原分数及实际观察前缀。
- `results/metrics.json`：全部检测规则、两个 seed、两个长度视图、配对区间和 Wilson 区间。
- `results/final_results.jsonl`：900 条正式测试文本及预测，不重复计人类答案。
- `results/stage_diagnostics.json`：逐阶段完成情况和拒绝反馈统计。
- `output/`：统一版本的报告、PPT、讲稿、JSONL 和三个 ZIP。

## 解释范围

新结果显示不同检测器反应方向不同。Desklib 主视图 AUROC 从 D 的 0.9807 降到 RM 的 0.8986，依然有较强区分能力。等长度输入下，RM−R 区间跨零，不能把该项差异说成对长度处理稳健。旧检测器反向后的指标提高，不能据此说所有检测器都更难检测。

没有等调用量的单角色对照，因此只比较整个工作流，不宣称角色分工本身更优。人工质量评分尚待本人完成；结构检查、别名覆盖和 detector 分数都不等于事实正确。录像、视频链接、课程表单和实际提交仍需本人完成。

数据出处为 ASQA 和 ALCE，具体来源和固定版本见 `report/references.bib`、`data/audit.json`。复核包为课程复核用途，未执行公共上传。
