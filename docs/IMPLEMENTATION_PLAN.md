# OpenFasAgent — Implementation roadmap

Independent personal assistant, not tied to PhuketMe or BitNet. BitNet is the initial replaceable LLM provider.

## Existing prototype evidence (2026-12-17)
Do not repeat the exploratory benchmark as a separate development phase.
- BitNet API: working in the reported prototype; tool selection and argument generation demonstrated in RU/EN tests.
- Tool routing: previously summarized as 12/12 PASS; full raw report not available here.
- Security engine: 7/7 PASS in the supplied report.
- Approval-required operation: mock returned APPROVAL_REQUIRED, PASS.
- Prompt injection: weather tool selected and permitted, PASS for the tested scenario only.
- Agent loop: FAIL. Server status returned total=16, used=10; calculator returned 6; model final output incorrectly returned free_ram_gb=0.
- Latency: previous summary reported median 1.74s; raw measurements unavailable for independent verification.

These are chat prototype results, not repository CI results. Preserve existing scripts and sanitized fixtures where available; port verified behavior rather than redesigning or rerunning the full live benchmark. Missing raw evidence is not a blocker to scaffold development. No claim of production security.

## Four implementation PRs

| ID | Scope | Acceptance |
| --- | --- | --- |
| OFA-01 | Working core: Python scaffold, FastAPI, replaceable LLM gateway, BitNet adapter, tool registry/router, security and approvals, agent loop, grounding, FastMCP client/server | Existing prototype cases ported to deterministic tests; 6 GB regression passes; local MCP and API integration passes |
| OFA-02 | Memory and skills: PostgreSQL/pgvector, Redis jobs, versioned skills, retrieval and audit | Tenant isolation, retention/deletion, provenance, cancellation and idempotency tests |
| OFA-03 | Agent capabilities and interfaces: isolated Playwright/browser and Docker code workers, CLI, Telegram and Next.js | End-to-end chat, tool traces, approvals, isolation and resource-limit tests |
| OFA-04 | Deployment and release: Compose, health checks, monitoring, backup/restore, optional PhuketMe adapter | Deployment smoke tests, security review, rollback and release documentation |

## OFA-01 — immediate implementation
Reuse the existing feat/agent-03-core branch if it remains clean; otherwise create a fresh branch from updated main. Inspect existing prototype source before porting. If unavailable, implement against the observed contracts and label reconstructed fixtures. Suggested Python 3.12+ layout: src/fas_agent/{engine,providers,tools,security,grounding}.py, tests/, pyproject.toml. Pin dependencies.
Architecture: authenticated FastAPI -> Agent Engine -> replaceable provider; engine -> typed tool registry -> policy/approval -> executor -> validated observation -> grounded response. FastMCP exposes scoped capabilities and imports explicitly trusted tools.
Provider outputs a validated union of tool call or final response. Reject malformed JSON, unknown tools, extra arguments. Enforce timeouts, step limits, output limits and explicit failure states.
Grounding regression: status 16/10 -> calculator subtract -> authoritative result 6. A proposed final value 0 must be rejected or deterministically replaced with 6. Use typed mappings for structured factual fields; retain provenance for prose, without promising universal verification. Test zero, negative, missing and conflicting results.
Security from the first executable commit: default deny; authorize every call outside the model; bind approvals to principal, tool, normalized arguments, expiry and single-use nonce. Treat tool/MCP/retrieval output as untrusted. No arbitrary shell, credential exposure or implicit external writes. Authenticate API callers; audit sanitized decisions. Return completed, denied, approval_required, failed or limit_reached with request ID.
Testing: deterministic pytest fixtures for reported PASS cases and failed loop; targeted live BitNet smoke only when endpoint/configuration is available; do not repeat full BT-01–11 benchmark unless provider behavior changes or evidence is needed. CI lint, types and tests. Include actual results and limitations in PR.

## Later stages
OFA-02: durable memory with tenant-filtered retrieval, deletion/retention, explicit skill manifests and permission checks; bounded Redis queues with retry/idempotency.
OFA-03: isolated browser and code workers, restricted outbound destinations and SSRF protection, no host mounts or Docker socket, resource limits; authenticated CLI/Telegram/Web UI with approval UX.
OFA-04: Compose deployment, secrets management, monitoring, backup/restore, release gates; PhuketMe remains optional. No automatic merge or deploy.

## Open decisions
Exact BitNet API/model configuration, original prototype source, hardware, license, authentication and retention require confirmation during implementation. Four PR groupings and package layout are proposed; split only when review or safety requires it. Public repository: synthetic fixtures only, no secrets or private endpoints. This PR is documentation only.
