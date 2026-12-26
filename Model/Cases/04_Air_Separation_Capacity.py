"""S3 with gas tanks only and with a part of the air separation unit retained.

python 04_Air_Separation_Capacity.py --workers 4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import Case, run_cases

CASES = [Case("S3 gas tanks only", "S2", oxygen="none"), Case("S3 part of the ASU, optimal", "S2", oxygen="part")]
CASES += [Case(f"S3 part of the ASU, {q} t/h", "S2", oxygen="part", asu_fixed=1e3 * q) for q in (8, 15, 27, 33)]
if __name__ == "__main__":
    run_cases("Air_Separation", CASES, __doc__)
