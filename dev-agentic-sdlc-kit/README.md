# dev-agentic-sdlc-kit

**Teach your AI coding assistant to work like a careful senior engineer.**

![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue) ![Skills: 16](https://img.shields.io/badge/skills-16-orange) ![Status: pre-release](https://img.shields.io/badge/status-pre--release%20v0.1.0-lightgrey)

## Project summary

A set of 16 portable AI-agent skills that make AI coding assistants (Claude Code, Kiro, GitHub Copilot, Gemini CLI, OpenAI Codex and Cursor) follow a safe, context-light, evidence-based delivery workflow. It gives them a private project profile, on-demand project knowledge and read-only access to your real tools, from requirements to root-cause analysis and release notes.

## Why this kit

AI assistants are fast, but they often jump straight to code. This kit gives them a process to follow: understand the ticket, design, plan the tests, build, review, and find the real root cause of a bug. It also sets safe limits. The AI reads your tickets, logs and databases, but it does not change them unless you allow it.

One copy of the skills installs into **Claude Code, Kiro, GitHub Copilot, Gemini CLI, OpenAI Codex and Cursor**.

**Three principles guide the design**

- **Lighter context.** Load only what the current task needs. A short project index points to topic notes that open on demand.
- **Lower token use.** Reuse saved notes and fetched tickets instead of loading or fetching them again.
- **Better accuracy.** Give the AI your real architecture, rules and logs, and require evidence for every claim.

> **Status:** pre-release v0.1.0. The skills pass format and content checks, and the installer and setup are tested. The skills have not yet been run inside each AI tool.

## How it works

![dev-agentic-sdlc-kit architecture: context layer, AI coding tool and skills, MCP layer and your tools](docs/images/architecture.png)

- **Context layer (left).** Your private profile, a generated project instructions file, a short knowledge index, saved copies of tickets and pages, and log locations. The AI loads only what the task needs.
- **AI coding tool and skills (centre).** You stay in your usual tool. The 16 skills give it a method for each stage: requirements, design, test plan, implementation, tests, review, root cause, data fixes and release notes. A person approves high-impact changes. Specialized agents are planned and not built yet.
- **MCP layer (right).** Git, Jira, Confluence, Splunk, CloudWatch and the databases, read-only by default, with an access level for each environment.
- **Security and governance (bottom).** Strict defaults. Production is "ask" or "human-run".

## Key features

- **16 focused skills** that cover the delivery lifecycle. They use the open [Agent Skills](https://agentskills.io/specification) format.
- **Works with six AI tools.** One installer, one copy of each skill.
- **Setup in a few minutes.** It reads your project files (it never runs them), proposes your stack, and asks you to confirm.
- **Works for any project.** Skills use plain names like "issue tracker (read)". Your tools and rules live in a private profile.
- **Project instructions file.** Setup writes a short summary for the AI: your repositories, where the logs are, and the safety rules. Kiro calls it a steering file, and one command can place it in `.kiro/steering/`.
- **Project knowledge index.** A short index points to topic notes and saved copies of tickets and pages. The AI opens only what the task needs.
- **Access per environment.** Set what the AI may do in QA, staging and production: run it, ask first, or write it for a person to run.
- **Safe by default.** Read-only toward trackers, databases and Git. Data-fix scripts are written for a person to review. The skill never runs them.
- **Checked by machine.** A validator, a secret scanner and 406 tests keep the skills, docs and settings consistent.
- **Lightweight.** Python standard library only. No dependencies. No network calls.

## Skills and capabilities

| Stage | Skill | What it does |
|---|---|---|
| Shared rules | `engineering-principles` | Engineering discipline, safety rules, writing style and the profile format. Every other skill relies on it. |
| Setup | `project-setup` | Sets the kit up for a project in chat and writes the profile after you approve. |
| Lifecycle | `feature-lifecycle` | Moves one ticket through the stages, one gated stage at a time. |
| Plan | `feature-requirements` | Turns a ticket into testable requirements and a ready or not-ready decision. |
| | `feature-design` | Compares approaches and produces a small, complete design. |
| | `feature-test-plan` | Works out the minimum tests, the blast radius and the regression scope. |
| Build | `feature-implementation` | Makes the smallest complete change, behind an evidence gate and quality gates. |
| | `unit-testing` | Writes or reviews focused unit tests. |
| | `dev-testing` | Records local testing and prepares the QA handoff. |
| Review | `pr-review` | Reviews a PR with severity labels, a checklist and security checks. |
| | `adversarial-review` | Tries to break the change after the normal review. |
| Analysis | `defect-analysis` | Finds the root cause from real code, with strict confidence rules. |
| | `log-analysis` | Reads logs to build a timeline, find the first error and follow one request across services. |
| | `code-flow-tracing` | Traces a flow from the screen or API to storage, with file paths and line numbers. |
| Data | `datafix` | Writes reviewable PostgreSQL or Oracle data-fix scripts, with a linter. |
| Release | `release-notes` | Drafts release notes from tickets and Git history, for a person to review. |

## Supported AI tools

| Tool | Skills folder | Instructions file | Checked against the tool's docs |
|---|---|---|---|
| Claude Code | `.claude/skills` | `CLAUDE.md` (imports `AGENTS.md`) | Yes |
| Kiro | `.kiro/skills` | `AGENTS.md` | Yes |
| GitHub Copilot | `.agents/skills` | `AGENTS.md` | Yes |
| Gemini CLI | `.agents/skills` | `GEMINI.md` (imports `AGENTS.md`) | Yes |
| OpenAI Codex | `.agents/skills` | `AGENTS.md` | Skills folder only. Instructions **unverified** |
| Cursor | `.cursor/skills` | `AGENTS.md` | **Unverified** |

"Checked" means confirmed in the tool's official documentation. It does not mean the skills were run inside the tool. Sources and caveats: [docs/tool-compatibility.md](docs/tool-compatibility.md).

## Architecture

```text
Layer 3  Profile       .agentic-sdlc/profile.yaml   your project, tools, policies (private)
Layer 2  Stack skills  stack-<name>                 your own technology rules (optional)
Layer 1  Skills        16 generic skills            the method, with no product names
                              │
               scripts/setup.py  (or scripts/install.py)
                              │
     .claude/skills   .kiro/skills   .agents/skills   .cursor/skills
```

- **The skills ask for what they need in plain terms.** The profile maps those terms to your real tools. If something is not mapped, the skill asks you. It never guesses.
- **Skills load only when needed.** The AI sees each skill's name at startup, the full skill when it applies, and extra reference files only when required.
- **One profile per project.** The nearest profile wins, so projects with different stacks do not mix.
- **Shared instructions live once** in `AGENTS.md`. The installer edits only the text between its own marker comments.

More detail: [docs/architecture.md](docs/architecture.md).

## Installation and setup

You need Python 3.8 or later. There is nothing to `pip install`.

```bash
git clone https://github.com/<your-username>/dev-agentic-sdlc-kit.git
cd dev-agentic-sdlc-kit
python3 scripts/setup.py
```

Setup asks three things, and each has a default:

1. **Where is your project?**
2. **Which technologies does it use?** It shows what it found and asks you to confirm.
3. **Anything specific to this project?** Build and test commands, branch style, notes. All optional.

Nothing is written until you confirm. Setup then saves a private profile in `.agentic-sdlc/`, keeps it out of Git, writes the project instructions file, and installs the skills for the tools you choose.

```bash
python3 scripts/setup.py --show --project ~/work/shop           # what the skills will use
python3 scripts/setup.py --instructions --project ~/work/shop   # refresh the project instructions file
python3 scripts/setup.py --instructions --steering --project ~/work/shop   # also write it to .kiro/steering/
python3 scripts/setup.py --list                                 # projects you have set up
python3 scripts/setup.py --project ~/work/shop --stack detect --tool claude --yes   # no questions
```

To install only the skills, without setup:

```bash
python3 scripts/install.py --tool claude --tool kiro --target ~/work/my-project --dry-run
python3 scripts/install.py --tool claude --tool kiro --target ~/work/my-project
```

| Installer option | Meaning |
|---|---|
| `--tool <key>` | `claude`, `kiro`, `copilot`, `gemini`, `codex`, `cursor`. Repeat for several. |
| `--scope user` | Install into your home folder instead of a project (skills only). |
| `--exclude <skill>` | Leave a skill out. `engineering-principles` cannot be excluded. |
| `--link` | Symlink instead of copying. Copying is the default. |
| `--uninstall` | Remove only what the installer put there. |
| `--dry-run` | Show what would happen and write nothing. |

Running either script again is safe. Full options and troubleshooting: [docs/setup.md](docs/setup.md). Profile, technologies and your own skills: [docs/customization.md](docs/customization.md). Using the kit with Kiro Specs: [docs/kiro-spec-mode.md](docs/kiro-spec-mode.md).

## Usage examples

Ask your AI tool in plain language. The right skill starts from its description.

```text
Take PROJ-123 through the lifecycle and tell me which stage it is in.
Write requirements for PROJ-123 and tell me if it is ready for design.
Review this branch against main. Then try to break it.
Analyse PROJ-123 and give me a root cause with a confidence level.
Write a data fix for PROJ-124 and run the validator on it.
Follow request abc-123 through the staging logs and show me the first error.
Trace how the customer name gets from the screen to the database.
Draft release notes for version 2.4 from the tickets and Git history.
```

What you get back:

- **Requirements:** the problem, scope, acceptance criteria, open questions and a ready or not-ready decision.
- **PR review:** findings with severity, file and line, a checklist result and a verdict.
- **Root-cause analysis:** a report with real code evidence and a confidence level. A claim with no code behind it is labelled a hypothesis.
- **Log analysis:** a timeline, the first error, the IDs that link the events, and what the logs do not show.
- **Code flow:** a map with real file paths and line numbers, parallel code paths and the impact area.
- **Release notes:** a draft grouped by feature, improvement and fix, with ticket keys and a list of open points.
- **Data fix:** a reviewable script with before and after checks and a rollback path, linted by `python3 skills/datafix/scripts/validate_datafix.py`.

## Recommended MCP setup

The skills work without MCP. Without it, a skill asks you to paste ticket text, log lines or query results. [MCP](https://modelcontextprotocol.io) (Model Context Protocol) connects your tools so you do not have to.

**Four simple rules**

1. Connect read-only access first. Keep the strict policies in the profile.
2. Use least-privilege accounts: a read-only token, a read-only database role.
3. Keep secrets in environment variables, never in the kit or the profile.
4. Register the server in your AI tool, then put its name in the profile (`via:`).

| Capability | Connect | Recommended setting |
|---|---|---|
| `code_host_read` | [GitHub MCP Server](https://github.com/github/github-mcp-server) | Read-only mode, with only the toolsets you need |
| `issue_tracker_read`, `docs_read` | [Atlassian MCP server](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/getting-started-with-the-atlassian-remote-mcp-server/) (Jira, Confluence) | It uses your account's permissions and has no read-only switch. Use a read-only account and keep `tracker_write: forbidden` |
| `log_search` | [Splunk MCP Server](https://help.splunk.com/en/splunk-cloud-platform/mcp-server-for-splunk-platform/2.2/set-up-and-connect-to-splunk-mcp-server/connecting-to-the-mcp-server-and-settings) | Use a Splunk role that can search only the indexes you need |
| `log_search`, cloud checks | [AWS MCP server](https://docs.aws.amazon.com/eks/latest/userguide/eks-mcp-getting-started.html) for your service, through the MCP Proxy for AWS | Pass `--read-only`. Use an AWS profile with a read-only IAM policy |
| `db_query_readonly` | A database MCP server | Read-only role, QA or test only. Leave staging and production out. Those stay human-run |

Example for Claude Code, in `.mcp.json` at the project root (GitHub, read-only):

```json
{
  "mcpServers": {
    "github": {
      "type": "http",
      "url": "https://api.githubcopilot.com/mcp/",
      "headers": {
        "Authorization": "Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}",
        "X-MCP-Toolsets": "repos,issues,pull_requests",
        "X-MCP-Readonly": "true"
      }
    }
  }
}
```

Then map it in `.agentic-sdlc/profile.yaml`, say where the logs live, and say what the AI may do in each environment:

```yaml
capabilities:
  code_host_read: { via: github }
  log_search:     { via: splunk }

access:
  staging:    { database: read-only, logs: read-only }
  production: { database: human-run, logs: ask }

diagnostics:
  logs:
    - { name: "app-staging", kind: "log-search", environment: "staging", location: "index app_staging", how_to_read: "Search by correlation ID" }
  correlation_id: "Header X-Request-ID, logged as requestId"
```

Access values: `read-only` (the AI runs it), `ask` (the AI drafts it and waits for approval), `human-run` (the AI writes it for a person to run), `none`.

- Claude Code reads `.mcp.json`. Kiro reads `.kiro/settings/mcp.json`. Both use the `mcpServers` format. For other tools, follow the tool's own MCP documentation.
- The notes above come from each vendor's documentation. Check them for your version.
- The kit ships no MCP files and holds no credentials. The example is a starting point.

## Technology stack

| Area | Used |
|---|---|
| Language | Python 3.8+, standard library only |
| Skills | Markdown with YAML front matter (Agent Skills specification) |
| Settings | JSON for tool adapters and the technology catalog. YAML for profiles, with a built-in reader |
| Tests | `unittest`. PyYAML is optional and only cross-checks the built-in reader |
| CI | GitHub Actions with a secret scan |

## Project structure

```text
skills/                   the 16 skills
adapters/tools.json       each tool's folders, instruction file and verification status
scripts/                  setup.py, install.py, validate.py, check_generic.py
tests/                    unit tests and docs-consistency tests
docs/                     architecture, customization, setup, tool compatibility, Kiro Specs
.github/workflows/        CI
```

## Quality checks

```bash
python3 -m unittest discover -s tests   # unit and consistency tests
python3 scripts/validate.py --strict    # every skill against the Agent Skills format
python3 scripts/check_generic.py        # no secrets, company data, local paths or private terms
```

## Author

**Karthik G**, Senior Software Engineer, Bengaluru, India.
Email: [gkarthik.55@gmail.com](mailto:gkarthik.55@gmail.com) <!-- generic-ok: author contact -->

I built this kit to make AI coding assistants follow a consistent engineering process across tools, and to practise building tooling that is safe by default, well tested and honest about what it has and has not verified.

## License

[MIT](LICENSE) © 2026 Karthik G
