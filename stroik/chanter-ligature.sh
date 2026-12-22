#!/usr/bin/env bash
set -euo pipefail

dir="$(cd "$(dirname "$0")" && pwd)"
if [[ $# -ne 1 || "$1" != check ]]; then
    echo "Usage: bash chanter-ligature.sh check (build using chanter-ligature.FCMacro in the GUI)" >&2
    exit 2
fi
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$dir/chanter_ligature.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
