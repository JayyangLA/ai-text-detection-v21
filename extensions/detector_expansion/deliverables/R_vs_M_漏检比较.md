# R 与 M：哪一种更容易漏检？

2026-11-15。仅复用已有分数做直接配对分析，未运行新检测推理、未修改PPT。

**当前共同输入及固定人类校准阈值下，R 比 M 更容易被 Desklib 和 SuperAnnotate 漏检。**

| 检测器 | D漏检率 | R漏检率 | M漏检率 | R−D | M−D | R−M及95%配对区间 |
|---|---:|---:|---:|---:|---:|---|
| desklib | 6.5% | 24.0% | 11.5% | +17.5pp | +5.0pp | +12.5pp [5.0, 20.5] |
| superannotate | 8.5% | 28.0% | 12.5% | +19.5pp | +4.0pp | +15.5pp [6.0, 24.5] |

同一检测器内，(FNR_R−FNR_D)−(FNR_M−FNR_D)=FNR_R−FNR_M。该恒等式给出点估计比较；区间必须从同题配对重采样的直接差值计算，不能相减两个区间端点，不能只比较两项是否各自显著。

使用primary归档GPT2最多128token前缀，再经各检测器自身处理；两个检测器方向均为官方AI-positive；各自使用独立100人类校准集固定阈值，四条件共用。测试实际FPR：Desklib8%，SuperAnnotate7%。

这是固定操作点的漏检率比较。AUROC衡量整体排序：Desklib的R−M为−4.36pp，95%区间[−7.66,−1.27]；SuperAnnotate的R−M为−2.845pp，区间[−6.2751,+0.7455]。因此后者的AUROC差异尚不明确，但固定阈值下的漏检差异已有证据；两项指标回答不同问题。

R−M漏检差值的七对比Bonferroni敏感性区间也在零以上：Desklib[+2.0,+23.5]pp；SuperAnnotate[+3.5,+28.8607]pp。这是各检测器/视图/规则/指标内七对比的敏感性分析，不是全部历史分析的统一校正。

## 可用于PPT的表述

在本次 ASQA 实验及固定检测规则下，检索流程 R 和审稿流程 M 相比直接生成 D 都提高了 Desklib 与 SuperAnnotate 的漏检率；直接配对比较进一步显示，R 的漏检率分别比 M 高12.5和15.5个百分点。

Under our ASQA settings and fixed detection rules, both retrieval and review increased missed detections relative to direct generation. Retrieval produced higher missed-detection rates than review in Desklib and SuperAnnotate, by 12.5 and 15.5 percentage points, respectively.

结论限当前生成模型、任务、具体流程、输入与阈值；不将漏检率差解释为全部阈值或所有检测器的通用排序。
