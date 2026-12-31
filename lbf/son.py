"""Son de film (format v6) : tout est synthétisé ici avec numpy, aucune licence, aucun téléchargement.

- ambiance : chaque ville a son bruit de fond (rumeur, circulation, oiseaux, mer et mouettes à Lisnardville,
  bourdon cosmique et ovnis à Durifville, fer à repasser qui souffle à Bardellaville…), la foule murmure dans
  les scènes de meeting (murmure fabriqué à partir de la voix off, retournée et décalée : on entend des voix,
  jamais des mots) ;
- bruitages : pas des personnages (petits « clacs » de jouet en plastique), courses, sauts, chutes, foule qui
  applaudit, panique, envol, confettis, panoramiques filés et coups de zoom (lbf/realisation.py) ;
- musique : une bande originale qui suit l'histoire (temps forts : accroche, « le pire » → creux + montée +
  impact, « sauf moi » → on monte d'un ton, action → plein régime, la chute → silence), dans la couleur du style
  de réalisation (épique, aventure, western, suspense, action, trap, pizzicato, tension) ;
- réverbération et largeur stéréo (sorties en stéréo, mixées par audio.mix).
"""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

from . import audio

SR = audio.SR


# --------------------------------------------------------------------------- briques de base
def _bruit(n: int, lo: float, hi: float, seed: int, pente: float = 0.0) -> np.ndarray:
    """Bruit filtré dans la bande [lo, hi] Hz (bords adoucis) ; pente en dB/octave (négatif = plus sombre)."""
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(max(16, n)).astype(np.float32)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.clip((f - lo * 0.7) / (lo * 0.3 + 1e-6), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.3), 0, 1)
    if pente:
        m = m * np.power(np.maximum(f, 20) / 1000.0, pente / 6.02)
    y = np.fft.irfft(X * m, len(x)).astype(np.float32)[:n]
    return y / (np.abs(y).max() + 1e-9)


def _env(n: int, rate: float, seed: int, lo: float = 0.0, hi: float = 1.0, puis: float = 1.0) -> np.ndarray:
    """Enveloppe aléatoire lente (points tirés `rate` fois par seconde, interpolés en cosinus)."""
    rng = np.random.default_rng(seed)
    k = max(2, int(n / SR * rate) + 2)
    pts = rng.uniform(lo, hi, k) ** puis
    pos = np.arange(n) * (k - 1) / max(1, n - 1)
    i = np.minimum(pos.astype(int), k - 2)
    u = pos - i
    u = 0.5 - 0.5 * np.cos(np.pi * u)
    return (pts[i] * (1 - u) + pts[i + 1] * u).astype(np.float32)


def _conv(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    n = len(x) + len(ir)
    N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[: len(x)].astype(np.float32)


def _reverb(x: np.ndarray, sec: float = 1.8, wet: float = 0.25, seed: int = 0, sombre: float = 5000) -> np.ndarray:
    """Réverbération (réponse impulsionnelle synthétique : bruit qui décroît), mélangée au son direct."""
    if not len(x) or wet <= 0:
        return x
    n_ir = int(sec * SR)
    t = np.arange(n_ir) / SR
    ir = _bruit(n_ir, 120, sombre, seed) * np.exp(-6.9 * t / sec)
    a = int(0.015 * SR)
    ir[:a] *= np.linspace(0, 1, a)
    y = _conv(x, ir)
    ry, rx = np.sqrt(np.mean(y ** 2)) + 1e-9, np.sqrt(np.mean(x ** 2)) + 1e-9
    return (x + y * (rx / ry) * wet).astype(np.float32)


def _lisse(x: np.ndarray, k: int) -> np.ndarray:
    """Moyenne glissante centrée sur k échantillons (somme cumulée : rapide même sur des millions d'échantillons)."""
    k = max(1, int(k))
    c = np.cumsum(np.concatenate([np.zeros(1, dtype=np.float64), x.astype(np.float64)]))
    h = k // 2
    i = np.arange(len(x))
    a, b = np.clip(i - h, 0, len(x)), np.clip(i - h + k, 0, len(x))
    return ((c[b] - c[a]) / np.maximum(1, b - a)).astype(np.float32)


def _place(buf: np.ndarray, sig: np.ndarray, t: float, g: float = 1.0) -> None:
    k = int(t * SR)
    if k < 0:
        sig, k = sig[-k:], 0
    if k >= len(buf) or not len(sig):
        return
    seg = sig[: len(buf) - k] * g
    buf[k:k + len(seg)] += seg


def _pan(sig: np.ndarray, p: float) -> tuple:
    """p de -1 (gauche) à 1 (droite), loi à puissance constante."""
    a = (p + 1) * math.pi / 4
    return sig * math.cos(a), sig * math.sin(a)


def _t(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def _sweep(f0: float, f1: float, d: float, harm=(1.0,), expo: bool = True) -> np.ndarray:
    t = _t(d)
    f = f0 * (f1 / f0) ** (t / d) if expo else f0 + (f1 - f0) * t / d
    ph = 2 * np.pi * np.cumsum(f) / SR
    return sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm)).astype(np.float32)


# --------------------------------------------------------------------------- couches d'ambiance
def _passages(n, seed, gain=0.35):
    """Voitures qui passent au loin (souffle qui monte puis s'éloigne)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    base = _bruit(int(3.2 * SR), 110, 1400, seed + 1, -2)
    t = rng.uniform(0, 3)
    while t < n / SR:
        L = len(base)
        u = np.linspace(-2.2, 2.2, L)
        seg = base * np.exp(-u ** 2) * rng.uniform(0.4, 1.0)
        _place(out, seg[::-1] if rng.random() < 0.5 else seg, t, gain)
        t += rng.uniform(2.5, 7.0)
    return out


def _oiseaux(n, seed, gain=0.12, densite=(1.2, 4.5)):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    t = rng.uniform(0, 2)
    while t < n / SR:
        f0 = rng.uniform(2600, 5200)
        for j in range(rng.integers(2, 6)):
            d = rng.uniform(0.04, 0.09)
            s = _sweep(f0, f0 * rng.uniform(0.75, 1.35), d, (1.0, 0.15)) * np.sin(np.linspace(0, np.pi, int(d * SR)))
            _place(out, s, t + j * rng.uniform(0.07, 0.13), gain * rng.uniform(0.5, 1.0))
        t += rng.uniform(*densite)
    return out


def _mer(n, seed):
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    T = rng.uniform(6.5, 8.5)
    vague = (0.5 - 0.5 * np.cos(2 * np.pi * (t / T + rng.uniform(0, 1)))) ** 3
    vague = vague * (0.6 + 0.4 * _env(n, 0.15, seed + 3))
    return (_bruit(n, 60, 2600, seed, -2.5) * (0.15 + 0.85 * vague) * 0.55 +
            _bruit(n, 2500, 9000, seed + 9) * vague ** 2 * 0.12).astype(np.float32)


def _mouettes(n, seed, gain=0.13):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    t = rng.uniform(0.5, 3)
    while t < n / SR:
        for j in range(rng.integers(2, 5)):
            d = rng.uniform(0.18, 0.32)
            f0 = rng.uniform(1500, 2100)
            s = _sweep(f0, f0 * 0.62, d, (1.0, 0.5, 0.3, 0.15))
            s *= np.sin(np.linspace(0, np.pi, len(s))) ** 0.6
            _place(out, np.tanh(s * 1.5), t + j * rng.uniform(0.25, 0.4), gain * rng.uniform(0.5, 1.0))
        t += rng.uniform(4.0, 9.0)
    return out


def _vent(n, seed):
    return (_bruit(n, 90, 1100, seed, -1.5) * (0.25 + 0.75 * _env(n, 0.35, seed + 1, 0.1, 1.0, 2))).astype(np.float32)


def _fontaine(n, seed):
    return (_bruit(n, 700, 9000, seed, -1) * (0.85 + 0.15 * _env(n, 3.0, seed + 2)) * 0.35).astype(np.float32)


def _cloches(n, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    t = rng.uniform(2, 8)
    while t < n / SR:
        f0 = rng.choice([196.0, 220.0, 246.9])
        d = 4.0
        tt = _t(d)
        s = sum(a * np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * k)
                for r, a, k in ((0.5, 0.6, 0.6), (1.0, 1.0, 0.9), (1.19, 0.5, 1.2), (1.5, 0.4, 1.4), (2.0, 0.35, 1.8),
                                (2.74, 0.25, 2.5), (3.0, 0.2, 3.0)))
        _place(out, s.astype(np.float32), t, 0.07)
        t += rng.uniform(14, 22)
    return out


def _drapeaux(n, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    t = rng.uniform(0, 3)
    while t < n / SR:
        d = rng.uniform(0.9, 2.0)
        L = int(d * SR)
        tt = np.arange(L) / SR
        flut = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rng.uniform(8, 13) * tt))
        s = _bruit(L, 150, 2200, int(t * 10) + seed) * flut * np.sin(np.linspace(0, np.pi, L))
        _place(out, s, t, 0.16)
        t += rng.uniform(3, 8)
    return out


def _vapeur(n, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    t = rng.uniform(1, 4)
    while t < n / SR:
        d = rng.uniform(0.7, 1.4)
        L = int(d * SR)
        s = _bruit(L, 2500, 10000, int(t * 7) + seed) * np.minimum(1, np.arange(L) / (0.03 * SR)) * np.exp(-np.arange(L) / SR * 2.2)
        _place(out, s, t, 0.22)
        t += rng.uniform(6, 12)
    return out


def _arrosage(n, seed):
    """Arroseur automatique (tic-tic-tic… puis retour rapide) : la pelouse repassée de Bardellaville."""
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    clic = _bruit(int(0.012 * SR), 2500, 7000, seed) * np.exp(-np.arange(int(0.012 * SR)) / SR * 300)
    t = rng.uniform(1, 5)
    while t < n / SR:
        for j in range(26):
            _place(out, clic, t + j * 0.11, 0.18)
        for j in range(14):
            _place(out, clic, t + 26 * 0.11 + j * 0.035, 0.12)
        t += rng.uniform(9, 14)
    return out


def _bourdon(n, seed):
    """Bourdon électrique d'hologramme (secteur 100 Hz + harmoniques) avec grésillements."""
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 100 * t) * 0.5 + np.sin(2 * np.pi * 200 * t) * 0.25 + np.sin(2 * np.pi * 300 * t) * 0.15
         + ((t * 100) % 1 - 0.5) * 0.08)
    cr = _bruit(n, 2000, 9000, seed) * (_env(n, 6, seed + 1) > 0.93)
    return (s * 0.18 * (0.8 + 0.2 * _env(n, 2, seed + 2)) + cr * 0.12).astype(np.float32)


def _cosmos(n, seed):
    """Nappe cosmique : accord grave qui bat lentement, scintillements aigus, ovnis qui passent."""
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    pad = np.zeros(n, dtype=np.float32)
    for f in (55.0, 82.41, 110.0, 164.81, 207.65):
        for det in (-0.35, 0.35):
            pad += np.sin(2 * np.pi * (f + det) * t + rng.uniform(0, 6)).astype(np.float32)
    pad *= 0.06 * (0.7 + 0.3 * _env(n, 0.2, seed + 1))
    shimmer = sum(np.sin(2 * np.pi * f * t) * (0.5 + 0.5 * np.sin(2 * np.pi * r * t)) for f, r in
                  ((1760, 0.31), (2637, 0.23), (3520, 0.17))).astype(np.float32) * 0.018
    ovnis = np.zeros(n, dtype=np.float32)
    k = rng.uniform(3, 8)
    while k < n / SR:
        d = 3.0
        tt = _t(d)
        f = rng.uniform(500, 900) * (1 + 0.08 * np.sin(2 * np.pi * 6 * tt)) * (1 + 0.5 * tt / d)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / d) ** 2
        _place(ovnis, s.astype(np.float32), k, 0.08)
        k += rng.uniform(8, 15)
    return pad + shimmer + ovnis


def _terrasse(n, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, dtype=np.float32)
    t = rng.uniform(0, 2)
    while t < n / SR:
        f0 = rng.uniform(2800, 5200)
        tt = _t(0.35)
        s = sum(np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * 18 * r) for r in (1.0, 1.47, 2.09))
        _place(out, s.astype(np.float32), t, 0.05)
        t += rng.uniform(0.8, 3.5)
    return out


def _stade(n, seed):
    return (_bruit(n, 300, 2600, seed, -1) * (0.4 + 0.6 * _env(n, 0.25, seed + 1, 0.2, 1, 2)) * 0.3).astype(np.float32)


def babble(narration: np.ndarray, n: int, seed: int, voix: int = 10) -> np.ndarray:
    """Murmure de foule : la voix off découpée, retournée, transposée et décalée plusieurs fois (on entend des
    gens parler, jamais un mot), assourdie et réverbérée."""
    rng = np.random.default_rng(seed)
    src = narration[np.abs(narration) > 1e-4] if len(narration) else np.zeros(0, dtype=np.float32)
    if len(src) < SR:
        return _bruit(n, 250, 2000, seed) * _env(n, 4, seed, 0, 1, 2) * 0.5
    out = np.zeros(n, dtype=np.float32)
    for v in range(voix):
        r = rng.uniform(0.78, 1.28)
        L = int(len(src) / r)
        x = np.interp(np.arange(L) * r, np.arange(len(src)), src).astype(np.float32)
        x = x[::-1].copy()
        rep = int(math.ceil((n + L) / L))
        x = np.tile(x, rep)
        off = rng.integers(0, L)
        out += x[off:off + n] * rng.uniform(0.5, 1.0)
    X = np.fft.rfft(out)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= np.clip((f - 150) / 150, 0, 1) * np.clip((3200 - f) / 1200, 0, 1)
    out = np.fft.irfft(X, n).astype(np.float32)
    return out / (np.abs(out).max() + 1e-9)


AMBIANCES = {
    "lisnardville": ["rumeur", "mer", "mouettes", "passages"],
    "durifville": ["cosmos", "vent"],
    "bardellaville": ["rumeur", "vapeur", "arrosage", "oiseaux"],
    "melenchonville": ["rumeur", "passages", "bourdon"],
    "macronville": ["rumeur", "fontaine", "oiseaux", "passages"],
    "zemmourville": ["vent", "cloches", "oiseaux"],
    "marineville": ["vent", "drapeaux", "oiseaux", "rumeur"],
    "glucksmannville": ["rumeur", "terrasse", "passages", "oiseaux"],
    "rinerville": ["rumeur", "stade", "passages"],
}
COUCHES = {
    "rumeur": lambda n, s: _bruit(n, 30, 280, s, -3) * (0.7 + 0.3 * _env(n, 0.2, s + 1)) * 0.45,
    "passages": _passages, "oiseaux": _oiseaux, "mer": _mer, "mouettes": _mouettes, "vent": _vent,
    "fontaine": _fontaine, "cloches": _cloches, "drapeaux": _drapeaux, "vapeur": _vapeur, "arrosage": _arrosage,
    "bourdon": _bourdon, "cosmos": _cosmos, "terrasse": _terrasse, "stade": _stade,
}
GAINS = {"rumeur": 0.8, "passages": 0.8, "oiseaux": 1.0, "mer": 0.9, "mouettes": 1.0, "vent": 0.6, "fontaine": 0.7,
         "cloches": 1.0, "drapeaux": 1.0, "vapeur": 1.0, "arrosage": 1.0, "bourdon": 0.8, "cosmos": 1.4,
         "terrasse": 1.0, "stade": 0.9}


def _scenes_foule(ep: dict, tl: dict) -> list:
    """Intervalles (début, fin) des plans où une foule est à l'écran (meetings)."""
    ids = {x.get("id", "") for x in ep.get("extra_set", []) if isinstance(x, dict)}
    out = []
    for s in tl["shots"]:
        sc = re.sub(r"[a-h]$", "", s["id"])
        if f"{sc}_foule" in ids or f"{sc}_manif" in ids:
            out.append((s["start"], s["start"] + s["dur"]))
    return out


def ambiance(ep: dict, tl: dict, out: Path, punch: tuple | None = None) -> Path:
    """Piste d'ambiance stéréo (ambiance.wav) : couches de la ville + foule dans les scènes de meeting."""
    total = float(tl["total"])
    n = int(total * SR) + SR // 10
    city = ep.get("city_id") or ep.get("city") or ""
    seed = sum(map(ord, ep["id"])) % 9973
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    for j, nom in enumerate(AMBIANCES.get(city, ["rumeur", "passages", "oiseaux"])):
        g = GAINS.get(nom, 1.0)
        a = COUCHES[nom](n, seed + 17 * j)
        b = COUCHES[nom](n, seed + 17 * j + 5) if nom in ("rumeur", "vent", "mer", "fontaine", "stade", "cosmos") else \
            np.roll(a, int(0.011 * SR))
        L += a * g
        R += b * g
    foule = _scenes_foule(ep, tl)
    if foule:
        nar = out / "narration.wav"
        src = audio.read_wav(nar) if nar.exists() else np.zeros(0, dtype=np.float32)
        bab_l = babble(src, n, seed + 101)
        bab_r = babble(src, n, seed + 202)
        env = np.full(n, 0.12, dtype=np.float32)
        for a, b in foule:
            env[int(a * SR):int(b * SR)] = 1.0
        env = _lisse(env, int(0.35 * SR))
        L += bab_l * env * 0.55
        R += bab_r * env * 0.55
    L, R = _reverb(L, 1.2, 0.2, seed + 7), _reverb(R, 1.2, 0.2, seed + 8)
    if punch:                                    # la chute tombe dans un quasi-silence
        a, b = int(max(0, punch[0] - 0.25) * SR), int(min(total, punch[1] + 0.05) * SR)
        if b > a + 400:
            d = np.ones(n, dtype=np.float32)
            d[a:b] = 0.25
            d = _lisse(d, 2400)
            L, R = L * d, R * d
    m = max(np.abs(L).max(), np.abs(R).max(), 1e-9)
    st = np.stack([L, R], 1)[: int(total * SR)] / m * 0.8
    p = out / "ambiance.wav"
    audio.write_wav(p, st)
    return p


# --------------------------------------------------------------------------- bruitages
def _clic_jouet(rng, fort=1.0):
    """Pas de figurine en plastique : clic aigu + petit choc sourd."""
    d = 0.06
    tt = _t(d)
    f = rng.uniform(2100, 3300)
    ping = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 140)
    clic = rng.standard_normal(len(tt)) * np.exp(-tt * 600)
    choc = np.sin(2 * np.pi * rng.uniform(80, 120) * tt) * np.exp(-tt * 70)
    return ((ping * 0.5 + clic * 0.4 + choc * 0.8) * fort).astype(np.float32)


def _woosh(d, f0, f1, seed, g=1.0):
    L = int(d * SR)
    tt = np.arange(L) / SR
    x = np.zeros(L, dtype=np.float32)
    nz = np.random.default_rng(seed).standard_normal(L).astype(np.float32)
    # bande qui glisse : somme de trois bandes pondérées dans le temps
    bands = [(f0, f0 * 2), ((f0 + f1) / 2, (f0 + f1)), (f1, f1 * 2)]
    for i, (lo, hi) in enumerate(bands):
        b = _bruit(L, lo, hi, seed + i)
        w = np.clip(1 - np.abs(tt / d * 2 - i) , 0, 1)
        x += b * w
    x *= np.sin(np.linspace(0, np.pi, L)) ** 1.5
    del nz
    return x * g


def _applaudissements(d, seed, densite=28):
    rng = np.random.default_rng(seed)
    L = int(d * SR)
    out = np.zeros(L, dtype=np.float32)
    clap = _bruit(int(0.02 * SR), 900, 5000, seed) * np.exp(-np.arange(int(0.02 * SR)) / SR * 220)
    for _ in range(int(d * densite)):
        _place(out, clap, rng.uniform(0, d - 0.03), rng.uniform(0.3, 1.0))
    sw = np.sin(np.linspace(0, np.pi, L)) ** 0.5
    return out * sw * 0.5


def _acclamation(d, seed):
    L = int(d * SR)
    s = _bruit(L, 350, 3500, seed, -1) * _env(L, 6, seed, 0.3, 1.0) * np.sin(np.linspace(0, np.pi, L)) ** 0.7
    out = s * 0.5 + _applaudissements(d, seed + 1) * 0.8
    tt = np.arange(L) / SR                     # sifflet de supporter
    k = int(0.3 * SR)
    wh = np.sin(2 * np.pi * (2600 + 120 * np.sin(2 * np.pi * 7 * tt[:int(0.5 * SR)])) * tt[:int(0.5 * SR)])
    wh *= np.sin(np.linspace(0, np.pi, len(wh)))
    _place(out, wh.astype(np.float32), k / SR, 0.08)
    return out


def foley(kind: str, rng, bab: np.ndarray | None = None) -> np.ndarray:
    if kind in ("pas", "course", "foule"):
        f = {"pas": 0.55, "course": 0.8, "foule": 0.3}[kind]
        x = _clic_jouet(rng, f)
        if kind == "foule":                     # plusieurs pieds presque en même temps
            y = np.zeros(int(0.12 * SR), dtype=np.float32)
            for _ in range(4):
                _place(y, _clic_jouet(rng, 0.6), rng.uniform(0, 0.05))
            return y * f
        return x
    if kind == "saut":
        y = np.zeros(int(0.8 * SR), dtype=np.float32)
        _place(y, _woosh(0.22, 300, 1800, int(rng.integers(1e6)), 0.35), 0.0)
        _place(y, _clic_jouet(rng, 1.0), 0.42)
        return y
    if kind == "chute":
        y = np.zeros(int(1.1 * SR), dtype=np.float32)
        _place(y, _woosh(0.3, 1800, 300, int(rng.integers(1e6)), 0.3), 0.0)
        tt = _t(0.35)
        _place(y, (np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 14)).astype(np.float32), 0.28, 0.9)
        for _ in range(7):                       # petites pièces en plastique qui s'éparpillent
            _place(y, _clic_jouet(rng, 0.4), 0.3 + rng.uniform(0, 0.5))
        return y
    if kind == "toupie":
        L = int(0.7 * SR)
        tt = np.arange(L) / SR
        return _woosh(0.7, 500, 2500, int(rng.integers(1e6)), 0.4) * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * tt))
    if kind == "claque":
        tt = _t(0.12)
        return (_bruit(len(tt), 800, 7000, int(rng.integers(1e6))) * np.exp(-tt * 60) * 0.7 +
                np.sin(2 * np.pi * 1100 * tt) * np.exp(-tt * 50) * 0.3).astype(np.float32)
    if kind == "toc":                           # un manche à balai contre un plafond : bois sec + le plancher qui résonne
        tt = _t(0.42)
        bois = (np.sin(2 * np.pi * 410 * tt) * np.exp(-tt * 42) + 0.55 * np.sin(2 * np.pi * 905 * tt) * np.exp(-tt * 70)
                + 0.3 * np.sin(2 * np.pi * 1730 * tt) * np.exp(-tt * 120))
        plancher = np.sin(2 * np.pi * (96 - 22 * np.minimum(1, tt / 0.15)) * tt) * np.exp(-tt * 13)
        clac = _bruit(len(tt), 1200, 6500, int(rng.integers(1e6))) * np.exp(-tt * 190)
        return ((bois * 0.6 + plancher * 0.75 + clac * 0.45) * 0.85).astype(np.float32)
    if kind in ("tic", "tac"):                  # relais de clignotant
        tt = _t(0.06)
        f = 2100 if kind == "tic" else 1500
        return ((np.sin(2 * np.pi * f * tt) * np.exp(-tt * 130) + _bruit(len(tt), 1500, 7000, 11) * np.exp(-tt * 260) * 0.6) * 0.75).astype(np.float32)
    if kind == "demarre":                       # petite voiture qui s'en va
        tt = _t(1.3)
        f = 62 + 95 * np.minimum(1, tt / 0.9)
        m = sum(np.sin(2 * np.pi * np.cumsum(f * h) / SR) / h for h in (1, 2, 3, 5))
        return (m * np.minimum(1, tt / 0.12) * np.minimum(1, (1.3 - tt) / 0.5) * 0.3).astype(np.float32)
    if kind == "applaudissements":
        return _applaudissements(2.2, int(rng.integers(1e6)))
    if kind == "acclamation":
        return _acclamation(2.4, int(rng.integers(1e6)))
    if kind in ("murmure", "foule_murmure", "foule_panique", "panique", "foule_saut"):
        d = 1.8 if "panique" in kind else 1.4
        L = int(d * SR)
        if bab is not None and len(bab) > L:
            off = int(rng.integers(0, len(bab) - L))
            x = bab[off:off + L].copy()
            if "panique" in kind:                # plus aigu, plus agité
                r = 1.35
                x = np.interp(np.arange(L) * r % len(bab), np.arange(len(bab)), bab).astype(np.float32)
        else:
            x = _bruit(L, 300, 2500, int(rng.integers(1e6))) * _env(L, 7, 3, 0.2, 1)
        x *= np.sin(np.linspace(0, np.pi, L)) ** 0.6
        if kind == "foule_saut":
            for _ in range(10):
                _place(x, _clic_jouet(rng, 0.5), rng.uniform(0.3, 0.6))
        return x * (0.6 if "panique" in kind else 0.45)
    if kind == "envol":
        L = int(1.8 * SR)
        tt = np.arange(L) / SR
        fus = _bruit(L, 200, 6000, int(rng.integers(1e6)), -1) * np.minimum(1, tt / 0.25) * np.exp(-tt * 0.8)
        siff = _sweep(380, 1700, 1.8, (1.0, 0.3)) * np.minimum(1, tt / 0.1) * np.exp(-tt * 1.2)
        gr = np.sin(2 * np.pi * 45 * tt) * np.exp(-tt * 2.0)
        return (fus * 0.5 + siff * 0.15 + gr * 0.4).astype(np.float32)
    if kind == "confettis":
        y = np.zeros(int(1.5 * SR), dtype=np.float32)
        tt = _t(0.08)
        _place(y, (rng.standard_normal(len(tt)) * np.exp(-tt * 90) + np.sin(2 * np.pi * 300 * tt) * np.exp(-tt * 40)).astype(np.float32), 0, 0.9)
        cr = _bruit(int(0.006 * SR), 3000, 9000, 3)
        for _ in range(60):
            _place(y, cr, rng.uniform(0.05, 1.4), rng.uniform(0.05, 0.2))
        return y
    if kind == "froissement":
        L = int(0.25 * SR)
        return _bruit(L, 900, 4500, int(rng.integers(1e6))) * np.sin(np.linspace(0, np.pi, L)) * 0.12
    if kind == "whip":                          # panoramique filé
        return _woosh(0.22, 700, 4000, int(rng.integers(1e6)), 0.55)
    if kind == "crash":                         # coup de zoom
        y = np.zeros(int(0.5 * SR), dtype=np.float32)
        z = _sweep(220, 1300, 0.14, (1.0, 0.4, 0.2))
        z *= np.sin(np.linspace(0, np.pi / 2, len(z)))
        _place(y, z.astype(np.float32), 0.0, 0.18)
        _place(y, _woosh(0.15, 1000, 5000, int(rng.integers(1e6)), 0.3), 0.0)
        _place(y, audio._kick(0.3) * 0.5, 0.13)
        return y
    raise ValueError(kind)


def bruitages(ep: dict, tl: dict, out: Path) -> Path | None:
    """Piste de bruitages stéréo (foley.wav) : pas, gestes, raccords de la réalisation."""
    real = ep.get("realisation") or {}
    if not real:
        return None
    total = float(tl["total"])
    n = int(total * SR) + SR // 10
    seed = sum(map(ord, ep["id"])) % 9973
    rng = np.random.default_rng(seed)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    nar = out / "narration.wav"
    bab = None
    if any(k.startswith("foule") or k in ("murmure", "panique") for _, k in real.get("bruitages", [])):
        src = audio.read_wav(nar) if nar.exists() else np.zeros(0, dtype=np.float32)
        bab = babble(src, int(6 * SR), seed + 303)
    for t, kind, g in real.get("pas", []):
        x = foley(kind, rng)
        p = rng.uniform(-0.35, 0.35)
        a, b = _pan(x, p)
        _place(L, a, t, g)
        _place(R, b, t, g)
    for t, kind in real.get("bruitages", []):
        try:
            x = foley(kind, rng, bab)
        except ValueError:
            continue
        if kind == "whip":                      # le souffle traverse l'image de gauche à droite
            k = len(x)
            sw = np.linspace(-0.9, 0.9, k) * rng.choice([-1, 1])
            ang = (sw + 1) * math.pi / 4
            _place(L, x * np.cos(ang), t - 0.08)
            _place(R, x * np.sin(ang), t - 0.08)
            continue
        a, b = _pan(x, rng.uniform(-0.25, 0.25))
        _place(L, a, t - (0.03 if kind == "crash" else 0.0))
        _place(R, b, t - (0.03 if kind == "crash" else 0.0))
    L, R = _reverb(L, 0.9, 0.18, seed + 1), _reverb(R, 0.9, 0.18, seed + 2)
    m = max(np.abs(L).max(), np.abs(R).max(), 1e-9)
    st = np.stack([L, R], 1)[: int(total * SR)] * (0.9 / m if m > 0.9 else 1.0)
    p = out / "foley.wav"
    audio.write_wav(p, st)
    return p


# --------------------------------------------------------------------------- musique qui suit l'histoire
NOTES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def hz(nom: str, tr: float = 0.0) -> float:
    m = re.fullmatch(r"([A-G][b#]?)(-?\d)", nom)
    n = NOTES[m.group(1)] + 12 * (int(m.group(2)) + 1)
    return 440.0 * 2 ** ((n - 69 + tr) / 12)


def _scie(f, d, harm=10, att=0.01, rel=0.3, det=0.0):
    """Son cuivré / cordes : dents de scie adoucie (harmoniques décroissantes), attaque et chute réglables."""
    tt = _t(d)
    y = np.zeros(len(tt), dtype=np.float32)
    for k in range(1, harm + 1):
        y += (np.sin(2 * np.pi * f * k * tt) + (np.sin(2 * np.pi * (f + det) * k * tt) if det else 0)) / k ** 1.15
    env = np.minimum(1, tt / att) * np.minimum(1, np.maximum(0, (d - tt) / rel))
    return (y * env / (2 if det else 1)).astype(np.float32)


def _pince(f, d, bright=0.6, seed=0):
    """Corde pincée (guitare) : algorithme de Karplus-Strong vectorisé par périodes."""
    n = int(d * SR)
    p = max(2, int(SR / f))
    rng = np.random.default_rng(seed)
    buf = rng.uniform(-1, 1, p).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    k = 0
    while k < n:
        m = min(p, n - k)
        out[k:k + m] = buf[:m]
        nb = 0.5 * (buf + np.roll(buf, -1)) * (0.994 + 0.004 * bright)
        buf = nb
        k += p
    return out * np.minimum(1, np.arange(n) / 30)


def _timbale(d=0.9, f=68):
    tt = _t(d)
    s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.25 * np.exp(-tt * 20))) / SR) * np.exp(-tt * 3.5)
    return (s + _bruit(len(tt), 100, 900, 3) * np.exp(-tt * 30) * 0.3).astype(np.float32)


def _caisse(seed=0, d=0.22):
    tt = _t(d)
    return (_bruit(len(tt), 900, 8000, seed) * np.exp(-tt * 22) * 0.7 +
            np.sin(2 * np.pi * 190 * tt) * np.exp(-tt * 35) * 0.5).astype(np.float32)


def _tic(seed=0):
    tt = _t(0.03)
    return (np.sin(2 * np.pi * 2300 * tt) * np.exp(-tt * 260) + _bruit(len(tt), 3000, 9000, seed) * np.exp(-tt * 400) * 0.4).astype(np.float32)


def _braam(f, d=2.2):
    """Grand coup de cuivres grave (bande-annonce) : scies désaccordées + sous-basse, saturé."""
    y = _scie(f, d, 14, 0.05, 1.4, det=0.7) + _scie(f * 2, d, 10, 0.05, 1.4, det=1.1) * 0.6 + audio._sub(f / 2, d) * 0.6
    return np.tanh(y * 1.6).astype(np.float32) * 0.6


def _sifflet(f, d):
    tt = _t(d)
    vib = 1 + 0.012 * np.sin(2 * np.pi * 5.5 * tt) * np.minimum(1, tt / 0.25)
    s = np.sin(2 * np.pi * np.cumsum(f * vib) / SR)
    s += _bruit(len(tt), 1500, 5000, int(f)) * 0.05
    return (s * np.minimum(1, tt / 0.04) * np.minimum(1, (d - tt) / 0.08)).astype(np.float32)


# progressions (accords : listes de notes) et motifs propres à chaque couleur — compositions originales
GRILLES = {
    "epique": [["A2", "E3", "A3", "C4"], ["F2", "C3", "F3", "A3"], ["C3", "G3", "C4", "E4"], ["G2", "D3", "G3", "B3"]],
    "aventure": [["C3", "G3", "C4", "E4"], ["F2", "C3", "F3", "A3"], ["A2", "E3", "A3", "C4"], ["G2", "D3", "G3", "B3"]],
    "western": [["E2", "B2", "E3", "G3"], ["E2", "B2", "E3", "G3"], ["C3", "G3", "C4", "E4"], ["B2", "F#3", "B3", "D4"]],
    "suspense": [["D2", "A2", "D3", "F3"], ["Bb1", "F2", "Bb2", "D3"], ["D2", "A2", "D3", "F3"], ["C#2", "G#2", "C#3", "E3"]],
    "action": [["E2", "B2", "E3", "G3"], ["C2", "G2", "C3", "E3"], ["D2", "A2", "D3", "F#3"], ["B1", "F#2", "B2", "D3"]],
}
BPM = {"epique": 120, "aventure": 112, "western": 96, "suspense": 100, "action": 150}


def sections(ep: dict, tl: dict) -> list:
    """Temps forts de la musique : [(début, intensité 0–3, transposition)], d'après le texte et la réalisation."""
    segs = {s["id"]: s["text"] for s in ep.get("narration_segments", [])}
    shots = tl["shots"]
    out = [(0.0, 2, 0)]
    tr = 0
    evs = {}
    for e in ep.get("events", []):
        evs.setdefault(e.get("shot"), set()).add(e.get("type"))
    for i, s in enumerate(shots):
        if i == 0:
            continue
        sc = next((x for x in ep["scenes"] if x["id"] == s["id"]), {})
        low = " ".join(segs.get(n, "") for n in sc.get("narration_ids", [])).lower()
        if "le pire" in low:
            out.append((s["start"], 0, tr))
            out.append((s["start"] + s["dur"] * 0.85, 3, tr))
        elif "sauf moi" in low or "j'avais un plan" in low:
            tr += 2
            out.append((s["start"], 3, tr))
        elif {"explosion", "move", "walk", "confettis"} & evs.get(s["id"], set()):
            out.append((s["start"], 3, tr))
        elif i == len(shots) - 1:
            out.append((s["start"], 2, tr))
        else:
            out.append((s["start"], 1 if i < 3 else 2, tr))
    return out


def _section_at(secs, t):
    cur = secs[0]
    for s in secs:
        if s[0] <= t:
            cur = s
        else:
            break
    return cur


def musique(ep: dict, tl: dict, path: Path, style: str, seed: int, cuts: list, punch: tuple | None) -> str:
    """Bande originale stéréo qui suit les temps forts. Couleurs : epique, aventure, western, suspense, action ;
    les autres (trap, pizz, marche, tension) passent par audio.make_music puis reçoivent réverbération et largeur."""
    total = float(tl["total"])
    if style not in GRILLES:
        tmp = path.with_name("music_mono.wav")
        audio.make_music(total, tmp, seed=seed, cuts=cuts, punch=punch, style=style)
        m = audio.read_wav(tmp)
        L, R = _reverb(m, 1.6, 0.22, seed), _reverb(np.roll(m, int(0.009 * SR)), 1.6, 0.22, seed + 1)
        st = np.stack([L, R], 1)
        audio.write_wav(path, st / (np.abs(st).max() + 1e-9) * 0.5)
        return style
    secs = sections(ep, tl)
    bpm = BPM[style]
    step = 60 / bpm / 4                                   # double croche
    n = int((total + 1) * SR)
    C = np.zeros(n, dtype=np.float32)                     # centre (rythmique, basse)
    W = np.zeros(n, dtype=np.float32)                     # large (nappes, cordes, mélodie)
    tr0 = ((seed // 7) % 5) - 2
    grille = GRILLES[style]
    rng = np.random.default_rng(seed)
    melo = rng.choice([0, 2, 4, 7, 9, 7, 4, 2], 16)       # motif mélodique original tiré par épisode
    i, t = 0, 0.0
    prev = None
    while t < total + 0.5:
        _, inten, trs = _section_at(secs, t)
        tr = tr0 + trs
        bar = i // 16
        acc = grille[bar % len(grille)]
        pos = i % 16
        if prev is not None and (inten, trs) != prev and inten >= 3:
            _place(C, _braam(hz(acc[0], tr) / 2 if hz(acc[0], tr) > 80 else hz(acc[0], tr)), t, 0.55)
        prev = (inten, trs)
        if style == "epique":
            if pos % 2 == 0:
                _place(C, _tic(i), t, 0.22 if inten >= 1 else 0.12)          # l'horloge qui presse
            if inten >= 1 and pos == 0:
                for nn in acc[1:]:
                    _place(W, _scie(hz(nn, tr), step * 16, 8, 0.4, 0.8, det=0.5), t, 0.05)
            if inten >= 2:
                f = hz(acc[[1, 2, 3, 2][pos % 4]], tr)
                _place(W, _scie(f, step * 0.9, 9, 0.004, 0.05), t, 0.09)      # ostinato de cordes
                if pos in (0, 8):
                    _place(C, _timbale(0.9, 62), t, 0.5)
            if inten >= 3:
                if pos in (4, 12):
                    _place(C, _timbale(0.6, 90), t, 0.35)
                if pos == 0:
                    _place(C, audio._sub(hz(acc[0], tr), step * 15), t, 0.35)
        elif style == "aventure":
            if inten >= 1 and pos % 2 == 0:
                f = hz(acc[1 + (pos // 2) % 3], tr) * 2
                _place(W, _scie(f, step * 1.8, 6, 0.01, 0.15), t, 0.06)      # arpège de cordes
            if inten >= 2 and pos in (0, 6, 8, 12):                           # fanfare (rythme long-court-court-long)
                for nn in acc[1:]:
                    _place(W, _scie(hz(nn, tr) * 2, step * (3 if pos in (0, 8) else 1.6), 10, 0.02, 0.2), t, 0.05)
                _place(C, _timbale(0.8, 70), t, 0.45)
            if inten >= 2 and pos % 4 == 0:
                _place(C, audio._kick(0.3), t, 0.35)
            if inten >= 3:
                if pos % 2 == 1:
                    _place(C, _caisse(i, 0.1), t, 0.12)                        # roulement
                if pos == 0:
                    _place(W, audio._crash(1.4, seed=i), t, 0.18)
            if inten >= 2 and pos % 4 == 0 and (bar % 2 == 1):
                _place(W, _sifflet(hz(acc[3], tr + melo[pos] % 12) * 2, step * 3.5), t, 0.05)
        elif style == "western":
            if pos % 4 == 0:                                                   # guitare : basse alternée + accord
                nn = acc[0] if pos in (0, 8) else acc[1]
                _place(C, _pince(hz(nn, tr), step * 4, 0.6, i), t, 0.35)
            if pos in (2, 6, 10, 14) and inten >= 1:
                for j, nn in enumerate(acc[1:]):
                    _place(W, _pince(hz(nn, tr), step * 2, 0.8, i + j), t + j * 0.012, 0.13)
            if inten >= 2 and pos in (0, 3, 6, 8, 11, 14):                     # mélodie sifflée (motif de l'épisode)
                f = hz("E5", tr + melo[(bar * 6 + pos) % 16])
                _place(W, _sifflet(f, step * (2.6 if pos in (6, 14) else 1.6)), t, 0.09)
            if pos % 8 == 4:
                _place(C, _caisse(i, 0.12), t, 0.18)
            if pos % 8 == 0:
                _place(C, audio._kick(0.35), t, 0.4)
            if inten >= 3 and pos == 0:
                _place(W, foley("whip", rng), t, 0.25)                         # coup de fouet
        elif style == "suspense":
            f = hz(acc[0], tr)
            _place(C, _scie(f, step * 0.8, 6, 0.003, 0.05), t, 0.12 if inten >= 1 else 0.06)   # pulsation grave
            if pos % 4 == 0:                                                   # battement de cœur
                _place(C, audio._kick(0.25), t, 0.35)
                _place(C, audio._kick(0.2), t + step * 0.9, 0.22)
            if pos == 0:
                for nn in acc[2:]:
                    _place(W, _scie(hz(nn, tr) * 2, step * 16, 4, 0.8, 1.0, det=1.5), t, 0.035)
            if inten >= 2 and pos % 2 == 1:
                _place(C, audio._hat(0.04, seed=i), t, 0.12)
            if inten >= 3 and pos in (6, 14):
                _place(W, _tic(i) * 3, t, 0.15)
        elif style == "action":
            if pos in (0, 8, 10):
                _place(C, audio._kick(0.3), t, 0.55)
            if pos in (4, 12):
                _place(C, _caisse(i), t, 0.4)
            if pos % 2 == 0:
                _place(C, audio._hat(0.04, seed=i), t, 0.12)
            if inten >= 1 and pos % 2 == 0:                                    # basse saturée en croches
                _place(C, np.tanh(_scie(hz(acc[0], tr), step * 1.8, 6, 0.003, 0.05) * 2) * 0.6, t, 0.28)
            if inten >= 2 and pos in (0, 3, 6, 10):
                for nn in acc[1:]:
                    _place(W, _scie(hz(nn, tr) * 2, step * 1.2, 8, 0.004, 0.08), t, 0.045)
            if inten >= 3 and pos >= 12 and bar % 2 == 1:
                _place(C, _timbale(0.3, 110 + 20 * (pos - 12)), t, 0.35)       # roulement de toms
        i += 1
        t += step
    for c in cuts or []:
        _, inten, _ = _section_at(secs, c)
        if inten >= 2:
            _place(W, audio._crash(0.6, seed=int(c * 10)), c, 0.1)
    for s0, inten, _ in secs:                                           # montée avant les moments forts
        if inten == 3 and s0 > 1.0:
            r = audio._riser(0.8)
            _place(W, r, s0 - 0.8, 0.35)
    L = C + W
    R = C + np.roll(W, int(0.013 * SR))
    if punch:                                                            # la chute tombe dans le vide
        a, b = punch
        _place(W, audio._riser(0.6), max(0.0, a - 0.85), 0.4)
        ka, kb = int(max(0, a - 0.25) * SR), int(min(total, b + 0.05) * SR)
        fd = int(0.02 * SR)
        if kb - ka > 2 * fd:
            for X in (L, R):
                X[ka:ka + fd] *= np.linspace(1, 0, fd)
                X[ka + fd:kb] = 0
                X[kb:kb + fd] *= np.linspace(0, 1, fd)
            hit = audio._crash(0.9) * 0.5
            hit[: int(0.4 * SR)] += audio._kick(0.4) * 0.6
            _place(L, hit, b + 0.05)
            _place(R, hit, b + 0.05)
    L, R = _reverb(L, 2.2, 0.3, seed), _reverb(R, 2.2, 0.3, seed + 1)
    L, R = L[: int(total * SR)], R[: int(total * SR)]
    fd = int(0.03 * SR)
    L[-fd:] *= np.linspace(1, 0, fd)
    R[-fd:] *= np.linspace(1, 0, fd)
    m = max(np.abs(L).max(), np.abs(R).max(), 1e-9)
    audio.write_wav(path, np.stack([L, R], 1) / m * 0.5)
    return style


# --------------------------------------------------------------------------- fond « groove »
# Fond sonore façon reels « Dans cette ville » qui marchent (mesuré sur un reel de référence, tools/son_reel.py) :
# un beat simple et sautillant qui tourne SANS S'ARRÊTER du début à la chute, à peine sous la voix (~4-6 dB),
# au lieu d'une musique de film qui s'interrompt à chaque plan. Compositions originales, variées par épisode.

GRILLES_GROOVE = [                                   # progressions pop / comédie (accords : basse + 3 notes)
    [["C3", "E4", "G4", "C5"], ["A2", "E4", "A4", "C5"], ["F2", "F4", "A4", "C5"], ["G2", "D4", "G4", "B4"]],
    [["C3", "E4", "G4", "C5"], ["G2", "D4", "G4", "B4"], ["A2", "E4", "A4", "C5"], ["F2", "F4", "A4", "C5"]],
    [["D3", "F4", "A4", "D5"], ["Bb2", "F4", "Bb4", "D5"], ["C3", "E4", "G4", "C5"], ["A2", "E4", "A4", "C#5"]],
    [["F2", "F4", "A4", "C5"], ["G2", "D4", "G4", "B4"], ["E2", "E4", "G#4", "B4"], ["A2", "E4", "A4", "C5"]],
]
PALETTES = ("bounce", "funk", "pizz")


def _mallet(f, d, seed=0):
    """Marimba / glockenspiel : sinus + partiel à 4x, attaque nette, chute rapide."""
    tt = _t(d)
    y = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 7) + 0.35 * np.sin(2 * np.pi * f * 3.98 * tt) * np.exp(-tt * 22)
    return (y * np.minimum(1, tt / 0.002)).astype(np.float32)


def _basse(f, d, sale=1.6):
    """Basse ronde et un peu saturée (s'entend sur un haut-parleur de téléphone : harmoniques)."""
    tt = _t(d)
    y = np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(4 * np.pi * f * tt) + 0.25 * np.sin(6 * np.pi * f * tt)
    env = np.minimum(1, tt / 0.004) * np.minimum(1, np.maximum(0, (d - tt) / 0.03)) * np.exp(-tt * 2.5)
    return (np.tanh(y * sale) * env * 0.7).astype(np.float32)


def groove(ep: dict, tl: dict, path: Path, seed: int, cuts: list, punch: tuple | None) -> str:
    """Beat continu (stéréo) : batterie + basse + accords + petit motif, du début à la fin, sans trou.
    Seuls moments sans rythme : la chute (punch, comme pour la musique de film) et les 0,3 dernières secondes."""
    total = float(tl["total"])
    rng = np.random.default_rng(seed)
    pal = PALETTES[seed % len(PALETTES)]
    grille = GRILLES_GROOVE[(seed // 3) % len(GRILLES_GROOVE)]
    bpm = int(rng.integers(98, 113))
    tr = int(((seed // 11) % 7) - 3)
    step = 60 / bpm / 4                                    # double croche
    swing = step * (0.16 if pal != "funk" else 0.08)       # croches légèrement balancées : ça sautille
    n = int((total + 1) * SR)
    C = np.zeros(n, dtype=np.float32)                      # centre : kick, caisse, basse
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    motif = rng.choice([0, 2, 4, 7, 9, 12], 8)             # motif de l'épisode (gamme pentatonique)
    rythme = [0, 3, 6, 8, 10, 14] if pal == "funk" else [0, 6, 8, 11, 14] if pal == "bounce" else [0, 4, 8, 12]
    segs = {s["id"]: s["text"].lower() for s in ep.get("narration_segments", [])}
    plan_t = None
    for s in tl.get("shots", []):
        sc = next((x for x in ep.get("scenes", []) if x["id"] == s["id"]), {})
        if any("sauf moi" in segs.get(k, "") or "un plan" in segs.get(k, "") for k in sc.get("narration_ids", [])):
            plan_t = s["start"]
            break
    i, t = 0, 0.0
    while t < total + 0.5:
        pos, bar = i % 16, i // 16
        acc = grille[bar % len(grille)]
        tt = t + (swing if pos % 4 == 2 else 0.0)
        lift = plan_t is not None and t >= plan_t          # après « J'avais un plan » : le beat s'étoffe
        # batterie
        if pos in ((0, 6, 8, 11) if pal == "funk" else (0, 7, 10) if pal == "bounce" else (0, 8)):
            _place(C, audio._kick(0.3), tt, 0.62)
        if pos in (4, 12):
            _place(C, audio._clap(i) if pal == "bounce" else _caisse(i, 0.18), tt, 0.42)
        if pos % 2 == 0 or (pal == "funk" and lift):
            g = 0.13 if pos % 4 == 2 else 0.08
            _place(L, audio._hat(0.05, seed=i), tt, g)
            _place(R, audio._hat(0.05, seed=i + 7), tt + 0.004, g)
        if pos == 14 and bar % 2 == 1:
            _place(R, audio._hat(0.22, seed=i), tt, 0.1)   # charleston ouvert, fin de mesure
        # basse
        if pos in rythme:
            f = hz(acc[0], tr)
            if pal == "bounce" and pos in (6, 14):
                f *= 2                                      # saut d'octave : effet ressort
            if pal == "pizz":
                _place(C, _pince(f, step * 3.5, 0.7, i), tt, 0.55)
            else:
                _place(C, _basse(f, step * (1.6 if pal == "funk" else 2.6)), tt, 0.5)
        # accords (contretemps)
        if pos in (2, 6, 10, 14) if pal != "pizz" else pos in (4, 12):
            for j, nn in enumerate(acc[1:]):
                f = hz(nn, tr)
                if pal == "funk":
                    x = _pince(f, step * 1.2, 0.95, i + j)
                elif pal == "pizz":
                    x = _pince(f * 2, step * 1.5, 0.6, i + j)
                else:
                    x = _mallet(f, step * 2.2, i + j)
                _place(L if j % 2 else R, x, tt + j * 0.006, 0.11)
                _place(R if j % 2 else L, x, tt + j * 0.006 + 0.011, 0.06)
        # nappe douce tenue sur toute la mesure : le fond ne retombe jamais entre deux coups
        if pos == 0:
            for j, nn in enumerate(acc[1:]):
                x = _scie(hz(nn, tr), step * 16 + 0.05, 5, 0.08, 0.12, det=0.6)
                _place(L if j % 2 else R, x, t, 0.07)
                _place(R if j % 2 else L, x, t + 0.013, 0.045)
        # motif (une mesure sur deux, plus souvent après le plan)
        if (bar % 2 == 1 or lift) and pos in (0, 3, 6, 10, 12):
            f = hz(acc[2], tr + int(motif[(bar * 5 + pos) % 8]))
            _place(L, _mallet(f * (2 if pal != "pizz" else 1), step * 2, i), tt, 0.1)
            _place(R, _mallet(f * (2 if pal != "pizz" else 1), step * 2, i), tt + 0.008, 0.1)
        i += 1
        t += step
    if plan_t is not None:
        _place(L, audio._crash(1.2, seed=seed), plan_t, 0.22)
        _place(R, audio._crash(1.2, seed=seed + 1), plan_t, 0.22)
    Lf, Rf = C + L, C + R
    Lf, Rf = _reverb(Lf, 0.9, 0.12, seed), _reverb(Rf, 0.9, 0.12, seed + 1)   # petite pièce, reste sec et proche
    if punch:                                                                  # la chute tombe dans le vide
        a, b = punch
        ka, kb = int(max(0, a - 0.2) * SR), int(min(total, b + 0.05) * SR)
        fd = int(0.02 * SR)
        if kb - ka > 2 * fd:
            for X in (Lf, Rf):
                X[ka:ka + fd] *= np.linspace(1, 0, fd)
                X[ka + fd:kb] = 0
                X[kb:kb + fd] *= np.linspace(0, 1, fd)
            hit = audio._crash(0.9) * 0.5
            hit[: int(0.3 * SR)] += audio._kick(0.3) * 0.7
            _place(Lf, hit, b + 0.05)
            _place(Rf, hit, b + 0.05)
    Lf, Rf = Lf[: int(total * SR)], Rf[: int(total * SR)]
    fd = int(0.3 * SR)
    Lf[-fd:] *= np.linspace(1, 0, fd)
    Rf[-fd:] *= np.linspace(1, 0, fd)
    st = np.stack([Lf, Rf], 1)
    st *= 0.048 / (np.sqrt((st ** 2).mean()) + 1e-9)     # même volume moyen pour toutes les palettes (pas la crête)
    st = np.tanh(st / 0.6) * 0.6                          # crêtes adoucies (kick, crash)
    audio.write_wav(path, st.astype(np.float32))
    return f"groove-{pal}-{bpm}"


# --------------------------------------------------------------------------- format « histoire » : nappe de basse
# Les reels de référence (content/veille/reels/DhIUX4eBJSx.md) n'ont presque pas de « musique » : une note grave tenue,
# un pouls lent (~67 bpm) présent les 2/3 du temps et coupé vers la fin, un son mono et tonal à 4 dB sous la voix.
# Ici : bourdon sur la tonique (sous-basse + scie filtrée dont le filtre respire), pouls « cœur » (grosse caisse ronde
# + note de basse), quinte ajoutée et coup grave sur les panneaux « C'EST ARRIVÉ EN VRAI » (pouls coupé), et une fin
# en suspens : le pouls s'arrête et la basse descend d'une tierce sous la question (« à suivre »).

def _bourdon(n: int, f: float, fc: np.ndarray, seed: int, harm: int = 9) -> np.ndarray:
    """Scie grave adoucie, deux voix désaccordées (battement lent), passe-bas variable fc (Hz, par échantillon)."""
    tt = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    y = np.zeros(n, dtype=np.float32)
    for det in (1.0, 1.0012):
        ph = 2 * np.pi * f * det * tt + rng.uniform(0, 2 * np.pi)
        for k in range(1, harm + 1):
            a = (1.0 / k) / (1.0 + (k * f / fc) ** 4)
            y += (a * np.sin(k * ph)).astype(np.float32)
    return y * 0.5


def _coup_grave(d: float = 2.4, f: float = 52, seed: int = 0) -> np.ndarray:
    """Impact grave de bande-annonce : sinus qui plonge + souffle sourd, longue queue."""
    tt = _t(d)
    fr = f * (0.62 + 0.38 * np.exp(-tt * 6)) * (1 + 0.5 * np.exp(-tt * 40))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 1.6)
    s += _bruit(len(tt), 60, 700, seed) * np.exp(-tt * 9) * 0.35
    s *= np.minimum(1, tt / 0.003)
    return _reverb(np.tanh(s * 1.5).astype(np.float32) * 0.8, sec=2.2, wet=0.35, seed=seed, sombre=1500)


def _aspiration(d: float, f: float, seed: int) -> np.ndarray:
    """Montée « réverbération à l'envers » qui aspire vers le coup (coupée net)."""
    tt = _t(d)
    env = (tt / d) ** 3
    s = (np.sin(2 * np.pi * f * 2 * tt) + 0.5 * np.sin(2 * np.pi * f * 3 * tt)) * 0.5
    s = s + _bruit(len(tt), 180, 1400, seed) * 0.6
    return (s * env).astype(np.float32)


def _coeur(f: float, fort: float = 1.0) -> np.ndarray:
    """Un battement : « boum » rond (grosse caisse + note de basse) puis « bam » plus doux."""
    d = 0.75
    tt = _t(d)
    fr = 58 * (1 + 0.9 * np.exp(-tt * 28))
    k = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 9) * np.minimum(1, tt / 0.002)
    k += np.sin(2 * np.pi * 196 * tt) * np.exp(-tt * 28) * 0.45          # « toc » du fût : s'entend sur un téléphone
    k += _bruit(len(tt), 600, 2500, 7) * np.exp(-tt * 160) * 0.12         # attaque feutrée
    b = _basse(f, d, sale=1.3)
    y = (k * 0.9 + b * 0.55).astype(np.float32)
    k2 = np.zeros_like(y)
    o = int(0.23 * SR)
    k2[o:] = (k * 0.45)[: len(y) - o]
    return (y + k2) * fort


def nappe(ep: dict, tl: dict, path: Path, seed: int, cuts: list, punch: tuple | None) -> str:
    """Fond sonore du format histoire (mono) : une note de basse tenue qui respire, un pouls lent qui vient et part,
    un coup grave sur chaque fait réel, la basse qui descend sous la question finale. Aucun morceau tiers."""
    total = float(tl["total"])
    n = int(total * SR)
    rng = np.random.default_rng(seed)
    tr = (-2, 0, 1)[seed % 3]                           # ré, mi ou fa : pas toutes les vidéos dans la même tonalité
    bpm = int(rng.integers(64, 71))
    beat = 60.0 / bpm
    shots = tl.get("shots") or []
    kinds = {s.get("id"): str(s.get("image") or "") for s in ep.get("scenes", [])}
    faits = [(float(s["start"]), float(s["start"]) + float(s["dur"])) for s in shots
             if kinds.get(s.get("id")) == "fait"]
    tardifs = [float(s["start"]) for s in shots[1:] if float(s["start"]) >= 0.74 * total]
    fin_t = tardifs[0] if tardifs else (float(shots[-1]["start"]) if len(shots) > 2 else total * 0.8)
    fin_t = min(fin_t, total - 2.5) if total > 8 else total
    intro = min(2.6, float(shots[1]["start"]) if len(shots) > 1 else 2.6)

    def plage(a, b, val=1.0, g=None):
        g = np.zeros(n, dtype=np.float32) if g is None else g
        ka, kb = max(0, int(a * SR)), min(n, int(b * SR))
        if kb > ka:
            g[ka:kb] = val
        return g

    lent = int(0.5 * SR)                               # fondus enchaînés entre les notes
    # notes : tonique (tout le long sauf la fin), quinte (sur les faits), sixte mineure en dessous (la fin)
    g_ton = _lisse(plage(0, fin_t), lent)
    g_qui = np.zeros(n, dtype=np.float32)
    for a, b in faits:
        plage(a, b, 1.0, g_qui)
    g_qui = _lisse(g_qui, lent)
    g_fin = _lisse(plage(fin_t, total + 1), lent)
    souffle = _env(n, 0.13, seed + 1, 0.78, 1.0)       # la nappe respire (volume)
    fc = 340 + 220 * _env(n, 0.09, seed + 2) + 200 * g_qui + 80 * g_fin   # le filtre s'ouvre sur les faits

    f_ton, f_qui, f_fin = hz("E2", tr), hz("B2", tr), hz("C2", tr)
    tt = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float32)
    y += _bourdon(n, f_ton, fc, seed) * g_ton
    y += (np.sin(2 * np.pi * f_ton / 2 * tt) * 0.4).astype(np.float32) * g_ton               # sous-basse
    y += _bourdon(n, f_ton * 2, fc * 1.6, seed + 6, harm=6) * g_ton * 0.6                    # octave : téléphone
    y += _bourdon(n, f_qui * 2, fc * 2.0, seed + 7, harm=4) * g_ton * 0.18                   # quinte haute, discrète
    y += _bourdon(n, f_qui, fc, seed + 3, harm=6) * g_qui * 0.45
    y += _bourdon(n, f_fin, fc, seed + 4) * g_fin * 1.05
    y += (np.sin(2 * np.pi * f_fin / 2 * tt) * 0.4).astype(np.float32) * g_fin
    y += _bourdon(n, f_ton * 2, fc * 1.6, seed + 5, harm=4) * g_fin * 0.22   # la tierce reste, en haut : suspens
    y = np.tanh(y * souffle * 1.8).astype(np.float32)   # harmoniques : la basse s'entend sur un téléphone

    # pouls : après l'accroche, coupé sur les faits, la chute et la fin
    pouls = np.zeros(n, dtype=np.float32)
    pompe = np.zeros(n, dtype=np.float32)              # la nappe se creuse à chaque battement puis remonte
    tc = _t(beat * 0.95)
    creux = (np.minimum(1, tc / 0.012) * np.exp(-tc / 0.28)).astype(np.float32)
    coupe = [(a - 0.15, b) for a, b in faits] + ([(punch[0] - 0.2, punch[1] + 0.05)] if punch else [])
    t, i, actifs = intro, 0, 0
    while t < fin_t - 0.3:
        if not any(a <= t < b for a, b in coupe):
            fort = min(1.0, 0.45 + 0.2 * i) * (0.92 + 0.08 * ((i % 4) == 0))   # entrée progressive, 1er temps appuyé
            _place(pouls, _coeur(f_ton, fort), t)
            _place(pompe, creux * fort, t)
            i += 1
            actifs += 1
        else:
            i = 0                                         # il revient doucement après chaque coupure
        t += beat
    y *= 1 - 0.5 * np.clip(pompe, 0, 1)                 # la nappe s'efface un instant à chaque battement : ça respire
    y += pouls * 1.4

    # coups graves : chaque fait réel (aspiré par une montée), et l'entrée dans la fin
    coups = [(a, 1.0) for a, _ in faits if a > 0.8] + [(fin_t, 0.7)]
    for k, (a, g) in enumerate(coups):
        asp = _aspiration(0.9, f_ton, seed + 10 + k) * 0.22 * g
        _place(y, asp, a - 0.9)
        _place(y, _coup_grave(seed=seed + k, f=hz("E1", tr) * 1.25) * g, a)

    fi, fo = int(0.25 * SR), int(1.2 * SR)
    y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32) ** 1.5
    y *= 0.06 / (np.sqrt((y ** 2).mean()) + 1e-9)       # même volume moyen d'une vidéo à l'autre
    y = np.tanh(y / 0.7) * 0.7
    audio.write_wav(path, y.astype(np.float32))
    part = actifs * beat / max(1.0, total)
    return f"nappe-{('re', 'mi', 'fa')[(-2, 0, 1).index(tr)]}-{bpm}bpm-pouls{round(100 * part)}%-{len(faits)}faits"
