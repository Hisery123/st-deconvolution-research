"""CTW-RF Windows dispatcher. Standard library only. Does not launch training in check mode."""
from pathlib import Path
import csv, hashlib, json, os, re, shutil, subprocess as sp, sys, time, uuid, traceback, math
from datetime import datetime
ROOT=Path(__file__).resolve().parent
BASE=Path(os.environ.get('CTW_BASE','D:/Research/CTWRF_revalidation_v1'))
DATA=Path(os.environ.get('CTW_DATA',BASE/'row_order_20261228T125358Z'))
OUT=BASE/'batch_v1'
LIB=Path(os.environ.get('CTW_CONDA','D:/ProgramData/miniconda3'))
METHODS=Path(os.environ.get('CTW_METHODS','D:/Research/STdeconv_benchmark/methods'))
IMAGE='carr/tangram-gpu:v1'
CONFIG={
'Tangram':('Tangram','run_tangram_self_benchmark.py','--seed 0 --num_epochs 500 --mode cells --density_prior rna_count_based --device cpu --max_genes 3000','import torch,tangram,anndata,pandas,numpy'),
'CARD':('standalone','run_CARD_self_benchmark.R','','CARD Matrix MuSiC'),
'SPOTlight':('SPOTlight','SPOTlight.R','--seed 0 --cl_n 3 --hvg 2000 --ntop NULL --transf uv --method nsNMF --min_cont 0','SPOTlight Seurat SeuratObject Matrix'),
'CellDART':('CellDART-GPU','run_self_benchmark_baseline.py','','import scanpy,tensorflow; from CellDART import da_cellfraction; from CellDART.utils import random_mix'),
'RCTD':('RCTD','run_RCTD_generic_benchmark.R','--max_cores 1 --doublet_mode doublet --CELL_MIN_INSTANCE 2','spacexr Matrix'),
'cell2location':('cell2loc_env','run_cell2location_self_benchmark.py','--seed 0 --ref_max_epochs 250 --map_max_epochs 20000 --n_cells_per_location 6 --posterior_samples 1000','import scvi,cell2location,matplotlib.pyplot; from cell2location.models import RegressionModel; from cell2location.utils.filtering import filter_genes'),
'SpaDAMA':('spadama-gpu','run_spadama_self2000_minimal_full.py','','import torch,pytorch_revgrad; assert torch.cuda.is_available(); import run_spadama_self2000_minimal_full as s; s.load_spadama_class()'),
'SpaJoint':('spajoint_env','run_spajoint_self2000.py','','import scanpy,torch,squidpy; from SpaJoint.SpaJoint import SpaJoint')}
AUX='prepare_spajoint_self2000_h5ad.py'
FILES=['sc_reference_counts.csv','sc_reference_labels.csv','pseudo_spot_expression.csv','pseudo_spot_locations.csv']
PACKAGES={'SpaDAMA':METHODS/'SpaDAMA/SpaDAMA_github/SpaDAMA','SpaJoint':Path(os.environ.get('CTW_SPAJOINT','D:/Research/SpaJoint/SpaJoint')),'CellDART':METHODS/'CellDART_original/CellDART'}
def need(cond,msg):
    if not cond: raise ValueError(msg)
def dump(file,value):
    file.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()
def get(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def audit():
    cfg=get(DATA/'build_config.json')
    need([cfg[x] for x in ('seed','n_spots','n_mix_cells','n_cells_reference','n_cell_types','n_genes','sampling_mode','expr_mode')]==[2026,2000,8,836,26,10000,'balanced_celltype','sum_counts'],'Build config mismatch')
    if cfg.get('build_mode')=='portable_no_history':
        need(cfg['old_replay'] is None and cfg['builder_sha256']==sha(ROOT.parent/'ctwrf_rebuild_v1.py').upper(),'Portable builder mismatch')
        print('Portable build: historical replay NOT RUN')
    else:
        need(len(cfg['old_replay'])==4 and all(cfg['old_replay'].values()),'Replay mismatch')
    for f in FILES+['pseudo_spot_ground_truth.csv','pseudo_spot_ground_truth_counts.csv','spot_membership.csv']:
        need(sha(DATA/f)==cfg['outputs'][f].lower(),'Input changed: '+f)
    with (DATA/FILES[1]).open(encoding='utf-8-sig') as h: labels=list(csv.DictReader(h))
    need(len(labels)==len({r['cell_uid'] for r in labels})==836,'Reference IDs')
    need(len({r['source_row'] for r in labels})==836,'Source rows')
    types=sorted(set(r['label'] for r in labels))
    need(types==sorted('L'+str(i) for i in range(1,27)),'Labels')
    with (DATA/FILES[3]).open(encoding='utf-8-sig') as h: ids=[r['spot_id'] for r in csv.DictReader(h)]
    need(ids==['SYN%05d'%i for i in range(2000)],'Spot IDs')
    print('INPUT PASS 836 x 10000, 26 clusters, 2000 spots, 16000 draws',flush=True)
    return types,ids

def validate(path,types,ids):
    with path.open(encoding='utf-8-sig',newline='') as h:
        rows=csv.reader(h)
        head=next(rows)[1:]
        names=[re.sub('^(?:meanscell_abundance_w_sf_|means_cell_abundance_w_sf_)','',c.strip()) for c in head]
        need(sorted(names)==sorted(types),'Class names differ: '+repr(head))
        seen=set()
        totals=[0.0]*len(types)
        err=0
        for line in rows:
            need(len(line)==len(types)+1 and line[0] not in seen,'Duplicate or malformed row')
            seen.add(line[0])
            v=list(map(float,line[1:]))
            need(all(math.isfinite(z) and z>=0 for z in v),'Invalid values: '+line[0])
            err=max(err,abs(sum(v)-1))
            need(err<0.0001,'Row total differs from one: '+line[0])
            totals=[x+y for x,y in zip(totals,v)]
    need(seen==set(ids),'Spot ID mismatch')
    return dict(columns=names,rows=len(seen),max_sum_error=err,zero_columns=[c for c,z in zip(names,totals) if z==0])

def fresh(tag):
    wd=OUT/tag/(datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6])
    wd.mkdir(parents=True)
    return wd

def cmd(argv,wd,env,log,timeout=None):
    with log.open('wb') as h:
        h.write((sp.list2cmdline([str(i) for i in argv])+'\n').encode()); h.flush()
        result=sp.run(list(map(str,argv)),cwd=wd,env=env,stdout=h,stderr=sp.STDOUT,timeout=timeout)
    if result.returncode:
        print(log.read_text(encoding='utf8',errors='replace')[-1050:])
        raise RuntimeError('exit '+str(result.returncode)+' see '+str(log))

def prep(name,wd,probe):
    envname,filename,opts,imports=CONFIG[name]
    isR=filename.endswith('.R')
    scripts=[filename] if name!='SpaJoint' else [AUX,filename]
    for f in scripts:
        shutil.copyfile(ROOT/'adapters'/f,wd/f)
        if f.endswith('.py'): compile((wd/f).read_bytes(),f,'exec')
    if name in PACKAGES:
        source=PACKAGES[name]
        if source.is_dir():
            for item in source.rglob('*.py'):
                rel=item.relative_to(source)
                if any(t.lower() in ('result','results','data','build','.git','__pycache__') for t in rel.parts): continue
                dest=wd/'module'/source.name/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(item,dest)
        elif name!='CellDART': raise FileNotFoundError(source)
    env=os.environ.copy()
    for k in ('PYTHONHOME','R_HOME','CONDA_PREFIX','VIRTUAL_ENV','PYTHONPATH'): env.pop(k,None)
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONUNBUFFERED='1',MPLBACKEND='Agg',
               PYTHONPATH=str(wd/'module'),MPLCONFIGDIR=str(wd/'mpl'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    if isR:
        if name=='CARD':
            r=Path('D:/R/R-4.5.1/bin/Rscript.exe')
            if not r.exists():
                alt=shutil.which('Rscript.exe')
                need(alt,'Missing CARD Rscript: '+str(r))
                r=Path(alt)
            prefix=[r]
        else:
            prefix=[LIB/'Scripts/conda.exe','run','--no-capture-output','-n',envname,'Rscript']
        if probe:
            funcs={'CARD':['createCARDObject','CARD_deconvolution'],'SPOTlight':['spotlight_deconvolution'],'RCTD':['create.RCTD','run.RCTD','SpatialRNA','Reference']}[name]
            code='\n'.join('library('+k+'); print(packageVersion("'+k+'"))' for k in imports.split())
            code+='\ninvisible(parse(file="'+filename+'",encoding="UTF-8"))\n'
            code+='\n'.join('stopifnot(exists("'+k+'",mode="function"))' for k in funcs)
            (wd/'probe.R').write_text(code+'\nprint(sessionInfo())\n',encoding='ascii')
            return [prefix+['probe.R']],env
        return [prefix+[filename]+([] if name=='CARD' else ['--base_dir',wd.as_posix()])+opts.split()],env
    home=LIB/'envs'/envname
    prefix=[home/'python.exe','-u']
    env['PATH']=os.pathsep.join([str(home/d) for d in ('','Library/mingw-w64/bin','Library/usr/bin','Library/bin','Scripts','bin')]+[env['PATH']])
    if probe:
        code='import sys,os\nprint(sys.version,sys.executable)\n'+imports+'\n'
        code+='for k in ["torch","scanpy","numpy","pandas","tensorflow","squidpy","tangram","scvi","cell2location","CellDART","SpaJoint"]:\n if k in sys.modules: print(k,getattr(sys.modules[k],"__version__","?"),getattr(sys.modules[k],"__file__","?"))\n'
        (wd/'probe.py').write_text(code,encoding='utf8')
        return [prefix+['probe.py']],env
    return [prefix+[s]+(['--base_dir',str(wd)] if name in ('Tangram','cell2location') else [])+opts.split() for s in scripts],env

def key(name):
    env,filename,args,_=CONFIG[name]
    paths=[ROOT/'runner.py',ROOT/'adapters'/filename,DATA/'build_config.json']
    if name=='SpaJoint': paths.append(ROOT/'adapters'/AUX)
    if name in PACKAGES: paths+=sorted(PACKAGES[name].rglob('*.py'))
    p=LIB/'envs'/env/'conda-meta/history'
    if p.exists(): paths.append(p)
    return hashlib.sha256(json.dumps([CONFIG[name],[(str(f),sha(f)) for f in paths]]).encode()).hexdigest()

def locate(name,types,ids):
    pointer=OUT/name/'accepted.json'
    if not pointer.exists():return None
    d=get(pointer)
    f=pointer.parent/d['attempt']/'predictions'/d['file']
    if d['key']!=key(name) or not f.exists() or d['sha256']!=sha(f):return None
    validate(f,types,ids)
    return f

def run(name,types,ids):
    cached=locate(name,types,ids)
    if cached:
        print('REUSE',name,cached,flush=True)
        return
    wd=fresh(name)
    print('START',name,wd,flush=True)
    started=time.time()
    fingerprint=key(name)
    cmds,env=prep(name,wd,False)
    for f in FILES: shutil.copyfile(DATA/f,wd/f)
    (wd/'predictions').mkdir()
    for i,argv in enumerate(cmds):
        cmd(argv,wd,env,wd/('run%d.log'%i))
    for f in FILES:need(sha(DATA/f)==sha(wd/f),'Staged input changed')
    f=wd/'predictions'/('Cell2location' if name=='cell2location' else name)
    f=f.with_name(f.name+'_self_benchmark.csv')
    report=validate(f,types,ids)
    if report['zero_columns']:print('WARNING zero columns:',report['zero_columns'])
    need(key(name)==fingerprint,'Configuration changed during run')
    record=dict(attempt=wd.name,key=fingerprint,sha256=sha(f),file=f.name,seconds=time.time()-started,audit=report)
    dump(wd/'result.json',record)
    shutil.copyfile(wd/'result.json',wd/'accept.tmp')
    os.replace(wd/'accept.tmp',wd.parent/'accepted.json')
    print('PASS',name,round(record['seconds'],1),'seconds',flush=True)

def docker(wd,check=False):
    a=['docker','run','--rm','--pull=never','--network=none','-e','OPENBLAS_NUM_THREADS=1','-e','OMP_NUM_THREADS=1','-v',str(ROOT)+':/kit:ro']
    a+=['-v',str(wd)+':/results','--entrypoint','python',IMAGE,'-B','/kit/score.py']
    if check:a.append('--test')
    cmd(a,wd,os.environ.copy(),wd/'score.log',timeout=200 if check else None)

def evaluate(names,types,ids):
    files={n:locate(n,types,ids) for n in names}
    need(all(files.values()),'Missing valid predictions: '+str([k for k,v in files.items() if not v]))
    wd=fresh('score'+str(len(names)))
    for n,f in files.items():shutil.copyfile(f,wd/(n+'.csv'))
    shutil.copyfile(DATA/'pseudo_spot_ground_truth.csv',wd/'truth.csv')
    dump(wd/'provenance.json',{n:get(OUT/n/'accepted.json') for n in names})
    if os.environ.get('CTW_LOCAL_SCORE')=='1':
        cmd([sys.executable,'-B',ROOT/'score.py',wd],wd,os.environ.copy(),wd/'score.log')
    else:
        docker(wd)
    print((wd/'score.log').read_text(encoding='utf8')[-1500:])
    print('SCORES',wd)

def main():
    mode=sys.argv[1]
    types,ids=audit()
    names=list(CONFIG)
    if mode=='check':
        wd=fresh('checks')
        print('CHECK DIRECTORY',wd)
        report={}
        for n in names+['DockerFusion','Nextflow']:
            print('CHECK',n,flush=True)
            folder=wd/n
            folder.mkdir()
            try:
                if n=='DockerFusion':docker(folder,True)
                elif n=='Nextflow':
                    cmd(['wsl.exe','-d','Ubuntu','--','bash','-lc','test -x /home/hisery/nextflow && /home/hisery/nextflow -version && /mnt/d/ProgramData/miniconda3/python.exe -V'],folder,os.environ.copy(),folder/'wsl.log',90)
                else:
                    cmds,env=prep(n,folder,True)
                    cmd(cmds[0],folder,env,folder/'probe.log',240)
                report[n]='PASS'
            except Exception as e:
                report[n]='FAIL '+str(e)
            print(n,report[n],flush=True)
            dump(wd/'report.json',report)
        ok=all(v=='PASS' for v in report.values())
        print('CHECK PASSED' if ok else 'CHECK INCOMPLETE - no training started')
        return 0 if ok else 1
    if mode=='one':
        need(sys.argv[2] in names,'Unknown method')
        run(sys.argv[2],types,ids)
    elif mode in ('plain','score'):
        if sys.argv[2]=='core': names=names[:6]
        if mode=='plain':
            failed=[]
            for n in names:
                try: run(n,types,ids)
                except Exception:
                    traceback.print_exc()
                    failed.append(n)
            need(not failed,'Failed: '+str(failed))
        evaluate(names,types,ids)
    else: raise ValueError(mode)
    return 0
if __name__=='__main__':sys.exit(main())
