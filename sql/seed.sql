-- Sample data for the Airgent schema. Run after schema.sql:
--   psql airgent -f sql/seed.sql
-- Values follow the Test Specification: a 5 m takeoff/hover/land in SITL (U-3)
-- and a three-gate course (Gate 1 (10,0,2), Gate 2 (20,5,2), Gate 3 (30,0,2)).

BEGIN;

INSERT INTO drone (drone_id, name, controller_type) VALUES
    ('11111111-1111-1111-1111-111111111111', 'SITL Copter', 'ArduPilot SITL');

INSERT INTO system_configuration (config_id, version, limits, settings) VALUES
    ('22222222-2222-2222-2222-222222222222', 1,
     '{"max_altitude_m": 10, "max_speed_mps": 5}',
     '{"connection": "udp:127.0.0.1:14550", "log_folder": "logs/"}');

INSERT INTO course (course_id, name, coordinate_frame) VALUES
    ('33333333-3333-3333-3333-333333333333', 'Three-gate test course', 'NEU from home');

INSERT INTO course_gate (course_id, gate_order, gate_key, expected_pose) VALUES
    ('33333333-3333-3333-3333-333333333333', 1, 'Gate 1', '{10,0,2}'),
    ('33333333-3333-3333-3333-333333333333', 2, 'Gate 2', '{20,5,2}'),
    ('33333333-3333-3333-3333-333333333333', 3, 'Gate 3', '{30,0,2}');

-- Session 1: takeoff to 5 m, hover, land (baseline)
INSERT INTO flight_session (session_id, drone_id, config_id, mode, status, started_at, ended_at, home_position) VALUES
    ('44444444-4444-4444-4444-444444444441', '11111111-1111-1111-1111-111111111111',
     '22222222-2222-2222-2222-222222222222', 'Manual', 'Completed',
     '2026-11-21 20:00:00-08', '2026-11-21 20:00:41-08', '{0,0,0}');

-- Session 2: same flight on the course (candidate)
INSERT INTO flight_session (session_id, drone_id, config_id, course_id, mode, status, started_at, ended_at, home_position) VALUES
    ('44444444-4444-4444-4444-444444444442', '11111111-1111-1111-1111-111111111111',
     '22222222-2222-2222-2222-222222222222', '33333333-3333-3333-3333-333333333333',
     'Autonomous Course', 'Completed',
     '2026-11-21 20:10:00-08', '2026-11-21 20:10:38-08', '{0,0,0}');

-- Telemetry: one sample per second for session 1, altitude rising 0 -> 5 m, then descending
INSERT INTO telemetry_sample (session_id, observed_at, position, attitude, velocity, altitude, battery, validity, frame, units)
SELECT '44444444-4444-4444-4444-444444444441',
       '2026-11-21 20:00:00-08'::timestamptz + make_interval(secs => s),
       ARRAY[0, 0, -alt],
       ARRAY[0, 0, 0],
       ARRAY[0, 0, 0],
       alt,
       100 - s * 0.1,
       'valid', 'NED', 'm, m/s, deg, %'
FROM (
    SELECT s, round(CASE WHEN s <= 10 THEN s * 0.5
                         WHEN s <= 30 THEN 5
                         ELSE greatest(0, 5 - (s - 30) * 0.5) END, 2) AS alt
    FROM generate_series(0, 41) AS s
) t;

INSERT INTO flight_event (session_id, occurred_at, type, status, command_or_error) VALUES
    ('44444444-4444-4444-4444-444444444441', '2026-11-21 20:00:00-08', 'takeoff', 'ok', '{"command": "takeoff", "altitude_m": 5}'),
    ('44444444-4444-4444-4444-444444444441', '2026-11-21 20:00:10-08', 'hover',   'ok', '{"command": "hover", "seconds": 10}'),
    ('44444444-4444-4444-4444-444444444441', '2026-11-21 20:00:30-08', 'land',    'ok', '{"command": "land"}');

INSERT INTO observation (session_id, kind, observed_at, pose, confidence, source, validity) VALUES
    ('44444444-4444-4444-4444-444444444442', 'gate',     '2026-11-21 20:10:08-08', '{10.2,0.1,2.0}', 0.94, 'camera', 'valid'),
    ('44444444-4444-4444-4444-444444444442', 'gate',     '2026-11-21 20:10:17-08', '{19.8,5.1,2.1}', 0.91, 'camera', 'valid'),
    ('44444444-4444-4444-4444-444444444442', 'obstacle', '2026-11-21 20:10:21-08', '{25.0,2.5,1.5}', 0.78, 'camera', 'valid'),
    ('44444444-4444-4444-4444-444444444442', 'gate',     '2026-11-21 20:10:27-08', '{30.1,-0.2,2.0}', 0.93, 'camera', 'valid');

INSERT INTO performance_comparison (baseline_session_id, candidate_session_id, metrics, decision, reason) VALUES
    ('44444444-4444-4444-4444-444444444441', '44444444-4444-4444-4444-444444444442',
     '{"duration_s": {"baseline": 41, "candidate": 38}}', 'keep candidate', 'Shorter flight time with all gates passed');

-- Mission with two plan revisions (replanning after the obstacle)
INSERT INTO mission (mission_id, session_id, objective_text, status, created_at) VALUES
    ('55555555-5555-5555-5555-555555555555', '44444444-4444-4444-4444-444444444442',
     'Fly the three-gate course and return home', 'Completed', '2026-11-21 20:09:55-08');

INSERT INTO mission_plan (plan_id, mission_id, revision, created_at) VALUES
    ('66666666-6666-6666-6666-666666666661', '55555555-5555-5555-5555-555555555555', 1, '2026-11-21 20:09:56-08'),
    ('66666666-6666-6666-6666-666666666662', '55555555-5555-5555-5555-555555555555', 2, '2026-11-21 20:10:21-08');

INSERT INTO task (task_id, plan_id, sequence, action, goal, status) VALUES
    ('77777777-7777-7777-7777-777777777771', '66666666-6666-6666-6666-666666666662', 1, '{"type": "traverse_gate"}', '{"gate": 1}', 'Done'),
    ('77777777-7777-7777-7777-777777777772', '66666666-6666-6666-6666-666666666662', 2, '{"type": "traverse_gate"}', '{"gate": 2}', 'Done'),
    ('77777777-7777-7777-7777-777777777773', '66666666-6666-6666-6666-666666666662', 3, '{"type": "avoid_obstacle"}', '{"offset_m": [0, 1.5, 0]}', 'Done'),
    ('77777777-7777-7777-7777-777777777774', '66666666-6666-6666-6666-666666666662', 4, '{"type": "traverse_gate"}', '{"gate": 3}', 'Done'),
    ('77777777-7777-7777-7777-777777777775', '66666666-6666-6666-6666-666666666662', 5, '{"type": "return_home"}', '{}', 'Done');

INSERT INTO task_result (task_id, recorded_at, outcome, reason) VALUES
    ('77777777-7777-7777-7777-777777777771', '2026-11-21 20:10:09-08', 'success', NULL),
    ('77777777-7777-7777-7777-777777777772', '2026-11-21 20:10:18-08', 'success', NULL),
    ('77777777-7777-7777-7777-777777777773', '2026-11-21 20:10:23-08', 'success', 'Obstacle observed at 20:10:21; plan revised'),
    ('77777777-7777-7777-7777-777777777774', '2026-11-21 20:10:28-08', 'success', NULL),
    ('77777777-7777-7777-7777-777777777775', '2026-11-21 20:10:38-08', 'success', NULL);

COMMIT;
