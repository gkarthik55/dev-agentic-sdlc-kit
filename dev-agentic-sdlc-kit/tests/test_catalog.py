import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import kit_catalog as kc  # noqa: E402

SPRING_POM = """<project>
  <parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.2.1</version></parent>
  <properties><java.version>17</java.version></properties>
  <dependencies>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
    <dependency><groupId>org.springframework.kafka</groupId><artifactId>spring-kafka</artifactId></dependency>
    <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId></dependency>
    <dependency><groupId>com.oracle.database.jdbc</groupId><artifactId>ojdbc11</artifactId></dependency>
    <dependency><groupId>software.amazon.awssdk</groupId><artifactId>s3</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-test</artifactId></dependency>
    <dependency><groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId></dependency>
    <dependency><groupId>org.mockito</groupId><artifactId>mockito-core</artifactId></dependency>
  </dependencies>
</project>
"""

ANGULAR_PKG = json.dumps({
    "name": "web", "dependencies": {"@angular/core": "^17.0.0", "rxjs": "~7.8.0"},
    "devDependencies": {"typescript": "~5.2.0", "jasmine-core": "~5.1.0", "karma": "~6.4.0"},
})


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.catalog = kc.load_catalog()
        # The shipped catalog maps no technology to a stack skill. This copy maps a few, so that
        # the mapping logic is still tested.
        self.skilled = copy.deepcopy(self.catalog)
        for tech in self.skilled["technologies"]:
            if tech["id"] in ("java", "spring", "spring-boot", "maven", "gradle", "junit", "mockito"):
                tech["skill"] = "java-spring"
            elif tech["id"] in ("sql", "postgresql", "oracle"):
                tech["skill"] = "databases"

    def write(self, rel, text="", base=None):
        path = (base or self.dir) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def ids(self, root=None):
        return {d.id for d in kc.detect(root or self.dir, self.catalog)}


class CatalogTests(Base):
    def test_shipped_catalog_is_valid(self):
        self.assertGreater(len(self.catalog["technologies"]), 30)

    def test_every_referenced_stack_skill_exists(self):
        for tech in self.catalog["technologies"]:
            skill = tech.get("skill")
            if skill:
                self.assertTrue((ROOT / "skills" / ("stack-" + skill) / "SKILL.md").is_file(),
                                "technology %s names stack skill %s, which does not exist" % (tech["id"], skill))

    def test_every_preset_technology_exists(self):
        ids = {t["id"] for t in self.catalog["technologies"]}
        for name, preset in self.catalog["presets"].items():
            self.assertTrue(set(preset["technologies"]) <= ids, name)

    def test_default_preset_is_the_documented_stack(self):
        ids = set(self.catalog["presets"]["default"]["technologies"])
        expected = {"java", "spring", "spring-boot", "microservices", "kafka", "sql", "postgresql", "oracle",
                    "aws", "javascript", "angular", "html", "css", "maven", "gradle", "junit", "mockito"}
        self.assertEqual(ids, expected)

    def test_the_shipped_catalog_names_no_stack_skill(self):
        # The kit ships no stack skills. A technology's "skill" field is a hook for ones you write.
        self.assertEqual([t["id"] for t in self.catalog["technologies"] if t.get("skill")], [])
        default = self.catalog["presets"]["default"]["technologies"]
        self.assertEqual(kc.stack_skills(self.catalog, default), [])
        self.assertEqual(kc.technologies_without_skill(self.catalog, default), kc.order_like_catalog(self.catalog, default))

    def test_no_personal_or_company_data_in_catalog(self):
        text = (kc.CATALOG_PATH).read_text(encoding="utf-8").lower()
        import re
        for word in ("/home/", "/users/", "c:\\", "password", "token", "secret"):
            self.assertNotIn(word, text)
        # Scoped npm packages such as @angular/core are fine. An email address is not.
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text))

    def test_every_regex_compiles(self):
        # validate_catalog compiles them. Do it again explicitly, with the flags detection uses.
        import re
        for tech in self.catalog["technologies"]:
            for rule in tech.get("detect", []):
                if "contains" in rule:
                    re.compile(rule["contains"], re.I | re.M)


class CatalogValidationTests(Base):
    def valid(self):
        return {
            "categories": [{"id": "c", "label": "C"}],
            "presets": {"default": {"technologies": ["a"]}},
            "technologies": [{"id": "a", "label": "A", "category": "c", "skill": None, "detect": []}],
        }

    def check_bad(self, mutate, fragment):
        data = self.valid()
        mutate(data)
        with self.assertRaises(kc.CatalogError) as ctx:
            kc.validate_catalog(data)
        self.assertIn(fragment, str(ctx.exception))

    def test_valid_minimal_catalog_passes(self):
        kc.validate_catalog(self.valid())

    def test_not_an_object(self):
        with self.assertRaises(kc.CatalogError):
            kc.validate_catalog([])

    def test_missing_section(self):
        self.check_bad(lambda d: d.pop("presets"), "no 'presets'")

    def test_duplicate_id(self):
        self.check_bad(lambda d: d["technologies"].append(dict(d["technologies"][0], label="B")), "duplicate technology id")

    def test_duplicate_label(self):
        self.check_bad(lambda d: d["technologies"].append({"id": "b", "label": "a", "category": "c"}), "duplicate technology label")

    def test_bad_id(self):
        self.check_bad(lambda d: d["technologies"][0].update(id="Bad Id"), "must be lowercase")

    def test_unknown_category(self):
        self.check_bad(lambda d: d["technologies"][0].update(category="zzz"), "unknown category")

    def test_bad_skill_name(self):
        self.check_bad(lambda d: d["technologies"][0].update(skill="Bad Skill"), "invalid skill name")

    def test_rule_without_file(self):
        self.check_bad(lambda d: d["technologies"][0].update(detect=[{"contains": "x"}]), "without 'file'")

    def test_bad_regex(self):
        self.check_bad(lambda d: d["technologies"][0].update(detect=[{"file": "x", "contains": "("}]), "invalid 'contains'")

    def test_implies_unknown(self):
        self.check_bad(lambda d: d["technologies"][0].update(implies=["ghost"]), "unknown technology")

    def test_preset_unknown(self):
        self.check_bad(lambda d: d["presets"]["default"].update(technologies=["ghost"]), "unknown technology")

    def test_missing_file(self):
        with self.assertRaises(kc.CatalogError):
            kc.load_catalog(self.dir / "nope.json")

    def test_invalid_json(self):
        path = self.write("bad.json", "{not json")
        with self.assertRaises(kc.CatalogError):
            kc.load_catalog(path)


class NameParsingTests(Base):
    def test_ids_labels_and_aliases(self):
        ids, others, skills = kc.parse_names(self.catalog, "java, Spring Boot, postgres, k8s, Apache Kafka")
        self.assertEqual(ids, ["java", "spring-boot", "postgresql", "kubernetes", "kafka"])
        self.assertEqual((others, skills), ([], []))

    def test_unknown_names_are_kept_as_free_text(self):
        ids, others, _ = kc.parse_names(self.catalog, "java; SuperDB 9, Rust-ish tool")
        self.assertEqual(ids, ["java"])
        self.assertEqual(others, ["SuperDB 9", "Rust-ish tool"])

    def test_stack_skill_can_be_named_directly(self):
        _, _, skills = kc.parse_names(self.catalog, "stack-acme-internal, java")
        self.assertEqual(skills, ["acme-internal"])

    def test_duplicates_and_blank_entries_are_ignored(self):
        ids, others, _ = kc.parse_names(self.catalog, "java,, JAVA , Java")
        self.assertEqual(ids, ["java"])

    def test_dangerous_characters_are_removed_from_free_text(self):
        _, others, _ = kc.parse_names(self.catalog, "x<script>alert(1)</script>$(rm -rf /)")
        for name in others:
            for ch in "<>$();`\\":
                self.assertNotIn(ch, name)

    def test_long_names_are_cut(self):
        _, others, _ = kc.parse_names(self.catalog, "a" * 500)
        self.assertLessEqual(len(others[0]), 60)

    def test_empty_input(self):
        self.assertEqual(kc.parse_names(self.catalog, ""), ([], [], []))


class ImpliedTests(Base):
    def test_spring_boot_implies_spring_and_java(self):
        ids, by = kc.with_implied(self.catalog, ["spring-boot"])
        self.assertEqual(ids, ["java", "spring", "spring-boot"])
        self.assertEqual(by["spring"], "spring-boot")

    def test_angular_implies_the_web_basics(self):
        ids, _ = kc.with_implied(self.catalog, ["angular"])
        self.assertTrue({"typescript", "javascript", "html", "css", "angular"} <= set(ids))

    def test_database_implies_sql(self):
        ids, _ = kc.with_implied(self.catalog, ["oracle"])
        self.assertIn("sql", ids)

    def test_explicit_choices_are_not_marked_implied(self):
        _, by = kc.with_implied(self.catalog, ["java", "spring-boot"])
        self.assertNotIn("java", by)

    def test_order_is_stable(self):
        a, _ = kc.with_implied(self.catalog, ["kafka", "java"])
        b, _ = kc.with_implied(self.catalog, ["java", "kafka"])
        self.assertEqual(a, b)

    def test_skills_are_unique_and_ordered(self):
        self.assertEqual(kc.stack_skills(self.skilled, ["maven", "java", "spring", "junit"]), ["java-spring"])
        self.assertEqual(kc.stack_skills(self.skilled, ["oracle", "java", "sql"]), ["java-spring", "databases"])

    def test_technologies_without_a_skill(self):
        self.assertEqual(kc.technologies_without_skill(self.skilled, ["java", "python", "rust"]), ["python", "rust"])


class DetectionTests(Base):
    def test_spring_boot_maven_project(self):
        self.write("pom.xml", SPRING_POM)
        self.write("src/main/java/demo/App.java", "class App {}")
        self.write("src/main/resources/application.yml", "spring:\n  kafka:\n    bootstrap-servers: localhost:9092\n")
        found = self.ids()
        for expected in ("java", "spring", "spring-boot", "kafka", "postgresql", "oracle", "sql", "aws", "maven", "junit", "mockito"):
            self.assertIn(expected, found, expected)
        self.assertNotIn("gradle", found)
        self.assertNotIn("angular", found)

    def test_evidence_names_the_file(self):
        self.write("pom.xml", SPRING_POM)
        by_id = {d.id: d for d in kc.detect(self.dir, self.catalog)}
        self.assertEqual(by_id["kafka"].evidence, "pom.xml")
        self.assertFalse(by_id["kafka"].implied)

    def test_implied_items_are_marked(self):
        self.write("pom.xml", SPRING_POM)
        by_id = {d.id: d for d in kc.detect(self.dir, self.catalog)}
        self.assertTrue(by_id["sql"].implied or by_id["sql"].evidence)

    def test_gradle_kotlin_dsl_project(self):
        self.write("build.gradle.kts", 'plugins { id("org.springframework.boot") version "3.2.0"; kotlin("jvm") }\n'
                                       'dependencies { implementation("org.springframework.kafka:spring-kafka") }\n')
        self.write("settings.gradle.kts", 'rootProject.name = "x"')
        found = self.ids()
        for expected in ("gradle", "spring-boot", "kafka", "kotlin", "java"):
            self.assertIn(expected, found, expected)
        self.assertNotIn("maven", found)

    def test_angular_project(self):
        self.write("package.json", ANGULAR_PKG)
        self.write("angular.json", "{}")
        self.write("src/app/app.component.html", "<h1>x</h1>")
        self.write("src/styles.scss", "body{}")
        found = self.ids()
        for expected in ("angular", "typescript", "javascript", "html", "css", "npm", "jasmine"):
            self.assertIn(expected, found, expected)

    def test_monorepo_with_nested_modules(self):
        self.write("services/orders/pom.xml", SPRING_POM)
        self.write("web/package.json", ANGULAR_PKG)
        found = self.ids()
        self.assertTrue({"spring-boot", "angular", "kafka"} <= found)

    def test_python_project_maps_only_the_technologies_that_have_a_skill(self):
        self.write("requirements.txt", "django==5.0\npsycopg2-binary\npytest\n")
        found = self.ids()
        self.assertTrue({"python", "postgresql", "pytest"} <= found)
        self.assertEqual(kc.stack_skills(self.skilled, found), ["databases"])

    def test_aws_by_terraform_and_cdk(self):
        self.write("infra/main.tf", 'provider "aws" { region = "us-east-1" }')
        self.assertIn("aws", self.ids())
        self.assertIn("terraform", self.ids())

    def test_aws_by_cloudformation_template(self):
        self.write("template.yaml", "AWSTemplateFormatVersion: '2010-09-09'\nResources: {}\n")
        self.assertIn("aws", self.ids())

    def test_docker_compose_kafka_and_postgres(self):
        self.write("docker-compose.yml", "services:\n  kafka:\n    image: confluentinc/cp-kafka\n  db:\n    image: postgres:16\n")
        found = self.ids()
        self.assertTrue({"kafka", "postgresql", "docker", "microservices"} <= found)

    def test_microservices_is_marked_weak(self):
        self.write("pom.xml", "<dependency>spring-cloud-starter-gateway</dependency>")
        by_id = {d.id: d for d in kc.detect(self.dir, self.catalog)}
        self.assertTrue(by_id["microservices"].weak)

    def test_empty_folder_detects_nothing(self):
        self.assertEqual(kc.detect(self.dir, self.catalog), [])

    def test_generated_folders_are_ignored(self):
        self.write("node_modules/some/package.json", ANGULAR_PKG)
        self.write("target/classes/pom.xml", SPRING_POM)
        self.write(".git/config", "")
        self.assertEqual(self.ids(), set())

    def test_setup_and_skill_folders_are_ignored(self):
        self.write(".claude/skills/x/pom.xml", SPRING_POM)
        self.write(".agentic-sdlc/profile.yaml", "kafka")
        self.assertEqual(self.ids(), set())

    def test_depth_is_limited(self):
        self.write("a/b/c/d/e/f/g/pom.xml", SPRING_POM)
        self.assertEqual(self.ids(), set())

    def test_file_count_is_limited(self):
        for i in range(30):
            self.write("many/f%02d.txt" % i, "")
        inv = kc.scan_files(self.dir, max_files=10)
        self.assertTrue(inv.truncated)
        self.assertEqual(len(inv.files), 10)

    def test_symlinks_are_not_followed_or_read(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        outside = Path(holder.name)
        (outside / "pom.xml").write_text(SPRING_POM, encoding="utf-8")
        try:
            os.symlink(str(outside), str(self.dir / "linked-dir"))
            os.symlink(str(outside / "pom.xml"), str(self.dir / "pom.xml"))
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available here")
        self.assertEqual(self.ids(), set())

    def test_symlink_loop_does_not_hang(self):
        try:
            os.symlink(str(self.dir), str(self.dir / "loop"))
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available here")
        self.write("pom.xml", "<project/>")
        kc.detect(self.dir, self.catalog)

    def test_huge_files_are_read_only_partially(self):
        self.write("pom.xml", "x" * (kc.MAX_READ_BYTES + 10) + "spring-kafka")
        self.assertNotIn("kafka", self.ids())

    def test_binary_content_does_not_crash(self):
        (self.dir / "pom.xml").write_bytes(b"\xff\xfe\x00spring-kafka\x00\x80")
        kc.detect(self.dir, self.catalog)

    def test_detection_does_not_modify_the_project(self):
        self.write("pom.xml", SPRING_POM)
        before = sorted((str(p), p.stat().st_mtime_ns) for p in self.dir.rglob("*"))
        kc.detect(self.dir, self.catalog)
        kc.suggest(self.dir, ["maven"])
        self.assertEqual(sorted((str(p), p.stat().st_mtime_ns) for p in self.dir.rglob("*")), before)

    def test_case_insensitive_file_names(self):
        self.write("POM.XML", SPRING_POM)
        self.assertIn("spring-boot", self.ids())


class SuggestionTests(Base):
    def test_maven_wrapper(self):
        self.write("pom.xml", SPRING_POM)
        self.write("mvnw", "")
        s = kc.suggest(self.dir, ["spring-boot", "maven"])
        self.assertEqual(s.build, "./mvnw -B -DskipTests package")
        self.assertEqual(s.test, "./mvnw -B test")
        self.assertEqual(s.run, "./mvnw spring-boot:run")
        self.assertEqual(s.language_level, "17")

    def test_maven_without_wrapper(self):
        self.write("pom.xml", "<project/>")
        self.assertEqual(kc.suggest(self.dir, ["maven"]).build, "mvn -B -DskipTests package")

    def test_gradle_wrapper_and_level(self):
        self.write("build.gradle", "java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }")
        self.write("gradlew", "")
        s = kc.suggest(self.dir, ["gradle", "spring-boot"])
        self.assertEqual((s.build, s.test, s.run), ("./gradlew build -x test", "./gradlew test", "./gradlew bootRun"))
        self.assertEqual(s.language_level, "21")

    def test_old_java_level_is_normalized(self):
        self.write("pom.xml", "<properties><maven.compiler.source>1.8</maven.compiler.source></properties>")
        self.assertEqual(kc.suggest(self.dir, ["maven"]).language_level, "8")

    def test_gradle_source_compatibility(self):
        self.write("build.gradle", "sourceCompatibility = JavaVersion.VERSION_11")
        self.assertEqual(kc.suggest(self.dir, ["gradle"]).language_level, "11")

    def test_npm_project(self):
        self.write("package.json", ANGULAR_PKG)
        s = kc.suggest(self.dir, ["angular"])
        self.assertEqual((s.build, s.test, s.run), ("npm run build", "npm test", "npm start"))

    def test_mixed_project_adds_a_note(self):
        self.write("pom.xml", "<project/>")
        self.write("package.json", "{}")
        self.assertTrue(kc.suggest(self.dir, ["maven"]).notes)

    def test_both_maven_and_gradle_prefers_maven_with_a_note(self):
        self.write("pom.xml", "<project/>")
        self.write("build.gradle", "")
        s = kc.suggest(self.dir, ["maven", "gradle"])
        self.assertTrue(s.build.startswith("mvn"))
        self.assertTrue(any("Both Maven and Gradle" in n for n in s.notes))

    def test_nothing_known_gives_no_commands(self):
        s = kc.suggest(self.dir, ["python"])
        self.assertEqual((s.build, s.test, s.run, s.language_level), (None, None, None, None))

    def test_unreadable_project_folder(self):
        s = kc.suggest(self.dir / "missing", ["maven"])
        self.assertIsNone(s.language_level)

    def test_normalize_rejects_nonsense(self):
        for raw in ("", "abc", "0", "1000"):
            self.assertIsNone(kc.normalize_java_level(raw), raw)


if __name__ == "__main__":
    unittest.main()
