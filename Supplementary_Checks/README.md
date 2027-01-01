# Supplementary checks

Install the root requirements and run these examples from the repository root. The scripts print JSON to standard output and read the published scenarios without writing to the model directory. Each command runs one check. The CSV files are reference summaries. Solver versions, thread counts and time limits can affect the incumbent and the distribution of shortfalls across hours.

## Table S2a — joint optimisation

```sh
python Supplementary_Checks/joint_milp.py S2 --seconds 1800 --gap 0.001
```

Choose S1 through S6 or S1CCS. The time limit applies to the joint solve after a separate LP solve. A year has 8,760 hours. S1 and S1CCS have binary battery modes only. For S2–S6 the solver also selects installed and operating 5 MW modules, with 2–5 MW per operating module. The published schedule supplies starting values. All integer choices remain free.

- `MILP_Summary.csv` gives plant performance. `MILP_vs_TwoStage.csv` gives solver status, reported MIP gap and joint minus two-stage cost (the opposite sign to Table S2a). S3–S6 reached the time limit with feasible incumbents.
- `MILP_Certified_Bounds.csv` compares the joint objective with the separately solved continuous relaxation. The objective percentage uses the LP objective as denominator. The per-tonne difference divides the objective difference by annual output. Its percentage uses the reported joint cost less this per-tonne difference as denominator. These comparisons apply to the linear model with fixed equipment prices. For S3 and S6 the final cost calculation updates liquid-oxygen equipment prices because the sizing deviation exceeds 8%. The LP bound does not certify global optimality of the repriced costs.
- The S1CCS reference of 3936.748 CNY/t excludes the air separation extension. The reported 3949.441 CNY/t includes it. This difference comes from accounting.

## Table S11a — weather years

```sh
python Supplementary_Checks/weather.py S2 2020 fallback
python Supplementary_Checks/weather.py S3 2020 strict
python Supplementary_Checks/weather.py S6 2020 scale
```

For each of S2, S3 and S6 use 2020–2025 and both strict and fallback modes to reproduce the two sets of columns in `weather.csv`. All capacities are fixed at the 2025 design. Dispatch is continuous with cyclic inventories. The strict test minimises virtual electricity supply at full output. The annual and peak fractions use annual and hourly end-use electricity respectively. Peak values describe one minimum-energy schedule. The strict run's `ok` corresponds to `strict_ok` in the CSV.

Fallback permits purchases up to plant load and interpolates towards S0 with a 200,000 CNY/h penalty on the S0 weight, excluded from reported cost. Oxygen demand and compression savings vary with the process weight. S3 and S6 retain no air separation. The infeasible S3 run in 2020 has blank fallback metrics. Hydrogen share is the mean design weight. Hours below full operation use a threshold of 0.999. LCOM includes maintenance of the retained shift unit. The separate column excluding that charge matches the Table S11 convention.

The scale run for S6 in 2020 minimises a common multiplier for the ten capacities in `scale.csv`. It reports the cost of that dispatch, without a second cost minimisation.

## Table S17a — off-grid CCS and electric steam

```sh
python Supplementary_Checks/benchmarks.py
```

`CCS_compare.csv` uses the S0+CCS process with off-grid electricity. Parity prices use costs before carbon charges. The rows in `boiler.csv` assume free surplus, average wind/PV/battery cost and standalone firm renewable supply, in that order. The estimate uses 85% coal and 95% electric boiler efficiency and excludes conversion investment and heat storage. `boiler_curtailment.csv` limits usable surplus to the electric boiler load in each hour of the original S6 schedule.
