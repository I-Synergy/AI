# Template Frequently Asked Questions

This document captures common questions about using the I-Synergy AI Development Template with Claude Code.

**Last Updated:** 2026-11-21

---

## Q1: How will chat commands look like?

### Answer

You can interact with the template in three ways:

#### 1. Slash Commands (Skills)

Invoke specialized skills directly:

```
/dotnet-engineer          - .NET/C# development tasks
/unit-tester              - Write MSTest unit tests
/code-reviewer            - Review code for quality and architecture
/architect                - System design and architecture decisions
/product-discovery        - Product interview and discovery — capture what to build
/blazor-specialist        - Blazor UI development
/maui-specialist          - MAUI mobile app development
/playwright-tester        - E2E and UI testing
/database-migration       - EF Core migrations and database work
/integration-specialist   - External API integrations
/performance-engineer     - Performance optimization
/security                 - Security architecture and compliance
/api-security             - API security implementation
/software-security        - Application security practices
/technical-writer         - Documentation creation
/refactor                 - Bulk find-and-replace migrations across solution
/design-interrogation     - Structured design interviews and stress-testing
/skill-creator            - Create and improve Claude skills
/ubiquitous-language      - Capture domain vocabulary glossary
/usecase-specification    - Draft use case specs with Gherkin
/user-story               - Draft INVEST-validated user stories
/solution-generator       - Scaffold .NET solution from architecture doc
/vertical-slices          - Generate vertical slice blueprint JSON
/gap-review               - Validate solution against design decisions
/upgrade-template         - Upgrade existing project from template
/verify-config            - Audit AGENTS.md against actual codebase
/sync-platforms            - Sync platform junctions for skills, agents and instructions, and generate .claude/rules
```

#### 2. Natural Language Requests

Just describe what you want:

```
"Implement CQRS commands and queries for the {Entity} entity"
"Add API endpoints for {Entity} management"
"Write unit tests for Create{Entity}CommandHandler"
"Review the current domain structure"
"Optimize database queries in the {Domain} domain"
"Create E2E tests for the login flow"
"Stress-test my API design"
"Extract a ubiquitous language glossary from this spec"
```

The AI automatically:
- Recognizes the work type
- Loads relevant context files from `.ai/`
- Invokes appropriate skills
- Spawns agents if needed
- Follows all patterns and conventions

#### 3. Structured Task Requests

For complex work, provide structured details:

```
Implement {Entity} Domain

Requirements:
- Create entity, model, domain layer
- Implement CQRS commands (Create, Update, Delete)
- Implement queries (GetById, GetList)
- Add API endpoints
- Write unit tests

Domain: {Domain}
Entity: {Entity}
Properties: Name, Amount, StartDate, EndDate
```

---

## Q2: Do I need to reference the AGENTS.md file?

### Answer

**No, you do not need to reference AGENTS.md explicitly.**

It's automatically loaded and applied to every conversation in your AI tool.

### What happens automatically:

- Project rules from `{project}/AGENTS.md` (template configuration)
- Tool-specific config from `.claude/settings.json` or tool-scoped config
- Both are active in every session

### Just work naturally:

```
"Create a new {Entity} entity with CQRS handlers"
"Add API endpoints for {Entity}"
"Write unit tests for Create{ChildEntity}CommandHandler"
```

The AI will automatically follow all patterns, conventions, and rules defined in AGENTS.md.

### Only reference AGENTS.md if you want to:

- **Question a rule:** "why does AGENTS.md forbid MediatR?"
- **Update configuration:** "add a new pattern to AGENTS.md"

---

## Q3: Will agents be automatically created when needed?

### Answer

**Yes, agents are spawned automatically when needed.** You don't need to request them explicitly.

### When agents are spawned automatically:

- **Complex exploration** - "Find all usages of {Entity} entity across the codebase"
  - → Spawns `Explore` agent

- **Multi-step implementations** - "Implement complete CQRS for {Entity} domain"
  - → Spawns `general-purpose` agent

- **Parallel work** - "Review code AND run tests AND update docs"
  - → Spawns multiple agents in parallel

- **Large refactoring** - "Refactor all handlers in the {Domain} domain"
  - → Spawns task-specific agents

- **Research tasks** - "How is authentication currently implemented?"
  - → Spawns `Explore` agent

### What you'll see:

The AI will transparently inform you when spawning agents:

```
"I'll use an Explore agent to search the codebase for {Entity} entity usages..."
"Spawning a general-purpose agent to implement the CQRS handlers..."
"Creating parallel agents to handle testing and documentation..."
```

### Progress tracking:

All agents automatically:
- Write progress to `.ai/progress/{task-slug}.md`
- Report structured results
- Move completed work to `.ai/completed/`

### You control the process:

- Request specific approaches: "Search for this manually without agents"
- Ask for parallel work: "Run tests and build in parallel"
- Request agent usage: "Use an agent to explore the authentication flow"

### Bottom line:

Focus on **what you want done**, not **how** it gets done. The AI handles orchestration.

---

## Q4: How will the agent know which skill to use?

### Answer

Three systems work together automatically:

### 1. Skills

**Skills are invoked when:**

**User explicitly requests:**
```
/dotnet-engineer
/unit-tester
/code-reviewer
```

**User's request matches skill description:**
```
You: "Review this code for SOLID principles"
AI: [Recognizes code review → invokes code-reviewer skill]

You: "Write unit tests for Create{Entity}CommandHandler"
AI: [Recognizes testing → invokes unit-tester skill]

You: "Implement CQRS handlers for {Entity}"
AI: [Recognizes .NET development → invokes dotnet-engineer skill]

You: "Grill me on my API design"
AI: [Recognizes stress-test request → invokes design-interrogation skill]
```

**Matching logic:**
- **Keywords**: "review", "test", "implement", "optimize", "secure", "grill me", "stress-test"
- **Context**: Code review vs. development vs. testing vs. architecture
- **Scope**: Implementation vs. documentation vs. design

### 2. Agents (Autonomous Workers)

**Agents are spawned via Task tool for:**
- **Complex exploration** → `Explore` agent
- **Multi-step tasks** → `general-purpose` agent
- **Planning work** → `Plan` agent
- **Git operations** → `Bash` agent

These are different from skills — they're autonomous workers for complex tasks.

### 3. Context Files (Automatic Loading)

**Context files from `.ai/` are loaded based on Work-Type Context Mapping:**

```
Your request: "Implement CQRS for {Entity}"

AI automatically loads:
- .ai/skills/dotnet-engineer/SKILL.md
- .ai/patterns/cqrs-patterns.md
- .ai/reference/critical-rules.md
- .ai/reference/templates/command-handler.cs.txt
```

### Complete Decision Flow Example

```
You: "Add {Entity} entity with CQRS handlers and unit tests"

AI process:
1. Recognize work type: CQRS Implementation + Testing

2. Load context files automatically:
   - .ai/skills/dotnet-engineer/SKILL.md
   - .ai/patterns/cqrs-patterns.md
   - .ai/skills/unit-tester/SKILL.md
   - .ai/patterns/testing-patterns.md

3. Decide if skills needed:
   - Implementation work → May invoke dotnet-engineer skill
   - Testing work → May invoke unit-tester skill

4. Decide if agents needed:
   - Complex task → May spawn agent for exploration
   - Or handle directly if straightforward

5. Execute work following loaded patterns

6. Write progress to .ai/progress/
```

### You don't need to worry about it

Just make natural requests, and the AI handles:
- Skill invocation
- Agent spawning
- Context loading
- Pattern following
- Progress tracking

---

## Q5: Can this template learn from its usage?

### Answer

**Yes, the template can learn from its usage** through contextual memory and progressive documentation.

### How the Template "Learns"

#### 1. Session Context Memory

The template maintains a learning record in `.ai/session-context.md`:

```markdown
# Session Context

## Last Updated
2026-04-19

## Project Patterns Discovered
- {Entity} entity uses soft delete pattern (DeletedAt timestamp)
- All monetary amounts use decimal(18,2) precision
- Date ranges validated: EndDate must be > StartDate

## Architectural Decisions
- Decision: Use Redis for caching reference data
  Rationale: Reference data rarely changes, reduces DB load
  Date: 2026-04-19
```

**Every session:**
- **Reads** session-context.md at start (learns from past)
- **Updates** session-context.md at end (teaches future sessions)

#### 2. Completed Task Archive

Finished tasks move to `.ai/completed/` and serve as historical reference.

#### 3. Progressive Pattern Documentation

As project-specific patterns are discovered, they're documented in `.ai/project/` and `.ai/patterns/`.

### What Gets "Learned"

| What | Where | How |
|------|-------|-----|
| **Patterns discovered** | `session-context.md` | Updated each session |
| **Architectural decisions** | `completed/` archive | Decision records |
| **Domain-specific rules** | `.ai/project/domains.md` | Progressive documentation |
| **Common issues** | `session-context.md` | Blockers and solutions |
| **Code conventions** | `session-context.md` | Project-specific styles |

### Limitations

**The template does NOT:**
- ❌ Train the AI model itself (no fine-tuning)
- ❌ Persist memory across projects automatically
- ❌ Automatically detect patterns without guidance

**The template DOES:**
- ✅ Maintain session-to-session context
- ✅ Document discovered patterns
- ✅ Archive decision history
- ✅ Build institutional knowledge over time

---

## Q6: How do I upgrade an existing project when the template improves?

### Answer

Use the included upgrade script — it safely copies template-owned files while never touching your project-owned files.

```bash
# Interactive mode — review each changed file
python .ai/scripts/upgrade-template.py --source /path/to/template --target /path/to/YourProject

# Preview mode — see what would change, nothing written
python .ai/scripts/upgrade-template.py --source /path/to/template --target /path/to/YourProject --dry-run

# Skills only — copy new/updated skills without touching anything else
python .ai/scripts/upgrade-template.py --source /path/to/template --target /path/to/YourProject --skills-only

# Non-interactive — adds new documentation and skills, skips changed files, and lists new workflows and scripts
# without adding them (--allow-new-scripts adds them); applies no new hook, permission or setting (use in CI)
python .ai/scripts/upgrade-template.py --source /path/to/template --target /path/to/YourProject --non-interactive
```

### What gets updated vs. preserved

| Category | Examples | Behavior |
|----------|---------|---------|
| **Template-owned** | `.ai/skills/`, `.ai/agents/`, `.ai/patterns/`, `.ai/reference/`, `.ai/checklists/`, `.ai/tests/`, `.ai/scripts/` | Safely updated |
| **Project-owned** | `.ai/session-context.md`, `.ai/project/`, `.ai/progress/` | Never touched |
| **Template-managed** | `AGENTS.md` | Updated (diffed) — project-specific info goes in `.ai/project/` |
| **Scaffolded solution** (`src/`, `tests/`, root build files) | Not template-owned and not project-owned, so never read or written. `.gitignore` is the one overlap and is diffed. See `TEMPLATE-USAGE.md` |
| **Merged** | `.vscode/settings.json`, `.vscode/tasks.json`, `.claude/settings.json` | Never overwritten. Template keys are added, your values are kept on conflict (pinned Copilot keys excepted), comments survive, invalid JSON is not written. See `TEMPLATE-USAGE.md` |

The authoritative lists are `TEMPLATE_OWNED` and `PROJECT_OWNED` in `.ai/scripts/upgrade-template.py`; the table above is a summary.

Or invoke as a slash command:
```
/upgrade-template
```

---

## Q7: How do I run the validation tests?

### Answer

The template includes a validation suite that can be run via bash or pytest (VS Code Test Explorer).

#### Bash (works everywhere)

```bash
bash .ai/tests/run-all-tests.sh
```

#### Pytest (VS Code Test Explorer integration)

```bash
# Install pytest (use project-scoped pip config if on corporate network)
PIP_CONFIG_FILE=pip.ini pip install -r requirements-dev.txt

# Run all suites
python -m pytest .ai/tests/test_suite.py -v

# Run a single suite
python -m pytest .ai/tests/test_suite.py::test_yaml_frontmatter -v
```

Once pytest is installed, VS Code's Test Explorer panel shows every suite as a clickable test with inline failure output. The pytest wrapper also includes `validate-upgrade-script.py`, which `run-all-tests.sh` skips — pytest is the fuller run.

#### What each suite checks

| Suite | Checks |
|-------|--------|
| Directory Structure | Required dirs, SKILL.md presence, templates |
| YAML Frontmatter | name, description, allowed-tools in every SKILL.md |
| File References | All paths referenced in AGENTS.md and templates exist |
| Content Quality | Skills and patterns have sufficient content |
| Token Consistency | `{Entity}`, `{Domain}` etc. defined and used consistently |
| AGENTS.md References | No broken `.ai/` paths in AGENTS.md |
| Settings & Structure | `.claude/settings.json` structure, no stale paths |
| Copilot Integration | Adapter layout, skill sync and the Copilot runtime section are correct and in sync |
| Smoke Tests | All skills loadable, names and descriptions unique |
| Upgrade Script | Script classification and integration tests — pytest only |

The authoritative list of suites is in `.ai/tests/run-all-tests.sh` (bash) and `.ai/tests/test_suite.py` (pytest).

---

## Q8: Is there a VS Code extension for managing skills and agents?

### Answer

Yes. [AI Workspace Manager](https://marketplace.visualstudio.com/items?itemName=I-Synergy.aiworkspacemanager) is the supported way to set up a project. It solves the problem of a full catalog being too large to copy into every project: the extension lets you choose a preset or individual skills, agents and instructions, records the selection, installs only those items, and shows drift and upstream changes against the same resolver CI uses.

Install it from the Extensions view (search **AI Workspace Manager for VS Code**) or:

```bash
code --install-extension I-Synergy.aiworkspacemanager
```

The extension keeps its selection and tooling state in `.ai/ai.json`, `.ai/ai.lock.json`, `.ai/tooling.json`, `.ai/catalog/`, `.ai/installed/`, and `*.ai-installed.json`. Those paths are gitignored: they describe the current machine's installed selection, not template content. Only the installed items under `.ai/skills/`, `.ai/agents/` and `.ai/instructions/` are committed. Former prompts are skills now, so they install under `.ai/skills/`.

The selection covers skills, agents and instructions. `.ai/reference/`, `.ai/patterns/`, `.ai/checklists/`, `.ai/project/`, `.ai/scripts/` and `.ai/tests/` always come along, because `AGENTS.md`, the agents and the skills cite them by literal path.

After installing or changing a selection, run `python .ai/scripts/sync-platforms.py` so Claude Code and GitHub Copilot see the updated links and the generated `.claude/rules/`, then confirm there is no drift (`Installed` view, or the resolver's `sync --check`).

## Q9: What happened to Reasonix Code support?

### Answer

Reasonix Code support was removed because the client is no longer supported. The template targets Claude Code and GitHub Copilot only.

What changed:

- The `.reasonix/skills/` and `.reasonix/agents/` junctions and their `.gitignore` entries are gone.
- Documentation, the session-handoff pick-lists and `verify-config` list only Claude Code and GitHub Copilot.

Existing projects need no manual migration. `python .ai/scripts/sync-platforms.py` removes any `.reasonix/` junction it finds and reports how many legacy items it removed, and the upgrade script runs that sync after every upgrade.

## Q10: Why can't every tool just read `.ai/` directly?

### Answer

Because no agent supports it. Each tool hardcodes the project directories it scans, and
`.ai/` is never one of them:

| Tool | Project skill locations it scans |
|---|---|
| GitHub Copilot in VS Code | `.agents/skills`, `.github/skills`, `.claude/skills` |
| Claude Code | `.claude/skills` |
| OpenAI Codex and other skills-standard agents | `.agents/skills` |

There is no setting that adds `.ai/skills` to those lists (the old
`chat.agentSkillsLocations` setting is deprecated and applies only to the deprecated
Local harness). So a repo cannot both keep its content in `.ai/` and be discovered
natively — the adapter path has to exist.

The template's answer is **one copy, many links**:

- Every file lives once, under `.ai/`.
- `.claude/`, `.github/` and `.agents/` hold folder links (junctions on Windows,
  symlinks elsewhere), never copies.
- Links are gitignored, so they cost no repository space and cannot drift.
- `sync-platforms.py` creates them on Claude Code session start (a `SessionStart` hook),
  after an install or upgrade, from the **Link .ai into the paths tools read** VS Code task
  (run on demand, not on folder open), or manually. It repairs broken links and removes links
  belonging to unsupported tools.
- A skills or agents path that holds your own files gets one link per item next to them.
  A real directory with files at any other adapter path makes the sync print `CONFLICT`;
  it is never deleted — that would be the forbidden second copy.

If you see the same skill listed twice in VS Code, that is the Customizations editor
showing the two adapter paths it scans. Editing `.ai/` changes both, and each tool
resolves only its own path.

A single-tool checkout can avoid the extra paths entirely:

```bash
python .ai/scripts/sync-platforms.py --tools claude
```

#### Why `AGENTS.md` appears nowhere in that list

`AGENTS.md` and `.github/copilot-instructions.md` are **project instruction files**, not
customization items, so the Customizations editor never lists them — that is not the same
as being ignored. Copilot's supported project instruction files are
`.github/copilot-instructions.md` or `AGENTS.md`, and this template makes the answer
unambiguous by generating the Copilot file from `AGENTS.md`, with a validation test that
fails if the two diverge:

```bash
python .ai/scripts/sync-instructions.py        # AGENTS.md -> .github/copilot-instructions.md
python .ai/tests/validate-copilot.py           # asserts AGENTS.md is embedded verbatim
```

`AGENTS.md` stays the file you edit. Every other artifact — including the Copilot
instructions and all adapter paths — is generated from it or linked to `.ai/`.

#### Why not point VS Code at `.ai/` with settings?

Because those settings are editor-only. `chat.instructionsFilesLocations`,
`chat.promptFilesLocations`, `chat.agentFilesLocations` and `chat.hookFilesLocations` add
search locations for VS Code sessions and are forwarded to Agent Host harnesses, but
Copilot CLI, the Copilot app, the cloud coding agent and Claude Code do not read them —
so a settings-based setup would work in this window and fail everywhere else. Skills are
stricter still: `chat.agentSkillsLocations` is deprecated and Local-harness only, so no
setting makes `.ai/skills` visible to the Copilot harness. The adapter layer is the only
mechanism that behaves the same for every tool.

## Q11: Why does GitHub Copilot ignore the rules or the agents?

### Answer

The usual causes are on the Copilot side, not in the repository:

- **The model cannot run tool calls.** Sign in to GitHub Copilot, or choose a model that works in agent mode. A bring-your-own-key DeepSeek model in thinking mode fails with HTTP 400 (`reasoning_content` must be passed back), which ends the agent turn mid-loop.
- **The wrong agent is active.** In VS Code, select **orchestrator** in the agent dropdown. It has the delegation tool and runs the specialist agents, including any you install yourself. Run Subagent (Agent mode → Configure Tools) is only needed when you run a different agent.
- **A setting misleads.** `chat.agentFilesLocations: {"AGENTS.md": true}` does not load `AGENTS.md`, and `chat.agentSkillsLocations` is deprecated. The workspace settings in `.vscode/settings.json` are documented in `.ai/reference/copilot-integration.md` (section "VS Code workspace settings").

The template makes the instructions explicit: `.github/copilot-instructions.md` tells Copilot to read the session context and progress first, how to delegate, and how to hand off. Path-scoped rules in `.ai/instructions/` attach automatically. The full checklist, including how to confirm whether the hooks fire under Copilot, is in [Troubleshooting: Copilot ignores the rules or agents](.ai/reference/copilot-integration.md#troubleshooting-copilot-ignores-the-rules-or-agents).

## Q12: How do I add another entity?

### Answer

The scaffold renders one sample entity (`--entity`, default `Item`) and does not add entities later. To add one to a generated solution, copy the sample slice layer by layer, from the bottom up. Search the solution first and reuse any type that already exists (critical rule 16).

1. **`Common`**: the enumerations the entity needs. Plural names, except `*Status`. Give persisted enums explicit values (critical rules 11 and 24).
2. **`Entities`**: the entity class, with its EF Core configuration in its own file. No reference to `Models`.
3. **`Models`**: the request and response records, with Data Annotations on the requests (`Create{Entity}Request`, `Update{Entity}Request`, `{Entity}`). No reference to `Entities`.
4. **`Data.{Provider}`**: a `DbSet` property on `DataContext`. Then create a migration: `dotnet ef migrations add <Name> --project src/{Name}.Data.{Provider} --startup-project src/{Name}.Service.Api`.
5. **`Domains`**: one folder per operation under `Features/{Entities}/Commands` and `Features/{Entities}/Queries`, each file holding one type. Handlers end in `CommandHandler` or `QueryHandler`, accept a `CancellationToken`, and return models, never entities. The handlers are found by assembly scan, so no registration line is needed.
6. **`Services`**: an endpoints class for the entity, in the same style as `ItemsEndpoints`, with `.Produces` for every status code and `.WithValidation<T>()` on POST and PUT routes.
7. **`Service.Api`**: call the new `Map{Entities}Endpoints()` extension from `Program.cs`, next to `app.MapItemsEndpoints()`.
8. **`Clients`**: build `Service.Api` in Debug. Kiota regenerates `Api/` from the OpenAPI document. Commit the result (see Q15).
9. **Heads (optional)**: models and services in `App.Shared`, then view models and views in `App`, or pages in `App.Web`.
10. **Tests**: handler tests in `Domains.Tests`, endpoint tests in `Service.Tests`, and persistence tests in the `Data.*.Tests` project.

---

## Q13: Why is the layout flat?

### Answer

Every project sits directly under `src/` or `tests/` and is named `{Name}.{Layer}`: `Acme.Entities`, `Acme.Models`, `Acme.Domains`. There are no per-context folders. The reasons:

- **The layer rules show up in the project graph.** `Common` is shared by every layer (critical rule 13). `Entities` and `Models` never reference each other (critical rule 14), so a reference that breaks that rule is visible in a project file and in review.
- **Each layer has one project.** Names in the templates, the tests and the Kiota client stay predictable, and a new developer finds every layer in the same place.
- **Feature folders do the separation inside a layer.** Operations live in `Domains/Features/{Entities}/`, so entities stay apart without extra projects.
- **Nested context folders would multiply the layer projects.** Splitting a solution into bounded contexts changes the project structure, which is an architecture decision. `AGENTS.md` routes that through the architect skill and, when the decision is hard to reverse, the council (`.ai/reference/council.md`).

---

## Q14: How do I bump package versions in `package-versions.json`?

### Answer

`.ai/reference/templates/solution/package-versions.json` holds one entry per package: `id`, `version` and `groups`.

1. Edit the entry. Keep one entry per `id` (ids are unique regardless of case). Use only known groups: `core` and `tests` (always emitted), and the flag groups `sqlserver`, `postgres`, `apphost`, `maui`, `web`, `worker`, `sqlite-device`, `tests-acceptance` and `tests-ui`.
2. Check the template set: `python .ai/scripts/scaffold-solution.py --check-templates`.
3. Render into a scratch folder and run `dotnet tool restore`, `dotnet restore`, `dotnet build -nodeReuse:false` and `dotnet test`. `SCAFFOLD_BUILD_SMOKE=1` makes `validate-scaffold.py` restore, build and test the SQL Server and AppHost render for you.
4. Prefer stable versions. Keep a preview only when no stable release exists, and confirm the version exists on the feed you restore from.

A new version reaches only solutions rendered afterwards. An existing solution updates its own `Directory.Packages.props`, and the upgrade script never edits that file. The Kiota CLI and `dotnet-ef` versions are in the template file `.config/dotnet-tools.json`, and the SDK pin is in `global.json`; neither is in `package-versions.json`.

---

## Q15: Why is the Kiota output committed?

### Answer

The client in `src/{Name}.Clients/Api/` is source code of that project, not a build artifact. Committing it means:

- A fresh clone builds the client, the MAUI head and the web head without running the generator. The scaffold ships the Kiota output for the sample entity as templates, which is what makes the first build work.
- A change to the API contract shows up in review as a diff of `Api/` and `openapi/Acme.Service.Api.json`.
- CI and release builds do not need the Kiota tool.

A Debug build of `Service.Api` regenerates the client. The generator also writes `kiota-lock.json`, which holds a hash of the document. Kiota sorts members and `using` directives alphabetically, so for an entity whose names sort differently from `Item`, the first Debug build can reorder members in the generated models and request builders. The code is equivalent; only the order changes. To build without regenerating, pass `-p:{Name}GenerateApiClient=false` (for example `-p:AcmeGenerateApiClient=false`).

---

## Q16: How do I add a second database provider?

### Answer

The scaffold renders one provider per solution (`--database sqlserver` or `postgres`) and has no switch to add a second one later. To add the other provider by hand:

1. Copy the existing provider project (`Data.SqlServer` or `Data.Postgres`) to a new `Data.{Provider}` project: `DataContext`, `DataContextFactory` (for design-time migrations) and `Initializers/DatabaseInitializer`. Add the project to the solution file.
2. Copy the provider's tests project to a new `Data.{Provider}.Tests` project, and point it at the new provider.
3. Change the provider registration in `Service.Api/Program.cs` (the `Add{Provider}{Name}DataContext` call and its `Use...` options), and the AppHost resource if it runs the database locally.
4. Generate migrations inside each provider project. Migrations are provider specific and are not portable between providers.

Adding a provider changes persistence and host wiring, so treat it as an architecture decision: run the architect skill first. A choice that changes the persistence technology goes to the council (`AGENTS.md`).

---

## Q17: What MAUI heads build where?

### Answer

The `App` project lists its target frameworks depending on the host (`src/{Name}.App/{Name}.App.csproj`):

| Host | Target frameworks listed | Notes |
|---|---|---|
| Windows | `net11.0-windows10.0.26100.0`, `net11.0-android`, `net11.0-ios`, `net11.0-maccatalyst` | Android is always listed on Windows. The iOS and Mac Catalyst frameworks are listed on every non-Linux host, and building them needs their workloads |
| macOS | `net11.0-ios`, `net11.0-maccatalyst`, and `net11.0-android` when `ANDROID_HOME` is set | iOS and Mac Catalyst link and sign only with Xcode |
| Linux | `net11.0-android` when `ANDROID_HOME` is set; no head otherwise | iOS, Mac Catalyst and Windows are not listed |

To build a single head, pass its framework: `dotnet build src/{Name}.App -f net11.0-android`.

- The Windows head needs the Windows 10.0.26100 SDK, which comes with the Windows development workload in Visual Studio or with the standalone Windows SDK.
- The Android head needs the Android workload or SDK and a JDK.
- `App.Web` and `AppHost` have no workload requirement and build on any host.

---

## Key Takeaways

1. **Interaction is flexible** - Use slash commands, natural language, or structured requests
2. **AGENTS.md is automatic** - No need to reference it explicitly
3. **Agents are automatic** - Spawned when needed, you just focus on what to do
4. **Skills are smart** - AI recognizes work type and invokes appropriate skills
5. **Template learns** - Through session context and progressive documentation
6. **Safe to upgrade** - The upgrade script preserves all project-owned files

## Quick Start Tips

1. **Start naturally**: Just describe what you want
2. **Install a selection, not the catalog**: Use AI Workspace Manager (or a preset) so the project carries only the skills and agents it needs
3. **Trust the system**: It handles skill selection and agent spawning
4. **Document learnings**: Explicitly ask to document patterns and decisions
5. **Review regularly**: Consolidate session context into permanent docs
6. **Upgrade regularly**: Run the upgrade script when the template improves

---

**For more details, see:**
- [README.md](README.md) - Comprehensive overview
- [AGENTS.md](AGENTS.md) - Orchestration file (automatically loaded)
- [TEMPLATE-USAGE.md](TEMPLATE-USAGE.md) - Detailed usage guide
- [.ai/session-context.md](.ai/session-context.md) - Session memory (template)
