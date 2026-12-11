# Module 1 resubmission evidence
Assignments: 1.1 Exercise 2 Build a Sandbox; 1.2 Exercise 1 Two Parallel Agent Sessions; Module 1 Lab Parallel Sandboxed Agents.
Run bash module_1/resubmission/verify_sandbox.sh from the repository root on a Docker-enabled Linux runner. Uses the existing course Dockerfile, separate Git worktrees, separate named volumes, no external network during tasks, no credentials, readonly mount denial, actual HTTP curl, restart persistence, parallel test/documentation tasks, staged diffs, git scope assertions. Test/documentation task replays are deterministic and explicitly not authenticated Claude invocations; a real model-agent session remains necessary if the original rubric requires it.

Predeclared thresholds: all five unittest methods pass; documentation AST unchanged except docstrings; exact allowed file lists; curl exits zero; denied readonly write; named-volume sentinel survives restart; sentinel cannot cross volumes/workspaces. Any failure exits nonzero. Evidence is saved under resubmission-evidence/module1 and uploaded in GitHub Actions. Never submit real credential files.

Existing historical MediaVault lab worktree evidence is in the separate harness repository docs/lab/task1/worktree-evidence.md and docs/lab/task2/worktree-evidence.md. Do not represent these deterministic sample tasks as those original MediaVault lab runs.
