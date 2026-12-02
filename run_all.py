"""Rebuild the whole PREVAIL package from a clean state, in dependency order.

    python run_all.py              fast precision (about 2 minutes)
    python run_all.py --forecast   forecast precision (about 6 minutes)

Order: data tables -> notebooks 01, 02, 03 (each in a CLEAN kernel) -> validation suite -> notebook 04 -> HTML/PDF exports.
Writes outputs/run_log.json with the runtime of every step and the package versions actually used."""
import os, sys, subprocess, time, json, platform
ROOT = os.path.dirname(os.path.abspath(__file__)); os.chdir(ROOT)
FORECAST = "--forecast" in sys.argv
env = dict(os.environ, PREVAIL_STATIC="1", MPLBACKEND="Agg", PREVAIL_PRECISION="forecast" if FORECAST else "fast", PYTHONPATH=ROOT)
log = {"precision": env["PREVAIL_PRECISION"], "started": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": []}
def step(name, cmd):
    t0 = time.time(); r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    log["steps"].append({"step": name, "seconds": round(time.time() - t0, 1), "ok": r.returncode == 0})
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {name:42s} {time.time() - t0:6.1f} s")
    if r.returncode != 0: print((r.stdout + r.stderr)[-1500:]); json.dump(log, open("outputs/run_log.json", "w"), indent=1); sys.exit(1)
def notebook(nb):
    step(f"build   {nb}", [sys.executable, "tools/py2nb.py", f"src_py/{nb}.py", f"notebooks/{nb}.ipynb"])
    step(f"execute {nb} (clean kernel)", [sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                                          "--ExecutePreprocessor.timeout=3600", "--ExecutePreprocessor.kernel_name=python3", f"notebooks/{nb}.ipynb"])
os.makedirs("outputs/figures", exist_ok=True)
step("data tables", [sys.executable, "data/build_data.py"])
for nb in ["01_Foundations", "02_Logrank_and_design", "03_Evidence_and_models"]: notebook(nb)
step("validation suite", [sys.executable, "tests/validate.py"] + ([] if FORECAST else ["--quick"]))
notebook("04_Readouts_and_challenges")
step("exports (HTML, PDF)", [sys.executable, "tools/export.py"])
import numpy, scipy, pandas, matplotlib, lifelines, nbconvert, ipywidgets
log["versions"] = dict(python=platform.python_version(), platform=platform.platform(), numpy=numpy.__version__, scipy=scipy.__version__, pandas=pandas.__version__,
                       matplotlib=matplotlib.__version__, lifelines=lifelines.__version__, nbconvert=nbconvert.__version__, ipywidgets=ipywidgets.__version__)
log["total_seconds"] = round(sum(s["seconds"] for s in log["steps"]), 1); log["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
json.dump(log, open("outputs/run_log.json", "w"), indent=1)
print(f"done in {log['total_seconds']:.0f} s -> outputs/run_log.json")
