"""Dispatch of S2, designed with the weather of 2025, in the weather years 2015-2025.

python 09_Weather_Years.py --workers 4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import Case, options, reference_results, run

CASES = [Case(str(y), "S2", range_=1.0, year=y, purchase=True, modules=False) for y in range(2015, 2026)]
if __name__ == "__main__":
    a = options(__doc__).parse_args()
    s2 = reference_results()["Summary"].loc["S2"]
    design = dict(
        wind_MW=s2.wind_MW,
        pv_MW=s2.pv_MW,
        battery_MWh=s2.battery_MWh,
        electrolyzer_MW=s2.electrolyzer_MW,
        hydrogen_tank_kg=1e3 * s2.hydrogen_working_gas_t,
        hydrogen_booster_MW=s2.hydrogen_booster_MW,
    )
    run(
        "Weather_Years",
        CASES,
        workers=a.workers,
        time_limit=a.time_limit,
        output=a.output,
        design=design,
        point_bonus=2e5,
    )
