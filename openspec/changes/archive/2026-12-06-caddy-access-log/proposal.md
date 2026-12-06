## Why

The web server keeps no record of the requests it serves: the
Caddyfile has no `log` directive, and the application's own access log
lives in the `app` container's output, which goes when Compose
recreates the container. An owner who opens a deployment to the
internet, even for a demo limited to one address range, cannot see
afterwards who came.

## What Changes

- `deploy/docker/Caddyfile` writes an access log for the site to the
  output `ORGSYNDB_ACCESS_LOG` names: `discard` by default, so nothing
  changes unless it is set; `stdout`, into the `web` service's output;
  or `file <path>`, such as a file on the `caddy` volume
  (`/home/orgsyndb/.local/share/caddy/access.log`), which outlives the
  container and which Caddy rolls by size.
- `deploy/orgsyndb.env.example` lists `ORGSYNDB_ACCESS_LOG` with the
  three forms, and its note on `ORGSYNDB_ADDRESS` says what the
  Caddyfile already does: a host name there makes Caddy serve HTTPS
  for it.

## Capabilities

### Modified Capabilities

- `container-deployment`: Web server and Compose file (the access log
  and its setting).

## Impact

- `deploy/docker/Caddyfile`, `deploy/orgsyndb.env.example`,
  `tests/test_deploy.py`.
