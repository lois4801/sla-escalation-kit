"""Command-line interface for sla-escalation-kit."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Sequence

from sla_escalation_kit.audit import evaluate_queue
from sla_escalation_kit.engine import SLAEscalationEngine
from sla_escalation_kit.schemas import EscalationState, PriorityTier, TicketSnapshot


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sla-escalation",
        description="Evaluate SLA countdown timers, breach risk, and escalation routing.",
    )
    parser.add_argument("--ticket-id", type=str, default="TKT-CLI", help="Ticket identifier for single evaluation.")
    parser.add_argument("--priority", choices=["P1", "P2", "P3", "P4"], default="P1", help="Priority tier.")
    parser.add_argument("--elapsed-minutes", type=float, default=0.0, help="Minutes elapsed since ticket creation.")
    parser.add_argument("--queue-load", type=float, default=1.0, help="Queue congestion multiplier (0.5 to 3.0).")
    parser.add_argument("--require-approval", action="store_true", help="Flag ticket for human-approval gate.")
    parser.add_argument("--queue-file", type=Path, help="Optional JSONL file of tickets for batch queue triage.")
    parser.add_argument("--source-app", type=str, default="cli", help="Source application tag for audit logs.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    return parser


def _load_queue(path: Path, now: datetime) -> list[TicketSnapshot]:
    tickets: list[TicketSnapshot] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        item = json.loads(raw)
        created = now - timedelta(minutes=float(item.get("elapsed_minutes", 0.0)))
        tickets.append(
            TicketSnapshot(
                ticket_id=str(item["ticket_id"]),
                priority=PriorityTier(item["priority"]),
                created_at=created,
                state=EscalationState(item.get("state", "open")),
                requires_human_approval=bool(item.get("requires_human_approval", False)),
                queue_load_factor=float(item.get("queue_load_factor", 1.0)),
            )
        )
    return tickets


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc)
    engine = SLAEscalationEngine()

    if args.queue_file is not None:
        tickets = _load_queue(args.queue_file, now)
        records, summary = evaluate_queue(tickets, engine=engine, now=now, source_app=args.source_app)
        if args.as_json:
            print(json.dumps({"summary": summary.to_dict(), "records": [r.to_dict() for r in records]}, indent=2))
        else:
            print(
                f"Triaged {summary.total} tickets: open={summary.open_count} "
                f"at_risk={summary.at_risk_count} pending_approval={summary.pending_approval_count} "
                f"breached={summary.breached_count}"
            )
        if summary.breached_count > 0:
            return 2
        if summary.at_risk_count > 0 or summary.pending_approval_count > 0:
            return 1
        return 0

    ticket = TicketSnapshot(
        ticket_id=args.ticket_id,
        priority=PriorityTier(args.priority),
        created_at=now - timedelta(minutes=args.elapsed_minutes),
        requires_human_approval=args.require_approval,
        queue_load_factor=args.queue_load,
    )
    decision = engine.evaluate(ticket, now=now)
    if args.as_json:
        print(json.dumps(decision.to_dict(), indent=2))
    else:
        print(
            f"[{decision.next_state.value.upper()}] ticket={decision.ticket_id} "
            f"remaining={decision.remaining_seconds}s breach_risk={decision.breach_risk:.2f} "
            f"target={decision.target_role}"
        )
    if decision.next_state == EscalationState.BREACHED:
        return 2
    if decision.next_state in (EscalationState.AT_RISK, EscalationState.PENDING_APPROVAL):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
