"""Build and verify a SQLite analytical snapshot using only Python's stdlib."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import sqlite3
import statistics
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def statements(path):
    # complete_statement keeps SQL comments and semicolons inside strings intact.
    pending = ""
    for line in path.read_text(encoding="utf-8").splitlines(True):
        pending += line
        if sqlite3.complete_statement(pending):
            yield pending
            pending = ""
    if pending.strip():
        raise ValueError("Incomplete SQL statement")


def expect_constraint(db, sql, params):
    db.execute("SAVEPOINT constraint_check")
    try:
        db.execute(sql, params)
    except sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("Expected an integrity constraint to reject this row")
    finally:
        db.execute("ROLLBACK TO constraint_check")
        db.execute("RELEASE constraint_check")


def build(verify):
    source = ROOT / "reproduction"
    records = read_csv(source / "all_records.csv")
    labels = read_csv(source / "reference/classification.csv")
    rules = json.loads((source / "classification_rules.json").read_text(encoding="utf-8"))
    categories = rules["genres"]
    category_ids = [c["id"] for c in categories]
    survey = {r["genre"]: r for r in read_csv(source / "survey.csv")}
    assert set(labels[0]) == {"work_key", *category_ids}
    assert len({r["work_key"] for r in records}) == len(records)
    assert len({r["work_key"] for r in labels}) == len(labels)
    assert {r["work_key"] for r in records} == {r["work_key"] for r in labels}
    by_key = {r["work_key"]: r for r in records}
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    # All inserts commit together; an error rolls back the entire load.
    with db:
        db.executemany("INSERT INTO metadata VALUES (?, ?)", [
            ("classification_version", rules["version"]),
            ("membership_source", "reproduction/reference/classification.csv"),
            ("scope", "Public analytical snapshot; not raw or review databases"),
        ])
        db.executemany("INSERT INTO works VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
            (r["release_date"], int(r["sample_rank"]), r["work_key"], r["title"],
             r["tags_raw"], float(r["heat_wan"]), r["collected_at"], int(r["age_days"]))
            for r in records
        ])
        db.executemany("INSERT INTO categories VALUES (?, ?, ?, ?)", [
            (c["id"], c["name"], c["definition"], rules["version"]) for c in categories
        ])
        relations = []
        for row in labels:
            r = by_key[row["work_key"]]
            for cid in category_ids:
                if row[cid] not in {"0", "1"}:
                    raise ValueError("Classification values must be binary")
                if row[cid] == "1":
                    relations.append((r["release_date"], int(r["sample_rank"]), cid))
        db.executemany("INSERT INTO work_categories VALUES (?, ?, ?)", relations)
        db.executemany("INSERT INTO survey_percentages VALUES (?, ?, ?)", [
            (c["id"], float(survey[c["name"]]["frequent_pct"]),
             float(survey[c["name"]]["like_pct"])) for c in categories
        ])

    output = ROOT / "sql/outputs"
    output.mkdir(parents=True, exist_ok=True)
    query_results = []
    for number, sql in enumerate(statements(ROOT / "sql/queries.sql"), 1):
        cursor = db.execute(sql)
        rows = [dict(r) for r in cursor.fetchall()]
        query_results.append({"query": number, "rows": len(rows)})
        if rows:
            with (output / f"q{number:02d}.csv").open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)

    metrics = [dict(r) for r in db.execute("SELECT * FROM genre_statistics ORDER BY category_id")]
    counts = {
        "works": db.execute("SELECT COUNT(*) FROM works").fetchone()[0],
        "categories": len(metrics),
        "memberships": db.execute("SELECT COUNT(*) FROM work_categories").fetchone()[0],
        "classified": db.execute("SELECT COUNT(*) FROM (SELECT release_date, sample_rank FROM work_categories GROUP BY release_date, sample_rank)").fetchone()[0],
    }
    counts["unidentified"] = counts["works"] - counts["classified"]
    checks = []
    if verify:
        assert counts["works"] == 3170 and counts["categories"] == 8
        assert counts["classified"] == 2120 and counts["unidentified"] == 1050
        assert db.execute("SELECT COUNT(DISTINCT release_date) FROM works").fetchone()[0] == 6
        assert db.execute("SELECT MIN(observation_age_days), MAX(observation_age_days) FROM works").fetchone()[:] == (7, 7)
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        reference = {r["id"]: r for r in read_csv(source / "reference/统一口径题材指标.csv")}
        for actual in metrics:
            cid = actual["category_id"]
            expected = reference[cid]
            heats = [float(by_key[r["work_key"]]["heat_wan"]) for r in labels if r[cid] == "1"]
            assert actual["title_count"] == int(expected["n"]) == len(heats)
            for key, ref_key, independent in [
                ("heat_total_wan", "heat_total", sum(heats)),
                ("heat_median_wan", "heat_median", statistics.median(heats)),
                ("heat_mean_wan", "heat_mean", statistics.mean(heats)),
            ]:
                assert math.isclose(actual[key], float(expected[ref_key]), abs_tol=1e-7, rel_tol=1e-10), (cid, key)
                assert math.isclose(actual[key], independent, abs_tol=1e-7, rel_tol=1e-10), (cid, key)
            for key in ("frequent_pct", "like_pct"):
                assert actual[key] == float(expected[key])
            checks.append({"category_id": cid, "count_total_mean_median_survey": "matched"})
        first = relations[0]
        expect_constraint(db, "INSERT INTO work_categories VALUES (?, ?, ?)", first)
        expect_constraint(db, "INSERT INTO work_categories VALUES (?, ?, ?)", ("1900-01-01", 1, first[2]))
        expect_constraint(db, "INSERT INTO work_categories VALUES (?, ?, ?)", (first[0], first[1], "UNKNOWN"))
        expect_constraint(db, "UPDATE works SET heat_wan = ? WHERE work_key = ?", (-1, records[0]["work_key"]))
        db.execute("SAVEPOINT rollback_check")
        db.execute("UPDATE metadata SET value = 'temporary' WHERE key = 'classification_version'")
        db.execute("ROLLBACK TO rollback_check")
        db.execute("RELEASE rollback_check")
        assert db.execute("SELECT value FROM metadata WHERE key = 'classification_version'").fetchone()[0] == rules["version"]
        assert db.execute("SELECT COUNT(*) FROM work_categories").fetchone()[0] == counts["memberships"]
        assert len(query_results) == 8
    with sqlite3.connect(output / "analysis.sqlite3") as target:
        db.backup(target)
    db.close()
    inputs = [source / "all_records.csv", source / "reference/classification.csv",
              source / "classification_rules.json", source / "survey.csv",
              source / "reference/统一口径题材指标.csv"]
    result = {
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "verified": verify, "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
        "classification_version": rules["version"], "counts": counts,
        "input_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        "query_results": query_results, "genre_checks": checks,
        "constraints": "duplicate membership, missing work/category, negative heat rejected; rollback verified" if verify else "not checked",
    }
    (output / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Compare SQL results with published tables and independent Python calculations")
    build(parser.parse_args().verify)
