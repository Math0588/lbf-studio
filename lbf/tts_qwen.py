"""Voix open source Qwen3-TTS (Alibaba, poids Apache-2.0, usage commercial autorisé) : le moteur de voix
française de Voicebox (jamiepine/voicebox, « l'alternative gratuite à ElevenLabs »), sur CPU, sans quota.

Le narrateur a été « dessiné » une fois par description écrite (modèle VoiceDesign : aucune voix réelle
copiée), puis il est cloné pour chaque épisode depuis cette référence (content/voix/narrateur.wav), donc la
même voix partout. Le modèle tourne dans son propre environnement (QWEN_PYTHON, installé par le workflow
de fabrication) via tools/qwen_worker.py. Si quoi que ce soit échoue, l'épisode passe au moteur suivant ;
jamais deux voix dans une vidéo.
Réglages (variables du dépôt) : TTS_ENGINE (auto = Qwen d'abord), QWEN_MODEL, QWEN_TEMPO (défaut 1.15)."""
from __future__ import annotations

import json
import os
import subprocess
import wave
from pathlib import Path

from . import config

PY = os.environ.get("QWEN_PYTHON", "/opt/qwen/bin/python")
WORKER = config.ROOT / "tools" / "qwen_worker.py"
VOIX = config.ROOT / "content" / "voix"
DEFAULT_MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
ATTRIBUTION = "Voix : Qwen3-TTS (Alibaba, licence Apache-2.0), narrateur créé par description"


def reference() -> tuple[Path, str] | None:
    """Voix du narrateur : content/voix/narrateur.wav + narrateur.txt (texte exact de l'extrait)."""
    w, t = VOIX / "narrateur.wav", VOIX / "narrateur.txt"
    if w.exists() and t.exists() and t.read_text(encoding="utf-8").strip():
        return w, t.read_text(encoding="utf-8").strip()
    return None


def available() -> bool:
    return Path(PY).exists() and WORKER.exists() and reference() is not None


def wanted() -> bool:
    e = (config.get("TTS_ENGINE") or "auto").lower()
    return available() and e in ("auto", "qwen")


def _finish(src: Path, dst: Path, tempo: float) -> float:
    trim = "silenceremove=start_periods=1:start_threshold=-45dB"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af",
                    f"{trim},areverse,{trim},areverse,atempo={tempo}", "-ar", "48000", "-ac", "1", str(dst)],
                   check=True)
    with wave.open(str(dst), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def synthesize_all(texts: list[str], out_dir: Path, max_voice_s: float | None = None, seed: int = 7) -> list[float]:
    """Toutes les phrases d'un épisode → seg_i.wav (48 kHz mono), modèle chargé une seule fois.
    max_voice_s : si la voix totale dépasse cette durée, elle est accélérée (au plus ×1,25)."""
    from .tts_elevenlabs import clean
    ref = reference()
    if not ref:
        raise RuntimeError("voix du narrateur absente (content/voix/narrateur.wav)")
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = [out_dir / f"qwen_{i}.wav" for i in range(len(texts))]
    job = {"mode": "clone", "model": config.get("QWEN_MODEL").strip() or DEFAULT_MODEL,
           "ref": str(ref[0]), "ref_text": ref[1], "seed": seed, "batch": int(config.get("QWEN_BATCH") or 4),
           "items": [{"text": clean(t), "out": str(r)} for t, r in zip(texts, raw)]}
    jf = out_dir / "qwen_job.json"
    jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    subprocess.run([PY, str(WORKER), str(jf)], check=True, timeout=5400)
    base = float(config.get("QWEN_TEMPO") or 1.15)
    raw = _reecouter(texts, raw, job, out_dir, base)
    durs = [_finish(r, out_dir / f"seg_{i}.wav", base) for i, r in enumerate(raw)]
    if max_voice_s and sum(durs) > max_voice_s:
        tempo = round(base * min(1.25, sum(durs) / max_voice_s), 3)
        print(f"[voix] Qwen : {sum(durs):.1f} s > {max_voice_s:.0f} s, accélération ×{tempo}", flush=True)
        durs = [_finish(r, out_dir / f"seg_{i}.wav", tempo) for i, r in enumerate(raw)]
    return durs


def _reecouter(texts: list[str], raw: list[Path], job: dict, out_dir: Path, tempo: float) -> list[Path]:
    """Une phrase mal dite est réenregistrée avant le rendu (lbf/oreille.py). Au moindre souci : voix d'origine."""
    try:
        from . import oreille
        from .tts_elevenlabs import clean
        entendre = oreille.ecouteur()
        if entendre is None:
            print("[oreille] Whisper absent : voix non réécoutée", flush=True)
            return raw

        def ecoute(wav: Path) -> str:                # au débit final, comme le spectateur
            essai = out_dir / "ecoute.wav"
            _finish(Path(wav), essai, tempo)
            return entendre(essai)

        def enregistrer(liste: list[tuple]) -> dict:
            wavs = {(i, k): out_dir / f"qwen_{i}_prise{k}.wav" for i, _, k in liste}
            j = {**job, "seed": int(job["seed"]) + 1000,
                 "items": [{"text": clean(t), "out": str(wavs[(i, k)])} for i, t, k in liste]}
            jf = out_dir / "qwen_prises.json"
            jf.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
            subprocess.run([PY, str(WORKER), str(jf)], check=True, timeout=2400)
            return {c: w for c, w in wavs.items() if w.exists()}

        prises = list(raw)
        journal = oreille.reprendre(texts, prises, enregistrer, ecoute)
        (out_dir / "oreille.json").write_text(json.dumps(journal, ensure_ascii=False, indent=1), encoding="utf-8")
        return prises
    except Exception as e:
        print(f"[oreille] réécoute impossible ({type(e).__name__}: {str(e)[:200]}) : voix d'origine gardée", flush=True)
        return raw


def report() -> dict:
    return {"engine": "qwen3-tts", "voice": "Qwen3-TTS, narrateur LBF", "attribution": ATTRIBUTION,
            "license": "Apache-2.0 (Alibaba Qwen)"}
