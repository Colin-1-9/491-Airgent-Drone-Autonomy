-- The most recent flight session: summary, then its events.
--   scripts/db.sh -f sql/latest_session.sql

\echo '== Latest flight session'
SELECT s.session_id, d.name AS drone, s.mode, s.status,
       s.started_at, s.ended_at - s.started_at AS duration,
       (SELECT count(*) FROM telemetry_sample t WHERE t.session_id = s.session_id) AS samples,
       (SELECT round(max(altitude)::numeric, 2) FROM telemetry_sample t WHERE t.session_id = s.session_id) AS max_alt_m,
       (SELECT count(*) FROM observation o WHERE o.session_id = s.session_id) AS observations
FROM flight_session s JOIN drone d USING (drone_id)
ORDER BY s.started_at DESC
LIMIT 1;

\echo '== Its events'
SELECT e.occurred_at, e.type, e.status,
       coalesce(e.command_or_error->>'gate',
                'lap ' || (e.command_or_error->>'lap_time_s') || ' s',
                (e.command_or_error->>'gates_passed') || '/' || (e.command_or_error->>'gates_total') || ' gates',
                e.command_or_error->>'note', '') AS detail
FROM flight_event e
WHERE e.session_id = (SELECT session_id FROM flight_session ORDER BY started_at DESC LIMIT 1)
ORDER BY e.occurred_at;
