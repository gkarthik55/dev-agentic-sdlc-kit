#!/usr/bin/env python3
"""Fail if the repository contains data that must not be published.

Checks every text file that git would track (or, outside git, every file under
the root, skipping git-ignored profile folders) for:

  secret        access tokens, private keys, passwords, credentials in URLs
  ticket-key    real-looking issue keys such as ABC-12345 (PROJ-123 is allowed)
  tracker-site  hosted tracker addresses such as team.atlassian.net
  cloud-account 12-digit cloud account IDs
  local-path    /mnt/<drive>/, /home/<user>/, /Users/<user>/, Windows user paths
  email         real-looking email addresses (example.* domains are allowed)
  private-term  any regex listed in your private denylist file, which must live
                OUTSIDE the repository (see --denylist and docs/customization.md)

Add "generic-ok" to a line to exempt it. Use that rarely and say why.

Exit codes: 0 clean, 1 findings, 2 configuration error.
Standard library only.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, NamedTuple, Optional, Pattern, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
DENYLIST_ENV = "AGENTIC_SDLC_DENYLIST"
DEFAULT_DENYLIST = Path.home() / ".config" / "dev-agentic-sdlc-kit" / "denylist.txt"
# An older layout kept the denylist inside the repo. That would put private terms
# in the project folder, so its presence is treated as an error.
LEGACY_IN_REPO_DENYLIST = ".generic-denylist.local"
ALLOW_MARKER = "generic-ok"
MAX_FILE_BYTES = 2 * 1024 * 1024

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv"}
SKIP_FILES = {"LICENSE"}
# These two files define or test the patterns, so they contain them on purpose.
# The CI secret scan (gitleaks) still covers them.
SELF_EXEMPT = {"scripts/check_generic.py", "tests/test_check_generic.py"}

# Ticket-key prefixes that are standards or documented placeholders, not real keys.
ALLOWED_KEY_PREFIXES = {
    "PROJ", "TICKET", "KEY", "SHOP", "DEMO",  # documented placeholders
    "SHA", "AES", "RSA", "ISO", "RFC", "UTF", "CVE", "CWE", "TLS", "SSL",
    "HTTP", "ECMA", "WCAG", "IEEE", "MD", "SQL", "PEP", "JSR", "JEP",
}


class Finding(NamedTuple):
    path: str
    line: int
    rule: str
    detail: str


# (rule name, pattern, mask the matched text in output)
PATTERN_RULES: List[Tuple[str, Pattern[str], bool]] = [
    ("secret", re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), True),
    ("secret", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), True),
    ("secret", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), True),
    ("secret", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), True),
    ("secret", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), True),
    # scheme://user:password@host, excluding <placeholders> and ${VARS}
    ("secret", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s:/@<>${}]+:[^\s@<>${}]{3,}@"), True),
    (
        "secret",
        re.compile(
            r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*['\"]?"
            r"(?![<$\{*])[A-Za-z0-9/+_.\-]{12,}"
        ),
        True,
    ),
    ("tracker-site", re.compile(r"\b[a-z0-9][a-z0-9-]*\.atlassian\.net\b"), False),
    ("cloud-account", re.compile(r"(?<![\d.\-])\d{12}(?![\d.\-])"), False),
    (
        "local-path",
        re.compile(
            r"/mnt/[a-z]/"
            r"|/home/[A-Za-z_][\w.-]*/"
            r"|/Users/[A-Za-z_][\w.-]*/"
            r"|\b[A-Za-z]:[\\/]{1,2}(?:Users|Documents and Settings|Windows|Program Files)\b"
            r"|\bOneDrive\b"
        ),
        False,
    ),
    (
        "email",
        re.compile(
            r"(?<![\w.+-])(?!git@)[\w.+-]+@(?!example\.(?:com|org|net)\b)[A-Za-z0-9-]+\.[A-Za-z0-9.-]+"
        ),
        False,
    ),
]

TICKET_KEY = re.compile(r"\b([A-Z][A-Z0-9]{1,9})-(\d{3,})\b")
URL_CREDENTIAL_PREFIX = re.compile(r"://[^\s/@]*:?$")


def resolve_denylist(explicit: Optional[Path] = None) -> Optional[Path]:
    """Pick the denylist file: --denylist, then the environment, then the default location."""
    if explicit is not None:
        return explicit
    from_env = os.environ.get(DENYLIST_ENV)
    if from_env:
        return Path(from_env).expanduser()
    return DEFAULT_DENYLIST if DEFAULT_DENYLIST.is_file() else None


def load_denylist(path: Optional[Path], root: Path) -> Tuple[List[Pattern[str]], List[str]]:
    """Return compiled private-term patterns and any configuration errors."""
    patterns: List[Pattern[str]] = []
    errors: List[str] = []
    if (root / LEGACY_IN_REPO_DENYLIST).exists():
        errors.append(
            "%s exists inside the repository. Move it outside the repo (default: %s)."
            % (LEGACY_IN_REPO_DENYLIST, DEFAULT_DENYLIST)
        )
    if path is None:
        return patterns, errors
    path = path.resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        pass
    else:
        errors.append("denylist %s is inside the repository; keep it outside so private terms are never published" % path)
        return patterns, errors
    if not path.is_file():
        errors.append("denylist file not found: %s" % path)
        return patterns, errors
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            patterns.append(re.compile(line))
        except re.error as exc:
            errors.append("denylist line %d: invalid regex (%s)" % (number, exc))
    return patterns, errors


def _mask(text: str) -> str:
    return text[:3] + "..." if len(text) > 3 else "..."


def scan_text(
    text: str, relpath: str, private_terms: Sequence[Pattern[str]] = (), builtin: bool = True
) -> List[Finding]:
    """Scan one file's text and return findings.

    With builtin=False only the private terms are checked. That is used for the two
    files that contain the built-in patterns on purpose.
    """
    findings: List[Finding] = []
    for number, line in enumerate(text.splitlines(), 1):
        if ALLOW_MARKER in line:
            continue
        if builtin:
            for rule, pattern, mask in PATTERN_RULES:
                for match in pattern.finditer(line):
                    if rule == "email" and URL_CREDENTIAL_PREFIX.search(line[: match.start()]):
                        continue  # "scheme://user:pass@host" is reported by the secret rule
                    shown = _mask(match.group(0)) if mask else match.group(0)
                    findings.append(Finding(relpath, number, rule, shown))
            for match in TICKET_KEY.finditer(line):
                if match.group(1) not in ALLOWED_KEY_PREFIXES:
                    findings.append(Finding(relpath, number, "ticket-key", match.group(0)))
        for pattern in private_terms:
            if pattern.search(line):
                findings.append(Finding(relpath, number, "private-term", "(hidden)"))
    return findings


def _git_files(root: Path) -> Optional[List[Path]]:
    """Files git would track, or None when root is not the top of a git repo."""
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(root), capture_output=True, text=True, check=False,
        )
        if top.returncode != 0 or Path(top.stdout.strip()).resolve() != root.resolve():
            return None
        listed = subprocess.run(
            ["git", "ls-files", "-co", "--exclude-standard", "-z"],
            cwd=str(root), capture_output=True, check=False,
        )
    except (OSError, ValueError):
        return None
    if listed.returncode != 0:
        return None
    names = [n for n in listed.stdout.decode("utf-8", "replace").split("\0") if n]
    return [root / n for n in names]


def _walk_files(root: Path) -> List[Path]:
    found: List[Path] = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        parts = rel.parts
        if any(part in SKIP_DIRS for part in parts) or not path.is_file():
            continue
        found.append(path)
    return found


def list_files(root: Path) -> List[Path]:
    files = _git_files(root)
    if files is None:
        files = _walk_files(root)
    return [
        f for f in files
        if f.is_file()
        and f.name not in SKIP_FILES
        and not any(part in SKIP_DIRS for part in f.relative_to(root).parts)
    ]


def scan_root(root: Path, denylist: Optional[Path] = None) -> Tuple[List[Finding], List[str]]:
    private_terms, errors = load_denylist(denylist, root)
    findings: List[Finding] = []
    for path in list_files(root):
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8000]:
            continue  # binary
        text = data.decode("utf-8", "replace")
        rel = path.relative_to(root).as_posix()
        findings.extend(scan_text(text, rel, private_terms, builtin=rel not in SELF_EXEMPT))
    return findings, errors


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Check the repo for data that must not be published.")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this repo)")
    parser.add_argument(
        "--denylist", type=Path, default=None,
        help="private denylist file, kept OUTSIDE the repo (default: $%s, then %s)" % (DENYLIST_ENV, DEFAULT_DENYLIST),
    )
    parser.add_argument("--no-denylist", action="store_true", help="skip private-term checks (what CI does)")
    args = parser.parse_args(list(argv) if argv is not None else None)
    root = args.root.resolve()
    if not root.is_dir():
        print("error: root is not a directory: %s" % root, file=sys.stderr)
        return 2

    denylist = None if args.no_denylist else resolve_denylist(args.denylist)
    findings, errors = scan_root(root, denylist)
    for message in errors:
        print("config error: " + message, file=sys.stderr)
    if errors:
        return 2

    denylist_note = (
        "private denylist: loaded" if denylist is not None
        else "private denylist: not configured (private terms NOT checked)"
    )
    if not findings:
        print("check_generic: OK (%s)" % denylist_note)
        return 0

    for f in sorted(findings):
        print("%s:%d: [%s] %s" % (f.path, f.line, f.rule, f.detail))
    print("\ncheck_generic: %d finding(s). %s" % (len(findings), denylist_note))
    return 1


if __name__ == "__main__":
    sys.exit(main())
