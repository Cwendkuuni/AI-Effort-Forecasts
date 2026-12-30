# AI Effort Forecasts

Replication package for *From AI Productivity Claims to Software Effort Forecasts*.

**When should a software team revise an existing effort estimate after learning about an AI productivity gain?** We compare each revision with the estimate it would replace. We then keep the forecasts fixed and change which tasks share a budget. A rule can reduce the average error per task while leaving a team short of hours.

**Start here** · [Study overview](#study-overview) · [Results by research question](#results-by-research-question) · [Worked example](#trace-one-forecast-revision) · [Repository guide](#repository-guide) · [Run the analyses](#run-the-analyses) · [Verify the results](#verify-the-results)

## Study overview

![Study design showing how METR, Echoes of AI and CESAW inform measurement boundaries, task forecasts and the aggregation of errors across developers and time periods.](docs/study-design.png)

[Open the vector figure](figures/Study_design.pdf) · [Explore all seven figures](figures/) · [Trace the 19 tables and four findings](docs/MANUSCRIPT.md)

Read the diagram from top to bottom. Start with the unit of the productivity claim. A change in throughput can inform a time estimate if the workload and quality target remain comparable. A count of merged pull requests alone cannot tell us how many hours developers worked.

1. **Identify the work covered.** METR records implementation time and the author's revisions. *Echoes of AI* follows a solution into another developer's work. CESAW supplies historical activity shares for hypothetical project budgets.
2. **Compare forecasts on the same tasks.** Developers supplied estimates with and without AI before assignment. We evaluate 11 rules on 127 AI-allowed Early tasks and examine transfer to 388 AI-allowed tasks from new Late developers.
3. **Regroup the errors.** An overestimate can offset a shortfall only within the workload being scored. We compare tasks, developers, calendar groups and a hypothetical shared budget.

## Results by research question

| Research question | What we observed | Inspect the evidence |
|---|---|---|
| **RQ1 · What work does the claim cover?** | Adding the implementer's revisions changed the Early gain estimate by +0.69 percentage points. The 95% interval [−4.40, 5.19] allows changes in either direction. | [Matched estimates](rq1/results/early.csv) · [Project scenarios](figures/RQ1_budget.pdf) |
| **RQ2 · Does a revision improve task accuracy?** | The expectation-based cut raised mean absolute error (MAE) by 4.35 minutes in Early and lowered it by 5.83 minutes in Late. Both intervals include zero. | [Early comparisons](rq2/analysis/paired.csv) · [Late comparisons](rq2/analysis/transfers.csv) |
| **RQ3 · What happens when forecasts are added?** | In both samples, the multiplier minimizing task MAE left too few hours overall. The gap also appeared when AI was disallowed. | [Calibration gaps](planning/results/gaps.csv) · [Group errors](planning/results/calendar.csv) · [Figure 6](figures/ratios.pdf) |

The two calibration targets use observed outcomes. They describe the samples and cannot be selected in advance from those outcomes. The Late comparison is exploratory because participation and task selection changed. The [manuscript map](docs/MANUSCRIPT.md) documents the samples, resampling procedures and sensitivity checks.

## Trace one forecast revision

In the Late comparison, **M0** keeps each developer's original no-AI estimate. **M2** applies a common expected throughput gain of 33.05% learned from Early. At fixed output, dividing by 1.3305 turns a 100-hour estimate into about 75.16 hours. The analysis uses the unrounded multiplier.

| Same 388 Late tasks | M0 | M2 |
|---|---:|---:|
| Mean absolute error per task | 108.69 min | 102.86 min |
| Groups in deficit, by week of task creation | 13 of 23 | 22 of 23 |
| Sum of absolute errors across those groups | 194.48 h | 348.82 h |
| Shortfall when all 41 developers share one budget | 62.88 h | 348.82 h |

The weeks group tasks by creation date. Work on those tasks may span several weeks. The final two M2 values look identical after rounding because the only weekly surplus was about eight seconds.

To check the counts, run this snippet from the repository root after installing the dependencies below. It reads the supplied [period errors](planning/results/periods.csv). Change the path to `output/planning/results/periods.csv` to check a fresh run.

```bash
python - <<'PY'
import pandas as pd

periods = pd.read_csv("planning/results/periods.csv")
weeks = periods.query("date == 'createdAt' and unit == 'Week'")
for rule in ("M0", "M2"):
    errors = weeks[f"{rule}_signed_h"]
    print(rule, (errors < 0).sum(), "deficits out of", len(errors),
          f"| absolute error {errors.abs().sum():.2f} h")
PY
```

For a project where only part of the work is affected, download the [effort calculator](model_checks/Effort_calculator.html) and open it locally in a browser. Vary coding time, review effort and shared costs to see when a proposed cut stops saving hours.

## Repository guide

| Location | Purpose |
|---|---|
| [rq1/](rq1/) | Measurement boundaries, missing revision time, linked extensions and project scenarios |
| [rq2/](rq2/) | Forecast rules, held-out developers, calibration and transfer |
| [rq3/](rq3/) | Workload errors, historical review plans and the supplementary AIDev analysis in merge counts |
| [planning/](planning/) | Paired intervals, alternative multipliers, developer omissions and calendar sensitivity |
| [threshold/](threshold/) · [validity_checks/](validity_checks/) | Exploratory four-hour rule, missing outcomes and alternative weighting |
| [model_checks/](model_checks/) · [methods_checks/](methods_checks/) | Calculator tests and checks of the estimation procedures |
| [design/](design/) · [figures/](figures/) | Diagram generators and publication figures |
| [tools/](tools/) | Source preparation, table reconstruction and verification |
| [Source register](docs/SOURCES.md) · [Manuscript map](docs/MANUSCRIPT.md) | Dataset provenance, original sources, output paths and random seeds |

## Run the analyses

Tested on Linux with Python 3.12.16 and CPU only. No GPU, paid API or credentials are required. Run commands from the repository root. Choose a **new output directory** for each run. The scripts reject existing directories to protect previous results.

```bash
git clone https://github.com/Cwendkuuni/AI-Effort-Forecasts.git
cd AI-Effort-Forecasts
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python reproduce.py --verify-only
```

### Option A · Reproduce from the included data

```bash
python reproduce.py output
```

After installation this runs offline. It recomputes the analyses, regenerates five data plots and copies the two study diagrams. A successful run ends with `Offline reproduction complete`.

### Option B · Rebuild from the original sources

```bash
python -m pip install -r requirements-full.txt
python from_sources.py output-full
```

This workflow verifies the pinned METR files, reconstructs CESAW summaries and *Echoes of AI* links, and refits AIDev predictions. It compares 16 input projections with the included snapshots before running the analyses. It also writes `sources.json` and `upstream/`.

Allow space for about 550 MiB of AIDev downloads plus working files. The default cache is `source-data/`. Use `--cache /path/to/cache` to reuse an existing copy. The [source register](docs/SOURCES.md) explains how to rebuild individual datasets.

### Optional · Regenerate both diagrams

```bash
python reproduce.py output-diagrams --diagrams
```

The same flag works with `from_sources.py`. The two diagrams require `LiberationSans-Regular.ttf` and `LiberationSans-Bold.ttf`. Set `FONT_DIR` to their folder if the fonts are outside standard Linux or macOS locations.

## Verify the results

| File in the new output directory | What it records |
|---|---|
| `run.json` | Environment, duration and regenerated outputs |
| `findings.csv` | Paired intervals, calibration gaps and other numerical results |
| `tables/checks.csv` | Numerical comparisons for nine manually typeset tables |
| `tables/` | Nine CSV tables and six LaTeX fragments. Four other tables are conceptual. |
| `figures/` | Seven PDF figures |

<details>
<summary>Compare a separate manuscript checkout or test the calculator</summary>

The manuscript is distributed separately. With Poppler's `pdftoppm` installed, point the checker to the directory containing `main.tex`.

```bash
python tools/compare_paper.py output-diagrams /path/to/manuscript
```

This compares seven PDF renderings at a 750-pixel longest side, six LaTeX fragments byte for byte and nine sets of manually typeset rows. Fonts and rasterizers can affect image comparisons. For a combined run, add `--diagrams --paper /path/to/manuscript` to the source reconstruction command.

With Node.js installed, run the calculator tests with `node model_checks/test_calculator.js`.

</details>

## Citation and data sources

See [CITATION.cff](CITATION.cff) for citation metadata. When reporting a result, identify *From AI Productivity Claims to Software Effort Forecasts*, the repository commit and the workflow you ran. Cite the original datasets you used. Source references and available license information are listed in the [source register](docs/SOURCES.md).

[SHA256SUMS](SHA256SUMS) covers all distribution files except the manifest itself. Keep assertions enabled and preserve the reference files when investigating a failed check.
