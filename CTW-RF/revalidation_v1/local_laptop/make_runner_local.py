"""从 kit/runner.py 生成本机版 kit/runner_local.py。只替换解释器定位，不动方法参数、校验和评分。

原机：Conda 环境（D:/ProgramData/miniconda3/envs/<名>/python.exe，conda run -n <名> Rscript）。
本机：没有 Conda。Python 方法用 venv，R 方法用 D:/R/R-4.3.3 加独立库目录。对应关系见 local_env.json。
每处替换都要求原文恰好出现一次，否则报错，避免 runner.py 更新后静默失配。
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "kit"
src = (KIT / "runner.py").read_text(encoding="utf8")

EDITS = [
    # 1. 读入本机解释器表
    ("IMAGE='carr/tangram-gpu:v1'\n",
     "IMAGE='carr/tangram-gpu:v1'\n"
     "LOCAL=json.loads((ROOT.parent/'local_laptop'/'local_env.json').read_text(encoding='utf8'))\n"),
    # 2. R 方法：直接用本机 Rscript
    ("""        if name=='CARD':
            r=Path('D:/R/R-4.5.1/bin/Rscript.exe')
            if not r.exists():
                alt=shutil.which('Rscript.exe')
                need(alt,'Missing CARD Rscript: '+str(r))
                r=Path(alt)
            prefix=[r]
        else:
            prefix=[LIB/'Scripts/conda.exe','run','--no-capture-output','-n',envname,'Rscript']
""",
     """        r=Path(LOCAL['rscript'])
        need(r.exists(),'Missing Rscript: '+str(r))
        prefix=[r]
        env['R_LIBS']=LOCAL['r_libs']
        env['PATH']=os.pathsep.join(LOCAL['r_path']+[env['PATH']])
"""),
    # 3. Python 方法：venv 解释器
    ("""    home=LIB/'envs'/envname
    prefix=[home/'python.exe','-u']
    env['PATH']=os.pathsep.join([str(home/d) for d in ('','Library/mingw-w64/bin','Library/usr/bin','Library/bin','Scripts','bin')]+[env['PATH']])
""",
     """    prefix=[Path(LOCAL['python'][name]),'-u']
    need(prefix[0].exists(),'Missing interpreter: '+str(prefix[0]))
"""),
    # 4. 复用键里记入本机解释器表（原机记的是 conda-meta/history）
    ("    p=LIB/'envs'/env/'conda-meta/history'\n    if p.exists(): paths.append(p)\n"
     "    return hashlib.sha256(json.dumps([CONFIG[name],[(str(f),sha(f)) for f in paths]]).encode()).hexdigest()\n",
     "    local=[LOCAL['python'].get(name),LOCAL['rscript'],LOCAL['r_libs']]\n"
     "    return hashlib.sha256(json.dumps([CONFIG[name],[(str(f),sha(f)) for f in paths],local]).encode()).hexdigest()\n"),
    # 5. 评分用带 SciPy 的解释器（原机在 Docker 镜像里评分）
    ("        cmd([sys.executable,'-B',ROOT/'score.py',wd],wd,os.environ.copy(),wd/'score.log')\n",
     "        cmd([LOCAL['score_python'],'-B',ROOT/'score.py',wd],wd,os.environ.copy(),wd/'score.log')\n"),
    # 6. 允许个别适配脚本用本机副本（local_env.json 的 adapter_override；目前只有 cell2location 的 GPU 版）
    ("        shutil.copyfile(ROOT/'adapters'/f,wd/f)\n",
     "        shutil.copyfile(Path(LOCAL.get('adapter_override',{}).get(f,ROOT/'adapters'/f)),wd/f)\n"),
    ("    paths=[ROOT/'runner.py',ROOT/'adapters'/filename,DATA/'build_config.json']\n",
     "    paths=[ROOT/'runner.py',Path(LOCAL.get('adapter_override',{}).get(filename,ROOT/'adapters'/filename)),DATA/'build_config.json']\n"),
]
for old, new in EDITS:
    if src.count(old) != 1:
        raise SystemExit("runner.py 中未恰好找到一次：\n" + old)
    src = src.replace(old, new)
(KIT / "runner_local.py").write_text(src, encoding="utf8", newline="\n")
print("written", KIT / "runner_local.py")
