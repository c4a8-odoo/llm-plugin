# odoo-test-review: where the checklist comes from

For people updating the plugin, not for the skills at run time. No skill references this
file; keep it that way.

`plugins/odoo-oca-automation/skills/odoo-test-review/references/test-checklist.md` is
distilled from the public reviews of Pedro M. Baeza (`pedrobaeza`, OCA PSC and one of the most
active reviewers) on OCA pull requests targeting 19.0. The checklist states the rules
without naming a person; this file keeps the evidence, so a rule can be checked against
its source or dropped when practice changes.

## How it was collected (2026-12-10)

- PRs: `org:OCA is:pr base:19.0 commenter:pedrobaeza`, split by creation date to stay under
  the 1,000-result cap of the search API: **1,513 PRs** (created 2025-07 to 2026-12).
- Per PR (GraphQL): his reviews with their inline comments (path and diff hunk) and his
  conversation comments: **2,849** non-empty texts, **1,563** after dropping `/ocabot`
  commands.
- Test-related: **79** inline comments on files under `tests/` or `static/tests/`, plus
  **142** other comments mentioning tests, demo data, `setUpClass`, `Form`, coverage,
  `freeze_time`, tours and similar. All 221 were read.

To refresh: rerun the same search for the period since the date above, read the new
test-related comments, and update the checklist rows and the table below.

## Evidence per checklist section

| checklist section | what the reviews say | examples |
|---|---|---|
| 1 Value: real flows | Generated tests are "synthetic", "calling directly to methods (or internal methods), which are very prone to break when changing internal details"; "they are not testing the flows, but calling direct methods and checking literal outputs"; remove them or complement existing ones | OCA/product-attribute#2220, OCA/spreadsheet#130, OCA/l10n-spain#5283, OCA/account-financial-reporting#1571, OCA/helpdesk#1155, OCA/mail#266, OCA/bank-payment#1628, OCA/account-reconcile#1080, OCA/contract#1547, OCA/contract#1637, OCA/delivery-carrier#1264, OCA/account-invoice-reporting#437 |
| 1 Value: forced state | "the test forces too many things writing values directly into the fields, like the state or the figures, so better remove it"; mocked steps: "can you do a tour for testing the real flow?"; `invalidate_recordset` "means a trick" | OCA/l10n-spain#5129, OCA/e-commerce#1385, OCA/hr-holidays#295, OCA/account-financial-tools#2471 |
| 1 Value: ineffective test | "if tomorrow the precision unit disappears, it will be green anyway. On this case, better to not include a test"; "This check is a bit ambiguous" | OCA/product-pack#246, OCA/purchase-workflow#2936, OCA/account-financial-reporting#1532 |
| 1 JS tests | HOOT/QUnit "advisable" but not required; "Please don't add test that doesn't bring value for the flows" | OCA/web#3306, OCA/account-financial-reporting#1565 |
| 2 Proof | "If you run the test without your patch, it passes ... so the patch is not fixing anything"; "Does this provoke a crash without your patch?"; a fix "requires a regression test that exercises the problem"; "is this testing the added code?" | OCA/partner-contact#2401, OCA/account-financial-reporting#1532, OCA/account-invoicing#2387, OCA/hr-holidays#295 |
| 2 No test for tiny fixes | "no need to add the test IMO"; "the test doesn't add a lot of value, but extra code to maintain and a bit more execution time" | OCA/dms#551, OCA/bank-statement-import#1079, OCA/bank-payment#1613 |
| 2 Unrelated changes | a change only visible in the test "should be a different PR" | OCA/l10n-spain#5355 |
| 3 Economy | "Please don't bloat the test suite with another new class ... Just add the case into the existing ones"; "reuse existing ones and add the case, even maybe inside an existing method"; not in the base class, "they will be repeated across inherited tests"; join share/unshare in one test "not repeating same operations several times"; "for not adding more CI times" | OCA/helpdesk#1089, OCA/hr-expense#410, OCA/bank-payment#1613, OCA/spreadsheet#130, OCA/bank-payment#1628, OCA/account-reconcile#1029, OCA/account-financial-reporting#1513 |
| 4 Demo data | "Demo data are not loaded by default in 19, and anyway, it's a bad practice to use demo data in tests"; "tests shouldn't rely on demo data. Please recreate such template in the test code"; no `raise_if_not_found` ("you'll get the not null exception"); create the report "on the fly" instead of searching | OCA/crm#735, OCA/bank-statement-import#907, OCA/rest-framework#569, OCA/commission#645, OCA/reporting-engine#1078, OCA/contract#1312, OCA/knowledge#618, OCA/account-reconcile#1001 |
| 4 Standard data | "you don't need to create a uom, as standard ones aren't demo data"; "search for an existing one instead of creating it" | OCA/contract#1312, OCA/stock-logistics-workflow#2388 |
| 4 Minimal, neutral data | "A simple partner with a name is enough, and don't use real names"; don't force the Spanish CoA; check the company currency; isolate with a specific product | OCA/product-pack#225, OCA/account-invoicing#2323, OCA/account-invoicing#2393, OCA/e-commerce#1385 |
| 4 Samples, no network | provide the XLS "in the `tests/samples` folder" instead of generating it; don't contact the Bank of Spain in tests | OCA/l10n-spain#5407 |
| 5 Helpers | `new_test_user`; "There's a method in `BaseCommon` for creating easily a user"; groups not ACL refs; "Why not using the `Form`? It's allowed on tests"; `Command`; `setUpClass` not `setUp`; `BaseCommon` and `AccountTestInvoicingCommon` fixes fast-tracked | OCA/knowledge#578, OCA/contract#1312, OCA/account-reconcile#1005, OCA/account-financial-reporting#1511, OCA/bank-statement-import#941, OCA/hr#1684, OCA/mail#376 |
| 5 sudo, users | "I don't get all this `sudo` in tests"; don't use the user's partner as the customer | OCA/timesheet#949, OCA/helpdesk#1100 |
| 5 Time | "don't put `freeze_time` at class level, as that has side effects in other tests"; "Isn't possible to use `freeze_time` instead?"; variable dates fail "at midnight due to timezones" | OCA/bank-statement-import#1003, OCA/bank-statement-import#1001, OCA/event#551 |
| 5 post_install, test models | "On post-install, it shouldn't be needed"; test model without `_description` fails CI | OCA/stock-logistics-workflow#2388, OCA/survey#238 |
| 6 Isolation | inhibit the behaviour "in the source module ... if not testing that module"; use `modules.module.current_test` "instead of the context key" | OCA/stock-logistics-workflow#2407, OCA/stock-logistics-workflow#2388, OCA/stock-logistics-workflow#2390, OCA/stock-logistics-availability#108, OCA/hr#1619, OCA/server-auth#999 |
| 7 Migrations | "Don't remove tests"; "This data was put for the specific new feature added, so don't remove it"; changed expected values "highlight that something is not going correct"; "adapt the newly created data to get the same amounts"; "The PO shouldn't be locked"; don't sprinkle `display_name`, don't "provoke this diff"; remove the fake first-module test | OCA/contract#1312, OCA/account-financial-reporting#1513, OCA/account-financial-tools#2169, OCA/account-financial-reporting#1411, OCA/purchase-workflow#2936, OCA/stock-logistics-reporting#535, OCA/helpdesk#1100, OCA/project#1594 |
| 8 Coverage, flakiness | "Please don't trick this for the coverage" (`# pragma: no cover`); fix random tour failures | OCA/purchase-workflow#2936, OCA/e-commerce#1322, OCA/e-commerce#1308 |
| 9 Style | "Please don't introduce empty lines inside methods. We use and recommend the strict PEP8"; `assertTrue`/`assertFalse`, `search` already returns an empty recordset; no copyright in `__init__.py`; `fields.Datetime.now()` is already a datetime; trailing comma | OCA/survey#239, OCA/survey#236, OCA/web#3454, OCA/spreadsheet#130, OCA/account-financial-tools#2467, OCA/l10n-spain#5066, OCA/e-commerce#1264, OCA/commission#645, OCA/mail#217 |

Not turned into checklist rows, because another skill owns them: AI disclosure and
"Generated by" lines (OCA AI policy, `odoo-pr-review`), manual runboat testing of UI changes
(`odoo-code-review` step 6), commit squashing (`odoo-pr-review`).
