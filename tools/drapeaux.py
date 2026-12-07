"""Dessine les drapeaux des villes (PNG 3:2, assets/drapeaux/) : dessins originaux et simples, aucun logo de parti
ni marque déposée. Relancer après modification :  python -m tools.drapeaux"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "drapeaux"
W, H, S = 300, 200, 4          # taille finale, sur-échantillonnage (bords lisses)
OR = "#F6C445"


def etoile(d, cx, cy, r, color, n=5, ratio=0.42, rot=-90):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        rr = r if i % 2 == 0 else r * ratio
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def lys(d, cx, cy, s, color):
    """Fleur de lys stylisée (pétale central, deux pétales recourbés, bande, pied)."""
    def P(x, y):
        return (cx + x * s, cy + y * s)
    centre = [P(0, -1.0), P(0.22, -0.55), P(0.2, -0.1), P(0.12, 0.12), P(-0.12, 0.12), P(-0.2, -0.1), P(-0.22, -0.55)]
    d.polygon(centre, fill=color)
    for sg in (-1, 1):
        pet = []
        for i in range(17):                                  # pétale recourbé : arc qui retombe vers l'extérieur
            t = i / 16
            a = math.radians(200 - 230 * t)
            pet.append(P(sg * (0.42 + 0.36 * math.cos(a)), -0.32 - 0.36 * math.sin(a)))
        for i in range(17):
            t = 1 - i / 16
            a = math.radians(200 - 230 * t)
            pet.append(P(sg * (0.42 + 0.2 * math.cos(a)), -0.32 - 0.2 * math.sin(a) + 0.05))
        d.polygon(pet, fill=color)
        d.polygon([P(sg * 0.14, 0.05), P(sg * 0.5, -0.06), P(sg * 0.46, 0.08), P(sg * 0.14, 0.2)], fill=color)
    d.rectangle([P(-0.42, 0.1), P(0.42, 0.24)], fill=color)
    d.polygon([P(-0.12, 0.24), P(0.12, 0.24), P(0.08, 0.5), P(0, 0.6), P(-0.08, 0.5)], fill=color)
    for sg in (-1, 1):
        d.polygon([P(sg * 0.1, 0.24), P(sg * 0.34, 0.3), P(sg * 0.38, 0.48), P(sg * 0.18, 0.4)], fill=color)


def faucille_marteau(d, cx, cy, s, color):
    """Faucille et marteau simplifiés (symbole politique historique, dessiné ici en aplat)."""
    def P(x, y):
        return (cx + x * s, cy + y * s)
    arc = []
    for i in range(25):
        a = math.radians(-60 + 250 * i / 24)
        arc.append(P(0.05 + 0.62 * math.cos(a), -0.05 + 0.62 * math.sin(a)))
    for i in range(25):
        a = math.radians(-60 + 250 * (24 - i) / 24)
        arc.append(P(0.12 + 0.46 * math.cos(a), -0.12 + 0.46 * math.sin(a)))
    d.polygon(arc, fill=color)
    d.polygon([P(-0.62, 0.62), P(-0.5, 0.74), P(0.05, 0.2), P(-0.07, 0.08)], fill=color)        # manche
    d.polygon([P(-0.25, -0.42), P(0.12, -0.05), P(0.26, -0.19), P(-0.11, -0.56)], fill=color)   # tête du marteau


def coeur(d, cx, cy, s, color):
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    d.polygon(pts, fill=color)


def velo(d, cx, cy, s, color, w):
    for x in (-0.55, 0.55):
        d.ellipse([cx + (x - 0.38) * s, cy + 0.0 * s, cx + (x + 0.38) * s, cy + 0.76 * s], outline=color, width=w)
    pts = [(-0.55, 0.38), (-0.1, 0.38), (0.25, -0.05), (-0.3, -0.05), (-0.55, 0.38)]
    d.line([(cx + x * s, cy + y * s) for x, y in pts], fill=color, width=w, joint="curve")
    d.line([(cx + 0.25 * s, cy - 0.05 * s), (cx + 0.55 * s, cy + 0.38 * s)], fill=color, width=w)
    d.line([(cx + 0.25 * s, cy - 0.05 * s), (cx + 0.2 * s, cy - 0.25 * s), (cx + 0.38 * s, cy - 0.28 * s)],
           fill=color, width=w)
    d.line([(cx - 0.1 * s, cy + 0.38 * s), (cx - 0.32 * s, cy - 0.2 * s)], fill=color, width=w)
    d.line([(cx - 0.42 * s, cy - 0.22 * s), (cx - 0.2 * s, cy - 0.22 * s)], fill=color, width=w)


def texte(d, xy, s, txt, color, taille):
    f = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Anton-Regular.ttf"), taille * S)
    d.text((xy[0] * S, xy[1] * S), txt, font=f, fill=color, anchor="mm")


def dessine(nom, fond, fn=None):
    im = Image.new("RGB", (W * S, H * S), fond)
    d = ImageDraw.Draw(im)
    if fn:
        fn(d)
    im.resize((W, H), Image.LANCZOS).save(OUT / f"{nom}.png", optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w, h = W * S, H * S

    def palestine(d):
        for i, c in enumerate(("#111111", "#FFFFFF", "#149954")):
            d.rectangle([0, i * h / 3, w, (i + 1) * h / 3], fill=c)
        d.polygon([(0, 0), (w * 0.36, h / 2), (0, h)], fill="#E4312B")

    def rouge(d):
        faucille_marteau(d, w * 0.2, h * 0.36, h * 0.2, OR)
        etoile(d, w * 0.2, h * 0.1, h * 0.07, OR)

    def lys3(couleur):
        def f(d):
            for (x, y) in ((0.3, 0.32), (0.7, 0.32), (0.5, 0.72)):
                lys(d, w * x, h * y, h * 0.2, couleur)
        return f

    def europe(d):
        for i in range(12):
            a = math.radians(i * 30 - 90)
            etoile(d, w / 2 + h * 0.33 * math.cos(a), h / 2 + h * 0.33 * math.sin(a), h * 0.055, "#FFCC00")

    def cosmique(d):
        for i in range(30):
            y = h * i / 30
            c = (int(70 + 60 * i / 30), int(20 + 10 * i / 30), int(140 + 60 * i / 30))
            d.rectangle([0, y, w, y + h / 30 + 1], fill=c)
        etoile(d, w / 2, h / 2, h * 0.34, "#FFE066", n=8, ratio=0.38)
        d.ellipse([w / 2 - h * 0.09, h / 2 - h * 0.09, w / 2 + h * 0.09, h / 2 + h * 0.09], fill="#FFFFFF")
        for (x, y, r) in ((0.12, 0.2, 0.02), (0.85, 0.15, 0.025), (0.9, 0.8, 0.02), (0.15, 0.82, 0.03), (0.3, 0.5, 0.012),
                          (0.72, 0.52, 0.014)):
            etoile(d, w * x, h * y, h * r * 2, "#FFFFFF", n=4, ratio=0.3)

    def judo(d):
        d.rectangle([0, h * 0.44, w, h * 0.58], fill="#111111")
        d.polygon([(w * 0.46, h * 0.5), (w * 0.38, h * 0.9), (w * 0.45, h * 0.9), (w * 0.5, h * 0.56)], fill="#111111")
        d.polygon([(w * 0.54, h * 0.5), (w * 0.64, h * 0.88), (w * 0.57, h * 0.9), (w * 0.5, h * 0.56)], fill="#111111")
        d.ellipse([w * 0.44, h * 0.41, w * 0.56, h * 0.61], fill="#2B2B2B")
        texte(d, (W * 0.5, H * 0.22), S, "IPPON", "#C8102E", 46)

    def bobo(d):
        velo(d, w * 0.5, h * 0.3, h * 0.42, "#FFFFFF", int(h * 0.035))

    def like(d):
        coeur(d, w / 2, h / 2 - h * 0.02, h * 0.3, "#FFFFFF")

    def euro(d):
        texte(d, (W * 0.5, H * 0.5), S, "€", OR, 150)
        for i in range(8):
            a = math.radians(i * 45)
            etoile(d, w / 2 + h * 0.42 * math.cos(a), h / 2 + h * 0.4 * math.sin(a), h * 0.04, OR)

    def frontiere(d):
        for i in range(6):
            d.polygon([(i * w / 5 - w * 0.1, h), (i * w / 5, h), (i * w / 5 + w * 0.25, 0), (i * w / 5 + w * 0.15, 0)],
                      fill="#111111")
        d.rectangle([0, h * 0.32, w, h * 0.68], fill="#FFFFFF")
        texte(d, (W * 0.5, H * 0.5), S, "CONTRÔLE", "#C8102E", 50)

    def cravate(d):
        d.polygon([(w * 0.36, 0), (w * 0.64, 0), (w * 0.5, h * 0.34)], fill="#FFFDF7")          # chemise
        d.polygon([(w * 0.46, h * 0.06), (w * 0.54, h * 0.06), (w * 0.52, h * 0.16), (w * 0.48, h * 0.16)],
                  fill="#C8102E")                                                               # nœud
        d.polygon([(w * 0.48, h * 0.16), (w * 0.52, h * 0.16), (w * 0.56, h * 0.82), (w * 0.5, h * 0.92),
                   (w * 0.44, h * 0.82)], fill="#C8102E")                                       # cravate
        for x in (0.3, 0.7):
            d.ellipse([w * x - h * 0.03, h * 0.62, w * x + h * 0.03, h * 0.68], fill=OR)          # boutons

    def palmier(d):
        d.rectangle([0, h * 0.62, w, h], fill="#1F6FB2")                                        # mer
        for i in range(4):
            d.rectangle([0, h * (0.68 + i * 0.08), w, h * (0.69 + i * 0.08)], fill="#7FB3D9")
        d.ellipse([w * 0.6, h * 0.16, w * 0.86, h * 0.55], fill=OR)                             # soleil
        tronc = [(w * 0.34, h * 0.95), (w * 0.4, h * 0.95), (w * 0.37, h * 0.3), (w * 0.33, h * 0.3)]
        d.polygon(tronc, fill="#6B4F3A")
        for a in (-160, -125, -90, -55, -20, 15):
            r1 = math.radians(a)
            cx, cy = w * 0.35, h * 0.3
            ex, ey = cx + h * 0.32 * math.cos(r1), cy + h * 0.22 * math.sin(r1) + h * 0.1
            d.polygon([(cx, cy - h * 0.02), (ex, ey), (cx, cy + h * 0.04)], fill="#1E7A3C")

    def zero_norme(d):
        d.rectangle([w * 0.36, h * 0.14, w * 0.64, h * 0.86], fill="#FFFFFF", outline="#9AA0A8", width=6 * S)
        for i in range(6):
            d.rectangle([w * 0.4, h * (0.26 + i * 0.09), w * 0.6, h * (0.28 + i * 0.09)], fill="#9AA0A8")
        texte(d, (W * 0.5, H * 0.2), S, "CERFA", "#111111", 16)
        d.ellipse([w * 0.3, h * 0.06, w * 0.7, h * 0.94], outline="#C8102E", width=int(h * 0.07))
        d.line([(w * 0.37, h * 0.18), (w * 0.63, h * 0.82)], fill="#C8102E", width=int(h * 0.07))

    dessine("palestine", "#FFFFFF", palestine)
    dessine("cravate", "#1B2A4A", cravate)
    dessine("palmier", "#8CCBFF", palmier)
    dessine("zero_norme", "#FFFDF7", zero_norme)
    dessine("rouge", "#C8102E", rouge)
    dessine("lys_blanc", "#FAF7EE", lys3("#D4A017"))
    dessine("lys_bleu", "#1F3C99", lys3(OR))
    dessine("europe", "#003399", europe)
    dessine("cosmique", "#5A1E9A", cosmique)
    dessine("judo", "#FFFFFF", judo)
    dessine("bobo", "#7DBE6A", bobo)
    dessine("like", "#FF4F8B", like)
    dessine("euro", "#0B1B3F", euro)
    dessine("frontiere", "#F2D300", frontiere)
    print("drapeaux :", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
