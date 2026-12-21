"""Planche de contrôle du cadrage : rend une image fixe au début et à la fin de chaque plan d'un épisode (sans voix,
durées estimées), avec la correction automatique des caméras du moteur. Sert à vérifier en quelques minutes ce que
la fabrication donnera, au lieu de 3 h de rendu.
Usage : python -m tools.cadrage <script.json> <dossier_sortie>"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, ".")
from lbf import config, planner_v2, produce, provocation  # noqa: E402


def main() -> int:
    script, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    ep = provocation.apply(planner_v2.plan(json.loads(script.read_text(encoding="utf-8"))))
    words = {n["id"]: len(n["text"].split()) for n in ep["narration_segments"]}
    shots = [{"id": sc["id"], "dur": round(0.4 + sum(words.get(i, 0) for i in sc.get("narration_ids", [])) / 2.9, 2)
              if sc.get("narration_ids") else sc.get("dur", 1.5)} for sc in ep["scenes"]]
    ep["stills"] = [{"shot": sh["id"], "at": at, "name": f"{k:02d}_{sh['id']}_{tag}.png"}
                    for k, (sh, sc) in enumerate(zip(shots, ep["scenes"]))
                    for tag, at in ([(f"p{i}", round(p["a"] + 0.6 * (p["b"] - p["a"]), 4)) for i, p in enumerate(sc["plans"])]
                                    if sc.get("plans") else (("a", 0.12), ("b", 0.88)))]
    job = produce.build_job(ep, {"shots": shots}, out, "final")
    if "auto" in sys.argv[3:]:            # essai du cadrage automatique de la fabrication (lbf/cadrage_auto.py)
        from lbf import cadrage_auto
        print("LBF_CADRAGE_AUTO", json.dumps(cadrage_auto.corriger(job), ensure_ascii=False))
    j = json.loads(job.read_text(encoding="utf-8"))
    j["stills_only"] = True
    j["cadrage"] = False                  # l'ancienne correction par rayons est abandonnée
    j["quality"] = "fast"
    j["res"] = [360, 640]
    job.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    log = out / "blender.log"
    with open(log, "w", encoding="utf-8") as lf:
        r = subprocess.run([config.blender_path(), "-b", "--factory-startup", "-noaudio", "--python-exit-code", "3",
                            "-P", str(config.BLENDER_ENGINE), "--", str(job)], stdout=lf, stderr=subprocess.STDOUT)
    txt = log.read_text(encoding="utf-8", errors="replace")
    for line in txt.splitlines():
        if line.startswith("LBF_CADRAGE"):
            print(line)
    if r.returncode != 0:
        print(txt[-3000:])
        return r.returncode
    rd = Path(j["out_dir"])
    imgs = sorted(rd.glob("*.png"))
    print(f"{len(imgs)} images")
    lst = out / "liste.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in imgs), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
                    "scale=180:320,tile=10x6", "-frames:v", "1", str(out / f"cadrage_{ep['id']}{'_auto' if 'auto' in sys.argv[3:] else ''}.jpg")], check=True)
    if len(imgs) > 60:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
                        "select='gte(n,60)',scale=180:320,tile=10x6", "-frames:v", "1",
                        str(out / f"cadrage_{ep['id']}{'_auto' if 'auto' in sys.argv[3:] else ''}_2.jpg")], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
