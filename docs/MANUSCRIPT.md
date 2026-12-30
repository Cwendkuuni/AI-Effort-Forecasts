# From AI Productivity Claims to Software Effort Forecasts

## How to trace a result

Paths refer to the fresh output directory. Read tables/checks.csv for calculated values, expected printed values and pass status. Full-precision CSV cells can differ from printed values within rounding. The six .tex files contain the numerical rows included by the manuscript. A period in a calendar comparison refers to task creation, not hours billed during that period.

| Table | Content | Generator or evidence |
|---|---|---|
| 1 | Literature positioning | Qualitative synthesis in Section 2 |
| 2 | Conversion eligibility | Measurement definitions in Section 3 |
| 3 | Worked budget | tools/tables.py, model_checks/Effort_calculator.html |
| 4 | Cohort flow | tools/tables.py filters both METR inputs |
| 5 | Eleven rules | rq2/rules.py and rq2/transfer.py |
| 6 | Matched changes | rq1/results/early.csv, boundary.csv and planning/results/late_boundary.csv |
| 7 | Extensions | rq1/results/solutions.csv and echo.csv |
| 8 | Paired differences | rq2/analysis/paired.csv and transfers.csv, New_refit |
| 9 | Alternative multipliers | planning/results/estimands.tex |
| 10 | Paired calibration gaps | planning/results/gaps.tex |
| 11 | Calendar cohorts | planning/results/calendar.tex |
| 12 | Workload errors | rq3/results/workloads.tex |
| 13 | Planning procedure | Decision checks in Section 6 |
| 14 | Missing revision time | rq1/results/early.csv |
| 15 | Eleven forecast errors | rq2/analysis/rules.tex |
| 16 | Calibration objectives | rq2/analysis/calibration.tex |
| 17 | Historical plan comparison | rq3/results/rankings.csv |
| 18 | Weighting and bounds | validity_checks/forecast_checks.csv |
| 19 | Four-hour sensitivity | threshold/rerun/scores.csv |

Tables 1, 2, 5 and 13 are conceptual or definitional. The other fifteen have a generated counterpart under tables/. The reference values for manually typeset numerical rows are frozen in tools/targets.json. These values are used for tests only. In Table 18 the final two fields are intentionally empty for Late.

## Figures

| Figure | Generator | PDF in figures/ |
|---|---|---|
| 1 | design/concept.py | Concept_horizontal.pdf |
| 2 | design/pipeline.py | Study_design.pdf |
| 3 | rq1/budget.py | RQ1_budget.pdf |
| 4 | planning/run.py | claims.pdf |
| 5 | rq2/summarize.py | RQ2_changes.pdf |
| 6 | planning/run.py | ratios.pdf |
| 7 | rq3/plots.py | RQ3_offsets.pdf |

The monthly PR plot in rq3/results is supplementary. The repository analysis concerns merge counts only. CESAW budgets are hypothetical scenarios based on historical activity shares.

## Boundary observation and four findings

Observation. Compare early.csv in rq1/results (shift_pp) with echo.csv (shift_pp). The former adds implementer revisions. The latter follows a solution through another developer's change.
1. See rq2/analysis/changes.csv, validity_checks/forecast_checks.csv and planning/results/metrics.csv. Filter the latter to New, target y. An increase in the median paired change can coexist with a decrease in the marginal median absolute error.
2. See planning/results/gaps.csv for task and workload multipliers, paired intervals and developer omissions.
3. See planning/results/calendar.csv and intervals.csv. The reported difference is candidate minus reference in absolute hours. Negative signed errors indicate shortfalls. A pooled workload represents a hypothetical shared budget.
4. See rq3/results/levels.csv, LateNew. Compare Total_Q and L1_Q on task MAE, developer error and signed hours.

## Inference and scope

- Filter by task completion and positive durations as in Section 4. The new Late cohort has 687 tasks across both arms and 388 AI-allowed tasks across 41 developers. The Early forecast comparison has 127 scored tasks from 16 developers.
- Learning a factor on the true target outcomes gives a diagnostic optimum. The Late fitted, Median and Mean rows of Table 9 are in-sample diagnostics.
- Pointwise intervals use resampling by developer. The 20,000 refits for Late transfer use seed 82145 and batches of 100. Seed 3811 pairs the assignment arms. The primary Early measurement comparison uses seed 20260922. The returning decomposition uses seed 34621 and samples ten developers before restricting the data. Use planning/results/late_boundary.csv for Table 6. The point estimates in rq1/results/boundary.csv and the intervals in planning/results/late_boundary.csv are combined in Table 6.
- planning/results/diagnostics.csv includes wild_p. The restricted cluster test enumerates 65,536 sign patterns with fixed imputation. planning/results/signflip.csv covers different tests on fixed forecasts.
- rq1/linked.py uses 50,000 within-origin draws. Seed 20261228 also appears in separate streams for Early folds, project partitions and repository resampling. Calibration uses 20261229. Threshold checks use 216240. The 240-minute cutoff is exploratory.
- The comparisons do not verify narrative statements automatically. They check the archived samples, reconstruction steps, numerical tables, figures and selected claims. The comparison scripts use ordinary file reads and do not execute TeX from a supplied project.

## Calibration and calendar diagnostics

Under planning/results, cross_wave.csv fits each wave separately after observing outcomes. These are descriptive optima. The Early factors in Table 16 use the complete training sample for transfer, while Early prediction errors in that table use held-out developers. Figure 6 uses full-sample ratios in each panel. Its M2 line applies only to Late.

periods.csv reports signed errors before rounding. Count negative values directly. A small positive weekly error makes the sum of absolute weekly errors slightly larger than absolute pooled error even though both round to 348.82 hours. date_sensitivity.csv regroups all 388 tasks using lastModified as an alternative to createdAt. Neither field measures work dates. bootstrap_center.csv compares observed contrasts with medians of the same 20,000 paired draws used in Table 11. Totals retain draw-specific task counts.

Table 10 uses planning/gaps.py. For each of six cohort and assignment cells, resample developers with replacement 20,000 times (seeds 27001 through 27006 in row order). Refit both factors on each identical draw. Use the first ratio with cumulative baseline hours at least half the total. The gap is the total factor minus the task factor before rounding. gaps.csv includes pointwise percentile intervals, strict straddling of one in percent, and the range from omitting one developer at a time. gap_omissions.csv contains each omission. These cells overlap in developers and the Late returning arms have only seven and eight developers. Do not interpret them as six independent replications.
