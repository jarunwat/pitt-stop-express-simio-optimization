# Methodology, Experimental Tables & Limitations

This document records the complete technical parameters, input-modeling tables, Add-on Processes, screening results, and modeling limitations for the **Pitt-Stop Express** discrete-event simulation case study (`2104303 Simulation Programming`, Chulalongkorn University, `Oct 2026 – Dec 2026`).

---

## 1. Demand Mix & Inventory Policy Parameters

### Product Mix Weights (`Cus_Order` Table in Simio)
| Store | Total Arrivals (`n`) | Mexidogs (`1`) | Pepperoni Rolls (`2`) | Pierogies (`3`) | Pittsburgers (`4`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Store 1** | `5,733` | `1,982` (`34.6%`) | `1,133` (`19.8%`) | `1,388` (`24.2%`) | `1,230` (`21.5%`) |
| **Store 2** | `4,286` | `1,140` (`26.6%`) | `1,035` (`24.1%`) | `408` (`9.5%`) | `1,703` (`39.7%`) |
| **Store 3** | `3,620` | `1,032` (`28.5%`) | `1,325` (`36.6%`) | `523` (`14.4%`) | `740` (`20.4%`) |

### Fixed Periodic `(s, Q)` Inventory Policy (Table 4.2)
| Store | `s` (Pep) | `s` (Pitts) | `s` (Mex) | `s` (Pie) | `Q` (Pep trays) | `Q` (Pitts trays) | `Q` (Mex trays) | `Q` (Pie trays) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Store 1** | `6` | `8` | `12` | `10` | `4` | `5` | `3` | `2` |
| **Store 2** | `12` | `18` | `12` | `8` | `3` | `3` | `3` | `2` |
| **Store 3** | `13` | `10` | `11` | `9` | `3` | `5` | `3` | `2` |

---

## 2. Simio Add-on Processes (`PittStopExpress_Final.spfx`)

Each branch model (`Store_1`, `Store_2`, `Store_3`) implements 8 custom Add-on Processes:
1. `Cus_order`: Assigns product preference from `Cus_Order` and checks dedicated warmer stock.
2. `Check_renege`: Holds unfulfilled customers for `U(2, 5)` minutes; exits to `Reneged` sink if restock does not arrive in time.
3. `Check_reorder`: Triggered on purchase or expiration; compares `*_inv + *_onorder <= ss_*` and releases `order_*` trays.
4. `before_bake` / `after_bake`: Tracks oven capacity seizure and starts/stops the `Wait_unload` timer between baking completion and worker unloading.
5. `Add_warmer` / `Item_baked`: Splits finished trays (`4`, `6`, or `10` items/tray) into individual food items in dedicated warmers with `20`- or `25`-minute expiration timers.
6. `Item_disposed`: Routes expired items to the `Expired` sink and triggers `Check_reorder`.

---

## 3. Detailed Screening Results (`24 h` Horizon, `10` Replications)

### Store 1 (Table 4.3 — Meets 6/6 KPIs)
| Scenario | Oven Slots | Workers | Reneged (`%`) | Waiting (`%`) | Expired (`%`) | Unload Wait (`h`) | Worker Util (`%`) | Oven Util (`%`) | Notes |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **17** | **6** | **6** | **19.31** | **19.35** | **11.37** | **0.002** | **63.83** | **49.76** | **Recommended** (minimum workers) |
| 18 | 6 | 7 | 18.14 | 18.20 | 12.78 | 0.002 | 55.43 | 50.16 | Fallback for lower reneging margin |

### Store 2 (Table 4.4 — Meets 5/6 KPIs; Misses `< 15%` Expired)
| Scenario | Oven Slots | Workers | Reneged (`%`) | Waiting (`%`) | Expired (`%`) | Unload Wait (`h`) | Worker Util (`%`) | Oven Util (`%`) | Notes |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **16** | **6** | **5** | **12.63** | **12.66** | **20.98** | **0.004** | **79.46** | **50.91** | **Preferred** (lowest expiry; Util near 80% cap) |
| 17 | 6 | 6 | 11.76 | 11.82 | 23.82 | 0.003 | 68.80 | 52.15 | Higher worker headroom, worse spoilage |
| 18 | 6 | 7 | 10.53 | 10.55 | 24.30 | 0.002 | 59.69 | 52.31 | Highest spoilage among 6-slot options |

### Store 3 (Table 4.5 — Meets 5/6 KPIs; Misses `< 15%` Expired)
| Scenario | Oven Slots | Workers | Reneged (`%`) | Waiting (`%`) | Expired (`%`) | Unload Wait (`h`) | Worker Util (`%`) | Oven Util (`%`) | Notes |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **16** | **6** | **5** | **17.99** | **18.06** | **31.40** | **0.003** | **66.80** | **43.73** | **Preferred** (dominates Scenario 17 on all KPIs) |
| 17 | 6 | 6 | 19.02 | 19.07 | 33.69 | 0.002 | 56.69 | 43.78 | Worse reneging, waiting, and expiry |

---

## 4. Modeling Assumptions & Limitations

1. **Stationary Arrivals:** Interarrival times were modeled as a stationary 24-hour Poisson process (`Exponential` IAT), omitting rush-hour non-stationarity.
2. **Idealized Kitchen Availability:** Assumed no worker breaks, shift handovers, or oven breakdowns, and infinite buffer capacity at Prep and Finish stations.
3. **Burn Risk Tracking:** Trays remain in the oven without spoiling while awaiting `Worker1` for unloading; burn risk is monitored via the `< 0.05 h` (`< 3 min`) unload-wait KPI instead of hard tray disposal.
4. **Replication Means Only:** Scenario comparisons use `10`-replication means at a `95%` screening confidence level without formal confidence-interval half-widths or task-priority rule comparisons.
5. **Fixed `(s, Q)` Policy:** Reorder points and order quantities were held fixed across the 40-scenario grid; joint optimization of `(s, Q)` alongside staffing is the recommended next phase.
