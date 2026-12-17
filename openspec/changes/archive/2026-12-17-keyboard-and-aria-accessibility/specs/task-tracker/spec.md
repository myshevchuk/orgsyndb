## ADDED Requirements

### Requirement: Stage headers
On the order page, the part of a stage's header that folds and unfolds the stage, its `summary`, SHALL hold no link, button or form control: the link to the stage's procedure and, where they apply (Stages put together by hand), the buttons `Nach oben` (`Move up`), `Nach unten` (`Move down`) and `Entfernen` (`Remove`) stand in the stage's header outside it and outside what folds, so that they show and take the focus whether the stage is folded or not, and they come just before the part in the tab order, ahead of what folds. A click on the part, or Enter or Space while it has the focus, folds or unfolds the stage; a click on a link or button of the header does not itself fold or unfold the stage, and which stages show unfolded after the action it starts follows the order page's rules.

#### Scenario: Controls outside the fold toggle
- **WHEN** a signed-in user requests the page of a running order without a sequence whose first stage has a procedure and is not untouched, and whose second and third stages are untouched and have none
- **THEN** no stage's `summary` holds an `a`, `button`, `input`, `select` or `textarea`; the first stage's header links its procedure, and the second stage's header holds `Nach unten` and `Entfernen` and the third's `Nach oben` and `Entfernen`, none of them inside the stage's folding content

#### Scenario: Header controls of a folded stage
- **WHEN** the order page's script runs on such an order with its second stage folded, and the user puts the focus on the second stage's fold toggle and presses Enter, then Space, then Shift+Tab, then unfolds it and presses Shift+Tab from its fold toggle
- **THEN** the stage unfolds on Enter and folds on Space, and Shift+Tab puts the focus on the second stage's `Entfernen`, which shows while the stage is folded; unfolded again, Shift+Tab from its fold toggle still puts the focus on `Entfernen`
