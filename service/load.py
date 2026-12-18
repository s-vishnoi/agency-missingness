import gzip
import hashlib
import json
import os
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb


def load():
    data = Path(__file__).with_name("data")
    meta = json.loads((data / "snapshot.json").read_text())
    archive = (data / "agency.csv.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != meta["sha256"]:
        raise ValueError("Snapshot checksum mismatch")
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS agency_snapshot (
                singleton boolean PRIMARY KEY CHECK(singleton), metadata jsonb NOT NULL
            );
            CREATE TABLE IF NOT EXISTS agency_gap (
                ori text CHECK(ori ~ '^[A-Z0-9]{7}$'), agency text, year int,
                expected numeric NOT NULL CHECK(expected >= 0 AND expected = trunc(expected)),
                missing numeric NOT NULL CHECK(missing BETWEEN 0 AND expected AND missing = trunc(missing)),
                fraction double precision, forgiven numeric NOT NULL CHECK(forgiven >= 0),
                should_exist boolean NOT NULL, PRIMARY KEY (ori, year),
                CHECK ((expected = 0 AND fraction IS NULL) OR
                       (expected > 0 AND fraction IS NOT NULL AND
                        abs(fraction - missing::float / expected::float) < 1e-12))
            );
            DELETE FROM agency_gap;
            DELETE FROM agency_snapshot;
        """)
        with db.cursor().copy("COPY agency_gap FROM STDIN WITH (FORMAT CSV)") as copy:
            copy.write(gzip.decompress(archive))
        if db.execute("SELECT count(*) FROM agency_gap").fetchone()[0] != meta["rows"]:
            raise ValueError("Unexpected row count")
        db.execute("INSERT INTO agency_snapshot VALUES(true, %s)", (Jsonb(meta),))
    print(json.dumps(meta))


if __name__ == "__main__":
    load()
