"""S2-S6 with a part of the water-gas shift kept instead of removed.

python 06_Partial_Shift.py --workers 4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import Case, run_cases

LIQUID = (1.2, 4650.0)
CASES = [Case("S2 shift kept", "S2_shift_kept", shift_removed=False)]
CASES += [
    Case(f"{s} shift kept", p, shift_removed=False, oxygen="part", liquid=LIQUID)
    for s, p in (("S3", "S2_shift_kept"), ("S4", "S4_shift_kept"), ("S5", "S5_shift_kept"), ("S6", "S6_shift_kept"))
]
if __name__ == "__main__":
    run_cases("Partial_Shift", CASES, __doc__)
