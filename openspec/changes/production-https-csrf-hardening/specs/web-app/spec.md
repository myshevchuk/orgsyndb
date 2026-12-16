## MODIFIED Requirements

### Requirement: Settings from the environment
The settings SHALL come from these environment variables:

- `ORGSYNDB_SECRET_KEY`: Django's secret key; required unless `ORGSYNDB_DEBUG` is true.
- `ORGSYNDB_DEBUG`: a flag, default false.
- `ORGSYNDB_DATABASE_URL`: `postgres://<user>:<password>@<host>[:<port>]/<name>`, the PostgreSQL database; default `postgres://lab:lab@localhost:5432/lab`, the local development database.
- `ORGSYNDB_ALLOWED_HOSTS`: the host names the site is reached by, separated by commas; required unless `ORGSYNDB_DEBUG` is true, when it defaults to `localhost,127.0.0.1`.
- `ORGSYNDB_DEMO`: a flag, default false, that permits writing the demo data (lab-demo "Demo data command").
- `ORGSYNDB_LANGUAGE`: the interface language (Interface language), `de` or `en`, `de` when unset or empty.
- `ORGSYNDB_SECURE_COOKIES`: a flag; when true, the session and CSRF cookies are sent over HTTPS only. Its default follows `ORGSYNDB_ADDRESS` (container-deployment "Web server and Compose file"): true when that address names a site the web server serves over HTTPS, that is, every address it lists either begins with `https://` or names a host, without the scheme `http://` and with a port other than 80; false when it is unset, empty or names any site served over plain HTTP, such as the default `:8080`.
- `ORGSYNDB_CSRF_TRUSTED_ORIGINS`: further origins a form may be posted from, separated by commas, each beginning with `http://` or `https://`; none when unset or empty. The site's own origin needs no entry.

A flag takes `1`, `true`, `yes` or `on` for true and `0`, `false`, `no` or `off` for false, regardless of case, and its default when unset or empty. A missing secret key or host list, a malformed flag, a trusted origin without one of those schemes, a language other than `de` and `en`, or a database URL of another scheme stops the start with a message naming the variable. A request forwarded with `X-Forwarded-Proto: https` counts as secure. The time zone is `Europe/Berlin`.

#### Scenario: Secret key required
- **WHEN** a test loads the settings without `ORGSYNDB_SECRET_KEY` and with `ORGSYNDB_DEBUG` unset
- **THEN** loading fails with a message naming `ORGSYNDB_SECRET_KEY`

#### Scenario: Requests through the proxy
- **WHEN** a test client with CSRF checks enforced posts the sign-in form to host `lab.example.org`, listed in `ORGSYNDB_ALLOWED_HOSTS`, with `X-Forwarded-Proto: https` and the origin `https://lab.example.org`, and once with the host `other.example.org`
- **THEN** the first is treated as secure and accepted, and the second answers 400

#### Scenario: Database URLs
- **WHEN** a test loads the settings with `ORGSYNDB_DATABASE_URL` set to `postgres://lab:secret@db:5432/lab`, to `sqlite:////tmp/x.sqlite3`, to `mysql://db/lab` and not at all
- **THEN** the first gives the PostgreSQL engine with name `lab`, user `lab`, password `secret`, host `db` and port `5432`, the second and the third fail naming `ORGSYNDB_DATABASE_URL`, and the fourth gives the PostgreSQL engine with name `lab` on `localhost`

#### Scenario: Demo flag
- **WHEN** a test loads the settings with `ORGSYNDB_DEMO` unset, set to `yes` and set to `maybe`
- **THEN** the first gives the flag false, the second true, and the third fails naming `ORGSYNDB_DEMO`

#### Scenario: Language
- **WHEN** a test loads the settings with `ORGSYNDB_LANGUAGE` unset, empty, set to `en` and set to `fr`
- **THEN** the first two give `de`, the third `en`, and the fourth fails naming `ORGSYNDB_LANGUAGE`

#### Scenario: Secure cookies follow the address
- **WHEN** a test loads the settings with `ORGSYNDB_ADDRESS` unset, set to `:8080`, to `http://lab.example.org`, to `lab.example.org:80`, to `lab.example.org`, to `https://lab.example.org` and to `lab.example.org:8443`, and once with `ORGSYNDB_ADDRESS` set to `:8080` and `ORGSYNDB_SECURE_COOKIES` set to `true`, and once with `lab.example.org` and `false`
- **THEN** the first four give insecure session and CSRF cookies, the next three secure ones, the one with the flag true secure ones and the one with the flag false insecure ones

#### Scenario: Trusted origins
- **WHEN** a test loads the settings with `ORGSYNDB_CSRF_TRUSTED_ORIGINS` unset, set to `https://lab.example.org, http://lab.local:8080` and set to `lab.example.org`
- **THEN** the first gives no trusted origin, the second the two origins, and the third fails naming `ORGSYNDB_CSRF_TRUSTED_ORIGINS`

#### Scenario: Sign-in over HTTPS with secure cookies
- **WHEN** a test client signs in through the proxy with `X-Forwarded-Proto: https` to host `lab.example.org` with secure cookies on
- **THEN** the sign-in succeeds and the session and CSRF cookies it sets are marked `Secure`
