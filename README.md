# Pitt-Stop Express — Discrete-Event Operations Simulation & Capacity Optimization

A multi-branch discrete-event simulation (**Simio**) and statistical input-modeling (**Python**) case study optimizing oven capacity (`3–12` oven slots) and kitchen staffing (`1–10` workers) across **3 convenience store branches** serving 4 perishable ready-to-eat items (**Pepperoni Rolls, Pittsburgers, Mexidogs, and Pierogies**).

Built for **2104303 Simulation Programming** (`Oct 2026 – Dec 2026`, Department of Industrial Engineering, Chulalongkorn University, 6-member team).

**Tech Stack:** `Simio` · `Python` (`scipy`, `pandas`, `numpy`, `matplotlib`) · `Statistical Input Modeling (MLE, KS, AD, Chi-Square, AIC/BIC)` · `Discrete-Event Simulation` · `Inventory Policy (s, Q)` · `Little's Law Verification`

---

## Executive Summary & Key Findings

- **120-Scenario Grid Screened:** Evaluated `40` resource configurations per store (`4` oven capacities: `3, 6, 9, 12` slots × `10` worker levels: `1–10` workers) over a `24-hour` horizon with `10 replications` per scenario (`95%` confidence level) against **6 operational KPI targets**.
- **Optimal Capacity Configuration (`6` Oven Slots Across All 3 Stores):**
  - `3` oven slots bottleneck baking (`Oven Util > 70%`, `Reneged > 20%`).
  - `9` or `12` oven slots underutilize capital (`Oven Util < 40%`).
  - **Store 1 (`6` oven slots, `6` workers):** **Meets 6/6 KPIs** — `19.31%` Reneged, `19.35%` Waiting, `11.37%` Expired, `0.002 h` Unload Wait, `63.83%` Worker Util, `49.76%` Oven Util.
  - **Store 2 (`6` oven slots, `5` workers):** **Meets 5/6 KPIs** — `12.63%` Reneged, `12.66%` Waiting, `79.46%` Worker Util, `50.91%` Oven Util, but **misses Expired (`20.98%` vs. `< 15%`)**.
  - **Store 3 (`6` oven slots, `5` workers):** **Meets 5/6 KPIs** — `17.99%` Reneged, `18.06%` Waiting, `66.80%` Worker Util, `43.73%` Oven Util, but **misses Expired (`31.40%` vs. `< 15%`)**.
- **Structural `(s, Q)` Spoilage Paradox:** In Stores 2 & 3, adding workers *worsens* food spoilage (Store 2 expiry rises from `20.98%` with `5` workers to `23.82%` with `6` workers and `24.30%` with `7` workers) because faster baking floods warmers under fixed `(s, Q)` batch rules. Expiry only drops below `15%` in scenarios where lost sales reach `>= 50%`. Solving this requires tuning store-specific `(s, Q)` reorder points and batch quantities rather than adding headcount.

<p align="center">
  <img src="outputs/figures/branch_kpi_tradeoff.png" width="95%" alt="Cross-Branch KPI Comparison and (s, Q) Spoilage Trade-Off" />
</p>

---

## Project Scope & Individual Ownership

To keep attribution transparent for engineering, operations, and strategy reviews:

- **My Individual Ownership (Jarunwat Multakan):**
  - **Simulation Experiment & KPI Evaluation:** Analyzed all `120` simulation scenarios (`40` per branch × `3` stores) against the `6` operational KPIs using the minimum-resource selection rule (fewest workers first, then oven slots).
  - **Cross-Branch Capacity Recommendations:** Selected recommended staffing/oven levels per store and quantified fallback trade-offs (e.g., Store 1 Scenario 18 with `7` workers as a reneging buffer vs. higher expiry).
  - **Root-Cause `(s, Q)` Trade-Off Insight:** Proved why headcount and oven adjustments alone cannot bring Stores 2 & 3 below the `15%` spoilage ceiling under fixed `(s, Q)` policies, linking Store 1's `11.37%` expiry to its lower reorder points.
- **Team Contributions (`6-member team`):**
  - Teammates built the initial Python statistical distribution-fitting script (`src/store_distribution.py`) and initial Simio model setup / Add-on Processes (`simio/PittStopExpress_Final.spfx`).

---

## System Architecture & Simulation Logic

```mermaid
flowchart LR
    A["Customer Arrives\nExponential IAT"] --> B["Select Product\nEmpirical Mix (Cus_Order)"]
    B --> C{"Available in\nWarmer?"}
    C -- Yes --> D["Purchase & Trigger\nCheck_reorder"]
    C -- No --> E["Wait U(2, 5) min\n(Check_renege)"]
    E -- Restocked in time --> D
    E -- Patience expires --> F["Sink: Reneged\n(Lost Sale)"]
    D --> G["Cashier -> Complete"]

    D -. "Inv + OnOrder <= ss_*" .-> H["Create order_* Trays\n(Food Tray)"]
    H --> I["Prep & Load -> Bake in Oven\n(Worker1 + oven_cap)"]
    I --> J["Unload & Finish\n(Worker1, Wait_unload Timer)"]
    J --> K["Stock Warmer\n(Shelf Life: 20 or 25 min)"]
    K -- Purchased in time --> L["Sink: Bought"]
    K -- Shelf life expires --> M["Sink: Expired -> Check_reorder"]
```

### Customer & Kitchen Flowcharts (Case Study Diagrams)

<p align="center">
  <img src="outputs/figures/customer_service_flow.png" width="44%" alt="Customer Service Process Flow Chart" />
  <img src="outputs/figures/production_restocking_flow.png" width="53%" alt="Food Production and Restocking Process Flow Chart" />
</p>

### Operational Parameters & Constraints
| Product | Bake Time (min) | Tray Size (items) | Warmer Shelf Life (min) | Soft Warmer Cap | Prep (min) | Load / Unload (min) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Pepperoni Rolls** (`Pep`) | `4.5` | `6` | `25` | `30` | `U(0.75, 2.25)` | `U(0.25, 0.75)` |
| **Pittsburgers** (`Pitts`) | `5.1` | `4` | `20` | `30` | `U(1.50, 4.50)` | `U(0.25, 0.75)` |
| **Mexidogs** (`Mex`) | `4.0` | `6` | `20` | `30` | `U(1.00, 3.00)` | `U(0.25, 0.75)` |
| **Pierogies** (`Pie`) | `10.0` | `10` | `25` | `30` | `U(1.00, 3.00)` | `U(0.25, 0.75)` |

*(Shared `Worker1` pool performs Prep, Load, Unload, Finish, and Stock one tray at a time. Full `(s, Q)` parameters and Add-on Processes are documented in [docs/methodology_and_results.md](docs/methodology_and_results.md).)*

---

## Statistical Input Modeling (`Python`)

Using `src/store_distribution.py` across `13,639` historical customer observations (`Store1.csv`, `Store2.csv`, `Store3.csv`), three candidate interarrival distributions (**Exponential**, **Gamma**, **Lognormal**) were evaluated via Maximum Likelihood Estimation (MLE), Chi-square, Monte Carlo Kolmogorov–Smirnov (`n_mc = 499`), Monte Carlo Anderson–Darling, and AIC/BIC.

- **Outlier Retention Decision:** IQR flagging (`4.9%`, `5.2%`, `5.6%`) closely matched the theoretical Exponential upper tail (`4.8%` beyond `Q3 + 1.5 × IQR`), so all observations were retained to avoid underestimating arrival rates.
- **Model Selection:** **Lognormal** was rejected at every store (`p <= 0.002`). **Exponential** and **Gamma** both passed (`p > 0.05`, Gamma shape `0.9742 – 0.9953 ≈ 1`). **Exponential** was selected for all 3 branches based on lowest AIC/BIC and parsimony (1 parameter).

| Store | Sample Size (`n`) | Mean IAT (min) | Exponential AIC / BIC | Gamma Shape | Lognormal `KS p` | Selected Arrival Model |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Store 1** | `5,733` | `0.3113` | `-1,911.70 / -1,905.05` | `0.9953` | `0.0020` (Reject) | `Exponential(mean = 0.3113)` |
| **Store 2** | `4,286` | `0.4165` | `1,065.15 / 1,071.52` | `0.9742` | `0.0020` (Reject) | `Exponential(mean = 0.4165)` |
| **Store 3** | `3,620` | `0.4927` | `2,117.62 / 2,123.82` | `0.9822` | `0.0020` (Reject) | `Exponential(mean = 0.4927)` |

<p align="center">
  <img src="outputs/figures/store1_pdf_cdf.png" width="88%" alt="Store 1 Histogram vs Fitted PDF and ECDF vs Fitted CDF" />
</p>

---

## Model Verification & Little's Law Validation

Before running the 120-scenario experiments, the Simio model was verified using four checks:
1. **Warmer Inventory Time-Series (`1:00–2:00 h`):** Confirmed step-down depletion on purchases, step-up jumps after baking/stocking delay, non-negative stock, and respect for the 30-item soft cap.
2. **Zero-Customer Stress Test (`Arrivals = 0`):** Every stocked item expired at its exact `20` or `25` minute shelf life (`Purchased = 0`, `Reneged = 0`, `Expired = Entered`).
3. **Zero-Production Stress Test:** All `4,528` simulated customer arrivals reneged after waiting `U(2, 5)` min.
4. **Little's Law (`L = λW`) Validation:**

| System Tested | Arrival Rate `λ` (per min) | Mean Time `W` (min) | Analytical `λW` | Simulated `L` | `% Difference` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Customers in Store (`Pep_Cus`) | `0.66` | `0.744` | `0.4910` | `0.4904` | **`0.12%`** |
| Queue: `Oven.InputBuffer` | `0.51` | `1.224` | `0.6242` | `0.6285` | **`0.68%`** |
| Trays in Process (`Pep_Tray`) | `0.11` | `12.888` | `1.4177` | `1.4404` | **`1.58%`** |

<p align="center">
  <img src="outputs/figures/warmer_inventory_verification.png" width="76%" alt="Warmer Inventory Time-Series Verification (1:00-2:00 h)" />
</p>

---

## Experimental Results Summary

### KPI Targets
`% Reneged < 20%` · `% Waiting < 20%` · `% Expired < 15%` · `Unload Wait < 3 min (0.05 h)` · `Worker Util 50%–80%` · `Oven Util 40%–70%`

| Store | Recommended Config | Reneged (`%`) | Waiting (`%`) | Expired (`%`) | Unload Wait (`h`) | Worker Util (`%`) | Oven Util (`%`) | KPIs Met |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Store 1** (Scenario 17) | `6` slots, `6` workers | `19.31%` | `19.35%` | `11.37%` | `0.002` | `63.83%` | `49.76%` | **6 / 6** |
| **Store 2** (Scenario 16) | `6` slots, `5` workers | `12.63%` | `12.66%` | **`20.98%`** | `0.004` | `79.46%` | `50.91%` | **5 / 6** |
| **Store 3** (Scenario 16) | `6` slots, `5` workers | `17.99%` | `18.06%` | **`31.40%`** | `0.003` | `66.80%` | `43.73%` | **5 / 6** |

---

## Repository Structure

```text
pitt-stop-express-simio-optimization/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── README.md
│   ├── Store1.csv
│   ├── Store2.csv
│   └── Store3.csv
├── docs/
│   └── methodology_and_results.md     # Full experimental tables, (s, Q) parameters, & limitations
├── simio/
│   └── PittStopExpress_Final.spfx     # Final Simio multi-branch simulation model & experiments
├── src/
│   ├── store_distribution.py          # MLE distribution fitting, KS/AD/Chi2 GoF, AIC/BIC, & plots
│   └── plot_kpi_tradeoffs.py          # Cross-branch KPI & (s, Q) spoilage trade-off chart
└── outputs/
    ├── Store1_fit_results.csv
    ├── Store2_fit_results.csv
    ├── Store3_fit_results.csv
    └── figures/
        ├── branch_kpi_tradeoff.png
        ├── customer_service_flow.png
        ├── production_restocking_flow.png
        ├── warmer_inventory_verification.png
        └── store{1,2,3}_{pdf_cdf,qq,obs_exp}.png
```

---

## Quickstart

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Reproduce input distribution fitting & export diagnostic plots
python src/store_distribution.py --no-show --save-dir outputs/figures

# 3. Regenerate the cross-branch KPI & trade-off summary chart
python src/plot_kpi_tradeoffs.py
```

To inspect or rerun the discrete-event experiments interactively, open `simio/PittStopExpress_Final.spfx` in **Simio** (contains `Store_1`, `Store_2`, and `Store_3` models and their `40`-scenario Experiment grids).
