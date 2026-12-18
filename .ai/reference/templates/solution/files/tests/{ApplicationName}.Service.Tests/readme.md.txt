# {ApplicationName}.Service.Tests

Integration tests for `{ApplicationName}.Service.Api`. `CustomWebApplicationFactory` boots the real host in
process and replaces the database with the EF Core in-memory provider, so no server is needed. Each test
creates its own factory and therefore its own store. Run with
`dotnet test tests/{ApplicationName}.Service.Tests`.

## Security category

`Security/ScannerProbeTests` is tagged `[TestCategory("Security")]`. It requests every path in `Security/ScannerPaths.txt` (bot and scanner probes: secret files, framework leftovers, admin consoles, backups, traversal strings) in Development and in Production, and fails if any of them is answered with a success, a server error, or a response that discloses the server version or a stack trace. The path list is copied to the test output by the project file. The test also fails when the list holds fewer than 50 paths, so an emptied list cannot pass.

Run the category on its own:

```
dotnet test tests/{ApplicationName}.Service.Tests --filter "TestCategory=Security"
```

The suite must report at least one Security test. A run that reports zero Security tests has not checked this, and the check counts as not run. The canonical path list is maintained in the template repository's red-team library; the copy in this project is generated from it, so edit the canonical list rather than this copy.
