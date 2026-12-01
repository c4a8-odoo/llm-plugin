#!/usr/bin/env python3
"""Helper for the Odoo/OCA automation skills: task logs, security findings, checkout lookup.

Standard library only; no configuration file. Everything comes from the arguments, which the
calling skill takes from the caller (see odoo-task-core, section 2).

  log-init    --version V --repo R --module M --pr P --task T --mode MODE [--github OWNER/REPO] [--title ..] [--arguments ..]
  log-finish  --path FILE --status STATUS
  log-move    --version V --repo R --module M --from-pr A --to-pr B
  finding     --version V --repo R --module M --pr P --severity S --title .. (--body .. | --body-file FILE)
              [--location ..] [--cwe ..] [--min-severity medium]
  find-checkout --github OWNER/REPO [--root DIR] [--path DIR] [--fork-owner LOGIN] [--depth 3]
              prints JSON: the existing checkouts of OWNER/REPO in the workspace, and the
              action to take: "use" (a clean checkout), "worktree" (only dirty ones exist)
              or "clone" (none exists)

Global options (before the command): --log-root (default logs), --security-root (default
security). Relative roots resolve against the current working directory.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "log-template.md")


# ----------------------------------------------------------------- helpers
def slug(text, maximum=60):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:maximum].strip("-") or "item"


def write(path, text, append=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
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


def remote_slug(url):
    """'https://github.com/OCA/project.git' or 'git@github.com:OCA/project' -> 'oca/project'."""
    m = re.search(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", url.strip())
    return f"{m.group(1)}/{m.group(2)}".lower() if m else None


SKIP_DIRS = {"node_modules", ".venv", "venv", "__pycache__", ".tox", ".mypy_cache", ".pytest_cache"}


def git_dirs(root, depth):
    """Directories under root (root included) that are a git checkout or worktree; does not
    descend into a checkout once found."""
    found = []
    stack = [(os.path.abspath(root), 0)]
    while stack:
        path, level = stack.pop()
        if os.path.exists(os.path.join(path, ".git")):
            found.append(path)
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


def describe(path, wanted, fork):
    remotes = {}
    for line in (git(path, "remote", "-v") or "").splitlines():
        parts = line.split()
        if len(parts) >= 2:
            remotes.setdefault(parts[0], parts[1])
    upstream = [n for n, u in remotes.items() if remote_slug(u) == wanted]
    if not upstream:
        return None
    upstream.sort(key=lambda n: (n != "origin", n != "upstream", n))
    fork_remote = None
    if fork:
        repo_name = wanted.split("/", 1)[1]
        fork_remote = next((n for n, u in sorted(remotes.items()) if remote_slug(u) == f"{fork.lower()}/{repo_name}"), None)
    status = git(path, "status", "--porcelain")
    busy = [op for op in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
            if os.path.exists(os.path.join(path, (git(path, "rev-parse", "--git-path", op) or "").strip()))]
    return {
        "path": os.path.normpath(path),
        "upstream_remote": upstream[0],
        "fork_remote": fork_remote,
        "branch": (git(path, "branch", "--show-current") or "").strip() or None,
        "dirty": bool(status and status.strip()) or bool(busy),
        "in_progress": busy,
    }


# ----------------------------------------------------------------- commands
def cmd_find_checkout(args):
    wanted = remote_slug(f"github.com/{args.github}")
    if not wanted:
        sys.exit(f"--github must be OWNER/REPO, got '{args.github}'")
    candidates = []
    if args.path and os.path.isdir(args.path):
        candidates.append(os.path.abspath(args.path))
    top = git(args.root, "rev-parse", "--show-toplevel")
    if top:
        candidates.append(os.path.abspath(top.strip()))
    candidates += git_dirs(args.root, args.depth)
    seen, checkouts = set(), []
    for path in candidates:
        info = describe(path, wanted, args.fork_owner)
        if not info:
            continue
        # add every worktree of that repository, wherever it lives
        paths = [info["path"]] + [line[9:].strip() for line in (git(path, "worktree", "list", "--porcelain") or "").splitlines()
                                  if line.startswith("worktree ")]
        for p in paths:
            key = os.path.normcase(os.path.abspath(p))
            if key in seen or not os.path.isdir(p):
                continue
            seen.add(key)
            d = info if key == os.path.normcase(os.path.abspath(info["path"])) else describe(p, wanted, args.fork_owner)
            if d:
                checkouts.append(d)
    clean = [c for c in checkouts if not c["dirty"]]
    if clean:
        result = {"action": "use", "checkout": clean[0]}
    elif checkouts:
        result = {"action": "worktree", "checkout": checkouts[0]}
    else:
        result = {"action": "clone", "checkout": None}
    result["github"] = args.github
    result["all"] = checkouts
    print(json.dumps(result, indent=2))


def cmd_log_init(args):
    now = datetime.now()
    stamp = now.strftime("%Y-%m-%d_%H%M")
    pr = args.pr
    path = unique(os.path.join(args.log_root, args.version, args.repo, args.module, pr, f"{stamp}_{slug(args.task)}.md"))
    title = args.title or f"{args.task} - {args.module} ({args.repo} {args.version}) - {pr}"
    text = read(TEMPLATE)
    mapping = {
        "title": title, "task": args.task, "mode": args.mode, "version": args.version, "repo": args.repo,
        "github": args.github or f"OCA/{args.repo}", "module": args.module, "pr": pr,
        "started": now.strftime("%Y-%m-%d %H:%M"), "finished": "{{finished}}", "status": "running",
        "arguments": args.arguments or "-",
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
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p, *names):
        for n in names:
            p.add_argument(f"--{n}", required=True)

    p = sub.add_parser("log-init"); common(p, "version", "repo", "module", "pr", "task", "mode")
    p.add_argument("--github"); p.add_argument("--title"); p.add_argument("--arguments")
    p.set_defaults(func=cmd_log_init)
    p = sub.add_parser("log-finish"); common(p, "path", "status"); p.set_defaults(func=cmd_log_finish)
    p = sub.add_parser("log-move"); common(p, "version", "repo", "module", "from-pr", "to-pr"); p.set_defaults(func=cmd_log_move)
    p = sub.add_parser("finding"); common(p, "version", "repo", "module", "pr", "severity", "title")
    p.add_argument("--body"); p.add_argument("--body-file"); p.add_argument("--location"); p.add_argument("--cwe")
    p.add_argument("--min-severity", default="medium")
    p.set_defaults(func=cmd_finding)
    p = sub.add_parser("find-checkout"); common(p, "github")
    p.add_argument("--root", default="."); p.add_argument("--path"); p.add_argument("--fork-owner")
    p.add_argument("--depth", type=int, default=3)
    p.set_defaults(func=cmd_find_checkout)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
