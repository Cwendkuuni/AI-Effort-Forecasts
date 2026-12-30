# Data provenance and optional source reconstruction

Use the repository root as the working directory. Install the main requirements first. The offline analysis uses the supplied extracts. The longer route below obtains external data or uses a local cache, validates the analytical fields and runs the same analyses with the newly prepared inputs. Each overlay needs a fresh output directory. Network availability and third-party hosting are external dependencies.

## METR task data

- [Early](https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs), commit 3e430372a7658604e260c511da0dcea2410ad7a9, Git blob b61294d8214aa723d2b15986ab050e516955004a. 246 records.
- [Late](https://github.com/METR/Measuring-Late-2025-AI-on-OSS-Devs), commit efe1f140b95c944875f0e10bbad76200ad90766f, Git blob 96ce351cc1bbdb3d3bfc863d4beca038754392d2. 1,134 assignments before eligibility filtering.

```bash
python tools/fetch.py metr source-data/metr
python tools/prepare.py metr source-data/metr overlays/metr
```

For cached operation use early.csv and data.csv in source-data/metr. The fetcher and importer verify both SHA-256 digests. The importer keeps the selected fields in source order. Late task UUIDs are excluded. Time is in minutes. METR records the implementer's time including reported revisions, excluding other reviewers' own hours.

## CESAW historical plans

[CESAW.tgz](https://github.com/Derek-Jones/Software-estimation-datasets/blob/c2677b2d63343e80b4cfb024dbbbe1634d88e7e8/CESAW.tgz) is checked against SHA-256 4d9fba951c119c3ec832ef3aeffd85ad5ff1730b7243dd2b6c9c34074a35c9e4. The importer reads the task and time fact files from the archive, aggregates 61,817 tasks and 203,621 log entries into 45 projects and derives review summaries for 39 projects. The coding scenarios use the 36 with explicit coding records. Activity counts are realized, and the historical plans may include revisions.

```bash
python tools/fetch.py cesaw source-data/cesaw
python tools/prepare.py cesaw source-data/cesaw/CESAW.tgz overlays/cesaw
```

Alternatively use `python tools/prepare.py cesaw-tables DIR overlays/cesaw` with pre-aggregated projects.csv and review.csv in DIR. The latter is a table comparison only.

## Echoes of AI

[Borg et al.](https://doi.org/10.1007/s10664-026-10889-1), [data](https://doi.org/10.5281/zenodo.17977295). See [source version and linkage rules](../rq1/upstream_echo/README.md). The optional reconstruction reads three checksum-pinned tables. Candidate links use seconds, whereas reported mean differences use minutes. The reduced export omits the second developer identifier. The timing-source sensitivity table is a saved intermediate in the default analysis.

```bash
bash rq1/upstream_echo/local.sh
python tools/prepare.py echo rq1/upstream_echo/results overlays/echo
```

## AIDev

Li, Zhang and Hassan, [version bca8e3b](https://huggingface.co/datasets/hao-li/AIDev/tree/bca8e3b64560e12556e53cf36fef6e1c24303797), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Modifications include filtering, temporal partitions, review event features, fitted probabilities and aggregate scores. Read [model and landmark definitions](../rq3/upstream/README.md). Three source files require about 576 MB. An absolute AIDEV_DIR can point to an existing Parquet cache. The input hashes are in rq3/upstream/inputs.sha256. The 111,353 PR pilot is part of the larger sample. The main 48-hour comparison scores 63,547 PRs from 12,001 repositories. Monthly results concern merges, without a conversion to labor time.

```bash
bash rq3/upstream/local.sh
python tools/prepare.py aidev rq3/upstream/results overlays/aidev
```

## Run with reconstructed inputs

```bash
python reproduce.py reproduced-sources --overlay overlays/metr --overlay overlays/cesaw --overlay overlays/echo --overlay overlays/aidev
```

Each overlay is optional and checked against the supplied snapshot. This is a fixed-sample reproduction. Use a separate development copy for other populations. For a single command that stages all sources in a separate cache, see the root README. Run the individual shell instructions only in a scratch copy to keep the archived files intact.

## Reuse

The original datasets retain their respective attribution and redistribution conditions. Inclusion of derived tables does not grant a blanket license over third-party materials. The analysis of the standardized multiplier adapts [Sánchez-Pravos et al.](https://doi.org/10.1002/spe.70137) and [their artifact](https://zenodo.org/records/24786647). The package evaluates its application to recorded estimates. It does not execute the entire external artifact.

### Scope of reuse

| Source | Material used here | Terms at the cited source |
|---|---|---|
| METR Early and Late | Selected task fields, derived forecasts and summaries | No explicit redistribution grant was identified for the task extracts. Consult the respective METR repositories before reuse. |
| CESAW | Project and review aggregates | The collection identifies Jones and Nichols as the source. We found no CESAW-specific redistribution grant for the underlying task records. |
| Echoes of AI | Reconstructed links and derived durations | The [archived package](https://doi.org/10.5281/zenodo.17977295) lists CC BY 4.0. The GitHub snapshot also includes an [MIT notice](ECHOES-LICENSE.txt) for software and associated documentation. The derived tables omit the second developer identifier. |
| AIDev | Derived scores and monthly summaries | CC BY 4.0, with attribution and modifications described above. |

The citation metadata identifies the study authors. It does not grant rights to the underlying data.
