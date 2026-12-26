"""Carbon-to-hydrogen ratio of the feed between S1 (1.36) and S3 (0.31).

python 07_Feed_Carbon_Hydrogen_Ratio.py --workers 3
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import Case, run_cases

POINTS = {"CH_1.00": "CH_1.00", "CH_0.80": "CH_0.80", "CH_0.52": "S2_shift_kept"}
CASES = [Case(n, p, shift_removed=False, oxygen="part", liquid=(1.2, 4650.0)) for n, p in POINTS.items()]
if __name__ == "__main__":
    run_cases("Feed_Ratio", CASES, __doc__)
