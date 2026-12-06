"""Static checks of the Django application's place in the repository
(web-app: Application project, Settings from the environment). They need
neither Django nor a database, but for the collection check of the
browser marker, which runs the application's pytest through uv.
"""

import ast
import os
import re
import shutil
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WEBAPP = REPO / "webapp"
FIVE = {"django", "django-simple-history", "psycopg", "gunicorn",
        "whitenoise"}


def requirement_names(requirements: list) -> set[str]:
    names = set()
    for requirement in requirements:
        if isinstance(requirement, str):
            match = re.match(r"[A-Za-z0-9][A-Za-z0-9_.-]*", requirement)
            if match:
                names.add(match.group(0).lower().replace("_", "-"))
    return names


def pyproject() -> dict:
    path = WEBAPP / "pyproject.toml"
    assert path.is_file(), "webapp/pyproject.toml does not exist"
    return tomllib.loads(path.read_text(encoding="utf-8"))


class ProjectFileTests(unittest.TestCase):

    def test_project_file(self) -> None:
        """Scenario: Project file."""
        project = pyproject()["project"]
        self.assertTrue(project.get("requires-python"))
        self.assertLessEqual(FIVE, requirement_names(
            project["dependencies"]))

    def test_tests_are_development_dependencies(self) -> None:
        data = pyproject()
        development: set[str] = set()
        for group in data.get("dependency-groups", {}).values():
            development |= requirement_names(group)
        for group in data["project"].get(
                "optional-dependencies", {}).values():
            development |= requirement_names(group)
        development |= requirement_names(
            data.get("tool", {}).get("uv", {}).get("dev-dependencies", []))
        self.assertLessEqual({"pytest", "pytest-django"}, development)
        runtime = requirement_names(data["project"]["dependencies"])
        self.assertFalse({"pytest", "pytest-django"} & runtime)

    def test_lock_file_names_the_dependencies(self) -> None:
        path = WEBAPP / "uv.lock"
        self.assertTrue(path.is_file(), "webapp/uv.lock does not exist")
        names = set(re.findall(r'(?m)^name = "([^"]+)"',
                               path.read_text(encoding="utf-8")))
        self.assertLessEqual(FIVE | {"pytest", "pytest-django"}, names)

    def test_packages(self) -> None:
        self.assertTrue((WEBAPP / "manage.py").is_file())
        for package in ("orgsyndb_web", "accounts", "tasks"):
            with self.subTest(package=package):
                self.assertTrue(
                    (WEBAPP / package / "__init__.py").is_file())
        for module in ("settings.py", "urls.py", "wsgi.py", "config.py"):
            with self.subTest(module=module):
                self.assertTrue(
                    (WEBAPP / "orgsyndb_web" / module).is_file())
        self.assertFalse((WEBAPP / "orgsyndb_web" / "index.py").exists(),
                         "the collection index module is removed")
        self.assertTrue((WEBAPP / "tests" / "__init__.py").is_file())


class RootSuiteTests(unittest.TestCase):

    def test_root_suite_leaves_the_application_out(self) -> None:
        """Scenario: Root suite leaves the application out."""
        env = {k: v for k, v in os.environ.items()
               if k not in ("PYTEST_ADDOPTS", "PYTEST_CURRENT_TEST")}
        done = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q",
             "-p", "no:cacheprovider"],
            cwd=REPO, env=env, capture_output=True, text=True,
            timeout=300)
        lines = done.stdout.splitlines() + done.stderr.splitlines()
        collected = [line for line in done.stdout.splitlines()
                     if "::" in line]
        self.assertTrue(collected, done.stdout + done.stderr)
        self.assertTrue(all(line.startswith("tests/")
                            for line in collected), collected[:5])
        self.assertFalse([line for line in lines if "webapp/" in line],
                         "\n".join(lines[-20:]))

    @unittest.skipUnless(shutil.which("uv") and (WEBAPP / ".venv").is_dir(),
                         "application collection needs uv and a synced "
                         "webapp/.venv")
    def test_browser_tests_run_on_request(self) -> None:
        """Scenario: Browser tests run on request."""
        env = {k: v for k, v in os.environ.items()
               if k not in ("PYTEST_ADDOPTS", "PYTEST_CURRENT_TEST")}
        collections = []
        for flags in ([], ["-m", "browser"]):
            done = subprocess.run(
                ["uv", "run", "--no-sync", "pytest", "-p", "no:cacheprovider",
                 "--collect-only", "-q", *flags],
                cwd=WEBAPP, env=env, capture_output=True, text=True,
                check=False, timeout=300)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            collections.append({
                line for line in done.stdout.splitlines()
                if line.startswith("tests/") and "::" in line})
        default, browser = collections
        self.assertTrue(default)
        self.assertTrue(browser)
        self.assertFalse(default & browser, sorted(default & browser))

    def test_the_program_does_not_import_the_application(self) -> None:
        forbidden = {"webapp", "orgsyndb_web", "accounts", "tasks",
                     "django"}
        sources = [p for p in (REPO / "tools").rglob("*")
                   if p.is_file() and (p.suffix == ".py"
                                       or p.name == "orgsyndb")]
        self.assertTrue(sources)
        for path in sources:
            with self.subTest(path=path.relative_to(REPO).as_posix()):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                modules = set()
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        modules |= {a.name.split(".")[0]
                                    for a in node.names}
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        modules.add(node.module.split(".")[0])
                self.assertFalse(modules & forbidden)


if __name__ == "__main__":
    unittest.main()
