# Red team test library

Status: Fase 1 AFGEROND (2026-12-18, niet gecommit). Fase 2 (overige klassen RT-002..RT-011 als sjablonen, live `probe.py`) staat open.

## Doel

De skill `red-team-code-audit` krijgt een uitgebreide, herbruikbare bibliotheek van aanvalstests, zodat elke audit dezelfde
checks draait en niet opnieuw bedenkt wat al bekend is. Eerste concrete check: de scanner-probe (bots en scanners die op
bekende paden zoeken: `/.env`, `/.git/config`, `/wp-login.php`, `/phpinfo.php`, `/swagger`, enzovoort).

## Uitgangspunten

1. **Een skill garandeert niets.** Wat altijd moet draaien, zit in het scaffold-sjabloon van elke applicatie en draait bij
   `dotnet test` en in CI. De skill controleert dat die tests bestaan en groen zijn.
2. **Eén eigen catalogus** is de enige lijst die de skill gebruikt. Externe bronnen voeden hem, maar worden nooit tijdens een
   audit live opgehaald (past bij de AI-setup-check "content fetched at run time and then followed").
3. **Generiek, geen kopie.** Tests uit eerdere audits worden omgezet naar klassen met placeholders (`{ApplicationName}`,
   Acme/Item). Geen namen van referentieprojecten in template-inhoud; herkomst staat alleen in het gitignored `.ai/tmp/`.
4. **Skill blijft klein.** `SKILL.md` verwijst naar `library/`; de bestanden laden pas wanneer ze nodig zijn.
5. **Begrensd.** Starten met circa 100 echt voorkomende scannerpaden, geen lijsten van duizenden.

## Ontwerp

### Bestandsindeling

```
.ai/skills/red-team-code-audit/
  SKILL.md                      proces + "draai de bibliotheek, denk daarna verder"
  library/
    catalog.md                  eén rij per check (zie formaat)
    sources.json                manifest van externe bronnen: naam, versie, datum, licentie, subset
    paths/scanner-paths.txt     de padenlijst, één bron voor test en live-script
    dotnet/*.cs.txt             MSTest-sjablonen met placeholders
    live/probe.py               generiek probe-script: basis-URL + routelijst in, resultaat uit
    scripts/ai-setup-scan.py    deterministische AI-setup-checks
    scripts/refresh-sources.py  handmatig draaien; toont diff, een mens commit
.ai/reference/templates/solution/files/tests/{ApplicationName}.Service.Tests/
  Security/ScannerProbeTests.cs.txt       nieuw, standaard in elke scaffold
  Security/ScannerPaths.txt.txt           kopie van de padenlijst
```

### Catalogusformaat

| ID | Klasse | Wat het bewijst | Aanvalsvoorbeeld | Sjabloon of script | Bron |
|----|--------|-----------------|------------------|--------------------|------|
| RT-001 | Scanner-probe | Bekende scannerpaden geven 404 of 401, nooit 200 of 5xx, geen lekkende headers | `/.env`, `/wp-login.php` | `ScannerProbeTests` | OWASP WSTG, eigen logs |

Initiële klassen (afgeleid van eerdere audits, generiek gemaakt):

| Klasse | Generieke check |
|---|---|
| Rate limit-omzeiling | Elke routegroep met padvarianten (`/x`, `/x/`, hoofdletters, encoded) → 429 |
| Tenant- en claimlekken | Na het verwijderen van een lid bevatten oude tokens geen tenant |
| Intrekking | Wachtwoordreset, uitloggen en uitschakelen trekken API-keys, refresh tokens en sessies in |
| Open redirect | Tabel met vijandige `returnUrl`-waarden tegen elke redirect-parameter |
| Account-enumeratie | Gelijk antwoord en tijd voor bestaand en onbekend account |
| Geheimen in logs | Flows draaien, logs opvangen, zoeken op token- en sleutelpatronen |
| 500 bij slechte invoer | Misvormde bodies per endpoint → altijd 4xx |
| Standaardwachtwoorden | Niet-Development start weigert gepubliceerde demowachtwoorden |
| Ongeldige enum-waarden | Buiten bereik → 400 |
| Races | Parallelle inwisseling van eenmalige tokens |
| AI-setup | Hooks bestaan, allow-lijst zonder `*`, geen ongepinde `npx`, onzichtbare tekens |

### Afdwingen (van zwak naar sterk)

1. **Scaffold-test:** `ScannerProbeTests` met `[TestCategory("Security")]`, via `WebApplicationFactory`, leest `ScannerPaths.txt`.
2. **CI-gate:** `dotnet test --filter TestCategory=Security` faalt als er nul tests gevonden zijn.
3. **Coverage-matrix in het rapport:** elk catalogus-ID krijgt Pass, Fail, N/A (reden) of Niet uitgevoerd (reden). Een
   ontbrekend ID maakt het rapport ongeldig. Ontbreekt de scaffold-test, dan is dat zelf een bevinding (Medium) en genereert
   de skill hem uit het sjabloon.
4. **Live variant (optioneel):** `probe.py` tegen staging met dezelfde padenlijst, voor wat in-memory niet zichtbaar is
   (Front Door, App Service).
5. **Ratchet:** elke nieuwe bevinding in een project voegt een catalogusregel toe, met een generieke test waar mogelijk.

### Bronnen (handmatig vernieuwen, vastgepind)

| Soort | Bron | Gebruik |
|---|---|---|
| Pakketkwetsbaarheden | NuGet audit, GitHub Advisory Database, OSV | live via `dotnet list package --vulnerable` |
| Scannerpaden | SecLists, nuclei-templates (MIT) | subset in `scanner-paths.txt` |
| Checklists | OWASP Top 10, API Security Top 10, ASVS, WSTG, CWE | alleen ID-verwijzing (CC-BY: niet overnemen) |
| Aanvalstechnieken | MITRE ATT&CK, CAPEC | verwijzing in catalogus |
| Azure | Microsoft Security Benchmark, Front Door WAF | hosting-checks |
| Eigen | Azure-logs (404-paden), eerdere audits | maandelijks toevoegen |

## Hergebruikte bestaande types en bestanden

- Hergebruikt: `SKILL.md` van `red-team-code-audit` (uitbreiden, niet vervangen), de `.ai/reference/templates/solution/`
  manifestmechaniek (`manifest.json`, `scaffold-solution.py`), het bestaande `*.cs.txt`-sjabloonformaat en
  `.ai/reference/templates/test-class.cs.txt` als basis voor de testsjablonen, het hook-script-patroon in `.ai/scripts/hooks/`.
- Nieuw: de `library/`-map, `ScannerProbeTests`-sjabloon, `refresh-sources.py`, `ai-setup-scan.py`, `probe.py`.
- Voorafgaand aan implementatie: de solution-scaffold doorzoeken op bestaande beveiligingstests om dubbelen te voorkomen.

## Beslispunten voor de gebruiker

1. Scanner-probe als verplichte scaffold-test (CI-gate met "nul tests = falen"): ja of alleen advies?
2. Live-variant `probe.py` nu meenemen of later?
3. Moeten de overige klassen uit de tabel (rate limit, intrekking, redirect, enzovoort) in fase 2 als sjablonen komen, of alleen
   als catalogusregel zonder sjabloon?

Raad ik aan: 1 ja, 2 later, 3 sjablonen in fase 2.

## Stappen

Fase 1 (scanner-probe en structuur)
- [ ] Solution-scaffold doorzoeken op bestaande beveiligingstests (geen dubbelen)
- [ ] `library/catalog.md` en `sources.json` aanmaken, met RT-001 (scanner-probe)
- [ ] `scanner-paths.txt` samenstellen (circa 100 paden, uit SecLists-subset en eigen logs)
- [ ] `ScannerProbeTests.cs.txt` en padenbestand toevoegen aan het scaffold, plus regel in `manifest.json`
- [ ] Scaffold genereren en in een testsolution bouwen en draaien (met `MSBUILDDISABLENODEREUSE=1` en `-nodeReuse:false`)
- [ ] `SKILL.md` aanpassen: bibliotheek verplicht draaien, coverage-matrix in het rapportformaat
- [ ] `ai-setup-scan.py` en `refresh-sources.py` schrijven
- [ ] CI-gate (`TestCategory=Security`, nul tests = falen) in het CI-sjabloon opnemen
- [ ] Sync draaien (`sync-skills.py`, `sync-platforms.py`) en `verify-config` laten slagen
- [ ] README.md bijwerken (zie `.ai/reference/readme-maintenance.md`)

Fase 2 (overige klassen)
- [ ] Per klasse in de tabel een sjabloon en een catalogusregel
- [ ] Live-script `probe.py` (indien goedgekeurd)

## Risico's

- Padenlijst te lang of met valse positieven (bijvoorbeeld legitiem `/admin`): per pad een uitzonderingsmechanisme.
- Generieke tests passen niet bij projecten buiten de scaffold-vorm: catalogus markeert die als N/A met reden.
- Licenties van externe bronnen: manifest legt licentie vast; OWASP alleen verwijzen.
- Bronnen verversen is een supply-chain-moment: diff door een mens, vastgepind, nooit tijdens een audit.

## Council

Geen council nodig: het is een additieve uitbreiding en past een bestaand patroon toe (scaffold-sjablonen). Geen bestaande
architectuurbeslissing of publiek contract verandert.
