# Measurement boundaries, selection and budget scenarios

In this directory with Python 3.11 or 3.12, run

    python -m pip install -r requirements.txt
    python run.py

The main run uses local data and CPU only. It rewrites results/, including the Matplotlib budget figure. Copy results/RQ1_budget.pdf to figures/ in the manuscript directory after a change. Tables are transcribed from the CSVs.

## Inputs and provenance

- inputs/early.csv and late.csv retain the fields used for RQ1 in the curated snapshots, with task times in minutes. Late uses row index in place of task UUID. Developer keys preserve clustering. Source Git blobs b61294d8214aa723d2b15986ab050e516955004a at https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs and 96ce351cc1bbdb3d3bfc863d4beca038754392d2 at https://github.com/METR/Measuring-Late-2025-AI-on-OSS-Devs
- inputs/links.csv starts at 75 reconstructed links from Borg et al., https://doi.org/10.1007/s10664-026-10889-1. Durations are in seconds. linked.py drops missing pairs before averaging extensions. The timing-source subgroups use archived inputs/echo_sensitivity.csv. To reconstruct links and rerun those subgroups from the original CSVs, use bash local.sh inside upstream_echo/ with internet access. The source guide documents the optional rerun. Compare its results/sensitivity.csv with the archived input.
- inputs/projects.csv holds historical project totals in minutes derived from the CESAW task records, https://github.com/Derek-Jones/Software-estimation-datasets/blob/main/CESAW.tgz (SHA-256 4d9fba951c119c3ec832ef3aeffd85ad5ff1730b7243dd2b6c9c34074a35c9e4). The analysis starts at these project totals. Coding and review changes are assumptions.

## Outputs

early.py uses 20,000 developer draws and recomputes imputations within each draw. late.py retains the historical 5,000-draw diagnostics. Table 6 uses planning/results/late_boundary.csv with 20,000 developer draws, including the joint returning-cohort decomposition. In decomposition.csv, restriction plus shift_pp plus additional_total_tasks equals shift_clean_pp. The legacy n_old column includes flagged observations. Use n_clean for the broader initial comparison. The returning cohort has no extra eligible totals. Selection bounds concern log-normalized durations. linked.py uses 50,000 solution draws within groups. budget.py varies gain and review independently on the specified grid and pools by hours. Positive numbers indicate hours released.

checks/ holds archived numerical targets for the METR and linked-solution estimates and a regression fixture for the budget grid. run.py compares numeric outputs with an absolute tolerance of 1e-7. The checks verify computation given the inputs, not external validity.
