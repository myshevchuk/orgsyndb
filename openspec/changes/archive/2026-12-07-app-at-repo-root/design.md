## Context

`webapp/` holds the Django project (`pyproject.toml`, `uv.lock`,
`manage.py`, eleven packages, `tests/`, `docs/database-schema.html`).
The repository root holds `deploy/`, `docs/`, `openspec/`, `ideas/`,
README and `AGENTS.md`. Paths into `webapp/` appear in the specs (16),
README (16), `AGENTS.md` (5), the CI workflows (12), the Dockerfile and
its ignore file, `.gitignore`, the tests (`REPO / "webapp" / …`,
`parents[2]`) and two settings modules (`WEBAPP`).

## Goals / Non-Goals

**Goals:** the project at the root, every reference to `webapp/`
gone except the archived changes and `deploy/webapp/`, an image no
larger in content than before.

**Non-Goals:** renaming `deploy/webapp/`, renaming packages, changing
the CI jobs beyond their directory and triggers.

## Decisions

- **`git mv`, one commit.** Moving the tree in its own commit keeps
  `git log --follow` and blame working; the reference updates follow
  in separate commits.
- **`docs/` is shared.** `webapp/docs/` held only the generated
  diagram; it moves into the root `docs/` beside the planning manuals.
  The diagram command's default output follows from the project root,
  which is now the repository root.
- **An allowlist for the image.** With the build context and the
  project both at the root, a `COPY .` would take whatever the context
  holds. `Dockerfile.dockerignore` already starts from `*`; it admits
  `pyproject.toml`, `uv.lock`, `manage.py` and each package by name.
  A new package must be added there, and the image test fails for a
  package directory the list misses.
- **CI triggers by what the application reads.** `Lab application`
  ignores `openspec/**`, `ideas/**` and Markdown files instead of
  listing the packages, so a new package is covered without an edit.
- **`WEBAPP` becomes `ROOT`.** The settings constant names the project
  root; after the move the old name would mislead.

## Risks / Trade-offs

- A package missing from the allowlist leaves the image without it →
  the image test compares the allowlist with the package directories.
- Local tools pointing at `webapp/.venv` stop working → README and
  `AGENTS.md` name the root; the operator runs `uv sync` once.
