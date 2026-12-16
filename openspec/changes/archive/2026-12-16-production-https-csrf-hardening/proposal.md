## Why

Behind Caddy with a host name the site is served over HTTPS, yet the
session and CSRF cookies are sent without `Secure`, so a browser would
also send them over plain HTTP. A deployment that posts forms from
another origin, such as a second host name behind another proxy, has
no way to trust it. Both are settings an operator expects to control.

## What Changes

- New flag `ORGSYNDB_SECURE_COOKIES` sets Django's
  `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE`. Its default follows
  `ORGSYNDB_ADDRESS`: secure when Caddy serves that address over HTTPS,
  insecure for the default `:8080` and other plain-HTTP addresses, so
  a LAN deployment over HTTP still signs in.
- New list `ORGSYNDB_CSRF_TRUSTED_ORIGINS` sets `CSRF_TRUSTED_ORIGINS`;
  each entry must begin with `http://` or `https://`.
- `deploy/orgsyndb.env.example` and the README's Settings and HTTPS
  sections name both.

No HSTS, no HTTPS redirect in the application (Caddy redirects), and
no change to the Caddyfile.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: Settings from the environment gains the two settings.
- `container-deployment`: the example settings name them.

## Impact

- `src/orgsyndb/config.py`, `src/orgsyndb/settings.py`
- `deploy/orgsyndb.env.example`, `README.md`
- `src/tests/test_config.py`, `src/tests/test_deploy.py`
