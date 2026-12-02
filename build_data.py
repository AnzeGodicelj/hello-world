"""Rebuild the machine-readable project inputs.

Run:  python data/build_data.py
Writes: data/evidence_ledger.csv, data/assumptions.csv, data/choices.csv, data/baseline_comparison.csv, data/sources.csv

Each empirical number is captured ONCE here.  Notebooks read the CSV files; they never retype a source value.
Blank cells mean "not extracted / not disclosed" (never zero).

tag           : observation | sponsor_disclosure | management_statement | graphical_extraction | derivation | judgment
verification  : fetched_2026-12-01  (re-read from the linked page in this build)
                inherited_notebook  (taken from PREVAIL_evidence_linked_notes.ipynb, not re-extracted)
                memo_stats_pdf      (taken from the comparative memo stats.pdf)
                recalled_primary    (well-known published value restated from the primary paper, not re-fetched)
                checked_user_pdf    (read directly from the PDF the user supplied: paper, appendix, protocol or sponsor deck)
                web_search_2026-12  (found by web search in this build; the linked page was read through a summarizing tool)
"""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
AS_OF = "2026-12-01"

SRC = {
 "NAMS_10Q_Q3_2026": "https://ir.newamsterdampharma.com/static-files/1bcb83b5-769b-4306-b179-d0cf8bc589bf",
 "NAMS_InvestorDay_2026-08": "https://stockanalysis.com/stocks/nams/transcripts/664230-investor-day-2026/",
 "NAMS_Guggenheim_2026-11": "https://in.investing.com/news/stock-market-news/newamsterdam-pharma-at-guggenheim-conference-launch-and-data-path-93CH-5694153",
 "NAMS_Stifel_2026-11": "https://ca.investing.com/news/stock-market-news/newamsterdam-pharma-at-stifel-2026-healthcare-conference-2026-trial-data-build-93CH-4950724",
 "NAMS_Jefferies_2026-11": "https://www.investing.com/news/transcripts/newamsterdam-pharma-at-jefferies-2027-trial-data-in-focus-93CH-5036219",
 "NAMS_Evercore_2026-11-30": "https://www.investing.com/news/transcripts/newamsterdam-pharma-at-healthconx-interim-data-could-speed-launch-93CH-5056720",
 "NAMS_Q1_2026_PR": "https://ir.newamsterdampharma.com/news-releases/news-release-details/newamsterdam-pharma-provides-corporate-update-and-reports-6",
 "NAMS_RBC_2026-05": "https://quartr.com/events/newamsterdam-pharma-company-n-v-nams-rbc-capital-markets-global-healthcare-conference-2026_FL4Ojra6",
 "NAMS_GS_2026-06": "https://quartr.com/events/newamsterdam-pharma-company-n-v-nams-goldman-sachs-47th-annual-global-healthcare-conference_FL4Ojj8v",
 "NAMS_10K_2025": "https://www.sec.gov/Archives/edgar/data/1936258/000119312526207564/nams_2025_10-k_ars.pdf#page=19",
 "MEMO": "project file stats.pdf (comparative memo)",
 "NOTES_NB": "PREVAIL_evidence_linked_notes.ipynb (inherited)",
 "CTGOV_PREVAIL": "https://clinicaltrials.gov/study/NCT05202509",
 "BROADWAY_NEJM": "https://doi.org/10.1056/NEJMoa2415820",
 "POOLED_JACC": "https://doi.org/10.1016/j.jacc.2025.07.056",
 "REVEAL_NEJM": "https://doi.org/10.1056/NEJMoa1706444",
 "REVEAL_SLIDES": "https://www.ndph.ox.ac.uk/files/news/reveal_slides_2017_08_29.pdf",
 "ACCELERATE_NEJM": "https://doi.org/10.1056/NEJMoa1609581",
 "DALOUTCOMES_NEJM": "https://doi.org/10.1056/NEJMoa1206797",
 "FOURIER_NEJM": "https://doi.org/10.1056/NEJMoa1615664",
 "VESALIUS_NEJM": "https://doi.org/10.1056/NEJMoa2514428",
 "VESALIUS_ACC": "https://www.acc.org/Latest-in-Cardiology/Clinical-Trials/2025/11/20/21/09/VESALIUS-CV",
 "ODYSSEY_NEJM": "https://doi.org/10.1056/NEJMoa1801174",
 "CLEAR_NEJM": "https://doi.org/10.1056/NEJMoa2215024",
 "CLEAR_JAMACARD": "https://jamanetwork.com/journals/jamacardiology/fullarticle/2813647",
 "IMPROVEIT_NEJM": "https://doi.org/10.1056/NEJMoa1410489",
 "REDUCEIT_NEJM": "https://doi.org/10.1056/NEJMoa1812792",
 "STRENGTH_JAMA": "https://doi.org/10.1001/jama.2020.22258",
 "SPIRE_NEJM": "https://doi.org/10.1056/NEJMoa1701488",
 "CTT_2010": "https://pmc.ncbi.nlm.nih.gov/articles/PMC2988224/",
 "ORION4_TOPLINE": "https://www.hcplive.com/view/inclisiran-reduces-cardiovascular-events-orion-4-outcomes-trial",
 "ORION4_DESIGN": "https://doi.org/10.1016/j.ahj.2026.107546",
 "CORONOR": "https://doi.org/10.1016/j.jcin.2018.02.018",
 "REACH": "https://pmc.ncbi.nlm.nih.gov/articles/PMC6490735/",
 "FAME2": "https://doi.org/10.1056/NEJMoa1803538",
 "NAMS_InvestorDay_deck": "https://newamsterdampharma.gcs-web.com/static-files/04521a4a-e4b4-4825-98e9-4c7fa82cd50e",
 "NAMS_corp_deck_2026-11": "https://newamsterdampharma.gcs-web.com/static-files/e391b584-1a46-45f2-9af8-dbd415d71516",
 "BROADWAY_NEJM_APPX": "https://www.nejm.org/doi/suppl/10.1056/NEJMoa2415820/suppl_file/nejmoa2415820_appendix.pdf",
 "POOLED_JACC_SUPP": "https://doi.org/10.1016/j.jacc.2025.07.056",
 "CTT_2010_LANCET": "https://doi.org/10.1016/S0140-6736(10)61350-5",
 "FOURIER_APPX": "https://www.nejm.org/doi/suppl/10.1056/NEJMoa1615664/suppl_file/nejmoa1615664_appendix.pdf",
 "REVEAL_APPX": "https://www.nejm.org/doi/suppl/10.1056/NEJMoa1706444/suppl_file/nejmoa1706444_appendix_1.pdf",
 "FOURIER_OLE": "https://doi.org/10.1161/CIRCULATIONAHA.122.061620",
 "SOUL_NEJM": "https://doi.org/10.1056/NEJMoa2501006",
 "SELECT_NEJM": "https://doi.org/10.1056/NEJMoa2307563",
 "BLAND_ALTMAN_2004": "https://doi.org/10.1136/bmj.328.7447.1073",
}

F, I, M, R = "fetched_2026-12-01", "inherited_notebook", "memo_stats_pdf", "recalled_primary"
U, W = "checked_user_pdf", "web_search_2026-12"
COLS = ["id","trial","arm","endpoint","endpoint_wording","population","followup_years","denominator_n","events",
        "estimate","ci_low","ci_high","measure","units","tag","verification","source_key","locator","note"]
L = []
def add(id, trial, arm, endpoint, wording, pop, fu, n, ev, est, lo, hi, measure, units, tag, ver, src, loc, note=""):
    L.append([id,trial,arm,endpoint,wording,pop,fu,n,ev,est,lo,hi,measure,units,tag,ver,src,loc,note])

# ----------------------------------------------------------------------------- PREVAIL design facts
P = "PREVAIL"; ASC = "established ASCVD, LDL-C above target on max tolerated therapy"
add("P01",P,"both","design","Participants randomized",ASC,"",9541,"",9541,"","","count","people","sponsor_disclosure",M,"MEMO","p.1","10-Q says 'at least 9,000'; 9,541 from memo/sponsor PR")
add("P02",P,"both","design","Allocation obicetrapib 10 mg : placebo",ASC,"","","",0.5,"","","fraction treated","fraction","sponsor_disclosure",M,"MEMO","p.1","1:1")
add("P03",P,"both","design","First patient dosed 2022-03-01; 9,000th 2024-04-09; enrollment closed between 2024-04-30 and 2024-06-01",ASC,"","","","","","","dates","date","sponsor_disclosure",M,"MEMO","p.1","last-patient date uncertain by ~1 month")
add("P04",P,"both","MACE-4 original","CV death, nonfatal MI, nonfatal (total) stroke, urgent coronary revascularization",ASC,"","","","","","","definition","","management_statement",F,"NAMS_InvestorDay_2026-08","Davidson, design section","superseded May 2026")
add("P05",P,"both","MACE-4 amended (primary)","CHD death, nonfatal MI, fatal/nonfatal ischemic stroke, total coronary revascularization",ASC,"","","","","","","definition","","management_statement",F,"NAMS_Jefferies_2026-11","Kastelein, endpoint description","also Investor Day Aug 2026; heart-failure death and hemorrhagic stroke removed")
add("P06",P,"both","MACE-4 amended (10-Q wording)","cardiovascular death, non-fatal MI, total stroke, total coronary revascularization",ASC,"","","","","","","definition","","sponsor_disclosure",F,"NAMS_10Q_Q3_2026","business overview","CONFLICT with P05 (CV vs CHD death; total vs ischemic stroke); unresolved")
add("P07",P,"both","MACE-3 (first secondary)","MACE-4 without coronary revascularization",ASC,"","","","","","","definition","","management_statement",F,"NAMS_Jefferies_2026-11","endpoint description","")
add("P08",P,"both","design","Original event target (MACE-4, original definition)",ASC,"","",959,959,"","","count","first events","management_statement",F,"NAMS_Jefferies_2026-11","Kastelein: 'powered ... with 959 MACE 4 events'","'roughly 1,000' elsewhere")
add("P09",P,"both","design","Interim event count, lower bound",ASC,"","","",950,"","","lower bound","first events","management_statement",F,"NAMS_InvestorDay_2026-08","Q&A: 'two greater-than signs before the 950'","exact number withheld")
add("P10",P,"both","design","Interim event count, approximate",ASC,"","","",1200,"","","approximate count","first events","management_statement",F,"NAMS_Evercore_2026-11-30","'around 1,200 events' (article summary; +~200 from endpoint change)","secondary write-up of transcript; treat as approximate")
add("P11",P,"both","design","Final events relative to interim",ASC,"","","",1.275,1.25,1.30,"ratio final/interim","ratio","management_statement",F,"NAMS_Evercore_2026-11-30","'between 25%-30% more events'","final target itself undisclosed")
add("P12",P,"both","interim rule","Primary MACE-4 nominal threshold at interim",ASC,"","","",0.01,"","","p-value threshold","probability","management_statement",F,"NAMS_InvestorDay_2026-08","Davidson: 'P less than 0.01 for the primary endpoint'","sidedness NOT stated; repeated Nov 2026")
add("P13",P,"both","interim rule","MACE-3 must also be statistically significant; different p-value requirement",ASC,"","","","","","","p-value threshold","probability","management_statement",F,"NAMS_InvestorDay_2026-08","Q&A: 'different P-value requirement for MACE-3'","value NOT disclosed -> modeled")
add("P14",P,"both","final rule","Final threshold wording",ASC,"","","",0.01,"","","p-value threshold","probability","management_statement",F,"NAMS_InvestorDay_2026-08","'full powering for that P less than 0.01 at the end if necessary'; 'no penalty at all'","AMBIGUOUS: could be a design hurdle rather than the regulatory alpha")
add("P15",P,"both","power","Final analysis powered for 15% relative risk reduction, >90% power",ASC,"","","",0.85,"","","design HR","hazard ratio","management_statement",F,"NAMS_RBC_2026-05","conference summary","original: 20% RRR, ~1,000 events")
add("P16",P,"both","follow-up","Interim: minimum 2.5 y, median ~3.5 y; final: median ~4.5 y",ASC,3.5,"","","","","","median follow-up","years","management_statement",F,"NAMS_Evercore_2026-11-30","'almost 3.5 years'","10-Q: minimum 2.5 y met 'at the end of 2026'; CEO: October 2026")
add("P17",P,"both","timeline","Interim trigger Q4 2026; DSMB recommendation Q1 2027; completion end 2027 if continued",ASC,"","","","","","","dates","date","sponsor_disclosure",F,"NAMS_10Q_Q3_2026","PREVAIL section","company stays blinded")
add("P18",P,"both","DSMB","Pre-specified criteria for early stopping for efficacy or futility, or other considerations at its discretion",ASC,"","","","","","","rule","","sponsor_disclosure",F,"NAMS_10Q_Q3_2026","PREVAIL section","futility boundary not disclosed; Kastelein: DSMB 'can actually also ignore that'")
add("P19",P,"pooled (blinded)","MACE-4","Year-1 blinded event rate consistent with BROADWAY; Year-1-to-Year-2 rate lower than expected",ASC,2,"","","","","","qualitative","","sponsor_disclosure",F,"NAMS_10Q_Q3_2026","risk factors / PREVAIL section","no numbers given")
add("P20",P,"pooled (blinded)","MACE-4","Blinded one-year Kaplan-Meier incidence, both arms together (sponsor chart)",ASC,1,9541,"",4.4,4.0,4.9,"cumulative incidence","% of people","sponsor_disclosure",U,"NAMS_InvestorDay_deck","slide 94","POOLED arms, a RISK not a rate; chart reading; annualized 4.5% with interval about 4.1-5.0; the memo read 4.55% from an earlier chart")
add("P25",P,"both","design","Baseline: median age 65, LDL-C 103 mg/dL, non-HDL-C 133 mg/dL, ApoB 97 mg/dL, diabetes 49%, prior MI 50%; median follow-up 2.78 y in Aug 2026",ASC,2.78,9541,"",103,"","","baseline mean","mg/dL LDL-C","sponsor_disclosure",U,"NAMS_InvestorDay_deck","slides 93 and 95","blinded, both arms")
add("P26",P,"both","design","Three event scenarios at interim: about 950, more than 950, far more than 950 events; median follow-up about 3.5 / 3.5 / 4.5 y; expected time to the majority of the MACE benefit 2.0-2.5 years",ASC,3.5,"","",950,"","","lower bound","first MACE-4 events","sponsor_disclosure",U,"NAMS_InvestorDay_deck","slide 88","sponsor's own planning scenarios")
add("P21",P,"placebo (design back-solve)","MACE-4 original","Memo back-solved placebo rate, urgent revascularization: 3.7 even enrollment, 4.3 back-loaded",ASC,"","","",4.0,3.7,4.3,"incidence rate","first events per 100 placebo person-years","derivation",M,"MEMO","p.6","NOT observed; ORIGINAL endpoint; this is the '3.7-4.3 range'")
add("P22",P,"placebo (design back-solve)","MACE-4 amended","Memo back-solved placebo rate, total revascularization: 4.4 even, 5.1 back-loaded",ASC,"","","",4.75,4.4,5.1,"incidence rate","first events per 100 placebo person-years","derivation",M,"MEMO","p.6","amended-endpoint analogue of P21")
add("P23",P,"both","MACE-4","Endpoint change (urgent to total revascularization) adds about 20% more events",ASC,"","","",1.20,1.20,1.24,"ratio","ratio","management_statement",F,"NAMS_InvestorDay_2026-08","Davidson","Goldman Sachs June 2026 summary: 20-24%")
add("P24",P,"both","adherence","Drop-in (open-label lipid lowering) about 1% per year",ASC,"","","",1.0,"","","rate","% per year","management_statement",F,"NAMS_Guggenheim_2026-11","Philippe","")

# ----------------------------------------------------------------------------- obicetrapib direct evidence
BW = "BROADWAY"; BWP = "ASCVD and/or HeFH (about 90% ASCVD), LDL-C >= 55-70 mg/dL on max tolerated therapy"
add("B01",BW,"obicetrapib vs placebo","MACE-4 (exploratory)","CHD death, nonfatal MI, nonfatal stroke, coronary revascularization",BWP,1,2530,114,0.79,0.54,1.15,"hazard ratio","ratio","observation",U,"NAMS_corp_deck_2026-11","BROADWAY MACE slide","70/1686 vs 44/844 first events; 2:1; not a powered outcome analysis")
add("B02","BROADWAY+BROOKLYN pooled","obicetrapib vs placebo","MACE-4 (pooled)","CHD death, MI, ischemic stroke, coronary revascularization (elective, urgent or emergency)","ASCVD and/or HeFH",1,2884,123,0.77,0.54,1.11,"hazard ratio","ratio","observation",U,"POOLED_JACC","abstract and table 2","75/1922 (3.9%) vs 48/962 (5.0%); BROADWAY supplies 2,530 of 2,884 people -> NOT independent of B01; wording matches PREVAIL's amended endpoint")
add("B03","BROADWAY+BROOKLYN pooled","obicetrapib vs placebo","MACE-4 months 0-6","as B02","ASCVD and/or HeFH",0.5,2884,"",1.03,0.59,1.78,"interval hazard ratio","ratio","observation",U,"POOLED_JACC","landmark analysis","interval, not cumulative")
add("B04","BROADWAY+BROOKLYN pooled","obicetrapib vs placebo","MACE-4 after month 6","as B02","ASCVD and/or HeFH",0.5,2884,"",0.60,0.37,0.99,"interval hazard ratio","ratio","observation",U,"POOLED_JACC","landmark analysis","interval, not cumulative; post-hoc landmark")
add("B05","BROADWAY+BROOKLYN pooled","obicetrapib vs placebo","coronary 3-component","CHD death, MI, coronary revascularization (NO stroke)","ASCVD and/or HeFH",1,2884,"",0.68,"","","hazard ratio","ratio","observation",U,"POOLED_JACC","table 2","UNSUITABLE as hard MACE-3: contains revascularization, excludes stroke")
add("B06",BW,"placebo","MACE-3","CV death, nonfatal MI, nonfatal stroke",BWP,1,843,22,2.6,"","","cumulative incidence","% of people","observation",U,"BROADWAY_NEJM_APPX","table S7","22/843; obicetrapib 44/1685 (2.6%)")
add("B07",BW,"placebo","MACE-4 (protocol definition)","CV death, nonfatal MI, nonfatal stroke, NON-ELECTIVE coronary revascularization",BWP,1,843,44,5.2,"","","cumulative incidence","% of people","observation",U,"BROADWAY_NEJM_APPX","table S7","44/843 vs 71/1685 (4.2%); protocol wording says non-elective procedures")
add("B16",BW,"obicetrapib vs placebo","MACE-4 (any coronary revascularization), BROADWAY alone","CHD death, MI, ischemic stroke, coronary revascularization (elective, urgent or emergency)",BWP,1,2530,113,0.81,0.55,1.18,"hazard ratio","ratio","observation",U,"POOLED_JACC_SUPP","supplement table 1 and subgroup figure","70/1686 vs 43/844; almost the same count as B07, so elective first procedures were rare or adjudicated alike")
add("B08",BW,"obicetrapib vs placebo","MACE-3","CV death, nonfatal MI, nonfatal stroke",BWP,1,2528,66,1.00,0.60,1.66,"risk ratio","ratio","derivation",U,"BROADWAY_NEJM_APPX","table S7","44/1685 vs 22/843 = 2.61% vs 2.61%; interval from the counts: SE(log RR) = sqrt(1/22 + 1/44 - 1/843 - 1/1685) = 0.26; replaces the 0.95 quoted at conferences")
for k,(nm,pr,hr,lo,hi) in enumerate([("CHD death",0.6,0.80,0.26,2.44),("Nonfatal MI",1.3,0.91,0.44,1.90),("Stroke",0.6,1.39,0.50,3.86),("Coronary revascularization",4.0,0.72,0.46,1.11)]):
    add(f"B{9+k:02d}",BW,"obicetrapib vs placebo",f"component: {nm}",nm,BWP,1,2530,"",hr,lo,hi,"hazard ratio","ratio","observation",I,"BROADWAY_NEJM","outcomes table (via inherited notebook)",f"placebo one-year risk {pr}% (marginal, overlapping); 19 strokes in total")
add("B13",BW,"obicetrapib vs placebo","LDL-C day 84","Placebo-adjusted percent change at day 84 (primary endpoint; everyone randomized, missing values imputed)",BWP,0.23,2530,"",-32.6,"","","LS mean difference","%","observation",U,"BROADWAY_NEJM","primary endpoint","peak effect")
add("B17",BW,"obicetrapib vs placebo","LDL-C day 365","Placebo-adjusted percent change at day 365",BWP,1,2530,"",-24.0,"","","LS mean difference","%","observation",U,"BROADWAY_NEJM","figure 2 / appendix","the effect faded from -32.6% at day 84; 11.5% had stopped the drug")
for k,(lipid,day,val,base) in enumerate([("non-HDL-C",84,-29.4,"125"),("non-HDL-C",180,-28.3,"125"),("non-HDL-C",365,-23.0,"125"),("ApoB",84,-18.9,"92"),("ApoB",180,-18.3,"92"),("ApoB",365,-13.8,"92")]):
    add(f"B{21+k}",BW,"obicetrapib vs placebo",f"{lipid} day {day}",f"Placebo-adjusted percent change in {lipid} at day {day}",BWP,round(day/365,2),2530,"",val,"","","LS mean difference","%","observation",U,"BROADWAY_NEJM","figure 2 / appendix",f"BROADWAY baseline {base} mg/dL")
add("B20",BW,"both","adherence","Stopped the trial drug during the year",BWP,1,2530,"",11.5,"","","percentage","% of people","observation",U,"BROADWAY_NEJM","results","one reason the one-year lipid difference is smaller")

add("B14",BW,"placebo","hard first-trigger share","First events by type, all follow-up, obicetrapib / placebo: CHD death 5/4, nonfatal MI 20/11, ischemic stroke 14/4, coronary revascularization 31/24",BWP,1,844,43,0.44,"","","count ratio","ratio","observation",U,"POOLED_JACC_SUPP","supplement table 1","placebo: 19 of 43 first events were hard; through month 6 MACE 35 vs 18; after month 6 MACE 35 vs 25 (procedures 14 vs 15, hard 21 vs 10)")
# ----------------------------------------------------------------------------- comparator composites
def comp(id, trial, ep, wording, pop, fu, n_pl, ev_pl, hr, lo, hi, ver, src, loc, note, measure="hazard ratio"):
    add(id, trial, "active vs placebo", ep, wording, pop, fu, n_pl, ev_pl, hr, lo, hi, measure, "ratio", "observation", ver, src, loc, note)
comp("C01","REVEAL","primary (major coronary events)","coronary death, MI, coronary revascularization","ASCVD on atorvastatin",4.1,15224,1803,0.91,0.85,0.97,U,"REVEAL_NEJM","table 2","anacetrapib; non-HDL-C -17 mg/dL, ApoB -12 mg/dL; by year 0.98 / 0.96 / 0.86 / 0.83; no stroke in this composite","rate ratio")
comp("C02","REVEAL","MACE-4-like (major vascular events)","coronary death, MI, coronary revascularization, presumed ischaemic stroke","ASCVD on atorvastatin",4.1,15224,2214,0.93,0.88,0.99,U,"REVEAL_NEJM","table 2","closest REVEAL match to amended MACE-4","rate ratio")
comp("C03","REVEAL","MACE-3-like (major atherosclerotic events)","coronary death, MI, presumed ischaemic stroke","ASCVD on atorvastatin",4.1,15224,1483,0.93,0.86,1.00,U,"REVEAL_NEJM","table 2","closest REVEAL match to hard MACE-3","rate ratio")
comp("C04","ACCELERATE","MACE-5 (primary)","CV death, MI, stroke, coronary revascularization, hospitalization for unstable angina","high-risk vascular disease (one third recent ACS)",2.17,6054,"",1.01,0.91,1.11,U,"ACCELERATE_NEJM","abstract","evacetrapib; ApoB -15.5% vs +3.8%; stopped for futility after 1,363 events; 12.9% vs 12.8%")
comp("C22","ACCELERATE","MACE-3 (key secondary)","CV death, MI, stroke","high-risk vascular disease (one third recent ACS)",2.17,6054,453,0.97,0.85,1.10,U,"ACCELERATE_NEJM","results text","437 (7.2%) evacetrapib vs 453 (7.5%) placebo; replaces the 5-point primary as the ACCELERATE MACE-3 source")
comp("C05","dal-OUTCOMES","primary","CHD death, MI, ischemic stroke, unstable angina, resuscitated cardiac arrest","recent ACS",2.6,7933,"",1.04,0.93,1.16,R,"DALOUTCOMES_NEJM","abstract","dalcetrapib; essentially no LDL-C lowering -> not informative about the LDL pathway")
comp("C06","FOURIER","MACE-4 (CTTC composite)","CHD death, nonfatal MI, stroke, coronary revascularization","stable ASCVD (81% prior MI)",2.2,13780,1512,0.83,0.77,0.90,U,"FOURIER_NEJM","table 2","evolocumab; LDL-C -56 mg/dL; 1271 (9.2%) vs 1512 (11.0%); four-point composite closest to PREVAIL's amended endpoint; replaces the 5-point primary")
comp("C23","FOURIER","MACE-5 (primary) - NOT used","CV death, MI, stroke, hospitalization for unstable angina, coronary revascularization","stable ASCVD (81% prior MI)",2.2,13780,1563,0.85,0.79,0.92,U,"FOURIER_NEJM","table 2","1344 vs 1563; five-point; kept for the record because version 1 of this project used it by mistake")
comp("C07","FOURIER","MACE-3 (key secondary)","CV death, MI, stroke","stable ASCVD (81% prior MI)",2.2,13780,1013,0.80,0.73,0.88,U,"FOURIER_NEJM","table 2","816 vs 1013; CV (not CHD) death; any stroke")
comp("C08","VESALIUS-CV","MACE-3 (co-primary)","CHD death, MI, ischemic stroke","atherosclerosis or diabetes, no prior MI or stroke",4.6,6128,443,0.75,0.65,0.86,U,"VESALIUS_NEJM","table 2","evolocumab; exact wording match to PREVAIL MACE-3; different population")
comp("C09","VESALIUS-CV","MACE-4 (co-primary)","CHD death, MI, ischemic stroke, ischemia-driven arterial revascularization","atherosclerosis or diabetes, no prior MI or stroke",4.6,6128,907,0.81,0.73,0.89,U,"VESALIUS_NEJM","table 2","ischemia-driven ARTERIAL revascularization, not total coronary")
comp("C10","CLEAR Outcomes","MACE-4 (primary)","CV death, nonfatal MI, nonfatal stroke, coronary revascularization","statin-intolerant, 70% secondary prevention",3.4,6978,927,0.87,0.79,0.96,U,"CLEAR_NEJM","table 2","bempedoic acid; 819 vs 927; LDL-C -21.1% vs -0.8% at 6 months (about 29 mg/dL); total coronary revascularization")
comp("C11","CLEAR Outcomes","MACE-3 (key secondary)","CV death, nonfatal MI, nonfatal stroke","statin-intolerant, 70% secondary prevention",3.4,6978,663,0.85,0.76,0.96,U,"CLEAR_NEJM","table 2","575 vs 663")
comp("C12","ODYSSEY OUTCOMES","primary","CHD death, nonfatal MI, ischemic stroke, unstable angina requiring hospitalization","recent ACS",2.8,9462,1052,0.85,0.78,0.93,U,"ODYSSEY_NEJM","abstract","alirocumab; 903 vs 1052; MACE-3 plus unstable angina; no revascularization -> usable for MACE-3 only")
comp("C13","IMPROVE-IT","MACE-5 (primary)","CV death, MI, unstable angina, coronary revascularization >=30 d, stroke","recent ACS",6.0,9077,"",0.936,0.89,0.99,U,"IMPROVEIT_NEJM","abstract","ezetimibe; LDL-C 53.7 vs 69.5 mg/dL, difference about 16 mg/dL")
comp("C14","IMPROVE-IT","MACE-3","CV death, MI, stroke","recent ACS",6.0,9077,"",0.90,0.84,0.96,R,"IMPROVEIT_NEJM","table 2","")
comp("C15","REDUCE-IT","MACE-5 (primary)","CV death, MI, stroke, coronary revascularization, unstable angina","high triglycerides, CVD or diabetes",4.9,4090,901,0.75,0.68,0.83,U,"REDUCEIT_NEJM","abstract","icosapent ethyl: NOT an LDL mechanism -> rates only, effect not borrowed")
comp("C16","STRENGTH","MACE-5 (primary)","CV death, MI, stroke, coronary revascularization, unstable angina","high CV risk, high TG / low HDL",3.5,6539,"",0.99,0.90,1.09,R,"STRENGTH_JAMA","abstract","omega-3 CA: not an LDL mechanism -> rates only")
comp("C17","SPIRE-2","primary","CV death, MI, stroke, urgent revascularization","high risk, LDL-C >= 100 mg/dL",1.0,5312,"",0.79,0.65,0.97,R,"SPIRE_NEJM","abstract","bococizumab; stopped early; short follow-up; shown for context")
comp("C18","SPIRE-1","primary","CV death, MI, stroke, urgent revascularization","high risk, LDL-C >= 70 mg/dL",0.6,13720,"",0.99,0.80,1.24,R,"SPIRE_NEJM","abstract","median 7 months; context only")
comp("C19","CTT 2010 meta-analysis","major vascular events","coronary death, MI, coronary revascularization, stroke","26 statin trials",5.0,"","",0.78,0.76,0.80,U,"CTT_2010_LANCET","summary","per 1.0 mmol/L LDL-C reduction, about 5 years of treatment","rate ratio per mmol/L")
add("C20","ORION-4","inclisiran vs placebo","primary","CHD death, MI, fatal or nonfatal ischemic stroke, urgent coronary revascularization","established ASCVD",5.0,16124,"","","","","hazard ratio","ratio","sponsor_disclosure",F,"ORION4_TOPLINE","topline 23 Nov 2026","met primary endpoint; NO effect size, CI or counts released -> estimate left blank")
add("C21","ORION-4","both","design","Projected placebo rate 2.7%/y; >=1,700 events final; interim benefit look at >=4 y median follow-up and >=1,360 events; early stop guidance >=3 SD (Haybittle-Peto)","established ASCVD",5.0,16124,"",2.7,"","","design assumption","% per year","sponsor_disclosure",U,"ORION4_DESIGN","design paper, protocol and SAP supplements","illustrates corroboration and stopping rules; different endpoint; the SAP uses the log-rank test and the one-step rate ratio taught in notebook 02")
comp("C24","REVEAL","CV death, MI or stroke (10-Q-style wording)","cardiovascular death, MI, any stroke","ASCVD on atorvastatin",4.1,15224,1604,0.93,"","",U,"REVEAL_APPX","table S3","1497 vs 1604; 8% more events than the coronary-death / ischaemic-stroke version (1,483): used to size the 10-Q wording sensitivity","rate ratio")

# period-specific and component evidence (used ONLY by the component route)
for id,nm,y1,y2 in [("T01","major coronary events",0.84,0.78),("T02","coronary revascularization",0.88,0.75),("T03","stroke",0.96,0.77)]:
    add(id,"CTT 2010 meta-analysis","statin vs control",f"{nm}: year 0-1 then year 1-2","rate ratio per mmol/L by period","statin trials",2,"","",y1,"","","rate ratio per mmol/L (year 0-1)","ratio","observation",I,"CTT_2010","webfigure 1",f"year 1-2 value {y2}; via inherited notebook and sponsor slide 91")
for id,nm,y1,y2 in [("T04","coronary revascularization",2.6,1.7),("T05","major coronary events",2.1,1.6),("T06","stroke",0.7,0.7)]:
    add(id,"CTT 2010 meta-analysis","control",f"{nm}: control annual rate year 1 then year 2",nm,"statin trials",2,"","",y1,"","","annual event rate (year 1)","% per year","observation",I,"CTT_2010","webfigure 1",f"year 2 value {y2}; natural-history decline, not a drug effect")
add("T07","REVEAL","anacetrapib vs placebo","urgent vs routine coronary revascularization","rate ratios","ASCVD",4.1,15224,550,0.80,"","","rate ratio (urgent)","ratio","observation",U,"REVEAL_APPX","table S3","urgent 440 vs 550 (0.80); routine 703 vs 728 (0.97): the drug prevents urgent procedures more than planned ones")
add("T08","FOURIER","evolocumab vs placebo","first year vs later (landmark)","hazard ratios, first year / beyond: primary 0.88/0.81; key secondary 0.84/0.75; MI 0.80/0.65; stroke 0.83/0.76; coronary revascularization 0.84/0.72 (urgent 0.84/0.63, elective 0.86/0.81); CTTC composite 0.87/0.78","stable ASCVD",2.2,"","",0.87,"","","interval HR, CTTC composite, year 1","ratio","observation",U,"FOURIER_APPX","table S1","beyond year one 0.78: the effect grows with time on treatment")
add("T11","FOURIER","placebo","Kaplan-Meier landmarks","primary 6.0 / 10.7 / 14.6% and key secondary 3.7 / 6.8 / 9.9% at years 1 / 2 / 3","stable ASCVD",3,13780,"",0.617,"","","hard share at year 1 (3.7 / 6.0)","ratio","derivation",U,"FOURIER_NEJM","figure 1","share rises to 0.636 at year 2 and 0.678 at year 3: about +0.03 per year; denominators are the 5-point primary")
add("T12","FOURIER","evolocumab vs placebo","coronary revascularization by urgency","any 759 vs 965 (0.78); urgent 403 vs 547 (0.73); elective 420 vs 504 (0.83)","stable ASCVD",2.2,13780,965,0.78,"","","hazard ratio (any)","ratio","observation",U,"FOURIER_NEJM","table 2","urgent procedures respond more than elective ones")
CTT_WEB = {"Year 0-1": [(0.84,0.76,0.92,2.1),(0.88,0.80,0.97,2.6),(0.96,0.82,1.12,0.7)], "Year 1-2": [(0.78,0.70,0.86,1.6),(0.75,0.67,0.84,1.7),(0.77,0.66,0.91,0.7)],
           "Year 2-3": [(0.67,0.59,0.75,1.8),(0.72,0.64,0.81,1.7),(0.83,0.70,0.98,0.8)], "Year 3-4": [(0.71,0.63,0.81,1.8),(0.64,0.56,0.73,1.8),(0.79,0.66,0.95,0.8)],
           "Year 4-5": [(0.79,0.69,0.89,1.8),(0.70,0.61,0.80,2.0),(0.87,0.70,1.06,0.8)], "Year 5+": [(0.71,0.59,0.85,2.1),(0.73,0.60,0.89,1.8),(0.82,0.61,1.11,0.8)]}
k = 0
for period, vals in CTT_WEB.items():
    for nm, (rr, lo, hi, ctl) in zip(["major coronary event", "coronary revascularization", "stroke"], vals):
        k += 1
        add(f"W{k:02d}","CTT 2010 meta-analysis","statin vs control",f"{nm}: {period}","rate ratio per 1 mmol/L LDL-C reduction, by year since randomization","26 statin trials","","","",rr,lo,hi,"rate ratio per mmol/L","ratio","observation",U,"CTT_2010_LANCET","web appendix, webfigure 1",f"control-arm rate {ctl}% per year")
add("T09","FOURIER","placebo","component rates","CV death 0.8, MI 2.1, stroke 0.9, coronary revascularization 3.2 per 100 PY","stable ASCVD",2.2,13780,"",3.4,"","","incidence rate (MACE-3)","per 100 person-years","observation",I,"FOURIER_NEJM","label table 3 via inherited notebook","MACE-5 5.2 per 100 PY")
add("T10","VESALIUS-CV","placebo","MACE-3 Kaplan-Meier landmarks","1.6, 3.2, 5.1, 6.7, 8.0% at years 1-5","no prior MI/stroke",5,6128,"",8.0,"","","KM cumulative incidence at 5 y","%","graphical_extraction",I,"VESALIUS_NEJM","label curve via inherited notebook","roughly linear accrual of hard events")
# natural history of procedures
add("N01","CORONOR","registry","coronary revascularization","elective revascularization rate; 11.8% any revascularization over 5 years","stable CAD",5,"","",1.8,"","","incidence rate","% per year","observation",I,"CORONOR","abstract","procedures continue beyond year one")
add("N02","REACH","registry","hard MACE","4.7% in year 1 then about 3.5 points per year","prior MI",4,"","",4.7,"","","cumulative incidence year 1","%","observation",I,"REACH","results","mild front-loading of hard events")
add("N03","FAME 2","medical therapy arm","urgent revascularization","16.3% by 2 years, 21.1% by 5 years","FFR-positive stable CAD",5,"","",16.3,"","","cumulative incidence at 2 y","%","observation",I,"FAME2","results","strong front-loading in a selected population; not transferable as a rate")
# sponsor's own cross-trial table (Investor Day slide 95): annualized placebo rates, 4-point / 3-point
for k,(t,fu,r4,r3) in enumerate([("CLEAR Outcomes (secondary prevention)",3.4,4.60,3.20),("SOUL",4.1,3.90,3.35),("SELECT",3.33,3.68,2.41),("FOURIER",2.2,5.14,3.36),("ODYSSEY OUTCOMES",2.8,5.57,3.74),("Average of the five",3.2,4.58,3.21),("BROADWAY",1.0,5.20,2.50)]):
    add(f"S{k+1:02d}",t,"placebo","sponsor-calculated MACE-4 / MACE-3 rates","4-point CTT-style composite (3-point plus total coronary revascularization) and 3-point composite","as trial",fu,"","",r4,"","","annualized rate, MACE-4","% per year","sponsor_disclosure",U,"NAMS_InvestorDay_deck","slide 95",f"MACE-3 rate {r3}% per year -> hard share {r3/r4:.2f}; sponsor's internal calculation")
add("X01","FOURIER-OLE","evolocumab vs placebo (extension)","primary","CV death, MI, stroke, unstable angina, coronary revascularization","FOURIER participants followed further",5.0,"","",0.85,0.75,0.96,"hazard ratio","ratio","observation",W,"FOURIER_OLE","abstract","median 5.0 further years; CV death, MI or stroke lower by 20%; the benefit kept growing with time on treatment")
add("X02","SOUL","oral semaglutide vs placebo","MACE-3","CV death, MI, stroke","type 2 diabetes with ASCVD or CKD",4.1,4825,668,0.86,0.77,0.96,"hazard ratio","ratio","observation",W,"SOUL_NEJM","abstract","579 vs 668; rates only (not an LDL mechanism)")
add("X03","SELECT","semaglutide vs placebo","MACE-3","CV death, MI, stroke","overweight with ASCVD, no diabetes",3.3,8801,701,0.80,0.72,0.90,"hazard ratio","ratio","observation",W,"SELECT_NEJM","abstract","569 vs 701; rates only (not an LDL mechanism)")
# memo placebo-rate comparators
for id,(t,rate,match) in enumerate([("BROADWAY",5.13,4.44),("FOURIER",5.24,3.30),("REDUCE-IT",4.5,4.03),("ACCELERATE",5.49,3.64),("IMPROVE-IT",6.08,3.47),("STRENGTH",3.47,2.62),("REVEAL",2.89,2.46),("CLEAR Outcomes",3.93,2.12)]):
    add(f"M{id+1:02d}",t,"placebo","memo MACE comparator","memo's primary-composite placebo rate","see baseline_comparison.csv","","","",rate,"","","incidence rate","first events per 100 placebo person-years","derivation",M,"MEMO","p.5 table",f"memo baseline-match score {match} of 5 (analyst judgment); definitions differ by trial")
add("M09","5-comparator blend","placebo","memo MACE comparator","blended adjusted placebo rate year 1 then year 2","FOURIER, STRENGTH, SPIRE-2, ACCELERATE, BROADWAY",2,"","",4.9,"","","incidence rate year 1","per 100 placebo person-years","derivation",M,"MEMO","p.9",f"year 2 value 3.9 -> ratio 0.80; digitized curves, not reproducible exactly")
# derived hard-event shares: people with a first hard event / people with a first broader-composite event (placebo arm)
for id,t,fu,d3,d4,src,note in [("H01","CLEAR Outcomes",3.4,663,927,"CLEAR_NEJM","total coronary revascularization; CV death and any stroke in the numerator; 30% primary prevention"),
                           ("H02","VESALIUS-CV",4.6,443,907,"VESALIUS_NEJM","ischemia-driven ARTERIAL revascularization; no prior MI/stroke"),
                           ("H03","FOURIER",2.2,1013,1512,"FOURIER_NEJM","denominator is the 4-point CTTC composite; numerator has CV death and any stroke -> an UPPER bound for PREVAIL's wording"),
                           ("H04","REVEAL",4.1,1483,2214,"REVEAL_NEJM","exact hard wording; older, statin-only era"),
                           ("H05","BROADWAY",1.0,22,44,"BROADWAY_NEJM_APPX","appendix table S7 (protocol wording); exact-wording first-trigger floor is 19/43 = 0.44 (B14); sponsor slide 95 gives 2.50/5.20 = 0.48")]:
    add(id,t,"placebo","hard share D3/D4","people with a first hard event / people with a first broader-composite event","as trial",fu,d4,d3,round(d3/d4,3),"","","count ratio","ratio","derivation","derived",src,"from the two composite rows",note)

with open(os.path.join(HERE, "evidence_ledger.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(COLS + ["as_of"]); [w.writerow(r + [AS_OF]) for r in L]
with open(os.path.join(HERE, "sources.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["source_key", "link_or_file"]); [w.writerow([k, v]) for k, v in SRC.items()]

# ----------------------------------------------------------------------------- editable assumptions
A = [  # name, value, low, high, units, category, basis, used_by, note
 ("as_of_date","2026-12-01","","","date","scope","project decision","all","pre-readout cutoff; later information excluded"),
 ("n_randomized",9541,9000,9541,"people","design_disclosed","ledger P01","calendar; simulator",""),
 ("alloc_treated",0.5,0.5,0.5,"fraction","design_disclosed","ledger P02","everything","1:1 -> information is D/4"),
 ("interim_p4_two_sided",0.01,0.001,0.05,"probability","design_disclosed","ledger P12","decision rules","value disclosed; two-sidedness is a modeling choice"),
 ("interim_p3_two_sided",0.05,0.01,0.10,"probability","design_modeled","ledger P13 (undisclosed)","decision rules","sponsor decision we cannot see; biggest design unknown at interim"),
 ("final_alpha_two_sided",0.05,0.01,0.05,"probability","design_modeled","convention; ledger P14","decision rules","policy F05: overall alpha, final boundary recalibrated for the interim look"),
 ("final_p_strict_two_sided",0.01,0.01,0.05,"probability","design_modeled","ledger P14","decision rules","policy F01: nominal p<0.01 at final"),
 ("d4_interim",1200,1100,1300,"first events","design_modeled","ledger P09, P10","matched-count comparison","approximate sponsor statement"),
 ("final_over_interim",1.275,1.25,1.30,"ratio","design_modeled","ledger P11","matched-count comparison","-> about 1,530 final events"),
 ("hard_share_y1",0.47,0.44,0.62,"share D3/D4","natural_history","ledger H05, B14, S07","top-down counts","share of first MACE-4 events matched by a hard event among people followed ONE year (BROADWAY); 0.62 = comparator-like alternative"),
 ("hard_share_slope_per_year",0.025,0.0,0.05,"share per extra year of follow-up","natural_history","ledger T11, W01-W18","top-down counts","procedures are front-loaded, hard events keep coming (FOURIER share rose about 0.03 per year)"),
 ("score_corr_34",0.70,0.50,0.90,"correlation","natural_history","estimated in nb03 from simulated histories","top-down joint probabilities","correlation of MACE-3 and MACE-4 log-rank scores at one look"),
 ("true_effect_corr_34",0.80,0.50,0.95,"correlation","efficacy","judgment","top-down joint probabilities","how closely the two true log-HRs move together across possible worlds"),
 ("enroll_start","2022-03","","","year-month","calendar","ledger P03","calendar",""),
 ("enroll_months",27,26,28,"months","calendar","ledger P03","calendar","March 2022 to May 2024"),
 ("enroll_shape","back-loaded","","","flat | back-loaded | front-loaded","calendar","median follow-up ~3.5 y at Dec 2026 (P16)","calendar","back-loaded reproduces the disclosed median"),
 ("interim_cutoff","2026-12-15","","","date","calendar","ledger P17","calendar","data cutoff, not the announcement"),
 ("final_cutoff","2027-12-15","","","date","calendar","ledger P17","calendar","one year after interim"),
 ("exit_cum_4p5y",0.10,0.05,0.15,"probability","calendar","memo p.7","calendar; top-down","loss to follow-up plus non-endpoint death over 4.5 y, both arms"),
 ("blinded_y1_pooled_risk",0.044,0.040,0.049,"probability","natural_history","ledger P20","anchor in routes 2 and 3","POOLED arms; sponsor chart, Investor Day slide 94"),
 ("late_rate_multiplier",0.80,0.65,1.00,"ratio","natural_history","ledger M09, T04-T06","top-down counts","composite hazard after year 1 relative to year 1"),
 ("rate_basis","pooled_anchor","","","pooled_anchor | placebo_rate","natural_history","project decision","top-down counts","alternative uses placebo_rate_per100py below"),
 ("placebo_rate_per100py",4.0,3.7,4.3,"first events per 100 placebo PY","natural_history","ledger P21","alternative rate basis","memo design back-solve for the ORIGINAL endpoint; kept editable, not the default"),
 ("h_chd_death",0.55,0.40,0.75,"per 100 placebo PY, year 1, before anchoring","natural_history","ledger B09, T09","component route","only the MIX matters; level is re-anchored to the blinded risk"),
 ("h_nonfatal_mi",1.35,1.0,1.8,"per 100 placebo PY, year 1, before anchoring","natural_history","ledger B10, T09","component route",""),
 ("h_isch_stroke",0.60,0.45,0.85,"per 100 placebo PY, year 1, before anchoring","natural_history","ledger B11, T09","component route",""),
 ("h_urgent_revasc",1.71,1.2,2.4,"per 100 placebo PY, year 1, before anchoring","natural_history","calibrated in nb03 to ledger H05 and P23","component route","first URGENT procedures not triggered by an MI"),
 ("h_other_revasc",1.18,0.6,1.9,"per 100 placebo PY, year 1, before anchoring","natural_history","calibrated in nb03 to ledger H05 and P23","component route","elective / other coronary procedures"),
 ("late_mult_chd_death",1.00,0.9,1.2,"ratio","natural_history","judgment; CLARIFY-like flat","component route","hazard after year 1 / year 1"),
 ("late_mult_mi",0.85,0.7,1.0,"ratio","natural_history","ledger T05","component route",""),
 ("late_mult_stroke",1.00,0.9,1.1,"ratio","natural_history","ledger T06","component route",""),
 ("late_mult_urgent_revasc",0.75,0.55,1.0,"ratio","natural_history","ledger T04","component route",""),
 ("late_mult_other_revasc",0.60,0.40,1.0,"ratio","natural_history","ledger T04, N03","component route","front-loaded procedures"),
 ("h_other_death",1.40,1.0,2.0,"per 100 PY","natural_history","judgment","component route","non-CHD death; ends follow-up; not an endpoint"),
 ("h_loss",0.90,0.3,1.5,"per 100 PY","natural_history","judgment","component route","withdrawal / loss; independent censoring"),
 ("fatal_stroke_frac",0.10,0.05,0.20,"fraction","natural_history","inherited judgment","component route","ischemic strokes that are fatal"),
 ("same_episode_revasc_frac",0.50,0.3,0.7,"fraction","natural_history","judgment","component route","MIs with a procedure in the same episode; MI is the trigger"),
 ("ldl_baseline_mgdl",103,95,110,"mg/dL","efficacy","sponsor deck via memo","lipid scaling",""),
 ("ldl_pct_lowering",0.24,0.20,0.326,"fraction","efficacy","ledger B17","lipid scaling","CENTRAL: placebo-adjusted LDL-C lowering at ONE YEAR in everyone randomized (BROADWAY)"),
 ("ldl_pct_high",0.326,0.30,0.36,"fraction","efficacy","ledger B13","LDL sensitivity case","day-84 (peak) value: assumes the fading seen by day 365 does not matter for events"),
 ("ldl_pct_low",0.20,0.15,0.24,"fraction","efficacy","judgment: one more step of the day-84 to day-365 fade","LDL sensitivity case","what if lowering keeps fading over 3-4 years of PREVAIL"),
 ("nonhdl_baseline_mgdl",133,125,140,"mg/dL","efficacy","ledger P25","REVEAL scaling","PREVAIL blinded baseline non-HDL-C"),
 ("nonhdl_pct_lowering",0.23,0.19,0.294,"fraction","efficacy","ledger B23","REVEAL scaling","CENTRAL: day-365 value; moves together with the LDL-C case"),
 ("nonhdl_pct_high",0.294,0.28,0.31,"fraction","efficacy","ledger B21","LDL sensitivity case","day-84 value"),
 ("nonhdl_pct_low",0.19,0.15,0.23,"fraction","efficacy","judgment (same proportional fade as LDL-C)","LDL sensitivity case",""),
 ("mgdl_per_mmol",38.67,38.67,38.67,"mg/dL per mmol/L","efficacy","unit conversion","lipid scaling","cholesterol"),
 ("apob_discount",0.72,0.55,1.00,"multiplier on log effect","efficacy","ledger B17, B26: ApoB fell 0.58 as much as LDL-C; statins about 0.80","sensitivity","CETP inhibitors lower ApoB (particle number) less than their LDL-C lowering suggests"),
 ("apob_baseline_mgdl",97,90,100,"mg/dL","efficacy","ledger P25","ApoB-basis sensitivity","PREVAIL blinded baseline ApoB"),
 ("apob_pct_lowering",0.138,0.12,0.189,"fraction","efficacy","ledger B26","ApoB-basis sensitivity","day-365 placebo-adjusted ApoB lowering; day 84 was 18.9%"),
 ("apob_drop_reveal",12,12,12,"mg/dL","efficacy","ledger C01","ApoB-basis sensitivity","anacetrapib lowered ApoB by 12 mg/dL (18%)"),
 ("extra_hard_10q",0.08,0.0,0.15,"fraction of the year-one hard hazard","natural_history","ledger C24 vs C03 (1,604 vs 1,483 events)","endpoint-wording sensitivity","10-Q wording (cardiovascular death, any stroke) adds hard events the drug is assumed not to prevent"),
 ("nonhdl_drop_reveal",17,17,17,"mg/dL","efficacy","ledger C01","REVEAL scaling",""),
 ("maturity_year1",0.50,0.3,1.0,"fraction of mature log effect","efficacy","ledger T01-T03, B03-B04","duration adjustment","year-1 effect relative to later years"),
 ("ldl_drop_fourier",56,50,60,"mg/dL","efficacy","ledger C06","LDL-family scaling",""),
 ("ldl_drop_vesalius",63,55,65,"mg/dL","efficacy","ledger C08","LDL-family scaling","109 vs 45 mg/dL at 48 weeks"),
 ("ldl_drop_clear",29,22,29,"mg/dL","efficacy","ledger C10","LDL-family scaling","at 6 months; time-averaged lower"),
 ("ldl_drop_odyssey",45,40,55,"mg/dL","efficacy","inherited notebook","LDL-family scaling",""),
 ("ldl_drop_improveit",16,15,17,"mg/dL","efficacy","ledger C13","LDL-family scaling",""),
 ("accelerate_lipid_scale",1.0,0.8,1.3,"ratio","efficacy","judgment: similar ApoB lowering","CETP-family scaling","evacetrapib vs obicetrapib atherogenic-particle lowering"),
 ("transport_sd_direct",0.10,0.0,0.20,"log-HR units","efficacy","judgment","top-down","extra uncertainty: 1-year exploratory data applied to 3.5-4.5 y"),
 ("transport_sd_cetp",0.06,0.0,0.15,"log-HR units","efficacy","judgment","top-down","different molecule, assays, population"),
 ("transport_sd_ldl",0.05,0.0,0.15,"log-HR units","efficacy","judgment","top-down","different mechanism and population"),
 ("w_family_direct",0.25,0.0,0.6,"weight","efficacy","judgment","top-down mixture","direct obicetrapib evidence"),
 ("w_family_cetp",0.25,0.0,0.6,"weight","efficacy","judgment","top-down mixture","same-class outcomes trials"),
 ("w_family_ldl",0.50,0.0,1.0,"weight","efficacy","judgment","top-down mixture","LDL-lowering trials scaled to obicetrapib's absolute lowering"),
 ("eff_scalar_mean",0.75,0.50,1.00,"multiplier on CTT log effects","efficacy","calibrated in nb03 D3 to ledger C06, C09, C10, C13, C02","component route","1.0 = the benefit per mmol/L seen in the CTT statin trials; five modern add-on trials delivered 0.5-0.8 of that"),
 ("eff_scalar_sd",0.25,0.15,0.40,"multiplier units","efficacy","judgment: spread of the five calibration trials plus drug-specific uncertainty","component route","uncertainty about that multiplier; 1.0 is one SD above the mean"),
 ("class_failure_prob",0.10,0.0,0.30,"probability","efficacy","judgment from ACCELERATE (C04, C22)","component route","world in which LDL lowering by CETP inhibition gives no benefit"),
 ("w_memo_in_central",0.0,0.0,0.34,"weight","efficacy","project decision","central forecast","share of the central forecast's possible worlds taken from the memo route (0 = evidence routes only)"),
 ("seed",20261201,"","","integer","simulation","project decision","all random draws","change to see Monte Carlo noise"),
 ("n_draws_fast",40000,"","","draws","simulation","teaching default","nb02-nb04","Monte Carlo SE about 0.25 point at a 50% probability"),
 ("n_draws_forecast",400000,"","","draws","simulation","forecast setting","nb03-nb04","Monte Carlo SE about 0.08 point"),
 ("n_trials_fast",300,"","","simulated trials","simulation","teaching default","nb03","patient-level; Monte Carlo SE about 2.9 points"),
 ("n_trials_forecast",2000,"","","simulated trials","simulation","forecast setting","nb03","patient-level; Monte Carlo SE about 1.1 points; under a minute"),
]
with open(os.path.join(HERE, "assumptions.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["name","value","low","high","units","category","basis","used_by","note"]); w.writerows(A)

# ----------------------------------------------------------------------------- baseline comparison (memo p.5 plus sponsor deck)
B_COLS = ["trial","n","enrol_years","drug","median_followup_y","age","female_pct","ldl_mgdl","diabetes_pct","secondary_prev_pct","high_intensity_statin_pct","prior_mi_pct","recent_acs","era","memo_match_0to5","verification"]
B = [
 ["PREVAIL",9541,"2022-24","obicetrapib","",65,31,103,45,100,70,"","no (>3 months)","2020s","","memo + sponsor deck"],
 ["BROADWAY",2530,"2021-24","obicetrapib",1.0,65.4,33.7,98.2,37.9,89,70.1,"","no","2020s",4.44,"memo"],
 ["FOURIER",27564,"2013-16","evolocumab",2.2,62.5,24.6,92,36.6,100,69.3,81,"no (>4 weeks)","2010s",3.30,"memo"],
 ["REDUCE-IT",8179,"2011-16","icosapent ethyl",4.9,64,28.8,75,58.5,70.7,"",45.2,"no","2010s",4.03,"memo"],
 ["ACCELERATE",12092,"2012-15","evacetrapib",2.2,64.9,23,81,68,100,"","","one third","2010s",3.64,"memo; LDL and diabetes recalled"],
 ["IMPROVE-IT",18144,"2005-10","ezetimibe",6.0,63.6,24.3,94,27,100,"","","all","2000s",3.47,"memo; LDL and diabetes recalled"],
 ["STRENGTH",13078,"2014-20","omega-3 CA",3.5,62.5,34.9,75,70,56,"","","no","2010s",2.62,"memo"],
 ["REVEAL",30449,"2011-13","anacetrapib",4.1,67,16.1,61,37.2,100,100,"","no","2010s",2.46,"memo"],
 ["CLEAR Outcomes",13970,"2016-22","bempedoic acid",3.4,65.5,48.2,139,45.6,70,0,"","no","2020s",2.12,"memo"],
 ["VESALIUS-CV",12257,"2019-21","evolocumab",4.6,66,43,115,60,"","",0,"no","2020s","","fetched + inherited"],
 ["ODYSSEY OUTCOMES",18924,"2012-15","alirocumab",2.8,58,25,87,29,100,89,"","all","2010s","","inherited"],
 ["ORION-4",16124,"2018-21","inclisiran",5.0,70,"",96,23,100,53,"","no","2020s","","inherited (design paper)"],
]
with open(os.path.join(HERE, "baseline_comparison.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(B_COLS); w.writerows(B)
# ----------------------------------------------------------------------------- choices: value, source, purpose, reason, alternative
# One row per modeling choice.  Notebooks show these with pl.show_choices("<section>") so that every section carries its own
# "which value, from which trial, for what, why, and what else could we have used" table, with a link to the source.
AV = {row[0]: row[1] for row in A}                      # assumption name -> value
LV = {row[0]: row for row in L}                         # ledger id -> row
def hr(id): r = LV[id]; return f"{float(r[9]):.2f} ({float(r[10]):.2f}–{float(r[11]):.2f})"
CH = []
def ch(section, quantity, value, source, key, used_for, why, alternative):
    CH.append([section, quantity, str(value), source, SRC.get(key, ""), used_for, why, alternative])

# --- notebook 03, part A: design
ch("3A","Interim threshold for the primary endpoint (MACE-4)","p < 0.01","NewAmsterdam, Investor Day and conferences (ledger P12)","NAMS_InvestorDay_deck","Interim Z cutoff 2.576","The only numerical stopping threshold the sponsor has stated.","Whether it is one- or two-sided is not stated; two-sided is the conservative reading. Notebook 04 section 4 varies it.")
ch("3A","Interim hurdle for hard MACE-3","p < 0.05 (modeled)","Sponsor says MACE-3 must also be significant, at a different, undisclosed threshold (ledger P13)","NAMS_Stifel_2026-11","Second condition for an early stop","0.05 is the conventional level and the least demanding value a regulator would call significant.","0.01 and 0.10 are run in notebook 04 section 4; it is the biggest design unknown at the interim.")
ch("3A","Final-analysis rule","F05: overall two-sided 0.05; F01: p < 0.01","Sponsor wording is ambiguous (ledger P14)","NAMS_10Q_Q3_2026","Final Z cutoff (about 1.97 or 2.576)","Both readings are defensible, so both are reported everywhere.","A naive 1.96 at final with no adjustment is shown in the false-positive check to demonstrate why it is wrong.")
ch("3A","Events at the interim, for matched comparisons",f"{AV['d4_interim']:,} first MACE-4 events; final {AV['final_over_interim']}x","Sponsor statements (ledger P09-P11, P26)","NAMS_InvestorDay_deck","Putting all three routes on the same counts","Lets us see differences caused by effects alone.","Each route's own projected count is also shown ('own counts').")
ch("3A","Data cutoffs",f"interim {AV['interim_cutoff']}, final {AV['final_cutoff']}","Sponsor timeline: interim trigger Q4 2026, completion end of 2027 (ledger P17)","NAMS_10Q_Q3_2026","Follow-up of every enrollment cohort at each look","Dates, not event targets, are what the sponsor has guided.","Event-driven timing would move the dates; the count sensitivity in notebook 04 covers the consequence.")
ch("3A","Amended primary endpoint","CHD death, nonfatal MI, ischemic stroke, ANY coronary revascularization","Investor Day slide 87; pooled BROADWAY+BROOKLYN paper uses the same wording","NAMS_InvestorDay_deck","Which events count as MACE-4","This is the definition the trial will be judged on.","The Q3 10-Q describes 'cardiovascular death' and 'stroke'; that wording is tested in notebook 04 section 4. The original urgent-only definition is also shown.")
# --- part B: memo
ch("3B","Memo's treatment-effect worlds","HR 0.80 / 0.86 / 0.93 / 1.00 at the interim","Comparative memo (project file stats.pdf), pp. 12-17","MEMO","Route 1 effects","Reproduces the memo before judging it.","Weights 20/40/25/15% were added by the inherited notebook; they are judgment, not memo content.")
ch("3B","Memo's event counts","1,114 interim / 1,592 final MACE-4; 834 / 1,194 MACE-3","Comparative memo, pp. 15-17 (back-solved from 90% power for HR 0.85)","MEMO","Route 1 counts","These are the memo's own numbers.","Sponsor-consistent counts (1,200 and 25-30% more) and a BROADWAY-like hard share are applied in the correction steps.")
ch("3B","Memo's MACE-3 cases","HR 1.00 (hard outcomes lag) or 0.88 (BROADWAY-like), 50/50","Comparative memo, p. 17","MEMO","Route 1 MACE-3 effect","The memo gives two cases and no weights.","Equal weights are a placeholder; the evidence routes replace this with data.")
# --- part C: top-down effects
ch("3C-effects","Obicetrapib, direct MACE-4 evidence",f"HR {hr('B02')} at one year","Pooled BROADWAY + BROOKLYN, JACC 2025, table 2","POOLED_JACC","'Direct' evidence family for MACE-4","Same drug, same endpoint wording as PREVAIL's amended endpoint.",f"BROADWAY alone: {hr('B16')} (ledger B16). Sponsor deck: {hr('B01')}. Leave-one-out row in C5.")
ch("3C-effects","Obicetrapib, direct MACE-3 evidence",f"risk ratio {hr('B08')}","BROADWAY NEJM appendix, table S7: 44/1685 vs 22/843","BROADWAY_NEJM_APPX","'Direct' evidence family for MACE-3","The only published hard-event counts for obicetrapib.","Management quoted 'about 0.95' at conferences; version 1 used that. The counts give exactly 1.00.")
ch("3C-effects","REVEAL (anacetrapib), MACE-4-like and MACE-3-like",f"{hr('C02')} and {hr('C03')}","REVEAL, NEJM 2017, table 2","REVEAL_NEJM","'Same class' family","The only CETP inhibitor outcomes trial that ran long enough (4.1 years) and lowered atherogenic lipids.","Primary composite 0.91 has no stroke (ledger C01), so it is not used.")
ch("3C-effects","ACCELERATE (evacetrapib)",f"MACE-5 {hr('C04')}; MACE-3 {hr('C22')}","ACCELERATE, NEJM 2017","ACCELERATE_NEJM","'Same class' family: the failure case","A CETP inhibitor with similar LDL-C lowering that showed nothing in 26 months. Leaving it out would flatter the forecast.","Version 1 used the 5-point primary for MACE-3 as well; the paper reports the hard composite directly.")
ch("3C-effects","FOURIER (evolocumab), 4-point composite",f"{hr('C06')}","FOURIER, NEJM 2017, table 2 (CTTC composite)","FOURIER_NEJM","'LDL lowering' family, MACE-4","Four components that match PREVAIL's amended endpoint.",f"The 5-point primary {hr('C23')} adds unstable angina; version 1 used it by mistake.")
ch("3C-effects","Other LDL-lowering trials",f"VESALIUS {hr('C09')} / {hr('C08')}; CLEAR {hr('C10')} / {hr('C11')}; IMPROVE-IT {hr('C13')} / {hr('C14')}; ODYSSEY {hr('C12')} (MACE-3 only); CTT {hr('C19')} per mmol/L","Each trial's primary paper","VESALIUS_NEJM","'LDL lowering' family","Different drugs, same pathway: fewer LDL particles. Several trials stop any single one from dominating.","Each is left out in turn in C5. REDUCE-IT and STRENGTH are not LDL drugs and are excluded.")
ch("3C-effects","How much obicetrapib lowers LDL-C",f"{AV['ldl_pct_lowering']:.0%} (central); also {AV['ldl_pct_low']:.0%} and {AV['ldl_pct_high']:.1%}","BROADWAY NEJM: -32.6% at day 84, -24.0% at day 365, everyone randomized","BROADWAY_NEJM","Scaling every LDL-family trial to obicetrapib's lowering","PREVAIL counts events over 3-4 years in everyone randomized, so the one-year all-patients value is closer to what the arteries saw than the day-84 peak.","Shown side by side in every headline table: 32.6% (peak holds) and 20% (fade continues).")
ch("3C-effects","How much obicetrapib lowers non-HDL-C",f"{AV['nonhdl_pct_lowering']:.0%} of {AV['nonhdl_baseline_mgdl']} mg/dL = {AV['nonhdl_pct_lowering']*AV['nonhdl_baseline_mgdl']:.0f} mg/dL","BROADWAY NEJM (day 365); PREVAIL baseline from Investor Day slide 93","BROADWAY_NEJM","Scaling REVEAL (which lowered non-HDL-C by 17 mg/dL)","REVEAL's LDL-C assay was unreliable at low levels; non-HDL-C is the like-for-like measure its investigators used.","ApoB: obicetrapib about -13 mg/dL at one year vs anacetrapib -12 mg/dL, i.e. a scale near 1. Run as 'ApoB basis' in C5.")
ch("3C-effects","Effect builds up with time",f"year one delivers {AV['maturity_year1']:.0%} of the mature effect","CTT 2010 web appendix: 0.88 per mmol/L in year 0-1 vs 0.72-0.77 later; FOURIER appendix S1: 0.87 then 0.78","CTT_2010_LANCET","Adjusting each trial's HR for its length versus PREVAIL's 3.5 / 4.5 years","Short trials understate, long trials overstate, what a 3.5-year look will show.","The direct one-year obicetrapib HR is NOT matured in the central case (it would become very strong); 'direct evidence matures' is a variant in C5.")
ch("3C-effects","Weights of the three evidence families",f"direct {AV['w_family_direct']:.0%} / same class {AV['w_family_cetp']:.0%} / LDL lowering {AV['w_family_ldl']:.0%}","Judgment","","Mixing the three family forecasts","Direct data are on-target but short and exploratory; class data are mature but another molecule; LDL trials are many and precise but another mechanism.","Weights are swept from 0 to 0.5 in notebook 04 section 5.")
# --- part C: counts
ch("3C-counts","Blinded one-year MACE-4 risk in PREVAIL",f"{AV['blinded_y1_pooled_risk']:.1%} of all participants","Investor Day slide 94 (blinded Kaplan-Meier, both arms pooled)","NAMS_InvestorDay_deck","Anchor for the event rate in routes 2 and 3","The only PREVAIL outcome number in public. It is a pooled risk, so the placebo rate is solved jointly with the assumed effect.","Memo read 4.55% from an earlier chart. Memo's 3.7-4.3 per 100 placebo person-years is a back-solved rate for the ORIGINAL endpoint: kept as an alternative rate basis.")
ch("3C-counts","Event rate after year one",f"{AV['late_rate_multiplier']:.2f} x the year-one hazard","Q3 2026 10-Q: year-1-to-year-2 rate lower than expected; CTT control arms 4.8% then 3.6-3.9% per year","NAMS_10Q_Q3_2026","Events after each cohort's first year","Both the sponsor's blinded data and older trials show a drop after year one.","0.65 to 1.00 in notebook 04 section 5.")
ch("3C-counts","Hard-event share among people followed one year",f"{AV['hard_share_y1']:.2f}","BROADWAY: 22 hard vs 44 MACE-4 events on placebo (appendix S7); exact-wording first triggers 19/43 (JACC supplement); sponsor slide 95: 2.50 / 5.20","BROADWAY_NEJM_APPX","MACE-3 events = MACE-4 events x share, cohort by cohort","BROADWAY is the same drug, era, background therapy and endpoint wording as PREVAIL.","Older trials give 0.62-0.72 (FOURIER, REVEAL, CLEAR; sponsor's five-trial average 0.70). Starting at 0.62 is a sensitivity in notebook 04.")
ch("3C-counts","How the hard share grows with follow-up",f"+{AV['hard_share_slope_per_year']} per extra year","FOURIER Kaplan-Meier: 0.62, 0.64, 0.68 at years 1, 2, 3; CTT control arms: procedures 2.6% then 1.7% per year, coronary events 2.1% then 1.6-1.8%","FOURIER_NEJM","Share for cohorts followed longer than one year","Procedures cluster early; deaths, MIs and strokes keep coming.","0 (share stays at its year-one value) to 0.05 in notebook 04.")
ch("3C-counts","People leaving without an event",f"{AV['exit_cum_4p5y']:.0%} over 4.5 years","Memo p. 7 (planning assumption)","MEMO","Shrinks the risk set","Small and the same in both arms.","5% to 15%.")
# --- part D: natural history
ch("3D-hazards","Mix of hard events on placebo (year one)",f"CHD death {AV['h_chd_death']} : MI {AV['h_nonfatal_mi']} : ischemic stroke {AV['h_isch_stroke']} per 100 person-years","BROADWAY placebo components (5, 11, 5 events of 844) and FOURIER placebo rates","BROADWAY_NEJM","Relative size of the three hard components","Only the MIX matters: the overall level is rescaled to the blinded anchor.","Each can be edited in data/assumptions.csv; ranges are listed there.")
ch("3D-hazards","Urgent and other coronary procedures",f"{AV['h_urgent_revasc']} and {AV['h_other_revasc']} per 100 person-years before anchoring","Calibrated (section D2) to two facts: hard share 0.47 at one year (BROADWAY) and the sponsor's statement that counting all procedures adds 20-24% more events","NAMS_InvestorDay_deck","Procedure hazards","These two numbers are not published anywhere; they are solved so the model reproduces two things that are.","Version 1 used 1.50 and 1.90, which implied 36% more events from the endpoint change: too many elective procedures.")
ch("3D-hazards","Hazards after year one",f"MI x{AV['late_mult_mi']}, urgent procedures x{AV['late_mult_urgent_revasc']}, other procedures x{AV['late_mult_other_revasc']}, death and stroke x1.0","CTT 2010 web appendix, control arms by year","CTT_2010_LANCET","Shape of each component's rate over time","Procedures fall most after year one; deaths and strokes do not.","Procedure-timing experiment in D5 moves procedures earlier or later.")
ch("3D-effects","Effect per mmol/L of LDL-C lowering, by year","Coronary events 0.84 / 0.78 / 0.71; stroke 0.96 / 0.77 / 0.83; procedures 0.88 / 0.75 / 0.69 (year 1 / year 2 / later)","CTT 2010 web appendix, webfigure 1 (26 statin trials)","CTT_2010_LANCET","Treatment effect on each component in each period","The largest data set that reports effects by component AND by year.","Version 1 took the years after two from a sponsor slide; these are the published values. 'Later' is the event-weighted average of years 2-3, 3-4, 4-5, 5+.")
ch("3D-effects","Death vs MI, urgent vs other procedures","multipliers 0.81 / 1.10 and 1.30 / 0.55 on the group's log effect","CTT 2010 (coronary death 0.80, nonfatal MI 0.74, any 0.76); FOURIER (urgent 0.73, elective 0.83); REVEAL (urgent 0.80, routine 0.97)","FOURIER_NEJM","Splitting CTT's three groups into PREVAIL's five components","Deaths respond less than MIs, and urgent procedures more than planned ones, in every trial that reports them.","'Elective procedures respond half as much' is a variant in D7.")
ch("3D-effects","LDL-C lowering in mmol/L",f"{AV['ldl_baseline_mgdl']} mg/dL x {AV['ldl_pct_lowering']:.0%} = {AV['ldl_baseline_mgdl']*AV['ldl_pct_lowering']/38.67:.2f} mmol/L","PREVAIL baseline (Investor Day slide 93); BROADWAY day-365 lowering","NAMS_InvestorDay_deck","Converts CTT's per-mmol effects to obicetrapib","Same reasoning as the top-down route.",f"{AV['ldl_pct_high']:.1%} gives {AV['ldl_baseline_mgdl']*AV['ldl_pct_high']/38.67:.2f} mmol/L and {AV['ldl_pct_low']:.0%} gives {AV['ldl_baseline_mgdl']*AV['ldl_pct_low']/38.67:.2f}.")
ch("3D-effects","Benefit per mmol/L, relative to the CTT statin trials",f"x{AV['eff_scalar_mean']} on average (SD {AV['eff_scalar_sd']}); {AV['class_failure_prob']:.0%} chance of no benefit at all","Calibration table in D3: FOURIER, VESALIUS-CV, CLEAR Outcomes, IMPROVE-IT and REVEAL delivered 0.5-0.8 of the CTT prediction on their broad composites","FOURIER_NEJM","How strong the treatment effect is, and how uncertain","A held-out test showed the raw CTT line over-predicts every modern add-on trial; 0.75 puts all five inside their published intervals. ACCELERATE (no benefit) is why a chance of outright failure is kept.",f"1.0 (statin-like, the usual textbook assumption) and {AV['eff_scalar_mean']*AV['apob_discount']:.2f} (with the ApoB discount) are run in D7 and notebook 04. Version 1 used 0.85 by judgment.")
# --- notebook 04
ch("4-central","Which routes make up the central forecast","Top-down 50% and component 50%; memo 0%","Project decision","","Headline numbers","Two independent evidence routes that agree are better than either alone. The memo's worlds and weights are not derived from data.","Set w_memo_in_central to 0.34 in data/assumptions.csv to give the memo a one-third share; section 2 prints that version.")
ch("4-central","LDL-C lowering cases shown side by side",f"{AV['ldl_pct_low']:.0%} / {AV['ldl_pct_lowering']:.0%} (central) / {AV['ldl_pct_high']:.1%}","BROADWAY NEJM, day 365 and day 84","BROADWAY_NEJM","Every headline table","You asked for LDL lowering to be carried as several values, not one.","-")
ch("4-rules","MACE-3 hurdle range","0.01 to 0.10","Undisclosed; sponsor says it differs from the MACE-4 threshold","NAMS_Stifel_2026-11","Section 4","Covers a strict regulator-style hurdle and a lenient supportive one.","-")
ch("4-rules","A stricter rule from a real trial","3 standard errors on the primary endpoint (Haybittle-Peto)","ORION-4 protocol and analysis plan","ORION4_DESIGN","Section 4: what if PREVAIL's committee were this strict?","Shows how unusual p < 0.01 is as an early-stopping bar.","-")
ch("4-rules","10-Q endpoint wording",f"+{AV['extra_hard_10q']:.0%} hard events that the drug does not prevent","REVEAL appendix table S3: 1,604 events for CV death / MI / any stroke vs 1,483 for coronary death / MI / ischaemic stroke","REVEAL_APPX","Section 4: wording sensitivity","Non-coronary cardiovascular deaths and haemorrhagic strokes are not prevented by LDL lowering, so they dilute the effect.","-")
ch("4-contrary","Strongest contrary evidence","ACCELERATE: HR 1.01 and 0.97 with similar ApoB lowering","ACCELERATE, NEJM 2017","ACCELERATE_NEJM","Section 7: contrary scenario","Same class, similar lipid change, 12,092 people, no benefit.","Counter-argument: 26 months may be too short (REVEAL's benefit appeared after year two).")
ch("4-contrary","Second contrary fact","BROADWAY MACE-3: 2.6% vs 2.6%","BROADWAY NEJM appendix, table S7","BROADWAY_NEJM_APPX","Section 7: 'hard events lag' scenario","The one-year obicetrapib signal came entirely from procedures.","Counter-argument: only 66 hard events; the interval 0.60-1.66 includes the LDL-trial values.")
ch("4-contrary","Favorable evidence held out of the central case","After month 6 the pooled HR was 0.60 (0.37-0.99); FOURIER-OLE: benefit kept growing over 5 further years","Pooled JACC paper; FOURIER-OLE, Circulation 2022","FOURIER_OLE","Section 7: favorable scenario","A post-hoc landmark analysis and an open-label extension: suggestive, not confirmatory.","-")
with open(os.path.join(HERE, "choices.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["section","quantity","value","source","link","used_for","why","alternative"]); w.writerows(CH)

print(f"ledger rows: {len(L)}  choices: {len(CH)}  assumptions: {len(A)}  baseline rows: {len(B)}  sources: {len(SRC)}")
