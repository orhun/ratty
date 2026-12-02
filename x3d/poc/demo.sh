#!/bin/bash
# Runs inside Ratty: x3dcat on an X3D file (default: the teapot).  ratty -e ./demo.sh [file.x3d]
cd "$(dirname "$0")"
F=${1:-../teapot/teapot.x3d}
clear
printf '\e[1;33m$ x3dcat %s\e[0m   # X3D -> Blender(x3d-blender-io) -> GLB -> RGP\n' "$(basename "$F")"
python3 x3dcat.py "$F" --id 3 --rows 16 --hold 600
