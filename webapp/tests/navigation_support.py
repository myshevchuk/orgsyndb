"""The navigation that ``web-app: Navigation`` expects on the
application's pages, and the navigation a page shows.

A navigation is a list of entries: a group is ``(label, [link, ...])``,
a link is ``(url, text)``.
"""

from typing import Any

from . import Element, page

Link = tuple[str, str]
Group = tuple[str, list[Link]]
Entry = Link | Group

PLANNING_LINK = "/lab/planning/"
PROCEDURES_LINK = "/lab/procedures/"
END_PRODUCTS_LINK = "/lab/inventory/end-products/"
LAB_STOCK_LINK = "/lab/inventory/intermediates/"
SUBSTANCES_LINK = "/lab/registry/"

NAV_LABEL = {"de": "Website", "en": "Site"}
SIDEBAR_TOGGLE = {"de": "Menü", "en": "Menu"}

# Groups, links and sections as web-app "Navigation" specifies them.
_SPEC: list[tuple[str, str, list[tuple[str, str, str, tuple[str, ...]]]]] = [
    ("Labor", "Lab", [
        ("/lab/", "Übersicht", "Overview", ()),
        (PLANNING_LINK, "Synthese", "Synthesis",
         (PLANNING_LINK, "/lab/tasks/")),
        (PROCEDURES_LINK, "Vorschriften", "Procedures",
         (PROCEDURES_LINK, "/lab/sequences/")),
        ("/lab/maintenance/", "Wartung", "Maintenance", ()),
    ]),
    ("Bestand", "Stock", [
        (END_PRODUCTS_LINK, "Endprodukte", "End products",
         (END_PRODUCTS_LINK, "/lab/inventory/deliveries/",
          "/lab/inventory/items/")),
        (LAB_STOCK_LINK, "Laborlager", "Lab stock",
         (LAB_STOCK_LINK, "/lab/inventory/chemicals/",
          "/lab/inventory/batches/", "/lab/inventory/vessels/")),
        (SUBSTANCES_LINK, "Substanzen", "Substances",
         ("/lab/registry/substances/",)),
    ]),
    ("Stammdaten", "Master data", [
        ("/lab/registry/chemical-classes/", "Stoffklassen",
         "Chemical classes", ("/lab/registry/chemical-classes/",)),
        ("/lab/registry/groups/", "Bestandsgruppen",
         "Inventory groups", ("/lab/registry/groups/",)),
        ("/lab/registry/projects/", "Projekte", "Projects",
         ("/lab/registry/projects/",)),
        ("/lab/registry/reaction-types/", "Reaktionstypen",
         "Reaction types", ("/lab/registry/reaction-types/",)),
        ("/lab/registry/article-categories/", "Artikelkategorien",
         "Article categories", ("/lab/registry/article-categories/",)),
        ("/lab/registry/recipients/", "Empfänger", "Recipients",
         ("/lab/registry/recipients/",)),
        ("/lab/registry/suppliers/", "Lieferanten", "Suppliers",
         ("/lab/registry/suppliers/",)),
        ("/lab/registry/storage-places/", "Lagerorte", "Storage places",
         ("/lab/registry/storage-places/",)),
        ("/lab/journal/", "Laborjournale", "Lab notebooks",
         ("/lab/journal/",)),
    ]),
]

LAB_MENU: dict[str, list[Entry]] = {
    lang: [(de if lang == "de" else en,
            [(url, label_de if lang == "de" else label_en)
             for url, label_de, label_en, _paths in items])
           for de, en, items in _SPEC[:2]]
    for lang in ("de", "en")
}


def links() -> list[dict[str, Any]]:
    """Every link entry of the navigation, in order, with its section
    paths."""
    return [{"url": url, "paths": list(paths)}
            for _de, _en, items in _SPEC
            for url, _de_l, _en_l, paths in items]


def expected(language: str) -> list[Entry]:
    """The navigation of the application's pages in LANGUAGE."""
    index = 0 if language == "de" else 1
    return [((de, en)[index],
             [(url, (label_de, label_en)[index])
              for url, label_de, label_en, _paths in items])
            for de, en, items in _SPEC]


def expected_marks(path: str) -> dict[str, str]:
    """The ``aria-current`` values of the navigation of a page at PATH,
    by link URL."""
    entries = links()
    for entry in entries:
        if entry["url"] == path:
            return {entry["url"]: "page"}
    for entry in entries:
        if any(path.startswith(prefix) for prefix in entry["paths"]):
            return {entry["url"]: "true"}
    return {}


def nav(root: Element) -> Element:
    """The navigation of a page's header."""
    header = root.find("header", cls="site-header")
    assert header is not None, "no header.site-header"
    navs = header.find_all("nav")
    assert len(navs) == 1, f"{len(navs)} nav elements in the header"
    return navs[0]


def _elements(node: Element) -> list[Element]:
    return [c for c in node.children if isinstance(c, Element)]


def shown(root: Element) -> list[Entry]:
    """The navigation a page shows: the items of its list, each a link
    or a label followed by a list of links."""
    lists = [e for e in _elements(nav(root)) if e.tag == "ul"]
    assert len(lists) == 1, "the nav does not hold one list"
    navigation: list[Entry] = []
    for item in _elements(lists[0]):
        parts = _elements(item)
        if parts and parts[0].tag == "a":
            assert len(parts) == 1, "a link item holds more than its link"
            navigation.append((parts[0].get("href"), parts[0].text()))
            continue
        assert [p.tag for p in parts][1:] == ["ul"], [p.tag for p in parts]
        navigation.append((parts[0].text(),
                           [(a.get("href"), a.text())
                            for a in parts[1].find_all("a")]))
    return navigation


def marks(response: Any) -> dict[str, str]:
    """The ``aria-current`` values of a response's navigation, by link
    URL."""
    return {a.get("href"): a.get("aria-current")
            for a in nav(page(response)).find_all("a")
            if a.get("aria-current") is not None}
