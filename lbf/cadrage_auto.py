"""Cadrage automatique avant le rendu : une petite image au début et à la fin de chaque plan (rendu rapide en
360×640), on repère les plans ratés (un mur, une façade ou un gros objet qui bouche l'image), et on leur donne une
caméra de secours vérifiée de la même façon. Ne bloque jamais la fabrication : en cas de souci, le plan reste tel quel.
Mesure : part de l'image occupée par UNE seule couleur, hors ciel, herbe, route, trottoir, sweat et peau du héros."""
from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path

import numpy as np

from . import config

SEUIL = 0.30


def bouche(png: Path) -> float:
    """Part de l'image occupée par la couleur dominante (hors éléments normaux du décor)."""
    from PIL import Image
    x = np.asarray(Image.open(png).convert("RGB").resize((54, 96))).reshape(-1, 3).astype(int)
    r, g, b = x[:, 0], x[:, 1], x[:, 2]
    mx, mn = x.max(axis=1), x.min(axis=1)
    sky = (b > r + 25) & (b >= g) & (b > 140)
    grass = (g > r + 30) & (g > b + 20)
    gris = (mx - mn < 22) & (mn > 35) & (mx < 215)          # route, trottoir
    shirt = (abs(r - 242) < 30) & (abs(g - 177) < 35) & (abs(b - 52) < 45)
    skin = (abs(r - 241) < 22) & (abs(g - 201) < 22) & (abs(b - 165) < 25)
    keep = ~(sky | grass | gris | shirt | skin)
    q = x[keep] // 24
    if not len(q):
        return 0.0
    _, cnt = np.unique(q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2], return_counts=True)
    return float(cnt.max() / len(x))


def _secours(keys: list, i: int) -> list:
    """Caméras de secours autour du même point visé : de face en hauteur, plongée, côté."""
    lk = keys[0]["look"]
    off = [(3, -14, 6), (0.5, -8, 11), (-9, -9, 5), (9, -9, 5)][i]
    a = [lk[0] + off[0], lk[1] + off[1], lk[2] + off[2]]
    b = [lk[0] + off[0] * 0.85, lk[1] + off[1] * 0.85, lk[2] + off[2] * 0.9]
    return [{"t": 0, "loc": a, "look": lk}, {"t": 1, "loc": b, "look": lk}]


def _stills(job: dict, shots: list[str], out: Path, log) -> dict:
    j = copy.deepcopy(job)
    j["out_dir"] = str(out)
    j["stills_only"] = True
    j["quality"] = "fast"
    j["res"] = [360, 640]
    j["stills"] = [{"shot": s, "at": at, "name": f"{s}_{k}.png"} for s in shots
                   for k, at in (("a", 0.1), ("b", 0.4), ("c", 0.7), ("d", 0.9))]   # la caméra peut traverser un décor en route
    jp = out.parent / (out.name + ".json")
    out.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    with open(out.parent / (out.name + ".log"), "w", encoding="utf-8") as lf:
        r = subprocess.run([config.blender_path(), "-b", "--factory-startup", "-noaudio", "--python-exit-code", "3",
                            "-P", str(config.BLENDER_ENGINE), "--", str(jp)], stdout=lf, stderr=subprocess.STDOUT,
                           timeout=1800)
    if r.returncode:
        raise RuntimeError(f"Blender (cadrage) code {r.returncode}")
    return {s: max(bouche(out / f"{s}_{k}.png") for k in "abcd") for s in shots}


def corriger(job_path: Path, log=print) -> dict:
    """Vérifie tous les plans d'un job de rendu et corrige les plans bouchés (le job est réécrit)."""
    job = json.loads(job_path.read_text(encoding="utf-8"))
    shots = {s["id"]: s for s in job["shots"] if not s.get("parent")}
    base = job_path.parent / "cadrage"
    scores = _stills(job, list(shots), base / "t0", log)
    bad = [s for s, v in scores.items() if v > SEUIL]
    rep = {"plans": len(shots), "bouches": {s: round(scores[s], 2) for s in bad}, "corriges": {},
           "max": sorted(((round(v, 2), s) for s, v in scores.items()), reverse=True)[:6]}
    for i in range(4):
        if not bad:
            break
        orig = {s: shots[s]["keys"] for s in bad}
        for s in bad:
            shots[s]["keys"] = _secours(orig[s], i)
            shots[s]["lens"] = 26
        sc2 = _stills(job, bad, base / f"t{i + 1}", log)
        still = []
        for s in bad:
            if sc2[s] <= SEUIL:
                rep["corriges"][s] = i
            else:
                shots[s]["keys"] = orig[s] if i < 3 else shots[s]["keys"]
                still.append(s)
        bad = still
    rep["restent"] = bad
    job_path.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"[cadrage] {len(rep['bouches'])} plan(s) bouché(s) sur {rep['plans']} ; corrigés : {list(rep['corriges'])} ; "
        f"restent : {bad}")
    return rep
