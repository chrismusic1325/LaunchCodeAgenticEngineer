# Module 1 resubmission evidence
Assignments: 1.1 Exercise 2 Build a Sandbox; 1.2 Exercise 1 Two Parallel Agent Sessions; Module 1 Lab Parallel Sandboxed Agents.

There are two kinds of evidence here. They ran in different places and must not be conflated.

## A. Docker-based verification (GitHub Actions, Linux runner) — NOT agent sessions
`bash module_1/resubmission/verify_sandbox.sh` (workflow `.github/workflows/module1-resubmission.yml`) builds the course Dockerfile and checks the sandbox *inside Docker containers*: separate Git worktrees, separate named volumes, `--network none`, `--cap-drop ALL`, no credentials, read-only mount write denial, an actual HTTP `curl`, named-volume isolation, staged diffs and Git scope assertions. Its "Session A / Session B" tasks are **deterministic scripted replays** (`session_a/test_module_x.py`, `session_b/document.py`), **not Claude invocations**. Evidence is uploaded as the `module1-sandbox-evidence` Actions artifact. Predeclared thresholds: all five unittest methods pass; documentation AST unchanged except docstrings; exact allowed file lists; curl exits zero; denied read-only write; sentinel survives restart; sentinel cannot cross volumes/workspaces. Any failure exits nonzero.

## B. Live, authenticated Claude Code sessions (HOST-based, NOT in Docker)
Docker is not installed on the machine used for these runs, so **these sessions ran directly on the Windows host**, each in its own `git worktree` (separate working directories and branches). They were **not** run inside the Docker sandbox, do not use its mounts/volumes/`--network none`, and are not evidence of container isolation. Isolation here is limited to: separate worktrees, separate Claude sessions (distinct session IDs, `--no-session-persistence`), tool allow-list `Read,Write,Edit,Glob,Grep,Bash(python:*)`.

Run: `python module_1/resubmission/live/run_parallel_sessions.py module_1/resubmission/live/evidence haiku`
(model `claude-haiku-5-5`; both sessions launched concurrently in two threads).

| | Session A (tests for `module_x.py`) | Session B (docstrings `module_y.py` + README) |
|---|---|---|
| Session ID | d52040d2-1c18-4555-ab08-63af1238334d | a5d70073-30c6-418c-a671-49ddb51dad4d |
| Wall time | 84.7 s | 104.6 s |
| Turns | 5 | 9 |
| Tokens: input / output | 10 / 7,212 | 18 / 7,433 |
| Cache create / read tokens | 32,755 / 205,794 | 37,739 / 409,358 |
| Cost reported by runtime | $0.0122 | $0.0154 |
| Files changed | `module_1/test_module_x_live.py` (new) | `module_1/module_y.py`, `module_1/README.md` |

Results (`live/evidence/summary.json`): the sessions overlapped in time; scope assertions passed for both (A touched only the new test file, B only the two allowed files); B's module AST is identical to the original once docstrings are removed; A's 86 tests pass when run independently (`session-a-independent-test-run.txt`, "Ran 86 tests ... OK"); after committing both worktree branches and merging them, the merged tree's tests pass. Raw runtime JSON envelopes (`session-*-envelope.json`), Git diffs (`session-*.diff`) and stderr are preserved in `live/evidence/`.

Observation: Session B's runtime recorded one permission denial (`permission_denials` in its envelope): it tried a `git show HEAD:...` Bash command that the allow-list did not permit; it still completed the task with allowed tools. This is preserved, not hidden.

Not claimed: no Docker container ran any Claude session; token figures are those reported by the Claude runtime for these runs only.

Existing historical MediaVault lab worktree evidence is in the separate harness repository `docs/lab/task1/worktree-evidence.md` and `docs/lab/task2/worktree-evidence.md`; these sample tasks are different from those runs. Never submit real credential files.
