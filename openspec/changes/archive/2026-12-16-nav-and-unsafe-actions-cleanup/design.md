## Context

`check` in `src/collection/views.py` is a POST-only view behind
`write_view`. The procedure page and the list's details post to it
directly. Confirmation dialogs elsewhere in the collection, such as
`withdraw`, are GET-and-POST views that render a form partial into
the lab dialog and answer a dialog post with a client redirect.

## Decisions

- **The check view becomes a confirmation form.** GET renders
  `collection/check_form.html`, modelled on `withdraw_form.html`; POST
  keeps today's guards in today's order (withdrawn, stale, author).
  In a dialog a check confirmed on the procedure's page refreshes it
  in place through `lab-saved`; one confirmed on the draft page, which
  then no longer shows a draft, leads to the procedure's page, as
  `withdraw` does; a refusal shows the confirmation again with the
  error. A plain post still redirects with a message.
- **`seen` travels in the dialog link's query.** The procedure page
  links to `check/?seen=<edited_at>&next=<path>`; the dialog posts
  `seen` as a hidden field. Reading `edited_at` when the dialog opens
  would let a reviewer confirm text they never saw, so the value comes
  from the page.
- **A withdrawn procedure's confirmation answers 404**, as `withdraw`
  does; an author or a stale `seen` reaching the dialog is refused at
  the post, so a GET needs no further guard.
- **The list return goes.** Only the details posted a check with a
  list `next`; with that gone, `check` no longer consults
  `_list_return`, which restore still uses.
- **Order list state order** is imported from `tasks.models`, which
  already ranks `failed` after `ended`; the view's copy is deleted.

## Risks / Trade-offs

- A reviewer can no longer check from the list. That is the point:
  the details show none of the prose a check vouches for.
