# Red team test library
Status: DONE (fase 1)
**Status:** DONE
Started: 2026-12-18
Plan: .ai/plans/red-team-test-library.md (phase 1 approved; scanner-probe mandatory, live probe.py later, other classes in phase 2)

## Steps
- [x] Solution-scaffold doorzoeken op bestaande beveiligingstests (geen dubbelen)
- [x] `library/catalog.md` en `sources.json` aanmaken, met RT-001 (scanner-probe)
- [x] `scanner-paths.txt` samenstellen (circa 100 paden, uit SecLists-subset en eigen logs)
- [x] `ScannerProbeTests.cs.txt` en padenbestand toevoegen aan het scaffold, plus regel in `manifest.json`
- [x] Scaffold genereren en in een testsolution bouwen en draaien (met `MSBUILDDISABLENODEREUSE=1` en `-nodeReuse:false`)
- [x] `SKILL.md` aanpassen: bibliotheek verplicht draaien, coverage-matrix in het rapportformaat
- [x] `ai-setup-scan.py` en `refresh-sources.py` schrijven
- [x] CI-gate (`TestCategory=Security`, nul tests = falen) in het CI-sjabloon opnemen (afgedekt in de test, validate-scaffold en readme; de scaffold heeft geen CI-sjabloon)
- [x] Sync draaien (`sync-skills.py`, `sync-platforms.py`) en `verify-config` laten slagen (sync en alle validators groen; de verify-config skill zelf niet gedraaid)
- [x] README.md bijwerken (zie `.ai/reference/readme-maintenance.md`)

## Notes
- Scaffold-onderzoek: `tests/{ApplicationName}.Service.Tests` heeft `CustomWebApplicationFactory`, `HealthEndpointTests`, `StartupGuardTests`; geen bestaande beveiligingstests met TestCategory "Security", dus geen dubbelen.
- De scaffold bevat geen CI-workflow (`.github/workflows/` hier is alleen voor de template-repo). De CI-gate wordt daarom: (a) de test faalt zelf bij een lege padenlijst, (b) `.ai/tests/validate-scaffold.py` controleert dat het sjabloon in het manifest staat, (c) de readme van Service.Tests documenteert `--filter TestCategory=Security`.
