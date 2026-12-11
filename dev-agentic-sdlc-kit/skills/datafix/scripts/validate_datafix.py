#!/usr/bin/env python3
"""Lint a data-fix SQL script against the mechanical rules of the datafix skill.

Read-only: it reads script files and prints findings. It never connects to a
database and never writes any file.

Usage:
    validate_datafix.py <script.sql> [more.sql ...]
    validate_datafix.py --stats <script.sql>        statement counts for the header's SCRIPT SHAPE block
    validate_datafix.py --corpus <dir>              summarise a folder of past scripts (*.sql, *.txt)
    validate_datafix.py --rules rules.json <script.sql>

Exit code 1 if any ERROR-level finding. WARN findings do not fail the run.

A clean run does NOT mean the data fix is correct. It means no mechanical rule
violation was detected. Logic, target-row selection and business intent still
need human review.

Rules file (JSON). Every key is optional. Unknown keys are rejected.

Always on, whatever the schema: the transaction wrapper, a WHERE clause on every
UPDATE and DELETE, at least two verification SELECTs, the rollback note, no
quoted numeric IDs, no DROP or TRUNCATE, and no sequence use in an undo script.

Schema conventions are OFF by default, because column names differ in every
database. Turn on the ones your schema has by naming the column. An empty string
means "this convention does not apply".

    {
      "dialect": "postgresql",                   "postgresql" or "oracle"
      "tenant_column": "tenant_id",              account column that every UPDATE/DELETE must filter on
      "audit_source_column": "modified_source",  column set to the ticket key on every UPDATE
      "soft_delete_flag_column": "deleted",
      "soft_delete_date_column": "deleted_at",
      "soft_delete_user_column": "deleted_by",
      "wrong_soft_delete_date_names": ["delete_date", "deleted_date"],    near-miss spellings to flag
      "numeric_columns": ["id"],                 columns that must not be compared to quoted numbers
      "no_tenant_tables": [],                    tables that have no account column
      "no_audit_source_tables": [],              tables that have no audit-source column
      "required_pairs": [                        project-specific guards
        {"if_contains": "call some_procedure",
         "require": "leftover_check",
         "message": "calls some_procedure but never runs the leftover check",
         "level": "error"}
      ]
    }

dialect "oracle": a transaction starts implicitly, so a leading "begin;" is not
required (and a bare "begin" would open a PL/SQL block). The script must still end
with "commit;" or "rollback;". Oracle commits implicitly on any DDL statement, so
DDL in a data fix defeats the rollback and is reported.

required_pairs: when the lower-cased SQL (comments and DO bodies removed)
contains "if_contains" but not "require", the finding is reported at "level"
("error" or "warn", default "error"). Matching is plain substring matching on
lower-case text.
"""
import argparse
import json
import re
import sys
from pathlib import Path

DIALECTS = ("postgresql", "oracle")

DEFAULT_RULES = {
    "dialect": "postgresql",
    "tenant_column": "",
    "audit_source_column": "",
    "soft_delete_flag_column": "",
    "soft_delete_date_column": "",
    "soft_delete_user_column": "",
    "wrong_soft_delete_date_names": [],
    "numeric_columns": ["id"],
    "no_tenant_tables": [],
    "no_audit_source_tables": [],
    "required_pairs": [],
}

TICKET_RE = r"[A-Za-z][A-Za-z0-9]*-\d+"

WRITE_RE = re.compile(
    r"^\s*(update|delete\s+from|insert\s+into|merge\s+into)\s+([a-z_][a-z0-9_.]*)", re.I | re.M
)
DO_OPEN_RE = re.compile(r"^\s*do\s+(\$[a-z0-9_]*\$)", re.I)


class RulesError(Exception):
    pass


def load_rules(path=None):
    """Return the default rules, overridden by a JSON file if one is given."""
    rules = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULT_RULES.items()}
    if path is None:
        return rules
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RulesError("cannot read rules file %s: %s" % (path, exc))
    if not isinstance(data, dict):
        raise RulesError("rules file must contain a JSON object")
    unknown = sorted(set(data) - set(DEFAULT_RULES))
    if unknown:
        raise RulesError("unknown rules key(s): %s" % ", ".join(unknown))
    for key, value in data.items():
        if isinstance(DEFAULT_RULES[key], list) and not isinstance(value, list):
            raise RulesError("rules key %r must be a list" % key)
        if isinstance(DEFAULT_RULES[key], str) and not isinstance(value, str):
            raise RulesError("rules key %r must be a string" % key)
        rules[key] = value
    if rules["dialect"] not in DIALECTS:
        raise RulesError("rules key 'dialect' must be one of: %s" % ", ".join(DIALECTS))
    for pair in rules["required_pairs"]:
        if not isinstance(pair, dict) or "if_contains" not in pair or "require" not in pair:
            raise RulesError("each required_pairs entry needs 'if_contains' and 'require'")
        if pair.get("level", "error") not in ("error", "warn"):
            raise RulesError("required_pairs level must be 'error' or 'warn'")
    return rules


def strip_sql_comments(text):
    """Blank out -- comments so they do not trigger checks, preserving line count."""
    out = []
    for line in text.split("\n"):
        idx = line.find("--")
        out.append(line[:idx] if idx != -1 else line)
    return "\n".join(out)


def mask_do_blocks(sql):
    """Blank the interior of each DO $tag$ ... $tag$; block, preserving line count.

    A DO block is an inlined procedure body. Like a CALL, it is reviewed as one
    unit, so its internal writes must not be linted as hand-written SQL.
    Returns (masked_sql, [(tag, start_line), ...])."""
    out, blocks, tag = [], [], None
    for i, line in enumerate(sql.split("\n"), start=1):
        if tag is None:
            m = DO_OPEN_RE.match(line)
            if m:
                tag = m.group(1)
                blocks.append((tag, i))
                out.append(line[: m.end()])
                if line.count(tag) >= 2:  # single-line DO block
                    out[-1] = line
                    tag = None
                continue
            out.append(line)
        else:
            if tag in line:
                out.append(line[line.index(tag):])
                tag = None
            else:
                out.append("")
    return "\n".join(out), blocks


def split_statements(sql):
    """Yield (statement_text, starting_line_number) for each ;-terminated statement."""
    stmt, start = [], 1
    line_no = 1
    for line in sql.split("\n"):
        if not stmt:
            start = line_no
        stmt.append(line)
        if ";" in line:
            yield "\n".join(stmt), start
            stmt = []
        line_no += 1
    if any(s.strip() for s in stmt):
        yield "\n".join(stmt), start


def statement_summary(raw):
    """Count write and verification statements so the header's SCRIPT SHAPE block
    can be stated as fact and not hand-tallied."""
    sql, do_blocks = mask_do_blocks(strip_sql_comments(raw))
    writes, selects, calls = [], 0, []
    for stmt, line_no in split_statements(sql):
        s = stmt.strip()
        if not s:
            continue
        m = WRITE_RE.search(stmt)
        if m:
            verb = re.sub(r"\s+", " ", m.group(1).lower())
            writes.append((verb.split()[0], m.group(2).lower(), line_no))
            continue
        call_m = re.match(r"^\s*call\s+([a-z_][a-z0-9_]*)", s, re.I)
        if call_m:
            calls.append((call_m.group(1).lower(), line_no))
            continue
        if re.match(r"^\s*(select|with)\b", s, re.I):
            selects += 1

    by_verb = {}
    for verb, _table, _ in writes:
        by_verb[verb] = by_verb.get(verb, 0) + 1
    tables = sorted({t for _, t, _ in writes})
    return {
        "writes": len(writes),
        "by_verb": by_verb,
        "tables": tables,
        "selects": selects,
        "calls": calls,
        "do_blocks": do_blocks,
        "comment_lines": len([l for l in raw.split("\n") if l.strip().startswith("--")]),
        "total_lines": len(raw.rstrip("\n").split("\n")),
    }


def format_summary(s):
    verbs = ", ".join("%d %s" % (n, v) for v, n in sorted(s["by_verb"].items())) or "none"
    calls = ""
    if s["calls"]:
        calls = " -> " + ", ".join("%s (L%d)" % (n, ln) for n, ln in s["calls"])
    do_text = ""
    if s["do_blocks"]:
        do_text = " -> " + ", ".join("%s (L%d)" % (t, ln) for t, ln in s["do_blocks"])
        do_text += " (inlined procedure bodies; internal writes not counted or linted)"
    lines = [
        "  writes: %d (%s)" % (s["writes"], verbs),
        "  procedure calls: %d%s" % (len(s["calls"]), calls),
        "  DO blocks: %d%s" % (len(s["do_blocks"]), do_text),
        "  verification selects: %d" % s["selects"],
        "  tables written: %s" % (", ".join(s["tables"]) if s["tables"] else "none (procedure-only)"),
        "  lines: %d total, %d comment" % (s["total_lines"], s["comment_lines"]),
    ]
    return "\n".join(lines)


def check_text(raw, rules):
    """Return a list of (level, message, line_or_None) for one script's text."""
    sql, _ = mask_do_blocks(strip_sql_comments(raw))
    low = sql.lower()
    findings = []

    def err(msg, line=None):
        findings.append(("ERROR", msg, line))

    def warn(msg, line=None):
        findings.append(("WARN", msg, line))

    oracle = rules["dialect"] == "oracle"
    tenant = rules["tenant_column"].lower()
    audit_src = rules["audit_source_column"].lower()
    no_tenant_tables = {t.lower() for t in rules["no_tenant_tables"]}
    no_audit_tables = {t.lower() for t in rules["no_audit_source_tables"]}

    # --- Header block ---
    header_m = re.search(r"^--\s*Datafix:\s*(%s(?:-UNDO)?)" % TICKET_RE, raw, re.M | re.I)
    if not header_m:
        warn("Missing '-- Datafix: <TICKET> - description' header line")
    ticket_m = header_m or re.search(r"%s(?:-UNDO)?" % TICKET_RE, raw)
    ticket = (ticket_m.group(1) if header_m else ticket_m.group(0)) if ticket_m else None
    for field in ("Date", "Author", "Environment"):
        if not re.search(r"^--\s*%s:" % field, raw, re.M):
            warn("Header missing '%s:'" % field)

    # --- Transaction wrapper ---
    if not oracle and not re.search(r"^\s*begin\s*;", low, re.M):
        err("No 'begin;' - script is not wrapped in a transaction")
    if not re.search(r"^\s*(commit|rollback)\s*;", low, re.M):
        err("No 'commit;' / 'rollback;' at end of transaction")

    # --- Verification selects ---
    if len(re.findall(r"^\s*select\b", low, re.M)) < 2:
        warn("Fewer than 2 SELECTs - expected verification before AND after the fix")
    if "rollback;" not in low and "run rollback" not in raw.lower():
        warn("Missing the 'if results are unexpected, run rollback;' executor note")

    # --- DDL does not belong in a data fix ---
    for stmt, line_no in split_statements(sql):
        ddl = re.match(r"^\s*(drop|truncate|alter|create)\b", stmt, re.I)
        if not ddl:
            continue
        word = ddl.group(1).lower()
        suffix = " (Oracle commits DDL implicitly, so the rollback no longer protects the script)" if oracle else ""
        if word in ("drop", "truncate"):
            err("%s statement in a data fix - never generate one%s" % (word, suffix), line_no)
        else:
            warn("%s statement in a data fix - a data fix changes rows, not structure%s" % (word, suffix), line_no)

    # --- Per-statement write checks ---
    for stmt, line_no in split_statements(sql):
        m = WRITE_RE.search(stmt)
        if not m:
            continue
        verb = re.sub(r"\s+", " ", m.group(1).lower())
        table = m.group(2).lower()
        # Collapse whitespace so ' where ' matches a line-leading WHERE.
        s_low = " " + re.sub(r"\s+", " ", stmt.lower()).strip() + " "
        bare = table.split(".")[-1]
        no_tenant = table in no_tenant_tables or bare in no_tenant_tables
        no_audit = table in no_audit_tables or bare in no_audit_tables

        # Bare UPDATE/DELETE with no WHERE is never acceptable.
        if verb.startswith(("update", "delete")) and " where " not in s_low:
            err("%s %s has NO WHERE clause" % (verb, table), line_no)
            continue

        if verb.startswith(("update", "delete")) and tenant and not no_tenant:
            if tenant not in s_low:
                err("%s %s missing %s filter" % (verb, table, tenant), line_no)
            elif "select" in s_low and s_low.count(tenant) < 2:
                warn(
                    "%s %s contains a subquery but %s appears only once; the subquery "
                    "needs the filter too" % (verb, table, tenant),
                    line_no,
                )

        if verb.startswith("update") and audit_src and not no_audit:
            if audit_src not in s_low:
                err("update %s does not set %s" % (table, audit_src), line_no)
            elif ticket and not re.search(
                r"%s\s*=\s*'%s'" % (re.escape(audit_src), re.escape(ticket)), stmt, re.I
            ):
                warn(
                    "update %s sets %s to something other than %s" % (table, audit_src, ticket),
                    line_no,
                )

        # Quoted numeric IDs: '123' should be 123.
        for col in rules["numeric_columns"]:
            if col and re.search(r"\b%s\s*=\s*'\d+'" % re.escape(col.lower()), s_low):
                err("%s: numeric column %s compared to a quoted literal" % (table, col), line_no)

        # Soft-delete hygiene.
        flag = rules["soft_delete_flag_column"].lower()
        user_col = rules["soft_delete_user_column"].lower()
        date_col = rules["soft_delete_date_column"].lower()
        if flag and re.search(r"\b%s\s*=\s*(true|1\b|'y')" % re.escape(flag), s_low):
            if user_col and user_col not in s_low:
                err("%s sets %s=true without %s" % (table, flag, rules["soft_delete_user_column"]), line_no)
            if date_col and date_col not in s_low:
                wrong = [w for w in rules["wrong_soft_delete_date_names"] if w.lower() in s_low]
                if wrong:
                    err(
                        "%s uses %s - the column is %s"
                        % (table, wrong[0], rules["soft_delete_date_column"]),
                        line_no,
                    )
                else:
                    warn("%s sets %s=true without %s" % (table, flag, rules["soft_delete_date_column"]), line_no)

        # Delete with audit: a DELETE should be preceded by an audit-source UPDATE.
        if verb.startswith("delete") and audit_src and not no_audit:
            prior = sql[: sql.find(stmt)].lower()
            if "update %s" % table not in prior:
                warn(
                    "delete from %s with no preceding 'update %s set %s' (audit trail)"
                    % (table, table, audit_src),
                    line_no,
                )

    # --- Undo scripts must reuse the original key ---
    if re.search(r"\bnextval\s*\(", low) and ticket and ticket.upper().endswith("-UNDO"):
        err("UNDO script uses nextval - re-insert rows with their ORIGINAL primary key")

    # --- Project-specific guards ---
    for pair in rules["required_pairs"]:
        if pair["if_contains"].lower() in low and pair["require"].lower() not in low:
            level = pair.get("level", "error")
            message = pair.get("message") or "%s requires %s" % (pair["if_contains"], pair["require"])
            (err if level == "error" else warn)(message)

    return findings


def check(path, rules):
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    return check_text(raw, rules)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lint a data-fix SQL script.")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--corpus", action="store_true", help="summarise a directory of scripts")
    ap.add_argument(
        "--stats", action="store_true", help="print statement counts for the SCRIPT SHAPE block"
    )
    ap.add_argument("--rules", help="JSON rules file overriding column names and exemptions")
    args = ap.parse_args(argv)

    try:
        rules = load_rules(args.rules)
    except RulesError as exc:
        print("validate_datafix: %s" % exc, file=sys.stderr)
        return 2

    if args.stats:
        for p in args.paths:
            raw = Path(p).read_text(encoding="utf-8", errors="replace")
            print("\n=== %s ===" % Path(p).name)
            print(format_summary(statement_summary(raw)))
        return 0

    if args.corpus:
        root = Path(args.paths[0])
        files = sorted(list(root.rglob("*.sql")) + list(root.rglob("*.txt")))
        totals = {"ERROR": 0, "WARN": 0}
        by_msg = {}
        clean = 0
        for f in files:
            fs = check(f, rules)
            if not any(lvl == "ERROR" for lvl, _, _ in fs):
                clean += 1
            for lvl, msg, _ in fs:
                totals[lvl] += 1
                key = re.sub(r"\b(?:[a-z_]+\.)?[a-z_]*\d+\b", "<x>", msg)
                key = re.sub(r"^(update|delete from|[a-z_]+:) \S+", r"\1 <table>", key)
                by_msg[(lvl, key)] = by_msg.get((lvl, key), 0) + 1
        pct = clean * 100 // max(len(files), 1)
        print("scanned %d scripts - %d with no ERROR (%d%%)" % (len(files), clean, pct))
        print("totals: %d errors, %d warnings\n" % (totals["ERROR"], totals["WARN"]))
        print("most common findings:")
        for (lvl, msg), n in sorted(by_msg.items(), key=lambda kv: -kv[1])[:18]:
            print("  %4d  [%s] %s" % (n, lvl, msg))
        return 0

    rc = 0
    for p in args.paths:
        fs = check(p, rules)
        errs = [f for f in fs if f[0] == "ERROR"]
        status = "FAIL" if errs else ("OK" if not fs else "OK (warnings)")
        print("\n=== %s: %s ===" % (Path(p).name, status))
        for lvl, msg, line in fs:
            loc = "L%d" % line if line else "--"
            print("  [%s] %s: %s" % (lvl, loc, msg))
        if errs:
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
