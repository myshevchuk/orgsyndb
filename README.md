# OrgSynDB

OrgSynDB is an in-house lab application for tracking synthesis orders,
lab stock and deliveries. Use it to find substances and register paper
lab notebooks, record batches and vessels, and plan syntheses based on
stock and consumption. The inventory covers end products, intermediates
and commercial chemicals. It counts containers ready to deliver by
batch, including containers whose batch is unknown, and records which
batches and vessels supply material for filling.

The application uses Django, a Python web framework, and stores its
records in PostgreSQL. Open `/` for the lab overview. You can read
lab records without signing in. Sign in to change records in the browser.

## Container deployment

Run the application from a checkout with Docker Compose. The services
read their settings from `deploy/orgsyndb.env`.

| Service | Role |
|---|---|
| `web` | Runs the official Caddy image. It forwards every request to `app`. The Caddy configuration is mounted read-only and the `caddy` volume stores certificates. |
| `db` | Runs PostgreSQL 18 and keeps the lab records in the `db` volume. |
| `app` | Runs the lab application. Compose builds its image from this checkout and starts it once `db` is healthy. |
| `backup` | Writes scheduled backup sets to `deploy/backups/` on the host. |
| `restore` | Restores a backup on demand. The `restore` profile keeps it out of a regular startup. |

### Set up the services

From the repository root, copy the example settings.

```sh
cd deploy
cp orgsyndb.env.example orgsyndb.env
```

In `orgsyndb.env`, choose the database user, password and name in
`POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB`. Use the same
credentials in `ORGSYNDB_DATABASE_URL`, with `db` as the host. List the
host names people use to reach the application in
`ORGSYNDB_ALLOWED_HOSTS`, separated by commas.

Generate a random key and put it in `ORGSYNDB_SECRET_KEY`.

```sh
openssl rand -hex 32
```

Git ignores the settings file and `deploy/backups/`. From `deploy/`,
build and start the services.

```sh
docker compose up -d --build
```

The build installs dependencies from the lock file and collects the
application's static assets. On startup, `app` applies pending database
migrations and runs `demo_data --if-empty` before serving requests.
Check startup with `docker compose logs app`. Open
`http://<server>:8080/` with the host name from your settings, then
[create the first account](#first-account-and-orders).

### Settings

Start with the [example settings file](deploy/orgsyndb.env.example).

| Setting | Default or example | Meaning |
|---|---|---|
| `POSTGRES_USER` | `lab` in the example | Database user. |
| `POSTGRES_PASSWORD` | Choose your own | Database password. |
| `POSTGRES_DB` | `lab` in the example | Database name. |
| `ORGSYNDB_DATABASE_URL` | Set for deployment | `postgres://<user>:<password>@db:5432/<database>`. Percent-encode special characters in the user name or password in the URL. |
| `ORGSYNDB_SECRET_KEY` | Required for deployment | Django's secret key. |
| `ORGSYNDB_ALLOWED_HOSTS` | `localhost,127.0.0.1` in the example | Comma-separated host names people use to reach the application. |
| `ORGSYNDB_DEBUG` | `false` | Shows detailed errors. Use for local development. |
| `ORGSYNDB_LANGUAGE` | `de` | Interface language. Use `de` for German or `en` for English. It also sets the language of free text when writing demo records. |
| `ORGSYNDB_ADDRESS` | `:8080` | Caddy's site address. A host name enables HTTPS. |
| `ORGSYNDB_SECURE_COOKIES` | Follows `ORGSYNDB_ADDRESS` | Sends the sign-in and form cookies over HTTPS only. On by default when `ORGSYNDB_ADDRESS` is a host name served over HTTPS. |
| `ORGSYNDB_CSRF_TRUSTED_ORIGINS` | None | Comma-separated further origins that may post forms, such as `https://lab.example.org`. The site's own address needs no entry. |
| `ORGSYNDB_APP_UPSTREAM` | `app:8000` | Address to which Caddy forwards every request. |
| `ORGSYNDB_ACCESS_LOG` | `discard` | Use `stdout` for the service logs or `file /data/caddy/access.log` for a file in the Caddy volume. |
| `ORGSYNDB_DEMO` | `false` | Permits writing demo records on a test deployment. Set it to `true` to seed an empty database on startup. |
| `ORGSYNDB_BACKUP_HOURS` | `24` | Hours between backup sets. Use a whole number of at least 1. |
| `ORGSYNDB_KEEP_BACKUPS` | `14` | Number of newest backup sets to keep. Use a whole number of at least 1. |

Apply changes to the environment with `docker compose up -d` from
`deploy/`.

### HTTPS

The default Caddy address serves HTTP on port 8080. To serve HTTPS,
set `ORGSYNDB_ADDRESS` to the host name and include it in
`ORGSYNDB_ALLOWED_HOSTS`. Publish ports 80 and 443 for `web` in a
Compose override.

```yaml
services:
  web:
    ports:
      - "80:80"
      - "443:443"
```

With a host name, the application marks its cookies as secure, so
browsers send them over HTTPS only. If people also reach a host name
over plain HTTP, set `ORGSYNDB_SECURE_COOKIES=false`, or they cannot
sign in there. If TLS ends at another proxy in front of port 8080,
mount your own Caddyfile that trusts that proxy's forwarded headers
(`trusted_proxies`), so the application sees HTTPS, and set
`ORGSYNDB_SECURE_COOKIES=true`.

Caddy keeps its certificates in the `caddy` volume. To supply your own
Caddy configuration, mount it read-only at `/etc/caddy/Caddyfile` and
preserve the forwarding of every path to `app`.

### First account and orders

To create the first administrator account, run this from `deploy/`:

```sh
docker compose exec app python manage.py createsuperuser
```

The command asks for a user name, email, initials and password. User names
must be unique regardless of case and contain at most 40 ASCII letters
and digits, with single dots, hyphens or underscores between them. The
first and last characters must be letters or digits. Choose the user name
before creating the account. The admin shows it read-only after creation.
Initials must be unique regardless of case and contain one to five letters
or digits. The app stores them in upper case. An email address is optional.

Sign in at `/admin/` to create further accounts. The admin requires staff
status. You can assign orders to an account without a usable password
for a person who never signs in. Users change their own password through
their initials at the sidebar's foot, at `/accounts/password/`. In narrow
windows, the initials sit beside the site title.

You cannot delete accounts in the admin, so their names stay on the order
history they wrote. To remove someone's access, deactivate their account
by clearing its **Active** flag in the admin.

Open `/` for the [lab overview](#lab-overview). Its **Aufträge**
(**Orders**) link opens the order list on the tab of the same name.
You can also open `/orders/` directly. Signing in leads to the same list.
The interface uses the language set by `ORGSYNDB_LANGUAGE`.

Links and buttons that open forms for entering, editing, booking or
reversing lab data show them in a dialog over the current page. This
includes lists, details panes, record pages, the planning list, order
stages and the open-delivery list. Each form keeps its own URL. You get
the full form page when you open the link in a new tab or reload the
form URL. Sign-in and admin forms use full pages.
If you open a form from a page while signed out, the lab takes you to
the sign-in page.

Fields that are always required carry `*`, with `* Pflichtfeld`
(`* Required field`) in the footer. If the lab finds errors in your input
or refuses a booking, the form stays open. A summary above the fields
lists the errors and links each field error to its field.

If the server rejects a save request or gives no answer within 30 seconds,
the dialog stays open with your input and shows **Speichern fehlgeschlagen**
(**Saving failed**) at the top. If your session has ended when you try to
save or open a sub-dialog, the dialog keeps your input and shows
**Sitzung abgelaufen** (**Session expired**) at the top. Choose
**In neuem Tab anmelden** (**Sign in in a new tab**). Once you sign in
there, you can save your input in the original dialog.

Every drop-down choice among records is searchable, including substances,
items, batches, vessels, order runs, accounts, synthesis sequences and
vocabulary terms. When you open a form, each searchable list starts
closed with an empty search, even if its field has focus or a selection.
Click the field, type into it or press ↓ to open the list. Type any part
of an entry to filter it.
A substance choice shows `<name> · <article number> · ID <id>` and
omits the article number when there is none. Choices such as a unit or
a priority stay plain drop-downs. You can choose an optional
field's empty entry again, such as `–` or `unbekannt`.
Beside a field, an inline button such as **+ Neue Substanz** (**+ New
substance**) follows **oder** (**or**) and opens a sub-dialog.
When an action fixes a record, the form hides its field and any button
beside it for creating a record. The form always saves with the fixed
record.
To close without saving, choose **Abbrechen**
(**Cancel**) or the close button, or press Escape. If focus is in an
open searchable list, the first Escape closes the list and keeps the
dialog open. If you have changed the form, the dialog asks you to choose
**Weiter bearbeiten** (**Keep editing**) or **Änderungen verwerfen**
(**Discard changes**) before it closes.

A successful save closes the dialog and updates the page in place with a
confirmation, keeping your filters, view and scroll position. When you
create an item, batch, vessel, delivery note, order or substance from its
own main list, the list selects the new record if it appears after the
update. Otherwise it keeps the previous selection while that record is
visible. If the selected record lies outside the visible rows, the list
scrolls it into view without moving the page.

Each order has a number such as `P-001`, the substance it makes, priority,
assignee, planned and actual start dates, an end date, calculated progress,
and a note. Its stages follow the order of the synthesis. A stage is carried
out in one or more runs, each a separate attempt. Use tasks to track work
such as analytics, filling and reporting for the order, a stage or a run.

An order is **Verworfen** (**Cancelled**) when its cancelled flag is set.
Otherwise, a set failed flag makes it **Fehlgeschlagen** (**Failed**).
For the remaining orders, dates determine whether they are planned,
running or ended. An order in the **Abgeschlossen** (**Ended**) state shows
**Nacharbeit** (**Follow-up**) and stays in the active list while it has
open tasks. The order list's **Status** (**State**) filter offers each
state, **Fehlgeschlagen** (**Failed**) included, besides **Aktiv**
(**Active**), **Nacharbeit** and **Alle** (**All**).

A batch records one substance from one source. An order's batches are the
ones its runs record. A **product batch** contains the order's own
substance and comes from a run that has not failed. The order list's
**Charge** (**Batch**) column shows the product batch numbers, and the
order page links to their records.

To plan a synthesis, sign in and choose **Neuer Auftrag** (**New order**)
on the order list to start with an empty substance field. To plan for a
specific substance, choose **Synthese planen** (**Plan synthesis**) on
the substance page or on a related article or item page. The dialog
fixes the substance and hides its field and **+ Neue Substanz**
(**+ New substance**) button.
You can still choose **Mit Syntheseweg** (**With a route**) or
**Ohne Syntheseweg** (**Without a route**). The sequence list offers only
usable sequences that make the fixed substance.

On the page of a usable synthesis sequence, **Synthese planen** fixes the
sequence, the substance it makes and the route. The dialog hides the
sequence field and the route switch. You can still choose
**Beginn ab Stufe** (**Start at step**).

When the link names a substance that has an article, the line under the
heading shows the substance name and the article number, if it has one.
When the forecast provides them, the line also shows
**Reichweite** (**Runway**), how many days the stock is expected to last,
and **Spätester Start** (**Latest start**), the latest date to begin the
synthesis. When you open the dialog from a sequence page, the line shows
the sequence ID and title. A fixed substance without an article shows
just its name there.

When **Substanz** (**Substance**) is available, choose a substance from the
[substance registry](#substance-registry). Type any part of the label to
filter the list, then choose a match. The search ignores case and orders
matches by displayed name, then by ID when names match.
When the registry contains lab-made substances, the picker shows them
by default when you create or edit an order. Tick
**Alle Substanzen anzeigen** (**Show all substances**) to see every
registered substance. The box starts checked if the form opens with
another substance selected. Clearing it keeps your current selection
available. The dialog hides the box when the substance is fixed.

If you can choose a substance and the one you need is missing, choose
**oder + Neue Substanz** (**or + New substance**). Save it in the
sub-dialog to select it in the order form.

Choose **Mit Syntheseweg** (**With a route**) to use a synthesis sequence
or **Ohne Syntheseweg** (**Without a route**) to create an order without
stages.
The dialog starts in **Mit Syntheseweg** by default. When it opens with
only a substance, it selects the usable sequence with the lowest ID
that makes the substance. If there is no match, it starts in **Ohne
Syntheseweg**.

In **Mit Syntheseweg**, choose a usable sequence by ID and title in
**Sequence** (**Syntheseweg**). With a substance selected, the list only
offers sequences that make it. If you choose a sequence with
**Substance** empty, the dialog fills in the substance the sequence makes.
See [Procedures and synthesis sequences](#procedures-and-synthesis-sequences)
for what makes a sequence usable.

**Beginn ab Stufe** lists the chosen sequence's steps in order, with each
step's procedure ID and title. You can choose step 1 or any step whose
preceding step makes an intermediate held in an open vessel. For each
intermediate in stock, the dialog links its name to its stock and shows
the amount and number of batches. The dialog suggests the last step you
can choose, or step 1 if none of the intermediates is in stock. Choosing
another sequence updates the list and its suggested start step.

The order skips the earlier steps so you can use their product from
stock. It gets one stage per sequence step from your starting point,
in the same order.
For an order without a sequence, the app stores the start step as 1.
To add stages to an order created with **Ohne Syntheseweg**, use
**+ Stufe** (**+ Stage**) on the order page after saving.

Open **Standard-Aufgaben** (**Default tasks**) and keep the boxes
ticked for the work you want to add. When the order has stages,
**Analytik** (**Analytics**) goes under the run of the last stage, and
**Abfüllen** (**Filling**) goes directly under that stage.
For an order without stages, these two boxes are disabled.
**Bericht** (**Report**) and **QC-Liste** (**QC list**, for quality control)
go directly under the order. When the form opens with a substance that
has an article, all available boxes start ticked. Otherwise, the
**Abfüllen** and **QC-Liste** boxes start clear. The default **Analytik**
comes with its standard checklist. You can set the item and container
count for the default **Abfüllen** after saving the order.

To link directly to the new-order form, use `/orders/new/?substance=<id>`
with the numeric ID shown on the substance's page. You can also use
`/orders/new/?sequence=SEQ-0001` to select a usable sequence and its
target substance. To specify all three fields, use
`/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=2` with the
sequence's target substance ID for `<id>`. If you supply both IDs, the
dialog uses the sequence from the link only if it is usable and makes
that substance. The dialog keeps the supplied start step if it can be
chosen. If you omit `start_step` or supply an unavailable step, the
dialog suggests a start from stock when it selects a sequence.

Search the order list by order number, the substance's name in either
language, the number of a batch its runs recorded, or the order's note.
The list has no column for the order-level **Bericht** and **QC-Liste**
tasks; the order's page shows them, and an ended order with one still
open is marked **Nacharbeit**.

Choose **Bearbeiten** (**Edit**) in the order's details pane or on its
page to change **Priorität** (**Priority**), **Bearbeitung**
(**Assignee**) or **Notiz** (**Note**). You can change **Substanz**
(**Substance**) on an order without a sequence until a run makes a
batch, provided no **Abfüllen** (**Filling**) task names an item. An
order with a sequence must keep the sequence's target substance.

Each stage from a sequence records the scope entry it carries out. A
**scope entry** is one combination of substrates and products in a
procedure. You choose the sequence only when you create the order. The
edit form shows the sequence ID and offers **Beginn ab Stufe**
(**Start at step**) only for a planned order with a sequence.
The form uses the same step list as the new-order form and selects the
saved step. You can keep that step even if its intermediate is out of
stock.

Changing the start step plans the stages anew. The sequence must still
be usable, make the order's substance and have at least that many steps.
The app checks stock again when you save. If the new step needs an
intermediate that is now out of stock, the app refuses the save.
To change the start step, every stage and every task under a stage must
be **Offen** (**Open**).
The app also blocks replanning if any run has made a batch, received a
withdrawal or names a journal entry, or if any stage or task under it has
a ticked checklist item. A withdrawal records material taken from a
vessel into a run. A **vessel** holds a weighed amount of one batch.

When the start step changes, tasks and checklist items stay with the
stage at the same position. If the new plan removes a stage, the app
deletes its empty runs and moves its other tasks and checklist items to
the new last stage.

Saving the same start step keeps the recorded sequence, stages and
entries even if the sequence is later shortened, retargeted or withdrawn.

To put stages together by hand, sign in and choose **+ Stufe**
(**+ Stage**) at the top of the **Stufen** (**Stages**) list. The
**Stufe hinzufügen** (**Add stage**) dialog is available for planned or
running orders without a sequence. You can also move or remove untouched
stages on these orders.

- With **Aus Vorschrift** (**From procedure**), choose a procedure, then
  one of its scope entries. The entry list shows the substrates and
  products for each entry. Withdrawn procedures and entries are excluded.
- With **Freie Stufe** (**Free stage**), you can enter a **Bezeichnung**
  (**Name**) of up to 60 characters. A named stage appears as
  **Stufe &lt;n&gt; · &lt;name&gt;** (**Stage &lt;n&gt; · &lt;name&gt;**).

Choose **Stufe anhängen** (**Append stage**) to add the stage at the end
with one empty run. The order page selects the new stage.

To rename a free stage, select it and choose the pencil beside its
heading. Enter up to 60 characters and choose **Speichern** (**Save**).
Clear the field and save to remove the name. You can rename a free stage
at any point on a planned, running or ended order.

A stage is untouched if it has always been **Offen** (**Open**), all its
tasks are empty runs, and neither the stage nor any of its tasks has a
checklist item. An empty run is open and has no title, assignee, note,
journal entry, batch, withdrawal, task or checklist item. A stage that
fails any of these checks counts as a stage with work. This includes a
reopened stage, which stays in place.

Select the stage you want to move or remove and open the **⋯** menu in
its heading. Use **Nach oben** (**Move up**) or **Nach unten** (**Move
down**) to swap neighbouring untouched stages after the last stage with
work. That stage and all stages before it stay in place. Use
**Stufe entfernen** (**Remove stage**) on an untouched stage in the same
part of the list to delete it with its empty runs. A running order must
keep at least one stage.

Use **Geplanter Beginn** (**Planned start**) in the new-order form to
record when you expect work to begin. This optional date is for reference
only and may be in the future. You can edit **Geplanter Beginn** while
the order is **Geplant** (**Planned**). Once the order leaves that state,
the edit form shows **Beginn** (**Started**). You can correct a recorded
start date by entering another date. Once recorded, the date is required.

Use **Beginnen** (**Start**) at the top of the order page to start a
planned order today. The order needs at least one stage for **Beginnen**
to appear. The page updates in place.
Stages and tasks start **Offen** (**Open**). Their other states are
**In Arbeit** (**In progress**), **Wartet** (**Waiting**), **Erledigt**
(**Done**), **Fehlgeschlagen** (**Failed**) and **Übersprungen**
(**Skipped**). A stage or task is finished when it is done, failed
or skipped.

On the order page at `/orders/<number>/`, select a stage in **Stufen**
(**Stages**) on the left to see its work area on the right. On narrow
screens the list sits above the work area. Each stage in the list shows
its state and counts for runs, tasks and checks. A completed stage shows
a check mark and its completion date. Under **Auftrag** (**Order**),
select **Nacharbeit** (**Follow-up**) to see order-level tasks.

Stages finish in order. On a planned or running order, **Nächster Schritt**
(**Next work**) takes you to the current stage, the first unfinished one,
and selects its first unfinished run when it has one. The page opens the
current stage by default. When there is no current stage, it opens
**Nacharbeit** if there is open work there. Otherwise it opens the last
stage, if there is one.
While the order is planned or running, later stages and
unfinished order-level **Bericht** and **QC-Liste** tasks show
**Wartet auf Stufe &lt;n&gt;** (**Waiting for stage &lt;n&gt;**), where `n`
is the current stage number.
A stage can still be **Offen** while it displays this label. For planned,
running and ended orders, **Nächster Schritt** links to the first open
task when there is no unfinished stage. On ended orders, it skips runs.

On a running order, look for **Stufe &lt;n&gt; abschließen** (**Close stage
&lt;n&gt;**) at the foot of the current stage, below **Stufenaufgaben**
(**Stage tasks**). A check mark beside a condition means it is met.

- **Laborjournal** (**Lab notebook**) needs a notebook entry on a run
  whose state is neither failed nor skipped.
- **Mind. 1 Charge** (**At least 1 batch**) needs a batch from a run
  whose state is neither failed nor skipped.
- **Ansatz erledigt** (**Run done**) needs a run that is **Erledigt**
  (**Done**) and has made a batch.

When all three conditions are met, sign in and choose
**Stufe abschließen** (**Close stage**) to mark the stage done today.
The current stage's **⋯** menu offers **Beginnen** (**Start**) to start it,
**Warten** (**Wait**) to mark it waiting and **Überspringen** (**Skip**)
to skip it. The stage menu offers **Fehlgeschlagen** (**Failed**) only
if the order has no sequence or its substance has no article. In a
routine order, which has both a sequence and an article for its
substance, individual runs can still fail.

To undo the most recent stage finish, choose **Wieder öffnen** (**Reopen**)
in the last finished stage's **⋯** menu while the order is running. This
sets the stage to **Offen** and clears its completion date.

On the order page, **Fortschritt** (**Progress**) shows separate
`[n/m]` counts for finished stages, finished tasks and ticked checklist
items. `m` is the total in each group. It also shows **Beginn**
(**Started**) and **Ende** (**Ended**). Stages and tasks show counts for
the tasks and checks they contain. The order list's progress counts
stages marked **Erledigt** over all stages. An order without stages has
no stage progress value.

Look below **Nächster Schritt** for **Bearbeitung** (**Assignee**).
**Planung** (**Planning**) shows **Priorität** (**Priority**) and
**Geplanter Beginn** (**Planned start**) alongside any forecast.
Select a batch in **Produktchargen** (**Product batches**) to open its record.

Record at least one product batch before ending the order. On a running
order with a product batch, choose **Abschließen** (**End**) at the top of
the page to open **Auftrag &lt;n&gt; abschließen** (**End order &lt;n&gt;**).
**Ende** defaults to today. Choose a date between **Beginn** and today,
inclusive. If any stages are already done, the date must also be on or
after the latest stage completion date.
Choose **Abschließen** in the dialog to save and update the order page
in place.

When you end an order from the page or the admin, or save an already
ended order, the app marks any stages in **Offen**, **In Arbeit** or
**Wartet** as **Erledigt** on the order's end date.

To correct the end date of an **Abgeschlossen** (**Ended**) order, open
**Bearbeiten** (**Edit**) and change **Ende** within the same bounds.
Existing stage completion dates stay fixed.

A flask holds the run's yield when you record a batch without a storage
location. Before ending the order, the app checks each flask of its
batches, including intermediate batches. The limit is a percentage of
the flask's original **Anfangsmenge** (**Opening amount**) in the ledger.
Later corrections and changes to the batch yield leave that reference
amount fixed. The lab-wide setting `flask_remainder_percent` has a
registered default of 5 % and no settings page yet.

If any flask holds more than the limit, the dialog lists those flasks
with their amounts and the order stays running. To keep material, fill
containers or use **Umfüllen** (**Transfer**) to move it to a stored
vessel. To discard material, use **Entsorgen** (**Dispose**). Both
actions are in the flask's **⋯** menu under **Erzeugte Chargen** (**Made
batches**) on its run. When the order ends, the app clears each nonzero
amount at or below the limit and records it in the flask's ledger as
**Restausbuchung** (**Remainder written off**).

To cancel an order or mark it failed, open the order's **⋯** menu beside
**Bearbeiten** (**Edit**). Each action opens a confirmation dialog, even
if all flasks are empty or the order has none.

- **Verwerfen** (**Cancel**) applies to planned or running orders. The
  dialog asks **Auftrag &lt;n&gt; verwerfen?** (**Cancel order &lt;n&gt;?**).
  Confirm with **Verwerfen** (**Cancel**) or, if any flask still holds
  material, **Entsorgen und verwerfen** (**Dispose and cancel**).
- **Fehlgeschlagen** (**Failed**) applies to running orders without a
  product batch. The dialog asks **Auftrag &lt;n&gt; als fehlgeschlagen
  markieren?** (**Mark order &lt;n&gt; failed?**). Confirm with
  **Als fehlgeschlagen markieren** (**Mark failed**) or, if any flask
  still holds material, **Entsorgen und als fehlgeschlagen markieren**
  (**Dispose and mark failed**). The action sets the end date to today
  and keeps the stages as they are.

The dialog lists each flask that still holds material and its amount.
On confirmation, the app books each remaining amount as **Entsorgt**
(**Disposed**). In German, the ledger note is
`Auftrag <number> fehlgeschlagen` for failure or `Auftrag <number> verworfen`
for cancellation. If the flask list or amounts change before you confirm,
review the updated dialog and confirm again. In the admin, a flask over
the limit blocks ending the order, and any remaining amount blocks
failing or cancelling it. The app dates the write-offs and disposals
from order closure on the day it books them, even if you enter an earlier
end date.

To enter a successful synthesis after the fact, start the order, correct
**Beginn** (**Started**) in the edit form and record its product batch
from a run. In the **Abschließen** (**End**) dialog, set **Ende** to the
actual end date before confirming.

If the order has a sequence, choose the sequence ID on the order page to
open it. The ID is followed by **ab Stufe &lt;k&gt;** (**from step
&lt;k&gt;**) when the order starts after step 1. The page lists the order's
stages in order. When a stage has a scope entry, its procedure ID links
to the procedure from the order page and the order list's details pane.
For a general procedure, **Eintrag &lt;n&gt;**
(**Entry &lt;n&gt;**) identifies the entry. A plain stage appears as
**Stufe &lt;n&gt;** (**Stage &lt;n&gt;**). A done stage shows
**erledigt am &lt;date&gt;** (**done on &lt;date&gt;**).

Each stage starts with one **Ansatz** (**Run**). Select a numbered run tab,
such as **Ansatz 1** (**Run 1**), to see that run's workbench. The page
selects the first unfinished run by default, or the last run if all are
done, failed or skipped. A tab shows the run's saved notebook entry.
To retry a run that fails or yields too little, or to split the work for
the stage, sign in and choose **+ Ansatz** (**+ Run**) at the end of the
stage's run tabs. Enter the run's details in **Neuer Ansatz** (**New
run**) and choose **Speichern** (**Save**).

The toolbar below the run tabs shows the selected run's state, its
assignee when assigned, and its actions. On a planned or running order,
use **Ansatz abschließen** (**Close run**) there to mark a run with a
notebook entry done. You can close a run before recording a batch.
**Abschließen nach Laborjournal-Eintrag** (**Close after a lab notebook
entry**) prompts you to save a notebook entry first. In the run's **⋯**
menu, choose **Fehlgeschlagen** (**Failed**) to mark the run failed.
The same menu offers **Beginnen**, **Warten**, **Überspringen** and
**Wieder öffnen** where they apply, along with **Bearbeiten** (**Edit**)
and **Löschen** (**Delete**).

On a planned or running order, the workbench shows four steps above each
run's details. The app marks each step with a check when its condition
is met.

1. **Laborjournal** (**Lab notebook**) when the run names a notebook entry.
2. **Entnahmen** (**Withdrawals**) when the run has at least one booked
   withdrawal that has not been reversed.
3. **Aufgaben** (**Tasks**) when the run has tasks and all are finished.
   **Keine Aufgaben** (**No tasks**) appears without a check when the
   run has no tasks.
4. **Charge erfassen** (**Record batch**) when the run has made a batch.

For an unfinished run, **Als Nächstes** (**Up next**) highlights
**Laborjournal** until you save an entry. It then highlights
**Charge erfassen** until the run has made a batch, and then **Aufgaben**
while there are unfinished tasks. Withdrawals never determine the next
step. When those three steps are complete or the run is done, failed or
skipped, there is no next step. On ended, failed or cancelled orders,
the run steps and stage closing conditions are hidden.

The left column, **Journal & Material** (**Notebook & material**), holds
the notebook entry, withdrawals and batches. The right column,
**Aufgaben & Checklisten** (**Tasks & checklists**), holds the run's tasks
and checklists. The columns stack in narrow windows. The stage's own
checklist and tasks appear below the runs.

Each run can name one lab notebook entry, and each entry can belong to
only one run. A run needs its entry before you start it, mark it done or
mark it failed. Whatever the order's state, sign in and enter
`<code>/<number>` of a registered notebook in **Laborjournal** under
**Journal & Material**, for example `AE-2/8`. Choose **Speichern**
(**Save**). The saved entry links to the notebook page. To edit the
entry, choose **Ändern** (**Change**). To clear the entry on an open,
waiting or skipped run, empty the field and save. The app updates the
selected run in place, shows **Laborjournal für &lt;run&gt; gespeichert.**
(**Lab notebook of &lt;run&gt; saved.**) and records the change in the
order's history. The app rejects invalid values, keeps what you entered
in the field and shows the error beside it. For an unknown notebook, the
error is **Laborjournal &lt;code&gt; existiert nicht.** (**Lab notebook
&lt;code&gt; does not exist.**).

To take material into the selected run, choose **Entnahme buchen**
(**Book withdrawal**) under **Entnahmen** (**Withdrawals**) in
**Journal & Material** while the order is planned or running.
The dialog at `/inventory/vessels/withdraw/?run=<id>` names the order
and run. It lists open vessels holding the stage's substrates, the
substances it takes. For a free stage it lists all open vessels. An
open vessel holds an amount above zero.

Use **Gefäße suchen** (**Search vessels**) to filter by substance,
vessel, kind or location. The table shows each vessel's batch and
number, kind, location and amount. Select a vessel, enter
**Entnommene Menge** (**Amount taken**) in its unit and check
**Datum** (**Date**), which defaults to today.
Review the amounts before and after the withdrawal in the preview,
then choose **Entnahme buchen**. A booked withdrawal links to its
source vessel from the run.

**Erzeugte Chargen** (**Made batches**) links to the run's batches and
shows their journal entries and amounts in flasks and stored vessels.
While the order is planned or running, sign in and choose
**Charge erfassen** (**Record batch**) under **Erzeugte Chargen**.
The form at `/inventory/batches/new/?run=<id>` records the batch against
the selected run. Enter the batch number and yield. Choose **Ort**
(**Location**) to record the yield in a stored vessel, or leave it empty
to record the yield in a **Kolben** (**Flask**). See
[Record a batch](#record-a-batch) for the batch fields.

The app marks a withdrawn sequence, procedure or scope entry
**zurückgezogen** (**withdrawn**). For a withdrawn scope entry, the stage
shows the linked procedure ID and the entry's signature in place of its
number. In the demo data, a signature uses hyphenated substance names,
with starting materials before ` >> ` and products after it. Each side
is sorted and joined by ` + `.
The order page's history combines order, stage and task changes, including
start-step changes, newest first. Look for **Angelegt** (**Created**) in
the **Änderungen** (**Changes**) bar to see who created the order and when.
Stage changes are headed **Stufe &lt;n&gt;** (**Stage &lt;n&gt;**), and
removals are headed **Stufe &lt;n&gt; entfernt** (**Stage &lt;n&gt; removed**).
Staff can also inspect an order's stages in `/admin/`.
The sequence, start step and stages are read-only there. Use the order
form to plan stages. In the admin, staff can set, correct or clear the
order's dates, including the end date, and its cancellation and failure
flags, subject to the closure checks. The admin requires a product
batch to end a successful order and allows the failure flag only on an
order without one. An order cannot be both cancelled and failed. The
same date bounds apply to **Ende** in the admin. The same batch and
**Abfüllen** restrictions on changing the substance apply in the admin.
For an order with a sequence, staff can only change the substance to the
sequence's target.

You decide how urgent an order is, and you can use information from
outside the application. The forecast suggests a priority. In
**Priorität** (**Priority**), choose **hoch** (**high**), **mittel**
(**medium**) or **niedrig** (**low**) to set the order's priority. Your
choice takes precedence over the forecast and is marked **manuell**
(**entered**).

The default choice, **automatisch** (**automatic**), uses the forecast's
priority for a planned or running order with a matching forecast. The
priority is marked **berechnet** (**computed**). Hover over it to see the
order's slack in days, the time left after allowing for delivery
preparation and the remaining synthesis. If there is no computed priority,
**automatisch** shows **mittel** marked **Standard** (**default**).

An article is one substance with its article number and category, shared
by all its container sizes. An article without a number has no forecast.
The order list uses the displayed priority for sorting and filtering.
The admin shows and filters by the entered priority, with `–` for
**automatisch**. See [Production planning](#production-planning) for the
calculation and its parameters.

The order page shows the matching article's runway (how many days the
stock lasts at the chosen certainty), synthesis time, slack and latest
start. Choose the article number to open the planning list with that
article selected. The link opens **Alle Artikel** (**All articles**)
when the article falls outside the default list. If the article has
no forecast, the number opens the article's page.
An article without use shows **Kein Verbrauch, keine Prognose.**
(**No consumption, no forecast.**). The same applies when all its items
are dormant or never delivered; see
[Stock levels](#enter-past-consumption-and-read-stock-levels).
On an order's page, the **Planung** (**Planning**) tile shows the
article's slack with its calculation, **Reichweite − Puffer −
Synthese** (**Runway − buffer − synthesis**) in days, and the latest
start as **Start bis** (**Start by**).
When a planned or running order has a forecast, its page shows its own
slack as **Auftrag** (**Order**) and marks it **verspätet** (**late**) below zero, whatever its
priority. A running order counts only its remaining synthesis time, so
its computed priority can differ from the article's priority for starting
a new synthesis.

#### Track tasks and checklists

On the order page, select **Nacharbeit** under **Auftrag** and choose
**Aufgabe** (**Task**) to add work directly under the order. To add work
directly under a stage, choose **Aufgabe zur Stufe** (**Task for the
stage**) under **Stufenaufgaben** (**Stage tasks**). Select the task kind
in **Neue Aufgabe** (**New task**). To break down an order-level task,
choose **Aufgabe** from its **⋯** menu. To add **Analytik** (**Analytics**)
or **Sonstiges** (**Other**) under a run, select the run and choose
**Aufgabe zum Ansatz** (**Task for the run**) in **Aufgaben &
Checklisten**. Tasks under another task are the last level.

The dialog shows where the task will go and offers the kinds allowed
there. Use **QC-Liste** directly under the order and **Abfüllen** under a
stage. Each order can have one order-level **Bericht** and one order-level
**QC-Liste**. Enter a title for **Sonstiges** (**Other**). For other
kinds, an empty title uses the kind's name. You can add an assignee, a
note and checklist items. Choose **Speichern und weitere** (**Save and
add another**) to save and open a fresh dialog for the same place.

For **Analytik**, you can link a batch from the order. When the task sits
under a run, choose a batch from that run. Both **Analytik** and
**Bericht** can include a reference. For **Abfüllen**, choose an item of
the order's substance and enter the planned number of containers to see
filling progress. The count includes containers filled into that item
from batches made by the stage's runs, on or after the day you created
the task. Reversing a filling removes its containers from the count.
Once an unfinished task names an item, choose its **Abfüllen** (**Fill**)
button to open that item's filling form. See
[Fill containers](#fill-containers) for the presets and booking steps.

Use the task's **Erledigt** button or choose another state action
from its **⋯** menu. Choose **Bearbeiten** (**Edit**) in the menu to
open its fields and checklist in a dialog. Its placement and kind are
fixed. **Löschen** (**Delete**) opens a confirmation dialog. Confirming
deletes the task, its checklist and any tasks below it. A run with a
journal entry, batch or withdrawal cannot be deleted.

Use **Checkliste** (**Checklist**) on a stage to edit its checklist in
a dialog. When creating an **Analytik** task, keep the default checks
you need from `1H-NMR`, `13C-NMR`, `LC-MS / HPLC` and
**Reinheit bestätigt** (**Purity confirmed**). Tick or untick a check
directly on the order page. A tick records the date and your account. If
you tick two of four items, the checklist shows `[2/4]`. Use a separate
state action when the stage or task itself is ready to finish.

Once the order ends, **Nacharbeit** shows its order-level tasks and any
open tasks from the stages, with their stage names. Unfinished tasks
under a run still count as open after the run finishes. An unfinished
task under an order-level task counts as open while its parent is also
unfinished. Runs themselves are excluded from follow-up. You can edit
tasks and checklists on planned, running and ended orders.

### Demo deployment

Use a separate test deployment to explore the lab with invented records:
substances and vocabularies, inventory and stock levels, delivery notes,
batches, vessels and fillings, lab notebooks, orders in every state, and
planning priorities and actions, all with histories. One order for
`CH-0013` is failed and has no product batch. Each successfully ended
order has a product batch recorded from a run of its last stage.
**Never set `ORGSYNDB_DEMO=true` on a stack that keeps real records.**

Before starting the test deployment or creating accounts, set
`ORGSYNDB_DEMO=true` in `deploy/orgsyndb.env`. At startup, the app writes
the demo data if the flag is true and the database holds no lab records.
Otherwise `demo_data --if-empty` exits successfully and logs why it
skipped seeding. With the flag off, it logs the following message.

```text
ORGSYNDB_DEMO is not true; nothing written.
```

After creating the accounts, the command writes the registry from
[`src/demo/registry.py`](src/demo/registry.py). It contains 110 substances and
four vocabularies. The history of **Neuverbindung 7** (**New compound 7**)
starts on the demo's opening day, recorded by `klehmann`.

The command registers four notebooks on the opening day, created by
`klehmann`, each with an empty note. The owner of `AE-1` is `klehmann`,
of `AE-2` is `aschmidt`, of `CE-1` is `jkoch` and of `CE-3` is `mwolf`.

The command writes 30 procedures and six sequences directly to the
database from [`src/demo/procedures.py`](src/demo/procedures.py).
It also records each procedure's first revision, a draft, with its
authors, sections and reagents, its scope entries and notebook
references, and the sequences' steps. The demo's free text uses
`ORGSYNDB_LANGUAGE`, except the procedures and sequences, which are
German only. Substance names are available in both languages.
Both languages use the same stock quantities and record identifiers.

One `SEQ-0002` order is running with its first of two stages marked
**Erledigt**. The first run failed and has its own journal entry,
`CE-3/3`, and a small batch. The second run is **Erledigt**, names
`CE-3/2` and records two batches of **4-Acetylbiphenyl** under that
entry. One batch is in a stored vessel. A withdrawal takes part of the
other batch's flask into the run of the second stage. That run has an
**Analytik** task with two of four checks ticked. The second stage has an
**Abfüllen** task.

The planned `SEQ-0001` order for `CH-0010` starts at step 2 and has just
one stage, `OSDB-0002`. It can draw on a stored vessel with 5 g of
salicylic acid from a batch made by a run of the first stage of the
second ended `SEQ-0001` order. Every other order with a sequence starts
at step 1.
The demo's planning list initially shows no stock proposal because
the articles with sequences already have a planned or running order.
On the planned `SEQ-0001` order, open the **⋯** menu beside
**Bearbeiten** (**Edit**), choose **Verwerfen** (**Cancel**) and confirm
with **Verwerfen**. The planning list then shows `CH-0010` with
**Synthese planen über SEQ-0001 ab Stufe 2,
Salicylsäure vorrätig** (**Plan synthesis via SEQ-0001 from step 2,
Salicylic acid in stock**).

The inventory contains seven numbered articles. The six delivered end
products are `CH-0001`, `CH-0002`, `CH-0010`, `CH-0012`, `CH-0013`
and `CH-0016`. The seventh is `NV-0007` (**Neuverbindung 7** / **New
compound 7**), which no demo procedure names. The lab registry supplies
their names and the molar masses used to convert between mg and µmol.

There is also an item **1-Phenylethanol** without an article number. It
enters stock later and is never delivered. Its order fills the item from
the product batch's flask 89 days before seeding and transfers some of
the yield to a stored vessel. The next day, the demo books the remaining
150 mg as **Entsorgt** (**Disposed**) before ending the order. The item
links to its substance and has no forecast.

The batch list shows made batches of **Ethyl (E)-cinnamate** beside one
bought from **ChemPur GmbH**, supplier article `CP-4471`, batch `CP240917`.
The demo has orders for **Ethyl (E)-cinnamate** and the intermediate
**4-Acetylbiphenyl**. It also records made batches of stored stock without
order runs. The vessels include one measured in µmol for `NV-0007` and
an open vessel of an intermediate with no article. Every filling
records the movement on its source vessel. The vessel list and ledgers
show used-up vessels, a correction with a note and the transfer from the
**1-Phenylethanol** flask.

The demo creates a tree of storage places with English and German
labels. Every demo item is assigned to a box, and the sizes of one
article share a compartment. Stored vessels with a location use a
top-level place or a compartment. The item list shows all seven stock
levels on any seeding day.

The demo records opening counts as **unbekannt** (**unknown**). Each
article with demand events has a batch for its old stock, recorded as
`ALT-<article number>` with no date or vessel. Historical delivery lines
name this batch. Current demand events draw from the most recently filled
batch first and use the `ALT` batch for containers of unknown batch.
Deliveries that use unknown stock book assignments to record its batch.
A demand event that spans batches has a separate delivery per batch. On
the seeding day you can find an item holding containers from two batches
and an item holding containers of unknown batch.

From the opening day on, the demo books each delivery on the day it
takes place. It rotates through recipients and books some deliveries
for own use across at least two items. Each Friday, the demo creates one
current note per recipient with open deliveries from earlier days, so
several notes can share a date. Deliveries to recipients on Friday wait
for the next note. Historical notes also group deliveries by week and
recipient and carry Friday dates. Note numbers run in order of date,
then recipient, within each year. The demo includes a reversed copy of
one historical note and leaves open deliveries for you to try collecting.

`CH-0012` in 1 g is **auslaufend** (**discontinued**), and `CH-0010` in
25 g is **nicht benötigt** (**not needed**). Both were set aside after
their opening counts and have never been delivered. `CH-0001` in 250 mg
has consumption only in four early quarters and is dormant because none
falls in this calendar year or the previous one.

`CH-0013` in 1 g entered stock 60 days before seeding and is delivered
every 15 days. When that stock entry date falls in the seeding year,
the item carries the blue **neu** (**new**) mark and the application
projects its consumption means from that year's deliveries.
**1-Phenylethanol** carries the mark when its stock entry date falls
in the seeding year too.

Every lab page except the admin shows a sidebar notice stating that all
records are invented, with the seeding date. The sign-in page lists the
accounts that can sign in and their shared password, `demo`. The demo
contains these accounts:

| User name | Name | Access |
|---|---|---|
| `klehmann` | Katrin Lehmann | Superuser and staff; can use the admin |
| `tbauer` | Tobias Bauer | Lab application |
| `aschmidt` | Anna Schmidt | Lab application |
| `jkoch` | Jonas Koch | Lab application |
| `mwolf` | Miriam Wolf | Cannot sign in; former member named on early records |

Every account except `mwolf` has the email address
`<user name>@example.org`. `mwolf` has no email address.

The records age after seeding. To renew them as of today, run from
`deploy/`:

```sh
docker compose exec app python manage.py demo_data --replace
```

The command replaces all lab records and their histories, including
records you added after seeding. It restarts order numbering at `P-001`
and writes the demo data as of today in Europe/Berlin. It requires
`ORGSYNDB_DEMO=true` and accepts a demo database or one without lab
records. It leaves other databases unchanged and reports an error.

To empty a test database deliberately, run from `deploy/`:

```sh
docker compose exec app python manage.py flush --no-input
```

**This deletes every record, including accounts and histories.** To fill
it with demo data, restart `app` with `ORGSYNDB_DEMO=true` or run
`docker compose exec app python manage.py demo_data`.

Before using a demo database for real records, set `ORGSYNDB_DEMO=false`
in `orgsyndb.env` and run `docker compose up -d` from `deploy/` to apply
the setting. Then empty the database with the same `flush` command.
Switching the flag off alone keeps the accounts and their shared
password. Both notices stay while the database holds the demo mark
written at seeding.

### Lab overview

To check stock, decide what to synthesize next and see how much the lab
has delivered, choose **Übersicht** (**Overview**) under **Labor**
(**Lab**) or open `/`. **Labor auf einen Blick** (**Lab at a glance**)
is readable without signing in.

The stock bar under **Bestand** (**Inventory**) counts items at each
[stock level](#enter-past-consumption-and-read-stock-levels). Its segments
use the item list's colours and urgency order. Each segment's width shows
its share of the items, and its number is the item count at that level.
Hover over a segment for the level's name and count; choose it to open
the item list filtered to that level. Levels without items are absent.
A legend under the bar names each level shown with its count, and the
line below it gives the total number of items.

Four figures head the page, above the stock bar:

- **Abgegeben &lt;year&gt;** (**Delivered in &lt;year&gt;**) counts containers
  delivered from 1 January through today. **Vorjahr bis &lt;date&gt;: &lt;n&gt;**
  (**Last year to &lt;date&gt;: &lt;n&gt;**) compares the same span a year before.
  On 29 February, the comparison ends on 28 February of the previous year.
- **Fällige Synthesen** (**Syntheses due**) counts articles whose forecast
  priority is high or medium and links to planning. A badge
  **&lt;n&gt; verspätet** (**&lt;n&gt; late**) counts planned or running orders
  with slack below zero.
  Slack is the runway left after the buffer for QC, filling and the
  unforeseen and after the synthesis time;
  [Production planning](#production-planning) explains the calculation.
- **Aufträge** (**Orders**) shows the running and planned order counts and
  links to the order list.
- **Offene Gefäße** (**Open vessels**) counts vessels of any substance with
  material remaining, including flasks. It links to the **Gefäße**
  (**Vessels**) tab under **Chargen** (**Batches**).

**Nächste Synthesen** (**Next syntheses**) lists up to five articles with
a forecast, smallest slack first, in the same order as planning's
**All articles** view. Each row shows the article number, name, priority,
latest start and a planned or running order when one exists. The article
number opens the article's page. The order number
opens the order; its state and any **verspätet** (**late**) mark appear
beside it. Running orders come before planned orders, then order number
decides which one appears. **Zur Planung** (**To planning**) opens the
planning list. Without forecasts, **Keine Prognosen.** (**No forecasts.**)
replaces the table.

**Abgaben je Monat** (**Deliveries per month**) charts the twelve months
ending with the current month. Each month's bar sits beside a grey bar
for the same month a year before. Each bar shows its container count
above it, unless the count is 0, and a legend names the two colours.
Hover over a bar for its month, year and container count.

**Meistgefragt &lt;year&gt;** (**Most requested in &lt;year&gt;**) lists
up to five articles with the most containers delivered this year, with
names and counts; each article number opens the article's page.
**Empfänger &lt;year&gt;** (**Recipients in &lt;year&gt;**) lists up to
five recipients by the same measure. It uses the recipient of each
delivery and skips deliveries without one. In both lists a bar beside
each count shows its share of the list's largest count. **Letzte
Lieferscheine** (**Latest delivery notes**) shows the first five notes
from the **Lieferscheine** (**Delivery notes**) tab, with number, date,
recipient and container count.
Follow the number to open a note. A note without a number uses its ID
prefixed with `#` as the link. A note without a recipient shows `–` for
it. Empty lists show **Keine Abgaben.** (**No deliveries.**).

The yearly delivery figure, monthly chart and rankings count containers
on the day you delivered them, including deliveries that are still open.
Historical notes (**nachgetragen**) count on the date of the note. These
figures exclude reversed deliveries, reversed historical notes and
deliveries for own use. They also exclude consumption entered as a
quarterly total because it has no day or month. Years recorded only as
quarterly values therefore show no deliveries here. The comparison with
last year becomes meaningful once you have a year of dated deliveries.

### Substance registry

Before entering stock or planning a synthesis, find or add the substance
in the lab registry. A **substance** is a compound, mixture or solution
that you track as one material. Choose **Substanzen** (**Substances**)
under **Bibliothek** (**Library**) or open `/registry/`. You can
read the registry without signing in; creating or editing a record
requires a signed-in account.

Search by English or German name, short name or CAS number, the
chemical registry identifier. To narrow the list, choose an **Inventory
group** (**Bestandsgruppe**) or a **Chemical class** (**Stoffklasse**).
Each choice also includes the terms filed under it. The list shows
the name, followed by the short name after a middle dot when there is
one, the inventory group, chemical classes, formula, with its counts
as subscripts, and molar mass.
By default, it sorts by displayed name regardless of case, then by ID
when names match.

The database assigns each substance a permanent numeric ID when you
create it. The details pane shows the ID and article number. Open the
substance's name to visit `/registry/substances/<id>/`. The **Verbindung**
(**Compound**) section shows `ID <id>` and the article number.
Choose the **Bestandsgruppe** (**Inventory group**) there to open the
substance list filtered to that group and its subgroups.
Links, query parameters such as `selected=<id>` on the registry list,
and form values that identify a substance use this ID.

The page shows the substance's full record, its structure image when
it has a molfile, containers, batches and orders. **Artikelseite**
(**Article page**) beside the containers opens the substance's article. **Chargen**
(**Batches**) lists batches newest first, links to their records and
shows the amount in their open vessels by unit. **Copy** (**Kopieren**)
beside the SMILES string copies it. The substance page lists the
following when there are matching records.

- **Made by** (**Hergestellt nach**) lists the procedures and
  general-procedure entries that make the substance, with their yields
  and statuses.
- **Used in** (**Verwendet in**) lists the procedures that start from it,
  once each.
- **Sequences** (**Synthesewege**) lists sequences that target the
  substance, in sequence ID order.
- **Routes** (**Herstellungswege**) shows ways to make the substance
  and the starting materials for each step.

Procedure lists follow procedure ID, with general-procedure entries in
entry order. Choose a procedure ID under **Hergestellt nach**,
**Verwendet in** or **Herstellungswege** to open its page. Under
**Synthesewege**, choose the sequence ID. The route tree excludes
withdrawn procedures and entries.

Read **Routes** as nested lists: steps under a substance are alternatives;
all starting materials under a step are required. Starting materials link
to their lab substance pages, with their own steps below. Each step shows
the procedure’s ID and title, entry number for a general procedure, yield
and status. Steps follow procedure ID and then entry order. Each general
procedure entry uses only its own starting materials. The tree uses
active procedures regardless of status.
The section appears only when a route goes beyond one step; otherwise
**Made by** already covers the available steps.

A step that starts from a substance already above it on the same branch
is omitted, so cycles are not followed. If all steps would loop back, the
substance appears without steps and must be obtained another way. The lab
uses a fixed depth limit of 6 steps and a fixed budget of 200 steps per
tree, drawing a larger tree to the largest depth that fits. When more than
200 steps make the substance directly, the tree shows only those. A
substance cut off by a limit ends with **more steps on its page**; follow
its link to continue.

#### Register and read lab notebooks

Register a paper notebook before recording a reference to it on a run
or batch. Choose **Laborjournale** (**Lab notebooks**) in the sidebar's
**Labor** (**Lab**) group, or open `/journal/`.
You can read it without signing in. Search by notebook code, owner
initials or name, or text in the note. Use **Inhaber** (**Owner**) to
show one owner's notebooks. The table shows each notebook's code,
owner's initials and name, entry count and note. It sorts by code by
default. Choose a column heading to change the order.

In the **Details** view, select a row to read the notebook's owner,
note and entries. Choose **Laborjournal öffnen** (**Open lab notebook**)
or the code in the table to open its page.

Sign in and choose **Neues Laborjournal** (**New lab notebook**) to open
the registration dialog. Enter the code as written on the cover, an
owner and an optional note. The code uses capital letters and digits
joined by single hyphens, at most 20 characters, for example `AE-2`. It
must be unused and cannot change once saved. You can choose any account
as owner. Your signed-in account is preselected. A bad or taken code shows
an error and saves nothing. Saving the dialog updates the notebook list
and selects the new notebook if it matches your filters. It shows
**Laborjournal &lt;code&gt; gespeichert.** (**Lab notebook &lt;code&gt;
saved.**). Saving at `/journal/new/` as a full page opens the notebook
page with the same message.

The notebook page at `/journal/<code>/` shows its owner, note and entries
in number order. Use the **Laborjournale** (**Lab notebooks**) back link
to return to the list. If you opened the notebook from elsewhere, the
link opens the list with that notebook selected.

`AE-2/8` means entry 8 of notebook `AE-2`. Numbers run from 1 to 9999 and
have no leading zero. The entry's contents stay on paper. The app
creates an entry record when a procedure, run or batch first names it.

In **Vorschrift** (**Procedure**), each ID links to a procedure that
names the entry. Withdrawn procedures are marked **zurückgezogen**
(**withdrawn**). **Ansätze** (**Runs**) shows the run that names the entry
and links to its order page. **Chargen** (**Batches**) links to each batch
that names the entry and shows its substance.
A notebook without entries shows **Keine Einträge.** (**No entries.**).

Sign in and choose **Bearbeiten** (**Edit**) on the notebook page to
change the owner or note in a dialog. The full form page is at
`/journal/<code>/edit/`. The code stays fixed. Staff can also search
notebooks by code and inspect their change histories in `/admin/`.
Journal entries there are read-only, with no add or edit action. A notebook
with entries cannot be deleted, nor can an account that owns a notebook.

#### Add substances and vocabulary terms

To add a substance, choose **Neue Substanz** (**New substance**) on the
substance list. In the dialog, enter an English name and choose an
inventory group. In **Chemical classes** (**Stoffklassen**), choose
one or more classes from the searchable list.
Each choice shows the class with its parents, for example
`Carbonylverbindungen › Carbonsäurederivate › Ester`. Each selected class
appears as a removable entry.
Choose **Bearbeiten** (**Edit**) in the substance's details pane or on
its page to open the edit dialog.

You can also enter a German name, short name, SMILES structure notation,
CAS number and note. Without a molfile, you can enter the formula and
molar mass in g/mol yourself or leave them empty, including for mixtures
and solutions.
A molar mass must be above zero. Use a decimal point in English, or a
decimal comma or point in German. A CAS number must have the correct
form and check digit. Several substances can share a valid CAS number.
A German interface shows the German name when present, otherwise the
English name.

To add a structure, choose a molfile in **Structure (molfile)**
(**Strukturformel (Molfile)**) on the new or edit form. A chosen file
replaces the substance's molfile. On the edit form of a substance with a
molfile, check **Remove structure** (**Strukturformel entfernen**) to remove
it. Choosing no file and leaving the box unchecked keeps the existing
structure. Choosing a file and checking the box together is an error.

When you save a substance with a molfile, the lab derives its formula
and average molar mass from the structure. It rounds the molar mass to
two decimal places. While the form has a structure, both fields are
read-only by default. Enter SMILES separately.

If the substance as kept differs from the drawing, for example if the
drawing omits a hydrate's water, check **Molar mass differs from the
structure** (**Molmasse abweichend von der Strukturformel**). This lets
you enter your own molar mass. The formula still comes from the molfile.
If the lab derives no molar mass above zero, the form shows an error at
the structure field unless you check this box.

The file must be UTF-8 text without NUL characters, at most 1 MB
(1,000,000 bytes), from which RDKit can read a molecule with at least one
atom. Otherwise, the form shows an error at the structure field and saves
nothing. A UTF-8 byte order mark
is accepted; line endings are stored as LF. The lab keeps the file's atom
coordinates and wedges and computes coordinates only when all atoms are
at the origin. It reads without strict valence checks and draws in black
on white. In the admin, staff edit the molfile as text.

When the rest of the form is valid, the lab checks whether another
substance shares a name, CAS number or formula. It skips empty values.
It compares English and German names across both languages and ignores
case and surrounding spaces. It uses the formula the form would save,
including one derived from the molfile. On the edit form, only changed
values count.

If the form finds a match, it stays open and shows **Mögliche Dublette**
(**Possible duplicate**). It links to each match by name and ID and
lists the matching fields. Review the matches.
To keep a separate record, check **Trotzdem speichern** (**Save anyway**)
and save again.

Choose **Stammdaten** (**Master data**) under **Einstellungen**
(**Settings**) to find the eight **vocabularies**, or lists of terms you
can reuse. The grouped list beside the table highlights the current
vocabulary and shows the term count next to each link. On a narrow
screen, expand **Vokabular** (**Vocabulary**) above the table to see
the same links.

- **Bibliothek** (**Library**) contains **Stoffklassen** (**Chemical
  classes**), **Reaktionstypen** (**Reaction types**), **Bestandsgruppen**
  (**Inventory groups**) and **Projekte** (**Projects**).
- **Bestand** (**Stock**) contains **Lagerorte** (**Storage places**)
  and **Artikelkategorien** (**Article categories**).
- **Partner** (**Partners**) contains **Lieferanten** (**Suppliers**)
  and **Empfänger** (**Recipients**).

Chemical classes, inventory groups, projects and storage places form
trees, where a term can sit under a parent. The storage tree has at most
three levels. The database assigns each term a numeric ID. Parents
appear before their children. The page sorts the terms under each parent
and at the top level by the label for the site's language, then by ID.

The table shows the label in the site's language first and the other
language second. The German site uses **Bezeichnung (DE)** and
**Bezeichnung (EN)**. The English site uses **Label (EN)** and
**Label (DE)**. In a tree, **Oberbegriff** (**Parent**) shows the
parent's label. **Verwendet** (**In use**) shows how many records use
each term. It counts substances for chemical classes and inventory
groups, procedures including withdrawn ones for projects and reaction
types, articles for article categories, delivery notes and deliveries
for recipients, batches for suppliers, and items and vessels for storage
places. When you sign in, the table also shows **Aktion** (**Action**)
with a **Bearbeiten** (**Edit**) link for each term.

The line above the table counts all terms in the vocabulary, how many
are in use and how many are unused. For example, it reads
**3 Begriffe · 1 verwendet · 2 ungenutzt** (**3 terms · 1 in use · 2
unused**). The counts cover the whole vocabulary even when you filter
the table.

Enter part of a label in **Begriffe suchen** (**Search terms**) to search
both languages. The search ignores case and surrounding spaces. Choose
**Nur ungenutzte** (**Unused only**) to show terms that no record uses.
The number beside this filter shows how many unused terms the vocabulary
has. In a tree, choose **Nur Oberbegriffe** (**Top-level only**) to show
terms with no parent. The search and filters work together and update
the table as you use them. In a tree, the full chain of parent terms
stays visible for each match so you can see where the term belongs.

Open **Lagerorte** (**Storage places**) at `/registry/storage-places/`
to manage the places where you keep containers and vessels. A top-level
place is a **Lagerort**, such as a cupboard or fridge. Under it you can
add a **Fach** (compartment) and under that a **Box**. The inventory shows
a place as its path, joining its labels from the top down with ` › `,
as in `Schrank › Fach 2 › Box 7`. Each item or vessel can name one
place at any level.

To add a missing inventory group or class before creating a substance,
open its vocabulary and choose **Neuer Begriff** (**New term**). In the
dialog, enter the required English label. You can add a German label
and, in a tree, choose a parent. The parent cannot be the term itself or
one filed under it.

Within a vocabulary, the form rejects matching labels in either language
among terms that share a parent or among terms with no parent. It ignores
case and surrounding spaces. On the German site, a term with no German
label uses its English label.

When signed in, choose **Bearbeiten** (**Edit**) in the term's row to
open its edit dialog and change its labels or parent. Changes to
substances and terms keep a history. Staff can delete them in `/admin/`
only while no record uses them and no term is filed under them. The
registry pages offer no deletion.

### Procedures and synthesis sequences

Use procedures to record lab methods for review and synthesis sequences
to arrange those methods for an order. Choose **Bibliothek > Vorschriften**
(**Library > Procedures**) in the sidebar. The **Vorschriften**
(**Procedures**) tab opens `/procedures/` and the **Synthesewege**
(**Sequences**) tab opens `/sequences/`. You can read both lists
and their records without signing in. Sign in to create or edit records.

Both lists sort by ID by default. Choose a column heading to sort the list
and choose it again to reverse the order. The layout picker beside the
filters offers **Tabelle** (**Table**) for comparing rows.
**Details, Tabelle größer** (**Details, larger table**) and **Details,
Details größer** (**Details, larger details**) show the table above the
details pane and give the named part more space. Select a row to read
its details, or choose its ID to open the full page.

#### Find and read a procedure

In **Vorschriften suchen** (**Search procedures**), enter an ID, title or
substance. The search covers starting materials and products in current
scope entries, as well as reagents in the displayed revision. For a
substance, enter its English or German name, short name or CAS number.
The table shows the products, the revision number under **Rev.** and
**Stand** (**As of**), the date the displayed revision was checked or,
for a draft, last edited.

Use the filters together to narrow the results.

- **Reaktionstyp** (**Reaction type**) shows procedures of the chosen type.
- **Projekt** (**Project**) includes the chosen project and its subprojects.
- **Status** (**State**) starts at **Aktiv** (**Active**), which includes
  drafts and checked procedures. Choose **Entwurf** (**Draft**),
  **Geprüft** (**Checked**), **Zurückgezogen** (**Withdrawn**) or
  **Alle** (**All**) to change which records appear.
- **Art** (**Kind**) lets you choose **Allgemein** (**General**) or
  **Spezifisch** (**Specific**).

The details pane shows the revision and its **Angaben** (**Details**),
**Anwendungsbereich** (**Scope**), **Reagenzien** (**Reagents**) and
**Zusammenfassung** (**Summary**). Choose **Vorschrift öffnen**
(**Open procedure**) for the full text. When you sign in, you can also
review the displayed revision from the pane. The **Aktionen**
(**Actions**) menu offers **Neuen Entwurf beginnen** (**Start a new
draft**), **Zurückziehen** (**Withdraw**) or **Wiederherstellen**
(**Restore**) as applicable. The pane does not offer **Prüfen**
(**Check**), because it shows none of the procedure's text sections;
check a draft on its full page. If the app refuses **Neuen Entwurf
beginnen** or **Wiederherstellen** from the pane, it returns you to the list with the
same filters and procedure selected.

The full page opens at the latest checked revision, or the draft if no
revision has been checked. The band at the top shows the procedure's
ID, title, status and revision. For an active procedure, it offers
**Drucken** (**Print**) and, when available, **Prüfen** (**Check**) and the
**Aktionen** (**Actions**) menu for starting a draft or withdrawing the
procedure. A withdrawn procedure offers only **Wiederherstellen**
(**Restore**) there.

Look below **Angaben** (**Details**) in the side column for the
**Zusammenfassung** (**Summary**). Every procedure page has **Inhalt**
(**Contents**). Choose a link there to jump to a section and open it if
it is closed. The text sections in the main column start open; select a
section's heading to close it. When the band shows **Alle zuklappen**
(**Collapse all**), choose it to close them together, and **Alle
aufklappen** (**Expand all**) to open them again.

Use **Im Labor** (**In the lab**) on the procedure or draft page to
find work tied to its scope entries across revisions. Each tab shows
its count.

- **Laborjournale** (**Lab notebooks**) lists the procedure's notebook
  entry and the entries from runs of the connected stages. Each entry
  appears once and links to its notebook.
- **Aufgaben** (**Tasks**) lists the order stages that use the procedure's
  scope entries. It includes stages that use a withdrawn entry or have
  no runs. Each row shows the order number, stage label and stage
  status. Choose the order number to open the order.
- **Chargen** (**Batches**) lists the batches made by those runs, with
  the batch number and substance name. Choose the batch number to open
  the batch.

Under **Revisionen** (**Revisions**), choose a revision number to read
that version and see who checked it and when.

#### Find and read a synthesis sequence

In **Synthesewege suchen** (**Search sequences**), enter the sequence
ID, title, target substance or a procedure ID from one of its steps.
Search for the target by English or German name, short name or CAS
number. The table shows the target, step count and status. Choose the
target name to open its substance page.

The **Status** (**State**) filter starts at **Aktiv** (**Active**),
which includes **Verwendbar** (**Usable**) and **Nicht verwendbar**
(**Not usable**). Choose either state to narrow the list, or choose
**Zurückgezogen** (**Withdrawn**) or **Alle** (**All**).

Select a row to see its target, steps and products in the details pane.
For a sequence marked **Nicht verwendbar**, the pane also gives the
reason. Choose **Syntheseweg öffnen** (**Open sequence**) for the full
page. Choose a step's procedure ID to read its method.

On the full page, **Stufen** (**Steps**) shows each procedure's status
and **Ausbeute** (**Yield**) for the step. The yield comes from the first
product that the next step uses as a starting material. For the last
step, it comes from the target product. A dash means the product or its
yield is missing.

The app multiplies the step yields and rounds the result once to a
whole percent. Under **Synthesewegdaten** (**Sequence data**),
**Gesamtausbeute** (**Overall yield**) shows the result and its factors,
as in `60 % (80 % × 75 %)`. It shows a dash if there are no steps or any
step has a missing yield.

**Aufträge** (**Orders**) lists the orders created from the sequence,
newest first, with their statuses. Choose an order number to open it.
An empty list shows **Keine** (**None**).

#### Print a procedure or save it as a PDF

Open the full procedure page for the revision you want. Choose
**Drucken** (**Print**) when it appears, or open your browser's print
dialog directly. Print on A4 or select the browser's PDF option to save
a PDF. The A4 layout starts with the procedure's heading, status and
revision line, followed by **Angaben** (**Details**), **Zusammenfassung**
(**Summary**), **Anwendungsbereich** (**Scope**), **Reagenzien**
(**Reagents**) and the other text sections in that order. Every section
prints in full. The printout omits **Inhalt** (**Contents**), **Im Labor**
(**In the lab**), **Revisionen** (**Revisions**), the change history,
navigation and controls.

When you view a draft revision of a procedure whose status is
**Geprüft** (**Checked**) or **Zurückgezogen** (**Withdrawn**),
**(Entwurf)** (**(draft)**) follows the revision number on screen and
in print.

#### Write a procedure

Choose **Neue Vorschrift** (**New procedure**) and enter a title and
reaction type. Select **Allgemeine Vorschrift** (**General procedure**)
if the method covers several combinations of substrates and products.
You can also select a project and a lab notebook entry. On saving, the
application assigns an `OSDB-` ID and opens revision 1 as a draft with
you as its author.

On the draft, open **Bearbeiten** (**Edit**) in the **Angaben**
(**Details**) header. Choose **Angaben** (**Details**) to set the title,
scale, working time in hours and whether you work under inert gas.
Set the authors under **Autoren** (**Authors**). Write the procedure in
German. Each of the seven sections has a **Bearbeiten** (**Edit**) link
in its header that opens the section's dialog.

- **Zusammenfassung** (**Summary**)
- **Durchführung** (**Procedure**)
- **Aufarbeitung und Reinigung** (**Workup and purification**)
- **Charakterisierung** (**Characterization**)
- **Anmerkungen** (**Notes**)
- **Gefahren und Entsorgung** (**Hazards and waste disposal**)
- **Literatur** (**References**)

Enter plain-text Markdown. **Vorschau** (**Preview**) sends the text to
the server and shows the rendered result in the same dialog. Choose
**Speichern** (**Save**) to store it.

- For a table, separate columns with `|` and put a row of `---`
  separators below the headings.
- Use `~sub~` and `^sup^` for subscripts and superscripts. `H~2~O`
  displays H₂O and `x^2^` displays x².
- Link to lab records with `[](procedure:42)` or `[](substance:17)`.
  Use the numeric database ID of the record. On a substance's page,
  find the number beside **ID** under **Verbindung** (**Compound**).
  Empty brackets display the procedure's `OSDB-` ID or the substance's
  name. Put your own link text inside the brackets if needed. If the
  record is missing, the preview flags the link and the form refuses to save.
- The application displays raw HTML as text and shows only the
  alternative text of an image.

#### Enter reagents and scope

In the **Reagenzien** (**Reagents**) header, choose **Bearbeiten**
(**Edit**) and add one row per reagent. Select a registered substance
and enter an optional amount with its unit and an optional note. The
table shows each substance's CAS number and molar mass. The app computes
mmol from mol or mmol, or from mass when the registry has a molar mass.
It shows a dash for volumes, missing amounts and masses without a molar
mass. To compute equivalents, the app divides each row's mmol by the
mmol of the first row with a value. Put your reference reagent first
among rows with mmol.

In the **Anwendungsbereich** (**Scope**) header, choose **Neuer Eintrag**
(**New entry**) to record a combination of starting materials and
products. Give it a signature that identifies the combination, choose
its substrates and add one row per product. Enter a yield in percent
where known. A specific procedure can have one entry. A general
procedure can have several. In the **Angaben** (**Details**) header,
choose **Bearbeiten** (**Edit**) to change the reaction type, project or
notebook entry. If **Bearbeiten** opens a menu, choose **Einordnung**
(**Classification**). Scope and classification can change independently
of revisions.

Use **Bearbeiten** (**Edit**) on an active entry that no order stage or
sequence step uses. Once a stage or step uses the entry, the app keeps
its signature and substances so the reference still points to the same
chemistry. Use **Zurückziehen** (**Withdraw**) on the entry to retire
it. Then choose **Neuer Eintrag** (**New entry**) for its replacement.
Only the active entry counts toward the limit of one for a specific
procedure. Update any sequence that should use the replacement.

#### Check a draft or start a new revision

Ask a signed-in colleague who is outside the draft's author list to
read it and choose **Prüfen** (**Check**) at the top of the draft. A
dialog names the revision and asks for confirmation; confirming freezes
the revision, including its authors and reagents. If the draft changed
since the page was opened, the check is refused: reload the page and
read it again.

On the procedure page or in the list's details pane, open **Aktionen**
(**Actions**) and choose **Neuen Entwurf beginnen** (**Start a new draft**)
to copy the latest checked revision into the next numbered draft. The
action appears only while the procedure has no draft. Older revisions'
pages offer no review actions. While you work, readers
still see the checked text. Choose **Entwurf (Revision …)** (**Draft
(revision …)**) on the procedure page to return to the draft.

If the draft changes or is checked while you have it open, the app
refuses an older save or check. Reopen the draft or dialog and review
the current revision before trying again.

#### Build a sequence for planning and orders

Choose **Neuer Syntheseweg** (**New sequence**) and enter a title and
target substance. The app assigns a `SEQ-` ID. Choose **Schritte
bearbeiten** (**Edit steps**) and add a scope entry for each step in
order. Each step after the first must use a product of the preceding
step as a substrate. The last step must make the target. The form
flags a gap or a target mismatch at the affected row. Use **Angaben
bearbeiten** (**Edit details**) to change the title or target; a new
target must be made by the last step.

Planning and new orders can use a sequence once it has at least one
step, the steps connect and make the target, and the sequence and all
its procedures and scope entries are active. Draft procedures can
supply steps. Planning proposes usable sequences that make the
article's substance when it offers a synthesis action. When you select
a sequence for an order, its target must match the order's substance.
An active sequence with a problem shows **Nicht verwendbar** (**Not
usable**) and the reason on its page. Editing a sequence leaves
existing order stages as recorded.

To retire a procedure or sequence, choose **Zurückziehen** (**Withdraw**)
and confirm. A sequence that uses a withdrawn procedure or scope entry
becomes unusable. Use **Wiederherstellen** (**Restore**) on a withdrawn
procedure or sequence to make it active again. If another active
procedure now uses the same notebook entry, restoration fails.

### End-product inventory

Use the inventory to find material, book movements and see which end
products are ready to deliver or need replenishing. Choose **Endprodukte**
(**End products**) under **Bestand** (**Stock**) in the sidebar, or open
`/inventory/end-products/`. `/inventory/` redirects to the same
list. `/` opens the [lab overview](#lab-overview). You can read the
inventory without signing in. Use the same account as for orders to enter
items, book stock changes or edit records.

Use the tabs at the top of **Endprodukte** to switch between three lists.

- **Gebinde** (**Containers**) counts items, one per article and
  container size. Use it to find finished containers and check how long
  they will last.
- **Bulk**, `/inventory/end-products/bulk/`, counts open vessels of
  substances with an article. Bulk is the material you can draw from
  those vessels to fill containers.
- **Artikel** (**Articles**), `/inventory/end-products/articles/`,
  counts articles. Use it to see when each was introduced and first
  delivered.

Choose **Lieferungen** (**Deliveries**) under **Bestand** (**Stock**) to
book a delivery, collect open deliveries on a note or find a past note.
The section opens on the first of its two tabs.

- **Offene Abgaben** (**Open deliveries**), `/inventory/deliveries/open/`,
  counts deliveries still waiting for a note.
- **Lieferscheine** (**Delivery notes**), `/inventory/deliveries/`,
  counts all delivery notes.

Choose **Laborlager** (**Lab stock**) under **Bestand** (**Stock**) to find
stock for substances without an article. It has two tabs.

- **Zwischenprodukte** (**Intermediates**), `/inventory/intermediates/`,
  groups made stock by substance for substances without an article.
- **Handelschemikalien** (**Commercial chemicals**),
  `/inventory/chemicals/`, groups bought stock by substance for
  substances without an article.

Choose **Chargen** (**Batches**) under **Bestand** to trace stock to its
source or find a specific vessel. It has two tabs.

- **Chargen** (**Batches**), `/inventory/batches/`, shows where each
  batch came from and how much material remains.
- **Gefäße** (**Vessels**), `/inventory/vessels/`, lists
  individual vessels across all categories, with their amounts and
  locations.

A vessel is open while it contains material, even if it is still
sealed. If the substance has an [article](#enter-items-and-find-stock),
look for its open vessels in **Endprodukte**. Otherwise, look in
**Zwischenprodukte** for made batches and **Handelschemikalien** for
bought batches. Flasks follow the same rule. Giving a substance an
article moves its open vessels to **Endprodukte**.

On the lab's main lists, the three icons to the right of the filters
show the available layouts. Point at a button to see its name.
**Tabelle** (**Table**) shows the table alone to compare rows.
**Details, Tabelle größer** (**Details, larger table**) and **Details,
Details größer** (**Details, larger details**) show the selected record
with the table and give the named side more space. On **Lieferscheine**
(**Delivery notes**), **Historische Lieferscheine** (**Historical
delivery notes**) and **Laborjournale** (**Lab notebooks**), the panes
sit side by side with more space for the details by default. The other
lists put the table above the details and give the table more space by
default. Your browser remembers the choice separately for each list.
In a window at least 900 pixels wide, drag the handle between the table
and details to move the split, or focus it and use the arrow keys. The
table takes between a fifth and four fifths of the space. The browser
remembers that share for each list. Double-click the handle to restore
the default.

When a main list has an active filter, choose **Zurücksetzen** (**Reset**)
in its summary to clear the filters. The list keeps your sort order
and keeps the selected record if it is still listed. If nothing matches,
the table shows one row with **Keine Treffer für diesen Filter**
(**No matches for this filter**) and a **Filter zurücksetzen** (**Reset
filters**) link that does the same thing. An empty unfiltered list shows
its own message or **Keine Einträge** (**No entries**) in that row.

A record's own page opens with the same two header rows as the lists,
so its data starts where a list's table does. The first row holds the
record's name and, at its right end, the back link. The second row
holds actions such as **Bearbeiten** (**Edit**). If you opened the
record from its list in the same tab, the back link restores the list's
filters, selection and view. When you open the record from elsewhere,
the link opens the list with that record selected.

The details pane groups the record's data in titled sections called
widgets. Its header shows the record's title and a link to its full
page. When available, the main action appears in the header and other
actions appear under **Aktionen** (**Actions**).

**Aktionen** and the other buttons that open a menu, such as a stage's
**⋯** and **Bestandsstatus** (**Stock status**), work with the keyboard. Press
Enter, Space or ↓ on the button to open the menu with the first entry
focused. Use ↑ and ↓ to move through the entries, Pos1 (Home) and Ende
(End) to jump to the first and last, and Enter to choose one. Escape
closes the menu and returns to its button; Tab closes it and moves on.

With the sidebar open, the lab's main tables are designed to fit a
window 1650 px wide. At window widths of 900 px and up, tables and
individual widgets scroll in their own areas. The main table headers
stay in view. In narrower windows, side-by-side panes stack and the
page scrolls.

#### Find intermediates and commercial chemicals

Open **Zwischenprodukte** or **Handelschemikalien** to check how much of
a substance is on hand, where to find it and which vessels to use.
**Tabelle** (**Table**) shows one row per substance. Use the text
search to find a substance by name, CAS number, batch or supplier. On
**Zwischenprodukte** you can also search by order number.
Use **Ort** (**Location**) on either list to find stored vessels at a
place and anywhere under it. The choices show the places in use on the
list and the places above them in the tree. The address uses the place's
ID in the `location` parameter.

The filters narrow both the vessels listed and the totals. **Menge**
(**Amount**) adds the amounts separately for each unit (`mg`, `g`,
`µmol` or `mmol`). **Gefäße** (**Vessels**) counts vessels and shows how
many are flasks or how many are sealed, depending on the list. **Ort**
shows the path of the shared location or the first location with `+n`
for the number of other locations. It uses **nicht hinterlegt** (**not
recorded**) for stored vessels without a location and **im Kolben**
(**in flask**) for material in flasks.

On **Zwischenprodukte**, **Herkunft** (**Source**) shows up to two order
numbers, `+n` for further orders and **ohne Auftrag** (**no order**) for
batches made without an order. **Alter** (**Age**) shows the range from
the newest to the oldest dated batch. The range is highlighted when the
oldest batch is at least a year old.
Choose **Stoffklasse** (**Chemical class**) to include that class and
its subclasses. Use **Nur Kolben** (**Flasks only**) for flask stock
or **Älter als 1 J** (**Older than 1 y**) for batches at least a year old.
**+gekauft** (**+bought**) marks substances that also have bought stock.

On **Handelschemikalien**, **Gruppe** (**Group**) shows the inventory
group. **Lieferanten** (**Suppliers**) shows the first supplier and
`+n` for any others, with **unbekannt** (**unknown**) for a missing
supplier. **Angebrochen** (**Opened**) shows the earliest opening date,
or **versiegelt** (**sealed**) when all the listed vessels of the
substance are sealed. Filter by **Gruppe** to include a group and its
subgroups, by **Lieferant** (**Supplier**) to find a supplier's stock,
or by **Nur versiegelt** (**Sealed only**) to find sealed vessels.
**+hergestellt** (**+made**) marks substances that also have made stock.

Choose **Details** and select a substance to see the vessels included
in its totals. On a wide screen, the lot table sits beside the selected
vessel's details. Each row in the lot table represents one vessel and
shows its batch, amount, location, source and batch date. For bought
stock it also shows **Angebrochen am** (**Opened on**). Click a column
heading to sort the lot table.

The first vessel is selected by default. Click a vessel's row away from
its links, or press ↑ or ↓ while focus is in the lot table, to select
another vessel. The address records the selection as `lot=<vessel id>`
so you can return to the same vessel while it still matches the filters.
Read its note under **Gefäßdaten** (**Vessel details**) and its five
newest movements under **Letzte Buchungen** (**Newest movements**).
Choose **Gefäßseite öffnen** (**Open vessel page**) for the full ledger.

When you sign in, the lot header offers **Entnahme** (**Withdraw**).
Open **Aktionen** (**Actions**) for **Umfüllen** (**Transfer**),
**Korrigieren** (**Correct**) or **Bearbeiten** (**Edit**). The menu also
offers **Entsorgen** (**Dispose**) for a flask that holds material and
belongs to a planned or running order. Each action opens a dialog and
updates the list when you save. The vessel page offers the same dialogs.

To [record a batch](#record-a-batch), use the button at the top right.
Choose **Neue Charge** (**New batch**) on **Zwischenprodukte** or
**Wareneingang** (**Goods receipt**) on **Handelschemikalien**.
The goods receipt fixes the source to **gekauft** (**bought**).
The top-right buttons fill in the selected substance, which you can
change. With no row selected, the substance field starts empty.
The buttons in the **Details** pane fix the selected substance and
show its name under the dialog heading.

#### Enter items and find stock

An **article** registers a substance as an end product. It can have an
article number and a category. An **item** is one container size of that
article. All sizes share the substance's name and the article's number
and category. An item's stock is the sum of its **shares**, the counts
for each batch that has held its containers and the count for containers
of unknown batch.

To register an end product, choose **Neuer Artikel** (**New article**)
at the top right of **Artikel**. The form at
`/inventory/end-products/new-article/` lets you search **Substance** by
name or ID and choose a substance that has no article yet. If the
substance is missing from the [registry](#substance-registry), choose
**Neue Substanz** (**New substance**) beside the field. Saving the
substance closes the subdialog and selects it in the article form.

You can choose a **Category** from the searchable list and enter an
**Article no.** when you create the article. The number must be unique
and match the configured article number format. You can leave it empty
until the first delivery. Saving from the **Artikel** list selects the
new article if it matches the current filters.

On **Gebinde**, choose **Neues Gebinde** (**New item**) at the top right.
The dialog fills in the selected item's article. With no row selected,
the article field starts empty. In **Artikel** (**Article**), search by
name or article number to choose an existing article or change the
selection. If the article is missing, choose **+ Neuer Artikel**
(**+ New article**) beside the field. Saving the article closes the
subdialog, selects the new article and narrows the batch choices to its
substance. To register a missing substance and create its article, start
with **Neuer Artikel** (**New article**) on the **Artikel** list. This
opens with an empty substance field. Choose **Neue Substanz**
(**New substance**) before saving the article.

To add a size for a specific article, choose **Neues Gebinde** on the
article's page or in its details pane. The dialog fixes the article,
names it under the heading and offers only batches of its substance.
It hides the article field and the button to add another article.

Enter the container size and choose a unit (`mg`, `µmol`, `g` or `mmol`)
from the plain drop-down beside it. For decimal amounts, use a point in
English or a comma or point in German. Enter the opening count and note.
To assign the entire opening count to one batch, choose a batch of the
article's substance.
Leave **Charge** (**Batch**) at **unbekannt** (**unknown**) to record the
count under unknown batch. The form groups batches by substance.
Choosing an article narrows the batch list to its substance and clears
a selected batch if it disappears from the list.

No two items of one article may share size and unit, even without an
article number. The article, size and unit cannot change after creation.

To record where to find the containers, search by any part of the path
in **Lagerort** (**Storage place**) on **New item** and choose a place.
Add a missing place on the **Lagerorte** (**Storage places**) page in
**Stammdaten** (**Master data**) first.
You can leave the field empty. When you move the containers, change
their place on **Edit** or in the admin. The item page shows the path
or `–` if the item has no place. The list shows the path in its
**Lagerort** column.

Choose **Bearbeiten** (**Edit**) on an item's page or in its details pane
to change its status, stock entry date, storage place or note. To set
aside one container size, change **Status** from **aktiv** (**active**),
the default, to **nicht benötigt** (**not needed**) or **auslaufend**
(**discontinued**). You can also change it in the admin. Either state
makes that item dormant and leaves it out of planning. The state applies
to that size alone. Discontinued items have no further restrictions on
bookings or orders.

For an item entered from paper records, give **Im Bestand seit** (**In
stock since**) the day it really entered the end-product stock. This
optional date is on **New item** and can be changed on **Edit**; it cannot
be after today. If it is empty, the first booking that leaves containers
sets it to the booking's date: an opening count above zero, a filling or
a correction. The item page shows the date.

An item whose stock entry date falls in the current calendar year carries
a blue superscript **neu** (**new**) beside its name in the item list and
on its page. The mark disappears on 1 January. Time spent as bulk does
not count towards this date.

An item without an article number shows its container and name; its page
heading is the name alone. It links to its substance and shows that
substance's open vessels. Its article has no forecast. Orders of the
same substance show their entered priority or, with **automatisch**
(**automatic**), **mittel** (**medium**) marked **Standard** (**default**).
You can fill containers from an open vessel of the same substance and
correct their count.
Booking deliveries or entering past consumption, even zero, requires
an article number.
Its page has no **Book delivery**, **Enter consumption** or **New
batch** link; enter the number on the article's page.

Enter items and past quarterly consumption by hand; there is no Excel
import.

Use the layout picker to the right of the filters on **Gebinde**. Choose
**Tabelle** (**Table**) to compare items or a **Details** layout to find
where the selected item is stored and read its consumption figures.

Both views always show all ten columns in the same order.
From left to right, they are **Artikelnr.** (**Article no.**), **Name**,
**Kategorie** (**Category**), **Gebinde** (**Container**), **Bestand**
(**Stock**), **Ø Jahr** (**Mean per year**), **Abgegeben** (**Delivered**),
**Reichweite** (**Coverage**), **Lagerort** (**Storage place**) and **Bulk**.

Rows have one compact height. On screen, long names end in an ellipsis.
Hover over the **Name** cell to read the full name in a tooltip.

**Bestand** counts containers. **Ø Jahr** gives containers per year,
and **Abgegeben** shows this year's consumption as a plain container
count. **Reichweite** tells you how many quarters the stock will last at
the mean rate of consumption. Small lines under these headings show the
units and the current year for **Abgegeben**.

**Bulk** shows the total amount in the substance's open vessels for
each unit, for example `150 mg`.

In either view, select an item with a plain click on its row, away from
links and the check box. Tab reaches the table's rows once, at the
row you last used or the selected one. Press ↑ or ↓ to select the
previous or next row, Pos1 (Home) or Ende (End) for the first or last,
and Enter to open the selected record's page. Every main list works
this way. A click on a link follows it in either view. The article number opens the item page, and the name opens the
article's page, for unnumbered items too. Use the row's check box to
select it for a delivery.

The article page gathers all of the article's container sizes.
Its address is `/inventory/articles/<id>/`, where `<id>` is the
substance's numeric ID. **Gebinde** (**Containers**) lists the sizes in
use first, then those set aside with
their status, each with its stock and level, its consumption and its
runway on hand, and links to the size's item page. **Prognose**
(**Forecast**) shows the article's planning figures, **Bulk** the open
vessels of its substance, **Aufträge** (**Orders**) the orders that make
it, running and planned ones first, and **Änderungen** (**History**)
changes to its article number and category. An item page's back link,
**Artikel &lt;number&gt;** (**Article &lt;number&gt;**), leads to its
article's page. The article page's **Artikel** (**Articles**) back link
returns to the article list with the article selected.

Sign in to manage an article from its page or its details pane. Each
action opens a dialog.

- **Artikelnr. eintragen** (**Enter article number**) appears while the
  article has no number. Use it before the first delivery. The form
  suggests the next number in the configured format, for example
  `CH-0031` after `CH-0030`. Choose **Ändern** (**Change**) to enter a
  different unused number in that format. If the next number would
  exceed 30 characters, the field starts empty and editable. Once
  saved, the number is fixed, including in the admin. It appears on
  every size of the article and on delivery notes.
- **Neues Gebinde** (**New item**) opens
  `/inventory/end-products/new/?article=<id>&fixed=1` with the article
  fixed. Use the substance's ID for `<id>`. Omit `&fixed=1` to fill in
  the article and keep it editable. In the details pane for an
  unnumbered article, find it under **Aktionen** (**Actions**).
- **Bearbeiten** (**Edit**) opens `/inventory/articles/<id>/edit/`.
  In the details pane, find it under **Actions**. Choose or clear the
  **Category** to update it for every size of the article. To change the
  article's name, edit the linked substance.

The **Artikel** list shows one row per article: **Artikelnr.**
(**Article no.**), empty when it has none, **Name**, which links to the
article's page, **Kategorie** (**Category**), **Eingeführt**
(**Introduced**) and **Erste Lieferung** (**First delivery**).
**Eingeführt** is the earlier of the items' earliest **Im Bestand seit**
and the first delivery. **Erste Lieferung** is the earliest delivery
that counts as consumption, by the day it was handed out, or the line of
a historical note; reversed deliveries and own use do not count. Either
shows `–` where there is no day. Search by article number, category label
or substance name in either language. Filter by **Kategorie** or choose
**Ohne Artikelnr.** to see only unnumbered articles. Click a column heading
to sort. The default order is by article number, unnumbered articles
last, then by name. The views,
layout buttons and row selection work as in the other lists. For
signed-in users, **New article** is the list's primary action. The
details show **Artikeldaten**, **Gebinde**, **Prognose**,
**Bulk** and **Aufträge** (**Orders**), with a link to the article's page.
Open that page to see **Änderungen**.

Selecting a row loads that item's details in either view. While they
load, the pane dims and its links are unavailable. When the details
arrive, the list highlights the selected row and updates the address
with `selected=<id>`. If loading fails, the pane, highlight and address
stay on the previous item.

Reloading, filtering, reordering and choosing **Zurücksetzen**
(**Reset**) keep the selection while the item is listed. If the address
names no listed item, the list selects its first row. An empty list has
no selection. Share the address to select the same item in the
recipient's own view.

The pane's header shows the item's name, article number when present,
container size and category when set. It marks new items with **neu**
(**new**) and shows the status of items set aside. Choose **Gebindeseite
öffnen** (**Open item page**) to read the full item page, including its
quarterly mean and stock movements.

When you sign in, **Abgabe buchen** (**Book delivery**) opens the delivery
dialog for a numbered item from its details pane or its item page.
Both also offer dialogs for **Bestand korrigieren** (**Correct count**),
**Bearbeiten** (**Edit**) and, for numbered items, **Verbrauch nachtragen**
(**Enter consumption**). **Fill** appears when the item's substance has
an open vessel. In the pane, find these actions under **Aktionen**
(**Actions**). On the item page, **Stornieren** (**Reverse**) in the
ledger also opens a dialog. Saving a dialog from the item list keeps
your ticked rows.

Under **Bestand & Lagerort** (**Stock and location**), read the stock
count, stock level, coverage in quarters (of use, own use included), this year's consumption to
date in containers and the means per year and per quarter. A dash (`–`)
marks a missing mean or coverage. Read **Lagerort** (**Storage place**)
for the path to the finished containers. If the item has no place, the
row reads **nicht hinterlegt** (**not recorded**). The item's
**Bemerkung** (**Note**) appears here when present.

Under **Bulk**, read the amounts by unit and how many whole containers
of the selected size the bulk can fill. The widget lists each open
vessel of the substance with its batch and amount. It shows the
location when recorded.
Without a location, a flask shows **Kolben** (**Flask**) and a stored
vessel shows **nicht hinterlegt**. Select a vessel to open its page.

Under **Verbrauch** (**Consumption**), the bar chart shows this year's
quarters and marks the current one **laufend** (**running**). The table
shows each quarter and the annual total for this year and the previous
two years. Future quarters have no bars and stay empty in the table.
The widget lists the years with positive consumption entered by hand
and reminds you that the current year's total is incomplete.

The **Bestand** column shows container counts alone, coloured by stock
level. Hover over a count to read the level's name; screen readers also
read it. Open **Bestandsstatus** (**Stock status**) above the table for
all seven colours, their names and meanings in urgency order. Each entry
counts the items matching your search, category and other filters, so
its count tells you how many items choosing it lists. Choose a level to
list exactly those items, keeping the other filters and order. Choose
**Alle Bestandsstatus** (**All stock statuses**) to include every level.
The button shows the chosen level, or **Alle** (**All**), and its count.

To narrow the list, use the second row of the menu band. The **Gebinde
suchen** (**Search items**) field shows **Name oder Artikelnummer**
(**Name or article number**) when empty. It finds text anywhere in the
article number, category, note or the substance's English name, German
name or short name, regardless of case. Press Enter to search. The
filters beside it are **Kategorie** (**Category**), **Bestandsstatus**
(**Stock status**), **Gebinde** (**Container**) and **Lagerort**
(**Storage place**). **Kategorie** offers **Alle Kategorien** (**All
categories**) or one category in use. **Gebinde** offers **Alle**
(**All**) or an exact size and unit in use. **Lagerort** offers **Alle**
as well as the places used by items that match the other filters and
the places above them in the tree. Choose a place to include items
there and anywhere under it.
The address uses the place's ID in the `place` parameter. Choices apply
as soon as they change. Consumption, coverage and bulk have no filter.

The summary at the top right shows how many items match out of the whole
inventory and how the list is sorted.

To reorder the list, choose any column header.
Choose it again to reverse the order. ▲ or ▼ marks the sorted column.
Sorting keeps your filters, and filtering keeps your order. Text sorts
regardless of case. Containers sort from smallest to largest, with mass
sizes before amount-of-substance sizes, so 100 mg, 250 mg and 1 g come
before µmol sizes. **Lagerort** sorts by the full path, comparing digits
by their numeric value.
Consumption and coverage sort by value, smallest first.
When **Bulk** sorts in ascending
order, items with bulk measured by mass come first, ordered by total
mass in mg. Items with bulk measured only in amounts of substance
follow, ordered by total in µmol. Items without a value in the sorting
column come last in either direction. Ties sort by article number, then
container size. Unnumbered items follow numbered ones and sort by name,
then container size.

To put urgent items first, sort by **Bestand** in ascending order (▲).
This orders items as out, critical, low, watch, sufficient, never delivered
and dormant, with the shortest coverage first within each level. Items
without coverage come last within their level in this order.

The default order is by category, then article number, then container
size in the order described above. Items without a category come last.
Within a category, items without an article number follow those with one,
ordered by name, then container size. Each category's rows carry a faint
background tint of their own, in every order, and a thin line separates
categories when you sort by **Kategorie**. Each size has its own row
showing its name and article number when present, in every order; where
a row follows another size of the same article, its name and article
number are dimmed, so the sizes of one article read as a group. Each
numbered row keeps its own article-number link and, when you are signed
in, its own check box.

To spot heavily used items in either view, compare the five blue steps
in **Ø Jahr** and **Abgegeben**. Read the scale from **wenig** (**little**)
to **viel** (**much**) in the note below the table. Each column colours
its positive values by ranking them across the whole inventory into
fifths, from least to most consumed. Equal values share a step. The scale
compares all categories and container sizes together. Zero and missing
values stay uncoloured, and filtering does not change the colours.

**Tabelle** is the default. Your browser remembers your chosen view in
the `item-list-view` cookie, separately from the address. Bookmark the
address to save your filters and sort order.

The **Bestandsstatus** menu opens beside its control. Changing a filter
updates the list in place. In either view, click a row or use the up and
down arrow keys within the table to select another item. Switching views
is animated when your browser supports view transitions and reduced
motion is off.

For a long or wide list, scroll inside the table's box. The column headers
stay at the top, and **Artikelnr.** stays at the left. The box is at most
the window's height. Printing includes every listed row, every column
and full names in either view. The details pane, filter controls, menus,
view switch and the note below the table stay on screen only.

#### Book deliveries and correct counts

Stock leaves the lab in two steps. First, book each delivery when you
hand it out (`Abgabe`). Booking lowers stock at once. Later, collect one
recipient's open deliveries on a delivery note (`Lieferschein`), which
records them and leaves stock unchanged.

Enter the item's article number before its first delivery. Delivery
rows offer only items with an article number, on the delivery form and
the historical delivery note form alike. Each row needs an item, a batch
of its substance and a container count. Use one row per item and batch.
For example, use two rows to deliver two containers of `KL0412` and one
of `KL0413` of the same item. The form refuses a row with a missing
batch or a batch of another substance.

For one item, choose **Abgabe buchen** (**Book delivery**) in its details
pane or on its page to open the delivery dialog with that item in the
first row. To start with one empty row, choose **Lieferungen**
(**Deliveries**) under **Bestand** (**Stock**) and use **Abgabe buchen**
on **Offene Abgaben** (**Open deliveries**).

To hand out several items at once, tick their rows in the item list's
**Artikelnr.** (**Article no.**) column. When you sign in, each item with
an article number has a check box. **Auswahl abgeben** (**Deliver
selection**) at the top right is disabled until you tick an item.
The button then shows the count, for example **Auswahl abgeben (3)**
(**Deliver selection (3)**). Your ticks stay in place when you filter,
reset the filters, sort or select another row to see its details.
Reloading the page clears all ticks.

You can tick up to 50 items. At 50, untick one to enable the other check
boxes again, or book additional items separately. Choose **Auswahl
abgeben** to open the dialog with one row per ticked item, including
those hidden by a filter. Items visible in the list follow its order.

Each item choice shows the article number, container size and name,
followed by the storage path if recorded, for example
`CH-0012 · 100 mg · (E)-Zimtsäure · Schrank › Fach 2 › Box 7`.

The delivery form and the historical delivery note form start with one
empty row or one row per selected item. Choose **Zeile hinzufügen**
(**Add row**) to add an empty row at the bottom of the form. Each form
holds up to 50 rows. Choose **Zeile entfernen** (**Remove row**) to
remove a row when the form has more than one.
The forms ignore empty rows.

The item and batch lists in each row are searchable on both forms. Type
any part of a label to filter its list.
Choosing an item narrows that row's batch choices to the item's
substance and clears a selected batch if it disappears from the list.

For each item you choose, check **Bestand danach** (**Stock after**).
The preview accounts for earlier rows of the same item. Once you choose
a matching batch and enter a positive count, the row shows the stock
before and after that row, with the resulting stock level. Until then,
it shows the stock before the row and its level. If the batch and the
item's unknown stock together hold too few containers, the row shows
the stock before it and **zu wenig** (**too few**). The preview skips
that count when working out later rows.

If the item's level is **noch nie abgegeben** (**never delivered**), a
counted row shows the level the item will have once you book that row
and any earlier counted rows for the same item on the form's date. The
preview on the open-delivery form updates when you change the date. On
a historical delivery note, each row with an item shows only its current
stock and level.

Above the rows, the form counts rows with an item and a positive count
and totals their containers. The stock preview and totals are marked
**Noch nicht gebucht** (**Not yet booked**). The application checks
whether it can book the delivery when you save.

To book and start another, choose **Speichern und weitere** (**Save and
add another**). The form resets to today's date and one empty row.
If you opened it in a dialog, the dialog stays open.

Set the delivery date, which defaults to today, and add a note if
needed. These fields apply to every row in the booking.

Enter an **Empfänger** (**Recipient**) or tick **Eigener Bedarf**
(**Own use**). This choice applies to every row. You pick the recipient
from the list maintained on the **Empfänger** (**Recipients**) page in
**Stammdaten** (**Master data**). If the recipient is missing, choose
**Neuer Empfänger** (**New recipient**) beside the field. A small dialog
opens over the form. Saving there adds the
recipient to the choice and selects it, and your input in the form
stays. If you choose both a recipient and **Eigener Bedarf**, or
neither, the form shows an error at the recipient field.
Saving lowers stock immediately. When you book with **Buchen** (**Book**),
the dialog closes and the page where you started updates. On the full
form page, **Buchen** opens **Offene Abgaben**.
Deliveries to a recipient stay open until you collect them on a note or
reverse them. Deliveries for own use are complete when you book them and
are excluded from the open list and delivery notes.

In **Offene Abgaben**, find the recipient by name. Each recipient has
a separate table headed by their name and delivery count. Recipients
with the same name have separate tables. Within each table, the oldest
deliveries come first. If a delivery went to the wrong recipient,
reverse it and book it again with the right one.

To write a delivery note, sign in and choose **Lieferschein erstellen**
(**Make delivery note**) above the recipient's table in **Offene Abgaben**.
This opens the form for that recipient. You can also switch to
**Lieferscheine** (**Delivery notes**) and choose **Neuer Lieferschein**
(**New delivery note**) at the top right. A note collects open
deliveries and leaves stock unchanged. **Neuer Lieferschein** starts
with one of three screens.

- With no open deliveries, it says **Es gibt keine offenen Abgaben.**
  (**There are no open deliveries.**) and offers **Abgabe buchen**
  (**Book delivery**), which opens the delivery form in the same dialog.
- With open deliveries to one recipient, it opens that recipient's
  note form.
- With open deliveries to several recipients, it lists them, each with
  its number of open deliveries. Choose a recipient to open that
  recipient's note form in the same dialog.

The note form fixes the recipient and checks all that recipient's open
deliveries. Leave at least one checked and clear the check boxes for any
deliveries you want to leave open. The number is filled in with a
suggestion, which you can change. The note date defaults to today and
must fall between the newest checked delivery's date and today,
inclusive. Saving creates one current note with one line per item and
batch. Each line totals the container counts of its checked deliveries.
The deliveries keep their dates and link to the note in the item
ledger. The original bookings already lowered stock. Collecting the
deliveries leaves stock unchanged.

If the recipient has no open deliveries left when you open its note
form, the dialog starts as **Neuer Lieferschein** does. If a delivery
you checked has already been collected or reversed when you save, the
form shows an error and the application saves nothing.

Old stock entered without a batch stays under **unbekannt** (**unknown**)
until you deliver it. Use the batch number printed on the containers.
If it has no record yet, choose [**New batch**](#record-a-batch) for the
item's substance. Enter the batch number, clear the default date and
leave the amount empty. Yearly stock-taking (**Inventur**) to assign
batches outside a delivery is still pending.

When you book a delivery, the application uses containers already
recorded under its batch first. If that share is too small, the
application moves the shortfall from unknown stock into the named batch
before booking the delivery.
The item's ledger shows this move as **Zuordnung** (**Assignment**).
Its note column stays blank, even after a note collects the delivery.
If any row asks for more containers than its batch and the item's
unknown stock hold together, the application refuses the whole booking
and changes nothing. A historical note records consumption without
changing stock.

In **Lieferscheine** (**Delivery notes**), find the newest notes first.
Filter by item or search by number or recipient. In both views, each
row shows the note's number, date, recipient and number of lines.
Marks beside the number show whether the note was **nachgetragen**
(**entered later**), **storniert** (**reversed**) or **teilweise storniert**
(**partly reversed**). In **Details**, select a row and read the article,
batch and container count for each delivery line under **Zeilen**
(**Lines**).
Choose **Lieferschein öffnen** (**Open delivery note**) to open the note's
page.

On the note page, each batch links to its own page. Each line also
shows the item's current storage path under **Lagerort** (**Storage
place**), including on historical notes and reprints. A line on a
current note can include several deliveries. The note page lists each
delivery with its date and who booked it. If you reverse some deliveries
on a line, the line shows
**teilweise storniert** (**partly reversed**). If you reverse them all,
it shows **storniert** (**reversed**). Print the note as a pick list when
fetching the containers. Use the **Lieferscheine** (**Delivery notes**)
back link to return to the list.

On the item page, **Gebinde nach Charge** (**Containers by batch**)
shows the count for each batch with stock and links to its page. It
shows the **unbekannt** count when there are containers of unknown
batch. Open a batch to see which items hold its containers and how
many they hold. The batch page also lists its current and historical
delivery lines, with **nachgetragen** (**entered later**) and
the same **storniert** and **teilweise storniert** marks where applicable.

Stock changes only through bookings. The item page's ledger records the
opening count, deliveries, assignments, fillings, corrections and
reversals. Each entry shows its date, who booked it, the item's total
count after the booking and the batch, or **unbekannt** for a movement
in that share. The ledger shows **offen** (**open**) and the recipient
for an open delivery. For a delivery booked for own use, it shows
**Eigener Bedarf** (**Own use**). For a delivery on a note, it shows
the note link and recipient.

After counting the containers, choose **Bestand korrigieren**
(**Correct count**) to correct one share. Choose a batch of the item's
substance or keep the default, **unbekannt**. Each choice shows its
recorded count. Enter the actual count for that share and a note
explaining the correction. The item's total changes by the difference.

The preview shows the share's count and the item's total before and
after the correction, with the resulting stock level. This form and the
vessel correction, withdrawal, disposal, transfer and filling forms show
the preview above the buttons, marked **Noch nicht gebucht** (**Not yet
booked**). It says **Verfügbarkeit wird beim Speichern erneut geprüft**
(**Availability is checked again on saving**). The preview updates as
you change the fields. If the application refuses the booking, the
preview still reflects your input.

In the item ledger, **Stornieren** (**Reverse**) is available only for
deliveries and fillings. Reverse each delivery separately, even if a
note groups several on one line. You can also reverse an open delivery
from **Offene Abgaben**. Give a note when you reverse a booking.
Reversing a delivery returns its containers to its batch and removes
them from the quarter's consumption or own-use count. A reversed open
delivery leaves **Offene Abgaben** and cannot be collected. Any
assignment stays in the ledger and in effect. Reversing a filling
removes its containers from the filling's batch and returns the amount
taken to the source vessel. That batch must still hold enough
containers. For a filling from a flask, the order must still be planned
or running.

The application keeps ledger entries and delivery notes on record.
Ledger entries are read-only. You can edit a delivery note's number,
recipient and note. Editing the recipient also changes the recipient
of the deliveries on that note. The date and lines are fixed.

#### Enter past consumption and read stock levels

On an item page with an article number, choose **Verbrauch nachtragen**
(**Enter consumption**) to enter a past or current quarter's container
count. You cannot enter a quarter that has not begun.
Entering another value for the same quarter replaces it; leaving the
count empty removes it.

Handouts count toward consumption in the quarter when you deliver the
stock. This includes open deliveries. Collecting them on a note keeps
them in the same quarter. Historical notes count in the quarter of the
note's date. Deliveries booked for own use count separately.

To correct a quarter, choose **Ändern** (**Change**) beside its value
in the item page's table of quarters, or **Nachtragen** (**Enter**)
where it has none. The form opens in a dialog for that quarter, filled
in with the stored count and naming the value a save replaces. The
chart and table also appear in the dialog. Use the table's links to
change quarters in the same dialog. If you have made changes, choose
**Änderungen verwerfen** (**Discard changes**) to switch quarters or
**Weiter bearbeiten** (**Keep editing**) to stay on the current quarter.
A quarter that has not begun, or that holds lines of a historical
delivery note, has no such link. Every entry, change and removal of a
quarter's value appears in the item's history under **Verbrauch Q3
2026** and the like, with the old and new count.

To find a historical delivery note, open **Wartung** (**Maintenance**)
under **Einstellungen** (**Settings**) or go to `/maintenance/`. Its
**Historische Lieferscheine** (**Historical delivery notes**) tab counts
the historical notes and lists them newest first by default.
Search by note number or recipient name, or use **Empfänger**
(**Recipient**) to show one recipient's notes. Choose a column heading
to sort. Each row shows the note number, date, recipient, line count and
any reversal mark.

In the **Details** view, select a row to read the note and its lines.
Open the note by its number or with **Lieferschein öffnen** (**Open
delivery note**). The **Historische Lieferscheine** (**Historical
delivery notes**) back link returns to the list in **Wartung**.

To record an old paper delivery note, sign in and choose
**Historischer Lieferschein** (**Historical delivery note**). The dialog
takes a number, filled in with a suggestion you can change, a date, an
optional recipient and note, and rows as on the delivery form. These notes
add consumption on the note's date without changing stock, and the delivery
list marks them **nachgetragen** (**entered later**). For each item and
quarter, use either an entered consumption value or these old notes;
the application refuses to combine them. Remove an entered value before
entering the old notes behind it. You can reverse a note entered later
as a whole, with a required note explaining why.

The yearly mean normally covers complete calendar years before the
current year, starting with the item's first year with data. The quarterly
mean is a quarter of that yearly mean. The current year has its own column
and normally does not enter the mean.

If all consumption above zero falls in the current year, the application
projects the means from that year instead. It counts the days from the
start of the quarter with the first positive consumption through today,
including today, using at least 91.3125 days, one average quarter. The
projected quarterly mean is this year's consumption times 91.3125 divided
by that day count; the yearly mean is four times the quarterly mean.
From the next year, the means use complete calendar years again.

The item page charts quarterly consumption for the last two complete
years and the current year. Its table, beside the chart and newest
quarter first, adds entered consumption and deliveries in the **Summe**
(**Total**) column. Read the containers used in the lab in the **Eigener
Bedarf** (**Own use**) column for each quarter. Own use is excluded from
the consumption totals, chart and means.

**Coverage** is stock divided by mean quarterly use, expressed in
quarters. Use combines consumption and own use. The application
calculates its mean by the same rules as the consumption mean. It uses
mean quarterly use to determine the stock level too, so an item used
only in the lab can have coverage and a stock level based on that use.
Coverage is blank without a positive mean of use and for dormant or
never-delivered items. Their consumption means still show when available.
The item list, details pane and item page use the same format for
projected means and their coverage as for figures based on complete
years.

Every item has exactly one stock level: the first matching row below.
The item page and planning list show the level's name alongside its
coloured stock count; the item list shows the count alone.

| Level | Colour | When it applies |
|---|---|---|
| ruhend (Dormant) | Dark grey | Set aside as not needed or discontinued, or has had use but none in this calendar year or the previous one |
| noch nie abgegeben (Never delivered) | Light slate blue | No use above zero |
| aufgebraucht (Out) | Red | No containers |
| kritisch (Critical) | Orange | Above zero, below half the mean quarterly use |
| niedrig (Low) | Yellow | At least half the mean quarterly use, below that mean |
| beobachten (Watch) | Pale green | At least the mean quarterly use, below twice that mean |
| ausreichend (Sufficient) | Darker green | At least twice the mean quarterly use |

Dormant and never-delivered items keep those levels even with no
containers left. A positive entered consumption value, a delivery or a
line on a historical note can count as use.

The item page's **Prognose** (**Forecast**) section shows how demand is
estimated, as labelled figures: **Mittel**, **Varianz** and **Basis**
(**Mean**, **Variance**, **Basis**) for quarterly totals, or **Rate**,
**Ereignisse**, **Median** and **Max.** for demand events; how many days the filled containers last at the chosen
certainty, its runway on hand, and the delivery rhythm. The article's
page shows the figures that concern all sizes together: the last
delivery, usable bulk, combined runway, synthesis time with its basis,
slack, latest start and priority. Figures estimated from quarterly
totals are marked **grob** (**rough**). A dormant item shows **Ruhend,
keine Prognose.** (**Dormant, no forecast.**). Without demand, it shows
**Kein Verbrauch, keine Prognose.** (**No consumption, no forecast.**).

The article's forecast gives the amount a new synthesis must yield to
cover its synthesis time, the delivery buffer and the target coverage,
beyond the containers and usable bulk already available. The delivery
rhythm counts demand events. For each item, deliveries on the same day
to the same recipient form one demand event, with counts added across
batches. Own-use deliveries form one demand event per day for each item.
Each historical note forms one demand event per item, dated as the note.
Reversed deliveries and reversed historical notes are excluded.

**Letzte Lieferung** (**Last delivery**) shows the date of the latest
demand event. The forecast also shows the number of demand events in the
past 365 days. With at least three demand events in the past 730 days,
it shows their usual interval, the median gap in whole days, and the
next delivery expected that long after the last. Each forecast figure
names the parameters it uses.

#### Record a batch

Record a batch to trace material to the run that made it or to its
supplier. For a synthesis, choose **Charge erfassen** (**Record batch**)
under the run while the order is planned or running. The form fills in
the first product of the stage, or the order's substance for a plain stage,
and today's date. If you change **Substanz** (**Substance**), choose another
substance the stage makes. Enter the batch number and yield. If the run
names a journal entry, the batch uses that entry and the field is
read-only. You can record several batches from one entry, for example
for separate fractions.

Enter the yield and choose its unit (`mg`, `g`, `µmol` or `mmol`) beside
it. To record the yield directly in a stored vessel, search by path in
**Ort** (**Location**) and choose a storage place. Leave **Ort** empty
to put the yield in a flask. The yield stays on the batch record as
material moves out of its vessels.

For a purchase or material made without a recorded run, choose
**Neue Charge** (**New batch**) at the top right of **Chargen**
(**Batches**). It fills in the selected batch's substance, which you can
change. With no row selected, the substance field starts empty.
For a purchase, you can also choose **Wareneingang** (**Goods receipt**)
on **Handelschemikalien**. The goods receipt always records a bought batch
and shows the supplier fields.
A substance can have made and bought batches.

When **Substanz** (**Substance**) is available, search by name, article
number or ID and choose a match. The form at
`/inventory/batches/new/?substance=<id>` fills in the substance and keeps
it editable. **Neue Charge** on a numbered item's page adds `&fixed=1`
to fix the substance. The **Neue Charge** and **Wareneingang** buttons in
the **Details** panes on **Zwischenprodukte** and **Handelschemikalien**
also fix the substance. In these dialogs, the substance name appears
under the heading. The substance field and its **+ Neue Substanz**
(**+ New substance**) button are hidden.

Only **Neue Charge** offers **Herkunft** (**Source**), a two-part switch
between **hergestellt** (**made**) and **gekauft** (**bought**). It shows
the batch and journal fields for made stock or the supplier fields for
bought stock.
The form hides the other source's fields and ignores them when you save.
A run's batch form always records made stock and has no source choice.

- For **hergestellt** (**made**), the default, enter a batch number of at
  most 30 characters. Made batch numbers are unique across substances
  and regardless of case. You can also enter a journal reference as
  `<code>/<number>`.
- For **gekauft** (**bought**), you can pick a supplier from the list
  maintained on the **Lieferanten** (**Suppliers**) page in **Stammdaten**
  (**Master data**) and enter the supplier's article number and batch
  number.

In the main batch dialog, choose **New substance** beside **Substance**
or **New supplier** beside **Supplier** to add a missing record.
Saving the record selects it in the batch form.

The date defaults to today. You can add a note. To open the first stored
vessel, enter an amount and choose its unit beside it. If you know where
the vessel is stored, choose its storage place in **Ort**. The batch's
substance, source and the run that made it are fixed once saved.

Search **Chargen** (**Batches**) by the substance's name in either
language, the batch number, the supplier's batch number or the supplier.
The list shows source, journal entry, date, yield and stock by unit, newest
dated batches first. Open a batch to see its order, stage, run and journal
entry or its supplier details, its vessels, fillings and change
history. **Bearbeiten** (**Edit**) updates the batch details. For a made
batch, it shows the yield and its unit side by side. **Neues Gefäß**
(**New vessel**) records a stored vessel with its own opening amount,
unit, location and note. Choose the unit beside the opening amount
and search by path in **Ort** to choose a storage place.

#### Find and move material in vessels

Choose **Neues Gefäß** (**New vessel**) at the top right of **Bulk** or
the **Gefäße** (**Vessels**) tab under **Chargen** (**Batches**) to create
a stored vessel. **Bulk** offers source vessels and batches only for
substances with an article. Use the **Modus** (**Mode**) switch to
choose between transfer and new stock.
The form starts in transfer mode when it has an open source vessel to
offer, and in new stock mode otherwise.

- Use **Aus Gefäß / Kolben umfüllen** (**Transfer from vessel / flask**)
  to move material from an open vessel into the new one. Enter the amount
  in the source vessel's unit. The booking deducts that amount from the
  source.
- Use **Neuer Bestand zu bestehender Charge** (**New stock for existing batch**)
  to record an opening amount and unit for a batch. If the batch is missing,
  choose **Neue Charge** (**New batch**) beside **Charge** (**Batch**).
  Saving there selects the batch in the vessel form.

**Gefäße** (**Vessels**) shows open vessels of every substance,
including substances without an article. From left to right, the columns
are **Gefäß** (**Vessel**), **Name**, **Art** (**Kind**), **Charge**
(**Batch**), **Herkunft** (**Source**), **Menge** (**Amount**), **Ort**
(**Location**) and **Datum** (**Date**). **Name** shows the full substance
name, **Ort** shows the storage path and **Datum** shows the batch date.
**Herkunft** shows the linked order number for a made batch or the
supplier for a bought batch. The cell is empty if the batch has no order
number or supplier to show.

To narrow the list, choose an **Art**.

- **Kolben** (**Flask**) holds a run's yield when you record it without
  a storage location.
- **Endprodukt** (**End product**) is a stored vessel whose substance
  has an article.
- **Zwischenprodukt** (**Intermediate**) is a stored vessel of a made
  batch whose substance has no article.
- **Handelschemikalie** (**Commercial chemical**) is a stored vessel of
  a bought batch whose substance has no article
  (`/inventory/vessels/?kind=commercial`).

A vessel at zero is used up. Tick **Auch aufgebrauchte** (**Used-up
vessels too**) to include those vessels. Open a vessel to see its batch,
amount, location and ledger. The ledger links fillings to items and
transfers to the other vessel. For each withdrawal, it shows the stage
and run and links to the order.
Reversals identify the movement they reverse. Use **Bearbeiten**
(**Edit**) to change the location or note. Search by path in **Ort**
to choose a new storage place. After weighing, use
**Korrigieren** (**Correct**) to record the amount and give a note.
The vessel's unit appears beside the amount. Each vessel keeps its batch
and unit and stays a flask or a stored vessel.

The correction preview shows the vessel's amount before and after,
with the difference and its sign.

To record material you discard, choose **Entsorgen** (**Dispose**) on
the vessel page or under **Aktionen** (**Actions**) in the vessel's
details. The action is available on a flask that holds material and
belongs to a planned or running order. The form starts with the flask's
full amount in its unit and today's date. To discard only part, enter a
positive amount up to what the flask holds. Use today or an earlier date
and enter the required **Grund** (**Reason**).

Like a withdrawal, the disposal preview shows the amount before and
after. If you enter more than the flask holds, it shows **zu wenig**
(**too few**) in place of the amount after. Saving deducts the amount and
records it in the flask's ledger as **Entsorgt** (**Disposed**) with the
date and reason. To fix the recorded amount after a mistaken disposal,
use **Korrigieren** (**Correct**) while the order is still planned or
running. Once an order ends, fails or is cancelled, its flasks stay empty
and locked for bookings.

For a vessel of a bought batch, choose **Details** in **Gefäße** (**Vessels**)
and select its row. Read the opening date or **versiegelt** (**sealed**)
under **Angebrochen** (**Opened**) in the **Gefäßdaten** (**Vessel
details**) widget. The vessel page shows the same information under
**Zustand** (**State**).

A vessel you enter for a bought batch starts sealed. The first filling,
withdrawal or transfer out marks it opened on the movement's date. If a
transfer creates the vessel, it starts with that transfer's date as its
opening date. The opening date is retained through corrections and
reversals.

To enter or clear a bought vessel's opening date, choose **Bearbeiten**
and change **Angebrochen am** (**Opened on**). Use today or an earlier
date, or clear the date to mark the vessel sealed. Vessels of made
batches have no opening date.

To take material into a synthesis, start with either the source vessel
or the receiving run. From an open vessel, choose **Entnahme**
(**Withdraw**) at `/inventory/vessels/<id>/withdraw/` and select a run in
**Ansatz** (**Run**). From the [order page](#first-account-and-orders),
choose **Entnahme buchen** (**Book withdrawal**) in the run's
**Journal & Material** and select a source in the searchable vessel table.
Both paths require a planned or running order. Enter the amount and date.
The vessel's unit appears beside the amount. The amount must be above
zero and within the available stock. The **Stornieren** (**Reverse**)
button beside a withdrawal returns the amount to the vessel as soon as
you choose it. Each withdrawal can be reversed once.
A closed order's flask stays empty. You can correct its amount or
reverse a withdrawal only while the order is planned or running.

The dialog names the vessel with its substance, kind, location and
amount. The withdrawal preview shows the vessel, with its substance, and
its amount before and after. Once a run is chosen, the preview also names
it: the order's number and substance, the stage and the run, followed by
the run's journal entry if it has one.
If the amount entered exceeds what the vessel holds, **zu wenig**
(**too few**) replaces the amount after withdrawal.

To move material into storage or divide a batch between vessels, choose
**Umfüllen** (**Transfer**) on the source vessel. Enter the amount in the
source vessel's unit, shown beside the field. Choose another stored vessel
of the same batch or search by path in **Ort eines neuen Gefäßes**
(**Location of a new vessel**) and choose a storage place for a new one.
Enter the date and any note.
A new vessel uses the source's unit. A transfer between mass and amount
of substance requires the substance's molar mass. Both ledgers record
the transfer. If it was wrong, use a transfer back where allowed or
record a correction.

The transfer preview shows the source vessel's amount before and after,
or **zu wenig** (**too few**) in place of the amount after if the source
holds too little. For an existing target, it shows the current amount
and, if the transfer can go ahead, the amount after, both in the
target's unit. For a transfer to a new vessel, it shows **Neues Gefäß**
(**New vessel**) with the storage path and amount if the source holds
enough.

#### Fill containers

To find a vessel for filling, choose **Bulk** under **Endprodukte**.
The list includes every open vessel of a substance with an article,
including flasks and bought stock. In **Tabelle** (**Table**), each
row identifies the article, linking to its page, the vessel and batch
and shows the source,
amount, storage path and batch date. A flask shows **Kolben** (**Flask**)
under **Ort** (**Location**).
Search by name, article number or batch, or filter by **Ort**,
**Herkunft** (**Source**) or **Nur Kolben** (**Flasks only**).
Use **Ort** to find stored vessels at a place or anywhere under it.
The choices show the places in use on the list and the places above
them in the tree. The address uses the place's ID in the `location`
parameter.

**Reicht für** (**Fills**) shows how many whole containers the vessel
can fill at each size, for example `25 × 100 mg oder 2 × 1 g`. Read
the sizes as alternatives. **Molmasse fehlt** (**Molar mass missing**)
beside a size means the application needs the molar mass to calculate
that count. When you sign in, choose a count and size to open
**Abfüllen** (**Fill**) with that vessel selected. In **Details**,
**Gefäßdaten** (**Vessel details**) shows the selected vessel's batch,
source, amount, location and filling options. **Letzte Buchungen**
(**Newest movements**) shows its five newest movements. Choose
**Gefäßseite öffnen** (**Open vessel page**) to read its full ledger.

On an item page, choose **Abfüllen** (**Fill**) and select an open
vessel of the same substance.

From an order, choose **Abfüllen** (**Fill**) on an unfinished
**Abfüllen** task that names an item. The item's form starts with the
number of containers still to fill if the task has a target count above
the filled count. If the stage's runs made batches of the item's
substance that still have material in a flask, the form selects the
flask from the newest of those batches. You can change the count or
select another vessel before booking.

The form shows each vessel's kind, storage path when recorded and
amount. Enter the container count. You can also enter the amount taken
in the vessel's unit. **Menge vorschlagen**
(**Propose amount**) calculates that amount without booking it. Leaving
the amount empty when booking uses the proposal. Conversion between
mass and amount of substance uses the molar mass in the registry.
Enter the amount yourself if the conversion needs a missing molar mass.
The booking adds the containers to the item's share for the vessel's
batch and deducts the amount from the vessel in the same operation.
If there is too little material, neither changes.

The filling preview shows the item's count before and after, with the
resulting stock level. The amount taken is the amount you enter or,
while the field is empty, the amount marked **Vorschlag** (**Proposal**).
The preview shows the vessel's amount before and after, with **zu wenig**
(**too few**) in place of the amount after if the vessel holds too little.
If a missing molar mass prevents a proposal, the preview asks you to
enter the amount.

On the item page, **Bulk** shows the amounts by unit and the total
number of whole containers the bulk can fill. It lists each open
vessel's amount and how many whole containers it can fill. The total
adds the counts for vessels whose amounts convert into the item's unit.

Staff can inspect articles, items, batches, vessels, delivery notes
and movements at `/admin/`. The item's counts by batch are
read-only. A batch can be deleted only if no run made it and no
vessel, stock share, delivery line or movement refers to it. An item or
vessel can be deleted only while its ledger holds just its opening
entry. An item must also have no delivery-note lines. Deleting such an
item or vessel deletes its opening entry.
An article can be deleted only while it has no items; its article number
is read-only once set.


### Production planning

Use production planning to decide when to fill containers or start a
synthesis. It computes a priority from consumption, available stock and
synthesis durations, with the same figures visible to everyone. Choose
**Aufträge** (**Orders**) under **Labor** (**Lab**) in the sidebar. It opens
the order list on the tab of the same name. Switch to **Bedarf**
(**Demand**) for the planning list, or open `/planning/` directly.

Planning groups the container sizes of an article because one synthesis
replenishes the bulk used to fill them. Orders and vessels match the
article by substance. An article without a number has no forecast.
Dormant and never-delivered items have no demand model, runway or actions
and do not contribute to planning figures. If every item is dormant or
never delivered, the article has no
forecast. These sizes still appear with their stock levels when another
size gives the article a forecast.

An article's **runway** is how many days the stock lasts at the chosen
certainty, 95 % by default. Bulk is shared between sizes so that it counts
once. For **usable bulk**, planning subtracts the largest convertible
container size with demand from each convertible open vessel's amount.
Vessels with less material contribute zero. The estimate accounts for
the need to fill whole containers.

The synthesis time is the longest of the article's last three completed
syntheses; cancelled and failed orders do not count. Until three exist,
the default of 21 days also counts. **Slack** is runway minus the buffer
for QC, filling and the unforeseen, minus synthesis time. **Latest start** is
today plus that slack. By default, priority is high below 14 days of
slack, medium from 14 to below 56, and low from 56. Work already under way
does not change the article's priority.

With enough demand events, own use included, the forecast uses their
measured rate and sizes. Otherwise it estimates demand from quarterly
totals and marks its figures **grob** (**rough**). Forecasts depend on the
entered history. They assume independent demand events at a steady rate
and do not model seasons.

The planning list shows articles with a forecast whose priority is high
or medium, or for which an action is due. Choose **Alle Artikel** (**All
articles**) (`/planning/?all=1`) to see every article with a forecast.
**Zurücksetzen** (**Reset**) keeps this choice when it clears the filters.
Rows are ordered by slack, smallest first, then by article number. Each
row shows the article number in **Artikelnr.**, a column of its own you can
sort by, and the name in **Artikel**, the name opening the article's page, with
stock, level and runway on hand for each container size. Container sizes
link to their item pages. The row also shows demand per year, the last
delivery and usable bulk in the **Bulk** column. It gives the article's
runway, synthesis time, latest start, priority, orders and actions.
Planned and running orders link to their order pages and show their
expected end, with **verspätet** (**late**) when their slack is below
zero. The line above the table shows the parameters in force.

Actions are not records that anyone enters. Planning works them out
from stock, open vessels and orders each time the list loads, and an
action disappears by itself once its cause is gone: after the filling,
once the vessel's amount converts, or as soon as a matching order is
planned, which the row then lists under its orders. You cannot add an
action of your own or dismiss one.

Use the actions offered for each article:

- `Abfüllen <size>` (`Fill <size>`) opens that size's filling dialog
  when its filled containers last less than the buffer and an open
  vessel can fill at least one container.
- **Bulk prüfen** (**Check bulk**) opens the **Bulk** list with the
  article number entered as the search term. It appears when the amount
  in an open vessel cannot be converted because its substance has no
  molar mass in the registry.
- The synthesis action appears when priority is high or medium,
  no matching order is planned or running, and the amounts in all open
  vessels of the article's substance can be converted. A vessel whose
  amount cannot be converted may hold enough material, so check it
  first. This action is a link when you are signed in and plain text
  otherwise.
  For each usable sequence that makes the article's substance (see
  [Procedures and synthesis sequences](#procedures-and-synthesis-sequences)),
  it offers **Synthese planen über &lt;ID&gt;**
  (**Plan synthesis via &lt;ID&gt;**), in sequence-ID order.
  The link uses the substance and sequence IDs to fix both choices
  and the route. The dialog selects the proposed start step if it is
  still available. You can choose any available start step.
  When no usable sequence makes the substance, **Synthese planen**
  (**Plan synthesis**) uses the substance ID to fix the substance alone.
  You can still choose **Mit Syntheseweg** or **Ohne Syntheseweg**.

To skip work whose product is already in stock, planning proposes the
latest sequence step whose preceding step's intermediate has an open
vessel. An intermediate is the first product of one step that the next
step takes as a substrate. Any vessel with an amount above zero counts,
including a flask or a vessel of a bought batch. When no such
intermediate is in stock, planning proposes step 1. For a later step,
the action adds **ab Stufe &lt;k&gt;, &lt;name&gt; vorrätig**
(**from step &lt;k&gt;, &lt;name&gt; in stock**).
Planning reserves nothing and does not check whether the vessel holds
enough. Check the amount and confirm or change **Start at step** before
saving the order. Skipping steps does not shorten the forecast's synthesis
time.

Staff edit one parameter record at `/admin/planning/parameters/`;
changes stay in its history. The defaults apply when no record exists.

| Parameter | Default | Range and meaning |
|---|---|---|
| Certainty | `0.95` (95 %) | `0.5`–`0.999`; probability that stock lasts its runway |
| Buffer | 28 days | 0–365 days; time from synthesis end until the product can be delivered, for QC, filling and the unforeseen |
| Default synthesis time | 21 days | 1–730 days; also counts until three completed syntheses exist |
| History | 12 quarters | 4–40 complete quarters for estimating demand |
| Minimum demand events | 6 | 3–100 demand events; below this count, quarterly totals give a rough forecast |
| High priority below | 14 days of slack | At least 0 and below the medium threshold |
| Medium priority below | 56 days of slack | Above the high threshold |
| Target coverage | 365 days | 30–1095 days beyond synthesis time and the buffer for sizing a new synthesis |

See [Production planning in English](docs/PLANNING.md) or
[Production planning in German](docs/PLANNING.de.md) for the calculation
and examples.

### Update the lab application

From `deploy/`, pull the new code and take a backup. Rebuild `app`
only after the backup succeeds. On startup, `app` applies pending
database migrations before serving requests.

```sh
git pull
docker compose run --rm backup once
docker compose up -d --build app
docker compose restart web
```

Restarting `web` makes Caddy read the Caddyfile again after an update
changes it. Then open `/` to check that the lab overview appears.

Startup runs `demo_data --if-empty`, which seeds only a database
without lab records, so a demo database keeps the data set it was
seeded with. When an update changes the demo data set or the records
it holds, reseed the demo database once `app` finishes starting. From
`deploy/`, run the following command on the demo stack.

```sh
docker compose exec app python manage.py demo_data --replace
```

This replaces all demo lab records and their histories, including
records you added after seeding.

### Back up and restore

Use a backup set to recover the lab database and its deployment settings
on the same server or a new one.

#### Take and keep backup sets

The `backup` service writes a set at startup and every 24 hours. It keeps
the 14 newest sets. Change `ORGSYNDB_BACKUP_HOURS` for the interval and
`ORGSYNDB_KEEP_BACKUPS` for the number of sets to keep.

Each set is a directory under `deploy/backups/` named
`orgsyndb-<UTC time>`, with the time written as `YYYYMMDDTHHMMSSZ`.

| File | Contents |
|---|---|
| `lab.dump` | The lab database in PostgreSQL's custom dump format, read by `pg_restore`. |
| `orgsyndb.env` | A copy of the deployment settings file, when present. |

Only the owner can access the set directory (mode 700) and read its
files (mode 600). The service stores sets on the deployment host and
leaves files outside those sets alone. Protect any copies you make
because they contain password hashes and deployment secrets.

To take a set immediately, run this from `deploy/`.

```sh
docker compose run --rm backup once
```

The command waits if another backup is running. A set appears under its
final name when complete. A failed backup removes its partial set.

#### Restore a set

The restore replaces the current lab database. Run these steps from
`deploy/`.

1. On a new server, put the set directory in `deploy/backups/` and copy
   its `orgsyndb.env` to `deploy/orgsyndb.env` before starting the database.
   The restore uses `POSTGRES_USER`, `POSTGRES_DB` and `POSTGRES_PASSWORD`
   from the deployment settings. Use application code from the version
   that wrote the set or a newer version.
2. If you need to keep the current database, take a backup first.

   ```sh
   docker compose run --rm backup once
   ```

3. Stop the other services and leave `db` running.

   ```sh
   docker compose stop web app backup
   docker compose up -d db
   ```

4. Run the restore. Replace `orgsyndb-<UTC time>` with the directory name
   under `backups/`.

   ```sh
   docker compose run --rm restore restore 'orgsyndb-<UTC time>'
   ```

   The first `restore` names the service and the second names the script
   command. The command checks for the set and `lab.dump` before changing
   the database. It drops and recreates the database, then loads the dump.
   If a restore step fails, the command reports the failed step and exits.
5. After the restore succeeds, start the services again.

   ```sh
   docker compose up -d
   ```

## Local development

### Start the lab locally

Use Python 3.14 or later and uv, the Python project manager. The
application declares its dependencies in `pyproject.toml` and
locks them in `uv.lock`.

Run a local PostgreSQL server. For example, start PostgreSQL 18 with
Podman or use the same command with `docker`.

```sh
podman run -d --name orgsyndb-pg -e POSTGRES_USER=lab \
  -e POSTGRES_PASSWORD=lab -e POSTGRES_DB=lab \
  -p 127.0.0.1:5432:5432 postgres:18
```

The default local database URL is
`postgres://lab:lab@localhost:5432/lab`. Set `ORGSYNDB_DATABASE_URL` to
connect to another database. From the repository root, run the following
commands.

```sh
export ORGSYNDB_DEBUG=true
uv run python src/manage.py migrate
uv run python src/manage.py runserver
```

Open <http://127.0.0.1:8000/>. Add substances in the [substance
registry](#substance-registry). To try the demo locally, create a
separate database, for example `demo` on the same PostgreSQL server.

```sh
podman exec orgsyndb-pg createdb -U lab demo
```

At the repository root, use that database and seed it before starting the
server.

```sh
export ORGSYNDB_DEBUG=true
export ORGSYNDB_DEMO=true
export ORGSYNDB_DATABASE_URL=postgres://lab:lab@localhost:5432/demo
uv run python src/manage.py migrate
uv run python src/manage.py demo_data
uv run python src/manage.py runserver
```

A successful run reports the seeding date and the numbers of accounts,
substances, items, delivery notes and orders it wrote. Sign in with an
account from [Demo deployment](#demo-deployment). To renew the records,
run `uv run python src/manage.py demo_data --replace` against the same demo
database.

### Run the tests

Run tests at the repository root against a local PostgreSQL server. Django creates
a separate test database, `test_lab` for the local `lab` database, so the
database user needs permission to create databases. While working, run
the tests for the area you change, for example
`uv run pytest src/tests/test_inventory_table.py`. The branch's starting
commit supplies the CI baseline. If CI has no result for that commit or
the run failed, run the full suite locally with `uv run pytest -n auto`.

The default run excludes tests marked `browser` and `demo_data`. Use the
browser tests to check interactions such as sorting lists and saving
dialogs. Playwright drives the application in Chromium's headless shell.
Install the Chromium build for the locked Playwright version once, then
run the tests.

```sh
uv run playwright install --only-shell chromium
uv run pytest -m browser
```

For a parallel browser run, use
`uv run pytest -m browser -n auto --dist=loadscope` to keep each test
class on one worker. For a failed browser test, look in
`test-results/<test id>/` for `screenshot.png` and the Playwright
trace. Open the trace with `uv run playwright show-trace <path>/trace.zip`
using that test's results directory. To test writing the demo data set
locally, run `uv run pytest -m demo_data`.

[Lab application](.github/workflows/webapp.yml) runs the default suite and
the browser tests in parallel jobs on PostgreSQL 18. It runs on pushes
except those that change only specifications (`openspec/`), ideas
(`ideas/`) or Markdown files.
[Demo data (informational)](.github/workflows/demo-data.yml) runs the
demo data tests separately. See [Development notes](docs/DEVELOPMENT.md)
for test setup and CI details.

### Lab application commands

Run Django commands at the repository root with
`uv run python src/manage.py <command>`. In a container deployment, run them
from `deploy/` with `docker compose exec app python manage.py <command>`.

| Command | What it does |
|---|---|
| `migrate` | Applies pending changes to the database schema. |
| `runserver` | Starts the local development server. |
| `createsuperuser` | Creates the first administrator account. |
| `demo_data [--replace \| --if-empty]` | Writes invented lab records. See [Demo deployment](#demo-deployment) for the flag and replacement rules. |
| `schema_diagram [--check] [--output PATH]` | Writes the database diagram or checks it with `--check`. `--output PATH` chooses another file. |

The standalone [database diagram](docs/database-schema.html) shows
the lab application's tables and relationships. The test suite checks
that it matches the models. After changing a model, regenerate the
diagram at the repository root and commit the file.

```sh
ORGSYNDB_DEBUG=true uv run python src/manage.py schema_diagram
```

Use `--check` to check the file without writing it. The command exits
with status 1 if the file is missing or out of date. To move a table in
the diagram, edit `GRID` in `src/orgsyndb_web/schema_diagram.py` before
regenerating.

## German procedure writing

- [German procedure style guide](docs/STYLE.de.md)
- [German organic-synthesis glossary](docs/GLOSSARY.de.md)
