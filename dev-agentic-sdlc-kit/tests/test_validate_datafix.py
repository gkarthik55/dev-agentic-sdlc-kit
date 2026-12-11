import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "skills" / "datafix" / "scripts")
)

import validate_datafix as vd  # noqa: E402

GOOD = """\
-- ============================================================
-- Datafix: PROJ-123 - Correct end date
-- Date: 2026-01-01
-- Author: Example Dev
-- Environment: staging
-- ============================================================
begin;

select id, end_date from plan where id = 10 and tenant_id = 7;

update plan
set end_date = date '2026-01-31',
    modified_source = 'PROJ-123'
where id = 10
  and tenant_id = 7
  and end_date = date '2026-01-01';

select id, end_date from plan where id = 10 and tenant_id = 7;

-- If the above verification queries return unexpected results, run rollback; instead of commit;
-- Only run commit; if the results are as expected.
commit;
"""


# The schema conventions are off by default. This is a schema that has all of them.
CONVENTIONS = {
    "tenant_column": "tenant_id",
    "audit_source_column": "modified_source",
    "soft_delete_flag_column": "deleted",
    "soft_delete_date_column": "deleted_at",
    "soft_delete_user_column": "deleted_by",
    "wrong_soft_delete_date_names": ["delete_date", "deleted_date"],
    "numeric_columns": ["tenant_id", "id"],
}


def conventions(**overrides):
    rules = vd.load_rules()
    rules.update(CONVENTIONS)
    rules.update(overrides)
    return rules


def run(text, rules=None):
    return vd.check_text(text, rules or conventions())


def messages(findings, level=None):
    return [m for lvl, m, _ in findings if level is None or lvl == level]


class GoodScriptTests(unittest.TestCase):
    def test_clean_script_has_no_findings(self):
        self.assertEqual(run(GOOD), [])


class TransactionTests(unittest.TestCase):
    def test_missing_begin_is_error(self):
        text = GOOD.replace("begin;\n", "")
        self.assertTrue(any("begin;" in m for m in messages(run(text), "ERROR")))

    def test_missing_commit_is_error(self):
        text = GOOD.replace("commit;\n", "")
        self.assertTrue(any("commit" in m for m in messages(run(text), "ERROR")))

    def test_commented_begin_does_not_count(self):
        text = GOOD.replace("begin;\n", "-- begin;\n")
        self.assertTrue(any("begin;" in m for m in messages(run(text), "ERROR")))


class WriteRuleTests(unittest.TestCase):
    def test_update_without_where_is_error(self):
        text = GOOD.replace(
            "where id = 10\n  and tenant_id = 7\n  and end_date = date '2026-01-01';", ";"
        )
        self.assertTrue(any("NO WHERE" in m for m in messages(run(text), "ERROR")))

    def test_update_without_tenant_filter_is_error(self):
        text = GOOD.replace("  and tenant_id = 7\n  and end_date", "  and end_date")
        self.assertTrue(any("missing tenant_id" in m for m in messages(run(text), "ERROR")))

    def test_update_without_audit_source_is_error(self):
        text = GOOD.replace(",\n    modified_source = 'PROJ-123'", "")
        self.assertTrue(any("does not set modified_source" in m for m in messages(run(text), "ERROR")))

    def test_audit_source_for_other_ticket_is_warning_only(self):
        text = GOOD.replace("modified_source = 'PROJ-123'", "modified_source = 'PROJ-999'")
        found = run(text)
        self.assertFalse(messages(found, "ERROR"))
        self.assertTrue(any("other than PROJ-123" in m for m in messages(found, "WARN")))

    def test_quoted_numeric_id_is_error(self):
        text = GOOD.replace("where id = 10\n  and tenant_id = 7", "where id = '10'\n  and tenant_id = 7")
        self.assertTrue(any("quoted literal" in m for m in messages(run(text), "ERROR")))

    def test_quoted_tenant_is_error(self):
        text = GOOD.replace("and tenant_id = 7\n  and end_date", "and tenant_id = '7'\n  and end_date")
        self.assertTrue(any("tenant_id compared to a quoted" in m for m in messages(run(text), "ERROR")))

    def test_subquery_with_single_tenant_filter_warns(self):
        text = GOOD.replace(
            "and end_date = date '2026-01-01';",
            "and end_date = date '2026-01-01'\n  and client_id in (select client_id from client where chart = 5);",
        )
        self.assertTrue(any("subquery" in m for m in messages(run(text), "WARN")))

    def test_comment_text_does_not_trigger_checks(self):
        text = GOOD + "-- update plan set x = 1;\n"
        self.assertEqual(run(text), [])


class SoftDeleteTests(unittest.TestCase):
    VOID = GOOD.replace(
        "set end_date = date '2026-01-31',",
        "set deleted = true, deleted_at = now(), deleted_by = 5,",
    )

    def test_complete_soft_delete_is_clean(self):
        self.assertEqual(run(self.VOID), [])

    def test_soft_delete_without_user_is_error(self):
        text = self.VOID.replace(" deleted_by = 5,", "")
        self.assertTrue(any("without deleted_by" in m for m in messages(run(text), "ERROR")))

    def test_wrong_soft_delete_date_name_is_error(self):
        text = self.VOID.replace("deleted_at", "delete_date")
        self.assertTrue(any("the column is deleted_at" in m for m in messages(run(text), "ERROR")))

    def test_soft_delete_without_date_warns(self):
        text = self.VOID.replace(" deleted_at = now(),", "")
        self.assertTrue(any("without deleted_at" in m for m in messages(run(text), "WARN")))


class DeleteTests(unittest.TestCase):
    DELETE = GOOD.replace(
        "update plan\nset end_date = date '2026-01-31',\n    modified_source = 'PROJ-123'\nwhere id = 10\n  and tenant_id = 7\n  and end_date = date '2026-01-01';",
        "delete from plan where id = 10 and tenant_id = 7;",
    )

    def test_delete_without_prior_audit_update_warns(self):
        self.assertTrue(any("audit trail" in m for m in messages(run(self.DELETE), "WARN")))

    def test_delete_after_audit_update_is_clean(self):
        text = self.DELETE.replace(
            "delete from plan",
            "update plan set modified_source = 'PROJ-123' where id = 10 and tenant_id = 7;\n"
            "delete from plan",
        )
        self.assertFalse(any("audit trail" in m for m in messages(run(text))))

    def test_delete_without_tenant_is_error(self):
        text = self.DELETE.replace("where id = 10 and tenant_id = 7;", "where id = 10;")
        self.assertTrue(any("missing tenant_id" in m for m in messages(run(text), "ERROR")))


class UndoTests(unittest.TestCase):
    def test_nextval_in_undo_is_error(self):
        text = GOOD.replace("PROJ-123", "PROJ-123-UNDO") + "\n-- x\ninsert into plan (id) values (nextval('s'));\n"
        self.assertTrue(any("nextval" in m for m in messages(run(text), "ERROR")))

    def test_nextval_in_normal_script_is_allowed(self):
        text = GOOD + "\n-- x\ninsert into plan (id) values (nextval('s'));\n"
        self.assertFalse(any("nextval" in m for m in messages(run(text))))


class HeaderTests(unittest.TestCase):
    def test_missing_header_warns(self):
        text = "\n".join(l for l in GOOD.split("\n") if not l.startswith("-- Datafix:"))
        self.assertTrue(any("Missing '-- Datafix" in m for m in messages(run(text), "WARN")))

    def test_missing_author_warns(self):
        text = GOOD.replace("-- Author: Example Dev\n", "")
        self.assertTrue(any("Author" in m for m in messages(run(text), "WARN")))


class DoBlockTests(unittest.TestCase):
    def test_writes_inside_do_block_are_not_linted(self):
        text = GOOD.replace(
            "update plan",
            "do $$\nbegin\n  update plan set x = 1;\nend\n$$;\n\nupdate plan",
            1,
        )
        self.assertFalse(any("NO WHERE" in m for m in messages(run(text))))

    def test_mask_do_blocks_preserves_line_count(self):
        sql = "select 1;\ndo $$\nbegin\n  delete from t;\nend\n$$;\nselect 2;"
        masked, blocks = vd.mask_do_blocks(sql)
        self.assertEqual(len(masked.split("\n")), len(sql.split("\n")))
        self.assertEqual(blocks, [("$$", 2)])
        self.assertNotIn("delete from t", masked)


class GenericDefaultsTests(unittest.TestCase):
    """With no rules file the validator enforces only what every database needs."""

    PLAIN = """\
-- Datafix: PROJ-1 - Correct a value
-- Date: 2026-01-01
-- Author: Example Dev
-- Environment: staging
begin;
select id, status from orders where id = 5;
update orders set status = 'shipped' where id = 5 and status = 'new';
select id, status from orders where id = 5;
-- If the above verification queries return unexpected results, run rollback; instead of commit;
commit;
"""

    def test_a_schema_without_account_or_audit_columns_passes(self):
        self.assertEqual(vd.check_text(self.PLAIN, vd.load_rules()), [])

    def test_the_same_script_fails_when_those_conventions_are_switched_on(self):
        found = messages(vd.check_text(self.PLAIN, conventions()), "ERROR")
        self.assertTrue(any("missing tenant_id" in m for m in found))
        self.assertTrue(any("does not set modified_source" in m for m in found))

    def test_universal_rules_are_still_enforced_by_default(self):
        rules = vd.load_rules()
        no_where = self.PLAIN.replace(" where id = 5 and status = 'new'", "")
        self.assertTrue(any("NO WHERE" in m for m in messages(vd.check_text(no_where, rules), "ERROR")))
        no_tx = self.PLAIN.replace("begin;\n", "")
        self.assertTrue(any("begin;" in m for m in messages(vd.check_text(no_tx, rules), "ERROR")))
        quoted = self.PLAIN.replace("id = 5 and status", "id = '5' and status")
        self.assertTrue(any("quoted literal" in m for m in messages(vd.check_text(quoted, rules), "ERROR")))

    def test_drop_and_truncate_are_errors_and_other_ddl_is_a_warning(self):
        rules = vd.load_rules()
        for stmt in ("drop table orders;", "truncate table orders;"):
            found = vd.check_text(self.PLAIN.replace("commit;", stmt + "\ncommit;"), rules)
            self.assertTrue(any("never generate" in m for m in messages(found, "ERROR")), stmt)
        found = vd.check_text(self.PLAIN.replace("commit;", "alter table orders add x int;\ncommit;"), rules)
        self.assertEqual(messages(found, "ERROR"), [])
        self.assertTrue(any("alter statement" in m for m in messages(found, "WARN")))

    def test_ddl_words_inside_a_comment_or_string_are_ignored(self):
        text = self.PLAIN.replace("begin;", "-- drop table is forbidden\nbegin;").replace("'shipped'", "'drop table x'")
        self.assertEqual(vd.check_text(text, vd.load_rules()), [])


class OracleDialectTests(unittest.TestCase):
    ORACLE = """\
-- Datafix: PROJ-2 - Correct a value
-- Date: 2026-01-01
-- Author: Example Dev
-- Environment: staging
select id, status from orders where id = 5;
update orders set status = 'shipped' where id = 5 and status = 'new';
select id, status from orders where id = 5;
-- If the above verification queries return unexpected results, run rollback; instead of commit;
commit;
"""

    def rules(self, **extra):
        return dict(vd.load_rules(), dialect="oracle", **extra)

    def test_no_begin_is_needed_for_oracle(self):
        self.assertEqual(vd.check_text(self.ORACLE, self.rules()), [])

    def test_the_same_script_is_rejected_for_postgresql(self):
        self.assertTrue(any("begin;" in m for m in messages(vd.check_text(self.ORACLE, vd.load_rules()), "ERROR")))

    def test_oracle_still_needs_commit_or_rollback(self):
        text = self.ORACLE.replace("commit;\n", "")
        self.assertTrue(any("commit" in m for m in messages(vd.check_text(text, self.rules()), "ERROR")))

    def test_ddl_message_explains_the_implicit_commit(self):
        text = self.ORACLE.replace("commit;", "truncate table orders;\ncommit;")
        found = messages(vd.check_text(text, self.rules()), "ERROR")
        self.assertTrue(any("implicitly" in m for m in found))

    def test_numeric_flag_soft_delete_is_checked(self):
        text = self.ORACLE.replace("set status = 'shipped'", "set is_deleted = 1").replace("and status = 'new'", "")
        rules = self.rules(soft_delete_flag_column="is_deleted", soft_delete_user_column="deleted_by")
        self.assertTrue(any("without deleted_by" in m for m in messages(vd.check_text(text, rules), "ERROR")))

    def test_merge_counts_as_a_write(self):
        text = self.ORACLE.replace("update orders set status = 'shipped' where id = 5 and status = 'new';",
                                   "merge into orders o using dual on (o.id = 5) when matched then update set o.status = 'x';")
        self.assertEqual(vd.statement_summary(text)["by_verb"], {"merge": 1})

    def test_an_unknown_dialect_is_rejected(self):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump({"dialect": "mysql"}, tmp)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        with self.assertRaises(vd.RulesError):
            vd.load_rules(tmp.name)


class RulesTests(unittest.TestCase):
    def write_rules(self, data):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(data, tmp)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        return tmp.name

    def test_custom_column_names_are_used(self):
        rules = vd.load_rules(
            self.write_rules({"tenant_column": "account_id", "audit_source_column": "src"})
        )
        self.assertTrue(any("account_id" in m for m in messages(run(GOOD, rules), "ERROR")))

    def test_exempt_tables_skip_tenant_and_audit_rules(self):
        text = GOOD.replace("plan", "settings")
        text = text.replace("  and tenant_id = 7\n  and end_date", "  and end_date")
        text = text.replace(",\n    modified_source = 'PROJ-123'", "")
        rules = vd.load_rules(
            self.write_rules(dict(CONVENTIONS, no_tenant_tables=["settings"], no_audit_source_tables=["settings"]))
        )
        self.assertEqual(messages(run(text, rules), "ERROR"), [])
        # Without the exemption the same script is rejected, so the test proves the exemption works.
        strict = vd.load_rules(self.write_rules(CONVENTIONS))
        self.assertTrue(any("missing tenant_id" in m for m in messages(run(text, strict), "ERROR")))

    def test_required_pair_error(self):
        rules = vd.load_rules(
            self.write_rules(
                {"required_pairs": [{"if_contains": "call do_it", "require": "check_it", "message": "needs check"}]}
            )
        )
        text = GOOD + "\n-- x\ncall do_it(1);\n"
        self.assertIn("needs check", messages(run(text, rules), "ERROR"))

    def test_required_pair_satisfied(self):
        rules = vd.load_rules(
            self.write_rules({"required_pairs": [{"if_contains": "call do_it", "require": "check_it"}]})
        )
        text = GOOD + "\ncall do_it(1);\nselect 1 from check_it;\n"
        self.assertEqual(messages(run(text, rules), "ERROR"), [])

    def test_required_pair_warn_level(self):
        rules = vd.load_rules(
            self.write_rules({"required_pairs": [{"if_contains": "call do_it", "require": "x", "level": "warn"}]})
        )
        found = run(GOOD + "\ncall do_it(1);\n", rules)
        self.assertEqual(messages(found, "ERROR"), [])
        self.assertTrue(messages(found, "WARN"))

    def test_unknown_key_rejected(self):
        with self.assertRaises(vd.RulesError):
            vd.load_rules(self.write_rules({"bogus": 1}))

    def test_wrong_type_rejected(self):
        with self.assertRaises(vd.RulesError):
            vd.load_rules(self.write_rules({"no_tenant_tables": "plan"}))

    def test_invalid_json_rejected(self):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        tmp.write("{not json")
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        with self.assertRaises(vd.RulesError):
            vd.load_rules(tmp.name)

    def test_missing_file_rejected(self):
        with self.assertRaises(vd.RulesError):
            vd.load_rules("/nonexistent/rules.json")

    def test_bad_required_pair_rejected(self):
        with self.assertRaises(vd.RulesError):
            vd.load_rules(self.write_rules({"required_pairs": [{"if_contains": "x"}]}))

    def test_bad_level_rejected(self):
        with self.assertRaises(vd.RulesError):
            vd.load_rules(
                self.write_rules({"required_pairs": [{"if_contains": "x", "require": "y", "level": "fatal"}]})
            )

    def test_example_rules_file_is_valid(self):
        example = (
            Path(__file__).resolve().parent.parent
            / "skills" / "datafix" / "scripts" / "rules.example.json"
        )
        self.assertIsInstance(vd.load_rules(str(example)), dict)

    def test_defaults_are_not_mutated_by_loading(self):
        before = json.dumps(vd.DEFAULT_RULES, sort_keys=True)
        vd.load_rules(self.write_rules({"no_tenant_tables": ["a"]}))
        self.assertEqual(json.dumps(vd.DEFAULT_RULES, sort_keys=True), before)


class StatsTests(unittest.TestCase):
    def test_counts(self):
        s = vd.statement_summary(GOOD)
        self.assertEqual(s["writes"], 1)
        self.assertEqual(s["by_verb"], {"update": 1})
        self.assertEqual(s["selects"], 2)
        self.assertEqual(s["tables"], ["plan"])
        self.assertEqual(s["calls"], [])

    def test_procedure_call_counted(self):
        text = "begin;\nselect 1;\ncall remove_it(5);\nselect 2;\ncommit;\n"
        s = vd.statement_summary(text)
        self.assertEqual(s["writes"], 0)
        self.assertEqual([c[0] for c in s["calls"]], ["remove_it"])
        self.assertIn("none (procedure-only)", vd.format_summary(s))

    def test_comment_lines_counted(self):
        s = vd.statement_summary(GOOD)
        self.assertGreater(s["comment_lines"], 5)


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def script(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return str(p)

    def call(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = vd.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_good_script_exits_zero(self):
        rc, out, _ = self.call([self.script("a.sql", GOOD)])
        self.assertEqual(rc, 0)
        self.assertIn("OK", out)

    def test_bad_script_exits_one(self):
        rc, out, _ = self.call([self.script("b.sql", GOOD.replace("begin;\n", ""))])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL", out)

    def test_bad_rules_file_exits_two(self):
        rc, _, err = self.call(["--rules", "/nonexistent.json", self.script("c.sql", GOOD)])
        self.assertEqual(rc, 2)
        self.assertIn("rules file", err)

    def test_stats_mode(self):
        rc, out, _ = self.call(["--stats", self.script("d.sql", GOOD)])
        self.assertEqual(rc, 0)
        self.assertIn("writes: 1", out)

    def test_corpus_mode(self):
        self.script("good.sql", GOOD)
        self.script("bad.txt", GOOD.replace("begin;\n", ""))
        rc, out, _ = self.call(["--corpus", str(self.dir)])
        self.assertEqual(rc, 0)
        self.assertIn("scanned 2 scripts", out)
        self.assertIn("1 with no ERROR", out)

    def test_script_is_never_modified(self):
        path = self.script("e.sql", GOOD)
        self.call([path])
        self.assertEqual(Path(path).read_text(encoding="utf-8"), GOOD)


if __name__ == "__main__":
    unittest.main()
