"""Aperçu rapide d'une ville (sans voix) : quelques images fixes du décor d'un épisode, en petite résolution.
python -m tools.apercu_ville <script.json> <dossier> [--bpy <python_avec_bpy>] [--res 540x960]"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, ".")
from lbf import planner_v2, produce, provocation  # noqa: E402


def main() -> int:
    script, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    args = sys.argv[3:]
    py = args[args.index("--bpy") + 1] if "--bpy" in args else None
    res = [int(x) for x in (args[args.index("--res") + 1] if "--res" in args else "540x960").split("x")]
    ep = provocation.apply(planner_v2.plan(json.loads(script.read_text(encoding="utf-8"))))
    words = {n["id"]: len(n["text"].split()) for n in ep["narration_segments"]}
    shots = [{"id": sc["id"], "dur": round(0.4 + sum(words.get(i, 0) for i in sc.get("narration_ids", [])) / 2.9, 2)
              if sc.get("narration_ids") else sc.get("dur", 1.5)} for sc in ep["scenes"]]
    pick = [0, 2, 6, 8, len(shots) - 4, len(shots) - 1]
    ep["stills"] = [{"shot": shots[k]["id"], "at": 0.9 if k == len(shots) - 1 else 0.5,
                     "name": f"{i:02d}_{shots[k]['id']}.png"} for i, k in enumerate(pick)]
    job = produce.build_job(ep, {"shots": shots}, out, "final")
    j = json.loads(job.read_text(encoding="utf-8"))
    j.update(stills_only=True, res=res, quality="fast")
    job.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    t = time.time()
    cmd = [py, "tools/bpy_run.py", str(job)] if py else ["blender", "-b", "-P", "blender/engine.py", "--", str(job)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(f"rendu {time.time() - t:.0f} s, code {r.returncode}")
    for ln in r.stdout.splitlines():
        if ln.startswith(("LBF_MONDE", "lot ignoré", "Traceback")) or "Error" in ln:
            print(ln)
    if r.returncode:
        print(r.stdout[-2500:], r.stderr[-2500:])
        return 1
    rd = Path(j["out_dir"])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-pattern_type", "glob", "-i", str(rd / "*_s*.png"),
                    "-vf", "scale=270:480,tile=6x1", "-frames:v", "1", str(out / f"apercu_{ep['id']}.jpg")], check=True)
    print(out / f"apercu_{ep['id']}.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
