import json, sys
nb = json.load(open(sys.argv[1])); lim = int(sys.argv[2]) if len(sys.argv) > 2 else 400
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code": continue
    for o in c.get("outputs", []):
        if o["output_type"] == "stream": print(f"[{i}]", "".join(o["text"])[:lim].rstrip())
        elif o["output_type"] == "error": print(f"[{i}] ERROR", o["ename"], o["evalue"][:300])
        elif "text/plain" in o.get("data", {}) and "image/png" not in o["data"]: print(f"[{i}]", "".join(o["data"]["text/plain"])[:lim].rstrip())
