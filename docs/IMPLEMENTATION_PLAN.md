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

## Graphify-first architecture and two-Space MVP

Space 1: existing BitNet inference API. Space 2: lightweight OFA Python engine, no local LLM or GPU requirement. Prefer a free CPU Space with a supported SDK; verify account eligibility, SDK availability, API exposure, sleep behavior and quotas before deployment. Gradio API is a fallback if Docker/FastAPI hosting is unavailable; retain the same internal engine contract. Do not assume free Docker hosting or always-on service. Use Space secrets for credentials, authenticated calls, bounded retries and health checks. SQLite is acceptable for disposable MVP state only; ephemeral Space disk is not durable. Keep graph artifacts reproducible from public code and manifests; never index secrets or private user data. If free hosting is unavailable, document the blocker and run locally or on existing VPS without purchasing resources.

Graphify is the knowledge layer, not an authorization engine. Build a skills/tools/dependencies graph from AST extraction and declarative manifests. Use a version-pinned Graphify adapter and NetworkX (or compatible graph representation) to shortlist relevant tools and dependencies before LLM selection. Verify actual Graphify export schema and CLI capabilities; do not assume native runtime routing. Maintain typed registry as source of truth. Explicit manifest edges define capabilities, inputs/outputs, dependencies and risk; graph edges never grant permissions. Validate every candidate and execution independently. Fall back to bounded registry search if graph missing/stale; fail closed for unauthorized tools. Treat graph text as untrusted data. No semantic LLM indexing by default; optional deep analysis later.

Generate graph on tool/skill changes via CI or explicit command, validate schema and registry consistency, publish versioned sanitized artifact, load atomically at runtime. Test graph freshness, unknown nodes, malicious metadata, missing graph, deterministic shortlist and dependency cycles. Compare graph routing with baseline on existing RU/EN fixtures; record accuracy, candidate count, tokens and latency without claiming improvements before measurement.

## Four implementation PRs

| ID | Scope | Acceptance |
| --- | --- | --- |
| OFA-01 | Working core: Python scaffold, FastAPI, replaceable LLM gateway, BitNet adapter, tool registry/router, security and approvals, agent loop, grounding, FastMCP client/server, Graphify adapter/router, two-Space MVP | Existing prototype cases ported to deterministic tests; 6 GB regression passes; local MCP and API integration passes; graph routing and fallback tested; Space deployment smoke or documented hosting blocker |
| OFA-02 | Memory and skills: PostgreSQL/pgvector, Redis jobs, versioned skills, automated graph indexing, retrieval and audit | Tenant isolation, retention/deletion, provenance, cancellation and idempotency tests |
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
Free Space eligibility and supported SDK, Graphify version/export contract, exact BitNet API/model configuration, original prototype source, hardware, license, authentication and retention require confirmation during implementation. Four PR groupings and package layout are proposed; split only when review or safety requires it. Public repository: synthetic fixtures only, no secrets or private endpoints. This PR is documentation only.
