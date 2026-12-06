# Design: A flask's rest blocks ending its task

## Rule

For each flask of the task's batches (flasks of intermediates included), compare its amount with `opening × flask_remainder_percent / 100`, both in the flask's base unit, where `opening` is the amount of its `opening` movement, unchanged by later corrections or by editing the batch's yield. At or below: small rest; above: large rest. A share of `0` makes every non-zero rest large.

| Closure | Large rest | Small rest |
|---|---|---|
| End (action, form end date, admin) | refused | `remainder` |
| Fail / cancel, confirmed (action dialog, edit form) | `disposal`, note names task and state | `disposal` |
| Fail / cancel, not confirmed | refused | refused |
| Fail / cancel in the admin | refused | refused |

A closure is a save whose resulting state (`Task.state` precedence: cancelled, failed, ended) is closed while the stored state is not.

The check runs in the transaction that closes the task, with the task row locked as flask bookings already lock it, so a booking and a closure cannot interleave.

## Confirmation

Follows the existing warning-and-hidden-field pattern of `confirm_number` on the batch form: the server renders the flasks and amounts it will dispose of plus a hidden value encoding the task, the resulting state and the flask ids with base-unit amounts; a post whose value does not match the state recomputed under the task lock shows the warning again, and a post finding no rest closes without one. On the task page, `Fehlgeschlagen` stays a plain POST button while no flask holds anything, and becomes a dialog link to `/lab/tasks/<n>/fail/confirm/` while one holds anything. That address is an ordinary dialog form (200 re-render on refusal or staleness, `204` with `lab-saved` on save), so the `fail` action keeps its POST-and-redirect contract.

## Interfaces

- `inventory.bookings.flask_rests(task) -> list[Rest]`: each flask of the task's batches holding anything, with its amount and whether it is small (`opening × share / 100`, share read from `flask_remainder_percent`). Read under the task lock by callers that close.
- `inventory.bookings.confirmation(task, state, rests) -> str` and the hidden field `confirm_flasks`: the task's pk, the resulting state and `<vessel pk>:<amount in base unit>` pairs, joined; compared as strings.
- `inventory.bookings.close_flasks(user, task, state, confirmed: str | None) -> list[VesselMovement]`: called inside the closing transaction with the task locked. `state` ended: raises `FlaskRestRefused` (a `ValidationError`) naming every large rest, else books `remainder` for small rests. `state` failed or cancelled: with no rests books nothing; with rests and `confirmed` equal to the current `confirmation` books `disposal` for each with the task-and-state note; else raises `FlaskRestRefused`. Replaces `write_off_flasks`.
- `inventory.bookings.dispose(user, vessel, amount, day, note) -> VesselMovement`: refuses a non-flask, a closed task's flask, a non-positive amount or one above the flask's.
- Flask label in messages: `str(vessel)` (`<batch> #<id>`) with the amount as `tasks.closing.amounts` shows it.
- The disposal form's initial amount is `vessel.amount / FACTOR[vessel.unit]`, exact, as `BatchEditForm` does, not the rounded `shown_amount`.
- The admin checks in its form's `clean` (not `save_model`), so the refusal shows as a form error.

## Decisions

- **Share of the `opening` movement**: fixed once booked, unlike the batch's editable yield or the flask's corrected amount.
- **Fail and cancel confirm every rest**: the owner allowed disposing of what is left after a confirmation; writing small rests off silently there would close a failed task without the user seeing its flasks.
- **Unsigned confirmation value**: it records what the user saw, not an authorization (any signed-in user may confirm); the server recomputes the list under the task lock and compares. It names the task and resulting state so a failure confirmation cannot cancel.
- **Admin refuses rather than confirms**: the admin has no confirmation step; staff dispose through `Entsorgen` first.
- **`Entsorgen` only for flasks**: the owner's decision covers flasks; disposing of stored vessels (decomposition) can follow with the task system or stock-taking.
- **A disposal is not reversible**: a wrong disposal is corrected with `Korrektur`, as a wrong correction is.
- **`Entsorgt`, not `Verworfen`**: the cancelled task state is already `Verworfen`, so the owner chose `Entsorgt` / `Entsorgen` for the booking (2026-12-06).

## Rejected

- A warning instead of a block: the owner wants discipline.
- Fail/cancel writing everything off unconfirmed: loses intermediates without a decision.
- Allowing bookings on closed tasks' flasks now: deferred to the task system after 1.0.
- A fixed 5 % in code: the owner wants it in settings.
