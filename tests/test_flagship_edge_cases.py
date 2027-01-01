import json
from datetime import datetime, timedelta, timezone
import pytest

from sla_escalation_kit.audit import evaluate_queue, serialize_ndjson
from sla_escalation_kit.engine import InvalidTransitionError, SLAEscalationEngine
from sla_escalation_kit.schemas import ApprovalAction, EscalationState, PriorityTier, TicketSnapshot


def _now():
    return datetime(2027, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


def test_p1_fresh_ticket_stays_open():
    eng = SLAEscalationEngine()
    t = TicketSnapshot(ticket_id="t-1", priority=PriorityTier.P1_CRITICAL, created_at=_now() - timedelta(minutes=1))
    dec = eng.evaluate(t, now=_now())
    assert dec.next_state is EscalationState.OPEN


def test_p1_breached_ticket_transitions_to_breached():
    eng = SLAEscalationEngine()
    t = TicketSnapshot(ticket_id="t-2", priority=PriorityTier.P1_CRITICAL, created_at=_now() - timedelta(hours=5))
    dec = eng.evaluate(t, now=_now())
    assert dec.next_state is EscalationState.BREACHED


def test_request_approval_and_approve_transition():
    eng = SLAEscalationEngine()
    t = TicketSnapshot(ticket_id="t-3", priority=PriorityTier.P2_HIGH, created_at=_now() - timedelta(minutes=5), requires_human_approval=True)
    req = eng.request_approval(t, now=_now())
    assert req.next_state is EscalationState.PENDING_APPROVAL
    t_pending = TicketSnapshot(ticket_id="t-3", priority=PriorityTier.P2_HIGH, created_at=t.created_at, state=EscalationState.PENDING_APPROVAL, requires_human_approval=True)
    app = eng.apply_approval(t_pending, ApprovalAction.APPROVE, approver_role="ops_director", now=_now())
    assert app.next_state is EscalationState.ESCALATED


def test_apply_approval_reject_returns_to_open():
    eng = SLAEscalationEngine()
    t = TicketSnapshot(ticket_id="t-4", priority=PriorityTier.P2_HIGH, created_at=_now(), state=EscalationState.PENDING_APPROVAL, requires_human_approval=True)
    dec = eng.apply_approval(t, ApprovalAction.REJECT, approver_role="ops_director", now=_now())
    assert dec.next_state is EscalationState.OPEN


def test_apply_approval_on_non_pending_ticket_raises():
    eng = SLAEscalationEngine()
    t = TicketSnapshot(ticket_id="t-5", priority=PriorityTier.P3_STANDARD, created_at=_now(), state=EscalationState.OPEN)
    with pytest.raises(InvalidTransitionError):
        eng.apply_approval(t, ApprovalAction.APPROVE, approver_role="ops_director", now=_now())


def test_resolve_ticket_transitions_to_resolved():
    eng = SLAEscalationEngine()
    t = TicketSnapshot(ticket_id="t-6", priority=PriorityTier.P4_LOW, created_at=_now() - timedelta(minutes=10))
    dec = eng.resolve(t, now=_now())
    assert dec.next_state is EscalationState.RESOLVED


def test_evaluate_queue_and_serialize_ndjson():
    tickets = [
        TicketSnapshot("q1", PriorityTier.P1_CRITICAL, _now() - timedelta(hours=3)),
        TicketSnapshot("q2", PriorityTier.P4_LOW, _now() - timedelta(minutes=5)),
    ]
    records, summary = evaluate_queue(tickets, now=_now(), source_app="unit-test")
    assert len(records) == 2
    assert summary.total == 2
    lines = [json.loads(l) for l in serialize_ndjson(records).strip().splitlines()]
    assert len(lines) == 2


def test_high_queue_load_factor_tightens_escalation():
    eng = SLAEscalationEngine()
    t_low = TicketSnapshot("q-low", PriorityTier.P1_CRITICAL, _now() - timedelta(minutes=10), queue_load_factor=1.0)
    t_high = TicketSnapshot("q-high", PriorityTier.P1_CRITICAL, _now() - timedelta(minutes=10), queue_load_factor=3.0)
    d_low = eng.evaluate(t_low, now=_now())
    d_high = eng.evaluate(t_high, now=_now())
    assert d_high.breach_risk >= d_low.breach_risk
