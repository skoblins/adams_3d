#!/usr/bin/env bash
# Headless helpers for chanter-D-medieval-round-back (FreeCAD Flatpak).
#   ./chanter-round-back.sh build [minor|major|7mm] [--force]   create chanter-D-medieval-round-back.FCStd
#   ./chanter-round-back.sh export                              write the print-ready STLs
#   ./chanter-round-back.sh check                               validate scaled acoustics, tuning vent and print geometry
#   ./chanter-round-back.sh overhang                            list overhangs of the parts lying on their back (LIMIT=45 deg)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() { sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

run() { # script [env...]
    local script="$DIR/$1"; shift
    flatpak run "$@" --command=freecadcmd org.freecad.FreeCAD \
        -c "__file__ = '$script'; exec(compile(open(__file__).read(), __file__, 'exec'))"
}

case "${1:-}" in
    build)
        preset="minor"; overwrite=0
        for arg in "${@:2}"; do
            case "$arg" in
                --force) overwrite=1 ;;
                minor|major|7mm) preset="$arg" ;;
                *) usage ;;
            esac
        done
        run chanter_round_back_build.py --env=CHANTER_PRESET="$preset" --env=CHANTER_OVERWRITE="$overwrite"
        ;;
    export) run chanter_round_back_export.py ;;
    check) run chanter_round_back_check.py ;;
    overhang) run chanter_round_back_overhang.py --env=LIMIT="${LIMIT:-45}" ;;
    *) usage ;;
esac
