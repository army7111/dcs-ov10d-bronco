"""
Particolari dell'esterno dell'OV-10D: eliche, luci, piloni, mitragliatrici, visore. Chiamato da build_exterior.py (X).

Fonti: NATOPS NAVAIR 01-OV10D-1 fig. 1-1 (p014-p015; pianta 74.3 px/m, fianco 101.2, travi 117.6), fig. 1-6 (p021; 54.5 px/m, fronte 55.7),
fig. 8-1 (p182), testo 1-11, 1-15, 1-34, 1-37, 8-1; NR70H-570 pag. A3-3 e A3-4 (stazione alare W.S. 166.00 = 4.216 m, incidenza 3 gradi).
Quote P(s, y, h) come in build_exterior.py. Le STIME sono segnate dove stanno.
"""
from math import sin, cos, tan, pi, radians, atan, hypot, copysign
from mathutils import Vector, Matrix
import bpy, os

# ------------------------------------------------------------------ superfici aperte e fogli
def shell(X, name, rings, material, inward=False, closed=True, smooth=40):
    """pelle tra anelli di punti Blender, senza chiusure; normali verso fuori (o verso l'asse con inward)"""
    n, m = len(rings[0]), len(rings)
    v = [p for r in rings for p in r]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n if closed else n - 1)]
    a, b, c = (Vector(v[i]) for i in f[0][:3])
    ctr = sum((Vector(p) for p in rings[0] + rings[1]), Vector()) / (2 * n)
    if ((b - a).cross(c - a).dot((a + c) / 2 - ctr) < 0) != inward:
        f = [tuple(reversed(q)) for q in f]
    return X.new_object(name, v, f, material, smooth_angle=smooth, recalc=False)


def sheet(X, name, front, back, material, smooth=40):
    """lamiera con spessore: due griglie uguali e i quattro bordi (solido chiuso)"""
    m, n = len(front), len(front[0])
    v = [p for g in (front, back) for r in g for p in r]
    q = lambda k, r, c: k * m * n + r * n + c
    f = [(q(k, r, c), q(k, r, c + 1), q(k, r + 1, c + 1), q(k, r + 1, c)) for k in (0, 1) for r in range(m - 1) for c in range(n - 1)]
    e = [(0, c) for c in range(n)] + [(r, n - 1) for r in range(1, m)] + [(m - 1, c) for c in range(n - 2, -1, -1)] + [(r, 0) for r in range(m - 2, 0, -1)]
    f += [(q(0, *a), q(0, *b), q(1, *b), q(1, *a)) for a, b in zip(e, e[1:] + e[:1])]
    return X.new_object(name, v, f, material, smooth_angle=smooth)


# ------------------------------------------------------------------ eliche
# (raggio, corda, spessore relativo). Pala in vetroresina del D [1-15; foto 155494 n. 17, 43, 45; Cherry Point 1984, CV-60 1985]: codolo tondo, manicotto largo con lo spigolo
# quasi quadrato subito fuori dall'ogiva, corda quasi costante, punta tonda. Corde dal rapporto col diametro dell'ogiva: STIMA +-2 cm; spessori STIMA.
# Lo scalino a r 0.36 e' il bordo della fascia esterna del manicotto.
BLADE = [(0.15, 0.090, 0.95), (0.22, 0.090, 0.95), (0.247, 0.092, 0.93), (0.251, 0.178, 0.36), (0.257, 0.195, 0.30), (0.34, 0.205, 0.245), (0.360, 0.208, 0.230), (0.362, 0.206, 0.212),
         (0.45, 0.220, 0.170), (0.60, 0.225, 0.135), (0.80, 0.225, 0.105), (0.95, 0.220, 0.090), (1.10, 0.213, 0.078), (1.20, 0.200, 0.068), (1.235, 0.185, 0.066),
         (1.262, 0.160, 0.064), (1.281, 0.120, 0.064), (1.291, 0.072, 0.070), (1.295, 0.030, 0.100)]
AXIS = 0.42                                          # asse del passo in frazione di corda: nelle foto il codolo esce poco avanti del mezzo del manicotto. In bandiera il bordo d'uscita resta 3 cm davanti alla cappottatura
BANDS = (0.185, 0.135, 0.055)                        # punta: bianco interno, rosso, bianco esterno, distanze dalla punta [CV-60 1985]
# angolo della pala a 0.75 R con l'argomento 413/414 a -1, 0, +1. Il manuale non da' angoli: STIMA (0 = volo: a 100 m/s l'angolo di avanzamento
# vale 26 gradi; bandiera quasi 90; inversione appena oltre il piano)
BETA_REV, BETA_FLY, BETA_FEA = -12.0, 25.0, 87.0


def beta(r, R):
    """svergolamento a passo geometrico costante [STIMA], al massimo 50 gradi al calettamento"""
    return min(degrees_(atan(0.75 * R * tan(radians(BETA_FLY)) / r)), 50.0)


def degrees_(a): return a * 180 / pi


def blade_section(c, t, n=9):
    """profilo chiuso in frazioni di corda: tondo se t e' alto (codolo), altrimenti NACA simmetrico con bordo d'uscita smussato"""
    from build_exterior import naca_yt
    xs = [(1 - cos(pi * i / n)) / 2 for i in range(n + 1)]
    k = min(max((t - 0.25) / 0.45, 0), 1)
    half = [k * 0.5 * t * (1 - (2 * x - 1) ** 2) ** 0.5 + (1 - k) * max(naca_yt(t, x), 0.006 * min(x, 1 - x + 0.3)) for x in xs]
    return [((x - 0.5) * k * c + (x - AXIS) * (1 - k) * c, h * c) for x, h in zip(xs, half)] + \
           [((x - 0.5) * k * c + (x - AXIS) * (1 - k) * c, -h * c) for x, h in reversed(list(zip(xs, half))[1:-1])]


def propeller(X, side, sy, hub, spinner, dark, blur):
    """pale svergolate con passo variabile (413 sinistra, 414 destra) e disco per l'elica veloce (475, 476). Le scie graduali e la serie mossa dalla DLL: prop_blur.py
    Le due eliche sono speculari: la sinistra gira in senso orario vista da dietro [1-15; il verso di osservazione e' una deduzione]"""
    R, kids = X.PROP_R, [spinner]
    for k in range(3):
        ang = radians(90 + 120 * k)
        radial, tang = Vector((0, cos(ang), sin(ang))), Vector((0, -sin(ang), cos(ang)))
        move = tang * sy                             # verso in cui avanza la pala
        rows = []
        for r, c, t in BLADE:
            b = radians(beta(r, R))
            chord = -move * cos(b) + Vector((-1, 0, 0)) * sin(b)              # dal bordo d'attacco a quello d'uscita
            thick = chord.cross(radial)
            thick = thick if thick.x > 0 else -thick
            skew = 0.04 * min(max((0.34 - r) / 0.08, 0), 1) * (r > 0.23)         # lo spigolo del manicotto e' obliquo: 4 cm piu' vicino all'ogiva al bordo d'attacco [foto 17 e 45]
            rows.append([hub + radial * (r + skew * x / 0.195) + chord * x + thick * z for x, z in blade_section(c, t)])
        blade = X.ruled(f"Prop_{side}_blade{k + 1}", rows, dark, smooth_angle=50)
        root = bpy.data.objects.new(f"PropRoot_{side}_{k + 1}", None)          # asse Y locale = asse della pala
        bpy.context.scene.collection.objects.link(root)
        root.matrix_world = Matrix.Translation(hub) @ Matrix.Rotation(ang, 4, 'X')
        pit = bpy.data.objects.new(f"PropPitch_{side}_{k + 1}", None)
        bpy.context.scene.collection.objects.link(pit)
        pit.parent = root
        bpy.context.view_layer.update()
        blade.parent = pit
        blade.matrix_parent_inverse = (Matrix.Translation(hub) @ Matrix.Rotation(ang, 4, 'X')).inverted()
        X.animate(pit, 413 if side == "L" else 414, f"PropPitch_{side}_{k + 1}",
                  {-1: sy * (BETA_REV - BETA_FLY), 0: 0, 1: sy * (BETA_FEA - BETA_FLY)}, axis=1)
        kids.append(root)
    import prop_blur
    disc = prop_blur.disc(f"PropBlur_{side}", hub, R, sy, len(prop_blur.N_AT) - 1, blur)
    disc["raggio"] = R
    kids.append(disc)
    return kids


def blur_material(X, tex_dir):
    """atlante delle scie delle eliche (prop_blur.py) e materiale del disco pieno"""
    import prop_blur, texture_paint
    rgb, alpha = prop_blur.paint(X.PROP_R, BLADE, beta, BETA_FEA - BETA_FLY, AXIS, BANDS)
    img = texture_paint.save_image(prop_blur.IMG, rgb, tex_dir, alpha=alpha)
    mat = X.make_material("OV10_PropBlur", (0.05, 0.05, 0.05), 0.0, 0.6, 0.99)
    nt = mat.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nt.links.new(t.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], nt.nodes["Principled BSDF"].inputs["Alpha"])
    return mat


# ------------------------------------------------------------------ luci
# colore: (vetro spento, luce). Tinte STIMA; formazione arancio-rossa [foto 155477, CV-60, Cherry Point, 155470: prima era beige]; i colori delle luci di posizione e d'avvicinamento sono del manuale [1-34] o di regola generale
CELLS = {"red": ((0.30, 0.020, 0.015), (1.0, 0.05, 0.03)), "green": ((0.015, 0.20, 0.09), (0.05, 1.0, 0.42)), "white": ((0.55, 0.57, 0.57), (1.0, 0.97, 0.90)),
         "amber": ((0.36, 0.17, 0.02), (1.0, 0.55, 0.06)), "beacon": ((0.33, 0.025, 0.015), (1.0, 0.08, 0.03)), "form": ((0.50, 0.085, 0.030), (1.0, 0.24, 0.06)),
         "land": ((0.62, 0.65, 0.66), (1.0, 0.96, 0.88))}


def lamp_material(X, tex_dir):
    """un materiale solo: colore spento e luce in due piccole tavolozze; l'intensita' segue l'argomento di ogni oggetto (export_edm.py)"""
    import numpy as np, texture_paint
    off, on = np.zeros((16, 128, 3), np.float32), np.zeros((16, 128, 3), np.float32)
    for i, (a, b) in enumerate(CELLS.values()):
        off[:, i * 16:i * 16 + 16], on[:, i * 16:i * 16 + 16] = a, b
    images = [texture_paint.save_image("ov10d_open_lamps", off, tex_dir), texture_paint.save_image("ov10d_open_lamps_on", on, tex_dir)]
    texture_paint.save_image("ov10d_open_lamps_roughmet", np.ones((16, 16, 3), np.float32) * (1.0, 0.12, 0.0), tex_dir, non_color=True)
    mat = X.make_material("OV10_Lamps", (0.5, 0.5, 0.5), 0.0, 0.12)
    nt, bs = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
    for im, sock in zip(reversed(images), ("Emission Color", "Base Color")):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        nt.links.new(t.outputs["Color"], bs.inputs[sock])
    bs.inputs["Emission Strength"].default_value = 0.0
    return mat


def as_lamp(o, cell, arg, mat):
    """vetro di una luce: materiale luminoso, colore dalla tavolozza, argomento che la accende"""
    o.data.materials.clear()
    o.data.materials.append(mat)
    uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    u = (list(CELLS).index(cell) + 0.5) / 8
    for d in uv.data:
        d.uv = (u, 0.5)
    o["emissive_arg"] = arg
    return o


def drop(X, name, s0, sm, s1, y, h, ry, rh, mat):
    """goccia: punta davanti s0, massima sezione in sm, coda s1"""
    prof = [(s0 + (sm - s0) * (1 - cos(pi / 2 * i / 5)), sin(pi / 2 * i / 5)) for i in range(6)]
    prof += [(sm + (s1 - sm) * i / 5, cos(pi / 2 * i / 5) ** 0.8) for i in range(1, 6)]
    return X.loft(name, [(s, h + rh * k, h - rh * k, ry * k, 2.0) for s, k in prof], y0=y, material=mat, n_pts=16, sub=1)


def dome(X, name, c, r, k, mat, up=1, n=20):
    """calotta di raggio r e altezza k sul punto (s, y, h)"""
    v, f = [X.P(c[0], c[1], c[2] + up * k)], []
    for a in (0.35, 0.7, 0.95, 1.2, pi / 2):
        v += [X.P(c[0] + r * sin(a) * cos(2 * pi * i / n), c[1] + r * sin(a) * sin(2 * pi * i / n), c[2] + up * k * cos(a)) for i in range(n)]
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + q * n + i, 1 + q * n + n + i, 1 + q * n + n + (i + 1) % n, 1 + q * n + (i + 1) % n) for q in range(4) for i in range(n)]
    if (Vector(v[1]) - v[0]).cross(Vector(v[2]) - v[0]).z * up < 0:
        f = [tuple(reversed(q)) for q in f]
    return X.new_object(name, v, f, mat, recalc=False)


def side_y(X, stations, s, h):
    """semilarghezza del guscio (loft) alla stazione s e quota h"""
    top, bot, w, e, *lo = X.section_at(stations, s)
    q = h - (top + bot) / 2
    k = lo[0] if lo and q < 0 else e
    return w * (1 - min(abs(q) / ((top - bot) / 2), 1) ** k) ** (1 / k)


def plates(X, name, stations, y0, sides, s0, s1, h, hh, mat, off=0.003):
    """piastrine a filo del fianco, sporgenti di 3 mm"""
    v, f = [], []
    for sd in sides:
        o = len(v)
        ss = [s0, s0 + 0.004] + [s0 + (s1 - s0) * k / 4 for k in (1, 2, 3)] + [s1 - 0.004, s1]
        zs = [h - hh / 2, h - hh / 2 + 0.004, h, h + hh / 2 - 0.004, h + hh / 2]
        for i, s in enumerate(ss):
            for j, z in enumerate(zs):
                rim = i in (0, len(ss) - 1) or j in (0, 4)
                v.append(X.P(s, y0 * sd + sd * (side_y(X, stations, s, z) + (-0.001 if rim else off)), z))
        for i in range(len(ss) - 1):
            for j in range(4):
                q = (o + i * 5 + j, o + i * 5 + j + 1, o + i * 5 + j + 6, o + i * 5 + j + 5)
                a, b, c = (Vector(v[k]) for k in q[:3])
                f.append(q if (b - a).cross(c - a).y * sd > 0 else tuple(reversed(q)))
    return X.new_object(name, v, f, mat, recalc=False)


# posizioni pubblicate al Lua (contratto cap. 7): centro dei vetri
TIP_LIGHT = (4.65, 20.0)                             # stazione, e gradi sopra la linea media sul tondo dell'estremita': viene P(4.65, 6.04, 2.52) [155494 n. 52 e 89; +-3 cm]
TAIL_LIGHT = (12.205, 2.146, 4.256)                  # in punta alla testa della deriva, che sta sul lato interno
BEACON_UP = (11.05, 0.0, 4.455)
BEACON_LOW = (3.68, 0.0, 0.83)


def tip_drop(X, name, sy, half, ry, up, mat, sink=.010):
    """goccia sdraiata sul tondo dell'estremita' alare: mezza lunghezza half, mezza larghezza ry, sporgenza up; segue la pelle (surfaces.tip_at)"""
    import surfaces as sf
    F = sf.Foil(X, X.WING_LE_S, X.WING_CHORD, X.WING_H, 0.15, 0.02)
    s0, a0 = TIP_LIGHT
    rows, n, m = [], 14, 11
    for i in range(1, m):
        u = -cos(pi * i / m)
        w = (u + .30) / (.70 if u < -.30 else 1.30)                                # sezione massima al 35%: davanti tonda, coda affusolata
        k = (1 - w * w) ** .5 if u < -.30 else (1 - w * w) ** .75
        x = F.x(s0 + u * half)
        s, y, h = sf.tip_at(F, x, a0)
        o = Vector((0, sf.tip_at(F, x, a0, 1.0)[1] - y, sf.tip_at(F, x, a0, 1.0)[2] - h))                                # verso fuori
        t = Vector((0, -o.z, o.y))
        rows.append([X.P(s, sy * p.y, p.z) for p in (Vector((0, y, h)) + t * ry * k * cos(2 * pi * j / n) + o * (sin(2 * pi * j / n) * (up * k if j <= n // 2 else sink)) for j in range(n))])
    return X.ruled(name, rows, mat, smooth_angle=60)


def lights(X, fus, boom, body, lamp):
    """luci esterne [fig. 1-1 n. 26, 29, 36, 42, 49, 52, 53; fig. 1-6]. Argomenti: contratto cap. 2"""
    for side, sy, cell, arg in (("L", 1, "red", 190), ("R", -1, "green", 191)):
        tip_drop(X, f"WingTipBase_{side}", sy, .094, .036, .010, body)
        as_lamp(tip_drop(X, f"Lamp_tip_{side}", sy, .080, .0275, .030, lamp), cell, arg, lamp)
    # bianca di coda: solo sulla punta della deriva sinistra [n. 52, "LEFT ONLY"]
    s, y, h = TAIL_LIGHT
    as_lamp(drop(X, "Lamp_tail", s - 0.035, s - 0.005, s + 0.025, y, h, 0.024, 0.024, lamp), "white", 192, lamp)
    # anticollisione: carenatura a goccia e calotta rossa. Lunghezze dalla figura, altezza di quella superiore STIMA
    s, y, h = BEACON_UP
    drop(X, "BeaconFairing_up", 10.86, 11.02, 11.27, 0, 4.375, 0.068, 0.050, body)
    as_lamp(dome(X, "Lamp_beacon_up", (s, 0, 4.418), 0.045, 0.062, lamp), "beacon", 193, lamp)
    s, y, h = BEACON_LOW
    drop(X, "BeaconFairing_low", 3.51, 3.65, 3.84, 0, 0.920, 0.068, 0.075, body)
    as_lamp(dome(X, "Lamp_beacon_low", (s, 0, 0.852), 0.046, 0.055, lamp, up=-1), "beacon", 194, lamp)
    # formazione: fianco esterno delle travi e i due lati del muso; un oggetto solo, un argomento
    a = plates(X, "Lamp_form", boom, X.BOOM_Y, (1, -1), 8.300, 8.430, 2.155, 0.035, lamp)
    b = plates(X, "tmp_form", fus, 0.0, (1, -1), 0.695, 0.800, 1.210, 0.065, lamp)
    with bpy.context.temp_override(active_object=a, object=a, selected_objects=[a, b], selected_editable_objects=[a, b]):
        bpy.ops.object.join()
    as_lamp(a, "form", 200, lamp)
    as_lamp(bpy.data.objects["Nose_lamp_lens"], "land", 208, lamp)


# ------------------------------------------------------------------ scarichi: soppressore infrarosso, nacelle.py


# ------------------------------------------------------------------ piloni
INC = tan(radians(3.0))                              # carichi paralleli alla fusoliera, ala calettata a +3 gradi [A3-4]; fig. 1-6 fianco misura 4 +-1


def pylon(X, name, y, t, levels, mat, tail=0.25, bevel=0.005, knee=None):
    """pilone profilato: bordo d'attacco tondo, ultimo quarto rastremato, spigolo basso smussato.
    levels = [(s davanti, s dietro, funzione h(s)), ...] dall'alto in basso; knee = stazione dove il ventre cambia pendenza"""
    def ring(sf, sa, hf, shrink=0.0):
        r = t / 2 - shrink
        half = [(sf + shrink + r * (1 - cos(pi / 2 * i / 4)), r * sin(pi / 2 * i / 4)) for i in range(5)]
        c = sa - (sa - sf) * tail
        half += [(knee or sf + (c - sf) * 0.55, r), (c, r), ((c + sa) / 2, r * 0.68), (sa - shrink, r * 0.16)]
        return [X.P(s, y + d, hf(s)) for s, d in half] + [X.P(s, y - d, hf(s)) for s, d in reversed(half[1:])]
    sf, sa, hf = levels[-1]
    rows = [ring(*q) for q in levels[:-1]] + [ring(sf, sa, lambda s: hf(s) + bevel), ring(sf, sa, hf, bevel)]
    return X.ruled(name, rows, mat, smooth_angle=30)


def rack(X, name, s, y, h, low, lugs, braces, mat, w=0.075, slope=0.0):
    """aggancio sotto il pilone: striscia, ganci alla distanza del manuale, controventi con piattello, piede d'espulsione.
    s, h = punto d'attacco del carico; low = quota del ventre del pilone in s; lugs = distanze tra i ganci; braces = stazioni dei controventi;
    slope = pendenza del ventre (dh/ds)"""
    import gear
    G = gear.Mesh(X)
    z = lambda q, d: h + (q - s) * slope + d
    e = max(lugs) / 2 + 0.019
    s0, s1 = min(min(braces) - 0.06, s - e), max(max(braces) + 0.06, s + e)
    G.plate([(s0, z(s0, low - h + 0.012)), (s1, z(s1, low - h + 0.012)), (s1 - 0.012, z(s1, 0.004)), (s0 + 0.012, z(s0, 0.004))], y - 0.025, y + 0.025)
    for d in lugs:                                    # ganci
        for k in (-1, 1):
            q = s + k * d / 2
            G.tube((q - 0.022, y, z(q, 0.016)), (q + 0.022, y, z(q, -0.006)), [(0, 0.010), (0.5, 0.013), (1, 0.008)], 8)
    for q in braces:                                  # controventi [bracci e piattelli: STIMA]
        for k in (-1, 1):
            G.tube((q, y + k * 0.015, z(q, 0.022)), (q, y + k * w, z(q, 0.004)), [(0, 0.012), (1, 0.009)], 8)
            G.tube((q, y + k * w, z(q, 0.014)), (q, y + k * (w + 0.004), z(q, -0.012)), [(0, 0.007), (0.75, 0.007), (0.76, 0.018), (1, 0.018)], 10)
    G.tube((s, y, h + 0.02), (s, y, h - 0.004), 0.020, 12)
    return G.out(name, mat)


LUG14, LUG30 = 14 * 0.0254, 30 * 0.0254              # sponsoni e ali 14 in, ventrale 14 e 30 in [NATOPS 8-1]
VENT, LUG = (4.295, 2.10), (4.72, 2.33)              # bocca del tubo e centro delle orecchie del pilone alare (s, h)
WS166 = 4.216                                        # NR70H-570 A3-3, revisione A4: "WS 166.00 (WAS) WS 162.8"; pianta del D fig. 1-1 circa 4.05, fig. 1-6 4.16-4.20


def wing_low(X, s):
    x = min(max((s - X.WING_LE_S) / X.WING_CHORD, 0.0), 1.0)
    return X.WING_H + X.WING_CHORD * (X.naca_yc(0.02, 0.4, x) - X.naca_yt(0.15, x))


def wing_pylon(X, side, sy, body, dark):
    """stazioni 6 e 7. Sagoma dal fianco di fig. 1-6 e dalla pianta di fig. 1-1: davanti s 4.26 in basso e 4.46 all'ala, dietro 5.78, ventre che sale
    verso coda da s 5.25; spessore 0.07; controventi a s 4.64 e 5.21. Attacco P(5.05, 4.216, 1.95). Bordo d'uscita alto 0.155 m, tubo di sfiato e orecchie
    d'attacco dalle foto del 155494 n. 47, 53, 81 (+-3 cm)"""
    y = sy * WS166
    top = lambda s: wing_low(X, s) + 0.012
    low = lambda s: 1.968 + (s - 5.05) * INC if s <= 5.25 else 1.968 + 0.20 * INC + (s - 5.25) / 0.53 * (wing_low(X, 5.78) - 0.155 - 1.968 - 0.20 * INC)
    mid = lambda k: (lambda s: top(s) + (low(s) - top(s)) * k)
    pylon(X, f"WingPylon_{side}", y, 0.070, [(4.46, 5.78, top), (4.36, 5.78, mid(0.5)), (4.26, 5.78, low)], body, knee=5.25)
    rack(X, f"WingPylon_{side}_rack", 5.05, y, 1.95, 1.968, (LUG14,), (4.64, 5.21), dark, slope=INC)
    X.connector(f"WingPylon_{side}", X.P(5.05, y, 1.95))
    import gear
    G = gear.Mesh(X)
    n, sv, hv = 14, VENT[0], VENT[1]                 # tubo di sfiato che esce dal bordo d'attacco, con il foro
    G.rings([[X.P(s, y + r * cos(2 * pi * i / n), hv + r * sin(2 * pi * i / n)) for i in range(n)] for s, r in ((sv + .11, .0125), (sv + .001, .0125), (sv, .0115), (sv, .0100), (sv + .03, .0095))])
    for k in (1, -1):                                # orecchie: linguetta ad angoli tondi contro la pelle dell'ala, bullone verso l'esterno
        h = wing_low(X, LUG[0])
        ear = [(LUG[0] + .030, h + .012), (LUG[0] + .030, h - .012)] + [(LUG[0] + e * .012 + .018 * cos(radians(a)), h - .012 + .018 * sin(radians(a))) for e, q in ((1, (0, -45, -90)), (-1, (-90, -135, -180))) for a in q] + [(LUG[0] - .030, h + .012)]
        ya, yb = sorted((y + k * .030, y + k * .062))
        G.plate(ear[:1] + ear[2:], ya, yb)
        G.tube((LUG[0], y + k * .060, h - .010), (LUG[0], y + k * .070, h - .010), [(0, .0125), (.35, .0125), (.36, .0085), (.9, .0085), (1, .0065)], 6)
    G.out(f"WingPylon_{side}_fit", body)


def gun(X, name, y, h, dark):
    """M60C: canna, rompifiamma con cinque fessure e foro, cilindro dei gas sotto la canna, anello scuro all'uscita dallo sponsone.
    Volata a s 3.60 (x 1.40 in OV-10D.lua). Cilindro dei gas, fascette e collare misurati su TACMAN 1992 fig. 4-10 (lunghezza 43.5 in); forma del rompifiamma STIMA"""
    import gear
    G = gear.Mesh(X)
    G.tube((3.70, y, h), (4.44, y, h), [(0, 0.010), (0.054, 0.010), (0.060, 0.0135), (1, 0.0135)], 14)      # tratto grosso da s 3.74
    zg = h - 0.028
    G.tube((3.74, y, zg), (4.44, y, zg), [(0, 0.006), (0.016, 0.011), (1, 0.011)], 10)                     # cilindro dei gas
    G.tube((3.935, y, zg), (3.960, y, zg), [(0, 0.0125), (0.15, 0.015), (0.85, 0.015), (1, 0.0125)], 12)   # collare
    for a, b in ((3.81, 3.83), (3.86, 3.88)):        # fascette attorno a canna e cilindro
        G.rings([[X.P(s, y + r * cos(t), (h if t < pi else zg) + r * sin(t)) for r in (0.0160,) for t in [pi * i / 7 for i in range(8)] + [pi + .001 + (pi - .002) * i / 7 for i in range(8)]] for s in (a, b)])
    for k in range(5):                               # rebbi del rompifiamma
        a = 2 * pi * k / 5
        ring = lambda s, r0, r1: [X.P(s, y + r * cos(b), h + r * sin(b)) for r, b in ((r0, a - .42), (r1, a - .46), (r1, a), (r1, a + .46), (r0, a + .42), (r0, a))]
        G.rings([ring(3.600, 0.0085, 0.0145), ring(3.604, 0.008, 0.015), ring(3.69, 0.007, 0.0135)])
    G.tube((3.683, y, h), (3.715, y, h), [(0, 0.0135), (0.5, 0.0145), (1, 0.011)], 14)
    G.out(name, dark)
    n = 14                                           # foro: tubetto interno e fondo
    rr = [[X.P(s, y + 0.0070 * cos(2 * pi * i / n), h + 0.0070 * sin(2 * pi * i / n)) for i in range(n)] for s in (3.602, 3.682)]
    shell(X, name + "_bore", rr, dark, inward=True)
    X.connector(name, X.P(3.60, y, h))


# ------------------------------------------------------------------ visore e schermo FLIR, semplificati, solo per la vista da fuori
def hood(X, mat):
    """palpebra vista da fuori: dal cruscotto anteriore scende fin sotto il parabrezza [profilo STIMA]. Oggetto a parte: in prima persona c'e' quella dell'abitacolo"""
    rows = []
    for s, h, w in ((1.235, 1.660, .235), (1.30, 1.735, .270), (1.38, 1.835, .295), (1.46, 1.920, .308), (1.54, 1.970, .314), (1.62, 1.992, .318), (1.685, 1.996, .320), (1.700, 1.984, .318), (1.700, 1.966, .316)):
        top = [(w * k / 6, h - .030 * abs(k / 6) ** 4) for k in range(-6, 7)]
        rows.append([X.P(s, y, z) for y, z in [(-w - .012, min(h - .10, 1.80))] + top + [(w + .012, min(h - .10, 1.80))]])
    n = len(rows[0])
    v = [p for r in rows for p in r]
    f = [X.oriented(v, (k * n + i, k * n + i + 1, k * n + n + i + 1, k * n + n + i), (0, 0, 1) if 0 < i < n - 2 else (0, -1 if i == 0 else 1, .2)) for k in range(len(rows) - 2) for i in range(n - 1)]
    k = len(rows) - 2
    f += [X.oriented(v, (k * n + i, k * n + i + 1, k * n + n + i + 1, k * n + n + i), (-1, 0, 0)) for i in range(n - 1)]
    return X.new_object("CockpitHood", v, f, mat, smooth_angle=50, recalc=False)


def sight(X, ibox, mat):
    """il visore pende dall'arco del parabrezza e sulla palpebra c'e' lo schermo FLIR [NATOPS fig. 8-1 A, fig. 1-2]. Misure del modello d'abitacolo:
    pannello dell'arco s 1.655-1.675 h 2.335-2.385; schermo s 1.514-1.634 h fino a 2.082. Il resto STIMA. In prima persona sparisce con il 114"""
    ibox("Cp_sight_panel", 1.655, 1.675, -0.123, 0.123, 2.328, 2.388)
    ibox("Cp_sight_neck", 1.690, 1.750, -0.035, 0.035, 2.285, 2.350)
    X.cylinder("Cp_sight_drum", X.P(1.72, -0.050, 2.265), X.P(1.72, 0.050, 2.265), 0.042, mat, n=16)
    for k in (-1, 1):
        ibox(f"Cp_sight_side{k}", 1.685, 1.765, *sorted((k * 0.054, k * 0.064)), 2.150, 2.265)
    ibox("Cp_sight_lamp", 1.690, 1.750, -0.027, 0.027, 2.100, 2.152)
    ibox("Cp_sight_flir", 1.514, 1.634, -0.074, 0.062, 1.982, 2.082)
