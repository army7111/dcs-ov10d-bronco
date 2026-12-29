"""Texture usurate delle parti a tinta unita (ov10d_cpt_parts*) e versioni vissute di manette, impugnatura e pedali (*_worn). Uso: python parts_raster.py tinte.json cartella_texture"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from concurrent.futures import ThreadPoolExecutor
d, OUT, N, TW, TH = json.load(open(sys.argv[1], encoding="utf8")), sys.argv[2], 4096, 682, 1024
rng = np.random.default_rng(39)


def noise(w, h, cell, r=rng):
    a = r.random((h // cell + 3, w // cell + 3), dtype=np.float32)
    return np.asarray(Image.fromarray(a, "F").resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC), np.float32)[cell:cell + h, cell:cell + w]


def scratches(w, h, n, L, r=rng):
    im = Image.new("L", (w, h), 0); q = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, a, l = r.random() * w, r.random() * h, r.random() * math.pi, r.random() ** 2 * L + 6
        q.line([x, y, x + l * math.cos(a), y + l * math.sin(a)], fill=int(50 + 200 * r.random() ** 2), width=1 if r.random() < .85 else 2)
    return np.asarray(im, np.float32) / 255


def u8(a): return (a.clip(0, 1) * 255).round().astype(np.uint8)
def nrm(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = 1 / np.sqrt(gx * gx + gy * gy + 1)
    return np.stack([-gx * n * .5 + .5, -gy * n * .5 + .5, n * .5 + .5], 2)


def parts():
    big, mid, sm, fine = noise(N, N, 180), noise(N, N, 40), noise(N, N, 10), noise(N, N, 2)
    sc = scratches(N, N, 5200, 130)
    col, rm, hgt = np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32), np.zeros((N, N), np.float32)
    alu, dirt = np.array((.38, .38, .37), np.float32), np.array((.13, .115, .09), np.float32)
    for i, (name, c, (r0, m0)) in enumerate(zip(d["names"], d["swatches"], d["rm"])):
        c = np.array(c, np.float32)
        for w in (0, 1):
            k = i * 2 + w; x, y = (k % 6) * TW, N - (k // 6 + 1) * TH; s = np.s_[y:y + TH, x:x + TW]
            B, M, S, F, Z = big[s], mid[s], sm[s], fine[s], sc[s]
            light = c.mean() > .3
            a = np.ones((TH, TW, 3), np.float32) * c
            a *= (1 + (B - .5) * .30 + (M - .5) * .22 + (F - .5) * .12)[:, :, None]
            g = np.clip((B * .55 + M * .45 - .47) * 3.2, 0, 1) * (.42 if light else .22)            # sporco e mani
            if name in ("white", "orange"): g = g * .45
            a += (dirt - a) * g[:, :, None]
            rough = r0 + (M - .5) * .16 + (B - .5) * .12; met = np.full_like(B, m0)
            if name in ("knob", "bezel", "black", "rubber"):                                         # lucido da contatto e polvere
                pol = np.clip((B - .52) * 3, 0, 1); rough -= pol * .16; a += np.clip((.45 - B) * 2, 0, 1)[:, :, None] * .035
            if name == "metal":
                a *= (1 - np.clip((M * .5 + S * .5 - .52) * 2.5, 0, 1) * .22)[:, :, None]; rough += np.clip((M - .5) * 1.2, 0, 1) * .3
            painted = name in ("black", "gray", "red", "yellow", "intgray", "bezel")
            z = Z * (.55 if name not in ("white", "orange", "rubber") else .15)
            a += ((alu if painted else np.minimum(c * 1.8 + .08, .85) if not light else c * .55) - a) * (z * .8)[:, :, None]
            met = np.maximum(met, z * (.7 if painted else 0)); 
            t = np.clip((M * .40 + S * .38 + F * .22 + B * .20 - (.635 if w else .87)) * 7, 0, 1)      # scaglie: poche sulle facce, molte sugli spigoli
            if painted:
                a += (alu * (.8 + .4 * F)[:, :, None] - a) * (t * .92)[:, :, None]; met = np.maximum(met, t * .85); rough += (.40 - rough) * t
            elif name in ("knob", "rubber"):
                a += (np.array((.23, .225, .215), np.float32) - a) * (t * (.75 if w else .4))[:, :, None]; rough -= t * .12
            elif name == "ivory":
                a += (np.array((.30, .27, .20), np.float32) - a) * (t * (.60 if w else .35))[:, :, None]
            elif name == "metal":
                a += (.72 - a) * (t * (.7 if w else .3))[:, :, None]; rough -= t * .10
            col[s], rm[s], hgt[s] = a, np.stack([1 - g * .4, rough, met], 2), -t * 2.2 * painted - Z * 1.6 + (F - .5) * .8
    gl = np.zeros((N // 8, N // 8), np.uint8)                          # lancette accese: bianco e arancio per intero, il resto spento
    for i, name in enumerate(d["names"]):
        for w in (0, 1):
            k = i * 2 + w; x, y = (k % 6) * TW // 8, (N - (k // 6 + 1) * TH) // 8
            gl[y:y + TH // 8, x:x + TW // 8] = {"white": 255, "orange": 160}.get(name, 0)
    return [(np.dstack([gl] * 4), "ov10d_cpt_parts_glow"), (u8(col), "ov10d_cpt_parts"), (u8(rm), "ov10d_cpt_parts_roughmet"), (u8(nrm(hgt, .16)), "ov10d_cpt_parts_normal")]


def worn(base, seed):
    """usa la mappa delle normali per trovare spigoli (consumati) e incavi (sporchi)"""
    r = np.random.default_rng(seed)
    p = lambda s: Image.open(os.path.join(OUT, base + s + ".png")).convert("RGB")
    im = p("_diff"); a = np.asarray(im, np.float32) / 255; h, w = a.shape[:2]
    n = np.asarray(p("_normal").resize((w, h)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 127.5 - 1
    q = np.asarray(p("_roughmet").resize((w, h)), np.float32) / 255
    cv = (np.roll(n[:, :, 0], -2, 1) - np.roll(n[:, :, 0], 2, 1)) + (np.roll(n[:, :, 1], -2, 0) - np.roll(n[:, :, 1], 2, 0))
    s = 120 / (np.percentile(np.abs(cv), 99) + 1e-6)                # la sfocatura di Pillow vuole 8 bit
    cv = np.asarray(Image.fromarray((cv * s + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) - 128; cv = cv / (np.percentile(np.abs(cv), 98) + 1e-6)
    B, M, F, Z = noise(w, h, 150, r), noise(w, h, 30, r), noise(w, h, 2, r), scratches(w, h, 1500, 90, r)
    lum = a.mean(2); light = np.clip((lum - .30) * 5, 0, 1)
    edge = np.clip(cv * 1.4 - .25, 0, 1) * np.clip((M * .7 + F * .5 - .42) * 4, 0, 1); cav = np.clip(-cv * 1.3 - .1, 0, 1)
    a = a * (1 + (B - .5) * .14 + (M - .5) * .06 + (F - .5) * .07)[:, :, None]
    g = np.clip(cav * .55 + np.clip((B * .8 + M * .2 - .45) * 1.6, 0, 1) * .28, 0, .55) * (.35 + .65 * light)
    a += (np.array((.12, .105, .08), np.float32) - a) * g[:, :, None]
    tgt = np.where(light[:, :, None] > .5, np.array((.27, .25, .21), np.float32), np.array((.36, .355, .34), np.float32))
    a += (tgt - a) * np.clip(edge * .38 + Z * .35, 0, .7)[:, :, None]
    q = q.copy(); q[:, :, 1] = np.clip(q[:, :, 1] + (M - .5) * .20 - np.clip(B - .55, 0, 1) * .5, .12, 1)
    return [(u8(a), base + "_worn"), (u8(q), base + "_worn_roughmet")]


with ThreadPoolExecutor(4) as ex:
    js = [ex.submit(parts)] + [ex.submit(worn, b, i) for i, b in enumerate(("ov10d_levers", "ov10d_grip", "ov10d_pedal"))]
    out = [q for j in js for q in j.result()]
    list(ex.map(lambda q: Image.fromarray(q[0]).save(os.path.join(OUT, q[1] + ".png"), compress_level=3), out))
print("parti usurate", len(out), "texture")
