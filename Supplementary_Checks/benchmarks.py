"""SI Table S17a. S1+CCS and an electric-boiler sensitivity for S6."""
import json

import numpy as np
import pandas as pd

from common import BASE, RESULTS, asu_charge, m, offgrid_ccs


def benchmarks():
    ccs, _, _, _, _ = m.solve_case(offgrid_ccs())
    for key in ("LCOM_CNY_per_t", "LCOM_without_carbon_cost_CNY_per_t"):
        ccs[key] += asu_charge()
    net = "LCOM_without_carbon_cost_CNY_per_t"
    ci = "carbon_intensity_t_per_t"
    parity = {}
    for tag in ("S0", "S0+CCS", "S5", "S6"):
        ref = BASE.loc[tag]
        parity[tag] = (ref[net] - ccs[net]) / (ccs[ci] - ref[ci])
    comparison = dict(LCOM=ccs["LCOM_CNY_per_t"], net_C=ccs[net], CI=ccs[ci],
                      water=ccs["fresh_water_t_per_t"], curtail_pct=ccs["curtailment_%"],
                      parity_S1CCS=parity)

    r = BASE.loc["S6"]
    params = m.SCENARIOS["S6"].parameters
    points = m.operating_points()
    coal = points["S6"]["coal_t_h"] - points["S5"]["coal_t_h"]
    power = coal * params["LHV_coal"] * .85 / .95 / 3.6
    energy = power * m.T / r.methanol_t_per_a
    saved = coal * params["coal_price"] * m.T / r.methanol_t_per_a
    avoided = .029  # Estimated boiler contribution, t CO2e/t methanol
    costs = pd.read_csv(RESULTS / "Cost_Breakdown.csv", index_col=0).loc["S6"]
    prices = {
        "free_surplus": 0.,
        "average": (costs["Wind and PV"] + costs["Battery"]) / r.electricity_MWh_per_t,
        "standalone": ((ccs[net] - BASE.loc["S0+CCS", net]) / ccs["electricity_MWh_per_t"]
                       + 1000 * params["power_price"]),
    }
    boiler = {}
    for name, price in prices.items():
        delta = energy * price - saved - avoided * params["carbon_price"]
        boiler[name] = dict(CNY_MWh=price, MWh_t=energy, delta_LCOM=delta,
                            LCOM=r.LCOM_CNY_per_t + delta, CI=r[ci] - avoided)
    excess = pd.read_csv(RESULTS / "S6_hourly.csv").curtailed_MW.clip(lower=0)
    share = np.minimum(excess, power).mean()/power
    coverage = dict(MW=power, required_MWh=power*m.T, curtailed_MWh=excess.sum(),
                    covered_share=share, full_hours=int((excess >= power).sum()),
                    hybrid_CI=r[ci] - share*avoided)
    return {"S1+CCS": comparison, "boiler": boiler, "boiler_curtailment": coverage}


if __name__ == "__main__":
    print(json.dumps(benchmarks(), indent=2))
