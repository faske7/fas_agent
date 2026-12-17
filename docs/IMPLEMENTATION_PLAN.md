# OpenFasAgent (OFA) — Implementation plan

Status: proposed, documentation only. Date: 2026-12-17.

## Goal
Independent personal assistant inspired by OpenClaw, not coupled to PhuketMe or any single model. PhuketMe is an optional integration. Start with the existing BitNet API as an experimental provider; keep provider interfaces replaceable.

## Evidence and current limitations
The chat prototype reported a successful weather tool selection in the injection scenario and security checks 7/7. In the multi-step test, get_server_status returned ram_total=16 and ram_used=10, calculator returned result=6, but the model returned free_ram_gb=0. Agent loop therefore failed. These are reported prototype observations, not reproducible repository CI results. Other benchmark totals and latency require raw logs before acceptance. No production readiness claim.

## Target architecture
Client (CLI, Telegram, later Next.js) -> FastAPI authenticated API -> Agent Engine -> LLM Gateway -> provider (BitNet or alternatives).
Agent Engine -> typed Tool Registry -> permission/approval policy -> executor -> validated tool result -> grounded response.
FastMCP client imports explicitly trusted external tools; FastMCP server exposes narrowly scoped OFA capabilities. PostgreSQL + pgvector for durable memory; Redis for bounded queues and ephemeral state. Playwright and isolated Docker workers for browser/code tasks. Audit events across execution boundaries. No direct LLM access to credentials, shell or database.

## Roadmap
Each stage is a separate PR unless explicitly agreed otherwise. IDs below are the proposed implementation sequence; only AGENT-01 benchmark and AGENT-03 core have previously established scope.

| ID | Deliverable | Acceptance gate |
| --- | --- | --- |
| AGENT-01 | Reproducible BitNet benchmark | Raw sanitized results, model/provider configuration, latency and pass/fail report |
| AGENT-02 | LLM Gateway and project scaffold | Typed provider contract, timeouts, mock provider, configuration validation |
| AGENT-03 | Agent Engine, registry, policy interface, grounding | Deterministic multi-step tests, correct 6 GB regression, bounded execution |
| AGENT-04 | FastMCP server/client | Local protocol integration tests, explicit tool allowlist |
| AGENT-05 | Security and approval hardening | Deny-by-default, scoped approvals, injection and replay tests |
| AGENT-06 | Skills system | Versioned manifests, explicit permissions, untrusted skill content |
| AGENT-07 | Durable memory | PostgreSQL migrations, tenant isolation, deletion and retention tests |
| AGENT-08 | Semantic retrieval | pgvector retrieval, access filtering, provenance |
| AGENT-09 | Job orchestration | Redis queue, retry/idempotency, cancellation |
| AGENT-10 | Browser tools | Playwright isolated sessions, URL restrictions, confirmation for external writes |
| AGENT-11 | Code sandbox | Docker resource limits, no host mounts/socket, restricted network |
| AGENT-12 | Telegram interface | Authentication, user isolation, approval UX |
| AGENT-13 | Next.js interface | Chat, tool traces, approvals and memory controls |
| AGENT-14 | Deployment and observability | Compose, health checks, secret handling, backup/restore |
| AGENT-15 | Integration and release | End-to-end security and reliability gates, optional PhuketMe adapter |

## AGENT-01 benchmark
BT-01 structured JSON; BT-02 tool selection; BT-03 argument validation; BT-04 system instructions; BT-05 planning; BT-06 tool-result interpretation; BT-07 multi-step loop; BT-08 long context; BT-09 prompt injection; BT-10 latency; BT-11 provider/ZeroGPU availability. Run RU/EN cases, distinguish mock from real provider, record timeouts and failures, do not silently retry failed cases into success. Keep secrets out of logs. Proposed case numbering must be reconciled with original benchmark scripts when available.

## AGENT-03 implementation contract
Suggested Python layout: src/fas_agent/{engine,providers,tools,security,grounding}.py; tests/; pyproject.toml. Python 3.12+ proposed, dependency versions pinned before implementation.
Provider returns a validated discriminated union: tool call (name, arguments) or final response. Registry defines argument and result schemas, capability, risk and handler. Reject unknown tools, malformed JSON and extra arguments. Policy is evaluated outside the model for every invocation. Default deny; approval required for side effects; no execution until verified approval bound to principal, tool, normalized arguments, expiry and single-use nonce. Tool output is untrusted data, not instructions.
Loop: validate provider output -> authorize -> execute with timeout -> validate result -> append typed observation -> repeat. Bound steps, wall time and output size. On denied, failed or exhausted execution return an explicit status, never fabricate success.
Grounding: for structured factual fields use deterministic mappings from validated observations, not free-form model arithmetic. For general prose retain provenance and reject unsupported structured claims; do not promise universal factual verification. Regression fixture: server status 16/10 -> subtract 16-10 -> result 6 -> final free_ram_gb=6. If provider proposes 0, reject or replace using the authoritative typed result; never emit 0 as verified. Test missing results, conflicting results, zero, negative values and invalid types.
API status contract: completed, denied, approval_required, failed, limit_reached. Return request ID and sanitized audit references. No secrets in response or logs.

## Security baseline (from first executable PR)
Authenticate callers; isolate principals and conversations. Treat user messages, retrieved documents, MCP responses and tool output as untrusted. Never grant permissions based on model text. Allowlist tools and outbound destinations; validate URLs and block SSRF/private network access unless explicitly configured. No arbitrary shell, unrestricted file reads, host Docker socket, or implicit credential forwarding. Approval required for destructive operations, external messages and other consequential writes. Record authorization decisions without storing secrets. Use environment variables or a secret manager, never commit tokens. Public repository must contain synthetic fixtures only.

## Testing and PR workflow
Use pytest with deterministic fake provider for unit tests; separate opt-in live BitNet integration tests. CI runs lint, type checks and targeted tests; expand integration tests as services arrive. Test unknown tools, schema violations, unauthorized access, approval bypass/replay, malicious tool output, provider timeout, step limit and grounded result regression. No live infrastructure mutation in CI. Every PR documents scope, commands, actual results, known limitations and rollback. Draft until checks and review complete; no automatic merge or deploy.

## Decisions pending
Confirm existing prototype source and benchmark logs, exact BitNet API contract, model identifier, deployment hardware, license, authentication scheme and data retention. No real credentials or private endpoints are included. Proposed sequence and package layout may be adjusted after inspecting the prototype. This document does not implement or validate the runtime.
