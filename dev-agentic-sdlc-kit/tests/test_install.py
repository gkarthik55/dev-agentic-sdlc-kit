import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import install  # noqa: E402

SKILL_TEMPLATE = """---
name: {name}
description: Example skill {name}. Use when testing the installer.
---

# {title}

Purpose paragraph.

## Process

1. Do the thing.

## Stop conditions

Ask the user when unsure.

## Completion standard

Done when the checklist passes.
"""


def make_skill(root, name, body=None):
    folder = Path(root) / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(
        body if body is not None else SKILL_TEMPLATE.format(name=name, title=name.title()),
        encoding="utf-8",
    )
    return folder


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.skills = self.tmp / "skills"
        make_skill(self.skills, "engineering-principles")
        make_skill(self.skills, "feature-x")
        make_skill(self.skills, "stack-demo")
        # a reference file, to prove folders are copied whole
        refs = self.skills / "feature-x" / "references"
        refs.mkdir()
        (refs / "guide.md").write_text("# Guide\n", encoding="utf-8")
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.home = self.tmp / "home"
        self.home.mkdir()
        env = mock.patch.dict(os.environ, {"HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        # Path.home() reads HOME on POSIX too
        self.addCleanup(lambda: None)

    def call(self, *argv, skills_dir=True):
        args = list(argv)
        if skills_dir:
            args += ["--skills-dir", str(self.skills)]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = install.main(args)
        return rc, out.getvalue(), err.getvalue()

    def project_args(self, *extra):
        return ["--target", str(self.project)] + list(extra)


class ListToolsTests(Base):
    def test_lists_every_tool_with_status(self):
        rc, out, _ = self.call("--list-tools", skills_dir=False)
        self.assertEqual(rc, 0)
        for key in ("claude", "kiro", "copilot", "gemini", "codex", "cursor"):
            self.assertIn(key, out)
        self.assertIn("verified-docs", out)
        self.assertIn("unverified", out)


class ArgumentTests(Base):
    def test_no_tool_is_an_error(self):
        rc, _, err = self.call(*self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("--tool", err)

    def test_unknown_tool_is_an_error(self):
        rc, _, err = self.call("--tool", "nope", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("unknown tool", err)

    def test_missing_target_directory_is_an_error(self):
        rc, _, err = self.call("--tool", "claude", "--target", str(self.tmp / "missing"))
        self.assertEqual(rc, 2)
        self.assertIn("not a directory", err)

    def test_missing_required_skill_is_an_error(self):
        import shutil
        shutil.rmtree(self.skills / "engineering-principles")
        rc, _, err = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("engineering-principles", err)

    def test_cannot_exclude_required_skill(self):
        rc, _, err = self.call("--tool", "claude", "--exclude", "engineering-principles", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("cannot be excluded", err)

    def test_exclude_unknown_skill_is_an_error(self):
        rc, _, err = self.call("--tool", "claude", "--exclude", "ghost", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("unknown skill", err)


class InstallClaudeTests(Base):
    def test_installs_skills_and_instruction_files(self):
        rc, out, _ = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 0, out)
        base = self.project / ".claude" / "skills"
        for name in ("engineering-principles", "feature-x", "stack-demo"):
            self.assertTrue((base / name / "SKILL.md").is_file(), name)
        self.assertTrue((base / "feature-x" / "references" / "guide.md").is_file())
        manifest = json.loads((base / install.MANIFEST).read_text())
        self.assertEqual(manifest["skills"], ["engineering-principles", "feature-x", "stack-demo"])
        self.assertEqual(manifest["mode"], "copy")
        claude_md = (self.project / "CLAUDE.md").read_text()
        self.assertIn("@AGENTS.md", claude_md)
        agents_md = (self.project / "AGENTS.md").read_text()
        self.assertIn(install.BLOCK_BEGIN, agents_md)
        self.assertIn("engineering-principles", agents_md)
        self.assertIn("stack-demo", agents_md)

    def test_rerun_is_idempotent(self):
        self.call("--tool", "claude", *self.project_args())
        before = {p: p.read_text() for p in (self.project / "AGENTS.md", self.project / "CLAUDE.md")}
        rc, out, _ = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 0)
        for p, text in before.items():
            self.assertEqual(p.read_text(), text)
        self.assertIn("unchanged", out)

    def test_existing_user_text_is_preserved(self):
        (self.project / "AGENTS.md").write_text("# My rules\n\nBe kind.\n", encoding="utf-8")
        (self.project / "CLAUDE.md").write_text("Existing claude notes.\n", encoding="utf-8")
        self.call("--tool", "claude", *self.project_args())
        self.assertIn("Be kind.", (self.project / "AGENTS.md").read_text())
        self.assertIn("Existing claude notes.", (self.project / "CLAUDE.md").read_text())

    def test_exclude_leaves_a_skill_out(self):
        self.call("--tool", "claude", "--exclude", "stack-demo", *self.project_args())
        self.assertFalse((self.project / ".claude" / "skills" / "stack-demo").exists())
        self.assertNotIn("stack-demo", (self.project / "AGENTS.md").read_text())

    def test_pycache_is_not_copied(self):
        cache = self.skills / "feature-x" / "__pycache__"
        cache.mkdir()
        (cache / "x.pyc").write_bytes(b"\x00")
        self.call("--tool", "claude", *self.project_args())
        self.assertFalse((self.project / ".claude" / "skills" / "feature-x" / "__pycache__").exists())


class SharedFolderTests(Base):
    def test_agents_tools_share_one_copy(self):
        rc, out, _ = self.call("--tool", "copilot", "--tool", "gemini", "--tool", "codex", *self.project_args())
        self.assertEqual(rc, 0, out)
        self.assertTrue((self.project / ".agentic-sdlc").exists() is False)
        self.assertTrue((self.project / ".agents" / "skills" / "feature-x" / "SKILL.md").is_file())
        self.assertEqual(out.count("installed 3 skill(s)"), 1)
        self.assertFalse((self.project / ".claude").exists())

    def test_gemini_gets_an_import_file_and_copilot_does_not(self):
        self.call("--tool", "copilot", "--tool", "gemini", *self.project_args())
        self.assertIn("@./AGENTS.md", (self.project / "GEMINI.md").read_text())
        self.assertFalse((self.project / "CLAUDE.md").exists())

    def test_kiro_uses_its_own_folder(self):
        self.call("--tool", "kiro", *self.project_args())
        self.assertTrue((self.project / ".kiro" / "skills" / "feature-x" / "SKILL.md").is_file())
        self.assertFalse((self.project / ".agents").exists())

    def test_cursor_installs_and_warns_it_is_unverified(self):
        rc, out, _ = self.call("--tool", "cursor", *self.project_args())
        self.assertEqual(rc, 0)
        self.assertTrue((self.project / ".cursor" / "skills" / "feature-x" / "SKILL.md").is_file())
        self.assertIn("unverified", out)

    def test_verified_tool_prints_no_unverified_note(self):
        _, out, _ = self.call("--tool", "claude", *self.project_args())
        self.assertNotIn("note: Claude Code skills location", out)


class UserScopeTests(Base):
    def test_user_scope_installs_to_home_and_writes_no_instruction_files(self):
        rc, out, _ = self.call("--tool", "claude", "--scope", "user", *self.project_args())
        self.assertEqual(rc, 0, out)
        self.assertTrue((self.home / ".claude" / "skills" / "feature-x" / "SKILL.md").is_file())
        self.assertFalse((self.project / "AGENTS.md").exists())
        self.assertFalse((self.project / ".claude").exists())


class ConflictTests(Base):
    def test_foreign_skill_folder_blocks_install(self):
        foreign = make_skill(self.project / ".claude" / "skills", "feature-x", "my own skill")
        rc, _, err = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("did not create", err)
        self.assertEqual((foreign / "SKILL.md").read_text(), "my own skill")

    def test_force_replaces_a_foreign_skill_folder(self):
        make_skill(self.project / ".claude" / "skills", "feature-x", "my own skill")
        rc, _, _ = self.call("--tool", "claude", "--force", *self.project_args())
        self.assertEqual(rc, 0)
        self.assertIn("Example skill", (self.project / ".claude" / "skills" / "feature-x" / "SKILL.md").read_text())

    def test_own_skill_is_updated_without_force(self):
        self.call("--tool", "claude", *self.project_args())
        (self.skills / "feature-x" / "SKILL.md").write_text(
            SKILL_TEMPLATE.format(name="feature-x", title="Changed"), encoding="utf-8"
        )
        rc, _, _ = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 0)
        self.assertIn("# Changed", (self.project / ".claude" / "skills" / "feature-x" / "SKILL.md").read_text())

    def test_removed_skill_is_cleaned_up_on_reinstall(self):
        self.call("--tool", "claude", *self.project_args())
        self.call("--tool", "claude", "--exclude", "stack-demo", *self.project_args())
        self.assertFalse((self.project / ".claude" / "skills" / "stack-demo").exists())

    def test_unmatched_marker_is_an_error(self):
        (self.project / "AGENTS.md").write_text(install.BLOCK_BEGIN + "\nno end\n", encoding="utf-8")
        rc, _, err = self.call("--tool", "kiro", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("unmatched", err)

    def test_corrupt_manifest_is_an_error(self):
        folder = self.project / ".claude" / "skills"
        folder.mkdir(parents=True)
        (folder / install.MANIFEST).write_text("{not json", encoding="utf-8")
        rc, _, err = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("not valid JSON", err)


class DryRunTests(Base):
    def test_dry_run_writes_nothing(self):
        rc, out, _ = self.call("--tool", "claude", "--dry-run", *self.project_args())
        self.assertEqual(rc, 0)
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertIn("[dry-run]", out)
        self.assertIn("Nothing was written", out)

    def test_dry_run_uninstall_changes_nothing(self):
        self.call("--tool", "claude", *self.project_args())
        snapshot = sorted(str(p) for p in self.project.rglob("*"))
        self.call("--tool", "claude", "--uninstall", "--dry-run", *self.project_args())
        self.assertEqual(sorted(str(p) for p in self.project.rglob("*")), snapshot)


class UninstallTests(Base):
    def test_uninstall_removes_skills_and_empty_instruction_files(self):
        self.call("--tool", "claude", *self.project_args())
        rc, _, _ = self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertEqual(rc, 0)
        self.assertFalse((self.project / ".claude" / "skills" / "feature-x").exists())
        self.assertFalse((self.project / "CLAUDE.md").exists())
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_uninstall_keeps_user_text(self):
        (self.project / "AGENTS.md").write_text("# My rules\n\nBe kind.\n", encoding="utf-8")
        self.call("--tool", "claude", *self.project_args())
        self.call("--tool", "claude", "--uninstall", *self.project_args())
        text = (self.project / "AGENTS.md").read_text()
        self.assertIn("Be kind.", text)
        self.assertNotIn(install.BLOCK_BEGIN, text)

    def test_uninstall_leaves_foreign_skills_alone(self):
        self.call("--tool", "claude", *self.project_args())
        make_skill(self.project / ".claude" / "skills", "my-own-skill")
        self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertTrue((self.project / ".claude" / "skills" / "my-own-skill" / "SKILL.md").is_file())

    def test_uninstall_without_manifest_does_nothing(self):
        rc, out, _ = self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertEqual(rc, 0)
        self.assertIn("nothing to remove", out)

    def test_uninstall_keeps_profile(self):
        profile = self.tmp / "p.yaml"
        profile.write_text("project: demo\n", encoding="utf-8")
        self.call("--tool", "claude", "--profile", str(profile), *self.project_args())
        self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertTrue((self.project / ".agentic-sdlc" / "profile.yaml").is_file())


class ProfileTests(Base):
    def make_profile(self, text):
        path = self.tmp / "profile.yaml"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_profile_is_copied(self):
        p = self.make_profile("project: demo\npolicies:\n  git: read-only\n")
        rc, _, _ = self.call("--tool", "claude", "--profile", p, *self.project_args())
        self.assertEqual(rc, 0)
        self.assertEqual((self.project / ".agentic-sdlc" / "profile.yaml").read_text(), Path(p).read_text())

    def test_profile_with_secret_is_refused(self):
        p = self.make_profile("project: demo\npassword: abcdefghijklmnop12345\n")
        rc, _, err = self.call("--tool", "claude", "--profile", p, *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("credential", err)
        self.assertNotIn("abcdefghijklmnop12345", err)
        self.assertFalse((self.project / ".agentic-sdlc").exists())

    def test_placeholder_values_are_not_secrets(self):
        p = self.make_profile("project: demo\ntoken: ${MY_TOKEN}\n")
        rc, _, _ = self.call("--tool", "claude", "--profile", p, *self.project_args())
        self.assertEqual(rc, 0)

    def test_existing_different_profile_needs_force(self):
        first = self.make_profile("project: one\n")
        self.call("--tool", "claude", "--profile", first, *self.project_args())
        second = self.tmp / "second.yaml"
        second.write_text("project: two\n", encoding="utf-8")
        rc, _, err = self.call("--tool", "claude", "--profile", str(second), *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("--force", err)
        rc, _, _ = self.call("--tool", "claude", "--profile", str(second), "--force", *self.project_args())
        self.assertEqual(rc, 0)
        self.assertIn("two", (self.project / ".agentic-sdlc" / "profile.yaml").read_text())

    def test_missing_profile_file_is_an_error(self):
        rc, _, err = self.call("--tool", "claude", "--profile", str(self.tmp / "none.yaml"), *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("not found", err)


class LinkModeTests(Base):
    def test_link_mode_creates_symlinks(self):
        rc, out, err = self.call("--tool", "claude", "--link", *self.project_args())
        if rc == 2 and "symlink" in err:
            self.skipTest("symlinks are not available here")
        self.assertEqual(rc, 0, err)
        link = self.project / ".claude" / "skills" / "feature-x"
        self.assertTrue(link.is_symlink())
        self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertFalse(link.exists() or link.is_symlink())
        self.assertTrue((self.skills / "feature-x" / "SKILL.md").is_file(), "source must survive uninstall")


class VerificationTests(Base):
    def test_broken_skill_fails_verification(self):
        make_skill(self.skills, "broken", "no frontmatter at all")
        rc, _, err = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 1)
        self.assertIn("Verification FAILED", err)


class SecurityRegressionTests(Base):
    """Each test reproduces a real attack or failure found during review."""

    def test_doctored_manifest_cannot_delete_outside_the_skills_folder(self):
        victim = self.tmp / "victim"
        victim.mkdir()
        (victim / "keep.txt").write_text("important", encoding="utf-8")
        folder = self.project / ".claude" / "skills"
        folder.mkdir(parents=True)
        (folder / install.MANIFEST).write_text(
            json.dumps({"kit": "dev-agentic-sdlc-kit", "skills": ["../../../victim"]}), encoding="utf-8"
        )
        rc, _, err = self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("unsafe skill name", err)
        self.assertTrue((victim / "keep.txt").is_file())

    def test_doctored_manifest_cannot_delete_outside_on_reinstall(self):
        victim = self.tmp / "victim"
        victim.mkdir()
        folder = self.project / ".claude" / "skills"
        folder.mkdir(parents=True)
        (folder / install.MANIFEST).write_text(
            json.dumps({"kit": "dev-agentic-sdlc-kit", "skills": ["../../../victim"]}), encoding="utf-8"
        )
        rc, _, _ = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertTrue(victim.is_dir())

    def test_manifest_with_non_list_skills_is_an_error(self):
        folder = self.project / ".claude" / "skills"
        folder.mkdir(parents=True)
        (folder / install.MANIFEST).write_text(json.dumps({"skills": "feature-x"}), encoding="utf-8")
        rc, _, err = self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("must be a list", err)

    def test_manifest_with_absolute_path_name_is_refused(self):
        folder = self.project / ".claude" / "skills"
        folder.mkdir(parents=True)
        (folder / install.MANIFEST).write_text(json.dumps({"skills": ["/etc"]}), encoding="utf-8")
        rc, _, _ = self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertEqual(rc, 2)

    def test_symlink_inside_a_source_skill_is_refused(self):
        outside = self.tmp / "outside.txt"
        outside.write_text("secret-contents", encoding="utf-8")
        try:
            os.symlink(str(outside), str(self.skills / "feature-x" / "references" / "leak.md"))
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available here")
        rc, _, err = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("symbolic link", err)
        installed = list((self.project / ".claude").rglob("leak.md")) if (self.project / ".claude").exists() else []
        self.assertEqual(installed, [])

    def test_claude_md_linked_to_agents_md_is_not_overwritten(self):
        (self.project / "AGENTS.md").write_text("# Team rules\n", encoding="utf-8")
        try:
            os.symlink("AGENTS.md", str(self.project / "CLAUDE.md"))
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available here")
        rc, out, _ = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 0, out)
        text = (self.project / "AGENTS.md").read_text()
        self.assertIn("engineering-principles", text, "the agents block must survive")
        self.assertNotIn("@AGENTS.md", text, "AGENTS.md must not import itself")
        self.assertIn("link to AGENTS.md", out)

    def test_instruction_file_linked_outside_the_project_is_refused(self):
        shared = self.tmp / "shared.md"
        shared.write_text("shared team file", encoding="utf-8")
        try:
            os.symlink(str(shared), str(self.project / "AGENTS.md"))
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available here")
        rc, _, err = self.call("--tool", "kiro", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn("outside the project", err)
        self.assertEqual(shared.read_text(), "shared team file")

    def test_failed_install_leaves_nothing_half_installed(self):
        (self.project / "AGENTS.md").write_text(install.BLOCK_BEGIN + "\nno end\n", encoding="utf-8")
        rc, _, _ = self.call("--tool", "kiro", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertFalse((self.project / ".kiro").exists())

    def test_secret_in_profile_leaves_nothing_installed(self):
        bad = self.tmp / "bad.yaml"
        bad.write_text("project: x\ntoken: abcdefghijklmnop12345\n", encoding="utf-8")
        rc, _, _ = self.call("--tool", "claude", "--profile", str(bad), *self.project_args())
        self.assertEqual(rc, 2)
        self.assertFalse((self.project / ".claude").exists())
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_differing_profile_without_force_leaves_nothing_installed(self):
        first = self.tmp / "a.yaml"
        first.write_text("project: one\n", encoding="utf-8")
        self.call("--tool", "claude", "--profile", str(first), *self.project_args())
        second = self.tmp / "b.yaml"
        second.write_text("project: two\n", encoding="utf-8")
        (self.skills / "feature-x" / "SKILL.md").write_text(
            SKILL_TEMPLATE.format(name="feature-x", title="Changed"), encoding="utf-8"
        )
        rc, _, _ = self.call("--tool", "claude", "--profile", str(second), *self.project_args())
        self.assertEqual(rc, 2)
        self.assertNotIn("# Changed", (self.project / ".claude" / "skills" / "feature-x" / "SKILL.md").read_text())

    def test_uninstall_refuses_a_linked_instruction_file_outside_the_project(self):
        self.call("--tool", "claude", *self.project_args())
        shared = self.tmp / "shared.md"
        shared.write_text("shared team file\n" + install.make_block("x"), encoding="utf-8")
        (self.project / "AGENTS.md").unlink()
        try:
            os.symlink(str(shared), str(self.project / "AGENTS.md"))
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available here")
        rc, _, _ = self.call("--tool", "claude", "--uninstall", *self.project_args())
        self.assertEqual(rc, 2)
        self.assertIn(install.BLOCK_BEGIN, shared.read_text())


class KitFolderTests(Base):
    def fake_kit(self):
        """A stand-in for the kit folder, so that a failing guard can never write into the real repository."""
        kit = self.tmp / "fake-kit"
        kit.mkdir()
        patcher = mock.patch.object(install, "ROOT", kit)
        patcher.start()
        self.addCleanup(patcher.stop)
        return kit

    def test_installing_into_the_kit_itself_is_refused(self):
        kit = self.fake_kit()
        (kit / "inner").mkdir()
        for target in (kit, kit / "inner"):
            rc, _, err = self.call("--tool", "claude", "--target", str(target))
            self.assertEqual(rc, 2)
            self.assertIn("inside the kit itself", err)
        self.assertEqual(sorted(p.name for p in kit.iterdir()), ["inner"])

    def test_force_allows_a_dry_run_there(self):
        kit = self.fake_kit()
        rc, out, _ = self.call("--tool", "claude", "--target", str(kit), "--force", "--dry-run")
        self.assertEqual(rc, 0, out)
        self.assertEqual(list(kit.iterdir()), [])

    def test_a_normal_project_is_not_mistaken_for_the_kit(self):
        self.fake_kit()
        rc, out, _ = self.call("--tool", "claude", *self.project_args())
        self.assertEqual(rc, 0, out)


class FileErrorTests(Base):
    def test_an_unwritable_target_is_reported_without_a_traceback(self):
        locked = self.tmp / "locked"
        locked.mkdir()
        os.chmod(str(locked), 0o555)
        self.addCleanup(os.chmod, str(locked), 0o755)
        if os.access(str(locked), os.W_OK):
            self.skipTest("this account can write to a read-only folder (running as root?)")
        rc, _, err = self.call("--tool", "claude", "--target", str(locked))
        self.assertEqual(rc, 2)
        self.assertIn("a file operation failed", err)
        self.assertNotIn("Traceback", err)


class InstructionBlockTests(Base):
    def test_block_tells_the_ai_to_state_the_project_and_offer_setup(self):
        self.call("--tool", "claude", *self.project_args())
        text = (self.project / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("nearest", text)
        self.assertIn("project root", text)
        self.assertIn("project-setup", text)


class BlockHelperTests(unittest.TestCase):
    def test_upsert_into_empty(self):
        block = install.make_block("hello")
        self.assertEqual(install.upsert_block("", block), block)

    def test_upsert_replaces_existing_block_only(self):
        block1 = install.make_block("one")
        block2 = install.make_block("two")
        text = "before\n\n" + block1 + "\nafter\n"
        out = install.upsert_block(text, block2)
        self.assertIn("two", out)
        self.assertNotIn("one", out)
        self.assertIn("before", out)
        self.assertIn("after", out)

    def test_remove_block_restores_original(self):
        original = "# Title\n\nSome text.\n"
        with_block = install.upsert_block(original, install.make_block("x"))
        self.assertEqual(install.remove_block(with_block), original)

    def test_remove_block_when_absent_is_noop(self):
        self.assertEqual(install.remove_block("plain\n"), "plain\n")


class RealSkillsTests(unittest.TestCase):
    def test_every_real_skill_installs_and_verifies(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = install.main(["--tool", "claude", "--tool", "kiro", "--target", str(project)])
            self.assertEqual(rc, 0, err.getvalue())
            real = [p.name for p in (ROOT / "skills").iterdir() if p.is_dir()]
            for name in real:
                self.assertTrue((project / ".claude" / "skills" / name / "SKILL.md").is_file(), name)
                self.assertTrue((project / ".kiro" / "skills" / name / "SKILL.md").is_file(), name)
            scripts = project / ".claude" / "skills" / "datafix" / "scripts" / "validate_datafix.py"
            self.assertTrue(scripts.is_file())


if __name__ == "__main__":
    unittest.main()
