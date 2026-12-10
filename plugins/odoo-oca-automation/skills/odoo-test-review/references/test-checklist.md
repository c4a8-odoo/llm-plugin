# Test review checklist

Tick what applies. B = blocker, S = should, N = nit. The rules come from what OCA maintainers
ask for, again and again, when they review the tests of 19.0 pull requests; the reason column
is what to tell the author. Whether the change itself works is not on this list
(`odoo-code-review/references/review-checklist.md`); commits, CI status and the manifest are
not either (`odoo-pr-review/references/pr-checklist.md`).

The question behind every row: **which real flow does this test protect, and would it turn red
if the module broke?** A test that cannot answer both costs CI time and maintenance and gives
nothing back. Removing it is a valid outcome of the review.

## 1. Value: real flows, not synthetic tests

| check | level | reason to give |
|---|---|---|
| The test drives the flow a user or another module drives: create the record, confirm the order, deliver the picking, post the invoice, run the wizard or the action, open the portal page. It does not call internal or `_private` helpers directly and compare their literal output | S | direct calls to internal methods break whenever the implementation changes, without the module being wrong, and say nothing about the flow |
| The test reaches its state through the flow, not by writing it: no `record.state = "done"`, no amounts, totals or flags written straight into fields to get past a step | S | a test that forces values proves the code under conditions that never happen |
| No setup a user never does (pre-filling a field the onchange or profile normally sets, calling `invalidate_recordset()` to make a value appear, mocking the module's own method) | S | the trick hides the behaviour the test should check, so it is no regression guard |
| The test checks this module's code, not a behaviour of core or of a dependency that would pass with the module uninstalled | S | the value of a test is in guarding the module's own code |
| The test would turn red if the feature were removed or broken (no test that stays green when the field, the precision or the override disappears) | S | an ineffective test is worse than none: it looks like coverage |
| Assertions check the outcome of the flow (records created, amounts, state, access denied), not only "no exception" or `assertTrue(action)` | S | an ambiguous check passes for the wrong reason |
| Data a test adds is also asserted on; an added value nobody checks is either missing an assertion or not needed | N | "where is this checked?" |
| Website, portal and JS behaviour that a Python test can only reach by mocking is tested with a tour (`HttpCase.start_tour`) that clicks through the real flow; a HOOT/QUnit test is welcome for a JS widget but not required, and a JS test that adds nothing to the flow is removed | S | mocked steps let the same bug come back |
| A test generated in bulk (many near-identical methods, one per branch of a helper, literal outputs) is cut down to the few practical cases, or removed | S | maintainers reject AI-synthesised test suites; the author is responsible for every line |

## 2. Proof: the test belongs to the change

| check | level | reason to give |
|---|---|---|
| `[FIX]`: a regression test reproduces the reported problem through the flow and fails without the fix (run it, skill section 2) | B when the flow is testable and nothing reproduces the problem; S otherwise | the test is what keeps the bug from coming back |
| `[FIX]`: when the new test passes without the fix too, the fix is not proven, and often not needed: say so and ask for the steps to reproduce | B | something else in the author's setup causes the problem, not this module |
| `[FIX]`: no test is better than a synthetic one. A tiny guard (a crash on an empty value, a missing `ensure_one`) whose only possible test is a direct method call needs no test; do not ask for one, and ask to drop one that was added | S (to drop) | extra code to maintain and CI time, for no value |
| `[IMP]`/`[ADD]`: the new path has a flow test; a new option is tested on and off | S | |
| A `[FIX]` or `[IMP]` that adds tests for something else (cleanup of unrelated tests, coverage for untouched code) splits that into its own PR | S | one change per PR |

## 3. Economy: extend, do not bloat

| check | level | reason to give |
|---|---|---|
| A new case extends an existing test method or class (one more step and assertion where the flow already is) instead of adding a new class, a new `setUpClass` and its records | S | every new class repeats the setup and adds CI time for all OCA repositories |
| No new test methods in a base or common test class that other classes inherit; they run once per subclass | S | the case is repeated across inherited tests |
| Steps that follow each other are one test (share, then unshare, with the checks after each step), not one test per step repeating the setup | S | the same operations would run several times |
| Existing setup records are reused (the partner, product, journal, payment method line the class already has) instead of creating copies | S | |
| An exception or constraint already triggered by another test is not tested again | N | |

## 4. Data: build it in the test

| check | level | reason to give |
|---|---|---|
| No demo data: no `env.ref()` of demo records (`base.res_partner_*`, `base.demo_user0`, `crm.crm_case_*`, `product.product_product_*`, demo reports and templates), no `search([])` that finds demo records | B on 19.0 (demo data is not loaded by default and not on OCA CI: the test fails) | tests create what they use; demo data is for showcasing the module and for runboat, not for tests |
| No `raise_if_not_found=False` to paper over a missing demo record | B | the test then fails later with a not-null error or, worse, tests nothing |
| Records that come from data files (not demo) are used, not recreated: standard units of measure, `base.main_company`, groups, standard product categories, an existing journal (search it instead of creating one) | N | less code, and no second record that behaves differently |
| A record searched in the database (a report, a template) is replaced by one created in the test, so demo data present or absent cannot change the result | S | |
| Test data is minimal and fictitious: a partner with a name, a product with a price. No real company or person names, no fields the test does not need | N | |
| The test does not assume the localization: no forced chart template of one country (`setup_chart_template("es_pymes")`) in a generic module; currencies and company currency set by the test when amounts depend on them (`BaseCommon` sets the main company to USD, `setup_other_currency`) | S | another CoA or currency may be the only one available on the runner |
| Records used by two tests that interfere (same product reserved, same partner's pricelist) are separate records created per test | S | |
| Large inputs (an import file, a bank's XLS) live as a sample in `tests/` (for example `tests/samples/`), not built by code in the test and not downloaded | S | no network in tests; less code to maintain |
| No call to an external service: mock the HTTP call or use a sample file | B | CI has no reliable network; tests must not contact third parties |

## 5. Setup and helpers

| check | level | reason to give |
|---|---|---|
| `setUpClass` for data shared by the class; `setUp` only for what must be fresh per test. No `search([]).unlink()` of existing records in a setup | S | `setUpClass` runs once; mass unlinks hide data problems and slow every test |
| Base class: `BaseCommon` (`odoo.addons.base.tests.common`) for generic tests (mail tracking and notifications disabled, a test partner, company and currency set up); `AccountTestInvoicingCommon` for accounting; the module's own common class when it has one | S | |
| Users with `new_test_user` (`from odoo.tests import new_test_user`) or `BaseCommon._create_new_internal_user` / `_create_new_portal_user`, not hand-written `res.users.create` dicts or demo users | S | shorter, and the right defaults |
| Rights are given by group (`groups="base.group_user,..."`), not by referencing ACL records | S | |
| `with_user`/`@users` for permission tests; no `sudo()` sprinkled to make a test pass. When a `sudo()` is needed, the reason is visible (the record was created by a restricted user in the context) | S | an unexplained `sudo()` hides the access problem the test should find |
| The customer of a document is a partner, not the partner of the test user | N | |
| `Form` (`from odoo.tests import Form`) to go through onchanges and view rules as the UI does; it is allowed and preferred in tests | S | |
| `Command` (`Command.create`, `Command.set`, `Command.link`) for x2many values, not `(0, 0, {...})` tuples | N | |
| `tagged("post_install", "-at_install")` for tests that need all modules installed (tours, `HttpCase`, accounting setup); a workaround in the setup that only exists because the test runs at install is replaced by the tag | S | |
| Time: `freeze_time` on each test method that needs it, never on the class (it leaks into other tests); a fixed frozen date instead of dates computed from today, which fail at midnight or across time zones | S | |
| Test models (`models.Model` defined for tests) have `_description`; the registry warning fails the CI log check | B | |
| No `cr.commit()`, no `time.sleep()`, no `print` | B | |

## 6. Isolation from other modules

| check | level | reason to give |
|---|---|---|
| A module whose behaviour breaks other modules' tests (an availability rule, a password policy, a mandatory field, an automatic line) switches itself off while another module's tests run, in the module's own code: `config["test_enable"] and not (modules.module.current_test and modules.module.current_test.test_module == "<module>")` | S | the fix belongs in the module that causes it, so every other repository's tests stay untouched |
| No context key (`_test_skip_...`) or `if "<field>" in record._fields` workaround in another module's tests to dodge a third module | S | the next module will need the same patch; fix the source instead |
| The guard keeps the module's own tests running with the behaviour on | B | otherwise the module's own feature is untested |

## 7. Migrations (`[MIG]`)

| check | level | reason to give |
|---|---|---|
| No test, test method or test data of the source version removed. Test data added for a specific feature stays | B | removing tests hides regressions; adapt them |
| Expected values unchanged. A changed `assertEqual` value or a flipped `assertTrue`/`assertFalse` means the behaviour changed: find out why and fix the code, or, when the target version legitimately changes the numbers, adapt the test data so the same amounts come out | B | changed expectations in a migration usually hide a migration bug, and they make the diff hard to review |
| The flow is unchanged: the same buttons and actions as on the source version (do not replace `button_done` by `button_lock` because it is shorter) | S | |
| Demo data references that fail on 19.0 are replaced by records created in the test (migration finding: they break only on the new version) | B | |
| API adaptations only: imports (`odoo.tests.Form`), `group_ids` instead of `groups_id`, renamed fields; no rewritten assertions, no new `sudo()`, no `display_name` sprinkled into values, no local variables that only rename `self.<record>` | S | keep the test diff small so reviewers can see what the migration changed |
| A fake test added only so the first module of a new branch has something to run is removed as soon as another module with tests exists | S | |
| Test findings that were already true on the source version (a synthetic test, a missing flow test) follow `odoo-task-core/references/pr-review-frame.md` 9.7: tracker issue, not a comment | - | |

## 8. Coverage and CI

| check | level | reason to give |
|---|---|---|
| No `# pragma: no cover`, no test written only to cover a line, no assertion-free call to reach a branch | S | coverage numbers are not the goal; codecov drops are not a reason to add a synthetic test |
| No new test asked for only because codecov dropped | - | do not write this comment |
| Flaky tests (tours that click before an element is there, dates around midnight, order of records without `order`) are fixed in the test: wait for the element in the tour, freeze the date, sort explicitly | S | |

## 9. Style inside tests (nits, only when the PR touches the lines)

| check | level |
|---|---|
| No empty lines inside test methods (strict PEP 8: blank lines sparingly; a comment line already separates blocks) | N |
| `assertTrue`/`assertFalse` for booleans, `assertIn`/`assertNotIn` for membership; a `search()` already returns an empty recordset, so `assertFalse(record in search(...))` becomes `assertNotIn(record, search(...))`; check the opposite search too | N |
| Short, human comments; no long AI-written explanations | N |
| No copyright header in `tests/__init__.py`; author header in new test files only | N |
| `fields.Datetime.now()` is already a `datetime`: no `from_string` around it | N |
| No magic trailing comma that splits a one-line dict over four lines | N |

## Patterns to suggest

Flow test with a form, instead of calling the helper:

```python
from odoo.tests import Form, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestSaleBlanket(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create({"name": "Test product", "list_price": 10})

    def test_confirm_from_blanket(self):
        order_form = Form(self.env["sale.order"])
        order_form.partner_id = self.partner
        with order_form.order_line.new() as line:
            line.product_id = self.product
        order = order_form.save()
        order.action_confirm()
        self.assertEqual(order.state, "sale")
        self.assertEqual(order.order_line.price_unit, 10)
```

User for a permission test:

```python
from odoo.tests import new_test_user

cls.user = new_test_user(cls.env, login="test-sale-user", groups="sales_team.group_sale_salesman")
...
with self.assertRaises(AccessError):
    record.with_user(self.user).write({"name": "x"})
```

Switching a disruptive behaviour off while other modules are tested:

```python
from odoo import modules
from odoo.tools import config


def _is_testing_other_module(self):
    current = modules.module.current_test
    return config["test_enable"] and not (current and current.test_module == "stock_available_immediately")
```

(`modules.module.current_test` is `False` outside a running test, hence the guard before
`.test_module`.)

Time-dependent test:

```python
from freezegun import freeze_time


class TestImport(BaseCommon):
    @freeze_time("2026-03-15 10:00:00")
    def test_import_statement(self):
        ...
```
