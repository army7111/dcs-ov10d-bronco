"""
Vasca, parasole, console, manette, pedaliera e impugnatura dell'abitacolo (chiamato da build_cockpit.py).
Forme e disposizione dalle foto delle fig. 1-2, 1-3 e 1-4 del NATOPS NAVAIR 01-OV10D-1; misure non quotate = [STIMA].
"""
import bpy, bmesh, os
from math import sin, cos, pi, radians, sqrt
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import build_exterior as bx
import cockpit_controls as K
P = bx.P
C = None                                            # modulo build_cockpit, assegnato da setup()


def setup(module):
    global C
    C = module


def tub_uv(o, scale=1.0):
    """proiezione sul lato dominante: 1 m di superficie = una ripetizione della texture"""
    me = o.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    M = o.matrix_world
    for p in me.polygons:
        n = M.to_3x3() @ p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            w = M @ me.vertices[me.loops[li].vertex_index].co
            a, b = ((w.y, w.z), (w.x, w.z), (w.x, w.y))[ax]
            uv.data[li].uv = (a * scale, b * scale)
    me.materials.clear()
    me.materials.append(C.TUB)
    return o


def bevel(o, w, seg=2, angle=30):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > radians(angle)]
    bmesh.ops.bevel(bm, geom=ed, offset=w, segments=seg, affect='EDGES', profile=0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=radians(40))
    return o


def box(name, s, y, h, color=None, bev=0.0):
    """scatola in quote aereo; color None = lamiera della vasca"""
    o = bx.obox(name, C.bx_I, tuple(sorted(s)), tuple(sorted(y)), tuple(sorted(h)), C.MAT)
    if bev:
        bevel(o, bev)
    return C.swatch(o, color) if color else tub_uv(o)


def tube(name, pts, r, color="black", n=8, rings=0, amp=0.0):
    """tubo lungo una spezzata raccordata; rings e amp: anelli del tubo corrugato"""
    pts = [Vector(p) for p in pts]
    fine = []
    N = max(rings * 4, 6 * len(pts))
    for i in range(N + 1):                          # Catmull-Rom
        t = i / N * (len(pts) - 1)
        k = min(int(t), len(pts) - 2)
        f = t - k
        a, b, c, d = pts[max(k - 1, 0)], pts[k], pts[k + 1], pts[min(k + 2, len(pts) - 1)]
        fine.append(0.5 * ((2 * b) + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    verts, faces, up = [], [], Vector((0.13, 0.31, 0.94)).normalized()
    for i, p in enumerate(fine):
        t = (fine[min(i + 1, N)] - fine[max(i - 1, 0)]).normalized()
        u = t.cross(up).normalized()
        w = t.cross(u)
        rr = r * (1 + (amp if i % 4 < 2 else -amp)) if rings else r
        verts += [p + (u * cos(2 * pi * j / n) + w * sin(2 * pi * j / n)) * rr for j in range(n)]
    for i in range(N):
        faces += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    faces += [tuple(range(n)), tuple(N * n + j for j in range(n))]
    return C.swatch(bx.new_object(name, verts, faces, C.MAT), color)


def keep_tub(o):
    """del vecchio interno resta solo la vasca: il resto viene rifatto qui"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    seen, best, drop = set(), [], []
    for v in bm.verts:
        if v in seen:
            continue
        st, comp = [v], []
        seen.add(v)
        while st:
            a = st.pop()
            comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen:
                    seen.add(b)
                    st.append(b)
        xs = [q.co.x for q in comp]
        (best if max(xs) - min(xs) > 1.2 else drop).append(comp)
    print("VASCA: isole tenute", len(best), "tolte", len(drop))
    bmesh.ops.delete(bm, geom=[v for c in drop for v in c], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    return tub_uv(o)


def rear_shroud():
    """palpebra dell'osservatore: segue lo scalino del cruscotto [fig. 1-5]; dietro, due cassoni neri"""
    pd = C.REAR
    yl, h0, W, H = pd["yl"], pd["h0"], pd["W"], pd["H"]
    if not C.IS_D:
        box("Panel_back_rear", (2.80, 2.840), (-0.30, 0.30), (1.76, 2.12), "black", 0.004)
        box("Shroud_rear", (2.70, 2.90), (-0.32, 0.32), (2.122, 2.142), "black", 0.006)
        return
    C.join([box("pb", (2.72, 2.840), (yl - 0.468 * W, yl - 0.006), (1.76, h0 + H - 0.006), "black", 0.004), box("pb", (2.74, 2.838), (yl - W + 0.006, yl - 0.40 * W), (1.76, h0 + 0.735 * H), "black", 0.004)], "Panel_back_rear")
    pts = [(1.0, 0.42)] + C.rear_outline()[2:] + [(0.0, 0.30)]
    pts = [(yl - u * W, h0 + v * H) for u, v in pts]
    v, f, out, mid = [], [], [], []
    for i, (y, h) in enumerate(pts):                # da destra a sinistra: fuori = a sinistra del verso di marcia
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        n = Vector((-d.y, d.x))
        for e, s in ((0.0015, 2.70), (0.0105, 2.70), (0.0105, 2.892), (0.0015, 2.892)):
            v.append(P(s, y + n.x * e, h + n.y * e))
        mid.append(P(2.892, y + n.x * 0.006, h + n.y * 0.006))
    m = len(pts)
    f = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(m - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(4 * (m - 1) + j for j in range(4))]
    o = C.swatch(bx.new_object("Shroud_rear", v, f, C.MAT), "black")
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=radians(35))
    # labbro di gomma lungo tutto il bordo: anelli sui punti, niente interpolazione che taglierebbe lo scalino
    v, f, k = [], [], 8
    for i, p in enumerate(mid):
        t = (mid[min(i + 1, m - 1)] - mid[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((1, 0, 0)))
        v += [p + (Vector((1, 0, 0)) * cos(2 * pi * j / k) + u * sin(2 * pi * j / k)) * 0.0066 for j in range(k)]
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(m - 1) for j in range(k)] + [tuple(range(k)), tuple((m - 1) * k + j for j in range(k))]
    o = C.swatch(bx.new_object("Shroud_rear_lip", v, f, C.MAT), "rubber")
    for p in o.data.polygons:
        p.use_smooth = True


FOOT = ((1, "ICS TALK", (2540, 6700)), (-1, "RADIO XMIT", (2720, 6700)))


def foot_rests(floor):
    """(40, 31) pedane inclinate dell'osservatore con gli interruttori a piede ICS TALK e RADIO XMIT [fig. 1-5]; misure e inclinazione STIMA"""
    h = floor(3.0, 0.14)
    s0, s1, h0, h1 = 2.800, 3.100, h + 0.105, h + 0.006
    up, n = Vector((s1 - s0, 0, h0 - h1)).normalized(), Vector((-(h0 - h1), 0, s1 - s0)).normalized()
    for sd, text, px in FOOT:
        t = "L" if sd > 0 else "R"
        top = [P(s0, sd * 0.090, h0), P(s0, sd * 0.180, h0), P(s1, sd * 0.212, h1), P(s1, sd * 0.070, h1)]
        v = top + [p - n * 0.006 for p in top] + [P(s0, sd * 0.090, h - 0.01), P(s0, sd * 0.180, h - 0.01)]
        o = bx.new_object(f"Foot_rest_{t}", v, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 3, 7, 4), (1, 5, 6, 2), (2, 6, 7, 3), (0, 4, 8, 9, 5, 1)], C.MAT)
        tub_uv(bevel(o, 0.0015))
        at = lambda d, y, e=0.0: P(s0, sd * y, h0) - up * d + n * e       # d = distanza dal bordo alto
        parts = [C.swatch(bx.cylinder("ft", at(0.045, 0.135, -0.002), at(0.045, 0.135, 0.004), 0.0190, C.MAT, n=28), "metal"),
                 C.swatch(bx.cylinder("ft", at(0.045, 0.135, 0.004), at(0.045, 0.135, 0.015), 0.0125, C.MAT, n=24, r2=0.0115), "intgray")]
        parts += [C.swatch(bx.cylinder("ft", at(d, y), at(d, y, 0.0015), 0.0045, C.MAT, n=12), "metal") for d, y in ((0.012, 0.098), (0.012, 0.172), (0.290, 0.085), (0.290, 0.198))]
        for q in range(8):                          # nervature antisdrucciolo
            b = [at(0.125 + q * 0.020, 0.092 - q * 0.002, 0.0), at(0.125 + q * 0.020, 0.182 + q * 0.002, 0.0)]
            b += [p - up * 0.006 for p in reversed(b)]
            parts.append(C.swatch(bx.new_object("ft", b + [p + n * 0.0025 for p in b], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], C.MAT), "metal"))
        C.join(parts, f"Foot_switch_{t}")
        w, hh = 0.056, 0.018
        q = [at(0.090, 0.135) + n * 0.0008 + Vector((0, -a * w / 2, 0)) + up * (b * hh / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        o = bx.new_object(f"Foot_label_{t}", q, [bx.oriented(q, (0, 1, 2, 3), n)], C.MAT, recalc=False)
        import cockpit_sight
        cockpit_sight.uvmap(o, lambda i, px=px: ((px[0], px[1]), (px[0] + 168, px[1]), (px[0] + 168, px[1] + 54), (px[0], px[1] + 54))[i])


def build_tub():
    tub = keep_tub(bpy.data.objects["CockpitInterior"])
    bpy.context.view_layer.update()
    bv = BVHTree.FromObject(tub, bpy.context.evaluated_depsgraph_get())

    def wall(s, h, sd):
        """y della parete alla stazione s e quota h"""
        hit = bv.ray_cast(tub.matrix_world.inverted() @ P(s, 0, h), Vector((0, sd, 0)))[0]
        return hit.y if hit else None

    def floor(s, y=0.0):
        hit = bv.ray_cast(tub.matrix_world.inverted() @ P(s, y, 1.55), Vector((0, 0, -1)))[0]
        return hit.z + bx.ORIGIN_H if hit else 1.1

    # centine e correnti sulle pareti sopra le console
    for sd, t in ((1, "L"), (-1, "R")):
        for j, s in enumerate((1.50, 1.78, 2.02, 2.26, 2.50, 3.06, 3.30, 3.54, 3.76)):
            lo, hi = (1.60, 1.655) if s < 2.7 else (1.70, 1.765)      # solo fra console e bordo: sopra bucavano il bordo
            hs = [lo + (hi - lo) * q / 5 for q in range(6)]
            ys = [wall(s, h, sd) for h in hs]
            pr = [(h, y) for h, y in zip(hs, ys) if y is not None and abs(y) > 0.2]
            if len(pr) < 2:
                continue
            v = []
            for h, y in pr:
                for ds, dd in ((-0.013, -0.002), (-0.013, 0.016), (0.013, 0.016), (0.013, -0.002)):
                    v.append(P(s + ds, y - sd * dd, h))
            f = [(q * 4 + a, q * 4 + a + 1, q * 4 + a + 5, q * 4 + a + 4) for q in range(len(pr) - 1) for a in range(3)]
            f += [(0, 1, 2, 3), tuple(4 * (len(pr) - 1) + a for a in range(4))]
            tub_uv(bx.new_object(f"Tub_rib_{t}{j}", v, f, C.MAT))
        for tag, s0, s1, hh in (("front", 1.46, 2.60, 1.80), ("rear", 2.92, 3.80, 1.92)):       # fasci di cavi con fascette
            for q, (dh, r, col) in enumerate(((0.0, 0.0075, "black"), (0.019, 0.0055, "gray"))):
                pts = []
                for i in range(9):
                    s = s0 + (s1 - s0) * i / 8
                    y = wall(s, hh + dh, sd)
                    if y is not None:
                        pts.append(P(s, y - sd * 0.024, hh + dh + 0.004 * sin(i * 2.1 + q)))
                if len(pts) > 3:
                    tube(f"Tub_loom_{tag}{t}{q}", pts, r, col)
    # pavimento: lamiera e strisce antisdrucciolo
    for tag, s0, s1 in (("front", 1.62, 1.98),):       # dietro le pedane del tallone
        for q, y in enumerate((-0.190, 0.190)):
            f = max(floor(s0 + (s1 - s0) * k / 4, y) for k in range(5))
            box(f"Tub_heel_{tag}{q}", (s0 + 0.10, s1), (y - 0.042, y + 0.042), (f, f + 0.003), None, 0.001)
            for w in range(int((s1 - s0 - 0.12) / 0.022)):      # nervature sotto i talloni
                box(f"Tub_heel_{tag}{q}{w}", (s0 + 0.112 + w * 0.022, s0 + 0.120 + w * 0.022), (y - 0.038, y + 0.038), (f + 0.002, f + 0.0055), "metal", 0.001)
    foot_rests(floor)
    # parasole anteriore: sottile, leggermente curvo, con bordo di gomma. Non sporge sul cruscotto [fig. 1-3]
    n, v, f = 14, [], []
    for s, dz, w_ in ((1.645, 0.0, 0.365), (1.52, 0.012, 0.350), (1.36, 0.004, 0.305)):       # si stringe col parabrezza
        for i in range(n + 1):
            a = -1 + 2 * i / n
            z = 1.968 + dz - 0.115 * max(abs(a) - 0.80, 0) ** 2 / 0.04
            v += [P(s, a * w_, z), P(s, a * w_, z - 0.012)]
    m = 2 * (n + 1)
    for r in range(2):
        for i in range(n):
            for k in (0, 1):
                f.append((r * m + 2 * i + k, r * m + 2 * i + 2 + k, (r + 1) * m + 2 * i + 2 + k, (r + 1) * m + 2 * i + k))
    f += [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
    want = [(0, 0, 1), (0, 0, -1)] * (len(f) // 2)   # sopra e sotto alternati, poi il bordo verso il pilota
    want[2 * 2 * n:] = [(-1, 0, 0)] * n
    C.swatch(bx.new_object("Shroud_front", v, [bx.oriented(v, q, w) for q, w in zip(f, want)], C.MAT, recalc=False), "black")
    tube("Shroud_lip", [P(1.646, -0.365 + 0.73 * i / 14, 1.962 - 0.115 * max(abs(-1 + i / 7) - 0.80, 0) ** 2 / 0.04) for i in range(15)], 0.0065, "rubber")
    for sd, t in ((1, "L"), (-1, "R")):             # fianchi sotto la palpebra: chiudono il vuoto fra vasca e parabrezza che si vedeva dagli archi delle ginocchia
        q = [P(1.630, sd * 0.352, 1.60), P(1.240, sd * 0.285, 1.60), P(1.240, sd * 0.262, 1.780), P(1.630, sd * 0.352, 1.862)]
        C.swatch(bx.new_object(f"Panel_side_{t}", q + [p + Vector((0, -sd * 0.003, 0)) for p in q], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], C.MAT), "black")
    box("Panel_nose", (1.238, 1.242), (-0.264, 0.264), (1.60, 1.78), "black")
    # posto posteriore
    box("Tub_divider", (2.74, 2.78), (-0.17, 0.17), (1.20, 1.76))
    rear_shroud()
    # specchietti e pannellino alto sull'arco del parabrezza [locator delle fig. 1-2 e 1-4]
    for sd, t in ((1, "L"), (-1, "R")):
        o = box(f"Mirror_{t}", (-0.012, 0.012), (-0.085, 0.085), (1.87, 1.93), "black", 0.010)
        g = box(f"Mirror_glass_{t}", (0.0122, 0.0126), (-0.077, 0.077), (1.878, 1.922), "metal")
        for q in (o, g):
            c = P(0, 0, 1.90)
            q.data.transform(Matrix.Translation(P(1.722, sd * 0.205, 2.322)) @ Matrix.Rotation(radians(-sd * 14), 4, 'X') @ Matrix.Rotation(radians(12), 4, 'Y') @ Matrix.Translation(-c))
    if not C.IS_D:                                  # sulla D c'e' il pannello del visore: cockpit_sight.py
        box("Bow_panel", (1.655, 1.675), (-0.115, 0.115), (2.335, 2.385), "black", 0.005)
    # pannelli attorno alle gambe: pozzetti dei pedali e fianchi della piantana
    F_, PD = C.FRONT, C.PED
    ya, yb = F_["yl"] - PD["u0"] * F_["W"], F_["yl"] - PD["u1"] * F_["W"]
    f0 = floor(1.50)
    box("Pedestal_body", (1.40, 1.627), (yb, ya), (F_["h0"] - PD["drop"], F_["h0"] + 0.05), "black", 0.003)
    box("Pedestal_low", (1.42, 1.60), (yb + 0.012, ya - 0.012), (f0 - 0.02, F_["h0"] - PD["drop"]), None, 0.004)
    box("Panel_back", (1.52, 1.619), (-0.325, 0.325), (F_["h0"] + 0.055, F_["h0"] + 0.255), "black")
    # comandi della piantana: freno di parcheggio (maniglia a T), sgancio d'emergenza (giallo e nero), manovella dei pedali
    yc, z = (ya + yb) / 2, F_["h0"] - PD["drop"] + 0.535 * PD["drop"]
    zp = F_["h0"] - 0.40 * PD["drop"]              # maniglia sopra le due spie idrauliche, che restano visibili [fig. 1-3, n. 38, 39 e 41]
    C.join([C.swatch(bx.cylinder("pb0", P(1.580, yc, zp), P(1.654, yc, zp), 0.004, C.MAT, n=10), "metal"),
            C.swatch(bevel(bx.obox("pb1", C.bx_I, (1.650, 1.662), (yc - 0.028, yc + 0.028), (zp - 0.005, zp + 0.005), C.MAT), 0.004), "black")], "Park_brake")
    o = bpy.data.objects["Park_brake"]
    C.animate_loc(o, 210, "Park_brake", {0: 0.0, 1: -0.050}, 0)
    C.note(210, "PARK", 0, 1, "maniglia del freno di parcheggio, 1 = tirata di 50 mm [STIMA]")
    K.connector(210, o, P(1.656, yc, zp), (0.0070, 0.0290, 0.0070), world=True)
    C.join([C.swatch(bx.cylinder(f"ej{q}", P(1.652, ya + 0.004, z - 0.040 + q * 0.012), P(1.652, ya + 0.004, z - 0.028 + q * 0.012), 0.0075, C.MAT, n=12),
                     "yellow" if q % 2 else "black") for q in range(6)]
           + [C.swatch(bx.cylinder("ej", P(1.560, ya + 0.004, z - 0.004), P(1.650, ya + 0.004, z - 0.004), 0.0030, C.MAT, n=10), "metal")], "Emer_jettison")
    o = bpy.data.objects["Emer_jettison"]
    C.animate_loc(o, 247, "Emer_jettison", {0: 0.0, 1: -0.076}, 0)     # corsa 3 pollici [NATOPS 8-4]; verso il pilota: STIMA
    C.note(247, "EMER_JETT", 0, 1, "maniglia EMER ST JETT, 1 = tirata di 76 mm")
    K.connector(247, o, P(1.652, ya + 0.004, z - 0.004), (0.0085, 0.0085, 0.0370), world=True)
    C.join([C.swatch(bx.cylinder("cr0", P(1.60, yb - 0.006, z), P(1.660, yb - 0.006, z), 0.004, C.MAT, n=10), "metal"),
            C.swatch(bevel(bx.obox("cr1", C.bx_I, (1.656, 1.663), (yb - 0.045, yb), (z - 0.006, z + 0.006), C.MAT), 0.002), "metal"),
            C.swatch(bx.cylinder("cr2", P(1.660, yb - 0.040, z), P(1.688, yb - 0.040, z), 0.007, C.MAT, n=12), "black")], "Pedal_crank")
    # console: cassoni in lamiera con bordo e corrimano [foto fig. 1-2 e 1-4]
    for tag, c0, c1, ch, _s in ((q[0], q[1], q[2], q[3], q[4]) for q in C.CONSOLES):
        sd, t = _s, "L" if _s > 0 else "R"
        lo = min(floor(c0 + 0.05, sd * 0.2), floor(c1 - 0.05, sd * 0.2)) - 0.03
        v = [P(c0, sd * 0.224, ch), P(c1, sd * 0.224, ch), P(c1, sd * 0.224, lo), P(c0, sd * 0.224, lo), P(c0, sd * 0.42, ch), P(c1, sd * 0.42, ch), P(c1, sd * 0.42, lo), P(c0, sd * 0.42, lo)]
        tub_uv(bx.new_object(f"Console_{tag}{t}", v, [(0, 1, 2, 3), (0, 4, 5, 1), (0, 3, 7, 4), (1, 5, 6, 2)], C.MAT))
        box(f"Console_lip_{tag}{t}", (c0, c1), (sd * 0.2195, sd * 0.2250), (ch - 0.022, ch + 0.005), None, 0.0015)
        box(f"Console_hold_{tag}{t}", (c0 + 0.32, c0 + 0.44), (sd * 0.205, sd * 0.2195), (ch - 0.075, ch - 0.055), "ivory", 0.004)
        for q in range(2):                          # portine d'ispezione avvitate
            s = c0 + 0.10 + q * 0.36
            box(f"Console_door_{tag}{t}{q}", (s, s + 0.16), (sd * 0.2215, sd * 0.2245), (lo + 0.10, lo + 0.24), None, 0.001)
    # piani inclinati davanti alle console: destra riscaldamento e aria, sinistra avviamento ed elettrico
    H = C.HEAT
    for sd, t in ((1, "L"), (-1, "R")):
        y0, y1 = sd * C.CY[0], sd * C.CY[1]
        a, b, top = P(1.775, y0, 1.60), P(1.775, y1, 1.60), H["up"] * H["L"]
        q = [a, b, b + top, a + top]
        nrm = H["n"]
        k = len(q)
        q2 = q + [p - nrm * 0.004 for p in q]
        o = bx.new_object(f"Slope_{t}", q2, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], C.MAT)
        tub_uv(o)
        sk = [P(1.775, y0, 1.60), (a + top), P(1.637, y0, 1.42), P(1.775, y0, 1.12)]      # taglio obliquo sotto il quadrante [foto fig. 1-2]
        tub_uv(bx.new_object(f"Slope_side_{t}", sk + [p + Vector((0, sd * 0.004, 0)) for p in sk],
                             [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], C.MAT))
    for H in (C.HEAT, C.START):
        w = [H["O"] + H["n"] * 0.0015, H["O"] + Vector((0, -C.CW, 0)) + H["n"] * 0.0015]
        w += [w[1] + H["up"] * H["L"], w[0] + H["up"] * H["L"]]
        o = bx.new_object("Panel_" + H["name"], w, [bx.oriented(w, (0, 1, 2, 3), H["n"])], C.MAT, recalc=False)
        x0, y0 = H["px"]
        C.map_uv(o, lambda p, H=H, x0=x0, y0=y0: (x0 + (H["O"].y - p.y) * C.CK, y0 + (p - H["O"] - H["n"] * 0.0015).dot(H["up"]) * C.CK))
    # tubo dell'ossigeno (destra) e della tuta anti-g (sinistra), corrugati
    tube("Hose_oxygen", [P(2.495, -0.300, 1.60), P(2.515, -0.300, 1.69), P(2.565, -0.280, 1.745), P(2.605, -0.250, 1.70), P(2.600, -0.240, 1.58)], 0.0135, "gray", n=12, rings=30, amp=0.07)
    tube("Hose_antig", [P(2.507, 0.29, 1.60), P(2.487, 0.285, 1.68), P(2.457, 0.275, 1.735)], 0.013, "black", n=12, rings=14, amp=0.08)
    C.swatch(bx.cylinder("Hose_antig_end", P(2.459, 0.2755, 1.732), P(2.447, 0.272, 1.752), 0.017, C.MAT, n=16), "metal")
    # luce ad alta intensita' in fondo alla console sinistra
    C.swatch(bx.cylinder("Light_hi", P(2.595, 0.325, 1.70), P(2.525, 0.320, 1.735), 0.022, C.MAT, n=16, r2=0.024), "black")


# Leve sullo stesso quadrante e sullo stesso perno [foto fig. 1-2]: potenza verso la parete con le maniglie affiancate, condizione verso
# l'interno, che passano sotto le maniglie grandi. Misure in metri e corsa di +-24 gradi: STIMA dalla foto.
#        nome          y      verso  scala  pezzo                arg
LEVERS = (("Throttle_L", 0.3125, -1, 0.100, "Lever_power_plain", 134), ("Throttle_R", 0.2955, 1, 0.100, "Lever_power", 135),
          ("Condition_L", 0.2800, 1, 0.092, "Lever_condition", 136), ("Condition_R", 0.2600, 1, 0.092, "Lever_condition", 137))
SLOT, LEVER_PIV, LEVER_R0 = 0.0045, 0.030, 0.072    # mezza feritoia, perno sotto la console, inizio del braccio dal perno


def levers(tag, cs, ch):
    lib = os.path.join(bx.PROJECT, "blender", "import", "manette", "leve.blend")
    with bpy.data.libraries.load(lib) as (src, dst):
        dst.objects = sorted({l[4] for l in LEVERS})
    lib_objs = {o.name.split(".")[0]: o for o in dst.objects}
    for nm, y, sgn, k, piece, arg in LEVERS:
        o = lib_objs[piece].copy()
        pv = P(cs, y, ch - LEVER_PIV)
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = Matrix.Identity(4)
        o.data = o.data.copy()
        o.data.transform(Matrix.Translation(pv + Vector((0, 0, LEVER_R0))) @ Matrix.Rotation(0 if sgn > 0 else pi, 4, 'Z') @ Matrix.Scale(k, 4))
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials["OV10_Levers"])
        o.name = o.data.name = f"{nm}_{tag}"
        bpy.context.view_layer.update()
        C.reorigin(o, pv)
        bx.animate(o, arg, f"{nm}_{tag}", {0: -24, 1: 24}, axis=1)
    for o in lib_objs.values():
        bpy.data.objects.remove(o)


def quadrant(tag, cs, ch, pr):
    """settore bombato con quattro feritoie vere: le facce sono orientate verso il lato indicato"""
    v, f = [], []

    def quad(pts, out):
        pts = [P(*q) for q in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.dot(Vector(out)) < 0:
            pts.reverse()
        f.append(tuple(range(len(v), len(v) + len(pts))))
        v.extend(pts)
    N = len(pr) - 1
    ys = [0.229] + sorted(l[1] + d for l in LEVERS for d in (-SLOT, SLOT)) + [0.357]
    inside = [i for i in range(N) if all(abs(pr[q][0] - cs) < 0.064 for q in (i, i + 1))]
    for b, (y0, y1) in enumerate(zip(ys, ys[1:])):
        for i in range(N):
            (s0, h0), (s1, h1) = pr[i], pr[i + 1]
            if b % 2 and i in inside:
                for y, o in ((y0, 1), (y1, -1)):
                    quad([(s0, y, h0), (s1, y, h1), (s1, y, h1 - 0.03), (s0, y, h0 - 0.03)], (0, o, 0))
                quad([(s0, y0, h0 - 0.03), (s1, y0, h1 - 0.03), (s1, y1, h1 - 0.03), (s0, y1, h0 - 0.03)], (0, 0, 1))
                for q, o in ((i, -1), (i + 1, 1)):
                    if (o < 0 and i == inside[0]) or (o > 0 and i == inside[-1]):
                        s, h = pr[q]
                        quad([(s, y0, h), (s, y1, h), (s, y1, h - 0.03), (s, y0, h - 0.03)], (o, 0, 0))
            else:
                quad([(s0, y0, h0), (s1, y0, h1), (s1, y1, h1), (s0, y1, h0)], (0, 0, 1))
    for y, o in ((0.229, -1), (0.357, 1)):
        quad([(s, y, h) for s, h in pr], (0, o, 0))
    o = bx.new_object(f"Quadrant_{tag}", v, f, C.MAT)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=radians(30))
    C.swatch(o, "black")
    if tag == "front":                              # frizione delle leve di potenza, solo davanti [NATOPS 1-17; foto fig. 1-2, n. 12]
        a, b_ = P(cs, 0.2215, ch - 0.030), P(cs + 0.068, 0.2215, ch + 0.034)
        d = (b_ - a).normalized()
        M = Matrix((d, Vector((0, 1, 0)), d.cross(Vector((0, 1, 0))))).transposed().to_4x4()
        M.translation = a
        L = (b_ - a).length
        parts = [C.swatch(bevel(bx.obox("fr", M, (0, L), (-0.004, -0.001), (-0.0065, 0.0065), C.MAT), 0.0012), "intgray"),
                 C.swatch(bevel(bx.obox("fr", M, (L - 0.022, L + 0.002), (-0.006, 0.001), (-0.0085, 0.0085), C.MAT), 0.0015), "ivory"),
                 C.swatch(bx.cylinder("fr", a + Vector((0, 0.001, 0)), a + Vector((0, -0.004, 0)), 0.019, C.MAT, n=28), "intgray"),
                 C.swatch(bx.cylinder("fr", a, a + Vector((0, -0.0065, 0)), 0.005, C.MAT, n=14), "metal")]
        parts += [C.swatch(bevel(bx.obox("fr", M, (L - 0.018 + q * 0.004, L - 0.016 + q * 0.004), (-0.0068, -0.005), (-0.007, 0.007), C.MAT), 0.0004, 1), "ivory") for q in range(4)]
        C.join(parts, "Friction_lever")


def anim_vec(o, arg, label, vec):
    """spostamento lungo un asse qualsiasi: 0 = fermo, 1 = premuto"""
    base = o.location.copy()
    for a in (0, 1):
        o.location = base + Vector(vec) * a
        o.keyframe_insert("location", frame=round((a + 1) * 100))
    o.location = base
    act = o.animation_data.action
    act.name = f"{arg}_{label}"
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


GRIP_SCALE = 0.170 / 1.905                          # impugnatura alta 17 cm con il collarino [STIMA]


def grip(tag, base, stick):
    """impugnatura (prep_grip.py). Osservatore: senza trim ne' armi [NATOPS 1-29], quindi solo il corpo"""
    lib = os.path.join(bx.PROJECT, "blender", "import", "impugnatura", "impugnatura.blend")
    names = ["Grip_body", "Grip_trigger", "Grip_hat", "Grip_bomb", "Grip_nws"]
    with bpy.data.libraries.load(lib) as (src, dst):
        dst.objects = names
    X = Matrix.Translation(base) @ Matrix.Rotation(radians(5), 4, 'Y') @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Scale(GRIP_SCALE, 4) @ Matrix.Translation((0, 0, 0.954))
    mat = bpy.data.materials.get("OV10_Grip")
    for o in dst.objects:
        nm = o.name.split(".")[0]
        ax, pv = (X.to_3x3() @ Vector(o["axis"])).normalized() if "axis" in o else None, X @ Vector(o["pivot"]) if "pivot" in o else base
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(X)
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.name = o.data.name = f"{nm}_{tag}"
        bpy.context.view_layer.update()
        par = stick
        if tag == "rear" and nm != "Grip_body":     # al posto dei tasti, tappi neri a filo della sede
            bpy.data.objects.remove(o)
            if ax is None or nm == "Grip_trigger":
                continue
            rr, d0, d1 = (0.150, 0.03, 0.004) if nm == "Grip_hat" else (0.070, 0.03, 0.006)
            o = C.swatch(bx.cylinder(f"{nm}_cap", pv - ax * d0 * GRIP_SCALE, pv + ax * d1 * GRIP_SCALE, rr * GRIP_SCALE, C.MAT, n=24), "knob")
        C.reorigin(o, pv - ax * 0.004 if nm == "Grip_hat" else pv)
        if nm == "Grip_hat":                        # due assi: beccheggio sull'Empty, rollio sul cono
            e = bx.pivot_group("Grip_hat_pitch", pv - ax * 0.004, [o])
            bx.animate(e, 143, "Trim_hat_pitch", {-1: 9, 0: 0, 1: -9}, axis=1)
            bx.animate(o, 144, "Trim_hat_roll", {-1: -9, 0: 0, 1: 9}, axis=2)
            o = e
        elif nm == "Grip_trigger":
            bx.animate(o, 140, "Trigger", {0: 0, 1: 11}, axis=1)
        elif nm in ("Grip_bomb", "Grip_nws"):
            anim_vec(o, {"Grip_bomb": 141, "Grip_nws": 142}[nm], nm, ax * -0.0028)
        o.parent = par
        o.matrix_parent_inverse = par.matrix_world.inverted()
        bpy.context.view_layer.update()
    for a, m, lo in ((140, "grilletto (1 = tirato)", 0), (141, "pulsante sgancio bombe (1 = premuto)", 0), (142, "pulsante sterzo ruotino (1 = premuto)", 0),
                     (143, "trim sull'impugnatura: beccheggio (+1 = a cabrare)", -1), (144, "trim sull'impugnatura: rollio (+1 = ala destra giu')", -1)):
        C.note(a, "control", lo, 1, m)


# posto: scala della piastra, quota della pedana sotto la guida (None = pavimento). Davanti: nella fig. 1-3 la piastra e' larga 0.87 volte la scatola del TACAN e alta fin
# sotto l'arco del cruscotto, nella foto di fig. 1-4 riempie il vano gambe e sta in cima a una pedana chiara. Con 0.107 e' larga 14 cm e alta 20.5; a 19 cm
# dalla mezzeria il piantone non la copre dall'occhio, come nella figura. Dietro resta la misura di prima, senza figura che la mostri [STIMA]
PEDAL = {"front": (0.107, 1.200), "rear": (0.088, None)}
PEDAL_TILT = 12                        # corsa della punta in frenata, gradi [STIMA]


def heel_ramp(nm, y0, top, s0):
    """pedana del tallone davanti: lamiera chiara che sale dal pavimento fin sotto il pedale [foto fig. 1-4; misure STIMA]"""
    w, pr = 0.070, [(s0 + 0.32, 1.1005), (s0 + 0.095, top), (s0 - 0.155, top), (s0 - 0.155, 1.0990), (s0 + 0.32, 1.0990)]
    v = [P(s, y0 + d, h) for d in (-w, w) for s, h in pr]
    n = len(pr)
    tub_uv(bevel(bx.new_object(f"Heel_ramp_{nm}", v, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], C.MAT), 0.003))


def pedals(tag, s0, y_, h0):
    """
    Pedaliera [foto fig. 1-4]: piastra fusa (prep_pedal.py) incernierata in basso su un carrello che scorre su una guida.
    Argomento 138 = timone, 145 e 146 = freno sinistro e destro. Guida lunga 9 pollici come la regolazione del manuale (pag. 1-29);
    forma del carrello, della guida e del cilindretto del freno [STIMA: nella foto non si vedono].
    """
    with bpy.data.libraries.load(os.path.join(bx.PROJECT, "blender", "import", "pedale", "pedale.blend")) as (src, dst):
        dst.objects = ["Pedal_plate"]
    lib, tub = dst.objects[0], bpy.data.objects["CockpitInterior"]
    kp, deck = PEDAL[tag]
    r = kp / 0.088                                  # il carrello si allarga con la piastra
    cyl = lambda a, b, r, col, n=14: C.swatch(bx.cylinder("p", a, b, r, C.MAT, n=n), col)
    bpy.context.view_layer.update()

    def ground(s, y):
        hit, q, _, _ = tub.ray_cast(tub.matrix_world.inverted() @ P(s, y, h0), Vector((0, 0, -1)))
        return (tub.matrix_world @ q).z + bx.ORIGIN_H if hit else h0 - 0.09
    for sd, nm, arg in ((1, "L", 145), (-1, "R", 146)):
        y0, hinge = sd * y_, P(s0, sd * y_, h0)
        a, b = s0 - 0.030 - 0.114, s0 - 0.030 + 0.114
        if deck:
            heel_ramp(nm, y0, deck, s0)
        f = deck or max(ground(a + (b - a) * q / 6, y0 + dy) for q in range(7) for dy in (-0.05, 0, 0.05))
        G = lambda ds, dy, dh: P(s0 + ds, y0 + dy, h0 + dh)
        for q, dy in enumerate((-0.045, 0.045)):
            box(f"Pedal_rail_{nm}{q}_{tag}", (a, b), (y0 + dy - 0.007, y0 + dy + 0.007), (f - 0.004, f + 0.009), "metal", 0.002)
        lo = f + 0.0095 - h0
        pc = [C.swatch(bevel(bx.obox("p", C.bx_I, (s0 - 0.075, s0 + 0.012), (y0 - 0.066 * r, y0 + 0.066 * r), (h0 + lo, h0 + lo + 0.009), C.MAT), 0.002), "intgray"),
              cyl(G(0, -0.066 * r, 0), G(0, 0.066 * r, 0), 0.0046, "metal")]
        for dy in (-0.0635 * r, 0.0635 * r):                # due fianchi: montante sotto la cerniera e puntone in avanti
            pc += [cyl(G(0, dy - 0.0025, 0), G(0, dy + 0.0025, 0), 0.0105, "intgray", 18), cyl(G(0, dy, 0), G(-0.006, dy, lo + 0.004), 0.0058, "intgray"),
                   cyl(G(0, dy, 0), G(-0.066, dy, lo + 0.004), 0.0048, "intgray")]
        lug, eye = G(-0.066, 0, lo + 0.016), G(-0.026 * r, 0, 0.050 * r)       # cilindro maestro del freno, uno per ruota [NATOPS]
        d = eye - lug
        pc += [cyl(lug + Vector((0, -0.011, 0)), lug + Vector((0, 0.011, 0)), 0.0055, "metal"), cyl(lug, lug + d * 0.62, 0.0085, "black", 18), cyl(lug + d * 0.58, lug + d * 0.66, 0.0098, "metal", 18)]
        carr = C.reorigin(C.join(pc, f"Pedal_{nm}_{tag}"), hinge)
        o = lib.copy()
        o.data = lib.data.copy()
        bpy.context.scene.collection.objects.link(o)
        o.parent, o.matrix_world = None, Matrix.Identity(4)
        M = Matrix.Translation(hinge) @ Matrix.Diagonal((kp, kp * sd, kp, 1))
        o.data.transform(M)
        if sd < 0:
            o.data.flip_normals()
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials["OV10_Pedal"])
        o.name = o.data.name = f"Pedal_plate_{nm}_{tag}"
        rod = cyl(lug + d * 0.45, eye, 0.0036, "metal")
        rod = C.join([rod, cyl(eye + Vector((0, -0.008, 0)), eye + Vector((0, 0.008, 0)), 0.0052, "metal")], f"Pedal_rod_{nm}_{tag}")
        bpy.context.view_layer.update()
        C.reorigin(o, hinge)
        for c in (o, C.reorigin(rod, hinge)):
            bpy.context.view_layer.update()
            c.parent = carr
            c.matrix_parent_inverse = carr.matrix_world.inverted()
            bx.animate(c, arg, c.name, {0: 0, 1: PEDAL_TILT}, axis=1)
        C.animate_loc(carr, 138, f"Pedal_{nm}_{tag}", {-1: 0.05 * sd, 0: 0.0, 1: -0.05 * sd}, 0)
    bpy.data.objects.remove(lib)


def build_controls():
    """barra, manette, leve di condizione, pedaliera, carrello"""
    data = (("front", 1.775, 1.60, 1.96, 1.12, 1.36, 0.190, 1.28), ("rear", 3.00, 1.70, 3.20, 1.22, 2.65, 0.275, 1.26))
    for tag, c0, ch, st_s, st_h, ped_s, ped_y, ped_h in data:
        piv = P(st_s, 0, st_h)
        G = lambda ds, dh, y=0.0: P(st_s + ds, y, st_h + dh)
        parts = [tube(f"rod_{tag}", [piv, G(-0.012, 0.16), G(0.008, 0.34), G(0.030, 0.50)], 0.0125, "intgray", n=14)]
        parts.append(C.swatch(bx.cylinder(f"col_{tag}", G(0.0285, 0.482), G(0.0305, 0.502), 0.0165, C.MAT, n=18), "metal"))
        fold = ((0.000, 0.060), (0.014, 0.046), (0.028, 0.054), (0.044, 0.039), (0.058, 0.046), (0.074, 0.030), (0.088, 0.036), (0.104, 0.021), (0.122, 0.015))
        for q, ((ha, ra), (hb, rb)) in enumerate(zip(fold, fold[1:])):
            parts.append(C.swatch(bx.cylinder(f"boot{q}_{tag}", G(-0.09 * ha, ha), G(-0.09 * hb, hb), ra, C.MAT, n=20, r2=rb), "rubber"))
        stick = C.reorigin(C.join(parts, f"Stick_{tag}"), piv)
        grip(tag, G(0.031, 0.500), stick)
        e = bx.pivot_group(f"Stick_pitch_{tag}", piv, [stick])
        bx.animate(e, 132, f"Stick_pitch_{tag}", {-1: 12, 0: 0, 1: -12}, axis=1)
        bx.animate(stick, 133, f"Stick_roll_{tag}", {-1: -12, 0: 0, 1: 12}, axis=0)
        # barra che si nasconde (comodita' nostra, non dell'aereo vero): argomento 590 davanti, 591 dietro, 0 = visibile, 1 = nascosta, su un vuoto padre di tutti i pezzi
        # mobili [come 50 e 472 in export_edm.py]. Il connettore sta sulla flangia fissa, fuori dal vuoto, e resta cliccabile;
        # sale fino a 20 cm lungo l'asta perche' la flangia da sola e' coperta dal bordo del sedile [prova: check_clicks.py]
        arg = 590 if tag == "front" else 591
        vis = bx.pivot_group(f"Stick_vis_{tag}", piv, [e])
        for a, on in ((-1, True), (0.5, False)):    # soglia a meta' come il 50: se l'estremo dell'intervallo conti non e' documentato
            vis.VISIBLE = on
            vis.keyframe_insert("VISIBLE", frame=round((a + 1) * 100))
        vis.VISIBLE = True
        vis.animation_data.action.name = f"{arg}_Stick_vis_{tag}"
        for kp in vis.animation_data.action.fcurves[0].keyframe_points:
            kp.interpolation = 'CONSTANT'
        base = C.reorigin(C.swatch(bx.cylinder(f"Stick_base_{tag}", G(0, -0.020), G(0, 0.002), 0.070, C.MAT, n=36, r2=0.066), "intgray"), piv)
        K.connector(arg, base, G(0, 0.100), (0.050, 0.050, 0.100), world=True)
        C.note(arg, "STICK_HIDE_" + tag[0].upper(), 0, 1, "barra: 0 visibile, 1 nascosta")
        # quadrante: settore bombato con feritoie e scala [foto fig. 1-2, n. 12]
        cs, a_, b_ = C.QUAD_S[tag], 0.122, 0.052
        N = 28
        pr = [(cs - a_ * cos(pi * i / N), ch + b_ * sin(pi * i / N) ** 0.8) for i in range(N + 1)]
        quadrant(tag, cs, ch, pr)
        levers(tag, cs, ch)
        side = [P(s, 0.2285, h) for s, h in pr] + [P(cs + a_ * 0.9 * cos(pi * i / 12), 0.2285, ch - 0.085 * sin(pi * i / 12)) for i in range(1, 12)]
        m = len(side)
        tub_uv(bx.new_object(f"Quadrant_side_{tag}", side + [p + Vector((0, -0.007, 0)) for p in side],
                             [tuple(range(m)), tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], C.MAT))
        for i in range(2, N - 1, 2):                # tacche della scala sul bordo interno
            s, h = pr[i]
            box(f"Quad_tick_{tag}{i}", (s - 0.0008, s + 0.0008), (0.2315, 0.2315 + (0.002 if i % 4 else 0.0035)), (h - 0.001, h + 0.0006), "white")
        # leva dei flap accanto al quadrante, lato parete [fig. 1-2, n. 6]
        # Davanti: la lama bianca sale dall'intaglio nel bordo del pannello FLAP-TRIM e sta davanti alla sponda, il pomello sporge verso la parete e porta la scritta
        # FLAP in cima [foto fig. 1-2 e 1-14]. Corsa di 45 mm fra le scritte UP, HOLD, T/O e DOWN. Pomello 5 cm sopra la console: misurato sulla fig. 1-2 in
        # proporzione alle levette, resta sotto il labbro della sponda; perno 6 cm sotto la console: STIMA
        import cockpit_sight as cs_
        ff = tag == "front"
        fc, fy, fb, ft = (2.143, 0.3580, 0.3490, 0.052) if ff else (3.420, 0.3725, 0.3725, 0.084)      # stazione della leva, mezzeria del pomello e della lama, cima del pomello
        fp = P(fc, fy, ch - 0.060)
        fl = [C.swatch(bevel(bx.obox("fl0", C.bx_I, (fc - 0.007, fc + 0.007), (fb - 0.002, fb + 0.002), (ch - 0.055, ch + ft - 0.009), C.MAT), 0.001), "white" if ff else "metal"),
              C.swatch(bevel(bx.obox("fl1", C.bx_I, (fc - 0.019, fc + 0.019), (fy - 0.011, fy + 0.011), (ch + ft - 0.014, ch + ft), C.MAT), 0.004), "black")]
        q = [P(fc + a, fy + b, ch + ft + 0.0003) for a, b in ((0.0165, 0.0072), (0.0165, -0.0072), (-0.0165, -0.0072), (-0.0165, 0.0072))]
        x, y, w, h = cs_.FLAP_PX
        fl.append(cs_.uvmap(cs_.raw("fl", q, [bx.oriented(q, (0, 1, 2, 3), (0, 0, 1))], C.MAT), lambda i: ((x, y), (x + w, y), (x + w, y + h), (x, y + h))[i]))
        fl = C.reorigin(C.join(fl, f"Flap_handle_{tag}"), fp)
        bx.animate(fl, 222, f"Flap_handle_{tag}", {0: 11.7, 1: -11.7} if ff else {0: 9.3, 1: -9.3}, axis=1)
        C.note(222, "FLAP", 0, 1, "leva dei flap: 0 UP, .333 HOLD, .667 T/O, 1 DOWN")
        if tag == "front":
            K.connector(222, fl, P(fc, fy, ch + ft - 0.007), (0.0195, 0.0115, 0.0080), world=True)
            for nm, arg in (("Condition_L", 136), ("Condition_R", 137)):       # scatola sulla maniglia: i 25 mm in cima alla leva
                o = bpy.data.objects[f"{nm}_{tag}"]
                top = max(v.co.z for v in o.data.vertices)
                v = [p.co for p in o.data.vertices if p.co.z > top - 0.025]
                lo, hi = [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)]
                K.connector(arg, o, [(i + j) / 2 for i, j in zip(lo, hi)], [(j - i) / 2 - 0.0006 for i, j in zip(lo, hi)])
        pedals(tag, ped_s + 0.028, ped_y, ped_h)
    # leva del carrello davanti al cruscotto [fig. 1-3, n. 50] con la leva di sblocco zigrinata sull'asta [n. 51]; punti in cockpit_front.gear_lever()
    import cockpit_front as CF
    g = CF.gear_lever()
    c, k = g[0], g[-1]
    ends = [tube("gl", g, 0.0055, "metal", n=12)]
    pr = [(-0.0150, 0.0), (-0.0150, 0.0160)] + [(-0.0150 + 0.0300 * i / 12, 0.0165 + 0.0050 * sin(pi * i / 12) ** 0.7) for i in range(13)] + [(0.0150, 0.0160), (0.0150, 0.0)]       # botte tonda
    m = 40
    v = [k + Vector((r * cos(2 * pi * i / m), y, r * sin(2 * pi * i / m))) for y, r in pr for i in range(m)]
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(len(pr) - 1) for i in range(m)]
    ends.append(C.swatch(bx.new_object("gk", v, f, C.MAT), "ivory"))
    ends.append(C.swatch(bx.cylinder("gk", k + Vector((0, 0.0140, 0)), k + Vector((0, 0.0165, 0)), 0.006, C.MAT, n=22), "metal"))
    t = (g[3] - g[1]).normalized()                  # paletta dello sblocco sopra l'asta, con le sue righe
    n = (Vector((0, 0, 1)) - t * t.z).normalized()
    M = Matrix((t, n.cross(t), n)).transposed().to_4x4()
    M.translation = g[2] + n * 0.0055
    ends.append(C.swatch(bevel(bx.obox("gr", M, (-0.016, 0.016), (-0.0065, 0.0065), (-0.001, 0.005), C.MAT), 0.002), "knob"))
    ends += [C.swatch(bx.obox("gr", M, (q * 0.004 - 0.0007, q * 0.004 + 0.0007), (-0.0055, 0.0055), (0.0048, 0.0058), C.MAT), "knob") for q in range(-3, 4)]
    o = C.reorigin(C.join(ends, "Gear_lever"), c)
    bx.animate(o, 130, "Gear_lever", {0: 45, 1: 0}, axis=1)
    K.connector(130, o, k + Vector((0, 0.0022, 0)), (0.0215, 0.0127, 0.0215), world=True)        # un filo in fuori: a leva su non tocca la 321 della UHF
    for a in (130, 132, 133, 134, 135, 136, 137, 138):
        C.note(a, "control", -1 if a in (132, 133, 138) else 0, 1, C.MEANING[a])
