"""sla-escalation-kit: deterministic SLA timers and human-approval escalation state machines."""

from sla_escalation_kit.audit import (
    EscalationAuditRecord,
    QueueHealthSummary,
    evaluate_queue,
    serialize_ndjson,
)
from sla_escalation_kit.engine import InvalidTransitionError, SLAEscalationEngine
from sla_escalation_kit.schemas import (
    DEFAULT_TIER_TARGETS,
    ApprovalAction,
    EscalationDecision,
    EscalationState,
    PriorityTier,
    SLAPolicy,
    TicketSnapshot,
    TierTarget,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "ApprovalAction",
    "DEFAULT_TIER_TARGETS",
    "EscalationAuditRecord",
    "EscalationDecision",
    "EscalationState",
    "InvalidTransitionError",
    "PriorityTier",
    "QueueHealthSummary",
    "SLAEscalationEngine",
    "SLAPolicy",
    "TicketSnapshot",
    "TierTarget",
    "evaluate_queue",
    "serialize_ndjson",
]
