"""Tests of procedure Markdown rendering and reagent table figures
(procedures: Procedure text, Reagent rows)."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import override_settings

from registry.models import Substance

from . import Element, make_substance, page, table
from .test_inventory_dialogs import errors_at
from .collection_support import CollectionCase, make_procedure, make_reagent
from .registry_support import substance_url


def _reagents_table(root: Element) -> tuple[list[str], list[dict[str, Element]]]:
    """The table under the `Reagenzien` / `Reagents` heading."""
    for heading in root.find_all(("h2", "h3")):
        if heading.text() in ("Reagenzien", "Reagents"):
            section = heading.parent
            while section is not None and section.find("table") is None:
                section = section.parent
            if section is not None:
                return table(section)
    return table(root)


def _summary_node(root: Element) -> Element:
    """The rendered body of the `Zusammenfassung` / `Summary` section."""
    for heading in root.find_all(("h2", "h3")):
        if heading.text() in ("Zusammenfassung", "Summary"):
            widget = heading.parent and heading.parent.parent
            node = widget and widget.find(cls="widget__body")
            assert node is not None
            return node
    raise AssertionError("page has no Zusammenfassung/Summary heading")


class ProcedureTextTests(CollectionCase):
    """Requirement: Procedure text."""

    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")
        self.client.force_login(self.kl)
        self.procedure = make_procedure("OSDB-0001", title="Testvorschrift")
        self.revision = self.procedure.revisions.get()
        self.other = make_procedure("OSDB-0002", title="Andere")
        self.substance = Substance.objects.get(name="(E)-Cinnamic acid")

    def render_summary(self, text: str) -> Element:
        self.revision.summary = text
        self.revision.save()
        response = self.client.get(f"/procedures/{self.procedure.key}/")
        self.assertEqual(response.status_code, 200)
        return _summary_node(page(response))

    def test_formula_and_table(self) -> None:
        """Scenario: Formula and table."""
        node = self.render_summary(
            "H~2~O, x^2^\n\n| A | B |\n| --- | --- |\n| 1 | 2 |")
        self.assertEqual([s.text() for s in node.find_all("sub")], ["2"])
        self.assertEqual([s.text() for s in node.find_all("sup")], ["2"])
        grid = node.find("table")
        self.assertIsNotNone(grid)
        thead = grid.find("thead")
        self.assertIsNotNone(thead)
        self.assertEqual([th.text() for th in thead.find_all("th")], ["A", "B"])

    def test_raw_html_and_images(self) -> None:
        """Scenario: Raw HTML and images."""
        node = self.render_summary(
            "<script>alert(1)</script>\n\n![Bild](structure.png)")
        self.assertEqual(node.find_all("script"), [])
        self.assertEqual(node.find_all("img"), [])
        self.assertEqual(node.find_all("a"), [])
        self.assertEqual([p.text() for p in node.find_all("p")],
                         ["<script>alert(1)</script>", "Bild"])

    def test_unsafe_targets(self) -> None:
        """Scenario: Unsafe targets."""
        node = self.render_summary(
            "[a](javascript:alert(1)), [b](data:text/html,x), "
            "[c](https://example.org/), [d](http://example.org/), "
            "[e](mailto:lab@example.org), [f](ftp://example.org/)")
        links = [(a.text(), a.get("href")) for a in node.find_all("a")]
        self.assertEqual(links, [
            ("c", "https://example.org/"),
            ("d", "http://example.org/"),
            ("e", "mailto:lab@example.org"),
        ])
        text = node.text()
        for plain in ("a", "b", "f"):
            self.assertIn(plain, text)

    def test_links_by_id(self) -> None:
        """Scenario: Links by id."""
        markdown = (
            f"[](procedure:{self.other.pk}), "
            f"[](substance:{self.substance.pk}), "
            f"[das Keton](substance:{self.substance.pk})"
        )
        node = self.render_summary(markdown)
        links = [(a.text(), a.get("href")) for a in node.find_all("a")]
        self.assertEqual(links, [
            (self.other.key, f"/procedures/{self.other.key}/"),
            (self.substance.shown_name, substance_url(self.substance)),
            ("das Keton", substance_url(self.substance)),
        ])
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_node = self.render_summary(markdown)
        en_links = [(a.text(), a.get("href")) for a in en_node.find_all("a")]
        self.assertEqual(en_links[1], (
            "(E)-Cinnamic acid", substance_url(self.substance)))

    def test_a_link_to_nothing(self) -> None:
        """Scenario: A link to nothing (and preview class `link-missing`)."""
        self.revision.summary = "Alt"
        self.revision.save()
        url = (f"/procedures/{self.procedure.key}/revisions/"
               f"{self.revision.number}/sections/summary/")
        form_page = self.client.get(url)
        self.assertEqual(form_page.status_code, 200)
        form_root = page(form_page)
        textarea = form_root.find("textarea")
        field_name = textarea.get("name") if textarea else "text"
        seen = form_root.find("input", name="seen")
        seen_val = seen.get("value", "") if seen else ""
        preview_btn = next(
            (b for b in form_root.find_all("button") if b.text() == "Vorschau"),
            None)
        preview_key = preview_btn.get("name", "preview") if preview_btn else "preview"
        preview_val = preview_btn.get("value", "1") if preview_btn else "1"

        for target in ("substance:999999", "procedure:999999"):
            with self.subTest(target=target):
                done = self.client.post(url, {
                    field_name: f"[]({target})",
                    "seen": seen_val,
                })
                self.assertEqual(done.status_code, 200)
                self.assertIn(target, " ".join(errors_at(page(done), field_name)))
                self.revision.refresh_from_db()
                self.assertEqual(self.revision.summary, "Alt")

                previewed = self.client.post(url, {
                    field_name: f"[Fehlend]({target})",
                    "seen": seen_val,
                    preview_key: preview_val,
                })
                self.assertEqual(previewed.status_code, 200)
                missing = page(previewed).find(cls="link-missing")
                self.assertIsNotNone(missing)
                self.assertEqual(missing.text(), "Fehlend")
                self.assertEqual(missing.find_all("a"), [])
                self.revision.refresh_from_db()
                self.assertEqual(self.revision.summary, "Alt")


class ReagentRowsTests(CollectionCase):
    """Requirement: Reagent rows."""

    def setUp(self) -> None:
        super().setUp()
        self.procedure = make_procedure("OSDB-0005", title="Reduktion")
        self.revision = self.procedure.revisions.get()

    def rows(self) -> tuple[list[str], list[dict[str, Element]]]:
        response = self.client.get(f"/procedures/{self.procedure.key}/")
        self.assertEqual(response.status_code, 200)
        return _reagents_table(page(response))

    def test_mass_and_equivalents(self) -> None:
        """Scenario: Mass and equivalents."""
        abp = Substance.objects.get(name="4-Acetylbiphenyl")
        nabh4 = Substance.objects.get(name="Sodium borohydride")
        make_reagent(self.revision, abp, position=1,
                     amount=Decimal("1.963"), unit="g", note="")
        make_reagent(self.revision, nabh4, position=2,
                     amount=Decimal("0.227"), unit="g", note="")

        header, rows = self.rows()
        self.assertEqual(
            header,
            ["Reagenz", "CAS", "M (g/mol)", "Menge", "mmol", "Äquiv."])
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            rows[0]["Reagenz"].find("a").get("href"),
            substance_url(abp))
        self.assertEqual(rows[0]["CAS"].text(), abp.cas)
        self.assertEqual(rows[0]["Menge"].text(), "1,963 g")
        self.assertEqual(rows[0]["mmol"].text(), "10,0")
        self.assertEqual(rows[0]["Äquiv."].text(), "1,0")
        self.assertEqual(rows[1]["mmol"].text(), "6,00")
        self.assertEqual(rows[1]["Äquiv."].text(), "0,6")

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_header, en_rows = self.rows()
        self.assertEqual(
            en_header,
            ["Reagent", "CAS", "M (g/mol)", "Amount", "mmol", "Equiv."])
        self.assertEqual(en_rows[0]["mmol"].text(), "10.0")
        self.assertEqual(en_rows[0]["Äquiv." if "Äquiv." in en_rows[0]
                                   else "Equiv."].text(), "1.0")
        self.assertEqual(en_rows[1]["mmol"].text(), "6.00")
        self.assertEqual(en_rows[1]["Equiv."].text(), "0.6")

    def test_volume_and_note(self) -> None:
        """Scenario: Volume and note (and amount with note separated by
        `, `, equivalents from first row with mmol)."""
        make_reagent(self.revision, "Ethanol", position=1,
                     amount=Decimal("40"), unit="mL", note="")
        make_reagent(self.revision, "Sodium sulfate", position=2,
                     amount=None, unit="", note="nach Bedarf")
        make_reagent(self.revision, "4-Acetylbiphenyl", position=3,
                     amount=Decimal("1.963"), unit="g", note="gepulvert")

        _header, rows = self.rows()
        self.assertEqual(rows[0]["Menge"].text(), "40 mL")
        self.assertEqual(rows[0]["mmol"].text(), "–")
        self.assertEqual(rows[0]["Äquiv."].text(), "–")
        self.assertEqual(rows[1]["Menge"].text(), "nach Bedarf")
        self.assertEqual(rows[1]["mmol"].text(), "–")
        self.assertEqual(rows[1]["Äquiv."].text(), "–")
        self.assertEqual(rows[2]["Menge"].text(), "1,963 g, gepulvert")
        self.assertEqual(rows[2]["mmol"].text(), "10,0")
        self.assertEqual(rows[2]["Äquiv."].text(), "1,0")

    def test_other_units_and_missing_molar_mass(self) -> None:
        """Requirement: Reagent rows (mg, kg, mmol, mol, missing molar
        mass)."""
        no_mw = make_substance("Unknown MW", mw=None)
        make_reagent(self.revision, "4-Acetylbiphenyl", position=1,
                     amount=Decimal("5.00"), unit="mmol", note="")
        make_reagent(self.revision, "Sodium borohydride", position=2,
                     amount=Decimal("37.83"), unit="mg", note="")
        make_reagent(self.revision, no_mw, position=3,
                     amount=Decimal("10"), unit="mg", note="")
        make_reagent(self.revision, no_mw, position=4,
                     amount=Decimal("0.01"), unit="mol", note="")

        _header, rows = self.rows()
        self.assertEqual((rows[0]["mmol"].text(), rows[0]["Äquiv."].text()),
                         ("5,00", "1,0"))
        self.assertEqual((rows[1]["mmol"].text(), rows[1]["Äquiv."].text()),
                         ("1,00", "0,2"))
        self.assertEqual((rows[2]["mmol"].text(), rows[2]["Äquiv."].text()),
                         ("–", "–"))
        self.assertEqual((rows[3]["mmol"].text(), rows[3]["Äquiv."].text()),
                         ("10,0", "2,0"))
