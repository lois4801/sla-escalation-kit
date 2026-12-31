"""Deterministic SLA countdown timer, breach predictor, and escalation state machine."""

from __future__ import annotations

from datetime import datetime, timezone

from sla_escalation_kit.schemas import (
    ApprovalAction,
    EscalationDecision,
    EscalationState,
    SLAPolicy,
    TicketSnapshot,
)


class InvalidTransitionError(ValueError):
    """Raised when an operation violates the SLA escalation state machine."""


_ALLOWED_APPROVAL_SOURCE_STATES = frozenset(
    {
        EscalationState.OPEN,
        EscalationState.AT_RISK,
        EscalationState.ESCALATED,
    }
)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class SLAEscalationEngine:
    """Deterministic engine for SLA countdowns, breach prediction, and human-approval routing."""

    def __init__(self, policy: SLAPolicy | None = None) -> None:
        self.policy = policy or SLAPolicy()

    def _compute_metrics(self, ticket: TicketSnapshot, now: datetime) -> tuple[int, float, float]:
        created = _ensure_utc(ticket.created_at)
        current = _ensure_utc(now)
        elapsed_seconds = max(0.0, (current - created).total_seconds())
        target = self.policy.target_for(ticket.priority)
        total_seconds = target.resolution_minutes * 60.0
        remaining_seconds = max(0, int(round(total_seconds - elapsed_seconds)))
        elapsed_ratio = elapsed_seconds / total_seconds

        raw_risk = elapsed_ratio * ticket.queue_load_factor
        breach_risk = round(max(0.0, min(1.0, raw_risk)), 4)
        return remaining_seconds, round(elapsed_ratio, 4), breach_risk

    def evaluate(self, ticket: TicketSnapshot, now: datetime | None = None) -> EscalationDecision:
        """Evaluate a ticket's SLA clock and return the next escalation decision."""
        current = now or datetime.now(timezone.utc)
        target = self.policy.target_for(ticket.priority)
        remaining_seconds, elapsed_ratio, breach_risk = self._compute_metrics(ticket, current)

        if ticket.state == EscalationState.RESOLVED:
            return EscalationDecision(
                ticket_id=ticket.ticket_id,
                priority=ticket.priority,
                previous_state=ticket.state,
                next_state=EscalationState.RESOLVED,
                remaining_seconds=remaining_seconds,
                elapsed_ratio=elapsed_ratio,
                breach_risk=0.0,
                requires_human_approval=False,
                target_role=ticket.assigned_role,
                reason="Ticket is already resolved; SLA clock stopped.",
                policy_version=self.policy.policy_version,
            )

        if elapsed_ratio >= 1.0:
            return EscalationDecision(
                ticket_id=ticket.ticket_id,
                priority=ticket.priority,
                previous_state=ticket.state,
                next_state=EscalationState.BREACHED,
                remaining_seconds=0,
                elapsed_ratio=elapsed_ratio,
                breach_risk=1.0,
                requires_human_approval=ticket.requires_human_approval,
                target_role=target.escalation_role,
                reason=f"SLA resolution target ({target.resolution_minutes}m) exceeded; auto-escalating.",
                policy_version=self.policy.policy_version,
            )

        if ticket.requires_human_approval and ticket.state != EscalationState.PENDING_APPROVAL:
            return EscalationDecision(
                ticket_id=ticket.ticket_id,
                priority=ticket.priority,
                previous_state=ticket.state,
                next_state=EscalationState.PENDING_APPROVAL,
                remaining_seconds=remaining_seconds,
                elapsed_ratio=elapsed_ratio,
                breach_risk=breach_risk,
                requires_human_approval=True,
                target_role=target.escalation_role,
                reason="High-impact action flagged; paused at human-approval gate.",
                policy_version=self.policy.policy_version,
            )

        if ticket.state == EscalationState.PENDING_APPROVAL:
            return EscalationDecision(
                ticket_id=ticket.ticket_id,
                priority=ticket.priority,
                previous_state=ticket.state,
                next_state=EscalationState.PENDING_APPROVAL,
                remaining_seconds=remaining_seconds,
                elapsed_ratio=elapsed_ratio,
                breach_risk=breach_risk,
                requires_human_approval=True,
                target_role=target.escalation_role,
                reason="Awaiting human approval before dispatch.",
                policy_version=self.policy.policy_version,
            )

        if elapsed_ratio >= self.policy.warning_ratio or breach_risk >= self.policy.warning_ratio:
            return EscalationDecision(
                ticket_id=ticket.ticket_id,
                priority=ticket.priority,
                previous_state=ticket.state,
                next_state=EscalationState.AT_RISK,
                remaining_seconds=remaining_seconds,
                elapsed_ratio=elapsed_ratio,
                breach_risk=breach_risk,
                requires_human_approval=False,
                target_role=target.escalation_role,
                reason=(
                    f"Breach risk ({breach_risk:.0%}) crossed warning threshold "
                    f"({self.policy.warning_ratio:.0%}); alerting {target.escalation_role}."
                ),
                policy_version=self.policy.policy_version,
            )

        return EscalationDecision(
            ticket_id=ticket.ticket_id,
            priority=ticket.priority,
            previous_state=ticket.state,
            next_state=EscalationState.OPEN,
            remaining_seconds=remaining_seconds,
            elapsed_ratio=elapsed_ratio,
            breach_risk=breach_risk,
            requires_human_approval=False,
            target_role=ticket.assigned_role,
            reason="Within SLA window; normal routing active.",
            policy_version=self.policy.policy_version,
        )

    def request_approval(self, ticket: TicketSnapshot, now: datetime | None = None) -> EscalationDecision:
        """Transition an active ticket into PENDING_APPROVAL."""
        if ticket.state not in _ALLOWED_APPROVAL_SOURCE_STATES:
            raise InvalidTransitionError(
                f"Cannot request approval from state '{ticket.state.value}'."
            )
        gated = TicketSnapshot(
            ticket_id=ticket.ticket_id,
            priority=ticket.priority,
            created_at=ticket.created_at,
            state=ticket.state,
            requires_human_approval=True,
            queue_load_factor=ticket.queue_load_factor,
            assigned_role=ticket.assigned_role,
        )
        return self.evaluate(gated, now=now)

    def apply_approval(
        self,
        ticket: TicketSnapshot,
        action: ApprovalAction,
        approver_role: str,
        now: datetime | None = None,
    ) -> EscalationDecision:
        """Apply a human-in-the-loop approval decision to a gated ticket."""
        if ticket.state != EscalationState.PENDING_APPROVAL:
            raise InvalidTransitionError(
                f"Cannot apply approval action '{action.value}' from state '{ticket.state.value}'."
            )
        current = now or datetime.now(timezone.utc)
        target = self.policy.target_for(ticket.priority)
        remaining_seconds, elapsed_ratio, breach_risk = self._compute_metrics(ticket, current)

        if action == ApprovalAction.APPROVE:
            next_state = EscalationState.ESCALATED
            reason = f"Approved by {approver_role}; escalated to {target.escalation_role}."
            role = target.escalation_role
        elif action == ApprovalAction.REJECT:
            next_state = EscalationState.OPEN
            reason = f"Escalation rejected by {approver_role}; returned to frontline queue."
            role = ticket.assigned_role
        else:
            next_state = EscalationState.AT_RISK
            reason = f"Reassigned by {approver_role} for prioritized handling."
            role = target.escalation_role

        return EscalationDecision(
            ticket_id=ticket.ticket_id,
            priority=ticket.priority,
            previous_state=ticket.state,
            next_state=next_state,
            remaining_seconds=remaining_seconds,
            elapsed_ratio=elapsed_ratio,
            breach_risk=breach_risk,
            requires_human_approval=False,
            target_role=role,
            reason=reason,
            policy_version=self.policy.policy_version,
        )

    def resolve(self, ticket: TicketSnapshot, now: datetime | None = None) -> EscalationDecision:
        """Mark a non-resolved ticket as RESOLVED and stop the SLA clock."""
        if ticket.state == EscalationState.RESOLVED:
            raise InvalidTransitionError("Ticket is already resolved.")
        current = now or datetime.now(timezone.utc)
        remaining_seconds, elapsed_ratio, _ = self._compute_metrics(ticket, current)
        return EscalationDecision(
            ticket_id=ticket.ticket_id,
            priority=ticket.priority,
            previous_state=ticket.state,
            next_state=EscalationState.RESOLVED,
            remaining_seconds=remaining_seconds,
            elapsed_ratio=elapsed_ratio,
            breach_risk=0.0,
            requires_human_approval=False,
            target_role=ticket.assigned_role,
            reason="Ticket resolved and SLA timer closed.",
            policy_version=self.policy.policy_version,
        )
