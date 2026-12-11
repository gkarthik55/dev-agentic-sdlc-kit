import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import install  # noqa: E402
import kit_catalog as kc  # noqa: E402
import miniyaml  # noqa: E402
import setup as ksetup  # noqa: E402

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

HAS_GIT = shutil.which("git") is not None

SPRING_POM = """<project>
  <parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.2.1</version></parent>
  <properties><java.version>17</java.version></properties>
  <dependencies>
    <dependency><groupId>org.springframework.kafka</groupId><artifactId>spring-kafka</artifactId></dependency>
    <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId></dependency>
    <dependency><groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId></dependency>
  </dependencies>
</project>
"""
ANGULAR_PKG = json.dumps({"name": "web", "dependencies": {"@angular/core": "^17.0.0"}})


class Scripted:
    """Answers questions in order and checks that each prompt contains the expected words."""

    def __init__(self, *steps):
        self.steps = list(steps)
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        if not self.steps:
            raise AssertionError("unexpected extra question: %r" % prompt)
        fragment, answer = self.steps.pop(0)
        if fragment.lower() not in prompt.lower():
            raise AssertionError("expected a question containing %r, got %r" % (fragment, prompt))
        return answer

    def assert_done(self, test):
        test.assertEqual(self.steps, [], "questions were never asked")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.home = self.base / "home"
        self.home.mkdir()
        patcher = mock.patch.dict(os.environ, {ksetup.HOME_ENV: str(self.home)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def stack_kit(self):
        """A throwaway kit with the real shared skills plus two stack skills a user might write.
        The kit ships no stack skills of its own, so this is how the install mechanism is tested."""
        kit = self.base / "kit"
        skills = kit / "skills"
        skills.mkdir(parents=True)
        for name in ("engineering-principles", "project-setup"):
            shutil.copytree(str(ROOT / "skills" / name), str(skills / name))
        for name in ("acme", "other"):
            folder = skills / ("stack-" + name)
            folder.mkdir()
            (folder / "SKILL.md").write_text(
                "---\nname: stack-%s\ndescription: Test stack rules. Use when the profile lists %s.\n---\n\n"
                "# Stack %s\n\nRules for tests. The engineering-principles skill applies.\n\n"
                "## Process\n\n1. Read the code.\n\n## Stop conditions\n\nStop and ask when unsure.\n\n"
                "## Completion standard\n\nDone when checked.\n" % (name, name, name), encoding="utf-8")
        for patcher in (mock.patch.object(kc, "ROOT", kit), mock.patch.object(install, "ROOT", kit)):
            patcher.start()
            self.addCleanup(patcher.stop)
        return kit

    def project(self, name="shop", pom=True, pkg=False):
        d = self.base / name
        d.mkdir(parents=True, exist_ok=True)
        if pom:
            (d / "pom.xml").write_text(SPRING_POM, encoding="utf-8")
        if pkg:
            (d / "package.json").write_text(ANGULAR_PKG, encoding="utf-8")
        return d

    def run_main(self, *argv, script=None):
        out, err = io.StringIO(), io.StringIO()
        prompter = None
        if script is not None:
            prompter = ksetup.Prompter(input_fn=script, output=lambda t: out.write(t + "\n"), interactive=True)
        with redirect_stdout(out), redirect_stderr(err):
            code = ksetup.main(list(argv), prompter=prompter)
        return code, out.getvalue(), err.getvalue()

    def profile(self, project):
        return miniyaml.load_file(Path(project) / ".agentic-sdlc" / "profile.yaml")


def tree_digest(root):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if "__pycache__" in p.parts or not p.is_file():
            continue
        h.update(str(p.relative_to(root)).encode())
        h.update(p.read_bytes())
    return h.hexdigest()


# Answers for the interactive flow with detection, in question order.
def detect_flow(project, tools="none", name="", extra=()):
    return Scripted(
        ("project folder", str(project)),
        ("project name", name),
        ("your choice", ""),            # detected
        ("is this right", ""),
        ("build command", ""),
        ("test command", ""),
        ("run-locally", ""),
        ("java version", ""),
        ("keep the safe defaults", ""),
        ("add them now", ""),
        ("branch naming", ""),
        ("commit message", ""),
        ("per-ticket", ""),
        ("note 1", ""),
        ("tools (numbers", tools),
        ("save this setup now", ""),
        ("as your default", ""),
        *extra,
    )


class FirstTimeSetupTests(Base):
    def test_interactive_flow_with_detection_writes_a_profile(self):
        proj = self.project(pkg=True)
        script = detect_flow(proj)
        code, out, err = self.run_main(script=script)
        self.assertEqual(code, 0, out + err)
        script.assert_done(self)
        data = self.profile(proj)
        self.assertEqual(data["project"], "shop")
        self.assertEqual(data["paths"]["project_root"], str(proj))
        self.assertEqual(data["paths"]["tracking_dir"], ".agentic-sdlc/tickets")
        self.assertIn("Spring Boot", data["conventions"]["technologies"]["backend"])
        self.assertIn("Angular", data["conventions"]["technologies"]["frontend"])
        self.assertEqual(data["conventions"]["language_level"], "17")
        self.assertEqual(data["capabilities"]["build"]["command"], "./mvnw -B -DskipTests package".replace("./mvnw", "mvn"))
        self.assertEqual(data["policies"]["git"], "read-only")
        self.assertEqual(data["policies"]["tracker_write"], "forbidden")

    def test_question_flow_when_everything_is_default(self):
        # The three user questions, in plain words, are all asked.
        proj = self.project()
        script = detect_flow(proj)
        self.run_main(script=script)
        text = " ".join(script.prompts).lower()
        for word in ("project folder", "your choice", "build command", "branch naming"):
            self.assertIn(word, text)

    def test_blank_values_are_commented_placeholders_not_values(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 0, out + err)
        text = (proj / ".agentic-sdlc" / "profile.yaml").read_text(encoding="utf-8")
        data = miniyaml.loads(text)
        self.assertNotIn("capabilities", data)  # nothing to record, so the whole block is a comment
        self.assertIn("#   build: { command: \"<command>\" }", text)
        self.assertIn("# preferences:", text)
        self.assertNotIn("preferences", data)

    def test_default_stack_is_the_documented_preset(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "default", "--yes")
        self.assertEqual(code, 0, out + err)
        techs = self.profile(proj)["conventions"]["technologies"]
        self.assertEqual(techs["backend"], ["Java", "Spring Framework", "Spring Boot", "Microservices"])
        self.assertEqual(techs["messaging"], ["Apache Kafka"])
        self.assertEqual(techs["databases"], ["SQL", "PostgreSQL", "Oracle Database"])
        self.assertEqual(techs["cloud"], ["AWS"])
        # Angular needs TypeScript, so setup adds it and says so.
        self.assertEqual(techs["frontend"], ["JavaScript", "TypeScript", "Angular", "HTML", "CSS"])
        self.assertIn("TypeScript (for Angular)", out)
        self.assertEqual(techs["build"], ["Maven", "Gradle"])
        self.assertEqual(techs["testing"], ["JUnit", "Mockito"])
        # The kit ships no stack skills, so nothing is listed. The AI works from the code.
        self.assertEqual(self.profile(proj)["conventions"]["stacks"], [])

    def test_custom_list_keeps_unknown_names_and_direct_stack_skills(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack",
                                       "python, PostgreSQL, my-framework, stack-acme", "--yes")
        self.assertEqual(code, 0, out + err)
        conv = self.profile(proj)["conventions"]
        self.assertEqual(conv["technologies"]["backend"], ["Python"])
        self.assertEqual(conv["technologies"]["databases"], ["SQL", "PostgreSQL"])  # SQL is implied
        self.assertEqual(conv["technologies"]["other"], ["my-framework"])
        self.assertEqual(conv["stacks"], ["acme"])

    def test_custom_choice_by_number_and_name(self):
        proj = self.project(pom=False)
        # No files to detect, so the choices are 1) default and 2) custom.
        script = Scripted(
            ("project name", ""), ("your choice", "2"),
            ("your technologies", "1, Kafka, nonsense-tool"), ("is this right", ""),
            ("build command", "make"), ("test command", "make test"), ("run-locally", "-"),
            ("java version", "11"), ("keep the safe defaults", ""), ("add them now", ""),
            ("branch naming", ""), ("commit message", ""), ("per-ticket", ""), ("note 1", ""),
            ("tools (numbers", "none"), ("save this setup now", ""), ("as your default", ""),
        )
        code, out, err = self.run_main("--project", str(proj), script=script)
        self.assertEqual(code, 0, out + err)
        script.assert_done(self)
        conv = self.profile(proj)["conventions"]
        self.assertEqual(conv["technologies"]["backend"], ["Java"])
        self.assertEqual(conv["technologies"]["messaging"], ["Apache Kafka"])
        self.assertEqual(conv["technologies"]["other"], ["nonsense-tool"])
        self.assertEqual(conv["language_level"], "11")
        caps = self.profile(proj)["capabilities"]
        self.assertEqual(caps["build"]["command"], "make")
        self.assertEqual(caps["test"]["command"], "make test")
        self.assertNotIn("run_locally", caps)

    def test_detection_of_a_spring_boot_and_angular_project(self):
        proj = self.project(pkg=True)
        code, out, err = self.run_main("--project", str(proj), "--stack", "detect", "--yes")
        self.assertEqual(code, 0, out + err)
        conv = self.profile(proj)["conventions"]
        self.assertEqual(conv["stacks"], [])
        self.assertIn("Kafka", out)
        self.assertIn("No technology rules ship with the kit", out)

    def test_detect_with_nothing_found_falls_back_to_the_default_and_says_so(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "detect", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertIn("Nothing could be detected", out)
        self.assertIn("Spring Boot", self.profile(proj)["conventions"]["technologies"]["backend"])

    def test_interactive_questions_can_be_answered_with_a_wrong_value_first(self):
        proj = self.project()
        script = Scripted(("project folder", str(self.base / "nope")), ("project folder", str(proj)),
                          ("project name", "My Shop!"), ("your choice", "9"), ("your choice", ""),
                          ("is this right", "maybe"), ("is this right", "y"),
                          ("build command", ""), ("test command", ""), ("run-locally", ""), ("java version", ""),
                          ("keep the safe defaults", ""), ("add them now", ""), ("branch naming", ""),
                          ("commit message", ""), ("per-ticket", ""), ("note 1", ""),
                          ("tools (numbers", "none"), ("save this setup now", ""), ("as your default", ""))
        code, out, err = self.run_main(script=script)
        self.assertEqual(code, 0, out + err)
        script.assert_done(self)
        self.assertEqual(self.profile(proj)["project"], "My Shop!")


class UnattendedDefaultsTests(Base):
    def test_yes_without_stack_uses_detection_when_something_is_found(self):
        proj = self.project(pkg=True)
        code, out, err = self.run_main("--project", str(proj), "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertIn("Angular", self.profile(proj)["conventions"]["technologies"]["frontend"])
        self.assertNotIn("Oracle Database", self.profile(proj)["conventions"]["technologies"]["databases"])

    def test_yes_without_stack_uses_the_default_stack_when_nothing_is_found(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertIn("Oracle Database", self.profile(proj)["conventions"]["technologies"]["databases"])

    def weak_project(self):
        proj = self.base / "svc"
        proj.mkdir()
        (proj / "pom.xml").write_text(SPRING_POM.replace("</dependencies>",
                                      "<dependency><artifactId>spring-cloud-starter-gateway</artifactId></dependency></dependencies>"),
                                      encoding="utf-8")
        return proj

    def test_weak_hints_are_not_selected_without_a_person(self):
        proj = self.weak_project()
        found = [d for d in kc.detect(proj, kc.load_catalog()) if d.id == "microservices"]
        self.assertTrue(found and found[0].weak, "the fixture must produce a weak microservices hint")
        code, out, err = self.run_main("--project", str(proj), "--stack", "detect", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("Microservices", self.profile(proj)["conventions"]["technologies"]["backend"])
        self.assertIn("Spring Boot", self.profile(proj)["conventions"]["technologies"]["backend"])

    def test_a_person_sees_weak_hints_and_can_accept_them(self):
        proj = self.weak_project()
        script = Scripted(("project name", ""), ("your choice", ""), ("is this right", ""),
                          ("build command", ""), ("test command", ""), ("run-locally", ""), ("java version", ""),
                          ("keep the safe defaults", ""), ("add them now", ""), ("branch naming", ""),
                          ("commit message", ""), ("per-ticket", ""), ("note 1", ""),
                          ("tools (numbers", "none"), ("save this setup now", ""), ("as your default", ""))
        code, out, err = self.run_main("--project", str(proj), script=script)
        self.assertEqual(code, 0, out + err)
        self.assertIn("(weak hint)", out)
        self.assertIn("Microservices", self.profile(proj)["conventions"]["technologies"]["backend"])


class PersistenceTests(Base):
    def test_profile_survives_and_is_found_from_a_subfolder(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        sub = proj / "src" / "main"
        sub.mkdir(parents=True)
        path, source = ksetup.find_profile(sub)
        self.assertEqual(path, proj / ".agentic-sdlc" / "profile.yaml")
        self.assertEqual(source, "project")

    def test_nearest_profile_wins_and_personal_is_the_last_resort(self):
        outer = self.project("outer", pom=False)
        inner = outer / "services" / "billing"
        inner.mkdir(parents=True)
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        self.assertEqual(ksetup.find_profile(elsewhere), (None, "none"))
        (self.home / "profile.yaml").write_text("project: personal\n", encoding="utf-8")
        self.assertEqual(ksetup.find_profile(elsewhere)[1], "personal")
        for d, name in ((outer, "outer"), (inner, "inner")):
            (d / ".agentic-sdlc").mkdir()
            (d / ".agentic-sdlc" / "profile.yaml").write_text("project: %s\n" % name, encoding="utf-8")
        path, source = ksetup.find_profile(inner / "src" if (inner / "src").exists() else inner)
        self.assertEqual(miniyaml.load_file(path)["project"], "inner")
        self.assertEqual(ksetup.find_profile(outer)[0].parent.parent, outer)

    def test_rerun_keeps_the_existing_profile_by_default(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        path = proj / ".agentic-sdlc" / "profile.yaml"
        before = path.read_text(encoding="utf-8")
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(path.read_text(encoding="utf-8"), before)
        self.assertIn("Keeping the existing profile", out)
        self.assertEqual(sorted(p.name for p in path.parent.iterdir()), ["knowledge", "profile.yaml", "project-instructions.md"])

    def test_replace_makes_a_backup_first(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        path = proj / ".agentic-sdlc" / "profile.yaml"
        old = path.read_text(encoding="utf-8")
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--replace", "--yes")
        self.assertEqual(code, 0, out + err)
        backups = list(path.parent.glob("profile.yaml.*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), old)
        self.assertEqual(self.profile(proj)["conventions"]["technologies"]["backend"], ["Python"])

    def test_interactive_existing_profile_choices(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        path = proj / ".agentic-sdlc" / "profile.yaml"
        before = path.read_text(encoding="utf-8")
        script = Scripted(("what would you like", "3"))
        code, out, err = self.run_main("--project", str(proj), script=script)
        self.assertEqual(code, 1)
        self.assertEqual(path.read_text(encoding="utf-8"), before)
        script = Scripted(("what would you like", "1"), ("tools (numbers", "none"), ("save this setup now", ""))
        code, out, err = self.run_main("--project", str(proj), script=script)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_no_temp_files_are_left_behind(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        self.assertEqual(sorted(p.name for p in (proj / ".agentic-sdlc").iterdir()), ["knowledge", "profile.yaml", "project-instructions.md"])
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["projects.json"])

    def test_profile_file_is_private_where_the_filesystem_allows(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        mode = (proj / ".agentic-sdlc" / "profile.yaml").stat().st_mode & 0o777
        if os.name == "posix" and mode & 0o077 and "microsoft" in os.uname().release.lower():
            self.skipTest("permissions are not enforced on this mount")
        self.assertEqual(mode & 0o077, 0)

    @unittest.skipIf(yaml is None, "PyYAML is not installed")
    def test_generated_profile_parses_the_same_with_pyyaml(self):
        proj = self.project(pkg=True)
        self.run_main("--project", str(proj), "--stack", "detect", "--yes")
        text = (proj / ".agentic-sdlc" / "profile.yaml").read_text(encoding="utf-8")
        self.assertEqual(yaml.safe_load(text), miniyaml.loads(text))


class MultipleProjectsTests(Base):
    def test_two_projects_keep_separate_stacks_and_settings(self):
        a = self.project("alpha")
        b = self.project("beta", pom=False)
        self.run_main("--project", str(a), "--stack", "default", "--yes")
        self.run_main("--project", str(b), "--stack", "python, aws, stack-acme", "--name", "Beta Service", "--yes")
        pa, pb = self.profile(a), self.profile(b)
        self.assertEqual(pa["paths"]["project_root"], str(a))
        self.assertEqual(pb["paths"]["project_root"], str(b))
        self.assertEqual(pa["conventions"]["stacks"], [])
        self.assertEqual(pb["conventions"]["stacks"], ["acme"])
        self.assertIn("Java", pa["conventions"]["technologies"]["backend"])
        self.assertEqual(pb["conventions"]["technologies"]["backend"], ["Python"])
        self.assertEqual(pb["project"], "Beta Service")
        self.assertEqual(ksetup.find_profile(a)[0].parent.parent, a)
        self.assertEqual(ksetup.find_profile(b)[0].parent.parent, b)

    def test_list_and_remove(self):
        a, b = self.project("alpha"), self.project("beta")
        self.run_main("--project", str(a), "--stack", "default", "--yes")
        self.run_main("--project", str(b), "--stack", "default", "--yes")
        code, out, _ = self.run_main("--list")
        self.assertEqual(code, 0)
        self.assertIn("alpha", out)
        self.assertIn("beta", out)
        code, out, _ = self.run_main("--remove", "alpha")
        self.assertEqual(code, 0)
        self.assertTrue((a / ".agentic-sdlc" / "profile.yaml").is_file())  # files untouched
        _, out, _ = self.run_main("--list")
        self.assertNotIn("alpha", out)
        self.assertIn("beta", out)
        code, _, err = self.run_main("--remove", "alpha")
        self.assertEqual(code, 2)
        self.assertIn("no project", err)

    def test_setting_up_the_same_project_twice_lists_it_once(self):
        a = self.project("alpha")
        self.run_main("--project", str(a), "--stack", "default", "--yes")
        self.run_main("--project", str(a), "--stack", "default", "--replace", "--yes")
        self.assertEqual(len(ksetup.load_registry()), 1)

    def test_list_flags_a_project_whose_folder_is_gone(self):
        a = self.project("alpha")
        self.run_main("--project", str(a), "--stack", "default", "--yes")
        shutil.rmtree(a)
        _, out, _ = self.run_main("--list")
        self.assertIn("no folder", out)

    def test_corrupt_registry_is_reported_not_overwritten(self):
        (self.home / "projects.json").write_text("{not json", encoding="utf-8")
        a = self.project("alpha")
        code, _, err = self.run_main("--project", str(a), "--stack", "default", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("cannot be read", err)
        self.assertEqual((self.home / "projects.json").read_text(encoding="utf-8"), "{not json")

    def test_saved_defaults_replace_the_built_in_stack_and_hold_no_paths(self):
        a = self.project("alpha", pom=False)
        script = Scripted(("project name", ""), ("your choice", "2"),
                          ("your technologies", "python, go"), ("is this right", ""),
                          ("build command", ""), ("test command", ""), ("run-locally", ""),
                          ("keep the safe defaults", ""), ("add them now", ""),
                          ("branch naming", "feature/x"), ("commit message", ""), ("per-ticket", ""), ("note 1", ""),
                          ("tools (numbers", "none"), ("save this setup now", ""), ("as your default", "y"))
        code, out, err = self.run_main("--project", str(a), script=script)
        self.assertEqual(code, 0, out + err)
        saved = json.loads((self.home / "defaults.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["technologies"], ["python", "go"])
        self.assertEqual(saved["preferences"], {"branch_naming": "feature/x"})
        self.assertNotIn(str(a), json.dumps(saved))
        b = self.project("beta", pom=False)
        code, out, err = self.run_main("--project", str(b), "--stack", "default", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.profile(b)["conventions"]["technologies"]["backend"], ["Python", "Go"])


class ShowTests(Base):
    def test_show_reports_the_resolved_project_and_stack(self):
        self.stack_kit()
        proj = self.project(pkg=True)
        self.run_main("--project", str(proj), "--stack", "java, stack-acme", "--tool", "claude", "--yes")
        sub = proj / "src"
        sub.mkdir()
        code, out, err = self.run_main("--show", "--project", str(sub))
        self.assertEqual(code, 0, out + err)
        self.assertIn("Root:     %s" % proj, out)
        self.assertIn("stack-acme", out)
        self.assertIn("all stack skills installed", out)

    def test_show_does_not_claim_stack_skills_when_there_are_none(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--tool", "claude", "--yes")
        code, out, err = self.run_main("--show", "--project", str(proj))
        self.assertEqual(code, 0, out + err)
        self.assertIn("Stack skills: none", out)
        self.assertNotIn("all stack skills installed", out)

    def test_a_partial_stack_skill_list_names_what_has_no_skill(self):
        self.stack_kit()
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "python, stack-acme", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertIn("No stack skill for: Python", out)

    def test_show_without_a_profile(self):
        code, out, _ = self.run_main("--show", "--project", str(self.base))
        self.assertEqual(code, 1)
        self.assertIn("setup.py", out)

    def test_project_root_rules(self):
        d = self.base / "p"
        (d / ".agentic-sdlc").mkdir(parents=True)
        path = d / ".agentic-sdlc" / "profile.yaml"
        for data, expected_root, warns in (
            ({}, d, False),
            ({"paths": {"project_root": "."}}, d, False),
            ({"paths": {"project_root": str(self.base)}}, self.base, False),
            ({"paths": {"project_root": "sub"}}, d, True),     # relative, missing: falls back
            ({"paths": {"project_root": "<path>"}}, d, True),
            ({"paths": {"project_root": str(self.base / "gone")}}, d, True),
        ):
            root, note = ksetup.resolve_project_root(path, data)
            self.assertEqual(root, expected_root, data)
            self.assertEqual(bool(note), warns, data)
        (d / "sub").mkdir()
        self.assertEqual(ksetup.resolve_project_root(path, {"paths": {"project_root": "sub"}})[0], d / "sub")

    def test_show_warns_about_a_moved_project(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        moved = self.base / "moved"
        proj.rename(moved)
        code, out, _ = self.run_main("--show", "--project", str(moved))
        self.assertEqual(code, 0)
        self.assertIn("does not exist", out)
        self.assertIn("Root:     %s" % moved, out)

    def test_show_reports_an_unreadable_profile(self):
        d = self.base / "bad"
        (d / ".agentic-sdlc").mkdir(parents=True)
        (d / ".agentic-sdlc" / "profile.yaml").write_text("a: [1,\n", encoding="utf-8")
        code, _, err = self.run_main("--show", "--project", str(d))
        self.assertEqual(code, 2)
        self.assertIn("cannot read the profile", err)


@unittest.skipUnless(HAS_GIT, "git is not installed")
class GitExclusionTests(Base):
    def git(self, cwd, *args):
        return subprocess.run(["git", "-C", str(cwd)] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True)

    def test_profile_is_ignored_and_tracked_files_are_untouched(self):
        proj = self.project()
        self.git(proj, "init", "-q")
        (proj / ".gitignore").write_text("target/\n", encoding="utf-8")
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        self.assertEqual(self.git(proj, "check-ignore", "-q", ".agentic-sdlc/profile.yaml").returncode, 0)
        self.assertEqual(self.git(proj, "check-ignore", "-q", ".agentic-sdlc/tickets/X-1.md").returncode, 0)
        self.assertEqual((proj / ".gitignore").read_text(encoding="utf-8"), "target/\n")
        status = self.git(proj, "status", "--porcelain", "-uall").stdout
        self.assertNotIn(".agentic-sdlc", status)

    def test_rerunning_does_not_duplicate_the_exclude_line(self):
        proj = self.project()
        self.git(proj, "init", "-q")
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        self.run_main("--project", str(proj), "--stack", "default", "--replace", "--yes")
        text = (proj / ".git" / "info" / "exclude").read_text(encoding="utf-8")
        self.assertEqual(text.count("/.agentic-sdlc/"), 1)

    def test_exclude_file_without_trailing_newline_is_preserved(self):
        proj = self.project()
        self.git(proj, "init", "-q")
        exclude = proj / ".git" / "info" / "exclude"
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text("*.log", encoding="utf-8")
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        self.assertEqual(self.git(proj, "check-ignore", "-q", "a.log").returncode, 0)
        self.assertEqual(self.git(proj, "check-ignore", "-q", ".agentic-sdlc/profile.yaml").returncode, 0)

    def test_project_inside_a_larger_repository(self):
        repo = self.base / "mono"
        repo.mkdir()
        self.git(repo, "init", "-q")
        sub = repo / "services" / "billing"
        sub.mkdir(parents=True)
        other = repo / "services" / "orders"
        other.mkdir(parents=True)
        self.run_main("--project", str(sub), "--stack", "python", "--yes")
        self.run_main("--project", str(other), "--stack", "python", "--yes")
        for d in (sub, other):
            self.assertEqual(self.git(repo, "check-ignore", "-q", str(d.relative_to(repo) / ".agentic-sdlc/profile.yaml")).returncode, 0)

    def test_git_file_means_instructions_not_edits(self):
        proj = self.project()
        (proj / ".git").write_text("gitdir: /elsewhere\n", encoding="utf-8")
        code, out, _ = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("worktree or submodule", out)

    def test_no_repository_is_explained(self):
        proj = self.project()
        _, out, _ = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertIn("No Git repository found", out)


class SafetyTests(Base):
    def fake_kit(self):
        """A stand-in for the kit folder, so that a failing guard can never write into the real repository."""
        kit = self.base / "fake-kit"
        (kit / "skills").mkdir(parents=True)
        patchers = [mock.patch.object(kc, "ROOT", kit), mock.patch.object(install, "ROOT", kit)]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        return kit

    def test_kit_folder_is_refused(self):
        kit = self.fake_kit()
        for target in (kit, kit / "skills"):
            code, _, err = self.run_main("--project", str(target), "--stack", "python", "--tool", "claude", "--yes")
            self.assertEqual(code, 2)
            self.assertIn("kit's own folder", err)
        self.assertEqual(sorted(p.name for p in kit.iterdir()), ["skills"])
        self.assertEqual(list((kit / "skills").iterdir()), [])
        self.assertEqual(list(self.home.iterdir()), [])

    def test_the_fake_kit_stand_in_really_guards_the_real_check(self):
        # Prove the guard compares against kc.ROOT, which the stand-in replaces.
        self.fake_kit()
        proj = self.project()
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 0, out + err)

    def test_home_folder_is_refused_without_a_person_to_ask(self):
        code, _, err = self.run_main("--project", str(Path.home()), "--stack", "python", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("too broad", err)

    def test_missing_project_folder(self):
        code, _, err = self.run_main("--project", str(self.base / "nope"), "--yes")
        self.assertEqual(code, 2)
        self.assertIn("does not exist", err)

    def test_setup_leaves_the_kit_unchanged(self):
        self.assertFalse((ROOT / ".agentic-sdlc").exists(), "the kit folder already holds a profile")
        before = tree_digest(ROOT)
        proj = self.project(pkg=True)
        self.run_main("--project", str(proj), "--stack", "detect", "--tool", "claude", "--tool", "kiro", "--yes")
        self.assertEqual(tree_digest(ROOT), before)

    def test_quit_and_end_of_input_write_nothing(self):
        proj = self.project()
        code, out, _ = self.run_main("--project", str(proj), script=Scripted(("project name", "q")))
        self.assertEqual(code, 1)
        self.assertIn("cancelled", out)

        def eof(prompt):
            raise EOFError

        code, out, _ = self.run_main("--project", str(proj), script=eof)
        self.assertEqual(code, 1)
        self.assertIn("No input is available", out)
        self.assertFalse((proj / ".agentic-sdlc").exists())
        self.assertFalse((self.home / "projects.json").exists())

    def test_declining_the_final_confirmation_writes_nothing(self):
        proj = self.project()
        script = detect_flow(proj)
        script.steps[-2] = ("save this setup now", "n")
        script.steps.pop()  # no default question after a refusal
        code, out, _ = self.run_main(script=script)
        self.assertEqual(code, 1)
        self.assertFalse((proj / ".agentic-sdlc").exists())
        self.assertFalse((self.home / "projects.json").exists())

    def test_dry_run_writes_nothing(self):
        proj = self.project()
        code, out, err = self.run_main("--project", str(proj), "--stack", "default", "--tool", "claude", "--dry-run", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertIn("nothing will be written", out.lower())
        self.assertIn("project:", out)
        self.assertEqual(sorted(p.name for p in proj.iterdir()), ["pom.xml"])
        self.assertEqual(list(self.home.iterdir()), [])

    def test_a_credential_in_a_note_stops_the_write(self):
        proj = self.project()
        script = detect_flow(proj)
        script.steps[script.steps.index(next(s for s in script.steps if s[0] == "note 1"))] = (
            "note 1", "pass" + "word: " + "abcdefghijklmnop12345")
        script.steps.insert(script.steps.index(next(s for s in script.steps if s[0] == "tools (numbers")), ("note 2", ""))
        code, out, err = self.run_main(script=script)
        self.assertEqual(code, 2)
        self.assertIn("credential", err)
        self.assertFalse((proj / ".agentic-sdlc").exists())

    def test_hostile_text_cannot_break_the_profile(self):
        proj = self.project()
        nasty = 'x: y # z "q" \\ \'s\' \t [a] {b}\nINJECT: true'
        script = detect_flow(proj, name=nasty)
        script.steps[script.steps.index(next(s for s in script.steps if s[0] == "branch naming"))] = ("branch naming", nasty)
        script.steps[script.steps.index(next(s for s in script.steps if s[0] == "note 1"))] = ("note 1", nasty)
        script.steps.insert(script.steps.index(next(s for s in script.steps if s[0] == "tools (numbers")), ("note 2", ""))
        code, out, err = self.run_main(script=script)
        self.assertEqual(code, 0, out + err)
        data = self.profile(proj)
        self.assertNotIn("INJECT", data)
        self.assertEqual(data["preferences"]["branch_naming"], ksetup.clean_text(nasty))
        self.assertEqual(data["preferences"]["notes"], [ksetup.clean_text(nasty)])
        self.assertEqual(set(data), {"project", "paths", "conventions", "capabilities", "policies", "preferences"})

    def test_text_is_bounded_and_controls_removed(self):
        self.assertEqual(ksetup.clean_text("a\x00b\r\nc\td"), "a b c d")
        self.assertEqual(len(ksetup.clean_text("x" * 5000)), ksetup.MAX_TEXT)
        self.assertEqual(ksetup.clean_text(None), "")

    def test_unknown_tool_is_rejected_before_anything_is_written(self):
        proj = self.project()
        code, _, err = self.run_main("--project", str(proj), "--stack", "default", "--tool", "emacs", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("unknown tool", err)
        self.assertFalse((proj / ".agentic-sdlc").exists())

    def test_custom_in_non_interactive_mode_is_an_error(self):
        proj = self.project()
        code, _, err = self.run_main("--project", str(proj), "--stack", "custom", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("interactive", err)

    def test_a_stack_value_that_names_nothing_is_an_error(self):
        proj = self.project()
        code, _, err = self.run_main("--project", str(proj), "--stack", ",,;", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("did not name", err)


class FailureHandlingTests(Base):
    """Filesystem problems must produce a short message and leave nothing half written."""

    def snapshot(self, *folders):
        return sorted(str(p.relative_to(f)) + "@" + str(f) for f in folders for p in f.rglob("*"))

    def test_read_only_project_folder_is_reported_before_anything_is_written(self):
        proj = self.project("locked", pom=False)
        os.chmod(str(proj), 0o555)
        self.addCleanup(os.chmod, str(proj), 0o755)
        if os.access(str(proj), os.W_OK):
            self.skipTest("this account can write to a read-only folder (running as root?)")
        before = self.snapshot(self.home)
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("cannot write to the project folder", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(self.snapshot(self.home), before)

    def test_home_setting_that_points_at_a_file_fails_before_the_profile_is_written(self):
        proj = self.project(pom=False)
        bad = self.base / "not-a-folder"
        bad.write_text("x", encoding="utf-8")
        with mock.patch.dict(os.environ, {ksetup.HOME_ENV: str(bad)}):
            code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertFalse((proj / ".agentic-sdlc").exists(), "the profile was written before the failure")
        self.assertEqual(bad.read_text(encoding="utf-8"), "x")

    def test_a_corrupt_project_list_stops_setup_before_the_profile_is_written(self):
        (self.home / "projects.json").write_text("{not json", encoding="utf-8")
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("cannot be read", err)
        self.assertFalse((proj / ".agentic-sdlc").exists(), "the profile was written before the failure")

    def test_binary_profile_is_reported_not_a_traceback(self):
        proj = self.project(pom=False)
        (proj / ".agentic-sdlc").mkdir()
        (proj / ".agentic-sdlc" / "profile.yaml").write_bytes(b"\xff\xfe\x00bad")
        code, out, err = self.run_main("--show", "--project", str(proj))
        self.assertEqual(code, 2)
        self.assertIn("cannot read the profile", err)
        self.assertNotIn("Traceback", err)

    def test_a_late_file_error_is_reported_without_a_traceback(self):
        proj = self.project(pom=False)
        with mock.patch.object(ksetup, "register_project", side_effect=OSError("disk full")):
            code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("a file operation failed: disk full", err)
        self.assertNotIn("Traceback", err)

    def test_a_dry_run_does_not_need_write_access(self):
        proj = self.project("locked", pom=False)
        os.chmod(str(proj), 0o555)
        self.addCleanup(os.chmod, str(proj), 0o755)
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--dry-run", "--yes")
        self.assertEqual(code, 0, out + err)


class PolicyTests(Base):
    def test_loosened_policies_are_saved(self):
        proj = self.project()
        script = Scripted(
            ("project name", ""), ("your choice", ""), ("is this right", ""),
            ("build command", ""), ("test command", ""), ("run-locally", ""), ("java version", ""),
            ("keep the safe defaults", "n"),
            ("your choice", "2"),  # tracker_write: ask
            ("your choice", ""),   # db_write: default
            ("your choice", "2"),  # git: ask
            ("your choice", "2"),  # builds: allowed
            ("your choice", ""),   # subagents
            ("your choice", ""),   # network_probing
            ("your choice", ""),   # sensitive_data
            ("add them now", "y"), ("issue tracker", "tracker-mcp"), ("code host", ""), ("database", ""),
            ("log search", "-"), ("wiki", ""),
            ("branch naming", "feature/<ticket>"), ("commit message", ""), ("per-ticket", "notes"),
            ("note 1", "Use the shared lib"), ("note 2", ""),
            ("tools (numbers", "none"), ("save this setup now", ""), ("as your default", ""))
        code, out, err = self.run_main("--project", str(proj), script=script)
        self.assertEqual(code, 0, out + err)
        script.assert_done(self)
        data = self.profile(proj)
        self.assertEqual(data["policies"], {"tracker_write": "ask", "db_write": "forbidden", "git": "ask",
                                            "builds": "allowed", "subagents": "forbidden", "network_probing": "forbidden",
                                            "sensitive_data": "redact"})
        self.assertEqual(data["capabilities"]["issue_tracker_read"], {"via": "tracker-mcp"})
        self.assertEqual(data["paths"]["tracking_dir"], "notes")
        self.assertEqual(data["preferences"]["notes"], ["Use the shared lib"])

    def test_every_policy_value_offered_is_valid_in_the_contract(self):
        contract = (ROOT / "skills/engineering-principles/references/profile-contract.md").read_text(encoding="utf-8")
        for name, (values, default, _) in ksetup.POLICIES.items():
            self.assertIn(default, values)
            for v in values:
                self.assertIn(v, contract, "%s=%s" % (name, v))


class ContractTests(Base):
    def test_every_generated_key_is_in_the_contract(self):
        contract = (ROOT / "skills/engineering-principles/references/profile-contract.md").read_text(encoding="utf-8")
        proj = self.project(pkg=True)
        script = Scripted(
            ("project name", ""), ("your choice", ""), ("is this right", ""),
            ("build command", ""), ("test command", ""), ("run-locally", ""), ("java version", ""),
            ("keep the safe defaults", ""), ("add them now", "y"), ("issue tracker", "t"), ("code host", "c"),
            ("database", "d"), ("log search", "l"), ("wiki", "w"),
            ("branch naming", "b"), ("commit message", "c"), ("per-ticket", ""), ("note 1", "n"), ("note 2", ""),
            ("tools (numbers", "none"), ("save this setup now", ""), ("as your default", ""))
        code, out, err = self.run_main("--project", str(proj), script=script)
        self.assertEqual(code, 0, out + err)
        data = self.profile(proj)
        keys = set(data)
        for section in ("paths", "conventions", "capabilities", "policies", "preferences"):
            keys |= set(data[section])
        for key in sorted(keys):
            self.assertIn(key, contract, "profile key %r is not documented in the contract" % key)
        for category in data["conventions"]["technologies"]:
            self.assertIn(category, contract, "technology category %r is not documented" % category)

    def test_technology_categories_match_the_catalog(self):
        catalog = kc.load_catalog()
        ids = {c["id"] for c in catalog["categories"]}
        contract = (ROOT / "skills/engineering-principles/references/profile-contract.md").read_text(encoding="utf-8")
        for cid in ids:
            self.assertIn(cid, contract)


class InstallIntegrationTests(Base):
    def installed(self, proj, folder=".claude/skills"):
        return sorted(p.name for p in (proj / folder).iterdir() if p.is_dir())

    def test_the_default_stack_installs_every_shared_skill_and_no_stack_skill(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "default", "--tool", "claude", "--yes")
        self.assertEqual(code, 0, out + err)
        names = self.installed(proj)
        self.assertEqual([n for n in names if n.startswith("stack-")], [])
        for expected in ("engineering-principles", "project-setup", "feature-lifecycle", "pr-review", "datafix"):
            self.assertIn(expected, names)
        self.assertIn("No technology rules ship with the kit", out)

    def test_only_the_chosen_stack_skills_are_installed(self):
        self.stack_kit()
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "python, stack-acme", "--tool", "claude", "--yes")
        self.assertEqual(code, 0, out + err)
        names = self.installed(proj)
        self.assertEqual([n for n in names if n.startswith("stack-")], ["stack-acme"])
        self.assertIn("engineering-principles", names)
        self.assertIn("project-setup", names)

    def test_changing_the_stack_removes_the_old_stack_skills(self):
        self.stack_kit()
        proj = self.project(pom=False)
        self.run_main("--project", str(proj), "--stack", "stack-acme", "--tool", "claude", "--yes")
        code, out, err = self.run_main("--project", str(proj), "--stack", "stack-other", "--replace", "--tool", "claude", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertEqual([n for n in self.installed(proj) if n.startswith("stack-")], ["stack-other"])

    def test_a_named_stack_skill_that_does_not_exist_is_noted_not_fatal(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "stack-ghost", "--tool", "claude", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertIn("the kit has no skill for: stack-ghost", out)
        self.assertEqual(self.profile(proj)["conventions"]["stacks"], ["ghost"])

    def test_every_tool_gets_the_selected_skills(self):
        self.stack_kit()
        proj = self.project(pom=False)
        tools = install.load_tools()
        argv = ["--project", str(proj), "--stack", "java, stack-acme", "--yes"]
        for key in tools["tools"]:
            argv += ["--tool", key]
        code, out, err = self.run_main(*argv)
        self.assertEqual(code, 0, out + err)
        for key, tool in tools["tools"].items():
            folder = proj / tools["install_dirs"][tool["install_dir"]]["project"]
            self.assertTrue((folder / "stack-acme" / "SKILL.md").is_file(), key)
            self.assertFalse((folder / "stack-other").exists(), key)
        code, out, err = self.run_main("--show", "--project", str(proj))
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("missing:", out)

    def test_installed_skills_still_validate(self):
        proj = self.project(pom=False)
        self.run_main("--project", str(proj), "--stack", "default", "--tool", "claude", "--yes")
        import validate
        issues, count = validate.validate_all(proj / ".claude" / "skills")
        self.assertGreaterEqual(count, 10)
        self.assertEqual([str(i) for i in issues], [])

    def test_an_install_problem_is_reported_and_the_profile_is_kept(self):
        proj = self.project(pom=False)
        clash = proj / ".claude" / "skills" / "engineering-principles"
        clash.mkdir(parents=True)
        (clash / "SKILL.md").write_text("mine", encoding="utf-8")
        code, out, err = self.run_main("--project", str(proj), "--stack", "python", "--tool", "claude", "--yes")
        self.assertEqual(code, 2)
        self.assertTrue((proj / ".agentic-sdlc" / "profile.yaml").is_file())
        self.assertEqual((clash / "SKILL.md").read_text(encoding="utf-8"), "mine")

    def test_dry_run_with_a_tool_installs_nothing(self):
        proj = self.project(pom=False)
        code, out, err = self.run_main("--project", str(proj), "--stack", "default", "--tool", "claude", "--dry-run", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertFalse((proj / ".claude").exists())
        self.assertFalse((proj / "AGENTS.md").exists())

    def test_keeping_a_profile_still_installs_the_requested_tool(self):
        proj = self.project(pom=False)
        self.stack_kit()
        self.run_main("--project", str(proj), "--stack", "stack-acme", "--yes")
        code, out, err = self.run_main("--project", str(proj), "--tool", "claude", "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertEqual([n for n in self.installed(proj) if n.startswith("stack-")], ["stack-acme"])


class PrompterTests(unittest.TestCase):
    def test_defaults_are_used_for_empty_answers(self):
        p = ksetup.Prompter(input_fn=lambda _: "", output=lambda _: None)
        self.assertEqual(p.ask("x", "d"), "d")
        self.assertTrue(p.confirm("x", True))
        self.assertFalse(p.confirm("x", False))

    def test_non_interactive_never_reads_input(self):
        def boom(_):
            raise AssertionError("must not read input")

        p = ksetup.Prompter(input_fn=boom, output=lambda _: None, interactive=False)
        self.assertEqual(p.ask("x", "d"), "d")
        self.assertEqual(p.pick("x", [("a", "A"), ("b", "B")], "b"), "b")

    def test_pick_rejects_bad_numbers_then_accepts(self):
        answers = iter(["0", "7", "x", "2"])
        p = ksetup.Prompter(input_fn=lambda _: next(answers), output=lambda _: None)
        self.assertEqual(p.pick("x", [("a", "A"), ("b", "B")], "a"), "b")

    def test_confirm_repeats_until_clear(self):
        answers = iter(["perhaps", "YES"])
        p = ksetup.Prompter(input_fn=lambda _: next(answers), output=lambda _: None)
        self.assertTrue(p.confirm("x", False))


if __name__ == "__main__":
    unittest.main()


class ProjectInstructionsTests(Base):
    def make_profile(self, proj, extra=""):
        folder = proj / ".agentic-sdlc"
        folder.mkdir(exist_ok=True)
        (folder / "profile.yaml").write_text(
            'project: "shop"\n'
            "capabilities:\n"
            "  db_query_readonly: { via: pg-qa, environments: [qa] }\n"
            "  log_search: { via: log-tool }\n"
            "policies:\n"
            "  git: read-only\n"
            "  network_probing: forbidden\n"
            "repositories:\n"
            '  - { name: "app", path: ".", role: "app", default_branch: "main" }\n'
            "diagnostics:\n"
            "  logs:\n"
            '    - { name: "app-qa", kind: "file", environment: "qa", location: "./logs", how_to_read: "Newest first" }\n' + extra,
            encoding="utf-8")

    def test_setup_writes_the_instructions_file(self):
        proj = self.project()
        code, out, err = self.run_main("--project", str(proj), "--stack", "default", "--yes")
        self.assertEqual(code, 0, out + err)
        text = (proj / ".agentic-sdlc" / "project-instructions.md").read_text(encoding="utf-8")
        self.assertIn("# Project instructions", text)
        self.assertIn("check the logs first", text)
        self.assertIn("network probing: forbidden", text)

    def test_instructions_list_repositories_logs_and_db_environments(self):
        proj = self.project()
        self.make_profile(proj)
        code, out, err = self.run_main("--instructions", "--project", str(proj))
        self.assertEqual(code, 0, out + err)
        text = (proj / ".agentic-sdlc" / "project-instructions.md").read_text(encoding="utf-8")
        self.assertIn("- app: . (app, default branch main)", text)
        self.assertIn("- app-qa (file, qa): ./logs. Newest first", text)
        self.assertIn("The AI may query only: qa", text)
        self.assertIn("Never run port checks", text)

    def test_placeholders_are_not_copied_into_the_instructions(self):
        data = {"project": "x", "repositories": [{"name": "<name>", "path": "<folder>"}],
                "diagnostics": {"logs": [{"name": "<name>", "location": "<folder>"}]}}
        text = ksetup.render_project_instructions(data)
        self.assertNotIn("<name>", text)
        self.assertIn("No log locations are listed", text)
        self.assertIn("None listed", text)

    def test_network_probing_rule_is_dropped_when_allowed(self):
        text = ksetup.render_project_instructions({"project": "x", "policies": {"network_probing": "allowed"}})
        self.assertNotIn("Never run port checks", text)

    def test_instructions_without_a_profile_fail_clearly(self):
        proj = self.project()
        code, out, err = self.run_main("--instructions", "--project", str(proj))
        self.assertEqual(code, 1)
        self.assertIn("No profile found", out)

    def test_the_example_profile_renders(self):
        data = miniyaml.loads((ROOT / "skills/engineering-principles/assets/profile.example.yaml").read_text(encoding="utf-8"))
        text = ksetup.render_project_instructions(data)
        self.assertIn("app-cloud (cloud-logs, staging)", text)
        self.assertIn("staging: database read-only, logs read-only", text)
        self.assertIn("production: database human-run, logs ask", text)


class KnowledgeAndAccessTests(Base):
    def test_setup_creates_a_starter_index_and_never_overwrites_it(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        index = proj / ".agentic-sdlc" / "knowledge" / "project-index.md"
        self.assertTrue(index.is_file())
        self.assertIn("# Project knowledge index", index.read_text(encoding="utf-8"))
        index.write_text("my own index", encoding="utf-8")
        self.run_main("--project", str(proj), "--stack", "default", "--replace", "--yes")
        self.assertEqual(index.read_text(encoding="utf-8"), "my own index")

    def test_instructions_point_to_the_index_and_state_the_loading_rule(self):
        data = {"project": "x", "paths": {"knowledge_dir": "docs/knowledge"}}
        text = ksetup.render_project_instructions(data)
        self.assertIn("docs/knowledge/project-index.md", text)
        self.assertIn("Do not load them all", text)
        self.assertIn("docs/knowledge/sources/", text)

    def test_access_levels_are_listed_per_environment(self):
        data = {"project": "x", "access": {"qa": {"database": "read-only", "logs": "read-only"},
                                           "production": {"database": "human-run", "logs": "ask"}}}
        text = ksetup.render_project_instructions(data)
        self.assertIn("qa: database read-only, logs read-only", text)
        self.assertIn("production: database human-run, logs ask", text)

    def test_access_placeholders_are_ignored(self):
        text = ksetup.render_project_instructions({"project": "x", "access": {"<env>": {"database": "read-only"}}})
        self.assertNotIn("<env>", text)

    def test_correlation_id_is_mentioned_when_logs_are_listed(self):
        data = {"project": "x", "diagnostics": {"correlation_id": "Header X-Request-ID",
                "logs": [{"name": "a", "kind": "file", "environment": "qa", "location": "./logs"}]}}
        self.assertIn("correlation ID: Header X-Request-ID", ksetup.render_project_instructions(data))

    def test_steering_option_writes_the_kiro_file_with_front_matter(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        code, out, err = self.run_main("--instructions", "--steering", "--project", str(proj))
        self.assertEqual(code, 0, out + err)
        target = proj / ".kiro" / "steering" / "project-instructions.md"
        text = target.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\ninclusion: always\n---\n"))
        self.assertIn("# Project instructions", text)
        self.assertIn("local paths", out)

    def test_no_steering_file_without_the_option(self):
        proj = self.project()
        self.run_main("--project", str(proj), "--stack", "default", "--yes")
        self.run_main("--instructions", "--project", str(proj))
        self.assertFalse((proj / ".kiro").exists())
