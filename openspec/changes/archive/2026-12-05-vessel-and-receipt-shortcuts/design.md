# Design: Vessel and Receipt Shortcuts

## Architectural Overview

Change 6b builds directly on the `#lab-subdialog` and `SubdialogSelectController` infrastructure introduced in Change 6a (`article-and-item-workflows`), adding two small, reusable Stimulus controllers (`conditional-fields` and `substance-filter`) and one new inventory form endpoint (`/lab/inventory/vessels/new/`).

## 1. Reusable `conditional-fields` Controller & Template Support

### Server-side attribute & initial state
A form field may set `field.show_when = (driver_name, expected_value)` (e.g., `("source", "made")` or `("mode", "transfer")`).

In `orgsyndb_web/templatetags/lab.py`:
- `form_controllers(form, preview_template="") -> str`: returns the space-separated Stimulus controller names needed by `form` (`booking-preview` when `preview_template` is truthy, `conditional-fields` when any visible field carries `show_when`, `substance-filter` when `getattr(form, "has_substance_filter", False)` is truthy, and `vessel-unit` when `getattr(form, "has_vessel_unit", False)` is truthy).
- `hidden_by_mode(field, form) -> bool`: evaluates `show_when = getattr(field.field, "show_when", None)`. Returns `False` if `show_when` is unset OR if `bool(field.errors)` (so a server-side validation error on an inactive field is NEVER hidden or stranded!). Otherwise reads the active value of `form[driver_name].value()` (falling back to `"made"` when `driver_name == "source"` and value is empty — matching `BatchForm.clean_source`) and returns `str(current) != expected_value`.

In `orgsyndb_web/templates/orgsyndb_web/form.html`:
- Emit `data-controller="{{ controllers }}"` on `<form>` using `form_controllers`.

In `orgsyndb_web/templates/orgsyndb_web/form_parts.html`:
- On `.lab-field` wrappers (both standalone fields and the `partner` wrapper inside `.lab-field-group` for paired unit fields like `amount` + `unit`), emit:
  ```html
  {% if field.field.show_when %} data-show-when-field="{{ field.field.show_when.0 }}" data-show-when-value="{{ field.field.show_when.1 }}"{% if field|hidden_by_mode:form %} hidden{% endif %}{% endif %}
  ```
- For `amount` inside `.lab-field-group` when `form` carries `has_vessel_unit` (i.e. `VesselCreateForm`): wrap `{{ field }}` in `<div class="lab-input-unit">{{ field }}<span class="lab-input-unit__unit" data-show-when-field="mode" data-show-when-value="transfer" data-vessel-unit-target="unit"{% if form.mode_value != "transfer" %} hidden{% endif %}>{{ form.transfer_unit_label }}</span></div>`. In `transfer` mode, the `unit` select partner is hidden and the `.lab-input-unit__unit` badge shows the chosen source vessel's unit right beside `amount`; in `opening` mode, the badge is hidden and the `unit` select partner is shown beside `amount`.

### Client-side `ConditionalFieldsController` & `VesselUnitController` (`lab.js`)
- `ConditionalFieldsController` connects on `<form data-controller="... conditional-fields">`:
  - Finds all `[data-show-when-field]` elements inside `this.element`.
  - On `connect()`, records every control (`input`, `select`, `textarea`, `button`) inside non-hidden conditional wrappers that is ALREADY `disabled` (e.g. a task step's read-only `journal_entry`) in a `WeakSet` (`this._initiallyDisabled`) so the controller NEVER unlocks a server-disabled control.
  - Collects the unique driver field names from `dataset.showWhenField` and listens for `change` on `this.element.elements.namedItem(name)`.
  - On `connect()`: syncs every conditional wrapper, EXCEPT any wrapper that currently has `.lab-field--error` stays visible (and enabled) so a server-side validation error (such as posting `source=bought` with a `number`) remains visible and correctable until the user explicitly changes the driver control.
  - On driver `change`: for every conditional wrapper `el`, compares the driver's current value (for `source`, empty defaults to `"made"`) against `el.dataset.showWhenValue`, sets `el.hidden = !matches`, and for each control inside `el` not in `this._initiallyDisabled`, sets `control.disabled = !matches` (and calls `control.tomselect.disable()` / `.enable()` if Tom Select is attached).
  - `SuggestedNumberController` continues to work cleanly because `input.value` updates still apply when `number` is re-enabled on switching back to `made`, and an unlocked custom number survives a round-trip.
- `VesselUnitController` connects on `VesselCreateForm`:
  - Listens for `change` on `source` (`[name="source"]`) and updates `[data-vessel-unit-target="unit"].textContent` from the selected `<option>`'s `data-unit` attribute (empty string when no source is selected).

## 2. Two-Mode `Neues Gefäß` (`/lab/inventory/vessels/new/`)

### URL & Selection
- `path("vessels/new/", views.vessel_create, name="vessel_create")` in `inventory/urls.py` (no collision with `vessels/<int:pk>/`).
- `orgsyndb_web/dialogs.py`: add `"vessel": ("vessel", "pk")` to `SELECTION`.
- `bulk_list.html`: primary action becomes `<a class="lab-button lab-button--primary" href="/lab/inventory/vessels/new/?scope=bulk" data-dialog>{% translate "New vessel" %}</a>`, and `<c-split ... kind="vessel">`.
- `vessel_list.html`: primary action becomes `<a class="lab-button lab-button--primary" href="/lab/inventory/vessels/new/" data-dialog>{% translate "New vessel" %}</a>`, and `<c-split ... kind="vessel">`.
- After dialog save, `MasterDetailController` refreshes the list and selects the new vessel when it is visible under the active filters (if the active filter excludes it, e.g. `flask=1` or a zero-amount opening on Bulk, the list keeps its current/first visible selection).

### `VesselCreateForm` & `vessel_create`
- Modes:
  - `transfer`: _("Transfer from vessel / flask") (`Aus Gefäß / Kolben umfüllen`)
  - `opening`: _("New stock for existing batch") (`Neuer Bestand zu bestehender Charge`)
- Scope (`scope == "bulk"`):
  - `source` queryset: `Vessel.objects.open().with_substance().select_related("location__parent__parent")` filtered by `batch__substance__article__isnull=False` when `scope == "bulk"`, ordered by substance shown name, batch date, pk. Uses `VesselSourceSelect(forms.Select)` which sets `data-unit="<vessel.unit_label>"` on each non-empty `<option>`. Label: `f"{v.batch.substance.shown_name} · {vessel_label(v)}"`.
  - `batch` queryset: `Batch.objects.select_related("substance")` filtered by `substance__article__isnull=False` when `scope == "bulk"`, ordered newest-first (`newest_first`). Label: `f"{batch} · {batch.substance.shown_name}"`.
- Default mode:
  - If `request.GET.get("mode") in ("transfer", "opening")`, use that.
  - Otherwise `"transfer"` if `source` queryset is non-empty, else `"opening"`.
- Sub-dialog on `batch`:
  - When `not is_subdialog(request)`:
    - Query params: `no_vessel=1` (always, so the child batch form creates the batch only without opening a duplicate vessel), `scope=bulk` (when `scope == "bulk"`, so the child restricts substances to articles), and `next=<quote(request.get_full_path(), safe="")>`.
    - `subdialog_url = f"/lab/inventory/batches/new/?{urlencode(params)}"`, `subdialog_label = _("New batch")`.
- Fields & `show_when`:
  - `mode`: `ChoiceField` (always shown)
  - `source`: `ModelChoiceField(required=False)` with `show_when = ("mode", "transfer")`
  - `batch`: `ModelChoiceField(required=False)` with `show_when = ("mode", "opening")`
  - `amount`: `decimal_field(_("Amount"))` (required in both modes; paired with `unit` via `unit_pairs = {"amount": "unit"}` and `has_vessel_unit = True`)
  - `unit`: `ChoiceField(choices=Unit.choices, required=False, initial=Unit.MG)` with `show_when = ("mode", "opening")`
  - `location`: `place_field(_("Location"))` (always shown, optional)
  - `date`: `DateField(widget=DATE, required=False, validators=[not_in_future], initial=timezone.localdate)` with `show_when = ("mode", "transfer")`
  - `note`: optional textarea (always shown)
- Inactive-field isolation on bound forms:
  - In `VesselCreateForm.__init__`, when `self.is_bound`: read `submitted_mode = self.data.get("mode", "")`. If `submitted_mode == "transfer"`, copy `self.data` and pop `"batch"` and `"unit"` before field validation so stale/inactive opening values cannot raise stray field errors. If `submitted_mode == "opening"`, copy `self.data` and pop `"source"` and `"date"` before field validation.
- Validation (`clean()`):
  - `mode == "transfer"`: require `source` (else error at `source`), require `date` (else error at `date`).
  - `mode == "opening"`: require `batch` (else error at `batch`), require `unit` (else error at `unit`), require `amount >= 0` (else error at `amount`).
- Booking & destinations:
  - `cancel` defaults to `return_to or (BULK if scope == "bulk" else VESSELS)`.
  - `transfer`: calls `bookings.transfer(request.user, data["source"], amount=data["amount"], target=None, location=data["location"], date=data["date"], note=data["note"])`. If `Refused` carries error key `"vessel"` (e.g. source depleted between GET and POST), remap `"vessel"` to `"source"` so `show_refusal` highlights the `source` field. Returns `saved(request, _("Transfer from %(vessel)s booked.") % {"vessel": data["source"]}, return_to or vessel_url(into.vessel), into.vessel, created=True)`.
  - `opening`: calls `bookings.open_vessel(request.user, data["batch"], unit=data["unit"], amount=data["amount"], location=data["location"], note=data["note"])`. Returns `saved(request, _("Vessel %(vessel)s opened.") % {"vessel": vessel}, return_to or vessel_url(vessel), vessel, created=True)`.

## 3. Unified `BatchForm` (`Neue Charge` ↔ `Wareneingang`) & Sub-Dialogs

- On `BatchForm`:
  - When `step is None`:
    - `number` and `journal_entry`: `show_when = ("source", Source.MADE)`
    - `supplier`, `supplier_article_number`, `supplier_batch`: `show_when = ("source", Source.BOUGHT)`
  - When `step is not None`:
    - `journal_entry` is NOT given `show_when` (and when `step.journal_entry_id is not None`, `field.disabled = True` stays untouched); bought fields (`supplier`, `supplier_article_number`, `supplier_batch`) still carry `show_when = ("source", Source.BOUGHT)` so they stay hidden while `source=made`, and server-side POST with `source=bought` still refuses at `source` as before.
  - Optional `articles_only: bool = False` (activated by `?scope=bulk`): restricts `BatchForm.substance` to substances with an `Article` (`SubstanceKeyField(articles_only=True)`).
  - Optional `no_vessel: bool = False` (activated by `?no_vessel=1`, used when opened as a sub-dialog from `VesselCreateForm`): removes `amount`, `unit`, and `location` fields from `BatchForm` so the child dialog creates the batch only without opening a duplicate vessel (when `step is not None`, `no_vessel` is ignored because a step batch requires its yield).
  - When `step is None` and `not is_subdialog(request)`:
    - `substance.subdialog_url = f"/lab/registry/substances/new/?next={next_path}"`, `substance.subdialog_label = _("New substance")`
    - `supplier.subdialog_url = f"/lab/registry/suppliers/new/?next={next_path}"`, `supplier.subdialog_label = _("New supplier")`
- In `batch_new`:
  - Title is `_("Goods receipt")` when `step is None` and the active source (`request.POST.get("source")` on POST, else `initial.get("source")`) is `Source.BOUGHT`; else `_("New batch")` (or the step title when `step is not None`).
  - Include `"key": str(batch.pk)` in `saved(..., extra={...})` alongside existing `label`, `substance`, `substance_label`.
- In `vocabulary/forms.py` `term_form` & `registry/views.py` `term_new`:
  - Update `term_form(model, instance=None, data=None, *, auto_id=None)` to forward `auto_id` (when not None) to the generated `ModelForm`.
  - Decorate `term_new` with `@vary_on_headers("HX-Target")`, read `return_to = safe_next(request)`, pass `auto_id=dialog_auto_id(request)` to `term_form(...)`, and on save call `saved(request, _("%(record)s saved.") % {"record": record}, return_to or page, record, extra={"key": record.key, "label": record.path if is_tree(model) else record.shown_label})`.

## 4. Context-Aware Substance Picker on `TaskForm`

- Define helper `lab_made_substance_keys() -> set[str]` in `tasks/forms.py`:
  - Substances in `Group` subtree rooted at `key="synthesised"` (if such a `Group` exists), union substances with an `Article`, union substances that are `Role.PRODUCT` of a non-withdrawn `ProcedureEntry` of a non-withdrawn `Procedure`, union substances with a `Source.MADE` `Batch`.
- Extend `SubstanceSelect` / `SubstanceKeyField` in `registry/forms.py`:
  - Add optional `articles_only: bool = False` (filtering `Substance.objects.filter(article__isnull=False)` and refusing substances without an article in `clean()`) for `?scope=bulk` on `BatchForm`.
  - Add optional `lab_made_keys: set[str] | None = None`: when non-empty, set `data-substance-filter-target="select"` on the widget's `attrs` in `SubstanceKeyField.__init__` and emit `data-lab-made="1"` on matching `<option>`s in `SubstanceSelect.create_option`.
- On `TaskForm`:
  - Compute `lab_made = lab_made_substance_keys()` in `__init__`.
  - When `lab_made` is non-empty:
    - Set `self.has_substance_filter = True` and configure the `substance` field's widget with `lab_made_keys=lab_made` and `data-substance-filter-target="select"`.
    - Add `show_all = forms.BooleanField(label=_("Show all substances"), required=False, widget=forms.CheckboxInput(attrs={"data-substance-filter-target": "toggle"}))` right after `substance`.
    - Determine the active substance key (from bound POST `substance`, else `self.instance.substance.key` if editing, else `self.initial.get("substance")`). If that key is non-empty and NOT in `lab_made`, default `show_all` initial to `True` (and on bound re-render, keep `show_all` checked if posted or if the posted substance is not lab-made).
  - `SubstanceFilterController` in `lab.js`:
    - Listens to `change` on BOTH `toggle` (`[data-substance-filter-target="toggle"]`) AND `select` (`[data-substance-filter-target="select"]`).
    - On `connect()` and on every `change` of either `toggle` or `select`, sets `opt.hidden = opt.disabled = (!toggle.checked && opt.value !== "" && opt.value !== select.value && opt.dataset.labMade !== "1")` for each option in `select`, then dispatches `new CustomEvent("lab:options-changed")` so `SearchableChoiceController` syncs Tom Select.
    - Thus if a user unchecks `Show all` while a commercial substance is selected and then switches to a lab-made substance, the commercial option is immediately removed from both the native select and Tom Select.
  - Server-side `SubstanceKeyField.clean()` on `TaskForm` remains unrestricted (accepts any registered substance key).

## 5. Hide `Abfüllen` When No Open Bulk Vessel Exists

- `inventory/templates/inventory/item_actions.html`: wrap the `Fill` link in `{% if vessels %}...{% endif %}`.
- `inventory/templates/inventory/item_list.html` (in `#detail`): wrap the `Fill` menu link in `{% if bulk.vessels %}...{% endif %}`.
- `/lab/inventory/items/<id>/fill/` remains accessible directly and enforces vessel validation server-side.
