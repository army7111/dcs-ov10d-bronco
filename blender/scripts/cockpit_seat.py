"""
Cuscini e cinghie dei due sedili, solo nel modello dell'abitacolo: visti da un palmo il sedile importato (prep_seat.py) aveva la trama sgranata e le cinghie informi.
Dal sedile importato restano vasca, struttura, poggiatesta, anello d'eiezione e paracadute; cuscini e cinghie sono fatti qui, con una trama di tela e una di nastro
ripetibili a 8 pixel per millimetro. Forme e posti: foto di fronte e di tre quarti della fig. 1-20 (blender/import/riferimenti/sedile_*.png). Le misure sono prese in
proporzione alla vasca [STIMA]. Colori: cuscini grigio-azzurro chiaro, cinghie grigie [reference/foto_cockpit_sedile.md]; l'azzurro e' appena accennato, perche' la luce
del cielo di DCS in ombra lo carica gia' molto [STIMA].
"""
import bpy, bmesh
import numpy as np
from math import sin, cos, pi, radians, sqrt, exp
from mathutils import Vector, Matrix, noise
import build_exterior as bx
C = None
CLOTH, WEB = 0.256, 0.064                           # metri coperti da una ripetizione della tela e del nastro
FACE = ((1.480, 2.343), (1.54, 2.336), (1.60, 2.327), (1.66, 2.326), (1.72, 2.338), (1.78, 2.357), (1.84, 2.377), (1.90, 2.402), (1.95, 2.436), (1.975, 2.455))      # (h, s) del davanti del cuscino di schiena, in mezzeria
W0, H0, H1, BACK = 0.153, 1.512, 1.962, 2.515       # mezza larghezza, fondo, cima e retro del cuscino di schiena


# ------------------------------------------------------------------ texture
def textures(tex_dir):
    import texture_paint as tp
    rng = np.random.default_rng(20)

    def cloud(n, k):
        """rumore ripetibile a k celle per lato"""
        g = rng.random((k, k)); x = np.arange(n) * k / n; i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); j = (i + 1) % k
        a = g[i][:, i] * (1 - f) + g[i][:, j] * f; b = g[j][:, i] * (1 - f) + g[j][:, j] * f
        return (a * (1 - f[:, None]) + b * f[:, None]).astype(np.float32)

    def maps(name, h, col, rough, k):
        gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k          # riga 0 in basso: gy = pendenza verso l'alto dell'immagine
        n = 1 / np.sqrt(gx * gx + gy * gy + 1)
        tp.save_image(name, col.clip(0, 1), tex_dir)
        tp.save_image(name + "_normal", np.stack([-gx * n * .5 + .5, gy * n * .5 + .5, n * .5 + .5], 2), tex_dir, non_color=True)      # DirectX: verde verso il basso
        tp.save_image(name + "_roughmet", np.stack([.55 + .45 * h, rough, np.zeros_like(h)], 2)[::2, ::2], tex_dir, non_color=True)
    # tela: ordito e trama a fili di 1 mm, uno sopra e uno sotto
    N, T = 2048, 256
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) * T / N
    ix, iy = x.astype(int) % T, y.astype(int) % T
    wx, wy = np.abs(np.sin(x * pi)), np.abs(np.sin(y * pi))
    over = (ix + iy) % 2 == 0
    h = np.where(over, wx * (.6 + .4 * wy), wy * (.6 + .4 * wx))
    tone = np.where(over, rng.normal(1, .022, T)[ix], rng.normal(1, .022, T)[iy])
    big, mid = cloud(N, 5), cloud(N, 21)
    v = (.68 + .32 * h) * tone * (1 + (big - .5) * .16 + (mid - .5) * .10)
    c = np.array((.500, .515, .525), np.float32) * v[:, :, None] * 1.12
    c += (np.array((.30, .29, .26), np.float32) - c) * (np.clip(big * .6 + mid * .5 - .66, 0, 1) * .9)[:, :, None]          # sporco d'uso
    maps("ov10d_seat_cloth", h, c, .80 + .12 * (1 - h), 1.0)
    # nastro di 45 mm: coste per il lungo e due cuciture; u = traverso, v = lungo
    N = 1024
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    r, t = np.abs(np.sin(x * 24 * pi)) ** .5, np.abs(np.sin((y * 64 + (np.floor(x * 24) % 2) * .5) * pi)) ** .5
    h = r * (.55 + .45 * t)
    st = np.zeros_like(h)
    for q in (.11, .89):
        st = np.maximum(st, np.clip(1 - np.abs(x - q) / .010, 0, 1) * (np.sin(y * 40 * pi) > -.35))
    v = (.45 + .55 * h) * (1 + (cloud(N, 6) - .5) * .20) * (1 - .30 * np.clip((np.abs(x - .5) - .44) / .06, 0, 1))
    c = np.array((.400, .405, .395), np.float32) * v[:, :, None] * 1.1 + (st * .16)[:, :, None]
    maps("ov10d_seat_web", np.clip(h * .8 + st * .4, 0, 1), c, .72 + .15 * (1 - h), 1.4)


# ------------------------------------------------------------------ geometria
def front(h):
    for (a, s), (b, t) in zip(FACE, FACE[1:]):
        if h <= b: return s + (t - s) * (max(h, a) - a) / (b - a)
    return FACE[-1][1]


def round_off(d, R):
    """arretramento di un bordo tondo di raggio R a distanza d dal bordo"""
    return 0.0 if d >= R else R - sqrt(max(R * R - (R - d) ** 2, 0))


def half(h):
    """mezza larghezza del cuscino di schiena: spalle tonde, fondo appena stretto"""
    v = (h - H0) / (H1 - H0)
    return W0 * (sqrt(max(1 - ((v - .74) / .30) ** 2 * .62, 0)) if v > .74 else sqrt(1 - ((.14 - v) / .14) ** 2 * .22) if v < .14 else 1)


def back_s(y, h):
    """stazione del davanti del cuscino di schiena nel punto (y, h)"""
    v, w = (h - H0) / (H1 - H0), half(h)
    s = front(h) + .016 * (y / W0) ** 2 + round_off(w - abs(y), .040) + round_off(H1 - h, .040) + round_off(h - H0, .030)
    seam = 1.585 - .012 * (1 - (y / W0) ** 2)       # riga di punti in basso [foto di fronte]
    s += .0045 * exp(-((h - seam) / .006) ** 2) + sum(.0045 * exp(-((h - seam) ** 2 + (y - q) ** 2) / .0070 ** 2) for q in (-.115, -.072, -.024, .024, .072, .115))
    for sd in (-1, 1):                              # grinze che si aprono dalle spalle
        dy, dh = sd * .125 - y, H1 - .035 - h
        d = sqrt(dy * dy + dh * dh)
        s += .0040 * sin(9 * np.arctan2(dh, dy * sd + 1e-6)) * exp(-(d - .060) ** 2 / .050 ** 2) * min(d / .03, 1)
    return s + .0042 * noise.noise((y * 20, h * 15, 3.1)) + .0016 * noise.noise((y * 60, h * 45, 9.7))


def solid(name, rows, mat, T, uv, pref=0):
    """superficie a griglia (righe di (s, y, h)) chiusa dietro dai bordi; T porta nelle coordinate del posto, uv dalle quote ai metri di tela"""
    n, m = len(rows), len(rows[0])
    q = [p for r in rows for p in r]
    v = [T(*p) for p in q]
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    edge = [j for j in range(m)] + [i * m + m - 1 for i in range(1, n)] + [(n - 1) * m + j for j in range(m - 2, -1, -1)] + [i * m for i in range(n - 2, 0, -1)]
    f.append(tuple(edge))
    o = bx.new_object(name, v, f, mat, smooth_angle=60)
    return project(o, mat, uv, pref)


def project(o, mat, size, pref=0):
    """tela proiettata sul lato dominante; pref = asse preferito, cosi' le grinze non cambiano lato una faccia si' e una no"""
    me = o.data
    me.materials.clear(); me.materials.append(mat)
    ly = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        ax = max(range(3), key=lambda i: abs(p.normal[i]) * (2.6 if i == pref else 1))
        for li in p.loop_indices:
            w = me.vertices[me.loops[li].vertex_index].co
            ly.data[li].uv = [k / size for k in ((w.y, w.z), (w.x, w.z), (w.y, w.x))[ax]]
    return o


def pad(name, y0, y1, s0, s1, h0, top, mat, T, R=.013):
    """cuscino della seduta: scatola gonfia coi bordi tondi, piu' alta al centro"""
    def grid(a, b):
        k = [0, .06, .22, .5, 1]
        e = [a + R * 1.15 * t for t in k]
        inner = [a + R * 1.15 + (b - a - 2.3 * R) * i / 12 for i in range(1, 12)]
        return e + inner + [b - R * 1.15 * t for t in reversed(k)]
    ys, ss = grid(y0, y1), grid(s0, s1)
    rows = []
    for s in ss:
        r = []
        for y in ys:
            d = min(y - y0, y1 - y, s - s0, s1 - s)
            cr = .006 * sin(pi * (y - y0) / (y1 - y0)) * sin(pi * (s - s0) / (s1 - s0))
            r.append((s, y, top - .006 + cr - round_off(d, R) + .0012 * noise.noise((y * 40, s * 40, 5.5))))
        rows.append(r)
    rows = [[(ss[0], y, h0) for y in ys]] + rows + [[(ss[-1], y, h0) for y in ys]]
    rows = [[(r[0][0], r[0][1], h0)] + r + [(r[-1][0], r[-1][1], h0)] for r in rows]
    return solid(name, rows, mat, T, CLOTH, 2)


def ribbon(path, normals, w, mat, T, name, thick=.0016):
    """nastro largo w lungo i punti (s, y, h), con la sua faccia verso normals"""
    pts, out, uv, L = [Vector(p) for p in path], [], [], 0.0
    fine, nf = [], []
    for i in range(len(pts) - 1):                   # Catmull-Rom
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for q in range(8):
            f = q / 8
            fine.append(0.5 * ((2 * b) + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
            nf.append(Vector(normals[i]).lerp(Vector(normals[i + 1]), f))
    fine.append(pts[-1]); nf.append(Vector(normals[-1]))
    v = []
    for i, p in enumerate(fine):
        t = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        sd = t.cross(nf[i]).normalized()
        n = sd.cross(t).normalized()
        if i: L += (p - fine[i - 1]).length
        for a, d in ((-w / 2, 0), (w / 2, 0), (w / 2, thick), (-w / 2, thick)):
            v.append(p + sd * a + n * d); uv.append(((a + w / 2) / w, L / WEB))
    m = len(fine)
    f = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(m - 1) for j in range(4)] + [(0, 1, 2, 3), tuple((m - 1) * 4 + j for j in (3, 2, 1, 0))]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(T(*p)) for p in v], [], f)
    ly = me.uv_layers.new(name="UVMap")
    for lp in me.loops: ly.data[lp.index].uv = uv[lp.vertex_index]
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=radians(50)); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def frame_at(p, along, n):
    x = Vector(along).normalized(); z = Vector(n); z = (z - x * z.dot(x)).normalized()
    M = Matrix((x, z.cross(x), z)).transposed().to_4x4(); M.translation = Vector(p)
    return M


def buckle(M, T, w, L, latch):
    """fibbia di lamiera: cornice, traversa zigrinata; latch = con la piastra a scatto delle cinghie addominali"""
    import cockpit_tub as ct
    e, parts = .0052, []
    bars = [((-L / 2, -L / 2 + e), (-w / 2, w / 2)), ((L / 2 - e, L / 2), (-w / 2, w / 2)), ((-L / 2, L / 2), (-w / 2, -w / 2 + e)), ((-L / 2, L / 2), (w / 2 - e, w / 2)), ((-.003, .003), (-w / 2, w / 2))]
    if latch: bars.append(((-L / 2 + .002, L / 2 - .012), (-w / 2 + .004, w / 2 - .004)))
    for i, (a, b) in enumerate(bars):
        z = (.0045, .0075) if i >= 4 else (.0010, .0052)
        o = ct.bevel(bx.obox("bk", Matrix.Identity(4), a, b, z, C.MAT), .0010)
        o.data.transform(M)
        for v in o.data.vertices: v.co = T(*v.co)
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        parts.append(C.swatch(o, "metal"))
    return parts


# ------------------------------------------------------------------ taglio e montaggio
def strip(o, inv):
    """toglie le cinghie del sedile importato: le facce che sporgono dai nostri cuscini e il nodo sotto il poggiatesta"""
    bm = bmesh.new(); bm.from_mesh(o.data); kill = []
    im = bpy.data.images["ov10d_seat_diff"]; n = im.size[0]
    px = np.empty(n * im.size[1] * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(im.size[1], n, 4)
    uv = bm.loops.layers.uv.active

    def red(f):
        """la fascia rossa sul fianco resta"""
        u = sum((lp[uv].uv for lp in f.loops), Vector((0, 0))) / len(f.loops)
        r, g, b = px[int(u.y * im.size[1]) % im.size[1], int(u.x * n) % n, :3]
        return r > 1.6 * max(g, b)
    for f in bm.faces:
        s, y, h = inv(o.matrix_world @ f.calc_center_median())
        if 1.93 < h < 2.024 and abs(y) < .150 and s < 2.5215: kill.append(f)
        elif 1.515 < h <= 1.985 and half(min(h, H1)) - .012 < abs(y) < (.154 if y > 0 else .166) and s < 2.505 and not red(f): kill.append(f)          # fianchi del vecchio cuscino
        elif 1.505 < h <= 1.985 and abs(y) < half(min(max(h, H0), H1)) + .012 and s < 2.50 and s > 2.10 and s < back_s(max(min(y, .13), -.13), min(max(h, H0), H1)) + .012: kill.append(f)
        elif h > 1.497 and h < 1.62 and 2.17 < s < 2.42 and abs(y) < .178: kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(o.data); bm.free()
    return len(kill)


def build(mats):
    cloth, web = mats
    for tag, ds, dh, m in (("front", 0.0, 0.0, 1), ("rear", 1.25, 0.10, -1)):           # quello dietro e' specchiato, 1.25 m indietro e 0.10 piu' in alto [mount_seat.py]
        T = lambda s, y, h: bx.P(s + ds, y * m, h + dh)
        inv = lambda w: (5.0 - w.x - ds, w.y * m, w.z + 1.90 - dh)
        n = strip(bpy.data.objects["Seat_" + tag], inv)
        hs = [H0 + (H1 - H0) * i / 72 for i in range(73)]
        rows = []
        for h in hs:
            w = half(h)
            r = [(back_s(w * u, h), w * u, h) for u in (sin(pi / 2 * (-1 + 2 * j / 48)) * .35 + (-1 + 2 * j / 48) * .65 for j in range(49))]
            rows.append([(BACK, -w, h)] + r + [(BACK, w, h)])
        rows = [[(BACK, p[1], H0) for p in rows[0]]] + rows + [[(BACK, p[1], H1) for p in rows[-1]]]
        parts = [solid("cu", rows, cloth, T, CLOTH)]
        for a, b, s0, s1 in ((.080, .184, 2.052, 2.176), (-.184, -.080, 2.052, 2.176), (-.184, .184, 2.172, 2.362)):
            parts.append(pad("cu", a, b, s0, s1, 1.470, 1.517, cloth, T))
        # cinghie delle spalle: escono dalla piastra sotto il poggiatesta, girano sul cuscino e pendono con la fibbia [fig. 1-20, foto di fronte]
        up = lambda y, h, d=.0028: (back_s(y, h) - d, y, h)
        for y0, y1, y2, hb in ((.026, .034, .040, 1.795), (-.026, -.044, -.030, 1.783)):
            path = [(2.524, y0, 2.004), (2.492, y0 * 1.05, 1.992), (2.462, y0 * 1.15, 1.972)] + [up(y0 * 1.15 + (y1 - y0 * 1.15) * q / 3, 1.945 - .045 * q) for q in range(4)] + [up(y2, hb)]
            nn = [(-.35, 0, .94), (-.45, 0, .89), (-.70, 0, .71), (-.85, 0, .5)] + [(-1, 0, .25)] * (len(path) - 4)
            parts.append(ribbon(path, nn, .0445, web, T, "ci"))
            parts.append(ribbon([up(y1 * .98, 1.930, .0052), up(y1, 1.895, .0060), up(y1, 1.862, .0058)], [(-1, 0, .3)] * 3, .0445, web, T, "ci"))       # lembo cucito della regolazione
            b = Vector(path[-1]); a = Vector(path[-2])
            parts += buckle(frame_at(b + (b - a).normalized() * .001 + Vector((-.0022, 0, 0)), b - a, (-1, 0, .2)), T, .058, .040, False)
        # cinghie addominali: dai lati, posate sul cuscino, con la fibbia verso il centro
        top = lambda s, y, d=.0022: (s, y, 1.5125 + d)
        for sd, s1, y1 in ((1, 2.262, .052), (-1, 2.268, -.060)):
            path = [(2.420, sd * .176, 1.530), (2.385, sd * .172, 1.524), (2.345, sd * .150, 1.5185), top(2.312, sd * .122), top(2.290, sd * .095), top(s1, y1)]
            parts.append(ribbon(path, [(0, -sd * .5, .86), (0, -sd * .35, .94), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1)], .0445, web, T, "ci"))
            b, a = Vector(path[-1]), Vector(path[-2])
            parts += buckle(frame_at(b + (b - a).normalized() * .008 + Vector((0, 0, .0012)), b - a, (0, 0, 1)), T, .060, .050, True)
        # piastra grigia sotto il poggiatesta, da cui escono le cinghie, e feritoie nere
        import cockpit_tub as ct
        box = lambda s, y, h, c, bv: C.swatch(ct.bevel(bx.new_object("pi", [T(a, b, d) for d in h for a, b in ((s[0], y[0]), (s[1], y[0]), (s[1], y[1]), (s[0], y[1]))], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], C.MAT), bv), c)
        parts.append(box((2.5195, 2.530), (-.128, .128), (1.900, 2.026), "gray", .0025))
        parts += [box((2.5170, 2.5200), (q - .027, q + .027), (1.9965, 2.0115), "black", .0008) for q in (.026, -.026)]
        o = C.join(parts, "Seat_cushions_" + tag)
        print("SEDILE", tag, "facce importate tolte", n, "facce nuove", len(o.data.polygons))
