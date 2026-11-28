# Lint imports

`qmllint` cannot see the shell this plugin runs inside. `tools/lint-imports.sh`
builds an import folder from the hand-written stubs here (`Quickshell`,
`Quickshell.Io`, `qs.Ui.PopupCard`) plus omarchy-shell's own `Commons` and
`Ui` files copied from the installed shell (D8). `SHELL_SUMS` lists the files
copied and their sha256 on omarchy-dev 4.0.0.r7438.g717175d.

Adapted from Kanso Disk Space's `lint/` (same stubs, same `.qmllint.ini`).
The stubs cover only the members this repo uses, with the real names.
