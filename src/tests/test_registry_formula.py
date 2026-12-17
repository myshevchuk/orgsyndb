"""Rendering formulas with subscripts on the registry's pages."""

from django.template import Context, Engine
from django.test import SimpleTestCase


class FormulaHtmlTests(SimpleTestCase):

    def render(self, formula: str) -> str:
        engine = Engine.get_default()
        libraries = [
            name for name, module in engine.libraries.items()
            if module.startswith("registry.templatetags.")
            and "formula_html" in engine.template_libraries[name].filters
        ]
        self.assertEqual(len(libraries), 1,
                         "formula_html must be in the registry template tags")
        (library,) = libraries
        template = engine.from_string(
            f"{{% load {library} %}}"
            "{{ formula|formula_html }}")
        return template.render(Context({"formula": formula}))

    def test_counts_after_letters_are_subscripted_as_runs(self) -> None:
        self.assertEqual(self.render("C12H22O11"),
                         "C<sub>12</sub>H<sub>22</sub>O<sub>11</sub>")

    def test_leading_coefficients_stay_plain(self) -> None:
        self.assertEqual(self.render("2H2O"), "2H<sub>2</sub>O")
        self.assertEqual(self.render("CuSO4·2H2O"),
                         "CuSO<sub>4</sub>·2H<sub>2</sub>O")

    def test_counts_after_closing_brackets_are_subscripted(self) -> None:
        self.assertEqual(self.render("Ca(OH)2[H2O]12"),
                         "Ca(OH)<sub>2</sub>[H<sub>2</sub>O]<sub>12</sub>")

    def test_formula_text_is_html_escaped(self) -> None:
        self.assertEqual(self.render('H2<&>"'),
                         "H<sub>2</sub>&lt;&amp;&gt;&quot;")

    def test_an_empty_formula_renders_nothing(self) -> None:
        self.assertEqual(self.render(""), "")
        self.assertEqual(self.render(None), "")

    def test_formula_without_counts_is_plain_text(self) -> None:
        self.assertEqual(self.render("NaCl"), "NaCl")
