"""Recomputes the main numbers quoted in main.tex and checks that each formatted value appears in the text."""
from pathlib import Path
import pandas as pd, sys
R=Path(__file__).resolve().parents[1]; D=R/"data"; X=(R/"main.tex").read_text(encoding="utf8"); rd=lambda n:pd.read_csv(D/n,sep="\t")
h=rd("heldout_metrics.tsv"); P=lambda k:h.pivot(index="scenario",columns="method",values=k); bad=0
def c(name,s,where=None):
    global bad
    ok=s in X; bad+=not ok; print("ok  " if ok else "MISS",name,s)
j,r,f,pc,se,pr,ro=[P(k) for k in("jsd","RMSE","F1","precision","sensitivity","prc","roc")]
def rng(a,b): d=100*(a-b)/a; return f"{d.median():.1f}\\% (range {d.min():.1f}--{d.max():.1f}\\%)",f"{d.median():.1f}\\% ({d.min():.1f}--{d.max():.1f}\\%)"
c("JSD reduction",rng(j["NNLS"],j["PR-NNLS"])[0]); c("RMSE reduction",rng(r["NNLS"],r["PR-NNLS"])[1])
W=lambda q,m,low=True:int(((q["PR-NNLS"]<q[m]) if low else (q["PR-NNLS"]>q[m])).sum())
got=dict(jR=W(j,"RCTD"),rR=W(r,"RCTD"),jS=W(j,"SpatialDWLS"),rS=W(r,"SpatialDWLS"),fS=W(f,"SpatialDWLS",0),pS=W(pc,"SpatialDWLS",0),seS=W(se,"SpatialDWLS",0),pR=W(pc,"RCTD",0),jM=W(j,"MuSiC"),rM=W(r,"MuSiC"),jN=W(j,"NLSDeconv"),rN=W(r,"NLSDeconv"))
exp=dict(jR=4,rR=5,jS=2,rS=4,fS=1,pS=0,seS=5,pR=7,jM=7,rM=7,jN=7,rN=7); print("ok  " if got==exp else "MISS","win counts",got); bad+=got!=exp
ok=bool((se.idxmax(axis=1)=="RCTD").all() and (ro.idxmax(axis=1)=="RCTD").all()); print("ok  " if ok else "MISS","RCTD best recall and AUROC everywhere"); bad+=not ok
print("ranks",j.rank(axis=1).mean().round(2).to_dict())
i=rd("imaging_metrics.tsv"); I=lambda k:i.pivot(index=["dataset","fov"],columns="method",values=k)
g={(k,m):W(I(k),m,k in("jsd","RMSE")) for k in("jsd","RMSE","F1","precision","prc") for m in("NNLS","RCTD","SpatialDWLS")}
e={("jsd","NNLS"):10,("RMSE","NNLS"):12,("precision","NNLS"):13,("prc","NNLS"):8,("jsd","RCTD"):5,("RMSE","RCTD"):2,("F1","RCTD"):12,("precision","RCTD"):14,("jsd","SpatialDWLS"):10}
ok=all(g[k]==v for k,v in e.items()); print("ok  " if ok else "MISS","imaging win counts"); bad+=not ok
a=rd("ablation_metrics.tsv"); A=lambda k:a.pivot(index="scenario",columns="arm",values=k); F,W1,V="PR-NNLS","Reweighting only","Inverse-square weights"
for k,s in(("F1",1),("jsd",-1),("sensitivity",-1),("prc",-1)):
    d=s*(A(k)[F]-A(k)[W1]); c(f"threshold effect {k} {(d>0).sum()}/7",f"{d.median():.3f}")
ok=[int((s*(A(k)[V]-A(k)[W1])>0).sum()) for k,s in(("jsd",-1),("RMSE",-1),("F1",1),("precision",1),("prc",1))]; print("ok  " if ok==[5,5,5,5,6] else "MISS","inverse-square wins",ok); bad+=ok!=[5,5,5,5,6]
t=rd("heldout_runtime.tsv").pivot(index="dataset",columns="method",values="sec")
for m,n in(("RCTD",1),("SpatialDWLS",1),("MuSiC",1)): q=t[m]/t["PR-NNLS"]; c("ratio "+m,f"{q.median():.1f} times"); c("range "+m,f"{q.min():.1f}--{q.max():.1f})")
q=t["PR-NNLS"]/t["NNLS"]; c("overhead",f"{q.median():.2f} times"); c("overhead range",f"{q.min():.2f}--{q.max():.2f}"); c("extra seconds",f"{(t['PR-NNLS']-t['NNLS']).sum():.0f}~s")
s=rd("sensitivity_metrics.tsv")
for z,T,u,k in(("s1_1_rep1",0,.02,"jsd"),("s1_1_rep1",1,.02,"jsd"),("s1_1_rep1",5,.02,"jsd"),("s5_1_rep1",0,.02,"jsd"),("s5_1_rep1",1,.02,"jsd"),("s1_1_rep1",5,.05,"F1"),("s5_1_rep1",5,.05,"F1"),("s1_1_rep1",5,.02,"F1"),("s5_1_rep1",5,.02,"F1")):
    c(f"{z} T{T} tau{u} {k}",f"{s[(s.scenario==z)&(s['T']==T)&(s.tau==u)][k].iloc[0]:.3f}")
z=rd("liver_zone_means.tsv"); q=z[z.method=="RCTD"].set_index("zone"); c("RCTD PV-EC portal",f"{100*q.PortalVeinEndothelialcells['Portal']:.1f}\\%"); c("RCTD CV-EC central",f"{100*q.CentralVeinEndothelialcells['Central']:.1f}\\%")
v=rd("liver_spot_predictions.tsv.gz"); q=v[v.method.isin(["NNLS","PR-NNLS"])]; ok=(q[["PortalVeinEndothelialcells","CentralVeinEndothelialcells"]].to_numpy()==0).all() and len(q)==2*5762; print("ok  " if ok else "MISS","vein EC all zero in 5,762 spots"); bad+=not ok
print("missing:",bad); sys.exit(bad>0)
