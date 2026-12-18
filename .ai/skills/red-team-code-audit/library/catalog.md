# Red team test catalogue

The catalogue is the only check list the `red-team-code-audit` skill uses. Each row is one attack class. A row names the
property the check proves, an example attack, the template or script that runs it, and the sources it was derived from.
External sources feed the catalogue; the skill never fetches them during an audit (see `sources.json`).

## How to read this catalogue

- **ID.** `RT-NNN`, stable. Never renumber or reuse an ID, even when a row is removed; mark it retired instead.
- **Class.** The attack class the row covers.
- **What it proves.** The property that must hold. A test passes when the property holds and fails when it does not.
- **Attack example.** A concrete input or request that the check sends. Use generic samples (Acme, Item) only.
- **Template or script.** The file that runs the check. Placeholders such as `{ApplicationName}` are filled in when the
  scaffold is generated.
- **Source.** References by ID only (for example `OWASP API Top 10 API4:2023`, `CWE-770`, `MITRE ATT&CK T1110`). The
  text of a source is never copied into the catalogue.
- **Status.** Whether the check can run now (see below).

## Status values

- **Available.** A template or script exists in this folder. The audit runs it.
- **Phase 2 — catalogue only, no template yet.** The row describes the check and its sources. No template exists. The
  audit records the row as `Not run` with the reason, unless the model tests it by hand and records the evidence.

## Adding a row (ratchet)

Every new finding in any project becomes a row here, so the next audit checks it automatically. Steps:

1. Give the finding the next free ID. Choose a class name that describes the property, not the project.
2. Write the property, a generic attack example and the sources by ID.
3. Write a generic test where possible, under `library/` or the scaffold template folder. If no generic test is possible,
   record the row as `Phase 2 — catalogue only, no template yet` and say why in the report.
4. Remove project names, company names, real domains and customer data from the row before it is committed. Provenance
   stays in the gitignored `.ai/tmp/` folder.

## Coverage matrix rule

Every ID in this catalogue must appear in the audit report's coverage matrix with one result:

- `Pass`: the check ran and the property holds.
- `Fail`: the check ran and the property does not hold. The finding goes in the report.
- `N/A (reason)`: the check does not apply to this target. The reason is required.
- `Not run (reason)`: the check did not run. The reason is required.

A report with a missing ID is invalid. Adding a row to this catalogue therefore changes every later audit report.

## Catalogue

Unverified references: WSTG-CONF-04 and WSTG-INFO-08 (RT-001) and MITRE ATT&CK T1562.001 (RT-012) are not yet
verified against the primary sources. Check them by hand before relying on them.

| ID | Class | What it proves | Attack example | Template or script | Source | Status |
|----|-------|----------------|----------------|--------------------|--------|--------|
| RT-001 | Scanner probe | Known scanner paths return 404 or 401, never 200 or 5xx, and responses carry no server or framework header. Paths that are public by design are excepted per path, with a reason, in the path file. | `GET /.env`, `GET /.git/config`, `GET /wp-login.php`, `GET /phpinfo.php`, `GET /swagger` | Template `tests/{ApplicationName}.Service.Tests/Security/ScannerProbeTests.cs` (scaffold source: `.ai/reference/templates/solution/files/tests/{ApplicationName}.Service.Tests/Security/ScannerProbeTests.cs.txt`). Paths in `library/paths/scanner-paths.txt`. | OWASP WSTG WSTG-CONF-04, WSTG-INFO-08; own logs of unknown paths requested against hosted APIs (generic paths only) | Available |
| RT-002 | Rate limit bypass with path variants | Every route group that carries the rate-limit policy answers 429 for the same caller when the path varies by trailing slash, letter case or percent-encoding. | `GET /items/`, `GET /ITEMS`, `GET /%69tems` after the limit is reached on `/items` | Phase 2 — catalogue only, no template yet | OWASP API Top 10 API4:2023; CWE-770; CWE-178; MITRE ATT&CK T1110 | Phase 2 — catalogue only, no template yet |
| RT-003 | Tenant and claim leak after membership removal | After a member is removed from a tenant, tokens issued before the removal carry no access to that tenant's data. | Old token of a removed member calls `GET /tenants/{tenantId}/items` | Phase 2 — catalogue only, no template yet | OWASP API Top 10 API1:2023, API2:2023; CWE-639; CWE-284 | Phase 2 — catalogue only, no template yet |
| RT-004 | Revocation on credential change | Password reset, sign-out and account disable revoke API keys, refresh tokens and sessions issued before the change. | Reuse a refresh token or API key after `POST /account/password-reset` | Phase 2 — catalogue only, no template yet | CWE-1464; OWASP ASVS 5.0 V7 (session management); MITRE ATT&CK T1078 | Phase 2 — catalogue only, no template yet |
| RT-005 | Open redirect | Every redirect parameter (for example `returnUrl`, `redirectUri`, `next`) refuses hosts outside the allowed list. | `GET /login?returnUrl=https://evil.example` | Phase 2 — catalogue only, no template yet | CWE-601; OWASP Top 10 (2021 edition) A01 | Phase 2 — catalogue only, no template yet |
| RT-006 | Account enumeration | An existing and an unknown account get the same status code, body and approximate response time on sign-in, registration and reset. | `POST /account/reset` with a known and an unknown address; compare responses | Phase 2 — catalogue only, no template yet | CWE-204; MITRE ATT&CK T1087 | Phase 2 — catalogue only, no template yet |
| RT-007 | Secrets in logs | A flow that handles tokens, passwords or keys writes none of them to the log output. | Sign in with a known test password, capture log output, search for the token and password patterns | Phase 2 — catalogue only, no template yet | CWE-532; OWASP ASVS 5.0 V16 (logging) | Phase 2 — catalogue only, no template yet |
| RT-008 | 500 on bad input | Malformed bodies and parameters (wrong JSON type, missing fields, oversized values) on every endpoint return 4xx, never 500, and no exception text. | `POST /items` with body `{"name": 12}` or a truncated JSON document | Phase 2 — catalogue only, no template yet | CWE-20; CWE-209; OWASP API Top 10 API8:2023 | Phase 2 — catalogue only, no template yet |
| RT-009 | Default or published credentials outside Development | A host that is not in Development refuses to start while a demo or default credential is configured. | Start the host with `ASPNETCORE_ENVIRONMENT=Production` and the sample credential from the shipped configuration | Phase 2 — catalogue only, no template yet | CWE-1392; CWE-798; OWASP API Top 10 API2:2023 | Phase 2 — catalogue only, no template yet |
| RT-010 | Undefined enum values | A request that carries a value outside the enum's defined members is refused with 400 and is not stored. | `POST /items` with `"status": 99` | Phase 2 — catalogue only, no template yet | CWE-20 | Phase 2 — catalogue only, no template yet |
| RT-011 | Parallel redemption races | A one-time token, voucher or code can be redeemed once, even when N requests arrive at the same time. | Send 20 parallel `POST /codes/{code}/redeem` requests; exactly one succeeds | Phase 2 — catalogue only, no template yet | CWE-362; CWE-367; CAPEC-29 | Phase 2 — catalogue only, no template yet |
| RT-012 | AI setup scan | Hooks, allow lists, package sources and invisible characters in AI setup files raise no unreviewed risk: no `*` in an allow list, no unpinned `npx` or `uvx`, no zero-width or bidirectional characters, no hook that runs on start without a recorded reason. | An allow rule `Bash(*)`, a hook that starts a Node package runner for a package with no pinned version, or a zero-width space inside an instruction file | `library/scripts/ai-setup-scan.py` (run with `python .ai/skills/red-team-code-audit/library/scripts/ai-setup-scan.py`) | CWE-829; CWE-250; MITRE ATT&CK T1195.001, T1562.001 | Available |
