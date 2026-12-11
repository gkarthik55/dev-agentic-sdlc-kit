# Customization

## Your profile

The easy way is `python3 scripts/setup.py` (see [setup.md](setup.md)). It writes `.agentic-sdlc/profile.yaml` into your project. To write one by hand, copy `skills/engineering-principles/assets/profile.template.yaml` (blank) or `profile.example.yaml` (a fictional, filled-in example) and keep only the keys you need.

```yaml
project: my-project

capabilities:
  issue_tracker_read: { via: my-tracker-tool, project: ABC }
  build: { command: "make build" }
  test: { command: "make test" }

policies:
  tracker_write: ask       # forbidden | ask | allowed
  db_write: forbidden
  git: read-only
  builds: manual           # manual | allowed
  subagents: forbidden
  sensitive_data: redact

conventions:
  technologies:            # context for the AI, by category
    backend: ["Java", "Spring Boot"]
  stacks: []               # names of stack skills you wrote (stack-<name>)
  language_level: "17"

paths:
  project_root: "."        # absolute path, or "." for the folder that holds .agentic-sdlc
  tracking_dir: "docs/tickets"

preferences:
  branch_naming: "feature/<ticket>-<summary>"
  notes:
    - "Money amounts are stored in cents."
```

Rules:

- `via` is the name of a tool you configured in your AI tool (for example an MCP server). The kit stores no tool configuration and no credentials.
- Loosen one policy at a time. `ask` means the skill drafts and waits for approval of each operation.
- `preferences` never override a policy.
- Each project has its own profile. Skills use the nearest one above the folder they work in.

Every key, with its safe default: `skills/engineering-principles/references/profile-contract.md`.

## Repositories, logs, access and knowledge

Add these optional keys when the work needs them:

```yaml
paths:
  knowledge_dir: ".agentic-sdlc/knowledge"   # project index, topic notes, saved sources

access:                                      # what the AI may do per environment
  qa:         { database: read-only, logs: read-only }
  production: { database: human-run, logs: ask }

repositories:
  - { name: "app", path: ".", role: "app", default_branch: "main" }

diagnostics:
  logs:
    - { name: "app-qa", kind: "file", environment: "qa", location: "./logs", how_to_read: "Newest first" }
  correlation_id: "Header X-Request-ID, logged as requestId"
```

After you edit them, run `python3 scripts/setup.py --instructions --project <folder>` to refresh the project instructions file.

## Add a technology

Add an entry to `skills/project-setup/assets/stacks.json`:

| Field | Meaning |
|---|---|
| `id`, `label`, `category` | Identifier, display name, and one of the catalog's categories. |
| `aliases` | Other names a person might type. |
| `implies` | Technologies it always needs (Spring Boot implies Spring and Java). |
| `skill` | The stack skill that covers it (without the `stack-` prefix), or `null`. |
| `weak` | `true` when the evidence is common and proves little. Weak hints are shown but not selected without a person's agreement. |
| `detect` | Rules like `{ "file": "<pattern or list>", "contains": "<regex>" }`. `contains` is optional. |

`tests/test_catalog.py` checks that ids and aliases are unique, regular expressions compile, and the default stack is complete.

## Add a stack skill

The kit ships no technology rules, because a model already knows the common frameworks. If you want rules of your own (team conventions, a house framework), write a normal skill named `stack-<name>`, set the technology's `skill` field in the catalog or list `<name>` under `conventions.stacks`, and setup will install it and load it.

## Add or change a skill

A skill is a folder with a `SKILL.md`, and optional `references/`, `scripts/` and `assets/`, following the [Agent Skills specification](https://agentskills.io/specification).

| Rule | Why |
|---|---|
| Frontmatter has only `name` (equal to the folder, lowercase, hyphens) and `description` (up to 1024 characters, with a "Use when ..." hint). Quote any value that contains `: ` or ` #`. | Tools load only these two fields at startup. Strict YAML parsers reject unquoted values like that. |
| `SKILL.md` stays under 500 lines. Detail goes in `references/`, one level deep. | Tools load references only when needed. |
| Required sections: a purpose paragraph, a reference table, a Process, Stop conditions and a Completion standard. | Every skill says when to ask the user instead of continuing, and what "done" means. |
| Use capability names ("issue tracker (read)"), not products. Use placeholders (`PROJ-123`, `<tenant-id>`). | Keeps the skills generic. |

Run `python3 scripts/validate.py --strict` to check them.

## Add a tool

Edit `adapters/tools.json`: add the tool with its skills folder and instruction file, and add a new skills folder under `install_dirs` if needed. Set the status to `verified-docs` only if you read the tool's official documentation (cite the page in `source`). Otherwise use `unverified`. Update the table in [tool-compatibility.md](tool-compatibility.md). The tests fail if the docs and the data disagree.

## Keep the repository generic

`python3 scripts/check_generic.py` fails on secrets, real-looking ticket keys, tracker hosts, cloud account IDs, local paths and email addresses. `PROJ-123` and `example.com` style placeholders are allowed.

**Private terms.** Names that identify an employer or customer cannot be listed in a public repo, because the list itself would reveal them. Keep them in a file outside the repo. The checker looks for it in this order: `--denylist <path>`, the `AGENTIC_SDLC_DENYLIST` environment variable, then `~/.config/dev-agentic-sdlc-kit/denylist.txt`. One regular expression per line, `#` for comments. It refuses a denylist inside the repo. CI has no such file and runs with `--no-denylist`, so run the check locally before you push.

**Allowing one line.** Add `generic-ok` to a line as a comment. Use it rarely and say why. The README's author line is the one place this kit uses it, to publish a contact address on purpose.
