#!/bin/bash
# Opens Ratty with the gobbler cursor and runs one razzle (about 60 s), then leaves a normal shell.
#   ./run_razzle.sh            new random seed
#   ./run_razzle.sh 1234       replay seed 1234
set -euo pipefail
cd "$(dirname "$0")"
RATTY=${RATTY:-ratty}   # set RATTY=/path/to/ratty if it is not on PATH
SEED_ARG=${1:+--seed $1}
[ -f ../teapot/teapot.shape.json ] || (cd ../teapot && python3 make_teapot_x3d.py && python3 x3d2shape.py teapot.x3d > teapot.shape.json)
CONFIG="${TMPDIR:-/tmp}/ratty-gobbler.toml"   # the cursor path must be absolute, so fill it in here
sed "s|@GOBBLER_OBJ@|$(cd ../gobbler && pwd)/gobbler.obj|" ../gobbler/ratty-gobbler.toml.in > "$CONFIG"
exec "$RATTY" --mcp -c "$CONFIG" -T "Ratty x X3D: razzle" \
  -e python3 razzle.py $SEED_ARG --then "/bin/zsh -i"
