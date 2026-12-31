"""Audit trail serialization and batch queue triage helpers for sla-escalation-kit."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable

from sla_escalation_kit.engine import SLAEscalationEngine
from sla_escalation_kit.schemas import EscalationDecision, EscalationState, PriorityTier, TicketSnapshot


@dataclass(frozen=True)
class EscalationAuditRecord:
    """Immutable audit record emitted whenever an SLA state evaluation runs."""

    timestamp_utc: str
    ticket_id: str
    priority: str
    previous_state: str
    next_state: str
    remaining_seconds: int
    elapsed_ratio: float
    breach_risk: float
    target_role: str
    reason: str
    source_app: str = "generic"

    @classmethod
    def from_decision(
        cls,
        decision: EscalationDecision,
        *,
        source_app: str = "generic",
        timestamp: datetime | None = None,
    ) -> EscalationAuditRecord:
        ts = (timestamp or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
        return cls(
            timestamp_utc=ts,
            ticket_id=decision.ticket_id,
            priority=decision.priority.value,
            previous_state=decision.previous_state.value,
            next_state=decision.next_state.value,
            remaining_seconds=decision.remaining_seconds,
            elapsed_ratio=round(decision.elapsed_ratio, 4),
            breach_risk=round(decision.breach_risk, 4),
            target_role=decision.target_role,
            reason=decision.reason,
            source_app=source_app,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp_utc": self.timestamp_utc,
            "ticket_id": self.ticket_id,
            "priority": self.priority,
            "previous_state": self.previous_state,
            "next_state": self.next_state,
            "remaining_seconds": self.remaining_seconds,
            "elapsed_ratio": self.elapsed_ratio,
            "breach_risk": self.breach_risk,
            "target_role": self.target_role,
            "reason": self.reason,
            "source_app": self.source_app,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True)


@dataclass(frozen=True)
class QueueHealthSummary:
    """Aggregate SLA health snapshot across an operational ticket queue."""

    total: int
    open_count: int
    at_risk_count: int
    pending_approval_count: int
    escalated_count: int
    breached_count: int
    resolved_count: int
    high_priority_breaches: int
    average_breach_risk: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "open": self.open_count,
            "at_risk": self.at_risk_count,
            "pending_approval": self.pending_approval_count,
            "escalated": self.escalated_count,
            "breached": self.breached_count,
            "resolved": self.resolved_count,
            "high_priority_breaches": self.high_priority_breaches,
            "average_breach_risk": round(self.average_breach_risk, 4),
        }


def evaluate_queue(
    tickets: Iterable[TicketSnapshot],
    engine: SLAEscalationEngine | None = None,
    *,
    now: datetime | None = None,
    source_app: str = "generic",
) -> tuple[list[EscalationAuditRecord], QueueHealthSummary]:
    """Evaluate a batch of tickets and return audit records plus queue health summary."""
    eng = engine or SLAEscalationEngine()
    current = now or datetime.now(timezone.utc)
    records: list[EscalationAuditRecord] = []
    counts = Counter[EscalationState]()
    high_pri_breaches = 0
    total_risk = 0.0

    for ticket in tickets:
        decision = eng.evaluate(ticket, now=current)
        counts[decision.next_state] += 1
        total_risk += decision.breach_risk
        if decision.is_breached and decision.priority in (PriorityTier.P1_CRITICAL, PriorityTier.P2_HIGH):
            high_pri_breaches += 1
        records.append(EscalationAuditRecord.from_decision(decision, source_app=source_app, timestamp=current))

    total = len(records)
    avg_risk = (total_risk / total) if total else 0.0
    summary = QueueHealthSummary(
        total=total,
        open_count=counts[EscalationState.OPEN],
        at_risk_count=counts[EscalationState.AT_RISK],
        pending_approval_count=counts[EscalationState.PENDING_APPROVAL],
        escalated_count=counts[EscalationState.ESCALATED],
        breached_count=counts[EscalationState.BREACHED],
        resolved_count=counts[EscalationState.RESOLVED],
        high_priority_breaches=high_pri_breaches,
        average_breach_risk=round(avg_risk, 4),
    )
    return records, summary


def serialize_ndjson(records: Iterable[EscalationAuditRecord]) -> str:
    """Serialize escalation audit records as newline-delimited JSON (NDJSON)."""
    return "\n".join(rec.to_json() for rec in records)
