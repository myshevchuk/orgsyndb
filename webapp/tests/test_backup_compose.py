"""Tests of the backup and restore services in ``deploy/compose.yaml``
(container-deployment: Web server and Compose file, Backups).

The ``docker compose config`` tests skip without Docker.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from .test_deploy import COMPOSE, DEPLOY, parse_env, service_block

SETTINGS = "/opt/orgsyndb/orgsyndb.env"
MOUNT = re.compile(
    r"(?m)^      - ([^\s:]+):(/[^\s:]*)(?::(ro|rw))?\s*(?:#.*)?$")


def mounts(name: str) -> dict[str, tuple[str, str]]:
    """The volumes of the service ``name`` in ``compose.yaml`` as
    ``{target: (source, mode)}``, mode being ``ro`` or ``rw``."""
    return {target: (source, mode or "rw")
            for source, target, mode in MOUNT.findall(service_block(name))}


def command_words(name: str, key: str) -> list[str]:
    """The words of the service ``name``'s ``entrypoint`` or
    ``command``, given as a list or string."""
    block = service_block(name)
    flow = re.search(rf"(?ms)^    {key}:\s*(\[.*?\])", block)
    if flow:
        return [a or b for a, b in re.findall(
            r"\"([^\"]*)\"|'([^']*)'", flow.group(1))]
    listed = re.search(rf"(?m)^    {key}:\s*\n((?:      - .*\n)+)", block)
    if listed:
        return [line.strip()[2:].strip("\"'")
                for line in listed.group(1).splitlines()]
    plain = re.search(rf"(?m)^    {key}:\s*(\S.*)$", block)
    return plain.group(1).strip("\"'").split() if plain else []


class ComposeTextTests(unittest.TestCase):
    """Scenario: Compose file (read without Docker)."""

    def test_only_db_and_caddy_volumes_are_declared(self) -> None:
        text = COMPOSE.read_text(encoding="utf-8")
        for removed in ("forge:", "forge-db:", "builder:", "forge-control:",
                        "pushes:"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, text)
        vols = re.search(r"(?ms)^volumes:\n(.*)$", text)
        self.assertIsNotNone(vols)
        declared = re.findall(r"(?m)^  ([A-Za-z0-9_-]+):", vols.group(1))
        self.assertEqual(sorted(declared), ["caddy", "db"])

    def script_dir(self, name: str) -> str:
        """The mounted directory holding ``orgsyndb-backup`` for the
        service ``name``."""
        entry = command_words(name, "entrypoint")
        scripts = [w for w in entry if w.endswith("/orgsyndb-backup")]
        self.assertEqual(len(scripts), 1, entry)
        return str(Path(scripts[0]).parent)

    def test_backup_mounts_script_directory_and_settings(self) -> None:
        """Requirement: Web server and Compose file (`backup` script,
        `deploy/backups/` at `/backups` and `orgsyndb.env` read-only at
        `/opt/orgsyndb/orgsyndb.env`)."""
        found = mounts("backup")
        self.assertEqual(found.get(SETTINGS), ("./orgsyndb.env", "ro"), found)
        self.assertEqual(found.get("/backups"), ("./backups", "rw"), found)
        self.assertEqual(
            found.get(self.script_dir("backup")), ("./backup", "ro"), found)

    def test_restore_is_in_profile_restore_waiting_for_db(self) -> None:
        """Requirement: Web server and Compose file (`restore` only in
        profile `restore`, running `orgsyndb-backup restore`, starting
        once `db` is healthy)."""
        block = service_block("restore")
        profiles = re.search(r"(?m)^    profiles:(.*(?:\n      - .*)*)",
                             block)
        self.assertIsNotNone(profiles, "restore has no profiles")
        self.assertIn("restore", profiles.group(1))
        self.assertRegex(block, r"(?m)^    image: postgres:\S+$")
        script_dir = self.script_dir("restore")
        self.assertEqual(command_words("restore", "command")[-1:],
                         ["restore"])
        self.assertRegex(block, r"(?m)^    env_file: orgsyndb\.env$")
        self.assertRegex(
            block, r"(?s)depends_on:.*db:\s*\n\s*condition: service_healthy")
        found = mounts("restore")
        self.assertEqual(found.get("/backups"), ("./backups", "ro"), found)
        self.assertEqual(found.get(script_dir), ("./backup", "ro"), found)


class ComposeConfigTests(unittest.TestCase):
    """Scenario: Compose file (`docker compose config`)."""

    def config(self, *profiles: str) -> dict:
        if shutil.which("docker") is None:
            self.skipTest("docker not found")
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("ORGSYNDB_", "POSTGRES_"))}
        flags = [word for name in profiles
                 for word in ("--profile", name)]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "deploy"
            shutil.copytree(DEPLOY, target)
            shutil.copy(target / "orgsyndb.env.example",
                        target / "orgsyndb.env")
            done = subprocess.run(
                ["docker", "compose", *flags, "config", "--format", "json"],
                cwd=target, env=env, capture_output=True, text=True,
            )
        if done.returncode != 0 and "is not a docker command" in done.stderr:
            self.skipTest("docker compose not found")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def volumes(self, config: dict, name: str) -> dict[str, dict]:
        return {m["target"]: m
                for m in config["services"][name].get("volumes", [])}

    def test_restore_only_belongs_to_its_profile(self) -> None:
        self.assertEqual(sorted(self.config()["services"]),
                         ["app", "backup", "db", "web"])
        self.assertIn("restore", self.config("restore")["services"])
        self.assertEqual(sorted(self.config().get("volumes", {})),
                         ["caddy", "db"])

    def test_backup_and_restore_services(self) -> None:
        config = self.config("restore")
        services = config["services"]
        example = parse_env(DEPLOY / "orgsyndb.env.example")
        backup = services["backup"]
        self.assertEqual(backup["image"], services["db"]["image"])
        for key in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"):
            self.assertEqual(backup["environment"][key], example[key])
        backup_vols = self.volumes(config, "backup")
        self.assertEqual(backup_vols["/backups"]["type"], "bind")
        self.assertFalse(backup_vols["/backups"].get("read_only"))
        backup_script_dir = str(Path(backup["entrypoint"][1]).parent)
        self.assertTrue(
            backup_vols[backup_script_dir]["source"].endswith("/backup"))
        self.assertTrue(backup_vols[backup_script_dir]["read_only"])
        settings = backup_vols[SETTINGS]
        self.assertTrue(settings["source"].endswith("/orgsyndb.env"))
        self.assertTrue(settings["read_only"])

        restore = services["restore"]
        self.assertEqual(restore["image"], services["db"]["image"])
        self.assertEqual(restore["command"][-1], "restore")
        self.assertEqual(list(restore["depends_on"]), ["db"])
        self.assertEqual(restore["depends_on"]["db"]["condition"],
                         "service_healthy")
        restore_vols = self.volumes(config, "restore")
        self.assertTrue(restore_vols["/backups"]["read_only"])
        restore_script_dir = str(Path(restore["entrypoint"][1]).parent)
        self.assertTrue(
            restore_vols[restore_script_dir]["source"].endswith("/backup"))
        self.assertTrue(restore_vols[restore_script_dir]["read_only"])
