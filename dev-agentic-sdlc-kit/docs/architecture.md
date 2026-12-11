# Architecture

## Goals

1. **One copy of every skill,** usable by every supported AI tool.
2. **Nothing specific to a company, product or project** in the core.
3. **Safe by default.** Strict policies unless the user loosens one.
4. **Easy to extend.** A new skill, technology or tool is a folder or a data entry, not a code change.

## Layers

```text
Layer 3  Profile       .agentic-sdlc/profile.yaml   your project path, technologies, commands, policies (private)
Layer 2  Stack skills  stack-<name>                 your own technology rules (optional, none shipped)
Layer 1  Skills        engineering-principles + 15 more   the generic method
```

![dev-agentic-sdlc-kit architecture](images/architecture.png)

**Layer 1: skills.** Each skill is a folder with a short `SKILL.md` (purpose, the profile keys it reads, process, stop conditions, completion standard) and optional `references/`, `scripts/` and `assets/`. Tools load the name and description at startup, the full `SKILL.md` when the skill activates, and references only when needed (progressive disclosure). `engineering-principles` is itself a skill, so the shared rules and the profile contract travel with every install, and every other skill points to it.

**Layer 2: stack skills.** An ordinary skill named `stack-<name>`, loaded when the profile lists it under `conventions.stacks`. The kit ships none. The hook exists for rules that are yours.

**Layer 3: the profile.** A YAML file per project that records the project root, technologies, commands (capabilities), policies and preferences. Skills ask for anything it leaves out and apply a strict default for any missing policy. Lookup starts in the working folder and walks up, so several projects with different stacks sit side by side, each with its own file. The full rules are in `skills/engineering-principles/references/project-context.md`.

## Workflow

```text
Requirements → Design → Test plan → Implementation → Unit tests → Developer testing → PR review
```

`feature-lifecycle` finds the current stage, hands the work to the skill that owns it, checks the gate and records the result in one tracking file per ticket. A stage with a Pending, Blocked or Not-run result never passes its gate. Outside the line: `defect-analysis` for a suspected defect, `log-analysis` to read logs, `code-flow-tracing` to map how a flow works, `release-notes` to draft release notes, `datafix` for a data correction, `adversarial-review` as an optional attack pass after `pr-review`.

## Safety and access

Every action first meets the profile policy. The defaults are strict: no tracker writes, no database writes, read-only Git, builds run by you. If a policy allows an action, the access level for the environment decides how it happens:

| Access level | What happens |
|---|---|
| `read-only` | The AI runs the query or search itself. |
| `ask` | The AI drafts it. You approve each time. |
| `human-run` | The AI writes it. A person runs it. |
| `none` | Not used in this environment. |

A typical setup is `read-only` for QA and staging, and `ask` or `human-run` for production. Production data still follows the sensitive-data policy. The details are in `skills/engineering-principles/references/profile-contract.md`.

## Setup flow

1. You run `python3 scripts/setup.py`.
2. Setup asks three questions: where the project is, which technologies it uses, and anything specific to it.
3. You confirm. Nothing is written before that.
4. Setup writes `profile.yaml`, `project-instructions.md` and `knowledge/project-index.md` in `.agentic-sdlc/`.
5. The installer copies the skills into each chosen tool's folder and adds a short marker block to `AGENTS.md`.

Running setup again is safe. An existing knowledge index is never overwritten, and an existing profile is kept unless you ask to replace it (the old one is saved as a backup).

## Tool adapters

Only skills and `AGENTS.md` are portable across tools, so the variation lives in one data file, `adapters/tools.json`: where each tool reads skills from, which instruction file it reads, and how well each claim is verified. `scripts/install.py` reads it. Tools that read the same folder share one copy. The shared instruction text is written once in `AGENTS.md`, and `CLAUDE.md` or `GEMINI.md` only import it.

## Scripts

| Script | Job |
|---|---|
| `setup.py` | First-time setup. Asks a few questions, detects the stack, writes the profile, keeps it out of Git, then calls the installer. |
| `install.py` | Installs the skills for one or more tools. Copy by default, manifest-based uninstall, post-install validation. |
| `kit_catalog.py` | The technology catalog and stack detection. Read-only. |
| `miniyaml.py` | A small YAML reader for profiles, so nothing needs PyYAML. It stops with a line number on syntax it does not support. |
| `validate.py` | Checks every skill against the Agent Skills format. |
| `check_generic.py` | Fails on secrets, real-looking ticket keys, tracker hosts, local paths, emails and private terms. |

Standard library only.

## Design decisions

- **Staged skills instead of one big skill.** A single lifecycle skill would load every procedure into every chat and make it easy to skip a step. Focused skills with one outcome each keep the context small.
- **Copy by default, not symlinks.** Symlinks are unreliable on some mounted file systems and not every tool follows them. A manifest in each skills folder records what the installer put there, so later runs replace and uninstall only those folders and never delete a skill the user wrote.
- **`AGENTS.md` carries the shared instructions.** Writing the same rules into each tool's file makes them drift. The installer edits only the text between its marker comments, so users keep their own instructions in the same file.
- **Generated project instructions.** Setup writes `.agentic-sdlc/project-instructions.md` from the profile, so the facts the AI always needs (repositories, log locations, safety rules) are visible even outside a skill run. The profile stays the single source. The file is private and regenerated with `--instructions`.
- **No MCP configuration files.** Tool names and config formats differ per tool, so the kit ships no template. It cannot leak a token it never holds. The profile names the tool for each capability and the skills ask when it is missing. The README's "Recommended MCP setup" gives guidance and one example to adapt.
- **Detection is a hint.** Setup reads only a few marker files, never runs project code and always asks for confirmation. Weak signals are not selected without a person.
- **Honest verification status.** Every tool is marked verified-in-docs or unverified, and none is marked tested, because no skill has been run inside a tool yet.

## Quality gates

| Check | Enforces |
|---|---|
| `validate.py` | Field rules, `SKILL.md` under 500 lines, valid links, one-level references, required sections, strict-YAML-safe frontmatter. |
| `check_generic.py` | No secrets, company data, local paths, emails or private terms. |
| `tests/` | Unit tests for the scripts, plus consistency tests between the docs, the skills, the catalog and `adapters/tools.json`. |
| CI | The checks above, an install smoke test, a setup smoke test and a secret scan. |
