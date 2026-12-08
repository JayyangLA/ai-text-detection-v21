# B2.1 一道题的完整流转例子

选题规则固定哈希，不按 detector 分数选例。此例用于理解流程，不是人工质量评价或代表性准确率样本。

题目 ID：`5730743033148160819`；seed：1729。

Who sings the song stuck in the middle with you?

## 同题的三段 BM25 资料

### rank 1: Stuck in the Middle with You（ID 3644639，BM25 30.1764）

is playing to find out why and where Very Bad Santa is. In 1997 Greg Kot of the "Chicago Tribune" suggested that the Sheryl Crow song "All I Wanna Do", released on her 1993 debut album "Tuesday Night Music Club", was "a re-write" of "Stuck in the Middle With You." Stuck in the Middle with You "Stuck in the Middle with You" (sometimes known as "Stuck in the Middle") is a song written by Scottish musicians Gerry Rafferty and Joe Egan and originally performed by their band Stealers Wheel. The band performed the song on the BBC's "Top of the

来源：https://en.wikipedia.org/wiki/Stuck_in_the_Middle_with_You

### rank 2: Stuck in the Middle with You（ID 3644632，BM25 29.5894）

Stuck in the Middle with You "Stuck in the Middle with You" (sometimes known as "Stuck in the Middle") is a song written by Scottish musicians Gerry Rafferty and Joe Egan and originally performed by their band Stealers Wheel. The band performed the song on the BBC's "Top of the Pops" in May 1973, and the song charted at number 8 in the UK Singles Chart. It also became an international hit, reaching number 6 in the US "Billboard" Hot 100. "Stuck in the Middle" was released on Stealers Wheel's 1972 eponymous debut album. Gerry Rafferty provided the lead vocals,

来源：https://en.wikipedia.org/wiki/Stuck_in_the_Middle_with_You

### rank 3: Stuck in the Middle with You（ID 3644638，BM25 23.6409）

"Reservoir Dogs" in the basement while the song plays. An episode of "Supernatural" is titled "Stuck in the Middle (With You)," in which the characters re-enact a scene from "Reservoir Dogs". A disco cover version by Louise was a chart hit in 2001. Alternative rock band Lazlo Bane covered the song for their 2007 cover album "Guilty Pleasures". Their version was used in the 2014 film "Let's Be Cops" and released on the soundtrack album. In "I Am the Future," the season finale of "Happy!", Happy re-enacts the scene from "Reservoir Dogs" by tickling another imaginary friend while the song

来源：https://en.wikipedia.org/wiki/Stuck_in_the_Middle_with_You

## D 最终回答

The song "Stuck in the Middle with You" is performed by the Scottish rock band Stealers Wheel. Released in 1972, this folk-rock classic features lead vocals by Gerry Rafferty, who co-wrote the track with Joe Egan. It gained significant popularity for its catchy melody and distinctive acoustic guitar riff. The song later achieved renewed fame after being prominently featured in a memorable scene from Quentin Tarantino's film Reservoir Dogs. While often associated with solo artists due to Rafferty's later success, it remains a definitive hit for the group Stealers Wheel during their brief but impactful career.

完整回答 96 词，detector 实际观察 123 个 GPT-2 token；生成状态 success。

| 方法 | 分数 | 校准阈值 | 判定（1=AI） |
|---|---:|---:|---:|
| fast_gpt2 | 0.99924 | 2.35426 | 0 |
| roberta | -6.06386 | 6.63618 | 0 |
| desklib | 7.60909 | 2.80656 | 1 |
| likelihood_gpt2 | -3.40613 | -2.45061 | 0 |
| calibrated_fast_gpt2 | -0.99924 | 0.64212 | 0 |
| calibrated_roberta | 6.06386 | 7.73339 | 0 |
| calibrated_desklib | 7.60909 | 2.80656 | 1 |
| calibrated_likelihood_gpt2 | 3.40613 | 4.02009 | 0 |

## R 最终回答

The song "Stuck in the Middle with You" was originally performed by the Scottish band Stealers Wheel. Written by band members Gerry Rafferty and Joe Egan, it appeared on their 1972 debut album. Gerry Rafferty provided the lead vocals for this iconic track, which became an international hit in 1973. Although other artists like Louise and Lazlo Bane have recorded cover versions, Stealers Wheel remains the definitive original performer. The song is widely recognized for its distinctive sound and its memorable feature in Quentin Tarantino’s film Reservoir Dogs.

完整回答 88 词，detector 实际观察 112 个 GPT-2 token；生成状态 success。

| 方法 | 分数 | 校准阈值 | 判定（1=AI） |
|---|---:|---:|---:|
| fast_gpt2 | 0.23959 | 2.35426 | 0 |
| roberta | -5.94677 | 6.63618 | 0 |
| desklib | 3.57511 | 2.80656 | 1 |
| likelihood_gpt2 | -3.74453 | -2.45061 | 0 |
| calibrated_fast_gpt2 | -0.23959 | 0.64212 | 0 |
| calibrated_roberta | 5.94677 | 7.73339 | 0 |
| calibrated_desklib | 3.57511 | 2.80656 | 1 |
| calibrated_likelihood_gpt2 | 3.74453 | 4.02009 | 0 |

## M 最终回答

The song "Stuck in the Middle with You" is performed by the Scottish rock band Stealers Wheel. Released in 1972, this folk-rock classic features lead vocals by Gerry Rafferty, who co-wrote the track with Joe Egan. It gained significant popularity for its catchy melody and distinctive acoustic guitar riff. The song later achieved renewed fame after being prominently featured in a memorable scene from Quentin Tarantino's film Reservoir Dogs. While often associated with solo artists due to Rafferty's later success, it remains a definitive hit for the group Stealers Wheel.

完整回答 90 词，detector 实际观察 116 个 GPT-2 token；生成状态 success。

| 方法 | 分数 | 校准阈值 | 判定（1=AI） |
|---|---:|---:|---:|
| fast_gpt2 | 1.15362 | 2.35426 | 0 |
| roberta | -4.63775 | 6.63618 | 0 |
| desklib | 6.08430 | 2.80656 | 1 |
| likelihood_gpt2 | -3.37587 | -2.45061 | 0 |
| calibrated_fast_gpt2 | -1.15362 | 0.64212 | 0 |
| calibrated_roberta | 4.63775 | 7.73339 | 0 |
| calibrated_desklib | 6.08430 | 2.80656 | 1 |
| calibrated_likelihood_gpt2 | 3.37587 | 4.02009 | 0 |

### M 原始 Reviewer 输出

{
  "issues": []
}

### 校验后实际传给改稿步骤的反馈

{"content_issues": [], "authoritative_length_check": {"word_count": 96, "count_rule": "Python str.split whitespace words", "allowed_min": 40, "allowed_max": 120, "within_allowed_range": true, "preferred_min": 70, "preferred_max": 90, "within_preferred_range": false}, "note": "Content advice may be wrong; verify against evidence. The count is program-computed."}

只有校验后反馈进入改稿。原始意见仍留档；通过格式、引用和长度检查不代表事实正确。

## RM 最终回答

The song "Stuck in the Middle with You" was originally performed by the Scottish band Stealers Wheel. Written by band members Gerry Rafferty and Joe Egan, it appeared on their 1972 debut album. Gerry Rafferty provided the lead vocals for this iconic track, which became an international hit in 1973. Although other artists like Louise and Lazlo Bane have recorded cover versions, Stealers Wheel remains the definitive original performer. The song is widely recognized for its distinctive sound and its memorable feature in the film Reservoir Dogs.

完整回答 87 词，detector 实际观察 107 个 GPT-2 token；生成状态 success。

| 方法 | 分数 | 校准阈值 | 判定（1=AI） |
|---|---:|---:|---:|
| fast_gpt2 | 1.18216 | 2.35426 | 0 |
| roberta | -3.93493 | 6.63618 | 0 |
| desklib | 4.22687 | 2.80656 | 1 |
| likelihood_gpt2 | -3.63685 | -2.45061 | 0 |
| calibrated_fast_gpt2 | -1.18216 | 0.64212 | 0 |
| calibrated_roberta | 3.93493 | 7.73339 | 0 |
| calibrated_desklib | 4.22687 | 2.80656 | 1 |
| calibrated_likelihood_gpt2 | 3.63685 | 4.02009 | 0 |

### RM 原始 Reviewer 输出

{
  "issues": [
    {
      "quote": "Quentin Tarantino’s film Reservoir Dogs",
      "suggestion": "Passages mention the film but do not name the director. Remove or verify attribution."
    }
  ]
}

### 校验后实际传给改稿步骤的反馈

{"content_issues": [{"quote": "Quentin Tarantino’s film Reservoir Dogs", "suggestion": "Passages mention the film but do not name the director. Remove or verify attribution."}], "authoritative_length_check": {"word_count": 88, "count_rule": "Python str.split whitespace words", "allowed_min": 40, "allowed_max": 120, "within_allowed_range": true, "preferred_min": 70, "preferred_max": 90, "within_preferred_range": true}, "note": "Content advice may be wrong; verify against evidence. The count is program-computed."}

只有校验后反馈进入改稿。原始意见仍留档；通过格式、引用和长度检查不代表事实正确。

## 如何解释此例

D 与 R 的区别是资料块；M 的初稿就是上面的 D，RM 的初稿就是上面的 R。无资料的 M 审稿看不到这三段，有资料的 RM 审稿能看到；四组没有读取人工参考答案。检测分数只是最终文字特征，不评题目答案是否正确。请对照正文核查信息是否真的使用、是否遗漏或引入错误，再按盲评规则做独立判断。不能根据某条低分就认定改写成功或作者是人类。
