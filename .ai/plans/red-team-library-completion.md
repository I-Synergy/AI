# Red team library completion (phase 2)

Status: APPROVED by Ismail on 2026-12-21 (make the list as complete as possible, cover recent weaknesses). Local only; publishing is a separate decision.
Follows `.ai/plans/red-team-test-library.md`.

## Goal

A review with `red-team-code-audit` tests every application on current weakness classes and known vulnerable packages, and
says clearly what it did not test.

## Status values (replace "Phase 2 — catalogue only, no template yet")

- **Available**: runs as it stands (scaffold test, script or command).
- **Template**: a generic test exists in `library/dotnet/`. The audit adapts it to the target and runs it.
- **Manual**: no generic test is possible. The row gives the procedure; the audit records evidence.

## New catalogue IDs

RT-013 object-level authorization; RT-014 function-level authorization and anonymous endpoint inventory; RT-015 mass
assignment and excessive data exposure; RT-016 SQL and NoSQL injection; RT-017 command, template and log injection; RT-018 XSS;
RT-019 CSRF; RT-020 SSRF; RT-021 file upload; RT-022 path traversal; RT-023 unsafe deserialization and XXE; RT-024 JWT
validation; RT-025 OAuth and OIDC flows; RT-026 brute force, lockout and MFA bypass; RT-027 CORS; RT-028 security headers and
cookies; RT-029 TLS and cryptography; RT-030 known vulnerable dependencies; RT-031 CI and build supply chain; RT-032 unbounded
resource consumption; RT-033 business flow abuse; RT-034 webhooks and consumed APIs; RT-035 security logging; RT-036 fail-open
on errors; RT-037 prompt injection in the application; RT-038 excessive agency and MCP tools; RT-039 AI output handling and
data isolation; RT-040 host header, cache poisoning and request smuggling; RT-041 secrets in repository and history; RT-042 API
inventory; RT-043 WebSocket, SignalR and SSE; RT-044 cloud and infrastructure configuration; RT-045 client app storage.

## Work packages (disjoint files)

- **A. AI setup scan:** `library/scripts/ai-setup-scan.py`.
- **B. Scaffold tests:** `library/paths/`, `.ai/reference/templates/solution/` (Service.Tests, manifest, readme),
  `.ai/tests/validate-scaffold.py`. Fixes RT-001; adds RT-002, RT-008, RT-010, RT-014, RT-015 (mass assignment) and RT-027.
- **C. Library templates:** `library/dotnet/`. RT-003 to RT-007, RT-009, RT-011, RT-013, RT-016, RT-018 to RT-024, RT-026,
  RT-028, RT-032, RT-034, RT-036, RT-043.
- **D. Catalogue and freshness:** `library/catalog.md`, `library/sources.json`, `SKILL.md`, `README.md`, other scripts.

## Freshness

- Known vulnerable packages: `dotnet list package --vulnerable --include-transitive` during the audit (already in the skill).
- Weakness classes: the catalogue carries a review date; an audit reports a catalogue older than 90 days as a finding.
  Lists are still refreshed by a person, never fetched during an audit.

## Reused

The scaffold `CustomWebApplicationFactory`, `StartupGuardExtensions.AllowAnonymousKey`, `RateLimits`, the `*.cs.txt` format,
the manifest mechanism and the existing scan and refresh scripts. The scaffold application code keeps its security posture;
only tests are added.
