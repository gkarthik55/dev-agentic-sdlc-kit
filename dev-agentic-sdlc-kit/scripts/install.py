#!/usr/bin/env python3
"""Install the dev-agentic-sdlc-kit skills for one or more AI coding tools.

Examples:
    install.py --list-tools
    install.py --tool claude --tool kiro --target ~/work/my-project
    install.py --tool copilot --tool gemini --tool codex --scope user
    install.py --tool claude --profile my-profile.yaml --target .
    install.py --tool claude --target . --uninstall
    install.py --tool claude --target . --dry-run

What it does:
  1. Copies the skills (or symlinks them with --link) into each tool's skills folder.
     Tools that read the same folder share one copy.
  2. For a project install, adds a short block to AGENTS.md, and a CLAUDE.md or
     GEMINI.md that imports it for tools that need that. Only the text between the
     kit's marker comments is ever changed. Your own text is never touched.
  3. Optionally copies a profile to .agentic-sdlc/profile.yaml.
  4. Writes a manifest (.dev-agentic-sdlc-kit.json) in each skills folder, so a later
     run only replaces or removes what this installer put there.
  5. Checks the installed skills with scripts/validate.py.

It never overwrites a skill folder it did not install, unless you pass --force.
It never runs the AI tools, the network or any build.

Exit codes: 0 success, 1 failure or failed verification, 2 usage or configuration error.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_generic  # noqa: E402
import validate  # noqa: E402

TOOLS_FILE = ROOT / "adapters" / "tools.json"
VERSION_FILE = ROOT / "VERSION"
MANIFEST = ".dev-agentic-sdlc-kit.json"
BLOCK_BEGIN = "<!-- dev-agentic-sdlc-kit:begin -->"
BLOCK_END = "<!-- dev-agentic-sdlc-kit:end -->"
PROFILE_DIR = ".agentic-sdlc"
PROFILE_FILE = "profile.yaml"
REQUIRED_SKILL = "engineering-principles"
COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "Thumbs.db")


class InstallError(Exception):
    """A problem the user must fix. Printed without a traceback."""


def safe_skill_name(name: object) -> str:
    """Return name if it is a valid skill folder name, else raise.

    Names come from folders on disk and from a manifest file. A manifest can be
    edited by anyone, so a name such as "../x" must never reach a path join.
    """
    if not isinstance(name, str) or not validate.NAME_RE.match(name) or len(name) > validate.MAX_NAME:
        raise InstallError("refusing unsafe skill name %r" % (name,))
    return name


def inside(folder: Path, name: str) -> Path:
    """Return folder/name after checking that it stays inside folder."""
    path = folder / safe_skill_name(name)
    try:
        path.parent.resolve().relative_to(folder.resolve())
    except ValueError:
        raise InstallError("refusing a path outside %s: %s" % (folder, name))
    return path


def reject_symlinks(skill_dir: Path) -> None:
    """A skill that contains a symlink could copy a file from outside the skill. Refuse it."""
    for path in [skill_dir] + list(skill_dir.rglob("*")):
        if path.is_symlink():
            raise InstallError(
                "skill %s contains a symbolic link (%s). Skills must not contain links; "
                "copying one could expose a file from outside the skill." % (skill_dir.name, path.relative_to(skill_dir.parent))
            )


class Plan:
    """Collects actions so --dry-run can print them without doing anything."""

    def __init__(self, dry_run: bool) -> None:
        self.dry_run = dry_run
        self.lines: List[str] = []

    def say(self, text: str) -> None:
        self.lines.append(text)
        print(("[dry-run] " if self.dry_run else "") + text)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def load_tools(path: Path = TOOLS_FILE) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InstallError("cannot read %s: %s" % (path, exc))
    for key in ("install_dirs", "tools"):
        if key not in data:
            raise InstallError("%s has no %r section" % (path, key))
    for name, tool in data["tools"].items():
        if tool.get("install_dir") not in data["install_dirs"]:
            raise InstallError("tool %r refers to unknown install_dir %r" % (name, tool.get("install_dir")))
    return data


def kit_version() -> str:
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip() or "0"
    except OSError:
        return "0"


def available_skills(skills_dir: Path) -> List[str]:
    return [p.name for p in validate.find_skills(skills_dir) if (p / "SKILL.md").is_file()]


def expand(path: str) -> Path:
    return Path(os.path.expanduser(path))


def resolve_install_dir(config: dict, dir_key: str, scope: str, target: Path) -> Path:
    rel = config["install_dirs"][dir_key][scope]
    return expand(rel) if scope == "user" else target / rel


# ---------------------------------------------------------------------------
# Marker blocks in instruction files
# ---------------------------------------------------------------------------

def make_block(body: str) -> str:
    return "%s\n%s\n%s\n" % (BLOCK_BEGIN, body.strip("\n"), BLOCK_END)


def upsert_block(text: str, block: str) -> str:
    """Return text with the kit block added or replaced. Text outside the markers is kept."""
    begin = text.find(BLOCK_BEGIN)
    end = text.find(BLOCK_END)
    if begin != -1 and end != -1 and end > begin:
        end += len(BLOCK_END)
        # swallow one trailing newline of the old block so replacement is stable
        if text[end:end + 1] == "\n":
            end += 1
        return text[:begin] + block + text[end:]
    if begin != -1 or end != -1:
        raise InstallError("an instruction file has an unmatched kit marker; fix or remove it by hand")
    if not text:
        return block
    separator = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
    return text + separator + block


def remove_block(text: str) -> str:
    begin = text.find(BLOCK_BEGIN)
    end = text.find(BLOCK_END)
    if begin == -1 and end == -1:
        return text
    if begin == -1 or end == -1 or end < begin:
        raise InstallError("an instruction file has an unmatched kit marker; fix or remove it by hand")
    end += len(BLOCK_END)
    if text[end:end + 1] == "\n":
        end += 1
    result = text[:begin] + text[end:]
    return result.rstrip("\n") + "\n" if result.strip() else ""


def agents_block(skills: Sequence[str]) -> str:
    stage = [s for s in skills if s != REQUIRED_SKILL and not s.startswith("stack-")]
    stacks = [s for s in skills if s.startswith("stack-")]
    lines = [
        "## dev-agentic-sdlc-kit",
        "",
        "This project has delivery skills installed. Skills load on demand from the skills folder.",
        "",
        "- Start any delivery task by loading `%s`. It holds the shared rules and the profile contract." % REQUIRED_SKILL,
        "- The active profile is the nearest `%s/%s`, searching up from the working folder. It names the project root and the technologies in use. State both at the start of a task." % (PROFILE_DIR, PROFILE_FILE),
        "- If there is no profile, skills use strict safe defaults. Offer the `project-setup` skill to create one.",
        "- If `%s/project-instructions.md` exists, read it at the start of a task. It lists the repositories, log locations and safety rules for this project." % PROFILE_DIR,
        "- Default policy: read-only toward trackers, databases and source control. Builds, commits and tracker writes need the profile to allow them.",
        "- Stage skills: %s." % ", ".join("`%s`" % s for s in stage),
    ]
    if stacks:
        lines.append("- Stack skills (named in the profile's `conventions.stacks`): %s." % ", ".join("`%s`" % s for s in stacks))
    return make_block("\n".join(lines))


def import_block(import_line: str) -> str:
    return make_block("## dev-agentic-sdlc-kit\n\n%s" % import_line)


def write_text(path: Path, text: str, plan: Plan, label: str) -> None:
    if not plan.dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    plan.say("%s %s" % (label, path))


def check_inside(path: Path, root: Path) -> None:
    """Refuse to write an instruction file whose real location is outside the project."""
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        raise InstallError(
            "%s resolves to %s, which is outside the project %s. "
            "Replace the link with a real file, or edit that file yourself." % (path, path.resolve(), root)
        )


def apply_block(path: Path, block: str, plan: Plan, root: Optional[Path] = None) -> None:
    if root is not None:
        check_inside(path, root)
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    updated = upsert_block(existing, block)
    if updated == existing:
        plan.say("unchanged %s" % path)
        return
    write_text(path, updated, plan, "update" if existing else "create")


def strip_block_file(path: Path, plan: Plan) -> None:
    if not path.exists():
        return
    existing = path.read_text(encoding="utf-8")
    updated = remove_block(existing)
    if updated == existing:
        return
    if not updated.strip():
        if not plan.dry_run:
            path.unlink()
        plan.say("remove %s" % path)
    else:
        write_text(path, updated, plan, "update")


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------

def read_manifest(folder: Path) -> Optional[dict]:
    path = folder / MANIFEST
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise InstallError("%s is not valid JSON. Fix or delete it." % path)
    return data if isinstance(data, dict) else None


def manifest_skill_names(manifest: dict) -> List[str]:
    """The skill names a manifest claims, validated. A bad manifest is an error, not a deletion list."""
    names = manifest.get("skills", [])
    if not isinstance(names, list):
        raise InstallError("the manifest's 'skills' entry must be a list. Fix or delete it.")
    return [safe_skill_name(n) for n in names]


def remove_path(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def install_skills(
    folder: Path,
    skills: Sequence[str],
    source: Path,
    link: bool,
    force: bool,
    plan: Plan,
) -> List[str]:
    manifest = read_manifest(folder) or {}
    ours = set(manifest_skill_names(manifest))
    for name in skills:
        safe_skill_name(name)
        reject_symlinks(source / name)
    blocked = [s for s in skills if (folder / s).exists() or (folder / s).is_symlink()]
    blocked = [s for s in blocked if s not in ours]
    if blocked and not force:
        raise InstallError(
            "%s already contains skill folder(s) this installer did not create: %s. "
            "Move them, or pass --force to replace them." % (folder, ", ".join(sorted(blocked)))
        )
    if not plan.dry_run:
        folder.mkdir(parents=True, exist_ok=True)
    for name in skills:
        dest = inside(folder, name)
        src = source / name
        if plan.dry_run:
            plan.say("%s %s -> %s" % ("link" if link else "copy", src, dest))
            continue
        if dest.exists() or dest.is_symlink():
            remove_path(dest)
        if link:
            try:
                os.symlink(str(src.resolve()), str(dest), target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                raise InstallError("cannot create a symlink at %s (%s). Use copy mode." % (dest, exc))
        else:
            shutil.copytree(str(src), str(dest), ignore=COPY_IGNORE)
    stale = sorted(ours - set(skills))
    for name in stale:
        target = inside(folder, name)
        if not plan.dry_run:
            remove_path(target)
        plan.say("remove old skill %s" % target)
    new_manifest = {
        "kit": "dev-agentic-sdlc-kit",
        "version": kit_version(),
        "mode": "link" if link else "copy",
        "skills": sorted(skills),
    }
    if not plan.dry_run:
        (folder / MANIFEST).write_text(json.dumps(new_manifest, indent=2) + "\n", encoding="utf-8")
    plan.say("%s %d skill(s) in %s" % ("would install" if plan.dry_run else "installed", len(skills), folder))
    return list(skills)


def uninstall_skills(folder: Path, plan: Plan) -> bool:
    manifest = read_manifest(folder)
    if manifest is None:
        plan.say("nothing to remove in %s (no manifest)" % folder)
        return False
    for name in manifest_skill_names(manifest):
        target = inside(folder, name)
        if target.exists() or target.is_symlink():
            if not plan.dry_run:
                remove_path(target)
            plan.say("remove %s" % target)
    if not plan.dry_run:
        (folder / MANIFEST).unlink()
        try:
            folder.rmdir()  # only succeeds if empty
        except OSError:
            pass
    plan.say("remove manifest in %s" % folder)
    return True


def verify_installed(folder: Path, names: Sequence[str]) -> List[str]:
    """Run the kit's own validator on the skills this installer placed."""
    problems: List[str] = []
    for name in names:
        for issue in validate.validate_skill(folder / name):
            if issue.level == "error":
                problems.append("%s: %s" % (issue.skill, issue.message))
    return problems


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------

def secret_findings(text: str) -> List[str]:
    found = []
    for finding in check_generic.scan_text(text, "profile", (), builtin=True):
        if finding.rule == "secret":
            found.append("line %d" % finding.line)
    return found


def install_profile(source: Path, dest: Path, force: bool, plan: Plan) -> None:
    if not source.is_file():
        raise InstallError("profile file not found: %s" % source)
    text = source.read_text(encoding="utf-8")
    bad = secret_findings(text)
    if bad:
        raise InstallError(
            "the profile looks like it contains a credential (%s). Profiles must never hold "
            "secrets. Use an environment variable name or a tool name instead." % ", ".join(bad)
        )
    if dest.exists():
        if dest.read_text(encoding="utf-8") == text:
            plan.say("unchanged %s" % dest)
            return
        if not force:
            raise InstallError("%s already exists and differs. Pass --force to replace it." % dest)
    write_text(dest, text, plan, "write")


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def preflight(config: dict, selected: Sequence[str], skills: Sequence[str], args: argparse.Namespace, target: Path) -> None:
    """Run every check that can fail BEFORE any file is written, so a failure leaves nothing half-installed."""
    tools = config["tools"]
    for name in skills:
        safe_skill_name(name)
    if args.scope == "project":
        paths = {"AGENTS.md"} | {tools[t]["instructions"]["file"] for t in selected}
        for fname in sorted(paths):
            path = target / fname
            check_inside(path, target)
            if path.exists():
                text = path.read_text(encoding="utf-8")
                upsert_block(text, make_block("x"))  # raises on an unmatched marker
    if args.profile:
        source = Path(args.profile).expanduser()
        if not source.is_file():
            raise InstallError("profile file not found: %s" % source)
        text = source.read_text(encoding="utf-8")
        bad = secret_findings(text)
        if bad:
            raise InstallError(
                "the profile looks like it contains a credential (%s). Profiles must never hold "
                "secrets. Use an environment variable name or a tool name instead." % ", ".join(bad)
            )
        base = target if args.scope == "project" else Path.home()
        dest = base / PROFILE_DIR / PROFILE_FILE
        if dest.exists() and dest.read_text(encoding="utf-8") != text and not args.force:
            raise InstallError("%s already exists and differs. Pass --force to replace it." % dest)


def group_by_install_dir(config: dict, tool_names: Sequence[str]) -> Dict[str, List[str]]:
    groups: Dict[str, List[str]] = {}
    for name in tool_names:
        groups.setdefault(config["tools"][name]["install_dir"], []).append(name)
    return groups


def run(args: argparse.Namespace) -> int:
    config = load_tools()
    tools = config["tools"]

    if args.list_tools:
        print("%-9s %-15s %-18s %-14s %-14s" % ("key", "tool", "project folder", "skills", "instructions"))
        for key, tool in tools.items():
            folder = config["install_dirs"][tool["install_dir"]]["project"]
            print("%-9s %-15s %-18s %-14s %-14s" % (key, tool["name"], folder, tool["skills_status"], tool["instructions_status"]))
        print("\nStatus: verified-docs = confirmed in the tool's official documentation; unverified = not confirmed.")
        print("No status here means the tool was run and tested. See docs/tool-compatibility.md.")
        return 0

    selected = list(dict.fromkeys(args.tool or []))
    if not selected:
        raise InstallError("choose at least one tool with --tool (see --list-tools)")
    unknown = [t for t in selected if t not in tools]
    if unknown:
        raise InstallError("unknown tool(s): %s. Known: %s" % (", ".join(unknown), ", ".join(tools)))

    target = Path(args.target).expanduser().resolve()
    if args.scope == "project" and not target.is_dir():
        raise InstallError("--target %s is not a directory" % target)
    if args.scope == "project" and not args.force and (target == ROOT.resolve() or ROOT.resolve() in target.parents):
        raise InstallError("--target %s is inside the kit itself. Install into your own project folder, "
                           "or pass --force if you really mean to." % target)

    source = Path(args.skills_dir).resolve() if args.skills_dir else ROOT / "skills"
    skills = available_skills(source)
    if REQUIRED_SKILL not in skills:
        raise InstallError("%s not found in %s" % (REQUIRED_SKILL, source))
    excluded = set(args.exclude or [])
    if REQUIRED_SKILL in excluded:
        raise InstallError("%s cannot be excluded. Every other skill depends on it." % REQUIRED_SKILL)
    missing = sorted(excluded - set(skills))
    if missing:
        raise InstallError("--exclude names unknown skill(s): %s" % ", ".join(missing))
    skills = [s for s in skills if s not in excluded]

    plan = Plan(args.dry_run)
    groups = group_by_install_dir(config, selected)

    # unverified tools: say so before doing anything
    for name in selected:
        tool = tools[name]
        if tool["skills_status"] != "verified-docs":
            print("note: %s skills location is %s. Check the tool's current documentation." % (tool["name"], tool["skills_status"]))

    if not args.uninstall:
        preflight(config, selected, skills, args, target)

    if args.uninstall:
        for dir_key in groups:
            uninstall_skills(resolve_install_dir(config, dir_key, args.scope, target), plan)
        if args.scope == "project":
            instruction_files = {"AGENTS.md"}
            for name in selected:
                instruction_files.add(tools[name]["instructions"]["file"])
            for fname in sorted(instruction_files):
                check_inside(target / fname, target)
                strip_block_file(target / fname, plan)
        print("\nUninstall %s. The profile at %s/%s was left in place." % ("planned" if plan.dry_run else "complete", PROFILE_DIR, PROFILE_FILE))
        return 0

    installed: List[Tuple[Path, List[str]]] = []
    for dir_key in groups:
        folder = resolve_install_dir(config, dir_key, args.scope, target)
        names = install_skills(folder, skills, source, args.link, args.force, plan)
        installed.append((folder, names))

    if args.scope == "project":
        agents_path = target / "AGENTS.md"
        apply_block(agents_path, agents_block(skills), plan, target)
        for name in selected:
            instr = tools[name]["instructions"]
            if instr["mode"] == "import-agents":
                import_path = target / instr["file"]
                if import_path.exists() and import_path.resolve() == agents_path.resolve():
                    plan.say("skip %s: it is a link to AGENTS.md, so there is nothing to import" % import_path)
                    continue
                apply_block(import_path, import_block(instr["import_line"]), plan, target)
    else:
        print("note: user-scope installs add skills only. Instruction files are written for project installs.")

    if args.profile:
        base = target if args.scope == "project" else Path.home()
        install_profile(Path(args.profile).expanduser(), base / PROFILE_DIR / PROFILE_FILE, args.force, plan)

    if plan.dry_run:
        print("\nDry run complete. Nothing was written.")
        return 0

    problems: List[str] = []
    for folder, names in installed:
        problems.extend(verify_installed(folder, names))
    if problems:
        print("\nVerification FAILED:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        return 1

    print("\nInstalled and verified: %d skill(s) for %s." % (len(skills), ", ".join(tools[t]["name"] for t in selected)))
    print("The installer checked file format only. It did not run any AI tool.")
    print("Next: restart your tool if needed, and ask it to use the engineering-principles skill.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Install the dev-agentic-sdlc-kit skills.")
    p.add_argument("--tool", action="append", help="tool to install for (repeatable). See --list-tools.")
    p.add_argument("--list-tools", action="store_true", help="show supported tools and their verification status")
    p.add_argument("--scope", choices=("project", "user"), default="project", help="project folder or your home folder")
    p.add_argument("--target", default=".", help="project root for a project install (default: current folder)")
    p.add_argument("--link", action="store_true", help="symlink instead of copy (unreliable on some mounts)")
    p.add_argument("--profile", help="profile file to copy to .agentic-sdlc/profile.yaml")
    p.add_argument("--exclude", action="append", help="skill to leave out (repeatable)")
    p.add_argument("--skills-dir", help="alternative folder holding the skills (default: this repository's skills/)")
    p.add_argument("--force", action="store_true", help="replace skill folders or a profile this installer did not create")
    p.add_argument("--dry-run", action="store_true", help="print what would happen and write nothing")
    p.add_argument("--uninstall", action="store_true", help="remove what this installer installed")
    return p


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        return run(args)
    except InstallError as exc:
        print("install: %s" % exc, file=sys.stderr)
        return 2
    except OSError as exc:
        print("install: a file operation failed: %s. Check the paths and permissions. Run the install again, or use --uninstall to remove what was installed." % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
