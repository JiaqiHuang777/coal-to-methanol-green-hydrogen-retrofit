"""S3 with 25-100% of the CO2-rich gas reused, and the CO2 fees at which two scenarios have the same cost.

python 08_CO2_Reuse_Fraction.py --workers 4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import PARAMETERS, Case, reference_results, run_cases

CASES = [Case(f"reuse {x}%", f"reuse_{x}%", oxygen="none", liquid=(1.4, 5300.0)) for x in (25, 50, 75, 100)]


def break_even_fee(a, b, summary):
    cost, stored = summary["LCOM_CNY_per_t"], summary["CO2_to_storage_kg_per_t"] / 1e3
    return PARAMETERS["CO2_fee"] + (cost[a] - cost[b]) / (stored[b] - stored[a])


if __name__ == "__main__":
    run_cases("CO2_Reuse", CASES, __doc__)
    summary = reference_results()["Summary"]
    for a, b in (("S6", "S0+CCS"), ("S6", "S5")):
        print(f"{a} and {b} have the same cost at a CO2 fee of {break_even_fee(a, b, summary):.0f} CNY/t CO2")
