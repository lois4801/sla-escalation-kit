"""Unit and state-machine tests for sla_escalation_kit.engine."""

from datetime import datetime, timedelta, timezone
import pytest

from sla_escalation_kit.engine import InvalidTransitionError, SLAEscalationEngine
from sla_escalation_kit.schemas import (
    ApprovalAction,
    EscalationState,
    PriorityTier,
    TicketSnapshot,
)

BASE_TIME = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)


def test_p1_ticket_stays_open_early_in_window() -> None:
    engine = SLAEscalationEngine()
    ticket = TicketSnapshot("TKT-001", PriorityTier.P1_CRITICAL, created_at=BASE_TIME)
    decision = engine.evaluate(ticket, now=BASE_TIME + timedelta(minutes=15))
    assert decision.next_state == EscalationState.OPEN
    assert decision.remaining_seconds == 45 * 60
    assert decision.elapsed_ratio == 0.25
    assert decision.is_breached is False


def test_warning_threshold_triggers_at_risk_state() -> None:
    engine = SLAEscalationEngine()
    ticket = TicketSnapshot("TKT-002", PriorityTier.P1_CRITICAL, created_at=BASE_TIME)
    decision = engine.evaluate(ticket, now=BASE_TIME + timedelta(minutes=48))
    assert decision.next_state == EscalationState.AT_RISK
    assert decision.target_role == "On-Call Director"
    assert decision.breach_risk == 0.8


def test_queue_congestion_elevates_breach_prediction() -> None:
    engine = SLAEscalationEngine()
    ticket = TicketSnapshot(
        "TKT-003",
        PriorityTier.P2_HIGH,
        created_at=BASE_TIME,
        queue_load_factor=1.6,
    )
    decision = engine.evaluate(ticket, now=BASE_TIME + timedelta(minutes=120))
    assert decision.elapsed_ratio == 0.5
    assert decision.breach_risk == 0.8
    assert decision.next_state == EscalationState.AT_RISK


def test_exceeding_resolution_target_triggers_breach() -> None:
    engine = SLAEscalationEngine()
    ticket = TicketSnapshot("TKT-004", PriorityTier.P1_CRITICAL, created_at=BASE_TIME)
    decision = engine.evaluate(ticket, now=BASE_TIME + timedelta(minutes=65))
    assert decision.next_state == EscalationState.BREACHED
    assert decision.is_breached is True
    assert decision.remaining_seconds == 0
    assert decision.breach_risk == 1.0


def test_human_approval_gate_and_actions() -> None:
    engine = SLAEscalationEngine()
    ticket = TicketSnapshot("TKT-005", PriorityTier.P2_HIGH, created_at=BASE_TIME)

    pending = engine.request_approval(ticket, now=BASE_TIME + timedelta(minutes=20))
    assert pending.next_state == EscalationState.PENDING_APPROVAL
    assert pending.requires_human_approval is True

    gated_snapshot = TicketSnapshot(
        "TKT-005",
        PriorityTier.P2_HIGH,
        created_at=BASE_TIME,
        state=EscalationState.PENDING_APPROVAL,
        requires_human_approval=True,
    )
    approved = engine.apply_approval(
        gated_snapshot,
        ApprovalAction.APPROVE,
        approver_role="VP Operations",
        now=BASE_TIME + timedelta(minutes=25),
    )
    assert approved.next_state == EscalationState.ESCALATED
    assert approved.target_role == "Operations Manager"

    rejected = engine.apply_approval(
        gated_snapshot,
        ApprovalAction.REJECT,
        approver_role="VP Operations",
        now=BASE_TIME + timedelta(minutes=25),
    )
    assert rejected.next_state == EscalationState.OPEN


def test_illegal_state_transitions_raise_error() -> None:
    engine = SLAEscalationEngine()
    resolved_ticket = TicketSnapshot(
        "TKT-006",
        PriorityTier.P3_STANDARD,
        created_at=BASE_TIME,
        state=EscalationState.RESOLVED,
    )
    with pytest.raises(InvalidTransitionError):
        engine.request_approval(resolved_ticket, now=BASE_TIME + timedelta(minutes=10))
    with pytest.raises(InvalidTransitionError):
        engine.apply_approval(resolved_ticket, ApprovalAction.APPROVE, "Director", now=BASE_TIME)
    with pytest.raises(InvalidTransitionError):
        engine.resolve(resolved_ticket, now=BASE_TIME)
