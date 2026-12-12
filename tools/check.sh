#!/usr/bin/env bash
# Every suite and linter in AGENTS.md "Commands", in order; stops at the first
# failure. MUTANTS=0 skips the mutation run (the slow step); MUTANTS_SINCE=<commit>
# runs only the mutants whose target file changed since that commit; JOBS (8) is how
# many test modules run at a time.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# Every test and engine run uses a temporary data folder and writes no bytecode
# (tests/helpers.py refuses to run otherwise).
scratch=$(mktemp -d -t vitruvian-check-XXXXXX)
ci_user=
trap 'rm -rf "$scratch" ${ci_user:+"$ci_user"}' EXIT
# everything this check starts carries its name: the last step finds an offscreen Quickshell it left running
export VITRUVIAN_HOME=$scratch/home PYTHONDONTWRITEBYTECODE=1 VITRUVIAN_CHECK=$scratch

# CI's HOME, outside every temporary folder as a runner's own is: with TMPDIR unset or /tmp the scratch folder is in
# one, a path under a HOME there read as scratch, and two tests failed on both Pythons (round 53, R53-3)
ci_home() {
  local state=${XDG_STATE_HOME:-$HOME/.local/state}
  mkdir -p "$state"
  mktemp -d -p "$state" vitruvian-ci-home-XXXXXX
}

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
step python tests, a process per module, with the shell
# every module on Omarchy's own Python, the shell, the agent and uv on PATH, JOBS at a time, each in a TMPDIR and data
# folder of its own under /tmp: the shell's journeys and their layout rules run here at a short data folder's path, as
# a real ~/.local/share/vitruvian is (round 49b, R49b-6). One process ran them all in 7,200 s (round 51); no module needs
# one alone since the timing tests read what the machine's load can't move (round 52, D460 to D462)
jobs=${JOBS:-8}
# ordered by the record of a run with the shell: CI's has each journey at the second it takes to skip with none
order=(--durations tests/durations-shell.json)
TMPDIR=/tmp /usr/bin/python3 -B tools/parallel_tests.py --jobs "$jobs" --slowest 5 --timeout 3000 "${order[@]}"
if [[ -d qml ]] && command -v quickshell >/dev/null 2>&1; then
  step layout at a long data folder
  # a path's length decides where it breaks, and the layout rules read paths as painted: the step above runs every
  # module that measures them at a short data folder, and this one again under a long TMPDIR of ordinary names (round 50)
  mapfile -t layout < <(grep -l 'rig.layout(' tests/test_*.py | xargs -n1 basename | sed 's/\.py$//')
  long=$scratch/$(printf 'a-long-folder/%.0s' {1..8})
  mkdir -p "$long"
  TMPDIR=$long VITRUVIAN_HOME=$long/home /usr/bin/python3 -B tools/parallel_tests.py --jobs "$jobs" --timeout 3000 \
    "${order[@]}" "${layout[@]}"
fi
if [[ -f .github/workflows/ci.yml ]]; then
  step CI on 4 CPUs, both Pythons, projected onto GitHub
  # GitHub's 4 vCPUs ran CI's test step in up to 2.3 times this machine's 4-CPU rehearsal, and in up to 32 of its 45
  # minutes (round 51, D456). So CI's command runs here as GitHub runs it: no shell, agent or uv on PATH, an empty HOME,
  # TMPDIR=/tmp, C.UTF-8, UTC, 4 at a time, a module 15 minutes. Both of its Pythons, side by side as GitHub runs them
  # (round 52, D462): the newest with its engine on it, on the 4 fast cores where a run can be pinned, and each of
  # ci.yml's shards, projected onto GitHub from its times, must end in half its job's timeout; and the oldest the engine
  # runs on, 3.12, uv's, with its engine on 3.12.3, Ubuntu's own (D450), on 8 of the slower cores, off the fast ones'
  # measure. uv keeps the Pythons it fetched once in its own folder
  mkdir -p "$scratch/ci-bin"
  ci_user=$(ci_home)
  # the runner's session folder, in which no Quickshell ever ran: never the desktop's, where the live shell's are, and
  # where a cleanup that needed them passed while it failed on GitHub (round 56)
  mkdir -m 700 "$ci_user/run"
  for tool in /usr/bin/*; do
    case ${tool##*/} in claude | hyprctl | omarchy | omarchy-* | python | qs | quickshell | uv | uvx) continue ;; esac
    ln -s "$tool" "$scratch/ci-bin/"
  done
  ci() {
    env -i HOME="$ci_user" XDG_RUNTIME_DIR="$ci_user/run" USER="$USER" LOGNAME="$USER" PATH="$scratch/ci-bin" \
      LANG=C.UTF-8 TZ=UTC TMPDIR=/tmp VITRUVIAN_HOME="$scratch/ci-home-$1" PYTHONDONTWRITEBYTECODE=1 "${@:2}"
  }
  # each run asks for its CPUs as it starts and runs unpinned where the kernel refuses them: the power daemon parked
  # the eight between a try and the run, and the run died before a test (round 53, R53-4)
  newest=(/usr/bin/python3 -I -B tools/pinned.py 0-3) oldest=(/usr/bin/python3 -I -B tools/pinned.py 4-11)
  ci 3x "${newest[@]}" /usr/bin/python3 -B tools/parallel_tests.py --jobs 4 --slowest 5 --engine-python /usr/bin/python3 \
    --ci-budget >"$scratch/ci-3x.log" 2>&1 &
  newest_pid=$!
  oldest_ok=1
  if command -v uv >/dev/null 2>&1; then
    py312=$(cd "$scratch" && uv run --python 3.12 --no-project python3 -c 'import sys; print(sys.executable)')
    engine312=$(cd "$scratch" && uv python find 3.12.3 2>/dev/null || echo "$py312")
    ci 312 "${oldest[@]}" "$py312" -B tools/parallel_tests.py --jobs 4 --slowest 5 --engine-python "$engine312" \
      >"$scratch/ci-312.log" 2>&1 || oldest_ok=0
    printf '\n-- 3.12, its engine on %s\n' "$engine312"
    cat "$scratch/ci-312.log"
  fi
  newest_ok=1
  wait "$newest_pid" || newest_ok=0
  printf '\n-- the newest Python, its engine on it\n'
  cat "$scratch/ci-3x.log"
  ((oldest_ok && newest_ok))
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
step no offscreen Quickshell or stand-in left
# a Quickshell that crashed starts itself again outside its bench's timeout: one this check started and left is ended,
# and fails the check (round 52 left 32 running for half a day)
tools/qs-left.sh "VITRUVIAN_CHECK=$scratch" --stop
step no bytecode
if find . -name __pycache__ -not -path './.git/*' | grep -q .; then
  echo "found __pycache__"; exit 1
fi
printf '\nALL GREEN\n'
