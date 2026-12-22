# Template audit fixes
**Status:** DONE
Started: 2026-12-21

## Steps
- [x] Scaffold: application findings fixed, each with a regression test or validator check
- [x] Guidance: unsafe examples in skills, patterns and reference files corrected
- [x] Scripts and AI setup: migration, upgrade, permission rules and workflow credentials
- [x] Red team library: two new classes (RT-046, RT-047) and corrected test templates
- [x] Documentation aligned with the new defaults
- [x] Update README.md for the change

## What changed for a generated solution
- Outside Development a host starts only with real `AllowedHosts`, and with a default policy that has a usable scheme or `Security:AllowAnonymous=true`.
- PostgreSQL connections to another machine use `VerifyFull` unless the connection string sets an SSL mode.
- Forwarded headers are read only from configured proxies. The web head limits its pages per client address.
- `Status` is required on update. Responses no longer contain framework audit fields.
- Package lock files are on; commit them and restore with `--locked-mode` in CI.

## Not verified
- Container images, the local Aspire databases and the PostgreSQL container tests (no container runtime here).
- Azure resources, a real reverse proxy, MAUI on a device.
- The PowerShell permission rules in a live session.
