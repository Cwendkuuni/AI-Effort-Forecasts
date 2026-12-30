# Forecast validity checks

From the extracted project or replication archive, use Python 3.10+ without -O. No third-party packages are needed.

    python validity_checks/check.py
    python validity_checks/verify.py

The first command rewrites forecast_checks.csv and pilot_checks.csv using the fixed forecasts and monthly summaries. The second verifies endpoints by enumeration, developer weighting against the developer scores or a second computation, and the nine-month count comparison against the archived monthly settings. The manuscript table transcribes the results rounded to two decimals.

The METR inputs are outputs and source fields from the task forecast analysis. Early uses held-out developer predictions for 136 AI-allowed tasks (127 observed totals). The missing-outcome limits allow arbitrary nonnegative revision minutes with the fitted forecasts held fixed. They are separate bounds for each contrast, not confidence intervals. The LateNew rows describe only the observed 388 evaluation tasks. Identical lower and upper values in those rows carry no information about incomplete or excluded Late tasks.

The developer-weighted statistic averages task loss contrasts within each observed developer and then across developers. It does not sum signed errors. The pre-pilot comparison uses AIDev at 48 hours with smoothing weight 20. Both January and February 2026 are excluded from scoring for this check only. No upstream model was refitted.

Sources for the derived inputs include METR Early and Late, https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs and https://github.com/METR/Measuring-Late-2025-AI-on-OSS-Devs, and Li, Zhang and Hassan, AIDev, https://huggingface.co/datasets/hao-li/AIDev/tree/bca8e3b64560e12556e53cf36fef6e1c24303797 (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). The latter tables are derived monthly scores. See [task forecasts](../rq2/) and [aggregation](../rq3/) for the upstream analyses.
