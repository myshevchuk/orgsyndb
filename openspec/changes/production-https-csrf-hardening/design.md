## Context

`deploy/compose.yaml` gives every service `orgsyndb.env`, so the
application sees `ORGSYNDB_ADDRESS`, Caddy's site address. Caddy
serves HTTPS on its own for an address that names a host, unless the
address has the scheme `http://` or the port 80; the default `:8080`
names no host and is plain HTTP. Requests reach Django with
`X-Forwarded-Proto`, which `SECURE_PROXY_SSL_HEADER` already trusts,
so Django's CSRF origin check accepts the site's own HTTPS origin.

## Goals / Non-Goals

**Goals:** secure cookies on HTTPS deployments without a step the
operator can forget; plain-HTTP deployments keep signing in; a way to
trust further origins.

**Non-goals:** HSTS (an opt-in for later: it would lock a host out of
HTTP for the max-age), `SECURE_SSL_REDIRECT` (Caddy redirects already),
Caddyfile changes.

## Decisions

- **Default from the address, flag to override.** `secure_address()`
  is a pure function of `ORGSYNDB_ADDRESS`, applying Caddy's rule to
  each address the value lists (separated by commas or spaces): HTTPS
  when it begins with `https://`, or has no `http://` scheme, names a
  host (does not begin with `:`) and its port is not 80. Every address
  must qualify, since a cookie marked `Secure` is lost on any HTTP one.
  `ORGSYNDB_SECURE_COOKIES` overrides the result for a deployment that
  terminates TLS elsewhere, in front of `:8080`; that also needs a
  Caddyfile trusting the front proxy, or Django never sees HTTPS. A
  list mixing a host name with a hostless address on one port counts
  as plain HTTP, though Caddy may serve it over TLS: the cookies stay
  usable, and the flag covers that case.
- **Rejected: `SESSION_COOKIE_SECURE = not DEBUG`.** It would lock
  every default `:8080` deployment out of signing in.
- **Rejected: an explicit flag defaulting to false.** An HTTPS
  deployment that forgets it keeps insecure cookies, the gap this
  closes.
- **Rejected: deriving trusted origins from the allowed hosts.** The
  site's own origin is accepted already; another origin is a decision
  the operator states.

## Risks / Trade-offs

- An operator who points `ORGSYNDB_ADDRESS` at a host name but reaches
  the site over HTTP through another path would lose sign-in; setting
  `ORGSYNDB_SECURE_COOKIES=false` restores it, and the README says so.
