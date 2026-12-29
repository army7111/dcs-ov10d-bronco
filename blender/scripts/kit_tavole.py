"""
Kit per livree, passo 1: scompone la vernice vera dell'esterno nei livelli dei PSD. Lo chiama tools/kit_livree.py, piu' volte in parallelo:

    blender -b blender/ov10d_exterior.blend --python blender/scripts/kit_tavole.py -- CARTELLA PARTE PARTI

Per ogni texel dei tre atlanti (stesso giro di texture_paint.paint) rilancia shade() con la mimetica vera e con due tinte piatte, con e senza scritte. Dalle
differenze si ricava, senza inventare niente:
  - protetto: cio' che non dipende dalla tinta (gomme, interni, scarichi, eliche, fessure nere), col suo colore;
  - antiriflesso: la parte nera del muso, che non dipende dalla tinta ma si puo' ridipingere;
  - usura: rapporto fra la tinta piatta dipinta e la tinta piatta (giunti, chiodi, sporco, fuliggine);
  - scritte di servizio e insegne: opacita' e colore di livery.markings(), separate.
Scrive CARTELLA/parte_<tavola>_<n>.npz (solo i texel toccati). Non salva il .blend.
"""
import os, sys
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livery as lv, texture_paint as tp, build_exterior as be

C1, C2 = 0.20, 0.40                                    # tinte piatte di prova (sRGB, come shade())
GIUNTI = ("Cockpit", "Pilot", "CanopyBreak")           # riuniti dopo la pittura: si prendono dalla tavola gia' dipinta
INSEGNE = {"MARINES": .1, "55489": .1, "OV-10D": .045, "155489": .09, "E": .3, "R": .3, "05": .1}       # scritta: altezza minima in metri (E e R ci sono anche in PROPELLER, piccole)

stato = dict(tinta=None, usata=False, scritte="")
_camo, _text, _star, _marks, _danger, _side = lv.camo, lv.text, lv.low_star, lv.markings, lv.danger, lv.side_marks


def camo(name, s, y, h):
    stato["usata"] = True
    return _camo(name, s, y, h) if stato["tinta"] is None else np.full((len(s), 3), stato["tinta"])


def text(col, u, v, string, height, *a, **k):
    insegna = height > INSEGNE.get(string, 9)
    if ("i" if insegna else "s") in stato["scritte"]:
        _text(col, u, v, string, height, *a, **k)


def star(*a, **k):
    if "i" in stato["scritte"]:
        _star(*a, **k)


def markings(name, col, s, y, h, nrm):
    if not stato["scritte"]:
        return
    prima = col.copy() if "s" not in stato["scritte"] else None
    if prima is None:
        return _marks(name, col, s, y, h, nrm)
    # solo insegne: le macchie scritte direttamente nella funzione (foro, piastrine, maniglia) sono di servizio
    finto = np.full_like(col, .3)
    stato["scritte"] = "s"; _marks(name, finto, s, y, h, nrm); stato["scritte"] = "i"
    _marks(name, col, s, y, h, nrm)
    servizio = np.abs(finto - .3).max(1) > 1e-9
    col[servizio] = prima[servizio]


lv.camo, lv.text, lv.low_star, lv.markings = camo, text, star, markings
lv.danger = lambda *a, **k: _danger(*a, **k) if "s" in stato["scritte"] else None
lv.side_marks = lambda *a, **k: _side(*a, **k) if "s" in stato["scritte"] else None

CON_SCRITTE = ("Boom", "Fin_", "Rudder_", "Fuselage", "Dorsal_filler", "CargoDoor", "Wing", "CanopyFrame_aft", "CanopyFrame_sill")


def scomponi(nome, pos, nrm, cfg):
    """per campione: vero, aP, P, aK, W, N (mimetica usurata senza scritte), aS, S, aI, I. I colori sono premoltiplicati"""
    def giro(tinta, scritte):
        stato.update(tinta=tinta, usata=False, scritte=scritte)
        return tp.shade(nome, pos, nrm, cfg)[0].copy()
    n = len(pos)
    vero = giro(None, "si")
    zero, uno, nero3 = np.zeros(n), np.ones(n), np.zeros((n, 3))
    if not stato["usata"]:
        return vero, uno, vero, zero, zero, nero3, zero, nero3, zero, nero3
    a, b = giro(C1, ""), giro(C2, "")
    marca = nome.startswith(CON_SCRITTE)
    N = giro(None, "") if marca else vero
    fisso = (b - a).max(1) < 0.01 * (C2 - C1)
    anti = np.zeros(n, bool)
    if nome == "RamInlet":
        anti = fisso.copy()
    elif nome == "Fuselage" and nrm[2] > 0.15:
        anti = fisso & (cfg["ORIGIN_S"] - pos[:, 0] < 1.61) & (pos[:, 2] + cfg["ORIGIN_H"] > 1.2)
    fisso &= ~anti
    W = np.where(anti, N[:, 0] / lv.DARK[0], b[:, 0] / C2)
    W[fisso] = 0
    out = []
    for q in "si":
        if not marca:
            out += [zero, nero3]
            continue
        x, y, z = giro(C1, q), giro(C2, q), giro(None, q)
        den = (b - a).mean(1)
        al = np.where(den > 1e-6, 1 - (y - x).mean(1) / np.maximum(den, 1e-6), (np.abs(z - N).max(1) > 1e-6).astype(float))
        al = np.where(al < 1e-4, 0, np.clip(al, 0, 1))
        out += [al, z - (1 - al)[:, None] * N]            # gia' premoltiplicato
    P = fisso.astype(float)
    return vero, P, N * P[:, None], anti.astype(float), W, N * (1 - P)[:, None], *out


def raster(oggetti, k, cfg, size):
    canali = dict(vero=3, aP=1, P=3, aK=1, W=1, N=3, aS=1, S=3, aI=1, I=3)
    largh = sum(canali.values())
    img = np.zeros((size * size, largh), np.float32)
    ident = np.full(size * size, -1, np.int16)
    norm = np.zeros((size * size, 3), np.int8)
    quote = np.zeros((size * size, 3), np.float32)
    for nome in oggetti:
        o = bpy.data.objects[nome]
        me = o.data
        me.calc_loop_triangles()
        M = np.array(tp.rest_world(o))
        co = np.array([v.co[:] for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
        uv = np.array([d.uv[:] for d in me.uv_layers.active.data]) * size
        finito = nome.startswith(GIUNTI)
        num = NOMI.index(nome)
        for tri in me.loop_triangles:
            p, t = co[list(tri.vertices)], uv[list(tri.loops)]
            nrm = M[:3, :3] @ np.array(tri.normal[:])
            x0, x1 = max(int(np.floor(t[:, 0].min())) - 1, 0), min(int(np.ceil(t[:, 0].max())) + 1, size - 1)
            y0, y1 = max(int(np.floor(t[:, 1].min())) - 1, 0), min(int(np.ceil(t[:, 1].max())) + 1, size - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
            if abs(d) < 1e-9:
                continue
            g0 = np.array((t[1, 1] - t[2, 1], t[2, 0] - t[1, 0])) / d
            g1 = np.array((t[2, 1] - t[0, 1], t[0, 0] - t[2, 0])) / d
            w0 = g0[0] * (gx - t[2, 0]) + g0[1] * (gy - t[2, 1])
            w1 = g1[0] * (gx - t[2, 0]) + g1[1] * (gy - t[2, 1])
            w2 = 1 - w0 - w1
            eps = -0.75 / max(np.sqrt(abs(d)), 1.0)
            mask = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
            if not mask.any():
                continue
            pos = w0[mask][:, None] * p[0] + w1[mask][:, None] * p[1] + w2[mask][:, None] * p[2]
            ys, xs = np.nonzero(mask)
            q = (ys + y0) * size + xs + x0
            ident[q], norm[q], quote[q] = num, np.rint(nrm * 127), pos
            if finito:
                img[q] = 0; img[q, 3] = 1                  # aP = 1, colore dalla tavola
                continue
            step = tp.SUB @ (g0[:, None] * (p[0] - p[2]) + g1[:, None] * (p[1] - p[2]))
            parti = scomponi(nome, (pos[None] + step[:, None]).reshape(-1, 3), nrm, cfg)
            img[q] = np.concatenate([x.reshape(4, len(q), -1).mean(0) for x in parti], 1)
    q = np.flatnonzero(ident >= 0)
    return dict(q=q, ident=ident[q], norm=norm[q], quote=quote[q], img=img[q])


argomenti = sys.argv[sys.argv.index("--") + 1:]
OUT, PARTE, PARTI = argomenti[0], int(argomenti[1]), int(argomenti[2])
NOMI = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name in dict((m, 1) for _, m in tp.ATLAS))
MAT = {n: [m for _, m in tp.ATLAS].index(bpy.data.objects[n].data.materials[0].name) for n in NOMI}


def main():
    cfg = {k: getattr(be, k) for k in ("ORIGIN_S", "ORIGIN_H", "BOOM_Y", "PROP_S", "PROP_H", "PROP_R", "WING_LE_S", "SPAN", "GUNS")}
    costo = {n: (len(bpy.data.objects[n].data.polygons) + 20) * (5 if n == "Wing" else 1 if n.startswith(CON_SCRITTE) else .35 if lv.zone(n) and not n.startswith(("Gear", "Main", "Nose", "Prop", "Exh", "Pylon", "Gun")) else .1) for n in NOMI}
    pesi, mie = [0.0] * PARTI, []
    for n in sorted(NOMI, key=lambda n: -costo[n]):       # divide il lavoro in parti uguali
        i = int(np.argmin(pesi)); pesi[i] += costo[n]
        if i == PARTE:
            mie.append(n)
    size = bpy.data.images["ov10d_open_diff"].size[0]
    for k in range(3):
        ogg = [n for n in NOMI if n in mie and MAT[n] == k]
        np.savez(os.path.join(OUT, f"parte_{k}_{PARTE}.npz"), nomi=np.array(NOMI), **raster(ogg, k, cfg, size))
    print("KIT parte", PARTE, len(mie), "oggetti")


main()
