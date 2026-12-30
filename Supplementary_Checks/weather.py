"""SI Table S11a. Continuous dispatch at the 2025 design or uniform S6 scaling."""
import argparse
from dataclasses import replace
import json

from common import BASE, builder, m

# Add the operating-point weight to oxygen demand, gasifier flow and compression savings.
FALLBACK = [
    ("_, o_gasifier = demand", "go_terms, o_gasifier = demand"),
    ("[(liquid_out, 1.0)], o_gasifier",
     "[(liquid_out, 1.0)] + [(i,-c) for i,c in go_terms], o_gasifier"),
    ("for i, c in supply], -o)", "for i, c in supply] + o_terms, -o)"),
    ("if case.liquid else []), o)",
     "if case.liquid else []) + [(i,-c) for i,c in o_terms], o)"),
    ("constant_saving = saving * o_gasifier",
     """constant_saving = saving * o_gasifier
            balance.extend((i, saving*c) for i,c in go_terms)"""),
]
STRICT = [
    ('    lp.add("=", balance', '''    backup = lp.variables()
    balance.append((backup, 1.0))
    lp.add("=", balance'''),
    ("    x, info = lp.solve", """    for cost in lp.cost:
        cost[:] = 0
    lp.cost[-1][:] = 1
    x, info = lp.solve"""),
    ("    return {k: max", '''    h["backup"] = x[backup]
    return {k: max'''),
]
SCALE = [("    x, info = lp.solve", """    for cost in lp.cost:
        cost[:] = 0
    f = lp.variables(1, 1., 1., 10.)
    indices = (wind, pv, battery, electrolyzer, tank, booster, o_tank, o_booster, liquefier, l_tank)
    for i, size in zip(indices, base.values(), strict=True):
        lp.add("=", [(i, 1), (f, -size)], rows=1)
    x, info = lp.solve""")]


def run(tag, year, mode):
    r = BASE.loc[tag]
    case = replace(m.SCENARIOS[tag], year=year, modules=False)
    # Order matches indices in SCALE. Liquid storage uses working inventory.
    base = dict(wind_MW=r.wind_MW, pv_MW=r.pv_MW, battery_MWh=r.battery_MWh,
                electrolyzer_MW=r.electrolyzer_MW,
                hydrogen_tank_kg=r.hydrogen_working_gas_t*1000,
                hydrogen_booster_MW=r.hydrogen_booster_MW,
                oxygen_tank_kg=r.oxygen_working_gas_t*1000,
                oxygen_booster_MW=r.oxygen_booster_MW,
                liquefier_kg_h=r.liquefier_t_per_h*1000,
                liquid_tank_kg=r.liquid_oxygen_tank_t*1000*case.parameters["liquid_tank_working_fraction"])
    if mode == "fallback":
        case = replace(case, range_=1., purchase=True, shift_removed=False)
    if mode == "scale" and tag != "S6":
        raise ValueError("Uniform sizing is implemented for S6")
    solve = builder({"strict": STRICT, "fallback": FALLBACK, "scale": SCALE}[mode], base=base)
    w, p = m.resource(year)
    out = dict(case=tag, year=year, mode=mode, wind_FLH=w.sum(), pv_FLH=p.sum(), ok=True)
    try:
        cap, h, _ = solve(case, design={} if mode == "scale" else base, point_bonus=2e5)
    except RuntimeError as exc:
        if "is infeasible" not in str(exc):
            raise
        return dict(out, ok=False, message="Infeasible")
    if mode == "strict":
        a = h.backup
        load = (h.wind_MW + h.pv_MW + a - h.curtailed_MW
                + h.battery_discharge_MW - h.battery_charge_MW)
        out.update(ok=bool(a.sum() < .001), strict_MWh=a.sum(), strict_peak_MW=a.max(),
                   strict_share=a.sum()/load.sum(), strict_peak_share=(a/load).max(),
                   strict_hours=int((a > 1e-5).sum()))
    else:
        result = m.evaluate(case, cap, h)[0]
        out.update(H2_delivered_share=h.weight.mean(), hours_below_full=int((h.weight < .999).sum()),
                   lambda_min=h.weight.min(), methanol_share=h.methanol_t_h.sum()/r.methanol_t_per_a,
                   LCOM=result["LCOM_CNY_per_t"], CI=result["carbon_intensity_t_per_t"],
                   grid_MWh=h.purchased_MW.sum(), factor=cap["wind_MW"]/r.wind_MW)
        if mode == "fallback":
            params = case.parameters
            fee = (1+params["off_site_ratio"])*m.UNITS["shift"][0]*params["maintenance_existing"]
            out["LCOM_no_shift_maintenance"] = out["LCOM"] - fee/h.methanol_t_h.sum()
            out["LCOM_no_carbon_no_shift_maintenance"] = (
                out["LCOM_no_shift_maintenance"] - params["carbon_price"]*out["CI"])
        else:
            out["delta"] = out["LCOM"] - r.LCOM_CNY_per_t
            out["expanded"] = {k: result[k] for k in result if k.startswith((
                "wind_MW", "pv_MW", "battery_MWh", "electrolyzer_MW", "hydrogen_working",
                "oxygen_working", "hydrogen_booster", "oxygen_booster", "liquefier_", "liquid_oxygen_"))}
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["S2", "S3", "S6"])
    parser.add_argument("year", type=int, choices=range(2020, 2026))
    parser.add_argument("mode", choices=["strict", "fallback", "scale"])
    args = parser.parse_args()
    print(json.dumps(run(args.scenario, args.year, args.mode), indent=2))
