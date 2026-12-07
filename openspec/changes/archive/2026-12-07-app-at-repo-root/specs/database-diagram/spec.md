## MODIFIED Requirements

### Requirement: Diagram command
`manage.py schema_diagram` SHALL write the table diagram to `docs/database-schema.html`, creating `docs/` when it does not exist, and print the path it wrote; `--output <path>` names another file in its place. With `--check` it writes nothing: it exits 0 when the file holds exactly the text the command would write, and otherwise exits 1 with a message naming the file and the command that regenerates it. The text depends only on the models and the generator: it carries no date, commit or path of the machine. The suite runs the check against the committed file, so a change of the models that leaves the diagram stale fails the suite.

#### Scenario: Writing and checking
- **WHEN** a test runs `schema_diagram` with the output path pointed into an empty temporary directory, then `schema_diagram --check` on that path, then changes one byte of the file and checks again, then removes it and checks again
- **THEN** the first run creates the file and prints its path, the first check exits 0, and the second and third exit 1 naming the file and `schema_diagram`

#### Scenario: The committed diagram is current
- **WHEN** the suite runs `schema_diagram --check` against `docs/database-schema.html`
- **THEN** it exits 0

### Requirement: Tables and columns
The diagram SHALL show one box per table of the application's own models, the models the application's packages declare, and no other: not the history tables of django-simple-history, not the many-to-many tables Django creates for a model of those packages, and not the models of Django or other dependencies. A box is headed by the table's name and lists the table's columns in the order the model declares its fields, which may differ from the order of the columns in a database the migrations built. Each row shows:

- the column name;
- its type as PostgreSQL creates it, with `timestamp with time zone` written `timestamptz`, `double precision` written `float8`, and no spaces in type arguments, such as `numeric(10,3)`; and `?` after the type when the column is nullable;
- a key mark: `PK` for the primary key, `1:1` for a unique foreign key, `FK` for any other foreign key, `UQ` for another unique column, and none otherwise.

A row's tooltip names the column, its type and nullability, the table and column a foreign key references, and the notes the model gives: the stored values of its choices; the bounds of the minimum and maximum validators the field declares, as `from <a> to <b>`, `at least <a>` or `at most <b>`, leaving out the range Django derives from the database; a non-callable default, as `default <value>`; `CHECK >= 0` when the column carries that check; its help text; and `not in history` when the table's history leaves the column out. A box whose table keeps a history carries the mark `HISTORY`. A box's tooltip is the first paragraph of the model's docstring. Every text taken from the models is rendered in English, whatever language is active.

#### Scenario: An item's columns
- **WHEN** a test generates the diagram
- **THEN** the box `inventory_item` lists `id`, `article_id`, `size`, `unit`, `quantity`, `note`, `status`, `stocked_on` and `place_id`, in this order, with `id` marked `PK` and typed `bigint`, `article_id` marked `FK` and typed `bigint`, `size` typed `numeric(10,3)`, the box marked `HISTORY`, the tooltip of `status` naming `active`, `not_needed` and `discontinued`, and the tooltip of `quantity` saying `not in history` and `CHECK >= 0` and naming no upper bound

#### Scenario: Keys of a movement
- **WHEN** a test generates the diagram
- **THEN** in the box `inventory_movement`, `item_id` is marked `FK` and typed `bigint`, `delivery_note_id` and `batch_id` are marked `FK` and typed `bigint?`, `vessel_movement_id` and `reverses_id` are marked `1:1`, and `booked_at` is typed `timestamptz`

#### Scenario: Notes in English
- **WHEN** a test generates the diagram with German active
- **THEN** the tooltip of `planning_parameters.certainty` holds `from 0.5 to 0.999`, `default 0.95` and `The probability with which a stock is to last its runway.`, and that of `inventory_enteredconsumption.quarter` holds `from 1 to 4`

#### Scenario: Only the application's tables
- **WHEN** a test generates the diagram
- **THEN** its boxes are exactly `accounts_user`, `registry_substance`, `registry_substanceclass`, `vocabulary_chemicalclass`, `vocabulary_group`, `vocabulary_project`, `vocabulary_reactiontype`, `inventory_articlecategory`, `inventory_recipient`, `inventory_supplier`, `inventory_storageplace`, `inventory_article`, `inventory_item`, `inventory_movement`, `inventory_deliverynote`, `inventory_deliveryline`, `inventory_batchstock`, `inventory_batch`, `inventory_vessel`, `inventory_vesselmovement`, `inventory_enteredconsumption`, `tasks_task`, `tasks_taskstep`, `tasks_counter`, `collection_procedure`, `collection_procedurerevision`, `collection_revisionauthor`, `collection_reagent`, `collection_scopeentry`, `collection_entrysubstance`, `collection_sequence`, `collection_step`, `journal_notebook`, `journal_entry`, `planning_parameters`, `demo_demomark`, `orgsyndb_web_setting` and the box of the history tables

#### Scenario: An article's key
- **WHEN** a test generates the diagram
- **THEN** in the box `inventory_article`, `substance_id` is marked `PK` and typed `bigint`, and `article_number` is marked `UQ` and typed `varchar(30)?`
- **AND** Django's tables list `accounts_user_groups`, `accounts_user_user_permissions`, `auth_group` and `django_session`, and no table that has a box or is a history table

#### Scenario: Storage places in the diagram
- **WHEN** a test generates the diagram
- **THEN** the box `inventory_storageplace` exists, a line of kind `key` runs from its `parent_id` to itself, `inventory_item.place_id` and `inventory_vessel.location_id` are marked `FK` and typed `bigint?`, and their lines run to `inventory_storageplace`

### Requirement: Page
`docs/database-schema.html` SHALL be a standalone HTML document with a doctype, `<html lang="en">`, a UTF-8 charset, a viewport and the `title` `OrgSynDB tables`. It loads nothing from other hosts except one Google Fonts stylesheet, and every face it names has a local fallback. It follows the reader's light or dark colour scheme. Under its `h1` it holds:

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
