import os,sys,ast,tempfile,shutil,contextlib,io
from pathlib import Path
sys.path.insert(0,'kit')
import runner as r,score,pandas as pd,numpy as np
from unittest.mock import patch
temp=Path(tempfile.mkdtemp())
r.OUT=temp/'jobs'
r.DATA=temp/'data'
r.DATA.mkdir()
r.PACKAGES={n:temp/n for n in r.PACKAGES}
for p in r.PACKAGES.values():p.mkdir()
for name in r.CONFIG:
    for probe in (False,True):
        path=r.fresh(name)
        with patch.object(shutil,'which',return_value='mock.exe'):
            commands,env=r.prep(name,path,probe)
        for f in path.glob('*.py'):
            compile(f.read_bytes(),str(f),'exec')
            for n in ast.walk(ast.parse(f.read_bytes())):
                if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(n.value)<220:
                    assert 'pseudo_spot_ground_truth.csv' not in n.value and 'D:/Research' not in n.value,(f,n.value)
        assert not any('ground_truth' in str(a) for a in commands)
print('16 task and probe command setups OK')
ids=['SYN%05d'%i for i in range(2000)]
types=sorted('L'+str(i) for i in range(1,27))
rng=np.random.default_rng(2026)
def gen(): return pd.DataFrame(rng.dirichlet(np.ones(26),len(ids)),index=ids,columns=types)
for f in r.FILES:(r.DATA/f).write_text('input')
(r.DATA/'build_config.json').write_text('{}')
gen().to_csv(r.DATA/'pseudo_spot_ground_truth.csv')
def fake(argv,wd,env,log,timeout=None):
    f=wd/'predictions'/((wd.parent.name if wd.parent.name!='cell2location' else 'Cell2location')+'_self_benchmark.csv')
    v=gen()
    if wd.parent.name=='cell2location': v.columns=['meanscell_abundance_w_sf_'+c for c in types]
    v.to_csv(f)
with patch.object(r,'cmd',fake),patch.object(shutil,'which',return_value='mock.exe'):
    for name in r.CONFIG:r.run(name,types,ids)
    for name in r.CONFIG:assert r.locate(name,types,ids)
def sim(wd):
    gt=pd.read_csv(wd/'truth.csv',index_col=0)
    names=score.ALL if 'SpaDAMA' in r.get(wd/'provenance.json') else score.CORE
    preds={m:score.matrix(wd/(m+'.csv'),gt) for m in names}
    with contextlib.redirect_stdout(io.StringIO()):s=score.score(wd,gt,preds,names)
    assert len(s)==len(names)+5
    (wd/'score.log').write_text('simulated validation pass')
with patch.object(r,'docker',sim):
    for names in [score.CORE,score.ALL]:r.evaluate(names,types,ids)
f=r.locate('Tangram',types,ids)
for mod in ['duplicate','missing','nonfinite','sum','label']:
    v=gen()
    if mod=='duplicate':v.index=[ids[0]]*len(v)
    if mod=='missing':v=v.iloc[1:]
    if mod=='nonfinite':v.iloc[0,0]=np.inf
    if mod=='sum':v.iloc[0]=0
    if mod=='label':v.columns=['Q']*len(types)
    v.to_csv(f)
    try:r.validate(f,types,ids)
    except ValueError:pass
    else: raise Exception(mod)
    assert not r.locate('Tangram',types,ids)
print('bad outputs and stale reuse rejected')
shutil.rmtree(temp)
