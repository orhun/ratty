#!/bin/bash
# Teapot terminal demo: X3D teapot -> Ratty custom terminal surface (upstream issue #98).
# Opens a Ratty window, wraps the terminal onto the teapot, prints Ratty's own state as proof.
set -euo pipefail
cd "$(dirname "$0")"
RATTY=${RATTY:-ratty}   # set RATTY=/path/to/ratty if it is not on PATH

python3 make_teapot_x3d.py
python3 x3d2shape.py teapot.x3d > teapot.shape.json

"$RATTY" --mcp -T "Teapot terminal" -e ./tea.sh >/dev/null 2>&1 &
for _ in $(seq 1 40); do   # wait for the control socket
  python3 ratty_ctl.py state >/dev/null 2>&1 && break
  sleep 0.25
done

python3 ratty_ctl.py view perspective --yaw 20 --pitch -10
python3 ratty_ctl.py shape teapot.shape.json
python3 ratty_ctl.py state
echo "Drag in the Ratty window to orbit. 'python3 ratty_ctl.py reset' restores the normal surface."
