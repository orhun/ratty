#!/usr/bin/env python3
"""Print one line of Ratty's live state (for watching a razzle from outside)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "teapot"))
from ratty_ctl import call
d = call("get_state"); c = d["camera"]; s = d["surface"]
print(f"{sys.argv[1] if len(sys.argv) > 1 else ''} surface={s['kind']:<11} mesh_verts={len(s['custom_vertices']):3d} "
      f"view={c['mode']:<11} yaw={c['yaw_degrees']:6.1f} pitch={c['pitch_degrees']:6.1f} warp={c['warp']:.2f} "
      f"bg={d['window']['background_rgb']} cursor_spin={d['cursor']['spin_speed']:.1f}")
