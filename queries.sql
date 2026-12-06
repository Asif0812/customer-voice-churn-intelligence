-- name: churn_by_topic
SELECT topic,
       COUNT(*) AS reviews,
       SUM(churn_risk = 'High') AS high_risk,
       ROUND(100.0 * SUM(churn_risk = 'High') / COUNT(*), 1) AS high_risk_pct,
       ROUND(AVG(rating), 2) AS avg_rating
FROM reviews
GROUP BY topic
ORDER BY high_risk_pct DESC;

-- name: churn_by_department
SELECT COALESCE(department, 'Unknown') AS department,
       COUNT(*) AS reviews,
       SUM(churn_risk = 'High') AS high_risk,
       ROUND(100.0 * SUM(churn_risk = 'High') / COUNT(*), 1) AS high_risk_pct,
       ROUND(AVG(rating), 2) AS avg_rating
FROM reviews
GROUP BY COALESCE(department, 'Unknown')
ORDER BY high_risk_pct DESC;

-- name: churn_by_class
SELECT class_name,
       COUNT(*) AS reviews,
       SUM(churn_risk = 'High') AS high_risk,
       ROUND(100.0 * SUM(churn_risk = 'High') / COUNT(*), 1) AS high_risk_pct,
       ROUND(AVG(rating), 2) AS avg_rating
FROM reviews
GROUP BY class_name
HAVING COUNT(*) >= 10
ORDER BY high_risk_pct DESC;

-- name: sentiment_by_topic
SELECT topic,
       SUM(sentiment = 'Positive') AS positive,
       SUM(sentiment = 'Neutral') AS neutral,
       SUM(sentiment = 'Negative') AS negative,
       COUNT(*) AS total
FROM reviews
GROUP BY topic
ORDER BY total DESC;

-- name: churn_by_age_band
SELECT CASE WHEN age < 30 THEN 'Under 30'
            WHEN age < 40 THEN '30-39'
            WHEN age < 50 THEN '40-49'
            WHEN age < 60 THEN '50-59'
            ELSE '60+' END AS age_band,
       COUNT(*) AS reviews,
       SUM(churn_risk = 'High') AS high_risk,
       ROUND(100.0 * SUM(churn_risk = 'High') / COUNT(*), 1) AS high_risk_pct,
       ROUND(AVG(rating), 2) AS avg_rating
FROM reviews
GROUP BY age_band
ORDER BY MIN(age);

-- name: recommend_vs_risk
SELECT recommended,
       churn_risk,
       COUNT(*) AS reviews
FROM reviews
GROUP BY recommended, churn_risk
ORDER BY recommended, churn_risk;

-- name: hidden_risk_high_rating
SELECT review_id, rating, recommended, topic, sentiment, reason,
       SUBSTR(review_text, 1, 200) AS review_snippet
FROM reviews
WHERE rating >= 4 AND churn_risk = 'High'
ORDER BY rating DESC, review_id;

-- name: low_risk_low_rating
SELECT review_id, rating, recommended, topic, sentiment, reason,
       SUBSTR(review_text, 1, 200) AS review_snippet
FROM reviews
WHERE rating <= 2 AND churn_risk = 'Low'
ORDER BY rating, review_id;

-- name: powerbi_reviews
SELECT review_id, clothing_id, age,
       CASE WHEN age < 30 THEN 'Under 30'
            WHEN age < 40 THEN '30-39'
            WHEN age < 50 THEN '40-49'
            WHEN age < 60 THEN '50-59'
            ELSE '60+' END AS age_band,
       COALESCE(department, 'Unknown') AS department,
       class_name, rating, recommended,
       sentiment, topic, churn_risk,
       CASE WHEN churn_risk = 'High' THEN 1 ELSE 0 END AS high_risk_flag,
       reason, title, review_text
FROM reviews;