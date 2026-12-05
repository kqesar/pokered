"""The project's .claude/ setup (CLAUDE.md, rules, skills, agents, settings, hooks) is public, well formed and works.

  public      no private path or id in .claude/ (bar settings.local.json): /home/, ~/Pokemon-GX, claude.ai/artifact, Drive ids,
              the played-ROM file name
  shape       CLAUDE.md under 200 lines; every SKILL.md under 200 lines with a name and a description under 1,536
              characters; every agent has a name; every rule has `paths` (each with a worktree twin); settings.json is
              JSON and every hook command names an executable script; `bash -n` on every script
  bash-guard  JSON fixtures: pkill -f, killall, pgrep -f in a wait loop, a .py run by a shell, an unbounded wait loop, attribution lines, a subagent's push, GX_WORKDIR under
              /tmp or inside a checkout are denied; ordinary commands (git status, make) pass
  text-width  a 19-tile line in an .asm file: exit 2 and a message; an 18-tile line: exit 0
  worker-stop a dirty agent worktree blocks; stop_hook_active, a clean worktree and an unknown agent do not
  run_tests   the GX_WORKDIR guard refuses /tmp and a checkout, accepts a scratch directory
No emulator."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
CL = REPO / ".claude"
ok = True
TMPROOT = "/var/tmp" if os.path.isdir("/var/tmp") else None  # the hooks refuse /tmp (RAM tmpfs) as a work dir
# The checkout checks (bash guard, run_tests.sh guard, session context) need a git work tree: this repo, or a throwaway
# one when the test runs from a `git archive` copy (a release build).
_in_git = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
if _in_git.stdout.strip() == "true":
    CHECKOUT = REPO
else:
    CHECKOUT = pathlib.Path(tempfile.mkdtemp(prefix="claude_setup_git_", dir=TMPROOT))
    subprocess.run(["git", "init", "-q", str(CHECKOUT)], check=True)
    subprocess.run(["git", "-C", str(CHECKOUT), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty",
                    "-m", "t"], check=True)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail).replace(chr(10), ' ') if detail != '' else ''}")


def run(cmd, stdin=None, env=None, cwd=None):
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run(cmd, input=stdin, capture_output=True, text=True, env=e, cwd=cwd)


# ------------------------------------------------------------------------------------------------ public
files = [p for p in CL.rglob("*") if p.is_file() and "worktrees" not in p.relative_to(CL).parts and p.name != "settings.local.json"]
check("the setup has files", len(files) >= 20, len(files))
BAD = {
    "a /home path": re.compile(r"/home/"),
    "a Pokemon-GX private path": re.compile(r"~/Pokemon-GX|Pokemon-GX/"),
    "an artifact link": re.compile(r"claude\.ai/artifact"),
    "a Drive id or link": re.compile(r"drive\.google\.com|docs\.google\.com|\b(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[a-z])(?=[A-Za-z0-9_-]*[A-Z])[A-Za-z0-9_-]{28,}\b"),
    "the played ROM file": re.compile(r"pokemon-gx\.gbc"),
}
for p in files:
    text = p.read_text(encoding="utf-8", errors="replace")
    hits = [k for k, rx in BAD.items() if rx.search(text)]
    check(f"public: {p.relative_to(REPO)}", not hits, hits)

# ------------------------------------------------------------------------------------------------ shape
def lines(p):
    return len(p.read_text(encoding="utf-8").splitlines())


def front(p):
    m = re.match(r"---\n(.*?)\n---\n", p.read_text(encoding="utf-8"), re.S)
    return m.group(1) if m else ""


check("CLAUDE.md under 200 lines", lines(CL / "CLAUDE.md") < 200, lines(CL / "CLAUDE.md"))
for s in sorted((CL / "skills").glob("*/SKILL.md")):
    fm = front(s)
    desc = re.search(r"^description:\s*(.+)$", fm, re.M)
    check(f"skill {s.parent.name}: name, description, under 200 lines",
          f"name: {s.parent.name}" in fm and desc and len(desc.group(1)) < 1536 and lines(s) < 200)
for a in sorted((CL / "agents").glob("*.md")):
    check(f"agent {a.stem}: name", f"name: {a.stem}" in front(a))
for r in sorted((CL / "rules").glob("*.md")):
    pats = re.findall(r'^\s+- "([^"]+)"', front(r), re.M)
    plain = [x for x in pats if not x.startswith(".claude/worktrees/")]
    twins = [x for x in pats if x.startswith(".claude/worktrees/*/")]
    check(f"rule {r.stem}: paths with worktree twins, 15-35 lines",
          plain and len(twins) >= 1 and 15 <= lines(r) <= 35, (len(plain), len(twins), lines(r)))

settings = json.loads((CL / "settings.json").read_text(encoding="utf-8"))
check("settings.json: worktree.baseRef, claudeMdExcludes", settings["worktree"]["baseRef"] == "head" and settings["claudeMdExcludes"])
scripts = []
for ev, groups in settings["hooks"].items():
    for g in groups:
        for h in g["hooks"]:
            rel = re.search(r"\.claude/hooks/[\w.-]+\.sh", h["command"]).group(0)
            scripts.append(rel)
            check(f"hook {ev}: {rel} is executable", os.access(REPO / rel, os.X_OK))
check("the four hooks are wired", sorted(scripts) == sorted(f".claude/hooks/{n}.sh" for n in
      ("session-context", "bash-guard", "text-width", "worker-stop")), scripts)
for p in sorted((CL / "hooks").glob("*.sh")) + [REPO / "tools/gx/run_tests.sh"]:
    r = run(["bash", "-n", str(p)])
    check(f"bash -n {p.name}", r.returncode == 0, r.stderr.strip())

# ------------------------------------------------------------------------------------------------ bash-guard
GUARD = str(CL / "hooks/bash-guard.sh")
HAVE_JQ = shutil.which("jq") is not None
check("jq is installed (the hooks fail open without it)", HAVE_JQ)


def guard(cmd, agent=None, env=None):
    j = {"tool_name": "Bash", "tool_input": {"command": cmd}}
    if agent:
        j["agent_type"] = agent
        j["agent_id"] = "a1b2c3"
    r = run(["bash", GUARD], json.dumps(j), env)
    out = r.stdout.strip()
    denied = bool(out) and json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "deny"
    return r.returncode, denied, out


PLAYED = "/var/tmp/gx/zz_played.gbc"
scratch = tempfile.mkdtemp(prefix="claude_setup_", dir=TMPROOT)  # outside any checkout, not under /tmp
cases = [
    ("pkill -f denied", "pkill -f pokered_debug", None, True),
    ("killall denied", "killall python3", None, True),
    ("kill by PID passes", "kill 12345", None, False),
    ("pgrep -f in a while loop denied", "while pgrep -f /var/tmp/gx/x; do sleep 5; done", None, True),
    ("pgrep -f in a multi-line until loop denied", "until ! pgrep -f foo\ndo sleep 1\ndone", None, True),
    ("pgrep outside a loop passes", "pgrep -f foo | head -1", None, False),
    ("a .py run by bash denied", "bash tools/gx/bank_space.py 2>&1 | head -5", None, True),
    ("a .py run by sh after cd denied", "cd x && sh run.py", None, True),
    ("python3 on a .py passes", "python3 tools/gx/bank_space.py", None, False),
    ("bash on a .sh with .py arguments passes", "bash tools/gx/run_tests.sh tools/gx/tests/x/a.py", None, False),
    ("an unbounded wait on a log denied", 'until grep -q "ALL OK" /var/tmp/gx/x.log; do sleep 5; done', None, True),
    ("a wait loop under timeout passes", "timeout 600 bash -c 'until [ -s x.out ]; do sleep 5; done'", None, False),
    ("a wait on a PID passes", "while kill -0 123 2>/dev/null; do sleep 5; done", None, False),
    ("a while-read loop without sleep passes", "ps -eo pid | while read p; do echo $p; done", None, False),
    ("GX_WORKDIR inside a script's string passes", "python3 - <<EOF\nt = f\"GX_WORKDIR={REPO}/w\"\nEOF", None, False),
    ("env GX_WORKDIR under /tmp denied", "env GX_WORKDIR=/tmp/x tools/gx/run_tests.sh a.py", None, True),
    ("Co-Authored-By in a commit denied", 'git commit -m "x\n\nCo-Authored-By: Claude <noreply@anthropic.com>"', None, True),
    ("Claude-Session in a tag denied", 'git tag -a gx-1 -m "x Claude-Session: y"', None, True),
    ("Generated with in a PR denied", 'gh pr create --body "Generated with [Claude Code](x)"', None, True),
    ("a clean commit passes", 'git commit -m "Fix the box width"', None, False),
    ("subagent git push denied", "git push origin x", "gx-worker", True),
    ("subagent git rebase denied", "git -C /x rebase main", "gx-worker", True),
    ("coordinator git push passes", "git push origin x", None, False),
    ("GX_WORKDIR=/tmp denied", "GX_WORKDIR=/tmp/w tools/gx/run_tests.sh a.py", None, True),
    ("GX_WORKDIR inside the checkout denied", f"GX_WORKDIR={CHECKOUT}/w tools/gx/run_tests.sh a.py", None, True),
    ("GX_WORKDIR relative denied", "GX_WORKDIR=work tools/gx/run_tests.sh a.py", None, True),
    ("GX_WORKDIR outside any checkout passes", f"GX_WORKDIR={scratch}/w tools/gx/run_tests.sh a.py", None, False),
    ("git status passes", "git status", None, False),
    ("make passes", "make -j4", None, False),
]
for name, cmd, agent, want in cases:
    rc, denied, out = guard(cmd, agent)
    check(f"bash-guard: {name}", rc == 0 and denied == want, out[:100])
rc, denied, _ = guard(f"cp pokered.gbc {PLAYED}", env={"GX_PLAYED_ROM": PLAYED})
check("bash-guard: a copy to the played ROM denied", rc == 0 and denied)
rc, denied, _ = guard(f"cp pokered.gbc {PLAYED}", env={"GX_PLAYED_ROM": ""})
check("bash-guard: no-op when GX_PLAYED_ROM is unset", rc == 0 and not denied)
rc, denied, _ = guard(f"ls {PLAYED}", env={"GX_PLAYED_ROM": PLAYED})
check("bash-guard: reading the played ROM passes", rc == 0 and not denied)
r = run(["bash", GUARD], "not json")
check("bash-guard: garbage input fails open", r.returncode == 0 and not r.stdout.strip())

# ------------------------------------------------------------------------------------------------ text-width
def git(cwd, *a):
    return run(["git", "-C", str(cwd), *a])


tmp = pathlib.Path(tempfile.mkdtemp(prefix="claude_setup_proj_", dir=TMPROOT))
try:
    proj = tmp / "proj"
    (proj / "tools/gx").mkdir(parents=True)
    (proj / "constants").mkdir()
    (proj / "text").mkdir()
    shutil.copy(REPO / "tools/gx/check_text.py", proj / "tools/gx/check_text.py")
    shutil.copy(REPO / "constants/charmap.asm", proj / "constants/charmap.asm")
    (proj / "tools/gx/check_text_baseline.txt").write_text("")
    git(proj, "init", "-q")
    TW = str(CL / "hooks/text-width.sh")

    def width(body, name="t.asm"):
        f = proj / "text" / name
        f.write_text(body)
        j = {"tool_name": "Write", "tool_input": {"file_path": str(f)}}
        return run(["bash", TW], json.dumps(j))

    r = width("_Wide::\n\ttext \"ABCDEFGHIJKLMNOPQRS\"\n\tdone\n")
    check("text-width: a 19-tile line exits 2", r.returncode == 2 and "t.asm" in r.stderr and len(r.stderr.splitlines()) <= 6, (r.returncode, r.stderr[:120]))
    r = width("_Fit::\n\ttext \"ABCDEFGHIJKLMNOPQR\"\n\tdone\n")
    check("text-width: an 18-tile line exits 0", r.returncode == 0, (r.returncode, r.stderr[:120]))
    r = run(["bash", TW], json.dumps({"tool_name": "Write", "tool_input": {"file_path": str(proj / "README.md")}}))
    check("text-width: a non-asm file is skipped", r.returncode == 0)

    # ---------------------------------------------------------------------------------------- worker-stop
    STOP = str(CL / "hooks/worker-stop.sh")
    wt = tmp / "proj/.claude/worktrees/agent-abc123"
    wt.mkdir(parents=True)
    git(wt, "init", "-q")
    env = {"CLAUDE_PROJECT_DIR": str(proj)}

    def stop(**kw):
        j = {"hook_event_name": "SubagentStop", "agent_type": "gx-worker", "agent_id": "abc123"}
        j.update(kw)
        return run(["bash", STOP], json.dumps(j), env)

    r = stop()
    check("worker-stop: a clean worktree does not block", r.returncode == 0 and not r.stdout.strip())
    (wt / "a.asm").write_text("x\n")
    r = stop()
    out = json.loads(r.stdout) if r.stdout.strip() else {}
    check("worker-stop: a dirty worktree blocks, naming the file", out.get("decision") == "block" and "a.asm" in out.get("reason", ""), r.stdout[:120])
    r = stop(stop_hook_active=True)
    check("worker-stop: stop_hook_active lets it stop", r.returncode == 0 and not r.stdout.strip())
    r = stop(agent_id="nope")
    check("worker-stop: an unknown agent does not block", r.returncode == 0 and not r.stdout.strip())

    # ------------------------------------------------------------------------------------------ session-context
    r = run(["bash", str(CL / "hooks/session-context.sh")], "{}", {"CLAUDE_PROJECT_DIR": str(CHECKOUT)})
    check("session-context: at most 6 lines, starts with GX:", r.returncode == 0 and r.stdout.startswith("GX: ") and len(r.stdout.splitlines()) <= 6, r.stdout[:120])
    r = run(["bash", str(CL / "hooks/session-context.sh")], "{}", {"CLAUDE_PROJECT_DIR": str(tmp / "nowhere")})
    check("session-context: outside a repository prints nothing", r.returncode == 0 and not r.stdout.strip())

    # ------------------------------------------------------------------------------------------ run_tests.sh guard
    RT = str(REPO / "tools/gx/run_tests.sh")
    for name, wd, want in (("/tmp", "/tmp/claude_setup_wd", 2), ("a checkout", str(CHECKOUT / "claude_setup_wd"), 2), ("a scratch directory", str(tmp / "scratch"), 0)):
        r = run(["bash", RT, str(REPO / "tools/gx/tests/tooling/_none.py")], env={"GX_PYTHON": "/bin/true", "GX_WORKDIR": wd, "GX_JOBS": "1"})
        if want == 2:
            check(f"run_tests.sh refuses GX_WORKDIR in {name}", r.returncode == 2 and "GX_WORKDIR" in r.stderr, (r.returncode, r.stderr[:100]))
        else:
            check(f"run_tests.sh accepts GX_WORKDIR in {name}", r.returncode != 2 and "GX_WORKDIR" not in r.stderr, (r.returncode, r.stderr[:100]))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(scratch, ignore_errors=True)
    shutil.rmtree("/tmp/claude_setup_wd", ignore_errors=True)
    shutil.rmtree(CHECKOUT / "claude_setup_wd", ignore_errors=True)
    if CHECKOUT != REPO:
        shutil.rmtree(CHECKOUT, ignore_errors=True)

sys.exit(0 if ok else 1)
