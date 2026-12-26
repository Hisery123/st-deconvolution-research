# Phase B: compare calibrators on the nested benchmark (reference cells only).
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,"F:/claude/thesis/st-deconvolution-research/CARR-lite-V2/frontend_v3")
import numpy as np, pandas as pd
from carrfe import backend, metrics
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
F=backend.FEATURES; f=sys.argv[1]; z=np.load(f); types=list(z["types"]); K=5; tgt,ab=z["tgt"],z["ab"]; N=len(tgt); rng=np.random.default_rng(0)
HARD={"L3","L4","L5","L6","L9","L11","L13","L18"}; rows=[]
def feats(name,arm):
    prof=pd.DataFrame(z[name+"_prof"],index=types,columns=z["genes"]); out=[]
    for role,Z in (("train",z[name+"_tr"]),("test",z["Y"])):
        t,_=backend.build_features(z[f"{name}_{arm}_{role}"],Z,prof,types); t["ti"]=t["target"].map({x:i for i,x in enumerate(types)})
        if role=="train":
            pick=np.stack([np.r_[i%len(types),rng.choice(np.delete(np.arange(len(types)),i%len(types)),2,False)] for i in range(N)]); sel=np.zeros((N,len(types)),bool); sel[np.arange(N)[:,None],pick]=True
            t=t[sel[t["spot"],t["ti"]]].copy(); t["y"]=z[name+"_truth"][t["spot"],t["ti"]]
        else: t=t[t["ti"].to_numpy()==tgt[t["spot"]]].sort_values("spot").copy()
        out.append(t.reset_index(drop=True))
    return out
def carr(tr,seed=0):
    t=tr.copy(); t["truth_abundance"]=t["y"]; t["delta"]=t["y"]-t["base_target"]; t["presence"]=(t["y"]>0).astype(int); m=backend.ORIGINAL.fit_models(t,seed)
    return lambda te: backend.predict(te.assign(target="x"),m)["Gate"].to_numpy()
def lin(tr):
    b=np.polyfit(tr["base_target"],tr["y"],1); return lambda te: np.clip(np.polyval(b,te["base_target"]),0,None)
def ridge(tr):
    m=make_pipeline(StandardScaler(),RidgeCV(np.logspace(-2,4,13))).fit(tr[F],tr["y"]); return lambda te: np.clip(m.predict(te[F]),0,None)
def score(arm,name,s):
    hard=np.isin(np.array(types)[tgt],list(HARD)); T=np.array(types)[tgt]
    for g,k in (("all",np.ones(N,bool)),("hard",hard),("easy",~hard)):
        e=s[k]-ab[k]; rows.append(dict(file=f,arm=arm,cal=name,group=g,AUROC=metrics.macro_auroc(s[k],T[k],ab[k],metrics.DETECTABLE),RMSE=np.sqrt((e**2).mean()),skill=1-(e**2).mean()/np.var(ab[k]),r=np.corrcoef(s[k],ab[k])[0,1]))
for arm in ("A","PC","NNLS"):
    tr,te=feats("single",arm); score(arm,"1 Base",te["base_target"].to_numpy()); score(arm,"1 CARR",carr(tr)(te)); score(arm,"1 linear",lin(tr)(te)); score(arm,"1 ridge",ridge(tr)(te))
    P=[feats(f"cf{k}",arm) for k in range(K)]; base=np.mean([p[1]["base_target"] for p in P],0); score(arm,"5 Base",base)
    allt=pd.concat([p[0] for p in P],ignore_index=True)
    for nm,fit in (("CARR",carr),("linear",lin),("ridge",ridge)):
        m=fit(allt); score(arm,"5 "+nm,np.mean([m(p[1]) for p in P],0))
    # leave-one-fold-out weight between Base and CARR, minimising squared error
    num=den=0
    for k in range(K):
        m=carr(pd.concat([P[j][0] for j in range(K) if j!=k],ignore_index=True)); t=P[k][0]; d=m(t)-t["base_target"]; num+=(d*(t["y"]-t["base_target"])).sum(); den+=(d**2).sum()
    lam=float(np.clip(num/den,0,1)); m=carr(allt); score(arm,"5 CARR lofo",base+lam*(np.mean([m(p[1]) for p in P],0)-base)); rows[-1]["lam"]=lam
pd.DataFrame(rows).to_csv(f.replace(".npz",".csv"),index=False); print(f,"ok",flush=True)
