# PREVAIL audit — inherited materials and scope

**Forecast as-of (pre-readout cutoff): 1 December 2026.** The interim event trigger is guided for Q4 2026 and the
DSMB recommendation for Q1 2027; no PREVAIL outcome data are public. Everything dated after 1 Dec 2026 is excluded.
Latest items used: NAMS 10-Q (4 Nov 2026), Guggenheim (10 Nov), Stifel (11 Nov), Jefferies (18 Nov) and Evercore
HealthCONx (30 Nov 2026) conference transcripts, ORION-4 topline (23 Nov 2026, no effect size released).

Materials read: `PREVAIL_Integrated_Master_Prompt.docx`, `stats.pdf` (the comparative memo), and
`PREVAIL_evidence_linked_notes.ipynb` (229 cells; lessons 1–15, sensitivity lab A–H, §16 component model,
§17 evidence-calibrated model, §18 Investor Day notes). Handwritten notes, ORION-4 PDFs and management decks were
**not supplied as files**; where the inherited notebook quotes them, values are tagged `inherited_notebook`.

## Discrepancy list (ranked by effect on the forecast)

| # | Topic | What conflicts | Resolution used here |
|---|---|---|---|
| 1 | **Interim rule** | Memo assumes O'Brien–Fleming Lan–DeMets at 70–75% of 1,592 events (Z≈2.44). Sponsor states a nominal **p<0.01 on MACE-4** and that **MACE-3 must also be significant at a different, undisclosed threshold**; DSMB keeps discretion. | Disclosed: p4<0.01 (sidedness not stated → modeled two-sided, Z≥2.576). Modeled: p3 = 0.05 two-sided central, 0.01–0.10 sensitivity. OBF kept as a comparison rule only. |
| 2 | **Final rule** | Memo assumes final two-sided 0.05. CEO (Investor Day, Aug 2026): "P less than 0.01 at the end if necessary" and "no penalty" for the interim. | Two labelled policies: **F05** (overall two-sided 0.05, final boundary recalibrated for the interim look) and **F01** (nominal two-sided 0.01 at final). Both reported everywhere. |
| 3 | **What 3.7–4.3 measures** | In the memo these are *back-solved design assumptions*: placebo-arm first-event rate per 100 patient-years for the **original urgent-revascularization MACE-4**, 3.7 if enrollment were even and 4.3 if back-loaded. The inherited notebook used the range as the **amended** endpoint's placebo rate. | Units: first events per 100 placebo at-risk person-years, original endpoint. The memo's total-revascularization analogues are 4.4–5.1. The only *observed* PREVAIL number is the blinded **pooled-arm** one-year cumulative incidence ≈4.55% (graph reading). The forecast anchors on the pooled 4.55%; 3.7/4.0/4.3 are retained only as an editable alternative rate basis. |
| 4 | **Endpoint wording** | §16 of the notebook: CV death, nonfatal stroke, non-elective revascularization. §17 and Investor Day/Jefferies: CHD death, nonfatal MI, fatal/nonfatal ischemic stroke, total coronary revascularization. The 4 Nov 2026 10-Q still says "cardiovascular death … total stroke … total coronary revascularization". | Amended definition (CHD death, nonfatal MI, ischemic stroke, total coronary revascularization) is primary; MACE-3 drops revascularization. The 10-Q wording is logged as an unresolved sponsor inconsistency. |
| 5 | **Event counts** | Memo: 1,114–1,194 interim, 1,592 final (derived from Schoenfeld, not disclosed). Sponsor: original 959; interim "≫950", "around 1,200"; final 25–30% more than interim. Inherited calendar model: 1,156 / 1,422. | Matched-count comparison uses 1,200 / 1,530. Each route also reports its native counts. |
| 6 | **Hard-event (MACE-3) share** | Memo 834/1,114 = 75%; inherited REVEAL ratio 67%; §17 emergent 50%; notes 57–65% (denominator unverified); BROADWAY year 1 ≈2.5%/5% = 50% (CEO); CLEAR 71.5%; VESALIUS 48.8% (different revascularization definition). | Emergent ratio from the component model is the reference; 45–75% tested; 0.60 central in top-down mode with stated uncertainty. |
| 7 | **MACE-3 effect** | Memo base case HR≈0.98–1.00 (from BROADWAY, where management says there was no overall MACE-3 benefit); LDL-lowering trials show MACE-3 HR at least as favorable as the broader composite. | Carried as the main driver of the joint interim result; attributed in notebook 04. |
| 8 | **Power vs PoS** | Inherited §17 headline "Power IA 79% / either 95%" is conditional power under one CTT-style scenario with assumed OBF boundaries. | Fixed-HR power, conditional power and predictive PoS are reported in separate, labelled columns. |
| 9 | **Double use of evidence** | BROADWAY supplies 88% of the pooled MACE analysis, anchors the blinded year-one rate, and carried the largest baseline-risk weight. | Pooled analysis used once (BROADWAY not added again); leave-one-out and unscaled cases shown. |
| 10 | **Unsupported biology** | 0.92 late/early HR multiplier, "stroke HR falls 20% in year 2+", +35% hard-event catch-up, 55/45 urgent/other split. | Labelled judgments in `assumptions.csv`, each with a range and a sensitivity. |
| 11 | Minor facts | High-intensity statin 74% (memo) vs 70% (deck); ezetimibe 26% vs 23%; minimum follow-up reached "October 2026" (CEO) vs "end of 2026" (10-Q). | Sponsor deck values used; dates only affect the calendar by ≤2 months (tested). |
| 12 | **Teaching gaps** | Inherited log-rank code hides patient IDs and the risk set; no ties; no B-censoring edit; §§16–18 are dense one-line code. | Rebuilt in notebook 02 with `inspect_event`, an editable table and row-by-row arithmetic. |

## Weaknesses to test before trusting any forecast

1. *Endpoint mapping* (nb03 §2): a comparator "MACE-3" may contain revascularization (pooled obicetrapib 0.68) — test: grade every composite and drop "unsuitable".
2. *Blinded non-identifiability* (nb03 §4): a low pooled rate fits both a strong drug and a low-risk placebo — test: two placebo/effect pairs with the same pooled risk.
3. *Implausible dependence* (nb04): MACE-3/MACE-4 score correlation assumed 0.7–0.8 — test: estimate from simulated patient histories.
4. *Alpha calibration* (nb02, nb04): interim p<0.01 plus an uncorrected 1.96 final inflates the error — test: null simulation of both looks and both endpoints.
5. *Code that hides the risk set* — test: hand table equals code equals `lifelines` on a larger sample.

## Map of the four notebooks

| Notebook | Question it answers | Main objects | Feeds |
|---|---|---|---|
| 01_Foundations | How do people, time and censoring become a rate, a risk and a survival curve? | person-time, hazard→risk, Kaplan–Meier, endpoint definitions | 02 |
| 02_Logrank_and_design | How do four patient records become a Z, a p-value, power, two looks and a PoS? | `inspect_event`, risk-set table, null histogram, 1.96, D/4, boundaries, four-box table | 03, 04 |
| 03_Evidence_and_models | What does the evidence say about PREVAIL's counts and effects, by three independent routes? | evidence ledger, memo reconstruction, top-down composites, patient histories | `outputs/scenarios_v1.json` |
| 04_Readouts_and_challenges | What are the interim and final probabilities, why do the routes disagree, and what would overturn them? | decision table, matched/native comparison, sensitivities, null error, contrary case | executive summary |


## Version 2 addendum (1 December 2026, after the user supplied primary PDFs and we discussed the hard-event share)

Errors and weak choices found in **version 1 of this project** (not in the inherited notebook), and what replaced them:

| # | Version 1 | Problem | Version 2 |
|---|---|---|---|
| A | FOURIER MACE-4 source = 5-point primary, HR 0.85 | wrong composite (adds unstable angina) | 4-point CTTC composite 0.83 (0.77-0.90), 1,512 placebo events (ledger C06; C23 keeps the old row) |
| B | BROADWAY MACE-3 HR 0.95, SE from approximate counts | conference remark, not a published number | risk ratio 1.00 (0.60-1.66) from appendix table S7: 44/1685 vs 22/843 (ledger B08) |
| C | ACCELERATE 5-point primary used for MACE-3 | the paper reports the hard composite | CV death, MI, stroke 0.97 (0.85-1.10) (ledger C22) |
| D | Hard-event share flat 0.60 / 0.62 | ignored follow-up length; BROADWAY (closest trial) is 0.47-0.50 at one year | 0.47 in year one, +0.025 per further year, cohort by cohort; 0.62 start as sensitivity |
| E | Component procedure hazards 1.50 / 1.90 | implied +36% events from the endpoint change (sponsor: 20-24%) and a 0.43 hard share | calibrated to both published facts: 1.71 / 1.18 |
| F | LDL-C lowering 32.6% (day 84) | effect faded to 24.0% by day 365 in everyone randomized | three cases: 20% / 24% (central) / 32.6% |
| G | Benefit per mmol/L 0.85 by judgment | raw CTT over-predicts FOURIER and VESALIUS-CV; no data behind 0.85 | 0.75 (SD 0.25), calibrated on five modern trials; 1.0 and 0.54 as alternatives |
| H | CTT effects after year two from a sponsor slide | secondary source | CTT 2010 web appendix, webfigure 1, every year |
| I | Blinded anchor 4.55% (memo's reading) | newer sponsor chart | 4.4% (Investor Day slide 94), range 4.0-4.9% |
| J | 10-Q endpoint wording: sensitivity promised, never run | gap | run in notebook 04 section 4c (about one point) |
| K | BROADWAY endpoint definition (urgent-only vs any procedure) unclear | would move the year-one anchor to 0.41 | resolved by the pooled JACC paper: 43/844 under the any-procedure wording |

Net effect on the central forecast (forecast precision): early stop 31% -> 19%; win by full analysis 66% -> 55% (0.05) and 55% -> 42% (0.01).
Notebook 04 section 8b undoes each change in turn.
