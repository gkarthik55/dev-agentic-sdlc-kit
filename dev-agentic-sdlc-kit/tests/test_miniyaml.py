import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import miniyaml as my  # noqa: E402

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

SAMPLES = {
    "scalars": 'a: 1\nb: -2\nc: 1.5\nd: true\ne: false\nf: null\ng: ~\nh: hello world\ni: "quoted: text # not a comment"\nj: \'it\'\'s\'\nk:\n',
    "nested": "a:\n  b:\n    c: 1\n  d: 2\ne: 3\n",
    "block list": "a:\n  - x\n  - y\n  - 3\n",
    "list at same indent": "a:\n- x\n- y\nb: 1\n",
    "list of maps": "a:\n  - name: one\n    ref: q1\n  - name: two\n    ref: q2\n",
    "list of maps, quoted values": 'a:\n  - { name: "x y", ref: z }\n  - name: "p"\n',
    "flow": "a: [1, two, \"three\"]\nb: { x: 1, y: [a, b], z: { q: null } }\nc: []\nd: {}\n",
    "flow placeholders": "v: { via: <tool>, project: <KEY> }\nenv: [<env>]\n",
    "comments": "# top\na: 1   # trailing\nb: \"x # y\"  # real\n\n# between\nc:\n  # inside\n  d: 2\n",
    "windows newlines": "a: 1\r\nb:\r\n  c: 2\r\n",
    "url and colon": "u: http://example.com:8080/x\n",
    "empty items": "a:\n  -\n    k: v\n  -\n",
    "unicode": 'name: "Café ✓"\nother: naïve\n',
    "trailing commas": "a: [1, 2,]\nb: {x: 1,}\n",
}


class ParseTests(unittest.TestCase):
    def test_scalars(self):
        d = my.loads(SAMPLES["scalars"])
        self.assertEqual(d["a"], 1)
        self.assertEqual(d["b"], -2)
        self.assertEqual(d["c"], 1.5)
        self.assertIs(d["d"], True)
        self.assertIs(d["e"], False)
        self.assertIsNone(d["f"])
        self.assertIsNone(d["g"])
        self.assertEqual(d["h"], "hello world")
        self.assertEqual(d["i"], "quoted: text # not a comment")
        self.assertEqual(d["j"], "it's")
        self.assertIsNone(d["k"])

    def test_empty_document_is_none(self):
        self.assertIsNone(my.loads(""))
        self.assertIsNone(my.loads("# only a comment\n\n"))

    def test_quoted_numbers_stay_strings(self):
        self.assertEqual(my.loads('v: "17"\n'), {"v": "17"})
        self.assertEqual(my.loads("v: 17\n"), {"v": 17})

    def test_document_start_marker_is_accepted_once(self):
        self.assertEqual(my.loads("---\na: 1\n"), {"a": 1})

    def test_apostrophe_in_plain_text_does_not_open_a_string(self):
        self.assertEqual(my.loads("a: don't stop # c\n"), {"a": "don't stop"})

    def test_hash_inside_word_is_not_a_comment(self):
        self.assertEqual(my.loads("a: C#\nb: x#y\n"), {"a": "C#", "b": "x#y"})

    def test_quoted_key(self):
        self.assertEqual(my.loads('"a b": 1\n'), {"a b": 1})

    def test_list_item_that_is_a_quoted_string_with_colon(self):
        self.assertEqual(my.loads('a:\n  - "x: y"\n'), {"a": ["x: y"]})


class ErrorTests(unittest.TestCase):
    def bad(self, text, fragment=""):
        with self.assertRaises(my.YamlError) as ctx:
            my.loads(text)
        self.assertIn(fragment, str(ctx.exception))
        return str(ctx.exception)

    def test_tabs(self):
        self.bad("a:\n\tb: 1\n", "tabs")

    def test_duplicate_keys(self):
        self.bad("a: 1\na: 2\n", "duplicate")
        self.bad("a: { x: 1, x: 2 }\n", "duplicate")

    def test_anchor_alias_tag_and_block_scalars_are_refused(self):
        for text in ("a: &x 1\n", "a: *x\n", "a: !!str 1\n", "a: |\n  text\n", "a: >\n  text\n"):
            self.bad(text, "unsupported")

    def test_multiline_flow_is_refused(self):
        self.bad("a: [1,\n  2]\n")
        self.bad("a: { x: 1,\n  y: 2 }\n")

    def test_unterminated_strings(self):
        self.bad('a: "open\n', "unterminated")
        self.bad("a: 'open\n", "unterminated")

    def test_bad_indentation(self):
        self.bad("a: 1\n  b: 2\n", "indent")
        self.bad("a:\n    b: 1\n  c: 2\n")

    def test_plain_value_with_colon_space_needs_quotes(self):
        self.bad("a: note: here\n", "quote")

    def test_line_number_is_reported(self):
        self.assertIn("line 3", self.bad("a: 1\nb: 2\nc: [1,\n", ""))

    def test_missing_colon(self):
        self.bad("a: 1\njust text\n", "expected")

    def test_second_document_is_refused(self):
        self.bad("a: 1\n---\nb: 2\n", "document")

    def test_list_after_map_keys(self):
        self.bad("a: 1\n- x\n")


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class AgreesWithPyYamlTests(unittest.TestCase):
    def test_samples(self):
        for name, text in SAMPLES.items():
            with self.subTest(name):
                expected = yaml.safe_load(text)
                self.assertEqual(my.loads(text), expected)

    def test_blank_template_and_example_profiles(self):
        for rel in ("skills/engineering-principles/assets/profile.template.yaml",
                    "skills/engineering-principles/assets/profile.example.yaml"):
            with self.subTest(rel):
                text = (ROOT / rel).read_text(encoding="utf-8")
                self.assertEqual(my.loads(text), yaml.safe_load(text))

    def test_every_profile_in_the_repo(self):
        for path in sorted(ROOT.rglob("profile*.yaml")):
            if ".git" in path.parts:
                continue
            with self.subTest(str(path.relative_to(ROOT))):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(my.loads(text), yaml.safe_load(text))

    def test_json_strings_round_trip(self):
        # The setup script writes every string with json.dumps(ensure_ascii=False).
        import json
        for s in ["plain", "with: colon", "has # hash", 'quote " inside', "back\\slash",
                  "tab\there", "line\nbreak", "ünï ✓", "'single'", "- dash", "[x]", "{y}", "true", "null", "17", "~", ""]:
            with self.subTest(s):
                text = "k: %s\nl:\n  - %s\nm: { n: %s }\n" % ((json.dumps(s, ensure_ascii=False),) * 3)
                expected = {"k": s, "l": [s], "m": {"n": s}}
                self.assertEqual(my.loads(text), expected)
                self.assertEqual(yaml.safe_load(text), expected)


class KnownDifferenceTests(unittest.TestCase):
    def test_this_reader_follows_yaml_1_2_core_rules(self):
        # PyYAML (YAML 1.1) reads yes/no/on/off as booleans and 12:30 as a number.
        # This reader keeps them as text, which is what a profile author means. Quote values to be safe.
        self.assertEqual(my.loads("a: yes\nb: 12:30\n"), {"a": "yes", "b": "12:30"})


class LoadYamlTests(unittest.TestCase):
    def test_load_yaml_reports_one_error_type(self):
        with self.assertRaises(my.YamlError):
            my.load_yaml("a: [1,\n")

    def test_load_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.yaml"
            p.write_text("a: 1\n", encoding="utf-8")
            self.assertEqual(my.load_file(p), {"a": 1})


if __name__ == "__main__":
    unittest.main()
