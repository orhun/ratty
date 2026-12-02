#!/usr/bin/env python3
"""razzle: about a minute of seeded chaos in Ratty, then everything goes back to normal.

Run it *inside* Ratty (it writes RGP escape codes and text to its own terminal and drives the
surface and camera over Ratty's control socket):

    ratty --mcp -c ../gobbler/ratty-gobbler.toml -e python3 razzle.py [--seed N] [--length 60]

Every run picks a new seed and prints it at the end; `--seed N` replays a run you liked.
State saved at the start (camera, surface, background, cursor) is restored at the end,
including on Ctrl-C. Colour changes stay below about 2 Hz on purpose (no hard strobing).
"""
import argparse
import base64
import math
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "teapot"))
from ratty_ctl import call as _call  # noqa: E402  (single-write control client; macOS-safe)

LOG = HERE / "razzle.log"


def call(command, params=None):
    """One bad call (say a shape Ratty rejects) skips that beat instead of ending the show."""
    try:
        return _call(command, params)
    except (SystemExit, OSError) as e:
        with LOG.open("a") as fh:
            fh.write(f"{command}: {e}\n")
        return None

TEAPOT = HERE.parent / "teapot" / "teapot.shape.json"
GLBS = {"gobbler": HERE.parent / "gobbler" / "gobbler.glb", "teapot": HERE.parent / "poc/assets/teapot.glb",
        "sphere": HERE.parent / "poc/assets/red_sphere.glb", "table": HERE.parent / "poc/assets/table_scene.glb"}
FPS = 20
GLYPHS = "01ｱｲｳｴｵｶｷｸｹｺ#*+:.<>/\\|=~^"


def out(s):
    sys.stdout.write(s)
    sys.stdout.flush()


def apc(body):
    out(f"\x1b_ratty;g;{body}\x1b\\")


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def hsv(h, s=0.8, v=0.9):
    i, f = int(h * 6) % 6, h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]
    return [int(r * 255), int(g * 255), int(b * 255)]


class Show:
    def __init__(self, rng, length):
        self.rng, self.length = rng, length
        for _ in range(60):  # Ratty may still be opening its control socket
            self.state = call("get_state")
            if self.state:
                break
            time.sleep(0.25)
        else:
            raise SystemExit("razzle: no Ratty control socket (start ratty with --mcp)")
        self.cols, self.rows = self.state["columns"], self.state["rows"]
        self.objects = []  # (id, phase, speed, radius)

    # ---- the acts -------------------------------------------------------------
    def shapes(self):
        r = self.rng
        lattice = [[(c / 3 - 0.5), (0.5 - rr / 3), r.uniform(-320, 320)] for rr in range(4) for c in range(4)]
        pool = [
            ("SPHERE", {"kind": "sphere", "amplitude": r.uniform(0.8, 1.2), "twist": r.choice([1.0, 1.0, 2.0])}),
            ("CYLINDER", {"kind": "cylinder", "amplitude": r.uniform(0.6, 1.4), "twist": r.uniform(0.8, 2.0)}),
            ("WAVE", {"kind": "wave", "amplitude": r.uniform(1, 6), "frequency": r.uniform(1, 6), "twist": r.uniform(-6, 6)}),
            ("GOMBOC", {"kind": "gomboc", "amplitude": r.uniform(0.8, 1.3)}),
            ("PAPER PLANE", {"kind": "paper_plane"}),
            ("TEAPOT", __import__("json").loads(TEAPOT.read_text())),
            ("CHAOS LATTICE", {"kind": "custom", "amplitude": 1.0, "twist": 0.0, "control_columns": 4,
                               "control_rows": 4, "control_points": lattice}),
        ]
        r.shuffle(pool)
        return pool

    def register_objects(self):
        names = [n for n, p in GLBS.items() if p.exists()]
        for k in range(self.rng.randint(4, 7)):
            name = "gobbler" if k < 3 else self.rng.choice(names)
            oid = 40 + k
            data = base64.b64encode(GLBS[name].read_bytes()).decode()
            chunks = [data[i:i + 3072] for i in range(0, len(data), 3072)]
            for i, ch in enumerate(chunks):
                apc(f"r;id={oid};fmt=glb;source=payload;more={int(i < len(chunks) - 1)};{ch}")
            self.objects.append((oid, self.rng.uniform(0, math.tau), self.rng.uniform(0.6, 1.8),
                                 self.rng.uniform(0.25, 0.42), name))

    def place_objects(self, t):
        for oid, ph, sp, rad, name in self.objects:
            a = ph + t * sp
            row = int(self.rows / 2 + math.sin(a) * rad * self.rows)
            col = int(self.cols / 2 + math.cos(a) * rad * 2 * self.cols / 2)
            size = 8 if name == "gobbler" else 6
            apc(f"p;id={oid};row={row};col={col};w={size};h={size // 2};animate=1;"
                f"color={'%02x%02x%02x' % tuple(hsv((ph / math.tau + t * 0.05) % 1, 0.5, 1.0))};depth={self.rng.uniform(5, 60):.1f}")

    def move_objects(self, t):
        for oid, ph, sp, rad, _ in self.objects:
            a = ph + t * sp
            apc(f"u;id={oid};rx={math.sin(a) * 40:.1f};ry={(a * 57) % 360:.1f};"
                f"px={math.cos(a * 1.7) * 0.4:.2f};py={math.sin(a * 1.3) * 0.4:.2f};"
                f"scale={1 + 0.35 * math.sin(a * 2):.2f}")

    def rain(self, intensity):
        """A line of coloured glyph rain; it scrolls across whatever shape the terminal is."""
        line = []
        for _ in range(self.cols - 1):
            if self.rng.random() < intensity:
                r, g, b = hsv(self.rng.random(), 0.7, 1.0)
                line.append(f"\x1b[38;2;{r};{g};{b}m{self.rng.choice(GLYPHS)}")
            else:
                line.append(" ")
        out("".join(line) + "\x1b[0m\n")

    def caption(self, text):
        pad = max(0, (self.cols - len(text) - 4) // 2)
        out(f"\n{' ' * pad}\x1b[1;30;43m  {text}  \x1b[0m\n\n")

    # ---- timeline -------------------------------------------------------------
    def run(self):
        r, L = self.rng, self.length
        out("\x1b[2J\x1b[H")
        self.caption("RATTY x X3D :: RAZZLE")
        call("set_cursor", {"spin_speed": 6.0, "jump_height": 0.4, "jump_speed": 5.0, "scale": 10.0})
        intro, finale = 0.1 * L, 0.15 * L
        scenes = self.shapes()
        per = (L - intro - finale) / len(scenes)
        self.register_objects()
        spawned = False
        start = time.time()
        scene_idx, cam_from, cam_to = -1, (0.0, 0.0, 57.0), (0.0, 0.0, 57.0)
        hue = r.random()
        while (t := time.time() - start) < L:
            if t < intro:  # flat terminal warming up, gobbler cursor spinning
                call("set_view", {"mode": "perspective", "warp": ease(t / intro) * 0.6})
                self.rain(0.08)
            elif t < L - finale:  # shape carousel
                k = int((t - intro) / per)
                if k != scene_idx:
                    scene_idx = k
                    name, shape = scenes[k]
                    call("set_shape", shape)
                    cam_from, cam_to = cam_to, (r.uniform(-60, 60), r.uniform(-35, 25), r.uniform(45, 95))
                    self.caption(f"{k + 1}/{len(scenes)}  {name}")
                    hue = (hue + r.uniform(0.2, 0.5)) % 1
                    call("set_window", {"background_rgb": hsv(hue, 0.6, 0.18)})
                    if not spawned and k >= 1:
                        self.place_objects(t)
                        spawned = True
                u = ease(((t - intro) % per) / per)
                yaw, pitch, fov = (lerp(a, b, u) for a, b in zip(cam_from, cam_to))
                call("set_view", {"yaw_degrees": yaw + 8 * math.sin(t * 1.3), "pitch_degrees": pitch,
                                  "fov_degrees": fov, "warp": 0.4 + 0.4 * math.sin(t * 0.7)})
                if spawned:
                    self.move_objects(t)
                self.rain(0.15 + 0.15 * math.sin(t))
            else:  # finale: quick cuts, then glide home
                f = (t - (L - finale)) / finale
                if f < 0.6 and int(t * 1.6) != int((t - 1 / FPS) * 1.6):  # about 1.6 cuts a second
                    call("set_shape", r.choice(scenes)[1])
                    call("set_window", {"background_rgb": hsv(r.random(), 0.7, 0.22)})
                    call("set_view", {"yaw_degrees": r.uniform(-70, 70), "pitch_degrees": r.uniform(-40, 30)})
                elif f >= 0.6:
                    g = ease((f - 0.6) / 0.4)
                    call("set_view", {"yaw_degrees": lerp(cam_to[0], 0, g), "pitch_degrees": lerp(cam_to[1], 0, g),
                                      "warp": lerp(0.6, 0, g)})
                if spawned:
                    self.move_objects(t)
                self.rain(0.3 * (1 - f))
            time.sleep(1 / FPS)

    def restore(self):
        s = self.state
        apc("d")  # every RGP object
        cam, sf, cur = s["camera"], s["surface"], s["cursor"]
        call("set_shape", {"kind": sf["kind"], "amplitude": sf["amplitude"], "frequency": sf["frequency"],
                           "twist": sf["twist"]})
        call("set_view", {"mode": cam["mode"], "yaw_degrees": cam["yaw_degrees"], "pitch_degrees": cam["pitch_degrees"],
                          "roll_degrees": cam["roll_degrees"], "fov_degrees": cam["fov_degrees"],
                          "zoom": cam["zoom"], "warp": cam["warp"]})
        call("set_window", {"background_rgb": s["window"]["background_rgb"]})
        call("set_cursor", {k: cur[k] for k in ("visible", "scale", "x_offset", "depth", "brightness",
                                                "spin_speed", "jump_speed", "jump_height")})
        out("\x1b[0m\x1b[2J\x1b[H")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=random.SystemRandom().randrange(10_000))
    ap.add_argument("--length", type=float, default=60.0, help="seconds")
    ap.add_argument("--then", default="", help="command to exec afterwards, e.g. zsh -i")
    a = ap.parse_args()
    show = Show(random.Random(a.seed), max(a.length, 20.0))
    try:
        show.run()
    except KeyboardInterrupt:
        pass
    finally:
        show.restore()
        print(f"back to normal. that was razzle seed {a.seed}  (replay: python3 razzle.py --seed {a.seed})")
    if a.then:
        import os
        import shlex
        os.execvp(shlex.split(a.then)[0], shlex.split(a.then))


if __name__ == "__main__":
    main()
