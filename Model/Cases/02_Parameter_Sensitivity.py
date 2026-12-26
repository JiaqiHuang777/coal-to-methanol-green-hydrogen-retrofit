"""Change in the methanol cost when one parameter changes by 40% at unchanged capacity and operation.

python 02_Parameter_Sensitivity.py [--change 0.4]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import new_folder, reference_results

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--change", type=float, default=0.4, help="relative change of the parameter")
    a = parser.parse_args()
    parts = reference_results()["Cost_by_Parameter"].drop(columns="Fixed cost of the existing plant")
    table = (parts * a.change).T.rename_axis("parameter")
    folder = new_folder("Parameter_Sensitivity")
    table.to_csv(folder / "Cost_Change.csv", encoding="utf-8-sig")
    print(f"cost change in CNY/t for a parameter change of +/-{100 * a.change:g}%")
    print(table.round(1).to_string())
    print(f"results: {folder}")
