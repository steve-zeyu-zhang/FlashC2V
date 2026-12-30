#!/bin/bash
# finish.sh PLAN OUT.mp4 SEG0.mp4 SEG1.mp4 ...: join the segments, bring them to the size, rate and length of the layout
# (with super-resolution when they are smaller), then add the camera look. Run it with the "diffusers" environment.
set -e; HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"; P=$1; O=$2; shift 2
PY=${PYTHON:-$ROOT/envs/diffusers/bin/python}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$(dirname "$O")"
LAYOUT=$ROOT/$($PY -c "import json,sys; print(json.load(open(sys.argv[1]))['layout'])" "$P")
$PY "$HERE/stitch.py" "$P" "$T/join.mp4" "$@"
$PY "$HERE/conform.py" "$T/join.mp4" "$LAYOUT" "$T/size.mp4"
$PY "$HERE/grade.py" "$P" "$T/size.mp4" "$O"
echo "finished $O"
