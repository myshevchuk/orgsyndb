# Instructions for coding agents

## Planning

This repo uses OpenSpec

## Branches

- `develop` is the working branch. Commit work that needs no proposal
  on `develop`. A change's branch starts from `develop`; archive the
  change on its branch, then squash-merge it into `develop`.
- Move stable `main` only when the owner asks, by fast-forward to a
  commit of `develop`. Never commit on `main` or squash into it.
- GitHub's default branch is `main`, so open pull requests with
  `--base develop`.
- Both branches reject force-pushes, deletion, merge commits and
  unsigned commits.

## Tests

Run the lab application suite with `uv run pytest` at the repository
root. A full run takes minutes, so it happens once per change, and on CI.

- While working, run only the tests of the area the change touches:
  the test files named for it (`src/tests/test_inventory_*.py` for
  the inventory), and those of anything shared that it edits, such as
  the page shell, `lab.css` or `lab.js`. Run them
  serially.
- Take the baseline from CI, not from a local run: `gh run list
  --commit <sha>` for the commit the branch grew from. Run a full
  suite locally only when CI has no result for that commit or reports
  a failure. Run it with `uv run pytest -n auto` at the repository root.
- `Lab application` runs on every push except those changing only
  `openspec/**`, `ideas/**` or Markdown files. Superseded change-branch
  runs cancel automatically.
- For a change branch: archive the change on the branch once its area
  tests pass, push once, and wait for `Lab application` with
  `gh run watch`. When it is green and `develop` has not moved,
  squash-merge into `develop` with `[skip ci]` in the commit body so
  the identical tree is not tested twice. If `develop` moved, rebase
  onto `develop` first, push once, wait for green, then squash-merge
  with `[skip ci]`.
- `Demo data (informational)` runs the tests that write the demo data
  set (`-m demo_data`) when the application's Python code changes; it
  never blocks a merge, but a red run is fixed before the demo is next
  reseeded.
- Work committed directly on `develop` is checked by `Lab application`
  after the push; a red run there is fixed before anything else.
- A delegated stage, such as the test writer or an implementer, runs
  only the area's tests, never a full suite; its brief names the files.

## Committing

This repo uses Conventional Commits

Commit subjects should be at most 50 characters long, wrap commit bodies at 72 characters

## AI attribution

Use a custom commit trailer of the form:

Model: model-generation

## Specs and documentation

Specs say what the software does and when, not how it came to be.
Record rationale or history only when the software cannot be
understood or work correctly without it.

- Do not keep transient material in the repository: design drafts,
  mock-ups, decision logs or notes to yourself. Create such files only
  when the owner asks for them.
- When a file or directory is deleted, remove the references to it from
  the living specs (`openspec/specs/`) and documentation. Archived
  changes under `openspec/changes/archive/` record what was true when
  they were made; leave them as they are.
- The product is an early alpha with no users. Do not add backward
  compatibility, migration guides or deprecation paths.

## Mock-ups

- Present UI designs to the owner as interactive HTML mock-ups by
  default (2026-12-13). When asked for mock-ups, build static pages
  that open in a browser without a server. Copy `lab.css` and the
  site's CSS tokens so pages match the app in light and dark mode.
- Keep this transient material outside the repository in the workspace
  directory the owner names.
- Give every mock-up a card on the index page. End the index with a
  table of open questions with columns for area, question and options
  shown.
- Put a bar above each mock-up with preset or state switches and links
  to compare variants and return to the index. Show two contrasting
  variants for each open decision.
- Use the app's real German labels and realistic demo data on screen.
  Write titles, bar text, notes and the index in English, mark them
  `lang="en"` and quote UI labels in German.
- Below each mock-up, say what it shows and ask its open questions,
  each starting with `Open –`.

## Documents for people

How a document is written depends on its kind:

- **Technical references** serve the application's developers and
  operators, and are closer to code comments than to a manual. They
  include the generated table diagram
  `docs/database-schema.html` and any other strictly technical
  file, such as installation instructions or a command reference kept
  in a file of its own. They are in English only.
- **`README.md`**, **`CHANGELOG.md`** and similar developer-oriented documents
  stay in English only.
- In-app documentation and help such as user guides, tutorials, glossaries
  and other end-user prose default to German unless stated explicitely otherwise.
