# PREVAIL — interim and final forecast, with the statistics taught from first principles

Forecast as-of **1 December 2026** (before any unblinded PREVAIL result). Everything here is a model of whether a test
statistic crosses a stated threshold. It is not a prediction of what the DSMB or a regulator will do, and not investment advice.

**Version 2 (1 December 2026).** Revised after discussion: LDL-C lowering carried at three values (20% / 24% central / 32.6%);
hard-event share anchored on BROADWAY (0.47 at one year, rising with follow-up); corrected FOURIER, BROADWAY and ACCELERATE
source rows; component model calibrated to published facts; every section of notebooks 03 and 04 opens with
*Question · Choice · Why* and carries a sources table with links. Version-1 outputs are kept in `outputs/archive_v1/`.

## Start here

1. `exports/pdf/executive_summary.pdf` — the one-page answer.
2. `notebooks/02_Logrank_and_design.ipynb` — the four-patient log-rank lesson (open in Positron; pick a Python kernel; Shift+Enter).
3. `notebooks/04_Readouts_and_challenges.ipynb` — the forecast, the comparison of three routes, and the attempt to break it.
4. `AUDIT.md` — what was wrong or ambiguous in the inherited notebook and memo. `PROJECT_STATUS.md` — where the project stands.

## Run order (each notebook runs from its own fresh kernel)

| Order | Notebook | Needs | Writes |
|---|---|---|---|
| 1 | `01_Foundations` | `data/evidence_ledger.csv` | figures |
| 2 | `02_Logrank_and_design` | `data/assumptions.csv` (lesson 18 only) | figures |
| 3 | `03_Evidence_and_models` | `data/*.csv` | `outputs/scenarios_v2.json` |
| 4 | `04_Readouts_and_challenges` | `outputs/scenarios_v2.json` (a default copy ships with the project) | `outputs/results_v2.json`, `executive_summary.md`, CSV tables |

Notebooks 01, 02 and 04 do not depend on running 03 first. To rebuild everything in one go:

```
pip install -r requirements.txt
python run_all.py              # fast precision, about 2 minutes
python run_all.py --forecast   # forecast precision, about 3-6 minutes (the delivered outputs)
```

`run_all.py` rebuilds the data tables, executes each notebook in a clean kernel, runs `tests/validate.py`, and exports
HTML and PDF. Runtimes and package versions for the delivered run are in `outputs/run_log.json`. No network access is needed.

## Where to edit

| You want to change… | Edit | Then rerun |
|---|---|---|
| a teaching example | the cell marked **EDIT** in notebook 01 or 02 | that cell and the ones below it |
| a modeling assumption (weights, hurdle, counts, lipid lowering, dates) | `data/assumptions.csv` (column `value`; `low`/`high` give the tested range), or `pl.load_assumptions(name=value)` in a cell | notebook 03, then 04 |
| a sourced number | `data/build_data.py` (then `python data/build_data.py`) — never retype a source value in a notebook | notebooks 03 and 04 |
| precision | `PRECISION = "forecast"` at the top of notebooks 03 and 04 | that notebook |

**Restore defaults:** edits made inside a notebook disappear with *Restart kernel and run all*. For the CSV files:
`python data/build_data.py` rewrites all five data files from their definitions.

**Notebook sources.** Each notebook is generated from a plain Python file in `src_py/` (cells separated by `# %%`).
You can edit either; `tools/run_notebook.sh 02_Logrank_and_design` rebuilds and executes one notebook from its source.

**Interactive controls.** Sliders and selectors appear in a live kernel (Positron, JupyterLab, VS Code). Every control sits
under a plain cell with the same variables and calls the same function, so the notebooks work without widgets. The saved
HTML/PDF show the plain cell's output. `tests/widget_test.py` drives the controls in a real kernel.

## Files

```
AUDIT.md                     discrepancy list and notebook map (written before the build)
PROJECT_STATUS.md            as-of date, artefacts, tests, open assumptions, next task
prevail_lib.py               shared, documented model functions (log-rank, boundaries, transport, calendar, simulator, engine)
data/build_data.py           single source of every empirical input and assumption
data/evidence_ledger.csv     130 sourced rows: trial, arm, endpoint wording, units, estimate/CI, tag, verification, locator
data/assumptions.csv         74 editable assumptions with range, category, basis and where each is used
data/choices.csv             39 modeling choices: value used, source and link, purpose, reason, alternative (shown by pl.show_choices)
data/baseline_comparison.csv, data/sources.csv (every source key with its link)
src_py/*.py, notebooks/*.ipynb   notebook sources and executed notebooks
outputs/                     scenarios_v2.json, results_v2.json, executive_summary.md, validation_report.md, CSV tables, figures/
exports/html, exports/pdf    readable exports (PDF: A4 landscape, all revealable answers opened; PREVAIL_combined.pdf has everything)
tests/validate.py            73 checks: hand cases, lifelines cross-checks, null error, invariants, engine vs simulation, version-2 revisions, controls
tools/                       py2nb.py, run_notebook.sh, export.py, nbout.py
```

## Evidence tags and what "verified" means

Every ledger row carries a `tag` (observation, sponsor_disclosure, management_statement, graphical_extraction, derivation,
judgment) and a `verification` status:

* `checked_user_pdf` — read directly from a PDF you supplied (paper, appendix, protocol, sponsor deck): 69 rows;
* `web_search_2026-12` — found by web search in this build and read through a summarizing tool (3 context rows);
* `fetched_2026-12-01` — re-read from the linked page during the first build (mostly conference remarks via third-party write-ups);
* `inherited_notebook` — carried over from `PREVAIL_evidence_linked_notes.ipynb`, not re-extracted;
* `memo_stats_pdf` — from the comparative memo;
* `recalled_primary` — a well-known published value restated from the primary paper, **not re-fetched**: check before citing;

Not supplied as files and therefore not audited directly: handwritten notes, ORION-4 supplementary tables, the CLEAR protocol,
the REDUCE-IT appendix, the Motulsky textbook. Conference "transcripts" were read from third-party write-ups; quotations are
short and locators are given. Both sponsor-deck links in `data/sources.csv` were opened and confirmed to be the decks you supplied (Investor Day, 5 Aug 2026; corporate deck, 4 Nov 2026).

## Known limits (ranked in notebook 04, section 8c)

How much LDL-C lowering persists beyond one year, and how much benefit each mmol/L buys for a CETP inhibitor, are the two
largest uncertainties. The MACE-3 hurdle and the final-analysis alpha are undisclosed; evidence-family weights are judgment; the component model
assumes independent causes with no recurrent events; DSMB discretion, futility, adherence and adjudication lag are not modeled.
