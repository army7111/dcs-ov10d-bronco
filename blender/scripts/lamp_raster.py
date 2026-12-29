"""Vetrini delle spie: spenti (colore), accesi (luce, alfa = maschera), RoughMet. Uso: python lamp_raster.py spie.json cartella_texture"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
L, OUT, S, W, H = json.load(open(sys.argv[1], encoding="utf8")), sys.argv[2], 4, 2048, 1024
FONT = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "bahnschrift.ttf")


# spente, in sRGB [STIMA: vetrini di quel tipo, senza lampada, sono quasi neri; con i valori di prima (scritta 0.24) al sole non si distinguevano dalle accese]:
# DARK = tinta della lente tonda, LEG = scritta oltre il fondo, FACE = faccia bianca dei tasti luminosi (bianca nelle foto delle fig. 8-9 e 8-11, ma in ombra)
DARK, LEG, FACE = 0.09, 0.035, 0.30


def font(px):
    f = ImageFont.truetype(FONT, max(int(px), 6)); f.set_variation_by_name("SemiBold SemiCondensed"); return f


def legend(w, h, lines):
    """maschera della scritta; < e > diventano le frecce delle spie d'incendio [fig. 5-2]"""
    m = Image.new("L", (int(w), int(h)), 0); d = ImageDraw.Draw(m)
    if not lines: return m
    arrow = -1 if lines[0][0] == "<" else 1 if lines[0][-1] == ">" else 0
    tx = [s.strip("<>") for s in lines]; n = len(tx); room = w * (0.52 if arrow else 0.88)
    px = h * {1: 0.52, 2: 0.36, 3: 0.32}[n]
    px = min([px] + [px * room / max(d.textlength(s, font=font(px)), 1) for s in tx]); f = font(px); step = min(h / (n + 0.25), px * 1.12)
    cx = w * (0.5 - 0.0 * arrow) - arrow * w * 0.19
    for i, s in enumerate(tx):
        d.text((cx, h / 2 + (i - (n - 1) / 2) * step + px * 0.35), s, font=f, fill=255, anchor="ms")
    if arrow:
        a, b, t, c = w * (0.5 + arrow * 0.10), w * (0.5 + arrow * 0.30), h * 0.055, h / 2
        d.rectangle([min(a, b), c - t, max(a, b), c + t], fill=255); d.polygon([(b, c - h * 0.20), (b, c + h * 0.20), (w * (0.5 + arrow * 0.44), c)], fill=255)
    return m


off, on = np.zeros((H, W, 3), np.float32) + 0.03, np.zeros((H, W, 4), np.float32)
for q in L:
    x0, y0, x1, y1 = q["cell"]; w, h = int(round(x1 - x0)), int(round(y1 - y0)); X, Y = int(round(x0)), int(round(H - y1)); c = np.array(q["color"], np.float32)
    t = np.asarray(legend(w * S, h * S, q["lines"]).reduce(S), np.float32)[:, :, None] / 255
    yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx + .5) / w * 2 - 1, (yy + .5) / h * 2 - 1)[:, :, None]
    if q["round"]:                                  # lente colorata: tutta luminosa, scritta scura
        o = c * DARK + 0.015 + np.clip(0.25 - np.hypot((xx / w - .35), (yy / h - .3)), 0, 1)[:, :, None] * 0.05; o = o + t * LEG
        k = np.clip(1.15 - 0.55 * r * r, 0, 1) * (1 - 0.85 * t); e = c * k + (1 - np.clip(r * 1.5, 0, 1)) * 0.25 * (1 - t); al = np.clip(k, 0, 1)
    elif q.get("face"):                             # tasto chiaro: si illumina la faccia, scritta nera
        o = (FACE + 0.03 * c) * (1 - 0.93 * t); k = np.clip(1.05 - 0.30 * r * r, 0, 1) * (1 - 0.92 * t); e = c * k; al = k
    else:                                           # vetrino nero: si accende la scritta, con un velo di luce attorno
        g = np.asarray(Image.fromarray((t[:, :, 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32)[:, :, None] / 255
        o = 0.022 + t * LEG + 0.008 * (1 - yy[:, :, None] / h); k = np.clip(t + 0.22 * g + 0.10, 0, 1); e = c * k + t * 0.12; al = k
    off[Y:Y + h, X:X + w] = o.clip(0, 1); on[Y:Y + h, X:X + w, :3] = e.clip(0, 1); on[Y:Y + h, X:X + w, 3:] = al
im = lambda a: Image.fromarray((a * 255).round().astype(np.uint8))
im(off).save(os.path.join(OUT, "ov10d_cpt_lamps.png")); im(on).save(os.path.join(OUT, "ov10d_cpt_lamps_on.png"))
Image.new("RGB", (64, 32), (255, 70, 0)).save(os.path.join(OUT, "ov10d_cpt_lamps_roughmet.png"))
print("spie disegnate", len(L))
