"""Fixed, weekly and hourly adjustment of the coal-to-hydrogen ratio at the same minimum annual output.
--supplement solves the cases over the whole range between S0 and S2 and further ways of adjustment.

    python 05_Coal_Hydrogen_Ratio.py --workers 3 [--supplement]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import T, Case, options, operating_points, run

S0, S2, RANGE = (operating_points()[k] for k in ("S0", "S2", "CH_0.80"))


def output(limit):
    a, b = (q["emissions_t_h"] - limit * q["methanol_t_h"] for q in (S0, S2))
    weight = a / (a - b)
    return T * ((1 - weight) * S0["methanol_t_h"] + weight * S2["methanol_t_h"]) * (1 - 1e-9)


BASE = dict(
    point="S2", shift_removed=False, range_=RANGE["hydrogen_kg_h"] / S2["hydrogen_kg_h"], methanol_target=output(1.40)
)
CASES = [
    Case("Fixed", **BASE, fixed_weight=True),
    Case("Weekly", **BASE, ramp=0.02, hold=168, window=24),
    Case("Hourly", **BASE),
]
FULL = dict(point="S2", shift_removed=False, range_=1.0, modules=False)
LIMITED = dict(FULL, range_=BASE["range_"])
RAMP, WEEKLY = dict(ramp=0.02), dict(ramp=0.02, hold=168, window=24)
SUPPLEMENT = [Case(f"hourly, limit {x:.2f}", **FULL, methanol_target=output(x)) for x in (1.50, 1.25, 1.00, 0.75, 0.50)]
SUPPLEMENT += [
    Case(f"{name}, limit {x:.2f}", **FULL, **mode, methanol_target=output(x))
    for name, mode, limits in (
        ("weekly with ramp", WEEKLY, (1.25, 1.00, 0.75)),
        ("weekly", dict(hold=168), (1.25, 1.00, 0.75)),
        ("daily with ramp", dict(ramp=0.02, hold=24, window=8), (1.25, 1.00, 0.75)),
        ("daily", dict(hold=24), (1.25, 1.00, 0.75)),
        ("ramp 5%", dict(ramp=0.05), (0.75,)),
        ("ramp 2%", RAMP, (1.25, 1.00, 0.75)),
        ("ramp 0.5%", dict(ramp=0.005), (0.75,)),
    )
    for x in limits
]
SUPPLEMENT += [
    Case(f"up to 30.8 kg/t, {name}, limit {x:.2f}", **LIMITED, **mode, methanol_target=output(x))
    for name, mode in (("hourly", {}), ("weekly with ramp", WEEKLY), ("fixed", dict(fixed_weight=True)))
    for x in (1.40, 1.35)
]
SUPPLEMENT += [Case("fixed at 30.8 kg/t", **LIMITED, fixed_weight=True)]
if __name__ == "__main__":
    parser = options(__doc__)
    parser.add_argument("--supplement", action="store_true", help="cases over the whole range between S0 and S2")
    a = parser.parse_args()
    run(
        "Adjustment_Supplement" if a.supplement else "Adjustment",
        SUPPLEMENT if a.supplement else CASES,
        workers=a.workers,
        time_limit=a.time_limit,
        output=a.output,
    )
