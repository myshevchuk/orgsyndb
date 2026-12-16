## ADDED Requirements

### Requirement: Preview answers
A form in a dialog that shows a live preview, such as the rows of a delivery note or a booking preview, SHALL keep the user's input and the preview last shown when a preview request gets an error answer, and SHALL say so at the dialog's top, above the fields, with a notice of the kind a save shows there (Form dialogs). An answer refusing a user no longer signed in shows `Sitzung abgelaufen` (`Session expired`), as on a save. Any other error answer shows `Vorschau nicht verfügbar` (`Preview unavailable`), saying that the preview shown may be out of date and the input is kept. A request superseded by a newer one shows nothing. The notice goes once a later preview is answered, and as a save's notice does.

#### Scenario: Session ended before a preview
- **WHEN** a signed-in user edits a row of the historical delivery note form in its dialog after the session has ended
- **THEN** the dialog keeps the form with its input and preview and shows `Sitzung abgelaufen` at its top

#### Scenario: Server error on a preview
- **WHEN** a preview request of a form in a dialog gets a server error answer
- **THEN** the dialog keeps the form with its input and preview and shows `Vorschau nicht verfügbar` at its top, and the notice goes once the next preview is answered
