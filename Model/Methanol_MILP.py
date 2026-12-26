"""Annual capacity and hourly-dispatch model of a coal-to-methanol plant retrofitted with
wind, PV, electrolytic hydrogen and by-product oxygen (scenarios S0, S0+CCS and S1-S6).

Prices and technical and economic parameters are defined below in PARAMETERS. The operating
points of the process model are read from Case_Inputs/Operating_Points.json, the hourly
capacity factors of wind and PV from Resource_Inputs.xlsx.

The first step optimizes capacities and dispatch as a linear program. The second step rounds the
electrolyzer up to 5 MW modules, fixes the number of modules in operation and the operating mode
of the battery in each hour, and solves the dispatch again with the minimum load of the modules.

    python Methanol_MILP.py --check
    python Methanol_MILP.py --scenario S3
    python Methanol_MILP.py --scenario all --workers 4
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import re
import sys
import time
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.optimize import linprog


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "Case_Inputs"
RESULTS = HERE / "Results"
T = 8760  # hours per year


PARAMETERS = {
    # economy
    "discount_rate": 0.08,  # 1/a
    "evaluation_years": 25,  # a
    "replacement_cost_ratio": 0.80,  # cost of a replacement / cost of the previous purchase
    "maintenance_existing": 0.05,  # 1/a, share of the fixed investment
    "working_capital_ratio": 0.15,  # share of the fixed investment
    "off_site_ratio": 0.25,  # off-site facilities / equipment and installation
    # prices
    "coal_price": 462.08,  # CNY/t, as received
    "power_price": 0.45,  # CNY/kWh, purchased electricity
    "power_sale_price": 0.2595,  # CNY/kWh, Cases/11_Grid_Connection.py
    "carbon_price": 100.0,  # CNY/t CO2
    "demineralized_water_price": 8.0,  # CNY/t
    "cooling_water_price": 4.0,  # CNY/t, make-up water of the circulating cooling water
    "liquid_nitrogen_price": 0.51622,  # CNY/kg, purchased for Rectisol stripping when the ASU is shut down
    "CO2_fee": 237.09260211066902,  # CNY/t CO2, purification and compression, transport, storage
    "EUR_CNY": 8.1185,
    # emissions and energy content
    "grid_emission_factor": 0.8684282229524909,  # t CO2/MWh, purchased electricity
    "LHV_coal": 19.80,  # MJ/kg, as received
    "LHV_methanol": 19.92,  # MJ/kg
    # wind and PV
    "wind_investment": 3700.0,  # CNY/kW
    "wind_maintenance": 0.03,  # 1/a
    "wind_life": 30,  # a
    "pv_investment": 3200.0,  # CNY/kW
    "pv_operation": 25.0,  # CNY/(kW a)
    "pv_life": 25,  # a
    "pv_land": 2.3474,  # ha/MW
    "land_rent": 6000.0,  # CNY/(ha a)
    # alkaline electrolysis with air coolers
    "electrolyzer_investment": 1530.0,  # CNY/kW
    "electrolyzer_maintenance": 0.025,  # 1/a
    "electrolyzer_life": 30,  # a
    "electrolyzer_kWh_per_kg": 55.2772,  # system, including compression to 3.0 MPa
    "electrolyzer_HHV": 39.41,  # kWh/kg H2
    "electrolyzer_module": 5.0,  # MW
    "electrolyzer_minimum_load": 0.40,  # share of the module capacity
    "stack_cost_ratio": 0.11,  # share of the electrolyzer investment
    "stack_life_hours": 60000.0,  # h
    "electrolysis_water": 10.0,  # kg/kg H2
    "air_cooler_investment": 600.0,  # CNY per kW of rejected heat
    "air_cooler_life": 20,  # a
    "air_cooler_maintenance": 0.02,  # 1/a
    "air_cooler_fan": 0.02,  # MWh per MWh of rejected heat
    # battery
    "battery_investment": 935.4,  # CNY/kWh
    "battery_life": 15,  # a
    "battery_maintenance": 0.025,  # 1/a
    "battery_efficiency": 0.921954,  # one way
    "battery_hours": 4.0,  # h
    "battery_level": (0.05, 0.90),  # minimum and maximum state of charge
    # pressure tanks for hydrogen and gaseous oxygen (same cost per mole of gas)
    "tank_investment": 130.271901606,  # CNY/Nm3 H2, rated content, including engineering and installation
    "tank_life": 20,  # a
    "tank_maintenance": 0.02,  # 1/a
    "tank_working_fraction": 0.90,
    "hydrogen_storage_efficiency": 1.0,
    "oxygen_tank_cost_factor": 1.0,
    # compressors for hydrogen and oxygen from the tanks
    "compressor_investment": 49420.638085 * 0.267581,  # CNY/kW
    "compressor_life": 15,  # a
    "compressor_maintenance": 0.04,  # 1/a
    "compressor_cooling_water": 2.0,  # t make-up water per MWh of electricity of the compressors and the liquefier
    # oxygen
    "oxygen_per_hydrogen": 7.936,  # kg/kg
    "oxygen_usable": 0.95,
    "asu_kWh_per_kg": 0.26,
    "asu_capacity": 38333.151857,  # kg/h, existing air separation unit
    "asu_minimum_load": 1.0,  # retained part of the unit; 1.0: full load all year
    "asu_ramp": 0.30,  # 1/h, only if the minimum load is below 1
    "compressor_stages_1_2_kWh_per_kg": 0.10536048388096003,  # saved for by-product oxygen
    "strip_nitrogen": 1804.444377,  # kg/h, liquid nitrogen for Rectisol stripping
    # liquid oxygen
    "liquefier_kWh_per_kg": 0.45,
    "liquefier_reference_investment": 162.0e6,  # CNY, nitrogen liquefier of the reference capacity
    "liquefier_reference_capacity": 28.75,  # t/h
    "liquefier_scale_exponent": 0.65,
    "liquid_tank_investment": 188207.0,  # EUR/t for a nominal content of 1 t, falls with content**(-2/3)
    "liquid_tank_installation": 1.33,  # factor for engineering and installation
    "liquid_life": 20,  # a
    "liquefier_maintenance": 0.04,  # 1/a
    "liquid_tank_maintenance": 0.02,  # 1/a
    "liquid_tank_working_fraction": 0.90,
    "liquid_evaporation": 0.002,  # share of the nominal capacity per day
    "compressor_stage_3_kWh_per_kg": 0.0540180,  # saved for vaporized liquid oxygen
    "liquid_pump_kWh_per_kg": 0.0024,
    "liquefier_block_hours": 24,  # the load of the liquefier is adjusted once per block
    "liquid_auxiliaries": 15.0e6,  # CNY, hydrogen removal, drying, pump and vaporizer
    "liquid_auxiliaries_maintenance": 0.04,  # 1/a
    # shift
    "shift_steam_price": 8.0,  # CNY/t, demineralized water of the shift steam
}

# Fixed investment of the units of the existing plant (CNY, without off-site facilities) and scale exponents
UNITS = {
    "air_separation": (324655912.13136315, 0.50),
    "coal_preparation": (258431869.4900269, 0.67),
    "gasification": (672801216.9681315, 0.67),
    "shift": (166993432.28561315, 0.67),
    "sulfur_removal": (136027758.0792922, 0.67),
    "CO2_removal": (143167450.08122578, 0.67),
    "synthesis": (231341929.87542844, 0.67),
    "distillation": (55585045.6504032, 0.67),
    "hydrogen_recovery": (16821351.31128983, 0.60),
}

M_H2, M_O2, R_GAS, NM3 = 2.01588, 31.9988, 8.314462618, 0.0899438  # g/mol, g/mol, J/(mol K), kg H2/Nm3


@dataclass(frozen=True)
class Case:
    """One case of the model.

    oxygen   "asu": air separation covers the demand; "none": air separation is shut down and
             by-product oxygen covers the demand; "part": the model retains a part of the unit
    liquid   assumed size of the liquid-oxygen store (liquefier t/h, tank t) for its unit prices
    range_   upper limit of the weight of `point` if the plant is adjustable between S0 and `point`
    """

    name: str
    point: str
    power: str = "green"  # "purchased" (S0, S0+CCS) or "green"
    hydrogen: bool = True
    shift_removed: bool = True
    oxygen: str = "asu"
    liquid: tuple | None = None
    asu_fixed: float | None = None  # kg/h, capacity of the unit retained
    range_: float | None = None
    fixed_weight: bool = False  # one constant weight for the whole year
    ramp: float | None = None  # 1/h, relative to the methanol output of S0
    hold: int | None = None  # h, length of the blocks with a constant weight
    window: int = 1  # h, transition window at the beginning of a block
    methanol_target: float | None = None  # t/a, minimum annual output
    purchase: bool = False  # purchased electricity for the plant loads
    sale: bool = False  # sale of up to 20% of the wind and PV generation
    availability: tuple | float = 1.0  # availability of the plant, one value or 8760 hourly values
    year: int = 2025  # weather year
    resource_factor: tuple = (1.0, 1.0)  # factors on the hourly capacity factors of wind and PV (limited to 1)
    modules: bool = True  # second step with 5 MW modules
    storage_margin: float = 1.002  # battery and hydrogen tank in the second step
    changes: dict = field(default_factory=dict)  # changed parameters

    @property
    def parameters(self):
        unknown = set(self.changes) - set(PARAMETERS)
        if unknown:
            raise KeyError(f"unknown parameters: {sorted(unknown)}")
        return {**PARAMETERS, **self.changes}


SCENARIOS = {
    c.name: c
    for c in (
        Case("S0", "S0", power="purchased", hydrogen=False, shift_removed=False),
        Case("S0+CCS", "S0+CCS", power="purchased", hydrogen=False, shift_removed=False),
        Case("S1", "S0", hydrogen=False, shift_removed=False, storage_margin=1.0),
        Case("S2", "S2"),
        Case("S3", "S2", oxygen="none", liquid=(1.457, 5515.0)),
        Case("S4", "S4", oxygen="none", liquid=(1.181, 4648.0)),
        Case("S5", "S5", oxygen="none", liquid=(2.087, 7630.0)),
        Case("S6", "S6", oxygen="none", liquid=(1.731, 6401.0)),
    )
}


@lru_cache(maxsize=None)
def operating_points():
    return json.loads((INPUTS / "Operating_Points.json").read_text(encoding="utf-8"))["points"]


@lru_cache(maxsize=None)
def resource(year=2025):
    data = pd.read_excel(HERE / "Resource_Inputs.xlsx", sheet_name=f"Year_{year}")
    wind, pv = data["wind_capacity_factor"].to_numpy(float), data["pv_capacity_factor"].to_numpy(float)
    if (
        len(data) != T
        or np.any(~np.isfinite(wind + pv))
        or min(wind.min(), pv.min()) < 0
        or max(wind.max(), pv.max()) > 1
    ):
        raise ValueError(f"resource profile of {year} is incomplete")
    return wind, pv


def capital_recovery(p):
    r, n = p["discount_rate"], p["evaluation_years"]
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def annual_charge(life, maintenance, p):
    r, n, phi = p["discount_rate"], p["evaluation_years"], p["replacement_cost_ratio"]
    repeats = sum(phi**j / (1 + r) ** (j * life) for j in range(1, 100) if j * life < n - 1e-9)
    return capital_recovery(p) * (1 + repeats) + maintenance


def compression_work(p_in, p_out, ratio_max=2.1, k=1.41, t_in=298.15, eta_s=0.80, eta_m=0.95):
    n = math.ceil(math.log(p_out / p_in) / math.log(ratio_max))
    return (
        n
        * k
        / (k - 1)
        * R_GAS
        * t_in
        / (M_H2 / 1000)
        * ((p_out / p_in) ** ((k - 1) / (k * n)) - 1)
        / eta_s
        / eta_m
        / 3.6e6
    )


BOOSTER = compression_work(3.101325, 30.5)  # kWh/kg H2, tank -> inlet of the syngas compressor
TRIM = compression_work(30.0, 31.01325)  # kWh/kg H2, electrolyzer -> rated pressure of the tank
OXYGEN_BOOSTER = BOOSTER * M_H2 / M_O2  # kWh/kg O2


def liquid_prices(liquid, p):
    q, x = liquid
    liquefier = (
        p["liquefier_reference_investment"]
        * (q / p["liquefier_reference_capacity"]) ** p["liquefier_scale_exponent"]
        / q
        / 1e3
    )
    tank = p["liquid_tank_installation"] * p["liquid_tank_investment"] * x ** (-2 / 3) * p["EUR_CNY"] / 1e3
    return liquefier, tank


def unit_costs(case, p):
    kwh = p["electrolyzer_kWh_per_kg"]
    heat = 1 - p["electrolyzer_HHV"] / kwh
    tank = (
        p["tank_investment"]
        / NM3
        / p["tank_working_fraction"]
        * annual_charge(p["tank_life"], p["tank_maintenance"], p)
    )
    compressor = p["compressor_investment"] * 1e3 * annual_charge(p["compressor_life"], p["compressor_maintenance"], p)
    u = dict(
        wind=p["wind_investment"] * 1e3 * annual_charge(p["wind_life"], p["wind_maintenance"], p),
        pv=p["pv_investment"] * 1e3 * annual_charge(p["pv_life"], 0, p)
        + p["pv_operation"] * 1e3
        + p["pv_land"] * p["land_rent"],
        battery=p["battery_investment"] * 1e3 * annual_charge(p["battery_life"], p["battery_maintenance"], p),
        electrolyzer=p["electrolyzer_investment"]
        * 1e3
        * annual_charge(p["electrolyzer_life"], p["electrolyzer_maintenance"], p)
        + compressor * TRIM / kwh
        + heat * p["air_cooler_investment"] * 1e3 * annual_charge(p["air_cooler_life"], p["air_cooler_maintenance"], p),
        hydrogen_tank=tank,
        compressor=compressor,
        oxygen_tank=tank * M_H2 / M_O2 * p["oxygen_tank_cost_factor"],
    )
    if case.liquid:
        liquefier, store = liquid_prices(case.liquid, p)
        u["liquefier"] = liquefier * annual_charge(p["liquid_life"], p["liquefier_maintenance"], p)
        u["liquid_tank"] = (
            store / p["liquid_tank_working_fraction"] * annual_charge(p["liquid_life"], p["liquid_tank_maintenance"], p)
        )
    return u


def existing_plant(case, output_max, p):
    rate = capital_recovery(p) + p["maintenance_existing"] + p["discount_rate"] * p["working_capital_ratio"]
    site = 1 + p["off_site_ratio"]
    base, new = operating_points()["S0"], {}
    cost = {u: site * i * rate for u, (i, _) in UNITS.items()}
    if case.shift_removed:
        cost["shift"] -= site * UNITS["shift"][0] * p["maintenance_existing"]
    if case.oxygen == "none":
        cost["air_separation"] -= site * UNITS["air_separation"][0] * p["maintenance_existing"]
    ratio = output_max / base["methanol_t_h"]
    if ratio > 1.0001:
        new = {u: site * UNITS[u][0] * (ratio - 1) ** UNITS[u][1] for u in ("synthesis", "distillation")}
    oxygen = operating_points()[case.point]["oxygen_kg_h"]
    if case.power == "purchased" and oxygen > 1.0001 * base["oxygen_kg_h"]:
        new["air_separation"] = site * UNITS["air_separation"][0] * (oxygen / base["oxygen_kg_h"] - 1)
    for u, investment in new.items():
        cost[u] += investment * rate
    return cost, new


class LinearProgram:

    def __init__(self):
        self.size, self.cost, self.lower, self.upper = 0, [], [], []
        self.terms = {"=": [], "<": []}
        self.rhs = {"=": [], "<": []}
        self.rows = {"=": 0, "<": 0}

    def variables(self, n=T, cost=0.0, lower=0.0, upper=np.inf):
        index = np.arange(self.size, self.size + n)
        self.size += n
        for store, value in ((self.cost, cost), (self.lower, lower), (self.upper, upper)):
            store.append(np.broadcast_to(np.asarray(value, float), (n,)).copy())
        return index if n > 1 else int(index[0])

    def add(self, sense, terms, rhs=0.0, rows=T):
        start = self.rows[sense]
        for index, coefficient in terms:
            index = np.broadcast_to(np.asarray(index), (rows,))
            coefficient = np.broadcast_to(np.asarray(coefficient, float), (rows,))
            keep = coefficient != 0
            self.terms[sense].append((start + np.flatnonzero(keep), index[keep], coefficient[keep]))
        self.rhs[sense].append(np.broadcast_to(np.asarray(rhs, float), (rows,)).copy())
        self.rows[sense] += rows

    def add_sum(self, sense, terms, rhs):
        row = self.rows[sense]
        for index, coefficient in terms:
            index = np.atleast_1d(index)
            self.terms[sense].append(
                (np.full(len(index), row), index, np.broadcast_to(np.asarray(coefficient, float), index.shape))
            )
        self.rhs[sense].append(np.array([rhs], float))
        self.rows[sense] += 1

    def matrix(self, sense):
        if not self.rows[sense]:
            return None, None
        r, c, v = (np.concatenate(x) for x in zip(*self.terms[sense]))
        return sp.csr_matrix((v, (r, c)), shape=(self.rows[sense], self.size)), np.concatenate(self.rhs[sense])

    def solve(self, time_limit):
        cost, lower, upper = (np.concatenate(x) for x in (self.cost, self.lower, self.upper))
        a_ub, b_ub = self.matrix("<")
        a_eq, b_eq = self.matrix("=")
        start = time.perf_counter()
        s = linprog(
            cost,
            A_ub=a_ub,
            b_ub=b_ub,
            A_eq=a_eq,
            b_eq=b_eq,
            bounds=np.column_stack([lower, upper]),
            method="highs-ipm",
            options={"presolve": True, "time_limit": time_limit},
        )
        if s.status != 0:
            raise RuntimeError(f"no optimal solution: {s.message}")
        residual = max(
            float(np.abs(a_eq @ s.x - b_eq).max()),
            float((a_ub @ s.x - b_ub).max()),
            float((lower - s.x).max()),
            float((s.x - upper).max()),
        )
        info = dict(
            objective_CNY_per_a=float(s.fun),
            seconds=round(time.perf_counter() - start, 1),
            variables=self.size,
            constraints=self.rows["="] + self.rows["<"],
            largest_violation=residual,
        )
        if residual > 1e-4:
            raise RuntimeError(f"solution violates a constraint by {residual:.2e}")
        return s.x, info


def optimize(case, *, design=None, pattern=None, point_bonus=0.0, time_limit=7200.0):
    """Capacities and hourly dispatch of one case.

    design       capacities to be fixed; all others are optimized
    pattern      hourly number of modules in operation and battery mode (second step)
    point_bonus  CNY/h for operation at `point`; keeps an adjustable plant there unless the supply
                 is insufficient (weather years); not part of the reported cost
    """
    p, u, points = case.parameters, None, operating_points()
    u = unit_costs(case, p)
    design = design or {}
    cf_wind, cf_pv = (
        np.minimum(x * f, 1.0) if f != 1.0 else x for x, f in zip(resource(case.year), case.resource_factor)
    )
    on = np.broadcast_to(np.asarray(case.availability, float), (T,))
    q0 = points["S0"] if case.range_ is not None else points[case.point]
    q1 = points[case.point]
    nitrogen = p["strip_nitrogen"] * p["liquid_nitrogen_price"] if case.oxygen == "none" else 0.0
    kwh, next_ = p["electrolyzer_kWh_per_kg"], np.roll(np.arange(T), -1)
    lp = LinearProgram()

    def capacity(name, cost, upper=np.inf):
        value = design.get(name)
        return lp.variables(1, cost, 0.0 if value is None else value, upper if value is None else value)

    hourly_cost = (
        lambda q: q["coal_t_h"] * p["coal_price"]
        + q["other_variable_cost_CNY_h"]
        + q["limestone_CNY_h"]
        + nitrogen
        + q["stored_CO2_t_h"] * p["CO2_fee"]
        + p["carbon_price"] * q["emissions_t_h"]
    )
    adjustable = case.range_ is not None
    if adjustable:
        change = on * (hourly_cost(q1) - hourly_cost(q0) - point_bonus)
        step = q1["methanol_t_h"] - q0["methanol_t_h"]
        if case.fixed_weight:
            constant = (
                case.range_
                if case.methanol_target is None
                else (case.methanol_target - (on * q0["methanol_t_h"]).sum()) / (on * step).sum()
            )
            if constant > case.range_:
                raise RuntimeError(
                    f"{case.name}: the output target needs a weight of {constant:.4f}, above the limit of {case.range_:.4f}"
                )
            weight = np.full(T, lp.variables(1, change.sum(), constant, constant))
        else:
            weight = lp.variables(cost=change, upper=case.range_)

    def demand(key, factor=1.0):
        terms = [(weight, factor * on * (q1[key] - q0[key]))] if adjustable else []
        return terms, factor * on * q0[key]

    if adjustable and not case.fixed_weight:
        if case.ramp is not None:
            both = ((on > 0) & (np.roll(on, 1) > 0)).astype(float)
            for sign in (1.0, -1.0):
                lp.add(
                    "<",
                    [(weight, sign * step * both), (np.roll(weight, 1), -sign * step * both)],
                    case.ramp * points["S0"]["methanol_t_h"],
                )
        if case.hold:
            inside = np.flatnonzero(np.arange(T) % case.hold >= case.window)
            lp.add("=", [(weight[inside], 1.0), (weight[inside - 1], -1.0)], rows=len(inside))
        if case.methanol_target:
            lp.add_sum("<", [(weight, -on * step)], float((on * q0["methanol_t_h"]).sum()) - case.methanol_target)

    wind, pv = capacity("wind_MW", u["wind"]), capacity("pv_MW", u["pv"])
    battery = capacity("battery_MWh", u["battery"])
    charge, discharge, level, curtailed = (lp.variables() for _ in range(4))
    balance = [(wind, cf_wind), (pv, cf_pv), (discharge, 1.0), (charge, -1.0), (curtailed, -1.0)]
    generation = [(curtailed, 1.0), (wind, -cf_wind), (pv, -cf_pv)]
    plant_terms, plant_power = demand("plant_power_MW")

    eta = p["battery_efficiency"]
    lp.add("=", [(level[next_], 1.0), (level, -1.0), (charge, -eta), (discharge, 1 / eta)])
    lp.add("<", [(level, 1.0), (battery, -p["battery_level"][1])])
    lp.add("<", [(level, -1.0), (battery, p["battery_level"][0])])
    share = 1 / p["battery_hours"]
    if pattern is None:
        lp.add("<", [(charge, 1.0), (battery, -share)])
        lp.add("<", [(discharge, 1.0), (battery, -share)])
    else:
        lp.add("<", [(charge, 1.0), (battery, -share * pattern["charging"])])
        lp.add("<", [(discharge, 1.0), (battery, -share * (1 - pattern["charging"]))])

    stack = p["stack_cost_ratio"] * p["electrolyzer_investment"] * 1e3 / p["stack_life_hours"]
    if case.hydrogen:
        water = 1e3 / kwh * p["electrolysis_water"] / 1e3 * p["demineralized_water_price"]
        cooling = p["compressor_cooling_water"] * p["cooling_water_price"]
        electrolyzer = capacity("electrolyzer_MW", u["electrolyzer"])
        power = lp.variables(cost=water + TRIM / kwh * cooling + (stack if pattern is None else 0.0))
        fan = (1 - p["electrolyzer_HHV"] / kwh) * p["air_cooler_fan"]
        h2 = 1e3 / kwh
        lp.add("<", [(power, 1.0), (electrolyzer, -1.0)])
        if pattern is not None:
            module = p["electrolyzer_module"]
            lp.add("<", [(power, 1.0)], module * pattern["modules"])
            lp.add("<", [(power, -1.0)], -module * p["electrolyzer_minimum_load"] * pattern["modules"])
        tie_h2 = 1e-6 if case.oxygen != "asu" else 0.0
        tank, booster = capacity("hydrogen_tank_kg", u["hydrogen_tank"]), capacity(
            "hydrogen_booster_MW", u["compressor"]
        )
        eff = p["hydrogen_storage_efficiency"]
        h_level, h_in = lp.variables(cost=tie_h2), lp.variables()
        h_out = lp.variables(cost=BOOSTER * eff / 1e3 * cooling)
        g_terms, g = demand("hydrogen_kg_h")
        lp.add("=", [(h_level[next_], 1.0), (h_level, -1.0), (h_in, -1.0), (h_out, 1.0)])
        lp.add("=", [(power, h2), (h_out, eff), (h_in, -1.0)] + [(i, -c) for i, c in g_terms], g)
        lp.add("<", [(h_in, 1.0), (power, -h2)])
        lp.add("<", [(h_out, eff)] + [(i, -c) for i, c in g_terms], g)
        lp.add("<", [(h_level, 1.0), (tank, -1.0)])
        lp.add("<", [(h_out, BOOSTER * eff / 1e3), (booster, -1.0)])
        balance += [(power, -1.0 - TRIM / kwh - fan), (h_out, -BOOSTER * eff / 1e3)]

    o_terms, o = demand("oxygen_kg_h")
    _, o_gasifier = demand("gasifier_oxygen_kg_h")
    asu_power = p["asu_kWh_per_kg"] / 1e3
    constant_saving = 0.0
    if case.oxygen == "asu":
        balance += [(i, -asu_power * c) for i, c in o_terms]
        plant_power = plant_power + asu_power * o
        plant_terms = plant_terms + [(i, asu_power * c) for i, c in o_terms]
    else:
        by_product = p["oxygen_per_hydrogen"] * p["oxygen_usable"] * h2
        o_tank, o_booster = capacity("oxygen_tank_kg", u["oxygen_tank"]), capacity("oxygen_booster_MW", u["compressor"])
        o_level = lp.variables()
        o_out = lp.variables(cost=1e-6 if case.oxygen == "part" else 0.0)
        change = [(o_level[next_], 1.0), (o_level, -1.0)]
        supply, liquid_in, liquid_out = [(power, by_product)], None, None
        if case.oxygen == "part":
            asu = lp.variables(cost=1e-4)
            asu_size = (
                capacity("asu_kg_h", 0.0, p["asu_capacity"])
                if case.asu_fixed is None
                else lp.variables(1, 0.0, case.asu_fixed, case.asu_fixed)
            )
            lp.add("<", [(asu, 1.0), (asu_size, -on)])
            lp.add("<", [(asu, -1.0), (asu_size, p["asu_minimum_load"] * on)])
            if p["asu_minimum_load"] < 1:
                for sign in (1.0, -1.0):
                    lp.add("<", [(asu[next_], sign), (asu, -sign), (asu_size, -p["asu_ramp"])])
            supply.append((asu, 1.0))
        if case.liquid:
            fill = p["liquid_tank_working_fraction"]
            liquefier, l_tank = capacity("liquefier_kg_h", u["liquefier"]), capacity("liquid_tank_kg", u["liquid_tank"])
            l_level, liquid_in, liquid_out = lp.variables(), lp.variables(cost=1e-6), lp.variables()
            lp.add(
                "=",
                [
                    (l_level[next_], 1.0),
                    (l_level, -1.0),
                    (liquid_in, -1.0),
                    (liquid_out, 1.0),
                    (l_tank, p["liquid_evaporation"] / 24 / fill),
                ],
            )
            lp.add("<", [(l_level, 1.0), (l_tank, -1.0)])
            lp.add("<", [(liquid_in, 1.0), (liquefier, -1.0)])
            lp.add("<", [(liquid_in, 1.0)] + change + [(power, -by_product)])
            lp.add("<", [(liquid_out, 1.0)], o_gasifier)
            block = np.flatnonzero(np.arange(T) % p["liquefier_block_hours"] > 0)
            lp.add("=", [(liquid_in[block], 1.0), (liquid_in[block - 1], -1.0)], rows=len(block))
            supply += [(liquid_out, 1.0), (liquid_in, -1.0)]
            balance += [
                (liquid_in, -p["liquefier_kWh_per_kg"] / 1e3),
                (liquid_out, (p["compressor_stage_3_kWh_per_kg"] - p["liquid_pump_kWh_per_kg"]) / 1e3),
            ]
        lp.add("<", change + [(i, -c) for i, c in supply], -o)
        lp.add("<", [(i, -c) for i, c in change] + [(o_out, -1.0)])
        lp.add("<", change + [(o_out, 1.0), (power, -by_product)])
        lp.add("<", [(o_out, 1.0)] + ([(liquid_in, -1.0)] if case.liquid else []), o)
        lp.add("<", [(o_level, 1.0), (o_tank, -1.0)])
        lp.add("<", [(o_out, OXYGEN_BOOSTER / 1e3), (o_booster, -1.0)])
        balance.append((o_out, -OXYGEN_BOOSTER / 1e3))
        saving = p["compressor_stages_1_2_kWh_per_kg"] / 1e3
        if case.oxygen == "none":
            constant_saving = saving * o_gasifier
        else:
            fed = lp.variables(cost=-1e-7, upper=o_gasifier)
            lp.add("<", [(fed, 1.0), (asu, 1.0)], o)
            lp.add("<", [(fed, -1.0), (asu, -1.0)], -o_gasifier)
            balance += [(fed, saving), (asu, -asu_power)]

    if case.purchase:
        purchased = lp.variables(cost=p["power_price"] * 1e3 + p["carbon_price"] * p["grid_emission_factor"])
        balance.append((purchased, 1.0))
        lp.add("<", [(purchased, 1.0)] + [(i, -c) for i, c in plant_terms], plant_power)
    if case.sale:
        sold = lp.variables(cost=-p["power_sale_price"] * 1e3)
        balance.append((sold, -1.0))
        generation.append((sold, 1.0))
        lp.add_sum("<", [(sold, 1.0), (wind, -0.2 * cf_wind.sum()), (pv, -0.2 * cf_pv.sum())], 0.0)
    if adjustable:
        balance += [(weight, -on * (q1["plant_power_MW"] - q0["plant_power_MW"]))]
    lp.add("=", balance, plant_power - constant_saving)
    lp.add("<", generation)

    x, info = lp.solve(time_limit)

    value = lambda index: x[index]
    capacities = dict(wind_MW=value(wind), pv_MW=value(pv), battery_MWh=value(battery))
    net = eta * value(charge) - value(discharge) / eta
    ch, dis = np.maximum(net, 0) / eta, np.maximum(-net, 0) * eta
    extra = value(charge) - value(discharge) - ch + dis
    lam = value(weight) if adjustable else np.ones(T)
    mix = lambda key: on * (q0[key] + lam * (q1[key] - q0[key])) if adjustable else on * q1[key]
    h = pd.DataFrame({"hour": np.arange(1, T + 1), "wind_MW": value(wind) * cf_wind, "pv_MW": value(pv) * cf_pv})
    room = h.wind_MW + h.pv_MW - value(curtailed) - extra - (value(sold) if case.sale else 0.0)
    if pattern is not None or room.min() < -1e-8:
        ch, dis, extra = value(charge), value(discharge), np.zeros(T)
    h["battery_charge_MW"], h["battery_discharge_MW"], h["battery_level_MWh"] = ch, dis, value(level)
    h["curtailed_MW"] = value(curtailed) + extra
    h["purchased_MW"] = value(purchased) if case.purchase else 0.0
    h["sold_MW"] = value(sold) if case.sale else 0.0
    h["weight"], h["availability"] = lam, on
    for key, name in (
        ("methanol_t_h", "methanol_t_h"),
        ("coal_t_h", "coal_t_h"),
        ("plant_power_MW", "plant_power_MW"),
        ("oxygen_kg_h", "oxygen_demand_kg_h"),
        ("gasifier_oxygen_kg_h", "gasifier_oxygen_kg_h"),
        ("emissions_t_h", "process_emissions_t_h"),
        ("hydrogen_kg_h", "hydrogen_demand_kg_h"),
    ):
        h[name] = mix(key)
    if case.hydrogen:
        capacities.update(
            electrolyzer_MW=value(electrolyzer), hydrogen_tank_kg=value(tank), hydrogen_booster_MW=value(booster)
        )
        h["electrolyzer_MW"], h["hydrogen_to_tank_kg_h"], h["hydrogen_from_tank_kg_h"], h["hydrogen_tank_kg"] = (
            value(power),
            value(h_in),
            value(h_out),
            value(h_level),
        )
        h["modules_on"] = pattern["modules"] if pattern is not None else np.nan
    h["asu_oxygen_kg_h"] = 0.0
    if case.oxygen == "asu":
        h["asu_oxygen_kg_h"] = h.oxygen_demand_kg_h
        capacities["asu_kg_h"] = float(h.oxygen_demand_kg_h.max())
    else:
        capacities.update(oxygen_tank_kg=value(o_tank), oxygen_booster_MW=value(o_booster), asu_kg_h=0.0)
        h["oxygen_tank_kg"], h["oxygen_from_tank_kg_h"] = value(o_level), value(o_out)
        h["oxygen_to_tank_kg_h"] = value(o_level)[next_] - value(o_level) + value(o_out)
        h["by_product_oxygen_to_gasifier_kg_h"] = h.gasifier_oxygen_kg_h
        if case.oxygen == "part":
            capacities["asu_kg_h"] = value(asu_size)
            h["asu_oxygen_kg_h"], h["by_product_oxygen_to_gasifier_kg_h"] = value(asu), value(fed)
        if case.liquid:
            capacities.update(liquefier_kg_h=value(liquefier), liquid_tank_kg=value(l_tank))
            h["liquid_tank_kg"], h["oxygen_liquefied_kg_h"], h["oxygen_vaporized_kg_h"] = (
                value(l_level),
                value(liquid_in),
                value(liquid_out),
            )
    return {k: max(float(v), 0.0) for k, v in capacities.items()}, h, info


def module_pattern(h, p):
    power = h.electrolyzer_MW.to_numpy() if "electrolyzer_MW" in h else np.zeros(T)
    module, eta = p["electrolyzer_module"], p["battery_efficiency"]
    modules = np.where(power < module * p["electrolyzer_minimum_load"], 0.0, np.ceil(power / module - 1e-9))
    charging = (eta * h.battery_charge_MW - h.battery_discharge_MW / eta >= -1e-8).astype(float).to_numpy()
    return dict(modules=modules, charging=charging)


def second_step(case, capacities, h, **solver):
    """Dispatch with electrolyzer modules of 5 MW; the oxygen system is sized again."""
    p = case.parameters
    keep = ("wind_MW", "pv_MW", "battery_MWh", "electrolyzer_MW", "hydrogen_tank_kg", "hydrogen_booster_MW")
    design = {k: capacities[k] for k in keep if k in capacities}
    design["battery_MWh"] *= case.storage_margin
    if case.hydrogen:
        design["electrolyzer_MW"] = (
            math.ceil(design["electrolyzer_MW"] / p["electrolyzer_module"] - 1e-9) * p["electrolyzer_module"]
        )
        design["hydrogen_tank_kg"] *= case.storage_margin
    return optimize(case, design=design, pattern=module_pattern(h, p), **solver)


def evaluate(case, capacities, h):
    """Annual indicators and cost breakdown, calculated from the capacities and hourly results."""
    p, u, q = case.parameters, unit_costs(case, case.parameters), operating_points()[case.point]
    s0, kwh = operating_points()["S0"], p["electrolyzer_kWh_per_kg"]
    if case.power == "purchased":
        on = np.broadcast_to(np.asarray(case.availability, float), (T,))
        h = pd.DataFrame(
            {
                "availability": on,
                "weight": 1.0,
                "methanol_t_h": on * q["methanol_t_h"],
                "coal_t_h": on * q["coal_t_h"],
                "plant_power_MW": on * q["plant_power_MW"],
                "oxygen_demand_kg_h": on * q["oxygen_kg_h"],
                "gasifier_oxygen_kg_h": on * q["gasifier_oxygen_kg_h"],
                "asu_oxygen_kg_h": on * q["oxygen_kg_h"],
                "process_emissions_t_h": on * q["emissions_t_h"],
                "hydrogen_demand_kg_h": 0.0,
            }
        )
        for c in ("wind_MW", "pv_MW", "curtailed_MW", "sold_MW", "battery_charge_MW", "battery_discharge_MW"):
            h[c] = 0.0
        h["purchased_MW"] = h.plant_power_MW + h.asu_oxygen_kg_h * p["asu_kWh_per_kg"] / 1e3
        capacities = {}
    cap = lambda k: capacities.get(k, 0.0)
    total = lambda k: float(h[k].sum()) if k in h else 0.0
    methanol = total("methanol_t_h")
    weighted = lambda key: float(
        (h.availability * (s0[key] + h.weight * (q[key] - s0[key]) if case.range_ is not None else q[key])).sum()
    )
    kg_out, el = total("hydrogen_from_tank_kg_h") * p["hydrogen_storage_efficiency"], total("electrolyzer_MW")
    trim, booster = el * TRIM / kwh, kg_out * BOOSTER / 1e3
    fan = el * (1 - p["electrolyzer_HHV"] / kwh) * p["air_cooler_fan"]
    oxygen_booster = total("oxygen_from_tank_kg_h") * OXYGEN_BOOSTER / 1e3
    liquefaction = total("oxygen_liquefied_kg_h") * p["liquefier_kWh_per_kg"] / 1e3
    vaporized = (
        total("oxygen_vaporized_kg_h") * (p["compressor_stage_3_kWh_per_kg"] - p["liquid_pump_kWh_per_kg"]) / 1e3
    )
    saving = (
        (total("by_product_oxygen_to_gasifier_kg_h") if case.oxygen != "asu" else 0.0)
        * p["compressor_stages_1_2_kWh_per_kg"]
        / 1e3
    )
    separation = total("asu_oxygen_kg_h") * p["asu_kWh_per_kg"] / 1e3
    used = (
        total("wind_MW")
        + total("pv_MW")
        - total("curtailed_MW")
        - total("sold_MW")
        + total("battery_discharge_MW")
        - total("battery_charge_MW")
        + total("purchased_MW")
    )
    oxygen_compression = weighted("oxygen_compressor_MW") - saving
    capture = weighted("capture_power_MW")
    electrolysis = el + trim + booster + fan + oxygen_booster + liquefaction - vaporized
    if case.oxygen == "none":
        electrolysis, for_asu = electrolysis + oxygen_compression, 0.0
    else:
        for_asu = separation + oxygen_compression
    check = used - (
        weighted("plant_power_MW")
        - weighted("oxygen_compressor_MW")
        + oxygen_compression
        + separation
        + el
        + trim
        + booster
        + fan
        + oxygen_booster
        + liquefaction
        - vaporized
    )
    fixed, new = existing_plant(case, float(h.methanol_t_h.max()), p)
    stack = p["stack_cost_ratio"] * p["electrolyzer_investment"] * 1e3 / p["stack_life_hours"]
    modules = h.modules_on.sum() * p["electrolyzer_module"] if case.hydrogen and h.modules_on.notna().all() else el
    cooling = p["compressor_cooling_water"] * p["cooling_water_price"]
    supply = dict(
        wind=u["wind"] * cap("wind_MW"),
        pv=u["pv"] * cap("pv_MW"),
        battery=u["battery"] * cap("battery_MWh"),
        purchased=total("purchased_MW") * p["power_price"] * 1e3,
        sold=-total("sold_MW") * p["power_sale_price"] * 1e3,
    )
    stack_cost = stack * modules
    electrolyzer = (
        u["electrolyzer"] * cap("electrolyzer_MW")
        + stack_cost
        + el * (1e3 / kwh * p["electrolysis_water"] / 1e3 * p["demineralized_water_price"])
        + trim * cooling
    )
    gas_storage = (
        u["hydrogen_tank"] * cap("hydrogen_tank_kg")
        + u["compressor"] * cap("hydrogen_booster_MW")
        + booster * cooling
        + u["oxygen_tank"] * cap("oxygen_tank_kg")
        + u["compressor"] * cap("oxygen_booster_MW")
    )
    liquid = 0.0
    if case.liquid and cap("liquid_tank_kg") > 0:
        found = cap("liquefier_kg_h") / 1e3, cap("liquid_tank_kg") / p["liquid_tank_working_fraction"] / 1e3
        final = max(abs(found[0] / case.liquid[0] - 1), abs(found[1] / case.liquid[1] - 1)) <= 0.08
        v = u if final else unit_costs(replace(case, liquid=found), p)
        liquid = (
            v["liquefier"] * cap("liquefier_kg_h")
            + v["liquid_tank"] * cap("liquid_tank_kg")
            + p["liquid_auxiliaries"] * annual_charge(p["liquid_life"], p["liquid_auxiliaries_maintenance"], p)
        )
    fee = weighted("stored_CO2_t_h") * p["CO2_fee"] + weighted("limestone_CNY_h")
    nitrogen = (
        p["strip_nitrogen"] * p["liquid_nitrogen_price"] * float(h.availability.sum()) if case.oxygen == "none" else 0.0
    )
    other = weighted("other_variable_cost_CNY_h") + nitrogen
    steam = weighted("shift_steam_t_h") * p["shift_steam_price"]
    emissions = total("process_emissions_t_h")
    from_grid = total("purchased_MW") * p["grid_emission_factor"]
    price = sum(supply.values()) / used
    rest = 1 - (for_asu + capture) / used
    power_items = {k: v * rest for k, v in supply.items()}
    items = {
        "Other process units": sum(v for k, v in fixed.items() if k not in ("shift", "air_separation")) + other - steam,
        "Water-gas shift": fixed["shift"] + steam,
        "Air separation": fixed["air_separation"] + for_asu * price,
        "Coal": total("coal_t_h") * p["coal_price"],
        "Purchased electricity": power_items["purchased"],
        "Carbon cost": p["carbon_price"] * (emissions + from_grid),
        "Wind and PV": power_items["wind"] + power_items["pv"] + power_items["sold"],
        "Battery": power_items["battery"],
        "Electrolysis and H2/O2 storage": electrolyzer + gas_storage + liquid,
        "CO2 capture and storage": fee + capture * price,
    }
    items = {k: v / methanol for k, v in items.items()}
    lcom, ci = sum(items.values()), (emissions + from_grid) / methanol
    lcom_nc = lcom - p["carbon_price"] * ci
    fresh = None
    if "process_water_t_h" in q:
        cooling_water = weighted("cooling_make_up_water_t_h") + p["compressor_cooling_water"] * (trim + booster)
        if case.oxygen == "none":
            cooling_water += p["compressor_cooling_water"] * (oxygen_booster + liquefaction) - q[
                "cooling_water_compressor_stages_1_2_t_h"
            ] * float(h.availability.sum())
        fresh = (
            weighted("process_water_t_h")
            + p["electrolysis_water"] * total("hydrogen_demand_kg_h") / 1e3
            + cooling_water
        ) / methanol
    heat = p["LHV_coal"] * total("coal_t_h") + 3.6 * used
    result = {
        "scenario": case.name,
        "methanol_t_per_a": methanol,
        "LCOM_CNY_per_t": lcom,
        "LCOM_without_carbon_cost_CNY_per_t": lcom_nc,
        "carbon_intensity_t_per_t": ci,
        "direct_emissions_t_per_t": emissions / methanol,
        "electricity_emissions_t_per_t": from_grid / methanol,
        "annual_emissions_kt": (emissions + from_grid) / 1e3,
        "energy_efficiency_%": 100 * p["LHV_methanol"] * methanol / heat,
        "fresh_water_t_per_t": fresh,
        "electricity_MWh_per_t": used / methanol,
        "CO2_to_storage_kg_per_t": 1e3 * weighted("stored_CO2_t_h") / methanol,
        "hydrogen_kg_per_t": total("hydrogen_demand_kg_h") / methanol,
        "purchased_MWh_per_t": total("purchased_MW") / methanol,
        "curtailment_%": 100 * total("curtailed_MW") / max(total("wind_MW") + total("pv_MW"), 1e-9),
        "wind_MW": cap("wind_MW"),
        "pv_MW": cap("pv_MW"),
        "battery_MWh": cap("battery_MWh"),
        "electrolyzer_MW": cap("electrolyzer_MW"),
        "hydrogen_working_gas_t": cap("hydrogen_tank_kg") / 1e3,
        "oxygen_working_gas_t": cap("oxygen_tank_kg") / 1e3,
        "hydrogen_booster_MW": cap("hydrogen_booster_MW"),
        "oxygen_booster_MW": cap("oxygen_booster_MW"),
        "liquefier_t_per_h": cap("liquefier_kg_h") / 1e3,
        "liquid_oxygen_tank_t": cap("liquid_tank_kg") / p["liquid_tank_working_fraction"] / 1e3,
        "air_separation_t_per_h": cap("asu_kg_h") / 1e3 if case.power == "green" else q["oxygen_kg_h"] / 1e3,
        "extension_of_process_units_million_CNY": sum(new.values()) / 1e6,
        "electricity_balance_MWh": check,
    }
    lcf = lambda life, m=0.0: annual_charge(life, m, p)
    process_water = fresh and (
        weighted("process_water_t_h") + p["electrolysis_water"] * total("hydrogen_demand_kg_h") / 1e3
    )
    sensitivity = {
        "PV investment": cap("pv_MW") * p["pv_investment"] * 1e3 * lcf(p["pv_life"]),
        "Wind investment": cap("wind_MW") * p["wind_investment"] * 1e3 * lcf(p["wind_life"], p["wind_maintenance"]),
        "Electrolyzer investment": cap("electrolyzer_MW")
        * p["electrolyzer_investment"]
        * 1e3
        * lcf(p["electrolyzer_life"], p["electrolyzer_maintenance"])
        + stack_cost,
        "Storage investment": u["hydrogen_tank"] * cap("hydrogen_tank_kg")
        + u["oxygen_tank"] * cap("oxygen_tank_kg")
        + supply["battery"]
        + liquid,
        "Coal price": total("coal_t_h") * p["coal_price"],
        "Electricity price": supply["purchased"],
        "Carbon price": p["carbon_price"] * (emissions + from_grid),
        "CO2 fee": weighted("stored_CO2_t_h") * p["CO2_fee"],
        "Fixed cost of the existing plant": sum(fixed.values()),
        "Water price": (
            process_water * p["demineralized_water_price"]
            + (fresh * methanol - process_water) * p["cooling_water_price"]
            if fresh
            else float("nan")
        ),
    }
    return result, items, {k: v / methanol for k, v in sensitivity.items()}


def abatement(result, reference):
    drop = reference["carbon_intensity_t_per_t"] - result["carbon_intensity_t_per_t"]
    return (
        (result["LCOM_without_carbon_cost_CNY_per_t"] - reference["LCOM_without_carbon_cost_CNY_per_t"]) / drop
        if abs(drop) > 1e-9
        else float("nan")
    )


def solve_case(case, *, design=None, point_bonus=0.0, time_limit=7200.0):
    if case.power == "purchased":
        return *evaluate(case, {}, None), None, {}
    capacities, h, info = optimize(case, design=design, point_bonus=point_bonus, time_limit=time_limit)
    info = {"first_step": info}
    if case.modules:
        capacities, h, info["second_step"] = second_step(case, capacities, h, time_limit=time_limit)
    return *evaluate(case, capacities, h), h, info


def _job(arguments):
    case, folder, settings = arguments
    result, items, parts, h, info = solve_case(case, **settings)
    if h is not None:
        h.round(6).to_csv(folder / f"{re.sub(r'[^A-Za-z0-9.+-]+', '_', case.name)}_hourly.csv", index=False)
    return case.name, result, items, parts, info


def new_folder(name, output=None):
    folder = Path(output) if output else RESULTS / f"New_{name}"
    if output and folder.exists() and any(folder.iterdir()):
        raise FileExistsError(f"{folder} already contains files")
    k = 2
    while not output and folder.exists():
        folder, k = RESULTS / f"New_{name}_{k}", k + 1
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def published():
    return pd.read_csv(INPUTS / "Published_Results.csv", dtype={"scenario": str}).set_index(["group", "scenario"])


def run(name, cases, *, workers=1, time_limit=7200.0, output=None, design=None, point_bonus=0.0):
    """Solve a list of cases, write the results and compare them with the published values."""
    folder, start = new_folder(name, output), time.perf_counter()
    cases = [SCENARIOS[r] for r in ("S0", "S0+CCS") if r not in [c.name for c in cases]] + list(cases)
    settings = dict(time_limit=time_limit, design=design, point_bonus=point_bonus)
    jobs, done, failed = [(c, folder, settings) for c in cases], {}, {}

    def finished(n, *rest):
        done[n] = rest
        print(f"{time.perf_counter() - start:7.0f} s  {n:32s} {rest[0]['LCOM_CNY_per_t']:9.1f} CNY/t", flush=True)

    if workers > 1:
        with concurrent.futures.ProcessPoolExecutor(workers) as pool:
            futures = {pool.submit(_job, j): j[0].name for j in jobs}
            for future in concurrent.futures.as_completed(futures):
                try:
                    finished(*future.result())
                except Exception as error:
                    failed[futures[future]] = f"{type(error).__name__}: {error}"
    else:
        for j in jobs:
            try:
                finished(*_job(j))
            except Exception as error:
                failed[j[0].name] = f"{type(error).__name__}: {error}"
    done = {c.name: done[c.name] for c in cases if c.name in done}
    cases = [c for c in cases if c.name in done]
    table = pd.DataFrame([v[0] for v in done.values()]).set_index("scenario")
    s0, capture = (
        {
            c.name: evaluate(replace(SCENARIOS[r], changes=c.changes, availability=c.availability), {}, None)[0]
            for c in cases
        }
        for r in ("S0", "S0+CCS")
    )
    table.insert(3, "abatement_cost_vs_S0_CNY_per_t", [abatement(v[0], s0[k]) for k, v in done.items()])
    table.insert(
        4,
        "break_even_carbon_price_vs_S0+CCS_CNY_per_t",
        [
            (
                abatement(v[0], capture[k])
                if v[0]["carbon_intensity_t_per_t"] < capture[k]["carbon_intensity_t_per_t"] - 1e-6
                else float("nan")
            )
            for k, v in done.items()
        ],
    )
    table.to_csv(folder / "Summary.csv", encoding="utf-8-sig")
    for title, k in (("Cost_Breakdown", 1), ("Cost_by_Parameter", 2)):
        pd.DataFrame({n: v[k] for n, v in done.items()}).T.rename_axis("scenario").to_csv(
            folder / f"{title}.csv", encoding="utf-8-sig"
        )
    (folder / "Solver.json").write_text(json.dumps({k: v[3] for k, v in done.items()}, indent=1), encoding="utf-8")
    compare(table, name, folder)
    print(f"results: {folder}", flush=True)
    if failed:
        raise RuntimeError(f"no solution: {failed}")
    return table, folder


def compare(table, group, folder):
    reference, rows = published(), []
    for name, row in table.iterrows():
        key = next(((g, name) for g in (group, "Scenarios") if (g, name) in reference.index), None)
        if key:
            r = reference.loc[key]
            rows.append(
                {
                    "scenario": name,
                    "LCOM": row.LCOM_CNY_per_t,
                    "published_LCOM": r.LCOM_CNY_per_t,
                    "difference": row.LCOM_CNY_per_t - r.LCOM_CNY_per_t,
                    "carbon_intensity": row.carbon_intensity_t_per_t,
                    "published_carbon_intensity": r.carbon_intensity_t_per_t,
                }
            )
    if rows:
        out = pd.DataFrame(rows).set_index("scenario")
        print(out.round(4).to_string(), flush=True)
        out.to_csv(folder / "Comparison.csv", encoding="utf-8-sig")


def reference_results(name="Scenarios"):
    folders = sorted(
        (
            f
            for f in RESULTS.glob(f"New_{name}*")
            if (f / "Summary.csv").exists() and len(pd.read_csv(f / "Summary.csv")) == len(SCENARIOS)
        ),
        key=lambda f: f.stat().st_mtime,
    )
    folder = folders[-1] if folders else RESULTS / name
    if not (folder / "Summary.csv").exists():
        raise FileNotFoundError("run Cases/01_Scenarios.py first")
    print(f"scenario results: {folder}")
    return {
        t: pd.read_csv(folder / f"{t}.csv", encoding="utf-8-sig").set_index("scenario")
        for t in ("Summary", "Cost_Breakdown", "Cost_by_Parameter")
    }


def check():
    """Fast test without optimization: inputs, S0 and S0+CCS."""
    wind, pv = resource(2025)
    print(f"full-load hours 2025: wind {wind.sum():.0f} h, PV {pv.sum():.0f} h")
    points = operating_points()
    feed = {round(q["gasifier_coal_t_h"], 5) for q in points.values()}
    print(f"operating points: {len(points)}, gasifier coal feed {sorted(feed)} t/h")
    assert len(feed) == 1 and abs(wind.sum() - 2248.37) < 0.01 and abs(pv.sum() - 1638.66) < 0.01
    print(
        f"capital recovery factor {capital_recovery(PARAMETERS):.6f}, booster {BOOSTER:.4f} and trim compressor {TRIM:.5f} kWh/kg H2"
    )
    reference = published()
    for name in ("S0", "S0+CCS"):
        result = evaluate(SCENARIOS[name], {}, None)[0]
        r = reference.loc[("Scenarios", name)]
        print(
            f"{name}: LCOM {result['LCOM_CNY_per_t']:.2f} (published {r.LCOM_CNY_per_t:.2f}) CNY/t, carbon intensity {result['carbon_intensity_t_per_t']:.4f} ({r.carbon_intensity_t_per_t:.4f}) t CO2e/t"
        )
        assert (
            abs(result["LCOM_CNY_per_t"] - r.LCOM_CNY_per_t) < 0.05
            and abs(result["carbon_intensity_t_per_t"] - r.carbon_intensity_t_per_t) < 1e-4
        )
    print("all checks passed")


def options(description):
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--workers", type=int, default=1, help="number of cases solved at the same time (about 0.5 GB of memory each)"
    )
    parser.add_argument("--time-limit", type=float, default=7200.0, help="seconds per optimization")
    parser.add_argument("--output", help="empty or new folder for the results; default Results/New_<case>")
    return parser


def run_cases(name, cases, description, **settings):
    a = options(description).parse_args()
    return run(name, cases, workers=a.workers, time_limit=a.time_limit, output=a.output, **settings)


def main():
    parser = options(__doc__)
    parser.add_argument("--check", action="store_true", help="fast tests without optimization")
    parser.add_argument("--scenario", default="all", choices=["all", *SCENARIOS], help="scenario of the manuscript")
    a = parser.parse_args()
    if a.check:
        check()
        return
    cases = list(SCENARIOS.values()) if a.scenario == "all" else [SCENARIOS[a.scenario]]
    run("Scenarios", cases, workers=a.workers, time_limit=a.time_limit, output=a.output)


if __name__ == "__main__":
    main()
