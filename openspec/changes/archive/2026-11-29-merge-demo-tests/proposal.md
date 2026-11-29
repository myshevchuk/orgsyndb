## Why

After `faster-demo-tests`, most of the demo tests' time is the one real
`demo_data --replace` each of them runs, about 14 s alone and 25 to 50 s
with every worker busy. Eight tests ran a full replace only to check one
more kind of lab record that `--replace` deletes, and four more repeated
what other tests check.

## What Changes

- `webapp/tests/test_demo_command.py`:
  - `test_replace_deletes_every_lab_record` seeds, adds one of each kind
    of lab record (notebook entries, batches with and without vessels,
    a share, a flask with transfers, an import, issued IDs, access
    tokens), replaces once and checks every deletion, the histories and
    the next ID. It takes the place of the notebook, batch, share,
    flask, histories, issued-ID, next-ID and replacing-after-an-import
    tests.
  - `test_replace_writes_the_same_counts_again` goes:
    `test_replace_twice_runs_on_a_seeded_database` checks the counts
    after each of its replaces.
  - The two tests replacing an empty database become one.
  - `test_the_import_has_the_language_of_the_texts` goes into the
    language test below.
- `webapp/tests/test_demo_records.py`: the English-collection, German,
  same-records and import-language checks join
  `test_the_language_is_the_latest_import_before_deleting`, which
  replaces twice, once with each language last.

## Why No Spec Changes

No application code and no requirement changes. Every assertion of the
removed tests is kept in the test that takes its place, on the same
starting data.

## Impact

- Code touched: the two test files.
- Risk: one failing deletion now fails one larger test; its assertion
  still names the record kind.

## Verification

1. Both files pass under `-n 4`.
2. CI's `Lab application` time against the 8.5 min before.
