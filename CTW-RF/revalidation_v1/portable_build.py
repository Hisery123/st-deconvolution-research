"""Rebuild from a local CaiGroup extracted tree or its source zips. No legacy inputs."""
import argparse, tempfile, zipfile
from pathlib import Path
import ctwrf_rebuild_v1 as b

def collect(source,root):
    targets={'cortex_svz_'+k+'.csv':v for k,v in b.HASH.items()}
    def save(name,data):
        if b.hashlib.sha256(data).hexdigest().upper()==targets[name]:
            (root/name).write_bytes(data)
    for p in source.rglob('*'):
        if not p.is_file(): continue
        if p.name in targets: save(p.name,p.read_bytes())
        elif p.suffix.lower()=='.zip' and zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                for i in z.infolist():
                    n=Path(i.filename).name
                    if n in targets and i.file_size<50000000: save(n,z.read(i))
    missing=[n for n in targets if not (root/n).is_file()]
    b.check(not missing,'Missing or SHA-256 mismatch (unpack nested archives first): '+str(missing))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    out=args.output.resolve()
    b.check(args.source.is_dir() and not out.exists(),'Need source directory and NEW output path')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        collect(args.source,root)
        ref,m,c=b.prepare(root)
    out.parent.mkdir(exist_ok=True,parents=True)
    b.write_new(out,ref,m,c)
    cfg=dict(seed=2026,n_mix_cells=8,n_spots=2000,sampling_mode='balanced_celltype',expr_mode='sum_counts',
        n_cells_reference=836,n_genes=10000,n_cell_types=26,cell_types=sorted(m.label.unique().tolist()),
        label_col='label',x_col='X',y_col='Y',bin_size=250,min_cells_per_bin=2,source_sha256=b.HASH,
        source_mapping='Candidate alignment by original row number. Biological correspondence not independently established.',
        scope='Shared reference, balanced with replacement, synthetic coordinates. Not a cell-disjoint test.',
        old_replay=None,build_mode='portable_no_history',numpy=b.np.__version__,pandas=b.pd.__version__,
        builder_sha256=b.digest(Path(b.__file__)),outputs={p.name:b.digest(p) for p in out.iterdir() if p.is_file()})
    (out/'build_config.json').write_text(b.json.dumps(cfg,indent=2))
    print('PORTABLE BUILD AND ROUNDTRIP PASSED. Historical replay NOT RUN.',out)
if __name__=='__main__':main()
