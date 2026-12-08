"""Paired question bootstrap with fixed official score directions and fixed cutoffs."""
from run import *
import csv

METRICS=['auroc','tpr','fnr']
PAIRS={'R-D':(1,0),'M-D':(2,0),'RM-R':(3,1),'RM-M':(3,2),'M-R':(2,1),'RM-D':(3,0)}

def wilson(k,n):
    z=1.959963984540054;p=k/n;den=1+z*z/n
    mid=(p+z*z/(2*n))/den;half=z*((p*(1-p)/n+z*z/(4*n*n))**.5)/den
    return [max(0.,mid-half),min(1.,mid+half)]

def rankauc(h,a):
    h=np.sort(h)
    return float(np.mean((np.searchsorted(h,a,'left')+np.searchsorted(h,a,'right'))/(2*len(h))))

def contrast(v):
    d={name:v[...,i,:]-v[...,j,:] for name,(i,j) in PAIRS.items()}
    d['interaction']=v[...,3,:]-v[...,1,:]-v[...,2,:]+v[...,0,:]
    return d

def interval(point,draws):
    ci=np.quantile(draws,[.025,.975]).tolist()
    sensitivity=np.quantile(draws,[.05/14,1-.05/14]).tolist()
    return {'estimate':float(point),'ci95':ci,'ci99_2857_bonferroni_7_contrasts':sensitivity,
            'degenerate_bootstrap':bool(np.all(draws==draws[0]))}

def main():
    p=protocol();assert original_hashes()==p['original_sha256']
    baseline=rows(BASE/'results/scores.jsonl');cfg=read(BASE/'config.json')
    assert cfg['generation_seeds']==SEEDS
    RESULT.mkdir(exist_ok=True)
    n=100;B=2000;rng=np.random.default_rng(20261020)
    indices=rng.integers(0,n,(B,n))
    weights=np.array([np.bincount(ix,minlength=n) for ix in indices],dtype=float)
    np.savez_compressed(RESULT/'bootstrap_indices.npz',indices=indices)
    allrows={};rules={};traces={};verification={};output=[]
    # Compute all thresholds using calibration humans only, before calculating test metrics.
    for name in ['radar','superannotate']:
        scorepath=RESULT/(name+'_scores.jsonl')
        manifest=read(RESULT/(name+'_score_manifest.json'))
        assert sha(scorepath)==manifest['score_sha256']
        rr=rows(scorepath);assert len(rr)==1100
        assert {r['sample_id'] for r in rr}=={r['sample_id'] for r in baseline}
        allrows[name]=rr;rules[name]={}
        for view in VIEWS:
            cal=[r['views'][view]['score'] for r in rr if r['split']=='calibration']
            assert len(cal)==100 and all(r['condition']=='human' for r in rr if r['split']=='calibration')
            cutoff=sorted(cal)[math.ceil((len(cal)+1)*.95)-1]
            rules[name][view]={'native_alert':p['native_rules'][name],
              'human_calibrated_5pct':{'cutoff':cutoff,'operator':'>','calibration_n':100,
                'observed_calibration_fpr':float(np.mean(np.array(cal)>cutoff)),'origin':'Human-only rank96; target5%, direction unchanged'}}
    rulefile=RESULT/'rules.json'
    frozen={'selection_uses':'Official rule or independent human calibration only; test scores never used to select cutoffs','rules':rules}
    if rulefile.exists():assert read(rulefile)==frozen
    else:write(rulefile,frozen)
    for name,rr in allrows.items():
        by=collections.defaultdict(dict)
        for r in rr:
            if r['split']=='test':
                key=(r['condition'],r['seed']);assert key not in by[r['task_id']]
                by[r['task_id']][key]=r
        expected={('human',None)}|{(c,s) for c in CONDS for s in SEEDS}
        assert len(by)==100 and all(set(b)==expected for b in by.values())
        ids=sorted(by)
        for view in VIEWS:
            h=np.array([by[t]['human',None]['views'][view]['score'] for t in ids])
            a=np.array([[[by[t][c,s]['views'][view]['score'] for c in CONDS] for s in SEEDS] for t in ids])
            assert np.isfinite(h).all() and np.isfinite(a).all()
            matrix=(a[:,None,:,:]>h[None,:,None,None]).astype(float)+.5*(a[:,None,:,:]==h[None,:,None,None])
            per_auc=matrix.mean(axis=(0,1)) # seed x condition
            obs_auc=per_auc.mean(axis=0)
            # Weighted cross-class pairs preserve repeated question blocks and shared humans.
            intermediate=(weights@matrix.reshape(n,-1)).reshape(B,n,2,4)
            draw_auc=np.einsum('bjsc,bj->bsc',intermediate,weights)/n**2
            draw_auc=draw_auc.mean(axis=1)
            for si in range(2):
                for ci in range(4):assert abs(per_auc[si,ci]-rankauc(h,a[:,si,ci]))<1e-12
            for b in range(8):
                ix=indices[b]
                direct=np.array([np.mean([rankauc(h[ix],a[ix,si,ci]) for si in range(2)]) for ci in range(4)])
                assert np.allclose(draw_auc[b],direct,atol=1e-12,rtol=0)
            for rulename,rule in rules[name][view].items():
                cut=rule['cutoff'];pred=a>cut;hp=h>cut
                obs_tpr=pred.mean(axis=(0,1));obs_fnr=1-obs_tpr
                draw_tpr=weights@pred.mean(axis=1)/n
                observed=np.stack([obs_auc,obs_tpr,obs_fnr],axis=-1)
                draws=np.stack([draw_auc,draw_tpr,1-draw_tpr],axis=-1)
                fpr=float(hp.mean());draw_fpr=weights@hp/n
                groups={};perseed={}
                for ci,c in enumerate(CONDS):
                    groups[c]={m:interval(observed[ci,mi],draws[:,ci,mi]) for mi,m in enumerate(METRICS)}
                    groups[c]['fpr']={'estimate':fpr,'ci95_wilson':wilson(int(hp.sum()),n),
                                      'ci95_bootstrap':np.quantile(draw_fpr,[.025,.975]).tolist()}
                    if name=='superannotate':
                        cats=collections.Counter(by[t][c,s]['views'][view]['native_category'] for t in ids for s in SEEDS)
                        groups[c]['native_five_category_counts_200_ai']=dict(cats)
                    for si,s in enumerate(SEEDS):
                        tp=int(pred[:,si,ci].sum())
                        perseed.setdefault(str(s),{})[c]={'n_ai':n,'n_human':n,'auroc':float(per_auc[si,ci]),'tp':tp,'fn':n-tp,
                          'tpr':tp/n,'fnr':1-tp/n,'tpr_ci95_wilson':wilson(tp,n),'fpr':fpr,'fp':int(hp.sum())}
                point=contrast(observed);delta=contrast(draws)
                comparisons={k:{m:interval(point[k][mi],delta[k][:,mi]) for mi,m in enumerate(METRICS)} for k in point}
                for k,v in comparisons.items():
                    assert abs(v['tpr']['estimate']+v['fnr']['estimate'])<1e-12
                    assert np.allclose(v['fnr']['ci95'],[-v['tpr']['ci95'][1],-v['tpr']['ci95'][0]])
                status={}
                for k in ['M-D','M-R','R-D','RM-R']:
                    v=comparisons[k]
                    status[k]={'all_three_expected_point_directions':v['auroc']['estimate']<0 and v['tpr']['estimate']<0 and v['fnr']['estimate']>0,
                      'auroc_drop_ci_below_zero':v['auroc']['ci95'][1]<0,'fnr_rise_ci_above_zero':v['fnr']['ci95'][0]>0}
                out={'detector':name,'view':view,'rule':rulename,'cutoff':cut,'direction':'official_AI_positive',
                  'n_questions':n,'n_ai_per_condition':200,'n_unique_test_humans':100,'test_task_ids':ids,
                  'conditions':groups,'per_seed':perseed,'contrasts':comparisons,'hypothesis_checks':status}
                output.append(out)
                traces[name+'_'+view+'_'+rulename]=draws
                print(name,view,rulename,'AUC',np.round(obs_auc,4).tolist(),'TPR',np.round(obs_tpr,3).tolist(),'FPR',fpr,flush=True)
                for k in ['M-D','M-R']:print(k,json.dumps(comparisons[k]),flush=True)
    assert original_hashes()==p['original_sha256']
    verification={'original_files_unchanged':True,'original_files_checked':len(p['original_sha256']),
      'score_hashes_valid':True,'all_100_question_blocks_complete':True,'rank_auc_crosscheck':True,
      'vectorized_bootstrap_vs_explicit_resample_checks':8*2*3,'fnr_complements_tpr_and_intervals':True,
      'official_directions_fixed':True,'development_sign_selection_used':False,'PPT_modified':False}
    summary={'created_utc':now(),'protocol':p,'bootstrap':p['bootstrap'],'comparisons':output,'verification':verification}
    write(RESULT/'summary.json',summary)
    write(RESULT/'verification.json',verification)
    np.savez_compressed(RESULT/'bootstrap_draws.npz',**traces)
    with (RESULT/'condition_metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['detector','view','rule','cutoff','condition','metric','estimate','ci95_low','ci95_high'])
        for out in output:
            for c in CONDS:
                for m in METRICS:
                    entry=out['conditions'][c][m]
                    w.writerow([out['detector'],out['view'],out['rule'],out['cutoff'],c,m,entry['estimate'],*entry['ci95']])
                ent=out['conditions'][c]['fpr'];w.writerow([out['detector'],out['view'],out['rule'],out['cutoff'],c,'fpr',ent['estimate'],*ent['ci95_wilson']])
    with (RESULT/'paired_contrasts.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['detector','view','rule','contrast','metric','difference_pp','ci95_low_pp','ci95_high_pp','degenerate_bootstrap'])
        for out in output:
            for k,v in out['contrasts'].items():
                for m,entry in v.items():w.writerow([out['detector'],out['view'],out['rule'],k,m,entry['estimate']*100,*[x*100 for x in entry['ci95']],entry['degenerate_bootstrap']])
    build_report(summary)
    print('VERIFIED',json.dumps(verification),flush=True)

def fmt(x):return f'{x:.4f}'
def pct(x):return f'{x*100:.1f}%'
def delta(e):return f"{e['estimate']*100:+.2f} [{e['ci95'][0]*100:+.2f}, {e['ci95'][1]*100:+.2f}]"

def build_report(s):
    lines=['# RADAR 与 SuperAnnotate：已有 B2.1 答案的独立扩展评价','',
      '日期：2026-11-15。复用已有文本；未调用生成 API、未重跑旧检测器、未修改 PPT。两个新检测器均固定官方分数方向，不做开发集反转。',
      '', '## 主要发现','',
      '**SuperAnnotate 对 M 相对 D 呈现 AUROC、TPR 下降及 FNR 上升，与原 Desklib 的变化方向一致；RADAR 仅点估计方向一致，主输入和完整答案下的漏检增加区间跨零。两者均不支持 M 比 R 更容易漏检的总体结论。**',
      '', '完整答案、固定原生报警规则下：','',
      '| 检测器 | 条件 | AUROC | TPR | FNR | 测试 FPR |','|---|---|---:|---:|---:|---:|']
    for out in s['comparisons']:
        if out['view']=='native_full' and out['rule']=='native_alert':
            for c in CONDS:
                g=out['conditions'][c]
                lines.append(f"| {out['detector']} | {c} | {fmt(g['auroc']['estimate'])} | {pct(g['tpr']['estimate'])} | {pct(g['fnr']['estimate'])} | {pct(g['fpr']['estimate'])} |")
    lines += ['', 'M−D 的95%探索性配对区间（百分点）：','',
      '| 检测器 | ΔAUROC | ΔTPR | ΔFNR |','|---|---|---|---|']
    for out in s['comparisons']:
        if out['view']=='native_full' and out['rule']=='native_alert':
            lines.append('| '+out['detector']+' | '+' | '.join(delta(out['contrasts']['M-D'][m]) for m in METRICS)+' |')
    lines += ['',
      'SuperAnnotate 的 M−D 在完整答案和原实验主前缀下，原生报警与人类校准两条规则均出现预期的点估计方向，95%边际区间分别排除零；但更保守的七对比校正下，完整答案/主前缀的FNR区间包含零，不能称为多重校正后稳健确立。',
      'SuperAnnotate 在人类校准规则、完整答案下，M−R 的FNR差值为−15.5个百分点，95%区间[−24.5,−6.0]；当前证据支持该规则下R比M漏检更多。',
      'RADAR 原生阈值误报86%人类参考，原始AUROC低于0.5，官方API复核未发现标签/公式错误。保持原方向报告迁移失配。校准至较低误报后，D与M的TPR都为1.5%，未观察到M进一步增加漏检。',
      'RADAR 的等长度视图中原生阈值M−D漏检增加的95%区间虽排除零，但对应人类误报89%，且校准阈值下方向不同；不能挑选这一视图替代完整答案和主前缀结果。',
      '', '## 方法与读表规则','',
      '- 测试集为100题、四条件、两个seed，共800份AI答案与100份共享人类答案；另复用100人类校准答案与100开发文本。',
      '- 指标先按seed计算再平均；95%区间为2000次按题块配对bootstrap，同题人类、四条件和两个seed同步重采样。绝对指标与差值都有区间。',
      '- 每个检测器、输入视图分别固定阈值，四条件共用；阈值不参与bootstrap重估，区间不包含校准集与模型选择的不确定性。',
      '- 95%区间为事后探索性边际区间。JSON另有每个检测器/视图/规则/指标内七个对比的Bonferroni敏感性区间，不是所有分析的总体多重校正。',
      '- AI为正类。AUROC衡量官方方向下排序；TPR为AI报警率；FNR=1−TPR，为未报警率。SuperAnnotate未报警包括“不确定”，不等于明确判成人类。',
      '- RADAR规则为官方两类概率argmax所对应的p_AI>0.5；不是专门优化的低FPR阈值。SuperAnnotate原生五档完整保存，二分类按事先确定的p_AI>0.7报警（生成/可能生成）。',
      '- human_calibrated_5pct 使用每种输入视图的100人类校准分数第96顺序统计量，保持官方方向；目标5%误报，不保证测试实际FPR恰为5%。',
      '- native_full使用完整答案及原生处理；primary、matched复用旧检测器实际观察的文本前缀，再经过本检测器原生处理。SuperAnnotate启用官方预处理、按句分块及分块概率平均。',
      '- 本扩展是在已知原结果后确定，所有已选检测器和输入视图均保留；没有按是否支持预期结论筛选。',
      '', '## 四条件指标','']
    for out in s['comparisons']:
        lines += [f"### {out['detector']} / {out['view']} / {out['rule']}",'',f"固定阈值：score > {out['cutoff']:.9g}。测试FPR：{pct(out['conditions']['D']['fpr']['estimate'])}。",'',
          '| 条件 | AUROC [95% CI] | TPR [95% CI] | FNR [95% CI] |','|---|---|---|---|']
        for c in CONDS:
            g=out['conditions'][c]
            cells=[]
            for m in METRICS:
                e=g[m];formatter=fmt if m=='auroc' else pct
                cells.append(f"{formatter(e['estimate'])} [{formatter(e['ci95'][0])}, {formatter(e['ci95'][1])}]")
            lines.append('| '+c+' | '+' | '.join(cells)+' |')
        lines += ['', '| 配对比较 | ΔAUROC 百分点 [95% CI] | ΔTPR 百分点 [95% CI] | ΔFNR 百分点 [95% CI] |','|---|---|---|---|']
        for k,v in out['contrasts'].items():lines.append('| '+k+' | '+' | '.join(delta(v[m]) for m in METRICS)+' |')
        checks=out['hypothesis_checks']
        for k in ['M-D','M-R']:
            e=checks[k];lines.append(f"\n{k}：三项点估计符合预期方向={e['all_three_expected_point_directions']}；AUROC降幅95%区间低于零={e['auroc_drop_ci_below_zero']}；FNR增幅95%区间高于零={e['fnr_rise_ci_above_zero']}。")
        if out['detector']=='superannotate':
            lines += ['', '官方五档计数（每组200份AI答案；与所选阈值独立）：','', '| 条件 | 人类 | 可能人类 | 不确定 | 可能生成 | 生成 |','|---|---:|---:|---:|---:|---:|']
            for c in CONDS:
                cats=out['conditions'][c]['native_five_category_counts_200_ai'];lines.append('| '+c+' | '+' | '.join(str(cats.get(k,0)) for k in ['human','probably_human','uncertain','probably_generated','generated'])+' |')
        lines.append('')
    lines += ['## 解释边界','',
      'M−D回答审稿流程相对直接生成是否更容易漏检；M−R直接回答审稿流程是否比检索流程更容易漏检。M−D成立不蕴含M−R成立。',
      'AUROC降幅可以作为当前固定官方方向下的排序退化量，不是通用的“干扰强度”，也不是同等幅度的漏检率变化。只有固定阈值FNR上升才能直接支持更多AI文本未报警。',
      'TPR与FNR互补，不是两项独立验证。若只点估计方向一致而区间跨零，应报告方向一致、差异尚不明确。零变化的退化bootstrap区间也不证明总体效应精确为零。',
      '结论限本生成模型、ASQA任务、具体RAG/审稿工作流、输入和阈值。没有等调用量单角色对照，不能把整个流程的效果归因为多角色分工机制，不能外推全部现有检测器。',
      '', '## 官方来源','',
      '- [RADAR模型](https://huggingface.co/TrustSafeAI/RADAR-Vicuna-7B)、[官方概率方向与截断](https://huggingface.co/spaces/TrustSafeAI/RADAR-AI-Text-Detector/blob/main/app.py)。',
      '- [SuperAnnotate模型](https://huggingface.co/SuperAnnotate/ai-detector)、[v1.1.0分类头](https://github.com/superannotateai/generated_text_detector/blob/v1.1.0/generated_text_detector/utils/model/roberta_classifier.py)、[预处理](https://github.com/superannotateai/generated_text_detector/blob/v1.1.0/generated_text_detector/utils/preprocessing.py)、[五档规则与分块](https://github.com/superannotateai/generated_text_detector/blob/v1.1.0/generated_text_detector/utils/text_detector.py)。',
      '', '## 验证','', '```json',json.dumps(s['verification'],ensure_ascii=False,indent=2),'```','',
      '独立官方API抽检与平均秩AUROC核验另见 ../results/independent_verification.json；推理阶段资源与加载核验见各 score_manifest.json。','']
    dest=EXT/'deliverables/结果分析.md';dest.parent.mkdir(exist_ok=True);dest.write_text('\n'.join(lines),encoding='utf8')

if __name__=='__main__':main()
