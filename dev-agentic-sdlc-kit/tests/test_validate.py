import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import validate  # noqa: E402

GOOD_BODY = """# Example Skill

Short purpose paragraph.

## Reference Material

| Reference | Read when |
|---|---|
| `references/guide.md` | Always. |

## Required Process

1. Do the thing.

## Stop Conditions

Ask the user when input is missing.

## Completion Standard

The output is complete when the checklist passes.
"""


def make_skill(root: Path, name: str, frontmatter: str, body: str = GOOD_BODY, with_ref: bool = True) -> Path:
    skill = root / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\n" + frontmatter + "\n---\n" + body, encoding="utf-8")
    if with_ref:
        (skill / "references").mkdir()
        (skill / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    return skill


def errors_of(issues):
    return [i.message for i in issues if i.level == "error"]


def warnings_of(issues):
    return [i.message for i in issues if i.level == "warning"]


class ValidateSkillTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def check(self, name, frontmatter, body=GOOD_BODY, with_ref=True):
        skill = make_skill(self.root, name, frontmatter, body, with_ref)
        return validate.validate_skill(skill)

    # ---- happy path -------------------------------------------------------
    def test_valid_skill_has_no_errors(self):
        issues = self.check("good-skill", "name: good-skill\ndescription: Does a thing. Use when asked to do the thing.")
        self.assertEqual(errors_of(issues), [])
        self.assertEqual(warnings_of(issues), [])

    def test_optional_fields_accepted(self):
        fm = (
            "name: good-skill\n"
            "description: Does a thing. Use when asked.\n"
            "license: Apache-2.0\n"
            "compatibility: Needs git\n"
            "metadata:\n"
            "  author: someone\n"
            '  version: "1.0"'
        )
        self.assertEqual(errors_of(self.check("good-skill", fm)), [])

    def test_folded_description(self):
        fm = "name: good-skill\ndescription: >\n  First part.\n  Use when asked."
        self.assertEqual(errors_of(self.check("good-skill", fm)), [])

    # ---- name -------------------------------------------------------------
    def test_name_must_match_folder(self):
        issues = self.check("folder-name", "name: other-name\ndescription: x. Use when y.")
        self.assertTrue(any("does not match folder" in m for m in errors_of(issues)))

    def test_name_rejects_uppercase_edge_and_double_hyphens(self):
        for bad in ("Bad-Name", "-bad", "bad-", "bad--name", "bad_name"):
            with self.subTest(name=bad):
                root = Path(tempfile.mkdtemp(dir=str(self.root)))
                skill = make_skill(root, bad, "name: %s\ndescription: x. Use when y." % bad)
                self.assertTrue(
                    any("must be lowercase" in m for m in errors_of(validate.validate_skill(skill))),
                    bad,
                )

    def test_name_length_boundary(self):
        ok = "a" * 64
        too_long = "a" * 65
        ok_issues = self.check(ok, "name: %s\ndescription: x. Use when y." % ok)
        self.assertEqual([m for m in errors_of(ok_issues) if "characters" in m], [])
        root = Path(tempfile.mkdtemp(dir=str(self.root)))
        skill = make_skill(root, too_long, "name: %s\ndescription: x. Use when y." % too_long)
        self.assertTrue(any("max 64" in m for m in errors_of(validate.validate_skill(skill))))

    def test_name_required(self):
        issues = self.check("no-name", "description: x. Use when y.")
        self.assertIn("name is required", errors_of(issues))

    # ---- description -------------------------------------------------------
    def test_description_required_and_not_empty(self):
        self.assertTrue(any("description is required" in m for m in errors_of(self.check("a-skill", "name: a-skill"))))
        root = Path(tempfile.mkdtemp(dir=str(self.root)))
        skill = make_skill(root, "b-skill", 'name: b-skill\ndescription: ""')
        self.assertTrue(any("description is required" in m for m in errors_of(validate.validate_skill(skill))))

    def test_description_length_boundary(self):
        prefix = " Use when asked."
        exact = "x" * (1024 - len(prefix)) + prefix
        self.assertEqual(len(exact), 1024)
        issues = self.check("ok-len", "name: ok-len\ndescription: " + exact)
        self.assertEqual([m for m in errors_of(issues) if "max 1024" in m], [])
        root = Path(tempfile.mkdtemp(dir=str(self.root)))
        skill = make_skill(root, "too-long", "name: too-long\ndescription: " + exact + "x")
        self.assertTrue(any("max 1024" in m for m in errors_of(validate.validate_skill(skill))))

    def test_description_without_when_hint_warns(self):
        issues = self.check("quiet-skill", "name: quiet-skill\ndescription: Does a thing.")
        self.assertEqual(errors_of(issues), [])
        self.assertTrue(any("Use when" in m for m in warnings_of(issues)))

    # ---- other frontmatter -------------------------------------------------
    def test_non_portable_field_rejected(self):
        issues = self.check("a-skill", "name: a-skill\ndescription: x. Use when y.\nmodel: fast")
        self.assertTrue(any("'model'" in m for m in errors_of(issues)))

    def test_compatibility_length_boundary(self):
        issues = self.check("a-skill", "name: a-skill\ndescription: x. Use when y.\ncompatibility: " + "c" * 500)
        self.assertEqual([m for m in errors_of(issues) if "compatibility" in m], [])
        root = Path(tempfile.mkdtemp(dir=str(self.root)))
        skill = make_skill(root, "b-skill", "name: b-skill\ndescription: x. Use when y.\ncompatibility: " + "c" * 501)
        self.assertTrue(any("compatibility is 501" in m for m in errors_of(validate.validate_skill(skill))))

    def test_missing_or_unclosed_frontmatter(self):
        skill = self.root / "bad-fm"
        skill.mkdir()
        (skill / "SKILL.md").write_text("# no frontmatter\n", encoding="utf-8")
        self.assertTrue(any("frontmatter" in m for m in errors_of(validate.validate_skill(skill))))
        skill2 = self.root / "bad-fm2"
        skill2.mkdir()
        (skill2 / "SKILL.md").write_text("---\nname: bad-fm2\n", encoding="utf-8")
        self.assertTrue(any("not closed" in m for m in errors_of(validate.validate_skill(skill2))))

    def test_duplicate_field_rejected(self):
        issues = self.check("a-skill", "name: a-skill\nname: a-skill\ndescription: x. Use when y.")
        self.assertTrue(any("duplicate" in m for m in errors_of(issues)))

    def test_missing_skill_file(self):
        empty = self.root / "empty-skill"
        empty.mkdir()
        self.assertEqual(errors_of(validate.validate_skill(empty)), ["SKILL.md is missing"])

    # ---- size, sections, links ---------------------------------------------
    def test_line_count_boundary(self):
        fm_lines = 4  # ---, name, description, ---
        base = len(GOOD_BODY.splitlines())
        filler_ok = "\n" * 0 + "\n".join(["filler"] * (500 - fm_lines - base)) + "\n"
        issues = self.check("ok-lines", "name: ok-lines\ndescription: x. Use when y.", GOOD_BODY + filler_ok)
        self.assertEqual([m for m in errors_of(issues) if "lines" in m], [])
        root = Path(tempfile.mkdtemp(dir=str(self.root)))
        skill = make_skill(root, "big-skill", "name: big-skill\ndescription: x. Use when y.", GOOD_BODY + filler_ok + "one more\n")
        self.assertTrue(any("501 lines" in m for m in errors_of(validate.validate_skill(skill))))

    def test_required_sections(self):
        issues = self.check("thin-skill", "name: thin-skill\ndescription: x. Use when y.", "# Title\n\nJust text.\n")
        messages = errors_of(issues)
        for label in ("process", "stop conditions", "completion standard"):
            self.assertTrue(any(label in m for m in messages), label)

    def test_missing_referenced_file(self):
        body = GOOD_BODY + "\nSee [more](references/missing.md).\n"
        issues = self.check("link-skill", "name: link-skill\ndescription: x. Use when y.", body)
        self.assertTrue(any("missing file 'references/missing.md'" in m for m in errors_of(issues)))

    def test_link_leaving_folder_rejected(self):
        body = GOOD_BODY + "\nSee [x](../other/SKILL.md).\n"
        issues = self.check("link-skill", "name: link-skill\ndescription: x. Use when y.", body)
        self.assertTrue(any("leaves the skill folder" in m for m in errors_of(issues)))

    def test_external_links_and_anchors_ignored(self):
        body = GOOD_BODY + "\n[spec](https://agentskills.io/specification) and [top](#purpose)\n"
        issues = self.check("link-skill", "name: link-skill\ndescription: x. Use when y.", body)
        self.assertEqual(errors_of(issues), [])

    def test_reference_chain_rejected(self):
        skill = make_skill(self.root, "chain-skill", "name: chain-skill\ndescription: x. Use when y.")
        (skill / "references" / "second.md").write_text("# Second\n", encoding="utf-8")
        (skill / "references" / "guide.md").write_text("See [second](second.md).\n", encoding="utf-8")
        issues = validate.validate_skill(skill)
        self.assertTrue(any("one level deep" in m for m in errors_of(issues)))

    # ---- strict YAML safety ------------------------------------------------
    def test_unquoted_colon_space_in_description_is_error(self):
        issues = self.check("yaml-colon", "name: yaml-colon\ndescription: Does a thing. Note: use it. Use when asked.")
        self.assertTrue(any("': '" in m for m in errors_of(issues)))

    def test_quoted_colon_space_in_description_is_ok(self):
        issues = self.check("yaml-quoted", 'name: yaml-quoted\ndescription: "Does a thing. Note: use it. Use when asked."')
        self.assertEqual(errors_of(issues), [])

    def test_unquoted_hash_in_description_is_error(self):
        issues = self.check("yaml-hash", "name: yaml-hash\ndescription: Handles issue #12 reports. Use when asked.")
        self.assertTrue(any("' #'" in m for m in errors_of(issues)))

    def test_unquoted_leading_special_character_is_error(self):
        issues = self.check("yaml-lead", "name: yaml-lead\ndescription: *Bold* claim. Use when asked.")
        self.assertTrue(any("special character" in m for m in errors_of(issues)))

    def test_hash_without_leading_space_is_fine(self):
        issues = self.check("yaml-nohash", "name: yaml-nohash\ndescription: Works with C# files. Use when asked.")
        self.assertEqual(errors_of(issues), [])

    def test_folded_block_description_is_fine(self):
        issues = self.check("yaml-fold", "name: yaml-fold\ndescription: >\n  Does a thing: really. Use when asked.")
        self.assertEqual(errors_of(issues), [])

    def test_empty_references_warns(self):
        skill = make_skill(self.root, "empty-refs", "name: empty-refs\ndescription: x. Use when y.", with_ref=False)
        (skill / "references").mkdir()
        self.assertTrue(any("empty" in m for m in warnings_of(validate.validate_skill(skill))))


class ValidateAllTest(unittest.TestCase):
    def test_missing_skills_dir_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            issues, count = validate.validate_all(Path(tmp) / "nope")
            self.assertEqual((issues, count), ([], 0))

    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_skill(root, "good-skill", "name: good-skill\ndescription: x. Use when y.")
            self.assertEqual(validate.main(["--skills-dir", str(root)]), 0)
            make_skill(root, "bad-skill", "name: wrong\ndescription: x. Use when y.")
            self.assertEqual(validate.main(["--skills-dir", str(root)]), 1)

    def test_strict_turns_warnings_into_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_skill(root, "quiet-skill", "name: quiet-skill\ndescription: Does a thing.")
            self.assertEqual(validate.main(["--skills-dir", str(root)]), 0)
            self.assertEqual(validate.main(["--skills-dir", str(root), "--strict"]), 1)


if __name__ == "__main__":
    unittest.main()
