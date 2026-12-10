-- Example queries for the Airgent database. Run after schema.sql and seed.sql:
--   psql airgent -f sql/queries.sql

\echo '== Tables'
\dt

\echo '== Flight sessions'
SELECT d.name AS drone, s.mode, s.status, s.started_at,
       s.ended_at - s.started_at AS duration,
       coalesce(c.name, '-') AS course
FROM flight_session s
JOIN drone d USING (drone_id)
LEFT JOIN course c USING (course_id)
ORDER BY s.started_at;

\echo '== Telemetry summary per session'
SELECT session_id, count(*) AS samples, max(altitude) AS max_alt_m, min(battery) AS min_battery_pct
FROM telemetry_sample
GROUP BY session_id;

\echo '== Flight events'
SELECT occurred_at, type, status, command_or_error
FROM flight_event
ORDER BY occurred_at;

\echo '== Course gates vs. observed gate positions'
SELECT g.gate_order, g.gate_key, g.expected_pose, o.pose AS observed_pose, o.confidence
FROM course_gate g
JOIN flight_session s ON s.course_id = g.course_id
LEFT JOIN LATERAL (
    SELECT pose, confidence FROM observation
    WHERE session_id = s.session_id AND kind = 'gate'
    ORDER BY observed_at OFFSET g.gate_order - 1 LIMIT 1
) o ON true
ORDER BY g.gate_order;

\echo '== Latest mission plan and task results'
SELECT m.objective_text, p.revision, t.sequence, t.action->>'type' AS action, r.outcome, r.reason
FROM mission m
JOIN mission_plan p ON p.mission_id = m.mission_id
    AND p.revision = (SELECT max(revision) FROM mission_plan WHERE mission_id = m.mission_id)
JOIN task t ON t.plan_id = p.plan_id
LEFT JOIN task_result r ON r.task_id = t.task_id
ORDER BY t.sequence;
