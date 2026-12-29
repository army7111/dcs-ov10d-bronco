"""
Contenitore GPU-2/A con il cannone M197 a tre canne da 20 mm: geometria e texture, usate da build_stores.py.

Dati certi: 586 lb carico, 417 vuoto, 300 colpi [NWP 55-6-OV10A/D 1992, app. A]; 750 o 1500 colpi al minuto, batteria propria al nichel-cadmio [cartello dell'Hill Aerospace
Museum; man.fas.org/dod-101/sys/ac/equip/m197.htm]; M197 lungo 1.83 m [gd-ots.com, M197].
Lunghezza 127.6 in, diametro 19.0 in, golfari a 14 o 30 in [TACMAN 1992, pag. 4-20, fig. 4-12]. La foto di fianco dell'Hill Aerospace Museum (Kelly Michals,
flickr.com/photos/rocbolt/52733033607, solo guardata) dava 136.7 x 19.6 in con la scala dei golfari: 7% di troppo in lunghezza.
Dalla foto vengono anche profilo, taglio obliquo del naso, posizione della volata, terzo golfare, giunti, feritoie, fasce CRADLE SUPPORT. Naso e lato destro: confronto visivo col
modello in scala ResKit RS72-0475. STIME: diametro del fascio di canne e del suo fermo, colori, scritte del lato destro.
"""
import os
from math import pi, sin, cos
import numpy as np

LENGTH, DIAM = 3.241, 0.4826               # 127.6 x 19.0 in [TACMAN 1992, 4-20]
AT = 0.6185                                    # attacco: a meta' fra i due golfari a 14 in
LUGS = (0.1778, -0.1778, -0.658)               # m dall'attacco
# (frazione della lunghezza, frazione del raggio)
PROFILE = ((0.0, 0.44), (0.155, 0.61), (0.324, 0.785), (0.474, 0.95), (0.534, 0.985), (0.60, 1.0), (0.74, 1.0), (0.929, 1.0)) \
    + tuple((0.929 + 0.071 * q, (1 - q ** 2.5) ** (1 / 2.8)) for q in (0.18, 0.32, 0.45, 0.57, 0.68, 0.78, 0.86, 0.92, 0.965, 0.99, 0.9985))      # fondo bombato, letto a occhio
CUT = ((0.0, 0.32), (0.027, 0.04), (0.10, -0.36), (0.127, -0.62))      # taglio del naso: sotto questa altezza (in raggi, dall'asse) la carenatura e' aperta
MUZZLE = 0.0275                                # faccia anteriore del fermo di volata
DROP, CLUSTER, CLAMP = 0.028, 0.040, 0.062     # m: asse delle canne sotto l'asse del contenitore, raggio del fascio, raggio del fermo
MUZZLE_POS = (AT * LENGTH - MUZZLE * LENGTH + 0.02, 0.0, -DIAM / 2 - DROP)
BODY_U = 0.936                                 # il corpo occupa questa parte di u; il resto e' la striscia dei metalli
STEEL, DARK, WRAP, LUG = (0.975, 0.375), (0.975, 0.125), (0.955, 0.52, 0.040, 0.21), (0.975, 0.875)


# lettere a tratti, in un riquadro 1 x 1.5: gli stampini tondi della foto, non la matrice di punti di texture_paint.stencil
_O = ((.3, 0), (.7, 0), (1, .3), (1, 1.2), (.7, 1.5), (.3, 1.5), (0, 1.2), (0, .3), (.3, 0))
GLYPH = {"G": (((1, 1.2), (.7, 1.5), (.3, 1.5), (0, 1.2), (0, .3), (.3, 0), (.7, 0), (1, .3), (1, .7), (.6, .7)),), "P": (((0, 0), (0, 1.5), (.7, 1.5), (1, 1.25), (1, .95), (.7, .7), (0, .7)),),
         "U": (((0, 1.5), (0, .3), (.3, 0), (.7, 0), (1, .3), (1, 1.5)),), "-": (((.15, .75), (.85, .75)),), "2": (((0, 1.2), (.3, 1.5), (.7, 1.5), (1, 1.2), (1, .95), (0, 0), (1, 0)),),
         "/": (((0, 0), (1, 1.5)),), "A": (((0, 0), (.5, 1.5), (1, 0)), ((.18, .5), (.82, .5))), "C": (((1, 1.2), (.7, 1.5), (.3, 1.5), (0, 1.2), (0, .3), (.3, 0), (.7, 0), (1, .3)),),
         "R": (((0, 0), (0, 1.5), (.7, 1.5), (1, 1.25), (1, .95), (.7, .7), (0, .7)), ((.55, .7), (1, 0))), "D": (((0, 0), (0, 1.5), (.65, 1.5), (1, 1.15), (1, .35), (.65, 0), (0, 0)),),
         "L": (((0, 1.5), (0, 0), (1, 0)),), "E": (((1, 1.5), (0, 1.5), (0, 0), (1, 0)), ((0, .77), (.8, .77))), "O": (_O,), "T": (((0, 1.5), (1, 1.5)), ((.5, 1.5), (.5, 0))),
         "S": (((1, 1.25), (.7, 1.5), (.3, 1.5), (0, 1.25), (0, 1), (.3, .78), (.7, .72), (1, .5), (1, .25), (.7, 0), (.3, 0), (0, .25)),)}


def letters(a, b, text, h):
    """copertura 0..1 della scritta centrata in a = b = 0 (metri: a nel verso di lettura, b verso l'alto), alta h"""
    k, out = h / 1.5, np.zeros(a.shape)
    near = (np.abs(b) < h) & (np.abs(a) < len(text) * k)
    p, q = a[near] / k + (len(text) * 1.45 - .45) / 2, b[near] / k + .75
    d = np.full(p.shape, 9.0)
    for i, ch in enumerate(text):
        for line in GLYPH[ch]:
            for (x0, y0), (x1, y1) in zip(line, line[1:]):
                x0, x1 = x0 + 1.45 * i, x1 + 1.45 * i
                dx, dy = x1 - x0, y1 - y0
                s = np.clip(((p - x0) * dx + (q - y0) * dy) / (dx * dx + dy * dy), 0, 1)
                d = np.minimum(d, np.hypot(p - x0 - s * dx, q - y0 - s * dy))
    soft = 0.0009 / k                                                  # mezzo pixel
    out[near] = np.clip((0.13 - d) / soft + .5, 0, 1)
    return out


def lerp(P, t):
    return float(np.interp(t, [p[0] for p in P], [p[1] for p in P]))


def cut_at(a):
    """frazione della lunghezza dove comincia la carenatura, all'angolo a contato da sotto"""
    t = 0.0
    while t < 0.14 and -cos(a) * lerp(PROFILE, t) < lerp(CUT, t): t += 0.0005
    return t


def geometry(far):
    v, f, uvs = [], [], []
    R, x0, n = DIAM / 2, AT * LENGTH, 10 if far else 48
    m = n + 1

    def ring(t_of, inner=0.0, dark=False):
        o = len(v)
        for i in range(m):
            a = 2 * pi * i / n
            t = t_of(a)
            r = lerp(PROFILE, t) * R - inner
            v.append((x0 - t * LENGTH, r * sin(a), -R - r * cos(a)))
            uvs.append(DARK if dark else (0.002 + BODY_U * t, i / n))
        return o

    def skin(a, b): f.extend((a + i, a + i + 1, b + i + 1, b + i) for i in range(n))

    def cap(o, x, uv):
        v.append((x, 0, -R)); uvs.append(uv)
        f.extend((len(v) - 1, o + i, o + i + 1) for i in range(n))

    if far:
        rings = [ring(lambda a, t=t: t) for t in (0.0, 0.155, 0.50, 0.60, 0.93, 0.985)]
        cap(rings[0], x0, DARK); cap(rings[-1], x0 - LENGTH, (0.002 + BODY_U, 0.5))
        for a, b in zip(rings, rings[1:]): skin(a, b)
        tube(v, f, uvs, x0 - MUZZLE * LENGTH, x0 - 0.10 * LENGTH, 0, -R - DROP, CLAMP, 8, STEEL)
        return v, f, uvs
    # naso: file di vertici fra il taglio e il primo giunto, dentro e fuori; la paratia scura chiude il tubo
    back, thick = 0.165, 0.006
    cuts = {i: cut_at(2 * pi * i / n) for i in range(m)}
    tc = lambda a: cuts[round(a * n / (2 * pi))]
    rows = [ring(lambda a, k=k: tc(a) + (0.155 - tc(a)) * k / 6) for k in range(7)]
    fine = sorted({p[0] for p in PROFILE if p[0] > 0.155} | {0.24, 0.40, 0.505, 0.565, 0.82})
    rows += [ring(lambda a, t=t: t) for t in fine]
    for a, b in zip(rows, rows[1:]): skin(a, b)
    cap(rows[-1], x0 - LENGTH - 0.002, (0.002 + BODY_U, 0.5))
    inner = [ring(lambda a, k=k: tc(a) + (back - tc(a)) * k / 4, thick, True) for k in range(5)]
    skin(rows[0], inner[0])
    for a, b in zip(inner, inner[1:]): skin(a, b)
    cap(inner[-1], x0 - back * LENGTH, DARK)
    # fermo di volata, coi fori di alleggerimento nella texture, e tre canne
    xa, xb, z = x0 - MUZZLE * LENGTH, x0 - (MUZZLE + 0.028) * LENGTH, -R - DROP
    o, k = len(v), 24
    for x, r, u in ((xa, CLAMP - 0.004, 0.0), (xa - 0.004, CLAMP, 0.05), (xb, CLAMP, 1.0), (xb, CLAMP - 0.02, 1.0)):
        for i in range(k + 1):
            a = 2 * pi * i / k
            v.append((x, r * sin(a), z - r * cos(a))); uvs.append((WRAP[0] + WRAP[2] * u, WRAP[1] + WRAP[3] * i / k))
    for j in range(3): f.extend((o + j * (k + 1) + i, o + j * (k + 1) + i + 1, o + (j + 1) * (k + 1) + i + 1, o + (j + 1) * (k + 1) + i) for i in range(k))
    disc(v, f, uvs, xa, 0, z, CLAMP - 0.004, k, STEEL)
    for i in range(3):
        a = 2 * pi * i / 3 + pi / 6                                    # una canna di lato in basso, come nella foto
        y, zz = CLUSTER * sin(a), z - CLUSTER * cos(a)
        tube(v, f, uvs, xa + 0.010, xa - 0.002, y, zz, 0.018, 14, STEEL, bore=0.0102)
        tube(v, f, uvs, xb + 0.002, x0 - (back - 0.002) * LENGTH, y, zz, 0.0165, 10, STEEL)
    # golfari: piastrina e perno
    for s in LUGS:
        box(v, f, uvs, s - 0.036, s + 0.036, -0.022, 0.022, -0.012, 0.004, LUG)
        o = len(v)
        for h in (-0.002, 0.018):
            for i in range(12):
                v.append((s + 0.019 * cos(2 * pi * i / 12), 0.010 * sin(2 * pi * i / 12), h)); uvs.append(LUG)
        f.extend((o + i, o + (i + 1) % 12, o + 12 + (i + 1) % 12, o + 12 + i) for i in range(12)); f.append(tuple(o + 12 + i for i in range(12)))
    # due chiusure a scatto dello sportello, solo sul fianco sinistro (a +y)
    for t in (0.557, 0.659):
        o = len(v)
        for dt in (-0.0045, 0.0045):
            for q in (0.0, 0.007):
                for vv in (0.195, 0.2575):
                    a, r = 2 * pi * vv, lerp(PROFILE, t) * R + q - 0.001
                    v.append((x0 - (t + dt) * LENGTH, r * sin(a), -R - r * cos(a))); uvs.append(LUG)
        f.extend(tuple(o + i for i in q) for q in ((2, 3, 7, 6), (0, 1, 3, 2), (4, 5, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5), (0, 1, 5, 4)))
    return v, f, uvs


def disc(v, f, uvs, x, y, z, r, k, uv):
    o = len(v)
    for i in range(k):
        v.append((x, y + r * sin(2 * pi * i / k), z - r * cos(2 * pi * i / k))); uvs.append(uv)
    f.append(tuple(o + i for i in range(k)))


def tube(v, f, uvs, xa, xb, y, z, r, k, uv, bore=0.0):
    """cilindro lungo x da xa (davanti) a xb; con bore la faccia davanti ha il foro, scuro"""
    o = len(v)
    q = [(xa, r, uv), (xb, r, uv)] if not bore else [(xb, r, uv), (xa, r, uv), (xa, bore, uv)]
    for x, rr, w in q:
        for i in range(k):
            v.append((x, y + rr * sin(2 * pi * i / k), z - rr * cos(2 * pi * i / k))); uvs.append(w)
    for j in range(len(q) - 1): f.extend((o + j * k + i, o + j * k + (i + 1) % k, o + (j + 1) * k + (i + 1) % k, o + (j + 1) * k + i) for i in range(k))
    disc(v, f, uvs, xa - (0.004 if bore else 0), y, z, (bore + 0.0005) if bore else r, k, DARK if bore else uv)


def box(v, f, uvs, xa, xb, ya, yb, za, zb, uv):
    o = len(v)
    for x in (xa, xb):
        for y in (ya, yb):
            for z in (za, zb): v.append((x, y, z)); uvs.append(uv)
    f.extend(tuple(o + i for i in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)))


def texture(out_dir):
    """colore e rugosita' 2048x1024: u lungo il contenitore, v attorno (0 = ventre, 0.25 = fianco sinistro, 0.5 = dorso)"""
    import texture_paint
    H, W = 1024, 2048
    y, x = np.mgrid[0:H, 0:W]
    u, v = (x + .5) / W, (y + .5) / H
    t = (u - 0.002) / BODY_U
    body = u < 0.945
    X, C = t * LENGTH, v * pi * DIAM                                   # metri lungo l'asse e attorno, alla pancia piena
    rng = np.random.default_rng(2)
    n = np.sin(37 * u + 6.283 * v) * np.sin(6.283 * 3 * v + 1.0) + 0.6 * np.sin(91 * u + 6.283 * 2 * v)
    fine = rng.normal(0, 1, (H, W))
    col = np.ones((H, W, 3)) * (0.205, 0.222, 0.155) * (1 + 0.030 * n + 0.012 * fine)[:, :, None]
    rough, metal = 0.55 + 0.04 * n, np.zeros((H, W))
    line, rivet, black, chip = (np.zeros((H, W)) for _ in range(4))

    def around(q, w=0.0011): np.maximum(line, np.clip(1.6 - np.abs(X - q * LENGTH) / w, 0, 1), out=line)

    def along(vv, t0, t1, w=0.0011): np.maximum(line, np.clip(1.6 - np.abs(C - vv * pi * DIAM) / w, 0, 1) * ((t > t0) & (t < t1)), out=line)

    def studs(q, step=0.028):
        c = (C / step - np.floor(C / step) - .5) * step
        np.maximum(rivet, np.clip(1.5 - np.hypot(X - q * LENGTH, c) / 0.0026, 0, 1), out=rivet)

    def studs_along(vv, t0, t1, step=0.028):
        c = (X / step - np.floor(X / step) - .5) * step
        np.maximum(rivet, np.clip(1.5 - np.hypot(C - vv * pi * DIAM, c) / 0.0026, 0, 1) * ((t > t0) & (t < t1)), out=rivet)

    def patch(t0, t1, v0, v1): return (t > t0) & (t < t1) & (v > v0) & (v < v1)

    for q in (0.155, 0.535, 0.740, 0.877): around(q)
    for q in (0.148, 0.162, 0.270, 0.390, 0.528, 0.542, 0.700, 0.712, 0.733): studs(q)
    # sportello del cannone e dell'alimentazione, fianco sinistro; pannello lungo, bocca e quadretto a destra
    along(0.278, 0.535, 0.703); along(0.020, 0.535, 0.703); line[np.abs(X - 0.703 * LENGTH) < 0.0011 * (patch(0, 1, 0.020, 0.278))] = 1
    studs_along(0.292, 0.535, 0.703); along(0.735, 0.155, 0.535); studs_along(0.722, 0.155, 0.535); studs_along(0.5, 0.155, 0.535)
    for a, b in ((0.887, 0.962),):                                      # sportello della batteria, in coda [uso: STIMA]
        for vv in (0.28, 0.37, 0.63, 0.72): studs_along(vv, a, b)
    for k in range(4): black[patch(0.5865 + 0.0145 * k, 0.5905 + 0.0145 * k, 0.1125, 0.236)] = 1            # quattro feritoie
    for q in (0.642, 0.688): black[patch(q - 0.0012, q + 0.0012, 0.323, 0.45)] = 1                            # due sul dorso
    for q, vv, r in ((0.681, 0.133, 0.020), (0.568, 0.38, 0.009)): black[np.hypot(X - q * LENGTH, C - vv * pi * DIAM) < r] = 1
    mouth = patch(0.470, 0.525, 0.690, 0.735); black[mouth] = 1                                                # bocca di lato a destra
    for q in (0.488, 0.506): black[patch(q - .0015, q + .0015, 0.690, 0.735)] = 0
    for vv in (0.655, 0.700): along(vv, 0.575, 0.600)
    for q in (0.575, 0.600): line[(np.abs(X - q * LENGTH) < 0.0012) & (v > 0.655) & (v < 0.700)] = 1
    # sbavatura di fumo sul labbro del naso e sul ventre dietro la volata [STIMA]
    soot = np.exp(-np.clip(t, 0, 1) / 0.05) * (0.35 + 0.65 * np.clip(np.cos(2 * pi * v), 0, 1))
    col *= (1 - 0.55 * soot)[:, :, None]
    col *= (1 - 0.55 * line)[:, :, None]
    col *= (1 + 0.45 * rivet)[:, :, None]
    wear = np.clip(fine - 2.6, 0, 1) * np.maximum(line, 0.15)            # scrostature rare lungo i giunti
    np.maximum(chip, wear, out=chip); col += (chip * 0.35)[:, :, None]
    for a, b in ((0.7185, 0.7505), (0.8705, 0.8800)):                     # fasce nere CRADLE SUPPORT, tutt'e due i fianchi
        for m in (patch(a, b, 0.068, 0.218), patch(a, b, 0.782, 0.932)): col[m] = np.array((0.045, 0.047, 0.045)) * (1 + 0.05 * fine[m])[:, None]; rough[m] = 0.8

    def write(q, vv, text, h, color, side):
        """side 1 = fianco sinistro, si legge verso la coda; -1 = destro, si legge verso il naso"""
        m = letters(side * (X - q * LENGTH), side * (C - vv * pi * DIAM), text, h)[:, :, None]
        col[:] = col * (1 - m) + color * m

    white, grey = np.array((0.62, 0.63, 0.58)), np.array((0.30, 0.32, 0.26))
    for side, vv, w in ((1, 0.262, 0.270), (-1, 0.738, 0.690)):
        write(0.365, w, "GPU-2/A", 0.045, white, side)
        for q in (0.775, 0.846):
            write(q, vv - side * 0.045, "CRADLE", 0.013, grey, side); write(q, vv - side * 0.061, "SUPPORT", 0.013, grey, side)
    col[black > 0] = (0.018, 0.018, 0.018); rough[black > 0] = 0.9
    # striscia dei metalli: scuro, acciaio, fermo di volata coi fori, golfari
    for a, b, c, r, q in ((0.0, 0.25, 0.020, 0.95, 0.0), (0.25, 0.5, 0.21, 0.42, 0.6), (0.5, 0.75, 0.17, 0.45, 0.6), (0.75, 1.01, 0.34, 0.40, 0.8)):
        s = ~body & (v >= a) & (v < b)
        col[s] = (np.array((1.0, 1.0, 1.03)) * c)[None] * (1 + 0.06 * fine[s])[:, None]; rough[s] = r; metal[s] = q
    p, q = (u - WRAP[0]) / WRAP[2], (v - WRAP[1]) / WRAP[3]
    for j, c in enumerate((0.33, 0.70)):
        a = (q * 9 + 0.5 * j) % 1 - .5
        s = ~body & (np.hypot((p - c) * 0.097, a * 2 * pi * CLAMP / 9) < 0.0115) & (q > 0) & (q < 1)
        col[s] = 0.012; rough[s] = 0.95; metal[s] = 0
    texture_paint.save_image("ov10_gpu2a_diff", np.clip(col, 0, 1).astype(np.float32), out_dir)
    rm = np.stack([1 - 0.3 * line * body, np.clip(rough + 0.15 * line * body, 0, 1), metal], 2)
    texture_paint.save_image("ov10_gpu2a_roughmet", np.clip(rm, 0, 1).astype(np.float32), out_dir, non_color=True)
