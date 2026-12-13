# Input Datasets (`Store1.csv`, `Store2.csv`, `Store3.csv`)

Historical customer arrival and item selection records across the three Pitt-Stop Express branches used for statistical input modeling (`src/store_distribution.py`) and Simio `Cus_Order` empirical weights.

## Schema
Each CSV file contains two columns:
- `IAT` (`float`): Customer interarrival time in minutes.
- `Item` (`int`): Product ID selected by the customer (`1`–`4`, mapped to `Mexidogs`, `Pepperoni Rolls`, `Pierogies`, and `Pittsburgers` per Table A-2 / Table 2.3.1 of the case study).

## Branch Summary
| File | Sample Size (`n`) | Mean IAT (min) | SD (min) | Selected Arrival Model |
| :--- | :---: | :---: | :---: | :--- |
| `Store1.csv` | `5,733` | `0.3113` | `0.3143` | `Exponential(mean = 0.3113)` |
| `Store2.csv` | `4,286` | `0.4165` | `0.4295` | `Exponential(mean = 0.4165)` |
| `Store3.csv` | `3,620` | `0.4927` | `0.5038` | `Exponential(mean = 0.4927)` |

*Note: IQR outlier flagging (`4.9%`, `5.2%`, `5.6%`) matches the theoretical Exponential upper tail (`4.8%` beyond `Q3 + 1.5 * IQR`), so all observations were retained to avoid underestimating arrival rates.*
