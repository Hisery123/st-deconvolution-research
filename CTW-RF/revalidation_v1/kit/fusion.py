"""Extracted from Hisery123/st-deconvolution-research CTW-RF/source-snapshot/evaluation & visualization/run_ctwr_ablation_robustness_2000spots.py.
Only numeric functions. Fail closed instead of silently switching to inverse RMSE."""
import numpy as np
import pandas as pd
import warnings
N_FOLDS=5
SEED=2026
EPS=1e-12
def row_normalize(df):
    x = df.copy().astype(float)
    x = x.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    x[x < 0] = 0.0
    s = x.sum(axis=1)
    s[s == 0] = 1.0
    return x.div(s, axis=0)


def jsd_score(pred, gt):
    p = pred.values.astype(float)
    q = gt.values.astype(float)

    p = np.clip(p, EPS, None)
    q = np.clip(q, EPS, None)

    p = p / p.sum(axis=1, keepdims=True)
    q = q / q.sum(axis=1, keepdims=True)

    m = 0.5 * (p + q)

    kl_pm = np.sum(p * np.log(p / m), axis=1)
    kl_qm = np.sum(q * np.log(q / m), axis=1)

    return float(np.mean(0.5 * (kl_pm + kl_qm)))


def matrix_rmse(pred, gt):
    return float(np.sqrt(np.mean((pred.values - gt.values) ** 2)))


def per_celltype_rmse(pred, gt):
    out = {}
    for c in gt.columns:
        out[c] = float(np.sqrt(np.mean((pred[c].values - gt[c].values) ** 2)))
    return pd.Series(out)


def evaluate_prediction(name, pred, gt):
    pred = pred.loc[gt.index, gt.columns]
    pred = row_normalize(pred)
    ct = per_celltype_rmse(pred, gt)

    rec = {
        "method": name,
        "JSD": jsd_score(pred, gt),
        "matrix_RMSE": matrix_rmse(pred, gt),
        "aggregated_celltype_RMSE": float(ct.sum()),
        "mean_celltype_RMSE": float(ct.mean()),
    }
    for c, v in ct.items():
        rec[c] = float(v)
    return rec


# ============================================================
# 5. Cross-validation and fusion
# ============================================================
def make_folds(n, n_folds=N_FOLDS, seed=SEED):
    rng = np.random.default_rng(seed)
    idx = np.arange(n)
    rng.shuffle(idx)
    return np.array_split(idx, n_folds)


def get_arrays(preds, methods, gt):
    spots = gt.index.tolist()
    cell_types = gt.columns.tolist()
    arr = np.stack(
        [preds[m].loc[spots, cell_types].values.astype(float) for m in methods],
        axis=0,
    )
    y = gt.loc[spots, cell_types].values.astype(float)
    return arr, y, spots, cell_types


def solve_simplex_weights(X, y):
    """
    CTW-RF weight solver:
    minimize mean((Xw-y)^2) subject to w>=0 and sum(w)=1.

    Uses scipy.optimize.SLSQP if available.
    Adapter stops if the solver fails.
    """
    m = X.shape[1]
    mask = np.isfinite(X).all(axis=1) & np.isfinite(y)
    X = X[mask]
    y = y[mask]

    if X.shape[0] == 0:
        return np.ones(m) / m

    try:
        from scipy.optimize import minimize

        def obj(w):
            r = X @ w - y
            return float(np.mean(r * r))

        cons = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
        bounds = [(0.0, 1.0)] * m
        w0 = np.ones(m) / m

        res = minimize(
            obj,
            w0,
            method="SLSQP",
            bounds=bounds,
            constraints=cons,
            options={"maxiter": 500, "ftol": 1e-12, "disp": False},
        )

        if res.success and np.all(np.isfinite(res.x)):
            w = np.maximum(res.x, 0.0)
            if w.sum() > 0:
                return w / w.sum()

    except Exception as e:
        warnings.warn("SLSQP failed: " + repr(e))

    raise RuntimeError("CTW fitting failed. Review solver, no fallback accepted.")
    
def fit_cv_fusion(preds, methods, gt, strategy, n_folds=N_FOLDS, seed=SEED):
    """
    strategy:
    - SimpleAverage
    - GlobalInvRMSE
    - CellTypeHardSelect
    - CellTypeInvRMSE
    - CTW-RF
    """
    arr, y, spots, cell_types = get_arrays(preds, methods, gt)

    n_methods = len(methods)
    n_spots = len(spots)
    n_celltypes = len(cell_types)

    # Simple average does not use labels.
    if strategy == "SimpleAverage":
        pred = arr.mean(axis=0)
        W = pd.DataFrame(
            np.ones((n_methods, n_celltypes)) / n_methods,
            index=methods,
            columns=cell_types,
        )
        return row_normalize(pd.DataFrame(pred, index=spots, columns=cell_types)), W, [W]

    folds = make_folds(n_spots, n_folds=n_folds, seed=seed)
    out = np.zeros((n_spots, n_celltypes), dtype=float)
    weight_folds = []

    for fold_id, test_idx in enumerate(folds, start=1):
        train_mask = np.ones(n_spots, dtype=bool)
        train_mask[test_idx] = False
        train_idx = np.where(train_mask)[0]

        W = np.zeros((n_methods, n_celltypes), dtype=float)

        if strategy == "GlobalInvRMSE":
            rmses = []
            for mi in range(n_methods):
                pred_train = arr[mi, train_idx, :]
                true_train = y[train_idx, :]
                rmse = np.sqrt(np.mean((pred_train - true_train) ** 2))
                rmses.append(rmse)

            inv = 1.0 / (np.asarray(rmses) + 1e-8)
            if inv.sum() <= 0 or not np.all(np.isfinite(inv)):
                gw = np.ones(n_methods) / n_methods
            else:
                gw = inv / inv.sum()

            for ci in range(n_celltypes):
                W[:, ci] = gw

        elif strategy == "CellTypeHardSelect":
            for ci in range(n_celltypes):
                rmses = []
                for mi in range(n_methods):
                    rmse = np.sqrt(np.mean((arr[mi, train_idx, ci] - y[train_idx, ci]) ** 2))
                    rmses.append(rmse)
                best = int(np.argmin(rmses))
                W[best, ci] = 1.0

        elif strategy == "CellTypeInvRMSE":
            for ci in range(n_celltypes):
                rmses = []
                for mi in range(n_methods):
                    rmse = np.sqrt(np.mean((arr[mi, train_idx, ci] - y[train_idx, ci]) ** 2))
                    rmses.append(rmse)
                inv = 1.0 / (np.asarray(rmses) + 1e-8)
                if inv.sum() <= 0 or not np.all(np.isfinite(inv)):
                    W[:, ci] = np.ones(n_methods) / n_methods
                else:
                    W[:, ci] = inv / inv.sum()

        elif strategy == "CTW-RF":
            for ci in range(n_celltypes):
                X_train = arr[:, train_idx, ci].T
                y_train = y[train_idx, ci]
                W[:, ci] = solve_simplex_weights(X_train, y_train)

        else:
            raise ValueError("Unknown strategy: " + strategy)

        for ci in range(n_celltypes):
            out[test_idx, ci] = arr[:, test_idx, ci].T @ W[:, ci]

        W_df = pd.DataFrame(W, index=methods, columns=cell_types)
        weight_folds.append(W_df)
        print(f"[{strategy}] fold {fold_id}/{n_folds} done")

    avg_W = sum(weight_folds) / len(weight_folds)
    pred_df = row_normalize(pd.DataFrame(out, index=spots, columns=cell_types))
    return pred_df, avg_W, weight_folds


