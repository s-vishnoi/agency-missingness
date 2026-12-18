"""Build static search index and per-state lookup tables from the API snapshot."""
import csv
import gzip
import hashlib
import json
import shutil
from pathlib import Path

out = Path("public")
out.mkdir(exist_ok=True)
data = Path("service/data")
meta = json.loads((data / "snapshot.json").read_text())
archive = data / "agency.csv.gz"
if hashlib.sha256(archive.read_bytes()).hexdigest() != meta["sha256"]:
    raise ValueError("Unexpected snapshot")
names, states = {}, {}
with gzip.open(archive, "rt", encoding="utf8", newline="") as file:
    for ori, name, year, expected, missing, fraction, forgiven, included in csv.reader(file):
        names[ori] = name
        states.setdefault(ori[:2], {})[ori + year] = [
            int(float(expected)), int(float(missing)), float(fraction) if fraction else None,
            int(float(forgiven)), included == "True"]
if sum(map(len, states.values())) != meta["rows"]:
    raise ValueError("Incomplete snapshot")
for key, obj in {**states, "names": names, "metadata": meta}.items():
    (out / (key + ".json")).write_text(json.dumps(obj, separators=(",", ":")))
for asset in ["agency.js", "style.css"]:
    shutil.copy(Path("web") / asset, out)
html = Path("web/agency.html").read_text().replace("<body>", '<body data-static="true">')
(out / "agency.html").write_text(html)
for asset in ["index.html", "metro.js", "metros.json", "trends.html"]:
    shutil.copy(Path("web") / asset, out)
