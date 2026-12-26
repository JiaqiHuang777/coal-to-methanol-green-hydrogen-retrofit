"""S2 with one setting changed and capacity and operation optimized again.

The factors on wind and PV act on the hourly capacity factors, which are limited to 1; with the
factor 1.1 the annual wind generation rises by 8.6%.

    python 10_Supplementary_Cases.py --workers 4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from Methanol_MILP import T, Case, resource, run_cases

HOURS = [float(x.sum()) for x in resource(2025)]


def shutdown(month, hours=760):
    start = 24 * int(np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30])[month - 1])
    on = np.ones(T)
    on[(start + np.arange(hours)) % T] = 0
    return tuple(on)


def s2(name, **settings):
    return Case(name, "S2", modules=False, **settings)


CASES = [
    s2("S2 continuous"),
    s2("wind and PV hours x 0.9", resource_factor=(0.9, 0.9)),
    s2("wind and PV hours x 1.1", resource_factor=(1.1, 1.1)),
    s2("wind 1856 h, PV 1419 h", resource_factor=(1856 / HOURS[0], 1419 / HOURS[1])),
    s2("wind hours x 0.9", resource_factor=(0.9, 1.0)),
    s2("wind hours x 1.1", resource_factor=(1.1, 1.0)),
    s2("PV hours x 0.9", resource_factor=(1.0, 0.9)),
    s2("PV hours x 1.1", resource_factor=(1.0, 1.1)),
    s2("8400 h spread evenly", availability=8400 / T),
    s2("8000 h spread evenly", availability=8000 / T),
    s2("shutdown from 1 October", availability=shutdown(10)),
    s2("shutdown from 1 January", availability=shutdown(1)),
    s2("shutdown from 1 April", availability=shutdown(4)),
    s2("electrolyzer 1224 CNY/kW", changes={"electrolyzer_investment": 1224.0}),
    s2("electrolyzer 1836 CNY/kW", changes={"electrolyzer_investment": 1836.0}),
    s2("electrolyzer 2500 CNY/kW", changes={"electrolyzer_investment": 2500.0}),
    s2("PV investment -20%", changes={"pv_investment": 2560.0}),
    s2("wind investment -24.3%", changes={"wind_investment": 2800.0}),
    s2("wind and PV investment -20%", changes={"wind_investment": 2960.0, "pv_investment": 2560.0}),
    s2("coal 362 CNY/t", changes={"coal_price": 362.0}),
    s2("coal 562 CNY/t", changes={"coal_price": 562.0}),
    s2("discount rate 6%", changes={"discount_rate": 0.06}),
    s2("discount rate 10%", changes={"discount_rate": 0.10}),
    s2("replacement cost 100%", changes={"replacement_cost_ratio": 1.0}),
    s2("hydrogen storage efficiency 99%", changes={"hydrogen_storage_efficiency": 0.99}),
]
if __name__ == "__main__":
    run_cases("Supplementary", CASES, __doc__)
