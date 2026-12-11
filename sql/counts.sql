-- Where we are connected, and how many rows each table holds.
--   scripts/db.sh -f sql/counts.sql

SELECT current_database() AS database, current_user AS db_user,
       coalesce(inet_server_addr()::text, 'local socket') AS server_ip,
       split_part(version(), ' ', 2) AS postgres_version;

SELECT 'flight_session' AS table_name, count(*) AS rows FROM flight_session
UNION ALL SELECT 'telemetry_sample', count(*) FROM telemetry_sample
UNION ALL SELECT 'flight_event', count(*) FROM flight_event
UNION ALL SELECT 'observation', count(*) FROM observation
UNION ALL SELECT 'drone', count(*) FROM drone
UNION ALL SELECT 'course', count(*) FROM course
UNION ALL SELECT 'course_gate', count(*) FROM course_gate
UNION ALL SELECT 'system_configuration', count(*) FROM system_configuration
UNION ALL SELECT 'performance_comparison', count(*) FROM performance_comparison
UNION ALL SELECT 'mission', count(*) FROM mission
UNION ALL SELECT 'mission_plan', count(*) FROM mission_plan
UNION ALL SELECT 'task', count(*) FROM task
UNION ALL SELECT 'task_result', count(*) FROM task_result;
