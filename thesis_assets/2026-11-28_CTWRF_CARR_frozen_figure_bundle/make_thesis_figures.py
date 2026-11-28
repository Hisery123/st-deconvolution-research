#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auditable CTW-RF/CARR-lite V2 thesis figure generator from frozen user CSVs.

Run: python make_thesis_figures.py [--base DIRECTORY]
Requires pandas, numpy, matplotlib. Does not run or alter model experiments.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
from matplotlib import font_manager

METHODS6=['Tangram','RCTD','CellDART','CARD','cell2location','SPOTlight']
METHODS3=['NNLS_all','NNLS_top300','NNLS_marker20']
SCENARIOS=['balanced_celltype','cell_uniform']
SCENE_LABEL={'balanced_celltype':'类型均衡采样','cell_uniform':'自然频率采样'}
CARR_NAMES={'Original_RCTD':'RCTD原始','Original_CARD':'CARD原始','AbundanceOnly':'AbundanceOnly','HGBC_a15':'Gate a15','HGBC_a30':'Gate a30','HGBC_a50':'Gate a50'}


def fonts():
    local=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if local.exists():
        try:font_manager.fontManager.addfont(str(local))
        except Exception:pass
    avail={f.name for f in font_manager.fontManager.ttflist}
    font=next((name for name in ['Noto Sans CJK JP','Noto Sans CJK SC','Microsoft YaHei','SimHei','WenQuanYi Micro Hei'] if name in avail),'DejaVu Sans')
    plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':[font,'DejaVu Sans'],
        'axes.unicode_minus':False,'font.size':10,'svg.fonttype':'none','pdf.fonttype':42,
        'figure.dpi':180,'savefig.dpi':220})
    return font


def save(fig, folder, name):
    for ext in ('svg','pdf','png'):
        fig.savefig(folder/f'{name}.{ext}',dpi=175 if ext=='png' else 300,bbox_inches='tight',pad_inches=.18)
    plt.close(fig)


def check_sources(base):
    o=base/'originals'
    hm=pd.read_csv(o/'heldout_metrics_by_scenario_pool.csv')
    ww=pd.read_csv(o/'frozen_weights_by_scenario_pool.csv')
    dv=pd.read_csv(o/'synthetic_donor_holdout_metrics.csv')
    fw=pd.read_csv(o/'frozen_fusion_weights.csv')
    r=pd.read_csv(o/'CARR_RCTD_metrics_by_scenario.csv')
    c=pd.read_csv(o/'CARR_CARD_metrics_by_scenario.csv')
    assert len(hm)==54 and len(ww)==1392 and len(dv)==8 and len(fw)==66
    assert len(r)==260 and len(c)==260
    for df in (hm,ww,dv,fw,r,c):assert not df.isna().any().any()
    assert not hm.duplicated(['scenario','pool','method']).any()
    assert not ww.duplicated(['scenario','pool','fusion_method','base_method','cell_type']).any()
    assert np.allclose(ww.groupby(['scenario','pool','fusion_method','cell_type']).weight.sum(),1,atol=1e-10)
    assert np.allclose(fw.groupby(['fusion','cell_type']).weight.sum(),1,atol=1e-10)
    assert set(r.base_method)=={'RCTD'} and set(c.base_method)=={'CARD'}
    assert set(r.scenario_id)==set(c.scenario_id)
    assert len(set(r.scenario_id))==len(set(c.scenario_id))==52
    assert set(r.depth)==set(c.depth)=={10,25,50,100}
    for df in (r,c):
        assert not df.duplicated(['scenario_id','method']).any()
        assert df.groupby('scenario_id').size().eq(5).all()
        assert df.groupby('held_out_base').scenario_id.nunique().eq(4).all()
        assert (df[['target_RMSE','matrix_RMSE','target_MAE']].to_numpy()>=0).all()
        assert df[['balanced_AUPRC','recall_at_10pct_FPR']].min().min()>=0
        assert df[['balanced_AUPRC','recall_at_10pct_FPR']].max().max()<=1
    return hm,ww,dv,fw,r,c


def ctw_heatmap(weights,base):
    mat=weights[(weights.pool=='full6')&(weights.fusion_method=='CTW_SoftOpt')].copy()
    cells=sorted([x for x in mat.cell_type.unique() if x!='ALL'],key=lambda s:int(s[1:]))
    fig,axs=plt.subplots(1,2,figsize=(14.2,9.0),layout='constrained')
    for i,(ax,scenario) in enumerate(zip(axs,SCENARIOS)):
        sub=mat[mat.scenario==scenario].pivot(index='cell_type',columns='base_method',values='weight').loc[cells,METHODS6]
        arr=sub.to_numpy();im=ax.imshow(arr,vmin=0,vmax=1,cmap='viridis',aspect='auto',interpolation='nearest')
        ax.set_title(f'({"ab"[i]}) {SCENE_LABEL[scenario]} · full6',fontsize=14,pad=14,fontweight='bold')
        ax.set_xticks(range(len(METHODS6)),METHODS6,rotation=35,ha='right',rotation_mode='anchor',fontsize=9)
        ax.set_yticks(range(len(cells)),cells,fontsize=9)
        ax.set_xlabel('基础解卷积方法',fontsize=10)
        if i==0:ax.set_ylabel('原始细胞类型簇编号（非皮层层级）',fontsize=10)
        ax.set_xticks(np.arange(-.5,len(METHODS6),1),minor=True);ax.set_yticks(np.arange(-.5,len(cells),1),minor=True)
        ax.grid(which='minor',color='#ffffff',linewidth=.7)
        ax.tick_params(which='minor',bottom=False,left=False)
        for (rr,cc),v in np.ndenumerate(arr):
            if v>=.07:ax.text(cc,rr,f'{v:.2f}',ha='center',va='center',fontsize=7.9,color='white' if v<.48 else '#131313')
        for spine in ax.spines.values():spine.set_visible(False)
    cb=fig.colorbar(im,ax=axs,shrink=.78,pad=.02);cb.set_label('CTW-SoftOpt冻结权重（各细胞类型的六方法权重和为1）',fontsize=10)
    fig.suptitle('CTW-RF：两种采样场景下的细胞类型级融合权重',fontsize=17,fontweight='bold')
    fig.text(.5,-.013,'说明：L2、L3等是来源数据的细胞簇ID，不是DLPFC皮层层级；若某类型未参与伪spot训练，该列权重不宜解释为可靠性证据。',ha='center',fontsize=8.5)
    save(fig,base/'figures','CTW_figA_full6_celltype_weights')
    return mat


def ctw_dlpfc(frozen,synthetic,base):
    types=['Astro','EndoMural','Excit','Inhib','Micro','OPC','Oligo']
    mat=frozen[frozen.fusion=='CTW_SoftOpt'].pivot(index='cell_type',columns='base_method',values='weight').loc[types,METHODS3]
    fig,axs=plt.subplots(1,2,figsize=(14.5,5.5),gridspec_kw={'width_ratios':[.9,1.35]})
    im=axs[0].imshow(mat.values,vmin=0,vmax=1,cmap='viridis',interpolation='nearest',aspect='auto')
    axs[0].set_xticks(range(3),METHODS3,rotation=27,ha='right',fontsize=9)
    axs[0].set_yticks(range(7),types,fontsize=10)
    axs[0].set_xticks(np.arange(-.5,3,1),minor=True);axs[0].set_yticks(np.arange(-.5,7,1),minor=True)
    axs[0].grid(which='minor',color='#ffffff',linewidth=1.2)
    axs[0].tick_params(which='minor',left=False,bottom=False)
    for (i,j),v in np.ndenumerate(mat.values):
        axs[0].text(j,i,f'{v:.3f}',ha='center',va='center',fontsize=9,color='white' if v<.48 else '#161616')
    fig.colorbar(im,ax=axs[0],fraction=.043,pad=.035).set_label('权重',fontsize=9)
    axs[0].set_title('(a) DLPFC应用时的冻结权重',fontsize=13,fontweight='bold')
    sm=synthetic.set_index('method').loc[['NNLS_all','EqualWeight','GlobalStacking','CTW_SoftOpt']]
    names=['NNLS_all','EqualWeight','GlobalStacking','CTW-SoftOpt']
    y=np.arange(len(sm));vals=sm.JSD.to_numpy()
    bars=axs[1].barh(y,vals,color=['#9ba8b0','#c5cdd2','#4682a9','#2a8a75'],height=.55)
    axs[1].set_yticks(y,names,fontsize=10);axs[1].invert_yaxis()
    axs[1].set_xlim(0,0.028)
    axs[1].set_xlabel('合成检查集JSD（越低越好）')
    axs[1].set_title('(b) 200个合成检查spot上的JSD',fontsize=13,fontweight='bold')
    axs[1].grid(axis='x',alpha=.19);axs[1].set_axisbelow(True)
    for yi,val in enumerate(vals):axs[1].text(val+.00018,yi,f'{val:.5f}',va='center',fontsize=10)
    for ax in axs:
        ax.spines[['top','right']].set_visible(False)
    fig.suptitle('CTW-RF：DLPFC部署权重与合成检查集结果',fontsize=17,fontweight='bold',y=1.02)
    fig.text(.5,-.055,'合成检查集与12张真实Visium切片不同；真实切片无细胞组成真值，图(b)不能解释为真实组织的定量准确性。',ha='center',fontsize=8.9)
    fig.tight_layout(w_pad=2.8)
    save(fig,base/'figures','CTW_figB_DLPFC_weights_synthetic')


def carr_scenario_comparison(rctd,card,base):
    fig,axs=plt.subplots(2,1,figsize=(13.8,8.6),sharex=True,gridspec_kw={'hspace':.18})
    derived=[]
    for idx,(df,name) in enumerate(((rctd,'RCTD'),(card,'CARD'))):
        p=df.pivot_table(index='held_out_base',columns='method',values=['target_RMSE','balanced_AUPRC','target_MAE','matrix_RMSE'],aggfunc='mean')
        scenarios=sorted(p.index,key=lambda x:int(x.split('_')[0][1:]))
        x=np.arange(1,14);raw=p['target_RMSE'][f'Original_{name}'].loc[scenarios].values
        gate=p['target_RMSE']['HGBC_a30'].loc[scenarios].values
        other=p['target_RMSE']['AbundanceOnly'].loc[scenarios].values
        ax=axs[idx]
        ax.plot(x,raw,color='#ac4e4e',marker='o',markersize=5,lw=2.1,label=f'原始{name}')
        ax.plot(x,other,color='#447cad',marker='s',markersize=4.3,lw=1.7,label='AbundanceOnly')
        ax.plot(x,gate,color='#2b9176',marker='D',markersize=4.3,lw=1.7,label='Gate a30')
        ax.set_ylabel('目标细胞RMSE（越低越好）',fontsize=10)
        ax.set_title(f'({"ab"[idx]}) {name}：13个基础场景（每场景先对4个深度取平均）',fontsize=12,fontweight='bold',loc='left')
        ax.grid(alpha=.18)
        ax.set_xlim(.5,13.5)
        ax.set_xticks(x,[f'B{i:02d}' for i in range(1,14)])
        ax.legend(loc='upper right',frameon=False,ncol=3,fontsize=9)
        for n,sc in enumerate(scenarios):
            derived.append({'base_method':name,'scenario_base':sc,'target_RMSE_original':raw[n],
                            'target_RMSE_abundance':other[n],'target_RMSE_gate_a30':gate[n],
                            'target_RMSE_decrease_original_minus_gate':raw[n]-gate[n],
                            'AUPRC_original':p['balanced_AUPRC'][f'Original_{name}'].loc[sc],
                            'AUPRC_gate_a30':p['balanced_AUPRC']['HGBC_a30'].loc[sc],
                            'AUPRC_change_gate_minus_original':p['balanced_AUPRC']['HGBC_a30'].loc[sc]-p['balanced_AUPRC'][f'Original_{name}'].loc[sc]})
    axs[-1].set_xlabel('基础场景（B01–B13；非独立生物学重复）',fontsize=11)
    fig.suptitle('CARR-lite V2：半模拟场景中目标细胞丰度误差的配对比较',fontsize=17,fontweight='bold',y=.99)
    fig.text(.5,.015,'原始基础方法、仅丰度修正、三分支门控均使用相同留出场景；显示全部13个场景，不删负结果。',ha='center',fontsize=9)
    fig.subplots_adjust(top=.91,bottom=.105,hspace=.22)
    save(fig,base/'figures','CARR_figA_13_scenario_target_RMSE')
    pd.DataFrame(derived).to_csv(base/'derived'/'CARR_13_base_scenarios_paired.csv',index=False,float_format='%.12g')
    return pd.DataFrame(derived)


def carr_auc_change(derived,base):
    fig,axs=plt.subplots(2,1,figsize=(13.6,7.7),sharex=True)
    for ax,name in zip(axs,['RCTD','CARD']):
        sub=derived[derived.base_method==name].sort_values('scenario_base')
        vals=sub.AUPRC_change_gate_minus_original.values
        colors=np.where(vals>=0,'#31816d','#bb5d56')
        ax.bar(np.arange(1,14),vals,color=colors,width=.62)
        ax.axhline(0,color='#4a5157',lw=.9)
        ax.set_ylabel('AUPRC变化（Gate a30−原始）',fontsize=10)
        ax.set_title(f'{name}：{sum(vals>0)}/13场景改善，{sum(vals<0)}/13下降',loc='left',fontweight='bold',fontsize=12)
        ax.set_xlim(.5,13.5)
        ax.set_xticks(np.arange(1,14),[f'B{i:02d}' for i in range(1,14)])
        ax.grid(axis='y',alpha=.18)
        ax.set_axisbelow(True)
    axs[-1].set_xlabel('基础场景（每个点为四档深度的平均）')
    fig.suptitle('CARR-lite V2：AUPRC改善并非在所有基础场景中成立',fontsize=17,fontweight='bold',y=.98)
    fig.text(.5,.025,'绿色：提高；红色：降低。该指标为平衡AUPRC，不能直接与真实FOV中的常规singleton AUPRC混比。',ha='center',fontsize=9)
    fig.subplots_adjust(top=.90,bottom=.115,hspace=.32)
    save(fig,base/'figures','CARR_figB_13_scenario_AUPRC_delta')


def make_audit(base,hm,w,dv,fw,r,c,derived):
    piv=hm[hm.method.isin(['CTW_SoftOpt','GlobalStacking','EqualWeight'])].pivot(index=['scenario','pool'],columns='method',values=['JSD','matrix_RMSE','aggregated_celltype_RMSE'])
    stats=[]
    for metric in ['JSD','matrix_RMSE','aggregated_celltype_RMSE']:
        soft=piv[metric]['CTW_SoftOpt'];glob=piv[metric]['GlobalStacking'];equal=piv[metric]['EqualWeight']
        stats.append((metric,int((soft<glob).sum()),int((soft<equal).sum())))
    sumr=[]
    for name,df in [('RCTD',r),('CARD',c)]:
        sm=df.groupby('method')[['target_RMSE','target_MAE','balanced_AUPRC','recall_at_10pct_FPR','matrix_RMSE']].mean()
        orig=sm.loc[f'Original_{name}']; gate=sm.loc['HGBC_a30'];ab=sm.loc['AbundanceOnly']
        p=df.pivot(index='scenario_id',columns='method',values=['target_RMSE','balanced_AUPRC'])
        av=p['target_RMSE'][f'Original_{name}']-p['target_RMSE']['HGBC_a30']
        au=p['balanced_AUPRC']['HGBC_a30']-p['balanced_AUPRC'][f'Original_{name}']
        bs=derived[derived.base_method==name]
        sumr.append({'base_method':name,'original_target_RMSE':orig.target_RMSE,'gate_a30_target_RMSE':gate.target_RMSE,'abundance_target_RMSE':ab.target_RMSE,
                     'relative_reduction_vs_original_pct':100*(orig.target_RMSE-gate.target_RMSE)/orig.target_RMSE,
                     'original_balanced_AUPRC':orig.balanced_AUPRC,'gate_a30_balanced_AUPRC':gate.balanced_AUPRC,
                     'views_RMSE_improved':int(sum(av>0)),'views_AUPRC_improved':int(sum(au>0)),
                     'base_scenarios_RMSE_improved':int(sum(bs.target_RMSE_decrease_original_minus_gate>0)),
                     'base_scenarios_AUPRC_improved':int(sum(bs.AUPRC_change_gate_minus_original>0))})
    pd.DataFrame(sumr).to_csv(base/'derived'/'CARR_52_view_summary.csv',index=False,float_format='%.12g')
    src=[]
    for path in sorted((base/'originals').iterdir()):
        src.append(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}')
    (base/'SHA256_ORIGINALS.txt').write_text('\n'.join(src)+'\n',encoding='utf-8')
    dlpfc=dv.set_index('method')
    m={a:(x,y) for a,x,y in stats}
    lines=[
        '# CTW-RF / CARR-lite V2 原始结果审计与硕士论文交接（2026-11-28）',
        '',
        '## 文件来源与核验范围',
        '',
        '- 本包原始文件由用户在2026-11-28直接从Windows科研电脑上传；重命名仅用于区分重复文件名，未修改其内容。',
        '- CTW：54行方法/采样/池汇总，1392行冻结权重；DLPFC合成检查集8行指标、66行冻结权重。',
        '- CARR：RCTD 260行、CARD 260行，共520行（各52视图×5种配置）；两个run_config明确指出 `status=exploratory`。',
        '- 通过的检查：关键列非空，核心组合去重；CTW两份权重在每组及细胞类型内求和为1；CARR同一52视图、每视图5配置匹配。',
        '- 检查**没有涵盖**原始spot级预测、输入真值、训练脚本、随机数状态、场景生成流程或跨动物独立性；不能据此判定数据来源和拆分完全可靠。',
        '',
        '## 第三章：CTW-RF',
        '',
        f'- CTW-SoftOpt对GlobalStacking的spot平均JSD获胜 `{m["JSD"][0]}/6`，对EqualWeight获胜 `{m["JSD"][1]}/6`；唯一EqualWeight反例为 `cell_uniform/strong2`。',
        f'- 矩阵RMSE对GlobalStacking获胜 `{m["matrix_RMSE"][0]}/6`；细胞类型聚合RMSE对GlobalStacking获胜 `{m["aggregated_celltype_RMSE"][0]}/6`。这些6组来自同一来源，不是6个独立生物学重复。',
        '- `CTW_figA_full6_celltype_weights`：两种采样场景full6中19个细胞簇ID与6种基础方法的冻结权重；**L数字不是皮层L层标记**。',
        '- 若原始训练伪spot中有未出现的细胞类型，其冻结权重不能被解释为该类可靠性的实验证据，正式论文须与来源细胞分布对照。',
        f'- DLPFC合成检查集（200合成spot）JSD：SoftOpt={dlpfc.loc["CTW_SoftOpt","JSD"]:.6f}、GlobalStacking={dlpfc.loc["GlobalStacking","JSD"]:.6f}，绝对差={dlpfc.loc["GlobalStacking","JSD"]-dlpfc.loc["CTW_SoftOpt","JSD"]:.6f}；差异很小。',
        f'- 同一合成检查集矩阵RMSE：SoftOpt={dlpfc.loc["CTW_SoftOpt","matrix_RMSE"]:.6f}、GlobalStacking={dlpfc.loc["GlobalStacking","matrix_RMSE"]:.6f}，SoftOpt略差。真实DLPFC切片没有真值，不能外推性能增益。',
        '- `CTW_figB_DLPFC_weights_synthetic`：包含七类细胞×三NNLS基础方法的冻结权重以及四策略的合成检查集JSD；真实12张切片只用于数值部署及分布描述。',
        '',
        '## 第四章：CARR-lite V2',
        '',
    ]
    for v in sumr:
        lines.append(f'- **{v["base_method"]}**：Gate a30目标RMSE `{v["original_target_RMSE"]:.6f} → {v["gate_a30_target_RMSE"]:.6f}`（下降{v["relative_reduction_vs_original_pct"]:.1f}%）；平衡AUPRC `{v["original_balanced_AUPRC"]:.6f} → {v["gate_a30_balanced_AUPRC"]:.6f}`。目标RMSE改善 {v["base_scenarios_RMSE_improved"]}/13基础场景（{v["views_RMSE_improved"]}/52视图）；平衡AUPRC改善 {v["base_scenarios_AUPRC_improved"]}/13基础场景（{v["views_AUPRC_improved"]}/52视图）。')
    lines += [
        '- 对两基础方法都必须保留AUPRC下降的场景，不得用52视图当独立动物样本进行显著性检验。',
        '- `CARR_figA_13_scenario_target_RMSE`：按基础场景先汇总四档深度后做同场景对照（原始、AbundanceOnly、Gate a30）。',
        '- `CARR_figB_13_scenario_AUPRC_delta`：Gate a30与原始方法的平衡AUPRC差值，显示下降的负结果。',
        '- 现有配置列出了52个基础方法预测文件路径和固定参数，但**没有给出场景生成数据的原始来源/采样算法/深度扰动细节**；对应论文待补标记未解决。',
        '- `HGBC_a30`只是实验CSV使用的配置代码，写正式稿时应核实与论文称为Gate a30的实现一致，不能仅凭命名推断。',
        '',
        '## Claude可执行的论文整合动作',
        '',
        '1. 以CSV为唯一数值依据，在第三章补充合成检查集（含JSD和RMSE方向）和两组权重图；不要覆盖此前已补的DLPFC皮层分层图。',
        '2. 在第四章加入逐基础场景RMSE、AUPRC双图；检查正文V1中表4-1的52视图均值和负结果是否与本批CSV一致。',
        '3. 完善图题、图注、图号及引用，保持研究主线和成熟学术写作口吻，不按实验运行次序叙述。',
        '4. 继续标记尚未解决的：CARR场景生成的原始来源与算法、CARR完整方法稿、Tangram 52场景原始结果及seqFISH+评价指标计算脚本；文献/学位模板待后期。',
        '5. 论文整体仍在独立LaTeX压缩包中；这些图与数据仅在GitHub/本交付包归档，不代表PDF已更新。',
        '',
        '## 图件清单',
        '',
        '- `figures/*.svg`：可编辑矢量图；同名PDF适合插入LaTeX；同名PNG仅为预览。',
        '- `make_thesis_figures.py`：无需重训、从冻结CSV重建所有图和派生CSV。',
        '- `originals/`：用户原始数据及配置（因名称冲突做明确重命名）；`SHA256_ORIGINALS.txt`记录哈希。',
        '',
    ]
    (base/'AUDIT_AND_HANDOFF.md').write_text('\n'.join(lines),encoding='utf-8')
    return sumr


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,default=Path(__file__).resolve().parent)
    args=p.parse_args();base=args.base
    (base/'figures').mkdir(parents=True,exist_ok=True)
    (base/'derived').mkdir(parents=True,exist_ok=True)
    fonts()
    hm,w,dv,fw,r,c=check_sources(base)
    ctw_heatmap(w,base)
    ctw_dlpfc(fw,dv,base)
    d=carr_scenario_comparison(r,c,base)
    carr_auc_change(d,base)
    res=make_audit(base,hm,w,dv,fw,r,c,d)
    print('OK',res)

if __name__=='__main__':main()
