"""Direct paired R-minus-M missed-detection contrasts, with original Desklib scores."""
from run import *

def main():
    p=protocol();assert original_hashes()==p['original_sha256']
    old=read(BASE/'results/metrics.json');new=read(RESULT/'summary.json')
    archived=read(BASE/'extensions/rag_review_compare/results/summary.json')
    raw=rows(BASE/'results/scores.jsonl')
    idx=np.load(RESULT/'bootstrap_indices.npz')['indices'];assert idx.shape==(2000,100)
    item=next(o for o in old['comparisons'] if o['view']=='primary' and o['detector']=='calibrated_desklib')
    ids=item['test_task_ids'];cut=item['threshold']
    by={(r['task_id'],r['condition'],r['seed']):r for r in raw if r['split']=='test'}
    r=np.array([[by[t,'R',seed]['views']['primary']['scores']['desklib'] for seed in SEEDS] for t in ids])
    m=np.array([[by[t,'M',seed]['views']['primary']['scores']['desklib'] for seed in SEEDS] for t in ids])
    perquestion=((r<=cut).astype(float)-(m<=cut).astype(float)).mean(axis=1)
    draws=perquestion[idx].mean(axis=1)
    auc=next(o for o in archived['comparisons'] if o['view']=='primary' and o['detector']=='desklib')
    output=[]
    output.append({'detector':'desklib','view':'primary','rule':'fixed_official_direction_human_calibrated',
      'conditions':{c:{'auroc':item['mean_over_seeds'][c]['auroc'],'tpr':item['mean_over_seeds'][c]['tpr'],
                       'fnr':1-item['mean_over_seeds'][c]['tpr'],'fpr':item['mean_over_seeds'][c]['fpr']} for c in ['D','R','M']},
      'R_minus_M_fnr':{'estimate':float(perquestion.mean()),'ci95':np.quantile(draws,[.025,.975]).tolist(),
                      'ci99_2857_bonferroni_7_contrasts':np.quantile(draws,[.05/14,1-.05/14]).tolist()},
      'R_minus_M_auroc':{'estimate':auc['R_minus_M'],'ci95':auc['ci95']}})
    item=next(o for o in new['comparisons'] if o['view']=='primary' and o['detector']=='superannotate' and o['rule']=='human_calibrated_5pct')
    def negate(entry):
        return {'estimate':-entry['estimate'],'ci95':[-entry['ci95'][1],-entry['ci95'][0]],
          'ci99_2857_bonferroni_7_contrasts':[-entry['ci99_2857_bonferroni_7_contrasts'][1],-entry['ci99_2857_bonferroni_7_contrasts'][0]]}
    output.append({'detector':'superannotate','view':'primary','rule':'fixed_official_direction_human_calibrated',
      'conditions':{c:{k:item['conditions'][c][k]['estimate'] for k in ['auroc','tpr','fnr','fpr']} for c in ['D','R','M']},
      'R_minus_M_fnr':negate(item['contrasts']['M-R']['fnr']),
      'R_minus_M_auroc':negate(item['contrasts']['M-R']['auroc'])})
    for o in output:
        g=o['conditions'];assert abs(o['R_minus_M_fnr']['estimate']-(g['R']['fnr']-g['M']['fnr']))<1e-12
    assert original_hashes()==p['original_sha256']
    result={'created_utc':now(),'comparison':'R minus M; positive FNR difference means R is missed more often',
      'bootstrap':'2000 shared question-block draws, fixed cutoffs, mean of two seeds; marginal exploratory intervals',
      'original_files_unchanged':True,'comparisons':output}
    write(RESULT/'R_M_missed_detection_comparison.json',result)
    lines=['# R 与 M：哪一种更容易漏检？','',
      '2026-11-15。仅复用已有分数做直接配对分析，未运行新检测推理、未修改PPT。',
      '', '**当前共同输入及固定人类校准阈值下，R 比 M 更容易被 Desklib 和 SuperAnnotate 漏检。**',
      '', '| 检测器 | D漏检率 | R漏检率 | M漏检率 | R−D | M−D | R−M及95%配对区间 |',
      '|---|---:|---:|---:|---:|---:|---|']
    for o in output:
        g=o['conditions'];d,r,m=[g[c]['fnr'] for c in ['D','R','M']];e=o['R_minus_M_fnr']
        lines.append(f"| {o['detector']} | {d*100:.1f}% | {r*100:.1f}% | {m*100:.1f}% | +{(r-d)*100:.1f}pp | +{(m-d)*100:.1f}pp | +{e['estimate']*100:.1f}pp [{e['ci95'][0]*100:.1f}, {e['ci95'][1]*100:.1f}] |")
    lines += ['', '同一检测器内，(FNR_R−FNR_D)−(FNR_M−FNR_D)=FNR_R−FNR_M。该恒等式给出点估计比较；区间必须从同题配对重采样的直接差值计算，不能相减两个区间端点，不能只比较两项是否各自显著。',
      '', '使用primary归档GPT2最多128token前缀，再经各检测器自身处理；两个检测器方向均为官方AI-positive；各自使用独立100人类校准集固定阈值，四条件共用。测试实际FPR：Desklib8%，SuperAnnotate7%。',
      '', '这是固定操作点的漏检率比较。AUROC衡量整体排序：Desklib的R−M为−4.36pp，95%区间[−7.66,−1.27]；SuperAnnotate的R−M为−2.845pp，区间[−6.2751,+0.7455]。因此后者的AUROC差异尚不明确，但固定阈值下的漏检差异已有证据；两项指标回答不同问题。',
      '', 'R−M漏检差值的七对比Bonferroni敏感性区间也在零以上：Desklib[+2.0,+23.5]pp；SuperAnnotate[+3.5,+28.8607]pp。这是各检测器/视图/规则/指标内七对比的敏感性分析，不是全部历史分析的统一校正。',
      '', '## 可用于PPT的表述','',
      '在本次 ASQA 实验及固定检测规则下，检索流程 R 和审稿流程 M 相比直接生成 D 都提高了 Desklib 与 SuperAnnotate 的漏检率；直接配对比较进一步显示，R 的漏检率分别比 M 高12.5和15.5个百分点。',
      '', 'Under our ASQA settings and fixed detection rules, both retrieval and review increased missed detections relative to direct generation. Retrieval produced higher missed-detection rates than review in Desklib and SuperAnnotate, by 12.5 and 15.5 percentage points, respectively.',
      '', '结论限当前生成模型、任务、具体流程、输入与阈值；不将漏检率差解释为全部阈值或所有检测器的通用排序。','']
    (EXT/'deliverables/R_vs_M_漏检比较.md').write_text('\n'.join(lines),encoding='utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
