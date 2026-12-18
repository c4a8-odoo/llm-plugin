#!/usr/bin/env python3
"""Helper for the Odoo/OCA automation skills: task logs, security findings, workspace lookup.

Standard library only. Task inputs come from the arguments, which the calling skill takes from
the caller and, for what the caller leaves out, from the optional project configuration
`.odoo-automation.yml` (see odoo-task-core, section 2; created by the odoo-config skill). Works in a plain clone of
one repository as well as in a workspace that holds many repositories as git submodules (for
example a dev volume with odoo/, enterprise/ and an addons superproject).

  log-init    --version V --repo R --module M --pr P --task T --mode MODE [--github OWNER/REPO] [--title ..] [--arguments ..]
              [--model "Claude Opus 5.5 (thinking: high)"]: model and thinking level of the run
              (row `model` of the log, "unknown" when not given)
              also keeps the log, security, tasks and work roots out of `git status` of the
              repository that contains them (see `exclude`)
  log-finish  --path FILE --status STATUS
  log-move    --version V --repo R --module M --from-pr A --to-pr B
  finding     --version V --repo R --module M --pr P --severity S --title .. (--body .. | --body-file FILE)
              [--location ..] [--cwe ..] [--min-severity medium]
  find-checkout --github OWNER/REPO [--source-github OWNER/REPO] [--fork OWNER/REPO | --fork-owner LOGIN]
              [--root DIR] [--path DIR] [--depth 4] [--no-gh]
              prints JSON: the existing checkouts of OWNER/REPO in the workspace (submodules
              included, and checkouts whose remotes point to a fork of OWNER/REPO under another
              name), the remote names to use, the remotes still to add, and the action to take:
              "use" (a clean checkout), "worktree" (only dirty ones exist) or "clone" (none)
  find-odoo   [--root DIR] [--depth 3] [--module-dir DIR]
              prints JSON: Odoo server checkouts or installs (odoo-bin and its version), Odoo
              config files with their addons_path, whether DIR is on that addons_path, and the
              project files that describe how this workspace runs Odoo and its tests
  exclude     --path DIR
              adds DIR to .git/info/exclude of the repository that contains it, unless git
              already ignores it; local only, nothing is committed
  config-show [--config FILE] [--repo R | --github OWNER/REPO] [--module M[,M] | --candidates M[,M]] [--task T]
              [--version V|current|next|..] [--discovery] [--tracker-issue OWNER/REPO#N] [--check]
              prints JSON: the configuration file found (from the current folder upwards), the
              settings that apply to that repo (defaults merged with its scope entry), the
              workspace settings, the resolved version alias, and whether the run is in scope
              (the scope limits discovery jobs only, --discovery or --candidates: the modules a
              discovery job found itself are checked one by one; work from a tracker issue, a
              named PR or an explicit --module is always in scope);
              --check exits 1 when the file has errors
  public-check --github OWNER/REPO [--body-file F ...] [--text ..] [--commits RANGE [--checkout DIR]]
              prints JSON: internal references in text meant for a PR, review, comment or commit
              in OWNER/REPO (the tracker repository, project boards, repositories that are not
              public, automation markers, paths under the log/security/work roots); exits 1
              when OWNER/REPO is public (or its visibility unknown) and one was found
  scan-workspace [--root DIR] [--modules] [--no-gh]
              prints JSON: every git checkout of the workspace (submodules included) with its
              remotes, the repositories they fork, module count (names with --modules), and
              where a new configuration file would go

Tracker commands (GitHub issues in tracker.github, staged on the project tracker.project; need gh
with the project scope). Common options: [--config FILE] [--tracker OWNER/REPO] [--owner LOGIN]
[--project N]. Stages: new, ai_queue, ai_working, human_review, waiting, done.
  tracker-check   repo, linked projects, configured project, Status options, missing stages, scope
  tracker-setup   [--create-title T] [--link] [--stages] [--view NAME]: create/link the project,
                  add the stage options to its Status field, add a board view
  tracker-list    [--stage S ...] [--version V|none]: items in board order, each with the Odoo
                  version of its task block (target version, aliases resolved)
  tracker-next    --version V [--triage]: for a runner of one Odoo version: its item in AI Working
                  and the topmost AI Queue item of that version (unversioned ones with --triage)
  tracker-claim   --issue N [--version V [--triage]]: AI Queue -> AI Working, undone when another
                  issue of the same version is already in AI Working (exit 3); at most one per
                  version; an issue of another version than the runner's is ignored (exit 3)
  tracker-issue   --issue N: body, parsed task block, key, runs so far, linked PRs, deferred review
                  topics still pending, human feedback since the last run, stage
  tracker-link    --issue N --pr URL|OWNER/REPO#N [--note ..]: link a PR made for the issue, from the
                  issue side (one comment per PR) and label it todo:link_pr; nothing is written
                  into the PR
  tracker-watch   [--version V [--triage]] [--issue N [--decide move|wait --note ..]] [--dry-run]:
                  Waiting issues: feedback of a person (not a bot, not this account) on a linked
                  PR since the last run or check, classified: changes requested or an inline
                  remark -> Human Review (a comment lists it as links); approval, thanks or an
                  /ocabot command -> keeps waiting (a note lists it); other text -> `judge`,
                  untouched until --decide; no open linked PR -> Human Review, with the merged
                  PRs of this account in `port_check`
  tracker-defer   --issue N (--topics-file F | --done-file F): review topics already under
                  discussion on a PR, recorded on the review's issue instead of becoming issues
                  (label todo:deferred; a key recorded before is skipped); --done-file records
                  the outcome after the merge (solved, issue + ref, closed, dropped) and removes
                  the label once no topic is pending
  tracker-deferred [--version V [--triage]] [--dry-run]: issues labelled todo:deferred (open or
                  closed, not parked) with their pending topics: `check` (PR merged: decide and
                  record with tracker-defer), `closed` (PR closed unmerged: recorded at once, no
                  issue), `waiting` (PR still open)
  port-candidates [--days 7] [--grace 7] [--pr URL ...] [--no-scope]: merged PRs linked to
                  tracker issues or (a discovery) in the scope's repositories touching a scope
                  module, with base, modules, author, mine, the tracker.port_versions to check
                  (default 17.0-20.0), whether a port check was recorded already, and `status`:
                  `due` (own PRs at once, other people's PRs --grace days after their merge) or
                  `grace` (with `due_on`); the window reaches back to the job's last start
  port-state      status|start|record [--pr URL --suggest V,V --issues N,N] [--remind-days 21]:
                  local record of the port check job (last start, checked PRs, open suggestions)
  tracker-create  --title T (--body .. | --body-file F) [--key K] [--stage new] [--label L ...]
                  [--origin TASK] [--pr PR] [--severity S] [--security] [--require-private]: one
                  issue per key; --pr links the existing PR the work was found in (body text and
                  related_pr of the task block; required for review origins; an issue that
                  exists already gets a comment with the PR once);
                  labelled from its task block (version:<v>, task:<task>, repo:<repo>, or
                  needs-triage) plus origin:<task>, severity:<s> and every --label (existing labels
                  reused, missing ones created); --security labels it with tracker.security_label
                  and refuses a public tracker
  tracker-move    --issue N --stage S (done closes the issue, leaving done reopens it)
  tracker-set-task --issue N --set key=value ...: edit the task block in the issue body; the
                  task-block labels (version:, task:, repo:, needs-triage) follow the new block
  tracker-comment --issue N (--body .. | --body-file F) [--run]: --run marks an AI run report
  tracker-sync    [--dry-run] [--version V [--triage]]: open issues without any Status -> new
                  (a Status outside the stages, such as Backlog or Out of Scope, is kept);
                  closed -> done; done but open -> close; with --version only that runner's issues
  orchestrator-lock acquire|update|release|status --version V [--issue N] [--timeout-hours 6]:
                  one AI run per Odoo version on this machine

Global options (before the command): --log-root (default logs), --security-root (default
security), --work-root (default work). Relative roots resolve
against the current working directory.
"""
import argparse
import configparser
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "log-template.md")
SKIP_DIRS = {"node_modules", ".venv", "venv", "__pycache__", ".tox", ".mypy_cache", ".pytest_cache",
             "site-packages", "dist-packages", "filestore", "sessions"}
# project files that tell how a workspace runs Odoo and its tests; reported by find-odoo
HINT_FILES = (".vscode/launch.json", ".vscode/tasks.json", ".vscode/settings.json", "Makefile",
              "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml",
              "Dockerfile", ".devcontainer/devcontainer.json", "pytest.ini", "setup.cfg",
              "tox.ini", "README.md", "README.rst", "CLAUDE.md", "AGENTS.md")


# ----------------------------------------------------------------- helpers
def slug(text, maximum=60):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:maximum].strip("-") or "item"


def write(path, text, append=False):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a" if append else "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def unique(path):
    base, ext = os.path.splitext(path)
    i = 2
    while os.path.exists(path):
        path = f"{base}-{i}{ext}"
        i += 1
    return path


def git(path, *cmd):
    try:
        res = subprocess.run(["git", "-C", path, *cmd], capture_output=True, text=True, encoding="utf-8")
    except OSError:
        sys.exit("git not found on PATH")
    return res.stdout if res.returncode == 0 else None


def norm(path):
    return os.path.normcase(os.path.normpath(os.path.abspath(path)))


def remote_slug(url):
    """'https://github.com/OCA/project.git' or 'git@github.com:OCA/project' -> 'oca/project'."""
    m = re.search(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", url.strip())
    return f"{m.group(1)}/{m.group(2)}".lower() if m else None


_GH_CACHE = {}


def gh_network(slug_, use_gh):
    """Lower-case slugs of the GitHub repository, its parent and its source (fork root)."""
    if not use_gh or not shutil.which("gh"):
        return {slug_}
    if slug_ not in _GH_CACHE:
        try:
            res = subprocess.run(["gh", "api", f"repos/{slug_}", "--jq", "[.full_name, .parent.full_name, .source.full_name]"],
                                 capture_output=True, text=True, encoding="utf-8", timeout=30)
            names = json.loads(res.stdout) if res.returncode == 0 else []
        except (OSError, ValueError, subprocess.SubprocessError):
            names = []
        _GH_CACHE[slug_] = {n.lower() for n in names if n} | {slug_}
    return _GH_CACHE[slug_]


def names_related(a, b):
    """Repository names that may belong to the same fork network: 'crm' and 'module-oca-crm'."""
    a, b = a.lower(), b.lower()
    return a == b or a.endswith("-" + b) or b.endswith("-" + a) or a.endswith("_" + b) or b.endswith("_" + a)


def submodule_paths(path):
    """Initialised submodules of the checkout at path (one level)."""
    out = git(path, "config", "--file", ".gitmodules", "--get-regexp", r"^submodule\..*\.path$") or ""
    found = []
    for line in out.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            sub = os.path.join(path, parts[1].strip())
            if os.path.exists(os.path.join(sub, ".git")):
                found.append(sub)
    return found


def git_dirs(root, depth):
    """Git checkouts and worktrees under root (root included), plus every initialised submodule
    of each, recursively. A checkout's own folders are not walked: its submodules are read from
    .gitmodules instead, which also reaches submodules nested deeper than `depth`."""
    found, seen = [], set()
    stack = [(os.path.abspath(root), 0)]
    while stack:
        path, level = stack.pop()
        key = norm(path)
        if key in seen:
            continue
        seen.add(key)
        if os.path.exists(os.path.join(path, ".git")):
            found.append(path)
            stack.extend((sub, 0) for sub in submodule_paths(path))
            continue
        if level >= depth:
            continue
        try:
            entries = sorted(os.scandir(path), key=lambda e: e.name, reverse=True)
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir(follow_symlinks=False) and entry.name not in SKIP_DIRS and not entry.name.startswith("."):
                stack.append((entry.path, level + 1))
    return found


def workspace_roots(root, extra=None):
    """The starting folder, the checkout it is in, and every superproject above that checkout."""
    roots = []
    if extra and os.path.isdir(extra):
        roots.append(os.path.abspath(extra))
    roots.append(os.path.abspath(root))
    top = (git(root, "rev-parse", "--show-toplevel") or "").strip()
    while top:
        roots.append(os.path.abspath(top))
        top = (git(top, "rev-parse", "--show-superproject-working-tree") or "").strip()
    return roots


def remotes_of(path):
    remotes = {}
    for line in (git(path, "remote", "-v") or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] not in remotes:
            remotes[parts[0]] = remote_slug(parts[1]) or parts[1]
    return remotes


def pick(names):
    """Prefer the conventional remote names when several point to the same repository."""
    return sorted(names, key=lambda n: (n not in ("upstream", "origin", "oca"), n))[0] if names else None


def describe(path, ctx):
    """Checkout info when one of its remotes is ctx['github'] or a repository of its fork network."""
    remotes = remotes_of(path)
    github, related, unverified = ctx["github"], {}, []
    for name, rslug in remotes.items():
        if "/" not in rslug:
            continue
        if rslug == github or rslug in ctx["network"]:
            related[name] = rslug
        elif names_related(rslug.split("/", 1)[1], github.split("/", 1)[1]):
            if not ctx["gh_ok"]:
                # no GitHub lookup possible: accept the name match, but say it is unconfirmed
                related[name] = rslug
                unverified.append(name)
            elif gh_network(rslug, True) & ctx["network"]:
                related[name] = rslug
    if not related:
        return None
    target = pick([n for n, s in related.items() if s == github])
    source = pick([n for n, s in remotes.items() if s == ctx["source"]])
    fork = None
    if ctx["fork"]:
        fork = pick([n for n, s in remotes.items() if s == ctx["fork"]])
    elif ctx["fork_owner"]:
        fork = pick([n for n, s in related.items() if s.split("/", 1)[0] == ctx["fork_owner"]])
    status = git(path, "status", "--porcelain")
    busy = [op for op in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
            if os.path.exists(os.path.join(path, (git(path, "rev-parse", "--git-path", op) or "").strip()))]
    branch = (git(path, "branch", "--show-current") or "").strip() or None
    superproject = (git(path, "rev-parse", "--show-superproject-working-tree") or "").strip() or None
    missing = []
    taken = set(remotes)
    for role, wanted, have in (("target", github, target), ("source", ctx["source"], source),
                               ("fork", ctx["fork"], fork)):
        if wanted and not have and wanted not in {m["slug"] for m in missing}:
            name = "upstream" if "upstream" not in taken else wanted.split("/", 1)[0]
            if role == "fork":
                name = "fork" if "fork" not in taken else wanted.split("/", 1)[0]
            taken.add(name)
            missing.append({"role": role, "name": name, "slug": wanted,
                            "command": f"git -C \"{os.path.normpath(path)}\" remote add {name} https://github.com/{wanted}.git"})
    return {
        "path": os.path.normpath(path),
        "remotes": remotes,
        "unverified_remotes": unverified,
        "target_remote": target,
        "source_remote": source,
        "fork_remote": fork,
        "missing_remotes": missing,
        "branch": branch,
        "head": (git(path, "rev-parse", "--short", "HEAD") or "").strip() or None,
        "detached": branch is None,
        "superproject": os.path.normpath(superproject) if superproject else None,
        "dirty": bool(status and status.strip()) or bool(busy),
        "in_progress": busy,
    }


def ensure_excluded(path):
    """Add path to .git/info/exclude of the repository containing it, unless already ignored.
    Returns a short message, or None when nothing had to be done."""
    target = os.path.abspath(path)
    probe = target
    while not os.path.isdir(probe):
        parent = os.path.dirname(probe)
        if parent == probe:
            return None
        probe = parent
    top = (git(probe, "rev-parse", "--show-toplevel") or "").strip()
    if not top:
        return None
    rel = os.path.relpath(target, top).replace(os.sep, "/")
    if rel.startswith(".."):
        return None
    if rel == ".":
        return None  # the root is the repository itself (e.g. a dedicated automation repo)
    try:
        res = subprocess.run(["git", "-C", top, "check-ignore", "-q", "--no-index", rel + "/"],
                             capture_output=True, text=True)
        if res.returncode == 0:
            return None
    except OSError:
        return None
    exclude = (git(top, "rev-parse", "--git-path", "info/exclude") or "").strip()
    if not exclude:
        return None
    if not os.path.isabs(exclude):
        exclude = os.path.join(top, exclude)
    pattern = f"/{rel}/"
    if os.path.exists(exclude) and pattern in read(exclude).splitlines():
        return None
    write(exclude, f"{pattern}\n", append=True)
    return f"excluded {pattern} in {os.path.normpath(exclude)}"


# ----------------------------------------------------------------- project configuration
CONFIG_NAMES = (".odoo-automation.yml", ".odoo-automation.yaml")
TASKS = ("pr-review", "code-review", "test-review", "module-migration", "commit-porting", "module-improvement")
MODES = ("plan", "draft", "full")
BUILTIN_DEFAULTS = {
    "mode": "plan", "github_org": "OCA", "fork": "", "fork_owner": "", "log_root": "logs",
    "security_root": "security", "work_root": "work",
    "security_min_severity": "medium", "block_full_on_severity": "high", "allow_approve": False,
    "allow_request_changes": False, "runboat_check": True, "merge_bot": True,
}
LEGACY_VERSION_KEYS = ("current_version", "next_version", "previous_version")  # older layout, read into versions
TOP_KEYS = {"config_version", "defaults", "versions", "workspace", "scope", "tracker"}
WORKSPACE_KEYS = {"odoo_bin", "odoo_config", "test_database", "test_args", "commit_rules", "pr_template", "notes"}
ENTRY_KEYS = {"repo", "github", "source_github", "fork", "path", "modules", "odoo_version", "tasks",
              "migration_issue"} | set(BUILTIN_DEFAULTS)


def _strip_comment(line):
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i]
    return line


def _split_flow(text):
    parts, cur, quote = [], "", None
    for ch in text:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            cur += ch
        elif ch == ",":
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return [p.strip() for p in parts]


def _scalar(text):
    t = text.strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "'\"":
        inner = t[1:-1]
        return inner.replace('\\"', '"').replace("\\\\", "\\") if t[0] == '"' else inner.replace("''", "'")
    if t.startswith("[") and t.endswith("]"):
        return [_scalar(p) for p in _split_flow(t[1:-1])]
    if t == "{}":
        return {}
    if t in ("true", "True"):
        return True
    if t in ("false", "False"):
        return False
    if t in ("null", "~", ""):
        return None
    if re.fullmatch(r"-?\d+", t):
        return int(t)
    return t  # everything else stays a string, so 19.0 is "19.0", not a float


_KEY = re.compile(r"^([A-Za-z0-9_.-]+|\"[^\"]*\"|'[^']*'):(?:\s+(.*))?$")


def _block(lines, i, indent):
    if i >= len(lines):
        return None, i
    if lines[i][1] == "-" or lines[i][1].startswith("- "):
        out = []
        while i < len(lines) and lines[i][0] == indent and (lines[i][1] == "-" or lines[i][1].startswith("- ")):
            item = lines[i][1][1:].lstrip()
            if not item:
                if i + 1 < len(lines) and lines[i + 1][0] > indent:
                    value, i = _block(lines, i + 1, lines[i + 1][0])
                else:
                    value, i = None, i + 1
            elif _KEY.match(item):
                lines[i] = (indent + len(lines[i][1]) - len(item), item, lines[i][2])
                value, i = _block(lines, i, lines[i][0])
            else:
                value, i = _scalar(item), i + 1
            out.append(value)
        return out, i
    out = {}
    while i < len(lines) and lines[i][0] == indent:
        m = _KEY.match(lines[i][1])
        if not m:
            raise ValueError(f"line {lines[i][2]}: expected 'key: value', got '{lines[i][1]}'")
        key, rest = _scalar(m.group(1)), m.group(2)
        if rest is not None and rest.strip():
            out[key], i = _scalar(rest), i + 1
        elif i + 1 < len(lines) and lines[i + 1][0] > indent:
            out[key], i = _block(lines, i + 1, lines[i + 1][0])
        elif i + 1 < len(lines) and lines[i + 1][0] == indent and lines[i + 1][1].startswith("-"):
            out[key], i = _block(lines, i + 1, indent)
        else:
            out[key], i = None, i + 1
    if i < len(lines) and lines[i][0] > indent:
        raise ValueError(f"line {lines[i][2]}: unexpected indentation")
    return out, i


def parse_yaml(text):
    """The YAML subset the configuration uses: block maps and lists, flow lists of scalars,
    quoted and plain scalars, comments. No anchors, multi-line strings or flow maps."""
    lines = []
    for no, raw in enumerate(text.splitlines(), 1):
        s = _strip_comment(raw).rstrip()
        if not s.strip():
            continue
        body = s.lstrip(" ")
        if body.startswith("\t"):
            raise ValueError(f"line {no}: tabs are not allowed for indentation")
        lines.append((len(s) - len(body), body, no))
    if not lines:
        return {}
    value, i = _block(lines, 0, lines[0][0])
    if i != len(lines):
        raise ValueError(f"line {lines[i][2]}: unexpected content")
    return value


def find_config(start, explicit=None):
    if explicit:
        return os.path.abspath(explicit) if os.path.isfile(explicit) else sys.exit(f"config not found: {explicit}")
    path = os.path.abspath(start)
    while True:
        for name in CONFIG_NAMES:
            if os.path.isfile(os.path.join(path, name)):
                return os.path.join(path, name)
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent


def config_target(start):
    """Where a new configuration goes: the root of the outermost repository around start."""
    top = (git(start, "rev-parse", "--show-toplevel") or "").strip()
    if not top:
        return os.path.join(os.path.abspath(start), CONFIG_NAMES[0])
    while True:
        sup = (git(top, "rev-parse", "--show-superproject-working-tree") or "").strip()
        if not sup:
            return os.path.join(os.path.normpath(top), CONFIG_NAMES[0])
        top = sup


def working_repo(start, use_gh=True):
    """GitHub repositories the working repository (where the configuration lives) points to:
    candidates for the tracker, one entry per GitHub remote, with visibility when gh can tell."""
    folder = os.path.dirname(find_config(start) or config_target(start))
    found = []
    for name, rslug in remotes_of(folder).items():
        if not re.fullmatch(r"[^/\s:]+/[^/\s:]+", rslug):  # not a github.com remote
            continue
        entry = {"remote": name, "github": rslug}
        if use_gh and shutil.which("gh"):
            out, _ = gh_try(["api", f"repos/{rslug}", "--jq", "{full_name, visibility, has_issues}"])
            if out:
                info = json.loads(out)
                entry.update({"github": info["full_name"], "visibility": info["visibility"],
                              "has_issues": info["has_issues"]})
        found.append(entry)
    found.sort(key=lambda e: (e["remote"] != "origin", e["remote"]))
    return {"path": os.path.normpath(folder), "remotes": found}


def _as_list(value):
    if value is None:
        return None
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def check_config(cfg):
    errors, warnings = [], []
    if not isinstance(cfg, dict):
        return ["the file must be a mapping at the top level"], warnings
    for key in cfg:
        if key not in TOP_KEYS:
            warnings.append(f"unknown top-level key '{key}'")
    defaults = cfg.get("defaults") or {}
    for key in defaults:
        if key not in BUILTIN_DEFAULTS and key not in LEGACY_VERSION_KEYS:
            warnings.append(f"unknown key defaults.{key}")
    for key in (cfg.get("workspace") or {}):
        if key not in WORKSPACE_KEYS:
            warnings.append(f"unknown key workspace.{key}")
    for where, values in [("defaults", defaults)] + [(f"scope[{n}]", e) for n, e in enumerate(cfg.get("scope") or [])
                                                     if isinstance(e, dict)]:
        if "mode" in values and values["mode"] not in MODES:
            errors.append(f"{where}.mode must be one of {', '.join(MODES)}")
        for key in ("security_min_severity", "block_full_on_severity"):
            if key in values and str(values[key]).lower() not in SEVERITY_RANK:
                errors.append(f"{where}.{key} must be one of {', '.join(SEVERITY_RANK)}")
    for name, value in (cfg.get("versions") or {}).items():
        if not re.fullmatch(r"\d+\.0", str(value)):
            errors.append(f"versions.{name} must look like 19.0 (quote it), got '{value}'")
    scope = cfg.get("scope")
    if scope is not None and not isinstance(scope, list):
        errors.append("scope must be a list")
    for n, entry in enumerate(scope or []):
        if not isinstance(entry, dict) or not entry.get("repo"):
            errors.append(f"scope[{n}] needs a repo")
            continue
        for key in entry:
            if key not in ENTRY_KEYS:
                warnings.append(f"unknown key scope[{n}].{key}")
        if "modules" not in entry:
            errors.append(f"scope[{n}] ({entry['repo']}) needs modules (a list, or [\"*\"])")
        for task in _as_list(entry.get("tasks")) or []:
            if task not in TASKS:
                errors.append(f"scope[{n}].tasks: unknown task '{task}' ({', '.join(TASKS)})")
        for version in _as_list(entry.get("odoo_version")) or []:
            if not re.fullmatch(r"\d+\.0", version) and version not in (cfg.get("versions") or {}):
                errors.append(f"scope[{n}].odoo_version: '{version}' must look like 19.0 or be a name under versions")
    tracker = cfg.get("tracker")
    if tracker is not None:
        if not isinstance(tracker, dict) or "/" not in str(tracker.get("github") or ""):
            errors.append("tracker.github must be OWNER/REPO")
        else:
            for key in tracker:
                if key not in TRACKER_KEYS:
                    warnings.append(f"unknown key tracker.{key}")
            for key in (tracker.get("stages") or {}):
                if key not in DEFAULT_STAGES:
                    errors.append(f"tracker.stages.{key}: the stages are {', '.join(DEFAULT_STAGES)} (rename their values, not the keys)")
            if not tracker.get("project"):
                warnings.append("tracker.project is not set: issues are created, but not tracked on a project board")
    for key, value in (cfg.get("workspace") or {}).items():
        if re.search(r"password|token|secret", f"{key}={value}", re.I) and not re.search(r"\$\{?\w+", str(value)):
            warnings.append(f"workspace.{key} seems to hold a secret: reference an environment variable or the Odoo config instead")
    return errors, warnings


def expand(value, entry, github_org):
    if not isinstance(value, str):
        return value
    github = entry.get("github") or f"{github_org}/{entry.get('repo')}"
    return value.replace("{repo}", str(entry.get("repo"))).replace("{github}", github) \
        .replace("{github_repo}", github.split("/", 1)[-1]).replace("{github_owner}", github.split("/", 1)[0])


# ----------------------------------------------------------------- tracker (GitHub issues + project)
DEFAULT_STAGES = {"new": "New", "ai_queue": "AI Queue", "ai_working": "AI Working",
                  "human_review": "Human Review", "waiting": "Waiting", "done": "Done"}
STAGE_STYLE = {
    "new": ("GRAY", "Created by a person or an automation; waits for a human to review, comment and queue it"),
    "ai_queue": ("BLUE", "Approved by a human; the orchestrator starts the topmost item next"),
    "ai_working": ("YELLOW", "An AI run is processing it; at most one item at a time"),
    "human_review": ("ORANGE", "AI finished a step or has questions; a human reviews and decides"),
    "waiting": ("PURPLE", "Waits for feedback on its linked PRs; moved to Human Review when a person (not a bot) asks for action or the PRs are closed"),
    "done": ("GREEN", "No further action; the issue is closed"),
}
TRACKER_KEYS = {"github", "project_owner", "project", "status_field", "stages", "lock_timeout_hours", "security_label",
                "labels", "bots", "port_versions"}
DEFAULT_PORT_VERSIONS = ("17.0", "18.0", "19.0", "20.0")  # versions a merged PR is checked for a port to
TRIAGE_LABEL = "needs-triage"
LINK_PR_LABEL = "todo:link_pr"
DEFERRED_LABEL = "todo:deferred"
LABEL_STYLE = {
    "security": ("B60205", "Security finding (odoo-security-review); private tracker only"),
    TRIAGE_LABEL: ("FBCA04", "No task block or no version yet: the triage runner writes one"),
    LINK_PR_LABEL: ("E99695", "Related to an existing PR: link it in the issue's Development section, then remove this label"),
    DEFERRED_LABEL: ("BFDADC", "Review topics under discussion on a PR: checked once the PR is merged; the orchestrator removes this label"),
    "bug": ("D73A4A", "Something does not work: a [FIX]"),
    "enhancement": ("A2EEEF", "New feature or improvement: an [IMP] or [ADD]"),
    "documentation": ("0075CA", "README or usage documentation: a [DOC]"),
    "tests": ("BFD4F2", "Missing or weak tests"),
    "refactor": ("D4C5F9", "Code change without a behaviour change: a [REF]"),
}
LABEL_PREFIX_STYLE = {
    "version:": ("1D76DB", "Odoo version the change lands on (version= of the task block)"),
    "task:": ("5319E7", "Task skill the task block runs"),
    "repo:": ("C5DEF5", "Repository the task works on"),
    "origin:": ("C2E0C6", "Automation run that found the work"),
    "severity:": ("D93F0B", "Severity the finding was given"),
}
ORIGINS = TASKS + ("security-review", "orchestrator")
TASK_START, TASK_END = "<!-- odoo-automation:task -->", "<!-- /odoo-automation:task -->"
RUN_MARK = "<!-- odoo-automation:run -->"
KEY_RE = re.compile(r"<!-- odoo-automation:key=(\S+) -->")


def gh_try(args, input_text=None):
    if not shutil.which("gh"):
        sys.exit("gh not found on PATH")
    res = subprocess.run(["gh", *args], input=input_text, capture_output=True, text=True, encoding="utf-8")
    return res.stdout if res.returncode == 0 else None, res.stderr.strip()


def gh_run(args, input_text=None):
    out, err = gh_try(args, input_text)
    if out is None:
        hint = "\nthe token needs the project scope: gh auth refresh -s project" if "project" in err and "scope" in err else ""
        sys.exit(f"gh {' '.join(args[:2])} failed: {err}{hint}")
    return out


def graphql(query, **variables):
    data = json.loads(gh_run(["api", "graphql", "--input", "-"], json.dumps({"query": query, "variables": variables})))
    if data.get("errors"):
        sys.exit("GraphQL: " + "; ".join(e.get("message", "?") for e in data["errors"]))
    return data["data"]


def load_tracker(args):
    path = find_config(args.root, getattr(args, "config", None))
    t = {}
    if path:
        try:
            t = (parse_yaml(read(path)) or {}).get("tracker") or {}
        except ValueError as exc:
            sys.exit(f"{path}: {exc}")
    github = getattr(args, "tracker", None) or t.get("github")
    if not github or "/" not in str(github):
        sys.exit("no tracker repository: set tracker.github in .odoo-automation.yml (odoo-config skill) or pass --tracker OWNER/REPO")
    project = getattr(args, "project", None) or t.get("project")
    return {"config": path, "github": str(github), "owner": getattr(args, "owner", None) or t.get("project_owner") or str(github).split("/")[0],
            "project": int(project) if project else None, "status_field": t.get("status_field") or "Status",
            "stages": {**DEFAULT_STAGES, **(t.get("stages") or {})},
            "lock_timeout_hours": float(t.get("lock_timeout_hours") or 6),
            "security_label": str(t.get("security_label") or "security"),
            "labels": t.get("labels") is not False,
            "bots": [str(b).lower() for b in (t.get("bots") or []) if b],
            "port_versions": [str(v) for v in (_as_list(t.get("port_versions")) or DEFAULT_PORT_VERSIONS)],
            "versions": config_versions(path)}


def config_versions(path):
    """Version aliases of the configuration (versions: plus the older defaults.*_version keys)."""
    if not path:
        return {}
    cfg = parse_yaml(read(path)) or {}
    out = {k[: -len("_version")]: str(v) for k, v in (cfg.get("defaults") or {}).items() if k in LEGACY_VERSION_KEYS}
    out.update({k: str(v) for k, v in (cfg.get("versions") or {}).items()})
    return out


def issue_version(body, versions):
    """Odoo version an issue's task block targets: `version=` in its args (or a `version:` line),
    aliases resolved; None for an issue without a task block or without a version."""
    task = parse_task_block(body or "") or {}
    value = task.get("version") or task_args(task).get("version")
    if not value:
        return None
    return versions.get(value, value)


def task_args(task):
    """The key=value tokens of a task block's `args` line, as a dict."""
    text = (task or {}).get("args") or ""
    try:
        tokens = shlex.split(text)
    except ValueError:
        tokens = text.split()
    return dict(tok.split("=", 1) for tok in tokens if "=" in tok)


def task_labels(t, body):
    """Labels an issue gets from its task block (tracker.labels, default on): version:<version>
    (aliases resolved), task:<task> for the skill it runs, repo:<repo>; needs-triage when the
    issue has no task block or its block names no version."""
    if not t["labels"]:
        return []
    task = parse_task_block(body or "")
    if not task:
        return [TRIAGE_LABEL]
    version = issue_version(body, t["versions"])
    labels = [f"version:{version}" if version else TRIAGE_LABEL]
    skill = (task.get("skill") or "").strip()
    name = skill[len("odoo-"):] if skill.startswith("odoo-") else skill
    if name in TASKS:
        labels.append(f"task:{name}")
    repo = task_args(task).get("repo") or task.get("repo")
    if repo:
        labels.append(f"repo:{repo}")
    return labels


PROJECT_Q = """query($owner:String!,$number:Int!,$field:String!){ repositoryOwner(login:$owner){ id
  ... on ProjectV2Owner{ projectV2(number:$number){ id number title url closed items(first:1){ totalCount }
    views(first:20){ nodes{ name layout } }
    field(name:$field){ ... on ProjectV2SingleSelectField{ id name options{ id name color description } } } } } } }"""


def get_project(t, required=True):
    if not t["project"]:
        if required:
            sys.exit("no tracker project number: set tracker.project (odoo-config skill) or pass --project N")
        return None
    data = graphql(PROJECT_Q, owner=t["owner"], number=t["project"], field=t["status_field"])
    project = ((data.get("repositoryOwner") or {}).get("projectV2"))
    if not project and required:
        sys.exit(f"project {t['owner']}#{t['project']} not found or not readable")
    return project


def option_for(project, t, stage):
    name = t["stages"].get(stage)
    if not name:
        sys.exit(f"unknown stage '{stage}' ({', '.join(t['stages'])})")
    field = project.get("field") or {}
    for opt in field.get("options") or []:
        if opt["name"].lower() == str(name).lower():
            return field["id"], opt["id"]
    sys.exit(f"the {t['status_field']} field has no option '{name}': run tracker-setup --stages")


ITEMS_Q = """query($id:ID!,$field:String!,$after:String){ node(id:$id){ ... on ProjectV2{
  items(first:100, after:$after, orderBy:{field:POSITION, direction:ASC}){ pageInfo{ hasNextPage endCursor }
    nodes{ id isArchived fieldValueByName(name:$field){ ... on ProjectV2ItemFieldSingleSelectValue{ name } }
      content{ __typename ... on Issue{ number title url state updatedAt body repository{ nameWithOwner } }
               ... on PullRequest{ number title url state updatedAt repository{ nameWithOwner } }
               ... on DraftIssue{ title } } } } } } }"""


def project_items(project, t):
    names = {str(v).lower(): k for k, v in t["stages"].items()}
    items, after = [], None
    while True:
        page = graphql(ITEMS_Q, id=project["id"], field=t["status_field"], after=after)["node"]["items"]
        for node in page["nodes"]:
            if node["isArchived"]:
                continue
            c = node.get("content") or {}
            status = (node.get("fieldValueByName") or {}).get("name")
            items.append({"item_id": node["id"], "type": c.get("__typename"), "number": c.get("number"),
                          "title": c.get("title"), "url": c.get("url"), "state": c.get("state"),
                          "repo": (c.get("repository") or {}).get("nameWithOwner"), "updated": c.get("updatedAt"),
                          "stage": names.get(str(status).lower()) if status else None, "stage_name": status,
                          "version": issue_version(c.get("body"), t.get("versions") or {}) if c.get("__typename") == "Issue" else None})
        if not page["pageInfo"]["hasNextPage"]:
            return items
        after = page["pageInfo"]["endCursor"]


def ensure_item(project, t, number):
    node_id = gh_run(["api", f"repos/{t['github']}/issues/{number}", "--jq", ".node_id"]).strip()
    data = graphql("mutation($p:ID!,$c:ID!){ addProjectV2ItemById(input:{projectId:$p, contentId:$c}){ item{ id } } }",
                   p=project["id"], c=node_id)
    return data["addProjectV2ItemById"]["item"]["id"]


def set_stage(project, t, item_id, stage):
    field_id, option_id = option_for(project, t, stage)
    graphql("""mutation($p:ID!,$i:ID!,$f:ID!,$o:String!){ updateProjectV2ItemFieldValue(input:{projectId:$p, itemId:$i,
               fieldId:$f, value:{singleSelectOptionId:$o}}){ projectV2Item{ id } } }""",
            p=project["id"], i=item_id, f=field_id, o=option_id)


def parse_task_block(body):
    start, end = body.find(TASK_START), body.find(TASK_END)
    if start < 0 or end < start:
        return None
    inner = re.sub(r"^\s*```[a-z]*\s*$", "", body[start + len(TASK_START):end], flags=re.M)
    task = {}
    for line in inner.splitlines():
        m = re.match(r"^\s*([a-z_]+)\s*:\s*(.*?)\s*$", line)
        if m:
            task[m.group(1)] = m.group(2)
    return task


def render_task_block(task):
    lines = [f"{k}: {v}" for k, v in task.items() if v not in (None, "")]
    return f"{TASK_START}\n```text\n" + "\n".join(lines) + f"\n```\n{TASK_END}"


def issue_number(value):
    m = re.search(r"(\d+)\s*$", str(value))
    if not m:
        sys.exit(f"not an issue number or URL: {value}")
    return int(m.group(1))


def cmd_tracker_check(args):
    t = load_tracker(args)
    result = {"config": t["config"], "tracker": t["github"], "owner": t["owner"], "project": t["project"],
              "stages": t["stages"]}
    auth = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True, encoding="utf-8")
    result["token_has_project_scope"] = "'project'" in (auth.stdout or "") + (auth.stderr or "")
    repo, err = gh_try(["api", f"repos/{t['github']}", "--jq", "{full_name, visibility, has_issues, owner_type: .owner.type}"])
    result["repo"] = json.loads(repo) if repo else None
    if not repo:
        result["repo_error"] = err
    owner, repo_name = t["github"].split("/", 1)
    linked, err = gh_try(["api", "graphql", "--input", "-"], json.dumps({"query": """query($o:String!,$n:String!){
        repository(owner:$o, name:$n){ projectsV2(first:20){ nodes{ number title url closed } } } }""",
                                                                       "variables": {"o": owner, "n": repo_name}}))
    if linked:
        data = json.loads(linked).get("data") or {}
        result["linked_projects"] = (((data.get("repository") or {}).get("projectsV2") or {}).get("nodes")) or []
    else:
        result["linked_projects_error"] = err
    query = """query($l:String!){ repositoryOwner(login:$l){
        ... on ProjectV2Owner{ projectsV2(first:50){ nodes{ number title url closed } } } } }"""
    owned, err = gh_try(["api", "graphql", "--input", "-"], json.dumps({"query": query, "variables": {"l": t["owner"]}}))
    if owned:
        data = (json.loads(owned).get("data") or {}).get("repositoryOwner") or {}
        result["owner_projects"] = [p for p in ((data.get("projectsV2") or {}).get("nodes") or []) if not p.get("closed")]
    else:
        result["owner_projects_error"] = err
    project = None
    if t["project"]:
        out, err = gh_try(["api", "graphql", "--input", "-"], json.dumps(
            {"query": PROJECT_Q, "variables": {"owner": t["owner"], "number": t["project"], "field": t["status_field"]}}))
        project = ((json.loads(out).get("data") or {}).get("repositoryOwner") or {}).get("projectV2") if out else None
        if not project:
            result["project_error"] = err or "project not found or not readable"
    if project:
        options = [o["name"] for o in (project.get("field") or {}).get("options") or []]
        result["project_info"] = {"title": project["title"], "url": project["url"], "closed": project["closed"],
                                  "items": project["items"]["totalCount"], "status_options": options,
                                  "missing_stages": [v for v in t["stages"].values()
                                                     if str(v).lower() not in {o.lower() for o in options}],
                                  "linked": any(p.get("number") == t["project"] for p in result.get("linked_projects", [])),
                                  "views": [v["name"] for v in project["views"]["nodes"]]}
    print(json.dumps(result, indent=2))


def cmd_tracker_setup(args):
    t = load_tracker(args)
    owner, repo_name = t["github"].split("/", 1)
    ids = graphql("query($o:String!,$n:String!,$l:String!){ repository(owner:$o, name:$n){ id } repositoryOwner(login:$l){ id } }",
                  o=owner, n=repo_name, l=t["owner"])
    actions = []
    if args.create_title:
        if t["project"]:
            sys.exit("a project number is already configured; drop --create-title or the project number")
        data = graphql("""mutation($o:ID!,$t:String!,$r:ID!){ createProjectV2(input:{ownerId:$o, title:$t, repositoryId:$r}){
                          projectV2{ number url } } }""", o=ids["repositoryOwner"]["id"], t=args.create_title, r=ids["repository"]["id"])
        t["project"] = data["createProjectV2"]["projectV2"]["number"]
        actions.append(f"created project {data['createProjectV2']['projectV2']['url']} linked to {t['github']}")
    project = get_project(t)
    if args.link and not args.create_title:
        graphql("mutation($p:ID!,$r:ID!){ linkProjectV2ToRepository(input:{projectId:$p, repositoryId:$r}){ repository{ id } } }",
                p=project["id"], r=ids["repository"]["id"])
        actions.append(f"linked project {t['project']} to {t['github']}")
    if args.stages:
        field = project.get("field")
        existing = {o["name"].lower(): o for o in (field or {}).get("options") or []}
        wanted = []
        for key, name in t["stages"].items():
            color, desc = STAGE_STYLE.get(key, ("GRAY", ""))
            opt = existing.get(str(name).lower())
            wanted.append({**({"id": opt["id"]} if opt else {}), "name": str(name),
                           "color": (opt or {}).get("color") or color, "description": (opt or {}).get("description") or desc})
        if project["items"]["totalCount"]:  # keep options that items may use
            names = {w["name"].lower() for w in wanted}
            wanted += [{"id": o["id"], "name": o["name"], "color": o["color"], "description": o.get("description") or ""}
                       for k, o in existing.items() if k not in names]
        if field:
            graphql("mutation($f:ID!,$o:[ProjectV2SingleSelectFieldOptionInput!]){ updateProjectV2Field(input:{fieldId:$f, singleSelectOptions:$o}){ clientMutationId } }",
                    f=field["id"], o=wanted)
        else:
            graphql("""mutation($p:ID!,$n:String!,$o:[ProjectV2SingleSelectFieldOptionInput!]){ createProjectV2Field(input:{projectId:$p,
                       dataType:SINGLE_SELECT, name:$n, singleSelectOptions:$o}){ clientMutationId } }""",
                    p=project["id"], n=t["status_field"], o=wanted)
        actions.append(f"{t['status_field']} options: {', '.join(w['name'] for w in wanted)}")
    if args.view and args.view not in [v["name"] for v in project["views"]["nodes"]]:
        graphql("mutation($p:ID!,$n:String!){ createProjectV2View(input:{projectId:$p, name:$n, layout:BOARD_LAYOUT}){ clientMutationId } }",
                p=project["id"], n=args.view)
        actions.append(f"created board view '{args.view}'")
    print(json.dumps({"project": t["project"], "owner": t["owner"], "url": project["url"], "actions": actions}, indent=2))


def cmd_tracker_list(args):
    t = load_tracker(args)
    project = get_project(t)
    items = project_items(project, t)
    if args.stage:
        items = [i for i in items if i["stage"] in args.stage]
    if args.version:
        wanted = runner_version(t, args.version)
        items = [i for i in items if i["version"] == wanted]
    print(json.dumps({"project": project["url"], "items": items}, indent=2))


def runner_version(t, value):
    """'none' selects issues without a version; aliases resolve through the configuration."""
    return None if str(value).lower() == "none" else t["versions"].get(value, value)


def runner_takes(args, t, issue_version_):
    """Whether a runner (--version, --triage) handles an issue of this version; without --version
    every issue counts. A runner ignores every issue of another version."""
    if getattr(args, "version", None) is None:
        return True
    version = runner_version(t, args.version)
    return issue_version_ == version or (getattr(args, "triage", False) and issue_version_ is None)


def cmd_tracker_next(args):
    """What a runner for one Odoo version may do next: its version's item in AI Working (a run in
    progress or an interrupted one) and the topmost AI Queue item of its version."""
    t = load_tracker(args)
    project = get_project(t)
    version = runner_version(t, args.version)
    items = [i for i in project_items(project, t) if i["type"] == "Issue"]
    mine = [i for i in items if i["version"] == version]
    queue = [i for i in mine if i["stage"] == "ai_queue"]
    working = [i for i in mine if i["stage"] == "ai_working"]
    triage_working = []
    if args.triage and version is not None:
        # unversioned issues are a group of their own: one triage at a time
        triage_working = [i for i in items if i["stage"] == "ai_working" and i["version"] is None]
        if not triage_working:
            queue += [i for i in items if i["stage"] == "ai_queue" and i["version"] is None]
    nxt = None if working else (queue[0] if queue else None)
    print(json.dumps({"version": version, "working": working + triage_working, "next": nxt,
                      "queued": len(queue), "blocked_by_working": bool(working and queue)}, indent=2))


def cmd_tracker_claim(args):
    """Move an AI Queue issue to AI Working for a runner, then re-read the board: when another
    issue of the same version is in AI Working (a second runner was faster), move it back."""
    t = load_tracker(args)
    project = get_project(t)
    n = issue_number(args.issue)
    items = [i for i in project_items(project, t) if i["type"] == "Issue"]
    item = next((i for i in items if i["number"] == n), None)
    if item and not runner_takes(args, t, item["version"]):
        print(json.dumps({"claimed": False, "ignored": True,
                          "reason": f"issue #{n} is for version {item['version'] or 'none (triage)'}, "
                                    f"not {runner_version(t, args.version)}: ignored by this runner"}, indent=2))
        sys.exit(3)
    if not item or item["stage"] != "ai_queue":
        print(json.dumps({"claimed": False, "reason": f"issue #{n} is not in AI Queue"}, indent=2))
        sys.exit(3)
    set_stage(project, t, item["item_id"], "ai_working")
    others = [i for i in project_items(project, t)
              if i["type"] == "Issue" and i["stage"] == "ai_working" and i["number"] != n and i["version"] == item["version"]]
    if others:
        set_stage(project, t, item["item_id"], "ai_queue")
        print(json.dumps({"claimed": False, "reason": f"version {item['version']} already has #{others[0]['number']} in AI Working"}, indent=2))
        sys.exit(3)
    print(json.dumps({"claimed": True, "number": n, "version": item["version"]}, indent=2))


def cmd_tracker_issue(args):
    t = load_tracker(args)
    n = issue_number(args.issue)
    data = json.loads(gh_run(["issue", "view", str(n), "--repo", t["github"], "--json",
                              "number,title,body,state,url,comments,updatedAt,labels"]))
    data["labels"] = [l["name"] for l in data.get("labels") or []]
    comments = data.pop("comments") or []
    last_run = max((i for i, c in enumerate(comments) if RUN_MARK in (c.get("body") or "")), default=None)
    since = comments[last_run + 1:] if last_run is not None else comments
    data["task"] = parse_task_block(data.get("body") or "")
    key = KEY_RE.search(data.get("body") or "")
    data["key"] = key.group(1) if key else None
    data["last_run"] = comments[last_run] if last_run is not None else None
    data["runs"] = sum(1 for c in comments if RUN_MARK in (c.get("body") or ""))
    data["prs"] = linked_prs(comments)
    # review topics deferred until their PR is merged and not checked yet (tracker-defer)
    data["deferred"] = deferred_topics(comments)[0]
    # human feedback: the comments of people since the last run; the automation's own comments
    # (PR links, watch notes) are not instructions
    data["feedback"] = [{"author": (c.get("author") or {}).get("login"), "created": c.get("createdAt"), "body": c.get("body"),
                         "url": c.get("url")} for c in since
                        if not any(mark in (c.get("body") or "") for mark in AUTOMATION_MARKS)]
    # feedback on the linked PRs that moved the issue out of Waiting: links to read on the PR
    data["pr_feedback"] = [f for c in since for m in WATCH_DATA_RE.finditer(c.get("body") or "")
                           for f in json.loads(m.group(1))]
    if t["project"]:
        project = get_project(t)
        data["stage"] = next((i["stage"] for i in project_items(project, t) if i["number"] == n and i["type"] == "Issue"), None)
    print(json.dumps(data, indent=2))


def tracker_visibility(t):
    out, err = gh_try(["api", f"repos/{t['github']}", "--jq", ".visibility"])
    if out is None:
        sys.exit(f"tracker repository {t['github']} not readable: {err}")
    return out.strip().lower()


def label_style(t, name):
    key = name.lower()
    if key == str(t.get("security_label")).lower():
        return LABEL_STYLE["security"]
    if key in LABEL_STYLE:
        return LABEL_STYLE[key]
    return next((style for prefix, style in LABEL_PREFIX_STYLE.items() if key.startswith(prefix)),
                ("EDEDED", "odoo-oca-automation"))


def ensure_labels(t, names):
    """The tracker repository's labels for `names`: an existing label is reused under its own
    spelling (case ignored), a missing one is created. Returns (labels, created)."""
    existing = {l["name"].lower(): l["name"] for l in
                json.loads(gh_run(["label", "list", "--repo", t["github"], "--limit", "1000", "--json", "name"]))}
    labels, created = [], []
    for name in names:
        name = str(name or "").strip()
        if not name:
            continue
        if name.lower() not in existing:
            color, desc = label_style(t, name)
            gh_run(["label", "create", name, "--repo", t["github"], "--color", color, "--description", desc])
            existing[name.lower()] = name
            created.append(name)
        name = existing[name.lower()]
        if name not in labels:
            labels.append(name)
    return labels, created


def cmd_tracker_create(args):
    t = load_tracker(args)
    if args.require_private or args.security:
        visibility = tracker_visibility(t)
        if visibility not in ("private", "internal"):
            print(json.dumps({"created": False, "refused": f"tracker {t['github']} is {visibility}: not for this content"}, indent=2))
            sys.exit(4)
    body = read(args.body_file) if args.body_file else (args.body or "")
    pr = pr_url(args.pr) if args.pr else None
    if args.origin in REVIEW_ORIGINS and not pr:
        sys.exit(f"an issue found by {args.origin} links the reviewed PR: pass --pr <url or OWNER/REPO#N>")
    if pr:
        body = link_pr_in_body(body, pr)
    if args.key:
        out = gh_run(["issue", "list", "--repo", t["github"], "--state", "open", "--limit", "1000",
                      "--json", "number,url,body"])
        for issue in json.loads(out):
            m = KEY_RE.search(issue.get("body") or "")
            if m and m.group(1) == args.key:
                result = {"created": False, "number": issue["number"], "url": issue["url"]}
                if pr:
                    # already tracked: link this PR too, once (a new occurrence of the same finding)
                    comments = json.loads(gh_run(["issue", "view", str(issue["number"]), "--repo", t["github"],
                                                  "--json", "comments"]))["comments"]
                    known = (issue.get("body") or "") + "".join(c.get("body") or "" for c in comments)
                    if pr not in known:
                        gh_run(["issue", "comment", str(issue["number"]), "--repo", t["github"], "--body-file", "-"],
                               f"Also found in pull request {pr}.")
                        result["pr_linked"] = pr
                    else:
                        result["pr_already_linked"] = pr
                print(json.dumps(result, indent=2))
                return
        if f"odoo-automation:key={args.key}" not in body:
            body = body.rstrip() + f"\n\n<!-- odoo-automation:key={args.key} -->\n"
    wanted = task_labels(t, body) + list(args.label or [])
    if args.origin:
        wanted.append(f"origin:{args.origin}")
    if args.severity:
        wanted.append(f"severity:{args.severity.strip().lower()}")
    if args.security:
        wanted.append(t["security_label"])
    if pr or task_pr_urls(body):
        wanted.append(LINK_PR_LABEL)  # related to an existing PR: a human links it in Development
    labels, created_labels = ensure_labels(t, wanted)
    label_args = [arg for name in labels for arg in ("--label", name)]
    url = gh_run(["issue", "create", "--repo", t["github"], "--title", args.title, "--body-file", "-", *label_args],
                 body).strip().splitlines()[-1]
    number = issue_number(url)
    result = {"created": True, "number": number, "url": url}
    if pr:
        result["pr"] = pr
    if labels:
        result["labels"] = labels
    if created_labels:
        result["labels_created"] = created_labels
    if t["project"]:
        project = get_project(t)
        set_stage(project, t, ensure_item(project, t, number), args.stage)
        result["stage"] = args.stage
    print(json.dumps(result, indent=2))


def cmd_tracker_move(args):
    t = load_tracker(args)
    project = get_project(t)
    n = issue_number(args.issue)
    set_stage(project, t, ensure_item(project, t, n), args.stage)
    state = gh_run(["issue", "view", str(n), "--repo", t["github"], "--json", "state", "--jq", ".state"]).strip()
    if args.stage == "done" and state == "OPEN":
        gh_run(["issue", "close", str(n), "--repo", t["github"]])
    elif args.stage != "done" and state == "CLOSED":
        gh_run(["issue", "reopen", str(n), "--repo", t["github"]])
    print(json.dumps({"number": n, "stage": args.stage}, indent=2))


def cmd_tracker_set_task(args):
    t = load_tracker(args)
    n = issue_number(args.issue)
    issue = json.loads(gh_run(["issue", "view", str(n), "--repo", t["github"], "--json", "body,labels"]))
    body = old_body = issue["body"] or ""
    task = parse_task_block(body) or {}
    for pair in args.set or []:
        key, _, value = pair.partition("=")
        task[key.strip()] = value.strip()
    block = render_task_block(task)
    start, end = body.find(TASK_START), body.find(TASK_END)
    body = body[:start] + block + body[end + len(TASK_END):] if start >= 0 and end > start else block + "\n\n" + body
    edit = ["issue", "edit", str(n), "--repo", t["github"], "--body-file", "-"]
    result = {"number": n, "task": task}
    if t["labels"]:
        # keep the task-block labels in step with the block: drop those the old block gave and the
        # new one does not, add the new ones; labels set by hand are left alone
        current = {l["name"].lower(): l["name"] for l in issue.get("labels") or []}
        new_labels = task_labels(t, body)
        keep = {l.lower() for l in new_labels}
        remove = [current[l.lower()] for l in task_labels(t, old_body) if l.lower() not in keep and l.lower() in current]
        add, created = ensure_labels(t, [l for l in new_labels if l.lower() not in current])
        edit += [arg for name in add for arg in ("--add-label", name)]
        edit += [arg for name in remove for arg in ("--remove-label", name)]
        result.update({k: v for k, v in (("labels_added", add), ("labels_removed", remove),
                                          ("labels_created", created)) if v})
    current_names = {l["name"].lower() for l in issue.get("labels") or []}
    if set(task_pr_urls(body)) - set(task_pr_urls(old_body)) and LINK_PR_LABEL not in current_names:
        # the new block names a PR the old one did not: a human links it (a label removed by hand
        # for a PR already named stays removed)
        names, created = ensure_labels(t, [LINK_PR_LABEL])
        edit += ["--add-label", names[0]]
        result["labels_added"] = result.get("labels_added", []) + names
        if created:
            result["labels_created"] = result.get("labels_created", []) + created
    gh_run(edit, body)
    print(json.dumps(result, indent=2))


def cmd_tracker_comment(args):
    t = load_tracker(args)
    body = read(args.body_file) if args.body_file else args.body
    if not body:
        sys.exit("provide --body or --body-file")
    if args.run and RUN_MARK not in body:
        body = RUN_MARK + "\n" + body
    url = gh_run(["issue", "comment", str(issue_number(args.issue)), "--repo", t["github"], "--body-file", "-"], body).strip()
    print(url)


PR_MARK_RE = re.compile(r"<!-- odoo-automation:pr=(\S+) -->")
PR_URL_RE = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)/?$")
PR_REF_RE = re.compile(r"^([\w.-]+)/([\w.-]+)#(\d+)$")


REVIEW_ORIGINS = ("pr-review", "code-review", "test-review")


def pr_url(value, strict=True):
    """A pull request as its full URL, from a URL or OWNER/REPO#N (None when not strict and invalid)."""
    m = PR_URL_RE.match(str(value).strip()) or PR_REF_RE.match(str(value).strip())
    if not m:
        if not strict:
            return None
        sys.exit(f"not a pull request URL or OWNER/REPO#N: {value}")
    return f"https://github.com/{m.group(1)}/{m.group(2)}/pull/{m.group(3)}"


def task_pr_urls(body, related=True):
    """PRs an issue's task block names: `pr=` (in `github=`, default OCA/<repo>) and, with
    `related`, `related_pr=`."""
    args = task_args(parse_task_block(body or "") or {})
    urls = []
    number = str(args.get("pr") or "").lstrip("#")
    github = args.get("github") or (f"OCA/{args['repo']}" if args.get("repo") else None)
    if number.isdigit() and github:
        urls.append(f"https://github.com/{github}/pull/{number}")
    if related and args.get("related_pr"):
        urls.append(pr_url(args["related_pr"], strict=False))
    return [u for u in dict.fromkeys(urls) if u]


def link_pr_in_body(body, url):
    """Make an issue body link the existing PR it was found in: `related_pr=` in the task block's
    args (the follow-up run references it) and the URL in the text (GitHub shows the issue on the
    PR's timeline to tracker readers only)."""
    task = parse_task_block(body)
    if task is not None and "related_pr" not in task_args(task):
        owner, repo, _, number = url.split("/")[-4:]
        task["args"] = (task.get("args", "") + f" related_pr={owner}/{repo}#{number}").strip()
        start, end = body.find(TASK_START), body.find(TASK_END)
        body = body[:start] + render_task_block(task) + body[end + len(TASK_END):]
    if url not in body:
        body = body.rstrip() + f"\n\nFound in pull request: {url}\n"
    return body


def linked_prs(comments):
    return list(dict.fromkeys(m.group(1) for c in comments or [] for m in PR_MARK_RE.finditer(c.get("body") or "")))


def cmd_tracker_link(args):
    """Link a pull request with the tracker issue it was made for, from the issue side: one
    comment per PR with its URL (GitHub then shows the cross-reference on the PR to everyone who
    can read the tracker, and nobody else). Nothing is written into the PR."""
    t = load_tracker(args)
    n = issue_number(args.issue)
    url = pr_url(args.pr)
    issue = json.loads(gh_run(["issue", "view", str(n), "--repo", t["github"], "--json", "comments,labels"]))
    if url in linked_prs(issue["comments"]):
        print(json.dumps({"linked": False, "already_linked": True, "issue": n, "pr": url}, indent=2))
        return
    body = f"<!-- odoo-automation:pr={url} -->\nPull request: {url}" + (f"\n\n{args.note}" if args.note else "")
    comment = gh_run(["issue", "comment", str(n), "--repo", t["github"], "--body-file", "-"], body).strip()
    result = {"linked": True, "issue": n, "pr": url, "comment": comment}
    if LINK_PR_LABEL not in {l["name"].lower() for l in issue.get("labels") or []}:
        names, _ = ensure_labels(t, [LINK_PR_LABEL])
        gh_run(["issue", "edit", str(n), "--repo", t["github"], "--add-label", names[0]])
        result["label_added"] = names[0]
    print(json.dumps(result, indent=2))


WATCH_MARK = "<!-- odoo-automation:watch -->"
WATCH_DATA_RE = re.compile(r"<!-- odoo-automation:watch-data=(.*?) -->")
BOT_LOGINS = {"oca-git-bot", "oca-clabot", "oca-travis", "oca-ci", "codecov", "codecov-commenter", "github-actions",
              "dependabot", "renovate", "weblate", "pre-commit-ci", "sonarcloud", "coveralls"}
PORT_MARK_RE = re.compile(r"<!-- odoo-automation:port-check=(\S+) -->")
DEFER_MARK = "<!-- odoo-automation:deferred -->"
DEFER_DATA_RE = re.compile(r"<!-- odoo-automation:deferred-data=(.*?) -->")
DEFER_DONE_RE = re.compile(r"<!-- odoo-automation:deferred-done=(\S+) -->")
DEFER_FIELDS = ("key", "title", "pr", "summary", "discussion", "version", "module", "repo", "github", "origin",
                "severity", "label")
DEFER_OUTCOMES = ("solved", "issue", "closed", "dropped")
AUTOMATION_MARKS = (RUN_MARK, WATCH_MARK, DEFER_MARK, "<!-- odoo-automation:pr=", "<!-- odoo-automation:port-check=")
# feedback that asks for nothing: approvals, thanks, "tested on runboat", emoji; with @mentions,
# links, quotes and punctuation removed, every word must be one of these
POSITIVE_WORDS = {"lgtm", "+1", "thanks", "thank", "you", "thx", "ty", "approved", "approve", "approving", "looks",
                  "look", "good", "great", "nice", "perfect", "fine", "ok", "okay", "to", "me", "code", "functional",
                  "review", "reviewed", "tested", "works", "working", "on", "runboat", "and", "all", "job", "awesome",
                  "cool", "merci", "danke", "gracias", "grazie", "obrigado"}
OCABOT_LINE_RE = re.compile(r"^\s*/ocabot\b.*$", re.M | re.I)


def text_class(body):
    """positive (asks for nothing), command (only /ocabot commands, maybe with positive words),
    or judge (anything else: the orchestrator reads it and decides)."""
    text = re.sub(r"<!--.*?-->", " ", body or "", flags=re.S)
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith(">"))
    rest = OCABOT_LINE_RE.sub(" ", text)
    command = rest != text
    rest = re.sub(r"https?://\S+|@[\w-]+|:[a-z0-9_+-]+:", " ", rest.lower())
    words = re.sub(r"[^\w\s+]", " ", rest).split()
    if all(w in POSITIVE_WORDS for w in words) and len(words) <= 12:
        return "command" if command else "positive"
    return "judge"


def feedback_class(kind, state, body):
    """How a piece of PR feedback counts for a Waiting issue: action (moves it to Human Review),
    judge (the orchestrator decides from the text), positive or command (no action: it keeps
    waiting), or None (not feedback: dismissed reviews, the empty review that only carries
    inline comments, which are counted one by one)."""
    if kind == "review":
        if state in ("DISMISSED", "PENDING"):
            return None
        if state == "CHANGES_REQUESTED":
            return "action"
        if not (body or "").strip():
            return "positive" if state == "APPROVED" else None
    elif not (body or "").strip():
        return None
    cls = text_class(body)
    # an inline comment on the code that is not plain praise is a remark to address or a question to answer
    return "action" if kind == "review comment" and cls == "judge" else cls


def is_bot(user, extra=(), me=None):
    login = ((user or {}).get("login") or "").lower()
    return ((user or {}).get("type") == "Bot" or login.endswith("[bot]") or login in BOT_LOGINS
            or login in extra or (me is not None and login == me))


def gh_items(path):
    """All items of a paginated GitHub REST list, one JSON object per line."""
    out = gh_run(["api", "--paginate", path, "--jq", ".[]"])
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def gh_login():
    """Login of the account gh runs as (lower case): the automation's own account, and the
    author of "my" pull requests."""
    return (gh_try(["api", "user", "--jq", ".login"])[0] or "").strip().lower() or None


def pr_info(url, me=None):
    """A PR's state (`open`, `closed`, `merged` or `unreadable`), author, base, merge time and
    merge commit."""
    owner, repo, _, number = url.split("/")[-4:]
    out, _ = gh_try(["api", f"repos/{owner}/{repo}/pulls/{number}"])
    if out is None:
        return {"state": "unreadable"}
    pr = json.loads(out)
    author = ((pr.get("user") or {}).get("login") or "").lower()
    return {"state": "merged" if pr.get("merged") else pr.get("state"), "author": author,
            "mine": bool(me) and author == me, "base": (pr.get("base") or {}).get("ref"),
            "merged_at": pr.get("merged_at"), "merge_commit": pr.get("merge_commit_sha") if pr.get("merged") else None}


def pr_feedback(url, since, bots, me):
    """Feedback of people (not bots, not the automation's own account) on a PR after `since`:
    conversation comments, submitted reviews and review comments, each with its `class`
    (feedback_class). Returns (feedback, info) with the PR's state, author, base and merge time.
    The text of `judge` items is in `body`, for the orchestrator to read; it is never written
    to the tracker."""
    owner, repo, _, number = url.split("/")[-4:]
    base = f"repos/{owner}/{repo}"
    info = pr_info(url, me)
    if info["state"] == "unreadable":
        return [], info
    found = []
    sources = (("comment", f"{base}/issues/{number}/comments?since={since}", "created_at"),
               ("review", f"{base}/pulls/{number}/reviews", "submitted_at"),
               ("review comment", f"{base}/pulls/{number}/comments?since={since}", "created_at"))
    for kind, path, stamp in sources:
        for item in gh_items(path):
            when = item.get(stamp)
            if not when or when <= since or is_bot(item.get("user"), bots, me):
                continue
            cls = feedback_class(kind, item.get("state"), item.get("body"))
            if cls is None:
                continue
            entry = {"pr": url, "kind": kind + (f" ({item['state'].lower()})" if kind == "review" else ""),
                     "author": item["user"]["login"], "at": when, "url": item.get("html_url"), "class": cls}
            if cls == "judge":
                entry["body"] = (item.get("body") or "")[:3000]
            found.append(entry)
    return sorted(found, key=lambda f: f["at"]), info


def feedback_line(f):
    return f"- {f['kind']} by {f['author']} on {f['pr']} at {f['at']}: {f['url']}"


def cmd_tracker_watch(args):
    """For a runner: check its issues in Waiting. Feedback of a person (not a bot) on its linked
    PRs (tracker-link, and the `pr=` of its task block) since the last run report or check is
    classified: a request for changes, an inline remark or a decided `judge` item moves the issue
    to Human Review with a comment that lists the feedback as links; an approval, thanks or an
    /ocabot command does not (a note keeps the issue waiting); any other text is `judge`: the
    issue stays untouched until the orchestrator decides with --issue N --decide move|wait. An
    issue whose PRs are all merged or closed, or that has none, moves to Human Review too; its
    merged PRs authored by this account are listed in `port_check`."""
    if args.decide and not args.issue:
        sys.exit("--decide needs --issue")
    t = load_tracker(args)
    project = get_project(t)
    me = gh_login()
    only = issue_number(args.issue) if args.issue else None
    checked = []
    for item in project_items(project, t):
        if item["type"] != "Issue" or item["stage"] != "waiting" or not runner_takes(args, t, item["version"]):
            continue
        if only is not None and item["number"] != only:
            continue
        issue = json.loads(gh_run(["issue", "view", str(item["number"]), "--repo", t["github"], "--json",
                                   "body,comments,createdAt"]))
        comments = issue.get("comments") or []
        marks = [c for c in comments if RUN_MARK in (c.get("body") or "") or WATCH_MARK in (c.get("body") or "")]
        since = (marks[-1] if marks else issue)["createdAt"]
        prs = list(dict.fromkeys(linked_prs(comments) + task_pr_urls(issue.get("body"), related=False)))
        port_checked = {m.group(1) for c in comments for m in PORT_MARK_RE.finditer(c.get("body") or "")}
        feedback, infos = [], {}
        for url in prs:
            found, infos[url] = pr_feedback(url, since, t["bots"], me)
            feedback += found
        if args.decide:
            for f in feedback:
                if f["class"] == "judge":
                    f["class"] = "action" if args.decide == "move" else "no_action"
                    f.pop("body", None)
        act = [f for f in feedback if f["class"] == "action"]
        judge = [f for f in feedback if f["class"] == "judge"]
        quiet = [f for f in feedback if f["class"] in ("positive", "command", "no_action")]
        closed = bool(prs) and all(i["state"] in ("merged", "closed", "unreadable") for i in infos.values())
        port = [u for u, i in infos.items() if i["state"] == "merged" and i.get("mine") and u not in port_checked]
        entry = {"number": item["number"], "title": item["title"], "since": since, "prs": infos,
                 "feedback": [{k: v for k, v in f.items() if k != "body"} for f in act + quiet], "judge": judge,
                 "port_check": port}
        decided = f"\n\nOrchestrator: {args.note}" if args.decide and args.note else ""
        parts, stage, data = [], None, None
        if act or closed or not prs:
            # moved anyway: undecided text goes to the human as well, no decision needed
            other = [{k: v for k, v in f.items() if k != "body"} for f in judge]
            stage, data, entry["judge"] = "human_review", sorted(act + other, key=lambda f: f["at"]), []
            entry["feedback"] = data + quiet
            entry["action"] = "feedback" if act else "human_review"
            if act:
                parts.append("New feedback on the linked pull requests that needs action: moved to Human Review. Read "
                             "it, adjust the task block if needed and move the issue to AI Queue for the next step.\n\n"
                             + "\n".join(feedback_line(f) for f in act))
            if other:
                parts.append("Other feedback on the linked pull requests, to read:\n\n"
                             + "\n".join(feedback_line(f) for f in other))
            if not prs:
                parts.append("Waiting, but no pull request is linked: back to Human Review.")
            elif closed:
                parts.append("No linked pull request is open any more: back to Human Review.\n\n"
                             + "\n".join(f"- {url}: {i['state']}" for url, i in infos.items()))
            if port:
                parts.append("Merged pull requests of the automation's account: the orchestrator checks whether they "
                             "need a port to " + ", ".join(t["port_versions"]) + ".\n\n" + "\n".join(f"- {u}" for u in port))
        else:   # stays in Waiting: a merged PR is checked once the issue moves
            entry["port_check"] = []
            # judge: nothing written, the orchestrator reads the text and decides
            entry["action"] = "judge" if judge else "keep" if quiet else "wait"
        if quiet and entry["action"] in ("keep", "feedback", "human_review"):
            parts.append(("Feedback that needs no action (approval, thanks or an /ocabot command)"
                          + (": still waiting." if entry["action"] == "keep" else ".")) + "\n\n"
                         + "\n".join(feedback_line(f) for f in quiet))
        if parts and not args.dry_run:
            body = WATCH_MARK + "\n"
            if data:
                body += "<!-- odoo-automation:watch-data=" + \
                        json.dumps(data, separators=(",", ":")).replace("--", "\\u002d\\u002d") + " -->\n"
            gh_run(["issue", "comment", str(item["number"]), "--repo", t["github"], "--body-file", "-"],
                   body + "\n\n".join(parts) + decided)
            if stage:
                set_stage(project, t, item["item_id"], stage)
        checked.append(entry)
    if only is not None and not checked:
        sys.exit(f"issue #{only} is not in Waiting, or not of this runner's version")
    print(json.dumps({"version": runner_version(t, args.version) if args.version else None, "dry_run": args.dry_run,
                      "port_versions": t["port_versions"], "checked": checked}, indent=2))


# ----------------------------------------------------------------- review topics deferred until merge
def deferred_topics(comments):
    """Review topics recorded with tracker-defer on an issue: (pending, done keys). A topic is
    pending until a deferred-done marker records its outcome."""
    topics, done = {}, set()
    for c in comments or []:
        body = c.get("body") or ""
        for m in DEFER_DATA_RE.finditer(body):
            try:
                items = json.loads(m.group(1))
            except ValueError:
                continue
            for topic in items if isinstance(items, list) else []:
                if isinstance(topic, dict) and topic.get("key"):
                    topics.setdefault(topic["key"], topic)
        done |= {m.group(1) for m in DEFER_DONE_RE.finditer(body)}
    return [topic for key, topic in topics.items() if key not in done], done


def marker_json(data):
    """JSON for an HTML comment marker: `--` (which could end the comment) escaped."""
    return json.dumps(data, separators=(",", ":")).replace("--", "\\u002d\\u002d")


def topic_line(topic):
    extra = ", ".join(x for x in (topic.get("severity"), topic.get("origin")) if x)
    line = f"- {topic['title']}" + (f" ({extra})" if extra else "")
    if topic.get("summary"):
        line += f": {topic['summary']}"
    if topic.get("discussion"):
        line += f" (discussed at {topic['discussion']})"
    return line


def topic_done_line(topic, outcome, ref=None, note=None):
    text = {"solved": "solved by the merged pull request",
            "issue": "not solved by the pull request: tracked as",
            "closed": "the pull request was closed without merge: no issue created",
            "dropped": "no longer needs work: no issue created"}[outcome]
    return f"- {topic['title']}: {text}" + (f" {ref}" if ref else "") + (f". {note}" if note else "")


def topic_comment(t, n, marks, intro, lines):
    body = DEFER_MARK + "\n" + "".join(marks) + intro + "\n\n" + "\n".join(lines)
    return gh_run(["issue", "comment", str(n), "--repo", t["github"], "--body-file", "-"], body).strip()


def label_name(issue, wanted):
    """The issue's label spelled `wanted` (any case), or None."""
    return next((l["name"] for l in issue.get("labels") or [] if l["name"].lower() == wanted), None)


def cmd_tracker_defer(args):
    """Review topics already under discussion on a PR do not become issues at once: the review
    records them on its own tracker issue (--topics-file, a JSON array of topics) and the issue
    is labelled todo:deferred. Once the PR is merged, tracker-deferred hands them to the
    orchestrator, which checks each and records the outcome here (--done-file, a JSON array of
    {key, outcome: solved|issue|closed|dropped, ref, note}); the label goes when no topic is
    left. A topic key already recorded on the issue is skipped."""
    if bool(args.topics_file) == bool(args.done_file):
        sys.exit("give --topics-file or --done-file")
    try:
        entries = json.loads(read(args.topics_file or args.done_file))
    except ValueError as exc:
        sys.exit(f"not JSON: {exc}")
    if not isinstance(entries, list) or not all(isinstance(e, dict) and str(e.get("key") or "").strip() for e in entries):
        sys.exit("the file holds a JSON array of objects, each with a key")
    t = load_tracker(args)
    n = issue_number(args.issue)
    issue = json.loads(gh_run(["issue", "view", str(n), "--repo", t["github"], "--json", "comments,labels"]))
    pending, done = deferred_topics(issue.get("comments"))
    by_key = {topic["key"]: topic for topic in pending}
    label = label_name(issue, DEFERRED_LABEL)
    result = {"issue": n}
    if args.topics_file:
        new, skipped = [], []
        for e in entries:
            key = str(e["key"]).strip()
            if re.search(r"\s", key) or not e.get("title") or not e.get("pr"):
                sys.exit(f"topic {key!r}: needs a key without spaces, a title and the pr")
            if e.get("origin") and e["origin"] not in REVIEW_ORIGINS:
                sys.exit(f"topic {key!r}: origin is one of {', '.join(REVIEW_ORIGINS)}")
            if key in by_key or key in done or key in {x["key"] for x in new}:
                skipped.append(key)
                continue
            topic = {k: str(e[k]).strip() for k in DEFER_FIELDS if e.get(k)}
            topic["key"], topic["pr"] = key, pr_url(topic["pr"])
            new.append(topic)
        result.update(deferred=[x["key"] for x in new], skipped=skipped)
        if new:
            prs = ", ".join(dict.fromkeys(x["pr"] for x in new))
            result["comment"] = topic_comment(
                t, n, [f"<!-- odoo-automation:deferred-data={marker_json(new)} -->\n"],
                f"Topics already under discussion on {prs}: no issues for them yet. Once the pull request is "
                "merged, the orchestrator checks each topic against the merged code and creates an issue for "
                "every topic it did not solve.", [topic_line(x) for x in new])
            if not label:
                names, _ = ensure_labels(t, [DEFERRED_LABEL])
                gh_run(["issue", "edit", str(n), "--repo", t["github"], "--add-label", names[0]])
                result["label_added"] = names[0]
    else:
        marks, lines, recorded, unknown = [], [], [], []
        for e in entries:
            key = str(e["key"]).strip()
            topic = by_key.pop(key, None)
            if topic is None:
                unknown.append(key)
                continue
            outcome = e.get("outcome")
            if outcome not in DEFER_OUTCOMES:
                sys.exit(f"topic {key!r}: outcome is one of {', '.join(DEFER_OUTCOMES)}")
            if outcome == "issue" and not e.get("ref"):
                sys.exit(f"topic {key!r}: outcome issue needs the ref of the issue created")
            marks.append(f"<!-- odoo-automation:deferred-done={key} -->\n")
            lines.append(topic_done_line(topic, outcome, e.get("ref"), e.get("note")))
            recorded.append(key)
        result.update(recorded=recorded, unknown=unknown, pending=list(by_key))
        if recorded:
            result["comment"] = topic_comment(t, n, marks, "Deferred review topics checked after the merge:", lines)
        if not by_key and label:
            gh_run(["issue", "edit", str(n), "--repo", t["github"], "--remove-label", label])
            result["label_removed"] = label
    print(json.dumps(result, indent=2))


def cmd_tracker_deferred(args):
    """For a runner: the tracker issues labelled todo:deferred of its version, open or closed and
    in any stage except a parked one (Backlog, Out of Scope), with their pending review topics by
    the state of the topic's PR. `check`: the PR is merged; the orchestrator decides whether it
    solved the topic and records the outcome with tracker-defer --done-file. `closed`: the PR was
    closed without merge; recorded here at once (no issue; the comment lists the topics for a
    human). `waiting`: the PR is still open (or unreadable). The label goes when nothing is
    pending."""
    t = load_tracker(args)
    project = get_project(t, required=False)
    items = {i["number"]: i for i in project_items(project, t) if i["type"] == "Issue"} if project else {}
    issues = json.loads(gh_run(["issue", "list", "--repo", t["github"], "--state", "all", "--limit", "1000",
                                "--label", DEFERRED_LABEL, "--json", "number,title,body,comments,labels,state"]))
    states, out, parked = {}, [], []
    for issue in issues:
        version = issue_version(issue.get("body"), t["versions"])
        if not runner_takes(args, t, version):
            continue
        item = items.get(issue["number"])
        if item and item["stage"] is None and item["stage_name"]:
            parked.append({"number": issue["number"], "status": item["stage_name"]})
            continue
        pending, _ = deferred_topics(issue.get("comments"))
        groups = {"check": [], "closed": [], "waiting": []}
        for topic in pending:
            if topic["pr"] not in states:
                states[topic["pr"]] = pr_info(topic["pr"])
            info = states[topic["pr"]]
            group = "check" if info["state"] == "merged" else "closed" if info["state"] == "closed" else "waiting"
            groups[group].append(dict(topic, pr_state=info["state"], merged_at=info.get("merged_at"),
                                      merge_commit=info.get("merge_commit"), base=info.get("base")))
        entry = {"number": issue["number"], "title": issue["title"], "state": issue["state"],
                 "stage": item["stage"] if item else None, "version": version, "check": groups["check"],
                 "closed": [x["key"] for x in groups["closed"]], "waiting": [x["key"] for x in groups["waiting"]]}
        if not args.dry_run:
            if groups["closed"]:
                entry["comment"] = topic_comment(
                    t, issue["number"], [f"<!-- odoo-automation:deferred-done={x['key']} -->\n" for x in groups["closed"]],
                    "Deferred review topics whose pull request was closed without merge: no issues created. Create "
                    "one by hand when a topic still needs work.",
                    [topic_done_line(x, "closed") for x in groups["closed"]])
            label = label_name(issue, DEFERRED_LABEL)
            if label and not groups["check"] and not groups["waiting"]:
                gh_run(["issue", "edit", str(issue["number"]), "--repo", t["github"], "--remove-label", label])
                entry["label_removed"] = label
        out.append(entry)
    print(json.dumps({"version": runner_version(t, args.version) if args.version else None, "dry_run": args.dry_run,
                      "issues": out, "parked": parked}, indent=2))


# ----------------------------------------------------------------- port check of merged PRs
def port_state_path(args):
    return os.path.join(args.log_root, "port-check-state.json")


def load_port_state(args):
    path = port_state_path(args)
    state = json.loads(read(path)) if os.path.exists(path) else {}
    state.setdefault("last_job", None)
    state.setdefault("checked", {})
    return path, state


def pr_modules(files):
    """Odoo modules a PR touches: the top folder of each changed path (setup/ and dot folders left out)."""
    mods = []
    for f in files or []:
        parts = (f.get("path") or "").split("/")
        if len(parts) > 1 and not parts[0].startswith(".") and parts[0] not in ("setup", "docs"):
            mods.append(parts[0])
    return sorted(set(mods))


def cmd_port_candidates(args):
    """Merged PRs that may need a port to tracker.port_versions: the PRs linked to tracker issues
    (any author: always in scope) and, as a discovery, the merged PRs of the scope's repositories
    that touch a scope module. Own PRs (authored by the gh account) are due as soon as they are
    merged; PRs of other people only --grace days after their merge (their author may port them
    meanwhile): until then their `status` is `grace`, with `due_on`. The window reaches back
    --days days before the grace period, at least to the last start of the job, so consecutive
    jobs leave no gap. `checked` tells whether a port check was already recorded (port-check
    comment on a tracker issue, or port-state record)."""
    t = load_tracker(args)
    me = gh_login()
    _, state = load_port_state(args)
    now = datetime.now(timezone.utc)
    window = args.days
    if state["last_job"]:   # the job's own start is local time without zone
        window = max(window, (datetime.now() - datetime.fromisoformat(state["last_job"])).days + 1)
    since = (now - timedelta(days=window + args.grace)).strftime("%Y-%m-%d")
    due_before = now - timedelta(days=args.grace)
    issues = json.loads(gh_run(["issue", "list", "--repo", t["github"], "--state", "all", "--limit", "1000",
                                "--json", "number,title,body,comments"]))
    linked, port_checked = {}, {u.lower() for u in state["checked"]}
    for issue in issues:
        comments = issue.get("comments") or []
        port_checked |= {m.group(1).lower() for c in comments for m in PORT_MARK_RE.finditer(c.get("body") or "")}
        for url in linked_prs(comments) + task_pr_urls(issue.get("body")):
            linked.setdefault(url.lower(), []).append(issue["number"])
    cfg = (parse_yaml(read(t["config"])) or {}) if t["config"] else {}
    org = (cfg.get("defaults") or {}).get("github_org") or BUILTIN_DEFAULTS["github_org"]
    versions = t["versions"]
    scope = {}
    for e in (cfg.get("scope") or []) if args.scope else []:
        if isinstance(e, dict) and e.get("repo") and (not e.get("tasks") or "commit-porting" in _as_list(e["tasks"])):
            scope[(e.get("github") or f"{org}/{e['repo']}").lower()] = e
    fields = "number,url,title,author,baseRefName,mergedAt,files"
    batches = []   # (repo, PRs or None, error)
    if args.pr:    # named PRs: checked whatever their merge date and whether checked before
        for value in args.pr:
            url = pr_url(value)
            out, err = gh_try(["pr", "view", url, "--json", fields + ",state"])
            pr = json.loads(out) if out else None
            if pr and pr.get("state") != "MERGED":
                out, err = None, f"{url} is not merged ({pr.get('state')})"
            batches.append(("/".join(url.split("/")[-4:-2]).lower(), [pr] if out else None, err))
    else:
        for repo in sorted({"/".join(u.split("/")[-4:-2]) for u in linked} | set(scope)):
            out, err = gh_try(["pr", "list", "--repo", repo, "--state", "merged", "--limit", "300",
                               "--search", f"merged:>={since}", "--json", fields])
            batches.append((repo, json.loads(out) if out else None, err))
    candidates = []
    for repo, prs, err in batches:
        if prs is None:
            candidates.append({"repo": repo, "error": err})
            continue
        entry = scope.get(repo)
        for pr in prs:
            url = pr["url"]
            base = pr.get("baseRefName") or ""
            if not re.fullmatch(r"\d+\.0", base):
                continue
            modules = pr_modules(pr.get("files"))
            targets = [v for v in t["port_versions"] if v != base]
            source = "tracker" if url.lower() in linked else "scope"
            if source == "scope" and not args.pr:
                if entry is None:   # a repository only known from tracker links: its other PRs are not ours
                    continue
                allowed = _as_list(entry.get("modules")) or []
                if "*" not in allowed:
                    modules = [m for m in modules if m in allowed]
                if not modules:
                    continue
                only_versions = [versions.get(v, v) for v in _as_list(entry.get("odoo_version")) or []]
                if only_versions:
                    targets = [v for v in targets if v in only_versions]
            if not targets:
                continue
            author = ((pr.get("author") or {}).get("login") or "").lower()
            mine = bool(me) and author == me
            merged = datetime.fromisoformat((pr.get("mergedAt") or "").replace("Z", "+00:00")) if pr.get("mergedAt") else now
            cand = {"url": url, "repo": repo, "number": pr["number"], "title": pr.get("title"),
                    "author": author, "mine": mine, "base": base,
                    "merged_at": pr.get("mergedAt"), "modules": modules, "targets": targets,
                    "source": source, "issues": linked.get(url.lower(), []),
                    "checked": url.lower() in port_checked, "status": "due"}
            if not mine and not args.pr and merged > due_before:
                cand["status"] = "grace"
                cand["due_on"] = (merged + timedelta(days=args.grace)).strftime("%Y-%m-%d")
            candidates.append(cand)
    print(json.dumps({"since": since, "window_days": window, "grace_days": args.grace, "me": me,
                      "port_versions": t["port_versions"], "last_job": state["last_job"],
                      "candidates": candidates}, indent=2))


def cmd_port_state(args):
    """Local record of the port check job: when it was last started (the orchestrator reminds
    the user after --remind-days without one), and which PRs were checked with which result."""
    path, state = load_port_state(args)
    now = datetime.now()
    if args.action == "start":
        state["last_job"] = now.isoformat(timespec="seconds")
    elif args.action == "record":
        if not args.pr:
            sys.exit("record needs --pr")
        rec = state["checked"].setdefault(pr_url(args.pr), {})
        rec["at"] = now.isoformat(timespec="seconds")
        if args.suggest is not None:
            rec["suggest"] = [v.strip() for v in args.suggest.split(",") if v.strip()]
        if args.issues is not None:
            rec["issues"] = [i.strip() for i in args.issues.split(",") if i.strip()]
    if args.action in ("start", "record"):
        ensure_excluded(args.log_root)
        write(path, json.dumps(state, indent=2))
    days = (now - datetime.fromisoformat(state["last_job"])).total_seconds() / 86400 if state["last_job"] else None
    open_suggestions = {u: r["suggest"] for u, r in state["checked"].items() if r.get("suggest") and not r.get("issues")}
    print(json.dumps({"state": path, "last_job": state["last_job"], "days_since_job": round(days, 1) if days is not None else None,
                      "remind": days is None or days > args.remind_days, "remind_days": args.remind_days,
                      "checked": len(state["checked"]), "open_suggestions": open_suggestions}, indent=2))


def cmd_tracker_sync(args):
    t = load_tracker(args)
    project = get_project(t)
    items = {i["number"]: i for i in project_items(project, t) if i["type"] == "Issue" and i["repo"] and i["repo"].lower() == t["github"].lower()}
    issues = json.loads(gh_run(["issue", "list", "--repo", t["github"], "--state", "open", "--limit", "1000",
                                "--json", "number,title,body"]))
    actions, ignored, parked = [], 0, {}
    open_numbers = {i["number"] for i in issues}
    for issue in issues:
        item = items.get(issue["number"])
        if not runner_takes(args, t, item["version"] if item else issue_version(issue.get("body"), t["versions"])):
            ignored += 1
            continue
        if item and item["stage_name"] and not item["stage"]:
            # a Status outside the stages (Backlog, Out of Scope, ...) was set by a person: parked, left alone
            parked[item["stage_name"]] = parked.get(item["stage_name"], 0) + 1
            continue
        if not item or not item["stage_name"]:
            actions.append({"number": issue["number"], "do": "set new", "title": issue["title"]})
            if not args.dry_run:
                set_stage(project, t, item["item_id"] if item else ensure_item(project, t, issue["number"]), "new")
    for n, item in items.items():
        if not runner_takes(args, t, item["version"]):
            ignored += n not in open_numbers
            continue
        if n not in open_numbers and item["stage"] != "done":
            actions.append({"number": n, "do": "closed issue -> done", "title": item["title"]})
            if not args.dry_run:
                set_stage(project, t, item["item_id"], "done")
        elif n in open_numbers and item["stage"] == "done":
            actions.append({"number": n, "do": "done -> close issue", "title": item["title"]})
            if not args.dry_run:
                gh_run(["issue", "close", str(n), "--repo", t["github"]])
    result = {"dry_run": args.dry_run, "actions": actions, "kept_other_status": parked}
    if args.version is not None:
        result.update({"version": runner_version(t, args.version), "ignored_other_versions": ignored})
    print(json.dumps(result, indent=2))


REPO_REF_RE = re.compile(r"(?:https?://)?github\.com/([\w.-]+)/([\w.-]+)|(?<![\w/.-])([\w.-]+)/([\w.-]+)#\d+")
PROJECT_RE = re.compile(r"(?:https?://)?github\.com/(?:orgs|users)/[\w.-]+/projects/\d+\S*")


def cmd_public_check(args):
    """Find internal references in text meant for a public PR, review, comment or commit: the
    tracker repository and project boards, other repositories that are not public (a company
    fork's issue or PR), automation markers, and paths under the local log, security and work
    roots. Exit 1 when `github` is public and something internal was found."""
    texts = [(f, read(f)) for f in args.body_file or []]
    if args.text:
        texts.append(("--text", args.text))
    if args.commits:
        out = subprocess.run(["git", "-C", args.checkout or ".", "log", "--format=%H%n%B", args.commits],
                             capture_output=True, text=True, encoding="utf-8")
        if out.returncode:
            sys.exit(f"git log {args.commits} failed: {out.stderr.strip()}")
        texts.append((f"commits {args.commits}", out.stdout))
    target = args.github.lower()
    vis_out, err = gh_try(["api", f"repos/{args.github}", "--jq", ".visibility"])
    visibility = vis_out.strip().lower() if vis_out else None
    tracker = None
    path = find_config(args.root, args.config)
    if path:
        try:
            tracker = str(((parse_yaml(read(path)) or {}).get("tracker") or {}).get("github") or "").lower() or None
        except ValueError:
            pass
    roots = [r.replace("\\", "/").strip("./") for r in (args.log_root, args.security_root, args.work_root)]
    local_re = re.compile(r"(?<![\w/.-])(?:" + "|".join(re.escape(r) for r in roots if r) + r")/[\w./-]+")
    seen, internal, cache = set(), [], {}

    def add(source, ref, reason):
        if (ref, reason) not in seen:
            seen.add((ref, reason))
            internal.append({"in": source, "ref": ref, "reason": reason})

    for source, text in texts:
        for m in REPO_REF_RE.finditer(text):
            owner, repo = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            repo = re.sub(r"\.git$", "", repo)
            slug_ = f"{owner}/{repo}".lower()
            if owner.lower() in ("orgs", "users") or slug_ == target:
                continue
            if slug_ == tracker:
                add(source, m.group(0), "tracker repository (internal work queue)")
                continue
            if slug_ not in cache:
                out, _ = gh_try(["api", f"repos/{owner}/{repo}", "--jq", ".visibility"])
                cache[slug_] = out.strip().lower() if out else "not readable"
            if cache[slug_] != "public":
                add(source, m.group(0), f"repository is {cache[slug_]}")
        for m in PROJECT_RE.finditer(text):
            add(source, m.group(0), "project board (internal work queue)")
        for m in local_re.finditer(text):
            add(source, m.group(0), "local automation path (task log, security finding or work folder)")
        if "odoo-automation:" in text:
            add(source, "<!-- odoo-automation:... -->", "automation marker (task block or key)")
    public = visibility == "public"
    result = {"github": args.github, "visibility": visibility or f"unknown ({err})", "public": public,
              "internal": internal, "ok": not (internal and visibility != "private" and visibility != "internal")}
    print(json.dumps(result, indent=2))
    if not result["ok"]:
        sys.exit(1)


def cmd_orchestrator_lock(args):
    path = os.path.join(args.log_root, f"orchestrator-{slug(args.version or 'none')}.lock")
    now = datetime.now()
    holder = json.loads(read(path)) if os.path.exists(path) else None
    age = (now - datetime.fromisoformat(holder["started"])).total_seconds() / 3600 if holder else None
    if args.action == "status":
        print(json.dumps({"lock": path, "holder": holder, "age_hours": age}, indent=2))
    elif args.action == "acquire":
        if holder and age is not None and age < args.timeout_hours:
            print(json.dumps({"acquired": False, "holder": holder, "age_hours": round(age, 2)}, indent=2))
            sys.exit(3)
        ensure_excluded(args.log_root)
        write(path, json.dumps({"started": now.isoformat(timespec="seconds"), "version": args.version, "issue": args.issue}))
        print(json.dumps({"acquired": True, "stale_holder": holder}, indent=2))
    elif args.action == "update":
        if not holder:
            sys.exit("no lock held")
        holder["issue"] = args.issue
        write(path, json.dumps(holder))
        print(json.dumps(holder))
    elif args.action == "release":
        if os.path.exists(path):
            os.remove(path)
        print("released")


# ----------------------------------------------------------------- commands
def cmd_config_show(args):
    path = find_config(args.root, args.config)
    result = {"config": path, "target": None if path else config_target(args.root)}
    if not path:
        result.update({"in_scope": True, "reason": "no configuration: arguments and built-in defaults only",
                       "effective": dict(BUILTIN_DEFAULTS)})
        print(json.dumps(result, indent=2))
        return
    try:
        cfg = parse_yaml(read(path)) or {}
    except ValueError as exc:
        sys.exit(f"{path}: {exc}")
    errors, warnings = check_config(cfg)
    result.update({"errors": errors, "warnings": warnings})
    defaults = {**BUILTIN_DEFAULTS, **(cfg.get("defaults") or {})}
    versions = {k[: -len("_version")]: str(v) for k, v in defaults.items() if k in LEGACY_VERSION_KEYS}
    versions.update({k: str(v) for k, v in (cfg.get("versions") or {}).items()})
    for key in LEGACY_VERSION_KEYS:
        defaults.pop(key, None)
    version = versions.get(args.version, args.version) if args.version else None
    result.update({"versions": versions, "version": version, "workspace": cfg.get("workspace") or {}})
    base = os.path.dirname(path)
    entries = [e for e in (cfg.get("scope") or []) if isinstance(e, dict) and e.get("repo")]
    entry = None
    if args.repo or args.github:
        for e in entries:
            gh_slug = (e.get("github") or f"{defaults['github_org']}/{e['repo']}").lower()
            if (args.repo and e["repo"] == args.repo) or (args.github and args.github.lower() == gh_slug):
                entry = e
                break
    effective = dict(defaults)
    if entry:
        effective.update({k: v for k, v in entry.items() if k in BUILTIN_DEFAULTS})
        effective.update({k: entry.get(k) for k in ("repo", "source_github", "migration_issue") if entry.get(k)})
        effective["github"] = entry.get("github") or f"{defaults['github_org']}/{entry['repo']}"
        if entry.get("fork"):
            effective["fork"] = entry["fork"]
        if entry.get("path"):
            effective["path"] = os.path.normpath(os.path.join(base, entry["path"]))
    elif args.repo:
        effective["repo"] = args.repo
        effective["github"] = args.github or f"{defaults['github_org']}/{args.repo}"
    for key in ("fork", "source_github"):
        if effective.get(key):
            effective[key] = expand(effective[key], entry or {"repo": args.repo, "github": effective.get("github")},
                                    defaults["github_org"])
    ws = dict(cfg.get("workspace") or {})
    for key in ("odoo_bin", "odoo_config", "commit_rules", "pr_template"):
        if ws.get(key) and not os.path.isabs(str(ws[key])):
            ws[key] = os.path.normpath(os.path.join(base, str(ws[key])))
    if ws.get("test_database") and args.module and "," not in args.module:
        ws["test_database"] = str(ws["test_database"]).replace("{module}", args.module) \
            .replace("{version_major}", (version or "").split(".")[0])
    result["workspace"] = ws
    result["entry"] = entry
    # scope decision: the scope limits discovery jobs only (runs that look for work themselves);
    # work from a tracker issue, a named PR or a named module is always in scope
    discovery = args.discovery or bool(args.candidates)
    if args.tracker_issue:
        result.update({"in_scope": True, "reason": f"work from tracker issue {args.tracker_issue}: every issue is in scope"})
    elif not discovery:
        result.update({"in_scope": True, "reason": "not a discovery job: scope not applied"})
    elif args.module and not args.candidates:
        result.update({"in_scope": True, "reason": "module given explicitly: scope not applied"})
    elif "scope" not in cfg:
        result.update({"in_scope": True, "reason": "configuration has no scope: every repo and module allowed"})
    elif not (args.repo or args.github):
        result.update({"in_scope": None, "reason": "pass --repo or --github to check the scope"})
    elif not entry:
        result.update({"in_scope": False, "reason": "repo not listed under scope"})
    else:
        reasons = []
        allowed_versions = [versions.get(v, v) for v in _as_list(entry.get("odoo_version")) or []]
        if version and allowed_versions and version not in allowed_versions:
            reasons.append(f"version {version} not in {allowed_versions}")
        allowed_tasks = _as_list(entry.get("tasks"))
        if args.task and allowed_tasks and args.task not in allowed_tasks:
            reasons.append(f"task {args.task} not in {allowed_tasks}")
        modules = _as_list(entry.get("modules")) or []
        per_module = {}
        for mod in [m.strip() for m in (args.candidates or "").split(",") if m.strip()]:
            per_module[mod] = "*" in modules or mod in modules
        if per_module:
            result["modules"] = per_module
            if not any(per_module.values()):
                reasons.append("no candidate module is listed")
        result["in_scope"] = not reasons
        result["reason"] = "; ".join(reasons) or "listed under scope"
    result["effective"] = effective
    print(json.dumps(result, indent=2))
    if args.check and errors:
        sys.exit(1)


def cmd_scan_workspace(args):
    roots = workspace_roots(args.root)
    use_gh = not args.no_gh and bool(shutil.which("gh"))
    seen, repos = set(), []
    for start in roots:
        for path in git_dirs(start, args.depth):
            if norm(path) in seen:
                continue
            seen.add(norm(path))
            remotes = remotes_of(path)
            info = {"path": os.path.normpath(path), "remotes": remotes,
                    "branch": (git(path, "branch", "--show-current") or "").strip() or None,
                    "superproject": ((git(path, "rev-parse", "--show-superproject-working-tree") or "").strip() or None)}
            parents = {}
            for name, rslug in remotes.items():
                if use_gh and "/" in rslug:
                    net = gh_network(rslug, True) - {rslug}
                    if net:
                        parents[name] = sorted(net)
            info["fork_of"] = parents
            modules = []
            try:
                for entry in sorted(os.scandir(path), key=lambda e: e.name):
                    if entry.is_dir() and os.path.isfile(os.path.join(entry.path, "__manifest__.py")):
                        modules.append(entry.name)
            except OSError:
                pass
            info["module_count"] = len(modules)
            if args.modules:
                info["modules"] = modules
            info["kind"] = "odoo-server" if os.path.isfile(os.path.join(path, "odoo-bin")) else \
                ("addons" if modules else "other")
            repos.append(info)
    print(json.dumps({"roots": [os.path.normpath(r) for r in dict.fromkeys(roots)],
                      "config": find_config(args.root), "config_target": config_target(args.root),
                      "working_repo": working_repo(args.root, not args.no_gh), "repos": repos}, indent=2))


def cmd_find_checkout(args):
    github = remote_slug(f"github.com/{args.github}")
    if not github:
        sys.exit(f"--github must be OWNER/REPO, got '{args.github}'")
    source = remote_slug(f"github.com/{args.source_github}") if args.source_github else github
    fork = remote_slug(f"github.com/{args.fork}") if args.fork else None
    ctx = {"github": github, "source": source, "fork": fork,
           "fork_owner": args.fork_owner.lower() if args.fork_owner else None,
           "use_gh": not args.no_gh}
    ctx["gh_ok"] = ctx["use_gh"] and bool(shutil.which("gh")) and \
        subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0
    ctx["network"] = gh_network(github, ctx["gh_ok"]) |{source} | ({fork} if fork else set())
    candidates, seen_roots = [], set()
    for start in workspace_roots(args.root, args.path):
        if norm(start) in seen_roots:
            continue
        seen_roots.add(norm(start))
        candidates += git_dirs(start, args.depth)
    seen, checkouts = set(), []
    for path in candidates:
        if norm(path) in seen:
            continue
        info = describe(path, ctx)
        if not info:
            seen.add(norm(path))
            continue
        # add every worktree of that repository, wherever it lives
        paths = [info["path"]] + [line[9:].strip() for line in (git(path, "worktree", "list", "--porcelain") or "").splitlines()
                                  if line.startswith("worktree ")]
        for p in paths:
            key = norm(p)
            # a submodule lists its git dir (.git/modules/...) as a worktree: not a working tree
            if key in seen or not os.path.isdir(p) or ".git" in re.split(r"[\\/]", os.path.normpath(p)):
                continue
            seen.add(key)
            d = info if key == norm(info["path"]) else describe(p, ctx)
            if d:
                checkouts.append(d)
    # prefer a checkout that already has the target remote, then one that is not detached
    checkouts.sort(key=lambda c: (c["target_remote"] is None, c["detached"]))
    clean = [c for c in checkouts if not c["dirty"]]
    if clean:
        result = {"action": "use", "checkout": clean[0]}
    elif checkouts:
        result = {"action": "worktree", "checkout": checkouts[0]}
    else:
        result = {"action": "clone", "checkout": None}
    result.update({"github": github, "source_github": source, "fork": fork, "all": checkouts})
    print(json.dumps(result, indent=2))


def odoo_version(server_dir):
    release = os.path.join(server_dir, "odoo", "release.py")
    if not os.path.exists(release):
        return None
    m = re.search(r"^version_info\s*=\s*\((\d+),\s*(\d+)", read(release), re.M)
    if m:
        return f"{m.group(1)}.{m.group(2)}"
    m = re.search(r"^version_info\s*=\s*\(['\"]saas~(\d+\.\d+)", read(release), re.M)
    return f"saas~{m.group(1)}" if m else None


def find_files(root, names, depth):
    hits, stack = [], [(os.path.abspath(root), 0)]
    while stack:
        path, level = stack.pop()
        try:
            entries = list(os.scandir(path))
        except OSError:
            continue
        for entry in entries:
            if entry.is_file() and entry.name in names:
                hits.append(entry.path)
            elif entry.is_dir(follow_symlinks=False) and level < depth and entry.name not in SKIP_DIRS \
                    and not entry.name.startswith(".") and entry.name not in ("addons", "static", "i18n", "tests"):
                stack.append((entry.path, level + 1))
    return hits


def parse_conf(path):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        parser.read(path, encoding="utf-8")
    except (configparser.Error, OSError, UnicodeDecodeError):
        return None
    if not parser.has_section("options"):
        return None
    opts = parser["options"]
    addons = [p.strip() for p in re.split(r"[,\n]", opts.get("addons_path", "")) if p.strip()]
    return {"path": os.path.normpath(path), "addons_path": addons,
            "db": {k: opts.get(k) for k in ("db_host", "db_port", "db_user", "db_name", "dbfilter") if opts.get(k)}}


def cmd_find_odoo(args):
    roots = workspace_roots(args.root)
    servers, seen = [], set()
    for start in roots:
        for hit in find_files(start, {"odoo-bin"}, args.depth):
            server = os.path.dirname(hit)
            if norm(server) not in seen:
                seen.add(norm(server))
                servers.append({"odoo_bin": os.path.normpath(hit), "version": odoo_version(server)})
    for exe in ("odoo", "odoo-bin"):
        found = shutil.which(exe)
        if found and norm(found) not in seen:
            seen.add(norm(found))
            servers.append({"odoo_bin": found, "version": None, "on_path": True})
    confs, seen_conf = [], set()
    candidates = [os.environ.get("ODOO_RC"), os.path.expanduser("~/.odoorc"), os.path.expanduser("~/.openerp_serverrc")]
    for start in roots:
        for sub in ("", "config", "conf", "etc", ".config"):
            folder = os.path.join(start, sub)
            if os.path.isdir(folder):
                candidates += [os.path.join(folder, n) for n in sorted(os.listdir(folder))
                               if n.endswith((".conf", ".cfg", "rc")) and os.path.isfile(os.path.join(folder, n))]
    for c in candidates:
        if not c or not os.path.isfile(c) or norm(c) in seen_conf:
            continue
        seen_conf.add(norm(c))
        conf = parse_conf(c)
        if conf:
            if args.module_dir:
                mod = norm(args.module_dir)
                conf["covers_module_dir"] = any(norm(p) == mod or norm(p) == norm(os.path.dirname(mod)) for p in conf["addons_path"])
            confs.append(conf)
    hints = []
    for start in roots:
        for rel in HINT_FILES:
            p = os.path.join(start, rel)
            if os.path.isfile(p) and norm(p) not in {norm(h) for h in hints}:
                hints.append(os.path.normpath(p))
    print(json.dumps({"roots": [os.path.normpath(r) for r in dict.fromkeys(roots)], "servers": servers,
                      "configs": confs, "project_files": hints}, indent=2))


def cmd_exclude(args):
    msg = ensure_excluded(args.path)
    print(msg or f"nothing to do for {args.path}")


def cmd_log_init(args):
    now = datetime.now()
    stamp = now.strftime("%Y-%m-%d_%H%M")
    pr = args.pr
    for root in (args.log_root, args.security_root, args.work_root):
        msg = ensure_excluded(root)
        if msg:
            print(msg, file=sys.stderr)
    path = unique(os.path.join(args.log_root, args.version, args.repo, args.module, pr, f"{stamp}_{slug(args.task)}.md"))
    title = args.title or f"{args.task} - {args.module} ({args.repo} {args.version}) - {pr}"
    text = read(TEMPLATE)
    mapping = {
        "title": title, "task": args.task, "mode": args.mode, "version": args.version, "repo": args.repo,
        "github": args.github or f"OCA/{args.repo}", "module": args.module, "pr": pr,
        "started": now.strftime("%Y-%m-%d %H:%M"), "finished": "{{finished}}", "status": "running",
        "arguments": args.arguments or "-", "model": args.model or "unknown",
    }
    for key, value in mapping.items():
        text = text.replace("{{" + key + "}}", str(value))
    write(path, text)
    print(path)


def cmd_log_finish(args):
    if not os.path.exists(args.path):
        sys.exit(f"log not found: {args.path}")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    text = read(args.path).replace("{{finished}}", now)
    text = re.sub(r"(?m)^\| status \| .* \|$", f"| status | {args.status} |", text)
    text = re.sub(r"(?m)^\| finished \| .* \|$", f"| finished | {now} |", text)
    write(args.path, text)
    print(args.path)


def cmd_log_move(args):
    base = os.path.join(args.log_root, args.version, args.repo, args.module)
    src, dst = os.path.join(base, args.from_pr), os.path.join(base, args.to_pr)
    if not os.path.isdir(src):
        sys.exit(f"source folder not found: {src}")
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        target = os.path.join(dst, name)
        shutil.move(os.path.join(src, name), target)
        write(target, re.sub(r"(?m)^\| pr \| .* \|$", f"| pr | {args.to_pr} |", read(target)))
    shutil.rmtree(src)
    print(dst)


def cmd_finding(args):
    sev = args.severity.lower()
    if sev not in SEVERITY_RANK:
        sys.exit(f"unknown severity '{args.severity}' (info|low|medium|high|critical)")
    body = read(args.body_file) if args.body_file else args.body
    if not body:
        sys.exit("provide --body or --body-file")
    minimum = args.min_severity.lower()
    if minimum not in SEVERITY_RANK:
        sys.exit(f"unknown --min-severity '{args.min_severity}' (info|low|medium|high|critical)")
    if SEVERITY_RANK[sev] < SEVERITY_RANK[minimum]:
        print(f"below threshold ({sev} < {minimum}): not recorded")
        return
    ensure_excluded(args.security_root)
    folder = os.path.join(args.security_root, args.version, args.repo, args.module)
    date = datetime.now().strftime("%Y-%m-%d")
    path = unique(os.path.join(folder, f"{date}_{args.pr}_{sev}_{slug(args.title)}.md"))
    content = (
        f"# {args.title}\n\n| field | value |\n|---|---|\n"
        f"| severity | {sev} |\n| odoo version | {args.version} |\n| repo | {args.repo} |\n"
        f"| module | {args.module} |\n| pr | {args.pr} |\n| location | {args.location or '-'} |\n"
        f"| cwe | {args.cwe or '-'} |\n| recorded | {date} |\n| status | open |\n\n{body}\n"
    )
    write(path, content)
    index = os.path.join(folder, "index.md")
    if not os.path.exists(index):
        write(index, f"# Security findings: {args.module} ({args.repo} {args.version})\n\n"
                     "| recorded | severity | pr | title | file | status |\n|---|---|---|---|---|---|\n")
    name = os.path.basename(path)
    write(index, f"| {date} | {sev} | {args.pr} | {args.title} | [{name}]({name}) | open |\n", append=True)
    print(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--log-root", default="logs")
    parser.add_argument("--security-root", default="security")
    parser.add_argument("--work-root", default="work")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p, *names):
        for n in names:
            p.add_argument(f"--{n}", required=True)

    p = sub.add_parser("log-init"); common(p, "version", "repo", "module", "pr", "task", "mode")
    p.add_argument("--github"); p.add_argument("--title"); p.add_argument("--arguments")
    p.add_argument("--model")
    p.set_defaults(func=cmd_log_init)
    p = sub.add_parser("log-finish"); common(p, "path", "status"); p.set_defaults(func=cmd_log_finish)
    p = sub.add_parser("log-move"); common(p, "version", "repo", "module", "from-pr", "to-pr"); p.set_defaults(func=cmd_log_move)
    p = sub.add_parser("finding"); common(p, "version", "repo", "module", "pr", "severity", "title")
    p.add_argument("--body"); p.add_argument("--body-file"); p.add_argument("--location"); p.add_argument("--cwe")
    p.add_argument("--min-severity", default="medium")
    p.set_defaults(func=cmd_finding)
    p = sub.add_parser("find-checkout"); common(p, "github")
    p.add_argument("--source-github"); p.add_argument("--fork"); p.add_argument("--fork-owner")
    p.add_argument("--root", default="."); p.add_argument("--path")
    p.add_argument("--depth", type=int, default=4); p.add_argument("--no-gh", action="store_true")
    p.set_defaults(func=cmd_find_checkout)
    p = sub.add_parser("find-odoo")
    p.add_argument("--root", default="."); p.add_argument("--depth", type=int, default=3); p.add_argument("--module-dir")
    p.set_defaults(func=cmd_find_odoo)
    p = sub.add_parser("exclude"); common(p, "path"); p.set_defaults(func=cmd_exclude)
    p = sub.add_parser("config-show")
    p.add_argument("--config"); p.add_argument("--root", default=".")
    p.add_argument("--repo"); p.add_argument("--github"); p.add_argument("--task")
    p.add_argument("--module", help="modules the caller named explicitly: the scope is not applied")
    p.add_argument("--candidates", help="modules a discovery job found itself: filtered by the scope (implies --discovery)")
    p.add_argument("--discovery", action="store_true",
                   help="a discovery job (looks for work itself): the scope applies; without it every task is in scope")
    p.add_argument("--tracker-issue", help="OWNER/REPO#N the run works on: every tracker issue is in scope")
    p.add_argument("--version"); p.add_argument("--check", action="store_true")
    p.set_defaults(func=cmd_config_show)
    def tracker(name, func):
        p = sub.add_parser(name)
        p.add_argument("--config"); p.add_argument("--root", default=".")
        p.add_argument("--tracker", help="OWNER/REPO, overrides tracker.github")
        p.add_argument("--owner", help="project owner, overrides tracker.project_owner")
        p.add_argument("--project", type=int, help="project number, overrides tracker.project")
        p.set_defaults(func=func)
        return p

    tracker("tracker-check", cmd_tracker_check)
    p = tracker("tracker-setup", cmd_tracker_setup)
    p.add_argument("--create-title"); p.add_argument("--link", action="store_true")
    p.add_argument("--stages", action="store_true"); p.add_argument("--view")
    p = tracker("tracker-list", cmd_tracker_list); p.add_argument("--stage", action="append", choices=list(DEFAULT_STAGES))
    p.add_argument("--version", help="only issues of this Odoo version (alias allowed); 'none' for unversioned")
    p = tracker("tracker-next", cmd_tracker_next); p.add_argument("--version", required=True)
    p.add_argument("--triage", action="store_true", help="also offer unversioned issues (free text, triage)")
    p = tracker("tracker-claim", cmd_tracker_claim); p.add_argument("--issue", required=True)
    p.add_argument("--version", help="the runner's Odoo version: an issue of another version is ignored (exit 3)")
    p.add_argument("--triage", action="store_true", help="the runner also takes issues without a version")
    p = tracker("tracker-issue", cmd_tracker_issue); p.add_argument("--issue", required=True)
    p = tracker("tracker-create", cmd_tracker_create); p.add_argument("--title", required=True)
    p.add_argument("--body"); p.add_argument("--body-file"); p.add_argument("--key")
    p.add_argument("--stage", default="new", choices=list(DEFAULT_STAGES))
    p.add_argument("--label", action="append",
                   help="extra label: the kind of change (bug, enhancement, documentation, tests, refactor) or an "
                        "existing tracker label that fits; created when missing")
    p.add_argument("--origin", choices=ORIGINS, help="task run that found the work: adds origin:<task>")
    p.add_argument("--pr", help="the existing PR the work was found in (URL or OWNER/REPO#N): linked in the body and as "
                                "related_pr of the task block; required for --origin pr-review/code-review/test-review")
    p.add_argument("--severity", help="severity of the finding (blocker/should/nit, critical/high/medium/low): adds severity:<level>")
    p.add_argument("--security", action="store_true", help="a security finding: adds tracker.security_label and implies --require-private")
    p.add_argument("--require-private", action="store_true", help="refuse (exit 4) when the tracker repository is public")
    p = tracker("tracker-move", cmd_tracker_move); p.add_argument("--issue", required=True)
    p.add_argument("--stage", required=True, choices=list(DEFAULT_STAGES))
    p = tracker("tracker-set-task", cmd_tracker_set_task); p.add_argument("--issue", required=True)
    p.add_argument("--set", action="append", metavar="KEY=VALUE")
    p = tracker("tracker-comment", cmd_tracker_comment); p.add_argument("--issue", required=True)
    p.add_argument("--body"); p.add_argument("--body-file"); p.add_argument("--run", action="store_true")
    p = tracker("tracker-link", cmd_tracker_link); p.add_argument("--issue", required=True)
    p.add_argument("--pr", required=True, help="the pull request: URL or OWNER/REPO#N")
    p.add_argument("--note", help="one line for the comment, e.g. 'draft PR, waiting for review'")
    p = tracker("tracker-watch", cmd_tracker_watch); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--version", help="the runner's Odoo version: only its Waiting issues are checked")
    p.add_argument("--triage", action="store_true", help="with --version: also Waiting issues without a version")
    p.add_argument("--issue", help="check only this Waiting issue")
    p.add_argument("--decide", choices=["move", "wait"],
                   help="with --issue: the orchestrator's decision on its `judge` feedback (move: needs action)")
    p.add_argument("--note", help="with --decide: one line, in the orchestrator's own words, why")
    p = tracker("tracker-defer", cmd_tracker_defer); p.add_argument("--issue", required=True)
    p.add_argument("--topics-file", help="JSON array of review topics under discussion on a PR: "
                                         "key, title, pr, summary, discussion, version, module, repo, github, origin, severity, label")
    p.add_argument("--done-file", help="JSON array of checked topics: key, outcome (solved|issue|closed|dropped), ref, note")
    p = tracker("tracker-deferred", cmd_tracker_deferred); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--version", help="the runner's Odoo version: only its issues are checked")
    p.add_argument("--triage", action="store_true", help="with --version: also issues without a version")
    p = tracker("port-candidates", cmd_port_candidates)
    p.add_argument("--days", type=int, default=7,
                   help="window before the grace period, extended back to the job's last start")
    p.add_argument("--grace", type=int, default=7,
                   help="days after its merge before a PR of another person is due (own PRs: none)")
    p.add_argument("--pr", action="append", help="check only this merged PR (URL or OWNER/REPO#N); repeatable")
    p.add_argument("--no-scope", dest="scope", action="store_false",
                   help="only PRs linked to tracker issues, not the merged PRs of the scope's repositories")
    p = sub.add_parser("port-state"); p.add_argument("action", choices=["status", "start", "record"])
    p.add_argument("--pr", help="record: the PR checked"); p.add_argument("--suggest", help="record: versions a port is suggested for, comma separated")
    p.add_argument("--issues", help="record: tracker issues created for the suggested ports, comma separated")
    p.add_argument("--remind-days", type=float, default=21)
    p.set_defaults(func=cmd_port_state)
    p = tracker("tracker-sync", cmd_tracker_sync); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--version", help="the runner's Odoo version: only its issues are synced, the others ignored")
    p.add_argument("--triage", action="store_true", help="with --version: also issues without a version")
    p = sub.add_parser("public-check"); p.add_argument("--github", required=True, help="OWNER/REPO the text is posted to")
    p.add_argument("--body-file", action="append", help="PR body, review JSON or comment file; repeatable")
    p.add_argument("--text"); p.add_argument("--commits", help="git range whose commit messages are pushed, e.g. upstream/19.0..HEAD")
    p.add_argument("--checkout", help="the checkout --commits is read from; default the current folder")
    p.add_argument("--config"); p.add_argument("--root", default=".")
    p.set_defaults(func=cmd_public_check)
    p = sub.add_parser("orchestrator-lock"); p.add_argument("action", choices=["acquire", "update", "release", "status"])
    p.add_argument("--issue"); p.add_argument("--timeout-hours", type=float, default=6)
    p.add_argument("--version", help="the runner's Odoo version: one lock per version")
    p.set_defaults(func=cmd_orchestrator_lock)
    p = sub.add_parser("scan-workspace")
    p.add_argument("--root", default="."); p.add_argument("--depth", type=int, default=4)
    p.add_argument("--modules", action="store_true"); p.add_argument("--no-gh", action="store_true")
    p.set_defaults(func=cmd_scan_workspace)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
