-- Priority SLA Breach & Multi-Tier Escalation Engine — SQLite Schema & Synthetic Telemetry Seed (sla-escalation-kit)
CREATE TABLE IF NOT EXISTS sla_escalation_incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id TEXT NOT NULL,
    latency_ms REAL NOT NULL,
    sla_status TEXT NOT NULL CHECK (sla_status IN ('OK', 'WARN', 'BREACH')),
    retry_attempt INTEGER NOT NULL DEFAULT 0,
    circuit_state TEXT NOT NULL CHECK (circuit_state IN ('CLOSED', 'OPEN', 'HALF_OPEN')),
    recorded_at TEXT NOT NULL
);

INSERT INTO sla_escalation_incidents (ticket_id, latency_ms, sla_status, retry_attempt, circuit_state, recorded_at) VALUES
('svc-alpha', 82.4, 'OK', 0, 'CLOSED', '2027-01-01T11:00:00Z'),
('svc-alpha', 195.0, 'WARN', 1, 'CLOSED', '2027-01-01T11:02:00Z'),
('svc-beta', 420.5, 'BREACH', 3, 'OPEN', '2027-01-01T11:04:00Z'),
('svc-gamma', 110.2, 'OK', 0, 'CLOSED', '2027-01-01T11:06:00Z');
