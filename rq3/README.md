# Aggregation and forecast calibration

Python 3.11 or 3.12 with assertions enabled. In this directory run

    python -m pip install -r requirements.txt
    python run.py

The default path uses CPU and runs offline after dependencies are installed. It scores fixed predictions, recomputes the calibration contrasts from the saved factors, resamples repository histories, evaluates 10,000 project splits, and counts the exact subsets for conditional budgets. It rewrites results/ and validates the computations against checks/. Only the offsets plot appears in the paper. The monthly plot is supplementary. Keep results/workloads.tex in place. The split ranking table is transcribed from results/rankings.csv, with plan wins shown first in the paper.

## METR

held.csv and transfer.csv are frozen predictions from the preceding task forecast module, factors.csv contains the fold-specific and full Early multipliers. The complete manuscript project contains rq2/run.py to rebuild them. To refresh, copy rq2/inputs/held.csv, rq2/inputs/transfer.csv and rq2/factors.csv into this module's inputs directory after running that stage. Inspect changes to reference outputs before updating checks. Original studies at https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs and https://github.com/METR/Measuring-Late-2025-AI-on-OSS-Devs

levels.csv reports task MAE in minutes and the three error totals in hours for all rules. Net errors are absolute in net_abs_h and signed in signed_h. Offsets measure how much absolute error disappears at each aggregation step. developers.csv removes evaluation developers without retraining. A lower total error does not imply that actual staffing hours could be transferred.

## CESAW

review.csv comprises 39 project summaries from 8,530 records. projects.csv provides a separate population of 45 projects of which 36 have explicit coding hours. Underlying project inputs are in minutes. Source https://github.com/Derek-Jones/Software-estimation-datasets/blob/main/CESAW.tgz (SHA-256 4d9fba951c119c3ec832ef3aeffd85ad5ff1730b7243dd2b6c9c34074a35c9e4). This release starts from project summaries.

rankings.csv compares the two criteria on the same splits. True in the first column indicates lower project MAE for plans. True in the header indicates lower absolute total error for plans. splits.py independently checks counts using sums over the training rows. census.py uses integer subset sums for exact scenario comparisons. Portfolios can overlap. No scenario estimates an observed AI effect.

## AIDev

Derived from Li, Zhang and Hassan, AIDev v5, CC BY 4.0, https://huggingface.co/datasets/hao-li/AIDev/tree/bca8e3b64560e12556e53cf36fef6e1c24303797 . License https://creativecommons.org/licenses/by/4.0/ . Modifications include filtering, review categories, monthly forecasts and derived scores. See upstream/README.md for attribution, snapshot and sampling details.

The default run starts at inputs/predictions.csv (48 hours, k=20) and uses inputs/monthly.csv for alternative settings. Nine-decimal probabilities may cause small rounding differences. The Brier interval uses 10,000 resampled repository histories with fixed forecasts and seed 20261228. scales.csv compares equally weighted months. For a full upstream rerun with the original Parquet files use bash local.sh inside upstream/ (Python 3.12 and internet or a verified cache). Copy inventory.csv, predictions.csv and monthly.csv from upstream/results/ to inputs/ before rerunning this stage. The optional upstream training step was not rerun for this edition.

