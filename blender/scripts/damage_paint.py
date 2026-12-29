"""
Texture dei danni dell'OV-10, disegnate da zero (nessuna immagine altrui). Python normale, senza Blender:

    python -X utf8 blender/scripts/damage_paint.py        -> blender/textures/ov10d_dmg_*.png, poi tools/make_dds.py

Come le usa DCS (sorgenti degli shader di serie, Bazar/shaders/model/functions/damage_rgba_mask.hlsl e damage.hlsl):
  - argomento sotto 0.1 niente; da 0.1 fotogramma R della maschera, da 0.4 G, da 0.7 B, a 1.0 A;
  - il colore diventa lerp(vernice, ov10d_dmg_diff, maschera); sopra 0.85 il punto e' un foro vero (scartato), quindi le sfumature stanno sotto BLEND;
  - rugosita' verso il valore della maschera; metallo solo dove il colore del danno e' chiaro (media sopra 0.5): l'alluminio scoperto.

Le UV dei danni sono in metri (damage.py): la texture grande copre 4.096 m di lato, 1 mm a texel, quindi un foro da 7.62 mm e' largo 8 texel ovunque.
Zone, in metri dal basso: 0..2.75 generica, si ripete in orizzontale; 2.80..4.05 celle motore, sinistra lato esterno, destra lato interno, muso dell'elica verso +u.
Misure: calibro 7.62, 12.7 e 23 mm; foro di pallottola nella lamiera poco piu' largo del calibro. STIME: numero dei colpi per metro quadro, squarci della
carica da 23 mm (raggio 35..80 mm), dimensione delle schegge, larghezza dell'alluminio scoperto, estensione di bruciature e fuliggine, passo di ordinate e correnti.
"""
import os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).resolve().parent.parent / "textures"
N, T = 4096, 4.096                          # texel e metri di lato
G_TOP, E_LOW, E_TOP = 2.75, 2.80, 4.05      # confini delle zone
BLEND = 0.78                                # tetto delle sfumature: 0.85 e' la soglia del foro, il resto e' margine per la compressione
RNG = np.random.default_rng(1010)

PRIMER = np.array((0.33, 0.35, 0.23))       # cromato di zinco sporco
ALU = np.array((0.80, 0.81, 0.82))
SOOT = np.array((0.045, 0.040, 0.036))
CHAR = np.array((0.13, 0.105, 0.085))


def noise(n, sigma, seed):
    a = gaussian_filter(np.random.default_rng(seed).standard_normal((n, n)).astype(np.float32), sigma, mode="wrap")
    return a / a.std()


class Sheet:
    """riga 0 = v 0: si ribalta al salvataggio"""
    def __init__(self, n, size, wrap_v=None):
        self.n, self.k = n, n / size                          # texel al metro
        self.col = np.empty((n, n, 3), np.float32); self.col[:] = CHAR
        self.h = np.zeros((n, n), np.float32)                 # altezza in metri, per le normali
        self.m = np.zeros((4, n, n), np.float32)
        self.fine, self.mid, self.wide = noise(n, 1.6, 1), noise(n, 7, 2), noise(n, 45, 3)

    def patch(self, u, v, r):
        """indici (con ripetizione in u) e coordinate locali in metri di un quadrato di semilato r"""
        c, d = u * self.k, v * self.k
        x = np.arange(int(np.floor(c - r * self.k)), int(np.ceil(c + r * self.k)) + 1)
        y = np.arange(max(0, int(np.floor(d - r * self.k))), min(self.n, int(np.ceil(d + r * self.k)) + 1))
        ix = np.ix_(y, x % self.n)
        dx, dy = np.meshgrid((x + .5) / self.k - u, (y + .5) / self.k - v)
        return ix, dx.astype(np.float32), dy.astype(np.float32)

    def put(self, ix, alpha, color, level, gain=(1, 1, 1, 1), hole=None, h=None):
        """alpha 0..1 (scala su BLEND); hole = maschera vera dei fori; visibile dal fotogramma level in poi"""
        a = np.clip(alpha, 0, 1)
        w = a[..., None]
        self.col[ix] = self.col[ix] * (1 - w) + np.broadcast_to(color, a.shape + (3,)) * w
        if h is not None:
            self.h[ix] = self.h[ix] * (1 - a) + h * a
        for f in range(level, 4):
            q = self.m[f][ix]
            q = np.maximum(q, a * BLEND * gain[f])
            if hole is not None:
                q = np.where(hole, 1.0, q)
            self.m[f][ix] = q


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def ragged(th, rng, teeth, depth):
    """profilo irregolare in funzione dell'angolo: denti triangolari piu' qualche armonica, media circa 1"""
    r = np.ones_like(th)
    for k in range(2, 6):
        r += rng.uniform(-.09, .09) * np.cos(k * th + rng.uniform(0, 6.3))
    knots = np.sort(rng.uniform(-np.pi, np.pi, teeth))
    val = np.where(np.arange(teeth) % 2 == 0, rng.uniform(.1, 1, teeth), -rng.uniform(.1, 1, teeth)) * depth
    return r + np.interp(th, np.r_[knots[-1] - 2 * np.pi, knots, knots[0] + 2 * np.pi], np.r_[val[-1], val, val[0]])


def metal(s, ix, shade=1.0):
    return ALU * (shade * (1 + .035 * s.fine[ix] + .05 * s.mid[ix]))[..., None]


def bullet(s, u, v, r, level, rng, skew=None):
    """foro di pallottola: buco, labbro d'alluminio, vernice scheggiata attorno; skew allunga il foro dei colpi radenti"""
    e, a = (rng.uniform(1.0, 1.35), rng.uniform(0, np.pi)) if skew is None else skew
    ix, x, y = s.patch(u, v, r * 5 * e)
    p, q = (x * np.cos(a) + y * np.sin(a)) / e, -x * np.sin(a) + y * np.cos(a)
    d, th = np.hypot(p, q), np.arctan2(q, p)
    edge = r * ragged(th, rng, 9, .16)
    chip = r * rng.uniform(1.5, 2.1) * ragged(th, rng, 13, .26)            # vernice saltata, irregolare
    lip = smooth(chip, chip * .88, d)
    dirt = np.exp(-(d / (r * 2.6)) ** 2) * .55
    s.put(ix, dirt, SOOT * 2, level)
    s.put(ix, lip, metal(s, ix, .72 + .28 * smooth(edge, edge * 1.9, d)), level, hole=d < edge, h=-.9 * r * np.exp(-((d - edge) / (r * .8)).clip(0) ** 2))


def splinter(s, u, v, r, level, rng):
    """scheggia: foro a spigoli, da tondo a taglio"""
    e, a = rng.uniform(1.0, 3.2), rng.uniform(0, np.pi)
    ix, x, y = s.patch(u, v, r * 4 * e)
    p, q = (x * np.cos(a) + y * np.sin(a)) / e, -x * np.sin(a) + y * np.cos(a)
    d, th = np.hypot(p, q), np.arctan2(q, p)
    edge = r * ragged(th, rng, 5, .38)
    s.put(ix, np.exp(-(d / (r * 2.2)) ** 2) * .5, SOOT * 2, level)
    through = rng.random() < .85                                           # le altre intaccano soltanto
    s.put(ix, smooth(edge * 1.35 + .0016, edge * 1.15 + .0004, d), metal(s, ix, .92), level, hole=(d < edge) if through else None, h=-.8 * r * np.exp(-(d / (r * 1.4)) ** 2))


def burn(s, u, v, r, level, rng, strength=1.0, gain=(1, 1, 1, 1)):
    """vernice bruciata: nero al centro, bruno e sfrangiato al bordo"""
    e, a = rng.uniform(1.0, 1.6), rng.uniform(0, np.pi)
    ix, x, y = s.patch(u, v, r * 1.9 * e)
    p, q = (x * np.cos(a) + y * np.sin(a)) / e, -x * np.sin(a) + y * np.cos(a)
    d = np.hypot(p, q) / r + .10 * s.wide[ix] + .05 * s.mid[ix]
    al = smooth(1.25, .25, d) * strength * (1 + .10 * s.mid[ix])
    al *= smooth(1.85, 1.45, np.hypot(p, q) / r)
    s.put(ix, al, SOOT + (CHAR - SOOT) * smooth(.35, 1.1, d)[..., None], level, gain)


def shell(s, u, v, R, level, rng):
    """granata esplosiva da 23 mm: stella di petali piegati, alone nero, corona di schegge"""
    burn(s, u, v, R * rng.uniform(2.4, 3.2), level, rng, .85)
    ix, x, y = s.patch(u, v, R * 2.4)
    d, th = np.hypot(x, y), np.arctan2(y, x)
    petals = rng.integers(5, 9)
    wave = np.abs(((th / (2 * np.pi) * petals + rng.random()) % 1) * 2 - 1)     # 0 al centro del petalo, 1 fra due petali
    edge = R * ragged(th, rng, 11, .14) * (.62 + .50 * wave ** 1.6)
    out = R * 1.42 * ragged(th, rng, 17, .16)
    curl = smooth(out, edge, d)                                            # la lamiera si rialza verso il bordo del foro
    crease = 1 - .45 * np.exp(-((wave - 1) / .12) ** 2)
    s.put(ix, smooth(out, out * .90, d), metal(s, ix, 1) * (crease * (.45 + .55 * smooth(0, .7, 1 - curl)))[..., None], level, hole=d < edge, h=.35 * R * curl)
    for _ in range(int(rng.integers(8, 18))):
        q, w = R * rng.uniform(1.7, 5.0), rng.uniform(0, 2 * np.pi)
        splinter(s, u + q * np.cos(w), v + q * np.sin(w), rng.lognormal(np.log(.0035), .45), level, rng)


def gash(s, u, v, L, W, a, level, rng, ribs=(.30, .127)):
    """squarcio: bordo strappato e piegato, dentro restano ordinate (ogni ribs[0], lungo v) e correnti (ogni ribs[1], lungo u), in parte tranciati"""
    burn(s, u, v, max(L * .62, W) * 1.15, level, rng, .9)
    ix, x, y = s.patch(u, v, L * .95)
    p, q = (x * np.cos(a) + y * np.sin(a)) / (L / 2), (-x * np.sin(a) + y * np.cos(a)) / (W / 2)
    th = np.arctan2(q, p)
    d = (np.abs(p) ** 2.4 + np.abs(q) ** 2.4) ** (1 / 2.4) + .05 * s.mid[ix]
    edge = ragged(th, rng, 26, .13)
    wid = .5 * min(L, W)                                                   # metri per unita' di d, circa
    rim = edge + (.012 + .022 * np.abs(ragged(th, rng, 31, .8) - 1)) / wid
    curl = smooth(rim, edge, d)
    s.put(ix, smooth(rim, rim - .004 / wid, d), metal(s, ix, 1) * (.42 + .55 * smooth(0, .8, 1 - curl))[..., None], level, hole=d < edge, h=.016 * curl)
    U, V = u + x, v + y
    inside = d < edge - .004 / wid
    for coord, other, step, half in ((U, V, ribs[0], .013), (V, U, ribs[1], .008)):
        n = np.round(coord / step)
        off = np.abs(coord - n * step)
        keep = ((n * 7919 + np.round(other / .17) * 104729) % 11) > 2      # alcuni tratti mancano: tranciati
        bar = inside & (off < half + .0015 * s.mid[ix]) & keep
        sh = (.55 + .45 * smooth(half, half * .3, off)) * (1 + .06 * s.fine[ix])
        c = (PRIMER * .75 * (1 - smooth(half * .75, half * .9, off))[..., None] + ALU * .55 * smooth(half * .75, half * .9, off)[..., None]) * sh[..., None]
        w = bar[..., None]
        self_col = s.col[ix]
        s.col[ix] = np.where(w, c, self_col)
        s.h[ix] = np.where(bar, -.010 - .004 * smooth(half, 0, off), s.h[ix])
        for f in range(level, 4):
            s.m[f][ix] = np.where(bar, BLEND, s.m[f][ix])


def spread(rng, count, box, gap, taken, tries=4000):
    """punti nella zona box = (u0, u1, v0, v1) lontani almeno gap + raggio da quelli presi"""
    out = []
    for _ in range(tries):
        if len(out) == count: break
        u, v = rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3])
        if all((min(abs(u - a), T - abs(u - a))) ** 2 + (v - b) ** 2 > (gap + r) ** 2 for a, b, r in taken):
            taken.append((u, v, gap)); out.append((u, v))
    return out


def general(s, rng):
    taken = []
    box = (0, T, .22, G_TOP - .22)
    big = [(u, v, rng.uniform(.55, .85), rng.uniform(.24, .36), rng.uniform(-.5, .5)) for u, v in spread(rng, 5, (0, T, .4, G_TOP - .4), .34, taken)]
    mid = [(u, v, rng.uniform(.28, .46), rng.uniform(.13, .22), rng.uniform(-.8, .8)) for u, v in spread(rng, 9, box, .20, taken)]
    he2 = spread(rng, 6, box, .12, taken)
    he1 = spread(rng, 9, box, .11, taken)
    for _ in range(9):                                                     # bruciature estese dell'ultimo stadio, sotto a tutto
        burn(s, rng.uniform(0, T), rng.uniform(.3, G_TOP - .3), rng.uniform(.25, .45), 3, rng, .85)
    for g in big: gash(s, *g, 3, rng)
    for g in mid: gash(s, *g, 2, rng)
    for u, v in he2: shell(s, u, v, rng.uniform(.045, .08), 2, rng)
    for u, v in he1: shell(s, u, v, rng.uniform(.035, .06), 1, rng)
    for level, n in ((1, 6), (2, 5), (3, 5)):                              # sventagliate di schegge
        for u, v in spread(rng, n, box, .10, taken):
            for _k in range(int(rng.integers(9, 20))):
                splinter(s, u + rng.normal(0, .11), min(max(v + rng.normal(0, .11), .02), G_TOP - .02), rng.lognormal(np.log(.0048), .5), level, rng)
    for level, n in ((0, 30), (1, 12), (2, 8), (3, 8)):                    # raffiche: colpi allineati, stesso calibro e stessa obliquita'
        for u, v in spread(rng, n, (0, T, .06, G_TOP - .06), .055, taken):
            r = rng.choice((.0042, .0070), p=(.55, .45))
            a, step, skew = rng.uniform(0, np.pi), rng.uniform(.12, .30), (rng.uniform(1, 2.0), rng.uniform(0, np.pi))
            for k in range(int(rng.integers(1, 5))):
                x, y = u + k * step * np.cos(a) + rng.normal(0, .015), v + k * step * np.sin(a) + rng.normal(0, .015)
                if .02 < y < G_TOP - .02 and (k == 0 or all((x - p) ** 2 + (y - q) ** 2 > .06 ** 2 for p, q, _r in taken if (p, q) != (u, v))):
                    bullet(s, x, y, r, level, rng, skew)


def engine(s, rng):
    """le due meta' della gondola: colpi, poi vernice cotta e fuliggine tirata indietro dal vento (verso -u)"""
    k = s.k
    for u0 in (0.0, 2.05):
        w, lo, hi = 2.04, E_LOW, E_TOP
        x0, x1, y0, y1 = int(u0 * k), int((u0 + w) * k), int((lo - .03) * k), int((hi + .03) * k)
        ix = np.ix_(np.arange(y0, y1), np.arange(x0, x1))
        x, y = np.meshgrid((np.arange(x1 - x0) + .5) / k, (np.arange(y1 - y0) + .5) / k - .03)
        flow = gaussian_filter(np.random.default_rng(int(u0 * 10) + 5).standard_normal(x.shape).astype(np.float32), (9, 170), mode="wrap")
        flow /= flow.std()                                                 # strisce lungo il vento
        aft = 1 - x / w
        body = smooth(.05, .55, aft + .10 * s.wide[ix] + .10 * flow)
        ring = np.exp(-((x - 1.45) / .05) ** 2) * .5                       # giunto dei portelli del motore, da dove esce il fumo
        soot = np.clip(.30 + .55 * body + .20 * flow + .12 * s.wide[ix] + ring, 0, 1)
        tone = SOOT + (CHAR - SOOT) * smooth(.75, .35, soot)[..., None]
        s.put(ix, soot, tone, 0, (.28, .55, .90, 1.0))
        taken = []
        inner = (u0 + .25, u0 + w - .80, lo + .20, hi - .20)      # squarci fino a x = 0.65: davanti (ogiva da x = 1.09) la rottura sarebbe dell'elica, che qui non si rompe
        g3 = spread(rng, 1, inner, .32, taken); g2 = spread(rng, 2, inner, .20, taken); h1 = spread(rng, 3, inner, .10, taken)
        for pts, level, r in ((h1, 1, .13), (g2, 2, .24), (g3, 3, .40)):       # il colore e' uno per tutti i fotogrammi: dove si aprira' un foro la fuliggine dei fotogrammi prima si dirada, altrimenti se ne vedrebbe gia' il contorno
            for u, v in pts:
                jx, a, b = s.patch(u, v, r * 1.6)
                clean = 1 - smooth(1.55, .95, np.hypot(a, b) / r + .05 * s.mid[jx])
                for f in range(level): s.m[f][jx] *= clean
        for u, v in g3: gash(s, u, v, .62, .30, rng.uniform(-.3, .3), 3, rng, (.24, .127))
        for u, v in g2: gash(s, u, v, .34, .17, rng.uniform(-.4, .4), 2, rng, (.24, .127))
        for u, v in h1: shell(s, u, v, rng.uniform(.035, .055), 1, rng)
        for level, n in ((0, 5), (1, 6), (2, 6), (3, 6)):
            for u, v in spread(rng, n, (u0 + .06, u0 + w - .06, lo + .05, hi - .05), .05, taken):
                bullet(s, u, v, rng.choice((.0042, .0070)), level, rng)


def relief(h, k, soften=.7):
    """normali DirectX (verde verso il basso) da un'altezza in metri con la riga 0 in basso, come surface_maps in texture_paint.py"""
    h = gaussian_filter(h, soften, mode="wrap")
    du = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * k
    dv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * k
    lim = np.maximum(np.hypot(du, dv) / 1.2, 1)                            # pendenza massima 50 gradi
    du, dv = -du / lim, -dv / lim
    inv = 1 / np.sqrt(du * du + dv * dv + 1)
    return np.stack([du * inv, -dv * inv, inv], 2) * .5 + .5


def save(name, a):
    a = np.rint(np.clip(a[::-1], 0, 1) * 255).astype(np.uint8)
    Image.fromarray(a, "RGBA" if a.shape[2] == 4 else "RGB").save(OUT / f"{name}.png", compress_level=4)
    print("SALVATA", name, a.shape)


def half(a):
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def interior():
    """interno della cella visto dai fori: 0.8 m di lato, si ripete. Scuro di suo: dentro non arriva luce. Passo di ordinate 0.40 m e correnti 0.133 m STIMA"""
    n, size = 1024, .8
    k = n / size
    u, v = np.meshgrid((np.arange(n) + .5) / k, (np.arange(n) + .5) / k)
    fr, st = np.abs((u + .2) % .4 - .2), np.abs((v + .0667) % .1333 - .0667)
    col = PRIMER * (.36 + .05 * noise(n, 30, 21) + .03 * noise(n, 3, 22))[..., None]
    col = col * (1 - .60 * np.exp(-(fr / .045) ** 2) - .40 * np.exp(-(st / .028) ** 2)).clip(.12)[..., None]          # ombra ai piedi
    bar = PRIMER * (.80 + .05 * noise(n, 3, 23))[..., None]
    col = np.where((st < .009)[..., None], bar * (.75 + .25 * (st < .004))[..., None], col)
    col = np.where((fr < .016)[..., None], bar * (1.0 - .35 * (np.abs(fr - .010) < .0025))[..., None], col)
    riv = np.hypot((u + .0125) % .025 - .0125, st) < .0022
    col = np.where(riv[..., None], col * .55, col)
    save("ov10d_dmg_in_diff", col)
    save("ov10d_dmg_in_roughmet", np.ones((16, 16, 3)) * (.8, .85, 0))


def structure():
    """struttura del troncone, striscia 2048 x 512 (2.4 m di lunghezza): sopra la centina coi fori d'alleggerimento, sotto lamiera strappata e anima dei longheroni"""
    w, h = 2048, 512
    k = w / 2.4
    x, y = np.meshgrid((np.arange(w) + .5) / k, (np.arange(h) + .5) / k)
    n1, n2 = noise(w, 2, 31)[:h], noise(w, 14, 32)[:h]
    met = np.zeros((h, w), np.float32)
    col = PRIMER * (.85 + .05 * n1 + .10 * n2)[..., None]
    top = y > .30                                                          # centina: 0.30..0.60 m, v = 0 in basso
    yy = y - .45
    for c in np.arange(.22, 2.3, .27):                                     # fori d'alleggerimento flangiati, passo 0.27 m STIMA
        d = np.hypot(x - c, yy) / .052
        col = np.where((top & (d < 1))[..., None], np.array((.012, .012, .010)), col)
        col = np.where((top & (d >= 1) & (d < 1.22))[..., None], PRIMER * 1.25, col)
        col = np.where((top & (d >= 1.22) & (d < 1.5))[..., None], col * .70, col)
    for c in np.arange(.085, 2.4, .27):
        q = top & (np.abs(x - c) < .006)
        col = np.where(q[..., None], PRIMER * 1.2, col)
    col = np.where(top[..., None], col * (1 - .45 * smooth(.06, .15, np.abs(yy)))[..., None], col)
    skin = y < .15                                                         # lamiera strappata: interno verniciato di fondo, graffi e bordo lucido
    scr = gaussian_filter(np.random.default_rng(33).standard_normal((h, w)).astype(np.float32), (7, .7)); scr /= scr.std()
    a = smooth(.6, 1.6, scr + .6 * n2)[..., None]
    col = np.where(skin[..., None], PRIMER * (.8 + .08 * n1)[..., None] * (1 - a) + ALU * (.9 + .05 * n1)[..., None] * a, col)
    met = np.where(skin, a[..., 0], met)
    spar = (y >= .15) & (y <= .30)                                         # longherone: alluminio col fondo consumato, rivetti
    a = smooth(-.2, 1.2, n2 + .5 * scr)[..., None]
    col = np.where(spar[..., None], ALU * (.62 + .05 * n1)[..., None] * a + PRIMER * 1.1 * (1 - a), col)
    met = np.where(spar, a[..., 0], met)
    for c in (.165, .285):
        q = spar & (np.hypot((x + .015) % .03 - .015, y - c) < .0032)
        col = np.where(q[..., None], col * .5, col)
    save("ov10d_dmg_rib_diff", col)
    save("ov10d_dmg_rib_roughmet", np.stack([np.where(top, .75, .9), .55 + .06 * n1, met * .9], 2))


def glass():
    """plexiglas: foro tondo con corona di crepe bianche, poi lastre mancanti. 0.819 m di lato, 1024 texel; l'alfa e' l'opacita' del vetro rotto"""
    rng = np.random.default_rng(77)
    n, size = 1024, .8192
    k = n / size
    s = Sheet(n, size)
    a = np.zeros((n, n), np.float32)
    s.col[:] = (.80, .84, .84)

    def crack(u, v, r, reach, level, spokes, rings):
        ix, x, y = s.patch(u, v, reach)
        d, th = np.hypot(x, y), np.arctan2(y, x)
        edge = r * ragged(th, rng, 7, .18)
        web = np.zeros_like(d)
        for _ in range(spokes):                                            # crepe radiali, spezzate
            t0, ln, w1, ph = rng.uniform(-np.pi, np.pi), reach * rng.uniform(.35, .95), rng.uniform(.02, .10), rng.uniform(0, 6)
            off = (th - t0 - w1 * np.sin(d * 60 + ph) + np.pi) % (2 * np.pi) - np.pi
            web = np.maximum(web, smooth(.0013, .0004, np.abs(off) * d) * (d < ln))
        for _ in range(rings):
            q, t0, span = reach * rng.uniform(.12, .55), rng.uniform(-np.pi, np.pi), rng.uniform(.5, 1.6)
            web = np.maximum(web, smooth(.0012, .0003, np.abs(d - q * (1 + .06 * np.cos(5 * th)))) * (np.abs((th - t0 + np.pi) % (2 * np.pi) - np.pi) < span))
        frost = smooth(r * 3.2, r * 1.1, d + .002 * s.mid[ix])
        al = np.clip(np.maximum(web, .85 * frost), 0, 1)
        a[ix] = np.maximum(a[ix], al)
        s.h[ix] += -.0015 * frost - .0006 * web
        for f in range(level, 4):
            s.m[f][ix] = np.where(d < edge, 1, np.maximum(s.m[f][ix], al * BLEND))
    taken = []
    box = (0, size, .05, size - .05)
    def pick(cnt, gap):
        out = []
        for _ in range(4000):
            if len(out) == cnt: break
            u, v = rng.uniform(0, size), rng.uniform(0, size)
            if all(min(abs(u - p), size - abs(u - p)) ** 2 + min(abs(v - q), size - abs(v - q)) ** 2 > (gap + r) ** 2 for p, q, r in taken):
                taken.append((u, v, gap)); out.append((u, v))
        return out
    # la zona si ripete anche in v: i pezzi grandi stanno lontani dal bordo
    pane3 = [(.27, .52)]; taken += [(.27, .52, .20)]
    pane2 = [(.63, .30)]; taken += [(.63, .30, .13)]
    for u, v in pick(3, .07): crack(u, min(max(v, .1), size - .1), .0048, .10, 0, 9, 3)
    for u, v in pick(4, .06): crack(u, min(max(v, .1), size - .1), rng.choice((.0048, .0075)), .12, 1, 12, 4)
    for u, v in pick(3, .05): crack(u, min(max(v, .1), size - .1), .0075, .13, 2, 14, 5)
    for (u, v), R, level in ((pane2[0], .10, 2), (pane3[0], .17, 3)):
        crack(u, v, .004, R * 1.7, level, 26, 0)
        ix, x, y = s.patch(u, v, R * 1.7)
        d, th = np.hypot(x, y), np.arctan2(y, x)
        edge = R * ragged(th, rng, 15, .30)                                # vuoto a punte
        al = smooth(edge + .010, edge + .002, d) * .9
        a[ix] = np.maximum(a[ix], al)
        for f in range(level, 4):
            s.m[f][ix] = np.where(d < edge, 1, np.maximum(s.m[f][ix], al * BLEND))
    save("ov10d_dmg_glass_diff", np.concatenate([s.col * (1 + .03 * s.fine)[..., None], a[..., None]], 2))
    save("ov10d_dmg_glass_mask", np.moveaxis(s.m, 0, 2))
    save("ov10d_dmg_glass_normal", relief(s.h, k))


def main():
    s = Sheet(N, T)
    general(s, RNG)
    engine(s, RNG)
    save("ov10d_dmg_diff", s.col)
    save("ov10d_dmg_mask", np.moveaxis(s.m, 0, 2))
    save("ov10d_dmg_normal", half(relief(s.h, s.k)))                       # meta' lato: 2 mm a texel bastano per i bordi piegati
    k = int(G_TOP * s.k)
    for f in range(4):
        z = s.m[f][:k]
        e = s.m[f][int(E_LOW * s.k):int(E_TOP * s.k)]
        print("fotogramma %d: zona generica fori %.2f%% danno %.1f%%, motore fori %.2f%% danno %.1f%%" % (
            f, (z > .85).mean() * 100, (z > .2).mean() * 100, (e > .85).mean() * 100, (e > .2).mean() * 100))
    interior(); structure(); glass()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    main()
