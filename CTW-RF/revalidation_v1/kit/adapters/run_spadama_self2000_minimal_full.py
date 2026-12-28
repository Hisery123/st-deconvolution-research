# -*- coding: utf-8 -*-
"""
Run SpaDAMA on self_benchmark_cortex_svz_2000spots with a minimal adapter.

This complete version avoids the original SpaDAMA data_prepare pipeline and directly
uses our benchmark CSV files.

Input files:
D:/Research/STdeconv_benchmark/data/groundtruth/self_benchmark_cortex_svz_2000spots/
    pseudo_spot_expression.csv
    pseudo_spot_ground_truth.csv
    sc_reference_counts.csv
    sc_reference_labels.csv

Output:
D:/Research/STdeconv_benchmark/data/groundtruth/self_benchmark_cortex_svz_2000spots/predictions/SpaDAMA_self_benchmark.csv

Quick test:
python -u run_spadama_self2000_minimal_full.py --epochs 2 --n_source 1000 --n_genes 1000

Formal run:
python -u run_spadama_self2000_minimal_full.py --epochs 300 --n_source 8000 --n_genes 3000
"""

import os
import sys
import json
import random
import argparse
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# 0. User paths
# ============================================================
REPO_ROOT = Path.cwd() / "module"
SPADAMA_MODEL_PATH = REPO_ROOT / "SpaDAMA" / "SpaDAMA_model.py"

BASE_DIR = Path.cwd()
PRED_DIR = BASE_DIR / "predictions"

ST_EXPR_PATH = BASE_DIR / "pseudo_spot_expression.csv"

SC_COUNTS_PATH = BASE_DIR / "sc_reference_counts.csv"
SC_LABELS_PATH = BASE_DIR / "sc_reference_labels.csv"

OUT_DIR = REPO_ROOT / "SpaDAMA" / "Result" / "self2000_minimal"
OUT_PRED = PRED_DIR / "SpaDAMA_self_benchmark.csv"


# ============================================================
# 1. Default parameters
# ============================================================
SEED = 2026
N_SOURCE = 8000       # labeled simulated source spots
MIX_CELLS = 8         # match our benchmark construction
N_GENES = 3000        # reduce runtime; set 5000 if GPU memory/time is enough
EPOCHS = 300          # original main_code.py uses num_epochs=300
MASK_RATIO = 0.2      # original main_code.py uses mask_retio=0.2


# ============================================================
# 2. Utilities
# ============================================================
def set_seed(seed: int) -> None:
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)


def ensure_minimal_macd1_utils(repo_root: Path) -> None:
    """
    SpaDAMA_model.py imports:
        from MACD1.utils import *

    In the released code, this package name is not always available after download.
    We create a minimal compatible MACD1/utils.py so the model can import np, pd
    and SaveLossPlot.
    """
    pkg = repo_root / "MACD1"
    pkg.mkdir(parents=True, exist_ok=True)

    init_file = pkg / "__init__.py"
    if not init_file.exists():
        init_file.write_text("", encoding="utf-8")

    utils_file = pkg / "utils.py"

    utils_lines = [
        "# Auto-generated minimal compatibility layer for SpaDAMA_model.py",
        "import os",
        "import numpy as np",
        "import pandas as pd",
        "",
        "def SaveLossPlot(SavePath, metric_logger, loss_type, output_prex):",
        "    # Minimal safe implementation. It does not affect prediction.",
        "    try:",
        "        import matplotlib.pyplot as plt",
        "        os.makedirs(SavePath, exist_ok=True)",
        "        n = len(loss_type)",
        "        if n == 0:",
        "            return",
        "        cols = 3",
        "        rows = int(np.ceil(n / cols))",
        "        plt.figure(figsize=(4 * cols, 3 * rows))",
        "        for i, name in enumerate(loss_type):",
        "            plt.subplot(rows, cols, i + 1)",
        "            plt.plot(metric_logger.get(name, []))",
        "            plt.title(name)",
        "        plt.tight_layout()",
        "        plt.savefig(os.path.join(SavePath, output_prex + '.png'), dpi=150)",
        "        plt.close()",
        "    except Exception as e:",
        "        print('[WARN] SaveLossPlot skipped:', repr(e))",
        "",
    ]
    utils_file.write_text("\n".join(utils_lines), encoding="utf-8")


def load_spadama_class():
    """Dynamically load SpaDAMA class from the downloaded code."""
    if not SPADAMA_MODEL_PATH.exists():
        raise FileNotFoundError(f"SpaDAMA_model.py not found: {SPADAMA_MODEL_PATH}")

    ensure_minimal_macd1_utils(REPO_ROOT)

    sys.path.insert(0, str(REPO_ROOT))
    sys.path.insert(0, str(REPO_ROOT / "SpaDAMA"))

    try:
        import torch
        print("[GPU] torch:", torch.__version__)
        print("[GPU] cuda available:", torch.cuda.is_available())
        if torch.cuda.is_available():
            print("[GPU] device:", torch.cuda.get_device_name(0))
        else:
            raise RuntimeError(
                "SpaDAMA_model.py hardcodes .cuda(), so a CUDA GPU environment is required."
            )
    except Exception as e:
        raise RuntimeError("PyTorch/CUDA check failed: " + repr(e))

    try:
        import pytorch_revgrad  # noqa: F401
    except Exception:
        raise RuntimeError(
            "Missing dependency: pytorch_revgrad. Install it with:\n"
            "pip install pytorch-revgrad"
        )

    spec = importlib.util.spec_from_file_location("SpaDAMA_model_local", str(SPADAMA_MODEL_PATH))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.SpaDAMA


def read_matrix(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(path)
    df = pd.read_csv(path, index_col=0)
    df.index = df.index.astype(str)
    df.columns = df.columns.astype(str)
    df = df.apply(pd.to_numeric, errors="coerce").fillna(0.0)
    df[df < 0] = 0.0
    return df


def detect_label_column(labels_df: pd.DataFrame) -> str:
    candidates = ["label", "cell_type", "CellType", "celltype", "annotation", "type", "cluster"]
    for c in candidates:
        if c in labels_df.columns:
            return c
    if labels_df.shape[1] == 1:
        return labels_df.columns[0]
    raise ValueError("Cannot detect cell-type label column. Columns = " + str(list(labels_df.columns)))


def read_labels(path: Path) -> pd.Series:
    if not path.exists():
        raise FileNotFoundError(path)
    labels_df = pd.read_csv(path, index_col=0)
    labels_df.index = labels_df.index.astype(str)
    col = detect_label_column(labels_df)
    return labels_df[col].astype(str)


def row_normalize(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy().astype(float)
    x = x.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    x[x < 0] = 0.0
    s = x.sum(axis=1)
    s[s == 0] = 1.0
    return x.div(s, axis=0)


def log_normalize_counts(df: pd.DataFrame, target_sum: float = 1e4) -> pd.DataFrame:
    x = df.astype(np.float32).copy()
    lib = x.sum(axis=1)
    lib[lib == 0] = 1.0
    x = x.div(lib, axis=0) * target_sum
    return np.log1p(x)


def generate_source_pseudospots(
    sc_counts: pd.DataFrame,
    labels: pd.Series,
    cell_types: list,
    n_source: int,
    mix_cells: int,
    seed: int,
):
    """Generate labeled pseudo-spots from scRNA-seq counts and cell labels."""
    rng = np.random.default_rng(seed)

    common_cells = sc_counts.index.intersection(labels.index)
    sc_counts = sc_counts.loc[common_cells].copy()
    labels = labels.loc[common_cells].copy()

    X = sc_counts.values.astype(np.float32)
    label_arr = labels.values.astype(str)

    ct_to_idx = {}
    usable_cell_types = []
    for ct in cell_types:
        idx = np.where(label_arr == ct)[0]
        if len(idx) > 0:
            ct_to_idx[ct] = idx
            usable_cell_types.append(ct)

    if len(usable_cell_types) == 0:
        raise ValueError("No overlapping cell types between ground truth columns and sc labels.")

    print("[source] usable cell types:", len(usable_cell_types), usable_cell_types)

    expr_list = []
    prop_list = []

    for s in range(n_source):
        selected = []
        for _ in range(mix_cells):
            ct = rng.choice(usable_cell_types)
            selected.append(rng.choice(ct_to_idx[ct]))

        selected = np.asarray(selected, dtype=int)
        selected_labels = label_arr[selected]

        # sum_counts, same logic as our benchmark construction
        spot_expr = X[selected].sum(axis=0)

        counts = pd.Series(selected_labels).value_counts()
        prop = np.zeros(len(cell_types), dtype=np.float32)
        for j, ct in enumerate(cell_types):
            prop[j] = counts.get(ct, 0) / float(mix_cells)

        expr_list.append(spot_expr)
        prop_list.append(prop)

    source_expr = pd.DataFrame(
        np.vstack(expr_list),
        index=[f"SpaDAMA_SRC_{i:05d}" for i in range(n_source)],
        columns=sc_counts.columns,
    )
    source_label = pd.DataFrame(
        np.vstack(prop_list),
        index=source_expr.index,
        columns=cell_types,
    )

    return source_expr, source_label


def select_genes(source_norm: pd.DataFrame, target_norm: pd.DataFrame, n_genes: int):
    common_genes = pd.Index(source_norm.columns).intersection(pd.Index(target_norm.columns))
    if len(common_genes) == 0:
        raise ValueError("No common genes between source and target.")

    source_use = source_norm.loc[:, common_genes]
    target_use = target_norm.loc[:, common_genes]

    # choose top variable genes across source+target normalized data
    combined = pd.concat([source_use, target_use], axis=0)
    gene_var = combined.var(axis=0)
    n = min(n_genes, len(gene_var))
    genes = gene_var.sort_values(ascending=False).index[:n].tolist()

    return source_use.loc[:, genes], target_use.loc[:, genes], genes


# ============================================================
# 3. Main
# ============================================================
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--n_source", type=int, default=N_SOURCE)
    parser.add_argument("--n_genes", type=int, default=N_GENES)
    parser.add_argument("--mix_cells", type=int, default=MIX_CELLS)
    parser.add_argument("--mask_ratio", type=float, default=MASK_RATIO)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()

    set_seed(args.seed)
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("============================================================")
    print("SpaDAMA self2000 minimal adapter")
    print("============================================================")
    print("BASE_DIR:", BASE_DIR)
    print("REPO_ROOT:", REPO_ROOT)
    print("SPADAMA_MODEL_PATH:", SPADAMA_MODEL_PATH)
    print("OUT_DIR:", OUT_DIR)
    print("OUT_PRED:", OUT_PRED)
    print("epochs:", args.epochs)
    print("n_source:", args.n_source)
    print("n_genes:", args.n_genes)
    print("mix_cells:", args.mix_cells)

    # Load SpaDAMA after compatibility patch
    SpaDAMA = load_spadama_class()

    # Load data
    st_expr = read_matrix(ST_EXPR_PATH)

    sc_counts = read_matrix(SC_COUNTS_PATH)
    sc_labels = read_labels(SC_LABELS_PATH)

    cell_types = sorted(sc_labels.astype(str).unique().tolist())

    print("[data] st_expr:", st_expr.shape)

    print("[data] sc_counts:", sc_counts.shape)
    print("[data] sc_labels:", sc_labels.shape)
    print("[data] n cell types:", len(cell_types))

    # Generate labeled simulated source spots from scRNA-seq
    source_expr, source_label = generate_source_pseudospots(
        sc_counts=sc_counts,
        labels=sc_labels,
        cell_types=cell_types,
        n_source=args.n_source,
        mix_cells=args.mix_cells,
        seed=args.seed,
    )

    print("[source] source_expr:", source_expr.shape)
    print("[source] source_label:", source_label.shape)

    # Normalize source and target consistently
    source_norm = log_normalize_counts(source_expr)
    target_norm = log_normalize_counts(st_expr)

    # Feature selection
    sm_data, st_data, genes = select_genes(source_norm, target_norm, args.n_genes)

    print("[features] genes used:", len(genes))
    print("[train] sm_data:", sm_data.shape)
    print("[train] st_data:", st_data.shape)

    # Save adapter intermediates for reproducibility
    source_label.to_csv(OUT_DIR / "source_label.csv")
    pd.Series(genes, name="gene").to_csv(OUT_DIR / "used_genes.csv", index=False)
    with open(OUT_DIR / "run_config.json", "w", encoding="utf-8") as f:
        json.dump(vars(args), f, indent=2, ensure_ascii=False)

    # Run SpaDAMA
    model = SpaDAMA(
        celltype_num=len(cell_types),
        outdirfile=str(OUT_DIR),
        used_features=list(sm_data.columns),
        num_epochs=args.epochs,
    )
    model.labels = cell_types

    print("------Start Running SpaDAMA------")
    model.double_train(
        sm_data=sm_data,
        sm_label=source_label.loc[sm_data.index, cell_types],
        st_data=st_data,
        mask_retio=args.mask_ratio,
    )

    pred = model.prediction()
    if pred.shape != (len(st_data),len(cell_types)):
        raise ValueError("SpaDAMA shape mismatch")
    print("SpaDAMA native axes", list(pred.index[:4]),list(pred.columns))
    if not isinstance(pred.index,pd.RangeIndex) and not pred.index.astype(str).equals(st_data.index.astype(str)):
        raise ValueError("Check SpaDAMA row order before labeling")
    if set(map(str,pred.columns)) == set(cell_types) and list(pred.columns)!=cell_types:
        raise ValueError("Check SpaDAMA class order")
    pred.index = st_data.index.astype(str)
    pred.columns = cell_types
    pred = row_normalize(pred)

    pred.to_csv(OUT_PRED)
    pred.to_csv(OUT_DIR / "SpaDAMA_self_benchmark.csv")

    print("============================================================")
    print("DONE")
    print("Saved prediction to:")
    print(OUT_PRED)
    print("Backup:")
    print(OUT_DIR / "SpaDAMA_self_benchmark.csv")
    print("Prediction shape:", pred.shape)
    print("Row sum range:", pred.sum(axis=1).min(), pred.sum(axis=1).max())


if __name__ == "__main__":
    main()
