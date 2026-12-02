## 1. Model and vocabulary

- [x] 1.1 `BaseTerm` without the lock, `Term` keeps it; `inventory.ArticleCategory` with history; `Article.category` as a protected foreign key; migration removing the text column and adding the key on the article and its history; checked on a populated demo database
- [x] 1.2 Page `/lab/registry/article-categories/` and term forms (flat, uses = articles); Stammdaten menu entry; admin

## 2. Forms and lists

- [x] 2.1 Category choice (searchable, `–`) on the new-item and item edit forms; new item keeps an existing article's category when none is chosen
- [x] 2.2 Item list and article list: filter by key, offered categories in use, sort the shown label through `sort_value`, search both labels; item and article pages show the label; change history shows the current label, `–` for a deleted category

## 3. Demo, tests, documents

- [x] 3.1 Demo data: categories as terms with English and German labels, the same whatever the language; `--replace` removes every category; a category alone counts as lab data; reseed
- [x] 3.2 Database diagram: `inventory_articlecategory` in the expected tables; regenerate `webapp/docs/database-schema.html`
- [x] 3.3 Tests (test writer)
- [x] 3.4 German translations; README (doc writer)
- [x] 3.5 Browser check: new item with a category, item list filter and order, the categories' page
