```
████████╗███████╗███████╗██╗      █████╗     ███████╗██████╗ ███████╗███████╗██████╗
╚══██╔══╝██╔════╝██╔════╝██║     ██╔══██╗    ██╔════╝██╔══██╗██╔════╝██╔════╝██╔══██╗
   ██║   █████╗  ███████╗██║     ███████║    ███████╗██████╔╝█████╗  █████╗  ██║  ██║
   ██║   ██╔══╝  ╚════██║██║     ██╔══██║    ╚════██║██╔═══╝ ██╔══╝  ██╔══╝  ██║  ██║
   ██║   ███████╗███████║███████╗██║  ██║    ███████║██║     ███████╗███████╗██████╔╝
   ╚═╝   ╚══════╝╚══════╝╚══════╝╚═╝  ╚═╝    ╚══════╝╚═╝     ╚══════╝╚══════╝╚═════╝
                              O P T I M I Z E R
```

<div align="center">

**`[ Optimal EV Driving Speed via PySpark Telemetry Analysis ]`**

[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white&labelColor=0a0a0a)](https://python.org)
[![PySpark](https://img.shields.io/badge/PySpark-4.0-E25A1C?style=flat-square&logo=apachespark&logoColor=white&labelColor=0a0a0a)](https://spark.apache.org)
[![Pandas](https://img.shields.io/badge/Pandas-ETL-150458?style=flat-square&logo=pandas&logoColor=white&labelColor=0a0a0a)](https://pandas.pydata.org)
[![PowerBI](https://img.shields.io/badge/Power_BI-Dashboard-F2C811?style=flat-square&logo=powerbi&logoColor=black&labelColor=0a0a0a)](https://powerbi.microsoft.com)
[![Dataset](https://img.shields.io/badge/Dataset-Argonne_SMART2.0-e31937?style=flat-square&labelColor=0a0a0a)](https://www.anl.gov/taps/d3-2020-tesla-model-3)
[![Portfolio](https://img.shields.io/badge/portfolio-live-00d4aa?style=flat-square&labelColor=0a0a0a)](https://ShubbhRM.github.io/Tesla-Speed-Optimizer)

[**→ View Live Portfolio Page**](https://ShubbhRM.github.io/Tesla-Speed-Optimizer)

</div>

---

## `$ cat project.md`

End-to-end **PySpark data engineering pipeline** analyzing real-world Tesla Model 3 CAN-bus telemetry to find the **optimal driving speed** that minimizes battery drain without sacrificing trip time.

**Core question:** At what speed does a Tesla Model 3 achieve the best energy efficiency — and how much does Autopilot actually help?

**Answer: `70 km/h` — combined energy + time cost minimized at `0.173` (normalized score)**

---

## `$ cat findings.md`

| Finding | Result |
|---|---|
| 🏆 **Optimal Speed** | **70 km/h** (combined cost score: 0.173) |
| ⚡ **Best efficiency bin** | 60–80 km/h → **243.5 Wh/km avg** |
| 🤖 **Autopilot advantage** | **276.6 Wh/km** vs ACC-only 389.0 Wh/km (29% better) |
| 📉 **Worst efficiency** | 20–40 km/h → 375.7 Wh/km (stop-start energy waste) |
| 📊 **Dataset** | 441,771 rows · 20 test drives · 143 CAN-bus signals · 10 Hz |
| 💾 **Output** | 522 validated Wh/km samples after quality filtering |

---

## `$ ls pipeline/`

```
tesla_project/
├── run_pipeline.py                  ← Orchestrator (ETL → Viz → Power BI)
├── 01_pyspark_etl_pipeline.py       ← PySpark ETL: clean, segment, feature-engineer
├── 02_visualizations.py             ← 6 Matplotlib/Seaborn dark-theme charts
├── 03_powerbi_preparation.py        ← Star-schema CSVs + DAX measures for Power BI
├── 04_optimal_speed_calculator.py   ← Spark 4.0 fix + Pandas fallback optimizer
├── debug_energy_calculation.py      ← Diagnostic: validates Wh/km computation
├── requirements.txt
├── data/raw_data/                   ← 20× Tesla Model 3 test CSVs (not in git, ~390 MB)
├── output/csv/                      ← Aggregated results
│   ├── speed_efficiency.csv
│   ├── ap_comparison.csv
│   ├── speed_mode_efficiency.csv
│   └── optimal_speed.csv
└── visualizations/                  ← 6 rendered PNG charts
```

---

## `$ cat pipeline_architecture.md`

```
  Argonne SMART2.0 CSVs (20 files, 441K rows, 143 cols, 10 Hz)
                           │
                    ┌──────▼──────┐
                    │  PySpark    │  01_pyspark_etl_pipeline.py
                    │    ETL      │  ─ Pipe-separated column parsing
                    │             │  ─ Drive-state filtering (state=5)
                    │  Load →     │  ─ Trip segmentation (dense_rank)
                    │  Clean →    │  ─ Feature engineering (window fns)
                    │  Enrich     │  ─ Wh/km, speed bins, driving mode
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
         Parquet        Spark SQL    CSV Outputs
       (8 shards,      analytics   (speed_efficiency,
        Snappy)        tables       ap_comparison,
                                    optimal_speed)
              │            │            │
              └────────────┼────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
       02_viz.py    03_powerbi.py  04_optimizer.py
     6 dark-theme   Star-schema    Combined cost
        charts       + DAX         C = 0.5×E + 0.5×T
```

---

## `$ cat results/speed_efficiency.csv`

| Speed Bin | Samples | Avg Wh/km | Avg Speed | Std |
|---|---|---|---|---|
| 0–20 km/h | 14 | 214.3 | 15.2 | 140.6 |
| 20–40 km/h | 70 | 375.7 | 33.2 | 261.2 |
| 40–60 km/h | 163 | 358.3 | 49.7 | 222.2 |
| **60–80 km/h** | **190** | **243.5** | **70.4** | **255.6** |
| 80–100 km/h | 85 | 320.4 | 86.5 | 327.0 |

## `$ cat results/optimal_speed.csv`

| Speed (km/h) | Wh/km | Energy Cost | Time Cost | **Combined** |
|---|---|---|---|---|
| **70** | 202.2 | 0.202 | 0.143 | **0.173** ✓ OPTIMAL |
| 80 | 295.5 | 0.296 | 0.125 | 0.210 |
| 60 | 369.1 | 0.369 | 0.167 | 0.268 |
| 50 | 360.8 | 0.361 | 0.200 | 0.280 |
| 40 | 356.0 | 0.356 | 0.250 | 0.303 |

> **Cost formula:** `C = 0.5 × (Wh/km / max_Wh) + 0.5 × (60/speed / max_time_cost)`

## `$ cat results/ap_comparison.csv`

| Driving Mode | Avg Wh/km | Avg Jerk | Avg Speed | Speed Variability |
|---|---|---|---|---|
| **Autopilot** | **276.6** | 1.18 | 62.8 km/h | 18.4 |
| ACC Only | 389.0 | 1.26 | 54.3 km/h | 17.6 |
| Manual | 540.0 | 1.11 | 19.5 km/h | 11.4 |

---

## `$ cat visualizations.md`

| Chart | Description |
|---|---|
| `01_energy_vs_speed.png` | Wh/km vs speed — U-curve with optimal zone marked |
| `02_autopilot_comparison.png` | 4-panel: energy, speed, jerk, variability by driving mode |
| `03_combined_cost.png` | Normalized energy + time cost overlay — global minimum |
| `04_soc_analysis.png` | State-of-charge vs distance + range estimate |
| `05_traffic_impact.png` | Efficiency by traffic density (No/Light/Moderate/Heavy) |
| `06_dashboard.png` | Full 5-panel summary dashboard |

---

## `$ cat tech_stack.md`

| Layer | Technology |
|---|---|
| **Distributed ETL** | PySpark 4.0.1 (Spark SQL, window functions, UDFs) |
| **Storage** | Apache Parquet (Snappy, 8 partitions) + CSV |
| **Visualization** | Matplotlib · Seaborn · SciPy (linear regression) |
| **BI** | Power BI (star schema + DAX measures) |
| **Data Source** | Argonne National Laboratory SMART2.0 — 2020 Tesla Model 3 |
| **Language** | Python 3.8+ |

---

## `$ ./install.sh`

```bash
# Clone repo
git clone https://github.com/ShubbhRM/Tesla-Speed-Optimizer.git
cd Tesla-Speed-Optimizer

# Install dependencies
pip install -r requirements.txt

# Run full pipeline (requires PySpark + raw data in data/raw_data/)
python run_pipeline.py --input data/raw_data/ --output output/

# Or run individual steps
python 01_pyspark_etl_pipeline.py
python 02_visualizations.py
python 04_optimal_speed_calculator.py  # Pandas fallback — no Spark needed
```

> **Note:** Raw data not included (390 MB). Download from [Argonne SMART2.0](https://www.anl.gov/taps/d3-2020-tesla-model-3) and place CSVs in `data/raw_data/`.

---

## `$ cat roadmap.md`

- [x] PySpark ETL pipeline (load, clean, feature-engineer)
- [x] Trip segmentation & speed binning
- [x] Wh/km energy efficiency computation
- [x] Autopilot vs Manual vs ACC comparison
- [x] Optimal speed combined cost calculator
- [x] 6 dark-theme visualizations
- [x] Power BI star-schema + DAX measures
- [ ] DDPG/PPO speed policy agent (RL integration)
- [ ] Real-time dashboard (Streamlit)
- [ ] Multi-vehicle generalization
- [ ] Temperature & elevation correction factors

---

<div align="center">

**`[ ShubbhRM / Tesla-Speed-Optimizer ]`**

[Portfolio](https://ShubbhRM.github.io/Tesla-Speed-Optimizer) · [Issues](https://github.com/ShubbhRM/Tesla-Speed-Optimizer/issues) · [Dataset](https://www.anl.gov/taps/d3-2020-tesla-model-3)

*Data source: Argonne National Laboratory SMART2.0 — publicly available EV telemetry dataset*

</div>
