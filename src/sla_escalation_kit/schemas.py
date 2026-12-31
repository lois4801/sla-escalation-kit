"""Core data models, priority tiers, SLA policies, and escalation states."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class PriorityTier(str, Enum):
    """Standard operational priority tiers (P1 Critical through P4 Low)."""

    P1_CRITICAL = "P1"
    P2_HIGH = "P2"
    P3_STANDARD = "P3"
    P4_LOW = "P4"


class EscalationState(str, Enum):
    """Lifecycle states managed by the SLA escalation state machine."""

    OPEN = "open"
    AT_RISK = "at_risk"
    PENDING_APPROVAL = "pending_approval"
    ESCALATED = "escalated"
    BREACHED = "breached"
    RESOLVED = "resolved"


class ApprovalAction(str, Enum):
    """Human-in-the-loop approval decisions for gated escalations."""

    APPROVE = "approve"
    REJECT = "reject"
    REASSIGN = "reassign"


@dataclass(frozen=True)
class TierTarget:
    """Response and resolution time targets (in minutes) for a single priority tier."""

    response_minutes: int
    resolution_minutes: int
    escalation_role: str

    def __post_init__(self) -> None:
        if self.response_minutes <= 0 or self.resolution_minutes <= 0:
            raise ValueError("response_minutes and resolution_minutes must be positive")
        if self.response_minutes > self.resolution_minutes:
            raise ValueError("response_minutes cannot exceed resolution_minutes")
        if not self.escalation_role.strip():
            raise ValueError("escalation_role must be non-empty")


DEFAULT_TIER_TARGETS: dict[PriorityTier, TierTarget] = {
    PriorityTier.P1_CRITICAL: TierTarget(response_minutes=15, resolution_minutes=60, escalation_role="On-Call Director"),
    PriorityTier.P2_HIGH: TierTarget(response_minutes=30, resolution_minutes=240, escalation_role="Operations Manager"),
    PriorityTier.P3_STANDARD: TierTarget(response_minutes=120, resolution_minutes=1440, escalation_role="Team Lead"),
    PriorityTier.P4_LOW: TierTarget(response_minutes=480, resolution_minutes=4320, escalation_role="Queue Coordinator"),
}


@dataclass(frozen=True)
class SLAPolicy:
    """SLA timer targets and breach-warning thresholds."""

    warning_ratio: float = 0.75
    policy_version: str = "1.0.0"
    targets: dict[PriorityTier, TierTarget] = field(default_factory=lambda: dict(DEFAULT_TIER_TARGETS))

    def __post_init__(self) -> None:
        if not (0.0 < self.warning_ratio < 1.0):
            raise ValueError(f"warning_ratio must be strictly between 0 and 1, got {self.warning_ratio}")
        if not self.policy_version.strip():
            raise ValueError("policy_version must be non-empty")
        for tier in PriorityTier:
            if tier not in self.targets:
                raise ValueError(f"SLAPolicy is missing target configuration for {tier.value}")

    def target_for(self, tier: PriorityTier) -> TierTarget:
        return self.targets[tier]


@dataclass(frozen=True)
class TicketSnapshot:
    """Point-in-time ticket record passed into the SLA evaluation engine."""

    ticket_id: str
    priority: PriorityTier
    created_at: datetime
    state: EscalationState = EscalationState.OPEN
    requires_human_approval: bool = False
    queue_load_factor: float = 1.0
    assigned_role: str = "Frontline Agent"

    def __post_init__(self) -> None:
        if not self.ticket_id.strip():
            raise ValueError("ticket_id must be non-empty")
        if self.queue_load_factor < 0.5 or self.queue_load_factor > 3.0:
            raise ValueError("queue_load_factor must be within [0.5, 3.0]")


@dataclass(frozen=True)
class EscalationDecision:
    """Deterministic SLA evaluation and routing decision."""

    ticket_id: str
    priority: PriorityTier
    previous_state: EscalationState
    next_state: EscalationState
    remaining_seconds: int
    elapsed_ratio: float
    breach_risk: float
    requires_human_approval: bool
    target_role: str
    reason: str
    policy_version: str

    def __post_init__(self) -> None:
        if self.elapsed_ratio < 0.0:
            raise ValueError("elapsed_ratio must be >= 0")
        if not (0.0 <= self.breach_risk <= 1.0):
            raise ValueError("breach_risk must be in [0.0, 1.0]")

    @property
    def is_breached(self) -> bool:
        return self.next_state == EscalationState.BREACHED

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "priority": self.priority.value,
            "previous_state": self.previous_state.value,
            "next_state": self.next_state.value,
            "remaining_seconds": self.remaining_seconds,
            "elapsed_ratio": round(self.elapsed_ratio, 4),
            "breach_risk": round(self.breach_risk, 4),
            "requires_human_approval": self.requires_human_approval,
            "target_role": self.target_role,
            "reason": self.reason,
            "policy_version": self.policy_version,
        }
