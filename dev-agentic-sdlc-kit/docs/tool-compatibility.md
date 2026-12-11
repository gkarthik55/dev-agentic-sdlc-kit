# Tool Compatibility

This page says what has been confirmed, how, and what has not. It is generated from the same facts as `adapters/tools.json`, and a test checks that the two agree.

## Meaning of the status words

| Status | Meaning |
|---|---|
| Verified in docs | Confirmed in the tool's official documentation on the date below. |
| Unverified | Not confirmed against official documentation. Treat as a best guess. |
| Run in the tool: not tested | No one has run these skills inside the tool and observed them activating. This is true for every tool in this release. |

Documentation checked: 2026-12-11. Tool behavior changes. Check the linked page if something does not work.

## Matrix

| Tool | Skills folder (project) | Skills folder (user) | Shared instructions | Skills | Instructions |
|---|---|---|---|---|---|
| Claude Code | `.claude/skills` | `~/.claude/skills` | `CLAUDE.md` with `@AGENTS.md` | Verified | Verified |
| Kiro | `.kiro/skills` | `~/.kiro/skills` | `AGENTS.md` | Verified | Verified |
| GitHub Copilot | `.agents/skills` | `~/.agents/skills` | `AGENTS.md` | Verified | Verified |
| Gemini CLI | `.agents/skills` | `~/.agents/skills` | `GEMINI.md` with `@./AGENTS.md` | Verified | Verified |
| OpenAI Codex | `.agents/skills` | `~/.agents/skills` | `AGENTS.md` | Verified | Unverified |
| Cursor | `.cursor/skills` | `~/.cursor/skills` | `AGENTS.md` | Unverified | Unverified |

## Per tool

### Claude Code

- Source: <https://code.claude.com/docs/en/skills> and <https://code.claude.com/docs/en/memory>.
- Skills follow the Agent Skills standard. Project skills load from `.claude/skills/<name>/SKILL.md`. Personal skills load from `~/.claude/skills/`.
- Claude Code reads `AGENTS.md` only when no `CLAUDE.md` exists in the working directory or above it. The installer therefore writes a `CLAUDE.md` that imports `AGENTS.md` with `@AGENTS.md`, which the documentation describes.
- Claude Code accepts extra frontmatter fields. If the frontmatter YAML does not parse, the skill still loads with no fields set. The kit's validator rejects unquoted values that strict YAML parsers reject, to avoid that failure.
- Skills in a `.claude/skills/` folder below the starting directory load only after Claude touches a file there.

### Kiro

- Source: <https://kiro.dev/docs/skills/> and <https://kiro.dev/docs/steering/>.
- Workspace skills load from `.kiro/skills/`, global skills from `~/.kiro/skills/`. Kiro CLI 3.7.1 or later also loads `.agents/skills/`. A `.kiro/skills` skill wins over a same-named `.agents/skills` skill.
- Kiro picks up `AGENTS.md` at the workspace root automatically. `AGENTS.md` files are always included. They do not support Kiro's steering inclusion modes.
- Kiro custom agents do not load skills automatically. The agent's `resources` must include a `skill://` entry. The kit does not ship custom agent files.
- If you install for both Kiro and a tool that uses `.agents/skills`, Kiro CLI 3.7.1 or later sees both folders. The `.kiro/skills` copy wins.
- Kiro CLI 3.10.2 was present on the development machine. It was not run against these skills, because that needs a login and model calls. A string search of its binary found the default resource `skill://.kiro/skills/*/SKILL.md`, which matches the folder the installer uses. It found no `.agents/skills` string, so the `.agents/skills` fallback described above comes from Kiro's documentation and is not confirmed in the installed build.

### GitHub Copilot

- Source: <https://docs.github.com/en/copilot/concepts/agents/about-agent-skills> and <https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions>.
- Project skills load from `.github/skills`, `.claude/skills` or `.agents/skills`. Personal skills load from `~/.copilot/skills` or `~/.agents/skills`.
- Supported locations depend on the surface (IDE, CLI, cloud agent). Use that surface's guide.
- Copilot reads `AGENTS.md` (the nearest one wins) and also `CLAUDE.md` or `GEMINI.md` at the repository root.
- If a project has both `.claude/skills` and `.agents/skills`, Copilot may discover the same skill twice.

### Gemini CLI

- Source: <https://geminicli.com/docs/cli/skills/> and <https://geminicli.com/docs/cli/gemini-md/>.
- Skills load from `.gemini/skills` and the `.agents/skills` alias. Within a tier, the `.agents/skills` alias wins. Activation asks the user for consent.
- `GEMINI.md` supports `@file` imports. `context.fileName` in `settings.json` can also name `AGENTS.md`.

### OpenAI Codex

- Source: <https://learn.chatgpt.com/docs/build-skills> (reached from the developers.openai.com Codex page).
- Codex scans `.agents/skills` from the working directory up to the repository root, plus `$HOME/.agents/skills`.
- **The official `AGENTS.md` page could not be fetched,** so instruction loading is marked unverified here.

### Cursor

- **Not verified against official documentation.** Cursor's documentation URLs redirected to an unrelated site when this was checked, so none of Cursor's own pages could be read.
- The `.cursor/skills/<name>/SKILL.md` location and `/skill-name` invocation come from Cursor forum posts.
- Whether Cursor reads `AGENTS.md` was not confirmed here.
- Check Cursor's current documentation before you rely on this adapter. The installer prints a note whenever you install for a tool whose status is not verified.

## What the kit checks, and what it does not

Checked by `scripts/validate.py` and the tests:

- Frontmatter fields, name and description limits, name matching the folder, same rules as the official reference validator.
- Strict-YAML-safe frontmatter.
- `SKILL.md` under 500 lines, valid relative links, references one level deep.
- That the installer puts every skill in the right folders, writes the instruction files, and can undo its work.

Not checked, because it needs the tool itself:

- That a tool lists or activates a skill.
- That a model follows the instructions well.
- Slash-command invocation behavior in each tool.
- MCP server configuration. The kit ships none.

## Adding or correcting a tool

Edit `adapters/tools.json`. Set the status honestly, and cite the page you read. Update this page. `tests/test_docs.py` fails if the two disagree.
