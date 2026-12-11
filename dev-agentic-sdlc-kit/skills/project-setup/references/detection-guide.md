# Detecting the Stack

Detection is a hint. Show every result to the user and let them correct it.

## Rules

1. **Read files only.** Do not run Maven, Gradle, npm, the project's code or any command that downloads or installs. Listing folders and reading text files is enough.
2. **Stay inside the project folder.** Do not follow symbolic links out of it.
3. **Skip generated and third-party folders:** `.git`, `node_modules`, `target`, `build`, `dist`, `out`, `bin`, `obj`, `.gradle`, `.idea`, `.vscode`, `.angular`, `venv`, `vendor`, `.terraform`, and the folders other AI tools use for skills.
4. **Look shallow.** Check the project root, then at most two or three levels down for multi-module and multi-folder projects. Stop after a few thousand files.
5. **Read only small marker files.** Build files, dependency lists, framework configuration. Do not open `.env` files, key files, credentials files or database dumps. If you meet one, do not read it.
6. **Say what you saw.** For each technology, name the file that showed it.
7. **Say what you did not see.** A project folder may hold only part of the system. Missing evidence is not evidence of absence.

## Marker files

`assets/stacks.json` has the full rules. Each technology lists file name patterns and, optionally, text to look for in the file. Typical evidence:

| Evidence | Suggests |
|---|---|
| `pom.xml`, `mvnw` | Maven, and Java |
| `build.gradle`, `build.gradle.kts`, `settings.gradle`, `gradlew` | Gradle, and Java or Kotlin |
| `spring-boot` in a build file | Spring Boot (which implies Spring and Java) |
| `spring-kafka`, `kafka-clients` in a build file | Apache Kafka |
| `postgresql`, `ojdbc` in a build file or `spring.datasource` URL prefixes (`jdbc:postgresql:`, `jdbc:oracle:`) in configuration | PostgreSQL, Oracle Database (and SQL) |
| `software.amazon.awssdk`, `aws-sdk` or `@aws-sdk/` dependencies, `.tf` files with `provider "aws"` | AWS |
| `angular.json`, `@angular/core` in `package.json` | Angular (which implies TypeScript, JavaScript, HTML and CSS) |
| `package.json` | npm and JavaScript |
| `*.ts`, `*.html`, `*.css`, `*.scss` files | TypeScript, HTML, CSS (weak hints) |
| `junit`, `mockito` in a build file | JUnit, Mockito |
| `Dockerfile`, `docker-compose.yml` | Docker |
| Several service folders, each with its own build file | Possibly microservices (a weak hint). Ask. |

A **weak hint** means the evidence is common and does not prove the choice. Show it, but do not select it without the user's agreement.

## Implied technologies

Some technologies need others. Spring Boot needs Spring and Java. Angular needs TypeScript, JavaScript, HTML and CSS. A database such as PostgreSQL implies SQL. Add the implied ones and tell the user which technology needed them.

## Suggesting commands and the language level

Read the project root only.

| Found | Suggest |
|---|---|
| `mvnw` or `pom.xml` | `./mvnw` (or `mvn`) with `-B -DskipTests package` to build and `-B test` to test. Add `spring-boot:run` to run a Spring Boot project. |
| `gradlew` or `build.gradle*` | `./gradlew` (or `gradle`) with `build -x test`, `test` and `bootRun` for Spring Boot. |
| `package.json` only | `npm run build`, `npm test`, `npm start`. Read the `scripts` section to confirm they exist. |
| Maven and Gradle files together | Ask which one is in charge. |
| `package.json` next to a Java build | The suggestion covers the Java build only. Say that the frontend needs its own commands. |

The Java level comes from `<java.version>`, `<maven.compiler.release>`, `<maven.compiler.source>`, `JavaLanguageVersion.of(n)` or `sourceCompatibility`. Normalize `1.8` to `8`.

Show each suggested command to the user and let them change it. A project may need a different command. Never run one to test it.

## When detection finds nothing

Say so. Offer the default stack or a custom list. Do not guess from the folder name.
