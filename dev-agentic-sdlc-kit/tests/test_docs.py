"""Consistency checks between the docs, the skills and adapters/tools.json.

These fail when a skill is added or removed without updating the docs, when a
tool's verification status changes in one place and not the other, or when a
documentation link breaks.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
TOOLS = json.loads((ROOT / "adapters" / "tools.json").read_text(encoding="utf-8"))

STATUS_WORD = {"verified-docs": "Verified", "unverified": "Unverified"}

LINK_RE = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)\)")


def skill_names():
    return sorted(p.name for p in SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def markdown_files():
    skip = {".git", "__pycache__"}
    return [p for p in ROOT.rglob("*.md") if not (set(p.relative_to(ROOT).parts) & skip)]


class ReadmeTests(unittest.TestCase):
    def setUp(self):
        self.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_every_skill_is_listed(self):
        for name in skill_names():
            self.assertIn("`%s`" % name, self.readme, "README does not list skill %s" % name)

    def test_readme_lists_no_missing_skill(self):
        table = re.findall(r"^\|[^|\n]*\|\s*`([a-z0-9-]+)`\s*\|", self.readme, re.M)
        known = set(skill_names())
        for name in table:
            self.assertIn(name, known, "README lists skill %s that does not exist" % name)

    def test_every_tool_is_in_the_compatibility_table(self):
        for key, tool in TOOLS["tools"].items():
            self.assertIn(tool["name"], self.readme, "README does not mention %s" % tool["name"])

    def test_install_options_in_readme_exist_in_installer(self):
        installer = (ROOT / "scripts" / "install.py").read_text(encoding="utf-8")
        setup = (ROOT / "scripts" / "setup.py").read_text(encoding="utf-8")
        for flag in re.findall(r"^\| `(--[a-z-]+)", self.readme, re.M):
            self.assertTrue('"%s"' % flag in installer or '"%s"' % flag in setup,
                            "README documents %s but neither script has such an option" % flag)

    def test_readme_explains_first_time_setup(self):
        self.assertIn("python3 scripts/setup.py", self.readme)
        self.assertIn("docs/setup.md", self.readme)
        for question in ("Where is your project?", "Which technologies does it use?", "Anything specific to this project?"):
            self.assertIn(question, self.readme)

    def test_readme_does_not_claim_tested_in_tools(self):
        self.assertNotRegex(self.readme.lower(), r"fully tested in|tested with claude|tested with kiro|works in all")


class SetupDocTests(unittest.TestCase):
    def setUp(self):
        self.doc = (ROOT / "docs" / "setup.md").read_text(encoding="utf-8")

    def test_every_setup_option_is_documented(self):
        setup = (ROOT / "scripts" / "setup.py").read_text(encoding="utf-8")
        flags = re.findall(r'p\.add_argument\("(--[a-z-]+)"', setup)
        self.assertGreaterEqual(len(flags), 10)
        for flag in flags:
            self.assertIn("`%s" % flag, self.doc, "docs/setup.md does not document %s" % flag)

    def test_every_documented_option_exists(self):
        setup = (ROOT / "scripts" / "setup.py").read_text(encoding="utf-8")
        for flag in re.findall(r"^\| `(--[a-z-]+)", self.doc, re.M):
            self.assertIn('"%s"' % flag, setup, "docs/setup.md documents %s, which setup.py lacks" % flag)

    def test_default_stack_table_matches_the_catalog(self):
        catalog = json.loads((SKILLS / "project-setup" / "assets" / "stacks.json").read_text(encoding="utf-8"))
        labels = {t["id"]: t["label"] for t in catalog["technologies"]}
        for tid in catalog["presets"]["default"]["technologies"]:
            self.assertIn(labels[tid], self.doc, "default technology %s is missing from docs/setup.md" % labels[tid])

    def test_the_customization_doc_points_at_setup(self):
        self.assertIn("setup", (ROOT / "docs" / "customization.md").read_text(encoding="utf-8").lower())


class ProjectContextTests(unittest.TestCase):
    STAGE = [n for n in skill_names() if n not in ("engineering-principles", "project-setup") and not n.startswith("stack-")]

    def test_the_stage_skills_are_the_ones_the_docs_describe(self):
        self.assertEqual(self.STAGE, sorted([
            "adversarial-review", "code-flow-tracing", "datafix", "defect-analysis", "dev-testing", "feature-design",
            "feature-implementation", "feature-lifecycle", "feature-requirements", "feature-test-plan",
            "log-analysis", "pr-review", "release-notes", "unit-testing"]))

    def test_every_stage_skill_reads_the_project_keys(self):
        for name in self.STAGE:
            text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("project-context.md", text, name)
            self.assertIn("`paths.project_root`", text, name)
            self.assertIn("`conventions.technologies`", text, name)

    def test_the_shared_skill_points_at_the_context_page(self):
        text = (SKILLS / "engineering-principles" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/project-context.md", text)
        self.assertTrue((SKILLS / "engineering-principles" / "references" / "project-context.md").is_file())

    def test_the_lookup_rule_is_the_same_everywhere(self):
        for rel in ("skills/engineering-principles/SKILL.md",
                    "skills/engineering-principles/references/project-context.md",
                    "skills/engineering-principles/references/profile-contract.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertRegex(text, r"(?i)parent folder", rel)

    def test_stacks_named_in_the_example_profile_exist(self):
        example = (SKILLS / "engineering-principles" / "assets" / "profile.example.yaml").read_text(encoding="utf-8")
        for stack in re.findall(r"stacks:\s*\[([^\]]*)\]", example):
            for name in [n.strip() for n in stack.split(",") if n.strip()]:
                self.assertTrue((SKILLS / ("stack-" + name) / "SKILL.md").is_file(), name)


class RemovedSkillTests(unittest.TestCase):
    """Skills that were merged or removed must not linger in the docs, the skills or the code."""

    REMOVED = ("support-triage", "datafix-research", "technical-design-code-review", "stack-java-spring",
               "stack-microservices", "stack-kafka", "stack-databases", "stack-aws", "stack-web-angular",
               "stack-java-ee-jsf-postgres", "triage:")

    def test_nothing_points_at_a_removed_skill(self):
        found = []
        files = [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.relative_to(ROOT).parts
                 and "__pycache__" not in p.parts and p.suffix in (".md", ".py", ".json", ".yaml", ".yml")]
        for path in files:
            rel = str(path.relative_to(ROOT))
            if rel == "tests/test_docs.py":
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for word in self.REMOVED:
                if word in text:
                    found.append("%s mentions %s" % (rel, word))
        self.assertEqual(found, [])

    def test_the_skill_folders_are_the_expected_set(self):
        self.assertEqual(skill_names(), sorted([
            "adversarial-review", "code-flow-tracing", "datafix", "defect-analysis", "dev-testing",
            "engineering-principles", "feature-design", "feature-implementation", "feature-lifecycle",
            "feature-requirements", "feature-test-plan", "log-analysis", "pr-review", "project-setup",
            "release-notes", "unit-testing"]))


class AttributionTests(unittest.TestCase):
    """The author is credited in the README and the LICENSE. Nothing else may carry a personal name or email."""

    NAME = "Kar" + "thik G"                      # built in parts so this file does not contain the name itself
    EMAIL = "gkarthik" + ".55@gm" + "ail.com"    # the one contact address, published on purpose in the README

    def files(self):
        for path in ROOT.rglob("*"):
            if path.is_file() and ".git" not in path.relative_to(ROOT).parts and "__pycache__" not in path.parts:
                yield str(path.relative_to(ROOT)), path

    def test_the_author_is_credited_in_the_readme_and_the_license(self):
        for rel in ("README.md", "LICENSE"):
            self.assertIn(self.NAME, (ROOT / rel).read_text(encoding="utf-8"), rel)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ("Senior Software Engineer", "Bengaluru", self.EMAIL):
            self.assertIn(needle, readme)

    def test_the_name_and_email_appear_nowhere_else(self):
        for rel, path in self.files():
            if rel in ("README.md", "LICENSE"):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            self.assertNotIn(self.NAME.split(" ")[0], text, rel)
            self.assertNotIn(self.EMAIL, text, rel)

    def test_the_published_email_line_is_explicitly_allowed_and_no_other_address_is_published(self):
        for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines():
            if self.EMAIL in line:
                self.assertIn("generic-ok", line)
        pattern = re.compile(r"[A-Za-z0-9._%+-]+@(?!example\.|corp\.com|db\.|build\.|github\.com)[A-Za-z0-9-]+\.[A-Za-z]{2,}")
        found = []
        for rel, path in self.files():
            if rel.startswith("tests/") or rel == "LICENSE":
                continue
            for m in pattern.findall(path.read_text(encoding="utf-8", errors="replace")):
                if m != self.EMAIL:
                    found.append("%s: %s" % (rel, m))
        self.assertEqual(found, [])


class PortfolioReadmeTests(unittest.TestCase):
    SECTIONS = ("Key features", "Skills and capabilities", "Supported AI tools", "Architecture",
                "Installation and setup", "Usage examples", "Technology stack", "Author", "License")

    def test_the_readme_has_every_expected_section(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        headings = re.findall(r"^## (.+)$", readme, re.M)
        for section in self.SECTIONS:
            self.assertIn(section, headings)

    def test_the_license_is_a_short_permissive_one_and_the_readme_agrees(self):
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))
        self.assertIn("MIT", (ROOT / "README.md").read_text(encoding="utf-8").split("## License")[1])

    def test_the_repository_stays_small(self):
        top = sorted(p.name for p in ROOT.iterdir() if p.name not in (".git", "__pycache__"))
        self.assertEqual(top, sorted([".github", ".gitignore", "AGENTS.md", "LICENSE", "README.md", "VERSION",
                                      "adapters", "docs", "scripts", "skills", "tests"]))
        self.assertEqual(sorted(p.name for p in (ROOT / "docs").iterdir()),
                         ["architecture.md", "customization.md", "images", "kiro-spec-mode.md", "setup.md", "tool-compatibility.md"])


class CompatibilityDocTests(unittest.TestCase):
    def setUp(self):
        self.doc = (ROOT / "docs" / "tool-compatibility.md").read_text(encoding="utf-8")

    def row(self, tool_name):
        for line in self.doc.splitlines():
            if line.startswith("| %s |" % tool_name):
                return [c.strip() for c in line.strip().strip("|").split("|")]
        self.fail("no matrix row for %s" % tool_name)

    def test_matrix_matches_tools_json(self):
        for key, tool in TOOLS["tools"].items():
            cells = self.row(tool["name"])
            folder = TOOLS["install_dirs"][tool["install_dir"]]
            self.assertIn(folder["project"], cells[1], tool["name"])
            self.assertIn(folder["user"], cells[2], tool["name"])
            self.assertEqual(cells[4], STATUS_WORD[tool["skills_status"]], "%s skills status" % tool["name"])
            self.assertEqual(cells[5], STATUS_WORD[tool["instructions_status"]], "%s instructions status" % tool["name"])

    def test_every_verified_tool_has_a_source_in_the_doc(self):
        for key, tool in TOOLS["tools"].items():
            if tool["skills_status"] == "verified-docs":
                self.assertIn(tool["source"], self.doc, "%s source URL missing from the doc" % tool["name"])

    def test_unverified_tools_are_called_out(self):
        for key, tool in TOOLS["tools"].items():
            if "unverified" in (tool["skills_status"], tool["instructions_status"]):
                section = self.doc.split("### %s" % tool["name"].replace("GitHub ", "GitHub ").replace("OpenAI ", "OpenAI "), 1)
                self.assertGreater(len(section), 1, "no section for %s" % tool["name"])
                self.assertRegex(section[1].split("###")[0].lower(), r"unverified|not verified|not confirmed|could not")

    def test_no_tool_is_marked_tested(self):
        for tool in TOOLS["tools"].values():
            self.assertIn(tool["skills_status"], ("verified-docs", "unverified", "not-tested"))


class ToolsJsonTests(unittest.TestCase):
    def test_every_tool_points_at_a_known_install_dir(self):
        for key, tool in TOOLS["tools"].items():
            self.assertIn(tool["install_dir"], TOOLS["install_dirs"], key)

    def test_import_mode_tools_have_an_import_line(self):
        for key, tool in TOOLS["tools"].items():
            instr = tool["instructions"]
            if instr["mode"] == "import-agents":
                self.assertIn("AGENTS.md", instr["import_line"], key)

    def test_every_tool_has_a_source_and_status(self):
        for key, tool in TOOLS["tools"].items():
            for field in ("name", "source", "skills_status", "instructions_status", "notes"):
                self.assertTrue(tool.get(field), "%s missing %s" % (key, field))

    def test_install_dirs_have_project_and_user(self):
        for key, folder in TOOLS["install_dirs"].items():
            self.assertTrue(folder["project"].startswith("."), key)
            self.assertTrue(folder["user"].startswith("~/"), key)


class LinkTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        broken = []
        for path in markdown_files():
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"```.*?```", "", text, flags=re.S)  # ignore code blocks
            for raw in LINK_RE.findall(text):
                target = raw.split("#", 1)[0]
                if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("<"):
                    continue
                if "<" in target:
                    continue
                resolved = (path.parent / target).resolve()
                if not resolved.exists():
                    broken.append("%s -> %s" % (path.relative_to(ROOT), raw))
        self.assertEqual(broken, [])

    def test_backticked_repo_paths_in_docs_exist(self):
        """Paths such as `scripts/install.py` or `docs/architecture.md` named in the main docs must exist."""
        pattern = re.compile(r"`((?:scripts|docs|adapters|profiles|skills|tests|stacks|mcp|principles)/[A-Za-z0-9_./\-]*)`")
        missing = []
        for rel in ("README.md", "AGENTS.md", "docs/architecture.md", "docs/customization.md",
                    "docs/setup.md", "docs/tool-compatibility.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for ref in pattern.findall(text):
                ref = ref.rstrip("/.")
                if "<" in ref or "*" in ref:
                    continue
                if not (ROOT / ref).exists():
                    missing.append("%s names %s" % (rel, ref))
        self.assertEqual(missing, [])


class InstalledSkillTests(unittest.TestCase):
    """Skills are copied into other projects, so they must not depend on files that exist only in this repository."""

    def test_skills_do_not_point_at_repository_only_paths(self):
        pattern = re.compile(r"`((?:profiles|adapters|docs|tests)/[A-Za-z0-9_./<>-]*)`")
        found = []
        for path in SKILLS.rglob("*.md"):
            for ref in pattern.findall(path.read_text(encoding="utf-8")):
                found.append("%s -> %s" % (path.relative_to(ROOT), ref))
        self.assertEqual(found, [], "installed skills must not name paths that exist only in the repository")


class SkillConsistencyTests(unittest.TestCase):
    def test_every_skill_reads_the_profile_through_the_shared_skill(self):
        for name in skill_names():
            if name in ("engineering-principles",):
                continue
            text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("engineering-principles", text, "%s does not point at engineering-principles" % name)

    def test_skill_names_mentioned_in_skills_exist(self):
        names = set(skill_names())
        token = re.compile(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)+)`")
        stage = {"unit-testing", "dev-testing", "pr-review", "adversarial-review", "defect-analysis",
                 "datafix", "project-setup", "engineering-principles"}
        missing = []
        for path in SKILLS.rglob("*.md"):
            for t in token.findall(path.read_text(encoding="utf-8")):
                if (t.startswith(("feature-", "stack-")) or t in stage) and t not in names:
                    missing.append("%s mentions %s" % (path.relative_to(ROOT), t))
        self.assertEqual(missing, [])

    def test_the_docs_name_real_skills(self):
        names = set(skill_names())
        text = (ROOT / "docs" / "architecture.md").read_text(encoding="utf-8") + (ROOT / "README.md").read_text(encoding="utf-8")
        for t in re.findall(r"`([a-z][a-z0-9-]+)`", text):
            if t.startswith(("feature-", "stack-")) or t in names:
                self.assertIn(t, names, t)

    def test_profile_keys_used_by_skills_exist_in_the_contract(self):
        contract = (SKILLS / "engineering-principles" / "references" / "profile-contract.md").read_text(encoding="utf-8")
        known = set()
        for key in ("capabilities", "policies", "conventions", "paths", "datafix"):
            known.add(key)
        used = set()
        for path in SKILLS.glob("*/SKILL.md"):
            used.update(re.findall(r"`((?:capabilities|policies|conventions|paths)\.[a-z_]+)`", path.read_text(encoding="utf-8")))
        missing = []
        for item in sorted(used):
            leaf = item.split(".", 1)[1]
            if leaf not in contract:
                missing.append(item)
        self.assertEqual(missing, [], "profile keys used by skills but absent from the contract")

    def test_no_skill_exceeds_the_recommended_size(self):
        for name in skill_names():
            lines = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8").count("\n")
            self.assertLess(lines, 500, name)


class RepositoryHygieneTests(unittest.TestCase):
    def test_required_files_exist(self):
        for rel in ("LICENSE", "README.md", "AGENTS.md", ".gitignore", "VERSION", ".github/workflows/ci.yml"):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_gitignore_covers_secrets_and_local_profiles(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for needle in ("*.pem", "*.key", ".env", "mcp.json", ".agentic-sdlc/", "__pycache__/"):
            self.assertIn(needle, text)

    def test_no_placeholder_gitkeep_in_populated_folders(self):
        for folder in (ROOT / "skills", ROOT / "adapters"):
            has_content = any(p.name != ".gitkeep" for p in folder.iterdir())
            if has_content:
                self.assertFalse((folder / ".gitkeep").exists(), "%s still has a .gitkeep" % folder.name)


if __name__ == "__main__":
    unittest.main()
