# B2.1：官方 ASQA 自动质量评价

当前状态：**800/800 份既有答案全部完成自动评价；没有重新生成；未进行人工评价。**

按 2026-10-28 的决定，以自动评价替代本轮可选人工盲评，交付材料于 2026-10-29 完成。原始 B2.1 实验及旧版交付不覆盖；原计划保留在旧协议中，新决定见 [补充方案](PROTOCOL_ADDENDUM.md)。

## 当前入口

所有 PPT/report 版本与背景草图已集中至 [output/README.md](../../output/README.md)，2026-11-13 迁移记录见该目录 `_admin/20261113_layout/`。

- [中文结果与解释](deliverables/B21_ASQA自动评价分析.md)
- [ACL 报告 v02](../../output/report/v02/deliverables/B21_Report_ASQA_v02.pdf)
- [PPT v10，白蓝主题、项目封面与可编辑场景插画，15 页](../../output/ppt/v10/deliverables/B21_Presentation_ASQA_v10.pptx)
- [英文讲稿与逐段中文翻译 v10](../../output/ppt/v10/deliverables/B21_英文讲稿与中文翻译_v10.md)
- [机器可读汇总](results/summary.json)
- [独立核验结果](results/verification.json)

R 的 QA-EM/QA-F1/ROUGE/DR 点估计最高，但全部列示 QA-EM 与 QA-F1 配对区间均跨 0。审稿没有显示明确质量收益；不能声称“更难检测且质量不下降”。自动指标反映参考信息覆盖，不是逐句事实核查。

## 目录

- `source/`：下载、评价、核验与报告构建脚本；`vendor/` 为未改动的官方源码，保留许可证头。
- `results/`：800 条逐答案分数、2,936 个逐子问题预测、8 组官方评分、配对区间和哈希。
- `../../output/report/v02/source/`、`deliverables/`：匹配的 LaTeX 源码与 PDF；使用既有 ACL 格式。
- `../../output/ppt/v03/source/`、`deliverables/`：2026-11-12 按评分建议修订的当前 PPT 与双语讲稿；补充相关研究、共享草稿流程、零线区间图与真实案例，全部背景为纯白。旧版本保留在 output/ppt 的对应版本目录，检测图数据与原始 Excel 工作簿保留。
- `cache/`：隔离的评分依赖、NLTK、断点 logits、构建日志和预览；不作为课程提交内容。
- 大模型只存工作区 `shared_models/asqa_roberta_squad`；原始 ASQA 位于 `route_b/data/raw/ASQA.json`，原始回答位于 `route_b21/results/test_generations.jsonl`。

## 评价复现

在工作区根目录使用既有 `F:/Anaconda/envs/harness/python.exe`。本轮环境是 Python 3.11.17、torch 2.14.1+cu126、Transformers 5.19.0，完整版本见 `results/run_manifest.json`。GPU 非必需，CPU 也可运行，但更慢。

```powershell
& 'F:/Anaconda/envs/harness/python.exe' -B route_b21/extensions/asqa_auto/source/evaluate.py
& 'F:/Anaconda/envs/harness/python.exe' -B route_b21/extensions/asqa_auto/source/test_adapter.py
& 'C:/Users/gjy/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B route_b21/extensions/asqa_auto/source/verify.py
```

评价阶段离线运行；不会读取 API 密钥或调用生成服务。缓存键绑定答案、模型、tokenizer、适配器与环境；完整匹配后复用 logits。脚本先核验 800 条完整配对和文本哈希，不允许缺失条件或失败回答混入。

首次在新机器准备依赖与官方资源（需要网络）：

```powershell
& 'F:/Anaconda/envs/harness/python.exe' -B route_b21/extensions/asqa_auto/source/download_assets.py
& 'F:/Anaconda/envs/harness/python.exe' -m pip install --target route_b21/extensions/asqa_auto/cache/python_deps --no-deps nltk==3.9.2 rouge-score==0.1.2 absl-py==2.3.1
& 'F:/Anaconda/envs/harness/python.exe' -B route_b21/extensions/asqa_auto/source/prepare_nltk.py
```

基础环境还须提供 NumPy、torch、Transformers、requests、tqdm、regex、click、joblib、six。官方权重约 1.42 GB，下载校验 GCS 对象代次和 MD5，并记录 SHA-256。NLTK `punkt`/`punkt_tab` 下载到本地缓存；原 scorer 导入时的 `nltk.download('punkt')` 仅在已确认本地资源后被临时屏蔽，其评分函数未修改。

ASQA 源码 commit：`5e94f7eebadda87651f57c4c1856247b3bf00756`。HF QA 后处理来自 v4.17.0 原文件；现代推理适配器保留官方参数，不宣称与未固定历史运行环境逐位相同。所有来源、对象代次和哈希见 `source/assets.json`。

## 更新材料

`source/build_report.py` 从实际 summary 生成中文分析与报告源文件，然后在 `../../output/report/v02/source` 用 pdflatex、bibtex、pdflatex 两次编译。将 PDF 复制到同版本 deliverables；临时 TeX 产物放入 cache。

`../../output/ppt/v02/source/build.mjs` 使用已安装的第一方 artifact-tool 导入原版并编辑，随后校验和渲染所有页。`preserve_charts.py` 原样恢复导入导出时丢失的旧图表 workbook 关系，既不改图表数据，也不新建替代数据。最终器禁止覆盖已存在的最终文件；再次修改应另存后续版本。Windows 沙箱不支持其硬链接步骤时，需要允许本地构建进程完成文件写入。

v03 的源码在 `../../output/ppt/v03/source/build.mjs`，修改说明见同版本 `CHANGELOG.md`。PPT 结构与逐页渲染检查见 `cache/presentation_v03/`；在 Windows 禁止硬链接的沙箱中，仅对最后的文件发布步骤使用排他复制，保留全部校验和禁止覆盖规则。主讲英文约 710 词，目标 6 分钟，需本人排练确认；未在原生 PowerPoint 中打开测试。

2026-11-13 PPT v05：四张背景图已嵌入，后半主讲按单个比较重排，详细数表与诊断保留在隐藏备用页。当前源码与说明见 `../../output/ppt/v05/`；原始实验和报告 v02 未修改。
