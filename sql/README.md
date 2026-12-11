# SQL schema and analytical queries

This runnable SQLite example extends the consumer-analysis portfolio with relational schema design, multi-table joins, aggregation, window functions, integrity constraints, and transaction validation. It uses the existing **3,170 observations and eight non-exclusive genres**.

## Run

Requires Python 3.9+ with SQLite 3.25+; no pip packages are needed. From the repository root:

```bash
python scripts/build_sql_demo.py --verify
```

The command creates `sql/outputs/analysis.sqlite3`, eight query-result CSVs, and `sql/outputs/verification.json`. These generated files are ignored by Git. Open the database in DB Browser for SQLite, DBeaver, or the SQLite CLI to run [queries.sql](queries.sql) interactively. Enable `PRAGMA foreign_keys = ON` when opening a separate connection.

## Data model

| Table | Grain / key | Purpose |
|---|---|---|
| `works` | `(release_date, sample_rank)`; unique `work_key` | One observed title record, original visible tags, collection date, and heat score |
| `categories` | `category_id`; unique name | Eight genre definitions and fixed rule version |
| `work_categories` | `(release_date, sample_rank, category_id)` | Many-to-many memberships; composite foreign key to the title observation |
| `survey_percentages` | `category_id` | Published genre-level frequent-viewing and liking percentages |
| `metadata` | `key` | Classification version and input provenance |

[schema.sql](schema.sql) defines the tables, category-first composite index, `labeled_data` view, and `genre_statistics` view. The latter calculates counts, sums, means, and medians with SQL window functions, then joins the survey percentages. A title can contribute to multiple genre summaries, so summing genre counts or heat scores does not produce an overall sample total.

## Representative queries

1. **Coverage without duplicate counting:** `EXISTS` / `NOT EXISTS` gives 3,170 observations, 2,120 classified, and 1,050 unidentified.
2. **Daily coverage audit:** `GROUP BY` checks all six release dates and the seven-day observation window.
3. **Genre metrics and survey comparison:** joins and window-based medians reproduce eight published reference rows.
4. **Unidentified records:** an anti-join preserves insufficient-evidence cases.
5. **Top three per genre:** `ROW_NUMBER()` partitions by genre and resolves ties with a stable record key.
6. **Genre overlaps:** a self-join counts shared titles without symmetric pair duplication.
7. **Grain audit:** contrasts memberships with distinct classified observations.
8. **Index inspection:** `EXPLAIN QUERY PLAN` checks the category lookup.

Displayed heat is stored in the input unit, **万** (ten thousand score units), throughout. It is not a count of viewers. Median ordering uses heat and a stable key; even-sized groups average the middle two values.

## Relationship to the original workflow

The source project separates raw collection, manually reviewed records, and analytical databases. The reviewed layer uses version checks and transactional saves; the analytical layer separates works, categories, memberships, and supporting evidence. This public example **adapts the analytical model** to the current reproducible eight-genre snapshot. It is not a dump of the original raw/review databases, and it does not include the collection UI, OCR, screenshots, review history, or the earlier 18-category dataset.

Memberships are imported from the already verified `reproduction/reference/classification.csv`; no new genre inference is performed by the SQL loader. Definitions and rule version come from `classification_rules.json`. To reapply the classification rules and rerun statistical tests and bootstrap intervals, use the separate [numerical reproduction workflow](../reproduction/README.md).

## Verification

`--verify` checks database integrity and foreign keys, verifies the sample counts and observation windows, and compares all eight genre summaries both with the published reference CSV and independent Python calculations. It also confirms rejection of duplicate memberships, missing work/category references, and negative heat; a savepoint demonstrates rollback without changing the loaded snapshot. All inserts run inside one transaction with parameter binding.

The [checked run](../verification/sql-demo-2026-12-11.json) records input hashes, row counts, query outputs, and runtime versions. Source attribution remains in [DATA_SOURCES.md](../DATA_SOURCES.md).
