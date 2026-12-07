## Context

The lab application grew up beside a static collection: procedures and
sequences written as Org or Markdown files in a Git repository hosted
by Forgejo, checked on push by a gate, built by a builder container
into a Hugo site with PDFs, and imported into the application through
a signed manifest. The application leans on that side in more places
than the import:

- the page shell reads the site's `hugo.toml` (title, menu) and
  `i18n/` strings, and serves the site's stylesheets and `site.js`;
- the interface language is the latest accepted import's;
- the registry keeps a snapshot with a digest under an advisory lock,
  waking the builder after each write the snapshot covers;
- the demo data loads the registry from a snapshot file and records an
  import of the demo collection from a stored manifest;
- task steps record the import they were planned with, procedures and
  sequences the import that last changed them;
- lab pages link procedures and sequences to the site's pages;
- accounts follow Forgejo's naming rules, and the lab is Forgejo's
  OpenID Connect provider.

The owner chose on 2026-12-07 to remove the whole static side first,
and to edit and show procedures in the application in the changes that
follow.

## Goals / Non-Goals

**Goals:**

- Remove everything that exists only for the static collection, in
  code, deployment, specs, tests, workflows and documents.
- Keep the application whole: every lab page keeps working, the demo
  data keeps writing the same procedures, sequences, tasks and routes,
  and the browser suite stays green.
- Keep `procedure`, `procedure author`, `scope entry`, `entry
  substance`, `sequence` and `step` as rows the application owns.

**Non-Goals:**

- Editing, showing, searching or printing procedures in the
  application (the next changes).
- Reworking the procedure model beyond dropping the import's fields:
  `status`, `withdrawn`, `general`, `title_de` and the scope entries'
  signatures stay as they are until the editing change redesigns them.
- The registry's human-typed keys; they go in a later change of the
  series.
- Moving `webapp/` to the repository root (the last change).

## Decisions

**One change for the whole removal.** The pieces depend on each other
(Forgejo's hooks call the builder, the builder calls the import, the
import fills the rows the shell's language reads), so removing any of
them alone means rewriting code a later step deletes. Rejected:
removing Forgejo first, as first planned, which would have trimmed the
1,600-line builder only to delete it.

**Shell assets move, unchanged, into `orgsyndb_web`.** `tokens.css`,
`base.css`, `screen.css`, `print.css` and `site.js` move to
`webapp/orgsyndb_web/static/site/`, so their URLs under
`/lab/static/site/` stay. Rules and script parts that only the
removed pages used (catalogue, procedure pages, search, home page) are
dropped when no template or script of the application uses their
selectors. Rejected: folding them into `lab.css` now, a restyling the
change does not need.

**The navigation is defined in the application.** A list in
`orgsyndb_web` gives each entry its label (a translated string), URL,
group and section paths, in the menu's current order less the
collection's group (`Sequenzen`, `Verfahren`) and the static pages.
The site title, the toggle and the navigation's label become
translated strings of the application. Rejected: keeping a TOML menu
file, a second format for one list.

**The search form goes with the catalogue it searched.** The editing
and showing changes bring a search back where procedures are listed.

**Procedures and sequences are named, not linked.** Until the
application shows them, a lab page renders a procedure or sequence as
it does now, but as plain text, keeping the withdrawn mark. Rejected:
keeping links to `/procedures/<id>/`, which would answer 404.

**The page's interface strings move into the translations.** The
site title, the toggle, the navigation's label and labels, and the
copy button's label and messages on the substance page become Django
translations; `site_string` goes. `site.js` keeps the sidebar toggle's
state, the print buttons, the copy button and the page-address
replacement.

**The interface language becomes a setting.** `ORGSYNDB_LANGUAGE`,
`de` or `en`, default `de`, replaces the latest accepted import's
language, for the pages and for the demo data's texts. The collection's
language was an operator's choice too, so the choice stays with the
operator; tests choose English through the setting. Rejected: fixing
German and dropping the English translations, which would break every
English scenario for no gain before the import of the lab's own data.

**The wake-up and the digest go; the locked writes stay.**
`lock.hold()` still serializes article numbering, item creation and
task saves, and a substance's partial save (which reads the stored
molfile under it) relies on full saves taking the same lock.
`LockedWrites`, `LockedQuerySet` and `AccountManager` stay, taking
`lock.hold()`, also because existing migrations name them;
`hold_covered()` becomes `hold()`, and `wake.py` and the snapshot's
digest go, which existed only so the builder saw a consistent
registry. Rejected: dropping the locked writes, which would break
migration loading and the substance's derived fields under
concurrent saves.

**The demo writes its rows directly.** `webapp/demo/manifest.json`
becomes `webapp/demo/procedures.json`, holding the procedures and
sequences the manifest held, and the seed saves the rows with the
models' own validation. `webapp/demo/registry.json` stays as the
registry's demo data, loaded by the demo package itself.

**Access tokens go.** Their only reader was the ID endpoint.

**Accounts drop Forgejo's rules.** User names keep their pattern,
uniqueness regardless of case and immutability, since lab records and
the demo name accounts by them; the reserved names and the
case-insensitive uniqueness of email addresses go. The cookie path
`/lab/` stays: the application is served under it.

**Deployment.** `web` runs the official Caddy image with the Caddyfile
mounted read-only and the volume `caddy` at `/data/caddy`, Caddy's data
directory there, which is the layout the volume already has, so
existing certificates carry over; a host name still needs ports 80 and
443 from the operator's override; the site block
answers `/` with a redirect to `/lab/` and forwards `/lab/*` to the
application. The builder image, `data`, `pushes`, `forge` and
`forge-control` volumes go. A backup holds `lab.dump` and the settings;
a restore, with every service but `db` stopped, loads the database.

**The deployment's tests move into the application's suite.**
`tests/test_deploy.py`, `tests/test_backup.py` and
`tests/test_backup_compose.py` move to `webapp/tests/`, keeping only
what still applies, so that `Lab application` runs them; its workflow
also triggers on `deploy/**`.

**Migrations are generated.** Dropping `Import`, `IssuedId`,
`last_import`, `source` and `planned_import` is a generated schema
migration (no data migration before 1.0). Removing `oauth2_provider`
from the installed apps leaves its tables in an existing database;
the demo is reseeded from an empty database when it is next deployed.

## Risks / Trade-offs

- [Between this change and the showing change the application has no
  procedure pages] → `main` and the demo move only when the owner asks;
  the owner checks this change on a local or test deployment.
- [The stylesheet pruning removes a rule a lab page still uses] → the
  browser suite and the owner's browser check cover the lab pages;
  a rule is dropped only when no template or script names its
  selector.
- [A large diff is hard to review] → the review reads it by area:
  deployment, shell, collection and demo, specs, documents.

## Migration Plan

The owner's test server keeps running `main` until the owner moves it.
On redeploying: take a backup, `docker compose down`, pull, remove the
volumes `data`, `pushes`, `forge` and `forge-control`, drop the
database `forge` and the role `forge`, start again; with
`ORGSYNDB_DEMO`, reseed with `demo_data --replace`.
