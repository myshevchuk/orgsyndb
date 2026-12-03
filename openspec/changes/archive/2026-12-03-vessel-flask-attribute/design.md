## Design

### 1. Model (`webapp/inventory/models.py`)

- `VesselKind` retains only the three stock kinds:
  - `END_PRODUCT = "end-product", _("End product")`
  - `INTERMEDIATE = "intermediate", _("Intermediate")`
  - `COMMERCIAL = "commercial", _("Commercial chemical")`
- `Vessel.kind` no longer checks `if self.flask:`:
  ```python
  @property
  def kind(self) -> str:
      """The vessel's stock kind, a value of ``VesselKind``."""
      if hasattr(self.batch.substance, "article"):
          return VesselKind.END_PRODUCT
      return (VesselKind.INTERMEDIATE
              if self.batch.source == Source.MADE
              else VesselKind.COMMERCIAL)
  ```
- No database migration is needed: `Vessel.flask` (`BooleanField`) already
  exists and `VesselKind` is a derived property, not a DB column.

### 2. Vessel list view & filter (`webapp/inventory/views/vessels.py`, `vessel_list.html`)

- In `vessel_list`:
  - `flask = request.GET.get("flask") == "1"`
  - `kind = clean_choice(request.GET.get("kind", ""), VesselKind.values)`
    (automatically rejects `kind=flask` now that `FLASK` is removed).
  - Filter vessels by
    `if (not kind or vessel.kind == kind) and (not flask or vessel.flask)`.
  - Include `("flask", "1")` in `filter_pairs` when `flask` is true so
    `order.headers(...)` and `HX-Push-Url` preserve `flask=1` and drop
    invalid `kind=flask` / `flask=0`.
  - Pass `"flask": flask` to `vessel_list.html`.
- `vessel_detail` continues to use `htmx_detail_or_redirect` (the shared
  pattern of `item_detail`, `batch_detail`, and `note_detail`), preserving
  active list query parameters from same-host `HX-Current-URL` (including
  `kind`, `flask=1`, `empty=1`, and `sort`) and overwriting `selected`.
- In `vessel_list.html`:
  - Add `<c-filter-check name="flask" :label="flask_label" :checked="flask" />`
    (`{% translate "Flasks only" as flask_label %}`) inside `#filters` beside
    `kind` and `empty`.
  - In the table's `Art` cell:
    `<td>{{ vessel.kind_label }}{% if vessel.flask %} <span class="badge badge--flask">{% translate "Flask" %}</span>{% endif %}</td>`.

### 3. Vessel detail, page, batch & item templates, and filling picker

- `vessel_page.html` and `vessel_pane.html`:
  - Keep `<tr><th scope="row">{% translate "Kind" %}</th><td>{{ vessel.kind_label }}</td></tr>`.
  - Add right below when `vessel.flask`:
    `{% if vessel.flask %}<tr><th scope="row">{% translate "Container" context "vessel" %}</th><td><span class="badge badge--flask">{% translate "Flask" %}</span></td></tr>{% endif %}`
    (using `context "vessel"` so German translates to `Behälter`, not
    `Gebinde`).
  - In `vessel_pane.html` (and `vessel_page.html`), `Ort` (`Location`) shows
    `{{ vessel.location.path }}` when set or `–` otherwise, rather than
    repeating `Kolben` in the location row.
- `batch_list.html`, `batch_page.html`, `item_page.html`:
  - `Art` cell carries `data-sort="{{ vessel.kind_label }}"` so browser
    sorting (web-app "Widgets") keeps flasks and stored vessels of the same
    kind tied in both sort directions:
    `<td data-sort="{{ vessel.kind_label }}">{{ vessel.kind_label }}{% if vessel.flask %} <span class="badge badge--flask">{% translate "Flask" %}</span>{% endif %}</td>`.
  - In `batch_list.html`, `Ort` shows `{{ vessel.location.path }}` or `–`
    (not repeating `Kolben`).
- `webapp/inventory/forms.py` (`vessel_label`):
  - `parts = [str(vessel), str(vessel.kind_label), str(_("Flask")) if vessel.flask else "", vessel.location.path if vessel.location else "", f"{number_format(vessel.shown_amount)} {vessel.unit_label}"]`
  - Returns `KL0412 #<id> · Endprodukt · Kolben · 2 g` for a flask of an end
    product.
