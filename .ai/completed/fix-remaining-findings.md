# Fix remaining red-team findings
**Status:** DONE
Started: 2026-12-16

## Steps
- [x] Council on scaffold security posture
- [x] A1: security and API skills
- [x] A2: database, MAUI, integration, devops, WinUI, Blazor skills
- [x] A3: blazor-fluentui, hugo, product-discovery leftovers
- [x] A4: patterns
- [x] A5: scripts, workflows, settings, process skills
- [x] Scaffold and rate-limit rules per council verdict
- [x] Update README.md for the change

## Notes
Source: .ai/tmp/red-team-audit-2026-12-16.md

## Council framing
**Trigger:** changes the existing security posture, and a documented pattern.
**Decision question:** What should the generated .NET solution and the documented API rules do by default for (1) who may call the API and web head exposed by the AppHost, (2) how request rate limits are applied and keyed, (3) when and under which database identity schema migrations run?
**Constraints:** a freshly scaffolded solution must still build, start locally and pass its tests without an external identity provider; follow `.ai/reference/critical-rules.md` and forbidden-tech; the Kiota client and UI heads must keep working; no new third-party dependency without need.
**Known options:** open
**Deadline:** none

# Council Record — scaffold-security-posture

**Status:** DECIDED (dissent reported to the user)
**Date:** 2026-12-16
**Trigger:** changes the existing security posture and a documented pattern
**Seats:** Design → architect (A); Security → security (B); Feasibility → developer (C)

## Positions
| Seat | Position (summary) | Confidence |
|---|---|---|
| A | No external endpoints, no auth, no guard; partitioned named policy; migrate in Development only | medium-high |
| B | No external endpoints; fail closed outside Development; partitioned limiter; migrate in Development only with separate identities | high on findings, medium on the guard |
| C | API internal only; opt-in auth; web head limiter; flag plus migrator connection string | high on facts, medium on behaviour |

## Decision
1. Remove `WithExternalHttpEndpoints()` from the API and the web head.
2. Outside Development, the API and web head refuse to start unless an authorization `FallbackPolicy` is configured or `Security:AllowAnonymous=true` is set. No scheme is scaffolded.
3. Named rate limit policy on route groups, partitioned by user subject, else remote IP (IPv6 by /64). Status 429 with Retry-After. Order: Authentication, RateLimiter, Authorization. No forwarded headers in code.
4. Migrate at startup in Development only, with no flag. Elsewhere a script or bundle runs in deployment under a schema-owner identity; document a data-only runtime role. The API never receives the DDL credential.
5. Map OpenAPI in Development only.

## Rationale
- Adopted: B and C (after cross-examination) the startup guard, with A's correction that it tests for a fallback policy rather than a registered scheme; A and B no web head limiter and no migrator connection string; A the named policy.
- Rejected: C's web head limiter (form submits travel over the SignalR circuit) and migration flag; C's opt-in auth module (never exercised by default tests); B's global limiter (B withdrew it) and lower write limit.

## Recorded dissent (verbatim)
> **A:** "I still prefer no guard, because the opt-out is likely to be set just to get a deployment green. This is my weakest disagreement: B's version, corrected this way, is defensible."

> **C:** "I still hold that the web head needs its own per-IP limiter for browser traffic."

> **C:** "Using one identity for DDL and runtime DML is the least-privilege gap this decision exists to close. The migrator and runtime connection strings can be introduced without a new project."

## Reopen conditions
- Both UI heads can get tokens locally without an external identity provider → reconvene on scaffolding authentication
- A supported deployment always sits behind one known proxy, or runs several replicas needing a shared limit → reconvene on rate limiting
- Teams have no deployment step that can run migrations → reconvene on migrations
