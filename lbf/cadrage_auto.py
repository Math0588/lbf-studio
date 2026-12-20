"""Cadrage automatique avant le rendu : une petite image au début et à la fin de chaque plan (rendu rapide en
180×320), on repère les plans ratés (un mur, une façade ou un gros objet qui bouche l'image), et on leur donne une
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
    lk = keys[-1]["look"]                 # (la 1re clé d'un panoramique filé regarde à côté)
    off = [(3, -14, 6), (0.5, -8, 11), (-9, -9, 5), (9, -9, 5)][i]
    a = [lk[0] + off[0], lk[1] + off[1], lk[2] + off[2]]
    b = [lk[0] + off[0] * 0.85, lk[1] + off[1] * 0.85, lk[2] + off[2] * 0.9]
    return [{"t": 0, "loc": a, "look": lk}, {"t": 1, "loc": b, "look": lk}]


def _unites(job: dict) -> dict:
    """Ce qu'on vérifie : chaque prise de vue (un plan entier, ou chaque plan d'une phrase découpée) et les
    instants regardés (la caméra peut traverser un décor en route)."""
    out = {}
    for s in job["shots"]:
        if s.get("parent"):
            continue
        if s.get("plans"):
            for i, p in enumerate(s["plans"]):
                a, b = p.get("a", 0.0), p.get("b", 1.0)
                w = b - a
                out[f"{s['id']}-p{i}"] = (s["id"], i, [a + 0.3 * w, a + 0.85 * w])
        else:
            out[s["id"]] = (s["id"], None, [0.35, 0.65, 0.9])
    return out


def _stills(job: dict, shots: list[str], out: Path, log) -> dict:
    j = copy.deepcopy(job)
    j["out_dir"] = str(out)
    j["stills_only"] = True
    j["quality"] = "fast"
    j["res"] = [180, 320]                 # la mesure se fait sur une vignette 54×96 : inutile de rendre plus grand
    un = _unites(job)
    j["stills"] = [{"shot": un[u][0], "at": round(at, 4), "name": f"{u}_{k}.png"} for u in shots
                   for k, at in zip("abc", un[u][2])]
    jp = out.parent / (out.name + ".json")
    out.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    with open(out.parent / (out.name + ".log"), "w", encoding="utf-8") as lf:
        r = subprocess.run([config.blender_path(), "-b", "--factory-startup", "-noaudio", "--python-exit-code", "3",
                            "-P", str(config.BLENDER_ENGINE), "--", str(jp)], stdout=lf, stderr=subprocess.STDOUT,
                           timeout=min(7200, 600 + 45 * len(j["stills"])))
    if r.returncode:
        raise RuntimeError(f"Blender (cadrage) code {r.returncode}")
    return {u: max(bouche(out / f"{u}_{k}.png") for k in "abc"[:len(un[u][2])]) for u in shots}


def corriger(job_path: Path, log=print) -> dict:
    """Vérifie tous les plans d'un job de rendu et corrige les plans bouchés (le job est réécrit)."""
    job = json.loads(job_path.read_text(encoding="utf-8"))
    shots = {s["id"]: s for s in job["shots"] if not s.get("parent")}
    un = _unites(job)

    def cible(u):                         # le dictionnaire qui porte les clés de la prise de vue
        sid, i, _ = un[u]
        return shots[sid] if i is None else shots[sid]["plans"][i]
    base = job_path.parent / "cadrage"
    scores = _stills(job, list(un), base / "t0", log)
    # format histoire : un insert (téléphone géant, panneau de fait, trophée…) remplit l'image exprès
    bad = [s for s, v in scores.items() if v > SEUIL and not shots[un[s][0]].get("cadre_voulu")]
    rep = {"plans": len(un), "bouches": {s: round(scores[s], 2) for s in bad}, "corriges": {},
           "max": sorted(((round(v, 2), s) for s, v in scores.items()), reverse=True)[:6]}
    for i in range(4):
        if not bad:
            break
        orig = {s: (cible(s).get("keys") or shots[un[s][0]]["keys"], cible(s).get("lens"), cible(s).get("dutch"))
                for s in bad}
        for s in bad:
            c = cible(s)
            c["keys"] = _secours(orig[s][0], i)
            c["lens"] = 26
            c.pop("dutch", None)
        sc2 = _stills(job, bad, base / f"t{i + 1}", log)
        still = []
        for s in bad:
            if sc2[s] <= SEUIL:
                rep["corriges"][s] = i
            else:
                if i < 3:
                    c = cible(s)
                    c["keys"], c["lens"] = orig[s][0], orig[s][1] or c["lens"]
                    if orig[s][2]:
                        c["dutch"] = orig[s][2]
                still.append(s)
        bad = still
    rep["restent"] = bad
    job_path.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"[cadrage] {len(rep['bouches'])} plan(s) bouché(s) sur {rep['plans']} ; corrigés : {list(rep['corriges'])} ; "
        f"restent : {bad}")
    return rep
