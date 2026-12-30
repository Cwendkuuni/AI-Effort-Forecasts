# Temporal validation of agent PR forecasts

After the upstream run, use python3 verify.py inside this directory. For an offline run from the included inputs use python reproduce.py at the package root. Uses only Python's standard library. Recomputes the primary scores from the frozen predictions, checks the inventory and regenerates the SVG and HTML. For full analysis run bash local.sh with Python 3.12 and pip. Requires roughly 576 MB of Parquet inputs, CPU only. Set AIDEV_DIR to a directory containing the three source tables to avoid downloading it again. The full run replaces results. Input hashes are enforced. Initial downloads require internet. To refresh after an interrupted transfer rerun the command.

## Coverage

Source Li, Zhang and Hassan, AIDev, CC BY 4.0. https://huggingface.co/datasets/hao-li/AIDev/tree/bca8e3b64560e12556e53cf36fef6e1c24303797
The analysis uses three public tables and produces derived predictions and counts. The detailed table has 361,296 PRs. Its popularity and attribution rules already select repositories and contributions. We counted all 361,296 in inventory.csv. Of these 264,339 have calendar room for 30 days before April 1 UTC, including 2,173 openings on March 1. We exclude March as a partial test month. That leaves 262,166 through February. December 2024 is partial. January to March 2025 allow two full training months and a gap. Test months run from April 2025 to February 2026 inclusive (260,200 openings, 20,274 repositories). The original January-February 2026 subset of 111,353 is included, never added again.

## Estimand

For each test month train on months t-3 and t-2. Skip t-1 for full 30-day outcomes. Use the same landmark in training and evaluation. Exclude cases with final closure or merge at or before that landmark. The 48-hour analysis covers 63,547 PRs in 12,001 repositories. Target is a merge within 30 days of opening. Missing merge timestamps do not establish rejection. The endpoint is observed merge. Final close timestamps can hide reopenings. Account labels, later deletions, selection using agent traces and extraction timing preclude a prospective claim. User and Bot are account types, not proof of human or automated labor.

Each conditional forecast uses (merges + k times parent probability)/(n + k). History uses global then repository rates. The review rule uses global, review category, then repository by category. Category distinguishes neither, external User only, external Bot only, or both using submitted formal reviews through the landmark. Neither model includes tool identity. Use k=20 at 48 hours for the main comparison from the initial pilot. Vary k over 5, 20 and 100 and landmarks over 24, 48 and 72 hours. Months and conditions overlap. These are exploratory checks after seeing January and February. There is no independent confirmation or human PR control.

## Outputs

monthly.csv and sensitivity.csv give all comparisons. Lower is better for all errors. The 0 suffix denotes history and 1 adds reviews. Brier is mean squared probability error. Repository error sums absolute signed residual totals within each repository and divides by eligible PRs times 100. Monthly error takes the absolute difference after summing all predictions within the month. These answer different questions. Pooled Brier weights PRs equally. Monthly MAE weights months equally. WAPE divides summed monthly absolute errors by observed merges. paired.csv resamples complete repository histories with replacement 10,000 times under fixed models, seed 20261228. It does not quantify uncertainty of monthly totals or training uncertainty. omissions.csv removes each scoring month without refitting. February changes the sign of the mean comparison. The data do not establish systematic degradation of aggregate forecasts.

No release outcomes appear in the merge model. Do not interpret aggregate merge forecasts as effort estimates.
