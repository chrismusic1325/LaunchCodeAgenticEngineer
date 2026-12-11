#!/usr/bin/env bash
set -euo pipefail
ROOT=$(git rev-parse --show-toplevel)
cd "$ROOT"
OUT="$ROOT/resubmission-evidence/module1"
mkdir -p "$OUT"
exec > >(tee "$OUT/sandbox-and-parallel.log") 2>&1
RUN_ID="lc-${GITHUB_RUN_ID:-$}"
TMP=$(mktemp -d)
A="$TMP/a"; B="$TMP/b"; VA="$RUN_ID-a"; VB="$RUN_ID-b"
cleanup(){
  docker rm -f "$RUN_ID-a" "$RUN_ID-b" 2>/dev/null || true
  docker volume rm "$VA" "$VB" 2>/dev/null || true
  git worktree remove --force "$A" 2>/dev/null || true
  git worktree remove --force "$B" 2>/dev/null || true
  rm -rf "$TMP"
}
trap cleanup EXIT
echo "BASE $(git rev-parse HEAD)"
docker version
docker build -t launchcode-module1-resubmission module_1
git worktree add --detach "$A" HEAD
git worktree add --detach "$B" HEAD
docker volume create "$VA"
docker volume create "$VB"
for role in a b; do
  if [[ "$role" == a ]]; then W="$A"; V="$VA"; else W="$B"; V="$VB"; fi
  # Initialize only the empty named volume, then run tasks as the host workspace owner.
  docker run --rm --network none --mount "type=volume,src=$V,dst=/claude-auth" --entrypoint /bin/sh launchcode-module1-resubmission -c "chown $(id -u):$(id -g) /claude-auth"
  docker run -d --name "$RUN_ID-$role" --user "$(id -u):$(id -g)" -e HOME=/tmp --network none --cap-drop ALL --security-opt no-new-privileges --mount "type=bind,src=$W/module_1,dst=/workspace" --mount "type=volume,src=$V,dst=/claude-auth" --entrypoint /bin/sh launchcode-module1-resubmission -c 'sleep 600'
  docker inspect --format '{{json .Mounts}} {{.HostConfig.NetworkMode}}' "$RUN_ID-$role"
  docker exec "$RUN_ID-$role" sh -c 'pwd; python --version; command -v claude; command -v curl; command -v git'
done
docker exec "$RUN_ID-a" sh -c 'echo A > /claude-auth/session-marker; echo A > /workspace/.session-marker'
docker exec "$RUN_ID-b" sh -c 'test ! -e /claude-auth/session-marker; test ! -e /workspace/.session-marker; echo B > /claude-auth/session-marker'
docker exec "$RUN_ID-a" sh -c 'test "$(cat /claude-auth/session-marker)" = A; rm /workspace/.session-marker'
echo "PASS independent bind mounts and named volumes"
docker exec "$RUN_ID-a" sh -c 'python -m http.server 8501 --bind 127.0.0.1 >/tmp/smoke-http.log 2>&1 & pid=$!; trap "kill $pid" EXIT; for i in 1 2 3 4 5; do if curl --fail --silent http://127.0.0.1:8501/README.md >/dev/null; then echo "PASS curl HTTP smoke"; exit 0; fi; sleep 1; done; exit 1'
docker run --rm --network none --mount "type=bind,src=$A/module_1,dst=/workspace,readonly" --entrypoint /bin/sh launchcode-module1-resubmission -c 'if touch /workspace/should-not-exist; then exit 1; else echo "PASS read-only mount denied write"; fi'
test ! -e "$A/module_1/should-not-exist"
# Deterministic task replays, not authenticated Claude sessions.
docker exec "$RUN_ID-a" sh -c 'cp resubmission/session_a/test_module_x.py test_module_x_resubmission.py; python -m unittest -v test_module_x_resubmission' >"$OUT/session-a.log" 2>&1 & PA=$!
docker exec "$RUN_ID-b" sh -c 'python resubmission/session_b/document.py' >"$OUT/session-b.log" 2>&1 & PB=$!
wait "$PA"; wait "$PB"
cat "$OUT/session-a.log" "$OUT/session-b.log"
git -C "$A" add module_1/test_module_x_resubmission.py
git -C "$B" add module_1/module_y.py module_1/README.md
git -C "$A" diff --cached --check
git -C "$B" diff --cached --check
test "$(git -C "$A" diff --cached --name-only)" = module_1/test_module_x_resubmission.py
test "$(git -C "$B" diff --cached --name-only | sort)" = "$(printf '%s\n' module_1/README.md module_1/module_y.py)"
for role in a b; do
  if [[ "$role" == a ]]; then W="$A"; else W="$B"; fi
  git -C "$W" status --short >"$OUT/session-$role-status.txt"
  git -C "$W" diff --cached >"$OUT/session-$role.diff"
  git -C "$W" rev-parse HEAD >"$OUT/session-$role-base.txt"
done
docker rm -f "$RUN_ID-a"
docker run --rm --network none --mount "type=volume,src=$VA,dst=/claude-auth" --entrypoint /bin/sh launchcode-module1-resubmission -c 'test "$(cat /claude-auth/session-marker)" = A; echo "PASS named-volume persistence across containers"'
echo "PASS scoped parallel work, tests, git diffs, sandbox smoke and persistence"
