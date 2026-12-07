"""Tests of ``deploy/backup/orgsyndb-backup`` (container-deployment:
Backups).

The script runs against fakes on ``PATH`` for the PostgreSQL tools
(``pg_dump``, ``psql``, ``dropdb``, ``createdb`` and ``pg_restore``),
which log each call in ``$FAKE_LOG``; real ``flock`` is used.
"""

import fcntl
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BACKUP = REPO / "deploy" / "backup" / "orgsyndb-backup"

SET_NAME = re.compile(r"^orgsyndb-(\d{8}T\d{6}Z)$")
STAMP = "%Y%m%dT%H%M%SZ"

FAKE_TOOL = """\
#!__PYTHON__
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

NAME = os.path.basename(sys.argv[0])
ARGS = sys.argv[1:]


def value(short, long):
    for index, arg in enumerate(ARGS):
        if arg in (short, long) and index + 1 < len(ARGS):
            return ARGS[index + 1]
        if arg.startswith(long + "="):
            return arg[len(long) + 1:]
        if arg.startswith(short) and len(arg) > 2 and arg[1] != "-":
            return arg[2:]
    return None


def read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return None


def database():
    name = value("-d", "--dbname")
    if name is None and NAME == "pg_dump":
        rest = [a for i, a in enumerate(ARGS)
                if not a.startswith("-") and (
                    i == 0 or ARGS[i - 1] not in ("-U", "-h", "-p", "-f",
                                                  "-F", "-j", "-d"))]
        name = rest[-1] if rest else None
    if name and "://" in name:
        name = urlsplit(name).path.lstrip("/")
    elif name and "dbname=" in name:
        name = re.search(r"dbname=(\\S+)", name).group(1)
    return name


out = value("-f", "--file")
db = database()
passfile = os.environ.get("PGPASSFILE")
record = {
    "tool": NAME, "args": ARGS, "db": db, "out": out,
    "stdin": (sys.stdin.read() if NAME in ("psql", "pg_restore")
              and not sys.stdin.isatty() else ""),
    "password": os.environ.get("PGPASSWORD"),
    "passfile": read(passfile) if passfile else None,
    "siblings": (sorted(p.name for p in Path(out).parent.iterdir())
                 if NAME == "pg_dump" and out else None),
}
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(record) + "\\n")

if (NAME == "pg_dump" and db is not None
        and db == os.environ.get("FAKE_SLEEP_DB")):
    Path(os.environ["FAKE_SLEEP_PIDFILE"]).write_text(str(os.getpid()))
    time.sleep(60)
if NAME == os.environ.get("FAKE_FAIL_TOOL"):
    print("fake " + NAME + " was told to fail", file=sys.stderr)
    sys.exit(1)
if NAME != "pg_dump":
    sys.exit(0)
failed = db is not None and db == os.environ.get("FAKE_FAIL_DB")
text = ("PARTIAL" if failed
        else f"dump of {db}\\n" + "\\n".join(ARGS) + "\\n")
if out:
    Path(out).write_text(text)
else:
    sys.stdout.write(text)
if failed:
    print("fake pg_dump of " + str(db) + " was told to fail",
          file=sys.stderr)
    sys.exit(1)
"""


def positionals(args: list[str]) -> list[str]:
    takes_value = {"-U", "-h", "-p", "-c", "-f", "-v", "-d", "-o", "-O",
                   "-F", "-j"}
    found = []
    previous = ""
    for arg in args:
        if not arg.startswith("-") and previous not in takes_value:
            found.append(arg)
        previous = arg
    return found


def connects_to(call: dict, name: str) -> bool:
    return (call["db"] == name
            or name in positionals(call["args"])
            or re.search(rf"\\c(onnect)?\s+\"?{re.escape(name)}\b",
                         call["stdin"]) is not None)


def sql(call: dict) -> str:
    return " ".join(call["args"]) + "\n" + call["stdin"]


class BackupCase(unittest.TestCase):
    """Fakes, directories and helpers for backup script tests."""

    maxDiff = None

    def setUp(self) -> None:
        self.assertTrue(BACKUP.is_file(),
                        "deploy/backup/orgsyndb-backup does not exist")
        self.tmp = Path(tempfile.mkdtemp(prefix="osdb-backup-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for name in ("pg_dump", "psql", "pg_restore", "dropdb", "createdb"):
            tool = self.bin / name
            tool.write_text(FAKE_TOOL.replace("__PYTHON__", sys.executable))
            tool.chmod(0o755)
        self.log = self.tmp / "calls.log"
        self.dir = self.tmp / "backups"
        self.dir.mkdir()
        self.settings = self.tmp / "orgsyndb.env"
        self.env = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(self.tmp),
            "FAKE_LOG": str(self.log),
            "POSTGRES_USER": "labuser",
            "POSTGRES_PASSWORD": "s3cret",
            "POSTGRES_DB": "labdb",
            "ORGSYNDB_BACKUP_DIR": str(self.dir),
            "ORGSYNDB_SETTINGS_FILE": str(self.settings),
        }

    def fill_settings(self) -> None:
        self.settings.write_text("POSTGRES_PASSWORD=s3cret\n")
        self.settings.chmod(0o644)

    def make_set(self, name: str, parts: tuple[str, ...] = ("lab.dump",),
                 mtime: bool = True) -> Path:
        target = self.dir / name
        target.mkdir(mode=0o700)
        for part in parts:
            (target / part).write_text(f"old {part}")
            (target / part).chmod(0o600)
        found = SET_NAME.match(name)
        if mtime and found:
            when = datetime.strptime(found.group(1), STAMP).replace(
                tzinfo=timezone.utc).timestamp()
            os.utime(target, (when, when))
        return target

    def run_script(self, *args: str, **extra: str
                   ) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["sh", str(BACKUP), *args], env={**self.env, **extra},
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            timeout=90)

    def once(self, **extra: str) -> subprocess.CompletedProcess:
        return self.run_script("once", **extra)

    def calls(self, *tools: str) -> list[dict]:
        if not self.log.exists():
            return []
        found = [json.loads(line)
                 for line in self.log.read_text().splitlines()]
        return [c for c in found if not tools or c["tool"] in tools]

    def names(self) -> list[str]:
        return sorted(p.name for p in self.dir.iterdir()
                      if p.name != ".lock")

    def sets(self) -> list[str]:
        return [n for n in self.names() if SET_NAME.match(n)]

    def partials(self) -> list[str]:
        return [n for n in self.names()
                if n.startswith(".orgsyndb-") and n.endswith(".partial")]

    def assert_nothing_written(self) -> None:
        self.assertEqual(self.sets(), [], self.names())
        self.assertEqual(self.partials(), [], self.names())

    def output(self, done: subprocess.CompletedProcess) -> str:
        return done.stdout + done.stderr

    def assert_error(self, done: subprocess.CompletedProcess) -> None:
        self.assertEqual(done.returncode, 1, self.output(done))
        self.assertTrue(done.stderr.startswith("orgsyndb-backup: error:"),
                        done.stderr)

    def the_set(self) -> Path:
        self.assertEqual(len(self.sets()), 1, self.names())
        return self.dir / self.sets()[0]


class ScriptTests(BackupCase):
    """Requirement: Backups (the script, its settings and arguments)."""

    def test_the_script_is_posix_shell_and_omits_removed_vars(self) -> None:
        self.assertTrue(os.access(BACKUP, os.X_OK))
        text = BACKUP.read_text(encoding="utf-8")
        self.assertIn(text.splitlines()[0], ("#!/bin/sh", "#!/usr/bin/env sh"))
        for removed in ("ORGSYNDB_FORGE_DATA", "ORGSYNDB_FORGE_CONTROL",
                        "ORGSYNDB_PUSH_LOG", "ORGSYNDB_DATA", "forge.dump",
                        "forge.tar", "pushes.log"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, text)
        for shell in ("sh", "dash"):
            if shutil.which(shell):
                with self.subTest(shell=shell):
                    done = subprocess.run([shell, "-n", str(BACKUP)],
                                          capture_output=True, text=True)
                    self.assertEqual(done.returncode, 0, done.stderr)

    def test_unknown_subcommand_and_restore_usage(self) -> None:
        """Scenario: Usage."""
        for args in (("nonsense",), ("restore",),
                     ("restore", "orgsyndb-20260101T000000Z",
                      "orgsyndb-20260102T000000Z")):
            with self.subTest(args=args):
                done = self.run_script(*args)
                self.assertEqual(done.returncode, 2)
                self.assertIn("usage", done.stderr.lower())
                self.assertEqual(self.calls(), [])

    def test_malformed_numbers(self) -> None:
        """Requirement: Backups (a malformed number exits 1 naming the
        variable)."""
        for value in ("many", "1.5", "3x"):
            with self.subTest(name="ORGSYNDB_KEEP_BACKUPS", value=value):
                done = self.once(ORGSYNDB_KEEP_BACKUPS=value)
                self.assertEqual(done.returncode, 1, self.output(done))
                self.assertIn("ORGSYNDB_KEEP_BACKUPS", done.stderr)
                self.assertEqual(self.calls(), [])
                self.assert_nothing_written()
        for value in ("daily", "2.5", "1h"):
            with self.subTest(name="ORGSYNDB_BACKUP_HOURS", value=value):
                done = self.run_script("run", ORGSYNDB_BACKUP_HOURS=value)
                self.assertEqual(done.returncode, 1, self.output(done))
                self.assertIn("ORGSYNDB_BACKUP_HOURS", done.stderr)

    def test_dump_uses_custom_format_on_lab_database(self) -> None:
        done = self.once()
        self.assertEqual(done.returncode, 0, self.output(done))
        (call,) = self.calls("pg_dump")
        self.assertEqual(call["db"], "labdb")
        args = " ".join(call["args"])
        self.assertRegex(
            args, r"(?:^| )(?:-Fc|-F c|--format[= ]c(?:ustom)?)(?: |$)")
        self.assertRegex(
            args, r"(?:^| )(?:-h ?|--host[= ])db(?: |$)|host=db\b|@db\b")
        self.assertIn("labuser", args)
        self.assertIn(
            "s3cret", f"{call['password']}{call['passfile']}{args}")


class BackupSetTests(BackupCase):
    """Scenario: A backup set."""

    def test_a_backup_set(self) -> None:
        self.fill_settings()
        before = datetime.now(timezone.utc)
        done = self.once()
        after = datetime.now(timezone.utc)
        self.assertEqual(done.returncode, 0, self.output(done))
        self.assertEqual(self.names(), self.sets())
        self.assertEqual(self.partials(), [])
        found = self.the_set()
        stamp = datetime.strptime(
            SET_NAME.match(found.name).group(1), STAMP
        ).replace(tzinfo=timezone.utc)
        self.assertGreaterEqual(stamp, before - timedelta(seconds=2))
        self.assertLessEqual(stamp, after + timedelta(seconds=2))
        self.assertEqual(sorted(p.name for p in found.iterdir()),
                         ["lab.dump", "orgsyndb.env"])
        self.assertTrue(
            (found / "lab.dump").read_text().startswith("dump of labdb\n"))
        self.assertEqual((found / "orgsyndb.env").read_text(),
                         self.settings.read_text())
        self.assertEqual(stat.S_IMODE(found.stat().st_mode) & 0o077, 0)
        for path in found.iterdir():
            with self.subTest(file=path.name):
                self.assertEqual(stat.S_IMODE(path.stat().st_mode) & 0o077, 0)

    def test_missing_settings_file_writes_dump_alone(self) -> None:
        done = self.once()
        self.assertEqual(done.returncode, 0, self.output(done))
        self.assertEqual([p.name for p in self.the_set().iterdir()],
                         ["lab.dump"])


class BackupFailureTests(BackupCase):
    """Scenario: A failed dump."""

    def test_a_failed_dump_cleans_up_and_prunes_nothing(self) -> None:
        self.fill_settings()
        names = [f"orgsyndb-202001{day:02d}T030000Z"
                 for day in range(1, 15)]
        for name in names:
            self.make_set(name)
        done = self.once(FAKE_FAIL_DB="labdb")
        self.assert_error(done)
        self.assertEqual(self.sets(), names)
        self.assertEqual(self.partials(), [])


class PruningTests(BackupCase):
    """Scenario: Pruning sets."""

    OLD = [f"orgsyndb-202001{day:02d}T030000Z" for day in range(1, 15)]

    def setUp(self) -> None:
        super().setUp()
        self.fill_settings()
        for name in self.OLD:
            self.make_set(name, ("lab.dump", "orgsyndb.env"))
        self.partial = self.dir / ".orgsyndb-20200102T000000Z.partial"
        self.partial.mkdir(mode=0o700)
        (self.partial / "lab.dump").write_text("half")
        self.old_dump = self.dir / "lab-20260101T000000Z.dump"
        self.old_dump.write_text("old")

    def test_the_oldest_set_and_the_partial_set_go(self) -> None:
        done = self.once()
        self.assertEqual(done.returncode, 0, self.output(done))
        remaining = self.sets()
        self.assertEqual(len(remaining), 14, remaining)
        self.assertEqual(remaining[:13], self.OLD[1:])
        self.assertTrue(SET_NAME.match(remaining[-1]))
        self.assertNotIn(remaining[-1], self.OLD)
        self.assertEqual(self.partials(), [])
        self.assertFalse(self.partial.exists())
        self.assertEqual(self.old_dump.read_text(), "old")

    def test_keep_backups_sets_the_count(self) -> None:
        (self.dir / "notes.txt").write_text("keep")
        done = self.once(ORGSYNDB_KEEP_BACKUPS="3")
        self.assertEqual(done.returncode, 0, self.output(done))
        remaining = self.sets()
        self.assertEqual(len(remaining), 3, remaining)
        self.assertEqual(remaining[:2], self.OLD[-2:])
        for name in ("notes.txt", self.old_dump.name):
            with self.subTest(file=name):
                self.assertIn(name, self.names())


class OneRunAtATimeTests(BackupCase):
    """Scenario: One run at a time."""

    def start(self, *args: str) -> subprocess.Popen:
        out = open(self.tmp / "out.log", "w")
        self.addCleanup(out.close)
        process = subprocess.Popen(
            ["sh", str(BACKUP), *args], env=self.env,
            stdin=subprocess.DEVNULL, stdout=out, stderr=out,
            start_new_session=True)
        self.addCleanup(self.stop, process)
        return process

    def stop(self, process: subprocess.Popen) -> None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=10)

    def test_a_run_waits_for_the_lock(self) -> None:
        with open(self.dir / ".lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            process = self.start("once")
            time.sleep(2)
            self.assertIsNone(process.poll(), "the run did not wait")
            self.assertEqual(self.sets(), [], self.names())
            self.assertEqual(self.calls(), [])
            fcntl.flock(lock, fcntl.LOCK_UN)
        self.assertEqual(process.wait(timeout=30), 0,
                         (self.tmp / "out.log").read_text())
        self.assertEqual(len(self.sets()), 1, self.names())

    def test_two_runs_in_a_row(self) -> None:
        for _ in range(2):
            done = self.once()
            self.assertEqual(done.returncode, 0, self.output(done))
        found = self.sets()
        self.assertEqual(len(found), 2, self.names())
        for name in found:
            with self.subTest(set=name):
                self.assertTrue((self.dir / name / "lab.dump").is_file())


class RunTests(BackupCase):
    """Requirement: Backups (`run` writes at once and logs errors)."""

    def start(self, *args: str, **extra: str) -> subprocess.Popen:
        self.out = open(self.tmp / "out.log", "w")
        self.err = open(self.tmp / "err.log", "w")
        self.addCleanup(self.out.close)
        self.addCleanup(self.err.close)
        process = subprocess.Popen(
            ["sh", str(BACKUP), *args], env={**self.env, **extra},
            stdin=subprocess.DEVNULL, stdout=self.out, stderr=self.err,
            start_new_session=True)
        self.addCleanup(self.stop, process)
        return process

    def stop(self, process: subprocess.Popen) -> None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)

    def wait_for(self, condition, process: subprocess.Popen,
                 seconds: float = 20.0) -> bool:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if condition():
                return True
            if process.poll() is not None:
                return condition()
            time.sleep(0.1)
        return False

    def logged(self) -> str:
        return ((self.tmp / "out.log").read_text()
                + (self.tmp / "err.log").read_text())

    def test_run_writes_a_set_at_once_and_keeps_going(self) -> None:
        process = self.start()
        self.assertTrue(self.wait_for(self.sets, process), self.logged())
        self.assertTrue((self.dir / self.sets()[0] / "lab.dump").is_file())
        time.sleep(1)
        self.assertIsNone(process.poll(), self.logged())

    def test_run_logs_a_failed_run_and_keeps_going(self) -> None:
        process = self.start("run", FAKE_FAIL_DB="labdb")
        self.assertTrue(self.wait_for(
            lambda: self.logged().strip(), process), "nothing was logged")
        time.sleep(1)
        self.assertIsNone(process.poll(), self.logged())
        self.assertIn("error", self.logged().lower())
        self.assert_nothing_written()


def running(pid: int) -> bool:
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1]
    except OSError:
        return False
    return state.split()[0] != "Z"


class StoppingTests(BackupCase):
    """Scenario: Stopping a backup."""

    def setUp(self) -> None:
        super().setUp()
        self.pidfile = self.tmp / "pg_dump.pid"
        self.env.update(FAKE_SLEEP_DB="labdb",
                        FAKE_SLEEP_PIDFILE=str(self.pidfile))
        self.pids: list[int] = []
        self.addCleanup(self.kill_leftovers)

    def kill_leftovers(self) -> None:
        for pid in self.pids:
            try:
                os.kill(pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass

    @staticmethod
    def _reset_signals() -> None:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, signal.SIG_DFL)

    def launch(self, *args: str) -> subprocess.Popen:
        out = open(self.tmp / "out.log", "w")
        self.addCleanup(out.close)
        process = subprocess.Popen(
            ["sh", str(BACKUP), *args], env=self.env,
            stdin=subprocess.DEVNULL, stdout=out, stderr=out,
            start_new_session=True, preexec_fn=self._reset_signals)
        self.addCleanup(self.stop, process)
        return process

    def stop(self, process: subprocess.Popen) -> None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=10)

    def sleeping_dump(self, process: subprocess.Popen) -> int:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not self.pidfile.exists():
            self.assertIsNone(process.poll(),
                              (self.tmp / "out.log").read_text())
            time.sleep(0.05)
        self.assertTrue(self.pidfile.exists(), "the dump did not start")
        pid = int(self.pidfile.read_text())
        self.pids.append(pid)
        return pid

    def assert_stopped(self, process: subprocess.Popen, dump: int) -> None:
        began = time.monotonic()
        while time.monotonic() - began < 3.5 and process.poll() is None:
            time.sleep(0.05)
        self.assertIsNotNone(process.poll(), "the script did not exit")
        self.assert_nothing_written()
        time.sleep(0.2)
        self.assertFalse(running(dump), "the fake pg_dump still runs")

    def test_signals_stop_once_and_run(self) -> None:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            for subcommand in ("once", "run"):
                with self.subTest(signal=sig.name, subcommand=subcommand):
                    self.pidfile.unlink(missing_ok=True)
                    process = self.launch(subcommand)
                    try:
                        dump = self.sleeping_dump(process)
                        process.send_signal(sig)
                        self.assert_stopped(process, dump)
                    finally:
                        self.stop(process)


class RestoreTests(BackupCase):
    """Scenario: A restore; Scenario: An incomplete set."""

    SET = "orgsyndb-20260105T120000Z"

    def make_lab_set(self, with_dump: bool = True) -> Path:
        parts = (("lab.dump", "orgsyndb.env") if with_dump
                 else ("orgsyndb.env",))
        return self.make_set(self.SET, parts=parts, mtime=False)

    def position(self, kind: str, database: str, owner: str = ""):
        for number, call in enumerate(self.calls()):
            text = sql(call)
            tool = call["tool"]
            name = re.escape(database)
            if kind == "drop":
                found = re.search(
                    rf'(?is)\bDROP\s+DATABASE\s+(IF\s+EXISTS\s+)?"?{name}'
                    rf'"?\b[^;]*', text)
                if tool == "psql" and found:
                    forced = re.search(r"(?i)\bFORCE\b", found.group(0)) or (
                        "pg_terminate_backend" in text[:found.start()])
                    self.assertTrue(forced, f"not forced: {text}")
                    return number, found.start()
                if tool == "dropdb" and database in call["args"]:
                    self.assertTrue(
                        {"--force", "-f"} & set(call["args"]),
                        f"not forced: {call['args']}")
                    return number, 0
            elif kind == "create":
                found = re.search(
                    rf'(?is)\bCREATE\s+DATABASE\s+"?{name}"?\b[^;]*'
                    rf'\bOWNER\s*=?\s*"?{re.escape(owner)}"?\b', text)
                if tool == "psql" and found:
                    return number, found.start()
                args = call["args"]
                if (tool == "createdb" and database in args and (
                        {"-O", "--owner"} & set(args) and owner in args
                        or f"--owner={owner}" in args
                        or f"-O{owner}" in args)):
                    return number, 0
            elif kind == "restore":
                if tool == "pg_restore" and connects_to(call, database):
                    if (any(a.endswith("lab.dump") for a in call["args"])
                            or f"dump of {database}" in call["stdin"]):
                        return number, 0
        return None

    def test_a_restore(self) -> None:
        self.fill_settings()
        backup = self.once()
        self.assertEqual(backup.returncode, 0, self.output(backup))
        created = self.the_set()
        dump_path = str(created / "lab.dump")
        self.log.unlink()
        done = self.run_script("restore", created.name)
        self.assertEqual(done.returncode, 0, self.output(done))
        steps = [("drop", "labdb", ""), ("create", "labdb", "labuser"),
                 ("restore", "labdb", "")]
        found = [self.position(*step) for step in steps]
        for step, place in zip(steps, found):
            self.assertIsNotNone(place, f"{step} not found in {self.calls()}")
        self.assertEqual(found, sorted(found), f"out of order: {steps}")
        (restore_call,) = self.calls("pg_restore")
        self.assertIn(dump_path, restore_call["args"])
        self.assertEqual([c for c in self.calls() if c["db"] == "forge"], [])
        text = self.output(done)
        self.assertRegex(text, r"(?i)start")
        for removed in ("builder", "orgsyndb-deploy", "forge-setup",
                        "adopt_ids"):
            self.assertNotIn(removed, text)

    def test_a_failed_database_step_exits_1(self) -> None:
        self.make_lab_set()
        done = self.run_script(
            "restore", self.SET, FAKE_FAIL_TOOL="pg_restore")
        self.assert_error(done)
        self.assertRegex(done.stderr, r"(?i)restor|lab\.dump|labdb")

    def test_incomplete_and_missing_sets(self) -> None:
        """Scenario: An incomplete set."""
        self.make_lab_set(with_dump=False)
        for target in ("orgsyndb-20260101T000000Z", self.SET):
            with self.subTest(set=target):
                done = self.run_script("restore", target)
                self.assertEqual(done.returncode, 1, self.output(done))
                self.assertTrue(done.stderr.strip())
                self.assertEqual(
                    self.calls("psql", "dropdb", "createdb", "pg_restore"),
                    [])
