#!/usr/bin/env bash
# Helpers for chanter-F-archaic-round-back (FreeCAD steps run headless through the Flatpak).
#   ./chanter-f-archaic.sh design [--force]   solve the acoustic layout into design.json (plain python3)
#   ./chanter-f-archaic.sh build [--force]    build the current CAD from the v0.17.0 reference
#   ./chanter-f-archaic.sh export             write the print-ready STLs
#   ./chanter-f-archaic.sh check              check hole shifts and geometry against v0.17.0
#   ./chanter-f-archaic.sh overhang           list overhangs of the parts lying on their back (LIMIT=45 deg)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() { sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

run() { # script [env...]
    local script="$DIR/$1"; shift
    flatpak run "$@" --command=freecadcmd org.freecad.FreeCAD \
        -c "__file__ = '$script'; exec(compile(open(__file__).read(), __file__, 'exec'))"
}

overwrite=0
for arg in "${@:2}"; do
    case "$arg" in
        --force) overwrite=1 ;;
        *) usage ;;
    esac
done

case "${1:-}" in
    design)
        if [ "$overwrite" = 1 ]; then
            python3 "$DIR/chanter_f_archaic_design.py" --force
        else
            python3 "$DIR/chanter_f_archaic_design.py"
        fi
        ;;
    build) run chanter_f_v022.py --env=CHANTER_OVERWRITE="$overwrite" --env=CHANTER_V022_ACTION=build ;;
    export) run chanter_f_archaic_export.py ;;
    check) run chanter_f_v022.py --env=CHANTER_V022_ACTION=check ;;
    overhang) run chanter_f_archaic_overhang.py --env=LIMIT="${LIMIT:-45}" ;;
    *) usage ;;
esac
