"""Visite des villes en briques (une par candidat) : 3 images par ville — vue aérienne, rue, monument — rendues en
local (bpy) ou avec Blender. Sert à valider les villes avant de les activer (STYLE_VILLE=brique).

python -m tools.visite_villes <dossier> [--bpy <python_avec_bpy>] [--res 450x800] [--villes a,b]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, ".")
os.environ["STYLE_VILLE"] = "brique"
from lbf import planner_v2  # noqa: E402

VUES = [("aerien", 26, [70, -120, 78], [0, 30, 0]),
        ("rue", 24, [22, -16, 4.5], [70, 46, 7]),
        ("monument", 24, [0, 58, 6], [0, 124, 20])]


def job_ville(ville: str, out: Path, res: list) -> Path:
    cs = planner_v2.city_set_v3(ville, "visite", {"narration_segments": []})
    m = dict(planner_v2.MAYORS[ville])
    m.update(type="char", id="maire", at=[5, 68], rot=-15, faces=[m["faces"][0]])
    mood = dict(cs["mood"])
    if mood.get("hdri") not in ("", None):
        mood.update(hdri="jour", sun_rot=[38, 6, 30], sun_color="#FFF4E0", sky="#8CCBFF")
    shots = [{"id": n, "dur": 1.0, "lens": lens, "keys": [{"t": 0, "loc": loc, "look": look}]} for n, lens, loc, look in VUES]
    job = {"out_dir": str(out / ville), "profile": "final", "quality": "fast", "res": res, "stills_only": True,
           "mood": mood, "set": cs["set"] + [m], "shots": shots, "events": [],
           "stills": [{"name": f"{ville}_{n}", "shot": n, "at": 0.5} for n, *_ in VUES]}
    p = out / f"job_{ville}.json"
    p.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    return p


def main() -> int:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    a = sys.argv[2:]
    py = a[a.index("--bpy") + 1] if "--bpy" in a else None
    res = [int(x) for x in (a[a.index("--res") + 1] if "--res" in a else "450x800").split("x")]
    villes = (a[a.index("--villes") + 1].split(",") if "--villes" in a else list(planner_v2.villes_brique()))
    for v in villes:
        job = job_ville(v, out, res)
        t = time.time()
        cmd = [py, "tools/bpy_run.py", str(job)] if py else ["blender", "-b", "-P", "blender/engine.py", "--", str(job)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        notes = [ln for ln in r.stdout.splitlines() if ln.startswith(("LBF_MONDE", "lot ignoré")) or "Error" in ln
                 and "EGL" not in ln and "Shadow" not in ln]
        print(f"{v} : {time.time() - t:.0f} s, code {r.returncode} {notes[:6]}", flush=True)
        if r.returncode:
            print(r.stdout[-1500:], r.stderr[-1500:], flush=True)
            continue
        imgs = [out / v / f"{v}_{n}.png" for n, *_ in VUES]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + sum([["-i", str(i)] for i in imgs], []) +
                       ["-filter_complex", "".join(f"[{i}]scale=360:640[s{i}];" for i in range(3)) +
                        "[s0][s1][s2]hstack=3", str(out / f"ville_{v}.jpg")], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
