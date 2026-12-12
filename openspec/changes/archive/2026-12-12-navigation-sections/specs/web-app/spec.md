## MODIFIED Requirements

### Requirement: Interface language
Every text the application shows SHALL come from its translations, German and English, in the language `ORGSYNDB_LANGUAGE` names (Settings from the environment). The German texts are those the requirements name; the English ones follow in parentheses. A page has `<html lang="<language>">` and answers with that language as `Content-Language`. Dates show as `03.11.2026` in German and `2026-11-03` in English.

#### Scenario: English site
- **WHEN** `ORGSYNDB_LANGUAGE` is `en` and a test client requests `/tasks/`
- **THEN** the page has `<html lang="en">`, answers with `Content-Language: en`, the navigation's group labels are the English translations of the navigation's groups, the sign-in link reads `Sign in` and a start date of 3 November 2026 shows as `2026-11-03`

#### Scenario: German by default
- **WHEN** `ORGSYNDB_LANGUAGE` is unset and a test client requests `/tasks/`
- **THEN** the page has `<html lang="de">`, answers with `Content-Language: de`, and the navigation's group labels are the German translations of the navigation's groups

### Requirement: Maintenance page
The application SHALL have a maintenance page, `Wartung` (`Maintenance`), which collects the lab's actions for catching up records after the fact. It lists the historical delivery notes, newest first, each with its number linking to the note's page, its date and its recipient, and marks a reversed one. For a signed-in user it offers the historical delivery note form (end-product-inventory "Inventory forms"), which opens in a dialog over the page (Form dialogs); a saved note appears in the list. A reader who is not signed in sees the list without the form. The navigation links the page (Navigation).

#### Scenario: The maintenance page
- **WHEN** the demo data set is written and a test client requests the maintenance page signed in as `KL`, and once not signed in
- **THEN** both pages list every historical delivery note of the data set, newest first, each linking to its page, the reversed copy marked as reversed, and no delivery note that is not historical
- **AND** the first offers the historical delivery note form, opening in a dialog, and the second does not

### Requirement: Navigation
The application SHALL show one navigation on every page with the shell, defined once in the package `orgsyndb_web`, which alone decides its entries, their labels, their order, their grouping and the section each link stands for. The navigation is a `nav` labelled `Website` (`Site`), listing groups in order, each as its label followed by a list of its links. A link has a URL and may list the path prefixes of its section; without them its URL is its sole prefix, and an empty list confines its section to its own page. Every page whose path begins with one of a link's prefixes lies in that link's section.

The navigation reaches the overview, every main list (Main lists), the lab notebooks, the substances, the procedures, the sequences, every vocabulary and the maintenance page (Maintenance page): each is a link's page, or a tab of the tab band on a link's page. Every page of the lab with the shell, the account pages excepted, lies in exactly one link's section: exactly one link has the page's path as its URL or as the continuation of one of its prefixes.

The link whose URL is the page's own path carries `aria-current="page"`. Otherwise the link whose section the page lies in carries `aria-current="true"`. No other link carries `aria-current`.

#### Scenario: One navigation
- **WHEN** a test client requests every page of the application that the navigation links
- **THEN** each answers 200, and each page's header holds one `nav` labelled `Website` listing groups, each a label followed by a list of links, and no link to `/help/`, `/collection/` or a path under `/lab/`

#### Scenario: Everything is reachable
- **WHEN** the demo data set is written and a test client requests every page the navigation links, and every page a tab of the tab band on those pages links
- **THEN** the pages requested include the overview, every main list, the notebook list, the substance list, the procedure list, the sequence list, every vocabulary's page and the maintenance page

#### Scenario: Every lab page lies in a section
- **WHEN** the demo data set is written and a test client requests every main list, the overview, the notebook list and a notebook's page, every vocabulary page, the maintenance page, and one record page of each kind: a substance, a procedure, a sequence, a task, an article, an item, a delivery note, a batch and a vessel
- **THEN** for each page exactly one link of the navigation's definition has the page's path as its URL or begins it with one of its prefixes, counted independently of the marking, and on the page that link, and no other, carries `aria-current`: `page` when the path is its URL, `true` otherwise

#### Scenario: Current link
- **WHEN** a test client requests every page the navigation links, and a page inside the section of each link that has one
- **THEN** on each page the link to the page's own path, where there is one, carries `aria-current="page"`; otherwise the link whose section the page lies in carries `aria-current="true"`; and no other link carries `aria-current`
