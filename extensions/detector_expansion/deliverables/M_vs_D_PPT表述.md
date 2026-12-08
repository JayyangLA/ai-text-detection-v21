# M 相对 D：PPT 表述建议

2026-11-15。仅整理文案，未修改 PPT。后续制作以 v11 为基线。

## 结论可以成立到什么程度

现有数据为“本实验的审稿式多角色流程 M，相比直接生成 D，在 Desklib 和 SuperAnnotate 上更容易被漏检”提供了探索性证据。主输入视图下，两者均呈现 AUROC 下降、TPR 下降、FNR 上升，M−D 的95%边际配对区间分别排除零。

这是同一批答案上的跨检测器一致性证据，不是两个独立实验，也不能推广为所有现有检测器均发生同样变化。M 是本实验的 Writer–Reviewer–Revision 工作流，结果描述整个流程，不单独识别多角色分工机制的因果作用。

两者均按官方分数方向评价。为共同输入比较，使用原实验 primary 输入（GPT-2最多128token的归档文本前缀，再经过各检测器自身处理），各自用独立100人类校准答案设定目标5%FPR阈值，同一检测器的D、M共用固定阈值。不是官方默认阈值部署结果。测试实际FPR分别为8%和7%。

## 幻灯片正文：英文

**Title**

Review increases missed detections in two evaluated detectors

**Comparison**

D: direct answer → M: the same draft reviewed and revised

**Evidence**

| Detector | AUROC: D → M | TPR: D → M | FNR: D → M | ΔFNR [95% paired CI] |
|---|---:|---:|---:|---:|
| Desklib | 0.9807 → 0.9636 | 93.5% → 88.5% | 6.5% → 11.5% | +5.0 pp [1.0, 9.0] |
| SuperAnnotate | 0.9694 → 0.9514 | 91.5% → 87.5% | 8.5% → 12.5% | +4.0 pp [0.5, 7.5] |

**Takeaway**

In this ASQA experiment, the review workflow reduced AUROC and increased missed detections in Desklib and SuperAnnotate under fixed detection rules.

**Visible context**

Primary prefixes; official score directions; human-calibrated cutoffs. Test FPR: 8% / 7%. Exploratory marginal 95% paired intervals.

## 幻灯片正文：中文对应

**标题**

审稿流程在两种受测检测器上提高了漏检率

**比较对象**

D：直接回答 → M：对同一初稿进行审稿与修订

**结论句**

在本次 ASQA 实验中，审稿流程 M 相比直接生成 D，降低了 Desklib 和 SuperAnnotate 的 AUROC，并在固定检测规则下提高了漏检率。

**可见条件说明**

主要输入前缀；官方分数方向；人类校准阈值。测试 FPR：8% / 7%。区间为探索性95%边际配对区间。

## 英文讲稿

The AUROC comparison showed that workflow changes affect detectors differently. We now focus on one question: does reviewing the same direct draft make the final answer more likely to be missed? Here, D is the direct answer, and M adds review and revision. We compare the same questions and keep each detector's score direction and cutoff fixed. For Desklib, the missed-detection rate rises from 6.5 to 11.5 percent. For SuperAnnotate, it rises from 8.5 to 12.5 percent. These are increases of five and four percentage points. Both marginal 95 percent paired intervals are above zero, and AUROC also decreases in both detectors. This provides exploratory evidence that this review workflow weakens detection in these two detectors under our ASQA settings. The intervals are not adjusted for the full set of comparisons; a more conservative adjustment leaves uncertainty in the SuperAnnotate missed-detection increase. The result concerns this specific workflow and these detection rules.

## 中文讲稿

前面的 AUROC 比较表明，生成流程变化对不同检测器的影响并不相同。现在聚焦一个问题：对同一份直接初稿进行审稿，是否会让最终答案更容易被漏检？这里 D 是直接回答，M 在其后加入审稿与修订。我们比较相同题目，并固定各检测器的分数方向和阈值。Desklib 的漏检率从6.5%升至11.5%，SuperAnnotate 从8.5%升至12.5%，分别增加5个和4个百分点。两者的95%边际配对区间都位于零以上，AUROC也同时下降。这为当前 ASQA 设置下，审稿流程削弱这两种检测器的检测表现提供了探索性证据。这些区间没有针对全部比较进行校正；更保守的校正后，SuperAnnotate 的漏检增幅仍有不确定性。结论对应本实验的具体流程和检测规则。

## 备用页／问答信息

### AUROC 差值

- Desklib：M−D = −1.705 AUROC百分点，95%配对区间[−3.1153, −0.5400]。
- SuperAnnotate：M−D = −1.810 AUROC百分点，95%配对区间[−3.2353, −0.6298]。
- TPR差值及区间是FNR差值取负后端点交换；TPR下降和FNR上升不是两项独立证据。

### 统计强度

2000次题块bootstrap，保留同题人类参考、两seed和全部条件。区间反映固定模型、方向和阈值下的题目构成波动，不包含校准阈值重估或不同生成模型的不确定性。

SuperAnnotate 主视图的M−D FNR增幅为+4pp，95%区间[+0.5,+7.5]pp；在原扩展每指标七对比的Bonferroni敏感性分析中，区间为[−0.9304,+9.0]pp，包含零。可以说95%探索性分析提供支持，不能说经过保守多重校正后已稳健确立。Desklib与SuperAnnotate各自的边际区间不构成两个检测器同时成立的联合95%置信声明。

### 输入敏感性

等长度前缀下，两者M−D仍保持AUROC下降和FNR上升，95%边际配对区间分别排除零。Desklib漏检增幅+8.5pp [2.5,15.0]；SuperAnnotate +7.0pp [2.5,12.0]。但Desklib复用primary阈值，SuperAnnotate扩展按该视图人类校准阈值评价；两者规则不完全一致。截取还改变保留内容，不能称为排除了长度的因果影响。

### 与上一条回复的数字差异

上一条回复主要展示完整答案和原生报警规则，SuperAnnotate为AUROC 0.9624→0.9446、FNR 3%→7%。本页为与Desklib共同输入比较，使用primary前缀和人类校准规则，SuperAnnotate为0.9694→0.9514、FNR8.5%→12.5%。两套数字对应不同输入/阈值，不能混用；完整结果仍保留。

### 推荐的概括

审稿式多角色生成可能降低部分检测器的检测表现；在本实验的 Desklib 与 SuperAnnotate 上，观察到相对于直接生成的漏检增加。

### 不应写成

- “Multi-Agent 文本普遍更容易逃过现有检测器”：适用范围超过当前数据。
- “AUROC下降证明多智能体机制具有反检测能力”：缺少机制识别与跨配置验证。
- “两种检测器独立证明结论”：它们使用同一批生成答案与人类参考。

## 数据来源

- 原 Desklib：`route_b21/results/metrics.json`，primary / calibrated_desklib / M-D。
- SuperAnnotate：[summary.json](../results/summary.json)，primary / human_calibrated_5pct / M-D。
- 原始扩展：[结果分析](结果分析.md)、[复现与核验](../README.md)。
