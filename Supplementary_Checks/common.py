"""Read the published scenarios and extend a private copy of the annual LP builder."""
from dataclasses import replace
import inspect
from pathlib import Path
import sys

import pandas as pd

MODEL = Path(__file__).resolve().parents[1] / "Model"
sys.path.insert(0, str(MODEL))
import Methanol_MILP as m

RESULTS = MODEL / "Results" / "Scenarios"
BASE = pd.read_csv(RESULTS / "Summary.csv", index_col=0)


def builder(edits, **hooks):
    # Reuse all balance equations without changing the installed model or its files.
    source = inspect.getsource(m.optimize)
    for old, new in edits:
        if source.count(old) != 1:
            raise RuntimeError(f"Unexpected model version at {old!r}")
        source = source.replace(old, new)
    namespace = dict(vars(m), **hooks)
    exec(source, namespace)
    return namespace["optimize"]


def offgrid_ccs():
    return replace(m.SCENARIOS["S1"], point="S0+CCS", name="S1CCS")


def asu_charge():
    # The original model adds the ASU extension automatically only for purchased power.
    base = m.SCENARIOS["S0+CCS"]
    output = BASE.loc["S0+CCS"].methanol_t_per_a / m.T
    def charge(case):
        return m.existing_plant(case, output, case.parameters)[0]["air_separation"]
    return (charge(base) - charge(m.SCENARIOS["S1"])) / (output * m.T)
