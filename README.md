<div align="center">

<img src="assets/hero-banner.svg" alt="sla-escalation-kit — Crimson Obsidian & Signal Gold" width="1000">

<br/>

[![CI](https://github.com/lois4801/sla-escalation-kit/actions/workflows/ci.yml/badge.svg?style=flat-square)](https://github.com/lois4801/sla-escalation-kit/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-180F11?style=flat-square&labelColor=EAB308)
![Dependencies](https://img.shields.io/badge/dependencies-0%20runtime-1E293B?style=flat-square)
![Tests](https://img.shields.io/badge/tests-22%20passing-10B981?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-334155?style=flat-square)

<p><strong>SLA Escalation & Approval State Kit</strong> — Deterministic P1–P4 SLA state machine with dynamic queue-load risk scoring, human-approval gating, invalid-transition guards, and NDJSON queue audits.</p>

</div>

---

## 1. Architecture & Workflow Visuals

### Visual 1: Architecture Flow

<div align="center">
  <img src="assets/architecture-flow.gif" alt="sla-escalation-kit — Architecture Flow" width="940">
</div>

**What this visual shows and why it matters:** Shows incoming tickets evaluated against P1–P4 SLA targets and live queue load, routing through Human Approval Gates when required and emitting NDJSON queue health records.

### Visual 2: Decision Tree

<div align="center">
  <img src="assets/decision-tree.gif" alt="sla-escalation-kit — Decision Tree" width="940">
</div>

**What this visual shows and why it matters:** Maps elapsed SLA ratio, priority tier, and approval flags to exact OPEN, AT_RISK, PENDING_APPROVAL, ESCALATED, BREACHED, and RESOLVED transitions.

### Visual 3: Workflow Process

<div align="center">
  <img src="assets/workflow-process.gif" alt="sla-escalation-kit — Workflow Process" width="940">
</div>

**What this visual shows and why it matters:** Demonstrates batch queue evaluation, breach-risk prioritization, and operator approval workflows.

---

## 2. Why This Matters

Support and operations queues breach SLAs when escalation logic is buried in fragile ad-hoc rules without state-transition safety or human approval tracking. This library provides a pure-Python deterministic state machine that computes breach risk under live queue load, enforces valid approvals, and outputs NDJSON queue health audits.

---

## 3. Module & Capability Matrix

| Module | Core Primitives | Guarantees & Failure Modes Handled |
| --- | --- | --- |
| `engine.py` | SLAEscalationEngine, InvalidTransitionError | Evaluates P1–P4 SLA clocks, queue-load multipliers, approval requests, and safe state transitions |
| `audit.py` | evaluate_queue, serialize_ndjson, QueueHealthSummary | Batch queue health rollups and structured NDJSON audit export |
| `schemas.py / cli.py` | PriorityTier, EscalationState, SLAPolicy, sla-escalation CLI | Typed ticket snapshots, configurable SLA targets, and CLI runner |

---

## 4. Quickstart & Runnable Walkthrough

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
sla-escalation --help
```

---

## 5. Verification & Quality Summary

| Check | Status | Details |
| --- | --- | --- |
| Automated Test Suite | Passing (`22` tests) | Covers core paths, boundary conditions, failure/recovery, adversarial inputs, and CLI smoke tests |
| Visual Identity | Bespoke Luxury Theme | `Crimson Obsidian & Signal Gold` animated SVG hero (`assets/hero-banner.svg`) + animated workflow visual(s) |
| Runtime Footprint | `0 runtime` | Deterministic, local-first execution with reproducible seeds |
| Security & IP Hygiene | Verified (`0` leaks) | Zero secrets, zero private URLs, zero external credentials — see [`SECURITY.md`](SECURITY.md) |

---

## 6. Security & Scope Boundary

This repository is strictly a **standalone, synthetic open-source reference kit** designed for reproducible engineering verification, architecture evaluation, and CI testing. It contains **no production credentials, no private endpoints, and no proprietary application internals**. See [`SECURITY.md`](SECURITY.md) for responsible disclosure guidelines and [`LICENSE`](LICENSE) for MIT licensing terms.
## Multi-Language Implementations

Alongside the primary Python package in `src/`, this repository includes native, zero-dependency ports of its core domain engine under `implementations/`:

| Language | Folder | Local Verification Command |
| :--- | :--- | :--- |
| **TypeScript** | `implementations/typescript/` | `node --test implementations/typescript/index.test.ts` |
| **Go** | `implementations/go/` | `cd implementations/go && go test ./...` |
| **Java 21** | `implementations/java/` | `javac implementations/java/*.java && java -cp implementations/java CoreEngineTest` |
| **C11** | `implementations/c/` | `gcc -std=c11 -Wall -Wextra -Werror implementations/c/test_core.c -o /tmp/test_core && /tmp/test_core` |
| **C# / .NET 8** | `implementations/csharp/` | `dotnet test implementations/csharp/CoreEngine.csproj` |
| **SQLite SQL** | `implementations/sql/` | `sqlite3 :memory: < implementations/sql/schema.sql` |
