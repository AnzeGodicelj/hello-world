"""prevail_lib.py - shared, documented model functions for the PREVAIL project.

Every calculation here is first taught with visible arithmetic in the notebooks:
    log-rank table ............ notebook 02, lesson 2      boundaries / two looks .... notebook 02, lessons 9-10
    D/4 information, power .... notebook 02, lessons 6-8   top-down transport ........ notebook 03, part B
    calendar and counts ....... notebook 03, part B        patient histories ......... notebook 03, part C
Conventions used everywhere
    * treated = 1 for obicetrapib, 0 for placebo.
    * score U = Expected - Observed treated events, so POSITIVE U, Z and theta mean treatment BENEFIT.
    * theta = -log(HR).  HR < 1 means theta > 0.
    * time since randomization is in YEARS unless a name ends in _month(s).
"""
from __future__ import annotations
import os, math, json
from types import SimpleNamespace
import numpy as np
import pandas as pd
from scipy.stats import norm, multivariate_normal
from scipy.optimize import brentq

LIB_VERSION = "1.1.0"
ROOT = os.path.dirname(os.path.abspath(__file__))
COL = dict(violet="#40306D", teal="#217E82", slate="#637389", gold="#A77730", lavender="#7864A0", grid="#E1E5EB", ink="#263345")
ARM_COL = {"Placebo": COL["slate"], "Treatment": COL["violet"]}          # stable visual roles
EP_COL = {"MACE-4": COL["violet"], "MACE-3": COL["teal"]}
ROUTE_COL = {"Memo": COL["gold"], "Top-down": COL["teal"], "Component": COL["violet"]}


# =============================================================================== files and style
def data_path(name): return os.path.join(ROOT, "data", name)
def out_path(name):
    os.makedirs(os.path.join(ROOT, "outputs", "figures"), exist_ok=True)
    return os.path.join(ROOT, "outputs", name)

def load_assumptions(path=None, **overrides):
    """Read data/assumptions.csv into an object A so that A.d4_interim is a number.

    overrides: name=value pairs applied after reading (the plain-Python way to test an edit).
    A.table keeps the full table (units, range, basis, used_by) for display."""
    t = pd.read_csv(path or data_path("assumptions.csv"), keep_default_na=False)
    vals = {}
    for name, v in zip(t["name"], t["value"]):
        try: vals[name] = float(v) if not float(v).is_integer() or "." in str(v) else int(float(v))
        except ValueError: vals[name] = v
    for k, v in overrides.items():
        if k not in vals: raise KeyError(f"unknown assumption '{k}'")
        vals[k] = v
    A = SimpleNamespace(**vals); A.table = t.set_index("name")
    return A

def load_ledger(): return pd.read_csv(data_path("evidence_ledger.csv"), keep_default_na=False).set_index("id")
def led(ledger, id, field="estimate"):
    v = ledger.loc[id, field]
    return float(v) if field in ("estimate", "ci_low", "ci_high", "followup_years", "events", "denominator_n") and v != "" else v

def set_style():
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.figsize": (8.6, 4.2), "figure.dpi": 110, "savefig.dpi": 160, "axes.spines.top": False,
        "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlesize": 11,
        "axes.labelcolor": COL["ink"], "axes.edgecolor": "#B7C0CC", "grid.color": COL["grid"], "grid.linewidth": 0.7,
        "axes.grid": True, "axes.axisbelow": True, "font.size": 10, "legend.frameon": False,
        "axes.prop_cycle": plt.cycler(color=[COL["violet"], COL["teal"], COL["gold"], COL["slate"], COL["lavender"]])})

def footnote(fig, text):
    """Small source note BELOW the figure (never on top of the axis label)."""
    fig.text(0.01, -0.02, text, fontsize=7.5, color=COL["slate"], ha="left", va="top")

def savefig(fig, name):
    p = out_path(os.path.join("figures", name)); fig.savefig(p, bbox_inches="tight"); return p


# =============================================================================== log-rank, small and visible
def risk_set_table(patients):
    """Row-by-row log-rank table.

    patients : DataFrame with columns  id (label), arm ('Placebo'/'Treatment'), month (last observed), event (True/False)
    returns  : one row per distinct EVENT month with
        at_risk_ids, n_at_risk, treated_at_risk, events, treated_events (O), treated_share p,
        expected (E = events * p), E_minus_O, variance (hypergeometric; equals p(1-p) for a single event),
        and running totals.  Units: 'events'.  Censoring months produce no row; they only shrink later risk sets."""
    rows, cum_u, cum_v = [], 0.0, 0.0
    for m in sorted(patients.loc[patients["event"], "month"].unique()):
        at_risk = patients[patients["month"] >= m]                 # still observed and event-free JUST BEFORE month m
        n = len(at_risk); n_t = int((at_risk["arm"] == "Treatment").sum())
        here = patients[(patients["month"] == m) & patients["event"]]
        d = len(here); o_t = int((here["arm"] == "Treatment").sum())
        p = n_t / n
        e_t = d * p
        var = d * p * (1 - p) * ((n - d) / (n - 1) if n > 1 else 0.0)   # tie correction (n-d)/(n-1) is 1 when d = 1
        cum_u += e_t - o_t; cum_v += var
        rows.append(dict(month=m, at_risk_ids=", ".join(at_risk["id"]), n_at_risk=n, treated_at_risk=n_t, events=d,
                         treated_events=o_t, treated_share=p, expected=e_t, E_minus_O=e_t - o_t, variance=var,
                         running_score=cum_u, running_variance=cum_v))
    return pd.DataFrame(rows)

def logrank_from_table(tbl):
    """Return (U, V, Z) from a risk_set_table.  Z = U / sqrt(V); positive favors treatment."""
    u, v = float(tbl["E_minus_O"].sum()), float(tbl["variance"].sum())
    return u, v, (u / math.sqrt(v) if v > 0 else float("nan"))

def logrank_fast(time, event, treated):
    """Vectorized log-rank for continuous times (no ties).  Inputs are 1-D arrays of equal length N.

    time    : observed follow-up (any unit)          event : True where the follow-up ended in an event
    treated : 1/0 arm flag                          returns (U, V, Z, D) with U = E - O for the treated arm."""
    order = np.argsort(time, kind="stable")
    tr = np.asarray(treated, dtype=float)[order]; ev = np.asarray(event, dtype=bool)[order]
    n_at_risk = len(tr) - np.arange(len(tr))                       # everyone not yet removed, including this person
    treated_at_risk = tr.sum() - np.cumsum(tr) + tr
    p = (treated_at_risk / n_at_risk)[ev]
    u = float(np.sum(p - tr[ev])); v = float(np.sum(p * (1 - p)))
    return u, v, (u / math.sqrt(v) if v > 0 else float("nan")), int(ev.sum())


# =============================================================================== Normal-approximation design maths
def z_two_sided(p):
    """Favorable-side cutoff for a two-sided p-value threshold p:  z = Phi^-1(1 - p/2).  p=0.05 -> 1.96."""
    return float(norm.isf(p / 2))
def se_log_hr(events, alloc=0.5):
    """SE of log HR ~ 1/sqrt(information), information = events * alloc * (1-alloc).  1:1 -> 2/sqrt(events)."""
    return 1.0 / math.sqrt(events * alloc * (1 - alloc))
def critical_hr(events, z, alloc=0.5):
    """Largest OBSERVED HR that still reaches Z >= z."""
    return math.exp(-z * se_log_hr(events, alloc))
def power_fixed_hr(true_hr, events, z, alloc=0.5):
    """P(Z >= z) when the TRUE cumulative HR is true_hr.  Mean of Z is theta*sqrt(information); its SD is 1."""
    return float(norm.sf(z - (-math.log(true_hr)) / se_log_hr(events, alloc)))
def schoenfeld_events(hr, power, alpha_two_sided, alloc=0.5):
    """Events needed so that P(Z >= z_alpha) = power at true HR (Schoenfeld 1983)."""
    return (z_two_sided(alpha_two_sided) + norm.ppf(power)) ** 2 / (alloc * (1 - alloc) * math.log(hr) ** 2)


# =============================================================================== two looks at one endpoint
def bvn_upper(a, b, rho):
    """P(Z1 > a and Z2 > b) for standard Normals with correlation rho."""
    return float(multivariate_normal.cdf([-a, -b], mean=[0, 0], cov=[[1, rho], [rho, 1]]))
def p_ever_cross(z1, z2, info_frac):
    """Null probability of crossing at look 1 OR look 2 (favorable side).  corr(Z1,Z2) = sqrt(information fraction)."""
    return float(norm.sf(z1) + norm.sf(z2) - bvn_upper(z1, z2, math.sqrt(info_frac)))
def final_boundary(z1, info_frac, alpha_one_sided=0.025):
    """Final cutoff z2 that makes p_ever_cross = alpha_one_sided after an interim cutoff z1."""
    if norm.sf(z1) >= alpha_one_sided: return float("inf")
    return float(brentq(lambda z: p_ever_cross(z1, z, info_frac) - alpha_one_sided, 0.0, 8.0))
def spend_obf(t, alpha_one_sided=0.025):
    """Lan-DeMets O'Brien-Fleming-type cumulative favorable-side alpha spent at information fraction t."""
    return float(2 * norm.sf(norm.isf(alpha_one_sided / 2) / math.sqrt(t)))
def spend_pocock(t, alpha_one_sided=0.025):
    """Lan-DeMets Pocock-type cumulative favorable-side alpha spent at information fraction t."""
    return float(alpha_one_sided * math.log(1 + (math.e - 1) * t))

def make_policy(A, final="F05", d4=None, name=None, z3_ia=None, z4_ia=None):
    """Bundle the decision rule.  final: 'F05' recalibrated overall 0.05 | 'F01' nominal 0.01 | 'naive' 1.96.

    d4 = (interim events, final events) sets the information fraction used to recalibrate F05."""
    d4 = d4 or (A.d4_interim, A.d4_interim * A.final_over_interim)
    z4 = z_two_sided(A.interim_p4_two_sided) if z4_ia is None else z4_ia
    z3 = z_two_sided(A.interim_p3_two_sided) if z3_ia is None else z3_ia
    t = d4[0] / d4[1]
    zf = {"F05": final_boundary(z4, t, A.final_alpha_two_sided / 2), "F01": z_two_sided(A.final_p_strict_two_sided),
          "naive": z_two_sided(A.final_alpha_two_sided)}[final]
    return dict(name=name or final, z4_ia=z4, z3_ia=z3, z4_final=zf, info_frac=t, final=final)


# =============================================================================== two endpoints x two looks
def z_from_noise(eps, th4, th3, d4, d3, rho):
    """Build correlated Z statistics from standard Normal noise.

    eps  : array (n, 4) of independent N(0,1) draws - reuse the SAME eps across methods for paired comparisons.
    th4  : (theta at interim, theta at final) for MACE-4; each a scalar or array (n,).  theta = -log cumulative HR.
    th3  : same for MACE-3.            d4, d3 : (events at interim, events at final); scalars or arrays.
    rho  : correlation between the MACE-4 and MACE-3 score noise at the same look.
    returns dict of arrays Z4_ia, Z4_fin, Z3_ia, Z3_fin.
    Structure: score U = theta * I + noise with variance I (I = events/4); the final score re-uses the interim noise and
    adds an independent increment with variance I_final - I_interim.  That gives corr(Z_ia, Z_fin) = sqrt(I_ia/I_fin)."""
    r = math.sqrt(1 - rho ** 2)
    e4a, e3a = eps[:, 0], rho * eps[:, 0] + r * eps[:, 1]
    e4b, e3b = eps[:, 2], rho * eps[:, 2] + r * eps[:, 3]
    out = {}
    for tag, th, d, ea, eb in (("Z4", th4, d4, e4a, e4b), ("Z3", th3, d3, e3a, e3b)):
        i1, i2 = np.asarray(d[0]) / 4.0, np.asarray(d[1]) / 4.0
        u1 = np.asarray(th[0]) * i1 + np.sqrt(i1) * ea
        u2 = np.asarray(th[1]) * i2 + np.sqrt(i1) * ea + np.sqrt(np.maximum(i2 - i1, 0)) * eb
        out[tag + "_ia"], out[tag + "_fin"] = u1 / np.sqrt(i1), u2 / np.sqrt(i2)
    return out

def evaluate(Z, pol, weights=None):
    """Turn simulated Z statistics into every reported probability, keeping numerators and denominators visible.

    Rule A: the trial stops early only if BOTH endpoints cross (sponsor's stated requirement).
    Rule B: hypothetical policy in which MACE-4 alone decides the interim."""
    w = np.ones(len(Z["Z4_ia"])) if weights is None else np.asarray(weights, float)
    m = lambda mask: float(np.sum(w * mask) / np.sum(w))
    c4, c3 = Z["Z4_ia"] >= pol["z4_ia"], Z["Z3_ia"] >= pol["z3_ia"]
    full4 = Z["Z4_fin"] >= pol["z4_final"]
    stop_a, cont_a, cont_b = c4 & c3, ~(c4 & c3), ~c4
    r = {"M4 crosses at interim": m(c4), "M3 crosses at interim": m(c3), "Both cross at interim (stop, rule A)": m(stop_a),
         "M4 crosses, M3 misses": m(c4 & ~c3), "M3 crosses, M4 misses": m(c3 & ~c4), "Neither crosses": m(~c4 & ~c3),
         "Full M4 crossing if all data collected": m(full4), "Full M3 crossing (1.96) if all data collected": m(Z["Z3_fin"] >= 1.959964),
         "Continue (rule A)": m(cont_a), "First win at full (rule A)": m(cont_a & full4),
         "Win at either look (rule A)": m(stop_a | (cont_a & full4)),
         "Continue (rule B)": m(cont_b), "First win at full (rule B)": m(cont_b & full4),
         "Win at either look (rule B)": m(c4 | (cont_b & full4))}
    r["Full win given continued (rule A)"] = r["First win at full (rule A)"] / r["Continue (rule A)"] if r["Continue (rule A)"] > 0 else float("nan")
    r["Full win given continued (rule B)"] = r["First win at full (rule B)"] / r["Continue (rule B)"] if r["Continue (rule B)"] > 0 else float("nan")
    return r


# =============================================================================== top-down route: effects
def maturity(T, m1):
    """Event-weighted average effect maturity over T years of follow-up.

    Year 1 delivers a fraction m1 of the mature log effect; later years deliver all of it.  With roughly even event
    accrual the average is (m1*1 + 1*(T-1))/T for T >= 1, and m1 for T <= 1."""
    return m1 if T <= 1 else (m1 + (T - 1)) / T

# which ledger rows inform which endpoint, by evidence family.  grade: exact | close | proxy (see notebook 03).
TOPDOWN_SOURCES = {
 "MACE-4": [("B02", "direct", "exact wording; 1 y; exploratory"), ("C02", "cetp", "close"), ("C04", "cetp", "close (5-point)"),
            ("C06", "ldl", "close (any stroke)"), ("C09", "ldl", "close (arterial revasc.)"), ("C10", "ldl", "close (CV death)"),
            ("C13", "ldl", "close (5-point)"), ("C19", "ldl", "close (meta-analysis)")],
 "MACE-3": [("B08", "direct", "close (CV death, any stroke)"), ("C03", "cetp", "close"), ("C22", "cetp", "close (CV death, any stroke)"),
            ("C07", "ldl", "close (CV death)"), ("C08", "ldl", "exact wording"), ("C11", "ldl", "close (CV death)"),
            ("C12", "ldl", "close (+unstable angina)"), ("C14", "ldl", "close (CV death)")]}

def _lipid_scale(A, sid, apob=False):
    drop = A.ldl_baseline_mgdl * A.ldl_pct_lowering                    # obicetrapib absolute LDL-C lowering, mg/dL
    k = A.apob_discount if apob else 1.0
    ref = {"C06": A.ldl_drop_fourier, "C07": A.ldl_drop_fourier, "C08": A.ldl_drop_vesalius, "C09": A.ldl_drop_vesalius,
           "C10": A.ldl_drop_clear, "C11": A.ldl_drop_clear, "C12": A.ldl_drop_odyssey, "C13": A.ldl_drop_improveit,
           "C14": A.ldl_drop_improveit, "C19": A.mgdl_per_mmol}
    if sid in ref: return k * drop / ref[sid]
    if sid in ("C02", "C03"):                                           # REVEAL: scale by non-HDL-C lowering (mg/dL) ...
        if apob: return A.apob_baseline_mgdl * A.apob_pct_lowering / A.apob_drop_reveal   # ... or by ApoB lowering (mg/dL)
        return A.nonhdl_baseline_mgdl * A.nonhdl_pct_lowering / A.nonhdl_drop_reveal
    if sid in ("C04", "C22"): return A.accelerate_lipid_scale           # ACCELERATE: similar ApoB lowering -> scale about 1
    return 1.0                                                          # direct obicetrapib evidence: no lipid scaling

def transport_table(ledger, A, endpoint, look_years, variant="central"):
    """One row per source: reported effect -> effect transported to PREVAIL at a look with median follow-up look_years.

    Steps (all on the log scale):  log HR  ->  x lipid scale  ->  x maturity(PREVAIL look)/maturity(source follow-up)
    SE is multiplied by the same exponent; a family-specific transport SD is then added in quadrature.
    variant: 'central' | 'unscaled' (exponent 1 for every source) | 'weaker' (transport SDs doubled) | 'apob'
             (LDL-family lipid scale x A.apob_discount; REVEAL scaled by ApoB instead of non-HDL-C) |
             'drop:<id>' (leave one source out) | 'direct_matures' (the one-year obicetrapib HR is matured like the others)."""
    rows = []
    for sid, fam, grade in TOPDOWN_SOURCES[endpoint]:
        if variant == f"drop:{sid}": continue
        hr, lo, hi, T = (led(ledger, sid, f) for f in ("estimate", "ci_low", "ci_high", "followup_years"))
        se = (math.log(hi) - math.log(lo)) / (2 * 1.959964)            # a 95% interval spans +/- 1.96 SE on the log scale
        scale = _lipid_scale(A, sid, apob=(variant == "apob"))
        mat = maturity(look_years, A.maturity_year1) / maturity(T, A.maturity_year1)
        if fam == "direct" and variant != "direct_matures": mat = 1.0     # central: the one-year HR is applied as reported
        expo = 1.0 if variant == "unscaled" else scale * mat
        tsd = {"direct": A.transport_sd_direct, "cetp": A.transport_sd_cetp, "ldl": A.transport_sd_ldl}[fam] * (2 if variant == "weaker" else 1)
        rows.append(dict(id=sid, trial=ledger.loc[sid, "trial"], family=fam, grade=grade, reported_hr=hr, log_hr=math.log(hr),
                         se=se, lipid_scale=scale, maturity_ratio=mat, exponent=expo, mean=math.log(hr) * expo,
                         se_scaled=se * expo, transport_sd=tsd, transported_hr=math.exp(math.log(hr) * expo)))
    return pd.DataFrame(rows)

def pool_family(t):
    """Random-effects (DerSimonian-Laird) pooling inside one family.  Returns (mean, predictive SD, tau, SE of mean).

    Weights are 1/variance of each transported estimate (sampling error only).  If the sources disagree by more than
    their own error bars, tau > 0.  The predictive SD describes ONE NEW setting (PREVAIL):
        predictive variance = (SE of the pooled mean)^2 + tau^2 + (transport SD)^2
    The transport SD is the family-level judgment about translating these trials to obicetrapib in PREVAIL.  It is
    shared by every source in the family, so it does NOT shrink when more sources are added."""
    m, v = t["mean"].to_numpy(), t["se_scaled"].to_numpy() ** 2
    w = 1 / v; mbar = np.sum(w * m) / np.sum(w)
    tau2 = 0.0
    if len(m) > 1:
        q = np.sum(w * (m - mbar) ** 2); c = np.sum(w) - np.sum(w ** 2) / np.sum(w)
        tau2 = max(0.0, (q - (len(m) - 1)) / c)
    ws = 1 / (v + tau2); mstar = np.sum(ws * m) / np.sum(ws); se_mean = math.sqrt(1 / np.sum(ws))
    tsd = float(t["transport_sd"].iloc[0])
    return float(mstar), float(math.sqrt(se_mean ** 2 + tau2 + tsd ** 2)), float(math.sqrt(tau2)), float(se_mean)

def topdown_families(ledger, A, look_years=(3.5, 4.5), variant="central"):
    """Family-level predictive Normal (mean, sd of log HR) for each endpoint and look.  Returns a tidy DataFrame."""
    rows = []
    for ep in ("MACE-4", "MACE-3"):
        for look, T in zip(("interim", "final"), look_years):
            t = transport_table(ledger, A, ep, T, variant)
            for fam in ("direct", "cetp", "ldl"):
                sub = t[t.family == fam]
                if len(sub) == 0: continue
                m, sd, tau, sem = pool_family(sub)
                rows.append(dict(endpoint=ep, look=look, family=fam, mean=m, sd=sd, tau=tau, se_mean=sem, hr=math.exp(m), k=len(sub)))
    return pd.DataFrame(rows)

def draw_topdown(fam, A, n, rng, weights=None):
    """Draw n possible worlds.  Each world picks ONE family (by weight) and one 'strength' per endpoint.

    Within a world the interim and final effects move together (same strength draw); the two endpoints' strengths are
    correlated with A.true_effect_corr_34.  Returns th4=(ia, fin), th3=(ia, fin) as theta = -log HR, and the family index."""
    names = ["direct", "cetp", "ldl"]
    w = np.array(weights if weights is not None else [A.w_family_direct, A.w_family_cetp, A.w_family_ldl], float); w = w / w.sum()
    # A family with no source left for either endpoint (leave-one-out cases) gets weight zero; the others are renormalized.
    present = np.array([all(len(fam[(fam.endpoint == ep) & (fam.family == f)]) > 0 for ep in ("MACE-4", "MACE-3")) for f in names])
    w = np.where(present, w, 0.0); w = w / w.sum()
    pick = rng.choice(3, size=n, p=w)
    u4 = rng.standard_normal(n); u3 = A.true_effect_corr_34 * u4 + math.sqrt(1 - A.true_effect_corr_34 ** 2) * rng.standard_normal(n)
    def get(ep, look, col):
        sel = lambda f: fam[(fam.endpoint == ep) & (fam.look == look) & (fam.family == f)][col]
        return np.array([sel(f).iloc[0] if len(sel(f)) else 0.0 for f in names])
    th = {}
    for ep, u in (("MACE-4", u4), ("MACE-3", u3)):
        th[ep] = tuple(-(get(ep, look, "mean")[pick] + get(ep, look, "sd")[pick] * u) for look in ("interim", "final"))
    return th["MACE-4"], th["MACE-3"], pick


# =============================================================================== calendar
def years_since_start(date, A):
    d, s = pd.Timestamp(date), pd.Timestamp(A.enroll_start + "-01")
    return (d - s).days / 365.25

def enrollment(A, shape=None):
    """People entering in each enrollment month (float array, sums to A.n_randomized).

    'back-loaded': 9,000 on a linear ramp from 0.35x to 1.65x the average over the first months, then the last 541 in
    the final month (matches: 9,000th patient April 2024, 9,541 by end of May 2024).  'flat' and 'front-loaded' are tests."""
    shape = shape or A.enroll_shape; k = int(A.enroll_months); n = A.n_randomized
    if shape == "flat": return np.full(k, n / k)
    ramp = np.linspace(0.35, 1.65, k - 1); w = np.r_[ramp / ramp.sum() * 9000, n - 9000]
    w = w * n / w.sum()
    return w if shape == "back-loaded" else w[::-1].copy()

def _subcohorts(A, shape=None, per_month=4):
    """Split each month's entrants into sub-cohorts.  Returns (entry time in years, people)."""
    e = enrollment(A, shape); k = len(e)
    t = (np.repeat(np.arange(k), per_month) + (np.tile(np.arange(per_month), k) + 0.5) / per_month) / 12.0
    return t, np.repeat(e / per_month, per_month)

def followup_stats(A, date, shape=None):
    """Minimum, median and mean potential follow-up (years) at a calendar date, ignoring events and dropout."""
    t, w = _subcohorts(A, shape, 30); f = years_since_start(date, A) - t
    o = np.argsort(f); cw = np.cumsum(w[o]) / w.sum()
    return dict(minimum=float(f.min()), median=float(f[o][np.searchsorted(cw, 0.5)]), mean=float(np.sum(f * w) / w.sum()))

def hard_share_at(followup_years, A):
    """Share of first MACE-4 events that are matched by a hard (MACE-3) event, for people followed `followup_years`.

    share = A.hard_share_y1 during year one, then rises by A.hard_share_slope_per_year for each further year of follow-up
    (procedures are front-loaded, hard events keep coming).  Capped at 0.90.  Works on a number or an array."""
    extra_years = np.maximum(np.asarray(followup_years, dtype=float) - 1.0, 0.0)
    return np.minimum(A.hard_share_y1 + A.hard_share_slope_per_year * extra_years, 0.90)

def topdown_counts(A, hr=0.87, dates=None, shape=None, late_mult=None, rate_basis=None):
    """Composite-level event counts with NO component model.  Returns a dict (see the last lines).

    Step 1  hazard.  Placebo first-MACE-4 hazard is h1 in year one and h1 x late_mult afterwards; the treated arm's hazard
            is the placebo hazard x hr.  People also leave (loss or non-endpoint death) at a constant rate.
    Step 2  anchor.  rate_basis 'pooled_anchor': solve h1 so that the POOLED (both arms) one-year risk equals the blinded
            anchor.  rate_basis 'placebo_rate': h1 = A.placebo_rate_per100py / 100, no anchoring.
    Step 3  calendar.  Each enrollment sub-cohort has its own follow-up at each data cutoff; add up its expected events.
    Step 4  hard events.  D3 of each sub-cohort = its D4 x hard_share_at(its follow-up).  No component hazards are used."""
    dates = dates or (A.interim_cutoff, A.final_cutoff)
    late = A.late_rate_multiplier if late_mult is None else late_mult
    exit_rate = -math.log(1 - A.exit_cum_4p5y) / 4.5                      # per year, both arms

    def risk_by(followup, h1, arm_hr):
        """Chance of a first MACE-4 event within `followup` years (cumulative incidence with people leaving)."""
        early = h1 * arm_hr                                               # hazard in year one
        later = h1 * arm_hr * late                                        # hazard after year one
        t1 = np.minimum(followup, 1.0)                                    # time spent in year one
        t2 = np.maximum(followup - 1.0, 0.0)                              # time spent after year one
        still_in_at_1y = np.exp(-(early + exit_rate) * t1)
        events_year1 = early / (early + exit_rate) * (1 - still_in_at_1y)
        events_later = still_in_at_1y * later / (later + exit_rate) * (1 - np.exp(-(later + exit_rate) * t2))
        return events_year1 + events_later

    def pooled_one_year_risk(h1):
        return 0.5 * (risk_by(1.0, h1, 1.0) + risk_by(1.0, h1, hr))

    basis = rate_basis or A.rate_basis
    if basis == "placebo_rate":
        h1 = A.placebo_rate_per100py / 100
    else:
        h1 = brentq(lambda h: pooled_one_year_risk(h) - A.blinded_y1_pooled_risk, 1e-4, 0.5)

    entry_time, people = _subcohorts(A, shape)                            # entry (years after first patient), cohort size
    d4_list, d3_list = [], []
    for date in dates:
        followup = np.maximum(years_since_start(date, A) - entry_time, 0.0)
        d4_by_cohort = people / 2 * (risk_by(followup, h1, 1.0) + risk_by(followup, h1, hr))
        d4_list.append(float(d4_by_cohort.sum()))
        d3_list.append(float(np.sum(d4_by_cohort * hard_share_at(followup, A))))
    return dict(D4=tuple(d4_list), D3=tuple(d3_list), hard_share=tuple(d3 / d4 for d3, d4 in zip(d3_list, d4_list)),
                h1_placebo=h1, placebo_y1_risk=float(risk_by(1.0, h1, 1.0)), pooled_y1_risk=float(pooled_one_year_risk(h1)))


# =============================================================================== component route (people and events)
COMPONENTS = ["CHD death", "Nonfatal MI", "Ischemic stroke", "Urgent coronary revasc.", "Other coronary revasc.", "Other death", "Lost to follow-up"]
COMP_COL = [COL["violet"], COL["lavender"], COL["teal"], COL["gold"], "#C9B48A", COL["slate"], "#B7C0CC"]
MACE4_IDX, MACE3_IDX = [0, 1, 2, 3, 4], [0, 1, 2]
N_BINS, BIN_W = 16, 0.5                                  # sixteen half-year bins = 8 years of follow-up
# Rate ratio per 1 mmol/L of LDL-C lowering, from the CTT 2010 web appendix (Webfigure 1), by period since randomization:
#   year 0-1, year 1-2, and year 2 onward (event-weighted average of the published years 2-3, 3-4, 4-5 and 5+).
CTT_OBSERVED = {"major coronary event": [0.84, 0.78, 0.71],              # coronary death or nonfatal MI
                "stroke":               [0.96, 0.77, 0.83],
                "coronary revascularization": [0.88, 0.75, 0.69]}
# The by-year figure does not split coronary events into death vs MI, or procedures into urgent vs elective.
# Each component therefore gets the log-effect of its GROUP times a multiplier:
#   death vs MI     : from CTT's own overall rows (coronary death 0.80, nonfatal MI 0.74, any major coronary event 0.76).
#   urgent vs other : a JUDGMENT between FOURIER (urgent 0.73, elective 0.83, any 0.78 -> multipliers 1.27 / 0.75)
#                     and REVEAL (urgent 0.80, routine 0.97 -> about 2.0 / 0.3).
# With PREVAIL's event mix the multipliers of each pair average to about 1, so the group effect is preserved.
CTT_SPLIT = [("major coronary event", 0.81),        # CHD death:   CTT statin-vs-control 0.80 per mmol  -> ln 0.80 / ln 0.76
             ("major coronary event", 1.10),        # nonfatal MI: CTT statin-vs-control 0.74 per mmol  -> ln 0.74 / ln 0.76
             ("stroke", 1.00),                      # ischemic stroke
             ("coronary revascularization", 1.30),  # urgent coronary procedure
             ("coronary revascularization", 0.55)]  # other (elective) coronary procedure
CTT_PER_MMOL = np.array([[CTT_OBSERVED[group][period] ** mult for group, mult in CTT_SPLIT] for period in range(3)])   # (3 periods, 5 components)

def component_params(A, eff_scalar=None, comp_hr=None, anchor=True, delay_bins=0, revasc_mult=1.0, hard_late_boost=1.0, other_r_effect=1.0, fixed_scale=None):
    """Hazards for every component, arm and half-year bin.  Returns dict(h=array (2 arms, 7 components, 16 bins) per YEAR, ...).

    eff_scalar : multiplies every component's log effect (1.0 = CTT per-mmol benefit at obicetrapib's LDL-C lowering,
                 0 = no benefit).  Default A.eff_scalar_mean.
    comp_hr    : optional array (16 bins, 5 components) of treatment HRs that REPLACES the CTT-based table.
    anchor     : rescale the five endpoint hazards (both arms) so the POOLED one-year MACE-4 risk equals the blinded anchor.
    delay_bins : number of initial half-year bins with no treatment effect (1 = no benefit in months 0-6).
    revasc_mult: multiplies both procedure hazards before anchoring (procedure-practice stress test).
    hard_late_boost: multiplies the log effect of the three hard components after year 1 (catch-up hypothesis).
    other_r_effect : multiplies the log effect on 'other' (elective) procedures.
    fixed_scale: use this hazard scale instead of solving for the anchor (keeps hard hazards fixed in stress tests)."""
    s = A.eff_scalar_mean if eff_scalar is None else eff_scalar
    base = np.array([A.h_chd_death, A.h_nonfatal_mi, A.h_isch_stroke, A.h_urgent_revasc * revasc_mult, A.h_other_revasc * revasc_mult]) / 100
    late = np.array([A.late_mult_chd_death, A.late_mult_mi, A.late_mult_stroke, A.late_mult_urgent_revasc, A.late_mult_other_revasc])
    year = np.minimum(np.arange(N_BINS) // 2, 2)                          # period 0 = year one, 1 = year two, 2 = later
    plc = np.where((np.arange(N_BINS) < 2)[:, None], base[None, :], base[None, :] * late[None, :])          # (bins, 5)
    if comp_hr is None:
        mmol = A.ldl_baseline_mgdl * A.ldl_pct_lowering / A.mgdl_per_mmol
        log_hr = np.log(CTT_PER_MMOL[year]) * mmol * s                                                       # (bins, 5)
        log_hr[2:, :3] *= hard_late_boost; log_hr[:, 4] *= other_r_effect
        hr = np.exp(log_hr)
    else:
        hr = np.array(comp_hr, float).copy()
    hr[:delay_bins] = 1.0
    other = np.tile(np.array([A.h_other_death, A.h_loss]) / 100, (N_BINS, 1))
    def build(c):
        h = np.zeros((2, 7, N_BINS))
        h[0, :5] = (plc * c).T; h[1, :5] = (plc * c * hr).T; h[:, 5:] = other.T[None]
        return h
    def pooled_y1(c):
        h = build(c); tot = h.sum(axis=1)[:, :2]; end = h[:, :5].sum(axis=1)[:, :2]
        s0 = np.c_[np.ones(2), np.exp(-tot[:, 0] * BIN_W)]
        return float(np.mean(np.sum(s0 * (1 - np.exp(-tot * BIN_W)) * end / tot, axis=1)))
    c = fixed_scale if fixed_scale is not None else (brentq(lambda c: pooled_y1(c) - A.blinded_y1_pooled_risk, 0.05, 20) if anchor else 1.0)
    return dict(h=build(c), hr=hr, anchor_scale=c, eff_scalar=s, pooled_y1=pooled_y1(c),
                fatal_stroke=A.fatal_stroke_frac, same_episode=A.same_episode_revasc_frac)

def expected_engine(par, A, dates=None, shape=None, steps_per_year=48, extra_hard=0.0):
    """Fast multistate expected-count engine (no random numbers).

    For each arm and each small follow-up step it tracks the fraction still at risk of a FIRST MACE-4 (no hard event, no
    procedure, alive, in follow-up) and of a FIRST MACE-3 (no hard event, alive, in follow-up - a procedure does NOT remove
    someone), then adds enrollment cohorts by calendar date.  Expected log-rank drift uses the modeled risk sets:
        U = sum_t [ d(t) * p(t) - d_T(t) ],  V = sum_t d(t) p(t) (1 - p(t)),  p(t) = treated share at risk.
    Endpoints returned: 'MACE-4' (amended: any coronary procedure), 'MACE-3' (hard events only) and 'MACE-4 urgent-only'
    (the original definition, which ignores elective procedures).
    extra_hard: sensitivity for the 10-Q wording (cardiovascular death, any stroke).  A hazard equal to extra_hard x the
    placebo year-one hard hazard is moved from 'other death' into every endpoint, in BOTH arms and with NO treatment effect.
    Returns {date_label: {endpoint: dict(D, U, V, z_mean, hr_eff, theta, D_placebo, D_treated)}}."""
    dates = dates or (A.interim_cutoff, A.final_cutoff)
    dt = 1.0 / steps_per_year; rep = int(BIN_W * steps_per_year); h = np.repeat(par["h"], rep, axis=2)   # (2, 7, steps)
    te, w = _subcohorts(A, shape, per_month=steps_per_year // 12)
    out = {}
    for d in dates:
        f = np.maximum(years_since_start(d, A) - te, 0.0) / dt                       # follow-up of each sub-cohort, in steps
        nsteps = int(math.ceil(f.max())); j = np.arange(nsteps)
        wt = np.clip(f[:, None] - j[None, :], 0, 1) * (w[:, None] / 2)               # people per arm exposed in step j
        expo = wt.sum(axis=0)
        res = {}
        unmodifiable = extra_hard * par["h"][0, :3, 0].sum()                        # per year; 0 unless testing the 10-Q wording
        for ep, idx in (("MACE-4", MACE4_IDX), ("MACE-3", MACE3_IDX), ("MACE-4 urgent-only", [0, 1, 2, 3])):
            tot = h[:, idx].sum(axis=1)[:, :nsteps] + h[:, 5:].sum(axis=1)[:, :nsteps]   # every way of leaving this risk set
            end = h[:, idx].sum(axis=1)[:, :nsteps] + unmodifiable                      # the ways that count as an event
            s0 = np.exp(-np.c_[np.zeros(2), np.cumsum(tot * dt, axis=1)[:, :-1]])    # at risk at the start of each step
            flow = s0 * (1 - np.exp(-tot * dt)) * end / tot                           # first events per person in each step
            dP, dT = expo * flow[0], expo * flow[1]; nP, nT = expo * s0[0], expo * s0[1]
            p = nT / np.maximum(nT + nP, 1e-300); dd = dP + dT
            U, V = float(np.sum(dd * p - dT)), float(np.sum(dd * p * (1 - p)))
            res[ep] = dict(D=float(dd.sum()), U=U, V=V, z_mean=U / math.sqrt(V), hr_eff=math.exp(-U / V), theta=U / V,
                           D_placebo=float(dP.sum()), D_treated=float(dT.sum()))
        out[str(d)] = res
    return out

def _draw_times(h_arm, E):
    """Invert the cumulative hazard.  h_arm: (7, bins) hazards per year; E: (n, 7) unit exponentials -> event times (n, 7)."""
    edges = np.arange(N_BINS + 1) * BIN_W; T = np.empty_like(E)
    for k in range(h_arm.shape[0]):
        Hc = np.r_[0.0, np.cumsum(h_arm[k] * BIN_W)]
        idx = np.minimum(np.searchsorted(Hc, E[:, k], side="right") - 1, N_BINS - 1)
        with np.errstate(divide="ignore", invalid="ignore"):
            T[:, k] = np.where(h_arm[k][idx] > 0, edges[idx] + (E[:, k] - Hc[idx]) / h_arm[k][idx], np.inf)
    return T

def simulate_trial(par, A, rng, shape=None):
    """Simulate one whole trial of individual histories.  Returns dict of arrays, one entry per participant.

    Each person gets a latent time for each of the 7 component causes (independent given arm).  The history is then read
    with the trial's rules: death (CHD death, fatal stroke, other death) ends everything; loss ends observation.
    keys: treated (0/1), entry (years after first enrollment), T (n, 7) latent times, fatal_stroke, same_episode,
          death (time of death from any cause), loss."""
    n = int(A.n_randomized)
    treated = np.zeros(n, dtype=int); treated[rng.permutation(n)[: n // 2 + n % 2]] = 1
    e = enrollment(A, shape); counts = np.floor(e).astype(int); counts[: n - counts.sum()] += 1
    entry = (np.repeat(np.arange(len(e)), counts) + rng.random(n)) / 12.0; rng.shuffle(entry)
    E = rng.exponential(size=(n, 7)); T = np.empty((n, 7))
    for a in (0, 1): T[treated == a] = _draw_times(par["h"][a], E[treated == a])
    fatal = rng.random(n) < par["fatal_stroke"]; same = rng.random(n) < par["same_episode"]
    death = np.minimum(np.minimum(T[:, 0], np.where(fatal, T[:, 2], np.inf)), T[:, 5])
    return dict(treated=treated, entry=entry, T=T, fatal_stroke=fatal, same_episode=same, death=death, loss=T[:, 6])

def analyze(hist, cutoff_years):
    """Apply a calendar data cutoff to simulated histories and run both log-rank tests on the actual risk sets.

    cutoff_years: years after first enrollment.  Returns dict with D4, D3, Z4, Z3, U/V, one-step HR estimates and the
    per-person first-event times (t4, t3) and flags (e4, e3) so a single patient can be inspected."""
    T = hist["T"]; admin = np.maximum(cutoff_years - hist["entry"], 0.0)
    censor = np.minimum(np.minimum(T[:, 5], T[:, 6]), admin)          # other death, loss, or the data cutoff
    out = {}
    for tag, idx in (("4", MACE4_IDX), ("3", MACE3_IDX)):
        first = T[:, idx].min(axis=1); ev = (first <= censor) & (admin > 0)
        t = np.minimum(first, censor)
        u, v, z, d = logrank_fast(t, ev, hist["treated"])
        out.update({"D" + tag: d, "Z" + tag: z, "U" + tag: u, "V" + tag: v, "HR" + tag: math.exp(-u / v) if v > 0 else float("nan"),
                    "t" + tag: t, "e" + tag: ev, "trigger" + tag: np.where(ev, T[:, idx].argmin(axis=1), -1)})
    return out

def component_curve(A, s_grid=None, dates=None, shape=None, **kw):
    """Engine outputs along a grid of efficacy scalars: for each s -> theta and D for both endpoints and both looks.

    Used to average over uncertain efficacy without re-running the engine for every draw (values are interpolated in s)."""
    s_grid = np.linspace(0.0, 2.4, 41) if s_grid is None else s_grid
    dates = dates or (A.interim_cutoff, A.final_cutoff); rows = []
    extra_hard = kw.pop("extra_hard", 0.0)
    for s in s_grid:
        e = expected_engine(component_params(A, eff_scalar=s, **kw), A, dates, shape, extra_hard=extra_hard)
        r = dict(s=s)
        for lk, d in zip(("ia", "fin"), dates):
            for ep, tg in (("MACE-4", "4"), ("MACE-3", "3")):
                r[f"th{tg}_{lk}"] = e[str(d)][ep]["theta"]; r[f"D{tg}_{lk}"] = e[str(d)][ep]["D"]; r[f"V{tg}_{lk}"] = e[str(d)][ep]["V"]
        rows.append(r)
    return pd.DataFrame(rows)

def draw_eff_scalar(A, n, rng):
    """Uncertain efficacy multiplier: with probability class_failure_prob the drug gives no benefit (s = 0); otherwise
    s ~ Normal(eff_scalar_mean, eff_scalar_sd), truncated at 0."""
    s = np.maximum(rng.normal(A.eff_scalar_mean, A.eff_scalar_sd, n), 0.0)
    s[rng.random(n) < A.class_failure_prob] = 0.0
    return s

def component_draws(curve, s):
    """Interpolate the engine curve at efficacy draws s.  Returns th4, th3, d4, d3 as (interim, final) tuples.

    Events are reported as 4*V (the information actually carried by the modeled risk sets) so that the score variance is
    right even when allocation at risk drifts slightly from 1:1."""
    g = lambda c: np.interp(s, curve["s"], curve[c])
    return (g("th4_ia"), g("th4_fin")), (g("th3_ia"), g("th3_fin")), (4 * g("V4_ia"), 4 * g("V4_fin")), (4 * g("V3_ia"), 4 * g("V3_fin"))


# =============================================================================== memo route
MEMO_M4_WORLDS = [("Strong benefit", 0.20, 0.80, 0.79), ("Memo-like", 0.40, 0.86, 0.85), ("Weak benefit", 0.25, 0.93, 0.92), ("Null", 0.15, 1.00, 1.00)]
MEMO_M3_CASES = [("Memo base: hard outcomes lag", 0.50, 1.00, 0.98), ("Memo best: BROADWAY-like", 0.50, 0.88, 0.86)]
MEMO_COUNTS = dict(D4=(1114, 1592), D3=(834, 1194))      # memo p.15-17: 70% of 1,592; MACE-3 834 at interim (75% of MACE-4)

def draw_memo(n, rng):
    """Draw memo worlds: (label, weight, cumulative HR at interim, cumulative HR at full) rows above.

    The memo gives the HR paths; the WEIGHTS were added by the inherited notebook and are analyst judgment.
    MACE-3 cases are drawn independently of the MACE-4 world, except that a null MACE-4 world is null for MACE-3 too."""
    i4 = rng.choice(len(MEMO_M4_WORLDS), size=n, p=[w[1] for w in MEMO_M4_WORLDS])
    i3 = rng.choice(len(MEMO_M3_CASES), size=n, p=[w[1] for w in MEMO_M3_CASES])
    h4 = np.array([[w[2], w[3]] for w in MEMO_M4_WORLDS])[i4]; h3 = np.array([[w[2], w[3]] for w in MEMO_M3_CASES])[i3]
    h3[i4 == 3] = 1.0
    return (-np.log(h4[:, 0]), -np.log(h4[:, 1])), (-np.log(h3[:, 0]), -np.log(h3[:, 1])), i4


# =============================================================================== scenario store
def save_scenarios(obj, version="v1"):
    p = out_path(f"scenarios_{version}.json")
    with open(p, "w") as f: json.dump(obj, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    return p
def load_scenarios(version="v1"):
    with open(out_path(f"scenarios_{version}.json")) as f: return json.load(f)
def mc_se(p, n): return math.sqrt(max(p * (1 - p), 1e-12) / n)


# =============================================================================== interaction with a plain-Python fallback
def widgets_on():
    """True when ipywidgets can be shown.  Set the environment variable PREVAIL_STATIC=1 to force the static path
    (used for the HTML/PDF exports, where a slider cannot move)."""
    if os.environ.get("PREVAIL_STATIC", "0") == "1": return False
    try:
        import ipywidgets  # noqa: F401
        from IPython import get_ipython
        return get_ipython() is not None
    except Exception:
        return False

def control(fn, **controls):
    """Show an interactive control for fn(**values) when widgets work; otherwise explain the fallback.

    controls: name=widget or name=(min, max, step) or name=[choices], exactly as ipywidgets.interactive accepts.
    The SAME function fn is what the plain-Python cell above each control calls, so both paths give identical output."""
    if not widgets_on():
        print("[static export / no widgets] Interactive control not shown here. "
              "Edit the variables in the cell above and rerun it - it calls the same function.")
        return None
    import ipywidgets
    from IPython.display import display
    w = ipywidgets.interactive(fn, **controls); display(w); return w


# =============================================================================== one call per forecasting route
def route_draws(route, S, A, n, rng):
    """Possible worlds for one route, read from the saved scenario file S (see notebook 03, part E).

    Returns th4, th3 (theta at interim/final per endpoint), native event counts d4, d3, and the score correlation."""
    if route == "Memo":
        th4, th3, _ = draw_memo(n, rng); c = S["memo"]["counts"]
        return th4, th3, tuple(c["D4"]), tuple(c["D3"]), S["memo"]["rho"]
    if route == "Top-down":
        th4, th3, _ = draw_topdown(pd.DataFrame(S["topdown"]["families"]), A, n, rng); c = S["topdown"]["counts"]
        return th4, th3, tuple(c["D4"]), tuple(c["D3"]), S["topdown"]["rho"]
    if route == "Component":
        s = draw_eff_scalar(A, n, rng); th4, th3, d4, d3 = component_draws(pd.DataFrame(S["component"]["curve"]), s)
        return th4, th3, d4, d3, S["component"]["rho"]
    raise ValueError(route)

def forecast(route, S, A, pol, n=None, seed=None, counts=None, rho=None, eps=None):
    """All reported probabilities for one route under one policy.

    counts=None uses the route's own (native) counts; counts=dict(D4=(ia, fin), D3=(ia, fin)) forces matched counts.
    The same seed gives the same worlds and the same noise, so two calls that differ in one input are a PAIRED comparison."""
    n = int(n or A.n_draws_fast); rng = np.random.default_rng(A.seed if seed is None else seed)
    th4, th3, d4, d3, r = route_draws(route, S, A, n, rng)
    if counts is not None: d4, d3 = counts["D4"], counts["D3"]
    eps = rng.standard_normal((n, 4)) if eps is None else eps
    Z = z_from_noise(eps, th4, th3, d4, d3, r if rho is None else rho)
    out = evaluate(Z, pol)
    out["_median_true_HR4_interim"] = float(np.exp(-np.median(th4[0]))); out["_median_true_HR3_interim"] = float(np.exp(-np.median(th3[0])))
    out["_median_true_HR4_final"] = float(np.exp(-np.median(th4[1]))); out["_D4_interim"] = float(np.mean(d4[0])); out["_D4_final"] = float(np.mean(d4[1]))
    out["_D3_interim"] = float(np.mean(d3[0])); out["_D3_final"] = float(np.mean(d3[1])); out["_n"] = n
    return out


# =============================================================================== version 1.1 additions
def with_changes(A, **changes):
    """A copy of the assumptions object with some values changed.  The original is left untouched.
    Example:  A_low = with_changes(A, ldl_pct_lowering=0.20)"""
    A2 = SimpleNamespace(**vars(A))
    for name, value in changes.items():
        if not hasattr(A, name): raise KeyError(f"unknown assumption '{name}'")
        setattr(A2, name, value)
    return A2

def ldl_cases(A):
    """The three LDL-C lowering cases carried through the forecast (BROADWAY, placebo-adjusted, everyone randomized).
    Each case changes LDL-C and non-HDL-C lowering together, because both come from the same visit."""
    return {"20% (fades further)": with_changes(A, ldl_pct_lowering=A.ldl_pct_low, nonhdl_pct_lowering=A.nonhdl_pct_low),
            "24% (one-year value, central)": with_changes(A, ldl_pct_lowering=A.ldl_pct_lowering, nonhdl_pct_lowering=A.nonhdl_pct_lowering),
            "32.6% (day-84 value)": with_changes(A, ldl_pct_lowering=A.ldl_pct_high, nonhdl_pct_lowering=A.nonhdl_pct_high)}
CENTRAL_LDL_CASE = "24% (one-year value, central)"

def cohort_curves(par, arm=0, years=(1, 2, 3, 4, 5), extra_hard=0.0):
    """One group of people all randomized on the same day (no calendar): cumulative chance of a first event by each year.

    Returns a DataFrame indexed by year with columns MACE-4, MACE-3, MACE-4 urgent-only (fractions of people), the
    hard share MACE-3 / MACE-4, and the uplift from counting all procedures instead of urgent ones only."""
    dt = 1.0 / 96; h = np.repeat(par["h"][arm], int(BIN_W / dt), axis=1); out = {}
    for name, idx in (("MACE-4", MACE4_IDX), ("MACE-3", MACE3_IDX), ("MACE-4 urgent-only", [0, 1, 2, 3])):
        end = h[idx].sum(axis=0) + extra_hard * par["h"][0, :3, 0].sum(); tot = h[idx].sum(axis=0) + h[5:].sum(axis=0)
        at_risk = np.exp(-np.r_[0, np.cumsum(tot * dt)[:-1]])
        cum = np.cumsum(at_risk * (1 - np.exp(-tot * dt)) * end / tot)
        out[name] = [float(cum[int(round(y / dt)) - 1]) for y in years]
    t = pd.DataFrame(out, index=pd.Index(years, name="years since randomization"))
    t["hard share (MACE-3 / MACE-4)"] = t["MACE-3"] / t["MACE-4"]
    t["uplift: all procedures vs urgent only"] = t["MACE-4"] / t["MACE-4 urgent-only"]
    return t

def show_choices(section, max_width="1150px"):
    """Display the 'which value, from which trial, used for what, why, and what else we could have used' table for one
    notebook section.  Rows live in data/choices.csv (written by data/build_data.py) so the notebooks never retype them."""
    from IPython.display import HTML, display
    t = pd.read_csv(data_path("choices.csv"), keep_default_na=False)
    t = t[t["section"] == section]
    head = ["What we need", "Value used", "From (trial / document, where)", "Used for", "Why this value", "Alternative, and where it is tested"]
    rows = []
    for _, r in t.iterrows():
        src = f'<a href="{r["link"]}">{r["source"]}</a>' if r["link"].startswith("http") else r["source"]
        rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in (r["quantity"], f"<b>{r['value']}</b>", src, r["used_for"], r["why"], r["alternative"])) + "</tr>")
    html = (f'<table style="font-size:12px; max-width:{max_width}; border-collapse:collapse">'
            '<tr style="background:#F1EDF7">' + "".join(f'<th style="text-align:left; padding:4px 6px">{c}</th>' for c in head) + "</tr>"
            + "".join(rows) + "</table>").replace("<td>", '<td style="vertical-align:top; padding:4px 6px; border-top:1px solid #D6DAE1; text-align:left">')
    display(HTML(html))
    return t

def percent_table(results, rows):
    """Turn {column name: result dict from evaluate()} into a table of percentages for the chosen rows."""
    return pd.DataFrame({name: {row: 100 * res[row] for row in rows} for name, res in results.items()})

# ---- one call per forecast (used by notebooks 03 and 04 so that their cells stay short)
def scenario_view(S, case=None):
    """The part of the scenario file that belongs to one LDL-C case, in the shape route_draws() expects."""
    c = S["cases"][case or S["meta"]["central_case"]]
    return {"memo": S["memo"], "topdown": c["topdown"], "component": c["component"]}

def run_route(route, Sx, A, final="F05", counts=None, rho=None, effects_from=None, eps=None, n=None, seed=None, **policy):
    """All reported probabilities for ONE route ('Memo', 'Top-down' or 'Component').

    Sx      : scenario_view(S) - the saved effect distributions and counts.
    final   : 'F05' (overall 0.05, final boundary recalibrated) or 'F01' (p < 0.01 at the final analysis).
    counts  : None = the route's own counts; or dict(D4=(interim, final), D3=(interim, final)) to force matched counts.
    rho     : score correlation between MACE-3 and MACE-4 (None = the route's own).
    effects_from : take the true-effect worlds from another route (for the 'which assumption explains the gap' table).
    eps     : sampling noise, shape (n, 4).  Passing the SAME eps to two calls makes them a paired comparison.
    policy  : optional z4_ia=..., z3_ia=... to change the interim cutoffs."""
    n = int(n or (len(eps) if eps is not None else A.n_draws_fast))
    rng = np.random.default_rng(A.seed if seed is None else seed)
    th4, th3, d4, d3, r = route_draws(route, Sx, A, n, rng)
    if effects_from is not None:
        th4, th3 = route_draws(effects_from, Sx, A, n, np.random.default_rng(A.seed if seed is None else seed))[:2]
    if counts is not None: d4, d3 = counts["D4"], counts["D3"]
    if eps is None: eps = np.random.default_rng(A.seed + 1).standard_normal((n, 4))
    Z = z_from_noise(eps[:n], th4, th3, d4, d3, r if rho is None else rho)
    mean_counts = (float(np.mean(d4[0])), float(np.mean(d4[1])), float(np.mean(d3[0])), float(np.mean(d3[1])))
    out = evaluate(Z, make_policy(A, final, d4=mean_counts[:2], **policy))
    out["_counts"] = mean_counts; out["_Z"] = Z
    out["_true_hr4_interim"] = np.exp(-np.asarray(th4[0])); out["_true_hr3_interim"] = np.exp(-np.asarray(th3[0]))
    return out

def run_central(Sx, A, final="F05", counts=None, rho=None, eps=None, n=None, **policy):
    """Central forecast: possible worlds from the top-down and component routes in equal numbers (plus the memo route with
    weight A.w_memo_in_central, default 0), POOLED before any division - numerators and denominators are added across
    worlds first, as the four-box lesson in notebook 02 requires."""
    n = int(n or (len(eps) if eps is not None else A.n_draws_fast))
    if eps is None: eps = np.random.default_rng(A.seed + 1).standard_normal((n, 4))
    n_memo = int(round(n * A.w_memo_in_central)); n_each = (n - n_memo) // 2
    parts, start = [], 0
    for route, size in (("Top-down", n_each), ("Component", n_each), ("Memo", n_memo)):
        if size > 0:
            parts.append(run_route(route, Sx, A, final, counts, rho, eps=eps[start:start + size], n=size, **policy)); start += size
    Z = {k: np.concatenate([p["_Z"][k] for p in parts]) for k in parts[0]["_Z"]}
    mean_counts = tuple(float(np.mean([p["_counts"][i] for p in parts[:2]])) for i in range(4))
    out = evaluate(Z, make_policy(A, final, d4=mean_counts[:2], **policy))
    out["_counts"] = mean_counts; out["_Z"] = Z
    out["_true_hr4_interim"] = np.concatenate([p["_true_hr4_interim"] for p in parts]); out["_true_hr3_interim"] = np.concatenate([p["_true_hr3_interim"] for p in parts])
    return out

def build_topdown(ledger, A, variant="central"):
    """Top-down route from scratch for one set of assumptions: evidence families -> median effect -> event counts.
    Returns the dict stored in the scenario file (families table, counts, score correlation)."""
    fam = topdown_families(ledger, A, variant=variant)
    th4 = draw_topdown(fam, A, 20000, np.random.default_rng(A.seed))[0]
    hr_for_counts = float(np.exp(-np.median(th4[0])))                    # the route's own median cumulative HR at interim
    c = topdown_counts(A, hr=hr_for_counts)
    return {"families": fam.to_dict(orient="records"), "counts": {"D4": c["D4"], "D3": c["D3"]}, "rho": float(A.score_corr_34),
            "hr_for_counts": hr_for_counts, "hard_share": c["hard_share"]}

def build_component(A, rho, **engine_options):
    """Component route from scratch for one set of assumptions: engine outputs along a grid of efficacy multipliers."""
    curve = component_curve(A, **engine_options); s0 = A.eff_scalar_mean
    at = lambda col: float(np.interp(s0, curve["s"], curve[col]))
    return {"curve": curve.to_dict(orient="records"), "rho": float(rho),
            "counts_central": {"D4": (at("D4_ia"), at("D4_fin")), "D3": (at("D3_ia"), at("D3_fin"))}}

def quick_forecast(ledger, A, memo, rho_component, final="F05", variant="central", eps=None, n=20000, component_options=None, **policy):
    """Rebuild BOTH evidence routes under edited assumptions and return (central, top-down, component) results.
    Used for one-at-a-time sensitivities: change one assumption with with_changes(A, ...) and call this."""
    Sx = {"memo": memo, "topdown": build_topdown(ledger, A, variant), "component": build_component(A, rho_component, **(component_options or {}))}
    if eps is None: eps = np.random.default_rng(A.seed + 1).standard_normal((n, 4))
    return (run_central(Sx, A, final, eps=eps, n=n, **policy), run_route("Top-down", Sx, A, final, eps=eps, n=n, **policy),
            run_route("Component", Sx, A, final, eps=eps, n=n, **policy))

# ---- short, readable names for the five numbers reported everywhere
HEADLINE_ROWS = {"MACE-4 crosses p<0.01 at the interim": "M4 crosses at interim",
                 "MACE-3 crosses its hurdle at the interim": "M3 crosses at interim",
                 "Both cross at the interim (early-stop criteria met)": "Both cross at interim (stop, rule A)",
                 "Primary win by the full analysis": "Win at either look (rule A)",
                 "Win at final, among trials that continue": "Full win given continued (rule A)"}

def headline_table(results):
    """Table of the five headline probabilities, in percent.  results = {column name: dict returned by run_route/run_central}."""
    return pd.DataFrame({name: {nice: 100 * res[key] for nice, key in HEADLINE_ROWS.items()} for name, res in results.items()})

def procedure_check(A):
    """The two facts the procedure hazards must reproduce (see notebook 03, section D2).

    hard_share_y1 : among placebo patients followed one year, people with a hard event / people with any MACE-4 event.
    uplift        : MACE-4 first events at the interim cutoff counting ALL coronary procedures, divided by the count
                    when only urgent procedures qualify (the original endpoint)."""
    par = component_params(A)
    one_year = cohort_curves(par, arm=0, years=(1,))
    engine = expected_engine(par, A)[str(A.interim_cutoff)]
    return {"hard_share_y1": float(one_year["hard share (MACE-3 / MACE-4)"].iloc[0]),
            "uplift": engine["MACE-4"]["D"] / engine["MACE-4 urgent-only"]["D"]}

def decide(z4_interim, z3_interim, z4_final, policy):
    """Apply the decision rules to ONE simulated trial and return what happens, in words."""
    m4 = z4_interim >= policy["z4_ia"]; m3 = z3_interim >= policy["z3_ia"]
    if m4 and m3: return "early stop: both endpoints cross at the interim"
    if z4_final >= policy["z4_final"]: return "continues, then WINS at the full analysis" + (" (MACE-4 had crossed at interim, MACE-3 had not)" if m4 else "")
    return "continues, then MISSES at the full analysis"

def ctt_prediction(ledger, A, row_id, lipid_drop_mgdl):
    """What the CTT statin meta-analysis predicts for a trial, BEFORE any calibration.

    CTT: rate ratio 0.78 per 1 mmol/L of LDL-C lowering over about five years (ledger C19).  For another trial:
        exponent  = (its lipid drop in mmol/L) x (its average maturity / CTT's average maturity)
        predicted = 0.78 ^ exponent
    Returns dict(predicted_hr, observed_hr, low, high, ratio) where ratio = log(observed) / log(predicted):
    1.0 means the trial delivered exactly what CTT predicts; 0.5 means half of it (on the log scale)."""
    ctt = led(ledger, "C19"); ctt_years = led(ledger, "C19", "followup_years")
    years = led(ledger, row_id, "followup_years")
    exponent = (lipid_drop_mgdl / A.mgdl_per_mmol) * maturity(years, A.maturity_year1) / maturity(ctt_years, A.maturity_year1)
    predicted = ctt ** exponent
    observed, low, high = (led(ledger, row_id, f) for f in ("estimate", "ci_low", "ci_high"))
    return dict(predicted_hr=predicted, observed_hr=observed, low=low, high=high, years=years, ratio=math.log(observed) / math.log(predicted))
