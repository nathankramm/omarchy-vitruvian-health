#!/usr/bin/env bash
# Prints the import folder for `qmllint -I`: the hand-written stubs in lint/
# plus omarchy-shell's own Commons and Ui files, copied from the installed
# shell (D8; no network). lint/SHELL_SUMS records the files this repo was
# linted against; a file that differs is named on stderr, not hidden.
#
#     qmllint -I "$(tools/lint-imports.sh)" qml/*.qml qml/views/*.qml
#
# VITRUVIAN_LINT_SHELL=<dir> lints against another shell folder. --refresh records the installed shell's files in
# lint/SHELL_SUMS, once the repo lints clean against them (round 36: a differing file was named and then passed).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
src=${VITRUVIAN_LINT_SHELL:-${OMARCHY_PATH:-/usr/share/omarchy}/shell}
out=${XDG_CACHE_HOME:-$HOME/.cache}/vitruvian-lint
if [[ ! -d $src/Commons ]]; then
  echo "lint-imports: no omarchy shell at $src" >&2
  exit 1
fi
if [[ ${1:-} == --refresh ]]; then
  files=$(awk '{print $2}' lint/SHELL_SUMS)
  (cd "$src" && sha256sum $files) >lint/SHELL_SUMS.new
  mv lint/SHELL_SUMS.new lint/SHELL_SUMS
fi
(cd "$src" && sha256sum --quiet -c "$OLDPWD/lint/SHELL_SUMS" >&2) || echo "lint-imports: the shell above differs from lint/SHELL_SUMS" >&2
rm -rf "$out"
mkdir -p "$out"
cp -r lint/qs lint/Quickshell "$out/"
while read -r _ f; do
  cp "$src/$f" "$out/qs/$f"
done <lint/SHELL_SUMS
echo "$out"
