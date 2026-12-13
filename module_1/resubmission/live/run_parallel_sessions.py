"""Run two REAL, authenticated Claude Code sessions in parallel, each in its own git worktree.

Session A: write unit tests for module_x.py (must not touch module_x.py).
Session B: improve docstrings in module_y.py and update README.md (must not touch tests/code).
Records wall-clock overlap, tokens, cost, session ids, diffs and scope assertions.
Usage: python run_parallel_sessions.py <out_dir> [model]
"""
import ast, json, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

REPO = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
OUT = Path(sys.argv[1]).resolve(); OUT.mkdir(parents=True, exist_ok=True)
MODEL = sys.argv[2] if len(sys.argv) > 2 else "haiku"
CLAUDE = shutil.which("claude")
TOOLS = "Read,Write,Edit,Glob,Grep,Bash(python:*),Bash(python3:*)"

PROMPTS = {
 "a": "You are Session A. In this directory, write a comprehensive unittest file named test_module_x_live.py covering every public function in module_x.py (normal cases, boundaries, and every error branch). Run it with `python -m unittest -v test_module_x_live` and fix your tests until they pass. Do NOT modify module_x.py or any other existing file. Finish with a 3-line summary.",
 "b": "You are Session B. In this directory, improve the docstrings of every function in module_y.py (Google style: summary, Args, Returns, Raises where relevant) and add a short 'Reporting utilities' section to README.md describing module_y.py. Do NOT change any executable code, do NOT touch any test files or module_x.py. Verify with `python -c \"import module_y\"`. Finish with a 3-line summary.",
}

def git(*a, cwd=REPO): return subprocess.check_output(["git", *a], cwd=cwd, text=True).strip()

tmp = Path(tempfile.mkdtemp(prefix="lc-live-"))
base = git("rev-parse", "HEAD")
wt = {r: tmp / r for r in "ab"}
for r in "ab":
    git("worktree", "add", "-b", f"live-session-{r}-{int(time.time())}", str(wt[r]), "HEAD")

res = {}
def session(r):
    cwd = wt[r] / "module_1"
    t0 = time.time()
    p = subprocess.run([CLAUDE, "-p", "--output-format", "json", "--model", MODEL, "--allowedTools", TOOLS,
                        "--permission-mode", "acceptEdits", "--no-session-persistence"],
                       input=PROMPTS[r], cwd=cwd, capture_output=True, text=True, timeout=900, encoding="utf-8")
    t1 = time.time()
    (OUT / f"session-{r}-envelope.json").write_text(p.stdout, encoding="utf-8")
    (OUT / f"session-{r}-stderr.txt").write_text(p.stderr, encoding="utf-8")
    env = json.loads(p.stdout)
    res[r] = {"start": t0, "end": t1, "wall_s": round(t1 - t0, 1), "exit": p.returncode, "session_id": env.get("session_id"),
              "usage": env.get("usage"), "cost_usd": env.get("total_cost_usd"), "num_turns": env.get("num_turns"),
              "duration_api_ms": env.get("duration_api_ms"), "model_usage": env.get("modelUsage"),
              "permission_denials": env.get("permission_denials"), "result": env.get("result")}

th = [threading.Thread(target=session, args=(r,)) for r in "ab"]
[t.start() for t in th]; [t.join() for t in th]

def strip_docs(src):
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
           and isinstance(getattr(n.body[0], "value", None), ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body.pop(0)
            if not n.body: n.body.append(ast.Pass())
    return ast.dump(tree)

checks = {}
for r in "ab":
    git("add", "-A", cwd=wt[r])
    names = sorted(git("diff", "--cached", "--name-only", cwd=wt[r]).splitlines())
    (OUT / f"session-{r}.diff").write_text(git("diff", "--cached", cwd=wt[r]), encoding="utf-8")
    checks[f"{r}_changed_files"] = names
checks["a_scope_ok"] = checks["a_changed_files"] == ["module_1/test_module_x_live.py"]
checks["b_scope_ok"] = set(checks["b_changed_files"]) <= {"module_1/module_y.py", "module_1/README.md"} and "module_1/module_y.py" in checks["b_changed_files"]
old_y = (REPO / "module_1/module_y.py").read_text(encoding="utf-8"); new_y = (wt["b"] / "module_1/module_y.py").read_text(encoding="utf-8")
checks["b_ast_unchanged_except_docstrings"] = strip_docs(old_y) == strip_docs(new_y)
t = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_module_x_live"], cwd=wt["a"] / "module_1", capture_output=True, text=True)
(OUT / "session-a-independent-test-run.txt").write_text(t.stdout + t.stderr, encoding="utf-8")
checks["a_independent_unittest_exit"] = t.returncode
checks["a_independent_unittest_summary"] = (t.stderr.strip().splitlines() or [""])[-1]
a, b = res["a"], res["b"]
checks["overlap_seconds"] = round(max(0, min(a["end"], b["end"]) - max(a["start"], b["start"])), 1)
checks["distinct_session_ids"] = a["session_id"] != b["session_id"]
checks["distinct_worktrees"] = str(wt["a"]) != str(wt["b"])
# Merge both session branches to prove independent work integrates.
for r in "ab": git("commit", "-m", f"live session {r}", cwd=wt[r])
git("checkout", "--detach", git("rev-parse", "HEAD", cwd=wt["a"]), cwd=wt["b"]) if False else None
merge_dir = tmp / "merge"; git("worktree", "add", "--detach", str(merge_dir), git("rev-parse", "HEAD", cwd=wt["a"]))
git("merge", "--no-edit", git("rev-parse", "HEAD", cwd=wt["b"]), cwd=merge_dir)
m = subprocess.run([sys.executable, "-m", "unittest", "test_module_x_live"], cwd=merge_dir / "module_1", capture_output=True, text=True)
checks["merged_tests_exit"] = m.returncode
checks["merged_tests_summary"] = (m.stderr.strip().splitlines() or [""])[-1]
for r in "ab":
    for k in ("start", "end"): pass
summary = {"base_commit": base, "model": MODEL, "host": "Windows, git worktrees (no Docker locally)", "sessions": res, "checks": checks}
checks["all_pass"] = all([checks["a_scope_ok"], checks["b_scope_ok"], checks["b_ast_unchanged_except_docstrings"],
    checks["a_independent_unittest_exit"] == 0, checks["merged_tests_exit"] == 0, checks["distinct_session_ids"], checks["overlap_seconds"] > 0,
    a["exit"] == 0, b["exit"] == 0])
(OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps({"checks": checks, "a": {k: a[k] for k in ("wall_s", "cost_usd", "num_turns")}, "b": {k: b[k] for k in ("wall_s", "cost_usd", "num_turns")}}, indent=2))
for r in ("a", "b"): subprocess.run(["git", "worktree", "remove", "--force", str(wt[r])], cwd=REPO)
subprocess.run(["git", "worktree", "remove", "--force", str(merge_dir)], cwd=REPO)
sys.exit(0 if checks["all_pass"] else 1)
