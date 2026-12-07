## MODIFIED Requirements

### Requirement: Web server and Compose file
`deploy/docker/Caddyfile` SHALL serve the site address `ORGSYNDB_ADDRESS`, `:8080` by default, answering `/` and `/lab` with a redirect to `/lab/`, forwarding `/lab/` and every path below it, unchanged, to the application at `ORGSYNDB_APP_UPSTREAM`, `app:8000` by default, and answering every other path with `404`. It sets the header `Cache-Control: no-cache` on every response and turns Caddy's admin endpoint off. It writes an access log of the site's requests to the output `ORGSYNDB_ACCESS_LOG` names, `discard` by default, so that no log is kept unless the setting names `stdout` or `file` with a path.

`deploy/compose.yaml` SHALL define these services, each reading `orgsyndb.env`:

- `web`, from the official `caddy` image, running Caddy with the Caddyfile mounted read-only at `/etc/caddy/Caddyfile`, port 8080 published, and the volume `caddy` at `/data/caddy`, Caddy's data directory, where it keeps its certificates; a host name in `ORGSYNDB_ADDRESS` makes Caddy serve HTTPS for it, which needs ports 80 and 443 published, as an override file of the operator's adds them;
- `db`, from a `postgres` image, keeping its data in the volume `db`, with a health check by `pg_isready`;
- `app`, from the image built from the repository root with `deploy/webapp/Dockerfile`, starting once `db` is healthy, with a health check that passes once a TCP connection to its port 8000 opens;
- `backup`, from the image of `db`, running `deploy/backup/orgsyndb-backup`, mounted read-only, with `deploy/backups/` mounted at `/backups` and `orgsyndb.env` read-only at `/opt/orgsyndb/orgsyndb.env` (Backups);
- `restore`, from the image of `db` with the same script, only in the profile `restore`, running `orgsyndb-backup restore`, with `deploy/backups/` read-only, starting once `db` is healthy.

`deploy/orgsyndb.env.example` lists the settings, among them `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, the matching `ORGSYNDB_DATABASE_URL`, `ORGSYNDB_SECRET_KEY`, with how to generate a key, `ORGSYNDB_ALLOWED_HOSTS`, `ORGSYNDB_LANGUAGE`, commented out, and `ORGSYNDB_ADDRESS`, commented out, saying that a host name needs ports 80 and 443 published, and `ORGSYNDB_ACCESS_LOG`, commented out, with its three forms, its file form naming a path under `/data/caddy/`. Git ignores `deploy/orgsyndb.env` and `deploy/backups/`.

#### Scenario: Caddyfile
- **WHEN** a test reads the Caddyfile, and runs `caddy adapt` on it when Caddy is installed
- **THEN** it logs the site's requests to `{$ORGSYNDB_ACCESS_LOG:discard}`, it names the `Cache-Control` header, `/lab/*` with `reverse_proxy`, and a redirect to `/lab/`, it names no `file_server`, `/git` or `/pdf`, and it adapts without error

#### Scenario: Compose file
- **WHEN** a test copies `deploy/` with `orgsyndb.env.example` as `orgsyndb.env` and runs `docker compose config`, skipping without Docker
- **THEN** it succeeds, the services are `web`, `db`, `app` and `backup`, with `restore` only under the profile `restore`, `web` uses a `caddy` image, mounts the Caddyfile read-only and the volume `caddy` at `/data/caddy`, `db`'s health check runs `pg_isready`, `app` depends on `db` being healthy, `app`'s health check connects to port 8000, `app` receives the example's `ORGSYNDB_DATABASE_URL`, and the only volumes are `db` and `caddy`

### Requirement: Application image
`deploy/webapp/Dockerfile` SHALL build an image from a `fedora` base image that installs Python and uv, copies `webapp/` from the build context, the repository root, installs the locked dependencies without the development ones, and collects the static files. It runs as the user `orgsyndb` with UID 1000 and exposes port 8000. Its command applies pending migrations, then runs `manage.py demo_data --if-empty`, which seeds an empty database when `ORGSYNDB_DEMO` is true and otherwise changes nothing (lab-demo "Demo data command"), and then serves `orgsyndb_web.wsgi` with gunicorn on `0.0.0.0:8000`. `deploy/orgsyndb.env.example` names `ORGSYNDB_DEMO`, commented out, with a comment saying that it fills an empty database with invented records whose accounts share a password shown on the sign-in page, and is for test deployments only.

#### Scenario: Image inputs
- **WHEN** a test reads `deploy/webapp/Dockerfile`
- **THEN** it names a `fedora` base image, `uv sync --frozen --no-dev`, `collectstatic`, `migrate`, `demo_data --if-empty` and `gunicorn`, in the command in the order `migrate`, `demo_data`, `gunicorn`, no `site/` path, and `USER orgsyndb`

#### Scenario: Demo flag in the example settings
- **WHEN** a test reads `deploy/orgsyndb.env.example`
- **THEN** it holds the line `#ORGSYNDB_DEMO=false`

### Requirement: Backups
`deploy/backup/orgsyndb-backup` SHALL be an executable POSIX shell script with the subcommands `run`, the default, `once` and `restore <set>`. Its settings: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, the lab database on host `db`; `ORGSYNDB_BACKUP_DIR`, default `/backups`; `ORGSYNDB_KEEP_BACKUPS`, default 14; `ORGSYNDB_BACKUP_HOURS`, default 24; and `ORGSYNDB_SETTINGS_FILE`, default `/opt/orgsyndb/orgsyndb.env`. A malformed number exits 1 naming the variable; an unknown subcommand, or `restore` without one set name, exits 2 with a usage line.

`once` holds an exclusive `flock` on `<dir>/.lock`, `<dir>` being `ORGSYNDB_BACKUP_DIR`, so that runs follow one another, and writes a backup set: a directory `<dir>/orgsyndb-<UTC time as YYYYMMDDTHHMMSSZ>/`, built as `<dir>/.orgsyndb-<time>.partial/` and renamed when complete; when a set of that name exists, it waits for the next second. In it, it writes `lab.dump`, `pg_dump` in custom format of `POSTGRES_DB` as `POSTGRES_USER` with `POSTGRES_PASSWORD`, then copies `ORGSYNDB_SETTINGS_FILE` as `orgsyndb.env`, when it exists. Every file of a set is readable by its owner only. On SIGTERM, SIGINT or SIGHUP, in `once` and in `run` alike, the run stops its current step, removes its partial set and exits. When a step fails, the partial set is removed and `once` exits 1 with `orgsyndb-backup: error:` and the reason on stderr. After a complete set, all but the `ORGSYNDB_KEEP_BACKUPS` newest `orgsyndb-*` sets are removed, and so is every partial set; other files in the directory are left alone. `run` writes a set as `once` does every `ORGSYNDB_BACKUP_HOURS` hours, starting at once, logs a failed run and keeps going.

`restore <set>` restores the set `<dir>/<set>`, with every service stopped but `db`, as its usage and the example settings say. It exits 1 before changing anything when the set does not exist or lacks `lab.dump`. It drops `POSTGRES_DB` with `dropdb`, ending its connections, and creates it again owned by `POSTGRES_USER` with `createdb`, then restores `lab.dump` into it with `pg_restore`, and prints the next step: start every service again. A failed step exits 1 naming it.

#### Scenario: A backup set
- **WHEN** a test runs `once` with a fake `pg_dump` on `PATH` and a settings file
- **THEN** one set `orgsyndb-*` exists holding `lab.dump` with the fake's output and `orgsyndb.env`, and no file of the set is readable by others

#### Scenario: A failed dump
- **WHEN** the fake `pg_dump` fails
- **THEN** `once` exits 1, stderr starts with `orgsyndb-backup: error:`, and no set and no partial set exists

#### Scenario: Pruning sets
- **WHEN** the backup directory holds 14 older sets, a partial set and a `lab-20260101T000000Z.dump`, and `once` runs with `ORGSYNDB_KEEP_BACKUPS` unset
- **THEN** 14 sets remain, the oldest and the partial one are gone, and the old dump is still there

#### Scenario: One run at a time
- **WHEN** a test holds the lock on `<dir>/.lock` and starts `once`, then releases the lock after 2 seconds; and separately runs `once` twice in a row
- **THEN** the first `once` wrote no set while the lock was held, and one afterwards; the two runs in a row wrote two sets

#### Scenario: A restore
- **WHEN** a test runs `restore` on the set of A backup set, with fake `dropdb`, `createdb`, `psql` and `pg_restore` that record their calls
- **THEN** `dropdb` dropped the lab database and `createdb` created it again, owned by `POSTGRES_USER`, `pg_restore` restored `lab.dump` into it, and the output says to start the services again

#### Scenario: Stopping a backup
- **WHEN** a test sends SIGTERM to `orgsyndb-backup`, run with `once` and, separately, with `run`, while its fake `pg_dump` sleeps
- **THEN** within about 3 seconds the script has exited, no partial set remains and the fake `pg_dump` no longer runs

#### Scenario: An incomplete set
- **WHEN** a test runs `restore` on a set that does not exist and on one without `lab.dump`
- **THEN** each exits 1 and no database command ran

#### Scenario: Usage
- **WHEN** a test runs the script with `nonsense`, and with `restore` and no set
- **THEN** both exit 2 with a usage line

## REMOVED Requirements

### Requirement: Container image
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: the builder's image is removed; `web` runs the official Caddy image (Web server and Compose file).

### Requirement: Updater program
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: nothing builds or publishes a site.

### Requirement: Update cycle
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: nothing builds or publishes a site.

### Requirement: Releases
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: nothing builds or publishes a site.

### Requirement: Manifests
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: the application no longer imports a collection.

### Requirement: Forgejo
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: Remove the volumes `forge`, `pushes` and `forge-control`, the database `forge` and the role `forge` from a running deployment.

### Requirement: Gate
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: there is no collection repository to push to.

### Requirement: Push log
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: there is no collection repository to push to.

### Requirement: Waking the builder
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: there is no builder to wake.

### Requirement: Mirror
**Reason**: The static collection, its builder and Forgejo are removed (owner, 2026-12-07); procedures move into the lab application.

**Migration**: None: there is no collection repository to mirror.
