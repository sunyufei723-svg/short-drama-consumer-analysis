-- SQLite 3.25+; public analytical schema, adapted from the project design.
-- One work is a release-date/sample-rank observation, not a unique viewer.
PRAGMA foreign_keys = ON;

CREATE TABLE metadata (
    key TEXT PRIMARY KEY NOT NULL,
    value TEXT NOT NULL
);
CREATE TABLE works (
    release_date TEXT NOT NULL,
    sample_rank INTEGER NOT NULL CHECK (sample_rank > 0),
    work_key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    original_tags TEXT NOT NULL,
    heat_wan REAL NOT NULL CHECK (heat_wan >= 0),
    collected_at TEXT NOT NULL,
    observation_age_days INTEGER NOT NULL CHECK (observation_age_days >= 0),
    PRIMARY KEY (release_date, sample_rank)
);
CREATE TABLE categories (
    category_id TEXT PRIMARY KEY NOT NULL,
    category_name TEXT NOT NULL UNIQUE,
    definition TEXT NOT NULL,
    rule_version TEXT NOT NULL
);
CREATE TABLE work_categories (
    release_date TEXT NOT NULL,
    sample_rank INTEGER NOT NULL,
    category_id TEXT NOT NULL REFERENCES categories(category_id),
    PRIMARY KEY (release_date, sample_rank, category_id),
    FOREIGN KEY (release_date, sample_rank)
        REFERENCES works(release_date, sample_rank)
);
CREATE INDEX idx_work_categories_category
    ON work_categories(category_id, release_date, sample_rank);
CREATE TABLE survey_percentages (
    category_id TEXT PRIMARY KEY NOT NULL REFERENCES categories(category_id),
    frequent_pct REAL NOT NULL CHECK (frequent_pct BETWEEN 0 AND 100),
    like_pct REAL NOT NULL CHECK (like_pct BETWEEN 0 AND 100)
);

CREATE VIEW labeled_data AS
SELECT w.*, wc.category_id, c.category_name
FROM works AS w
JOIN work_categories AS wc USING (release_date, sample_rank)
JOIN categories AS c USING (category_id);

-- Median is computed from ordered title observations within each genre.
CREATE VIEW genre_statistics AS
WITH ordered AS (
    SELECT category_id, heat_wan,
           ROW_NUMBER() OVER (
               PARTITION BY category_id ORDER BY heat_wan, work_key
           ) AS rn,
           COUNT(*) OVER (PARTITION BY category_id) AS n
    FROM labeled_data
), aggregates AS (
    SELECT category_id, COUNT(*) AS title_count,
           SUM(heat_wan) AS heat_total_wan,
           AVG(heat_wan) AS heat_mean_wan,
           AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2)
                    THEN heat_wan END) AS heat_median_wan
    FROM ordered GROUP BY category_id
)
SELECT c.category_id, c.category_name, COALESCE(a.title_count, 0) AS title_count,
       a.heat_total_wan, a.heat_mean_wan, a.heat_median_wan,
       s.frequent_pct, s.like_pct
FROM categories AS c
LEFT JOIN aggregates AS a USING (category_id)
LEFT JOIN survey_percentages AS s USING (category_id);
