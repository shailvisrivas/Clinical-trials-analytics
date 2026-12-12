-- Q0: Top industry sponsors (grouped names)
SELECT sponsor_group, COUNT(*) AS trials
FROM studies
WHERE sponsor_class = 'INDUSTRY'
GROUP BY sponsor_group
ORDER BY trials DESC
LIMIT 25;

-- Q1: Top 15 conditions by number of trials (excluding healthy volunteers)
SELECT LOWER(condition) AS condition, COUNT(DISTINCT nct_id) AS trials
FROM study_conditions
WHERE LOWER(condition) NOT LIKE 'healthy%'
GROUP BY LOWER(condition)
ORDER BY trials DESC
LIMIT 15;

-- Q2: Trials started per year, 2000-2026 (2027 starts are still planned)
SELECT start_year, COUNT(*) AS trials
FROM studies
WHERE start_year BETWEEN 2000 AND 2026
GROUP BY start_year
ORDER BY start_year;

-- Q3: Industry sponsors with the most Phase 2 / Phase 3 trials
SELECT sponsor_group, COUNT(*) AS late_phase_trials
FROM studies
WHERE sponsor_class = 'INDUSTRY'
  AND (phase LIKE '%PHASE2%' OR phase LIKE '%PHASE3%')
GROUP BY sponsor_group
ORDER BY late_phase_trials DESC
LIMIT 15;

-- Q4: Termination rate by phase = terminated / (completed + terminated)
SELECT phase,
       SUM(status = 'COMPLETED')  AS completed,
       SUM(status = 'TERMINATED') AS terminated,
       ROUND(100.0 * SUM(status = 'TERMINATED')
             / (SUM(status = 'COMPLETED') + SUM(status = 'TERMINATED')), 1) AS termination_rate_pct
FROM studies
WHERE study_type = 'INTERVENTIONAL'
GROUP BY phase
HAVING completed + terminated >= 30
ORDER BY termination_rate_pct DESC;

-- Q5: Average trial duration in years by phase (completed, ACTUAL dates only)
SELECT phase,
       COUNT(*) AS trials,
       ROUND(AVG(julianday(completion_date) - julianday(start_date)) / 365.25, 1) AS avg_years
FROM studies
WHERE status = 'COMPLETED'
  AND completion_date_type = 'ACTUAL'
  AND start_date IS NOT NULL
  AND study_type = 'INTERVENTIONAL'
GROUP BY phase
HAVING trials >= 30
ORDER BY avg_years DESC;

-- Q6: Top 10 countries by number of trials, plus India's rank
WITH ranked AS (
    SELECT country,
           COUNT(*) AS trials,
           RANK() OVER (ORDER BY COUNT(*) DESC) AS rnk
    FROM study_countries
    GROUP BY country
)
SELECT country, trials, rnk
FROM ranked
WHERE rnk <= 10 OR country = 'India'
ORDER BY rnk;

-- Q7: Enrollment by phase, averages (interventional trials) - compare with Q9
SELECT phase,
       COUNT(*) AS trials,
       ROUND(AVG(enrollment)) AS avg_enrollment,
       MAX(enrollment) AS max_enrollment
FROM studies
WHERE study_type = 'INTERVENTIONAL' AND enrollment IS NOT NULL
GROUP BY phase
ORDER BY avg_enrollment DESC;

-- Q8: Possible name variants (industry sponsors sharing the same first word)
WITH names AS (
    SELECT sponsor,
           LOWER(SUBSTR(sponsor, 1, INSTR(sponsor || ' ', ' ') - 1)) AS first_word,
           COUNT(*) AS trials
    FROM studies
    WHERE sponsor_class = 'INDUSTRY'
    GROUP BY sponsor
)
SELECT first_word, sponsor, trials
FROM names
WHERE first_word IN (SELECT first_word FROM names GROUP BY first_word HAVING COUNT(*) > 1)
ORDER BY first_word, trials DESC;

-- Q9: Median enrollment by phase (interventional trials)
WITH ranked AS (
    SELECT phase, enrollment,
           ROW_NUMBER() OVER (PARTITION BY phase ORDER BY enrollment) AS rn,
           COUNT(*)     OVER (PARTITION BY phase)                     AS cnt
    FROM studies
    WHERE study_type = 'INTERVENTIONAL' AND enrollment IS NOT NULL
)
SELECT phase, MAX(cnt) AS trials, AVG(enrollment) AS median_enrollment
FROM ranked
WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
GROUP BY phase
ORDER BY median_enrollment DESC;

-- Q10: Median trial duration in years by phase (completed, ACTUAL dates only)
WITH d AS (
    SELECT phase,
           (julianday(completion_date) - julianday(start_date)) / 365.25 AS years
    FROM studies
    WHERE status = 'COMPLETED'
      AND completion_date_type = 'ACTUAL'
      AND start_date IS NOT NULL
      AND study_type = 'INTERVENTIONAL'
),
ranked AS (
    SELECT phase, years,
           ROW_NUMBER() OVER (PARTITION BY phase ORDER BY years) AS rn,
           COUNT(*)     OVER (PARTITION BY phase)                AS cnt
    FROM d
)
SELECT phase, MAX(cnt) AS trials, ROUND(AVG(years), 1) AS median_years
FROM ranked
WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
GROUP BY phase
HAVING trials >= 30
ORDER BY median_years DESC;

-- Q11: Trials per therapeutic area (one primary area per trial, MeSH-based)
SELECT therapeutic_area,
       COUNT(*) AS trials,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM studies), 1) AS pct_of_trials
FROM study_primary_area
GROUP BY therapeutic_area
ORDER BY trials DESC;

-- Q12: Most common MeSH categories NOT yet mapped to an area (check for name mismatches)
SELECT t.term, COUNT(DISTINCT t.nct_id) AS trials
FROM study_mesh_terms t
LEFT JOIN area_map m ON m.term = t.term
WHERE t.source = 'ancestor' AND m.term IS NULL
GROUP BY t.term
ORDER BY trials DESC
LIMIT 25;

-- Q13: Check - MeSH terms of trials that have MeSH data but are still 'Not classified'
SELECT t.term, t.source, COUNT(DISTINCT t.nct_id) AS trials
FROM study_mesh_terms t
JOIN study_primary_area a ON a.nct_id = t.nct_id
WHERE a.therapeutic_area = 'Not classified'
GROUP BY t.term, t.source
ORDER BY trials DESC
LIMIT 30;