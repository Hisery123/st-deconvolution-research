import os
import re
import sys
import time
import json
import gc
import torch
import scanpy as sc
import numpy as np
import pandas as pd

from scipy import sparse
from scipy.io import mmread
from anndata import AnnData
from preprocess import Preprocess
from deconv import Deconv

torch.set_num_threads(1)
torch.set_num_interop_threads(1)

base = "/benchmark/candidate_experiments/heldout_v1"
inputs = base + "/nlsdeconv_inputs"
pilot = "/benchmark/candidate_experiments/NLSDeconv_pilot_v1"

case, ref, spatial = sys.argv[1:4]

out = base + "/" + case + "/nlsdeconv"
output = out + "/NLSDeconv_SLS.tsv"

assert not os.path.exists(output)

def names(path):
    with open(path, encoding="utf-8") as f:
        return pd.Index([s.rstrip("\r\n") for s in f])

def load_verified(stem, reference=False):
    prefix = inputs + "/" + stem
    h5ad = prefix + ".h5ad"

    if stem == "silver_standard_1_brain_cortex":
        prefix = pilot + "/reference"
        h5ad = pilot + "/" + stem + ".h5ad"

    genes = names(prefix + "_genes.txt")
    barcodes = names(prefix + "_barcodes.txt")

    original = mmread(prefix + "_counts.mtx").T.tocsr()
    ad = sc.read_h5ad(h5ad)

    assert genes.is_unique and barcodes.is_unique
    assert ad.var_names.is_unique and ad.obs_names.is_unique
    assert set(genes) == set(ad.var_names)
    assert set(barcodes) == set(ad.obs_names)
    assert original.shape == (len(barcodes), len(genes))

    rows = ad.obs_names.get_indexer(barcodes)
    cols = ad.var_names.get_indexer(genes)

    x = sparse.csr_matrix(ad.X)[rows, :][:, cols]
    diff = x - original
    diff.eliminate_zeros()

    print(stem, "Different entries:", diff.nnz)
    print("Maximum difference:",
          np.max(np.abs(diff.data)) if diff.nnz else 0)

    assert np.isfinite(original.data).all()
    assert (original.data >= 0).all()

    obs = pd.DataFrame(index=barcodes)

    if reference:
        labels = pd.read_csv(
            inputs + "/" + stem + "_labels.tsv",
            sep="\t", dtype=str, keep_default_na=False
        ).set_index("barcode")

        assert labels.index.is_unique
        assert set(labels.index) == set(barcodes)

        labels = labels.loc[barcodes, "celltype"]
        assert (labels != "").all()

        observed = ad.obs.loc[barcodes, "celltype"].astype(str)
        assert np.array_equal(labels.values, observed.values)

        obs["celltype"] = labels.astype("category")

    clean = AnnData(
        X=original,
        obs=obs,
        var=pd.DataFrame(index=genes),
        dtype=original.dtype
    )

    print("Verified shape:", clean.shape)
    print("Total counts:", original.sum())

    return clean

start_all = time.perf_counter()

ad_sc = load_verified(ref, reference=True)
gc.collect()

ad_st = load_verified(spatial)
gc.collect()

spot_ids = ad_st.obs_names.copy()
all_types = list(ad_sc.obs["celltype"].unique())

start = time.perf_counter()

ad_st, ad_sc = Preprocess(
    ad_st, ad_sc, celltype_key="celltype"
).preprocess()

assert ad_st.obs_names.equals(spot_ids)

res, solver_time, labels = Deconv(ad_sc, ad_st).SLS()

p = res.cpu().numpy()

assert p.shape == (len(spot_ids), len(labels))
assert np.isfinite(p).all()
assert (p >= 0).all()
assert np.allclose(p.sum(axis=1), 1, atol=1e-6)

df = pd.DataFrame(p, columns=labels)

dropped = sorted(set(all_types) - set(labels))
print("Dropped cell types:", dropped)

for label in dropped:
    df[label] = 0.0

df.columns = [
    re.sub(r"[/ .&-]", "", str(x)) for x in df.columns
]

assert df.columns.is_unique

df = df.reindex(sorted(df.columns), axis=1)
df.to_csv(output, sep="\t", index=False)

elapsed = time.perf_counter() - start
total = time.perf_counter() - start_all

record = {
    "dataset": case,
    "method": "NLSDeconv_SLS",
    "spots": len(spot_ids),
    "selected_genes": ad_sc.n_vars,
    "celltypes": len(all_types),
    "dropped_celltypes": dropped,
    "solver_seconds": solver_time,
    "preprocess_prediction_seconds": elapsed,
    "including_input_verification_seconds": total
}

with open(out + "/runtime.json", "w") as f:
    json.dump(record, f, indent=2)

print(json.dumps(record, indent=2))
print("NLSDECONV SLS COMPLETED:", case)
