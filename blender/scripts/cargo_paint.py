"""
Dipinge gli atlanti del vano di carico (cargo_bay.py): colore, ruvidita'/metallo con l'occlusione cotta, normali DirectX.
Ogni texel conosce il suo punto sul modello, la sua materia e le sue coordinate in metri: trame, chiodi, graffi e scritte sono in scala vera. Niente foto.
Tinte: ambra #B17E53 e verde-giallo cromato dalla scheda (campioni dalle foto). La base proposta la' era #A8A03A: accanto alla foto F1 viene troppo limone, qui #9A993B [STIMA].
Tutte le altre sono STIME. Le gemme dei segnali sono spente: vetro scuro, non colore pieno.
"""
import os
import numpy as np
from math import ceil, floor as fl
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
from cargo_mesh import STRAND

KINDS = ["chrom", "frame", "ceil", "floor", "angle", "steel", "beam", "panel", "black", "blackbox", "greybox", "grey", "green", "amber", "wire", "blue", "red", "lens", "canvas", "web", "ivory", "tape",
         "rubber", "cable", "webyellow", "redcap", "amberlens", "greenlens", "bungee", "alu"]
hexa = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))
#        colore, ruvidita', metallo, sotto (metallo nudo o fondo che affiora), usura degli spigoli, sporco
# metallo mai pieno: in un vano buio un metallo puro riflette solo il buio e diventa nero [STIMA]
LOOK = {"chrom": (hexa("9A993B"), .56, 0, (.60, .59, .55), .55, 1.0), "frame": (hexa("9A993B"), .52, 0, (.62, .61, .57), 1.0, 1.0), "ceil": ((.520, .515, .215), .60, 0, (.58, .57, .52), .35, .8),
        "floor": ((.585, .585, .565), .34, .45, (.72, .72, .70), .8, .8), "angle": ((.285, .310, .250), .55, 0, (.60, .60, .57), 1.0, 1.0), "steel": ((.520, .512, .495), .38, .60, (.70, .69, .67), .3, .6),
        "beam": ((.760, .700, .400), .50, 0, (.60, .59, .55), .9, .9), "panel": ((.060, .061, .064), .55, 0, (.45, .45, .44), .5, .3), "black": ((.050, .050, .052), .45, 0, (.40, .40, .39), .3, .3),
        "blackbox": ((.070, .072, .076), .62, 0, (.52, .52, .50), .7, .5), "greybox": ((.330, .352, .362), .52, 0, (.58, .58, .56), .7, .7), "grey": ((.400, .415, .410), .50, 0, (.60, .60, .58), .6, .7),
        "green": ((.120, .330, .165), .36, 0, (.60, .60, .57), .5, .7), "amber": (hexa("B17E53"), .42, 0, (.78, .62, .42), .25, .7), "wire": ((.690, .665, .570), .62, 0, (.55, .52, .44), 0, .8),
        "blue": ((.070, .160, .470), .32, .7, (.60, .60, .60), .5, .4), "red": ((.560, .055, .040), .40, 0, (.60, .59, .56), .7, .6), "lens": ((.840, .830, .765), .16, 0, (.8, .8, .75), 0, .3),
        "canvas": ((.330, .325, .215), .88, 0, (.45, .44, .32), .4, .8), "web": ((.255, .265, .150), .82, 0, (.40, .40, .27), .5, .8), "ivory": ((.700, .690, .560), .52, 0, (.80, .79, .69), .5, 1.0),
        "tape": ((.225, .270, .185), .60, 0, (.40, .43, .34), .5, .8), "rubber": ((.075, .075, .075), .72, 0, (.2, .2, .2), .2, .5), "cable": ((.480, .475, .460), .42, .60, (.6, .6, .6), 0, .5),
        "webyellow": ((.690, .520, .110), .80, 0, (.75, .65, .35), .3, .7), "redcap": ((.560, .075, .055), .45, 0, (.7, .3, .25), .3, .5), "amberlens": ((.330, .120, .012), .14, 0, (.8, .5, .1), 0, .1),
        "greenlens": ((.016, .150, .048), .14, 0, (.2, .6, .3), 0, .1), "bungee": ((.420, .400, .330), .85, 0, (.5, .48, .4), 0, .7), "alu": ((.640, .640, .620), .44, .15, (.74, .74, .72), .3, .5)}

# caratteri a tratti su griglia 4 x 6, come le incisioni delle targhette
FONT = {k: [[tuple(map(int, q)) for q in s.split()] for s in v.split("|")] for k, v in {
    "A": "00 04 16 36 44 40|02 42", "B": "00 06 36 45 44 33 03|33 42 41 30 00", "C": "45 36 16 05 01 10 30 41", "D": "00 06 26 44 42 20 00", "E": "46 06 00 40|03 33", "F": "46 06 00|03 33",
    "G": "45 36 16 05 01 10 30 41 43 23", "H": "00 06|40 46|03 43", "I": "20 26|10 30|16 36", "J": "46 41 30 10 01", "K": "00 06|46 02|13 40", "L": "06 00 40", "M": "00 06 23 46 40", "N": "00 06 40 46",
    "O": "10 01 05 16 36 45 41 30 10", "P": "00 06 36 45 44 33 03", "Q": "10 01 05 16 36 45 41 30 10|22 40", "R": "00 06 36 45 44 33 03|23 40", "S": "45 36 16 05 04 13 33 42 41 30 10 01", "T": "20 26|06 46",
    "U": "06 01 10 30 41 46", "V": "06 20 46", "W": "06 10 23 30 46", "X": "00 46|06 40", "Y": "06 23 46|23 20", "Z": "06 46 00 40", "0": "10 01 05 16 36 45 41 30 10|01 45", "1": "15 26 20|10 30",
    "2": "05 16 36 45 44 00 40", "3": "05 16 36 45 44 33 42 41 30 10 01|33 13", "4": "30 36 02 42", "5": "46 06 03 33 42 41 30 10 01", "6": "36 16 05 01 10 30 41 42 33 03", "7": "06 46 20",
    "8": "13 04 05 16 36 45 44 33 13 02 01 10 30 41 42 33", "9": "10 30 41 45 36 16 05 04 13 43", "-": "13 33", ".": "20 21", "/": "00 46", "&": "40 05 16 26 25 02 01 10 20 42", " ": "", "+": "13 33|22 24"}.items()}
STEP = .72                                            # avanzamento di un carattere, in altezze


def noise(P, scale, seed=0, octaves=3):
    """rumore a valori nello spazio, media 0 e ampiezza circa 1"""
    out, amp, tot = np.zeros(len(P), np.float32), 1.0, 0.0
    rng = np.random.default_rng(seed)
    table = rng.random(1 << 16).astype(np.float32) * 2 - 1
    for o in range(octaves):
        q = P / scale * 2 ** o + 37.7 * o
        i = np.floor(q).astype(np.int64)
        f = (q - i).astype(np.float32); f = f * f * (3 - 2 * f)
        h = lambda a, b, c: table[((i[:, 0] + a) * 73856093 ^ (i[:, 1] + b) * 19349663 ^ (i[:, 2] + c) * 83492791) & 0xFFFF]
        x = lambda b, c: h(0, b, c) * (1 - f[:, 0]) + h(1, b, c) * f[:, 0]
        y = lambda c: x(0, c) * (1 - f[:, 1]) + x(1, c) * f[:, 1]
        out += amp * (y(0) * (1 - f[:, 2]) + y(1) * f[:, 2])
        tot += amp * amp; amp *= .55
    return out / tot ** .5 * 1.6


class Atlas:
    def __init__(self, G, uvs, N):
        self.G, self.N, self.uvs = G, N, uvs
        self.keys = [k for k in uvs]
        self.raster()

    def raster(self):
        G, N = self.G, self.N
        self.pos = np.zeros((N, N, 3), np.float32); self.nrm = np.zeros((N, N, 3), np.float32); self.loc = np.zeros((N, N, 2), np.float32)
        self.chart = np.full((N, N), -1, np.int32); self.kind = np.full((N, N), 255, np.uint8); self.ppm = np.ones((N, N), np.float32)
        self.edge = np.full((N, N), 9.0, np.float32); self.cave = np.full((N, N), 9.0, np.float32)
        best = np.full((N, N), -1e9, np.float32)
        # spigoli: angolo fra le due facce che dividono un lato (punti coincidenti contano come uno)
        weld, wid = {}, []
        for v in G.v:
            wid.append(weld.setdefault((round(v.x * 5000), round(v.y * 5000), round(v.z * 5000)), len(weld)))
        fn, side = {}, {}
        for k in self.keys:
            idx = G.f[k][0]
            c = sum((G.v[i] for i in idx), Vector()) / len(idx)
            n = sum(((G.v[idx[i - 1]] - c).cross(G.v[idx[i]] - c) for i in range(len(idx))), Vector())
            fn[k] = (n.normalized() if n.length > 1e-14 else Vector((0, 0, 1)), c)
            for i in range(len(idx)):
                a, b = wid[idx[i - 1]], wid[idx[i]]
                side.setdefault((min(a, b), max(a, b)), []).append(k)
        kid = {n: i for i, n in enumerate(KINDS)}
        self.tri_uv, tv, tf = [], [], []
        self.faces = fn
        for k in self.keys:
            idx, luv, knd, ch, dn, *_ = G.f[k]
            uv = self.uvs[k]
            n, c = fn[k]
            m = len(idx)
            flag = []
            for i in range(m):                        # lato i: dal vertice i-1 al vertice i
                a, b = wid[idx[i - 1]], wid[idx[i]]
                ks = side[min(a, b), max(a, b)]
                o = next((q for q in ks if q != k), None)
                if o is None: flag.append(1); continue
                n2, c2 = fn[o]
                flag.append(0 if n.dot(n2) > .80 else (1 if (c2 - c).dot(n) < 0 else 2))
            V = np.array([G.v[i] for i in idx], np.float32); T = np.array(uv, np.float64) * N; Lc = np.array(luv, np.float32)
            for t in range(1, m - 1):
                q = (0, t, t + 1)
                A, B, C = T[q[0]], T[q[1]], T[q[2]]
                det = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
                if abs(det) < 1e-9: continue
                x0, x1 = max(int(fl(min(A[0], B[0], C[0]) - 1.2)), 0), min(int(ceil(max(A[0], B[0], C[0]) + 1.2)), N - 1)
                y0, y1 = max(int(fl(min(A[1], B[1], C[1]) - 1.2)), 0), min(int(ceil(max(A[1], B[1], C[1]) + 1.2)), N - 1)
                X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
                w1 = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / det
                w2 = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / det
                w0 = 1 - w1 - w2
                hs = [abs(det) / max(np.hypot(*(P2 - P1)), 1e-6) for P1, P2 in ((B, C), (C, A), (A, B))]             # altezze in pixel
                d = np.minimum(np.minimum(w0 * hs[0], w1 * hs[1]), w2 * hs[2])                                      # distanza dal bordo in pixel, negativa fuori
                sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
                on = (d > -1.1) & (np.minimum(d, 0) > best[sl]) | (d >= 0)
                if not on.any(): continue
                best[sl] = np.where(on, np.minimum(d, 0), best[sl])
                W = np.stack([w0, w1, w2], -1)[on].astype(np.float32)
                area3 = np.linalg.norm(np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]))
                ppm = (abs(det) / max(area3, 1e-12)) ** .5
                self.pos[sl][on] = W @ V[list(q)]; self.loc[sl][on] = W @ Lc[list(q)]
                self.nrm[sl][on] = n; self.chart[sl][on] = ch; self.kind[sl][on] = kid[knd]; self.ppm[sl][on] = ppm
                # distanza in metri dagli spigoli vivi della faccia (tutti, non solo del triangolo)
                e, r = np.full(int(on.sum()), 9.0, np.float32), np.full(int(on.sum()), 9.0, np.float32)
                XY = np.stack([X[on], Y[on]], -1)
                for i in range(m):
                    if not flag[i]: continue
                    a, b = T[i - 1], T[i]
                    ab = b - a
                    s = np.clip(((XY - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
                    dd = (np.hypot(*(XY - a - s[:, None] * ab).T) / ppm).astype(np.float32)
                    if flag[i] == 1: e = np.minimum(e, dd)
                    else: r = np.minimum(r, dd)
                self.edge[sl][on] = e; self.cave[sl][on] = r
                tv += [V[q[0]], V[q[1]], V[q[2]]]; tf.append((len(tv) - 3, len(tv) - 2, len(tv) - 1)); self.tri_uv.append((A, B, C, ppm, ch, V[list(q)], n))
        self.tree = BVHTree.FromPolygons([Vector(v) for v in tv], tf)
        self.on = self.chart >= 0
        print("ATLANTE %d: coperto %.3f, texel al metro (mediana) %.0f" % (N, self.on.mean(), np.median(self.ppm[self.on])))

    def find(self, p, n):
        """texel di un punto della superficie: (x, y, indice del triangolo)"""
        r = self.tree.find_nearest(p + n * .0006)
        for q in ([r] if r[0] is not None and self.tri_uv[r[2]][6].dot(n) > .5 else self.tree.find_nearest_range(p, .004)):
            if q[0] is None or self.tri_uv[q[2]][6].dot(n) < .5: continue
            A, B, C, ppm, ch, V, _ = self.tri_uv[q[2]]
            v0, v1, v2 = V[1] - V[0], V[2] - V[0], np.array(q[0], np.float32) - V[0]
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            den = d00 * d11 - d01 * d01
            if abs(den) < 1e-18: continue
            b, c = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
            return A * (1 - b - c) + B * b + C * c, ppm, ch
        return None

    def smooth_map(self, a, it=1):
        """media coi vicini dello stesso atlante, per l'occlusione"""
        w = self.on.astype(np.float32)
        for _ in range(it):
            s, k = a * w, w.copy()
            for ax in (0, 1):
                s = s + np.roll(s, 1, ax) + np.roll(s, -1, ax); k = k + np.roll(k, 1, ax) + np.roll(k, -1, ax)
            a = np.where(self.on, s / np.maximum(k, 1e-6), a)
        return a


def stroke_mask(a, b, string, x, y, h, anchor, px):
    """copertura 0-1 di una scritta nei punti (a, b), in metri"""
    adv = STEP * h
    n = len(string)
    x0 = x - (n * adv - (STEP - .6) * h) / 2 if anchor == 0 else x
    out = np.zeros(len(a), np.float32)
    half = max(h * .065, px * .42)
    for i, c in enumerate(string):
        ox = x0 + i * adv
        sel = np.nonzero((a > ox - h * .15) & (a < ox + h * .75) & (np.abs(b - y) < h * .65))[0]
        if not len(sel): continue
        pa, pb = a[sel], b[sel]
        d = np.full(len(sel), 9.0, np.float32)
        for st in FONT.get(c, FONT["-"]):
            for (x1, y1), (x2, y2) in zip(st, st[1:]):
                ax, ay, bx, by = ox + x1 * h * .15, y + (y1 / 6 - .5) * h, ox + x2 * h * .15, y + (y2 / 6 - .5) * h
                ux, uy = bx - ax, by - ay
                t = np.clip(((pa - ax) * ux + (pb - ay) * uy) / max(ux * ux + uy * uy, 1e-12), 0, 1)
                d = np.minimum(d, np.hypot(pa - ax - t * ux, pb - ay - t * uy))
        out[sel] = np.maximum(out[sel], np.clip((half - d) / px + .5, 0, 1))
    return out


def paint(G, uvs, stem, N, folder, ao=None, light=1.0):
    """scrive <stem>_diff/_roughmet/_normal.png; ao = occlusione cotta (N x N) o None"""
    T = Atlas(G, uvs, N)
    on = T.on
    ys, xs = np.nonzero(on)
    P, Q, Kd, Ed, Cv, Nm, Px, ch = T.pos[on], T.loc[on], T.kind[on], T.edge[on], T.cave[on], T.nrm[on], 1 / T.ppm[on], T.chart[on]
    n = len(P)
    col, rough, metal, H = np.zeros((n, 3), np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32)
    big, mid, fine = noise(P, .35, 1, 4), noise(P, .045, 2, 3), noise(P, .006, 3, 2)
    occ = np.ones(n, np.float32) if ao is None else ao[on]
    s, h = 5.0 - P[:, 0], P[:, 2] + 1.9
    dflo = h - (1.235 - .0524 * (6.62 - s))           # quota sul pavimento
    for ki, name in enumerate(KINDS):
        m = np.nonzero(Kd == ki)[0]
        if not len(m): continue
        base, ro, me, under, wear, dirt = LOOK[name]
        c = np.tile(np.array(base, np.float32), (len(m), 1))
        q, p, bg, md, fn = Q[m], P[m], big[m], mid[m], fine[m]
        r, mt, ht = np.full(len(m), ro, np.float32), np.full(len(m), float(me), np.float32), np.zeros(len(m), np.float32)
        c *= (1 + .045 * bg + .030 * md + .018 * fn)[:, None]
        r += .05 * md + .03 * fn
        if name in ("chrom", "frame", "ceil", "beam"):                         # vernice cromata: tinta che vira qua e la', colature
            c *= 1 + np.outer(bg, np.array((.00, -.012, -.10), np.float32))
            dust = (.17 + .07 * np.clip(bg + md, -1, 1))[:, None]              # velo di polvere: spegne il giallo come nelle foto
            c = c * (1 - dust) + np.array((.55, .54, .42), np.float32) * dust
            run = noise(p * np.array((1, 1, .12), np.float32), .018, 7, 2)
            c *= (1 - .06 * np.clip(run - .5, 0, 1))[:, None]
        if name == "floor":                                                     # graffi lungo il vano e di traverso, strisciate, impronte opache
            g1 = noise(np.stack([p[:, 0] * .02, p[:, 1], p[:, 2]], 1), .0016, 11, 2); g2 = noise(np.stack([p[:, 0] + p[:, 1] * .35, p[:, 1] * .03, p[:, 2]], 1), .0022, 12, 2)
            w = np.clip((g1 - .55) * 1.6, 0, 1) * np.clip(.5 + .6 * bg + .4 * md, 0, 1) + .7 * np.clip((g2 - .95) * 1.8, 0, 1) * np.clip(.4 + md, 0, 1)
            c = c * (1 + .30 * w)[:, None]; r += .05 * md + .07 * bg - .10 * w; ht -= .00006 * w       # niente chiazze nette: sembrerebbero mimetica
            c *= (1 - .07 * np.clip(bg + .2, 0, 1))[:, None]
        elif name in ("steel", "cable", "blue"):
            g1 = noise(p, .003, 13, 2)
            c *= (1 + .08 * g1)[:, None]; r += .08 * g1
            if name == "cable": ht += .0004 * np.sin((q[:, 1] * 900 + q[:, 0] * 700)); c *= (1 + .18 * np.sin(q[:, 1] * 900 + q[:, 0] * 700))[:, None]
        elif name == "alu":                                                     # lamiera chiara satinata
            g1 = noise(p * np.array((1, 1, .04), np.float32), .0030, 19, 2)
            c *= (1 + .035 * g1)[:, None]; r += .05 * g1
        elif name in ("blackbox", "greybox"):                                   # vernice raggrinzita
            g1 = noise(p, .0022, 14, 2)
            ht += .00010 * g1; c *= (1 + .10 * g1)[:, None]
        elif name == "amber":                                                   # tessuto di vetro sotto la resina, colature, zone piu' scure
            u, v = q[:, 0] / .0046, q[:, 1] / .0046
            weave = np.sin(2 * np.pi * u) * np.sin(2 * np.pi * v)
            c *= (1 + .055 * weave + .07 * bg + .05 * md)[:, None]
            c *= 1 + np.outer(np.clip(bg, -1, 1), np.array((.03, -.02, -.10), np.float32))
            ht += .00007 * weave; r += .10 * md
            seam = np.abs((q[:, 1] % .33) - .165) < .012                        # sovrapposizioni dei teli
            c[seam] *= .90; ht[seam] += .0003
        elif name == "wire":                                                    # fili affiancati, appena ritorti [F2, F8]; legature di spago ogni 5 cm, fascette nere
            u, v = q[:, 0] / STRAND + .8 * noise(p, .16, 18, 1), q[:, 1]
            i = np.floor(u).astype(np.int64)
            prof = np.sqrt(np.clip(1 - ((u - i) * 2 - 1) ** 2, 0, 1))           # dorso tondo di ogni filo
            tone = np.random.default_rng(9).random(64).astype(np.float32)[i % 7 + 7 * (ch[m] % 9)]
            c *= (.62 + .40 * prof + .05 * md)[:, None]
            c *= np.where(tone > .86, .74, .92 + .14 * tone)[:, None]            # qualche filo piu' scuro fra i bianchi
            ht += STRAND * .42 * prof
            tie = np.abs(v % .050 - .0237) < .0016; c[tie] = np.array((.47, .44, .36)) * (1 + .1 * fn[tie])[:, None]; ht[tie] = STRAND * .55
            blk = ((v + .11) % .42) < .013; c[blk] = .055; r[blk] = .5; ht[blk] = STRAND * .8
        elif name in ("web", "webyellow", "canvas", "bungee", "tape"):
            k = {"web": .0024, "webyellow": .0024, "canvas": .0021, "bungee": .003, "tape": .0016}[name]
            u, v = q[:, 0] / k, q[:, 1] / k
            weave = np.sin(np.pi * (u + v)) * np.sin(np.pi * (u - v))
            a = .05 if name != "tape" else .03                               # trama fine: di piu' fa quadretti da lontano
            c *= (1 + a * weave + .08 * bg)[:, None]; ht += (.00012 if name != "tape" else .00004) * weave
            if name == "canvas": g1 = noise(p, .05, 15, 2); g2 = noise(p * np.array((1, .4, 1), np.float32), .016, 20, 2); ht += .0011 * g1 + .0007 * np.abs(g2); c *= (1 + .10 * g1 + .07 * g2)[:, None]      # grinze
            if name == "tape": ht += .00025 * np.clip(noise(p, .020, 16, 2), 0, 2); r += .08 * md
        elif name == "ivory":                                                   # vetroresina verniciata: puntinato della pelle ruvida
            g1 = noise(p, .0030, 17, 2)
            ht += .00006 * g1; c *= (1 + .020 * g1)[:, None]
        elif name == "lens":
            ribs = np.sin(q[:, 0] / .0040 * 2 * np.pi)
            ht += .00015 * ribs; c *= (1 + .03 * ribs)[:, None]
        # sporco: negli angoli, in basso, a macchie
        low = np.clip(1 - dflo[m] / .35, 0, 1) * (Kd[m] != KINDS.index("floor"))
        d = dirt * (.34 * np.exp(-Cv[m] / .010) + .16 * np.clip(low * (.7 + .5 * bg), 0, 1) + (.03 if me or name in ("amber", "alu") else .12) * np.clip(md - .4, 0, 1) + .10 * np.clip(bg - .3, 0, 1))      # sul metallo e sulla resina niente macchie nette
        d = np.clip(d, 0, .7)[:, None]
        c = c * (1 - d) + np.array((.150, .125, .080), np.float32) * d * (1.0 if name != "floor" else .9)
        r += .16 * d[:, 0]; mt *= 1 - .8 * d[:, 0]
        # usura: spigoli consumati e scheggiature
        if wear:
            wd = .0012 + .0022 * np.clip(noise(p, .03, 21, 2), 0, 1.5)
            e = np.clip((wd - Ed[m]) / np.maximum(Px[m], .0006) + .35, 0, 1) * np.clip(.55 + .9 * noise(p, .012, 22, 2), 0, 1) * min(wear, 1.0)
            if name in ("chrom", "frame", "angle", "beam", "ivory"):
                spot = np.clip((noise(p, .010, 23, 3) - 1.65) * 5, 0, 1) * np.clip(.3 + bg + .8 * low, 0, 1) * wear
                line = np.clip((noise(np.stack([p[:, 0] * .06, p[:, 1], p[:, 2]], 1), .0022, 24, 2) - 1.75) * 4, 0, 1) * np.clip(md + .1 + low, 0, 1) * wear * .8
                e = np.maximum(e, np.maximum(spot, line))
            c = c * (1 - e[:, None]) + np.array(under, np.float32) * e[:, None]
            if not me and name not in ("ivory", "canvas", "web", "webyellow", "tape", "amber", "wire", "rubber"): mt = np.maximum(mt, e * .6); r = r * (1 - e) + .38 * e
            ht -= .00012 * e
        col[m], rough[m], metal[m], H[m] = c, r, mt, ht

    where = np.full((N, N), -1, np.int64); where[on] = np.arange(n)
    # chiodi: testa tonda, ombra attorno, vernice saltata su qualcuno
    rng = np.random.default_rng(5)
    lost = 0
    for p, nv, r, _ in G.rivets:
        hit = T.find(p, nv)
        if hit is None: lost += 1; continue
        (x, y), ppm, ch = hit
        R = r * ppm
        k = int(ceil(R * 1.9 + 1))
        x0, x1, y0, y1 = max(int(x) - k, 0), min(int(x) + k + 1, N), max(int(y) - k, 0), min(int(y) + k + 1, N)
        w = where[y0:y1, x0:x1]
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        dd = np.hypot(X - x, Y - y) / R
        ok = (w >= 0) & (T.chart[y0:y1, x0:x1] == ch) & (dd < 1.9)
        i, dd = w[ok], dd[ok]
        H[i] += r * .42 * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - .00025 * np.exp(-((dd - 1.2) / .25) ** 2)
        ring = .30 * np.exp(-((dd - 1.15) / .28) ** 2)
        col[i] *= (1 - ring)[:, None]
        if rng.random() < .10:
            z = np.clip(1.1 - dd, 0, 1)[:, None] * .6
            col[i] = col[i] * (1 - z) + np.array((.58, .57, .54), np.float32) * z; metal[i] = np.maximum(metal[i], z[:, 0] * .6)
        else: col[i] *= (1 + .10 * np.clip(1 - dd, 0, 1))[:, None]
    # scritte e cornicette
    order = np.argsort(T.chart[on], kind="stable"); sc = T.chart[on][order]
    miss = 0
    for o, ex, ey, w, hh, items, _ in G.labels:
        nv = ex.cross(ey)
        votes = {}                                                              # il centro puo' cadere su un pulsante: vale la faccia trovata piu' volte
        for u in (-.44, -.29, -.13, 0, .13, .29, .44):
            for v in (-.45, -.21, .21, .45):
                q = o + ex * (w * u) + ey * (hh * v)
                g = T.find(q, nv) or T.find(q, -nv)
                if g: votes.setdefault(g[2], []).append(g)
        if not votes: miss += 1; continue
        hit = max(votes.values(), key=len)[0]
        a0, a1 = np.searchsorted(sc, hit[2]), np.searchsorted(sc, hit[2], "right")
        i = order[a0:a1]
        d = P[i] - np.array(o, np.float32)
        a, b = d @ np.array(ex, np.float32), d @ np.array(ey, np.float32)
        ok = (np.abs(a) < w / 2) & (np.abs(b) < hh / 2)
        if not ok.any(): miss += 1; continue
        i, a, b, px = i[ok], a[ok], b[ok], float(np.median(Px[i]))
        for it in items:
            if it[0] == "text": _, x, y, th, st, c, an = it; k = stroke_mask(a, b, st, x, y, th, an, px)
            elif it[0] == "rect": k = ((a > it[1]) & (a < it[3]) & (b > it[2]) & (b < it[4])).astype(np.float32); c = it[5]
            else:
                _, fx, fy, t, c = it
                k = np.clip((max(t, px * .8) - np.abs(np.maximum(np.abs(a) - fx, np.abs(b) - fy))) / px + .5, 0, 1)
            k = (k * (1 - .25 * np.clip(mid[i], 0, 1)))[:, None]
            col[i] = col[i] * (1 - k) + np.array(c, np.float32) * k
    print("PITTURA %s: chiodi %d (persi %d), scritte %d (perse %d)" % (stem, len(G.rivets), lost, len(G.labels), miss))

    # la luce cotta va nel canale R; una parte anche nel colore, perche' il sole di DCS non conosce i rimbalzi fra le lamiere
    if ao is not None: col *= (1 - .14 * (1 - np.clip(occ * 1.25, 0, 1)))[:, None]
    full = lambda v, fill: _spread(v, where, on, N, fill)
    diff = full(np.clip(col, .012, .97), .30)
    rm = full(np.stack([np.clip(occ, .06, 1), np.clip(rough, .10, .95), np.clip(metal, 0, 1)], 1), .5)
    hm = full(H[:, None], 0.0)[:, :, 0]
    pm = full((1 / Px)[:, None], 600.0)[:, :, 0]
    ch = np.where(on, T.chart, -1)
    dx, dy = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)
    for ax, g in ((1, dx), (0, dy)):                                            # differenze centrali solo dentro lo stesso riquadro
        a, b = np.roll(hm, -1, ax), np.roll(hm, 1, ax)
        oa, ob = np.roll(ch, -1, ax) == ch, np.roll(ch, 1, ax) == ch
        g[:] = np.where(on, np.where(oa, a, hm) - np.where(ob, b, hm), 0) * pm / np.maximum(oa.astype(np.float32) + ob, 1)
    dx, dy = np.clip(dx, -1.2, 1.2), np.clip(dy, -1.2, 1.2)
    inv = 1 / np.sqrt(1 + dx * dx + dy * dy)
    nm = np.stack([-dx * inv, dy * inv, inv], 2) * .5 + .5                        # DirectX: verde verso il basso
    v = nm[on]
    nm = full(v, .5); nm[~_near(on)] = (.5, .5, 1)
    for suf, a in (("diff", diff), ("roughmet", rm), ("normal", nm)): save(stem + "_" + suf, a, folder)
    return T


def _near(on):
    a = on.copy()
    for _ in range(4):
        for ax in (0, 1): a = a | np.roll(a, 1, ax) | np.roll(a, -1, ax)
    return a


def _spread(v, where, on, N, fill, steps=4):
    """texel pieni nell'immagine, piu' un bordo copiato dai vicini per le mipmap"""
    out = np.full((N, N, v.shape[1]), fill, np.float32)
    out[on] = v
    have = on.copy()
    for _ in range(steps):
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
            new = np.roll(have, st, ax) & ~have
            out[new] = np.roll(out, st, ax)[new]
            have |= new
    return out


def save(name, a, folder):
    img = bpy.data.images.get(name)
    if img: bpy.data.images.remove(img)
    img = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=False)
    if not name.endswith("_diff"): img.colorspace_settings.name = 'Non-Color'
    b = np.ones((*a.shape[:2], 4), np.float32); b[:, :, :3] = a
    img.pixels.foreach_set(b.ravel())
    path = os.path.join(folder, name + ".png")
    img.filepath_raw, img.file_format = path, 'PNG'
    img.save()
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.name = name
    img.use_fake_user = True                          # _roughmet e _normal non hanno altri utenti: senza, il .blend salvato le perde e l'EDM esce senza
    if not name.endswith("_diff"): img.colorspace_settings.name = 'Non-Color'
    try: img.filepath = bpy.path.relpath(path) if bpy.data.filepath else path      # senza .blend salvato relpath conta dalla cartella corrente: immagine persa
    except ValueError: pass
    print("TEXTURE", path, a.shape)
    return img


def bake(objs, N, hidden, samples=96):
    """luce del cielo cotta sugli oggetti dati (Cycles, cielo bianco, rimbalzi compresi), 1 = tutto cielo. hidden = oggetti da togliere di mezzo"""
    sc = bpy.context.scene
    old = {o: o.hide_render for o in bpy.data.objects}
    for o in hidden: o.hide_render = True
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    sc.cycles.diffuse_bounces, sc.cycles.max_bounces = 4, 4
    sc.render.threads_mode = 'FIXED'; sc.render.threads = max((os.cpu_count() or 8) - 4, 2)
    was = sc.world
    w = bpy.data.worlds.new("cotta"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    sc.world = w
    img = bpy.data.images.new("cotta", N, N, alpha=False, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
    lamps = [o for o in bpy.data.objects if o.type == 'LIGHT']
    for o in lamps: o.hide_render = True
    m = bpy.data.materials.new("cotta"); m.use_nodes = True
    nt = m.node_tree; nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.42, .42, .42, 1); nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.nodes.active = t
    keep = {o: list(o.data.materials) for o in objs}
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs:
        o.hide_render = False; o.hide_set(False)
        o.data.materials.clear(); o.data.materials.append(m); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=4, use_clear=True)
    a = np.empty(N * N * 4, np.float32); img.pixels.foreach_get(a)
    a = a.reshape(N, N, 4)[:, :, 0].copy()
    for o, ms in keep.items():
        o.data.materials.clear()
        for q in ms: o.data.materials.append(q)
        o.select_set(False)
    bpy.data.images.remove(img); bpy.data.materials.remove(m)
    sc.world = was; bpy.data.worlds.remove(w)
    for o, v in old.items(): o.hide_render = v
    return a
