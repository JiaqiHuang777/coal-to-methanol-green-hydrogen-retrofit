"""S1 and S2 with a grid connection: purchased electricity for the plant loads and, in one case,
sale of up to 20% of the generation. Hydrogen is still produced with wind and PV electricity only.

    python 11_Grid_Connection.py --workers 3
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import Case, run_cases

CASES = [
    Case("S1 with grid", "S0", hydrogen=False, shift_removed=False, purchase=True, modules=False),
    Case("S2 with grid", "S2", purchase=True, modules=False),
    Case("S2 with grid and sale", "S2", purchase=True, sale=True, modules=False),
]
if __name__ == "__main__":
    run_cases("Grid_Connection", CASES, __doc__)
