#!/usr/bin/env bash
# Reproduces docs/integrations/without-spec-kit.md in a temporary git repo with no Spec Kit.
# Needs Python 3.10+, git, and Telosmith >= 0.5.0 importable as `python3 -m aec`
# (pip install, or PYTHONPATH=<checkout>/src). Takes a few seconds. Offline when run from a Telosmith
# checkout; with a pip-installed aec, `aec init` asks GitHub (git ls-remote or fetch) for the commit it pins.
#
# Exit status: 0 only when every step ran and every step that is meant to exit non-zero (an impact report,
# the blocking pre-commit, the edited-in-place guard) exited with exactly the status shown below. Any other
# failure, in setup or in a step, stops the demo with a non-zero status and a line on stderr.
set -euo pipefail
trap 'rc=$?; echo "run.sh: unexpected exit $rc at line $LINENO" >&2' ERR
fail() { echo "run.sh: $*" >&2; exit 1; }
# step WANT LINE CMD...: run CMD, print LINE with its exit status in place of %s, and stop unless the
# status is WANT. An expected non-zero status (a hook's report, a veto) is shown and the demo goes on.
step() {
  local want=$1 line=$2 rc=0; shift 2
  "$@" || rc=$?
  printf "$line\n" "$rc"
  [ "$rc" -eq "$want" ] || fail "expected exit $want, got $rc: $*"
}
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
git init -q -b main "$work/origin.git" --bare
cp -R "$here/project" "$work/shop" && cd "$work/shop"
git init -q -b main && git config user.email demo@example.invalid && git config user.name Demo
python3 -m aec init . --owner "Ada" >/dev/null           # keeps the shipped records; adds edges, snippets
mkdir -p .claude && cp .aec/snippets/claude-settings.json .claude/settings.json
cp "$here/pre-commit" "$here/pre-push" .git/hooks/ && chmod +x .git/hooks/pre-*
git add -A && git commit -qm base && git remote add origin "$work/origin.git" && git push -q origin main 2>/dev/null
git remote set-head origin main

echo "== check"; python3 -m aec check .aec/records.jsonl --edges .aec/edges.jsonl
HOOK=$(python3 -c "import json; print(json.load(open('.claude/settings.json'))['hooks']['PostToolUse'][0]['hooks'][0]['command'])")
run_hook() { CLAUDE_PROJECT_DIR=$PWD bash -c "$HOOK"; }
hook() { step "$1" "exit %s" run_hook; }    # the hook exits 2 when it has a report for the agent
echo "== hook, clean tree"; hook 0
echo "== hook, clamp edited (pointer)"; sed -i.bak 's/max(0.0, /max(0, /' shop/pricing.py; rm shop/pricing.py.bak; hook 2
git checkout -q shop/pricing.py
echo "== hook, LIMIT edited (two hops: silent at default depth)"; sed -i.bak 's/LIMIT = 1000.0/LIMIT = 100.0/' shop/pricing.py; rm shop/pricing.py.bak; hook 0
git checkout -q shop/pricing.py
echo "== hook, RATE edited (module link)"; sed -i.bak 's/RATE = 0.08/RATE = 0.07/' shop/tax.py; rm shop/tax.py.bak; hook 2
git checkout -q shop/tax.py

git checkout -q -b feature
sed -i.bak 's/pct \/ 100)/pct \/ 100.0)/' shop/pricing.py; rm shop/pricing.py.bak; git add -A
echo "== pre-commit, blocking mode"; step 1 "commit exit %s" env TELOSMITH_BLOCK=1 git commit -qm "float pct"   # the veto
echo "== pre-commit, report-only"; step 0 "commit exit %s" git commit -qm "float pct"
echo "== pre-push"; step 0 "push exit %s" git push -q origin feature

echo "== CI impact step (job summary written to a file)"
AEC_BASE=$(git rev-parse origin/main); export GITHUB_STEP_SUMMARY="$work/summary.md" AEC_BASE
python3 -m aec edges . -o .aec/edges.jsonl >/dev/null
python3 - <<'PY' > "$work/ci_step.sh"
y = open('.aec/snippets/aec-ci.yml').read().split('run: |\n', 1)[1]
print('\n'.join(l[10:] for l in y.splitlines()))
PY
step 0 "step exit %s" bash -c 'bash "$1" >/dev/null' _ "$work/ci_step.sh"; cat "$GITHUB_STEP_SUMMARY"
# The CI snippet is report-only and exits 0 even when it skips or its report errors (by design: a code change
# is not a CI failure), so its status proves nothing here. Check that the report itself ran to its summary.
grep -q "^## Telosmith code-impact" "$GITHUB_STEP_SUMMARY" && grep -Eq "^[0-9]+ affected, " "$GITHUB_STEP_SUMMARY" ||
  fail "CI impact step: the job summary has no completed impact report"

echo "== append-only guard"
echo '{"id": "C-1", "version": 2, "type": "claim", "tier": "candidate", "text": "Checkout totals are never negative, including after float pct.", "relations": [{"rel": "depends_on", "to": "R-1@1"}]}' >> .aec/records.jsonl
step 0 "exit %s (appended)" sh "$here/append-only.sh" origin/main
sed -i.bak 's/Checkout totals are never negative\./Checkout totals are always positive./' .aec/records.jsonl; rm .aec/records.jsonl.bak
step 1 "exit %s (edited in place)" sh "$here/append-only.sh" origin/main
