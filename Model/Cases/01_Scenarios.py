"""Scenarios S0, S0+CCS and S1-S6.

python 01_Scenarios.py --workers 4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Methanol_MILP import SCENARIOS, run_cases

if __name__ == "__main__":
    run_cases("Scenarios", list(SCENARIOS.values()), __doc__)
