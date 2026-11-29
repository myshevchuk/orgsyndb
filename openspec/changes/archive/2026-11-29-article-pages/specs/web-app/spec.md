## MODIFIED Requirements
### Requirement: Back links
Each of these record pages SHALL begin its own content with a `p.lab-back`, after the notices of the page shell (the demo note and the messages, Page shell) and before its `h1`, holding one link to the list the record belongs to, with the record selected, whose text is that list's heading, or, for an item, to its article's page, whose text is that page's heading, preceded by an arrow `←` hidden from assistive technology:

| Page | Link | Text |
|---|---|---|
| an article, `/lab/inventory/articles/<key>/` | `/lab/inventory/end-products/?selected=<id>`, `<id>` its first item's (end-product-inventory "Article page") | `Endprodukte` (`End products`) |
| an item, `/lab/inventory/items/<id>/` | `/lab/inventory/articles/<key>/`, `<key>` its article's | its article page's heading |
| a batch, `/lab/inventory/batches/<id>/` | `/lab/inventory/batches/?selected=<id>` | its list's heading |
| a vessel, `/lab/inventory/vessels/<id>/` | `/lab/inventory/vessels/?selected=<id>` | its list's heading |
| a delivery note, `/lab/inventory/deliveries/<id>/` | `/lab/inventory/deliveries/?selected=<id>` | its list's heading |
| a task, `/lab/tasks/<number>/` | `/lab/tasks/?selected=<number>` | its list's heading |
| a substance, `/lab/registry/substances/<key>/` | `/lab/registry/?selected=<key>` | `Substanzen` (`Substances`) |
| a notebook, `/lab/journal/<code>/` | `/lab/journal/` | `Laborjournale` (`Lab notebooks`) |

A list's heading is the `h1` of its page in the same language. A task the task list hides by default, one neither planned, running nor needing follow-up, adds `state=all` before `selected`, and a used-up vessel adds `empty=1`, so the list shows the record it selects. The notebook list selects nothing, so its link carries no `selected`; nor does an item's link, since the article page is no list and selects nothing. When the page was opened from the page its link leads to in the same tab, activating the link with no modifier key returns there as the browser's back button does, so the list shows the filters, selection and view it had; otherwise, and without scripts, the link opens its address.

The back link is the page's only link to that list, or to the article's page, outside the navigation and the section tabs; the notebook page's former plain link to `/lab/journal/` is gone.

#### Scenario: Back links match their lists
- **WHEN** the demo data set is written and a test client requests one page of each kind in the table, and each list page the links lead to
- **THEN** each record page has exactly one `p.lab-back`, after the demo note and before its `h1`, whose link leads to the stated address and whose text, without the arrow, equals the `h1` of the page it leads to, and the arrow carries `aria-hidden="true"`
- **AND** outside the navigation and the section tabs, each record page has exactly one link to the page its back link leads to, the back link
- **AND** each list page selects the record its back link names, the article page and the notebook list excepted

#### Scenario: Back to the list as it was
- **WHEN** a user on `/lab/registry/?q=aceto&selected=acetophenone` opens the substance's page from the details and activates its back link
- **THEN** the browser goes back one step to `/lab/registry/?q=aceto&selected=acetophenone`, as its back button would, and requests no other address
- **AND** on the same page opened directly in a new tab, the back link opens `/lab/registry/?selected=acetophenone`

#### Scenario: English back links
- **WHEN** a test client with the interface language English requests one page of each kind in the table, and each page their back links lead to
- **THEN** each back link's text, without the arrow, equals the English `h1` of the page it leads to, `End products` and `Substances` among them

### Requirement: Substance links
Wherever the application shows a substance, the substance of an item, a batch, a vessel or a task among them, it SHALL show the substance's name (lab-registry "Substances") linking to its page, `/lab/registry/substances/<key>/`, except where a requirement links that name elsewhere, as the item list, the planning list and the bulk list do, linking an article's name to its article's page (end-product-inventory "Article page"). A form field for a substance takes its key and offers, through a `datalist`, every substance's key labelled with its name; an unknown key is an error at the field.

#### Scenario: A task's substance
- **WHEN** the demo data set is written and a test client requests `/lab/tasks/?state=all`
- **THEN** each task of `cinnamic-acid` shows `(E)-Zimtsäure` linking to `/lab/registry/substances/cinnamic-acid/`
