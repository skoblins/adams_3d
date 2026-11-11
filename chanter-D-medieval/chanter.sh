#!/usr/bin/env bash
# Headless helpers for chanter-D-medieval (FreeCAD Flatpak).
#   ./chanter.sh build [minor|major|7mm] [--force]   create chanter-D-medieval.FCStd
#   ./chanter.sh export                              write the print-ready STLs
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() { sed -n '2,4p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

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
        run chanter_build.py --env=CHANTER_PRESET="$preset" --env=CHANTER_OVERWRITE="$overwrite"
        ;;
    export) run chanter_export.py ;;
    *) usage ;;
esac
