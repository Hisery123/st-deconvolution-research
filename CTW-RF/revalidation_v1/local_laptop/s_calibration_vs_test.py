"""事后描述：用已冻结的权重，分别在校准伪位点和测试伪位点上算 CTW_SoftOpt 与 GlobalStacking 的误差。
不重新拟合任何权重，不用于选择方法或参数。用法：python s_calibration_vs_test.py <S 根目录>/results <输出 csv>"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "experiments"))
import global_stacking_cv as cv
R, OUT = Path(sys.argv[1]), Path(sys.argv[2])
F = {"Tangram": "Tangram", "RCTD": "RCTD", "CellDART": "CellDART", "CARD": "CARD", "cell2location": "Cell2location", "SPOTlight": "SPOTlight"}
POOLS = {"strong2": ["CARD", "cell2location"], "expanded4": ["CARD", "cell2location", "RCTD", "SPOTlight"],
         "full6": ["Tangram", "RCTD", "CellDART", "CARD", "cell2location", "SPOTlight"]}
w = pd.read_csv(R / "S_six_method" / "frozen_weights_by_scenario_pool.csv")
rows = []
for sc in ("balanced_celltype", "cell_uniform"):
    for part in ("train", "test"):
        y = pd.read_csv(R / "S_three_method" / sc / "ground_truth_and_membership" / (part + "_truth.csv"), index_col=0)
        y.index = y.index.astype(str)
        for pool, ms in POOLS.items():
            P = np.stack([cv.normalize(cv.read_matrix(R / "S_six_method" / "views" / sc / part / "predictions" / (F[m] + "_self_benchmark.csv"))
                                       .loc[y.index, y.columns].to_numpy(), m) for m in ms])
            ww = w[(w.scenario == sc) & (w.pool == pool)]
            W = ww[ww.fusion_method == "CTW_SoftOpt"].pivot(index="base_method", columns="cell_type", values="weight").loc[ms, y.columns].to_numpy()
            g = ww[ww.fusion_method == "GlobalStacking"].set_index("base_method").loc[ms, "weight"].to_numpy()
            for name, pred in (("CTW_SoftOpt", cv.normalize(np.einsum("mnc,mc->nc", P, W), "ctw")),
                               ("GlobalStacking", cv.normalize(np.einsum("mnc,m->nc", P, g), "gs"))):
                rows.append({"scenario": sc, "spots": "calibration" if part == "train" else "test", "pool": pool,
                             "method": name, **cv.metric_dict(y.to_numpy(float), pred)})
pd.DataFrame(rows).to_csv(OUT, index=False)
print("written", OUT, len(rows))
