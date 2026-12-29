"""
Fiamme e fumo del modello esterno, rifatti il 28/12. DCS non disegna l'evento ED_FM_EVENT_FIRE per un aereo come il nostro (misurato: 08_danni.md, cap. 4),
percio' il fuoco sta nel modello: sbuffi piatti a bordi sfumati che nascono, avanzano e si spengono lungo la scia, piu' nuvole di fumo.
Ogni sbuffo sono due facce opposte con Opacity Fresnel: visto di taglio svanisce, cosi' non si vedono mai lame ne' spigoli.

Argomenti, scritti dalla DLL: 480 gondola sinistra, 481 destra, 482 ala sinistra, 483 destra = grandezza 0..1; 484 = fotogramma delle fiamme, k / 8;
485 = angolo della scia dalla coda (0 indietro, 0.5 = 90 gradi); 486 = piano della scia attorno a X (-1..1 = +-180 gradi, 0 = in su, + = a destra);
487 = allungamento (0 fermo, 1 in volo); 488 = fase del fumo 0..1, continua.
Tutte le misure e i colori sono STIME a occhio.
"""
import os
from math import cos, pi, sin

import numpy as np

import bpy

ARG, FRAME, ANGLE, PLANE, STRETCH, DRIFT = (480, 481, 482, 483), 484, 485, 486, 487, 488
N, ROWS, T = 8, 4, 256                              # atlante delle fiamme: eta' in colonna; righe 0-2 lingue lungo la scia (radice in basso), riga 3 sbuffi tondi; lato del riquadro
GLOW = 9.0                                          # intensita' della fiamma [STIMA, da regolare in DCS]
PUFFS = 8                                           # nuvole di fumo per fuoco, una fase dell'argomento 488 ciascuna
# (fuoco, punto d'attacco in metri, ha il fumo): le gondole ne hanno due, uno dietro l'altro
SOURCES = ((0, (-.3, 2.2, .50), False), (0, (-1.6, 2.2, .50), True), (1, (-.3, -2.2, .50), False), (1, (-1.6, -2.2, .50), True),
           (2, (-.9, 1.21, .65), True), (3, (-.9, -1.21, .65), True))


# ---------------------------------------------------------------- texture

def noise(rng, n, sy, sx):
    """rumore gaussiano periodico nei due versi, media 0 e scarto 1"""
    f = np.fft.fft2(rng.standard_normal((n, n)))
    y, x = np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]
    a = np.fft.ifft2(f * np.exp(-2 * pi ** 2 * ((y * sy) ** 2 + (x * sx) ** 2))).real
    return (a - a.mean()) / a.std()


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(x, stops):
    return np.stack([np.interp(x, [s[0] for s in stops], [s[1][k] for s in stops]) for k in range(3)], -1)


def save(name, rgb, alpha=None):
    """rgb in luce lineare, riga 0 in basso (V = 0)"""
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures", name + ".png")
    h, w = rgb.shape[:2]
    im = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=True)
    im.alpha_mode = 'CHANNEL_PACKED'
    a = np.ones((h, w)) if alpha is None else alpha
    im.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1) ** (1 / 2.2), a[..., None]], -1).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = d, 'PNG'
    im.save()


def flame(r, k):
    """un riquadro: calore, opacita'. Un involucro morbido, che al bordo del riquadro e' gia' a zero (le mipmap non mescolano i vicini), consumato dal rumore: poco all'attacco, molto in punta e con l'eta'"""
    rng = np.random.default_rng(40 + r)
    long = r < 3
    g = (1.0, .55) if long else (1.0, 1.0)          # in lungo le grane sono stirate dalla corrente
    big, mid, fine, warp = (noise(rng, T, s * g[0], s * g[1]) for s in (34, 15, 6.5, 36))
    a = (k + .5) / N
    roll = lambda n, c: np.roll(n, int(T * c * a), 0)
    y, x = (np.mgrid[0:T, 0:T] + .5) / T * 2 - 1
    v = (y + 1) / 2
    if long:                                        # lingua: attacco tondo, punta che serpeggia e si sfrangia
        px = x + (.04 + .26 * v) * roll(warp, .5) * smooth((1 - np.abs(x)) / .5)
        w = .30 + .16 * np.sin(pi * np.clip(v * 1.25, 0, 1))
        body = np.exp(-(px / w) ** 2) * smooth(v / .30) * smooth((1 - v) / .62)
        rough = .30 + .45 * v
    else:
        body, rough = np.exp(-((np.hypot(x, y) + .07 * roll(warp, .3)) / .47) ** 2), .55
    body = body * smooth((1 - np.maximum(np.abs(x), np.abs(y))) / .30 - .10)
    n = .5 + .5 * np.tanh(.55 * roll(big, .45) + .50 * roll(mid, .9) + .30 * roll(fine, 1.3))
    heat = body * (1.45 - .35 * a) - (rough + .45 * a) * n
    life = np.interp(a, [0, .15, .6, 1], [.55, 1, .85, .35])
    return heat, life * (.85 * smooth(heat / .85) + .15 * body ** 1.5)      # disegno piu' un velo di luce


def images():
    F = [[flame(r, k) for k in range(N)] for r in range(ROWS)]
    heat, alpha = (np.concatenate([np.concatenate([F[r][k][i] for k in range(N)], 1) for r in reversed(range(ROWS))], 0) for i in (0, 1))
    # la forma sta tutta nell'opacita' (texture nera: il sole non deve illuminare la fiamma), il colore non va mai a nero e puo' stare a meta' misura
    save("ov10d_open_flame_diff", np.zeros(heat.shape + (3,)), alpha * .60)
    c = ramp(heat, [(-.4, (.50, .045, .002)), (.05, (.80, .12, .006)), (.40, (1, .30, .025)), (.75, (1, .52, .09)), (1.1, (1, .74, .28))])
    save("ov10d_open_flame_glow", c.reshape(ROWS * T // 2, 2, N * T // 2, 2, 3).mean((1, 3)))
    rng = np.random.default_rng(9)                  # fumo: una nuvola sola, a tutto riquadro
    big, mid, fine = noise(rng, T, 30, 30), noise(rng, T, 13, 13), noise(rng, T, 5, 5)
    y, x = (np.mgrid[0:T, 0:T] + .5) / T * 2 - 1
    n = .6 * big + .4 * mid + .2 * fine
    d = smooth((.95 - np.hypot(x, y) + .20 * n) * 1.25) * smooth((.98 - np.maximum(np.abs(x), np.abs(y))) / .25)
    save("ov10d_open_firesmoke", (.020 * (1 + .35 * np.clip(mid + .5 * fine, -1.5, 1.5)))[..., None] * np.array([1, .95, .9]), d)


# ---------------------------------------------------------------- mesh e nodi

def quads(name, Q, mat, parent):
    """Q = [(centro, lato u, lato v, (u0, v0, u1, v1))]; ogni quadro ha due facce opposte, non TWO_SIDED: Opacity Fresnel guarda il verso della normale"""
    import damage
    V, F, UV = [], [], []
    for c, u, v, (a, b, d, e) in Q:
        for sg in (1, -1):
            F.append(tuple(range(len(V), len(V) + 4)))
            V += [c - sg * u - v, c + sg * u - v, c + sg * u + v, c - sg * u + v]
            UV += [(a, b), (d, b), (d, e), (a, e)] if sg > 0 else [(d, b), (a, b), (a, e), (d, e)]
    o = damage.add_mesh(name, V, F, UV, mat)
    o.parent = parent
    return o


def cloud(n, seed):
    """sbuffi di un attacco nel suo riferimento (scia lungo -X), per ogni fotogramma. Ognuno nasce, avanza, cresce e si spegne in 8 fotogrammi con una fase propria: il giro si chiude"""
    rng = np.random.default_rng(seed)
    ph = (np.arange(n) + rng.uniform(0, 1, n)) / n
    roll = pi * (np.arange(n) * .618 + rng.uniform(-.1, .1, n))                             # angoli ben sparsi attorno alla scia
    side, far, big = rng.uniform(0, 2 * pi, n), rng.uniform(.75, 1.1, n), rng.uniform(.8, 1.25, n)
    off, tilt, row = .42 * np.sqrt(rng.uniform(0, 1, n)), rng.uniform(-.30, .30, (n, 2)), rng.integers(0, 3, n)
    cross = np.arange(n) % 3 == 2                                                               # uno su tre sta di traverso, per chi guarda lungo la scia: piu' inclinato, piu' grande e vicino all'asse
    off[cross] *= .6
    tilt[cross] *= 2.2
    out = []
    for k in range(N):
        Q = []
        for i in range(n):
            a = (ph[i] + k / N) % 1
            c = np.array([-3.3 * far[i] * a ** .85, off[i] * (1 + a) * cos(side[i]), off[i] * (1 + a) * sin(side[i])])
            t = np.array([-1, tilt[i, 0], tilt[i, 1]]) / np.sqrt(1 + tilt[i] @ tilt[i])          # verso della lingua: quasi quello della scia
            s = np.cross(t, (0, cos(roll[i]), sin(roll[i])))
            s /= np.linalg.norm(s)
            half = big[i] * np.interp(a, [0, .45, 1], [.46, .72, .86])
            if cross[i]:
                r, u, v = 3, s * half * 1.3, np.cross(s, t) * half * 1.3
            else:
                r, u, v = row[i], s * half, t * half * 1.55
            q = min(int(a * N), N - 1)
            Q.append((c, u, v, (q / N, 1 - (r + 1) / ROWS, (q + 1) / N, 1 - r / ROWS)))
        out.append(Q)
    return out


def empty(name, parent, at=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.location = parent, at
    return e


def keys(block, path, arg, name, ks):
    """ks = [(argomento, valore)], lineari"""
    for a, v in ks:
        setattr(block, path, v)
        block.keyframe_insert(path, frame=100 * (1 + a))
    block.animation_data.action.name = "%d_%s" % (arg, name)
    for fc in block.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def age(i, a):
    return (i / PUFFS + a) % 1


def drift(i):
    """argomenti a cui tenere una chiave per la nuvola i; torna all'inizio (eta' 1 -> 0, a opacita' zero) quando 488 = w"""
    w = 1 - i / PUFFS
    ks = [(j / 16, age(i, j / 16)) for j in range(16) if abs(j / 16 - w) > 1e-6]
    return sorted(ks + ([(w - .001, 1.), (w, 0.), (1, i / PUFFS)] if i else [(1, 1.)]))


def smoke(k, parent, level):
    """nuvole di tre piani incrociati, da vicino all'attacco a dieci metri"""
    from objects_custom_props import get_edm_props
    step = 1 if level < 3 else 2
    n = 0
    for i in range(0, PUFFS, step):
        e = empty("Fire_%d_smoke%d" % (k, i), parent)
        ks = drift(i)
        keys(e, "location", DRIFT, e.name, [(a, (-(1.2 + 10 * t), .30 * sin(7 * i + 5 * t + k), .25 * cos(3 * i + 4 * t + k))) for a, t in ks])
        keys(e, "scale", DRIFT, e.name, [(a, (.75 + 2.0 * t,) * 3) for a, t in ks])
        R = np.linalg.qr(np.random.default_rng(10 * k + i).standard_normal((3, 3)))[0]
        o = quads("Fire_%d_cloud%d" % (k, i), [(np.zeros(3), R[j], R[(j + 1) % 3], (0, 0, 1, 1)) for j in range(3)], "OV10_FireSmoke_%d" % i, e)
        get_edm_props(o).OPACITY_VALUE_ARG = DRIFT
        n += 12
    return n


def finish(linked):
    """dopo la creazione delle mesh: materiali ED, opacita' con la grandezza (fiamme) e con la fase (fumo)"""
    def setup(name, pairs, fresnel, ks):
        mat = bpy.data.materials[name]
        g = linked(mat, pairs)
        g.transparency, g.shadow_caster = 'ALPHA_BLENDING', 'SHADOW_CASTER_NO'
        g.inputs["Opacity Fresnel Factor"].default_value, g.inputs["Opacity Fresnel Power"].default_value = fresnel
        s = g.inputs["Opacity Value"]
        for a, v in ks:
            s.default_value = v
            s.keyframe_insert("default_value", frame=100 * (1 + a))
        s.default_value = 1.0
        for fc in mat.node_tree.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        return g
    pairs = [("ov10d_open_flame_diff", "Color", "Base Color"), ("ov10d_open_flame_diff", "Alpha", "Base Alpha*"), ("ov10d_open_flame_glow", "Color", "Emissive")]
    setup("OV10_Fire", pairs, (1.5, 1.5), [(0, 0.0), (.25, .75), (1, 1.0)]).inputs["Emissive Value"].default_value = GLOW
    for i in range(PUFFS):                          # un materiale per nuvola: l'opacita' animata sta nel materiale
        if bpy.data.materials.get("OV10_FireSmoke_%d" % i):
            pairs = [("ov10d_open_firesmoke", "Color", "Base Color"), ("ov10d_open_firesmoke", "Alpha", "Base Alpha*")]
            setup("OV10_FireSmoke_%d" % i, pairs, (1.6, 1.0), [(a, float(np.interp(t, [0, .10, .4, 1], [0, .90, .60, 0]))) for a, t in drift(i)])


def build(level):
    """fino al livello 3 (5 km); la visibilita' spegne del tutto le mesh a fuoco spento"""
    import damage
    from objects_custom_props import get_edm_props
    if level > 3:
        return
    images()
    for n in ["OV10_Fire"] + ["OV10_FireSmoke_%d" % i for i in range(0, PUFFS, 1 if level < 3 else 2)]:
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
        m.use_nodes = True
    shown = total = 0
    for j, (k, at, smoking) in enumerate(SOURCES):
        tag = "Fire_%d%s" % (k, "ab"[j % 2] if k < 2 else "")
        on = damage.gate(ARG[k], {-1: False, .02: True}, tag + "_on", [])
        on.location = at
        roll, turn = empty(tag + "_roll", on), None
        keys(roll, "rotation_euler", PLANE, roll.name, [(q / 8, (pi * q / 8, 0, 0)) for q in range(-8, 9)])      # chiavi fitte: con due sole a 360 gradi il verso e' ambiguo
        turn = empty(tag + "_turn", roll)
        keys(turn, "rotation_euler", ANGLE, turn.name, [(q / 8, (0, pi * q / 8, 0)) for q in range(9)])
        grow = empty(tag + "_grow", turn)
        keys(grow, "scale", ARG[k], grow.name, [(0, (.35,) * 3), (.25, (.55,) * 3), (1, (1,) * 3)])
        long = empty(tag + "_long", grow)
        keys(long, "scale", STRETCH, long.name, [(0, (.75, 1, 1)), (1, (1.25, 1.0, .65))])
        keys(long, "location", STRETCH, long.name, [(0, (0, 0, 0)), (1, (0, 0, .42))])                         # in volo corre sopra la trave, piu' bassa: dove una carta la attraversa il bordo e' netto
        for f, Q in enumerate(cloud((28, 24, 14, 8)[level], 20 + j)):
            fr = damage.gate(FRAME, {-1: f == 0, **({f / N - .01: True} if f else {}), **({(f + 1) / N - .01: False} if f < N - 1 else {})}, "%s_f%d" % (tag, f), [], long)
            o = quads("%s_flame%d" % (tag, f), Q, "OV10_Fire", fr)
            get_edm_props(o).OPACITY_VALUE_ARG = ARG[k]
            total += damage.tris(o)
        shown += damage.tris(o)
        if smoking:
            s = empty(tag + "_smoke", grow)
            keys(s, "scale", STRETCH, s.name, [(0, (.6,) * 3), (1, (1,) * 3)])
            m = smoke(k, s, level)
            shown, total = shown + m, total + m
    print("FUOCO livello %d: triangoli in vista con quattro fuochi %d, nel file %d" % (level, shown, total))
