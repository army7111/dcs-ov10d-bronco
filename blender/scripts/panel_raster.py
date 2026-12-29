"""Trasforma i comandi di panel_paint.py in texture (Pillow + numpy). Uso: python panel_raster.py disegno.json cartella_texture"""
import json, sys, os, math, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from concurrent.futures import ThreadPoolExecutor
t0 = time.time()
d = json.load(open(sys.argv[1], encoding="utf8")); OUT = sys.argv[2]
W, H, S = d["w"], d["h"], 2                         # S = sovracampionamento
FONT = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "bahnschrift.ttf")
_f = {}


def font(cap):
    k = max(int(round(cap * S / 0.7)), 4)
    if k not in _f:
        f = ImageFont.truetype(FONT, k)
        try:
            f.set_variation_by_name("SemiBold SemiCondensed")
        except Exception:
            f.set_variation_by_name("SemiBold")
        _f[k] = f
    return _f[k]


def rgb(c):
    return tuple(int(round(255 * min(max(v, 0), 1))) for v in c)


col = Image.new("RGB", (W * S, H * S), rgb(d["panel"])); dc = ImageDraw.Draw(col)
hgt = Image.new("L", (W, H), 100); dh = ImageDraw.Draw(hgt)          # quota: 100 = piano del pannello
base = Image.new("RGB", (W, H), rgb(d["panel"])); db = ImageDraw.Draw(base)      # lo stesso disegno senza scritte: affiora dove la scritta e' consumata
pnt = Image.new("L", (W, H), 255); dp = ImageDraw.Draw(pnt)          # 255 = vernice raggrinzita, 0 = quadrante o vetrino
Y = lambda y: H - y
glw = Image.new("L", (W * S, H * S), 0); dg = ImageDraw.Draw(glw)     # scritte e tacche chiare: si accendono con le luci interne (cockpit_light.py)
lit = lambda c: 255 if c[0] * .3 + c[1] * .59 + c[2] * .11 > .60 else 0


def box(x0, y0, x1, y1, s=1):
    return [min(x0, x1) * s, Y(max(y0, y1)) * s, max(x0, x1) * s - 1, Y(min(y0, y1)) * s - 1]


for o in d["ops"]:
    k = o[0]
    if k == "rect":
        _, x0, y0, x1, y1, c, b, bc, r, h, clean = o
        dc.rounded_rectangle(box(x0, y0, x1, y1, S), radius=r * S, fill=rgb(c), outline=rgb(bc) if b else None, width=max(int(b * S), 1))
        dg.rounded_rectangle(box(x0, y0, x1, y1, S), radius=r * S, fill=lit(c) if min(abs(x1 - x0), abs(y1 - y0)) <= 16 else 0, outline=lit(bc) if b else None, width=max(int(b * S), 1))
        db.rounded_rectangle(box(x0, y0, x1, y1), radius=r, fill=rgb(c), outline=rgb(bc) if b else None, width=max(int(b), 1))
        if h is not None:
            dh.rounded_rectangle(box(x0, y0, x1, y1), radius=r, fill=h)
        dp.rounded_rectangle(box(x0, y0, x1, y1), radius=r, fill=0 if clean else 255)
    elif k == "circle":
        _, x, y, r, c, h, clean = o
        dc.ellipse(box(x - r, y - r, x + r, y + r, S), fill=rgb(c)); dg.ellipse(box(x - r, y - r, x + r, y + r, S), fill=lit(c) if r <= 12 else 0); db.ellipse(box(x - r, y - r, x + r, y + r), fill=rgb(c))
        if h is not None:
            dh.ellipse(box(x - r, y - r, x + r, y + r), fill=h)
        if clean:
            dp.ellipse(box(x - r, y - r, x + r, y + r), fill=0)
    elif k == "half":
        _, x, y, r, a, b = o
        q = box(x - r, y - r, x + r, y + r, S)
        dc.pieslice(q, 180, 360, fill=rgb(a)); dc.pieslice(q, 0, 180, fill=rgb(b)); dp.ellipse(box(x - r, y - r, x + r, y + r), fill=0)
    elif k == "line":
        _, x0, y0, x1, y1, w, c = o
        dc.line([x0 * S, Y(y0) * S, x1 * S, Y(y1) * S], fill=rgb(c), width=max(int(round(w * S)), 1))
        dg.line([x0 * S, Y(y0) * S, x1 * S, Y(y1) * S], fill=lit(c) if w <= 24 else 0, width=max(int(round(w * S)), 1))
    elif k == "text":
        _, x, y, s, cap, c, rot = o
        f = font(cap)
        if rot:
            L = int(cap * S * (len(s) + 2) * 1.2) | 1
            m = Image.new("L", (L, L), 0); ImageDraw.Draw(m).text((L // 2, L // 2 + cap * S * 0.36), s, font=f, fill=255, anchor="ms")
            m = m.rotate(-rot, Image.BICUBIC); col.paste(rgb(c), (int(x * S - L / 2), int(Y(y) * S - L / 2)), m); glw.paste(lit(c), (int(x * S - L / 2), int(Y(y) * S - L / 2)), m)
        else:
            dc.text((x * S, Y(y) * S + cap * S * 0.5), s, font=f, fill=rgb(c), anchor="ms"); dg.text((x * S, Y(y) * S + cap * S * 0.5), s, font=f, fill=lit(c), anchor="ms")
for i, c in enumerate(d["swatches"]):
    dc.rectangle(box(i * 128, 0, (i + 1) * 128, 128, S), fill=rgb(c)); dp.rectangle(box(i * 128, 0, (i + 1) * 128, 128), fill=0)
print("disegno %.1fs" % (time.time() - t0), flush=True)
col, glw = col.reduce(S), glw.reduce(S)
x0, y0, w, h = d["ball"]                            # sfera dell'orizzonte: rimanda la luce rossa in proporzione alla sua tinta [STIMA: meta']
if w:
    glw.paste(col.crop((x0, Y(y0 + h), x0 + w, Y(y0))).convert("L").point(lambda v: v // 2), (x0, Y(y0 + h)))
for x0, y0, w, h in d["unlit"]:
    glw.paste(0, (x0, Y(y0 + h), x0 + w, Y(y0)))
glw.paste(0, (0, H - 128, 12 * 128, H))
halo = np.asarray(glw.filter(ImageFilter.GaussianBlur(2)), np.float32) * .15
glw = np.maximum(np.asarray(glw, np.float32), halo).round().astype(np.uint8)
rng = np.random.default_rng(10)


def noise(w, h, cell):
    a = rng.random((h // cell + 3, w // cell + 3), dtype=np.float32)
    return np.asarray(Image.fromarray(a, "F").resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC), np.float32)[cell:cell + h, cell:cell + w]


def normal(h, k):
    """quota (riga 0 in alto) -> normali DirectX (verde verso il basso dell'immagine)"""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    return Image.fromarray(np.stack([(-gx * n * 0.5 + 0.5) * 255, (-gy * n * 0.5 + 0.5) * 255, (n * 0.5 + 0.5) * 255], 2).round().clip(0, 255).astype(np.uint8))


def save(im, name):
    im.save(os.path.join(OUT, name + ".png"), compress_level=3)


paint = np.asarray(pnt, np.float32) / 255
big, mid, sm, fine = noise(W, H, 260), noise(W, H, 48), noise(W, H, 13), noise(W, H, 3)
hb = np.asarray(hgt.filter(ImageFilter.GaussianBlur(1.6)), np.float32); hs = np.asarray(hgt.filter(ImageFilter.GaussianBlur(7)), np.float32)
edge = np.clip((hb - hs) / 14, 0, 1)                # spigoli sporgenti: vernice consumata; incavi: sporco
dirt = np.clip((hs - hb) / 16, 0, 1)
# --- usura [STIMA: aereo in servizio da anni, non abbandonato]: chip = vernice saltata, scr = graffi, hand = zone toccate, grime = sporco attorno ai comandi
chip, scr, hand, grime = [Image.new("L", (W, H), 0) for _ in range(4)]
qc, qs, qh, qg = [ImageDraw.Draw(i) for i in (chip, scr, hand, grime)]
R1 = rng.random
for m in d["wear"]:
    if m[0] == "box":                               # bordi dei pannelli rialzati
        qc.rectangle(box(*m[1:5]), outline=235, width=5)
        for x0, y0, x1, y1 in (m[1:5],):
            for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                r = 6 + 9 * R1(); qc.ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=int(150 + 100 * R1()))
        continue
    t, x, y, r = m
    if t == "screw":                                # il cacciavite segna attorno alla testa
        qc.ellipse(box(x - r * 1.35, y - r * 1.35, x + r * 1.35, y + r * 1.35), fill=int(130 + 90 * R1()))
        qg.ellipse(box(x - r * 1.6, y - r * 1.6, x + r * 1.6, y + r * 1.6), fill=140)
        for _ in range(int(3 * R1())):
            a, L = R1() * 6.283, r * (1.4 + 1.6 * R1())
            qs.line([x + r * math.cos(a), Y(y + r * math.sin(a)), x + L * math.cos(a + .3), Y(y + L * math.sin(a + .3))], fill=int(110 + 120 * R1()), width=1)
    else:                                           # dita e unghie: alone lucido, segni corti ad arco
        k = 2.6 if t == "tog" else 1.9
        qh.ellipse(box(x - r * k, y - r * k, x + r * k, y + r * k), fill=int(140 + 100 * R1())); qg.ellipse(box(x - r * 1.5, y - r * 1.5, x + r * 1.5, y + r * 1.5), fill=200)
        for _ in range(3 + int(6 * R1())):
            a, q, w = R1() * 360, r * (1.25 + 0.9 * R1()), 6 + 34 * R1()
            qs.arc(box(x - q, y - q, x + q, y + q), a, a + w, fill=int(60 + 120 * R1()), width=1)
for _ in range(int(W * H / 6000)):                  # graffi sparsi, quasi tutti sottili
    x, y, a, L = R1() * W, R1() * H, R1() * math.pi, 8 + 150 * R1() ** 3
    b = a + rng.normal(0, .12); mx, my = x + L * .5 * math.cos(a), y + L * .5 * math.sin(a)
    qs.line([x, y, mx, my, mx + L * .5 * math.cos(b), my + L * .5 * math.sin(b)], fill=int(35 + 190 * R1() ** 2.2), width=1 if R1() < .93 else 2)
G_ = lambda im, r: np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
chip, scr, hand, grime = G_(chip, 1.2), np.asarray(scr, np.float32) / 255, G_(hand, 9), G_(grime, 5)
ragged = mid * .30 + sm * .45 + fine * .35          # contorno irregolare delle scaglie
worn_ = np.clip((big - .30) * 2.2, .35, 1)          # non tutti i bordi sono consumati allo stesso modo
bord = np.maximum(chip, edge * .9) * .60 * worn_
flake = np.clip((bord + ragged - .93) * 9, 0, 1) * paint
flake = np.maximum(flake, np.clip((sm * .55 + mid * .35 + fine * .15 + big * .20 - 1.0) * 10, 0, 1) * paint)     # scaglie isolate
primer = np.clip((bord + ragged - .86) * 9, 0, 1) * paint - flake                  # orlo di fondo attorno alla lamiera nuda
scr = scr * (.45 + .55 * (mid > .5)) * paint
fade = np.clip((hand * .38 + sm * .5 + fine * .35 - .84) * 4, 0, .60) * paint                                  # scritte mangiate vicino ai comandi
fade = np.maximum(fade, np.clip((sm * .5 + fine * .45 + big * .25 - .88) * 4, 0, .50) * paint); fade = np.maximum(fade, scr * .8)
stain = np.clip((big * .55 + mid * .45 - .60) * 4, 0, 1) * paint
dust = np.clip((.52 - big * .6 - mid * .25 + dirt * .5) * 1.6, 0, 1)
a = np.asarray(col, np.float32) / 255
a += (np.asarray(base, np.float32) / 255 - a) * fade[:, :, None]
a *= (1 + paint * ((big - 0.5) * 0.42 + (mid - 0.5) * 0.24 + (fine - 0.5) * 0.14))[:, :, None]
a *= (1 - paint * np.clip(0.55 * dirt + .38 * grime * (.4 + mid) + .20 * stain, 0, .75))[:, :, None]
a += (np.array((.30, .285, .25), np.float32) - a) * (dust * (.17 * paint + .015))[:, :, None]
a += (np.array((.30, .31, .27), np.float32) - a) * (primer * .55)[:, :, None]
a += (np.array((.36, .36, .35), np.float32) * (.75 + .5 * fine)[:, :, None] - a) * (flake * .95)[:, :, None]
a += (np.array((.40, .40, .39), np.float32) - a) * (scr * .85)[:, :, None]
rough = np.where(paint > 0.5, 0.63 + (mid - 0.5) * 0.20 + (big - .5) * .10 + dust * .10 - .24 * hand * (.5 + sm * .5) - .10 * stain, 0.42)
rough += (.38 - rough) * np.clip(flake + scr * .5, 0, 1)
met = np.clip(flake * .9 + np.clip(scr - .45, 0, 1) * .8, 0, 1)
for i, (r_, m_) in enumerate(d["swatch_rm"]):
    rough[H - 128:, i * 128:(i + 1) * 128] = r_; met[H - 128:, i * 128:(i + 1) * 128] = m_
occ = 1 - 0.5 * dirt - .18 * grime * paint
rm = np.stack([occ, rough, met], 2)
nm_ = hb + paint * (fine - 0.5) * 2.0 - flake * 5.0 - scr * 3.5
cut, jobs = H - d["split"], []                      # righe in alto = secondo atlante
for s_, nm in ((np.s_[cut:], ("ov10d_cpt_panel", "ov10d_cpt_roughmet", "ov10d_cpt_normal")), (np.s_[:cut], ("ov10d_cpt_panel2", "ov10d_cpt_panel2_roughmet", "ov10d_cpt_panel2_normal"))):
    jobs += [(Image.fromarray((a[s_].clip(0, 1) * 255).round().astype(np.uint8)), nm[0]), (Image.fromarray((rm[s_].clip(0, 1) * 255).round().astype(np.uint8)).reduce(2), nm[1]), (normal(nm_[s_], 0.085), nm[2])]
jobs += [(Image.fromarray(np.dstack([glw[s_]] * 4), "RGBA"), nm) for s_, nm in ((np.s_[cut:], "ov10d_cpt_panel_glow"), (np.s_[:cut], "ov10d_cpt_panel2_glow"))]      # stesso valore nei colori e nell'alfa
print("pannelli %.1fs" % (time.time() - t0), flush=True)

# --- lamiera verniciata della vasca: 1 m x 1 m ripetibile. File di rivetti, giunti, graffi, colature
N = 2048
big, mid, fine = [np.roll(noise(N, N, c), 0) for c in (310, 60, 2)]


def tile(x):
    """rende il disegno ripetibile sfumando i bordi con la copia traslata"""
    r = np.minimum(np.arange(N), N - 1 - np.arange(N)) / 200.0; w = np.clip(r, 0, 1); w = np.minimum.outer(w, w).astype(np.float32)
    return x * w + np.roll(x, (N // 2, N // 2), (0, 1)) * (1 - w)


big, mid = tile(big), tile(mid)
g = Image.new("L", (N, N), 128); q = ImageDraw.Draw(g)
for p in (0, 1024):                                  # sovrapposizioni di lamiera ogni mezzo metro
    q.rectangle([0, p, N, p + 60], fill=150); q.rectangle([p, 0, p + 60, N], fill=150)
rv = []
for p in (30, 1054):
    for t in range(32, N, 64):
        rv += [(t, p), (p, t)]
for x, y in rv:
    q.ellipse([x - 4, y - 4, x + 4, y + 4], fill=215)
scr = Image.new("L", (N, N), 0); q = ImageDraw.Draw(scr)
for _ in range(1500):
    x, y, an, L = rng.random() * N, rng.random() * N, rng.normal(0, 0.5) + (math.pi / 2 if rng.random() < 0.3 else 0), rng.random() ** 3 * 230 + 6
    q.line([x, y, x + L * math.cos(an), y + L * math.sin(an)], fill=int(40 + 200 * rng.random() ** 2), width=1 if rng.random() < .92 else 2)
hb = np.asarray(g.filter(ImageFilter.GaussianBlur(1.5)), np.float32); hs = np.asarray(g.filter(ImageFilter.GaussianBlur(9)), np.float32)
scr = np.asarray(scr, np.float32) / 255
dirt, edge = np.clip((hs - hb) / 22, 0, 1), np.clip((hb - hs) / 30, 0, 1)
chips = np.clip((mid * 0.45 + big * 0.35 + fine * 0.45 - 0.98) * 9, 0, 1) * 0.7 + edge * np.clip((mid - 0.55) * 5, 0, 1)
c = np.ones((N, N, 3), np.float32) * np.array((0.47, 0.49, 0.49), np.float32)     # grigio di vasca e console [colore letto dalle foto]
run = tile(np.asarray(Image.fromarray(noise(N, 64, 9), "F").resize((N, N), Image.BICUBIC), np.float32))      # colature verticali
grim = np.clip((big * .5 + mid * .3 + run * .35 - .62) * 2.6, 0, 1)
c *= (1 + (big - 0.5) * 0.18 + (mid - 0.5) * 0.10 + (fine - 0.5) * 0.07)[:, :, None]; c *= (1 - 0.55 * dirt)[:, :, None]
c += (np.array((.20, .185, .155), np.float32) - c) * (grim * .30)[:, :, None]                                  # sporco e grasso di mani e stivali
c += (np.array((0.66, 0.67, 0.66), np.float32) - c) * np.clip(scr * 0.6 + chips * 0.55, 0, 1)[:, :, None]
rm = np.stack([1 - 0.4 * dirt, 0.58 + (mid - 0.5) * 0.16 + (big - .5) * .10 - 0.12 * chips - .10 * grim, np.clip(scr * 0.5 + chips * 0.6, 0, 1)], 2)
jobs += [(Image.fromarray((c.clip(0, 1) * 255).round().astype(np.uint8)), "ov10d_cpt_tub"),
         (Image.fromarray((rm.clip(0, 1) * 255).round().astype(np.uint8)), "ov10d_cpt_tub_roughmet"),
         (normal(hb - scr * 12 - chips * 10 + (fine - 0.5) * 1.5, 0.05), "ov10d_cpt_tub_normal")]
with ThreadPoolExecutor(6) as ex:
    list(ex.map(lambda j: save(*j), jobs))
print("fatto %.1fs" % (time.time() - t0))
