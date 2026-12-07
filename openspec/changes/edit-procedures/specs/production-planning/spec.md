## MODIFIED Requirements

### Requirement: Starting from stock
Planning SHALL propose, for an article whose row offers a synthesis (Planning list), each usable sequence (procedures "Procedure records") whose target is the article's substance, in order of ID, with the step to start at: the last step `k`, from 2, such that the intermediate of step `k - 1` (procedures "Procedure records"), read from the entries the sequence's steps name, has an open vessel, a vessel holding an amount above zero, whatever its kind or its batch's source; step 1 when no step has one. The proposal names that intermediate. It reserves nothing; whoever creates the task confirms or changes the step (task-tracker "Task forms").

#### Scenario: A stocked intermediate skips a step
- **WHEN** the demo data set is written, its planned task of `SEQ-0001` is cancelled, and a signed-in client requests `/lab/planning/`
- **THEN** the row of `CH-0010` offers `Synthese planen über SEQ-0001 ab Stufe 2, Salicylsäure vorrätig`, linking to `/lab/tasks/new/?substance=acetylsalicylic-acid&sequence=SEQ-0001&start_step=2`

#### Scenario: Nothing in stock
- **WHEN** the same test then sets the amount of every vessel of `salicylic-acid` to zero and requests the list again
- **THEN** the row offers `Synthese planen über SEQ-0001`, linking to `/lab/tasks/new/?substance=acetylsalicylic-acid&sequence=SEQ-0001&start_step=1`
