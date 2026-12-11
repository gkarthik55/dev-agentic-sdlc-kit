# Agent instructions for this repository

You are working **on** dev-agentic-sdlc-kit, a library of AI-agent skills. You are not using it.

## Rules

1. **Keep everything generic.** No company, customer, product or person names, ticket keys, hostnames, account IDs, local paths or email addresses. The author credit in the README and `LICENSE` is the only exception.
2. **No credentials.** Use `${ENV_VAR}` or `<placeholder>`.
3. **Do not guess tool behavior.** Check the tool's official documentation before you write an install path. If you cannot read it, mark the claim `unverified` in `adapters/tools.json`.
4. **Do not claim a result you did not get.** State what you ran and what passed.
5. **Keep it small.** Skills stay under 500 lines with detail in `references/`. Do not add features or files without a reason.

## Layout

| Path | Purpose |
|---|---|
| `skills/<name>/` | One skill per folder (`SKILL.md`, optional `references/`, `scripts/`, `assets/`). |
| `skills/engineering-principles/` | Shared rules and the profile contract, including the blank and example profiles. |
| `skills/project-setup/` | In-chat setup, and `assets/stacks.json`, the technology catalog. |
| `adapters/tools.json` | Where each AI tool reads skills and instructions, and how well each is verified. |
| `scripts/` | `setup.py`, `install.py`, `validate.py`, `check_generic.py`, plus `kit_catalog.py` and `miniyaml.py`. |
| `tests/` | Unit tests and docs-consistency tests. |
| `docs/` | Architecture, customization, setup, tool compatibility. |

## Before you finish

```bash
python3 -m unittest discover -s tests
python3 scripts/validate.py --strict
python3 scripts/check_generic.py
```

## When you change something, also update

| Changed | Update |
|---|---|
| A skill added, removed or renamed | The README skills table. |
| A tool's folder or status | `adapters/tools.json`, `docs/tool-compatibility.md`, the README table. Tests fail if they disagree. |
| A profile key | The profile contract, the two profile files under `skills/engineering-principles/assets/`, and `render_profile` in `scripts/setup.py`. |
| A technology | `skills/project-setup/assets/stacks.json`. |
| `scripts/setup.py` options | `docs/setup.md`. |
