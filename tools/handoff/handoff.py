#!/usr/bin/env python3
"""Hand one bounded job to another model through OpenCode, and judge the result without trusting it.

  python handoff.py run JOB.md [--repo DIR] [--model provider/model] [--no-apply]
  python handoff.py score              what each model has done so far, from the ledger
  python handoff.py doctor             is OpenCode 2 here, and which models do the roles use

A job is a few "key: value" lines, a line of ---, then the task in plain words:

  role: worker                 a role in roles.json
  give: src/*.c, docs/x.md     files the model may read (tracked by git; patterns allowed)
  edit: src/env.c              files it may change or create; leave out for a read-only job
  check: sh build.sh check     decides pass or fail; exit code 0 is a pass, 77 is "stop" (see below)
  tries: 2                     attempts, each told why the last one failed
  minutes: 15                  limit for one attempt
  ---
  What to do, and what done looks like.

How it stays safe: the model works in a new folder that holds copies of the named files and nothing else, with no
shell and no web. Only the files under "edit" are taken back. The check runs in a separate copy of the last commit
plus those files, so a test the job didn't name can't be changed. Results land in your files uncommitted.

The next model of a role is for a model that is down or busy. Two things end a job for good instead: there is no
second try and no other model, nothing is applied, and the reason is shown to whoever sent the job.
  - The model's host declines the job (OpenCode's "provider.content-filter"). A no is not passed along.
  - The check ends with code 77, which says stop. speclint.py ends that way when a spec turns to the sample lock or a
    licence check.

Exit code: 0 passed, 1 the check failed, 2 the job was refused before anything was sent, 3 the model or OpenCode failed,
4 stopped: the model's host declined the job, or the check said stop.
"""
import argparse, fnmatch, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("HANDOFF_HOME", Path.home() / ".handoff"))
# Never sent, whatever a job says. A repo adds its own patterns in a file named .handoff-private.
PRIVATE = ["*.env", "*.env.*", ".env*", "*.p8", "*.p12", "*.pem", "*.key", "*.mobileprovision", "id_rsa*",
           "id_ed25519*", "*credentials*", "*secret*", "*password*", "private/*", "*/private/*", ".git/*"]
STOP = 77  # a check's way of saying: don't try this again, on this model or another
RULES = """  - { action: "*", resource: "*", effect: deny }
  - { action: read, resource: "*", effect: allow }
  - { action: glob, resource: "*", effect: allow }
  - { action: grep, resource: "*", effect: allow }
%s  - { action: external_directory, resource: "*", effect: deny }
"""


class Refused(Exception):
    pass


def git(repo, *args, check=True):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    if check and p.returncode:
        raise Refused("git " + args[0] + ": " + p.stderr.strip())
    return p.stdout


def words(value):
    return [w.strip().replace("\\", "/") for w in value.split(",") if w.strip()]


def read_job(path):
    head, sep, task = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n").partition("\n---\n")
    if not sep or not task.strip():
        raise Refused("the job needs its settings, a line of ---, then the task")
    job = {"role": "worker", "give": "", "edit": "", "check": "", "tries": "2", "minutes": "15"}
    for line in filter(str.strip, head.split("\n")):
        key, colon, value = line.partition(":")
        if not colon or key.strip() not in job:
            raise Refused("unknown setting: " + line.strip())
        job[key.strip()] = value.strip()
    job.update(give=words(job["give"]), edit=words(job["edit"]), task=task.strip(), name=Path(path).stem,
               tries=int(job["tries"]), minutes=float(job["minutes"]))
    if job["edit"] and not job["check"]:
        raise Refused("a job that edits files needs a check, because the model's word doesn't count")
    return job


def private_patterns(repo):
    own = repo / ".handoff-private"
    lines = own.read_text(encoding="utf-8").splitlines() if own.exists() else []
    return PRIVATE + [l.strip() for l in lines if l.strip() and not l.startswith("#")]


def choose_files(repo, job):
    """The tracked files the job names, and the ones it may change. Refuses anything private, linked or uncommitted."""
    tracked = git(repo, "-c", "core.quotePath=false", "ls-files").splitlines()
    give = set()
    for pattern in job["give"]:
        hits = [f for f in tracked if fnmatch.fnmatchcase(f, pattern)]
        if not hits:
            raise Refused("give: no tracked file matches " + pattern)
        give.update(hits)
    for f in job["edit"]:
        if any(c in f for c in "*?[") or f.startswith("/") or ":" in f or ".." in f.split("/"):
            raise Refused("edit: name each file by its path in the repo: " + f)
        if f in tracked:
            give.add(f)
        elif (repo / f).exists():
            raise Refused("edit: this file exists but isn't in git, so it couldn't be restored: " + f)
    give.update([f for f in ("AGENTS.md", "CLAUDE.md") if f in tracked][:1])  # the project's rules go along
    for f in sorted(give | set(job["edit"])):
        low = f.lower()
        for pattern in private_patterns(repo):
            if fnmatch.fnmatchcase(low, pattern.lower()) or fnmatch.fnmatchcase(low.split("/")[-1], pattern.lower()):
                raise Refused("private, never sent: %s (matches %s)" % (f, pattern))
        spot = repo
        for part in f.split("/"):
            spot = spot / part
            if spot.is_symlink():
                raise Refused("a link can lead outside the repo: " + f)
    dirty = [l[3:] for l in git(repo, "status", "--porcelain", "--", *sorted(give)).splitlines()] if give else []
    if dirty:
        raise Refused("commit these first, so the job starts from a known state: " + ", ".join(dirty))
    return sorted(give)


def make_folder(repo, job, role, providers, give):
    folder = Path(tempfile.mkdtemp(prefix="handoff-")).resolve()
    for f in give:
        (folder / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / f, folder / f)
    for f in job["edit"]:
        (folder / f).parent.mkdir(parents=True, exist_ok=True)
    edits = "".join("  - { action: edit, resource: %s, effect: allow }\n" % json.dumps(f) for f in job["edit"])
    agent = "---\ndescription: One bounded job\nmode: primary\nsteps: %d\npermissions:\n%s---\n%s\n" % (
        role.get("steps", 40), RULES % edits, role["system"])
    own = folder / ".opencode"
    (own / "agents").mkdir(parents=True, exist_ok=True)
    (own / "agents" / "handoff.md").write_text(agent, encoding="utf-8")
    (own / "opencode.jsonc").write_text(json.dumps({"providers": providers}), encoding="utf-8")
    for f in ("AGENTS.md", "CLAUDE.md"):  # the project's rules, where only_ours() makes OpenCode look
        if (folder / f).is_file():
            shutil.copyfile(folder / f, own / "AGENTS.md")
            break
    return folder


def only_ours(folder):
    """Left alone, OpenCode reads the person's own rules into every session: ~/.claude/CLAUDE.md, the AGENTS.md of its settings
    and any in a folder above the job's. They describe the person and go to the model's host. So: the job's own settings
    folder, and no looking anywhere else."""
    return dict(os.environ, OPENCODE_CONFIG_DIR=str(folder / ".opencode"), OPENCODE_DISABLE_PROJECT_CONFIG="1",
                OPENCODE_DISABLE_CLAUDE_CODE="1")


def write_job(folder, job, trouble):
    may = "\n".join("- " + f for f in job["edit"]) or "None. This is a read-only job: put the answer in your reply."
    text = "# Job\n\n%s\n\n## Files you may change\n\n%s\n" % (job["task"], may)
    if trouble:
        text += "\n## Your last attempt failed this check\n\n```\n%s\n```\n" % trouble
    (folder / "JOB.md").write_text(text, encoding="utf-8")


def stop(p):
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    else:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def limited(cmd, cwd, minutes, env=None, shell=False, hopeless=None):
    """Run a command. Stop it and everything it started at the limit, or once hopeless(output so far) is true.
    Returns (exit code, or None if it was stopped, and the output)."""
    spot, path = tempfile.mkstemp(prefix="handoff-out-")
    try:
        with os.fdopen(spot, "wb") as out:
            p = subprocess.Popen(cmd, cwd=str(cwd), env=env, shell=shell, stdin=subprocess.DEVNULL, stdout=out,
                                 stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
        end, code = time.time() + minutes * 60, None
        while code is None:
            try:
                code = p.wait(max(0.01, min(2, end - time.time())))
            except subprocess.TimeoutExpired:
                if time.time() >= end or (hopeless and hopeless(Path(path).read_bytes())):
                    stop(p)
                    p.wait()
                    break
        return code, Path(path).read_text(encoding="utf-8", errors="replace")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass  # Windows keeps a file that something still has open


def keeps_retrying(output):
    """OpenCode retries a rate limit or a host that is down for ever, waiting longer each time. Five is enough."""
    return re.search(rb'^{"type":"retry",.*"attempt":([5-9]|\d\d)', output, re.M)


def ask(folder, model, minutes):
    exe = shutil.which("opencode")
    if not exe:
        raise Refused("OpenCode isn't installed: npm install -g @opencode/cli")
    code, raw = limited([exe, "run", "--standalone", "--auto", "--archived", "--format", "json", "--agent", "handoff",
                         "--model", model, "Read JOB.md and do that job."], folder, minutes,
                        only_ours(folder), hopeless=keeps_retrying)
    got = {"input": 0, "output": 0, "cached": 0, "cost": 0.0, "answer": "", "denied": 0, "finished": False, "declined": ""}
    for line in raw.splitlines():
        try:
            event = json.loads(line)
            part = event.get("part") or {}
        except (ValueError, AttributeError):
            continue
        if event.get("type") == "step_finish":
            t = part.get("tokens") or {}
            got["input"] += t.get("input", 0)
            got["output"] += t.get("output", 0) + t.get("reasoning", 0)
            got["cached"] += (t.get("cache") or {}).get("read", 0)
            got["cost"] += part.get("cost") or 0
            got["finished"] = part.get("reason") != "tool-calls"
        elif event.get("type") == "text":
            got["answer"] = part.get("text", "")
        elif event.get("type") == "tool_use" and "Permission denied" in str((part.get("state") or {}).get("error")):
            got["denied"] += 1
        elif event.get("type") == "error" and "content-filter" in str((event.get("error") or {}).get("type")):
            got["declined"] = str(event["error"].get("message") or "no reason given")[:300]
    got["ok"] = code == 0 and got["finished"]
    return got, raw


def judge(repo, folder, job, give, answer_file):
    """Run the check on the last commit plus the edited files.
    Returns ("passed", "failed" or "stopped", what went wrong, changed files)."""
    changed = [f for f in job["edit"] if (folder / f).is_file() and not (folder / f).is_symlink()
               and (f not in give or (folder / f).read_bytes() != (repo / f).read_bytes())]
    if job["edit"] and not changed:
        return "failed", "No file was changed.", changed
    if not job["check"]:
        return "passed", "", changed
    bench = Path(tempfile.mkdtemp(prefix="handoff-check-")).resolve()
    git(repo, "worktree", "add", "--detach", "--force", str(bench), "HEAD")
    try:
        for f in changed:
            (bench / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / f, bench / f)
        env = {k: v for k, v in os.environ.items() if not re.search("KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL", k.upper())}
        env["HANDOFF_ANSWER"] = str(answer_file)
        code, out = limited(job["check"], bench, job["minutes"], env, shell=True)
    finally:
        git(repo, "worktree", "remove", "--force", str(bench), check=False)
        shutil.rmtree(bench, ignore_errors=True)
    if code == 0:
        return "passed", "", changed
    why = ("The check ran out of time." if code is None else
           "The check said stop. Nothing was tried again and nothing was applied." if code == STOP else
           "The check ended with code %d." % code)
    return "stopped" if code == STOP else "failed", why + "\n" + "\n".join(out.splitlines()[-40:])[-4000:], changed


def run(args):
    repo = Path(git(args.repo, "rev-parse", "--show-toplevel").strip()).resolve()
    config = json.loads(Path(args.roles).read_text(encoding="utf-8"))
    job = read_job(args.job)
    role = config.get(job["role"])
    if not isinstance(role, dict) or "models" not in role:
        raise Refused("no such role in roles.json: " + job["role"])
    give = choose_files(repo, job)
    models = [args.model] if args.model else list(role["models"])
    results = HOME / "results" / (time.strftime("%Y%m%d-%H%M%S-") + job["name"] + "-" + os.urandom(2).hex())
    results.mkdir(parents=True)
    folder = make_folder(repo, job, role, config.get("providers", {}), give)
    entry = {"when": time.strftime("%Y-%m-%dT%H:%M:%S"), "job": job["name"], "repo": repo.name, "role": job["role"],
             "input": 0, "output": 0, "cached": 0, "cost": 0.0, "denied": 0, "tries": 0, "result": "failed"}
    trouble, changed, started = "", [], time.time()
    try:
        while entry["tries"] < job["tries"]:
            write_job(folder, job, trouble)
            entry["model"] = models[0]
            got, raw = ask(folder, models[0], job["minutes"])
            for k in ("input", "output", "cached", "cost", "denied"):
                entry[k] += got[k]
            (results / ("log-%d.jsonl" % (len(list(results.glob("log-*"))) + 1))).write_text(raw, encoding="utf-8")
            if got["declined"]:
                entry["result"], trouble = "declined", (
                    "%s's host declined this job: %s\nIt was not sent to another model. Read the job again. If it is "
                    "ordinary work that was misread, say what it is and whose it is, truly, and send it once more. If "
                    "it is a real no, tell the owner." % (models[0], got["declined"]))
                break
            if not got["ok"]:
                entry["result"], trouble = "no answer", "%s gave no finished answer: %s" % (models[0], raw[-600:].strip())
                if len(models) == 1:
                    break
                models.pop(0)
                continue
            entry["tries"] += 1
            (results / "answer.md").write_text(got["answer"], encoding="utf-8")
            entry["result"], trouble, changed = judge(repo, folder, job, give, results / "answer.md")
            if entry["result"] != "failed":
                break
        for f in changed:
            (results / "files" / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / f, results / "files" / f)
        applied = entry["result"] == "passed" and bool(changed) and not args.no_apply
        if applied:
            choose_files(repo, job)  # again: nobody may have changed these files while the model worked
            for f in changed:
                (repo / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(folder / f, repo / f)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        entry["seconds"] = round(time.time() - started)
        HOME.mkdir(parents=True, exist_ok=True)
        with open(HOME / "ledger.jsonl", "a", encoding="utf-8") as ledger:
            ledger.write(json.dumps(entry) + "\n")
    print("%s: %s, %s, %d tries, %d s" % (job["name"], entry["result"], entry["model"], entry["tries"], entry["seconds"]))
    print("tokens: %(input)d in, %(cached)d cached, %(output)d out; refused reaches: %(denied)d" % entry)
    if changed:
        print(("changed, not committed: " if applied else "kept aside, not applied: ") + ", ".join(changed))
    print("details: " + str(results))
    if trouble:
        print(trouble)
    if trouble == "No file was changed." and got["answer"].strip():
        print("What the model said instead: " + got["answer"].strip()[:400])
    return {"passed": 0, "failed": 1, "stopped": 4, "declined": 4}.get(entry["result"], 3)


def score(args):
    ledger = HOME / "ledger.jsonl"
    rows = [json.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines()] if ledger.exists() else []
    table = {}
    for r in rows:
        t = table.setdefault((r["role"], r["model"]), [0, 0, 0, 0, 0, 0.0])
        t[0] += 1
        t[1] += r["result"] == "passed"
        t[2] += r["result"] == "passed" and r["tries"] == 1
        t[3] += r["input"] + r["cached"]
        t[4] += r["output"]
        t[5] += r["cost"]
    print("%-9s %-36s %5s %7s %10s %10s %9s %7s" % ("role", "model", "jobs", "passed", "first try", "read", "written", "cost"))
    for (role, model), t in sorted(table.items()):
        print("%-9s %-36s %5d %7d %10d %10d %9d %7.2f" % (role, model, *t))
    return 0


def doctor(args):
    exe = shutil.which("opencode")
    if not exe:
        raise Refused("OpenCode isn't installed: npm install -g @opencode/cli")
    said = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip()
    found = re.search(r"(\d+)\.\d+", said)
    if not found or int(found.group(1)) < 2:
        raise Refused("this needs OpenCode 2, and %s is here: npm install -g @opencode/cli" % (said or "something else"))
    print(said)
    for name, role in json.loads(Path(args.roles).read_text(encoding="utf-8")).items():
        if "models" in role:
            print("%s: %s" % (name, ", then ".join(role["models"])))
    return 0


def main():
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    top.add_argument("--roles", default=str(HERE / "roles.json"))
    sub = top.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run")
    r.add_argument("job")
    r.add_argument("--repo", default=".")
    r.add_argument("--model")
    r.add_argument("--no-apply", action="store_true")
    r.set_defaults(call=run)
    sub.add_parser("score").set_defaults(call=score)
    sub.add_parser("doctor").set_defaults(call=doctor)
    args = top.parse_args()
    try:
        return args.call(args)
    except Refused as why:
        print("refused: %s" % why)
        return 2


if __name__ == "__main__":
    sys.exit(main())
