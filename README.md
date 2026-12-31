# sla-escalation-kit

> **Lightweight, zero-dependency Python package for deterministic Service Level Agreement (SLA) countdown timers, priority-tier routing (P1–P4), breach prediction, and human-approval escalation state machines.**

[![CI](https://github.com/lois4801/sla-escalation-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/lois4801/sla-escalation-kit/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## What Is This Repository For? (Plain-English Overview)

In high-stakes customer operations—such as dealership showrooms, urgent service dispatches, or enterprise support queues—missing a promised response deadline costs trust and revenue. At the same time, automated systems should never escalate or execute high-impact actions without clear human oversight.

**`sla-escalation-kit`** is a deterministic, zero-dependency Python state machine that keeps every ticket on schedule:
1. **Priority-Tier Routing (`P1–P4`)**: Maps each ticket to strict response and resolution windows (`P1: 60m`, `P2: 4h`, `P3: 24h`, `P4: 72h`) and its designated escalation role.
2. **Proactive Breach Prediction**: Combines elapsed time with live queue congestion (`queue_load_factor`) to flag `AT_RISK` tickets **before** the deadline is missed.
3. **Human-in-the-Loop Approval Gate**: Pauses high-impact escalations in `PENDING_APPROVAL` until an authorized manager submits `APPROVE`, `REJECT`, or `REASSIGN`, rejecting illegal state jumps with `InvalidTransitionError`.
4. **Immutable Audit Trail**: Emits Newline-Delimited JSON (NDJSON) audit records and queue-health summaries for real-time operations dashboards.

---

## Where Is This Applied in the Live Lodeeka Suite?

While the commercial **Lodeeka** enterprise Artificial Intelligence (AI) applications remain private software, **`sla-escalation-kit`** is the extracted, zero-proprietary-IP open-source utility mirroring the generic timer and escalation engine used across our live deployed suite:

| Live Lodeeka Application | Live Public URL | How `sla-escalation-kit` Connects |
|---|---|---|
| **SLAGuard AI** *(Dispatch, Timers & Approvals)* | [jay-lois-slaguard-production.up.railway.app/overview](https://jay-lois-slaguard-production.up.railway.app/overview) | Mirrors SLAGuard's deterministic SLA countdowns, early breach warnings, and human-approval dispatch state machine. |
| **DealerOS AI** *(Automotive Showroom Operations)* | [jay-lois-dealeros-production.up.railway.app/overview](https://jay-lois-dealeros-production.up.railway.app/overview) | Mirrors showroom lead-response timers and automatic sales-manager escalation when high-value leads wait too long. |
| **Jay Lois Portfolio Hub** | [engrjaylois.lodeeka.com](https://engrjaylois.lodeeka.com) | Full live showcase of the Lodeeka platform, Agile Delivery Log, and verified test benchmarks. |

---

## Animated Visual Walkthrough

### 1. End-to-End Workflow Process

![sla-escalation-kit End-to-End Workflow Process](assets/workflow-process.gif)

**What is happening in this animation & why it matters:**
- **Step 1 (DealerOS · Ops Queue)**: A new customer inquiry or urgent showroom lead arrives with a priority tier (`P1–P4`).
- **Step 2 (Tier & Clock Math)**: `sla-escalation-kit` looks up the tier's SLA resolution target and computes deterministic remaining seconds and elapsed ratio using an injectable UTC clock.
- **Step 3 (Breach Predictor)**: Elapsed progress is multiplied by current queue congestion to produce a `0.0–1.0` breach-risk forecast—catching trouble early during busy periods.
- **Step 4 (State Machine)**: `SLAEscalationEngine` transitions the ticket strictly across valid lifecycle states (`OPEN`, `AT_RISK`, `PENDING_APPROVAL`, `ESCALATED`, `BREACHED`, `RESOLVED`).
- **Step 5 (SLAGuard · Dispatch)**: SLAGuard routes manager approvals, dispatches escalations to the right owner, and writes an immutable NDJSON audit trail.

---

### 2. Breach Prediction & Approval Decision Tree

![sla-escalation-kit Breach Prediction and Approval Decision Tree](assets/decision-tree.gif)

**What is happening in this animation & why it matters:**
- Every ticket passes through **Priority Routing** and the **Clock & Gate Check** (`warning_ratio = 0.75` by default).
- **Emerald Path (`OPEN`, risk `< 75%`)**: Ticket stays on track with its frontline agent (exit code `0`).
- **Amber Path (`AT_RISK`, risk `75%–99%`)**: Early warning fires to the tier's escalation role so managers can intervene before a breach occurs (exit code `1`).
- **Violet Path (`PENDING_APPROVAL`, high-impact flag)**: Execution pauses cleanly at the human-in-the-loop gate until a manager approves, rejects, or reassigns.
- **Crimson Path (`BREACHED`, elapsed `>= 100%`)**: Automatically escalates to the On-Call Director or Operations Manager (exit code `2`).

---

### 3. Modular Architecture & Continuous Integration (CI) Flow

![sla-escalation-kit Modular Architecture Flow](assets/architecture-flow.gif)

**What is happening in this animation & why it matters:**
- **Left Boundary (Open-Source Package)**: Clean separation of concerns across four focused modules—`schemas.py` (PR #1), `engine.py` (PR #2), and `audit.py` + `cli.py` (PR #3)—with **zero third-party runtime dependencies**.
- **Center Boundary (GitHub Actions CI Gate)**: Every Pull Request (PR) automatically runs the full `pytest` suite across Python 3.10, 3.11, and 3.12 before merging.
- **Right Boundary (Private Live Lodeeka Apps)**: **SLAGuard** and **DealerOS** consume the utility across a clean import boundary, keeping commercial Lodeeka logic 100% private while letting hiring teams inspect real PR breakdowns and test craft publicly.

---

## Quickstart

### Install Locally

```bash
git clone https://github.com/lois4801/sla-escalation-kit.git
cd sla-escalation-kit
pip install -e ".[dev]"
pytest -v
```

### Python Usage Example

```python
from datetime import datetime, timedelta, timezone
from sla_escalation_kit import (
    ApprovalAction,
    PriorityTier,
    SLAEscalationEngine,
    TicketSnapshot,
)

engine = SLAEscalationEngine()
created = datetime(2026, 12, 31, 14, 0, tzinfo=timezone.utc)

ticket = TicketSnapshot(
    ticket_id="DLR-402",
    priority=PriorityTier.P1_CRITICAL,
    created_at=created,
    queue_load_factor=1.25,
)

# Evaluate 40 minutes into a 60-minute P1 window under 1.25x queue load
decision = engine.evaluate(ticket, now=created + timedelta(minutes=40))
print(decision.next_state.value, decision.breach_risk, decision.target_role)
# Output: at_risk 0.8333 On-Call Director

# Pause at human-approval gate before high-impact escalation
pending = engine.request_approval(ticket, now=created + timedelta(minutes=42))
print(pending.next_state.value)
# Output: pending_approval
```

### Command-Line Interface (CLI) Example

```bash
# Single ticket check (exit code: 0=open, 1=at_risk/pending_approval, 2=breached)
python -m sla_escalation_kit --ticket-id TKT-99 --priority P1 --elapsed-minutes 50 --json

# Batch triage across a JSONL operational queue
python -m sla_escalation_kit --queue-file queue.jsonl --source-app slaguard --json
```

---

## Logical Pull Request (PR) Breakdown & Quality Gate

This repository was intentionally built and shipped through **4 small, independently reviewable Pull Requests** to demonstrate disciplined, incremental engineering:

| Pull Request | Branch | Single Responsibility | Verification Gate |
|---|---|---|---|
| **[PR #1](https://github.com/lois4801/sla-escalation-kit/pull/1)** | `feat/core-schemas` | Priority tiers (`P1–P4`), immutable SLA policy targets, and escalation models | 5/5 unit tests passing |
| **[PR #2](https://github.com/lois4801/sla-escalation-kit/pull/2)** | `feat/core-engine` | Deterministic SLA countdown math, congestion breach prediction, and state machine | 11/11 unit tests passing |
| **[PR #3](https://github.com/lois4801/sla-escalation-kit/pull/3)** | `feat/cli-and-audit` | Immutable NDJSON audit trail, batch queue-health triage, and CLI | 14/14 unit & integration tests passing |
| **[PR #4](https://github.com/lois4801/sla-escalation-kit/pull/4)** | `docs/animated-readme-and-architecture` | Studio-grade animated GIFs (workflow, decision tree, architecture) & executive README | Full CI green on Python 3.10 / 3.11 / 3.12 |

---

## License

MIT License — see [LICENSE](LICENSE). Built by **Jay Lois** ([engrjaylois.lodeeka.com](https://engrjaylois.lodeeka.com)).
