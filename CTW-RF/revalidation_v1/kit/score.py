"""Score a complete fixed panel only. Read held-out prediction metrics after all folds."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from fusion import fit_cv_fusion,make_folds,evaluate_prediction
CORE=['Tangram','RCTD','CellDART','CARD','cell2location','SPOTlight']
ALL=CORE+['SpaDAMA','SpaJoint']
STRATS=['SimpleAverage','GlobalInvRMSE','CellTypeHardSelect','CellTypeInvRMSE','CTW-RF']
def check(t,why):
    if not t: raise ValueError(why)
def matrix(p,gt):
    x=pd.read_csv(p,index_col=0)
    x.columns=x.columns.str.replace('^(?:meanscell_abundance_w_sf_|means_cell_abundance_w_sf_)','',regex=True)
    check(x.index.is_unique and x.columns.is_unique and set(x.columns)==set(gt.columns) and set(x.index)==set(gt.index),str(p)+' axes')
    x=x.loc[gt.index,gt.columns].astype(float)
    check(np.isfinite(x.values).all() and (x.values>=0).all() and (abs(x.sum(1)-1)<1e-4).all(),str(p)+' values')
    return x.div(x.sum(1),axis=0)
def score(wd,gt,preds,names,write=True):
    rows=[evaluate_prediction(m,preds[m],gt) for m in names]
    folds=make_folds(len(gt))
    ids=np.full(len(gt),-1)
    for k,j in enumerate(folds):ids[j]=k
    check((ids>=0).all(),'Unassigned spot')
    if write: pd.Series(ids,index=gt.index,name='fold_zero_based').to_csv(wd/'folds.csv')
    for st in STRATS:
        pred,W,fold_weights=fit_cv_fusion(preds,names,gt,st)
        check(np.allclose(pred.sum(1),1) and np.isfinite(pred.values).all(),'Invalid '+st)
        for w in fold_weights:check(np.allclose(w.sum(0),1) and (w.values>=0).all(),'Invalid weights')
        rows.append(evaluate_prediction(st,pred,gt))
        if write:
            pred.to_csv(wd/(st+'_oof.csv'))
            pd.concat(fold_weights,keys=range(len(fold_weights)),names=['fold','method']).to_csv(wd/(st+'_weights.csv'))
    res=pd.DataFrame(rows).set_index('method')
    if write:
        res.to_csv(wd/'metrics.csv')
        base=res.loc[names,'mean_celltype_RMSE']
        best=base.idxmin()
        gain=1-res.at['CTW-RF','mean_celltype_RMSE']/base.min() if base.min()>0 else None
        dump={'pool':names,'seed':2026,'folds':5,'best_single_descriptive':best,'relative_reduction_vs_best_single':gain,
              'strict_wins_vs_singles':int((res.loc['CTW-RF',gt.columns]<res.loc[names,gt.columns].min()).sum()),
              'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__}
        (wd/'summary.json').write_text(json.dumps(dump,indent=2))
        print(res.iloc[:,:4].to_string())
        print('Best single',best,'Relative reduction',gain)
    return res
def test():
    rng=np.random.default_rng(42)
    gt=pd.DataFrame(rng.dirichlet(np.ones(4),100),columns=list('ABCD'))
    preds={m:pd.DataFrame(rng.dirichlet(np.ones(4),100),columns=gt.columns) for m in ALL}
    s=score(None,gt,preds,ALL,False)
    check(len(s)==13 and np.allclose(s.aggregated_celltype_RMSE,4*s.mean_celltype_RMSE),'Metric test')
    p1=fit_cv_fusion(preds,CORE,gt,'CTW-RF')[0]
    idx=make_folds(len(gt))[0]
    edited=gt.copy()
    edited.iloc[idx]=edited.iloc[idx].values[:,::-1]
    p2=fit_cv_fusion(preds,CORE,edited,'CTW-RF')[0]
    check(np.array_equal(p1.iloc[idx].values,p2.iloc[idx].values),'Held-out fold affected its own fit')
    print('SYNTHETIC FUSION PASS',np.__version__,pd.__version__,scipy.__version__)
if __name__=='__main__':
    if '--test' in sys.argv:test()
    else:
        wd=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/results')
        names=list(json.loads((wd/'provenance.json').read_text()))
        check(sorted(names) in [sorted(CORE),sorted(ALL)],'Unknown panel')
        names=ALL if len(names)==8 else CORE
        gt=pd.read_csv(wd/'truth.csv',index_col=0)
        check(gt.shape==(2000,26) and gt.index.is_unique and np.isfinite(gt.values).all() and (gt.values>=0).all() and np.allclose(gt.sum(1),1),'Truth')
        preds={m:matrix(wd/(m+'.csv'),gt) for m in names}
        score(wd,gt,preds,names)
