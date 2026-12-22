#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ACTION="${1:-}"
shift || true
FORCE=0

for arg in "$@"; do
    case "$arg" in
        --force) FORCE=1 ;;
        *) echo "Usage: $0 {build [--force]|check|export}" >&2; exit 2 ;;
    esac
done

case "$ACTION" in
    build|check|export) ;;
    *) echo "Usage: $0 {build [--force]|check|export}" >&2; exit 2 ;;
esac

if [ "$ACTION" != "build" ] && [ "$FORCE" = 1 ]; then
    echo "--force is only valid for build" >&2
    exit 2
fi

flatpak run --env="CHANTER_45DEG_ACTION=$ACTION" \
    --env="CHANTER_45DEG_FORCE=$FORCE" \
    --command=freecadcmd org.freecad.FreeCAD \
    -c "__file__ = '$DIR/chanter_45deg_build.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
