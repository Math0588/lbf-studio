"""Musique de fond : vrais morceaux de Kevin MacLeod (incompetech.com), licence CC BY 4.0, crédités dans la légende.

Le fond synthétisé note à note (lbf/son.py groove / musique) sonnait « cheap » : décision du propriétaire, le fond
par défaut est maintenant un vrai morceau enregistré (FOND_SONORE=libre), choisi pour des dessins animés satiriques
courts (espiègle, sautillant, sournois, faux épique). Un morceau par vidéo, tiré de la graine de l'épisode.

- Les mp3 ne sont PAS dans git : téléchargés au moment de la fabrication (produce.yml, cache actions/cache)
  dans assets/musique_libre/ (ou LBF_MUSIQUE_DIR), sinon téléchargés à la demande (MUSIQUE_TELECHARGER=false
  pour l'empêcher). Morceau introuvable : un autre de la liste, sinon retour au beat synthétisé (groove).
- Licence CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) : titre, auteur, source et licence cités
  dans la légende Instagram (seo.crediter), dans CREDITS.txt et dans les métadonnées de la vidéo.
- Liste vérifiée depuis GitHub Actions (.github/workflows/musique-libre.yml : curl -fL de chaque morceau,
  durée, puis mixage d'essai sous une voix et mesure de l'écart voix / fond) : duree_s = durée mesurée.

python -m lbf.musique_libre liste | cle | telecharger | verifier | essai <narration.wav>
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

from . import config

AUTEUR = "Kevin MacLeod"
SOURCE = "incompetech.com"
LICENCE = "CC BY 4.0"
LICENCE_URL = "https://creativecommons.org/licenses/by/4.0/"
BASE = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/"
MARQUE = f"{AUTEUR} ({SOURCE})"          # repère des lignes de crédit (remplacées, jamais doublées)

# Titre exact (incompetech) ; fichier = nom du mp3 sur incompetech quand il diffère du titre ; humeur ; durée mesurée
# sur le mp3 téléchargé depuis GitHub Actions (musique-libre.yml, 2026-12-11 : les 14 morceaux répondent).
# Choisis pour la satire politique courte : espiègle, sautillant, sournois, faux épique (« Amazing Plan » pour les
# scripts « j'avais un plan »). Aussi téléchargés et mixés sans souci, mais non retenus (humeur plus sage ou
# redondante, choix sur titre et réputation, pas à l'écoute) : Life of Riley, Carefree, Off to Osaka,
# Local Forecast - Elevator, Happy Happy Game Show, Spazzmatica Polka, Batty McFaddin, Volatile Reaction.
PISTES = [
    {"titre": "Monkeys Spinning Monkeys", "humeur": "espiègle", "duree_s": 125.1},
    {"titre": "Sneaky Snitch", "humeur": "sournois", "duree_s": 136.6},
    {"titre": "Fluffing a Duck", "humeur": "loufoque", "duree_s": 67.4},
    {"titre": "Investigations", "humeur": "enquête", "duree_s": 93.5},
    {"titre": "Scheming Weasel (faster version)", "fichier": "Scheming Weasel faster", "humeur": "sournois",
     "duree_s": 89.1},
    {"titre": "Pixel Peeker Polka - faster", "humeur": "polka", "duree_s": 202.0},
    {"titre": "Hustle", "humeur": "funk", "duree_s": 120.6},
    {"titre": "Run Amok", "humeur": "pagaille", "duree_s": 107.1},
    {"titre": "Merry Go", "humeur": "manège", "duree_s": 120.4},
    {"titre": "Quirky Dog", "humeur": "loufoque", "duree_s": 148.5},
    {"titre": "Funkorama", "humeur": "funk", "duree_s": 201.5},
    {"titre": "The Builder", "humeur": "chantier", "duree_s": 117.6},
    {"titre": "Hall of the Mountain King", "humeur": "faux épique", "duree_s": 153.0},
    {"titre": "Amazing Plan", "humeur": "faux épique", "duree_s": 87.0},
]

SR = 48000
# niveau du fond écrit dans music.wav (avant mixage ; FONDS["libre"] règle l'écart à la voix) : médiane des tranches
# de 100 ms, la mesure même de l'écart voix / fond (ecart_voix). Une sonie LUFS égale laissait 6 à 12,5 dB d'écart
# selon le morceau (basses, nuances), mesuré sur les 22 morceaux candidats depuis GitHub Actions.
NIVEAU_CIBLE_DB = -26.8
PLANCHER = 10 ** (-32 / 20)   # la chute (punch) tombe presque dans le silence


def slug(p: dict) -> str:
    s = unicodedata.normalize("NFKD", p["titre"]).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def url(p: dict) -> str:
    return BASE + urllib.parse.quote(p.get("fichier", p["titre"])) + ".mp3"


def dossier() -> Path:
    return Path(os.environ.get("LBF_MUSIQUE_DIR") or config.ASSETS / "musique_libre")


def chemin(p: dict) -> Path:
    return dossier() / f"{slug(p)}.mp3"


def credit(p: dict) -> str:
    """Ligne de crédit pour la légende Instagram."""
    return f"🎵 « {p['titre']} » {MARQUE} · {LICENCE}"


def attribution(p: dict) -> str:
    """Crédit complet (CREDITS.txt, description YouTube) : titre, auteur, source, licence, lien de la licence, et
    mention de la modification (CC BY 4.0 : un morceau calé sur une vidéo est une adaptation)."""
    return f"Musique : « {p['titre']} » {MARQUE}, licence {LICENCE} ({LICENCE_URL}), extrait monté sous la voix"


def cle() -> str:
    """Empreinte de la liste des morceaux (clé du cache actions/cache)."""
    return hashlib.sha1("\n".join(url(p) for p in PISTES).encode()).hexdigest()[:16]


def choisir(seed: int) -> list:
    """Ordre d'essai déterministe : le morceau de l'épisode (graine), puis les suivants de la liste."""
    i = int(seed) % len(PISTES)
    return PISTES[i:] + PISTES[:i]


def _present(f: Path) -> bool:
    return f.exists() and f.stat().st_size > 100_000


def telecharger(p: dict, log=print, timeout: float = 40) -> bool:
    f = chemin(p)
    if _present(f):
        return True
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".part")
    try:
        req = urllib.request.Request(url(p), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as fh:
            shutil.copyfileobj(r, fh)
        with open(tmp, "rb") as fh:
            tete = fh.read(3)
        if tmp.stat().st_size < 100_000 or not (tete == b"ID3" or tete[:1] == b"\xff"):   # pas une page HTML
            raise ValueError(f"fichier inattendu ({tmp.stat().st_size} octets, début {tete!r})")
        tmp.replace(f)
        return True
    except Exception as e:
        log(f"[musique] téléchargement de « {p['titre']} » impossible : {type(e).__name__} {str(e)[:120]}")
        tmp.unlink(missing_ok=True)
        return False


def decoder(f: Path) -> np.ndarray:
    """mp3 → tableau (n, 2) float32 à 48 kHz."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2",
                        "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).copy()


def niveau_db(x: np.ndarray) -> float:
    """Niveau médian (dB) des tranches de 100 ms, sur la somme mono (comme ecart_voix)."""
    m = x.mean(1) if x.ndim > 1 else x
    h = SR // 10
    k = max(1, len(m) // h)
    e = np.sqrt((m[: k * h] ** 2).reshape(k, -1).mean(1) + 1e-12)
    return float(np.median(20 * np.log10(e)))


def _debut(x: np.ndarray, seuil_db: float = -45, maxi: float = 4.0) -> int:
    """Premier échantillon audible (saute le silence de tête du mp3, au plus `maxi` secondes)."""
    h = SR // 100
    k = min(len(x) // h, int(maxi * 100))
    if k == 0:
        return 0
    e = np.sqrt((x[: k * h] ** 2).mean(1).reshape(k, h).mean(1) + 1e-12)
    ok = np.nonzero(20 * np.log10(e) > seuil_db)[0]
    return int(ok[0] * h) if len(ok) else 0


def _fin(x: np.ndarray, seuil_db: float = -45, maxi: float = 6.0) -> int:
    """Dernier échantillon audible (sans le silence de queue : la reprise en boucle ne laisse pas de trou)."""
    return len(x) - _debut(x[::-1], seuil_db, maxi)


def _boucler(x: np.ndarray, n: int, xf: float = 1.5) -> np.ndarray:
    """Morceau plus court que la vidéo : repris depuis le début, fondu enchaîné à puissance constante."""
    k = min(int(xf * SR), len(x) // 3)
    w = np.linspace(0, np.pi / 2, k, dtype=np.float32)[:, None]
    out = x
    while len(out) < n:
        out = np.concatenate([out[:-k], out[-k:] * np.cos(w) + x[:k] * np.sin(w), x[k:]])
    return out


def enveloppe(n: int, punch: tuple | None, fin_entree: float = 0.25, fin_sortie: float = 0.4) -> np.ndarray:
    """Gain du fond : fondu d'entrée court, quasi-silence sur la chute (punch), fondu de sortie ~0,4 s."""
    g = np.ones(n, dtype=np.float32)
    fi = min(int(fin_entree * SR), n)
    g[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if punch:
        a, b = punch
        ka, kb = int(max(0.0, a - 0.2) * SR), int(min(n / SR, b + 0.05) * SR)
        r1, r2 = int(0.12 * SR), int(0.35 * SR)
        if kb - ka > r1:
            e = np.ones(n, dtype=np.float32)
            e[ka:ka + r1] = np.linspace(1, PLANCHER, r1)
            e[ka + r1:kb] = PLANCHER
            m = min(r2, n - kb)
            e[kb:kb + m] = np.linspace(PLANCHER, 1, r2)[:m]
            g *= e
    fo = min(int(fin_sortie * SR), n)
    g[n - fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return g


def fond(tl: dict, path: Path, seed: int, punch: tuple | None = None, log=print) -> dict | None:
    """Écrit `path` (music.wav stéréo 48 kHz, durée tl["total"]) depuis le morceau de Kevin MacLeod tiré de la graine.
    Renvoie la fiche du morceau (titre, crédit, licence…), ou None si aucun morceau n'est disponible (l'appelant
    repasse alors au beat synthétisé)."""
    total = float(tl["total"])
    n = int(total * SR)
    auto = config.get("MUSIQUE_TELECHARGER") != "false"
    ordre = choisir(seed)
    for k, p in enumerate(ordre):
        f = chemin(p)
        if not _present(f) and auto and k < 2:          # pas de longue série de téléchargements en fabrication
            telecharger(p, log)
        if not _present(f):
            if k == 0:
                log(f"[musique] « {p['titre']} » absent ({f}) : morceau suivant")
            continue
        try:
            x = decoder(f)
        except Exception as e:
            log(f"[musique] « {p['titre']} » illisible : {type(e).__name__} {str(e)[:160]}")
            continue
        if len(x) < 20 * SR:
            log(f"[musique] « {p['titre']} » trop court ({len(x) / SR:.1f} s) : morceau suivant")
            continue
        d0 = _debut(x)
        x = x[d0:_fin(x)]
        boucle = len(x) < n
        y = (_boucler(x, n) if boucle else x)[:n].copy()
        niv = niveau_db(y)
        if niv > -70:                                   # même niveau pour tous les morceaux, avant le mixage,
            crete = float(np.abs(y).max()) + 1e-9       # sans écrêter (morceau qui monte en crescendo)
            y *= min(10 ** ((NIVEAU_CIBLE_DB - niv) / 20), 0.97 / crete)
        y *= enveloppe(n, punch)[:, None]
        from . import audio
        audio.write_wav(path, np.clip(y, -0.98, 0.98).astype(np.float32))
        info = {"titre": p["titre"], "auteur": AUTEUR, "source": SOURCE, "url": url(p), "licence": LICENCE,
                "licence_url": LICENCE_URL, "humeur": p.get("humeur", ""), "credit": credit(p),
                "attribution": attribution(p), "debut_s": round(d0 / SR, 2), "boucle": boucle,
                "niveau_source_db": round(niv, 1)}
        if k:
            info["au_lieu_de"] = ordre[0]["titre"]
        return info
    return None


# ----------------------------------------------------------------- mesure (écart voix / fond, comme tools/son_reel)

def ecart_voix(out: Path, total: float, fond_: str = "libre") -> dict:
    """Mixe deux fois (avec et sans la voix, même sidechain) et compare, par tranches de 100 ms : niveau médian de
    la voix quand elle parle contre niveau du fond au même moment. Laisse mix.wav (avec voix) dans `out`."""
    from . import audio, qa
    audio.mix(out, total, fond=fond_, voix=0.0)
    b = audio.read_wav(out / "mix_raw.wav")
    audio.mix(out, total, fond=fond_)
    a = audio.read_wav(out / "mix_raw.wav")
    h = SR // 10
    k = min(len(a), len(b)) // h
    ra = np.sqrt((a[: k * h] ** 2).reshape(k, h).mean(1) + 1e-12)
    rb = np.sqrt((b[: k * h] ** 2).reshape(k, h).mean(1) + 1e-12)
    v = np.sqrt(np.maximum(ra ** 2 - rb ** 2, 1e-12))
    dv, db = 20 * np.log10(v), 20 * np.log10(rb)
    parle = dv > dv.max() - 30
    ld = qa.loudness(out / "mix.wav")
    return {"ecart_db": round(float(np.median(dv[parle]) - np.median(db[parle])), 1),
            "fond_median_db": round(float(np.median(db)), 1), "mix_lufs": ld.get("integrated_lufs"),
            "mix_crete_dbfs": ld.get("true_peak_dbfs")}


def _essai(narration: Path, dest: Path) -> None:
    """Chaque morceau présent mixé sous `narration` (voix réelle ou de test), avec une ambiance de ville comme en
    fabrication : écart voix / fond, sonie et crête du mix."""
    from . import audio, son
    voix = audio.read_wav(narration)
    total = round(len(voix) / SR - 0.1, 3)
    punch = (total - 6.0, total - 3.5)
    res = []
    for i, p in enumerate(PISTES):
        if not _present(chemin(p)):
            print(f"ABSENT | {p['titre']}")
            continue
        o = dest / slug(p)
        o.mkdir(parents=True, exist_ok=True)
        shutil.copy(narration, o / "narration.wav")
        audio.write_wav(o / "whoosh.wav", np.zeros(int(total * SR) + SR, dtype=np.float32))
        info = fond({"total": total}, o / "music.wav", i, punch, log=print)
        if not info or info["titre"] != p["titre"]:
            print(f"KO | {p['titre']} | illisible")
            continue
        son.ambiance({"id": "essai-musique", "city_id": "macronville"}, {"total": total, "shots": []}, o, punch)
        m = ecart_voix(o, total)
        res.append(m["ecart_db"])
        print(f"MIX | {info['titre']} | voix − fond {m['ecart_db']} dB | fond médian {m['fond_median_db']} dB | "
              f"mix {m['mix_lufs']} LUFS, crête {m['mix_crete_dbfs']} dBFS | source {info['niveau_source_db']} dB")
    if res:
        print(f"écart voix / fond : médiane {np.median(res):.1f} dB, de {min(res):.1f} à {max(res):.1f} dB")


def main(argv: list) -> int:
    cmd = argv[0] if argv else "liste"
    if cmd == "liste":
        for p in PISTES:
            print(f"{p['titre']}\t{url(p)}")
    elif cmd == "cle":
        print(cle())
    elif cmd == "telecharger":
        ok = sum(telecharger(p) for p in PISTES)
        print(f"[musique] {ok}/{len(PISTES)} morceaux dans {dossier()}")
    elif cmd == "verifier":
        for p in PISTES:
            f = chemin(p)
            try:
                d = len(decoder(f)) / SR if _present(f) else None
            except Exception:
                d = None
            print(f"{'OK ' if d else 'KO '} | {p['titre']} | {round(d, 1) if d else '-'} s | {f.name}")
    elif cmd == "essai":
        _essai(Path(argv[1]), Path(argv[2] if len(argv) > 2 else "output/essai_musique"))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
