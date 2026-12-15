#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
    design) script="$DIR/burdon_da_design.py" ;;
    build) script="$DIR/burdon_da_build.py" ;;
    check) script="$DIR/burdon_da_check.py" ;;
    export) script="$DIR/burdon_da_export.py" ;;
    *) echo "Usage: $0 {design|build|check|export}" >&2; exit 2 ;;
esac
flatpak run --command=freecadcmd org.freecad.FreeCAD \
    -c "__file__ = '$script'; exec(compile(open(__file__).read(), __file__, 'exec'))"
