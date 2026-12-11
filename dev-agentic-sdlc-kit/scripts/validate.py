#!/usr/bin/env python3
"""Validate every skill under skills/ against the Agent Skills format.

Spec: https://agentskills.io/specification

Errors (exit 1):
  - missing or malformed frontmatter
  - name: wrong characters, over 64 characters, edge or double hyphens,
    or different from the folder name
  - description: missing, empty, or over 1024 characters
  - frontmatter field outside the portable set
  - compatibility over 500 characters
  - SKILL.md over 500 lines
  - a relative link in SKILL.md that points to a missing file
  - a reference file that links to another reference (chain deeper than one level)
  - a required section missing from SKILL.md

Warnings (exit 0): description without a "when to use" hint; empty references/.

Standard library only. The frontmatter parser handles the subset the spec uses:
plain or quoted scalars, folded (>) and literal (|) blocks, and a one-level map
for `metadata`.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent

ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_COMPATIBILITY = 500
MAX_SKILL_LINES = 500

REQUIRED_SECTION_HINTS = {
    "purpose": re.compile(r"(?im)^#{1,3}\s+.*\b(purpose|overview|about)\b|^#\s+\S"),
    "process": re.compile(r"(?im)^#{1,3}\s+.*\b(process|workflow|steps|procedure)\b"),
    "stop conditions": re.compile(r"(?im)^#{1,3}\s+.*\b(stop|when to ask|escalat)"),
    "completion standard": re.compile(r"(?im)^#{1,3}\s+.*\b(completion|done|definition of done)\b"),
}

LINK_RE = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)\)")
CODE_REF_RE = re.compile(r"`((?:references|scripts|assets)/[A-Za-z0-9_./-]+)`")


class Issue(NamedTuple):
    level: str  # "error" | "warning"
    skill: str
    message: str


class FrontmatterError(Exception):
    pass


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def plain_scalar_problems(lines: List[str]) -> List[str]:
    """Report unquoted values that a strict YAML parser would reject or misread.

    This validator's own parser is lenient. Tools that use a real YAML parser are
    not: a plain value that contains ': ' or ' #' fails to parse, and some tools
    then load the skill with no fields at all. Quote such values.
    """
    problems: List[str] = []
    for number, raw in enumerate(lines, start=1):
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.+)$", raw)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        if not value or value[0] in "\"'" or value in (">", "|", ">-", "|-", ">+", "|+"):
            continue
        if ": " in value:
            problems.append("frontmatter %r has an unquoted value containing ': ' (invalid YAML). Quote the value." % key)
        elif " #" in value:
            problems.append("frontmatter %r has an unquoted value containing ' #' (starts a YAML comment). Quote the value." % key)
        elif value[0] in "[]{}&*!%@`,?|>" or value.endswith(":"):
            problems.append("frontmatter %r has an unquoted value that starts or ends with a YAML special character. Quote the value." % key)
    return problems


def split_frontmatter(text: str) -> Tuple[List[str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("file must start with a '---' frontmatter line")
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return lines[1:index], "\n".join(lines[index + 1:])
    raise FrontmatterError("frontmatter is not closed with '---'")


def parse_frontmatter(lines: List[str]) -> Dict[str, object]:
    """Parse the YAML subset used by Agent Skills frontmatter."""
    data: Dict[str, object] = {}
    i = 0
    while i < len(lines):
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0] in " \t":
            raise FrontmatterError("unexpected indentation at frontmatter line %d" % (i + 1))
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", raw)
        if not match:
            raise FrontmatterError("cannot parse frontmatter line %d: %r" % (i + 1, raw))
        key, rest = match.group(1), match.group(2).strip()
        if key in data:
            raise FrontmatterError("duplicate field %r" % key)

        if rest in (">", "|", ">-", "|-", ">+", "|+"):
            block: List[str] = []
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i][0] in " \t"):
                block.append(lines[i].strip())
                i += 1
            joiner = " " if rest.startswith(">") else "\n"
            data[key] = joiner.join(part for part in block if part or rest.startswith("|")).strip()
            continue

        if rest == "":
            nested: Dict[str, str] = {}
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i][0] in " \t"):
                sub = lines[i]
                i += 1
                if not sub.strip():
                    continue
                sm = re.match(r"^\s+([A-Za-z0-9_.-]+)\s*:\s*(.*)$", sub)
                if not sm:
                    raise FrontmatterError("cannot parse nested line under %r: %r" % (key, sub))
                nested[sm.group(1)] = _unquote(sm.group(2))
            data[key] = nested
            continue

        data[key] = _unquote(rest)
        i += 1
    return data


def _relative_targets(markdown: str) -> List[str]:
    """Relative file targets mentioned by markdown links or `references/...` code spans."""
    targets: List[str] = []
    for raw in LINK_RE.findall(markdown):
        target = raw.split("#", 1)[0]
        if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("/"):
            continue
        targets.append(target)
    targets.extend(CODE_REF_RE.findall(markdown))
    seen = set()
    unique = []
    for t in targets:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    return unique


def validate_skill(skill_dir: Path) -> List[Issue]:
    name = skill_dir.name
    issues: List[Issue] = []

    def error(message: str) -> None:
        issues.append(Issue("error", name, message))

    def warn(message: str) -> None:
        issues.append(Issue("warning", name, message))

    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        error("SKILL.md is missing")
        return issues

    text = skill_file.read_text(encoding="utf-8")
    try:
        fm_lines, body = split_frontmatter(text)
        fm = parse_frontmatter(fm_lines)
    except FrontmatterError as exc:
        error("frontmatter: %s" % exc)
        return issues

    for problem in plain_scalar_problems(fm_lines):
        error(problem)

    for field in sorted(set(fm) - ALLOWED_FIELDS):
        error("frontmatter field %r is outside the portable set %s" % (field, sorted(ALLOWED_FIELDS)))

    declared = fm.get("name")
    if not isinstance(declared, str) or not declared:
        error("name is required")
    else:
        if len(declared) > MAX_NAME:
            error("name is %d characters (max %d)" % (len(declared), MAX_NAME))
        if not NAME_RE.match(declared):
            error("name %r must be lowercase letters, digits and single hyphens, not starting or ending with a hyphen" % declared)
        if declared != name:
            error("name %r does not match folder name %r" % (declared, name))

    description = fm.get("description")
    if not isinstance(description, str) or not description.strip():
        error("description is required and must not be empty")
    else:
        if len(description) > MAX_DESCRIPTION:
            error("description is %d characters (max %d)" % (len(description), MAX_DESCRIPTION))
        if not re.search(r"(?i)\buse (this )?(skill )?(when|for)\b|\bwhen (asked|the user)\b", description):
            warn("description has no 'Use when ...' hint; activation matching works better with one")

    compatibility = fm.get("compatibility")
    if compatibility is not None:
        if not isinstance(compatibility, str) or not compatibility.strip():
            error("compatibility must be a non-empty string")
        elif len(compatibility) > MAX_COMPATIBILITY:
            error("compatibility is %d characters (max %d)" % (len(compatibility), MAX_COMPATIBILITY))

    metadata = fm.get("metadata")
    if metadata is not None and not isinstance(metadata, dict):
        error("metadata must be a map of string keys to string values")

    line_count = len(text.splitlines())
    if line_count > MAX_SKILL_LINES:
        error("SKILL.md has %d lines (max %d); move detail into references/" % (line_count, MAX_SKILL_LINES))

    for label, pattern in REQUIRED_SECTION_HINTS.items():
        if not pattern.search(body):
            error("SKILL.md has no heading for: %s" % label)

    for target in _relative_targets(body):
        resolved = (skill_dir / target).resolve()
        try:
            resolved.relative_to(skill_dir.resolve())
        except ValueError:
            error("link %r leaves the skill folder" % target)
            continue
        if not resolved.exists():
            error("SKILL.md refers to missing file %r" % target)

    refs = skill_dir / "references"
    if refs.is_dir():
        files = sorted(p for p in refs.rglob("*") if p.is_file())
        if not files:
            warn("references/ is empty")
        for ref in files:
            if ref.suffix.lower() != ".md":
                continue
            ref_text = ref.read_text(encoding="utf-8", errors="replace")
            for target in _relative_targets(ref_text):
                candidate = (ref.parent / target).resolve()
                if candidate.suffix.lower() == ".md" and candidate.parent == refs.resolve() and candidate != ref.resolve():
                    error("reference %s links to another reference %r; keep references one level deep" % (ref.name, target))
                elif not candidate.exists() and not (skill_dir / target).exists():
                    error("reference %s refers to missing file %r" % (ref.name, target))
    return issues


def find_skills(skills_dir: Path) -> List[Path]:
    if not skills_dir.is_dir():
        return []
    return sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))


def validate_all(skills_dir: Path) -> Tuple[List[Issue], int]:
    skills = find_skills(skills_dir)
    issues: List[Issue] = []
    for skill in skills:
        issues.extend(validate_skill(skill))
    return issues, len(skills)


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate skills against the Agent Skills format.")
    parser.add_argument("--skills-dir", type=Path, default=ROOT / "skills", help="folder holding the skills")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(list(argv) if argv is not None else None)

    issues, count = validate_all(args.skills_dir)
    if count == 0:
        print("validate: no skills found in %s" % args.skills_dir)
        return 0

    errors = [i for i in issues if i.level == "error"]
    warnings = [i for i in issues if i.level == "warning"]
    for issue in issues:
        print("%s: %s: %s" % (issue.level.upper(), issue.skill, issue.message))

    print("\nvalidate: %d skill(s), %d error(s), %d warning(s)" % (count, len(errors), len(warnings)))
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
