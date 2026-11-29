#!/usr/bin/env bash
# Every suite and linter in AGENTS.md "Commands", in order; stops at the first
# failure. MUTANTS=0 skips the mutation run (the slow step); MUTANTS_SINCE=<commit>
# runs only the mutants whose target file changed since that commit.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# Every test and engine run uses a temporary data folder and writes no bytecode
# (tests/helpers.py refuses to run otherwise).
scratch=$(mktemp -d -t vitruvian-check-XXXXXX)
short=""
trap 'rm -rf "$scratch" ${short:+"$short"}' EXIT
export VITRUVIAN_HOME=$scratch/home PYTHONDONTWRITEBYTECODE=1

step() { printf '\n== %s\n' "$*"; }

step ruff
# the pinned ruff from uv's cache: through uvx, or, where a newer uvx can't resolve it offline (round 36), the cached
# 0.16.6 itself, never another version
ruff=(uvx --offline ruff@0.16.6)
if ! "${ruff[@]}" --version >/dev/null 2>&1; then
  ruff=()
  for cached in "${XDG_CACHE_HOME:-$HOME/.cache}"/uv/archive-v0/*/bin/ruff; do
    if [[ -x $cached && $("$cached" --version 2>/dev/null) == "ruff 0.16.6" ]]; then ruff=("$cached"); break; fi
  done
  ((${#ruff[@]})) || { echo "ruff 0.16.6 is not in uv's cache"; exit 1; }
fi
"${ruff[@]}" check python/ tests/ tools/
"${ruff[@]}" format --check python/ tests/ tools/
step python tests
(cd tests && /usr/bin/python3 -B -m unittest discover -s . -t .)
if [[ -d qml ]] && command -v quickshell >/dev/null 2>&1; then
  step layout at a short and a long data folder
  # a path's length decides where it breaks, and the layout rules read paths as painted: the suite's own TMPDIR hid
  # a short path split across two lines (round 49b, R49b-6), and CI has no shell to run these. So every module that
  # measures the layout rules runs again with the bench's folder, and the data folder in it, under /tmp and under a
  # long TMPDIR of ordinary names (round 50)
  mapfile -t layout < <(grep -l 'rig.layout(' tests/test_*.py | xargs -n1 basename | sed 's/\.py$//')
  short=$(mktemp -d /tmp/vitruvian-layout-XXXXXX)
  long=$scratch/$(printf 'a-long-folder/%.0s' {1..8})
  mkdir -p "$long"
  for where in /tmp "$long"; do
    echo "layout under $where"
    home=$([[ $where == /tmp ]] && echo "$short" || echo "$long")/home
    TMPDIR=$where VITRUVIAN_HOME=$home /usr/bin/python3 -B tools/parallel_tests.py --jobs 4 --timeout 3000 "${layout[@]}"
  done
fi
if command -v uv >/dev/null 2>&1; then
  step python 3.12 tests
  # the oldest Python the engine runs on, the engine too, a process per module in GitHub's C.UTF-8 and UTC, as CI runs
  # it: a check only on this machine's 3.14 and locale passed what CI failed (round 49b, D450). uv keeps the 3.12 it
  # fetches the first time in its own folder; nothing is installed. Here the shell's own tests run too, a layout module
  # 15 minutes, so a module has 50, never CI's 15
  py312=$(cd "$scratch" && uv run --python 3.12 --no-project python3 -c 'import sys; print(sys.executable)')
  env -u LC_ALL -u LC_MEASUREMENT LANG=C.UTF-8 TZ=UTC \
    "$py312" -B tools/parallel_tests.py --jobs 4 --slowest 5 --timeout 3000 --engine-python "$py312"
fi
if [[ ${MUTANTS:-1} != 0 && -f tools/mutants.py ]]; then
  step mutants
  /usr/bin/python3 -B tools/mutants.py ${MUTANTS_SINCE:+--since "$MUTANTS_SINCE"}
fi
if [[ -d qml ]]; then
  step qmllint
  imports=$(tools/lint-imports.sh 2>"$scratch/lint-imports.err")
  cat "$scratch/lint-imports.err"
  # a shell file that differs from what the repo was linted against fails, never passes named (round 36)
  if grep -qE 'FAILED|differs' "$scratch/lint-imports.err"; then
    echo "qmllint: the installed shell differs from lint/SHELL_SUMS; lint against it, then tools/lint-imports.sh --refresh"
    exit 1
  fi
  /usr/lib/qt6/bin/qmllint -I "$imports" qml/*.qml qml/views/*.qml
  step qmlformat
  fail=0
  for f in qml/*.qml qml/views/*.qml; do
    /usr/lib/qt6/bin/qmlformat "$f" | cmp -s - "$f" || { echo "needs formatting: $f"; fail=1; }
  done
  ((fail == 0))
  step validate
  omarchy plugin validate .
fi
step no bytecode
if find . -name __pycache__ -not -path './.git/*' | grep -q .; then
  echo "found __pycache__"; exit 1
fi
printf '\nALL GREEN\n'
