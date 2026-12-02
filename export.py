"""Export executed notebooks to HTML and PDF, plus the executive summary and validation report.

Run from the project folder after the notebooks have been executed:   python tools/export.py
HTML: jupyter nbconvert (figures embedded, opens offline).   PDF: the same HTML printed by wkhtmltopdf in A4 landscape,
with every revealable answer opened so nothing is hidden on paper.  If wkhtmltopdf is missing, HTML is still written and the
script says exactly what was skipped."""
import os, sys, subprocess, shutil, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NB = ["01_Foundations", "02_Logrank_and_design", "03_Evidence_and_models", "04_Readouts_and_challenges"]
HTML, PDF = os.path.join(ROOT, "exports", "html"), os.path.join(ROOT, "exports", "pdf")
os.makedirs(HTML, exist_ok=True); os.makedirs(PDF, exist_ok=True)
PRINT_CSS = ("<style>body{font-size:12px} pre{white-space:pre-wrap;word-break:break-word} .jp-InputArea pre,.highlight pre,div.input_area pre{font-size:9px;line-height:1.25}"
             " .jp-OutputArea-output pre,div.output_area pre{font-size:8.5px;line-height:1.2} img{max-width:100%;height:auto} table{font-size:10px} "
             ".jp-Cell,.cell{page-break-inside:auto} h1,h2,h3{page-break-after:avoid}</style>")
WK = shutil.which("wkhtmltopdf")
def to_pdf(html_path, pdf_path, landscape=True):
    if not WK: print("  SKIPPED PDF (wkhtmltopdf not installed):", os.path.basename(pdf_path)); return False
    cmd = [WK, "--quiet", "--enable-local-file-access", "--page-size", "A4", "--margin-top", "10mm", "--margin-bottom", "10mm", "--margin-left", "9mm", "--margin-right", "9mm",
           "--footer-center", "[page] / [topage]", "--footer-font-size", "7"] + (["--orientation", "Landscape"] if landscape else []) + [html_path, pdf_path]
    subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.exists(pdf_path)

pdfs = []
for nb in NB:
    src = os.path.join(ROOT, "notebooks", nb + ".ipynb")
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "html", "--output-dir", HTML, src], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    h = open(os.path.join(HTML, nb + ".html"), encoding="utf-8").read()
    tmp = os.path.join(PDF, "_" + nb + "_print.html")
    open(tmp, "w", encoding="utf-8").write(h.replace("<details>", "<details open>").replace("</head>", PRINT_CSS + "</head>"))
    ok = to_pdf(tmp, os.path.join(PDF, nb + ".pdf")); os.remove(tmp)
    if ok: pdfs.append(os.path.join(PDF, nb + ".pdf"))
    print(f"  {nb}: html {os.path.getsize(os.path.join(HTML, nb + '.html')) // 1024} kB" + (f", pdf {os.path.getsize(pdfs[-1]) // 1024} kB" if ok else ""))

front = []
for md, title in [("executive_summary.md", "PREVAIL executive summary"), ("validation_report.md", "PREVAIL validation report")]:
    src = os.path.join(ROOT, "outputs", md)
    if not os.path.exists(src): print("  missing", md); continue
    out_html = os.path.join(HTML, md.replace(".md", ".html"))
    css = "<style>body{font-family:Helvetica,Arial,sans-serif;max-width:980px;margin:24px auto;font-size:13px;line-height:1.45;color:#263345} table{border-collapse:collapse;font-size:12px} td,th{border:1px solid #B7C0CC;padding:4px 8px;text-align:left} th{background:#F1EDF7} h1,h3{color:#40306D}</style>"
    if shutil.which("pandoc"):
        subprocess.run(["pandoc", src, "-f", "gfm", "-t", "html", "-s", "--metadata", f"title={title}", "-o", out_html], check=True)
        h = open(out_html, encoding="utf-8").read().replace("</head>", css + "</head>"); open(out_html, "w", encoding="utf-8").write(h)
        if to_pdf(out_html, os.path.join(PDF, md.replace(".md", ".pdf")), landscape=False): front.append(os.path.join(PDF, md.replace(".md", ".pdf")))
    else:
        print("  SKIPPED (pandoc not installed):", md)
try:
    from pypdf import PdfWriter
    order = [p for p in front if "executive" in p] + pdfs + [p for p in front if "validation" in p]
    if order:
        w = PdfWriter(); [w.append(p) for p in order]; w.write(os.path.join(PDF, "PREVAIL_combined.pdf")); w.close()
        print("  combined PDF:", os.path.getsize(os.path.join(PDF, "PREVAIL_combined.pdf")) // 1024, "kB")
except Exception as e:
    print("  combined PDF skipped:", type(e).__name__, e)
