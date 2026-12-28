#!/usr/bin/env bash
set -euo pipefail

action="${1:-build}"
if [[ "$action" != build && "$action" != check ]] || (( $# > 1 )); then
    echo "Usage: bash burdon.sh [build|check]" >&2
    exit 2
fi

cd -- "$(dirname -- "$0")"
flatpak run --env="F_DRAIN_ACTION=$action" --command=freecadcmd org.freecad.FreeCAD \
    -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
