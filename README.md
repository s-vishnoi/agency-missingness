# Arrest Atlas | Estimated missing arrests by city

[**Explore 318 metro areas, 1980–2020 ↗**](https://s-vishnoi.github.io/agency-missingness/) · [Agency record lookup ↗](https://s-vishnoi.github.io/agency-missingness/agency.html)

How much could incomplete reporting change a city's annual arrest count? The interactive chart serves **12,269 metro-year results** from the Arrest Atlas Gamma–Poisson model. **9,652 metro-years** include gaps eligible for estimation. City names refer to historical metro areas.

[![Austin–San Marcos estimated missing arrests, 1980–2020](metro-preview.png)](https://s-vishnoi.github.io/agency-missingness/)

**Austin–San Marcos, 2020.** Agencies recorded 34,588 arrests. The model estimates another **135 arrests** across 25 missing agency-months, with a 95% predictive interval of 109–162. Another 38 agency-months had too little reporting to model.

## Reporting scenarios

[Compare four reporting scenarios](https://s-vishnoi.github.io/agency-missingness/trends.html) for annual totals and year-to-year changes. The checked series restores Philadelphia Police to MSA 6160. The teal band applies only to seasonal annualization. Gold spans four assumptions about missing reports. The original explorer below uses the earlier mapping and Gamma–Poisson model.

## Method

Arrest Atlas counts a month as reported when it contains an in-scope record. For agencies reporting 6–11 months, the model assumes a constant monthly Poisson rate with a Gamma(0.5, 0.5) prior. Given S recorded arrests in n months, the posterior has shape S + 0.5 and rate n + 0.5. The model draws missing arrests from a Poisson distribution with mean (12 − n) × λ and aggregates 2,000 draws by metro-year.

The [export](export_metros.py) reads the existing all-offense panel and subtracts the fixed recorded count from each predictive quantile. It preserves the original simulations. [GitHub Pages](build_pages.py) serves the chart without running a model server.

- Agencies with 1–5 reported months contribute recorded arrests only. Entirely absent agencies are excluded.
- A zero means the modeled addition is zero. Gray marks indicate unavailable estimates. Changes in agency participation can drive year-to-year changes.
- **Validation limit.** The nominal 95% intervals covered 38.8% of 11,806 held-out aggregate totals. These experimental intervals substantially understate uncertainty.

Run `python3 build_pages.py && python3 -m http.server 8080 --directory public` to preview the site. The bundled metro data requires no external research files.

---

## Separate agency diagnostic | 1980–2005

The [agency tool](https://s-vishnoi.github.io/agency-missingness/agency.html) measures missing offense-month records using the earlier V3 method. The figures below refer only to that diagnostic.

[![API integration tests](https://github.com/s-vishnoi/agency-missingness/actions/workflows/agency.yml/badge.svg)](https://github.com/s-vishnoi/agency-missingness/actions/workflows/agency.yml)
[![GitHub Pages](https://github.com/s-vishnoi/agency-missingness/actions/workflows/pages.yml/badge.svg)](https://github.com/s-vishnoi/agency-missingness/actions/workflows/pages.yml)

**An estimated 17.6 million of 40.8 million expected offense-month records were missing across 26 years of U.S. arrest reporting.** Arrest Atlas gives analysts a way to check reporting completeness before comparing agencies or interpreting a drop in recorded arrests.

Search by agency name or FBI Originating Agency Identifier (ORI), choose a year, and inspect the estimated gap, the number of records expected, and any adjustment for annual reporting.

## Scale and findings

| Coverage, 1980–2005 | Result |
| --- | ---: |
| Agency identifiers indexed | **18,440** |
| Agency identifiers with at least one estimate | **9,376** |
| Agency-year records indexed | **325,507** |
| Agency-years with a missingness estimate | **234,336** |
| Agency-years with at least half of expected records missing | **105,828** |
| Expected offense-month records after adjustments | **40,828,743** |
| Estimated missing offense-month records | **17,631,248 (43.18%)** |

One record covers one offense category for one agency in one month. The **43.18%** figure divides total estimated gaps by total expected records across eligible agency-years. Agencies with more expected records carry more weight. The result describes this [snapshot](service/data/snapshot.json) and cannot be interpreted as a national percentage of unrecorded arrests.

## Why the adjustment matters

**Kodiak, Alaska · AK00105 · 1995** illustrates how an annual submission can look like eleven months of missing data.

| Calculation | Expected | Estimated missing | Gap |
| --- | ---: | ---: | ---: |
| Assume monthly reporting for 19 categories | 228 | 210 | 92.1% |
| Account for a likely annual December submission | 19 | 1 | 5.3% |

Across **2,418 agency-years** with estimates, the December rule removed **407,517** records from the expected total. It changes which records the model expects. **The service does not impute arrest counts.**

## How the model works

The **V3, Step 2b** research pipeline combines Beta-Binomial smoothing, Poisson evidence and reporting rules. It runs offline. Both deployments serve the same precomputed estimates.

1. **Measure persistence.** For each agency and offense, count the years with records (`n`) and the years with positive arrests (`k`). A Beta(1, 3) prior gives a smoothed persistence estimate of `(k + 1) / (n + 4)`.
2. **Score the agency-year.** Estimate the typical annual count λ from the median of other observed years for that agency and offense. Multiply persistence by the Poisson probability of at least one arrest, `1 − exp(−λ)`. The mean offense score must reach 0.5 for the agency-year to qualify.
3. **Define the expected records.** Include offense categories observed for that agency in at least 20 years. Start with 12 months per qualifying category and count distinct observed offense-month pairs.
4. **Adjust for likely annual reports.** When a December-only submission resembles a typical full year, subtract 11 months per qualifying category from both expected and missing counts, flooring each at zero.
5. **Report the gap.** Divide adjusted missing records by adjusted expected records. Preserve an unavailable estimate when the denominator is zero.

The model uses historical observations on both sides of a target year. It supports retrospective analysis. Genuine zero activity, reporting changes and agency reorganizations can resemble gaps. The snapshot provides point estimates without posterior intervals or independent validation against confirmed reporting failures.

## Architecture

**Python · DuckDB · FastAPI · PostgreSQL · Docker Compose · GitHub Actions · JavaScript**

| Component | Engineering decision |
| --- | --- |
| [Offline export](service/export.py) | Project reviewed Parquet outputs into a compressed CSV with source and archive checksums. Keep research dependencies out of the API. |
| [PostgreSQL loader](service/load.py) | Verify SHA-256 and row count. Replace estimates and metadata in one transaction. Enforce unique agency-year keys and check fraction arithmetic. |
| [FastAPI service](service/api.py) | Validate inputs, query by ORI and year, return model provenance, and log request status and latency as JSON. |
| [Public lookup](build_pages.py) | Build a searchable agency index and split estimates by ORI prefix. The browser fetches the relevant partition on demand from GitHub Pages. |
| [Integration tests](service/test_api.py) | Build the Docker stack in CI, check the running API, and test saved estimates, December adjustments, missing data and invalid requests against PostgreSQL. |

### API behavior

The API distinguishes a measured zero from two ways data can be unavailable. **91,171 indexed agency-years** lack a positive denominator.

| Example request | Response |
| --- | --- |
| `GET /api/agencies?q=anchorage` | Up to 50 agency matches |
| `GET /api/missingness/AK00101/1980` | HTTP 200 · 81 of 348 expected records missing (23.3%) |
| `GET /api/missingness/OH00501/1980` | HTTP 200 · `fraction: null` because no records were expected |
| `GET /api/missingness/AK00101/2020` | HTTP 404 · agency-year absent from the snapshot |

Use the ORI to confirm identity. Search labels use the alphabetically first trimmed name in the source and may be historical. The source timestamp records file modification time.

## Run locally

Docker Compose v2 starts PostgreSQL, loads the bundled snapshot and serves the app. No notebook execution or external database is required.

```sh
git clone https://github.com/s-vishnoi/agency-missingness.git
cd agency-missingness
docker compose up --build -d
curl http://localhost:8000/api/missingness/AK00101/1980
```

Open the [local metro chart](http://localhost:8000/) or the [local agency lookup](http://localhost:8000/agency.html) or [interactive API docs](http://localhost:8000/docs). Run `docker compose down` to stop the stack. The PostgreSQL volume persists.

### Reproduce the coverage totals

Run this query against the loaded PostgreSQL database. The ratio uses the same adjusted counts as the lookup.

```sql
SELECT count(DISTINCT ori) AS indexed_agencies,
       count(DISTINCT ori) FILTER (WHERE fraction IS NOT NULL) AS estimated_agencies,
       count(*) AS agency_years,
       count(fraction) AS estimates,
       count(*) FILTER (WHERE fraction >= 0.5) AS at_least_half_missing,
       sum(expected) AS expected_records,
       sum(missing) AS missing_records,
       round(100 * sum(missing) / nullif(sum(expected), 0), 2) AS missing_pct
FROM agency_gap;
```

### Refresh the snapshot

The research notebook and source Parquet files are maintained separately. The existing `../notebooks/active_thread/agency_level/03.Agency-MISSING-V3.ipynb` produces `step2_results.parquet` and `final_df.parquet`. To refresh from reviewed outputs, use Python 3.11 with `pip install duckdb==2.0.1`, run `python service/export.py`, review the coverage and test fixtures, then rebuild Compose. The compressed projection and manifest in `service/data` are bundled so deployment needs neither the original research files nor DuckDB.

Each push to `main` rebuilds the public lookup. To preview it locally, run `python3 build_pages.py` followed by `python3 -m http.server 8080 --directory public`.

### Deployment and tests

Compose uses local-only credentials and binds to loopback. For AWS, build the Dockerfile from this directory and push the image to ECR. Supply a private RDS PostgreSQL connection as `DATABASE_URL` through a secret, with TLS certificate verification configured. Run `python -m service.load` once as an ECS task with write access before starting the default API command on port 8000 with a read-only database role. Restrict database access to the tasks and terminate HTTPS at the load balancer. No cloud resources are provisioned.

For local tests against a disposable PostgreSQL database, set `DATABASE_URL` and run the following from this directory. Loading replaces the contents of `agency_gap` and `agency_snapshot`.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r service/requirements.txt pytest==9.2.0 httpx==0.29.0
python -m service.load
python -m pytest service -q
python -m uvicorn service.api:app --no-access-log
```

GitHub Actions assumes this directory is the repository root. It builds Compose, checks the live endpoint and runs the PostgreSQL tests. These verify selected saved results and error handling, not the scientific assumptions.

