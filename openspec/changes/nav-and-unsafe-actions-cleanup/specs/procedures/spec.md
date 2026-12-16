## MODIFIED Requirements

### Requirement: Procedure review
A signed-in user SHALL review a procedure with actions, each posting to its URL and answering with the page it leads to and a message; refused, it changes nothing and answers with the page it was posted from and the refusal as an error message:

- `Prüfen` (`Check`), `/procedures/<ID>/revisions/<n>/check/`, on the procedure's page and the draft page where the draft is shown, to a signed-in user who is not among the draft's authors, opens a confirmation in a dialog: headed `Revision prüfen` (`Check revision`), it names `<ID> <title>` and asks `Revision <n> prüfen? Eine geprüfte Revision kann nicht mehr bearbeitet werden; Änderungen brauchen einen neuen Entwurf.` (`Check revision <n>? A checked revision can no longer be edited; changes need a new draft.`). Its button `Prüfen` posts the hidden field `seen` (Procedure forms) of the page the dialog was opened from. Confirmed, the check sets the draft's `checked_by` to the user and `checked_at` to now, says `<ID> Revision <n> geprüft.` (`<ID> revision <n> checked.`) and leads to `/procedures/<ID>/`. A check of a revision that is no longer a draft or whose `edited_at` differs from `seen` is refused with `Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.`, so that a user checks only the text they saw. Confirmed or refused in the dialog, the check behaves as a form saved or refused there (web-app "Form dialogs"): a check confirmed on the page that shows the draft leaves that page in place, showing the procedure checked, one confirmed on the draft page leads to `/procedures/<ID>/`, and a refusal shows the confirmation again with the refusal. `Abbrechen` on the confirmation shown as a page returns to the page it was opened from. An author is shown `Prüfen kann nur, wer nicht Autor ist.` (`Only someone who is not an author can check.`) instead of the button, and a posted check by an author changes nothing and says so.
- `Neuen Entwurf beginnen` (`Start a new draft`), `/procedures/<ID>/draft/new/`, a button that acts at once, on `/procedures/<ID>/` when the procedure has no draft: it creates the draft revision `<n> + 1`, `<n>` the shown revision's number, as a copy of the shown revision's title, scale, working time, inert atmosphere, sections, authors and reagents, and leads to the draft page; posted when the procedure has a draft, it is refused with `<ID> hat schon einen Entwurf.` (`<ID> already has a draft.`).
- `Zurückziehen` (`Withdraw`), `/procedures/<ID>/withdraw/`, after confirmation in a dialog, withdraws the procedure, and `Wiederherstellen` (`Restore`), `/procedures/<ID>/restore/`, on a withdrawn procedure undoes it, refused with `Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.` when another procedure that is not withdrawn names its journal entry; both lead to `/procedures/<ID>/`.

None of them acts on a withdrawn procedure but `Wiederherstellen`.

#### Scenario: Checked by someone else
- **WHEN** a signed-in user who is not an author of `OSDB-0031`'s draft opens `Prüfen` on the draft page and confirms it
- **THEN** the dialog names `OSDB-0031` and asks `Revision 1 prüfen?`; opened, it leaves revision 1 a draft; confirmed, revision 1 is checked by that user, the procedure's state is `Geprüft`, and the message says `OSDB-0031 Revision 1 geprüft.`

#### Scenario: An author cannot check
- **WHEN** an author of the draft requests the draft page and posts `Prüfen`
- **THEN** the page shows `Prüfen kann nur, wer nicht Autor ist.` and no `Prüfen` button, and the post leaves the revision a draft

#### Scenario: Checking a changed draft
- **WHEN** a user opens a draft page, another user then changes the draft's summary, and the first user opens `Prüfen` from the page they opened and confirms it
- **THEN** the check is refused with `Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.` and the revision stays a draft

#### Scenario: A new draft keeps the checked text
- **WHEN** a signed-in user starts a new draft of a procedure whose revision 1 is checked, and changes its summary
- **THEN** revision 2 is a draft with revision 1's reagents and authors and the new summary, and `/procedures/<ID>/` still shows revision 1's summary

#### Scenario: Withdrawn and restored
- **WHEN** a signed-in user withdraws a procedure and then restores it
- **THEN** withdrawn its state is `Zurückgezogen` and its pages offer only `Wiederherstellen`; restored its state is what it was before

### Requirement: Procedure details
The procedure list's details of a procedure, `/procedures/<ID>/detail/`, SHALL show, for its shown revision:

- `<ID> <title>` as heading, linking to the procedure's page;
- its state as a badge and `Revision <n>`, followed for a checked revision by `geprüft von <name> am <date>`, as the procedure's page shows them;
- `Angaben`, `Anwendungsbereich` and `Reagenzien` as the procedure's page shows them (Procedure pages);
- `Zusammenfassung`, the summary rendered (Procedure text), or `–`;
- for a signed-in user, the review actions `/procedures/<ID>/` offers (Procedure pages, Procedure review) but `Prüfen`: `Neuen Entwurf beginnen`, `Zurückziehen` and `Wiederherstellen` where it offers them, each posting as it does there and leading where it leads there; refused, an action posted from the details answers with the procedure list as it was shown, its filters kept and the procedure selected, and the refusal as an error message (Procedure review);
- a link `Vorschrift öffnen` (`Open procedure`) to the procedure's page.

The details endpoint answers only GET, other methods with 405.

#### Scenario: Details of a procedure
- **WHEN** the demo data set is written and a test client requests the procedure list with `selected=OSDB-0002`
- **THEN** `#item-detail` is headed `OSDB-0002 Aspirin (Acetylsalicylsäure)`, linking to `/procedures/OSDB-0002/`, shows the badge `Entwurf`, `Revision 1`, its reagents and its summary, and links `Vorschrift öffnen`

#### Scenario: Details requested with and without htmx
- **WHEN** a test client requests the details of a procedure with `HX-Request: true` and `HX-Current-URL` naming `/procedures/?kind=general`, and without HTMX headers the details of a withdrawn procedure
- **THEN** the first answers 200 with `#item-detail` alone, varies on `HX-Request` and `HX-Current-URL`, and sets `HX-Replace-Url` to `/procedures/?kind=general&selected=<ID>`; the second redirects to `/procedures/?state=withdrawn&selected=<its ID>`

#### Scenario: Procedure details are not an action
- **WHEN** a signed-in user posts to `/procedures/OSDB-0002/detail/`, and a test client requests `/procedures/OSDB-9999/detail/`
- **THEN** the first answers 405 and changes nothing, and the second answers 404

#### Scenario: Review from the details
- **WHEN** a draft procedure has the author `klehmann`, and `aeckert`, who is not an author, requests its details signed in, then `klehmann` does
- **THEN** both offer `Zurückziehen` and neither offers `Prüfen`
- **AND** without sign-in the details offer none of them
