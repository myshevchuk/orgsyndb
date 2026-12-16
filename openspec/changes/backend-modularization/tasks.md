## 1. Shared plumbing

- [x] 1.1 `@form_view` accepts only GET and POST
- [x] 1.2 Form views bind `request.POST` only on POST
- [x] 1.3 `tasks` views read HTMX through `request.htmx` / `for_dialog`
- [x] 1.4 One `PRIORITY_ORDER` from `tasks.models`
- [x] 1.5 `BaseTreeTerm.clean()` names the model's plural
- [x] 1.6 Models declare their main-list selection; `dialogs` reads it
- [x] 1.7 Shared mixin drops a mode's unused fields from `self.data`

## 2. Shared bases

- [x] 2.1 `orgsyndb_web/forms.py` `DynamicRowForm`; `DeliveryRows` and
  collection `RowForm` built on it
- [ ] 2.2 `orgsyndb_web/history.py` core; app history modules keep
  fields and labels only

## 3. Module splits

- [ ] 3.1 Booking previews move to `inventory/previews.py`
- [ ] 3.2 `inventory/forms/` package
- [ ] 3.3 `inventory/bookings/` package
- [ ] 3.4 `tasks/views/` package, `task_views.py` merged in

## 4. Verification

- [ ] 4.1 Area tests of inventory, tasks/orders, collection pass
- [ ] 4.2 `makemigrations --check` and `schema_diagram --check` pass
- [ ] 4.3 Full suite passes on CI with no assertion changed
