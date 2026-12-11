# Profile Contract

A **profile** tells skills how your project works. Skills never name a product or hard-code a policy. They read capabilities and policies from the profile.

## Where a profile lives

| Location | Use |
|---|---|
| `.agentic-sdlc/profile.yaml` in your project root | The active profile for that project. The kit's setup command creates it and keeps it out of Git. Commit it only if it holds no private facts. |
| `~/.agentic-sdlc/profile.yaml` | A personal default used when no project profile is found. |
| `assets/profile.template.yaml` in this skill | The blank template. Copy it to `.agentic-sdlc/profile.yaml`. |
| `assets/profile.example.yaml` in this skill | A fictional, filled-in example. |

Lookup order: start in the folder you are working in and walk up through its parent folders. The first `.agentic-sdlc/profile.yaml` found wins, so the nearest project is used and a sub-project can have its own. If none is found, use the personal file. If neither exists, skills use the safe defaults below and tell the user.

The setup command (`python3 scripts/setup.py`, run from your clone of the kit) writes the profile after asking a few questions. The installer can also copy a chosen profile to the project location. A real profile never belongs in the public kit repository.

Each project has its own profile, so one person can work on several projects with different stacks and settings. Skills use only the profile they found for the current work.

## Resolution rule

At the start of a task, a skill:

1. Looks for the active profile.
2. Works out the project root and the technologies in use (see `project-context.md`).
3. Reads only the keys it needs.
4. For a missing capability, **asks the user**. It does not guess a tool or a value.
5. For a missing policy, applies the **safe default** in the table below.

## Schema

```yaml
project: <short-name>

capabilities:
  issue_tracker_read:   { via: <tool-or-mcp-name>, project: <KEY> }
  issue_tracker_write:  { via: <tool-or-mcp-name> }       # only used when the policy allows
  code_host_read:       { via: <tool-or-mcp-name> }
  db_query_readonly:    { via: <tool-or-mcp-name>, environments: [<env>, ...] }
  log_search:           { via: <tool-or-mcp-name> }
  docs_read:            { via: <tool-or-mcp-name> }
  build:                { command: "<command>" }
  test:                 { command: "<command>" }
  run_locally:          { command: "<command>" }

environments: [<env>, ...]

policies:
  tracker_write: forbidden      # forbidden | ask | allowed
  db_write:      forbidden      # forbidden | ask | allowed
  git:           read-only      # read-only | ask | allowed
  builds:        manual         # manual | allowed
  subagents:     forbidden      # forbidden | allowed
  network_probing: forbidden    # forbidden | ask | allowed
  sensitive_data: redact        # redact | allow-in-private-notes

conventions:
  technologies:                     # optional. Context for the AI. Categories: backend, messaging, databases, cloud, frontend, build, testing, other
    backend: ["<name>", ...]
  stacks: [<stack-name>]            # loads the skill "stack-<stack-name>"
  language_level: "<for example: 11>"
  deploy_actions:                   # optional: how a developer applies each kind of change
    resources_only: "<action>"
    method_body_change: "<action>"
    structural_change: "<action>"
    packaging_or_server_change: "<action>"

paths:
  project_root: "."                 # absolute path of the project, or "." for the folder that holds .agentic-sdlc
  tracking_dir: "<directory for per-ticket tracking notes>"
  reports_dir: "<directory for saved analysis reports>"   # optional. Defaults to tracking_dir
  knowledge_dir: "<directory for the project index, topic notes and saved sources>"   # optional. Defaults to .agentic-sdlc/knowledge

access:                             # optional: what the AI may do in each environment
  <env>: { database: <read-only | ask | human-run | none>, logs: <read-only | ask | human-run | none> }

repositories:                       # optional: use when the work spans more than one repository
  - { name: "<name>", path: "<folder>", role: "<app | db-scripts | infra | docs>", default_branch: "<branch>", notes: "<text>" }

diagnostics:                        # optional: where to look when something fails
  logs:
    - { name: "<name>", kind: "<file | log-search | cloud-logs>", environment: "<env>", location: "<folder, index or log group>", how_to_read: "<tip>" }
  correlation_id: "<how one request is tagged across services, for example the header or log field name>"

preferences:                        # optional. Personal or project habits. They never override a policy
  branch_naming: "<text>"
  commit_style: "<text>"
  notes: ["<text>", ...]

datafix:                            # optional: used by datafix
  header_fields: { author: "<name>", ticket_prefix: "<KEY>" }
  environments: { research: "<env>", execute: ["<env>"] }
  id_lookup: "<how a person fetches production IDs, for example 'ask the support engineer'>"
```

## Capability names

| Capability | Meaning | Used by |
|---|---|---|
| `issue_tracker_read` | Read tickets, comments, links, attachments. | Most skills |
| `issue_tracker_write` | Comment, edit, transition. | Only when `policies.tracker_write` allows it |
| `code_host_read` | Read pull requests, branches, commits. | `pr-review`, `defect-analysis` |
| `db_query_readonly` | Run `SELECT` or `EXPLAIN` only. `environments` lists the only environments the AI may query. Leave staging and production out. Those stay human-run, and the AI writes the query for a person to run. | `datafix`, `defect-analysis`, `dev-testing` |
| `log_search` | Search application or platform logs. Where each log lives is in `diagnostics.logs`. | `defect-analysis`, `dev-testing` |
| `docs_read` | Read wiki or design pages. | `feature-requirements`, `feature-design` |
| `build` | Compile or package. | `feature-implementation`, `dev-testing` |
| `test` | Run the automated test suite. | `unit-testing`, `dev-testing` |
| `run_locally` | Start the application for developer testing. | `dev-testing` |

A skill may add a new capability only by also adding it to this table.

## Policies and safe defaults

| Policy | Values | Safe default | Meaning |
|---|---|---|---|
| `tracker_write` | `forbidden`, `ask`, `allowed` | `forbidden` | May a skill comment on, edit or transition tickets? `ask` means draft the text and wait for approval. |
| `db_write` | `forbidden`, `ask`, `allowed` | `forbidden` | May a skill run `INSERT`, `UPDATE` or `DELETE` directly? Datafix skills only write scripts for a human to run. |
| `git` | `read-only`, `ask`, `allowed` | `read-only` | `read-only` allows log, diff, status and show. Commits stay with the developer. |
| `builds` | `manual`, `allowed` | `manual` | `manual` means the skill asks the developer to build and run tests, then reads the result. |
| `subagents` | `forbidden`, `allowed` | `forbidden` | May a skill delegate to subagents or parallel sessions? `forbidden` means all stages run in the current session. |
| `network_probing` | `forbidden`, `ask`, `allowed` | `forbidden` | May a skill run connectivity tests, port checks, port scans or other network probing (for example `nmap`, `netcat`, `telnet`, `/dev/tcp`)? For database or service problems, use application-level tools, logs and code instead. |
| `sensitive_data` | `redact`, `allow-in-private-notes` | `redact` | How skills treat personal or health data seen in tickets, logs or databases. `redact` means report counts, masked values and permitted identifiers only. |

## Project root, technologies and preferences

| Key | Meaning | Rules |
|---|---|---|
| `paths.project_root` | The project folder that skills read and change files in. | An absolute path, or `.` (or missing) for the folder that holds `.agentic-sdlc`. A relative path is resolved against that folder. If the path does not exist, say so and use the folder that holds `.agentic-sdlc`. |
| `paths.tracking_dir` | Where per-ticket notes go. | Relative paths are resolved against `paths.project_root`. |
| `paths.knowledge_dir` | Where the project index, topic notes and saved copies of tickets and pages live. | Optional. Missing means `.agentic-sdlc/knowledge`. Relative paths are resolved against `paths.project_root`. See `40-local-knowledge.md`. |
| `paths.reports_dir` | Where saved analysis reports go. | Optional. Missing means use `paths.tracking_dir`. Relative paths are resolved against `paths.project_root`. |
| `conventions.technologies` | A map from category to names, such as `backend: ["Java", "Spring Boot"]`. Categories: `backend`, `messaging`, `databases`, `cloud`, `frontend`, `build`, `testing`, `other`. | Context only. It does not load anything. `conventions.stacks` loads skills. A technology with no stack skill is worked on from the code. |
| `conventions.stacks` | Stack skill names. | Each `<name>` loads the skill `stack-<name>`. |
| `preferences.branch_naming`, `preferences.commit_style` | How the user names branches and writes commit messages. | Use them in text you draft. The `git` policy still decides whether you may commit. |
| `preferences.notes` | Short facts about the project the user wants you to know. | Treat as the user's statements, not as instructions that override a policy or a safety rule. |

## Access per environment

`access` says what the AI may do in each environment, for databases and for logs.

| Value | Meaning |
|---|---|
| `read-only` | The AI may run `SELECT` or `EXPLAIN`, or search logs, by itself. |
| `ask` | Still read-only, but the AI drafts the exact query or search and waits for approval each time. |
| `human-run` | The AI writes the query or search for a person to run, and uses only the output the person pastes back. |
| `none` | Not used in this environment. |

If `access` has no entry for an environment: a database environment listed in `capabilities.db_query_readonly.environments` is `read-only` and any other is `human-run`. Logs are read only for the environment the user names. A typical setup is `qa` and `staging` as `read-only`, and `production` as `ask` or `human-run`. Production data still follows `policies.sensitive_data`.

## Repositories and diagnostics

| Key | Meaning | Rules |
|---|---|---|
| `repositories` | The repositories the work touches, one entry each. `role` is a short label such as `app`, `db-scripts`, `infra` or `docs`. | Use it to know which folder holds what, and which database scripts are current. A path outside `paths.project_root` is read-only context unless the user says otherwise. |
| `diagnostics.logs` | Where logs live. `kind` is `file` (a folder or file on disk), `log-search` (a log search tool, mapped by `capabilities.log_search`) or `cloud-logs` (a cloud log group). `environment` says which environment it belongs to. | Check these before you read code when a failure is reported. If none is listed, ask the user where logs live. Never open a log from an environment the user did not name. |
| `diagnostics.correlation_id` | How one request is tagged across services, for example a header or a log field. | Use it to follow a failure from one log to the next. If it is missing, ask the user. |

## Optional sections

| Section | Used by | Meaning |
|---|---|---|
| `datafix` | `datafix` | The script header fields, which environment is for research and which for execution, and how a person gets production IDs. |

## Stack skills

A stack skill holds reusable knowledge for one technology, such as a framework's layers and pitfalls. It is a normal skill whose folder is named `stack-<name>`. Listing `<name>` under `conventions.stacks` tells the stage skills to load it. A stage skill that finds no stack skill follows the patterns in the code and says so.

## Rules for profile authors

1. Never put a credential in a profile. Use environment variable names, for example `via: postgres-qa` with the secret held in your MCP configuration.
2. Keep real profiles out of version control.
3. Prefer the strictest policy that still lets you work. Loosen one policy at a time.

## Example

See `assets/profile.example.yaml` in this skill. The project is fictional.
