# Revising effort forecasts

Use Python 3.11 or 3.12. Run in this directory with assertions enabled.

    python -m pip install -r requirements.txt
    python run.py

The run is CPU-only and offline once dependencies are installed. It overwrites inputs/held.csv and inputs/transfer.csv from the three source tables, plus analysis/, calibration.csv, deltas.csv, factors.csv and omissions.csv. Precomputed files are supplied. checks/ contains regression targets that are never used to fit forecasts.

## Inputs

- inputs/early.csv and inputs/late.csv are the same reduced METR task snapshots as in the measurement analysis. Durations are minutes. Git blobs b61294d8214aa723d2b15986ab050e516955004a at https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs and 96ce351cc1bbdb3d3bfc863d4beca038754392d2 at https://github.com/METR/Measuring-Late-2025-AI-on-OSS-Devs
- inputs/review.csv is a derivative aggregating 8,530 CESAW Code Review and Code Inspect task records to project totals in minutes. Source https://github.com/Derek-Jones/Software-estimation-datasets/blob/main/CESAW.tgz (SHA-256 4d9fba951c119c3ec832ef3aeffd85ad5ff1730b7243dd2b6c9c34074a35c9e4). The project analysis starts from these aggregates. Project activity volume is realized, and plans may include revisions.
- The standardized multiplier adapts the arithmetic ratio in Sánchez-Pravos et al. (https://doi.org/10.1002/spe.70137, artifact https://zenodo.org/records/24786647). Applying this ratio to individual estimates is our analysis. The benchmark does not rerun their entire artifact.


## Computation

heldout.py runs outer developer holdouts for Early. transfer.py uses rules.py to fit on all Early and evaluates new Late developers. Both use 20,000 resamples with refitting, seeds 20261228 and 82145 respectively. The transfer script checks that perturbing target durations leaves the predictions invariant. analysis/paired.csv and analysis/transfers.csv contain the primary contrasts. The paired bootstrap intervals describe differences in sample MAE. Do not interpret them as prediction intervals for future tasks.

calibrate.py uses complete Early training records and a separate seed (20261229) for the additional calibration comparisons. Its Q versus P point estimate also appears among the primary contrasts. Report the primary intervals for that comparison. C0 fits the control baseline, Std the standardized between-arm ratio, Total matches training totals, and L1 minimizes training absolute error.

summarize.py checks archived metrics, verifies the midpoint condition and rebuilds the two appendix tables and the plot. analysis/changes.csv separates tasks helped, harmed and tied. analysis/thresholds.csv counts changes strictly exceeding selected thresholds. The denominator for both curves is the full sample in that panel. The paired median change differs from the difference of the two marginal medians. To update the manuscript, copy analysis/RQ2_changes.pdf into figures/ and retain the generated TeX rows in rq2/analysis/. The main contrast table is transcribed from the paired outputs.
