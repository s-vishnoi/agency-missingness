"""Project the existing Arrest Atlas ALL series without refitting."""
import json
from pathlib import Path

source = Path("../arrest-atlas/web/data/panel.js")
d = json.loads(source.read_text().split("=", 1)[1].strip().rstrip(";"))
assert d["columns"] == ["msa","YEAR","reported","months","expected","eligible_gaps",
                        "lo95","lo50","median","hi50","hi95"]
metros = {k: {"name": v, "years": {}} for k, v in d["names"].items()}
for key, year, reported, months, expected, gaps, *quantiles in d["rows"]["ALL"]:
    years = metros[key]["years"]
    assert year not in years and 1980 <= year <= 2020
    assert expected % 12 == 0 and 0 <= gaps <= expected - months
    assert sorted(quantiles) == quantiles and min(quantiles) >= reported
    years[year] = dict(reported=reported, observed=months, expected=expected,
                       modeled=gaps, missing=[q-reported for q in quantiles])
Path("web/metros.json").write_text(json.dumps(metros, separators=(",", ":")))
