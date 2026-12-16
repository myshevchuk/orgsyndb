"""Tests of the deployment files: Caddyfile, Compose file, application
Dockerfile, environment example and git ignores (container-deployment:
Web server and Compose file, Application image).
"""

import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parents[2]
DEPLOY = REPO / "deploy"
COMPOSE = DEPLOY / "compose.yaml"
DOCKER = DEPLOY / "docker"
CADDYFILE = DOCKER / "Caddyfile"
WEBAPP_DOCKERFILE = DEPLOY / "webapp" / "Dockerfile"
ENV_EXAMPLE = DEPLOY / "orgsyndb.env.example"


def parse_env(path: Path) -> dict[str, str]:
    """The settings an env file sets, leaving out comments."""
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            found[key.strip()] = value.strip()
    return found


def service_block(name: str) -> str:
    """The text of the service ``name`` in ``deploy/compose.yaml``,
    without its heading."""
    found = re.search(
        rf"(?ms)^  {re.escape(name)}:\n(.*?)(?=^\S|^  \S)",
        COMPOSE.read_text(encoding="utf-8") + "\n",
    )
    assert found is not None, f"compose.yaml has no service {name}"
    return found.group(1)


def words(command: object) -> list[str]:
    if command is None:
        return []
    return [command] if isinstance(command, str) else list(command)


def comment_above(path: Path, key: str) -> str:
    """The comment lines directly above the line setting ``key`` (active
    or commented out) in ``path``."""
    lines = path.read_text(encoding="utf-8").splitlines()
    found = [number for number, line in enumerate(lines)
             if re.match(rf"#?{re.escape(key)}=", line)]
    assert len(found) == 1, f"{key} is not set once in {path.name}: {found}"
    comment = []
    for line in reversed(lines[:found[0]]):
        if not line.startswith("#") or re.match(r"#[A-Z_]+=", line):
            break
        comment.insert(0, line)
    return "\n".join(comment)


def parse_caddyfile(text: str) -> list[tuple[list[str], list | None]]:
    """Parse a Caddyfile into a tree of ``(tokens, children)`` nodes,
    where ``children`` is None for a directive line and a list for a
    braced block."""
    stack: list[list[tuple[list[str], list | None]]] = [[]]
    for raw in text.splitlines():
        line = re.sub(r"(?:^|\s)#.*$", "", raw).strip()
        if not line:
            continue
        if line == "}":
            assert len(stack) > 1, "unmatched closing brace in Caddyfile"
            stack.pop()
            continue
        if line.endswith("{"):
            head = shlex.split(line[:-1].strip())
            children: list[tuple[list[str], list | None]] = []
            stack[-1].append((head, children))
            stack.append(children)
            continue
        stack[-1].append((shlex.split(line), None))
    assert len(stack) == 1, "unclosed brace in Caddyfile"
    return stack[0]


def caddy_block(nodes: list[tuple[list[str], list | None]],
                *head: str) -> list[tuple[list[str], list | None]]:
    """Return the body of the unique Caddyfile block matching HEAD."""
    found = [children for tokens, children in nodes
             if children is not None and tokens == list(head)]
    assert len(found) == 1, f"expected one {head} block, got {found}"
    return found[0]


class CaddyfileTests(unittest.TestCase):
    """Scenario: Caddyfile."""

    def test_caddyfile_forwards_every_path(self) -> None:
        text = CADDYFILE.read_text(encoding="utf-8")
        nodes = parse_caddyfile(text)
        global_block = caddy_block(nodes)
        self.assertIn((["admin", "off"], None), global_block)

        site = caddy_block(nodes, "{$ORGSYNDB_ADDRESS::8080}")
        log_block = caddy_block(site, "log")
        self.assertIn((["output", "{$ORGSYNDB_ACCESS_LOG:discard}"], None),
                      log_block)

        self.assertIn(
            (["reverse_proxy", "{$ORGSYNDB_APP_UPSTREAM:app:8000}"], None),
            site)
        directives = {tokens[0] for tokens, _ in site}
        for absent in ("redir", "handle", "handle_path", "respond"):
            with self.subTest(absent=absent):
                self.assertNotIn(absent, directives)
        self.assertNotIn("strip_prefix", text)
        for removed in ("file_server", "/git", "/pdf"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, text)

    def test_cache_control_defers_unless_already_set(self) -> None:
        """Requirement: Web server and Compose file (`?Cache-Control`
        with `defer` so application headers survive)."""
        site = caddy_block(
            parse_caddyfile(CADDYFILE.read_text(encoding="utf-8")),
            "{$ORGSYNDB_ADDRESS::8080}")
        header_blocks = [
            (tokens, children) for tokens, children in site
            if children is not None and tokens[:1] == ["header"]
        ]
        self.assertEqual(len(header_blocks), 1, header_blocks)
        head, body = header_blocks[0]
        self.assertEqual(head, ["header", "?Cache-Control", "no-cache"])
        self.assertIn((["defer"], None), body)

    def test_caddyfile_adapts(self) -> None:
        if shutil.which("caddy") is None:
            self.skipTest("caddy not found")
        done = subprocess.run(
            ["caddy", "adapt", "--adapter", "caddyfile", "--config",
             str(CADDYFILE)],
            capture_output=True, text=True,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("reverse_proxy", done.stdout)


class DockerDirectoryTests(unittest.TestCase):

    def test_docker_directory_holds_only_the_caddyfile(self) -> None:
        self.assertEqual([p.name for p in DOCKER.iterdir()], ["Caddyfile"])


class ComposeTests(unittest.TestCase):
    """Scenario: Compose file."""

    def test_app_health_check_in_compose_and_at_runtime(self) -> None:
        text = COMPOSE.read_text(encoding="utf-8")
        self.assertIn("app:", text)
        block = service_block("app")
        self.assertRegex(
            block,
            r"(?s)depends_on:\s*\n\s*db:\s*\n\s*condition: service_healthy",
        )
        check = re.search(
            r"(?s)healthcheck:\s*\n\s*test:(.*?)\n\s*interval:", block)
        self.assertIsNotNone(check)
        self.assertIn("8000", check.group(1))
        self.assertRegex(check.group(1), r"create_connection")
        found = re.search(r"\"(import socket;[^\"]*)\"", block)
        self.assertIsNotNone(found, "no Python health check in compose.yaml")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        code = found.group(1).replace("8000", str(port))
        closed = subprocess.run(
            [sys.executable, "-c", code], capture_output=True)
        self.assertNotEqual(closed.returncode, 0)
        with socket.socket() as server:
            server.bind(("127.0.0.1", port))
            server.listen()
            opened = subprocess.run(
                [sys.executable, "-c", code], capture_output=True)
        self.assertEqual(opened.returncode, 0, opened.stderr)

    def test_compose_file(self) -> None:
        if shutil.which("docker") is None:
            self.skipTest("docker not found")
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("ORGSYNDB_", "POSTGRES_"))}
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "deploy"
            shutil.copytree(DEPLOY, target)
            shutil.copy(target / "orgsyndb.env.example",
                        target / "orgsyndb.env")
            done = subprocess.run(
                ["docker", "compose", "config", "--format", "json"],
                cwd=target, env=env, capture_output=True, text=True,
            )
            if done.returncode != 0 and "compose" in done.stderr and (
                    "is not a docker command" in done.stderr):
                self.skipTest("docker compose not found")
            self.assertEqual(done.returncode, 0, done.stderr)
            root = Path(tmp).resolve()
        config = json.loads(done.stdout)
        example = parse_env(ENV_EXAMPLE)
        services = config["services"]
        self.assertEqual(sorted(services), ["app", "backup", "db", "web"])
        self.assertEqual(sorted(config.get("volumes", {})), ["caddy", "db"])

        web = services["web"]
        self.assertRegex(web["image"], r"^caddy:")
        web_vols = {m["target"]: m for m in web["volumes"]}
        self.assertTrue(web_vols["/etc/caddy/Caddyfile"]["read_only"])
        self.assertEqual(web_vols["/data/caddy"]["source"], "caddy")

        db = services["db"]
        self.assertRegex(db["image"], r"^postgres:\S+$")
        self.assertIn("pg_isready", " ".join(db["healthcheck"]["test"]))
        self.assertIn("db", {m.get("source") for m in db["volumes"]
                             if m.get("type") == "volume"})
        for key in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"):
            self.assertEqual(db["environment"][key], example[key])

        app = services["app"]
        self.assertEqual(
            app["depends_on"]["db"]["condition"], "service_healthy")
        self.assertIn("8000", " ".join(app["healthcheck"]["test"]))
        self.assertEqual(Path(app["build"]["context"]).resolve(), root)
        self.assertTrue(
            app["build"]["dockerfile"].endswith("deploy/webapp/Dockerfile"))
        self.assertEqual(app["environment"]["ORGSYNDB_DATABASE_URL"],
                         example["ORGSYNDB_DATABASE_URL"])
        self.assertIn("ORGSYNDB_SECRET_KEY", app["environment"])


class EnvExampleTests(unittest.TestCase):

    def test_env_example_lists_required_settings(self) -> None:
        text = ENV_EXAMPLE.read_text(encoding="utf-8")
        env = parse_env(ENV_EXAMPLE)
        for key in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB",
                    "ORGSYNDB_DATABASE_URL", "ORGSYNDB_SECRET_KEY",
                    "ORGSYNDB_ALLOWED_HOSTS"):
            with self.subTest(key=key):
                self.assertIn(key, env)
        url = urlsplit(env["ORGSYNDB_DATABASE_URL"])
        self.assertEqual(url.scheme, "postgres")
        self.assertEqual(url.username, env["POSTGRES_USER"])
        self.assertEqual(url.password, env["POSTGRES_PASSWORD"])
        self.assertEqual(url.hostname, "db")
        self.assertEqual(url.path, "/" + env["POSTGRES_DB"])
        self.assertRegex(comment_above(ENV_EXAMPLE, "ORGSYNDB_SECRET_KEY"),
                         r"(?i)generat")
        self.assertIn("#ORGSYNDB_DEMO=false", text.splitlines())
        self.assertNotIn("ORGSYNDB_DEMO", env)
        self.assertRegex(text, r"(?m)^#ORGSYNDB_LANGUAGE=")
        self.assertRegex(text, r"(?m)^#ORGSYNDB_ADDRESS=")
        address_comment = comment_above(ENV_EXAMPLE, "ORGSYNDB_ADDRESS")
        self.assertIn("80", address_comment)
        self.assertIn("443", address_comment)
        log_comment = comment_above(ENV_EXAMPLE, "ORGSYNDB_ACCESS_LOG")
        for form in ("discard", "stdout", "file /data/caddy/"):
            with self.subTest(form=form):
                self.assertIn(form, log_comment)

    def test_env_example_names_the_https_settings(self) -> None:
        """Scenario: HTTPS settings in the example."""
        lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
        for line in ("#ORGSYNDB_SECURE_COOKIES=",
                     "#ORGSYNDB_CSRF_TRUSTED_ORIGINS="):
            with self.subTest(line=line):
                self.assertIn(line, lines)
        self.assertIn("secure", comment_above(ENV_EXAMPLE,
                                              "ORGSYNDB_ADDRESS"))
        self.assertIn("https://", comment_above(
            ENV_EXAMPLE, "ORGSYNDB_CSRF_TRUSTED_ORIGINS"))

    def test_env_example_omits_removed_settings(self) -> None:
        text = ENV_EXAMPLE.read_text(encoding="utf-8")
        for removed in ("ORGSYNDB_BUILDER_TOKEN", "ORGSYNDB_WAKE_URL",
                        "ORGSYNDB_INDEX", "index.json", "FORGE_DB",
                        "ORGSYNDB_OIDC", "ORGSYNDB_FORGE"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, text)

    def test_git_ignores_local_deployment_files(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git not found")
        for path in ("deploy/orgsyndb.env", "deploy/backups/lab-x.dump",
                     "deploy/backups/anything"):
            with self.subTest(path=path):
                done = subprocess.run(
                    ["git", "-C", str(REPO), "check-ignore", "-q", path])
                self.assertEqual(
                    done.returncode, 0, f"{path} is not ignored")
        done = subprocess.run(
            ["git", "-C", str(REPO), "check-ignore", "-q",
             "deploy/orgsyndb.env.example"])
        self.assertEqual(done.returncode, 1)


class DockerfileTests(unittest.TestCase):
    """Scenario: Image inputs."""

    def test_application_dockerfile(self) -> None:
        self.assertTrue(WEBAPP_DOCKERFILE.is_file(),
                        "deploy/webapp/Dockerfile does not exist")
        text = WEBAPP_DOCKERFILE.read_text(encoding="utf-8")
        for needle in ("FROM fedora:", "uv sync --frozen --no-dev",
                       "collectstatic", "migrate", "demo_data --if-empty",
                       "gunicorn", "USER orgsyndb", "orgsyndb.wsgi",
                       "0.0.0.0:8000", "EXPOSE 8000"):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        self.assertNotIn("site/", text)
        self.assertNotIn("ORGSYNDB_INDEX", text)
        self.assertNotIn("index.json", text)
        self.assertRegex(text, r"(?:--uid[= ]|-u\s*)1000\b")
        self.assertRegex(text, r"(?m)^COPY pyproject\.toml uv\.lock \./$")
        self.assertRegex(text, r"(?m)^COPY src/ \./$")
        command = text[text.rindex("CMD"):]
        self.assertLess(command.index("migrate"), command.index("demo_data"))
        self.assertLess(
            command.index("demo_data"), command.index("gunicorn"))
        ignore = (WEBAPP_DOCKERFILE.parent
                  / "Dockerfile.dockerignore").read_text(encoding="utf-8")
        self.assertNotIn("site/", ignore)

    def test_the_image_takes_the_application_alone(self) -> None:
        """Scenario: Image inputs (the ignore file's allowlist)."""
        lines = [line.strip() for line in (
            WEBAPP_DOCKERFILE.parent / "Dockerfile.dockerignore"
        ).read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]
        self.assertEqual(lines[0], "*")
        admitted = {line[1:].rstrip("/") for line in lines
                    if line.startswith("!")}
        self.assertEqual(admitted, {"pyproject.toml", "uv.lock", "src"})
        self.assertIn("src/tests/", lines)
        last_admitted = max(i for i, line in enumerate(lines)
                            if line.startswith("!"))
        for cache in ("**/__pycache__/", "**/.pytest_cache/",
                      "**/.ruff_cache/"):
            with self.subTest(cache=cache):
                self.assertIn(cache, lines[last_admitted:])
