"""Convert a percent-format .py file into a .ipynb notebook (no outputs).
Cells start with '# %%' (code) or '# %% [markdown]' (markdown; each line prefixed by '# ').
Usage: python tools/py2nb.py src_py/01_Foundations.py notebooks/01_Foundations.ipynb"""
import sys, nbformat
def convert(src, dst):
    cells, kind, buf = [], None, []
    def flush():
        if kind is None: return
        text = "\n".join(buf).strip("\n")
        if kind == "markdown":
            text = "\n".join(l[2:] if l.startswith("# ") else ("" if l.strip() == "#" else l) for l in text.split("\n"))
            cells.append(nbformat.v4.new_markdown_cell(text))
        elif text.strip():
            cells.append(nbformat.v4.new_code_cell(text))
    for line in open(src).read().split("\n"):
        if line.startswith("# %%"):
            flush(); kind = "markdown" if "[markdown]" in line else "code"; buf = []
        else:
            buf.append(line)
    flush()
    nb = nbformat.v4.new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}})
    for i, c in enumerate(nb.cells): c["id"] = f"cell-{i:03d}"
    nbformat.write(nb, dst)
if __name__ == "__main__": convert(sys.argv[1], sys.argv[2])
