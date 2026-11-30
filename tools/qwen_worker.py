"""Synthèse Qwen3-TTS (Alibaba, poids Apache-2.0), le moteur de voix de Voicebox, sur CPU, dans son propre
environnement Python (installé par le workflow, chemin QWEN_PYTHON).

Entrée : un JSON
  {"mode": "design", "model": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
   "items": [{"text": ..., "instruct": "description de la voix", "out": "x.wav"}], "seed": 7}
  {"mode": "clone", "model": "Qwen/Qwen3-TTS-12Hz-1.7B-Base", "ref": "narrateur.wav", "ref_text": "...",
   "items": [{"text": ..., "out": "x.wav"}], "seed": 7, "batch": 4}
La voix « dessinée » (design) sert d'unique référence au clonage : même narrateur dans tous les épisodes.
Graine fixe : même texte → même audio."""
import json
import os
import sys
import time

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

job = json.load(open(sys.argv[1], encoding="utf-8"))
torch.set_num_threads(max(1, os.cpu_count() or 1))
t0 = time.time()
model = Qwen3TTSModel.from_pretrained(job["model"], device_map="cpu", dtype=torch.float32)
print(f"[qwen] {job['model']} chargé en {time.time() - t0:.0f} s", flush=True)
seed = int(job.get("seed", 7))
items = job["items"]
gen = {k: job[k] for k in ("temperature", "top_p", "top_k", "repetition_penalty") if k in job}


def save(wav, sr, out, t):
    sf.write(out, wav, sr)
    print(f"[qwen] {out} : {len(wav) / sr:.1f} s d'audio en {time.time() - t:.0f} s", flush=True)


if job["mode"] == "design":
    for it in items:
        t = time.time()
        torch.manual_seed(seed)
        wavs, sr = model.generate_voice_design(text=it["text"], language="French", instruct=it["instruct"], **gen)
        save(wavs[0], sr, it["out"], t)
else:
    prompt = model.create_voice_clone_prompt(ref_audio=job["ref"], ref_text=job["ref_text"])
    b = max(1, int(job.get("batch", 1)))
    for k in range(0, len(items), b):
        chunk = items[k:k + b]
        t = time.time()
        torch.manual_seed(seed + k)
        try:
            wavs, sr = model.generate_voice_clone(text=[c["text"] for c in chunk], language=["French"] * len(chunk),
                                                  voice_clone_prompt=prompt, **gen)
        except Exception as e:           # lot refusé : phrase par phrase
            if len(chunk) == 1:
                raise
            print(f"[qwen] lot refusé ({type(e).__name__}: {str(e)[:160]}) : phrase par phrase", flush=True)
            wavs = []
            for c in chunk:
                torch.manual_seed(seed + k)
                w, sr = model.generate_voice_clone(text=c["text"], language="French", voice_clone_prompt=prompt, **gen)
                wavs.append(w[0])
        for c, w in zip(chunk, wavs):
            save(w, sr, c["out"], t)
print(f"[qwen] terminé en {time.time() - t0:.0f} s", flush=True)
