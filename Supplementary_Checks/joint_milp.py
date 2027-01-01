"""SI Table S2a. Solve a single annual joint model and its separate LP relaxation."""
import argparse
import json

import highspy
import numpy as np
import pandas as pd
from scipy.sparse import vstack

from common import BASE, RESULTS, asu_charge, builder, m, offgrid_ccs


def run(tag, seconds, gap):
    ccs = tag == "S1CCS"
    case = offgrid_ccs() if ccs else m.SCENARIOS[tag]
    if ccs:
        two, _, _, warm, _ = m.solve_case(case)
        baseline = two["LCOM_CNY_per_t"]
        annual = two["methanol_t_per_a"]
    else:
        warm = pd.read_csv(RESULTS / f"{tag}_hourly.csv")
        baseline = BASE.loc[tag].LCOM_CNY_per_t
        annual = BASE.loc[tag].methanol_t_per_a
    result = {"scenario": tag, "two_stage_LCOM": baseline}

    def joint(lp, v):
        # Relaxed online counts can equal power / 5, recovering the LP stack cost.
        _, relaxation = lp.solve(7200)
        lower = relaxation["objective_CNY_per_a"]
        mode = lp.variables(upper=1)
        integers = [mode]
        hints = [(warm.battery_discharge_MW <= 1e-6).astype(float).to_numpy()]
        if case.hydrogen:
            installed, online = lp.variables(1), lp.variables()
            lp.add("=", [(installed, 5), (v["electrolyzer"], -1)], rows=1)
            lp.add("<", [(online, 1), (installed, -1)])
            lp.add("<", [(online, 2), (v["power"], -1)])
            lp.add("<", [(online, -5), (v["power"], 1)])
            integers.extend([np.array([installed]), online])
            hints.extend([np.array([round(BASE.loc[tag].electrolyzer_MW / 5)]),
                          warm.modules_on.to_numpy()])
        cost = np.concatenate(lp.cost)
        if case.hydrogen:
            cost[v["power"]] -= v["stack"]
            cost[online] = 5 * v["stack"]
        # Annual cost of a feasible design bounds the battery expense. B/4 still applies.
        limit = baseline * annual / cost[v["battery"]] / 4
        lp.add("<", [(v["charge"], 1), (mode, -limit)])
        lp.add("<", [(v["discharge"], 1), (mode, limit)], limit)
        a, b = lp.matrix("=")
        g, d = lp.matrix("<")
        mat = vstack([a, g], format="csr")
        h = highspy.Highs()
        for key, value in [("threads", 2), ("time_limit", seconds),
                           ("mip_rel_gap", gap), ("output_flag", False)]:
            h.setOptionValue(key, value)
        h.addVars(lp.size, np.concatenate(lp.lower), np.concatenate(lp.upper))
        h.changeColsCost(lp.size, np.arange(lp.size, dtype=np.int32), cost)
        h.addRows(mat.shape[0], np.r_[b, np.full(len(d), -np.inf)], np.r_[b, d],
                  mat.nnz, mat.indptr, mat.indices, mat.data)
        ids = np.concatenate(integers).astype(np.int32)
        h.changeColsIntegrality(len(ids), ids, np.ones(len(ids), dtype=np.uint8))
        h.setSolution(len(ids), ids, np.concatenate(hints))
        h.run()
        sol = h.getSolution()
        status = h.modelStatusToString(h.getModelStatus())
        if not sol.value_valid or h.getInfo().primal_solution_status != highspy.SolutionStatus.kSolutionStatusFeasible:
            raise RuntimeError(f"No integer incumbent: {status}")
        x = np.array(sol.col_value)
        violation = max(abs(a @ x - b).max(), (g @ x - d).max(),
                        abs(x[ids] - np.rint(x[ids])).max())
        if violation > 1e-4:
            raise RuntimeError(f"Constraint residual {violation}")
        z = h.getObjectiveValue()
        result.update(status=status, mip_gap_pct=100*h.getInfo().mip_gap,
                      Z_LP_relax=lower, Z_MILP=z, max_residual=violation,
                      objective_gap_pct=100*(z/lower-1),
                      fixed_price_gap_CNY_t=(z-lower)/annual)
        if case.hydrogen:
            result["online"] = np.rint(x[online])
        return x, {}

    solve = builder([("x, info = lp.solve(time_limit)", "x, info = joint(lp, locals())")],
                    joint=joint)
    cap, hourly, _ = solve(case)
    if case.hydrogen:
        hourly["modules_on"] = result.pop("online")
    cost = m.evaluate(case, cap, hourly)[0]["LCOM_CNY_per_t"]
    result["MILP_LCOM"] = cost + (asu_charge() if ccs else 0)
    result["delta_CNY_t"] = result["MILP_LCOM"] - baseline
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["S1", "S1CCS", "S2", "S3", "S4", "S5", "S6"])
    parser.add_argument("--seconds", type=float, default=1800)
    parser.add_argument("--gap", type=float, default=0.001)
    args = parser.parse_args()
    print(json.dumps(run(args.scenario, args.seconds, args.gap), indent=2))
