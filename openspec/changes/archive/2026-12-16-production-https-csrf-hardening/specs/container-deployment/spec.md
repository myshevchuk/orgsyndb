## MODIFIED Requirements

### Requirement: Web server and Compose file
`deploy/docker/Caddyfile` SHALL serve the site address `ORGSYNDB_ADDRESS`, `:8080` by default, forwarding every path, unchanged, to the application at `ORGSYNDB_APP_UPSTREAM`, `app:8000` by default, which answers the paths it does not serve with `404`. It sets the header `Cache-Control: no-cache` on every response the application sent without one, keeping the application's own, and turns Caddy's admin endpoint off. It writes an access log of the site's requests to the output `ORGSYNDB_ACCESS_LOG` names, `discard` by default, so that no log is kept unless the setting names `stdout` or `file` with a path.

`deploy/compose.yaml` SHALL define these services, each reading `orgsyndb.env`:

- `web`, from the official `caddy` image, running Caddy with the Caddyfile mounted read-only at `/etc/caddy/Caddyfile`, port 8080 published, and the volume `caddy` at `/data/caddy`, Caddy's data directory, where it keeps its certificates; a host name in `ORGSYNDB_ADDRESS` makes Caddy serve HTTPS for it, which needs ports 80 and 443 published, as an override file of the operator's adds them;
- `db`, from a `postgres` image, keeping its data in the volume `db`, with a health check by `pg_isready`;
- `app`, from the image built from the repository root with `deploy/webapp/Dockerfile`, starting once `db` is healthy, with a health check that passes once a TCP connection to its port 8000 opens;
- `backup`, from the image of `db`, running `deploy/backup/orgsyndb-backup`, mounted read-only, with `deploy/backups/` mounted at `/backups` and `orgsyndb.env` read-only at `/opt/orgsyndb/orgsyndb.env` (Backups);
- `restore`, from the image of `db` with the same script, only in the profile `restore`, running `orgsyndb-backup restore`, with `deploy/backups/` read-only, starting once `db` is healthy.

`deploy/orgsyndb.env.example` lists the settings, among them `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, the matching `ORGSYNDB_DATABASE_URL`, `ORGSYNDB_SECRET_KEY`, with how to generate a key, `ORGSYNDB_ALLOWED_HOSTS`, `ORGSYNDB_LANGUAGE`, commented out, and `ORGSYNDB_ADDRESS`, commented out, saying that a host name needs ports 80 and 443 published and makes the cookies secure, `ORGSYNDB_SECURE_COOKIES` and `ORGSYNDB_CSRF_TRUSTED_ORIGINS`, commented out, saying when each is needed, and `ORGSYNDB_ACCESS_LOG`, commented out, with its three forms, its file form naming a path under `/data/caddy/`. Git ignores `deploy/orgsyndb.env` and `deploy/backups/`.

#### Scenario: Caddyfile
- **WHEN** a test reads the Caddyfile, and runs `caddy adapt` on it when Caddy is installed
- **THEN** it logs the site's requests to `{$ORGSYNDB_ACCESS_LOG:discard}`, it names the `Cache-Control` header, `reverse_proxy` to `{$ORGSYNDB_APP_UPSTREAM:app:8000}` for every path, it names no `redir`, `handle`, `respond`, `file_server`, `/git` or `/pdf`, and it adapts without error

#### Scenario: Compose file
- **WHEN** a test copies `deploy/` with `orgsyndb.env.example` as `orgsyndb.env` and runs `docker compose config`, skipping without Docker
- **THEN** it succeeds, the services are `web`, `db`, `app` and `backup`, with `restore` only under the profile `restore`, `web` uses a `caddy` image, mounts the Caddyfile read-only and the volume `caddy` at `/data/caddy`, `db`'s health check runs `pg_isready`, `app` depends on `db` being healthy, `app`'s health check connects to port 8000, `app` receives the example's `ORGSYNDB_DATABASE_URL`, and the only volumes are `db` and `caddy`

#### Scenario: HTTPS settings in the example
- **WHEN** a test reads `deploy/orgsyndb.env.example`
- **THEN** it holds the lines `#ORGSYNDB_SECURE_COOKIES=` and `#ORGSYNDB_CSRF_TRUSTED_ORIGINS=`
