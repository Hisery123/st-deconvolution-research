"""Liver Visium: recompute the endothelial AUPRC, attach array coordinates to the archived
spot annotation, and test whether prediction rows follow the annotation order (neighbour
similarity under the archived order versus random row permutations)."""
from pathlib import Path
import numpy as np, pandas as pd
HERE=Path(__file__).resolve().parents[1]; L=HERE.parent/"records/2026-12-24_complete_experiments/liver_v1"
xy=pd.read_csv(HERE/"data/external/visium_v1_array_coordinates.csv").set_index("barcode")
PV,CV="PortalVeinEndothelialcells","CentralVeinEndothelialcells"
M={"NNLS":"NNLS","PR-NNLS":"A5_A","RCTD":"RCTD","SpatialDWLS":"SpatialDWLS"}
def auprc(s,y):  # precrec-style: tied scores handled by non-linear interpolation (Davis & Goadrich)
    o=np.argsort(-s,kind="stable"); s,y=s[o],y[o]; e=np.r_[np.where(np.diff(s))[0],len(s)-1]
    tp=np.r_[0,np.cumsum(y)[e]].astype(float); n=np.r_[0,e+1].astype(float); fp=n-tp; P=y.sum(); a=0.
    for i in range(1,len(tp)):
        t=np.linspace(0,1,201); T=tp[i-1]+t*(tp[i]-tp[i-1]); F=fp[i-1]+t*(fp[i]-fp[i-1])
        with np.errstate(all="ignore"): p=T/(T+F)
        if i==1: p[0]=p[1]
        a+=np.trapezoid(p,T/P)
    return a
rows=[];sp=[];rng=np.random.default_rng(0)
for i in range(1,5):
    a=pd.read_csv(L/f"JB0{i}_annotation.csv"); bc=a.spot.str.extract(r"^([ACGT]+)")[0]
    c=xy.loc[bc]; assert not bc.duplicated().any(); a["col"],a["row"]=c["col"].values,c["row"].values
    pos={(x,y):k for k,(x,y) in enumerate(zip(a.col,a.row))}
    e=np.array([(k,pos[(x+dx,y+dy)]) for (x,y),k in pos.items() for dx,dy in((2,0),(1,1),(-1,1)) if (x+dx,y+dy) in pos])
    keep=a.zonationGroup.str.contains("Portal|Central").values; z=a.zonationGroup[keep]
    lab=np.r_[z.str.contains("Portal").values,z.str.contains("Central").values].astype(int)
    for m,t in M.items():
        p=pd.read_csv(L/f"results/JB0{i}_{t}.tsv",sep="\t"); assert len(p)==len(a)
        v=p.to_numpy(float); f=lambda v:np.abs(v[e[:,0]]-v[e[:,1]]).sum(1).mean()/2
        ob=f(v); nu=np.array([f(v[rng.permutation(len(v))]) for _ in range(200)])
        rows.append(dict(slice=f"JB0{i}",method=m,spots=len(a),portal=int(z.str.contains("Portal").sum()),central=int(z.str.contains("Central").sum()),
          auprc=auprc(np.r_[p[PV][keep],p[CV][keep]],lab),neighbour_tv=ob,permuted_tv_mean=nu.mean(),permuted_tv_min=nu.min(),
          max_portal=p[PV].max(),max_central=p[CV].max(),max_lsec=p["LSECs"].max()))
        q=p.copy(); q.insert(0,"method",m); q.insert(0,"zone",a.zonationGroup); q.insert(0,"row",a.row); q.insert(0,"col",a.col); q.insert(0,"slice",f"JB0{i}"); sp.append(q)
r=pd.DataFrame(rows); r.to_csv(HERE/"data/liver_audit.tsv",sep="\t",index=False); d=pd.concat(sp)
d.to_csv(HERE/"data/liver_spot_predictions.tsv.gz",sep="\t",index=False)
zm=d.groupby(["method","zone"])[["Hepatocytes","Kupffercells","Tcells","Cholangiocytes",PV,CV]].mean(); zm.to_csv(HERE/"data/liver_zone_means.tsv",sep="\t")
print(r.to_string()); print(zm.round(4).to_string()); print(d[d.method=="NNLS"].groupby(["slice","zone"]).size())
