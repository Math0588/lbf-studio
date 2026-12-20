"""Audio : timeline de narration, musique originale procédurale (aucune licence tierce), effets, mixage."""
from __future__ import annotations

import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

from . import tts

SR = 48000
GAP = 0.32  # silence entre deux segments d'un même plan


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        if wf.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(axis=1)
    if sr != SR:
        n = int(len(data) * SR / sr)
        data = np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data).astype(np.float32)
    return data


def write_wav(path: Path, data: np.ndarray, stereo: bool = False) -> None:
    data = np.clip(data, -1, 1)
    pcm = (data * 32767).astype(np.int16)
    if stereo and pcm.ndim == 1:
        pcm = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2 if stereo or pcm.ndim == 2 else 1)       # tableau (n, 2) : stéréo
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


class VoixIndisponible(RuntimeError):
    """La voix de secours (Piper) est refusée : la vidéo est reportée, sans pénaliser le script."""


def build_narration(ep: dict, out: Path) -> dict:
    """Synthétise chaque segment, calcule la durée de chaque plan depuis l'audio réel, écrit narration.wav."""
    audio_dir = out / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    segs = {s["id"]: s for s in ep["narration_segments"]}
    durs = {}
    import hashlib
    from . import tts_azure, voix_externe
    eng = tts_azure.engine()
    ext = voix_externe.available(ep)
    ext_files = voix_externe.split(ext, len(segs), audio_dir / "ext",
                                   [len(x["text"].split()) for x in ep["narration_segments"]]) if ext else None
    if ext_files:
        eng = "externe"
    voice_info = None
    from . import tts_elevenlabs
    if not ext_files and tts_elevenlabs.wanted():
        # voix ElevenLabs par l'API (secret ELEVENLABS_API_KEY) : tout l'épisode, sinon rien
        try:
            for sid, s in segs.items():
                durs[sid] = tts_elevenlabs.synthesize(s["text"], audio_dir / f"{sid}.wav")
            eng = "elevenlabs_api"
            voice_info = tts_elevenlabs.report()
        except Exception as e:
            durs = {}
            print(f"[voix] ElevenLabs indisponible ({str(e)[:240]}) : secours {eng}", flush=True)
    from . import tts_qwen
    if not ext_files and eng != "elevenlabs_api" and tts_qwen.wanted():
        # voix open source Qwen3-TTS (moteur de Voicebox), sans quota : tout l'épisode, sinon rien
        try:
            import shutil as _sh
            ids = list(segs)
            dd = tts_qwen.synthesize_all([segs[i]["text"] for i in ids], audio_dir / "qwen",
                                         max_voice_s=74.0 if ep.get("format_v6") else None)
            for i, sid in enumerate(ids):
                _sh.copyfile(audio_dir / "qwen" / f"seg_{i}.wav", audio_dir / f"{sid}.wav")
                durs[sid] = dd[i]
            eng = "elevenlabs_api"          # même chemin : narration prête, on saute la boucle de synthèse
            voice_info = tts_qwen.report()
        except Exception as e:
            durs = {}
            print(f"[voix] Qwen3-TTS indisponible ({str(e)[:240]}) : secours suivant", flush=True)
    from . import tts_gemini
    if not ext_files and eng != "elevenlabs_api" and tts_gemini.wanted():
        # voix Google Gemini (clé gratuite) : une requête pour tout l'épisode, découpée phrase par phrase
        try:
            import shutil as _sh
            ids = list(segs)
            style = ep.get("style_voix") or (tts_gemini.STYLE_POSE if ep.get("format_v5") else
                                             tts_gemini.STYLE_CONTEUR if ep.get("format_v6") else None)
            dd = tts_gemini.synthesize_all([segs[i]["text"] for i in ids], audio_dir / "gemini", style,
                                           max_voice_s=74.0 if ep.get("format_v6") else None)
            for i, sid in enumerate(ids):
                _sh.copyfile(audio_dir / "gemini" / f"seg_{i}.wav", audio_dir / f"{sid}.wav")
                durs[sid] = dd[i]
            eng = "elevenlabs_api"          # même chemin : narration prête, on saute la boucle de synthèse
            voice_info = tts_gemini.report()
        except Exception as e:
            durs = {}
            print(f"[voix] Gemini indisponible ({str(e)[:240]}) : secours {eng}", flush=True)
    from . import tts_chatterbox
    if not ext_files and eng != "elevenlabs_api" and tts_chatterbox.wanted():
        # voix open source Chatterbox (MIT) : tout l'épisode en un appel, sinon rien
        try:
            import shutil as _sh
            ids = list(segs)
            dd = tts_chatterbox.synthesize_all([segs[i]["text"] for i in ids], audio_dir / "cbx")
            for i, sid in enumerate(ids):
                _sh.copyfile(audio_dir / "cbx" / f"seg_{i}.wav", audio_dir / f"{sid}.wav")
                durs[sid] = dd[i]
            eng = "elevenlabs_api"          # même chemin : narration déjà prête, on saute la boucle de synthèse
            voice_info = tts_chatterbox.report()
        except Exception as e:
            durs = {}
            print(f"[voix] Chatterbox indisponible ({str(e)[:240]}) : secours {eng}", flush=True)
    last_id = ep["narration_segments"][-2]["id"] if len(ep["narration_segments"]) > 1 else None
    if eng == "piper" and not ext_files and tts.config.get("REQUIRE_GOOD_VOICE") != "false":
        raise VoixIndisponible("aucune voix de qualité n'a répondu (quota Gemini ? clé absente ?) : vidéo reportée")
    for sid, s in segs.items():
        if eng == "elevenlabs_api":
            break
        ls = ep.get("voice_length_scale")
        vname = (tts_azure.config.get("AZURE_VOICE") or tts_azure.DEFAULT_VOICE) if eng == "azure" \
            else tts.config.get("VOICE_MODEL")
        key = hashlib.sha1((eng + "|" + vname + "|" + str(ls) + "|" + s["text"]).encode()).hexdigest()
        wav, stamp = audio_dir / f"{sid}.wav", audio_dir / f"{sid}.key"
        if eng == "externe":
            import shutil as _sh
            idx = list(segs).index(sid)
            _sh.copyfile(ext_files[idx], wav)
            with wave.open(str(wav), "rb") as wf:
                durs[sid] = wf.getnframes() / float(wf.getframerate())
            voice_info = {"engine": "elevenlabs", "attribution": voix_externe.ATTRIBUTION}
            continue
        if wav.exists() and stamp.exists() and stamp.read_text() == key:   # cache : même texte, même voix
            with wave.open(str(wav), "rb") as wf:
                durs[sid] = wf.getnframes() / float(wf.getframerate())
            continue
        if eng == "azure":
            try:
                durs[sid] = tts_azure.synthesize(s["text"], wav, s.get("accent_words"), last=(sid == last_id))
                voice_info = tts_azure.report()
                stamp.write_text(key)
                continue
            except Exception as e:  # quota, réseau… : secours Piper pour tout l'épisode
                print(f"[voix] Azure indisponible ({e}) : secours Piper")
                eng = "piper"
                key = hashlib.sha1(("piper|" + tts.config.get("VOICE_MODEL") + "|" + str(ls) + "|"
                                    + s["text"]).encode()).hexdigest()
        durs[sid] = tts.synthesize(s["text"], wav, length_scale=ls)
        stamp.write_text(key)
    quotes = quote_clips(ep)        # vraie réplique du politicien juste après la phrase qui la cite
    quote_cues = []
    timeline = []   # (segment_id, start, end)
    shots = []
    t = 0.0
    for sc in ep["scenes"]:
        start = t
        t += sc.get("lead_in", 0.12)
        for i, nid in enumerate(sc["narration_ids"]):
            if i:
                t += GAP
            timeline.append({"id": nid, "start": round(t, 3), "end": round(t + durs[nid], 3)})
            t += durs[nid]
            if nid in quotes:
                f, qd = quotes[nid]
                quote_cues.append((round(t + 0.08, 3), "clip:" + f))
                t += qd + 0.18
        t += sc.get("tail", 0.25)
        if not sc["narration_ids"]:
            t = start + sc.get("dur", 1.5)   # plan muet (insert visuel, carte de fin)
        shots.append({"id": sc["id"], "start": round(start, 3), "dur": round(t - start, 3)})
    total = t
    track = np.zeros(int(total * SR) + SR // 10, dtype=np.float32)
    for seg in timeline:
        d = read_wav(audio_dir / f"{seg['id']}.wav")
        i = int(seg["start"] * SR)
        track[i:i + len(d)] += d[: len(track) - i]
    write_wav(out / "narration.wav", track)
    info = {"total": round(total, 3), "segments": timeline, "shots": shots, "quote_cues": quote_cues,
            "voice": voice_info if eng in ("azure", "externe", "elevenlabs_api") and voice_info else tts.voice_report(tts.config.get("VOICE_MODEL"))}
    (out / "timeline.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


# ----------------------------------------------------------------- musique originale (générée, CC0 de fait)

def _env(n, a=0.005, r=0.25):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def _pluck(freq, dur, bright=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + bright * 0.35 * np.sin(4 * np.pi * freq * t) + 0.12 * np.sin(6 * np.pi * freq * t)
    return (s * _env(n, 0.003, 0.18)).astype(np.float32)


def _kick(dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 18) + 45
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)).astype(np.float32)


def _hat(dur=0.06, seed=0):
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n).astype(np.float32)
    x = np.diff(x, prepend=0)  # passe-haut grossier
    return x * np.exp(-np.arange(n) / SR * 60) * 0.3


def _noise(n, seed=0):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def _clap(seed=0):
    n = int(0.16 * SR)
    x = np.diff(_noise(n, seed), prepend=0)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 40)
    return ((x * 0.6 + body * 0.5) * np.exp(-t * 28)).astype(np.float32)


def _sub(freq, dur):
    """Basse 808 : sinus qui glisse légèrement, saturé (porte sur les haut-parleurs de téléphone)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + 0.6 * np.exp(-t * 30))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.004) * np.exp(-t * 2.2)
    return np.tanh(y * 2.2).astype(np.float32) * 0.8


def _stab(freqs, dur, bright=0.8):
    """Accord bref façon cordes staccato (harmoniques additives)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float32)
    for f in freqs:
        for k in range(1, 6):
            y += np.sin(2 * np.pi * f * k * t) * (bright ** (k - 1)) / k
    return (y / len(freqs) * _env(n, 0.006, 0.12)).astype(np.float32)


def _crash(dur=0.9, seed=3):
    n = int(dur * SR)
    x = np.diff(_noise(n, seed), prepend=0)
    return (x * np.exp(-np.arange(n) / SR * 4.5) * 0.35).astype(np.float32)


def _riser(dur=0.6, seed=5):
    n = int(dur * SR)
    x = _noise(n, seed)
    y = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for j in range(n):                       # filtre qui s'ouvre : souffle montant
        a = 0.01 + 0.6 * (j / n) ** 2
        acc += a * (x[j] - acc)
        y[j] = acc
    return y * np.linspace(0, 1, n) ** 2 * 0.9


STYLES = ("pizz", "trap", "marche", "tension")
_BPM = {"pizz": 104, "trap": 140, "marche": 116, "tension": 124}


def _put(mix, sig, t, gain=1.0):
    k = int(t * SR)
    if 0 <= k < len(mix):
        seg = sig[: len(mix) - k] * gain
        mix[k:k + len(seg)] += seg


def make_music(total: float, path: Path, bpm: float | None = None, seed: int = 1, cuts: list | None = None,
               punch: tuple | None = None, style: str | None = None) -> str:
    """Musique originale générée localement (aucune licence), différente d'un épisode à l'autre :
    4 ambiances × tonalité variable. Pleine énergie dès 0 s, accents sur les coupes, silence juste avant
    la chute (la phrase drôle tombe dans le vide, puis le boom), fin sèche qui reboucle sur le début."""
    style = style or STYLES[seed % len(STYLES)]
    bpm = bpm or _BPM[style]
    tr = 2 ** (((seed // 7) % 8 - 3) / 12)          # transposition : -3 à +4 demi-tons
    beat = 60 / bpm
    step = beat / 2
    n = int((total + 1) * SR)
    mix = np.zeros(n, dtype=np.float32)
    C = {"C3": 130.81, "D3": 146.83, "Eb3": 155.56, "F3": 174.61, "G3": 196.0, "Ab3": 207.65, "Bb3": 233.08,
         "C4": 261.63, "D4": 293.66, "Eb4": 311.13, "E4": 329.63, "F4": 349.23, "G4": 392.0, "A4": 440.0,
         "B3": 246.94, "A3": 220.0, "C5": 523.25, "G2": 98.0, "C2": 65.41, "F2": 87.31, "Ab2": 103.83, "Bb2": 116.54}
    f = lambda k: C[k] * tr
    i, t = 0, 0.0
    while t < total + 0.5:
        if style == "pizz":                                       # ironique, comédie
            motif = ["C4", "E4", "G4", "E4", "F4", "A4", "G4", None, "E4", "D4", "C4", "D4", "E4", None, "G3", None]
            nt = motif[i % 16]
            if nt:
                _put(mix, _pluck(f(nt), step * 1.6, 0.6), t, 0.22)
            if i % 2 == 0:
                _put(mix, _hat(seed=i), t, 0.25)
            if i % 4 == 0:
                _put(mix, _kick(), t, 0.5)
            if i % 8 == 0:
                _put(mix, _pluck(f(["C3", "C3", "F3", "G3"][(i // 8) % 4]), beat * 3.5, 0.2), t, 0.3)
        elif style == "trap":                                     # énergie réseaux : 808 + charleston rapide
            _put(mix, _hat(0.04, seed=i), t, 0.18)
            if i % 4 == 2:
                _put(mix, _hat(0.04, seed=i + 99), t + step / 2, 0.12)   # roulement
            if i % 8 == 0:
                _put(mix, _kick(), t, 0.55)
                _put(mix, _sub(f(["C2", "C2", "Ab2", "Bb2"][(i // 16) % 4]), beat * 1.8), t, 0.45)
            if i % 8 == 4:
                _put(mix, _clap(seed=i), t, 0.4)
            if i % 16 == 0:
                _put(mix, _pluck(f(["C4", "Eb4", "G4"][(i // 16) % 3]) * 2, step * 3, 0.9), t, 0.1)
        elif style == "marche":                                   # fanfare absurde (oum-pa)
            if i % 4 == 0:
                _put(mix, _pluck(f(["C3", "G2", "F2", "G2"][(i // 4) % 4]), beat * 0.9, 0.3), t, 0.42)
                _put(mix, _kick(), t, 0.35)
            if i % 4 == 2:
                _put(mix, _stab([f("C4"), f("E4"), f("G4")] if (i // 8) % 2 == 0 else [f("B3"), f("D4"), f("G4")],
                                beat * 0.5, 0.6), t, 0.2)
                _put(mix, _hat(0.05, seed=i), t, 0.2)
            if i % 16 == 14:
                _put(mix, _pluck(f("C5"), step, 0.9), t, 0.12)
        else:                                                     # tension : ostinato mineur, suspense
            if i % 2 == 0:
                _put(mix, _stab([f(["C3", "C3", "Eb3", "D3"][(i // 8) % 4]), f("G3")], step * 0.9, 0.7), t, 0.24)
            if i % 4 == 0:
                _put(mix, _kick(), t, 0.45)
            if i % 8 == 4:
                _put(mix, _clap(seed=i), t, 0.22)
            if i % 32 == 0:
                _put(mix, _sub(f("C2"), beat * 3), t, 0.3)
        i += 1
        t += step
    for c in cuts or []:                                          # accent sur chaque coupe
        _put(mix, _kick(), c, 0.35)
        _put(mix, _crash(0.5, seed=int(c * 10)), c, 0.25)
    if punch:                                                     # montée, puis vide sous la chute, puis retour
        a, b = punch
        r = _riser(0.6)
        _put(mix, r, max(0.0, a - 0.25 - 0.6), 0.5)
        ka, kb = int(max(0, a - 0.25) * SR), int(min(total, b + 0.05) * SR)
        fd = int(0.02 * SR)
        if kb - ka > 2 * fd:
            mix[ka:ka + fd] *= np.linspace(1, 0, fd)
            mix[ka + fd:kb] = 0
            mix[kb:kb + fd] *= np.linspace(0, 1, fd)
            _put(mix, _crash(0.9), b + 0.05, 0.5)
    mix = mix[: int(total * SR)]
    fd = int(0.03 * SR)                                           # fin sèche (pas de fondu long) : la boucle repart
    mix[-fd:] *= np.linspace(1, 0, fd)
    mix /= max(1e-6, np.abs(mix).max()) / 0.7
    write_wav(path, mix)
    return style


def hook_hit(path: Path, at: float = 0.0) -> None:
    """Impact sur la piste d'effets (0 s, ou quand le panneau de la loi s'écrase) : arrêt du pouce."""
    d = read_wav(path)
    k0 = int(at * SR)
    hit = np.zeros(int(0.6 * SR), dtype=np.float32)
    k = _kick(0.5) * 0.9
    hit[: len(k)] += k
    c = _crash(0.6, seed=11)
    hit[: len(c)] += c * 0.8
    s = _sub(55.0, 0.5)
    hit[: len(s)] += s * 0.5
    n = max(0, min(len(d) - k0, len(hit)))
    d[k0:k0 + n] += hit[:n] * 0.8
    write_wav(path, d)


def make_whooshes(times: list, total: float, path: Path) -> None:
    n = int(total * SR) + SR
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(7)
    for t in times:
        d = int(0.38 * SR)
        x = rng.standard_normal(d).astype(np.float32)
        # bruit filtré par moyenne glissante dont la largeur décroît : balayage montant
        y = np.zeros(d, dtype=np.float32)
        acc = 0.0
        for j in range(d):
            a = 0.02 + 0.5 * j / d
            acc += a * (x[j] - acc)
            y[j] = acc
        env = np.sin(np.linspace(0, np.pi, d)) ** 2
        k = max(0, int((t - 0.19) * SR))
        seg = (y * env * 0.5)[: n - k]
        out[k:k + len(seg)] += seg
    write_wav(path, out[: int(total * SR)])


# Volume final : -14 LUFS est le repère courant des réseaux, beaucoup de créateurs poussent vers -12/-10
# pour plus d'impact dans le fil ; -12 avec crête à -1 dB (aucune saturation).
LUFS = -12


# Niveau de la musique et force du sidechain. « film » : musique de film nettement sous la voix (~16 dB) ;
# « groove » : beat continu à peine sous la voix (~4-6 dB), qui pompe légèrement quand elle parle (comme les reels
# de référence mesurés par tools/son_reel.py).
# « libre » : vrai morceau de Kevin MacLeod (lbf/musique_libre.py, niveau calé avant mixage) ~7-9 dB sous la voix
# quand elle parle, sidechain doux (pas de pompage audible sur un vrai morceau). Mesuré (musique_libre.ecart_voix) :
# 7,1 dB avec toute la pile son sur lsv-v001 ; les 14 vrais morceaux + ambiance (GitHub Actions) : médiane 8,9 dB
# (7,8-10,2) sous une narration ElevenLabs, 8,1 dB (7,2-9,4) sous espeak-ng ; bruitages et whooshes : ~-0,7 dB.
FONDS = {"film": "volume=0.32[m];[m][sc1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350",
         "groove": "volume=1.8[m];[m][sc1]sidechaincompress=threshold=0.05:ratio=2.5:attack=12:release=220",
         "libre": "volume=1.19[m];[m][sc1]sidechaincompress=threshold=0.04:ratio=3:attack=15:release=300",
         # « nappe » (format histoire, son.nappe) : note de basse tenue + pouls, sidechain doux et lent (pas de pompage)
         "nappe": "volume=1.3[m];[m][sc1]sidechaincompress=threshold=0.05:ratio=2:attack=40:release=600"}


def mix(out: Path, total: float, fond: str = "film", voix: float = 1.0) -> dict:
    """Voix au premier plan, musique atténuée sous la voix (sidechain), normalisation EBU R128 en 2 passes.
    voix=0 : mixage sans la voix (le sidechain l'écoute toujours) — sert à mesurer le fond seul."""
    raw = out / "mix_raw.wav"
    # pistes du son de film (lbf/son.py), si présentes : ambiance de la ville (baissée sous la voix) et bruitages
    amb, fol = (out / "ambiance.wav").exists(), (out / "foley.wav").exists()
    st = "aformat=sample_fmts=fltp:channel_layouts=stereo"
    fc = (f"[0:a]{st},asplit=3[vin][sc1][sc2];"
          f"[1:a]{st},{FONDS.get(fond, FONDS['film'])}[md];"
          "[vin]highpass=f=80,equalizer=f=250:t=q:w=1.2:g=-2.5,equalizer=f=3500:t=q:w=1.0:g=3,"
          f"acompressor=threshold=0.08:ratio=4:attack=4:release=100:makeup=1.5,volume={voix}[v];"
          f"[2:a]{st},volume=0.5[w];")
    ins = ["-i", "narration.wav", "-i", "music.wav", "-i", "whoosh.wav"]
    labels = "[v][md][w]"
    if amb:
        ins += ["-i", "ambiance.wav"]
        fc += (f"[{len(ins) // 2 - 1}:a]{st},volume=0.17[am];"
               "[am][sc2]sidechaincompress=threshold=0.05:ratio=3:attack=30:release=500[ad];")
        labels += "[ad]"
    else:
        fc += "[sc2]anullsink;"
    if fol:
        ins += ["-i", "foley.wav"]
        fc += f"[{len(ins) // 2 - 1}:a]{st},volume=0.6[fo];"
        labels += "[fo]"
    fc += f"{labels}amix=inputs={labels.count('[')}:normalize=0:duration=first[a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", fc, "-map", "[a]",
                    "-ar", str(SR), "-ac", "2", raw.name], cwd=out, check=True)
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw.name, "-af",
                        f"loudnorm=I={LUFS}:TP=-2:LRA=9:print_format=json", "-f", "null", "-"],
                       cwd=out, capture_output=True, text=True, encoding="utf-8", errors="replace")
    js = p.stderr[p.stderr.rfind("{"): p.stderr.rfind("}") + 1]
    m = json.loads(js)
    af = (f"loudnorm=I={LUFS}:TP=-2:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
          # limiteur suréchantillonné ×4 : tient aussi les crêtes entre échantillons (« pop » du mot-gag, format v6)
          # passe-bas 17,5 kHz : l'AAC coupe là de toute façon, et ce qu'il enlève faisait remonter la crête
          # fondu d'entrée de 30 ms : un départ plein pot dès le 1er échantillon faisait déborder la 1re trame AAC
          "afade=t=in:st=0:d=0.03,lowpass=f=17500,aresample=192000,alimiter=limit=0.6:attack=1:release=60:level=0,aresample=48000")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw.name, "-af", af, "-ar", str(SR), "mix.wav"],
                   cwd=out, check=True)
    return m


# ----------------------------------------------------------------- bruitages « mèmes » (synthétisés, libres de droits)

def _sfx(kind: str, rng) -> np.ndarray:
    def t_(d):
        return np.arange(int(d * SR)) / SR
    if kind == "boom":          # basse qui tombe, façon « vine boom »
        t = t_(1.1)
        f = 62 * np.exp(-t * 1.4) + 34
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
        x[: int(0.004 * SR)] += rng.standard_normal(int(0.004 * SR)) * 0.6
        return np.tanh(x * 2.2) * 0.95
    if kind == "explosion":     # souffle grave + grondement
        t = t_(1.6)
        n = rng.standard_normal(len(t))
        y, acc = np.zeros_like(n), 0.0
        for j in range(len(n)):
            acc += (0.02 + 0.25 * np.exp(-t[j] * 6)) * (n[j] - acc)
            y[j] = acc
        boom = _sfx("boom", rng)
        boom = np.pad(boom, (0, max(0, len(t) - len(boom))))[: len(t)]
        return np.tanh(y * 6 * np.exp(-t * 2.4) + boom * 0.7) * 0.95
    if kind == "scratch":       # scratch de vinyle
        t = t_(0.32)
        f = 900 + 700 * np.sin(2 * np.pi * 9 * t)
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + rng.standard_normal(len(t)) * 0.35
        return x * np.sin(np.linspace(0, np.pi, len(t))) * 0.8
    if kind == "airhorn":       # trois coups de corne
        out = []
        for d in (0.16, 0.16, 0.42):
            t = t_(d)
            x = sum(((2 * ((f * t) % 1) - 1)) for f in (466, 470, 587, 698)) / 4
            out += [np.tanh(x * 2.5) * np.minimum(1, t / 0.01) * 0.8, np.zeros(int(0.05 * SR))]
        return np.concatenate(out)
    if kind == "trombone":      # « wah wah wah waaah »
        out = []
        for f0, d in ((233, 0.38), (220, 0.38), (208, 0.38), (196, 1.0)):
            t = t_(d)
            f = f0 * (1 + (0.02 * np.sin(2 * np.pi * 6 * t) if d > 0.5 else 0))
            ph = 2 * np.pi * np.cumsum(f) / SR
            x = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) / 1.8
            out.append(x * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.08) * 0.7)
        return np.concatenate(out)
    if kind == "pop":           # bruitage du mot-gag (format v6) : « bloup » court et montant, reconnaissable
        t = t_(0.16)
        f = 380 + 900 * (t / 0.16) ** 0.6
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)
        return np.tanh(x * 1.6) * 0.42
    if kind == "boom":          # explosion (action « explosion » du format v6)
        n = int(1.2 * SR)
        out = np.zeros(n, dtype=np.float32)
        for sig, g in ((_kick(0.6), 1.0), (_crash(1.1, seed=7), 0.9), (_sub(42.0, 1.0), 0.8)):
            sig = sig[:n].astype(np.float32)
            out[: len(sig)] += sig * g
        return np.tanh(out * 1.4) * 0.7
    if kind == "ding":
        t = t_(0.9)
        return (np.sin(2 * np.pi * 1760 * t) + 0.4 * np.sin(2 * np.pi * 2640 * t)) * np.exp(-t * 5) * 0.5
    raise ValueError(kind)


def meme_cues(ep: dict, timeline: dict) -> list:
    """Bruitages avec parcimonie (1 à 3 par vidéo), choix déterministe par épisode.
    Chute (avant-dernière phrase) : boom / explosion / trombone ; retournement de la phrase 2 : scratch ;
    parfois une corne sur une citation exacte."""
    import hashlib
    h = int(hashlib.sha1(ep["id"].encode()).hexdigest(), 16)
    segs = timeline["segments"]
    kinds = {s["id"]: s.get("claim_type") for s in ep["narration_segments"]}
    cues = []
    if len(segs) < 3:
        return cues
    bank = meme_bank()
    city = ep.get("city_id") or ep.get("city")

    # format histoire : plus d'explosion systématique à la chute (retour du 20/12 : « ya tjrs un truc qui explose »)
    calme = {"vine_boom", "et_bim", "macron_explosion", "ca_va_peter"} if ep.get("format_histoire") else set()

    def pick(role, salt):
        c = [m for m in bank if role in m.get("role", []) and (not m.get("cities") or city in m["cities"])
             and m["key"] not in calme]
        own = [m for m in c if m.get("cities")]          # son propre à la ville en priorité (ex. Macron explosion)
        c = own or c
        return ("clip:" + c[(h >> salt) % len(c)]["file"]) if c else None

    # bruitage « au bon moment » : le son illustre le sens de la phrase (mots-clés), au plus 2 + la chute
    texts = {s["id"]: s["text"].lower() for s in ep["narration_segments"]}
    by_key = {m["key"]: "clip:" + m["file"] for m in bank}
    KW = [(r"\b(personne|rien|vide|silence|aucun)\b", ["crickets"]),
          (r"\b(bravo|record|félicit|champion|génial)", ["applause", "ah_bah_bravo"]),
          (r"\b(perd|perdu|raté|échec|défaite|éliminé|recalé|jamais élu)", ["mission_failed", "sad_violin"]),
          (r"(milliard|\d+ ?%|\bmillion)", ["oh_my_god_wow", "emotional_damage", "dun_dun_dun"]),
          (r"\b(vite|course|courant|rapide|en courant|fuient|partis)", ["tequila_heineken", "wesh_alors"]),
          (r"\b(explos|boum|bim|baston|bagarre|se battent)", ["et_bim", "vine_boom", "ca_va_peter"]),
          (r"\b(honte|scandale|n'importe quoi)", ["cest_honteux", "je_pete_ma_biere"]),
          (r"\bquoi\s*\?", ["quoi_feur"]),
          (r"\?", ["bruh", "dun_dun_dun"])]
    used_times = []
    for seg in segs[1:-2]:
        if len(used_times) >= 2:
            break
        t = texts.get(seg["id"], "")
        for pat, keys in KW:
            if re.search(pat, t):
                cand = [by_key[k] for k in keys if k in by_key and by_key[k] not in [c[1] for c in cues]]
                if cand:
                    used_times.append(seg["end"])
                    cues.append((seg["end"] + 0.04, cand[h % len(cand)]))
                break
    punch = segs[-2]
    cues.append((punch["end"] + 0.05, pick("chute", 1) or (["trombone", "scratch"][h % 2] if calme else
                                                           ["boom", "explosion", "trombone", "boom"][h % 4])))
    if used_times:
        return cues
    if (h >> 3) % 2 == 0:
        cues.append((segs[1]["end"] + 0.02, pick("retournement", 4) or "scratch"))
    mids = [s for s in segs[2:-2] if kinds.get(s["id"]) in ("citation_exacte", "fait_public")]
    if mids and (h >> 5) % 3 == 0 and len(cues) < 2:
        cues.append((mids[0]["end"] + 0.02, pick("scandale", 6) or "airhorn"))
    return cues


def boom_cues(ep: dict, timeline: dict) -> list:
    """Format v6 : une explosion sonore à chaque action « explosion »."""
    starts = {sh["id"]: (sh["start"], sh["dur"]) for sh in timeline.get("shots", [])}
    return [(round(starts[e["shot"]][0] + e.get("at", 0.3) * starts[e["shot"]][1] + 0.15, 3), "boom")
            for e in ep.get("events", []) if e.get("type") == "explosion" and e.get("shot") in starts]


def gag_cues(ep: dict, timeline: dict) -> list:
    """Format v6 : un « pop » à chaque mot-gag (au plus 14 ; jamais deux à moins de 0,6 s)."""
    from .captions_v2 import gag_times
    out, last = [], -9.0
    for t in gag_times(ep, timeline):
        if t - last >= 0.6 and len(out) < 14:
            out.append((max(0.0, t - 0.03), "pop"))
            last = t
    return out


def _n(x: str) -> str:
    import unicodedata
    x = unicodedata.normalize("NFKD", x.lower())
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in x if not unicodedata.combining(c))).split())


QUOTE_MAX_S = 2.8


def quote_clips(ep: dict, limit: int = 1) -> dict:
    """{segment_id: (fichier, durée)} pour les phrases qui citent une réplique dont on a le vrai son validé."""
    city = ep.get("city_id") or ep.get("city")
    bank = [m for m in meme_bank() if m.get("quote_match") and (not m.get("cities") or city in m["cities"])]
    out = {}
    for seg in ep["narration_segments"]:
        if len(out) >= limit:
            break
        words = f" {_n(seg['text'])} "
        for m in bank:
            if f" {_n(m['quote_match'])} " in words and m["file"] not in [v[0] for v in out.values()]:
                out[seg["id"]] = (m["file"], min(QUOTE_MAX_S, float(m.get("duration") or 2.0)))
                break
    return out


def meme_bank() -> list:
    """Sons mèmes réels téléchargés (assets/memes/manifest.json), vide sinon."""
    from . import config
    p = config.ASSETS / "memes" / "manifest.json"
    if not p.exists():
        return []
    return [m for m in json.loads(p.read_text(encoding="utf-8"))
            if m.get("ok") and m.get("approved") and (config.ASSETS / "memes" / m["file"]).exists()]


def add_sfx(path: Path, cues: list) -> None:
    """Ajoute les bruitages à la piste d'effets existante (whoosh.wav)."""
    base = read_wav(path)
    rng = np.random.default_rng(11)
    from . import config
    for t, kind in cues:
        if kind.startswith("clip:"):
            x = read_wav(config.ASSETS / "memes" / kind[5:])[: int(QUOTE_MAX_S * SR)] * 0.9
            fade = min(len(x), int(0.12 * SR))
            if fade:
                x[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        else:
            x = _sfx(kind, rng).astype(np.float32)
        k = int(t * SR)
        if k >= len(base):
            continue
        seg = x[: len(base) - k]
        base[k:k + len(seg)] += seg
    write_wav(path, base)
