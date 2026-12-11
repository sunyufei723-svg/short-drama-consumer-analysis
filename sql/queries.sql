-- Run after scripts/build_sql_demo.py. Statements are read-only.
-- Q1: Count titles once even when each title has multiple genre memberships.
SELECT COUNT(*) AS total_titles,
       SUM(EXISTS (SELECT 1 FROM work_categories AS wc
                   WHERE wc.release_date = w.release_date
                     AND wc.sample_rank = w.sample_rank)) AS classified_titles,
       SUM(NOT EXISTS (SELECT 1 FROM work_categories AS wc
                       WHERE wc.release_date = w.release_date
                         AND wc.sample_rank = w.sample_rank)) AS unidentified_titles
FROM works AS w;

-- Q2: Audit daily coverage before aggregating across release cohorts.
SELECT release_date, COUNT(*) AS title_count,
       MIN(observation_age_days) AS min_age_days,
       MAX(observation_age_days) AS max_age_days,
       ROUND(AVG(heat_wan), 2) AS mean_heat_wan
FROM works GROUP BY release_date ORDER BY release_date;

-- Q3: Multi-table joins + window-based medians + published survey percentages.
SELECT * FROM genre_statistics ORDER BY heat_median_wan DESC, category_id;

-- Q4: An anti-join retains titles with insufficient classification evidence.
SELECT w.work_key, w.title, w.original_tags, w.heat_wan
FROM works AS w
WHERE NOT EXISTS (
    SELECT 1 FROM work_categories AS wc
    WHERE wc.release_date = w.release_date AND wc.sample_rank = w.sample_rank
)
ORDER BY w.work_key LIMIT 10;

-- Q5: Top three titles per genre; a stable key breaks equal-score ties.
WITH ranked AS (
    SELECT category_id, category_name, work_key, title, heat_wan,
           ROW_NUMBER() OVER (
               PARTITION BY category_id ORDER BY heat_wan DESC, work_key
           ) AS position
    FROM labeled_data
)
SELECT * FROM ranked WHERE position <= 3 ORDER BY category_id, position;

-- Q6: Genre overlaps; ordering IDs prevents symmetric pair duplication.
SELECT a.category_id AS genre_a, b.category_id AS genre_b,
       COUNT(*) AS shared_titles
FROM work_categories AS a
JOIN work_categories AS b USING (release_date, sample_rank)
WHERE a.category_id < b.category_id
GROUP BY a.category_id, b.category_id ORDER BY shared_titles DESC, genre_a, genre_b;

-- Q7: Show why membership counts cannot be reported as sample size.
SELECT (SELECT COUNT(*) FROM works) AS title_observations,
       COUNT(*) AS genre_memberships,
       (SELECT COUNT(*) FROM (
           SELECT release_date, sample_rank FROM work_categories
           GROUP BY release_date, sample_rank
       )) AS classified_title_observations
FROM work_categories;

-- Q8: Confirm the category-first index supports the genre lookup.
EXPLAIN QUERY PLAN
SELECT release_date, sample_rank FROM work_categories WHERE category_id = 'C01';
