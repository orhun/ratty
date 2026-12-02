#!/usr/bin/env python3
"""x3dcat - show an X3D (or GLB/OBJ/STL) model inline in the Ratty terminal.

Like `imgcat`, but 3D: converts X3D to GLB with headless Blender + x3d-blender-io,
then sends it over the Ratty Graphics Protocol (RGP) as a base64 payload, so it
also works over SSH (no shared filesystem needed).

    python3 x3dcat.py model.x3d [--rows 14] [--color ffcc66] [--no-spin]
"""
import argparse
import base64
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "x3dcat"
CHUNK = 3072  # base64 chars per APC; keeps each escape sequence modest
FORMATS = {".glb": "glb", ".obj": "obj", ".stl": "stl"}


def apc(body: str) -> None:
    sys.stdout.write(f"\x1b_ratty;g;{body}\x1b\\")


def to_glb(src: Path) -> Path:
    """Convert X3D/VRML to GLB once; cache by content hash."""
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    out = CACHE / f"{src.stem}-{digest}.glb"
    if not out.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run([BLENDER, "-b", "--python", str(HERE / "x3d2glb.py"), "--", str(src), str(out)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("model", type=Path)
    ap.add_argument("--id", type=int, default=3)
    ap.add_argument("--rows", type=int, default=14, help="height in terminal rows")
    ap.add_argument("--color", help="RRGGBB tint (omit to keep model materials)")
    ap.add_argument("--no-spin", action="store_true")
    ap.add_argument("--hold", type=float, default=0, help="seconds to keep running (0 = until Enter)")
    a = ap.parse_args()

    path = a.model
    if path.suffix.lower() in {".x3d", ".x3dv", ".wrl"}:
        path = to_glb(path)
    fmt = FORMATS.get(path.suffix.lower()) or sys.exit(f"unsupported: {path.suffix}")

    # Register: chunked base64 payload (RGP 'r' verb, source=payload).
    data = base64.b64encode(path.read_bytes()).decode()
    chunks = [data[i:i + CHUNK] for i in range(0, len(data), CHUNK)] or [""]
    for i, chunk in enumerate(chunks):
        head = f"r;id={a.id};fmt={fmt};source=payload;more={int(i < len(chunks) - 1)}"
        if i == 0:
            head += f";name={path.name}"
        apc(f"{head};{chunk}")

    # Reserve blank rows under the cursor and anchor the object in their middle.
    cols, lines = shutil.get_terminal_size()
    h = min(a.rows, lines - 4)
    print(f"{a.model.name}  ({path.stat().st_size // 1024} KiB {fmt}, {len(chunks)} RGP chunks)")
    sys.stdout.write("\n" * h)
    # Query-free anchor: assume we are at the bottom after the newlines (true once scrolled).
    row = max(0, lines - 2 - h // 2)
    place = f"p;id={a.id};row={row};col={cols // 2};w={h * 2};h={h};animate={0 if a.no_spin else 1}"
    if a.color:
        place += f";color={a.color}"
    apc(place)
    sys.stdout.flush()

    try:
        if a.hold:
            import time
            time.sleep(a.hold)
        else:
            input()
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        apc(f"d;id={a.id}")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
