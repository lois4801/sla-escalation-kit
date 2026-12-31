"""Unit tests for sla_escalation_kit.schemas."""

from datetime import datetime, timezone
import pytest

from sla_escalation_kit.schemas import (
    DEFAULT_TIER_TARGETS,
    EscalationDecision,
    EscalationState,
    PriorityTier,
    SLAPolicy,
    TicketSnapshot,
    TierTarget,
)


def test_default_policy_has_all_four_tiers() -> None:
    policy = SLAPolicy()
    for tier in PriorityTier:
        target = policy.target_for(tier)
        assert target.response_minutes > 0
        assert target.resolution_minutes >= target.response_minutes


def test_tier_target_validation() -> None:
    with pytest.raises(ValueError, match="positive"):
        TierTarget(response_minutes=0, resolution_minutes=60, escalation_role="Lead")
    with pytest.raises(ValueError, match="cannot exceed"):
        TierTarget(response_minutes=90, resolution_minutes=60, escalation_role="Lead")
    with pytest.raises(ValueError, match="escalation_role"):
        TierTarget(response_minutes=15, resolution_minutes=60, escalation_role="   ")


def test_policy_validation_rejects_bad_warning_ratio_or_missing_tier() -> None:
    with pytest.raises(ValueError, match="warning_ratio"):
        SLAPolicy(warning_ratio=1.0)
    with pytest.raises(ValueError, match="warning_ratio"):
        SLAPolicy(warning_ratio=0.0)

    partial = dict(DEFAULT_TIER_TARGETS)
    del partial[PriorityTier.P4_LOW]
    with pytest.raises(ValueError, match="missing target"):
        SLAPolicy(targets=partial)


def test_ticket_snapshot_validation() -> None:
    now = datetime(2026, 12, 31, 15, 0, tzinfo=timezone.utc)
    snap = TicketSnapshot(ticket_id="TKT-100", priority=PriorityTier.P1_CRITICAL, created_at=now)
    assert snap.state == EscalationState.OPEN

    with pytest.raises(ValueError, match="ticket_id"):
        TicketSnapshot(ticket_id="  ", priority=PriorityTier.P2_HIGH, created_at=now)
    with pytest.raises(ValueError, match="queue_load_factor"):
        TicketSnapshot(ticket_id="TKT-101", priority=PriorityTier.P2_HIGH, created_at=now, queue_load_factor=4.5)


def test_escalation_decision_serialization_and_guards() -> None:
    decision = EscalationDecision(
        ticket_id="TKT-200",
        priority=PriorityTier.P1_CRITICAL,
        previous_state=EscalationState.OPEN,
        next_state=EscalationState.BREACHED,
        remaining_seconds=0,
        elapsed_ratio=1.12,
        breach_risk=1.0,
        requires_human_approval=False,
        target_role="On-Call Director",
        reason="SLA window exceeded",
        policy_version="1.0.0",
    )
    assert decision.is_breached is True
    data = decision.to_dict()
    assert data["priority"] == "P1"
    assert data["next_state"] == "breached"

    with pytest.raises(ValueError, match="breach_risk"):
        EscalationDecision("TKT-201", PriorityTier.P1_CRITICAL, EscalationState.OPEN, EscalationState.OPEN, 100, 0.2, 1.5, False, "Lead", "ok", "1.0.0")
