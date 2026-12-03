# Version-to-version changes

Checklist per migration step, with grep patterns to find affected code. Items marked
`(verify)` are known to vary or to have landed in a point release, so confirm them against the
target branch (`git grep` in an `odoo/odoo` checkout of the target version) before relying on
them. When a grep hits nothing, move on; when it hits, read the core implementation on the
target branch to see what replaced it.

Rows marked `(not in guide)` come from Odoo release notes or experience, not from the OCA
migration guide of that version; check them against `odoo/odoo` before calling them blockers.

## 14.0 -> 15.0

| area | change | grep |
|---|---|---|
| qweb | `t-raw` -> `t-out`; trusted HTML marked server-side with `markupsafe.Markup` (HTML fields are already markup); `t-esc` deprecated alias of `t-out` | `t-raw`, `t-esc` |
| security | access to `ir.model*` records removed for normal users: use `sudo()` or the existing helper methods | `ir\.model` |
| mail | Jinja in mail templates replaced: body is QWeb, other fields (subject, email_from, email_to...) use `inline_template` with `{{ }}` instead of `${ }` | `\$\{`, `body_html` |
| js | ES module files (`/** @odoo-module **/`) renamed to `*.esm.js` (and in the assets) so ESLint applies | `@odoo-module` in `*.js` not `*.esm.js` |
| assets | assets declared in the manifest `assets` key (`web.assets_backend`, ...); XML asset templates removed; `qweb` key gone, QWeb `.xml` go into `web.assets_qweb`; paths from the repo root, globs allowed | `assets_backend`, `assets_frontend`, `inherit_id="web\.`, `"qweb"` |
| tests | `SavepointCase` -> `TransactionCase` (alias with warning, removed in 16); record creation from `setUp` to `setUpClass` | `SavepointCase`, `def setUp\(` |
| orm | `with Environment.manage():` no longer needed in hooks or new environments | `Environment\.manage` |
| orm | do not override `unlink` to forbid deletion; use `@api.ondelete(at_uninstall=False)` | `def unlink` |
| manifest | check whether `development_status` can be raised | - |
| python | `odoo.tools.pycompat` removals; `werkzeug` 2 (`url_encode` from `werkzeug.urls`) (not in guide) | `pycompat`, `werkzeug\.` |

## 15.0 -> 16.0

| area | change | grep |
|---|---|---|
| orm | `name_search` overrides -> `_rec_names_search` class attribute | `def name_search`, `def _name_search` |
| views | `groups_id` on a view -> `groups` on the view elements; `groups` allowed directly on fields; fields protected by a group but used in domains/defaults need care (`company_id`: add it twice, once with the group and once invisible without) | `groups_id` in views |
| views | one2many outside a notebook no longer full width: `colspan="2"` | `One2many` in forms |
| orm | `fields_get_keys()` -> `_fields` / `get_views()`; `fields_view_get` -> `get_view` (`_fields_view_get` -> `_get_view`) | `fields_get_keys`, `fields_view_get` |
| orm | `get_xml_id()` -> `get_external_id()` | `get_xml_id` |
| orm | `flush()`/`recompute()` -> `flush_model()`/`flush_recordset()`/`env.flush_all()`; `refresh()`/`invalidate_cache()` -> `invalidate_model()`/`invalidate_recordset()`/`env.invalidate_all()` | `\.flush\(`, `\.recompute\(`, `\.refresh\(`, `invalidate_cache` |
| orm | field `index=True` may be written `index="btree"`; more index types; `unaccent=False` where accents do not matter | `index=True` |
| assets | XML templates move from `web.assets_qweb` to the bundle of their scope (`web.assets_backend`, `web.assets_frontend`) | `assets_qweb` |
| frontend | Bootstrap 4 -> 5 in reports, QWeb and website (`openupgradelib` `convert_string_bootstrap_4to5`) | `data-toggle`, `ml-`, `mr-`, `float-left`, `badge-` |
| orm | every `super()` call still has a parent method; overridden signatures and keyword arguments still valid | `super\(` |
| tests | `setUp` -> `setUpClass`; `BaseCommon` to reduce tracking overhead | `def setUp\(` |
| manifest | check whether `development_status` can be raised | - |
| translations | translated `Char`/`Text`/`Html` stored as JSONB; raw SQL on them needs `->>'en_US'`; `ir.translation` model removed (not in guide) | `ir\.translation`, `_get_translation`, SQL on translated fields |
| js | OWL 2 (`setup()` instead of constructor, `useState`) (not in guide) | `Widget\.extend`, `mounted` |

## 16.0 -> 17.0

| area | change | grep |
|---|---|---|
| orm | `name_get` -> `_compute_display_name`, with every used field in its `@api.depends` | `name_get` |
| hooks | `pre_init_hook`/`post_init_hook`/`uninstall_hook` receive `env` | `_hook\(cr`, `def .*_hook` |
| python | `get_resource_path` -> `file_path` (new argument form) | `get_resource_path` |
| views | context `active_id` -> `id`, `active_model` -> the model name, `active_ids` per intent (warning otherwise) | `active_id`, `active_model`, `active_ids` in XML |
| views | `attrs` and `states` removed: Python expressions in `invisible`/`readonly`/`required` (OCA `views_migration_17` helps) | `attrs=`, `states=` |
| views | list columns: `invisible="1"` -> `column_invisible="1"` (otherwise an empty column shows) | `invisible="1"` in `<tree>` |
| models | avoid `readonly=True` on model fields (blocks import); put `readonly` in views | `readonly=True` |
| views | settings views: `app_settings_block` -> `<app>`, `o_settings_container` -> `<block title=...>`, `o_setting_box` -> `<setting>`, left/right pane divs removed | `app_settings_block`, `o_setting_box`, `o_settings_container` |
| qweb | `owl="1"` removed from templates | `owl="1"` |
| tests | external `requests` calls blocked: mock them (`unittest.mock.patch("requests.get")`); `BaseCommon` | `requests\.` in `tests/` |
| orm | `_read_group` signature `(domain, groupby=(), aggregates=(), having=(), offset=0, limit=None, order=None)` returning tuples; public `read_group` kept (not in guide) | `_read_group\(` |
| orm | `user_has_groups` deprecated (removed in 18) -> `self.env.user.has_group()` (not in guide) | `user_has_groups` |
| web client | legacy views and `web.basic_fields` removed; everything OWL (not in guide) | `basic_fields`, `web\.AbstractField`, `odoo\.define` |
| sql | `odoo.tools.SQL` wrapper introduced; `_where_calc` returns a Query (not in guide) | `_where_calc`, `where_clause` |

## 17.0 -> 18.0

| area | change | grep |
|---|---|---|
| views | view type `tree` -> `list` in Python, JS and XML (keep XML ids containing `tree`); `tree_view_ref` -> `list_view_ref`; Odoo script `upgrade_code --script 17.5-01-tree-to-list.py` | `<tree`, `"tree"`, `view_mode=".*tree`, `tree_view_ref` |
| orm | `user_has_groups` removed -> `self.env.user.has_group` | `user_has_groups` |
| orm | `check_access_rights()`/`check_access_rule()` -> `check_access()`; `_filter_access_rules()`/`_filter_access_rules_python()` -> `_filtered_access()` | `check_access_rights`, `check_access_rule`, `_filter_access_rules` |
| orm | `_name_search` removed -> `_search_display_name` | `_name_search` |
| orm | `_check_recursion()` -> `_has_cycle()` | `_check_recursion` |
| orm | `copy`/`copy_data` multi-record; `copy_data` returns a list | `def copy\(`, `def copy_data` |
| orm | field attribute `group_operator` -> `aggregator` | `group_operator` |
| orm | searching a non-stored related field raises instead of warning | related fields used in domains |
| orm | override `search_fetch`, not `search`, to change results (`search` is not always called) | `def search\(` |
| actions | set `path` on `ir.actions.act_window` where useful (optional) | - |
| views | `<div class="oe_chatter">...</div>` -> `<chatter/>` | `oe_chatter` |
| views | fields used in expressions are added automatically: explicit invisible helper fields can go | `invisible="1"` |
| views | kanban: `kanban-box` -> `card`; plain `<field>`s; `kanban-tooltip` removed; colorpicker -> `<field name="color" widget="kanban_color_picker"/>` | `kanban-box`, `kanban-tooltip`, `oe_kanban_colorpicker` |
| js | remove `/** @odoo-module **/` | `@odoo-module` |
| python | `from odoo import registry` / `registry(db)` -> `from odoo.modules.registry import Registry` / `Registry(db)` | `import registry` |
| i18n | `_()` may become `self.env._` (optional, performance) | - |
| migration | company-dependent fields need a migration script for the OpenUpgrade path | `company_dependent=True` |
| tests | tours: `extra_trigger` -> separate step; remove `test: true` | `extra_trigger`, `test: true` |
| tests | `tracking_disable` on the test env or `BaseCommon` | `tracking_disable` |
| mail | `message_post` `body` must be `Markup` or escaped text (not in guide) | `message_post\(` |
| python | `pkg_resources` deprecated -> `importlib.metadata` (not in guide) | `pkg_resources` |

## 18.0 -> 19.0

| area | change | grep |
|---|---|---|
| users/groups | `implied_ids` semantics changed with the groups rework (verify) | `implied_ids` |
| views | `<tree>` no longer accepted; `attrs` long gone; `<form>` `js_class` conventions | `<tree` |
| orm | `fields.Char(trim=...)` kept; `_rec_names_search` for display name search; `_order` on `display_name` | `_rec_names_search` |
| web client | `@web/views/...` paths reorganised; `useService("action")` unchanged | import paths |
| python | Python 3.11 minimum (verify); `typing` features allowed | - |
| mail | `mail.thread` `_notify_thread` and `_message_auto_subscribe` changes | `_notify_` |
| users/groups | `res.groups.category_id` -> `privilege_id` (`res.groups.privilege`); `groups_id` -> `group_ids` on `res.users`, `ir.ui.view`, `ir.ui.menu`, `ir.actions*`, `ir.actions.report`, `website.page.properties` | `category_id`, `groups_id` |
| orm | `self._cr`/`self._uid`/`self._context` -> `self.env.cr`/`.uid`/`.context` | `self\._cr`, `self\._uid`, `self\._context` |
| orm | `odoo.osv.expression` -> `odoo.fields.Domain`; Domain objects instead of list domains; search methods of non-stored computes return a `Domain` and may receive an optimised domain (`=` True arrives as `in` `OrderedSet([True])`) | `osv import expression`, `expression\.`, `_search_` |
| orm | `_sql_constraints` -> `models.Constraint` / `models.Index` | `_sql_constraints` |
| orm | manual timezone handling -> `self.env.tz` | `pytz`, `context.get\(.tz` |
| orm | field parameter `auto_join` -> `bypass_search_access` | `auto_join` |
| orm | `read_group` -> `_read_group` (backend) / `formatted_read_group` (public) | `read_group\(` |
| orm | `toggle_active` -> `action_archive` / `action_unarchive` | `toggle_active` |
| orm | `SUPERUSER_ID` imported from `odoo.api`, not `odoo` | `from odoo import.*SUPERUSER_ID` |
| orm | `@ormcache_context` -> `@ormcache` reading `self.env.context.get(...)` | `ormcache_context` |
| orm | `name_search(..., args=...)` -> `domain=` | `def name_search`, `_name_search` |
| orm | `@api.returns` removed | `api\.returns` |
| orm | consider `@api.private` on public methods without leading underscore (optional) | - |
| python | `urllib.parse.urljoin` -> `odoo.tools.urls.urljoin` | `urljoin` |
| controllers | `@route(type="json")` -> `type="jsonrpc"` | `type=.json.` |
| precision | `"Product Unit of Measure"` -> `"Product Unit"` in `digits` and `precision_get` (old name silently gives 2 decimals) | `Product Unit of Measure` |
| views | search views: no `string`/`expand` on `<group>` | `<group[^>]*(string\|expand)=` in `*_search*` views |
| tests | demo data no longer installed by default: tests create their own data; tracking disabled via `tracking_disable` or `BaseCommon` | `env\.ref\(`, `tracking_disable` |
| tests | `odoo_test_helper.FakeModelLoader` no longer needed: `odoo.orm.model_classes.add_to_registry`, `registry._setup_models__`, `registry.init_models`, `addClassCleanup` | `FakeModelLoader` |

## 19.0 -> 20.0 (next version, incomplete)

| area | change | grep |
|---|---|---|
| process | the OCA "Migration to version 20.0" issue and `20.0` branches appear shortly after the Odoo release; until then, treat 20.0 work as plan-only | - |
| views | anything still using `<tree>`, `attrs`, `states`, `t-esc` is dead code by now | `<tree`, `attrs=`, `states=`, `t-esc` |
| users/groups | the 19.0 groups rework (`group_ids`, privileges) is the baseline; check `implied_ids` usage and group xml ids referenced in `security/` | `groups_id`, `implied_ids` |
| orm | watch `read_group` deprecation status, `_search_display_name`, `search_fetch` adoption | `read_group\(`, `_name_search` |
| web client | follow import path moves under `@web/`; check OWL version in `web/static/lib/owl` | import paths |
| python | confirm minimum Python version in `odoo/setup.py` / `requirements.txt` of 20.0 | - |

## Always, every step

- Manifest `version` string; drop `qweb`/`description` keys; `license` present.
- `migrations/` folders for old versions removed.
- Core modules the module depends on: check they still exist (`hr_expense` splits, `website_*`
  merges, `l10n_*` renames) and that fields/methods overridden still exist on the target branch.
- Demo data referencing core xml ids: verify the ids exist on the target.
- `i18n/` untouched.
- Run the module's tests on the target; failures there are the most reliable migration guide.
