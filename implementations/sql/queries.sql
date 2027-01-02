-- Reliability & SLA Audit Queries (sla-escalation-kit)
SELECT sla_status, COUNT(*) AS requests, ROUND(AVG(latency_ms), 2) AS avg_latency_ms
FROM sla_escalation_incidents
GROUP BY sla_status
ORDER BY avg_latency_ms DESC;

SELECT ticket_id, MAX(latency_ms) AS peak_ms, MAX(retry_attempt) AS max_retries
FROM sla_escalation_incidents
GROUP BY ticket_id
ORDER BY peak_ms DESC;

SELECT circuit_state, COUNT(*) AS transitions
FROM sla_escalation_incidents
GROUP BY circuit_state;
