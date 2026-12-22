#!/usr/bin/env bash
set -euo pipefail

dir="$(cd "$(dirname "$0")" && pwd)"
action="${1:-}"
case "$action" in
    build|check|export) ;;
    *) echo "Usage: bash chanter-seven-hole.sh {build [--force]|check|export}" >&2; exit 2 ;;
esac
if [[ $# -gt 2 || ( $# -eq 2 && ( "$action" != build || "$2" != --force ) ) ]]; then
    echo "Usage: bash chanter-seven-hole.sh {build [--force]|check|export}" >&2
    exit 2
fi
export SEVEN_HOLE_ACTION="$action"
if [[ "${2:-}" == --force ]]; then export SEVEN_HOLE_FORCE=1; fi
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$dir/chanter_seven_hole.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
