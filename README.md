# Coal-to-methanol retrofit with electrolytic green hydrogen and oxygen

Annual capacity and dispatch model, input data and plotting scripts for the study
*Retrofit of coal-to-methanol processes using electrolytic green hydrogen and oxygen: potential for plant-level near-zero emissions, output expansion, and per-tonne water saving*.

| Folder | Content |
|---|---|
| `Model` | capacity and hourly-dispatch model (Python), inputs, case scripts and results of the scenarios |
| `Plotting` | scripts and data tables of the result figures |
| `Supplementary_Checks` | verification scripts and summary tables for Tables S2a, S11a and S17a |
| `Flows` | exergy flows (GJ/t methanol) and carbon flows (kg CO2e/t methanol) |

## Installation

Python 3.11 or later; all packages are free, no commercial solver is needed.

```
pip install -r requirements.txt
```

## Model

The main off-grid cases use a two-stage procedure: a continuous LP followed by rounding to 5 MW electrolyser modules where applicable and a second solve with fixed hourly module counts and battery modes. [Supplementary_Checks/](Supplementary_Checks/) contains the single-stage joint MILP comparison (SI Table S2a), the 2020–2025 weather stress test (2020–2024 out of sample, 2025 as the design year, Table S11a), and the S1+CCS and electric-boiler comparisons (Table S17a).

```
cd Model
python Methanol_MILP.py --check            # inputs, S0 and S0+CCS, a few seconds
python Methanol_MILP.py --scenario S2      # one scenario
python Cases/01_Scenarios.py --workers 4   # all scenarios
```

S1 and S2 take 1-10 minutes and S3-S6 40-50 minutes each on one thread; each case needs about 0.5 GB of memory. New results are written to `Model/Results/New_<case>`; existing results are never overwritten. Scripts 01 and 04-11 compare the cost and the carbon intensity with the published values in `Comparison.csv`; the published values of scripts 02 and 03 are `Plotting/Data/sensitivity_40pct.csv` and `uncertainty_percentiles.csv`.

Several dispatch schedules have the same cost, so curtailment, battery use and storage volumes can differ slightly between solver versions.

| Scenario | Plant |
|---|---|
| S0 | existing plant with purchased electricity |
| S0+CCS | S0 with CO2 capture and storage |
| S1 | S0 with off-grid wind and PV electricity |
| S2 | S1 with electrolytic hydrogen instead of the water-gas shift |
| S3 | S2 with by-product oxygen instead of air separation |
| S4 | S3 with CO2 reuse |
| S5 | S3 with CO2 capture and storage |
| S6 | S4 with CO2 capture and storage |

| Case script | Calculation |
|---|---|
| `01_Scenarios` | the eight scenarios |
| `02_Parameter_Sensitivity`, `03_Cost_Uncertainty` | influence of single parameters and Monte Carlo analysis |
| `04_Air_Separation_Capacity` | air separation shut down or kept in part |
| `05_Coal_Hydrogen_Ratio` | fixed, weekly and hourly adjustment of the coal-to-hydrogen ratio |
| `06_Partial_Shift`, `07_Feed_Carbon_Hydrogen_Ratio` | water-gas shift kept in part |
| `08_CO2_Reuse_Fraction` | share of the reused CO2 |
| `09_Weather_Years` | weather years 2015-2025 |
| `10_Supplementary_Cases` | one setting changed, capacity optimized again |
| `11_Grid_Connection` | S1 and S2 with purchase and sale of electricity |

Scripts 02, 03, 08 and 09 start from the results of `01_Scenarios`; the delivered results are used if no new ones exist. Prices and technical parameters are defined at the top of `Methanol_MILP.py`. Costs are in 2025 CNY.

`Case_Inputs/Operating_Points.json` holds the operating points calculated with Aspen Plus; the block and stream data of the simulations are in the Supplementary Information of the article. `Resource_Inputs.xlsx` holds the hourly capacity factors of wind and PV for 2015-2025, calculated from NASA POWER data.

## Figures

```
cd Plotting
python Output_Cost_Emissions.py --currency USD --dpi 600
```

The model and reference cost tables use CNY. The main text and its figures report monetary results in USD at 7.18 CNY per USD. The Supplementary Information reports costs in CNY.

Use `--currency USD` for the main-text figures and `--currency CNY` (the default) for supplementary figures. The example above produces Figure 4. Each script writes one figure as PDF, SVG, PNG and TIFF to `Plotting/Output`. The figures use Arial or, if it is not installed, Liberation Sans.

Data tables in `Plotting/Data`:

| Column | Meaning |
|---|---|
| `scenario`, `case` | S0C = S0+CCS; M1, M2, M3 = carbon-to-hydrogen ratio of the feed 1.00, 0.80, 0.52 |
| `M` | annual methanol output (t) |
| `LCOM`, `LCOM0` | methanol cost with a carbon price of 100 CNY/t and without a carbon price (CNY/t) |
| `CI`; `direct`, `power` in `scenarios.csv` | carbon intensity; its direct part and its part from purchased electricity (t CO2e/t) |
| `AC`, `pc_vs_S0C` | average abatement cost relative to S0, break-even carbon price with S0+CCS (CNY/t CO2e) |
| `base`, `shift`, `asu`, `coal`, `power`, `carbon`, `re`, `bat`, `h2`, `ccs` | cost of other process units, shift, air separation, coal, purchased electricity, carbon, wind and PV, battery, electrolysis and storage, CO2 capture and storage (CNY/t) |
| `W`, `PV`, `E`, `B` | wind, PV and electrolyser capacity (MW), battery (MWh) |
| `tank`, `o2tank`, `lox_X` | working gas of the hydrogen and oxygen tanks, content of the liquid-oxygen tank (t) |
| `cicap_x` | hourly adjustment, limit of the carbon intensity x/100 |
| `flexr`, `flexq` | ramp limit in % and in 0.1% per hour |
| `flexd`, `flexdr`, `flexw`, `flexwr` | daily and weekly adjustment, `r` with a ramp of 2% per hour |
| `lv`, `lvwr`, `lvc`, `lvfix` | hydrogen addition up to 30.8 kg/t: hourly, weekly with ramp, constant, constant at the upper limit |
