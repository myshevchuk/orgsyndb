## MODIFIED Requirements

### Requirement: Diagram command
`manage.py schema_diagram` SHALL write the table diagram to its file among the application's documents, creating their directory when it does not exist, and print the path it wrote; `--output <path>` names another file in its place. With `--check` it writes nothing: it exits 0 when the file holds exactly the text the command would write, and otherwise exits 1 with a message naming the file and the command that regenerates it. The text depends only on the models and the generator: it carries no date, commit or path of the machine. The suite runs the check against the committed file, so a change of the models that leaves the diagram stale fails the suite.

#### Scenario: Writing and checking
- **WHEN** a test runs `schema_diagram` with the output path pointed into an empty temporary directory, then `schema_diagram --check` on that path, then changes one byte of the file and checks again, then removes it and checks again
- **THEN** the first run creates the file and prints its path, the first check exits 0, and the second and third exit 1 naming the file and `schema_diagram`

#### Scenario: The committed diagram is current
- **WHEN** the suite runs `schema_diagram --check` against the committed diagram
- **THEN** it exits 0

### Requirement: Page
The diagram SHALL be a standalone HTML document with a doctype, `<html lang="en">`, a UTF-8 charset, a viewport and the `title` `OrgSynDB tables`. It loads nothing from other hosts except one Google Fonts stylesheet, and every face it names has a local fallback. It follows the reader's light or dark colour scheme. Under its `h1` it holds:

- a line counting the application's tables, their packages and the history tables, and a key of each package's colour;
- a legend of the key marks, the line ends, the line of a link to `accounts_user`, the dashed lines and `?`;
- three switches, one per kind of line, `Foreign keys`, `To accounts_user` and `Matched by value`, each with the number of lines of its kind; the page hides them when a script cannot run;
- the diagram, an inline `svg` complete without a script, every line shown, in a container that scrolls sideways when the window is narrower;
- **Constraints**: each unique constraint, and each check constraint of the model's `Meta`, with its table, its columns or its condition and its name, a condition written as SQL from comparisons by `exact`, `gt`, `gte`, `lt`, `lte` and `isnull` of a field with a literal value or a field, joined by `AND` and `OR` and negated by `NOT`; the columns that carry a `>= 0` check; and, for each unique constraint over a nullable column, the note that rows with that column null never conflict;
- **On delete**: the foreign keys by delete rule;
- **History tables**: each history table and the columns it leaves out;
- **Tables**: each table with its model's docstring;
- **Django's tables**: the tables of the other installed models, many-to-many tables included, by name.

A script shows the switches and hides the lines of each kind switched off; `Foreign keys` and `Matched by value` start on and `To accounts_user` off. Hovering, focusing or tapping a box shows it, the boxes linked to it, its lines whatever their switches, and the rows that link them, and dims the rest; a second tap or `Escape` ends it. Hovering a row shows the lines that start or end at its column, whatever their switches. The page contains no text in another language.

#### Scenario: A standalone page
- **WHEN** a test reads the generated page
- **THEN** it begins with `<!doctype html>`, has `lang="en"` and the title `OrgSynDB tables`, its only `link` to another host is to `fonts.googleapis.com` and `fonts.gstatic.com`, it has no `script` element with a `src`, and its one `svg` holds every table's name and every column's name

#### Scenario: Switches
- **WHEN** a test reads the generated page
- **THEN** it has a hidden group of three checkboxes for the kinds `key`, `user` and `value`, each labelled with the number of lines of that kind in the `svg`, those for `key` and `value` checked and that for `user` not, and every line of the `svg` carries the class of its kind

#### Scenario: An unsupported condition
- **WHEN** a unit test renders a condition using the lookup `icontains`
- **THEN** it raises an error naming the lookup, and generation fails in the same way for a model whose check uses it

#### Scenario: Constraint lists
- **WHEN** a test reads the generated page
- **THEN** the constraints name `inventory_item_identity` with `article_id, size, unit`, `inventory_item_size_positive` with `size > 0`, `inventory_entered_quarter` with `quarter >= 1 AND quarter <= 4`, `registry_substance_cas_once` with `cas` and its condition, and `registry_substanceclass_once` with `substance_id, chemical_class_id`; and the history tables name `inventory_historicalitem` without `quantity`
