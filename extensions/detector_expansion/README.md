# RADAR / SuperAnnotate：独立检测扩展

2026-11-15 已完成。复用 B2.1 的800份AI测试答案、100份人类测试参考、100份独立人类校准文本和100份开发文本。未新增生成调用，未修改原检测器与冻结结果，未修改 PPT。

**结果：SuperAnnotate 支持 M 相对 D 的退化趋势；RADAR 主评价中漏检增加尚不明确。结果不支持“M 比 R 干扰更强”。**

## 入口

- [R 与 M：漏检率的直接配对比较](deliverables/R_vs_M_漏检比较.md)（2026-11-15；两个检测器均为R比M漏检更多）
- [M 相对 D：PPT准确表述与双语讲稿](deliverables/M_vs_D_PPT表述.md)（2026-11-15；仅文案，未改PPT）
- [中文结果分析：四组指标、配对区间及结论](deliverables/结果分析.md)
- [机器可读汇总](results/summary.json)
- [四组 AUROC/TPR/FNR/FPR 与区间 CSV](results/condition_metrics.csv)
- [七种配对差值与区间 CSV](results/paired_contrasts.csv)
- [独立官方推理与 AUROC 核验](results/independent_verification.json)
- [原文件保护与统计核验](results/verification.json)
- [推理前固定的协议](protocol.json)、[模型版本与哈希](model_manifest.json)、[冻结阈值](results/rules.json)

## 组织与边界

- `source/`：下载、评分、分析和独立核验脚本；`source/upstream/` 保存已审阅的官方源码及其哈希来源。
- `results/`：每个检测器的逐文本三视图分数、逐块实际输入与 logits、环境、阈值、bootstrap索引和样本、汇总与校验。
- `deliverables/`：面向阅读的中文分析。
- `cache/`：隔离的预处理依赖、NLTK分句资源、可恢复推理缓存。没有修改系统或现有conda环境的安装包。
- 模型唯一保存于 `route_b21/models/detector_expansion/`，不复制进入交付目录；两套FP32权重共约2.84GB。
- 原数据、原 `scores.jsonl` / `metrics.json` / manifest / detector_gate 与原代码保持原样。记录并核对43份原文件及v11 PPT/讲稿的哈希。

## 固定评价方法

1. RADAR `TrustSafeAI/RADAR-Vicuna-7B@4ff1f23a69a36aa1df47b0933be6279f1b896c9b`，官方第0类概率为AI。
2. SuperAnnotate `SuperAnnotate/ai-detector@74b2b8580915c202607c09f64f8170eaa87a6a14`，官方单logit sigmoid为AI；完整复用v1.1.0预处理与CLS分类头。没有额外下载基座权重，基座仅提供结构config，全部参数由官方微调checkpoint严格加载。
3. 完整答案 `native_full` 为原生输入评价；`primary` 与 `matched` 复用旧归档实际前缀，作为受控比较与输入敏感性。所有现有答案原生token长度不超过161，均只有一个chunk、没有原生512token截断。
4. 两条阈值规则分开：RADAR原生两类argmax对应 `p_AI>0.5`；SuperAnnotate按预定研究映射将官方“生成/可能生成”两档合并报警，即 `p_AI>0.7`，五档另存。另用每视图100人类校准文本的第96顺序统计量固定目标5%FPR阈值。均不反转分数方向。
5. AUROC按seed计算后平均；TPR/FNR同样按seed汇总。2000次按题块配对bootstrap保留共享人类、两seed、四条件，输出绝对指标和R−D、M−D、RM−R、RM−M、M−R、RM−D、交互作用的95%区间。FNR=1−TPR，非独立证据。另存七对比Bonferroni敏感性区间。
6. 固定阈值的区间不包含重新抽取校准集的额外不确定性。所有区间为事后探索性分析，不以预期趋势筛选检测器或输入视图。

## 本机实测

使用现有 `F:/Anaconda/envs/nlp/python.exe`（PyTorch2.4.1、Transformers4.44.2、NumPy1.26.4），新增小型依赖放在扩展cache中。RTX3050 Laptop 4GB，FP32、batch1、不量化、关闭TF32，顺序载入两个模型。各1100文本×3视图，通过完全相同token输入复用，分别运行1901次前向；RADAR评分约70.6秒、SuperAnnotate约72.1秒（不含下载和环境准备）。峰值GPU已分配约1.44GB。实际环境与精确字节数见 `results/environment.json` 和各 `*_score_manifest.json`。

独立使用官方AutoModel/分类头与AutoTokenizer抽检，每种45个输入，概率误差均为0；独立平均秩实现核对96个新增AUROC与48个原实验AUROC；48个向量化bootstrap结果对照显式重采样通过。全部100题配对完整。

## 复现

在项目根目录执行。已完成结果会按签名复用，不覆盖不兼容缓存：

```powershell
$detectorPython = 'F:/Anaconda/envs/nlp/python.exe'
& $detectorPython route_b21/extensions/detector_expansion/source/prepare.py
& $detectorPython route_b21/extensions/detector_expansion/source/run.py freeze
& $detectorPython route_b21/extensions/detector_expansion/source/run.py score
& $detectorPython route_b21/extensions/detector_expansion/source/analyze.py
& $detectorPython route_b21/extensions/detector_expansion/source/verify.py
```

`prepare.py` 在已有manifest时仅核验本地固定文件；首次运行才联网下载。若新机器缺少预处理依赖，安装到本扩展cache，不能覆盖现有conda环境：

```powershell
& $detectorPython -m pip install --target route_b21/extensions/detector_expansion/cache/python_deps Markdown==3.7 beautifulsoup4==4.12.3 nltk==3.9.1
```

官方分句数据位于 `cache/nltk_data/tokenizers/punkt_tab/english/`。修改协议、评分实现、模型或环境后必须建立新的扩展版本，不能绕过旧缓存的签名核对。
