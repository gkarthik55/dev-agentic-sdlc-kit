#!/usr/bin/env python3
"""Technology catalog and project stack detection.

Used by scripts/setup.py. Read-only: it reads the catalog and the files of a
project folder and prints or returns what it finds. It never runs project code,
never writes anything and never follows links out of the project.

Standard library only.

Detection is a hint. Every result is shown to the user for confirmation.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "skills" / "project-setup" / "assets" / "stacks.json"

# Folders that hold generated or third-party files. Never scanned.
SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "target", "build", "dist", "out", "bin", "obj",
    ".gradle", ".idea", ".vscode", ".angular", ".next", "__pycache__", ".venv", "venv", "env",
    "vendor", ".terraform", ".agentic-sdlc", ".claude", ".kiro", ".agents", ".cursor", ".mvn",
}
MAX_DEPTH = 5
MAX_FILES = 6000
MAX_READ_BYTES = 512 * 1024
MAX_CANDIDATES_PER_RULE = 60

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class CatalogError(Exception):
    """The catalog file is missing or invalid."""


class Detection(NamedTuple):
    id: str
    evidence: str          # relative path of the first matching file, or "implied by <id>"
    weak: bool
    implied: bool


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------

def load_catalog(path: Optional[Path] = None) -> dict:
    """Load and validate the catalog. Raises CatalogError with a clear message."""
    path = Path(path) if path else CATALOG_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CatalogError("cannot read catalog %s: %s" % (path, exc))
    validate_catalog(data)
    return data


def validate_catalog(data: object) -> None:
    if not isinstance(data, dict):
        raise CatalogError("catalog must be a JSON object")
    for key in ("categories", "technologies", "presets"):
        if key not in data:
            raise CatalogError("catalog has no %r section" % key)
    cats = {}
    for cat in data["categories"]:
        if not isinstance(cat, dict) or not cat.get("id") or not cat.get("label"):
            raise CatalogError("every category needs an id and a label")
        cats[cat["id"]] = cat["label"]
    ids = set()
    labels = set()
    for tech in data["technologies"]:
        if not isinstance(tech, dict):
            raise CatalogError("every technology must be an object")
        tid = tech.get("id")
        if not isinstance(tid, str) or not NAME_RE.match(tid):
            raise CatalogError("technology id %r must be lowercase letters, digits and hyphens" % (tid,))
        if tid in ids:
            raise CatalogError("duplicate technology id %r" % tid)
        ids.add(tid)
        if not tech.get("label"):
            raise CatalogError("technology %r needs a label" % tid)
        if tech["label"].lower() in labels:
            raise CatalogError("duplicate technology label %r" % tech["label"])
        labels.add(tech["label"].lower())
        if tech.get("category") not in cats:
            raise CatalogError("technology %r has unknown category %r" % (tid, tech.get("category")))
        skill = tech.get("skill")
        if skill is not None and (not isinstance(skill, str) or not NAME_RE.match(skill)):
            raise CatalogError("technology %r has an invalid skill name %r" % (tid, skill))
        for rule in tech.get("detect", []):
            if not isinstance(rule, dict) or "file" not in rule:
                raise CatalogError("technology %r has a detection rule without 'file'" % tid)
            patterns = rule["file"] if isinstance(rule["file"], list) else [rule["file"]]
            if not patterns or not all(isinstance(p, str) and p for p in patterns):
                raise CatalogError("technology %r has an invalid 'file' pattern" % tid)
            if "contains" in rule:
                try:
                    re.compile(rule["contains"])
                except (re.error, TypeError) as exc:
                    raise CatalogError("technology %r has an invalid 'contains' pattern: %s" % (tid, exc))
    for tech in data["technologies"]:
        for other in tech.get("implies", []):
            if other not in ids:
                raise CatalogError("technology %r implies unknown technology %r" % (tech["id"], other))
    for name, preset in data["presets"].items():
        for tid in preset.get("technologies", []):
            if tid not in ids:
                raise CatalogError("preset %r names unknown technology %r" % (name, tid))


def index(catalog: dict) -> Dict[str, dict]:
    return {t["id"]: t for t in catalog["technologies"]}


def lookup_table(catalog: dict) -> Dict[str, str]:
    """Map every lowercase id, label and alias to a technology id."""
    table: Dict[str, str] = {}
    for tech in catalog["technologies"]:
        table[tech["id"].lower()] = tech["id"]
        table[tech["label"].lower()] = tech["id"]
        for alias in tech.get("aliases", []):
            table.setdefault(alias.lower(), tech["id"])
    return table


def with_implied(catalog: dict, ids: Iterable[str]) -> Tuple[List[str], Dict[str, str]]:
    """Return ids plus everything they imply, in a stable order, and a map id -> who implied it."""
    idx = index(catalog)
    out: List[str] = []
    implied_by: Dict[str, str] = {}

    def add(tid: str, by: Optional[str]) -> None:
        if tid in out:
            return
        out.append(tid)
        if by is not None:
            implied_by[tid] = by
        for other in idx[tid].get("implies", []):
            add(other, tid)

    explicit = [t for t in ids if t in idx]
    for tid in explicit:
        if tid not in out:
            out.append(tid)
    for tid in list(out):
        for other in idx[tid].get("implies", []):
            if other not in out:
                add(other, tid)
    return order_like_catalog(catalog, out), implied_by


def order_like_catalog(catalog: dict, ids: Iterable[str]) -> List[str]:
    wanted = set(ids)
    return [t["id"] for t in catalog["technologies"] if t["id"] in wanted]


def stack_skills(catalog: dict, ids: Iterable[str]) -> List[str]:
    """The stack skill names (without the 'stack-' prefix) for the given technologies, in catalog order."""
    idx = index(catalog)
    seen: List[str] = []
    for tid in order_like_catalog(catalog, ids):
        skill = idx[tid].get("skill")
        if skill and skill not in seen:
            seen.append(skill)
    return seen


def technologies_without_skill(catalog: dict, ids: Iterable[str]) -> List[str]:
    idx = index(catalog)
    return [tid for tid in order_like_catalog(catalog, ids) if not idx[tid].get("skill")]


def parse_names(catalog: dict, text: str) -> Tuple[List[str], List[str], List[str]]:
    """Turn 'java, Spring Boot, my-tool, stack-acme' into (known ids, other names, extra stack skills).

    Known ids come from the catalog, matched on id, label or alias. An entry that starts with
    'stack-' names a stack skill directly. Anything else is kept as a free-text technology name.
    Numbers are not handled here.
    """
    table = lookup_table(catalog)
    ids: List[str] = []
    others: List[str] = []
    skills: List[str] = []
    for raw in re.split(r"[,;\n]", text):
        name = " ".join(raw.split())
        if not name:
            continue
        key = name.lower()
        if key in table:
            if table[key] not in ids:
                ids.append(table[key])
        elif key.startswith("stack-") and NAME_RE.match(key[len("stack-"):] or "-"):
            skill = key[len("stack-"):]
            if skill not in skills:
                skills.append(skill)
        else:
            clean = re.sub(r"[^\w .+#/-]", "", name)[:60].strip()
            if clean and clean not in others:
                others.append(clean)
    return ids, others, skills


# ---------------------------------------------------------------------------
# Scanning a project
# ---------------------------------------------------------------------------

class Inventory(NamedTuple):
    root: Path
    files: List[Tuple[str, str]]   # (relative path, base name)
    truncated: bool


def scan_files(root: Path, max_depth: int = MAX_DEPTH, max_files: int = MAX_FILES) -> Inventory:
    """List files under root, bounded in depth and count. Does not follow symbolic links."""
    root = Path(root)
    files: List[Tuple[str, str]] = []
    truncated = False
    base_depth = len(root.parts)
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=False):
        depth = len(Path(dirpath).parts) - base_depth
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and not os.path.islink(os.path.join(dirpath, d))
        )
        if depth >= max_depth:
            dirnames[:] = []
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, str(root)).replace(os.sep, "/")
            files.append((rel, name))
            if len(files) >= max_files:
                return Inventory(root, files, True)
    return Inventory(root, files, truncated)


def _read(root: Path, rel: str) -> str:
    try:
        with open(str(root / rel), "rb") as handle:
            data = handle.read(MAX_READ_BYTES)
    except OSError:
        return ""
    return data.decode("utf-8", errors="replace")


def _patterns(rule: dict) -> List[str]:
    value = rule["file"]
    return value if isinstance(value, list) else [value]


def detect(root: Path, catalog: dict, inventory: Optional[Inventory] = None) -> List[Detection]:
    """Detect technologies in a project folder. Implied technologies are added and marked."""
    root = Path(root)
    inv = inventory or scan_files(root)
    cache: Dict[str, str] = {}
    found: Dict[str, Detection] = {}

    for tech in catalog["technologies"]:
        for rule in tech.get("detect", []):
            patterns = [p.lower() for p in _patterns(rule)]
            candidates = [rel for rel, name in inv.files if any(fnmatch.fnmatch(name.lower(), p) for p in patterns)]
            if not candidates:
                continue
            if "contains" not in rule:
                found[tech["id"]] = Detection(tech["id"], candidates[0], bool(tech.get("weak")), False)
                break
            regex = re.compile(rule["contains"], re.IGNORECASE | re.MULTILINE)
            hit = None
            for rel in candidates[:MAX_CANDIDATES_PER_RULE]:
                if rel not in cache:
                    cache[rel] = _read(root, rel)
                if regex.search(cache[rel]):
                    hit = rel
                    break
            if hit:
                found[tech["id"]] = Detection(tech["id"], hit, bool(tech.get("weak")), False)
                break

    explicit = list(found)
    all_ids, implied_by = with_implied(catalog, explicit)
    result: List[Detection] = []
    for tid in all_ids:
        if tid in found:
            result.append(found[tid])
        else:
            result.append(Detection(tid, "implied by %s" % implied_by.get(tid, "another technology"), False, True))
    return result


# ---------------------------------------------------------------------------
# Suggestions from the project files
# ---------------------------------------------------------------------------

class Suggestions(NamedTuple):
    build: Optional[str]
    test: Optional[str]
    run: Optional[str]
    language_level: Optional[str]
    notes: List[str]


_JAVA_LEVEL_PATTERNS = [
    re.compile(r"<java\.version>\s*([0-9._]+)\s*<", re.I),
    re.compile(r"<maven\.compiler\.(?:release|source|target)>\s*([0-9._]+)\s*<", re.I),
    re.compile(r"<release>\s*([0-9._]+)\s*</release>", re.I),
    re.compile(r"JavaLanguageVersion\.of\(\s*(\d+)\s*\)", re.I),
    re.compile(r"sourceCompatibility\s*=?\s*['\"]?(?:JavaVersion\.VERSION_)?([0-9._]+)", re.I),
    re.compile(r"jvmTarget\s*=\s*['\"]([0-9._]+)['\"]", re.I),
]


def normalize_java_level(raw: str) -> Optional[str]:
    value = raw.replace("_", ".").strip(".")
    if value.startswith("1."):
        value = value[2:]
    major = value.split(".")[0]
    return major if major.isdigit() and 5 <= int(major) <= 99 else None


def suggest(root: Path, technology_ids: Sequence[str], inventory: Optional[Inventory] = None) -> Suggestions:
    """Suggest build, test and run commands and a language level from the files at the project root.

    Only the project root is read for commands. A multi-module or multi-folder project may need
    different commands, so every value is shown to the user to confirm.
    """
    root = Path(root)
    names = {p.name.lower() for p in root.iterdir()} if root.is_dir() else set()
    ids = set(technology_ids)
    notes: List[str] = []
    build = test = run = None

    has_pom = "pom.xml" in names
    has_gradle = bool(names & {"build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"})
    has_pkg = "package.json" in names
    boot = "spring-boot" in ids

    if has_pom or (not has_gradle and "maven" in ids and not has_pkg):
        wrapper = "./mvnw" if "mvnw" in names else "mvn"
        build, test = "%s -B -DskipTests package" % wrapper, "%s -B test" % wrapper
        run = "%s spring-boot:run" % wrapper if boot else None
        if has_gradle:
            notes.append("Both Maven and Gradle files were found at the project root. Maven commands were suggested.")
    elif has_gradle or "gradle" in ids:
        wrapper = "./gradlew" if "gradlew" in names else "gradle"
        build, test = "%s build -x test" % wrapper, "%s test" % wrapper
        run = "%s bootRun" % wrapper if boot else None
    elif has_pkg:
        build, test, run = "npm run build", "npm test", "npm start"
    if (has_pom or has_gradle) and has_pkg:
        notes.append("A package.json was also found at the project root. The suggested commands cover the Java build only.")

    level = None
    for name in ("pom.xml", "build.gradle", "build.gradle.kts"):
        if name in names:
            text = _read(root, name)
            for pattern in _JAVA_LEVEL_PATTERNS:
                match = pattern.search(text)
                if match:
                    level = normalize_java_level(match.group(1))
                    if level:
                        break
            if level:
                break
    return Suggestions(build, test, run, level, notes)
