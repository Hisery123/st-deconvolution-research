"""Post-hoc diagnostics from archived predictions (no refitting): change of the estimate
between iteration counts, number of types returned per spot, SpatialDWLS empty rows, and
the residual hash check of the archive for scripts with mixed line endings."""
from pathlib import Path
import numpy as np, pandas as pd, itertools, hashlib
HERE=Path(__file__).resolve().parents[1]; R=HERE.parent/"records/2026-12-24_complete_experiments"
rows=[]
for s in ("s1_1_rep1","s5_1_rep1"):
    P={t:pd.read_csv(R/f"sensitivity_v1/{s}/results/T{t:02d}_tau02.tsv",sep="\t") for t in (0,1,2,3,5,7,10)}
    for t in (0,1,2,3,5,7):
        d=0.5*np.abs(P[t].to_numpy()-P[10][P[t].columns].to_numpy()).sum(1)
        rows.append(dict(scenario=s,T=t,mean_tv_to_T10=d.mean(),median=np.median(d),q95=np.quantile(d,.95),max=d.max(),spots=len(d)))
c=pd.DataFrame(rows); c.to_csv(HERE/"data/convergence_tv.tsv",sep="\t",index=False); print(c.to_string())
F={"NNLS":"NNLS.tsv","PR-NNLS":"A5_A.tsv","RCTD":"rctd/RCTD.tsv","SpatialDWLS":"spatialdwls/SpatialDWLS.tsv","MuSiC":"music/MuSiC.tsv","NLSDeconv":"nlsdeconv/NLSDeconv_SLS.tsv"}
rows=[]
for s in ["s1_2","s2_4","s3_7","s4_1","s5_4","s6_8","s7_9"]:
    for m,f in F.items():
        d=pd.read_csv(R/f"heldout_v1/{s}_rep2/{f}",sep="\t")
        if not all(pd.api.types.is_numeric_dtype(t) for t in d.dtypes): d=pd.read_csv(R/f"heldout_v1/{s}_rep2/{f}",sep="\t",index_col=0)
        v=d.to_numpy(float); rows.append(dict(scenario=s,method=m,spots=len(v),types=v.shape[1],types_called=(np.round(v,2)>0).sum(1).mean(),empty_rows=int((v.sum(1)==0).sum()),min_value=v.min()))
e=pd.DataFrame(rows); e.to_csv(HERE/"data/heldout_prediction_shape.tsv",sep="\t",index=False)
print(e.pivot(index="scenario",columns="method",values="types_called").round(2)); print(e[(e.empty_rows>0)|(e.min_value<0)].to_string()); print(e[e.method=="NNLS"][["scenario","spots","types"]])
u=(R/"ablation_v1/run_A0_T.R").read_bytes().replace(b"\r\n",b"\n").split(b"\n"); n=len(u)-1; T="6C7D603FC9445379B7773D5CCA6B1817E53EC769A520EE075669049B2DB7BA35"
hit=None
for k in (3,4,5):
    for w in itertools.combinations(range(n),k):
        for tail in (b"\n",b"\r\n"):
            s=b"".join(x+(b"\n" if i in w else b"\r\n") for i,x in enumerate(u[:-1]))+u[-1]
            if len(s)!=2268: break
            if hashlib.sha256(s).hexdigest().upper()==T: hit=w
            break
        if hit: break
    if hit: break
print("A0_T hash with LF lines:",hit)
