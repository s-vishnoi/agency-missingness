"""Offline projection of the notebook outputs. Run from arrest-atlas."""
import csv
import gzip
import io
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

source = Path("../notebooks/active_thread/agency_level/step2_results.parquet")
labels = source.with_name("final_df.parquet")
output = Path("service/data/agency.csv.gz")
rows = duckdb.execute("""
    WITH names AS (
        SELECT ORI, min(trim(AGENCY)) AS agency
        FROM read_parquet(?) GROUP BY ORI
    )
    SELECT ORI, agency, YEAR, total_possible_adj, missing_rows_adj,
           missing_adj, forgiven_rows, should_exist_year
    FROM read_parquet(?) LEFT JOIN names USING (ORI)
    ORDER BY ORI, YEAR
""", [str(labels), str(source)])

count = 0
with gzip.GzipFile(str(output), "wb", mtime=0) as stream:
    with io.TextIOWrapper(stream, encoding="utf8") as file:
        writer = csv.writer(file)
        while batch := rows.fetchmany(5000):
            writer.writerows(batch)
            count += len(batch)
metadata = dict(method="03.Agency-MISSING-V3 / Step 2b", rows=count,
                source_modified=datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).isoformat(),
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                sha256=hashlib.sha256(output.read_bytes()).hexdigest())
output.with_name("snapshot.json").write_text(json.dumps(metadata, indent=2)+"\n")
