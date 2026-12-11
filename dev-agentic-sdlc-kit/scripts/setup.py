#!/usr/bin/env python3
"""First-time setup for the dev-agentic-sdlc-kit.

Run it once per project. It asks a few questions, detects your technology stack
from the project files, asks you to confirm, and saves a local profile at
<project>/.agentic-sdlc/profile.yaml. That folder is kept out of Git.

    python3 scripts/setup.py                       # interactive
    python3 scripts/setup.py --project ~/work/shop --stack detect --tool claude --yes
    python3 scripts/setup.py --list                # projects you have set up
    python3 scripts/setup.py --show                # what the skills will see from this folder

Setup never runs your project's code, never edits tracked files in your project
(it adds one line to .git/info/exclude), and writes nothing until you confirm.

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import install  # noqa: E402
import kit_catalog as kc  # noqa: E402
import miniyaml  # noqa: E402

PROFILE_DIR = install.PROFILE_DIR
PROFILE_FILE = install.PROFILE_FILE
HOME_ENV = "AGENTIC_SDLC_HOME"
DEFAULT_TRACKING_DIR = PROFILE_DIR + "/tickets"
DEFAULT_KNOWLEDGE_DIR = PROFILE_DIR + "/knowledge"
INDEX_FILE = "project-index.md"
MAX_TEXT = 200
MAX_NOTES = 8

# policy -> (allowed values, safe default, plain-language question)
POLICIES: Dict[str, Tuple[Tuple[str, ...], str, str]] = {
    "tracker_write": (("forbidden", "ask", "allowed"), "forbidden", "May the AI comment on or change tickets?"),
    "db_write": (("forbidden", "ask", "allowed"), "forbidden", "May the AI run INSERT, UPDATE or DELETE directly?"),
    "git": (("read-only", "ask", "allowed"), "read-only", "May the AI commit or push?"),
    "builds": (("manual", "allowed"), "manual", "May the AI run builds and tests itself?"),
    "subagents": (("forbidden", "allowed"), "forbidden", "May the AI hand work to sub-agents?"),
    "network_probing": (("forbidden", "ask", "allowed"), "forbidden", "May the AI run port checks, connectivity tests or network scans?"),
    "sensitive_data": (("redact", "allow-in-private-notes"), "redact", "How should personal data seen in tickets or logs be treated?"),
}

CAPABILITY_QUESTIONS = [
    ("issue_tracker_read", "Issue tracker (read access)"),
    ("code_host_read", "Code host, such as pull requests (read access)"),
    ("db_query_readonly", "Database (read-only queries)"),
    ("log_search", "Log search"),
    ("docs_read", "Wiki or design documents"),
]


class SetupError(Exception):
    """A problem the user can fix. Printed without a traceback."""


class Abort(Exception):
    """The user quit, or no input is available."""


# ---------------------------------------------------------------------------
# Talking to the user
# ---------------------------------------------------------------------------

class Prompter:
    """Asks questions. Tests pass a scripted input_fn. With interactive=False every question takes its default."""

    def __init__(self, input_fn: Optional[Callable[[str], str]] = None,
                 output: Optional[Callable[[str], None]] = None, interactive: bool = True) -> None:
        self.input_fn = input_fn or input
        self.output = output or print
        self.interactive = interactive

    def say(self, text: str = "") -> None:
        self.output(text)

    def ask(self, question: str, default: str = "") -> str:
        suffix = " [%s]" % default if default else ""
        if not self.interactive:
            self.say("%s -> %s" % (question, default if default else "(skipped)"))
            return default
        try:
            answer = self.input_fn("%s%s: " % (question, suffix))
        except EOFError:
            raise Abort("No input is available. Run setup in a terminal, or pass --yes with the options you need.")
        answer = answer.strip()
        if answer.lower() in ("q", "quit"):
            raise Abort("Setup cancelled. Nothing was written.")
        return answer if answer else default

    def confirm(self, question: str, default: bool) -> bool:
        hint = "Y/n" if default else "y/N"
        while True:
            answer = self.ask("%s (%s)" % (question, hint), "y" if default else "n").lower()
            if answer in ("y", "yes"):
                return True
            if answer in ("n", "no"):
                return False
            self.say("Please answer y or n.")

    def pick(self, question: str, options: Sequence[Tuple[str, str]], default: str) -> str:
        """Show numbered options and return the chosen key."""
        keys = [k for k, _ in options]
        for i, (key, label) in enumerate(options, 1):
            self.say("  %d) %s" % (i, label))
        default_number = str(keys.index(default) + 1) if default in keys else ""
        while True:
            answer = self.ask(question, default_number)
            if answer.isdigit() and 1 <= int(answer) <= len(keys):
                return keys[int(answer) - 1]
            if answer.lower() in keys:
                return answer.lower()
            self.say("Please type a number from 1 to %d." % len(keys))


def clean_text(value: str, limit: int = MAX_TEXT) -> str:
    """One line, no control characters, bounded length."""
    value = re.sub(r"[\x00-\x1f\x7f]", " ", value or "")
    return " ".join(value.split())[:limit]


# ---------------------------------------------------------------------------
# Files outside the project: the personal home folder
# ---------------------------------------------------------------------------

def sdlc_home() -> Path:
    override = os.environ.get(HOME_ENV)
    return Path(override).expanduser() if override else Path.home() / PROFILE_DIR


def registry_path() -> Path:
    return sdlc_home() / "projects.json"


def defaults_path() -> Path:
    return sdlc_home() / "defaults.json"


def user_profile_path() -> Path:
    return sdlc_home() / PROFILE_FILE


def check_writable(folder: Path, what: str) -> None:
    """Fail before anything is written if a folder (or the nearest existing parent) cannot be written to."""
    probe = folder
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    if not probe.is_dir():
        raise SetupError("%s cannot be created because %s is not a folder." % (what, probe))
    if not os.access(str(probe), os.W_OK | os.X_OK):
        raise SetupError("cannot write to %s (%s). Check its permissions. Nothing was written." % (what, probe))


def write_atomic(path: Path, text: str, private: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        if private:
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass  # some mounts do not support permissions
        os.replace(tmp, str(path))
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_json(path: Path, what: str) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SetupError("%s (%s) cannot be read: %s. Fix or delete it." % (what, path, exc))
    if not isinstance(data, dict):
        raise SetupError("%s (%s) must hold a JSON object. Fix or delete it." % (what, path))
    return data


def load_registry() -> List[dict]:
    items = read_json(registry_path(), "The project list").get("projects", [])
    return [i for i in items if isinstance(i, dict) and isinstance(i.get("path"), str)]


def save_registry(items: List[dict]) -> None:
    write_atomic(registry_path(), json.dumps({"projects": items}, indent=2, ensure_ascii=False) + "\n")


def register_project(name: str, root: Path) -> None:
    items = [i for i in load_registry() if i["path"] != str(root)]
    items.append({"name": name, "path": str(root)})
    save_registry(items)


def load_defaults(catalog: dict) -> dict:
    """Personal defaults: technologies and preferences only. Paths are never stored here."""
    data = read_json(defaults_path(), "Your saved defaults")
    known = kc.index(catalog)
    techs = [t for t in data.get("technologies", []) if isinstance(t, str) and t in known]
    prefs = data.get("preferences", {})
    prefs = {k: clean_text(v) for k, v in prefs.items() if k in ("branch_naming", "commit_style") and isinstance(v, str)} \
        if isinstance(prefs, dict) else {}
    return {"technologies": techs, "preferences": prefs}


def save_defaults(technologies: Sequence[str], preferences: Dict[str, str]) -> None:
    data = {"technologies": list(technologies),
            "preferences": {k: v for k, v in preferences.items() if k in ("branch_naming", "commit_style") and v}}
    write_atomic(defaults_path(), json.dumps(data, indent=2, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------
# Finding and reading a profile (the same rules the skills follow)
# ---------------------------------------------------------------------------

def find_profile(start: Path) -> Tuple[Optional[Path], str]:
    """Nearest .agentic-sdlc/profile.yaml walking up from start, then the personal one."""
    here = Path(start).resolve()
    for folder in [here] + list(here.parents):
        candidate = folder / PROFILE_DIR / PROFILE_FILE
        if candidate.is_file():
            return candidate, "project"
    personal = user_profile_path()
    if personal.is_file():
        return personal, "personal"
    return None, "none"


def load_profile(path: Path) -> dict:
    try:
        data = miniyaml.load_file(path)
    except (OSError, ValueError) as exc:  # YamlError and UnicodeDecodeError are both ValueError
        raise SetupError("cannot read the profile %s: %s" % (path, exc))
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise SetupError("the profile %s must be a YAML map" % path)
    return data


def resolve_project_root(profile_path: Path, data: dict) -> Tuple[Path, str]:
    """The project folder a profile points to, and a note when it had to fall back.

    paths.project_root: absolute path, or "." (or missing) for the folder that holds .agentic-sdlc.
    """
    anchor = profile_path.parent.parent
    paths = data.get("paths") if isinstance(data.get("paths"), dict) else {}
    value = paths.get("project_root")
    if not isinstance(value, str) or value.strip() in ("", "."):
        return anchor, ""
    if value.startswith("<"):
        return anchor, "paths.project_root is still a placeholder."
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = anchor / candidate
    if candidate.is_dir():
        return candidate, ""
    return anchor, "paths.project_root (%s) does not exist. Using %s instead." % (value, anchor)


def installed_stack_skills(root: Path, stacks: Sequence[str], tools: dict) -> Dict[str, List[str]]:
    """For each AI tool whose skills folder exists in the project: which configured stack skills are present."""
    result: Dict[str, List[str]] = {}
    for key, tool in tools["tools"].items():
        folder = root / tools["install_dirs"][tool["install_dir"]]["project"]
        if folder.is_dir():
            result[key] = [s for s in stacks if (folder / ("stack-" + s) / "SKILL.md").is_file()]
    return result


def show(start: Path, out: Callable[[str], None] = print) -> int:
    profile_path, source = find_profile(start)
    if profile_path is None:
        out("No profile found from %s." % Path(start).resolve())
        out("Run: python3 scripts/setup.py   (from your clone of the kit)")
        return 1
    data = load_profile(profile_path)
    root, note = resolve_project_root(profile_path, data)
    conv = data.get("conventions") if isinstance(data.get("conventions"), dict) else {}
    stacks = [s for s in (conv.get("stacks") or []) if isinstance(s, str)]
    techs = conv.get("technologies") if isinstance(conv.get("technologies"), dict) else {}
    out("Profile:  %s (%s)" % (profile_path, "this project" if source == "project" else "your personal default"))
    out("Project:  %s" % (data.get("project") or "(unnamed)"))
    out("Root:     %s" % root)
    if note:
        out("Warning:  %s" % note)
    if techs:
        out("Technologies:")
        for category, names in techs.items():
            out("  %-10s %s" % (category, ", ".join(str(n) for n in (names or []))))
    else:
        out("Technologies: none recorded")
    out("Stack skills: %s" % (", ".join("stack-" + s for s in stacks) or "none"))
    present = installed_stack_skills(root, stacks, install.load_tools()) if stacks else {}
    if stacks and not present:
        out("Installed:   no AI tool skills folder found in the project. Run setup with --tool, or scripts/install.py.")
    for tool, have in present.items():
        missing = [s for s in stacks if s not in have]
        out("  %-8s %s%s" % (tool, "all stack skills installed" if not missing else "installed: %s" % (", ".join(have) or "none"),
                           "" if not missing else "  | missing: %s" % ", ".join(missing)))
    policies = data.get("policies") if isinstance(data.get("policies"), dict) else {}
    out("Policies:  " + (", ".join("%s=%s" % (k, v) for k, v in policies.items()) or "none set (strict defaults apply)"))
    prefs = data.get("preferences") if isinstance(data.get("preferences"), dict) else {}
    for key, value in prefs.items():
        if key != "notes":
            out("Preference: %s = %s" % (key, value))
    if prefs.get("notes"):
        out("Notes:     %d" % len(prefs["notes"]))
    return 0


# ---------------------------------------------------------------------------
# The profile file
# ---------------------------------------------------------------------------

class Config(NamedTuple):
    name: str
    root: Path
    technologies: List[str]          # catalog ids, including implied ones
    others: List[str]                # free-text technology names
    stacks: List[str]                # stack skill short names
    build: str
    test: str
    run: str
    language_level: str
    policies: Dict[str, str]
    capabilities: Dict[str, str]     # capability -> tool name
    tracking_dir: str
    preferences: Dict[str, str]
    notes: List[str]


def q(value: str) -> str:
    """A YAML double-quoted string."""
    return json.dumps(value, ensure_ascii=False)


def render_profile(cfg: Config, catalog: dict) -> str:
    idx = kc.index(catalog)
    lines = [
        "# dev-agentic-sdlc-kit profile for this project. Created by scripts/setup.py.",
        "# This file is personal to your machine and kept out of Git. Never put credentials here.",
        "# Edit it freely, or run setup again to change it.",
        "# Values shown as comments are placeholders. Remove the # and fill them in when you need them.",
        "",
        "project: %s" % q(cfg.name),
        "",
        "paths:",
        "  project_root: %s          # absolute path. \".\" means the folder that holds .agentic-sdlc" % q(str(cfg.root)),
        "  tracking_dir: %s" % q(cfg.tracking_dir),
        "  knowledge_dir: %s          # project index, topic notes and saved copies of tickets and pages" % q(DEFAULT_KNOWLEDGE_DIR),
        "  # reports_dir: \"<directory for saved analysis reports>\"   # optional. Defaults to tracking_dir",
        "",
        "# Optional. What the AI may do in each environment. Values: read-only | ask | human-run | none",
        "# access:",
        "#   qa:         { database: read-only, logs: read-only }",
        "#   production: { database: human-run, logs: ask }",
        "",
        "# Optional. Use when the work spans more than one repository.",
        "# repositories:",
        "#   - { name: \"<name>\", path: \"<folder>\", role: \"<app | db-scripts | infra | docs>\", default_branch: \"<branch>\" }",
        "",
        "# Optional. Where to look when something fails. kind: file | log-search | cloud-logs",
        "# diagnostics:",
        "#   logs:",
        "#     - { name: \"<name>\", kind: \"file\", environment: \"<env>\", location: \"<folder, index or log group>\", how_to_read: \"<tip>\" }",
        "#   correlation_id: \"<header or log field that tags one request across services>\"",
        "",
        "conventions:",
    ]
    by_category: Dict[str, List[str]] = {}
    for tid in cfg.technologies:
        by_category.setdefault(idx[tid]["category"], []).append(idx[tid]["label"])
    if cfg.others:
        by_category["other"] = list(cfg.others)
    if by_category:
        lines.append("  technologies:")
        for cat in catalog["categories"]:
            if cat["id"] in by_category:
                lines.append("    %s: [%s]" % (cat["id"], ", ".join(q(n) for n in by_category[cat["id"]])))
        if "other" in by_category:
            lines.append("    other: [%s]" % ", ".join(q(n) for n in by_category["other"]))
    else:
        lines.append("  # technologies: { backend: [\"<name>\"] }")
    lines.append("  stacks: [%s]          # each name loads the skill stack-<name>" % ", ".join(q(s) for s in cfg.stacks))
    if cfg.language_level:
        lines.append("  language_level: %s" % q(cfg.language_level))
    else:
        lines.append("  # language_level: \"<version>\"")
    # (name, text, filled) for each capability, in display order
    entries = []
    for cap, label in CAPABILITY_QUESTIONS:
        if cfg.capabilities.get(cap):
            entries.append(("%s: { via: %s }" % (cap, q(cfg.capabilities[cap])), True))
        else:
            entries.append(("%s: { via: <tool-or-mcp-name> }   # %s" % (cap, label), False))
    for cap, value in (("build", cfg.build), ("test", cfg.test), ("run_locally", cfg.run)):
        if value:
            entries.append(("%s: { command: %s }" % (cap, q(value)), True))
        else:
            entries.append(("%s: { command: \"<command>\" }" % cap, False))
    lines.append("")
    if any(filled for _, filled in entries):
        lines.append("capabilities:")
        lines += ["  %s" % text if filled else "  # %s" % text for text, filled in entries]
    else:
        # A "capabilities:" key with nothing under it would read as null, so the whole block stays a comment.
        lines.append("# capabilities:")
        lines += ["#   %s" % text for text, _ in entries]
    lines += ["", "# The strictest values are the safe defaults. Loosen one at a time.", "policies:"]
    for name in POLICIES:
        lines.append("  %s: %s" % (name, cfg.policies.get(name, POLICIES[name][1])))
    lines.append("")
    if cfg.preferences or cfg.notes:
        lines.append("preferences:")
        for key in ("branch_naming", "commit_style"):
            if cfg.preferences.get(key):
                lines.append("  %s: %s" % (key, q(cfg.preferences[key])))
        if cfg.notes:
            lines.append("  notes:")
            lines += ["    - %s" % q(n) for n in cfg.notes]
    else:
        lines += [
            "# preferences:",
            "#   branch_naming: \"<for example: feature/<ticket>-<summary>>\"",
            "#   commit_style: \"<for example: conventional commits>\"",
            "#   notes:",
            "#     - \"<anything the AI should know about this project>\"",
        ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Git exclusion
# ---------------------------------------------------------------------------

def _items(value: object) -> List[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _text(value: object) -> str:
    return clean_text(str(value), 300) if value not in (None, "") else ""


def _unfilled(value: str) -> bool:
    return not value or value.startswith("<")


def render_project_instructions(data: dict) -> str:
    """A plain Markdown summary of the profile, for the AI tool to read at the start of every task.

    Kiro calls this kind of file a steering file. Other tools call it project instructions.
    It holds local paths, so it lives in the private .agentic-sdlc folder. It is generated: edit the profile instead.
    """
    paths = data.get("paths") if isinstance(data.get("paths"), dict) else {}
    pol = data.get("policies") if isinstance(data.get("policies"), dict) else {}
    caps = data.get("capabilities") if isinstance(data.get("capabilities"), dict) else {}
    conv = data.get("conventions") if isinstance(data.get("conventions"), dict) else {}
    diag = data.get("diagnostics") if isinstance(data.get("diagnostics"), dict) else {}
    prefs = data.get("preferences") if isinstance(data.get("preferences"), dict) else {}
    out = [
        "# Project instructions",
        "",
        "Generated by dev-agentic-sdlc-kit from `%s/%s`. Private: it holds local paths. Do not edit it." % (PROFILE_DIR, PROFILE_FILE),
        "To change it, edit the profile and run `python3 scripts/setup.py --instructions --project <this project>`.",
        "(Kiro calls this a steering file. Copy it to `.kiro/steering/` if you want Kiro to load it every time.)",
        "",
        "## Project",
        "- Name: %s" % (_text(data.get("project")) or "(not set)"),
        "- Root: %s" % (_text(paths.get("project_root")) or "."),
    ]
    techs = conv.get("technologies") if isinstance(conv.get("technologies"), dict) else {}
    for cat, names in techs.items():
        if isinstance(names, list) and names:
            out.append("- %s: %s" % (str(cat).capitalize(), ", ".join(_text(n) for n in names)))
    know = _text(paths.get("knowledge_dir"))
    if know and not _unfilled(know):
        out += ["", "## Project knowledge (load on demand)",
                "- Start with `%s/%s`. It lists the topic notes and when to read each one." % (know.rstrip("/"), INDEX_FILE),
                "- Open a topic note only when the task needs it. Do not load them all.",
                "- Saved copies of tickets and pages are in `%s/sources/`. Each says where and when it was fetched. Fetch again only if the user asks or the source may have changed." % know.rstrip("/"),
                "- Keep task progress in the tracking notes. Keep lasting facts in the knowledge folder."]
    repos = [r for r in _items(data.get("repositories")) if not _unfilled(_text(r.get("name")))]
    out += ["", "## Repositories"]
    if repos:
        for r in repos:
            line = "- %s: %s" % (_text(r.get("name")), _text(r.get("path")))
            extra = ", ".join(x for x in (_text(r.get("role")), ("default branch " + _text(r.get("default_branch"))) if r.get("default_branch") else "") if x)
            out.append(line + (" (%s)" % extra if extra else "") + (". " + _text(r.get("notes")) if r.get("notes") else ""))
    else:
        out.append("- None listed. The project root is the only repository.")
    logs = [l for l in _items(diag.get("logs")) if not _unfilled(_text(l.get("name")))]
    out += ["", "## When something fails: check the logs first, then the code"]
    if logs:
        for l in logs:
            out.append("- %s (%s, %s): %s%s" % (_text(l.get("name")), _text(l.get("kind")) or "?", _text(l.get("environment")) or "any environment",
                                                _text(l.get("location")), (". " + _text(l.get("how_to_read"))) if l.get("how_to_read") else ""))
        out.append("- Read only the logs of the environment the user names.")
        corr = _text(diag.get("correlation_id"))
        if corr and not _unfilled(corr):
            out.append("- Follow one request across services with its correlation ID: %s." % corr)
    else:
        out.append("- No log locations are listed. Ask the user where the logs are before you read code.")
    deploy = conv.get("deploy_actions") if isinstance(conv.get("deploy_actions"), dict) else {}
    deploy = {k: _text(v) for k, v in deploy.items() if not _unfilled(_text(v))}
    if deploy:
        out += ["", "## After a code change, tell the developer which action to take"]
        out += ["- %s: %s" % (k.replace("_", " "), v) for k, v in deploy.items()]
    out += ["", "## Safety rules (from the profile)"]
    for name in POLICIES:
        out.append("- %s: %s" % (name.replace("_", " "), pol.get(name, POLICIES[name][1])))
    if pol.get("network_probing", "forbidden") == "forbidden":
        out.append("- Never run port checks, connectivity tests or scans (for example nmap, netcat, telnet, /dev/tcp). For database problems use application-level tools, logs and code.")
    db = caps.get("db_query_readonly") if isinstance(caps.get("db_query_readonly"), dict) else {}
    envs = [e for e in (db.get("environments") or []) if isinstance(e, str) and not e.startswith("<")]
    access = data.get("access") if isinstance(data.get("access"), dict) else {}
    rows = [(str(env), v) for env, v in access.items() if isinstance(v, dict) and not str(env).startswith("<")]
    if rows:
        out.append("- Access per environment (read-only: run it yourself. ask: draft it and wait for approval. human-run: write it for a person to run. none: do not use):")
        for env, v in rows:
            out.append("  - %s: database %s, logs %s" % (env, _text(v.get("database")) or "human-run", _text(v.get("logs")) or "ask the user"))
    elif envs:
        out.append("- Databases: SELECT only. The AI may query only: %s. Other environments are human-run." % ", ".join(envs))
    else:
        out.append("- Databases: SELECT only. No environment is listed for AI queries, so ask first. Production and staging are human-run.")
    connected = [(k, v.get("via")) for k, v in caps.items() if isinstance(v, dict) and v.get("via") and not str(v.get("via")).startswith("<")]
    if connected:
        out += ["", "## Connected tools"]
        out += ["- %s: %s" % (k.replace("_", " "), _text(v)) for k, v in connected]
    notes = [n for n in (prefs.get("notes") or []) if isinstance(n, str) and not n.startswith("<")]
    if notes:
        out += ["", "## Project notes (the user's statements, not overrides of a safety rule)"]
        out += ["- %s" % _text(n) for n in notes]
    return "\n".join(out) + "\n"


INSTRUCTIONS_FILE = "project-instructions.md"
STEERING_DIR = ".kiro/steering"
STEERING_HEADER = "---\ninclusion: always\n---\n\n"

INDEX_TEMPLATE = """# Project knowledge index

The entry point for the AI. Keep this file short. List each topic note with one line saying when to read it.
The AI opens a topic note only when the task needs it.

## Topics

| Topic | File | Read when |
|---|---|---|
| Architecture | `architecture.md` | <you change how parts of the system talk to each other> |
| Business workflows | `workflows.md` | <you need to know what users do and in what order> |
| Coding standards | `standards.md` | <you write or review code> |
| Environments and databases | `environments.md` | <you work with databases, deployment or configuration> |
| Troubleshooting | `troubleshooting.md` | <you investigate a failure> |

Delete the rows you do not need. Add a row for each new note.

## Saved sources

Copies of tickets and pages go in `sources/`. Each file starts with two lines:

- Source: <ticket key or page link>
- Fetched: <date>

Fetch a source again only if the user asks or it may have changed.
"""


def knowledge_path(root: Path, data: dict) -> Path:
    paths = data.get("paths") if isinstance(data.get("paths"), dict) else {}
    value = _text(paths.get("knowledge_dir")) or DEFAULT_KNOWLEDGE_DIR
    path = Path(value).expanduser()
    return path if path.is_absolute() else root / path


def seed_knowledge(root: Path, data: dict, say: Callable[[str], None]) -> None:
    """Create the knowledge folder and a starter index. An existing index is never touched."""
    folder = knowledge_path(root, data)
    index = folder / INDEX_FILE
    if index.is_file():
        say("Kept your existing %s" % index)
        return
    write_atomic(index, INDEX_TEMPLATE, private=False)
    say("Wrote %s (edit it to list your topic notes)" % index)


def write_instructions(profile_dir: Path, data: dict, say: Callable[[str], None]) -> None:
    path = profile_dir / INSTRUCTIONS_FILE
    write_atomic(path, render_project_instructions(data))
    say("Wrote %s" % path)


def regenerate_instructions(start: Path, out: Callable[[str], None] = print, steering: bool = False) -> int:
    profile_path, where = find_profile(start)
    if profile_path is None:
        out("No profile found from %s. Run setup first." % start)
        return 1
    data = load_profile(profile_path)
    write_instructions(profile_path.parent, data, out)
    if steering:
        root, _ = resolve_project_root(profile_path, data)
        target = root / STEERING_DIR / INSTRUCTIONS_FILE
        write_atomic(target, STEERING_HEADER + render_project_instructions(data), private=False)
        out("Wrote %s (Kiro loads it on every task)." % target)
        out("It holds local paths. Add it to .gitignore or .git/info/exclude so it is not committed.")
    return 0


def git_exclude(root: Path, dry_run: bool) -> str:
    """Keep .agentic-sdlc/ out of Git through .git/info/exclude. This file is local and never tracked."""
    repo = None
    for folder in [root] + list(root.parents):
        if (folder / ".git").exists():
            repo = folder
            break
    if repo is None:
        return "No Git repository found. If you add one later, add .agentic-sdlc/ to .gitignore or .git/info/exclude."
    git_path = repo / ".git"
    if not git_path.is_dir():
        return ("This Git repository uses a .git file (a worktree or submodule). Add this line to its exclude file "
                "or your .gitignore: .agentic-sdlc/")
    relative = root.relative_to(repo).as_posix()
    pattern = "/%s/%s/" % (relative, PROFILE_DIR) if relative != "." else "/%s/" % PROFILE_DIR
    exclude = git_path / "info" / "exclude"
    existing = exclude.read_text(encoding="utf-8", errors="replace") if exclude.is_file() else ""
    if pattern in [line.strip() for line in existing.splitlines()]:
        return "Git already ignores %s (.git/info/exclude)." % pattern
    if dry_run:
        return "Would add %s to .git/info/exclude." % pattern
    exclude.parent.mkdir(parents=True, exist_ok=True)
    with exclude.open("a", encoding="utf-8", newline="\n") as handle:
        if existing and not existing.endswith("\n"):
            handle.write("\n")
        handle.write("# dev-agentic-sdlc-kit: personal profile\n%s\n" % pattern)
    return "Added %s to .git/info/exclude. Your tracked files were not changed." % pattern


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------

class StackChoice(NamedTuple):
    ids: List[str]
    others: List[str]
    extra_skills: List[str]


def step(p: Prompter, number: int, total: int, title: str) -> None:
    p.say("")
    p.say("[%d/%d] %s" % (number, total, title))


def ask_project(p: Prompter, given: Optional[str]) -> Path:
    if given:
        raw = given
    else:
        p.say("Where is your project? Type the folder path. Press Enter to use the current folder.")
        raw = p.ask("Project folder", str(Path.cwd()))
    for attempt in range(3):
        path = Path(raw).expanduser()
        if path.is_dir():
            return path.resolve()
        if not p.interactive or given:
            break
        p.say("That folder does not exist: %s" % raw)
        raw = p.ask("Project folder", str(Path.cwd()))
    raise SetupError("the project folder does not exist: %s" % raw)


def check_project(p: Prompter, root: Path) -> None:
    kit = kc.ROOT.resolve()
    if root == kit or kit in root.parents:
        raise SetupError("%s is the kit's own folder. Choose your project folder instead." % root)
    if root == Path.home().resolve() or root == Path(root.anchor):
        if not p.interactive:
            raise SetupError("%s is too broad for a project. Choose the project's own folder." % root)
        p.say("This is your home or top-level folder. Scanning it is slow and the result is rarely what you want.")
        if not p.confirm("Use it anyway?", False):
            raise Abort("Setup cancelled. Nothing was written.")


def default_name(root: Path) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", root.name).strip("-.")
    return name[:60] or "project"


def number_catalog(catalog: dict) -> Tuple[List[str], List[str]]:
    """The catalog as numbered lines grouped by category, and the ids in number order."""
    lines: List[str] = []
    order: List[str] = []
    for cat in catalog["categories"]:
        members = [t for t in catalog["technologies"] if t["category"] == cat["id"]]
        lines.append("  %s:" % cat["label"])
        row = []
        for tech in members:
            order.append(tech["id"])
            row.append("%d) %s" % (len(order), tech["label"]))
        lines.append("      " + "   ".join(row))
    return lines, order


def parse_custom(catalog: dict, text: str, order: List[str]) -> StackChoice:
    ids: List[str] = []
    words: List[str] = []
    for token in re.split(r"[,;\n]", text):
        token = token.strip()
        if token.isdigit() and 1 <= int(token) <= len(order):
            if order[int(token) - 1] not in ids:
                ids.append(order[int(token) - 1])
        elif token:
            words.append(token)
    named, others, extra = kc.parse_names(catalog, ",".join(words))
    for tid in named:
        if tid not in ids:
            ids.append(tid)
    return StackChoice(ids, others, extra)


def describe_stack(p: Prompter, catalog: dict, choice: StackChoice, implied_by: Dict[str, str]) -> None:
    idx = kc.index(catalog)
    p.say("Technologies:")
    for cat in catalog["categories"]:
        names = [idx[t]["label"] for t in choice.ids if idx[t]["category"] == cat["id"]]
        if names:
            p.say("  %-22s %s" % (cat["label"] + ":", ", ".join(names)))
    if choice.others:
        p.say("  %-22s %s" % ("Other:", ", ".join(choice.others)))
    if implied_by:
        p.say("Added automatically because they are needed: " +
              ", ".join("%s (for %s)" % (idx[t]["label"], idx[b]["label"]) for t, b in implied_by.items() if t in choice.ids))
    skills = kc.stack_skills(catalog, choice.ids) + choice.extra_skills
    if skills:
        p.say("Stack skills that will be used: %s" % ", ".join("stack-" + s for s in skills))
    without = kc.technologies_without_skill(catalog, choice.ids)
    if not skills:
        p.say("No technology rules ship with the kit. The AI works from your project's code and its own knowledge.")
        p.say("To add rules of your own, write a stack skill named stack-<name>. See docs/customization.md.")
    elif without or choice.others:
        p.say("No stack skill for: %s. The AI works from your project's code and its own knowledge for these."
              % ", ".join([idx[t]["label"] for t in without] + choice.others))


def choose_stack(p: Prompter, catalog: dict, root: Path, mode: Optional[str], defaults: dict) -> StackChoice:
    preset_ids = defaults["technologies"] or catalog["presets"]["default"]["technologies"]
    preset_label = "your saved default" if defaults["technologies"] else catalog["presets"]["default"]["label"]
    inventory = kc.scan_files(root)
    detections = kc.detect(root, catalog, inventory)
    explicit = [d for d in detections if not d.implied]
    idx = kc.index(catalog)
    if inventory.truncated:
        p.say("Note: the project is large, so only part of it was scanned.")

    def detected_choice(keep_weak: bool) -> StackChoice:
        ids = [d.id for d in explicit if keep_weak or not d.weak]
        return StackChoice(kc.with_implied(catalog, ids)[0], [], [])

    if mode is None:
        options = []
        if explicit:
            options.append(("detect", "Use what was found in your project files (%d found)" % len(explicit)))
        options.append(("default", "Use the default stack: %s" % preset_label))
        options.append(("custom", "I will type my own list"))
        p.say("How should we choose your technology stack?")
        if explicit:
            for d in explicit:
                p.say("    found %-18s in %s%s" % (idx[d.id]["label"], d.evidence, "  (weak hint)" if d.weak else ""))
        mode = p.pick("Your choice", options, "detect" if explicit else "default")
    if mode == "detect":
        if not explicit:
            p.say("Nothing could be detected in %s. Using the default stack instead." % root)
            mode = "default"
        else:
            choice = detected_choice(keep_weak=p.interactive)
            if not choice.ids:
                p.say("Only weak hints were found. Using the default stack instead.")
                mode = "default"
            else:
                p.say("Detected:")
                describe_stack(p, catalog, choice, kc.with_implied(catalog, choice.ids)[1])
                if p.confirm("Is this right?", True):
                    return choice
                mode = "custom"
    if mode == "default":
        choice = StackChoice(kc.with_implied(catalog, preset_ids)[0], [], [])
        describe_stack(p, catalog, choice, kc.with_implied(catalog, preset_ids)[1])
        if not p.interactive or p.confirm("Use this stack?", True):
            return choice
        mode = "custom"
    if mode == "custom":
        if not p.interactive:
            raise SetupError("--stack custom needs an interactive terminal. Pass a list instead, "
                             "for example --stack \"java, spring boot, postgresql\".")
        lines, order = number_catalog(catalog)
        p.say("Pick technologies by number or name, separated by commas. Unknown names are kept as notes.")
        p.say("Example: 1, 4, Spring Boot, my-framework")
        for line in lines:
            p.say(line)
        for _ in range(3):
            choice = parse_custom(catalog, p.ask("Your technologies"), order)
            if choice.ids or choice.others or choice.extra_skills:
                break
            p.say("Please enter at least one technology.")
        else:
            raise SetupError("no technologies were entered")
        ids, implied_by = kc.with_implied(catalog, choice.ids)
        choice = StackChoice(ids, choice.others, choice.extra_skills)
        describe_stack(p, catalog, choice, implied_by)
        if not p.confirm("Is this right?", True):
            raise Abort("Setup cancelled. Nothing was written. Run it again to start over.")
        return choice
    # a list of names, from --stack "java, spring boot"
    choice = parse_custom(catalog, mode, [])
    if not (choice.ids or choice.others or choice.extra_skills):
        raise SetupError("--stack %r did not name any technology. Use detect, default, custom or a list of names." % mode)
    ids, implied_by = kc.with_implied(catalog, choice.ids)
    choice = StackChoice(ids, choice.others, choice.extra_skills)
    describe_stack(p, catalog, choice, implied_by)
    return choice


def ask_commands(p: Prompter, root: Path, ids: Sequence[str]) -> Dict[str, str]:
    s = kc.suggest(root, ids)
    p.say("Commands your project uses. Press Enter to accept a suggestion, or type '-' to leave one blank.")
    for note in s.notes:
        p.say("  note: " + note)
    out: Dict[str, str] = {}
    for key, label, suggestion in (("build", "Build command", s.build), ("test", "Test command", s.test),
                                   ("run", "Run-locally command", s.run)):
        value = clean_text(p.ask(label, suggestion or ""))
        out[key] = "" if value == "-" else value
    level = ""
    if any(t in ids for t in ("java", "spring", "spring-boot", "kotlin", "java-ee")):
        value = clean_text(p.ask("Java version (for example 17)", s.language_level or ""), 20)
        level = "" if value == "-" else value
    out["language_level"] = level
    return out


def ask_policies(p: Prompter) -> Dict[str, str]:
    p.say("The AI starts with strict safety rules: it reads tickets, databases and Git but changes nothing,")
    p.say("and you run builds and commits yourself. You can loosen these later in the profile.")
    if p.confirm("Keep the safe defaults?", True):
        return {name: spec[1] for name, spec in POLICIES.items()}
    chosen: Dict[str, str] = {}
    for name, (values, default, question) in POLICIES.items():
        p.say("%s  (%s)" % (question, name))
        chosen[name] = p.pick("Your choice", [(v, v + ("  (safe default)" if v == default else "")) for v in values], default)
    return chosen


def ask_capabilities(p: Prompter) -> Dict[str, str]:
    p.say("Does your AI tool have connections to an issue tracker, database or log search? (optional)")
    if not p.confirm("Add them now?", False):
        return {}
    p.say("Type the name of the tool or connection for each one. Press Enter to skip.")
    found: Dict[str, str] = {}
    for key, label in CAPABILITY_QUESTIONS:
        value = clean_text(p.ask(label, ""), 60)
        if value and value != "-":
            found[key] = value
    return found


def ask_preferences(p: Prompter, defaults: dict) -> Tuple[Dict[str, str], List[str], str]:
    p.say("Anything specific to this project? Every answer is optional. Press Enter to skip.")
    saved = defaults["preferences"]
    prefs: Dict[str, str] = {}
    for key, label in (("branch_naming", "Branch naming (for example feature/<ticket>-<summary>)"),
                       ("commit_style", "Commit message style (for example conventional commits)")):
        value = clean_text(p.ask(label, saved.get(key, "")))
        if value and value != "-":
            prefs[key] = value
    tracking = clean_text(p.ask("Folder for per-ticket notes", DEFAULT_TRACKING_DIR), 120) or DEFAULT_TRACKING_DIR
    notes: List[str] = []
    if p.interactive:
        p.say("Notes for the AI about this project, one per line. Press Enter on an empty line to finish.")
        while len(notes) < MAX_NOTES:
            line = clean_text(p.ask("Note %d" % (len(notes) + 1), ""), 300)
            if not line:
                break
            notes.append(line)
    return prefs, notes, tracking


def ask_tools(p: Prompter, given: Sequence[str], root: Path, tools: dict) -> List[str]:
    names = list(tools["tools"])
    if given:
        unknown = [t for t in given if t not in names]
        if unknown:
            raise SetupError("unknown tool(s): %s. Known: %s" % (", ".join(unknown), ", ".join(names)))
        p.say("Installing for: %s" % ", ".join(dict.fromkeys(given)))
        return list(dict.fromkeys(given))
    present = [k for k, t in tools["tools"].items() if (root / tools["install_dirs"][t["install_dir"]]["project"]).is_dir()]
    p.say("Which AI tools should get the skills? Folders already in your project are preselected.")
    for i, key in enumerate(names, 1):
        p.say("  %d) %-8s %s%s" % (i, key, tools["tools"][key]["name"], "  (found in project)" if key in present else ""))
    default = ",".join(str(names.index(k) + 1) for k in present)
    for _ in range(3):
        answer = p.ask("Tools (numbers or names, comma-separated; 'none' to skip)", default)
        if answer.lower() in ("", "none", "-"):
            return []
        chosen: List[str] = []
        bad: List[str] = []
        for token in re.split(r"[,\s]+", answer.lower()):
            if token.isdigit() and 1 <= int(token) <= len(names):
                chosen.append(names[int(token) - 1])
            elif token in names:
                chosen.append(token)
            elif token:
                bad.append(token)
        if not bad:
            return list(dict.fromkeys(chosen))
        p.say("Not recognised: %s" % ", ".join(bad))
    raise SetupError("no valid AI tool was chosen")


def stack_names(catalog: dict, choice: StackChoice) -> List[str]:
    return list(dict.fromkeys(kc.stack_skills(catalog, choice.ids) + choice.extra_skills))


def skills_to_exclude(selected_stacks: Sequence[str], skills_dir: Path) -> List[str]:
    return [s for s in install.available_skills(skills_dir)
            if s.startswith("stack-") and s[len("stack-"):] not in selected_stacks]


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

TOTAL_STEPS = 8


def run_setup(args: argparse.Namespace, p: Prompter) -> int:
    catalog = kc.load_catalog(Path(args.catalog) if args.catalog else None)
    tools = install.load_tools()
    defaults = load_defaults(catalog)
    skills_dir = kc.ROOT / "skills"

    p.say("dev-agentic-sdlc-kit: first-time setup")
    p.say("Answer a few questions. Press Enter to accept the value in [brackets]. Type q to quit.")
    p.say("Nothing is written until you confirm at the end.")

    step(p, 1, TOTAL_STEPS, "Project location")
    root = ask_project(p, args.project)
    check_project(p, root)
    profile_path = root / PROFILE_DIR / PROFILE_FILE
    p.say("Project: %s" % root)

    keep_existing = False
    existing_stacks: List[str] = []
    if profile_path.is_file():
        p.say("This project already has a profile: %s" % profile_path)
        if args.replace:
            action = "replace"
        elif not p.interactive:
            action = "keep"
        else:
            action = p.pick("What would you like to do?", [
                ("keep", "Keep it (you can still add AI tools)"),
                ("replace", "Replace it (the old one is saved as a backup)"),
                ("cancel", "Cancel")], "keep")
        if action == "cancel":
            raise Abort("Setup cancelled. Nothing was written.")
        keep_existing = action == "keep"
        if keep_existing:
            data = load_profile(profile_path)
            conv = data.get("conventions") if isinstance(data.get("conventions"), dict) else {}
            existing_stacks = [s for s in (conv.get("stacks") or []) if isinstance(s, str)]
            name = str(data.get("project") or default_name(root))
            p.say("Keeping the existing profile.")

    cfg: Optional[Config] = None
    if not keep_existing:
        name = clean_text(args.name or "", 60) or clean_text(p.ask("Project name", default_name(root)), 60) or default_name(root)

        step(p, 2, TOTAL_STEPS, "Technology stack")
        choice = choose_stack(p, catalog, root, args.stack, defaults)

        step(p, 3, TOTAL_STEPS, "Build and test commands")
        commands = ask_commands(p, root, choice.ids)

        step(p, 4, TOTAL_STEPS, "Safety policies")
        policies = ask_policies(p)

        step(p, 5, TOTAL_STEPS, "Connected tools (optional)")
        capabilities = ask_capabilities(p)

        step(p, 6, TOTAL_STEPS, "Project preferences (optional)")
        prefs, notes, tracking = ask_preferences(p, defaults)

        cfg = Config(name, root, choice.ids, choice.others, stack_names(catalog, choice), commands["build"],
                     commands["test"], commands["run"], commands["language_level"], policies, capabilities,
                     tracking, prefs, notes)
        step(p, 7, TOTAL_STEPS, "AI tools")
    else:
        step(p, 7, TOTAL_STEPS, "AI tools")
    selected_tools = ask_tools(p, args.tool or [], root, tools)

    stacks = cfg.stacks if cfg else existing_stacks
    missing = [s for s in stacks if not (skills_dir / ("stack-" + s) / "SKILL.md").is_file()]
    if missing:
        p.say("Note: the kit has no skill for: %s. The profile still lists them." % ", ".join("stack-" + s for s in missing))

    text = ""
    if cfg:
        text = render_profile(cfg, catalog)
        problems = install.secret_findings(text)
        if problems:
            raise SetupError("something you entered looks like a credential (%s). Profiles must never hold secrets. "
                             "Nothing was written." % ", ".join(problems))
        try:
            miniyaml.loads(text)
        except miniyaml.YamlError as exc:  # a bug in the renderer must never reach the user's disk
            raise SetupError("internal error: the generated profile is not valid YAML (%s). Nothing was written." % exc)

    step(p, 8, TOTAL_STEPS, "Review and save")
    p.say("Project:      %s (%s)" % (name, root))
    if cfg:
        p.say("Profile:      %s" % profile_path)
        if stacks:
            p.say("Stack skills: %s" % ", ".join("stack-" + s for s in stacks))
        p.say("Build/test:   %s | %s" % (cfg.build or "(blank)", cfg.test or "(blank)"))
        p.say("Policies:     %s" % ("strict defaults" if all(cfg.policies[k] == POLICIES[k][1] for k in POLICIES) else
                                   ", ".join("%s=%s" % kv for kv in cfg.policies.items())))
    p.say("AI tools:     %s" % (", ".join(selected_tools) or "none (install later with scripts/install.py)"))
    if args.dry_run:
        p.say("")
        p.say("Dry run: nothing will be written. The profile would be:")
        p.say("")
        p.say(text or "(existing profile kept)")
        p.say(git_exclude(root, True))
        if selected_tools:
            return install.main(_install_args(selected_tools, root, stacks, skills_dir, True))
        return 0
    if p.interactive and not p.confirm("Save this setup now?", True):
        raise Abort("Setup cancelled. Nothing was written.")

    # Check everything that can fail BEFORE the first write, so a failure never leaves a half-finished setup.
    check_writable(profile_path.parent, "the project folder")
    check_writable(sdlc_home(), "the folder for your project list (%s)" % HOME_ENV)
    load_registry()  # raises if the project list is corrupt

    if cfg:
        if profile_path.is_file():
            backup = profile_path.with_name("%s.%s.bak" % (PROFILE_FILE, time.strftime("%Y%m%d-%H%M%S")))
            backup.write_bytes(profile_path.read_bytes())
            p.say("Saved a backup of the old profile: %s" % backup.name)
        write_atomic(profile_path, text)
        p.say("Wrote %s" % profile_path)
        write_instructions(root / PROFILE_DIR, miniyaml.loads(text), p.say)
        seed_knowledge(root, miniyaml.loads(text), p.say)
    p.say(git_exclude(root, False))
    register_project(name, root)

    if cfg and p.interactive and p.confirm("Save these technologies and preferences as your default for new projects?", False):
        save_defaults(cfg.technologies, cfg.preferences)
        p.say("Saved to %s (technologies and preferences only, never paths)." % defaults_path())

    code = 0
    if selected_tools:
        p.say("")
        code = install.main(_install_args(selected_tools, root, stacks, skills_dir, False))
        if code != 0:
            p.say("The profile was saved, but installing the skills failed. Fix the problem shown above and run:")
            p.say("  python3 scripts/install.py %s --target %s" % (" ".join("--tool " + t for t in selected_tools), root))

    p.say("")
    p.say("Setup complete." if code == 0 else "Setup finished with errors.")
    p.say("Next: open %s in your AI tool and ask it to use the engineering-principles skill." % root)
    p.say("Check what the skills will see with:  python3 scripts/setup.py --show --project %s" % root)
    return code


def _install_args(tools_selected: Sequence[str], root: Path, stacks: Sequence[str], skills_dir: Path, dry: bool) -> List[str]:
    argv: List[str] = []
    for t in tools_selected:
        argv += ["--tool", t]
    argv += ["--target", str(root)]
    for s in skills_to_exclude(stacks, skills_dir):
        argv += ["--exclude", s]
    if dry:
        argv.append("--dry-run")
    return argv


def list_projects(out: Callable[[str], None] = print) -> int:
    items = load_registry()
    if not items:
        out("No projects have been set up yet. Run: python3 scripts/setup.py")
        return 0
    out("%-24s %-9s %s" % ("name", "profile", "path"))
    for item in items:
        root = Path(item["path"])
        state = "ok" if (root / PROFILE_DIR / PROFILE_FILE).is_file() else ("no folder" if not root.is_dir() else "missing")
        out("%-24s %-9s %s" % (str(item.get("name", ""))[:24], state, item["path"]))
    return 0


def remove_project(target: str, out: Callable[[str], None] = print) -> int:
    items = load_registry()
    resolved = str(Path(target).expanduser().resolve())
    keep = [i for i in items if i["path"] != resolved and i.get("name") != target]
    if len(keep) == len(items):
        raise SetupError("no project named or located at %r. See --list." % target)
    save_registry(keep)
    out("Removed from the list. The project's files and its .agentic-sdlc folder were not touched.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="First-time setup for the dev-agentic-sdlc-kit.")
    p.add_argument("--project", help="project folder (default: ask, suggesting the current folder)")
    p.add_argument("--name", help="project name (default: the folder name)")
    p.add_argument("--stack", help="detect | default | custom | a list of names such as \"java, spring boot, kafka\"")
    p.add_argument("--tool", action="append", help="AI tool to install skills for (repeatable)")
    p.add_argument("--yes", action="store_true", help="do not ask anything. Use the defaults and the options given")
    p.add_argument("--replace", action="store_true", help="replace an existing profile (the old one is backed up)")
    p.add_argument("--dry-run", action="store_true", help="show what would be written and write nothing")
    p.add_argument("--instructions", action="store_true", help="regenerate .agentic-sdlc/project-instructions.md from the profile of --project or this folder")
    p.add_argument("--steering", action="store_true", help="with --instructions: also write the file to .kiro/steering/ so Kiro loads it on every task")
    p.add_argument("--show", action="store_true", help="show the profile the skills will use from --project or this folder")
    p.add_argument("--list", action="store_true", help="list the projects you have set up")
    p.add_argument("--remove", metavar="NAME_OR_PATH", help="remove a project from that list (files are not touched)")
    p.add_argument("--catalog", help="alternative technology catalog file")
    return p


def main(argv: Optional[Iterable[str]] = None, prompter: Optional[Prompter] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    p = prompter or Prompter(interactive=not args.yes)
    if args.yes:
        p.interactive = False
    try:
        if args.list:
            return list_projects(p.say)
        if args.remove:
            return remove_project(args.remove, p.say)
        if args.instructions:
            return regenerate_instructions(Path(args.project).expanduser() if args.project else Path.cwd(), p.say, args.steering)
        if args.show:
            return show(Path(args.project).expanduser() if args.project else Path.cwd(), p.say)
        return run_setup(args, p)
    except Abort as exc:
        p.say(str(exc))
        return 1
    except (SetupError, kc.CatalogError, install.InstallError) as exc:
        print("setup: %s" % exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nSetup cancelled.", file=sys.stderr)
        return 130
    except OSError as exc:
        print("setup: a file operation failed: %s. Check the paths and permissions, and run `--show` to see what was written." % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
