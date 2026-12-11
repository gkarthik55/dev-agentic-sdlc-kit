# Questions and Profile Layout

## The three questions

Ask them in plain words, one at a time. Offer a default for each, and accept "skip".

1. **Where is your project?** Suggest the working folder. Example answer: `~/work/shop`.
2. **Which technologies does it use?** Show what detection found. Offer: *use what was found*, *use the default stack*, or *type my own list*.
3. **Anything specific to this project?** Build, test and run commands; the language version; branch naming; commit style; notes the AI should know; where per-ticket notes go.

## Default stack

Offer this stack when nothing is detected or when the user asks for the default. The user can change every item.

| Category | Technologies |
|---|---|
| Backend | Java, Spring Framework, Spring Boot, Microservices |
| Messaging | Apache Kafka |
| Databases | SQL, PostgreSQL, Oracle Database |
| Cloud | AWS |
| Frontend | JavaScript, Angular, HTML, CSS |
| Build tools | Maven, Gradle |
| Testing | JUnit, Mockito |

Angular needs TypeScript, so add it and say why. The list in `assets/stacks.json` (the `default` preset) is the source of truth.

A user may keep a personal default in `~/.agentic-sdlc/defaults.json` (technologies and preferences, never paths). If it exists, offer it before the built-in default.

## Names and stack skills

- Match what the user types against the id, label or aliases in `assets/stacks.json`. Keep a name that matches nothing as free text under `other`. Do not drop it.
- The kit ships no stack skills, so every technology in the catalog has `skill: null`. Say that you will work from the code and your own knowledge. A technology with a `skill` value (added by the user) loads `stack-<skill>`. List each stack name once.
- A user can name a stack skill directly, as `stack-<name>`. Add `<name>` to `conventions.stacks`.

## Safe policies

Write these unless the user chooses otherwise. Explain each one when you ask.

| Policy | Safe value | In plain words |
|---|---|---|
| `tracker_write` | `forbidden` | The AI does not comment on or change tickets. |
| `db_write` | `forbidden` | The AI does not change data directly. It writes scripts for a person to run. |
| `git` | `read-only` | The AI reads history and diffs. The person commits. |
| `builds` | `manual` | The person runs builds and tests, and shares the result. |
| `subagents` | `forbidden` | The AI does the work in this session. |
| `sensitive_data` | `redact` | Personal data is masked or counted, not copied. |

## Profile layout to write

Write strings in double quotes. Escape a quote or a backslash inside a string. Write a value you do not have as a **comment**, not as a value.

```yaml
# dev-agentic-sdlc-kit profile for this project.
# This file is personal to your machine and kept out of Git. Never put credentials here.

project: "<name>"

paths:
  project_root: "<absolute path>"          # "." means the folder that holds .agentic-sdlc
  tracking_dir: ".agentic-sdlc/tickets"

conventions:
  technologies:
    backend: ["Java", "Spring Framework", "Spring Boot"]
    databases: ["SQL", "PostgreSQL"]
    # categories: backend, messaging, databases, cloud, frontend, build, testing, other
  stacks: []                               # names of stack skills the user wrote. Each loads the skill stack-<name>
  language_level: "17"

capabilities:
  # issue_tracker_read: { via: <tool-or-mcp-name> }
  build: { command: "mvn -B -DskipTests package" }
  test: { command: "mvn -B test" }
  # run_locally: { command: "<command>" }

policies:
  tracker_write: forbidden
  db_write: forbidden
  git: read-only
  builds: manual
  subagents: forbidden
  sensitive_data: redact

preferences:
  branch_naming: "feature/<ticket>-<summary>"
  commit_style: "conventional commits"
  notes:
    - "A short fact about the project."
```

Keep the order of keys and the comments. Do not add keys that are not in the profile contract of the `engineering-principles` skill.

## Checks before you write

- Every string is on one line, in double quotes, and has no secret in it.
- `paths.project_root` is absolute and the folder exists.
- Every `conventions.stacks` entry matches a `skill` value in `assets/stacks.json`, or was named by the user as `stack-<name>`.
- The user has seen and approved the full text.
