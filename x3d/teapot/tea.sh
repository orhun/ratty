#!/bin/bash
# Fills the terminal with something worth wrapping around a teapot, then leaves a shell.
clear
for i in $(seq 1 6); do
  printf '\e[1;33m  ☕ TEAPOT TERMINAL ☕   \e[0;36m X3D → Ratty custom surface   \e[1;35m issue #98 \e[0m\n'
  printf '\e[32m  %s\e[0m\n' "$(head -c 400 teapot.x3d | tr '\n' ' ' | cut -c1-110)"
  printf '\e[34m  250 vertices · 404 triangles · IndexedFaceSet + TextureCoordinate · uv = terminal pixels\e[0m\n\n'
done
exec /bin/zsh -i
