"""Read-only validation of a private handoff ZIP. Use Python 3.10+, pandas and NumPy."""
import argparse, hashlib, json, zipfile
import pandas as pd
import numpy as np
from ctwrf_rebuild_v1 import HASH

def check(ok, msg):
    if not ok: raise ValueError(msg)

def verify(z):
    def read(name,**kw):
        with z.open(name+'.csv') as f: return pd.read_csv(f,**kw)
    def digest(name):
        h=hashlib.sha256()
        with z.open(name) as f:
            for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
        return h.hexdigest()
    check(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,'ZIP entries or CRC')
    manifest=json.loads(z.read('audit/sha256.json'))
    check(set(manifest)=={k for k in z.namelist() if not k.startswith('audit/')},'Incomplete manifest')
    for k,h in manifest.items():check(digest(k)==h,k)
    print('Manifest PASS',len(manifest),flush=True)
    for k,h in HASH.items():check(digest('source/cortex_svz_'+k+'.csv').upper()==h,k)
    cfg=json.loads(z.read('corrected/build_config.json'))
    for k,h in cfg['outputs'].items():check(digest('corrected/'+k).upper()==h,k)
    c=read('source/cortex_svz_cellcentroids')
    a=read('source/cortex_svz_cell_type_annotations')
    x=read('source/cortex_svz_counts')
    check(np.array_equal(a['index'],np.arange(913)) and x.shape==(913,10000),'Source')
    uid='FOV'+c['Field of View'].astype(str)+'_C'+c['Cell ID'].astype(str)
    count=c.groupby([c['Field of View'],c.X//250,c.Y//250])['Cell ID'].transform('size')
    ix=np.flatnonzero(count.to_numpy()>=2)
    m=read('corrected/sc_reference_labels',index_col=0)
    r=read('corrected/sc_reference_counts',index_col=0)
    check(uid.is_unique and len(ix)==836 and np.array_equal(ix,m.source_row) and np.array_equal(uid.iloc[ix],m.index),'Row mapping')
    check(np.array_equal('L'+a.louvain.iloc[ix].astype(str),m.label) and m.label.nunique()==26,'Labels')
    check(r.index.equals(m.index) and r.columns.equals(x.columns) and np.array_equal(r.values,x.values[ix]),'Counts')
    check(np.unique(r.values,axis=0).shape[0]==836,'Duplicate reference')
    print('Reference PASS',r.shape,m.label.nunique(),flush=True)
    d=read('corrected/spot_membership')
    ids=pd.Index(['SYN%05d'%i for i in range(2000)])
    check(np.array_equal(d.spot_id,ids.repeat(8)) and np.array_equal(d.draw,np.tile(np.arange(1,9),2000)),'Draws')
    look=m.loc[d.cell_uid]
    check(np.array_equal(d.source_row,look.source_row) and np.array_equal(d.label,look.label),'Membership')
    gt=pd.crosstab(d.spot_id,d.label)
    for suffix,factor in [('_counts',1),('',8)]:
        actual=read('corrected/pseudo_spot_ground_truth'+suffix,index_col=0)
        check(actual.index.equals(ids) and gt.index.equals(ids) and gt.columns.equals(actual.columns) and np.array_equal(actual.values*factor,gt.values),'Truth'+suffix)
    loc=read('corrected/pseudo_spot_locations',index_col=0)
    check(loc.index.equals(ids) and loc.n_cells.eq(8).all() and np.isfinite(loc[['x','y']]).all().all(),'Coordinates')
    picks=d.source_row.to_numpy().reshape(2000,8)
    start=0
    with z.open('corrected/pseudo_spot_expression.csv') as f:
        for chunk in pd.read_csv(f,index_col=0,chunksize=200):
            end=start+len(chunk)
            check(chunk.index.equals(ids[start:end]) and chunk.columns.equals(x.columns),'Axes')
            check(np.array_equal(chunk.values,x.values[picks[start:end]].sum(axis=1)),'Mixture counts')
            start=end
    check(start==2000,'Length')
    print('Mixtures PASS',start,'spots',len(d),'draws. Shared pool only. No model run.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive')
    with zipfile.ZipFile(p.parse_args().archive) as z:verify(z)
