"""LaTeX tables from data/*.tsv."""
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parents[1]; D=R/"data"; T=R/"tables"; T.mkdir(exist_ok=True)
rd=lambda n,**k:pd.read_csv(D/n,sep="\t",**k)
M=["PR-NNLS","NNLS","RCTD","SpatialDWLS","MuSiC","NLSDeconv"]
def w(n,rows): (T/n).write_text("\n".join(" & ".join(r)+r" \\" for r in rows)+"\n",encoding="utf8")
h=rd("heldout_metrics.tsv"); rt=rd("heldout_runtime.tsv"); md=h.groupby("method")[["jsd","RMSE","corr","F1","precision","sensitivity","prc","roc"]].median(); t=rt.groupby("method")[["sec","rss"]].median()
best={k:(md[k].min() if k in("jsd","RMSE") else md[k].max()) for k in md}; rows=[]
for m in M:
    r=[m]
    for k in md:
        v=md.loc[m,k]; s=f"{v:.3f}"; s=rf"\textbf{{{s}}}" if v==best[k] else s
        if m=="SpatialDWLS" and k=="corr": s+=r"\,$^{a}$"
        r.append(s)
    rows.append(r+([f"{t.sec[m]:.1f}",f"{t.rss[m]:.1f}"] if m in t.index else ["--","--"]))
w("tab_heldout.tex",rows)
a=rd("ablation_metrics.tsv").groupby("arm")[["jsd","RMSE","F1","precision","sensitivity","prc"]].median()
N={"NNLS":"NNLS","Threshold only":"NNLS + threshold","Reweighting only":"NNLS + Poisson-type reweighting","PR-NNLS":"PR-NNLS (both)","Inverse-square weights":"NNLS + inverse-square reweighting"}
w("tab_ablation.tex",[[N[k]]+[f"{v:.3f}" for v in a.loc[k]] for k in N])
g=rd("imaging_metrics.tsv"); rows=[]
for d,n in (("cortex_svz","Cortex--SVZ"),("olfactory_bulb","Olfactory bulb"),(None,"All 14 fields")):
    q=(g if d is None else g[g.dataset==d]).groupby("method")[["jsd","RMSE","F1","precision","sensitivity","prc"]].median()
    for i,m in enumerate(M[:4]):
        rows.append([n if i==0 else "",m]+[(rf"\textbf{{{q.loc[m,k]:.3f}}}" if q.loc[m,k]==(q[k].min() if k in("jsd","RMSE") else q[k].max()) else f"{q.loc[m,k]:.3f}") for k in q])
    if d: rows[-1][-1]+=r" \\ \addlinespace"
s="\n".join(" & ".join(r)+(" " if r[-1].endswith("space") else r" \\") for r in rows); (T/"tab_imaging.tex").write_text(s+"\n",encoding="utf8")
l=rd("liver_metrics.tsv"); c=pd.read_csv(D/"liver_mean_composition_pct.tsv",sep="\t",index_col=0); L=l.groupby("Method")[["AUPRC","JSD"]].mean(); rows=[]
for m in ["Reference","NNLS","PR-NNLS","RCTD","SpatialDWLS"]:
    rows.append(["snRNA-seq reference" if m=="Reference" else m]+(["--","--"] if m=="Reference" else [f"{L.AUPRC[m]:.3f}",f"{L.JSD[m]:.3f}"])+[f"{c.loc[k,m]:.1f}" for k in ("Hepatocytes","Kupffercells","Tcells","LSECs","Cholangiocytes")]+[f"{c.loc[k,m]:.2f}" for k in ("PortalVeinEndothelialcells","CentralVeinEndothelialcells")])
w("tab_liver.tex",rows)
q=rd("repeated_timing.tsv"); rows=[]
for m in ["NNLS","PR-NNLS","RCTD","SpatialDWLS"]:
    r=[m]
    for s in ("s1_2_rep2","s5_4_rep2"): v=q[(q.scenario==s)&(q.method==m)]; r+= [f"{v.sec.median():.1f} [{v.sec.min():.1f}--{v.sec.max():.1f}]",f"{v.rss.median():.1f}"]
    rows.append(r)
w("tab_timing.tex",rows)
S={"s1_2":"Cortex","s2_4":"Cerebellum (cell)","s3_7":"Cerebellum (nucleus)","s4_1":"Hippocampus","s5_4":"Kidney","s6_8":"SCC","s7_9":"Melanoma"}
e=rd("heldout_prediction_shape.tsv").pivot(index="scenario",columns="method",values="types_called"); w("tabS_types.tex",[[S[i]]+[f"{e.loc[i,m]:.2f}" for m in M] for i in S])
sc=rd("scale.tsv"); rows=[]
for m in ["NNLS","PR-NNLS","RCTD","SpatialDWLS"]:
    r=[m]
    for n in (165,330,660): v=sc[(sc.method==m)&(sc.spots==n)].iloc[0]; r+=[f"{v.sec:.1f}",f"{v.jsd:.3f}"]
    rows.append(r)
w("tabS_scale.tex",rows)
