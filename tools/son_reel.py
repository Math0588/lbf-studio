"""Analyse de l'ambiance sonore d'une vidéo (reel de référence ou vidéo LBF), pour comparer les deux mixages.

Séparation des sources (Demucs htdemucs : voix / batterie / basse / reste), puis, sur une grille de 100 ms :
niveaux de chaque couche, part de musique tonale contre bruit d'ambiance (planéité spectrale), trous de musique
(musique coupée), silences, coups sonores (bruitages) et leur calage sur les coupes de l'image, changement du fond
sonore à chaque coupe. Sortie : un résumé chiffré (markdown) + une image (courbes par couche, coupes, silences).

python -m tools.son_reel <video> [sortie.png]       (dans GitHub Actions : workflow « Lire un reel »)
Ne garde ni n'envoie l'audio d'autrui : seulement des mesures et un graphique.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
HOP = 0.1                       # grille d'analyse (s)


def lire_audio(video: Path) -> np.ndarray:
    wav = video.with_name(video.stem + "_son.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "2", "-ar", str(SR),
                    "-c:a", "pcm_s16le", str(wav)], check=True)
    with wave.open(str(wav)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return a.reshape(-1, 2).T                     # (2, n)


def separer(st: np.ndarray) -> dict:
    """Demucs (API, sans passer par les fichiers audio). En cas d'échec : une seule couche « mix »."""
    try:
        import torch
        from demucs.apply import apply_model
        from demucs.pretrained import get_model
        m = get_model("htdemucs")
        m.eval()
        x = torch.from_numpy(st.copy())
        ref = x.mean(0)
        x = (x - ref.mean()) / (ref.std() + 1e-8)
        with torch.no_grad():
            y = apply_model(m, x[None], device="cpu", shifts=1, split=True, overlap=0.25, progress=False)[0]
        y = y * (ref.std() + 1e-8) + ref.mean()
        return {name: y[i].numpy() for i, name in enumerate(m.sources)}
    except Exception as e:                        # noqa: BLE001
        print("séparation impossible :", repr(e)[:300])
        return {}


def db(x: np.ndarray) -> np.ndarray:
    return 20 * np.log10(np.maximum(x, 1e-6))


def rms_grille(mono: np.ndarray) -> np.ndarray:
    h = int(SR * HOP)
    n = len(mono) // h
    return np.sqrt((mono[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12)


def spectres(mono: np.ndarray) -> np.ndarray:
    """Spectre de puissance par case de 100 ms (fenêtre 4096 centrée)."""
    h, nfft = int(SR * HOP), 4096
    n = len(mono) // h
    win = np.hanning(nfft)
    pad = np.pad(mono, (nfft // 2, nfft // 2))
    return np.array([np.abs(np.fft.rfft(pad[i * h:i * h + nfft] * win)) ** 2 for i in range(n)]) + 1e-12


def planeite(S: np.ndarray) -> np.ndarray:
    """1 = bruit (foule, vent, rumeur de ville), proche de 0 = son tonal (musique, notes tenues). 100 Hz-8 kHz."""
    f = np.fft.rfftfreq(4096, 1 / SR)
    b = S[:, (f > 100) & (f < 8000)]
    return np.exp(np.log(b).mean(1)) / b.mean(1)


def coupes(video: Path, seuil: float = 0.3) -> list[float]:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", f"select='gt(scene,{seuil})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [round(float(t), 2) for t in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def attaques(S: np.ndarray, rms: np.ndarray) -> list[int]:
    """Coups sonores (bruitages, impacts, whoosh) : pics de flux spectral nettement au-dessus du voisinage."""
    flux = np.maximum(np.diff(np.log(S), axis=0), 0).mean(1)
    flux = np.concatenate([[0], flux])
    out = []
    for i in range(1, len(flux) - 1):
        loc = flux[max(0, i - 15):i + 15]
        if flux[i] >= flux[i - 1] and flux[i] > flux[i + 1] and flux[i] > np.median(loc) + 2.5 * loc.std() \
                and db(rms[i]) > -45:
            out.append(i)
    return out


def segments(mask: np.ndarray, mini: int) -> list[tuple[float, float]]:
    out, a = [], None
    for i, v in enumerate(list(mask) + [False]):
        if v and a is None:
            a = i
        elif not v and a is not None:
            if i - a >= mini:
                out.append((round(a * HOP, 1), round(i * HOP, 1)))
            a = None
    return out


def analyser(video: Path, png: Path | None = None) -> dict:
    st = lire_audio(video)
    mix = st.mean(0)
    stems = separer(st)
    mono = {k: v.mean(0) for k, v in stems.items()}
    voix = mono.get("vocals")
    fond = sum(v for k, v in mono.items() if k != "vocals") if stems else mix
    musique_bas = (mono["drums"] + mono["bass"]) if stems else None
    autre = mono.get("other", fond)
    n = len(rms_grille(mix))
    R = {"mix": rms_grille(mix)[:n], "fond": rms_grille(fond)[:n]}
    if stems:
        R.update(voix=rms_grille(voix)[:n], batterie_basse=rms_grille(musique_bas)[:n], autre=rms_grille(autre)[:n])
    S_fond = spectres(fond)[:n]
    S_autre = spectres(autre)[:n]
    plat = planeite(S_autre)
    cuts = coupes(video)
    att = attaques(S_fond, R["fond"])

    parle = (db(R["voix"]) > db(R["voix"]).max() - 30) if stems else np.ones(n, bool)
    res: dict = {"duree_s": round(len(mix) / SR, 1), "coupes": len(cuts),
                 "coupes_par_10s": round(10 * len(cuts) / max(1, len(mix) / SR), 1)}
    med = lambda x, m=None: round(float(np.median(db(x[m] if m is not None else x))), 1)   # noqa: E731
    res["niveaux_db"] = {k: med(v) for k, v in R.items()}
    if stems:
        res["fond_sous_voix_db"] = round(med(R["voix"], parle) - med(R["fond"], parle), 1)
        res["musique_rythmee_db"] = med(R["batterie_basse"])
        actif = db(R["batterie_basse"]) > -50
        res["part_du_temps_avec_rythme"] = round(float(actif.mean()), 2)
        res["trous_de_rythme"] = segments(~actif, 3)
    res["planeite_mediane_reste"] = round(float(np.median(plat)), 3)
    res["part_bruit_ambiance"] = round(float((plat > 0.25).mean()), 2)        # foule, vent, rumeur
    res["part_tonal"] = round(float((plat < 0.08).mean()), 2)                 # notes, nappes, mélodie
    res["silences"] = segments(db(R["mix"]) < -45, 2)
    res["fond_tres_bas"] = segments(db(R["fond"]) < -50, 3)
    res["attaques"] = len(att)
    res["attaques_par_10s"] = round(10 * len(att) / max(1, len(mix) / SR), 1)
    ci = [int(round(c / HOP)) for c in cuts if 0 < c / HOP < n - 6]
    if ci:
        sur_coupe = [any(abs(a - c) <= 1 for a in att) for c in ci]
        res["coupes_avec_coup_sonore"] = round(float(np.mean(sur_coupe)), 2)
        chg, saut = [], []
        for c in ci:
            a, b = S_fond[max(0, c - 5):c].mean(0), S_fond[c + 1:c + 6].mean(0)
            la, lb = np.log(a), np.log(b)
            chg.append(float(1 - np.dot(la - la.mean(), lb - lb.mean()) /
                             (np.linalg.norm(la - la.mean()) * np.linalg.norm(lb - lb.mean()) + 1e-9)))
            saut.append(float(abs(db(R["fond"][c + 1:c + 6]).mean() - db(R["fond"][max(0, c - 5):c]).mean())))
        res["changement_fond_aux_coupes"] = round(float(np.median(chg)), 3)
        res["saut_niveau_fond_aux_coupes_db"] = round(float(np.median(saut)), 1)
        hors = [int(i) for i in np.linspace(8, n - 8, 40) if all(abs(i - c) > 8 for c in ci)]
        ref = []
        for c in hors:
            a, b = S_fond[c - 5:c].mean(0), S_fond[c + 1:c + 6].mean(0)
            la, lb = np.log(a), np.log(b)
            ref.append(float(1 - np.dot(la - la.mean(), lb - lb.mean()) /
                             (np.linalg.norm(la - la.mean()) * np.linalg.norm(lb - lb.mean()) + 1e-9)))
        res["changement_fond_hors_coupes"] = round(float(np.median(ref)), 3) if ref else None
    if stems:
        env = np.maximum(np.diff(db(R["batterie_basse"])), 0)
        env = env - env.mean()
        ac = np.correlate(env, env, "full")[len(env) - 1:]
        lags = np.arange(len(ac)) * HOP
        ok = (lags > 0.3) & (lags < 1.5)
        if ok.any() and res["part_du_temps_avec_rythme"] > 0.3:
            res["tempo_bpm_approx"] = round(60 / lags[ok][np.argmax(ac[ok])])
    L, Rr = st[0], st[1]
    res["largeur_stereo"] = round(float(1 - np.corrcoef(L, Rr)[0, 1]), 3) if L.std() > 0 and Rr.std() > 0 else 0.0
    res["coupes_s"] = cuts[:80]
    res["attaques_s"] = [round(i * HOP, 1) for i in att][:120]
    if png:
        dessiner(png, R, plat, cuts, res)
    return res


def dessiner(png: Path, R: dict, plat: np.ndarray, cuts: list, res: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = np.arange(len(R["mix"])) * HOP
    fig, ax = plt.subplots(2, 1, figsize=(14, 7), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    for k, c in (("voix", "#d62728"), ("batterie_basse", "#1f77b4"), ("autre", "#2ca02c"), ("fond", "#7f7f7f")):
        if k in R:
            ax[0].plot(t, db(R[k]), lw=0.9, color=c, label=k)
    for c in cuts:
        ax[0].axvline(c, color="k", lw=0.5, alpha=0.35)
        ax[1].axvline(c, color="k", lw=0.5, alpha=0.35)
    for a, b in res.get("silences", []):
        ax[0].axvspan(a, b, color="orange", alpha=0.3)
    for a in res.get("attaques_s", []):
        ax[0].plot([a], [-3], "v", color="purple", ms=4)
    ax[0].set_ylim(-70, 0)
    ax[0].set_ylabel("dBFS (100 ms)")
    ax[0].legend(loc="lower left", ncol=4, fontsize=8)
    ax[1].plot(t[:len(plat)], plat, color="#2ca02c", lw=0.8)
    ax[1].axhline(0.25, color="grey", ls="--", lw=0.6)
    ax[1].axhline(0.08, color="grey", ls=":", lw=0.6)
    ax[1].set_ylabel("planéité\n(1 = bruit)")
    ax[1].set_xlabel("s  (traits : coupes image · ▼ : coups sonores · orange : silences)")
    fig.tight_layout()
    fig.savefig(png, dpi=80)
    plt.close(fig)


def resume_md(nom: str, r: dict) -> list[str]:
    nv = r.get("niveaux_db", {})
    out = [f"### {nom}", "",
           f"- Durée {r['duree_s']} s · {r['coupes']} coupes ({r['coupes_par_10s']} / 10 s) · "
           f"{r['attaques']} coups sonores ({r['attaques_par_10s']} / 10 s)",
           "- Niveaux médians (dBFS) : " + ", ".join(f"{k} {v}" for k, v in nv.items())]
    if "fond_sous_voix_db" in r:
        out.append(f"- Fond sous la voix (quand elle parle) : {r['fond_sous_voix_db']} dB · rythme (batterie+basse) "
                   f"présent {int(100 * r['part_du_temps_avec_rythme'])} % du temps"
                   + (f", ~{r['tempo_bpm_approx']} bpm" if r.get("tempo_bpm_approx") else ""))
        if r.get("trous_de_rythme"):
            out.append(f"- Rythme coupé : {r['trous_de_rythme'][:20]}")
    out.append(f"- Reste (hors voix et rythme) : bruit d'ambiance {int(100 * r['part_bruit_ambiance'])} % du "
               f"temps, tonal {int(100 * r['part_tonal'])} % (planéité médiane {r['planeite_mediane_reste']})")
    if "changement_fond_aux_coupes" in r:
        out.append(f"- Le fond change aux coupes : {r['changement_fond_aux_coupes']} (hors coupes : "
                   f"{r.get('changement_fond_hors_coupes')}) · saut de niveau {r['saut_niveau_fond_aux_coupes_db']} dB"
                   f" · coupes avec un coup sonore : {int(100 * r['coupes_avec_coup_sonore'])} %")
    out.append(f"- Silences (< -45 dB) : {r['silences'][:15]} · fond quasi absent : {r['fond_tres_bas'][:15]}")
    out.append(f"- Largeur stéréo : {r['largeur_stereo']}")
    out.append("")
    return out


def main() -> int:
    v = Path(sys.argv[1])
    png = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    r = analyser(v, png)
    print("\n".join(resume_md(v.name, r)))
    print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
