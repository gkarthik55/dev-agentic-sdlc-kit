import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_generic  # noqa: E402


def rules(text, private=()):
    return sorted({f.rule for f in check_generic.scan_text(text, "x.md", private)})


# Test inputs are assembled at run time so this file itself contains no
# real-looking secret or identifier for the scanner (or a secret scanner) to find.
FAKE_PAT = "github_pat_" + "A1b2C3d4E5" * 3
FAKE_AWS = "AKIA" + "ABCDEFGHIJKLMNOP"
FAKE_GH = "ghp_" + "a1B2c3D4e5" * 4
FAKE_DB_PASSWORD = "S3cr3t" + "Pass99"


class ScanTextTest(unittest.TestCase):
    # ---- secrets ------------------------------------------------------------
    def test_detects_tokens_and_keys(self):
        self.assertEqual(rules("token " + FAKE_PAT), ["secret"])
        self.assertEqual(rules("key " + FAKE_AWS), ["secret"])
        self.assertEqual(rules("pat " + FAKE_GH), ["secret"])
        self.assertEqual(rules("-----BEGIN RSA PRIVATE KEY-----"), ["secret"])

    def test_detects_password_in_connection_string(self):
        self.assertEqual(rules("postgresql://app:%s@db.example.org:5432/x" % FAKE_DB_PASSWORD), ["secret"])

    def test_placeholder_connection_strings_allowed(self):
        self.assertEqual(rules("postgresql://<user>:<password>@<host>:5432/<db>"), [])
        self.assertEqual(rules("postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}/db"), [])

    def test_detects_assigned_password_but_not_placeholders(self):
        self.assertEqual(rules("password = '%s'" % FAKE_DB_PASSWORD), ["secret"])
        self.assertEqual(rules("password: <password>"), [])
        self.assertEqual(rules("token: ${TOKEN}"), [])
        self.assertEqual(rules("token: short"), [])

    def test_secret_value_is_masked_in_output(self):
        finding = check_generic.scan_text("t " + FAKE_PAT, "x.md")[0]
        self.assertNotIn(FAKE_PAT, finding.detail)
        self.assertTrue(finding.detail.endswith("..."))

    # ---- ticket keys ----------------------------------------------------------
    def test_ticket_keys(self):
        self.assertEqual(rules("see ABC-12345 for details"), ["ticket-key"])
        self.assertEqual(rules("see PROJ-123 for details"), [])
        self.assertEqual(rules("see SHOP-4521"), [])  # documented example prefix

    def test_standard_identifiers_are_not_ticket_keys(self):
        for text in ("SHA-256 hash", "ISO-8601 date", "UTF-8 text", "RFC-2119 keywords", "CVE-2024-12345"):
            with self.subTest(text=text):
                self.assertEqual(rules(text), [])

    # ---- sites, accounts, paths, email ----------------------------------------
    def test_tracker_site(self):
        self.assertEqual(rules("https://acme.atlassian.net/browse/PROJ-1"), ["tracker-site"])
        self.assertEqual(rules("https://<site>.atlassian.net/browse/PROJ-1"), [])

    def test_cloud_account_id(self):
        self.assertEqual(rules("account 123456789012 in us-east-2"), ["cloud-account"])
        self.assertEqual(rules("value 1234567890123 is 13 digits"), [])
        self.assertEqual(rules("value 12345678901 is 11 digits"), [])
        self.assertEqual(rules("version 1.123456789012"), [])

    def test_local_paths(self):
        for text in ("/mnt/c/work/x", "/home/someone/proj", "/Users/someone/proj", "C:\\Users\\someone\\x", "OneDrive - Org"):
            with self.subTest(text=text):
                self.assertEqual(rules(text), ["local-path"])
        self.assertEqual(rules("~/projects/x and <workspace>/docs"), [])

    def test_email(self):
        self.assertEqual(rules("mail someone@corp.com"), ["email"])
        self.assertEqual(rules("mail someone@example.com"), [])
        self.assertEqual(rules("git@github.com:org/repo.git"), [])

    def test_url_credentials_are_reported_once_as_secret_not_email(self):
        self.assertEqual(rules("postgresql://app:%s@db.corp.com/x" % FAKE_DB_PASSWORD), ["secret"])
        self.assertEqual(rules("ssh://deploy@build.corp.com/repo"), [])

    # ---- allow marker and private terms ---------------------------------------
    def test_allow_marker_exempts_line(self):
        self.assertEqual(rules("see ABC-12345 <!-- generic-ok: documented example -->"), [])

    def test_private_terms(self):
        private = [re.compile(r"(?i)\bcodename-x\b")]
        self.assertEqual(rules("about Codename-X today", private), ["private-term"])
        self.assertEqual(rules("nothing here", private), [])

    def test_private_term_value_is_hidden(self):
        private = [re.compile(r"(?i)\bcodename-x\b")]
        finding = check_generic.scan_text("about Codename-X", "x.md", private)[0]
        self.assertEqual(finding.detail, "(hidden)")

    def test_reports_correct_line_number(self):
        finding = check_generic.scan_text("clean\nclean\nsee ABC-12345\n", "x.md")[0]
        self.assertEqual(finding.line, 3)


class ScanRootTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._outside_tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.outside = Path(self._outside_tmp.name)
        # Keep tests hermetic: never pick up the developer's real denylist.
        self._old_default = check_generic.DEFAULT_DENYLIST
        self._old_env = os.environ.pop(check_generic.DENYLIST_ENV, None)
        check_generic.DEFAULT_DENYLIST = self.outside / "no-such-default.txt"

    def tearDown(self):
        check_generic.DEFAULT_DENYLIST = self._old_default
        if self._old_env is not None:
            os.environ[check_generic.DENYLIST_ENV] = self._old_env
        self._tmp.cleanup()
        self._outside_tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_clean_repo_passes(self):
        self.write("skills/a/SKILL.md", "clean text with PROJ-123\n")
        findings, errors = check_generic.scan_root(self.root)
        self.assertEqual((findings, errors), ([], []))

    def test_finds_issue_in_nested_file(self):
        self.write("skills/a/references/x.md", "see ABC-12345\n")
        findings, _ = check_generic.scan_root(self.root)
        self.assertEqual([(f.path, f.rule) for f in findings], [("skills/a/references/x.md", "ticket-key")])

    def test_the_license_is_not_scanned(self):
        self.write("LICENSE", "contact someone@corp.com\n")
        findings, errors = check_generic.scan_root(self.root)
        self.assertEqual((findings, errors), ([], []))

    def test_denylist_outside_repo_is_applied(self):
        deny = self.outside / "denylist.txt"
        deny.write_text("# comment\n\n(?i)\\bsecret-term\\b\n", encoding="utf-8")
        self.write("docs/a.md", "this mentions Secret-Term here\n")
        findings, errors = check_generic.scan_root(self.root, deny)
        self.assertEqual(errors, [])
        self.assertEqual([f.rule for f in findings], ["private-term"])
        findings, _ = check_generic.scan_root(self.root, None)
        self.assertEqual(findings, [])

    def test_denylist_inside_repo_is_rejected(self):
        inside = self.root / "my-denylist.txt"
        inside.write_text("(?i)secret-term\n", encoding="utf-8")
        _, errors = check_generic.scan_root(self.root, inside)
        self.assertEqual(len(errors), 1)
        self.assertIn("inside the repository", errors[0])
        self.assertEqual(check_generic.main(["--root", str(self.root), "--denylist", str(inside)]), 2)

    def test_legacy_in_repo_denylist_file_is_an_error(self):
        self.write(".generic-denylist.local", "(?i)secret-term\n")
        _, errors = check_generic.scan_root(self.root, None)
        self.assertEqual(len(errors), 1)
        self.assertIn("Move it outside", errors[0])

    def test_missing_denylist_file_is_a_config_error(self):
        _, errors = check_generic.scan_root(self.root, self.outside / "nope.txt")
        self.assertEqual(len(errors), 1)
        self.assertIn("not found", errors[0])

    def test_denylist_resolution_order(self):
        explicit = self.outside / "explicit.txt"
        from_env = self.outside / "env.txt"
        old = os.environ.get(check_generic.DENYLIST_ENV)
        try:
            os.environ[check_generic.DENYLIST_ENV] = str(from_env)
            self.assertEqual(check_generic.resolve_denylist(explicit), explicit)
            self.assertEqual(check_generic.resolve_denylist(None), from_env)
        finally:
            if old is None:
                os.environ.pop(check_generic.DENYLIST_ENV, None)
            else:
                os.environ[check_generic.DENYLIST_ENV] = old

    def test_denylist_matches_are_hidden_in_cli_output(self):
        deny = self.outside / "denylist.txt"
        deny.write_text("(?i)\\bsecret-term\\b\n", encoding="utf-8")
        self.write("docs/a.md", "mentions Secret-Term\n")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = check_generic.main(["--root", str(self.root), "--denylist", str(deny)])
        self.assertEqual(code, 1)
        self.assertNotIn("Secret-Term", buffer.getvalue())
        self.assertNotIn("secret-term", buffer.getvalue().lower())

    def test_self_exempt_files_still_get_private_term_check(self):
        deny = self.outside / "denylist.txt"
        deny.write_text("(?i)\\bsecret-term\\b\n", encoding="utf-8")
        self.write("scripts/check_generic.py", "see ABC-12345 and Secret-Term\n")
        findings, _ = check_generic.scan_root(self.root, deny)
        self.assertEqual([f.rule for f in findings], ["private-term"])

    def test_no_denylist_flag_skips_private_terms(self):
        deny = self.outside / "denylist.txt"
        deny.write_text("(?i)\\bsecret-term\\b\n", encoding="utf-8")
        self.write("docs/a.md", "mentions Secret-Term\n")
        self.assertEqual(
            check_generic.main(["--root", str(self.root), "--denylist", str(deny), "--no-denylist"]), 0
        )

    def test_invalid_denylist_regex_is_a_config_error(self):
        deny = self.outside / "denylist.txt"
        deny.write_text("(unclosed\n", encoding="utf-8")
        _, errors = check_generic.scan_root(self.root, deny)
        self.assertEqual(len(errors), 1)
        self.assertEqual(check_generic.main(["--root", str(self.root), "--denylist", str(deny)]), 2)

    def test_binary_files_skipped(self):
        path = self.root / "image.bin"
        path.write_bytes(b"\0\0\0ABC-12345")
        findings, _ = check_generic.scan_root(self.root)
        self.assertEqual(findings, [])

    def test_main_exit_codes(self):
        self.write("a.md", "clean\n")
        self.assertEqual(check_generic.main(["--root", str(self.root)]), 0)
        self.write("b.md", "see ABC-12345\n")
        self.assertEqual(check_generic.main(["--root", str(self.root)]), 1)
        self.assertEqual(check_generic.main(["--root", str(self.root / "missing")]), 2)

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_git_mode_respects_gitignore(self):
        subprocess.run(["git", "init", "-q"], cwd=str(self.root), check=True)
        self.write(".gitignore", "ignored.md\n")
        self.write("ignored.md", "see ABC-12345\n")
        self.write("tracked.md", "clean\n")
        findings, _ = check_generic.scan_root(self.root)
        self.assertEqual(findings, [])
        self.write("tracked.md", "see ABC-12345\n")
        findings, _ = check_generic.scan_root(self.root)
        self.assertEqual([f.path for f in findings], ["tracked.md"])


if __name__ == "__main__":
    unittest.main()
