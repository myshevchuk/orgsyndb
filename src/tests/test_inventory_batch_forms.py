"""Tests of the forms that record batches, change them and open their
vessels (end-product-inventory: Inventory forms, Batches, Vessels)."""

from datetime import date
from decimal import Decimal

from django.http import HttpResponse

from inventory.models import Batch, Vessel, VesselMovement
from tasks.models import Stage

from . import (add_run, add_task, context_form, field_value, make_batch,
               make_item, make_order, make_place, make_substance,
               make_supplier, make_vessel, page, past, run_of, substance_for)
from .inventory_support import (NEW_BATCH, batch_data, batch_url,
                                fresh, snapshot, vessel_url)
from .journal_support import entries_named, entry_of
from .order_support import TODAY_ISO, StageCase, stages_of

FORM_FIELDS = {"substance", "source", "number", "journal_entry", "date",
               "supplier", "supplier_article_number", "supplier_batch",
               "note", "amount", "unit", "location"}


def names_of(root, anchor: str) -> set[str]:
    """The names of the controls of the form that holds ``anchor``."""
    form = root.find(("input", "select", "textarea"), name=anchor
                     ).closest("form")
    return {e.get("name") for e in
            form.find_all(("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in ("submit", "button")
            and e.get("name") != "csrfmiddlewaretoken"}


class BatchFormCase(StageCase):
    """The demo registry, the demo notebooks, the demo collection and a
    signed-in ``kl``; a clock at 2026-11-04."""

    def setUp(self) -> None:
        super().setUp()
        self.cinnamic = substance_for("CH-0012")

    def refused_at(self, response, *fields: str) -> None:
        """The form is shown again with an error at one of ``fields``."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(errors, "the form shows no error")
        self.assertTrue(set(errors) & set(fields),
                        f"errors at {sorted(errors)}, not at {fields}")

    def warning_confirmation(self, response: HttpResponse, number: str,
                             example: str = "KL0001") -> str:
        self.assertEqual(response.status_code, 200)
        self.assertFalse(context_form(response).errors)
        root = page(response)
        warning = root.find(cls="lab-warning")
        self.assertIsNotNone(warning)
        self.assertIn(example, warning.text())
        confirmations = root.find_all("input", name="confirm_number")
        self.assertEqual([(field.get("type"), field.get("value"))
                          for field in confirmations], [("hidden", number)])
        self.assertIs(confirmations[0].closest("form"),
                      root.find("input", name="number").closest("form"))
        self.assertEqual(field_value(root, "number"), number)
        return confirmations[0].get("value")

    def assert_no_number_warning(self, response: HttpResponse) -> None:
        root = page(response)
        self.assertIsNone(root.find(cls="lab-warning"))
        self.assertIsNone(root.find("input", name="confirm_number"))


class NewBatchFormTests(BatchFormCase):

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        names = names_of(page(self.client.get(NEW_BATCH)), "substance")
        self.assertLessEqual(FORM_FIELDS, names)
        self.assertNotIn("run", names)

    def test_the_substance_comes_from_the_url(self) -> None:
        root = page(self.client.get(
            f"{NEW_BATCH}?substance={self.cinnamic.pk}"))
        self.assertEqual(field_value(root, "substance"), str(self.cinnamic.pk))

    def test_goods_receipt(self) -> None:
        """Scenario: Goods receipt."""
        benz = make_substance("Benzaldehyde")
        root = page(self.client.get(
            f"{NEW_BATCH}?substance={benz.pk}&source=bought"))
        self.assertEqual(field_value(root, "substance"), str(benz.pk))
        self.assertNotIn("source", names_of(root, "substance"))

    def test_the_source_is_made_by_default(self) -> None:
        root = page(self.client.get(NEW_BATCH))
        switch = root.find(cls="lab-mode-switch")
        self.assertIsNotNone(switch)
        radios = switch.find_all("input", name="source", type="radio")
        self.assertEqual(len(radios), 2)
        self.assertEqual(root.find_all(attrs={"name": "source"}), radios)
        self.assertEqual([r.get("value") for r in radios
                          if "checked" in r.attrs], ["made"])
        self.assertEqual(
            {r.get("value"): r.closest("label").text() for r in radios},
            {"made": "hergestellt", "bought": "gekauft"})

    def test_the_date_is_today_by_default(self) -> None:
        root = page(self.client.get(NEW_BATCH))
        self.assertEqual(field_value(root, "date"), TODAY_ISO)

    def test_the_substance_offers_every_substance(self) -> None:
        no_art = make_substance("No article")
        root = page(self.client.get(NEW_BATCH))
        self.assertIsNone(root.find("datalist", id="substances"))
        select = root.find("select", name="substance")
        self.assertIsNotNone(select)
        options = {o.get("value"): o.text() for o in select.find_all("option")
                   if o.get("value")}
        self.assertEqual(
            options[str(self.cinnamic.pk)],
            f"(E)-Zimtsäure · CH-0012 · ID {self.cinnamic.pk}")
        self.assertEqual(options[str(no_art.pk)],
                         f"No article · ID {no_art.pk}")

    def test_the_location_offers_the_storage_places(self) -> None:
        cold = make_place("Cold room", label_de="Kühlraum")
        shelf3 = make_place("Shelf 3", label_de="Regal 3")
        select = page(self.client.get(NEW_BATCH)).find(
            "select", name="location")
        self.assertIsNotNone(select)
        self.assertEqual(
            [(o.get("value"), o.text()) for o in select.find_all("option")],
            [("", "–"), (str(cold.pk), "Kühlraum"),
             (str(shelf3.pk), "Regal 3")])

    def test_a_made_batch(self) -> None:
        done = self.client.post(NEW_BATCH, batch_data(
            number="KL0412", date="2026-10-30", note="Rest"))
        batch = Batch.objects.get()
        self.assertRedirects(done, batch_url(batch),
                             fetch_redirect_response=False)
        self.assertEqual(
            (batch.substance_id, batch.source, batch.number, batch.date,
             batch.note, batch.run, batch.journal_entry),
            (self.cinnamic.pk, "made", "KL0412", date(2026, 10, 30),
             "Rest", None, None))
        self.assertFalse(batch.vessels.exists())
        self.assertEqual(batch.history.get().history_user, self.kl)
        self.assertMessageNames(done, "KL0412")

    def test_an_unusual_number_saves_only_after_confirmation(self) -> None:
        data = batch_data(number="CUSTOM-1", amount="2", unit="g",
                          journal_entry="AE-1/9")
        before = snapshot()
        warning = self.client.post(NEW_BATCH, data)
        confirmation = self.warning_confirmation(warning, "CUSTOM-1")
        self.assertEqual(snapshot(), before)
        self.assertEqual(entries_named("AE-1/9"), 0)

        done = self.client.post(
            NEW_BATCH, {**data, "confirm_number": confirmation})
        batch = Batch.objects.get(number="CUSTOM-1", source="made")
        self.assertRedirects(done, batch_url(batch),
                             fetch_redirect_response=False)
        self.assertEqual(batch.vessels.count(), 1)

    def test_changing_an_unusual_number_requires_new_confirmation(
            self) -> None:
        before = snapshot()
        warning = self.client.post(NEW_BATCH, batch_data(number="CUSTOM-1"))
        confirmation = self.warning_confirmation(warning, "CUSTOM-1")

        changed = self.client.post(NEW_BATCH, batch_data(
            number="CUSTOM-2", confirm_number=confirmation))
        self.warning_confirmation(changed, "CUSTOM-2")
        self.assertEqual(snapshot(), before)

        corrected = self.client.post(NEW_BATCH, batch_data(
            number="KL1", confirm_number=confirmation))
        batch = Batch.objects.get(number="KL1")
        self.assertRedirects(corrected, batch_url(batch),
                             fetch_redirect_response=False)

    def test_the_warning_uses_the_signed_in_users_format(self) -> None:
        from orgsyndb_web.lab_settings import set_setting

        set_setting("batch_number_format", "LAB-{n:03d}")
        set_setting("batch_number_format", "PERSONAL-{n:02d}",
                    target_user=self.kl)
        warning = self.client.post(NEW_BATCH, batch_data(number="LAB-001"))
        self.warning_confirmation(warning, "LAB-001", "PERSONAL-01")
        self.assertFalse(Batch.objects.exists())

        done = self.client.post(NEW_BATCH, batch_data(number="PERSONAL-1"))
        batch = Batch.objects.get(number="PERSONAL-1")
        self.assertRedirects(done, batch_url(batch),
                             fetch_redirect_response=False)

    def test_a_bought_batch(self) -> None:
        """Scenario: Made and bought batches (the form)."""
        sigma = make_supplier("Sigma")
        done = self.client.post(NEW_BATCH, batch_data(
            source="bought", number="", supplier=str(sigma.pk),
            supplier_article_number="C80857", supplier_batch="MKCK1234",
            date="2026-11-02"))
        batch = Batch.objects.get()
        self.assertRedirects(done, batch_url(batch),
                             fetch_redirect_response=False)
        self.assertEqual(
            (batch.source, batch.supplier, batch.supplier_article_number,
             batch.supplier_batch, batch.number, batch.date),
            ("bought", sigma, "C80857", "MKCK1234", "",
             date(2026, 11, 2)))
        self.assertMessageNames(done, "MKCK1234")

    def test_the_source_is_made_when_none_is_chosen(self) -> None:
        data = batch_data()
        del data["source"]
        self.client.post(NEW_BATCH, data)
        self.assertEqual(Batch.objects.get().source, "made")

    def test_an_amount_opens_a_stored_vessel(self) -> None:
        cold_room = make_place("Cold room", label_de="Kühlraum")
        self.client.post(NEW_BATCH, batch_data(
            amount="50", unit="mg", location=str(cold_room.pk)))
        vessel = Batch.objects.get().vessels.get()
        self.assertEqual(
            (vessel.flask, vessel.unit, vessel.amount, vessel.location),
            (False, "mg", Decimal("50"), cold_room))
        opening = vessel.movements.get()
        self.assertEqual(
            (opening.kind, opening.amount, opening.amount_after,
             opening.user), ("opening", Decimal("50"), Decimal("50"),
                             self.kl))

    def test_the_amount_is_in_the_unit_chosen(self) -> None:
        cases = [("g", "1", "1000"), ("mmol", "2,5", "2500"),
                 ("umol", "5", "5"), ("mg", "47,5", "47.5")]
        for index, (unit, amount, base) in enumerate(cases):
            with self.subTest(unit=unit):
                number = f"KL{index:04d}"
                self.client.post(NEW_BATCH, batch_data(
                    number=number, unit=unit, amount=amount))
                vessel = Batch.objects.get(number=number).vessels.get()
                self.assertEqual((vessel.unit, vessel.amount),
                                 (unit, Decimal(base)))

    def test_a_batch_without_an_amount_has_no_yield_and_no_vessel(
            self) -> None:
        self.client.post(NEW_BATCH, batch_data(amount=""))
        batch = Batch.objects.get()
        self.assertIsNone(batch.yield_amount)
        self.assertEqual(Vessel.objects.count(), 0)

    def test_an_amount_without_its_unit_is_refused(self) -> None:
        before = snapshot()
        self.refused_at(self.client.post(NEW_BATCH, batch_data(
            amount="5", unit="")), "unit", "amount")
        self.assertEqual(snapshot(), before)

    def test_refused_fields(self) -> None:
        cases = {"substance": ["", "no-such-substance", "CH-0012"],
                 "unit": ["kg"], "amount": ["-1", "x"],
                 "number": ["n" * 31, ""],
                 "location": ["no-such-place", "999999"],
                 "supplier": ["no-such-supplier", "999999"],
                 "source": ["stolen"],
                 "date": ["x", "2026-13-01", "2026-11-05"]}
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    extra = {"amount": "5"} if field in (
                        "unit", "location") else {}
                    if field == "supplier":
                        extra = {"source": "bought", "number": ""}
                    self.refused(self.client.post(NEW_BATCH, batch_data(
                        **{**extra, field: value})), field)
        self.assertEqual(Batch.objects.count(), 0)
        self.assertEqual(Vessel.objects.count(), 0)
        self.assertEqual(VesselMovement.objects.count(), 0)

    def test_the_supplier_fields_have_their_lengths(self) -> None:
        for field in ("supplier_article_number", "supplier_batch"):
            with self.subTest(field=field):
                self.refused(self.client.post(NEW_BATCH, batch_data(
                    source="bought", number="", **{field: "x" * 51})),
                    field)
        self.assertEqual(Batch.objects.count(), 0)

    def test_the_other_sources_fields_are_ignored(self) -> None:
        """Scenario: The other source's fields are ignored."""
        substance = make_substance("Benzaldehyde")
        supplier = make_supplier("Sigma-Aldrich")
        bought = self.client.post(NEW_BATCH, batch_data(
            substance=str(substance.pk), source="bought", number="KL0500",
            supplier=str(supplier.pk), journal_entry="no-such-entry"))
        self.assertEqual(bought.status_code, 302)
        batch = Batch.objects.get(source="bought", substance=substance)
        self.assertEqual((batch.number, batch.supplier, batch.journal_entry),
                         ("", supplier, None))
        made = self.client.post(NEW_BATCH, batch_data(
            substance=str(substance.pk), source="made", number="KL0501",
            supplier=str(supplier.pk), supplier_article_number="x" * 51,
            supplier_batch="x" * 51))
        self.assertEqual(made.status_code, 302)
        batch = Batch.objects.get(source="made", substance=substance)
        self.assertEqual((batch.number, batch.supplier,
                          batch.supplier_article_number, batch.supplier_batch),
                         ("KL0501", None, "", ""))
        self.assertEqual(Batch.objects.count(), 2)

    def test_numbers_unique_regardless_of_case(self) -> None:
        """Scenario: Numbers unique regardless of case."""
        make_batch(self.kl, "CH-0012", number="KL0412FA")
        aceto = make_substance("Acetophenone")
        before = snapshot()
        response = self.client.post(NEW_BATCH, batch_data(
            substance=str(aceto.pk), number="kl0412fa"))
        self.refused(response, "number")
        self.assert_no_number_warning(response)
        self.assertEqual(snapshot(), before)

    def test_a_substance_without_an_article_takes_a_batch(self) -> None:
        aceto = make_substance("Acetophenone")
        self.client.post(NEW_BATCH, batch_data(substance=str(aceto.pk)))
        self.assertEqual(Batch.objects.get().substance_id, aceto.pk)

    def test_a_journal_entry_is_created_on_first_naming(self) -> None:
        self.assertEqual(entries_named("AE-1/9"), 0)
        self.client.post(NEW_BATCH, batch_data(journal_entry="AE-1/9"))
        self.assertEqual(entries_named("AE-1/9"), 1)
        batch = Batch.objects.get()
        self.assertEqual(str(batch.journal_entry), "AE-1/9")

    def test_an_entry_that_exists_is_reused(self) -> None:
        entry = entry_of("AE-1/9")
        self.client.post(NEW_BATCH, batch_data(
            number="KL1009", journal_entry="AE-1/9"))
        self.client.post(NEW_BATCH, batch_data(
            number="KL1010", journal_entry="AE-1/9"))
        self.assertEqual(entries_named("AE-1/9"), 1)
        self.assertEqual(entry.batches.count(), 2)

    def test_an_entry_of_no_notebook_is_refused(self) -> None:
        for value in ("ZZ-1/1", "AE-1", "AE-1/0", "x"):
            with self.subTest(value=value):
                self.refused(self.client.post(NEW_BATCH, batch_data(
                    journal_entry=value)), "journal_entry")
        self.assertEqual(Batch.objects.count(), 0)
        self.assertEqual(entries_named("AE-1/9"), 0)

    def test_the_form_keeps_what_was_typed(self) -> None:
        done = self.client.post(NEW_BATCH, batch_data(
            number="KL-9", amount="-1"))
        self.assertEqual(field_value(page(done), "number"), "KL-9")


class FromRunFormTests(BatchFormCase):
    """The new-batch form requested and posted with ``?run=<id>``."""

    def setUp(self) -> None:
        super().setUp()
        self.order = self.follow()
        self.first, self.second = stages_of(self.order)

    def url(self, step: Stage) -> str:
        return f"{NEW_BATCH}?run={run_of(step).pk}"

    def post(self, step: Stage, **data: str):
        return self.client.post(self.url(step), batch_data(**{
            "substance": str(step.products()[0].pk),
            "run": str(run_of(step).pk), "amount": "2", "unit": "g",
            **data}))

    def test_a_posted_step_keeps_a_fixed_substance(self) -> None:
        other = make_substance("Benzol")
        product = self.first.products()[0]
        before = Batch.objects.count()
        response = self.client.post(
            f"{NEW_BATCH}?substance={other.pk}&fixed=1", batch_data(
                substance=str(product.pk), run=str(run_of(self.first).pk),
                amount="2", unit="g"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Batch.objects.count(), before)

    def test_the_form_is_filled_in_from_the_step(self) -> None:
        """Scenario: A batch from a step (from a run)."""
        entry = entry_of("AE-1/9")
        run = run_of(self.second, journal_entry=entry)
        response = self.client.get(self.url(self.second))
        root = page(response)
        self.assertEqual(
            (field_value(root, "substance"), field_value(root, "source"),
             field_value(root, "date")),
            (str(self.second.products()[0].pk), "made", TODAY_ISO))
        self.assertEqual(field_value(root, "run"), str(run.pk))
        self.assertIn("AE-1/9", response.content.decode())
        for control in root.find_all(("input", "select", "textarea"),
                                     name="journal_entry"):
            self.assertTrue({"disabled", "readonly"} & set(control.attrs),
                            "the step's entry is editable")

    def test_the_first_product_of_the_entry_is_filled_in(self) -> None:
        root = page(self.client.get(self.url(self.first)))
        self.assertEqual(field_value(root, "substance"),
                         str(self.first.products()[0].pk))

    def test_a_step_without_an_entry_fills_in_the_orders_substance(
            self) -> None:
        plain = make_order(self.kl, "Aspirin", stages=2, started=past(1))
        root = page(self.client.get(self.url(plain.stages.get(position=2))))
        self.assertEqual(field_value(root, "substance"),
                         str(plain.substance_id))
        self.assertEqual(field_value(root, "source"), "made")

    def test_the_amount_is_required(self) -> None:
        """Scenario: A batch from a step (posting without an amount)."""
        before = snapshot()
        response = self.post(self.first, number="CUSTOM-1", amount="")
        self.refused(response, "amount")
        self.assert_no_number_warning(response)
        self.assertEqual(snapshot(), before)

    def test_the_yield_goes_into_the_flask(self) -> None:
        done = self.post(self.first, number="KL0412", amount="2", unit="g")
        batch = Batch.objects.get()
        self.assertRedirects(done, batch_url(batch),
                             fetch_redirect_response=False)
        self.assertEqual(
            (batch.run, batch.source, batch.yield_amount,
             batch.yield_unit, batch.substance_id),
            (run_of(self.first), "made", Decimal("2000"), "g",
             self.first.products()[0].pk))
        vessel = batch.vessels.get()
        self.assertEqual((vessel.flask, vessel.amount, vessel.location),
                         (True, Decimal("2000"), None))
        self.assertEqual(vessel.movements.get().kind, "opening")
        self.assertMessageNames(done, "KL0412")

    def test_a_location_makes_a_stored_vessel(self) -> None:
        fridge = make_place("Fridge 2", label_de="Kühlschrank 2")
        self.post(self.first, location=str(fridge.pk))
        batch = Batch.objects.get()
        vessel = batch.vessels.get()
        self.assertEqual((vessel.flask, vessel.location, vessel.amount),
                         (False, fridge, Decimal("2000")))
        self.assertEqual(batch.yield_amount, Decimal("2000"))

    def test_the_runs_entry_is_the_batchs(self) -> None:
        """Requirement: Batches (a batch recorded from a run copies the
        run's journal entry)."""
        entry = entry_of("CE-3/2")
        run_of(self.first, journal_entry=entry)
        self.post(self.first, journal_entry="AE-1/9")
        self.assertEqual(Batch.objects.get().journal_entry, entry)
        self.assertEqual(entries_named("AE-1/9"), 0)

    def test_a_substance_the_step_does_not_make_is_refused(self) -> None:
        before = snapshot()
        response = self.post(
            self.first, substance=str(self.cinnamic.pk), number="CUSTOM-1")
        self.refused(response, "substance")
        self.assert_no_number_warning(response)
        self.assertEqual(snapshot(), before)

    def test_an_entry_makes_its_products_and_not_its_substrates(
            self) -> None:
        self.refused(self.post(
            self.second, substance=str(self.first.products()[0].pk)),
            "substance")
        self.assertEqual(self.post(self.second).status_code, 302)
        self.assertEqual(Batch.objects.get().run, run_of(self.second))

    def test_fractions_of_one_entry(self) -> None:
        """Scenario: Fractions of one entry."""
        entry = entry_of("CE-3/2")
        run_of(self.first, journal_entry=entry)
        for number in ("KL3002", "KL3003"):
            self.assertEqual(self.post(self.first, number=number).status_code,
                             302)
        self.refused(self.post(self.first, substance=str(self.cinnamic.pk),
                               number="KL3004"), "substance")
        self.assertEqual(
            sorted(entry.batches.values_list("number", flat=True)),
            ["KL3002", "KL3003"])

    def test_a_step_of_an_ended_order_is_refused(self) -> None:
        """Scenario: Not from an ended order."""
        ended = make_order(self.kl, "Aspirin", stages=1, started=past(1),
                          ended=past(2))
        step = ended.stages.get()
        before = snapshot()
        response = self.client.post(self.url(step), batch_data(
            substance=str(ended.substance_id), run=str(run_of(step).pk),
            amount="2", unit="g", number="CUSTOM-1"))
        self.refused(response, "run")
        self.assert_no_number_warning(response)
        self.assertEqual(snapshot(), before)

    def test_the_run_comes_from_the_query_and_the_form_alike(self) -> None:
        self.post(self.first)
        self.assertEqual(Batch.objects.get().run, run_of(self.first))

    def test_the_run_asked_for_is_the_one_recorded_from(self) -> None:
        """Scenario: A batch from a step (the run named by the link)."""
        run_of(self.first)
        second = add_run(self.first)
        response = self.client.post(
            f"{NEW_BATCH}?run={second.pk}", batch_data(
                substance=str(self.first.products()[0].pk),
                run=str(second.pk), amount="2", unit="g"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Batch.objects.get().run, second)

    def test_an_id_naming_no_run_is_a_404(self) -> None:
        """Requirement: Inventory forms (`?run=<id>` of no run)."""
        report = add_task(self.order, "report")
        for value in (str(report.pk), str(self.first.pk + 10 ** 6)):
            with self.subTest(run=value):
                self.assertEqual(
                    self.client.get(f"{NEW_BATCH}?run={value}").status_code,
                    404)

    def test_a_bought_source_is_fixed_to_made_from_a_run(self) -> None:
        run = run_of(self.first)
        root = page(self.client.get(
            f"{NEW_BATCH}?run={run.pk}&source=bought"))
        self.assertEqual(field_value(root, "source"), "made")

    def test_a_run_may_make_several_batches(self) -> None:
        self.post(self.first, number="KL1")
        self.post(self.first, number="KL2")
        self.assertEqual(
            Batch.objects.filter(run__stage=self.first).count(), 2)


class BatchEditFormTests(BatchFormCase):

    def setUp(self) -> None:
        super().setUp()
        self.entry = entry_of("AE-1/9")
        self.made = make_batch(
            self.kl, "CH-0012", number="KL0412", date=date(2026, 10, 1),
            note="alt", journal_entry=self.entry, yield_amount="2",
            yield_unit="g")
        self.sigma = make_supplier("Sigma")
        self.bought = make_batch(
            self.kl, "CH-0012", source="bought", supplier=self.sigma,
            supplier_article_number="C1", supplier_batch="M1",
            date=date(2026, 10, 2), note="gekauft")

    def data(self, **over: str) -> dict[str, str]:
        data = {"number": "KL0412", "journal_entry": "AE-1/9",
                "date": "2026-10-01", "note": "alt"}
        data.update(over)
        return data

    def test_the_form_of_a_made_batch(self) -> None:
        root = page(self.client.get(batch_url(self.made, "edit")))
        names = names_of(root, "number")
        self.assertLessEqual({"number", "journal_entry", "date", "note"},
                             names)
        for fixed in ("substance", "source", "run", "supplier",
                      "supplier_article_number", "supplier_batch"):
            self.assertNotIn(fixed, names)
        self.assertEqual(field_value(root, "number"), "KL0412")
        self.assertEqual(field_value(root, "journal_entry"), "AE-1/9")
        self.assertEqual(field_value(root, "date"), "2026-10-01")
        self.assertEqual(field_value(root, "note"), "alt")

    def test_a_note_edit_keeps_the_exact_yield(self) -> None:
        Batch.objects.filter(pk=self.made.pk).update(
            yield_amount=Decimal("2.123456"), yield_unit="mg")
        root = page(self.client.get(batch_url(self.made, "edit")))
        self.client.post(batch_url(self.made, "edit"), self.data(
            note="neu", yield_amount=field_value(root, "yield_amount"),
            yield_unit=field_value(root, "yield_unit")))
        stored = Batch.objects.get(pk=self.made.pk)
        self.assertEqual((stored.note, stored.yield_amount),
                         ("neu", Decimal("2.123456")))

    def test_an_edited_yield_rounding_to_zero_is_refused(self) -> None:
        done = self.client.post(batch_url(self.made, "edit"), self.data(
            yield_amount="0.0000004", yield_unit="mg"))
        self.assertEqual(done.status_code, 200)
        self.assertEqual(Batch.objects.get(pk=self.made.pk).yield_amount,
                         self.made.yield_amount)

    def test_the_form_of_a_bought_batch(self) -> None:
        root = page(self.client.get(batch_url(self.bought, "edit")))
        names = names_of(root, "supplier")
        self.assertLessEqual({"supplier", "supplier_article_number",
                              "supplier_batch", "date", "note"}, names)
        for fixed in ("substance", "source", "number", "journal_entry"):
            self.assertNotIn(fixed, names)
        self.assertEqual(field_value(root, "supplier"), str(self.sigma.pk))
        self.assertEqual(field_value(root, "supplier_batch"), "M1")

    def test_changing_a_made_batch(self) -> None:
        self.client.force_login(self.ae)
        done = self.client.post(batch_url(self.made, "edit"), self.data(
            number="AE0413", journal_entry="CE-3/5", date="2026-09-01",
            note="neu"))
        self.assertRedirects(done, batch_url(self.made),
                             fetch_redirect_response=False)
        batch = fresh(self.made)
        self.assertEqual(
            (batch.number, str(batch.journal_entry), batch.date, batch.note),
            ("AE0413", "CE-3/5", date(2026, 9, 1), "neu"))
        self.assertEqual(entries_named("CE-3/5"), 1)
        self.assertEqual(batch.number_key, "ae0413")
        self.assertEqual(batch.history.count(), 2)
        self.assertEqual(batch.history.first().history_user, self.ae)
        self.assertMessageNames(done, "AE0413")

    def test_editing_to_an_unusual_number_requires_confirmation(self) -> None:
        url = batch_url(self.made, "edit")
        self.client.force_login(self.ae)
        data = self.data(number="CUSTOM-2", note="neu")
        before = snapshot()
        warning = self.client.post(url, data)
        confirmation = self.warning_confirmation(warning, "CUSTOM-2",
                                                 "AE0001")
        self.assertEqual(snapshot(), before)
        self.assertEqual(self.made.history.count(), 1)

        done = self.client.post(url, {**data, "confirm_number": confirmation})
        self.assertRedirects(done, batch_url(self.made),
                             fetch_redirect_response=False)
        stored = fresh(self.made)
        self.assertEqual((stored.number, stored.note), ("CUSTOM-2", "neu"))
        self.assertEqual(stored.history.count(), 2)

    def test_the_entry_may_be_cleared(self) -> None:
        self.client.post(batch_url(self.made, "edit"), self.data(
            journal_entry=""))
        self.assertIsNone(fresh(self.made).journal_entry)

    def test_changing_a_bought_batch(self) -> None:
        merck = make_supplier("Merck")
        done = self.client.post(batch_url(self.bought, "edit"), {
            "supplier": str(merck.pk), "supplier_article_number": "C2",
            "supplier_batch": "M2", "date": "2026-09-01", "note": "neu"})
        self.assertRedirects(done, batch_url(self.bought),
                             fetch_redirect_response=False)
        batch = fresh(self.bought)
        self.assertEqual(
            (batch.supplier, batch.supplier_article_number,
             batch.supplier_batch, batch.date, batch.note),
            (merck, "C2", "M2", date(2026, 9, 1), "neu"))

    def test_substance_source_and_step_are_fixed(self) -> None:
        other_sub = make_substance("other")
        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        run = run_of(order.stages.get())
        made = make_batch(self.kl, "CH-0012", number="KL77", run=run)
        other = run_of(make_order(self.kl, "Aspirin", stages=1
                                  ).stages.get())
        self.client.post(batch_url(made, "edit"), {
            "number": "KL78", "journal_entry": "", "date": "", "note": "",
            "substance": str(other_sub.pk), "source": "bought",
            "run": str(other.pk)})
        batch = fresh(made)
        self.assertEqual(
            (batch.number, batch.substance_id, batch.source,
             batch.run), ("KL78", self.cinnamic.pk, "made", run))

    def test_a_number_another_batch_has_is_refused_regardless_of_case(
            self) -> None:
        make_batch(self.kl, "CH-0012", number="KL0500")
        before = snapshot()
        response = self.client.post(batch_url(self.made, "edit"),
                                    self.data(number="kl0500"))
        self.refused(response, "number")
        self.assert_no_number_warning(response)
        self.assertEqual(snapshot(), before)

    def test_a_batch_may_keep_its_number_in_another_case(self) -> None:
        url = batch_url(self.made, "edit")
        data = self.data(number="kl0412")
        warning = self.client.post(url, data)
        confirmation = self.warning_confirmation(warning, "kl0412")
        done = self.client.post(url, {**data, "confirm_number": confirmation})
        self.assertEqual(done.status_code, 302)
        batch = fresh(self.made)
        self.assertEqual((batch.number, batch.number_key),
                         ("kl0412", "kl0412"))

    def test_a_renamed_batch_frees_its_old_number(self) -> None:
        self.client.post(batch_url(self.made, "edit"), self.data(
            number="KL0999"))
        done = self.client.post(f"{NEW_BATCH}", batch_data(number="KL0412"))
        self.assertEqual(done.status_code, 302)
        self.refused(self.client.post(NEW_BATCH, batch_data(
            number="kl0999")), "number")

    def test_the_number_is_required_and_has_30_characters_at_most(
            self) -> None:
        for number in ("", "n" * 31):
            with self.subTest(number=number):
                self.refused(self.client.post(
                    batch_url(self.made, "edit"), self.data(
                        number=number)), "number")
        self.assertEqual(fresh(self.made).number, "KL0412")

    def test_an_entry_of_no_notebook_is_refused(self) -> None:
        self.refused(self.client.post(batch_url(self.made, "edit"),
                                      self.data(journal_entry="ZZ-1/1")),
                     "journal_entry")
        self.assertEqual(str(fresh(self.made).journal_entry), "AE-1/9")

    def test_a_date_in_the_future_is_refused(self) -> None:
        self.refused(self.client.post(batch_url(self.made, "edit"),
                                      self.data(date="2026-11-05")), "date")

    def test_a_refused_edit_changes_nothing(self) -> None:
        before = snapshot()
        self.refused(self.client.post(batch_url(self.made, "edit"),
                                      self.data(number="n" * 31)), "number")
        self.assertEqual(snapshot(), before)

    def test_an_unknown_batch_answers_404(self) -> None:
        self.assertEqual(self.client.get(
            "/inventory/batches/999999/edit/").status_code, 404)


class NewVesselFormTests(BatchFormCase):
    """Requirement: Inventory forms (`/inventory/batches/<id>/vessels/
    new/`)."""

    def setUp(self) -> None:
        super().setUp()
        self.batch = make_batch(self.kl, "CH-0012", number="KL0412")
        self.shelf3 = make_place("Shelf 3", label_de="Regal 3")
        self.url = batch_url(self.batch, "vessels/new")

    def data(self, **over: str) -> dict[str, str]:
        data = {"amount": "5", "unit": "g", "location": str(self.shelf3.pk),
                "note": "Reserve"}
        data.update(over)
        return data

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        names = names_of(page(self.client.get(self.url)), "amount")
        self.assertEqual(names, {"amount", "unit", "location", "note"})

    def test_the_location_offers_the_storage_places(self) -> None:
        cold = make_place("Cold room", label_de="Kühlraum")
        select = page(self.client.get(self.url)).find("select", name="location")
        self.assertIsNotNone(select)
        self.assertEqual(
            [(o.get("value"), o.text()) for o in select.find_all("option")],
            [("", "–"), (str(cold.pk), "Kühlraum"),
             (str(self.shelf3.pk), "Regal 3")])

    def test_a_new_stored_vessel(self) -> None:
        done = self.client.post(self.url, self.data())
        self.assertEqual(done.status_code, 302)
        self.assertIn(done["Location"], {batch_url(self.batch),
                                         vessel_url(self.batch.vessels.get())})
        vessel = self.batch.vessels.get()
        self.assertEqual(
            (vessel.flask, vessel.unit, vessel.amount, vessel.location,
             vessel.note),
            (False, "g", Decimal("5000"), self.shelf3, "Reserve"))
        opening = vessel.movements.get()
        self.assertEqual((opening.kind, opening.amount, opening.user),
                         ("opening", Decimal("5000"), self.kl))

    def test_the_amount_is_in_the_unit_chosen(self) -> None:
        for unit, amount, base in (("mmol", "2,5", "2500"),
                                   ("mg", "47,5", "47.5")):
            with self.subTest(unit=unit):
                self.client.post(self.url, self.data(unit=unit,
                                                     amount=amount))
                vessel = self.batch.vessels.order_by("-pk").first()
                self.assertEqual((vessel.unit, vessel.amount),
                                 (unit, Decimal(base)))

    def test_refused_fields(self) -> None:
        cases = {"amount": ["", "-1", "x"], "unit": ["", "kg"],
                 "location": ["no-such-place", "999999"]}
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.refused(self.client.post(
                        self.url, self.data(**{field: value})), field)
        self.assertEqual(self.batch.vessels.count(), 0)

    def test_a_vessel_of_zero_may_be_entered(self) -> None:
        self.client.post(self.url, self.data(amount="0"))
        self.assertEqual(self.batch.vessels.get().amount, 0)

    def test_an_unknown_batch_answers_404(self) -> None:
        self.assertEqual(self.client.get(
            "/inventory/batches/999999/vessels/new/").status_code, 404)

    def test_the_item_of_the_substance_sees_the_vessel(self) -> None:
        item = make_item(self.kl, "CH-0012")
        self.client.post(self.url, self.data(amount="50", unit="mg"))
        text = page(self.client.get(
            f"/inventory/items/{item.pk}/")).text()
        self.assertIn("KL0412", text)
