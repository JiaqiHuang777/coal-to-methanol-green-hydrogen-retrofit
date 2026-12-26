"""Distribution of the methanol cost when ten parameters vary at the same time (triangular
distributions, the same samples for all scenarios, unchanged capacity and operation).

    python 03_Cost_Uncertainty.py [--samples 10000] [--seed 20261124]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from Methanol_MILP import PARAMETERS, new_folder, reference_results

COAL, POWER, CARBON, FEE = (PARAMETERS[k] for k in ("coal_price", "power_price", "carbon_price", "CO2_fee"))
FACTORS = {
    "Wind investment": (0.6, 1.0, 1.2),
    "PV investment": (0.6, 1.0, 1.2),
    "Electrolyzer investment": (0.6, 1.0, 1.2),
    "Storage investment": (0.6, 1.0, 1.2),
    "Coal price": ((COAL - 100) / COAL, 1.0, (COAL + 100) / COAL),
    "Electricity price": (0.35 / POWER, 1.0, 0.55 / POWER),
    "Carbon price": (50 / CARBON, 1.0, 200 / CARBON),
    "CO2 fee": (150 / FEE, 1.0, 500 / FEE),
    "Fixed cost of the existing plant": (0.8, 1.0, 1.2),
    "Water price": (0.8, 1.0, 2.0),
}
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--samples", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=20261124)
    a = parser.parse_args()
    results = reference_results()
    cost, parts = results["Summary"]["LCOM_CNY_per_t"], results["Cost_by_Parameter"]
    random = np.random.default_rng(a.seed)
    factors = {k: random.triangular(*v, a.samples) for k, v in FACTORS.items()}
    samples = pd.DataFrame(
        {s: cost[s] + sum(parts.loc[s, k] * (f - 1) for k, f in factors.items()) for s in cost.index}
    )
    table = (
        samples.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
        .T.rename(columns=lambda q: f"P{100 * q:.0f}")
        .rename_axis("scenario")
    )
    folder = new_folder("Cost_Uncertainty")
    samples.to_csv(folder / "Samples.csv", index=False)
    table.to_csv(folder / "Percentiles.csv", encoding="utf-8-sig")
    print(table.round(1).to_string())
    print(f"results: {folder}")
