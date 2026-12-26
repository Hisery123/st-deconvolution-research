# Phase A (GPU python): nested reference-only benchmark. Never opens B08 spots or truth.
import sys, time; sys.dont_write_bytecode=True
sys.path.append("D:/carr_v3_work/gpu_extra"); sys.path.insert(0,"F:/claude/thesis/st-deconvolution-research/CARR-lite-V2/frontend_v3")
import numpy as np, pandas as pd
from carrfe import common, genes, mapper
from scipy.optimize import nnls
D="D:/carr_v3_work/data/B08_confusable_bg3/"; split=int(sys.argv[1]); depth=int(sys.argv[2]); K=5; NS=1200
ref=common.read_matrix(D+"sc_reference_counts.csv"); lab=common.read_labels(D+"sc_reference_labels.csv").loc[ref.index]
X=ref.to_numpy(float); L=lab.to_numpy(str); n=pd.Series(L).value_counts(); types=sorted(t for t in n.index if n[t]>=10)
keep=np.isin(L,types); X,L=X[keep],L[keep]
rng=np.random.default_rng(100+split)
test=common.split_reference(pd.Series(L,index=np.arange(len(L)).astype(str)),0.30,100+split).to_numpy()
Q=common.type_profiles(X[test],L[test],types); Rx,Rl=X[~test],L[~test]
levels=[0,.005,.01,.03,.05,.10]; cond=[(t,a) for t in range(len(types)) for a in levels]; T=np.zeros((NS,len(types))); tgt=np.zeros(NS,int); ab=np.zeros(NS)
for i in range(NS):
    t,a=cond[i%len(cond)]; m=int(round(200*a)); bg=rng.choice([j for j in range(len(types)) if j!=t],3,replace=False)
    T[i,bg]=rng.multinomial(200-m,rng.dirichlet(np.ones(3)))/200; T[i,t]=m/200; tgt[i]=t; ab[i]=a
E=T@Q; Y=np.stack([rng.multinomial(depth,e/e.sum()) for e in E]).astype(np.float32)
s=pd.Series(Rl,index=np.arange(len(Rl)).astype(str))
folds=np.zeros(len(Rl),int)
for t in types:
    c=np.flatnonzero(Rl==t); folds[rng.permutation(c)]=(np.arange(len(c))+rng.integers(K))%K
plans=[("single",common.split_reference(s,0.4,split).to_numpy())]+[("cf%d"%k,folds==k) for k in range(K)]
save=dict(Y=Y,T=T,tgt=tgt,ab=ab,types=np.array(types),genes=np.array(ref.columns,str)); t0=time.time()
for name,g in plans:
    tr,tru,_=common.simulate_training_spots(Rx[g],Rl[g],types,types,[depth],NS,split*10+len(save))
    M,ml=Rx[~g],Rl[~g]; st=genes.GeneStatistics(M,ml,types,depth); ok=(M.sum(0)>0)&(tr.sum(0)>0)&(Y.sum(0)>0)
    mask=genes.top_variance(st,ok); w=genes.reliability_weight(st); share=st.n/st.n.sum(); nm=common.normalize_rows(M)*1e4
    save[name+"_tr"]=tr; save[name+"_truth"]=tru.to_numpy(); save[name+"_prof"]=common.type_profiles(M,ml,types)
    for role,Z in (("train",tr),("test",Y)):
        m,_=mapper.map_cells(nm[:,mask],Z[:,mask],seed=split,device="cuda"); save[f"{name}_A_{role}"]=mapper.cell_type_proportions(m,ml,types)
        m,_=mapper.map_cells(st.mean[:,mask]*1e4,Z[:,mask],w[mask],source_density=share,lambda_g2=1.,seed=split,device="cuda"); save[f"{name}_PC_{role}"]=common.normalize_rows((m*share[:,None]).T)
        q,r=np.linalg.qr(st.mean[:,mask].T); y=common.normalize_rows(Z[:,mask])@q; save[f"{name}_NNLS_{role}"]=common.normalize_rows(np.stack([nnls(r,v)[0] for v in y]))
np.savez(f"n{split}_{depth}.npz",**save); print(split,depth,"done",round(time.time()-t0,1),flush=True)
