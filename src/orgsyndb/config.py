"""The settings the environment decides, read without touching Django's
settings machinery."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

ROOT = Path(__file__).resolve().parent.parent
DEBUG_SECRET_KEY = "django-insecure-orgsyndb-debug-only"
DEBUG_HOSTS = ["localhost", "127.0.0.1"]
LOCAL_DATABASE = "postgres://lab:lab@localhost:5432/lab"
TRUE = ("1", "true", "yes", "on")
FALSE = ("0", "false", "no", "off")


def flag(environ: Mapping[str, str], name: str, default: bool) -> bool:
    """Return the flag NAME of ENVIRON, or DEFAULT when it is unset or
    empty.

    Accept ``1``,
    ``true``, ``yes`` and ``on`` for true, ``0``, ``false``, ``no`` and
    ``off`` for false. Raise ImproperlyConfigured naming NAME for any
    other word.
    """
    value = environ.get(name, "").strip().lower()
    if not value:
        return default
    if value in TRUE:
        return True
    if value in FALSE:
        return False
    raise ImproperlyConfigured(f"{name} must be true or false: {value}")


def database(url: str) -> dict[str, Any]:
    """Return Django's settings of the database named by URL.

    URL is ``postgres://<user>:<password>@<host>[:<port>]/<name>``, also
    with the scheme ``postgresql``. User name
    and password may be percent-encoded. Raise ImproperlyConfigured
    naming ``ORGSYNDB_DATABASE_URL`` for another scheme, or when the URL
    names no database.
    """
    name = "ORGSYNDB_DATABASE_URL"
    parts = urlsplit(url)
    if parts.scheme not in ("postgres", "postgresql"):
        raise ImproperlyConfigured(
            f"{name} must start with postgres://: {url}")
    database_name = unquote(parts.path.lstrip("/"))
    if not database_name:
        raise ImproperlyConfigured(f"{name} names no database: {url}")
    try:
        port = parts.port
    except ValueError:
        raise ImproperlyConfigured(f"{name} has a malformed port: {url}"
                                   ) from None
    return {"ENGINE": "django.db.backends.postgresql",
            "NAME": database_name,
            "USER": unquote(parts.username or ""),
            "PASSWORD": unquote(parts.password or ""),
            "HOST": parts.hostname or "",
            "PORT": "" if port is None else str(port)}


def secure_address(address: str) -> bool:
    """Tell whether Caddy serves the site ADDRESS over HTTPS.

    ADDRESS lists one or more site addresses, separated by commas or
    white space. It is served over HTTPS when every address has the
    scheme ``https://``, or names a host without the scheme ``http://``
    and with a port other than 80, schemes in any case and an IPv6
    host bare or in brackets. An empty ADDRESS, or one that names no
    host, such as ``:8080``, is not.
    """
    sites = address.replace(",", " ").split()
    if not sites:
        return False
    for site in sites:
        scheme, found, rest = site.partition("://")
        if not found:
            scheme, rest = "", site
        scheme = scheme.lower()
        if scheme == "https":
            continue
        if scheme == "http" or rest.startswith(":"):
            return False
        authority = rest.partition("/")[0]
        if authority.startswith("["):
            port = authority.partition("]")[2].removeprefix(":")
        elif authority.count(":") == 1:
            port = authority.partition(":")[2]
        else:
            port = ""
        if port.isdigit() and int(port) == 80:
            return False
    return True


def origins(environ: Mapping[str, str]) -> list[str]:
    """Return the origins ``ORGSYNDB_CSRF_TRUSTED_ORIGINS`` of ENVIRON
    lists, separated by commas, or none when it is unset or empty.

    Raise ImproperlyConfigured naming the variable for an origin that
    does not begin with ``http://`` or ``https://``.
    """
    name = "ORGSYNDB_CSRF_TRUSTED_ORIGINS"
    found = [origin.strip() for origin in environ.get(name, "").split(",")
             if origin.strip()]
    for origin in found:
        if not origin.startswith(("http://", "https://")):
            raise ImproperlyConfigured(
                f"{name} must list origins beginning with http:// or "
                f"https://: {origin}")
    return found


def settings_from(environ: Mapping[str, str]) -> dict[str, Any]:
    """Return the settings ENVIRON decides, by their Django names.

    The result holds ``DEBUG`` from ``ORGSYNDB_DEBUG``, ``SECRET_KEY``
    from ``ORGSYNDB_SECRET_KEY``, ``ALLOWED_HOSTS`` from the
    comma-separated ``ORGSYNDB_ALLOWED_HOSTS``, ``DATABASES`` from
    ``ORGSYNDB_DATABASE_URL`` (by default ``LOCAL_DATABASE``, the local
    development database), ``ORGSYNDB_DEMO`` from the flag of that name,
    whether to write demo data, and ``ORGSYNDB_LANGUAGE``, the
    interface language, German when unset or empty.
    ``SESSION_COOKIE_SECURE`` and ``CSRF_COOKIE_SECURE`` come from the
    flag ``ORGSYNDB_SECURE_COOKIES``, by default whether Caddy serves
    ``ORGSYNDB_ADDRESS`` over HTTPS (see ``secure_address``), and
    ``CSRF_TRUSTED_ORIGINS`` from ``ORGSYNDB_CSRF_TRUSTED_ORIGINS`` (see
    ``origins``). With debug on, the secret
    key and hosts may be omitted. Raise ImproperlyConfigured naming the
    variable when a setting is invalid or a required value is missing.
    """
    debug = flag(environ, "ORGSYNDB_DEBUG", False)
    secret_key = environ.get("ORGSYNDB_SECRET_KEY", "").strip()
    if not secret_key:
        if not debug:
            raise ImproperlyConfigured(
                "ORGSYNDB_SECRET_KEY is not set; set it to a long random "
                "text, or set ORGSYNDB_DEBUG=true for development")
        secret_key = DEBUG_SECRET_KEY
    hosts = [host.strip() for host in
             environ.get("ORGSYNDB_ALLOWED_HOSTS", "").split(",")
             if host.strip()]
    if not hosts:
        if not debug:
            raise ImproperlyConfigured(
                "ORGSYNDB_ALLOWED_HOSTS is not set; list the host names "
                "the site is reached by, separated by commas")
        hosts = list(DEBUG_HOSTS)
    url = environ.get("ORGSYNDB_DATABASE_URL", "").strip() \
        or LOCAL_DATABASE
    language = environ.get("ORGSYNDB_LANGUAGE", "").strip() or "de"
    if language not in ("de", "en"):
        raise ImproperlyConfigured("ORGSYNDB_LANGUAGE must be de or en")
    secure = flag(environ, "ORGSYNDB_SECURE_COOKIES",
                  secure_address(environ.get("ORGSYNDB_ADDRESS", "")))
    return {
        "DEBUG": debug,
        "SECRET_KEY": secret_key,
        "ALLOWED_HOSTS": hosts,
        "DATABASES": {"default": database(url)},
        "ORGSYNDB_DEMO": flag(environ, "ORGSYNDB_DEMO", False),
        "ORGSYNDB_LANGUAGE": language,
        "SESSION_COOKIE_SECURE": secure,
        "CSRF_COOKIE_SECURE": secure,
        "CSRF_TRUSTED_ORIGINS": origins(environ),
    }
