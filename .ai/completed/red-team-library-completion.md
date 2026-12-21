# Red team library completion
**Status:** DONE
Started: 2026-12-21
Plan: .ai/plans/red-team-library-completion.md

## Steps
- [x] A: AI setup scan repaired, self-test extended
- [x] B: Scaffold tests corrected and extended, scaffold built and tested
- [x] C: Library templates written, each proven against a vulnerable and a safe sample
- [x] D: Catalogue, sources, SKILL.md and freshness check
- [x] Sync and all validators pass
- [x] Update README.md for the change

## Notes
- Scaffold weaknesses found, not fixed (decision for Ismail): every response sends `Server: Kestrel`; a Production 400 for a wrong JSON type names the .NET type; API responses expose the audit fields inherited from `BaseModel`.
- `dotnet test` on the scaffold rejects `-nodeReuse:false` (Microsoft.Testing.Platform). Build with it first, then test with `--no-build`.
- Not tested: a NUL character in a name against a real PostgreSQL database.
- Final check: a generated solution with the 23 templates added builds without warnings; 47 scaffold tests pass and 39 unfilled template tests are Inconclusive, as intended. All 16 validation suites pass.
- Not committed and not published. The templates ran filled in only against a sample host, not against a real application.
