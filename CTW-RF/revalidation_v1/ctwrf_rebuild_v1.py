"""CTW-RF paired audit. Run in carr/tangram-gpu:v1 with /data read-only and /out writable."""
from pathlib import Path
import hashlib, json, shutil, datetime
import numpy as np
import pandas as pd

HASH = {
"counts":"88058784FF5ADE54E6FE11E8E2F3885E07CACF98304399CC06D5CC59605AB9BF",
"cellcentroids":"DF6A9DCEE35F8946AAEC9CBC6DF8873FE24DCF5E1098C7615BC825B8A5E95112",
"cell_type_annotations":"4CB55CB3999AEA0D58432EFFB83FF3A54C8495CD9E07C2BE19C674E8E1121680"}
def check(ok, msg):
    if not ok: raise ValueError(msg)
def read(p):
    return pd.read_csv(p,index_col=0)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

def prepare(root):
    paths={k:root/('cortex_svz_'+k+'.csv') for k in HASH}
    for k,p in paths.items(): check(digest(p)==HASH[k], 'Changed source: '+str(p))
    x,c,a=[pd.read_csv(p) for p in paths.values()]
    check(x.shape==(913,10000) and len(c)==len(a)==913,'Dimensions')
    check(np.array_equal(a['index'],np.arange(913)),'Annotation order')
    v=x.to_numpy()
    check(np.isfinite(v).all() and (v>=0).all() and (v==np.floor(v)).all() and (v.sum(1)>0).all(),'Counts')
    check(not c.isna().any().any() and not a.isna().any().any(),'Missing metadata')
    f=c['Field of View']
    check(np.array_equal(f,np.repeat(range(7),[118,108,90,106,101,281,109])),'FOV blocks')
    check(np.array_equal(c['Cell ID'],c.groupby('Field of View').cumcount()+1),'Local ID order')
    c['source_row']=np.arange(len(c))
    c['cell_uid']='FOV'+f.astype(str)+'_C'+c['Cell ID'].astype(str)
    c['cell_id']=c['Cell ID']
    c['label']='L'+a['louvain'].astype(str)
    c['bin_x']=(c.X//250).astype(int)
    c['bin_y']=(c.Y//250).astype(int)
    c['bin_size']=c.groupby(['Field of View','bin_x','bin_y']).cell_uid.transform('size')
    c['retained']=c.bin_size.ge(2)
    m=c.loc[c.retained].copy().set_index('cell_uid',verify_integrity=True)
    ref=x.iloc[m.source_row.to_numpy()].copy()
    ref.index=m.index
    check(len(m)==836 and not ref.duplicated().any(),'Reference rows')
    check(m.label.nunique()==26 and m.label.value_counts().min()==7,'Clusters')
    check(m.groupby(['Field of View','bin_x','bin_y']).ngroups==218,'Spatial bins')
    check(np.array_equal(m.groupby('Field of View').size(),[105,95,78,92,88,277,101]),'FOV counts')
    check(np.array_equal(m.label,'L'+a.set_index('index').loc[m.source_row,'louvain'].astype(str)),'Lookup')
    return ref,m,c

def draw(ref,m,n=2000):
    check(ref.index.is_unique and ref.index.equals(m.index),'Reference ID alignment')
    rng=np.random.default_rng(2026)
    labels=m.label.to_numpy()
    types=sorted(set(labels))
    pools={t:np.flatnonzero(labels==t) for t in types}
    xy=m[['X','Y']].to_numpy(dtype=float)
    ids=pd.Index(['SYN%05d'%i for i in range(n)],name='spot_id')
    picks=np.empty((n,8),int)
    loc=np.empty((n,2))
    expr=np.empty((n,ref.shape[1]),np.float32)
    X=ref.to_numpy(dtype=np.float32)
    for i in range(n):
        picks[i]=[rng.choice(pools[rng.choice(types)]) for j in range(8)]
        expr[i]=X[picks[i]].sum(axis=0)
        loc[i]=xy[picks[i]].mean(axis=0)+[rng.normal(0,1e-3),rng.normal(0,1e-3)]
    y=labels[picks]
    gt=pd.DataFrame({t:(y==t).sum(1) for t in types},index=ids)
    spots=pd.DataFrame(expr,index=ids,columns=ref.columns)
    coords=pd.DataFrame(dict(fov=-1,x=loc[:,0],y=loc[:,1],n_cells=8),index=ids)
    return spots,gt,coords,picks

def replay(old):
    ref=read(old/'sc_reference_counts.csv')
    meta=read(old/'sc_reference_labels.csv').loc[ref.index]
    spots,gt,coords,_=draw(ref,meta)
    result={}
    for name,pred in [('expression',spots),('ground_truth_counts',gt),('ground_truth',gt/8),('locations',coords)]:
        actual=read(old/('pseudo_spot_'+name+'.csv'))
        check(actual.index.equals(pred.index) and actual.columns.equals(pred.columns),'Old axes: '+name)
        same=(np.allclose(pred,actual,atol=1e-9,rtol=0) if name=='locations' else np.array_equal(pred,actual))
        result[name]=bool(same)
        print('Historical replay',name, bool(same),flush=True)
    return result

def write_new(out,ref,m,c):
    spots,gt,coords,picks=draw(ref,m)
    out.mkdir(exist_ok=False)
    c.to_csv(out/'filter_manifest.csv',index=False)
    ref.to_csv(out/'sc_reference_counts.csv')
    m.to_csv(out/'sc_reference_labels.csv')
    m.to_csv(out/'cell_metadata_merged.csv')
    for key,df in [('expression',spots),('ground_truth_counts',gt),('ground_truth',gt/8),('locations',coords)]:
        df.to_csv(out/('pseudo_spot_'+key+'.csv'))
    members=pd.DataFrame(dict(spot_id=spots.index.repeat(8),draw=np.tile(np.arange(1,9),len(spots)),
        cell_uid=m.index.to_numpy()[picks.ravel()],source_row=m.source_row.to_numpy()[picks.ravel()],
        label=m.label.to_numpy()[picks.ravel()]))
    members.to_csv(out/'spot_membership.csv',index=False)
    saved=pd.read_csv(out/'spot_membership.csv')
    r=read(out/'sc_reference_counts.csv')
    l=read(out/'sc_reference_labels.csv')
    check(r.equals(ref) and l.index.equals(r.index) and l.label.equals(m.label),'Reference round trip')
    check(np.array_equal(l.loc[saved.cell_uid,'source_row'],saved.source_row),'Membership source')
    check(np.array_equal(l.loc[saved.cell_uid,'label'],saved.label),'Membership labels')
    totals=pd.crosstab(saved.spot_id,saved.label).reindex(index=gt.index,columns=gt.columns,fill_value=0)
    check(totals.eq(read(out/'pseudo_spot_ground_truth_counts.csv')).all().all() and totals.sum(1).eq(8).all(),'Truth counts')
    check((totals/8).equals(read(out/'pseudo_spot_ground_truth.csv')),'Fractions')
    ix=r.index.get_indexer(saved.cell_uid).reshape(-1,8)
    X=r.to_numpy(dtype=np.int64)
    pos=0
    for part in pd.read_csv(out/'pseudo_spot_expression.csv',index_col=0,chunksize=32):
        end=pos+len(part)
        check(part.index.equals(gt.index[pos:end]) and part.columns.equals(r.columns),'Spot axes')
        check(np.array_equal(part,X[ix[pos:end]].sum(1)),'Spot expression')
        pos=end
    check(pos==2000,'Spot number')
    print('Reference:',ref.shape,'Clusters:',len(gt.columns),'Spots:',pos,'Draws:',len(saved))

def main():
    root=Path('/data')
    ref,m,c=prepare(root)
    print('Input fingerprints and filtering passed',flush=True)
    old=root/'self_benchmark_cortex_svz_2000spots'
    result=replay(old)
    check(all(result.values()),'Old replay mismatch. No new data written. Keep historical files unchanged.')
    out=Path('/out')/('row_order_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    print('Output:',out,flush=True)
    write_new(out,ref,m,c)
    shutil.copyfile(__file__,out/'ctwrf_rebuild_v1.py')
    cfg=dict(seed=2026,n_mix_cells=8,n_spots=2000,sampling_mode='balanced_celltype',expr_mode='sum_counts',
        n_cells_reference=836,n_genes=10000,n_cell_types=26,cell_types=sorted(m.label.unique().tolist()),
        label_col='label',x_col='X',y_col='Y',bin_size=250,min_cells_per_bin=2,source_sha256=HASH,
        source_mapping='Candidate alignment by original row number. Biological correspondence not independently established.',
        scope='Shared reference, balanced with replacement, synthetic coordinates. Not a cell-disjoint test.',
        old_replay=result,numpy=np.__version__,pandas=pd.__version__,
        old_sha256={p.name:digest(p) for p in old.glob('*.csv')},
        outputs={p.name:digest(p) for p in out.iterdir() if p.is_file()})
    (out/'build_config.json').write_text(json.dumps(cfg,indent=2))
    print('BUILD AND ROUNDTRIP PASSED')
if __name__=='__main__': main()
