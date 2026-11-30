"""Veille « Reels qui ont buzzé à mort » : trouve des vidéos courtes à plus d'1 M de vues sur notre terrain
(humour politique, animation, histoires « Dans cette ville / In this town »), vérifie les vues sur la page,
et fait décortiquer chaque vidéo par Gemini (qui regarde la vidéo YouTube elle-même) : accroche, structure,
rythme, refrain, son, fin, pourquoi ça se partage.

On copie la MÉCANIQUE, jamais le texte, les personnages ni les images (droits d'auteur). Instagram et TikTok
ne se lisent pas sans compte : on passe par les Shorts YouTube publics, où les mêmes formats circulent.

Sortie : content/science/reels.json + résumé injecté dans l'auteur (mecaniques_text()).
Usage : python -m lbf.reels [--max-age-j 7] [--n 6]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
import urllib.error
import urllib.request

from . import config
from .buzz import INJECTION, gemini_search

DIR = config.CONTENT / "science"
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MODELS = ["gemini-2.5-flash", "gemini-3-flash-preview"]
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "fr-FR,fr;q=0.9"}
RECHERCHES = [
    "YouTube Shorts animation « In this town » histoire drôle plus d'un million de vues",
    "YouTube Shorts humour politique français animation millions de vues",
    "YouTube Shorts satire politique dessin animé viral millions de vues",
    "YouTube Shorts Roblox story funny town illegal millions of views",
]
DEMANDE = """Avec la recherche Google, trouve des vidéos YouTube Shorts PUBLIQUES correspondant à : {q}.
Je veux des liens directs (youtube.com/shorts/ID ou youtube.com/watch?v=ID), avec plus d'un million de vues.
Réponds UNIQUEMENT en JSON : {{"videos": [{{"url": "…", "titre": "…", "chaine": "…"}}]}} (8 au plus)."""
ANALYSE = """Regarde cette vidéo courte (plus d'un million de vues). Décompose PRÉCISÉMENT pourquoi elle marche,
pour qu'un autre créateur reproduise la MÉCANIQUE (jamais le texte ni les personnages) dans des Reels d'humour
politique français en animation 3D. Réponds en JSON strict :
{"duree_s": n, "accroche": "ce qui se passe dans les 2 premières secondes (texte, image, son)",
 "structure": ["temps forts dans l'ordre, une phrase chacun"], "plans_par_minute": n,
 "refrain": "mot ou son répété, combien de fois", "textes_ecran": "cartes, étiquettes, compteurs",
 "son": "voix, musique, bruitages", "fin": "comment ça finit (boucle, suite, chute)",
 "pourquoi_partage": "…", "mecaniques": ["3 à 6 règles réutilisables, concrètes"]}"""


def log(m):
    print(f"[reels] {m}", flush=True)


def vues(url: str) -> int:
    """Nombre de vues lu sur la page YouTube (0 si illisible)."""
    try:
        page = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")
    except Exception:
        return 0
    m = re.search(r'"viewCount"\s*:\s*"(\d+)"', page) or re.search(r'"viewCount"\s*:\s*\{"simpleText"\s*:\s*"([\d\s  .,]+)', page)
    return int(re.sub(r"\D", "", m.group(1))) if m else 0


def _id(url: str) -> str:
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", url)
    return m.group(1) if m else ""


def analyser(vid: str) -> dict:
    last = None
    for model in MODELS:
        for attempt in range(2):
            body = {"contents": [{"parts": [{"file_data": {"file_uri": f"https://www.youtube.com/watch?v={vid}"}},
                                            {"text": ANALYSE}]}],
                    "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
            req = urllib.request.Request(API.format(model=model), data=json.dumps(body).encode(), method="POST",
                                         headers={"x-goog-api-key": config.get("GEMINI_API_KEY").strip(),
                                                  "Content-Type": "application/json"})
            try:
                data = json.loads(urllib.request.urlopen(req, timeout=300).read())
                txt = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
                return json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
            except urllib.error.HTTPError as e:
                last = f"{model} {e.code} {e.read()[:160].decode('utf-8', 'replace')}"
                if e.code in (429, 500, 503) and attempt < 1:
                    time.sleep(65)
                    continue
                break
            except (OSError, KeyError, IndexError, ValueError) as e:
                last = f"{model} {type(e).__name__}"
        log(f"repli : {last}")
    raise RuntimeError(f"analyse impossible : {last}")


def mise_a_jour(n: int = 6) -> dict:
    DIR.mkdir(parents=True, exist_ok=True)
    f = DIR / "reels.json"
    base = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"videos": {}}
    cands = {}
    for q in RECHERCHES:
        try:
            rep, _ = gemini_search(DEMANDE.format(q=q))
        except RuntimeError as e:
            log(f"recherche impossible : {e}")
            break
        for v in rep.get("videos", []):
            vid = _id(str(v.get("url", "")))
            if vid and vid not in base["videos"] and not INJECTION.search(json.dumps(v, ensure_ascii=False)):
                cands[vid] = {"titre": str(v.get("titre", ""))[:120], "chaine": str(v.get("chaine", ""))[:60]}
    faites = 0
    for vid, meta in cands.items():
        if faites >= n:
            break
        nb = vues(f"https://www.youtube.com/shorts/{vid}") or vues(f"https://www.youtube.com/watch?v={vid}")
        if nb < 1_000_000:
            log(f"{vid} écartée ({nb} vues lues)")
            continue
        try:
            a = analyser(vid)
        except RuntimeError as e:
            log(f"{vid} : {e}")
            continue
        base["videos"][vid] = {**meta, "vues": nb, "url": f"https://www.youtube.com/shorts/{vid}",
                               "analyse": a, "le": dt.date.today().isoformat()}
        faites += 1
        log(f"{vid} « {meta['titre'][:50]} » : {nb:,} vues, analysée".replace(",", " "))
    base["maj"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    f.write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding="utf-8")
    return base


def mecaniques_text(n: int = 10) -> str:
    """Mécaniques des Reels à plus d'1 M de vues (les plus vues d'abord), pour la consigne de l'auteur."""
    f = DIR / "reels.json"
    if not f.exists():
        return ""
    vids = sorted(json.loads(f.read_text(encoding="utf-8")).get("videos", {}).values(), key=lambda v: -v.get("vues", 0))
    out, seen = [], set()
    for v in vids:
        for m in (v.get("analyse") or {}).get("mecaniques", []):
            k = str(m)[:60].lower()
            if k not in seen and len(out) < n:
                seen.add(k)
                out.append(f"- {m} (vu dans une vidéo à {v['vues'] // 1_000_000} M de vues)")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-age-j", type=float, default=7.0)
    ap.add_argument("--n", type=int, default=6)
    a = ap.parse_args()
    if not config.get("GEMINI_API_KEY"):
        log("clé GEMINI_API_KEY absente")
        return 0
    f = DIR / "reels.json"
    if f.exists():
        maj = json.loads(f.read_text(encoding="utf-8")).get("maj")
        if maj and (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(maj)).days < a.max_age_j:
            log("analyses à jour")
            return 0
    mise_a_jour(a.n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
