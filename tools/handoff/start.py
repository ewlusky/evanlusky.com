#!/usr/bin/env python3
"""Set a project up the homebase way, and say whether a project is set up.

  python start.py new DIR --name "Name" [--about "One sentence"] [--check "COMMAND"] [--repo owner/name] [--rules FILE]
  python start.py doctor [DIR] [--no-check]     is this project ready? Exit code 0 means yes
  python start.py update [DIR] [--roles]        bring the project's copy of the hand-off script up to the kit's

"new" works on an empty folder and on a project that already exists. It never writes over a file: what is there
stays, and the list it prints says so. It commits nothing. A project that has its own CLAUDE.md and no AGENTS.md
keeps it, since OpenCode reads CLAUDE.md when there is no AGENTS.md.

What a project gets: its rules (AGENTS.md, read by Claude through a one-line CLAUDE.md), notes/ for the state,
decisions and the two texts that bring it into a Claude project, jobs/ for job cards, tools/handoff/ with its own copy
of the hand-off script and the model roles, a check, and two workflows: the check and a separate AI's review on every
pull request. The copy is what lets a cloud session or another AI tool work in the project without this kit.

--rules names a file with the owner's standing rules, which go into AGENTS.md. Without it, ~/.handoff/owner-rules.md
is used if it is there.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKELETON = HERE / "project"
NAMES = {"gitignore": ".gitignore", "gitattributes": ".gitattributes", "AGENTS.template.md": "AGENTS.md", "CLAUDE.template.md": "CLAUDE.md"}
ROLES = ("worker", "checker")   # what every project needs; other roles of the kit are taken on purpose
OWN_CHECK = "python check.py"
LEFT = "FILL IN"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8")


def kit_roles():
    all_roles = json.loads((HERE / "roles.json").read_text(encoding="utf-8"))
    return {k: v for k, v in all_roles.items() if k in ROLES or k == "providers"}


def first_job_passed(folder):
    """What this computer's ledger says. Another computer has another ledger, so the note it guards says "if"."""
    ledger = Path(os.environ.get("HANDOFF_HOME", Path.home() / ".handoff")) / "ledger.jsonl"
    top = git(folder, "rev-parse", "--show-toplevel").stdout.strip()
    try:
        rows = [json.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, ValueError):
        return False
    return any(r.get("job") == "first" and r.get("result") == "passed" and r.get("repo") == Path(top).name for r in rows)


def need_kit():
    if not SKELETON.is_dir():
        sys.exit("this copy of start.py only has \"doctor\": run \"new\" and \"update\" from the homebase kit")


def put_tools(folder, roles):
    tools = folder / "tools" / "handoff"
    tools.mkdir(parents=True, exist_ok=True)
    for name in ("handoff.py", "start.py"):
        shutil.copyfile(HERE / name, tools / name)
    if roles or not (tools / "roles.json").exists():
        (tools / "roles.json").write_text(json.dumps(kit_roles(), indent=2) + "\n", encoding="utf-8")
    return tools


def new(args):
    need_kit()
    folder = Path(args.dir).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    rules = Path(args.rules) if args.rules else Path.home() / ".handoff" / "owner-rules.md"
    if args.rules and not rules.is_file():
        sys.exit("no such file: " + args.rules)
    fill = {"NAME": args.name, "ABOUT": args.about or LEFT + ": one or two sentences. What this is and who uses it.",
            "CHECK": args.check or OWN_CHECK, "REPO": args.repo or "OWNER/REPO", "DATE": time.strftime("%Y-%m-%d"),
            "RULES": rules.read_text(encoding="utf-8").strip() if rules.is_file() else
            "- " + LEFT + ": what the owner wants in every project. What may be done without asking and what never."}
    keeps_claude = (folder / "CLAUDE.md").is_file() and not (folder / "AGENTS.md").exists()
    wrote, kept = [], []
    for source in sorted(p for p in SKELETON.rglob("*") if p.is_file()):
        name = source.relative_to(SKELETON).as_posix()
        name = NAMES.get(name, name)
        target = folder / name
        if name == "check.py" and args.check:
            continue   # the project has a check of its own
        if name == "AGENTS.md" and keeps_claude:
            kept.append("CLAUDE.md (this project's own rules stay; no AGENTS.md was added)")
            continue
        if target.exists():
            kept.append(name)
            continue
        text = source.read_text(encoding="utf-8")
        if name != ".github/workflows/ai-review.yml":   # that file has GitHub's own {{ }} in it
            text = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], text)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        wrote.append(name)
    had_tools = (folder / "tools" / "handoff" / "handoff.py").exists()
    tools = folder / "tools" / "handoff"
    if had_tools:
        kept.append("tools/handoff/ (bring it up to date with: start.py update)")
    else:
        put_tools(folder, roles=True)
        wrote.append("tools/handoff/ (handoff.py, start.py, roles.json)")
    if not (tools / "kit.json").exists():
        (tools / "kit.json").write_text(json.dumps({"name": args.name, "check": fill["CHECK"], "made": fill["DATE"]},
                                                   indent=2) + "\n", encoding="utf-8")
    if git(folder, "rev-parse", "--git-dir").returncode:
        git(folder, "init", "-q", "-b", "main")
        wrote.append(".git (a new repository, nothing committed)")
    clash = [p.relative_to(folder).as_posix() for p in folder.rglob("notes.py") if ".git" not in p.parts][:3]
    print("%s: %d written, %d left as they were" % (folder, len(wrote), len(kept)))
    for line in wrote:
        print("  new   " + line)
    for line in kept:
        print("  kept  " + line)
    if clash:
        print("\nMind: %s and the folder notes/ share a name, and Python finds one where it wants the other. Rename "
              "the module." % ", ".join(clash))
    print("\nNext: fill in every line marked %s, write the first test, commit, send jobs/first.md, then\n  python "
          "tools/handoff/start.py doctor\nnotes/FIRST-MESSAGE.md has the owner's four steps for the Claude project." % LEFT)
    return 0


def doctor(args):
    folder = Path(args.dir).resolve()
    tools = folder / "tools" / "handoff"
    lines, bad = [], 0

    def say(ok, what, fix=""):
        nonlocal bad
        bad += ok is False
        lines.append("%-5s %s%s" % ({True: "ok", False: "NO", None: "note"}[ok], what, "" if ok or not fix else ": " + fix))

    def text(name):
        path = folder / name
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None

    agents, claude = text("AGENTS.md"), text("CLAUDE.md")
    rules, rules_name = (agents, "AGENTS.md") if agents is not None else (claude, "CLAUDE.md")
    if rules is None:
        say(False, "rules", "no AGENTS.md and no CLAUDE.md: python start.py new")
    else:
        say(True, "rules are in " + rules_name)
        if agents is not None:
            say(claude is not None and claude.strip().splitlines()[:1] == ["@AGENTS.md"], "Claude reads the same rules",
                "CLAUDE.md has to begin with the line @AGENTS.md, or the two files drift apart")
        long = len(rules.splitlines())
        say(long <= 200, "%s is %d lines" % (rules_name, long), "keep it under 200: it goes along with every job")
    todo = ["%s (%d)" % (n, t.count(LEFT)) for n in ("AGENTS.md", "notes/STATUS.md", "notes/FIRST-MESSAGE.md", "jobs/first.md")
            for t in [text(n)] if t and LEFT in t]
    say(not todo, "nothing left to fill in", "still marked %s: %s" % (LEFT, ", ".join(todo)))
    for name, why in (("notes/STATUS.md", "where the work stands"), ("notes/DECISIONS.md", "what was decided and why"),
                      (".handoff-private", "what is never sent to another model"),
                      (".github/workflows/ai-review.yml", "a separate AI reviews every pull request")):
        say(text(name) is not None, name, "missing (%s): python start.py new adds it" % why)
    kit = json.loads(text("tools/handoff/kit.json") or "{}")
    if text("tools/handoff/handoff.py") is None:
        say(False, "the hand-off script", "tools/handoff/ is missing: python start.py new adds it")
    elif (HERE / "project").is_dir() and HERE != tools:
        same = sha(tools / "handoff.py") == sha(HERE / "handoff.py")
        say(True if same else None, "the hand-off script is the kit's" if same else
            "the hand-off script differs from the kit's: python start.py update")
    else:
        say(True, "the hand-off script is here")
    inside = git(folder, "rev-parse", "--show-toplevel")
    if inside.returncode:
        say(False, "git", "not a repository yet: git init")
    else:
        loose = [l[3:] for l in git(folder, "status", "--porcelain", "--", "AGENTS.md", "CLAUDE.md", ".handoff-private",
                                    "tools/handoff", "notes", "jobs").stdout.splitlines()]
        say(not loose, "the setup is committed",
            "commit these, because a job only takes committed files: " + ", ".join(loose[:6]))
    check = kit.get("check")
    if not check:
        say(False, "the check", "no command is named in tools/handoff/kit.json (\"check\")")
    elif args.no_check:
        say(None, "the check was not run: " + check)
    else:
        try:
            p = subprocess.run(check, cwd=str(folder), shell=True, capture_output=True, text=True, timeout=900,
                               encoding="utf-8", errors="replace")
            tail = " | ".join((p.stdout + p.stderr).strip().splitlines()[-2:])
            say(p.returncode == 0, "the check passes: " + check if p.returncode == 0 else "the check",
                "`%s` ended with code %d: %s" % (check, p.returncode, tail))
            if p.returncode and text("jobs/first.md") is not None and not first_job_passed(folder):
                say(None, "if the first job has not been sent yet, a failing check is as it should be: send it (python "
                          "tools/handoff/handoff.py run jobs/first.md), commit what it made, and run doctor again")
        except subprocess.TimeoutExpired:
            say(False, "the check", "`%s` was still running after 15 minutes" % check)
    exe = shutil.which("opencode")
    said = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip() if exe else ""
    found = re.search(r"(\d+)\.\d+(\.\d+)?", said)
    two = bool(found) and int(found.group(1)) >= 2
    say(True if two else None, "OpenCode %s is here" % found.group(0) if two else
        "OpenCode 2 is not on this computer, so jobs can't be sent from here: npm install -g @opencode/cli")
    print("\n".join(lines))
    print("\n%s: %s" % (kit.get("name") or folder.name, "ready" if not bad else "%d to fix" % bad))
    return 1 if bad else 0


def update(args):
    need_kit()
    folder = Path(args.dir).resolve()
    if not (folder / "tools" / "handoff").is_dir():
        sys.exit("no tools/handoff/ here: python start.py new")
    before = sha(folder / "tools" / "handoff" / "handoff.py") if (folder / "tools" / "handoff" / "handoff.py").exists() else ""
    put_tools(folder, roles=args.roles)
    after = sha(folder / "tools" / "handoff" / "handoff.py")
    print("handoff.py: " + ("already the kit's" if before == after else "updated") +
          ("; roles.json: the kit's" if args.roles else "; roles.json: left as it was"))
    return 0


def main():
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest="command", required=True)
    n = sub.add_parser("new")
    n.add_argument("dir")
    n.add_argument("--name", required=True)
    n.add_argument("--about")
    n.add_argument("--check")
    n.add_argument("--repo")
    n.add_argument("--rules")
    n.set_defaults(call=new)
    d = sub.add_parser("doctor")
    d.add_argument("dir", nargs="?", default=".")
    d.add_argument("--no-check", action="store_true")
    d.set_defaults(call=doctor)
    u = sub.add_parser("update")
    u.add_argument("dir", nargs="?", default=".")
    u.add_argument("--roles", action="store_true")
    u.set_defaults(call=update)
    args = top.parse_args()
    return args.call(args)


if __name__ == "__main__":
    sys.exit(main())
