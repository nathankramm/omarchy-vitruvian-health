#!/usr/bin/env bash
# tools/font_subset.sh OUT: rebuilds the PDFs' bundled typeface (D185). Not shipped; its output is.
#
# Adwaita Sans (SIL OFL 1.1, derived from Inter, no reserved font name) from the adwaita-fonts package: two
# static weights cut from the variable font at its text size, Latin and the plan's symbols only, tabular
# figures kept, WOFF2 for size. Needs fontTools and woff2_compress; FONTTOOLS is a folder that holds the
# fontTools package, for a machine where it isn't installed. The OFL lets a subset ship under the same
# license, and assets/fonts/OFL.txt is that license, copied from the package. A new cut needs pdf_type.BUNDLED
# read again from the faces' cmap.
set -euo pipefail
[[ $# == 1 ]] || { echo "usage: tools/font_subset.sh OUT" >&2; exit 2; }
out=$1
source=${ADWAITA_SANS:-/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf}
[[ -f $source ]] || { echo "font_subset: no $source" >&2; exit 1; }
command -v woff2_compress >/dev/null || { echo "font_subset: no woff2_compress" >&2; exit 1; }
export PYTHONPATH=${FONTTOOLS:-}
# Latin, Latin-1, Latin Extended-A, the punctuation a plan uses, subscripts, arrows and math signs
unicodes="U+0020-007E,U+00A0-017F,U+0192,U+02C6-02DC,U+03BC,U+2010-2015,U+2018-201F,U+2020-2022,U+2026,U+2030"
unicodes+=",U+2032-2033,U+2039-203A,U+2044,U+2070-2089,U+20AC,U+2122,U+2190-2193,U+2212,U+2248,U+2260,U+2264-2265"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out"
for pair in Regular:400 SemiBold:600; do
  name=${pair%:*} weight=${pair#*:}
  python3 -m fontTools.varLib.instancer "$source" "wght=$weight" opsz=14 -o "$work/$name.ttf" -q
  python3 -m fontTools.subset "$work/$name.ttf" --output-file="$work/AdwaitaSans-$name.ttf" \
    --unicodes="$unicodes" --layout-features=kern,mark,mkmk,ccmp,locl,tnum,case \
    --name-IDs='*' --no-hinting --desubroutinize --drop-tables+=STAT,DSIG
  woff2_compress "$work/AdwaitaSans-$name.ttf" >/dev/null
  cp "$work/AdwaitaSans-$name.woff2" "$out/"
done
ls -l "$out"
