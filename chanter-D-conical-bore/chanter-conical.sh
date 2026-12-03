#!/usr/bin/env bash
# Headless helpers for chanter-D-conical-bore (FreeCAD Flatpak).
#   ./chanter-conical.sh build [reverse|widening] [--force]   create chanter-D-conical-bore.FCStd (default preset from design.json)
#   ./chanter-conical.sh export                               check every design.json preset and write the print-ready STLs
#   ./chanter-conical.sh check                                check the saved document for every design.json preset (LIMIT=45 deg overhang)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

run() { # script [env...]
    local script="$DIR/$1"; shift
    flatpak run "$@" --command=freecadcmd org.freecad.FreeCAD \
        -c "__file__ = '$script'; exec(compile(open(__file__).read(), __file__, 'exec'))"
}

case "${1:-}" in
    build)
        preset=""; overwrite=0
        for arg in "${@:2}"; do
            case "$arg" in
                --force) overwrite=1 ;;
                -*) usage ;;
                *) preset="$arg" ;;   # validated against design.json by the build script
            esac
        done
        run chanter_conical_build.py --env=CHANTER_PRESET="$preset" --env=CHANTER_OVERWRITE="$overwrite"
        ;;
    export) run chanter_conical_export.py --env=LIMIT="${LIMIT:-45}" ;;
    check) run chanter_conical_check.py --env=LIMIT="${LIMIT:-45}" ;;
    *) usage ;;
esac
