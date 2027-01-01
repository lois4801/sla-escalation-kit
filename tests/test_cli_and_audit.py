"""Integration tests for sla_escalation_kit.audit and sla_escalation_kit.cli."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sla_escalation_kit.audit import evaluate_queue, serialize_ndjson
from sla_escalation_kit.cli import main
from sla_escalation_kit.schemas import PriorityTier, TicketSnapshot

NOW = datetime(2026, 12, 31, 16, 0, tzinfo=timezone.utc)


def test_batch_queue_triage_and_ndjson_audit() -> None:
    tickets = [
        TicketSnapshot("T-1", PriorityTier.P1_CRITICAL, created_at=NOW - timedelta(minutes=70)),
        TicketSnapshot("T-2", PriorityTier.P2_HIGH, created_at=NOW - timedelta(minutes=200)),
        TicketSnapshot("T-3", PriorityTier.P3_STANDARD, created_at=NOW - timedelta(minutes=10), requires_human_approval=True),
        TicketSnapshot("T-4", PriorityTier.P4_LOW, created_at=NOW - timedelta(minutes=30)),
    ]
    records, summary = evaluate_queue(tickets, now=NOW, source_app="slamonitor")
    assert summary.total == 4
    assert summary.breached_count == 1
    assert summary.high_priority_breaches == 1
    assert summary.at_risk_count == 1
    assert summary.pending_approval_count == 1
    assert summary.open_count == 1

    ndjson = serialize_ndjson(records)
    rows = [json.loads(line) for line in ndjson.splitlines()]
    assert len(rows) == 4
    assert rows[0]["source_app"] == "slamonitor"
    assert rows[0]["next_state"] == "breached"


def test_cli_single_ticket_exit_codes(capsys) -> None:
    code_ok = main(["--ticket-id", "T-10", "--priority", "P1", "--elapsed-minutes", "10", "--json"])
    out_ok = json.loads(capsys.readouterr().out)
    assert code_ok == 0
    assert out_ok["next_state"] == "open"

    code_breach = main(["--ticket-id", "T-11", "--priority", "P1", "--elapsed-minutes", "75", "--json"])
    out_breach = json.loads(capsys.readouterr().out)
    assert code_breach == 2
    assert out_breach["next_state"] == "breached"


def test_cli_batch_queue_file(tmp_path: Path, capsys) -> None:
    qfile = tmp_path / "queue.jsonl"
    qfile.write_text(
        json.dumps({"ticket_id": "D-1", "priority": "P2", "elapsed_minutes": 15}) + "\n" +
        json.dumps({"ticket_id": "D-2", "priority": "P1", "elapsed_minutes": 50}) + "\n",
        encoding="utf-8",
    )
    code = main(["--queue-file", str(qfile), "--source-app", "servicedesk", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["summary"]["total"] == 2
    assert payload["summary"]["open"] == 1
    assert payload["summary"]["at_risk"] == 1
