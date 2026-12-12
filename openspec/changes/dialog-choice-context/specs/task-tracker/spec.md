## MODIFIED Requirements

### Requirement: Planning a task from a record
The article page, the item page and the substance page SHALL offer a signed-in user the link `Synthese planen` (`Plan synthesis`) to `/tasks/new/?substance=<id>&fixed=1`, `<id>` the ID of the article's or the record's substance, and the page of a sequence that is usable (procedures "Procedure records") SHALL offer it to `/tasks/new/?sequence=<ID>&fixed=1`, `<ID>` the sequence's ID, each opening the new-task form as a dialog (Task forms) with that substance or sequence fixed (web-app "Choices set by the opener"). A visitor who is not signed in sees none of them, and the page of a sequence that is not usable offers none.

#### Scenario: From the article page
- **WHEN** a signed-in user requests the page of the article of `(E)-Cinnamic acid`, the page of one of its items and the substance's page
- **THEN** each offers `Synthese planen` linking to `/tasks/new/?substance=<id>&fixed=1`, `<id>` the substance's ID, opening as a dialog

#### Scenario: From a sequence
- **WHEN** a signed-in user requests the page of the usable sequence `SEQ-0001`, that of a withdrawn sequence and that of a sequence that is not withdrawn but not usable, and a visitor requests the page of `SEQ-0001`
- **THEN** the first offers `Synthese planen` linking to `/tasks/new/?sequence=SEQ-0001&fixed=1`, and the others offer none

## ADDED Requirements

### Requirement: Fixed choices on the new-task form
With `fixed=1` in its query (web-app "Choices set by the opener"), the new-task form SHALL fix the queried substance, and the queried sequence when it counts (Task forms) together with its target as the substance. A form with a fixed substance and no fixed sequence offers among the sequences only the usable sequences that make that substance, and still chooses between `Mit Syntheseweg` and `Ohne Syntheseweg`. A fixed sequence also fixes `route` to `sequence`: the form shows neither the choice of route nor the steps total, and its start step stays editable as the form's own requirement describes, its stock note included. A substance or sequence that does not count is not fixed, and the form fills it in as Task forms says. The form names its context under its heading as Task forms says.

#### Scenario: Planned from a substance's page
- **WHEN** a signed-in user requests `/tasks/new/?substance=<id>&fixed=1`, `<id>` the ID of `Acetylsalicylic acid`, the target of `SEQ-0001`
- **THEN** the form shows no substance choice, offers `SEQ-0001` and no sequence of another target, starts with `Mit Syntheseweg`, and still offers `Ohne Syntheseweg`

#### Scenario: Planned from a sequence
- **WHEN** a signed-in user requests `/tasks/new/?sequence=SEQ-0001&fixed=1` and saves it with the start step 2
- **THEN** the form shows no substance, sequence or route choice and no steps total, and the saved task follows `SEQ-0001` from step 2 for `Acetylsalicylic acid`

#### Scenario: Planned from the planning list
- **WHEN** a signed-in user requests `/tasks/new/?substance=<id>&sequence=SEQ-0001&start_step=2&fixed=1`, `<id>` the ID of `Acetylsalicylic acid`
- **THEN** the form fixes the substance and `SEQ-0001`, and holds the start step 2
