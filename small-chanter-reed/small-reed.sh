#!/usr/bin/env bash
set -euo pipefail

dir="$(cd "$(dirname "$0")" && pwd)"
action="${1:-}"
case "$action" in
    build|check|estimate|export|ligature|check-ligature) ;;
    *) echo "Usage: bash small-reed.sh {build [--force]|check|estimate|export|ligature|check-ligature}" >&2; exit 2 ;;
esac
if [[ $# -gt 2 || ( $# -eq 2 && ( "$action" != build || "$2" != --force ) ) ]]; then
    echo "Usage: bash small-reed.sh {build [--force]|check|estimate|export|ligature|check-ligature}" >&2
    exit 2
fi
export SMALL_REED_ACTION="$action"
if [[ "${2:-}" == --force ]]; then
    export SMALL_REED_FORCE=1
fi
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$dir/small_reed.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
