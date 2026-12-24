"""Collect every archived metric / trace of the 2026-12-24 experiment archive and
compute the summary statistics used in the manuscript.  Read-only on the records."""
import re, json, hashlib, csv, io
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parents[1]
REC = HERE.parent / "records" / "2026-12-24_complete_experiments"
OUT = HERE / "data"; OUT.mkdir(exist_ok=True)
SC = ["s1_2_rep2","s2_4_rep2","s3_7_rep2","s4_1_rep2","s5_4_rep2","s6_8_rep2","s7_9_rep2"]
MET = ["corr","RMSE","accuracy","balanced_accuracy","sensitivity","specificity","precision","F1","F2","prc","roc","jsd"]
LOW = {"RMSE","jsd"}
N = {}

def rd(p):
    d = pd.read_csv(p, sep=r"\s+")
    assert list(d.columns) == MET and len(d) == 1, p
    return d.iloc[0].to_dict()

# 1. held-out simulations ----------------------------------------------------
H = REC/"heldout_v1"; rows=[]
F = {"NNLS":"metrics_NNLS.tsv","PR-NNLS":"metrics_A5_A.tsv","RCTD":"rctd/metrics_RCTD.tsv",
     "SpatialDWLS":"spatialdwls/metrics_SpatialDWLS.tsv","MuSiC":"music/metrics_MuSiC.tsv",
     "NLSDeconv":"nlsdeconv/metrics_NLSDeconv_SLS.tsv"}
for s in SC:
    for m,f in F.items(): rows.append(dict(scenario=s,method=m,**rd(H/s/f)))
held = pd.DataFrame(rows); held.to_csv(OUT/"heldout_metrics.tsv",sep="\t",index=False)
held.groupby("method")[MET].median().to_csv(OUT/"heldout_medians.tsv",sep="\t")
rk=[]
for k in MET:
    pv=held.pivot(index="scenario",columns="method",values=k)
    r=pv.rank(axis=1,ascending=k in LOW,method="min",na_option="bottom")
    rk.append(r.mean().rename(k))
pd.DataFrame(rk).to_csv(OUT/"heldout_mean_ranks.tsv",sep="\t")
pr=[]
for b in [m for m in F if m!="PR-NNLS"]:
    for k in MET:
        pv=held.pivot(index="scenario",columns="method",values=k)
        a,c=pv["PR-NNLS"],pv[b]; ok=a.notna()&c.notna(); a,c=a[ok],c[ok]; d=a-c
        win=(d<0) if k in LOW else (d>0)
        rel=100*(c-a)/c
        pr.append(dict(baseline=b,metric=k,n=len(d),median_diff=d.median(),min_diff=d.min(),max_diff=d.max(),wins=int(win.sum()),ties=int((d==0).sum()),
             rel_reduction_median=rel.median(),rel_reduction_min=rel.min(),rel_reduction_max=rel.max()))
pd.DataFrame(pr).to_csv(OUT/"heldout_paired_vs_prnnls.tsv",sep="\t",index=False)

# 2. imaging-derived data ----------------------------------------------------
rows=[]
for i in range(7):
    b=REC/"gold_v1"
    src={"NNLS":(b/"fov0/results/NNLS_metrics.tsv") if i==0 else b/f"batch/results/fov{i}_NNLS_metrics.tsv",
         "PR-NNLS":(b/"fov0/results/A5_A_metrics.tsv") if i==0 else b/f"batch/results/fov{i}_A5_A_metrics.tsv",
         "RCTD":b/f"baselines/results/fov{i}_RCTD_metrics.tsv","SpatialDWLS":b/f"baselines/results/fov{i}_SpatialDWLS_metrics.tsv"}
    for m,p in src.items(): rows.append(dict(dataset="cortex_svz",fov=i,method=m,**rd(p)))
    for m,t in [("NNLS","NNLS"),("PR-NNLS","A5_A"),("RCTD","RCTD"),("SpatialDWLS","SpatialDWLS")]:
        rows.append(dict(dataset="olfactory_bulb",fov=i,method=m,**rd(REC/f"gold_v2/results/fov{i}_{t}_metrics.tsv")))
gold=pd.DataFrame(rows); gold.to_csv(OUT/"imaging_metrics.tsv",sep="\t",index=False)
g=gold.groupby(["dataset","method"])[MET].median(); g2=gold.groupby("method")[MET].median(); g2.index=pd.MultiIndex.from_product([["all"],g2.index],names=g.index.names)
pd.concat([g,g2]).to_csv(OUT/"imaging_medians.tsv",sep="\t")
pr=[]
for ds in ["cortex_svz","olfactory_bulb","all"]:
    q=gold if ds=="all" else gold[gold.dataset==ds]
    for b in ["NNLS","RCTD","SpatialDWLS"]:
        for k in MET:
            pv=q.pivot(index=["dataset","fov"],columns="method",values=k); d=(pv["PR-NNLS"]-pv[b]).dropna()
            win=(d<0) if k in LOW else (d>0)
            pr.append(dict(dataset=ds,baseline=b,metric=k,n=len(d),median_diff=d.median(),min_diff=d.min(),max_diff=d.max(),wins=int(win.sum()),ties=int((d==0).sum())))
pd.DataFrame(pr).to_csv(OUT/"imaging_paired_vs_prnnls.tsv",sep="\t",index=False)

# 3. ablation + weight form --------------------------------------------------
rows=[]
for s in SC:
    a=REC/"ablation_v1"/s/"results"
    for m,p in {"NNLS":H/s/"metrics_NNLS.tsv","Threshold only":a/"A0_T_metrics.tsv","Reweighting only":a/"A4_simple_metrics.tsv",
                "PR-NNLS":H/s/"metrics_A5_A.tsv","Inverse-square weights":REC/"weight_v1"/s/"DWLS_style_metrics.tsv"}.items():
        rows.append(dict(scenario=s,arm=m,**rd(p)))
ab=pd.DataFrame(rows); ab.to_csv(OUT/"ablation_metrics.tsv",sep="\t",index=False)
ab.groupby("arm")[MET].median().to_csv(OUT/"ablation_medians.tsv",sep="\t")
pr=[]
for a,b in [("Threshold only","NNLS"),("Reweighting only","NNLS"),("PR-NNLS","NNLS"),("PR-NNLS","Reweighting only"),("PR-NNLS","Threshold only"),("Inverse-square weights","Reweighting only")]:
    for k in MET:
        pv=ab.pivot(index="scenario",columns="arm",values=k); d=pv[a]-pv[b]; win=(d<0) if k in LOW else (d>0); rel=100*d/pv[b]
        pr.append(dict(arm=a,reference=b,metric=k,median_diff=d.median(),min_diff=d.min(),max_diff=d.max(),median_rel_pct=rel.median(),wins=int(win.sum()),ties=int((d==0).sum())))
pd.DataFrame(pr).to_csv(OUT/"ablation_paired.tsv",sep="\t",index=False)

# 4. sensitivity -------------------------------------------------------------
rows=[]
for s in ["s1_1_rep1","s5_1_rep1"]:
    for p in sorted((REC/"sensitivity_v1"/s/"metrics").glob("*.tsv")):
        T,t=re.match(r"T(\d+)_tau(\d+)",p.name).groups(); rows.append(dict(scenario=s,T=int(T),tau=int(t)/100,**rd(p)))
se=pd.DataFrame(rows).sort_values(["scenario","T","tau"]); se.to_csv(OUT/"sensitivity_metrics.tsv",sep="\t",index=False)

# 5. liver -------------------------------------------------------------------
li=pd.read_csv(REC/"liver_v1/liver_metrics.csv"); li["Method"]=li.Method.replace("A5_A","PR-NNLS"); li.to_csv(OUT/"liver_metrics.tsv",sep="\t",index=False)
CT=["Bcells","CentralVeinEndothelialcells","Cholangiocytes","Hepatocytes","Kupffercells","LSECs","Mesothelialcells","PortalVeinEndothelialcells","Tcells"]
rows=[]
for i in range(1,5):
    for m,t in [("NNLS","NNLS"),("PR-NNLS","A5_A"),("RCTD","RCTD"),("SpatialDWLS","SpatialDWLS")]:
        p=pd.read_csv(REC/f"liver_v1/results/JB0{i}_{t}.tsv",sep="\t"); assert set(p.columns)==set(CT)
        rows.append(dict(slice=f"JB0{i}",method=m,n=len(p),zero_rows=int((p.sum(axis=1)==0).sum()),**p[CT].mean()))
lc=pd.DataFrame(rows); lc.to_csv(OUT/"liver_composition_by_slice.tsv",sep="\t",index=False)
ref=pd.read_csv(REC/"liver_v1/reference_composition.csv",index_col=0); ref.columns=[re.sub(r"[/ .&-]","",c) for c in ref.columns]
mc=lc.groupby("method")[CT].mean().T*100; mc.insert(0,"Reference",ref[CT].mean()*100); mc.to_csv(OUT/"liver_mean_composition_pct.tsv",sep="\t")

# 6. traces ------------------------------------------------------------------
def sec(x):
    x=str(x); return sum(float(v)*{"h":3600,"m":60,"s":1,"ms":1e-3}[u] for v,u in re.findall(r"([\d.]+)\s*(ms|h|m|s)",x))
def gb(x):
    m=re.match(r"([\d.]+)\s*(GB|MB|KB)",str(x)); return float(m[1])*{"GB":1,"MB":1/1024,"KB":1/1024**2}[m[2]] if m else np.nan
nm={"A5_A":"PR-NNLS"}
def tr(p):
    d=pd.read_csv(p,sep="\t"); d["label"]=d.name.str.extract(r"\((.*)\)"); d["sec"]=d.realtime.map(sec); d["rss"]=d.peak_rss.map(gb); return d
h=tr(H/"five_methods_runtimes.tsv")
h["method"]=[next(k for k in ["A5_A","SpatialDWLS","RCTD","MuSiC","NNLS"] if k.lower() in l.lower()) for l in h.name]; h["method"]=h.method.replace(nm)
h=h[["dataset","method","status","sec","rss"]]; assert len(h)==35 and (h.status=="COMPLETED").all(); h.to_csv(OUT/"heldout_runtime.tsv",sep="\t",index=False)
rows=[]
for s in ["s1_2_rep2","s5_4_rep2"]:
    d=tr(REC/"timing_v1"/s/"trace.tsv")
    for _,r in d.iterrows():
        m,k=re.match(r"(.*)_rep(\d)",r.label).groups(); rows.append(dict(scenario=s,method=nm.get(m,m),repeat=int(k),order=str(r.submit),sec=r.sec,rss=r.rss,cpu=r["%cpu"]))
ti=pd.DataFrame(rows); ti.to_csv(OUT/"repeated_timing.tsv",sep="\t",index=False)
ts=ti.groupby(["scenario","method"]).agg(sec_median=("sec","median"),sec_min=("sec","min"),sec_max=("sec","max"),rss_median=("rss","median"),rss_min=("rss","min"),rss_max=("rss","max")).reset_index()
for s in ts.scenario.unique():
    b=ts[(ts.scenario==s)&(ts.method=="PR-NNLS")].sec_median.iloc[0]; ts.loc[ts.scenario==s,"ratio_to_prnnls"]=ts.sec_median/b
ts.to_csv(OUT/"repeated_timing_summary.tsv",sep="\t",index=False)
rows=[]
for n in (165,330):
    d=tr(REC/f"scale_v1/n{n}/trace.tsv")
    for _,r in d.iterrows():
        m=re.sub(r"_rep\d","",r.label); rows.append(dict(spots=n,method=nm.get(m,m),sec=r.sec,rss=r.rss,runs=1,**{k:v for k,v in rd(REC/f"scale_v1/n{n}/{m}_metrics.tsv").items() if k in("jsd","RMSE","F1")}))
for _,r in ts[ts.scenario=="s5_4_rep2"].iterrows():
    q=held[(held.scenario=="s5_4_rep2")&(held.method==r.method)].iloc[0]
    rows.append(dict(spots=660,method=r.method,sec=r.sec_median,rss=r.rss_median,runs=3,jsd=q.jsd,RMSE=q.RMSE,F1=q.F1))
pd.DataFrame(rows).to_csv(OUT/"scale.tsv",sep="\t",index=False)
rows=[]
for b in ["NNLS","RCTD","SpatialDWLS","MuSiC"]:
    pv=h.pivot(index="dataset",columns="method",values="sec"); r=pv[b]/pv["PR-NNLS"]; rs=h.pivot(index="dataset",columns="method",values="rss"); q=rs[b]/rs["PR-NNLS"]
    rows.append(dict(baseline=b,time_ratio_median=r.median(),time_ratio_min=r.min(),time_ratio_max=r.max(),rss_ratio_median=q.median(),rss_ratio_min=q.min(),rss_ratio_max=q.max(),total_sec=pv[b].sum()))
pv=h.pivot(index="dataset",columns="method",values="sec"); r=pv["PR-NNLS"]/pv["NNLS"]
rows.append(dict(baseline="PR-NNLS/NNLS",time_ratio_median=r.median(),time_ratio_min=r.min(),time_ratio_max=r.max(),total_sec=pv["PR-NNLS"].sum()))
pd.DataFrame(rows).to_csv(OUT/"heldout_runtime_ratios.tsv",sep="\t",index=False)
h.groupby("method")[["sec","rss"]].median().to_csv(OUT/"heldout_runtime_medians.tsv",sep="\t")

# 7. audit -------------------------------------------------------------------
man=pd.read_csv(REC/"SHA256_MANIFEST.csv",encoding="utf-8-sig"); st=dict(raw=0,crlf=0,lf=0,missing=0,mismatch=0); bad=[]
listed=set()
for _,r in man.iterrows():
    p=REC/r.File.replace("\\","/"); listed.add(str(p))
    if not p.exists(): st["missing"]+=1; bad.append(("missing",r.File)); continue
    b=p.read_bytes(); u=b.replace(b"\r\n",b"\n"); hs=lambda x:hashlib.sha256(x).hexdigest().upper()
    if hs(b)==r.SHA256: st["raw"]+=1
    elif hs(u)==r.SHA256: st["lf"]+=1
    elif hs(u.replace(b"\n",b"\r\n"))==r.SHA256: st["crlf"]+=1
    else:
        # mixed line endings: the byte count fixes how many lines end in LF; test each contiguous block
        L=u.split(b"\n"); n=len(L)-1; k=len(u)+n-int(r.Bytes); hit=False
        if 0<k<n:
            for i in ([0,n-k]+list(range(1,n-k)))[:4000]:
                if hs(b"".join(x+(b"\n" if i<=j<i+k else b"\r\n") for j,x in enumerate(L[:-1]))+L[-1])==r.SHA256: hit=True; break
                if i and hs(b"".join(x+(b"\r\n" if i<=j<i+(n-k) else b"\n") for j,x in enumerate(L[:-1]))+L[-1])==r.SHA256: hit=True; break
        if hit: st["mixed"]=st.get("mixed",0)+1
        else: st["mismatch"]+=1; bad.append(("mismatch",r.File))
chk=[]
for p in REC.rglob("*.tsv"):
    if "metrics" in p.name or "trace" in p.name or "runtime" in p.name or "label" in p.name or "summary" in p.name: continue
    d=pd.read_csv(p,sep="\t")
    if not all(pd.api.types.is_numeric_dtype(t) for t in d.dtypes): d=pd.read_csv(p,sep="\t",index_col=0)
    v=d.to_numpy(float); s=v.sum(1); chk.append(dict(file=str(p.relative_to(REC)).replace("\\","/"),rows=len(d),cols=d.shape[1],nonfinite=int((~np.isfinite(v)).sum()),negative=int((v<0).sum()),max_abs_sum_error=float(np.nanmax(np.abs(s[s!=0]-1))),zero_rows=int((s==0).sum())))
c=pd.DataFrame(chk); c.to_csv(OUT/"prediction_file_audit.tsv",sep="\t",index=False)
reps=[]
for s in ["s1_2_rep2","s5_4_rep2"]:
    for m,q in {"NNLS":"NNLS.tsv","A5_A":"A5_A.tsv","RCTD":"rctd/RCTD.tsv","SpatialDWLS":"spatialdwls/SpatialDWLS.tsv"}.items():
        a=pd.read_csv(H/s/q,sep="\t")
        for k in (1,2,3):
            b=pd.read_csv(REC/"timing_v1"/s/"results"/f"{m}_rep{k}.tsv",sep="\t"); reps.append(dict(scenario=s,method=m,rep=k,max_abs=float(np.abs(a[b.columns].to_numpy()-b.to_numpy()).max())))
rp=pd.DataFrame(reps); rp.to_csv(OUT/"repeat_prediction_agreement.tsv",sep="\t",index=False)
json.dump(dict(manifest=st,manifest_rows=len(man),bad=bad,prediction_files=len(c)),open(OUT/"audit.json","w"),indent=1)
print(st,len(man),bad[:8]); print(c[(c.nonfinite>0)|(c.negative>0)|(c.max_abs_sum_error>1e-4)|(c.zero_rows>0)]); print(rp.groupby(["scenario","method"]).max_abs.max())
