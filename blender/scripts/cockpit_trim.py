"""
Finiture dell'abitacolo: rivetti, maniglie delle porte, bocchette, pannellini a parete, indicatori sul telaio.
Pezzi dalle fig. 1-2, 1-3, 1-4 e 1-5 del NATOPS NAVAIR 01-OV10D-1 (il numero tra parentesi e' quello della figura); misure [STIMA].
"""
import bpy
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import build_exterior as bx
import panel_paint as pp
import cockpit_tub as T
import cockpit_panels as PN
import cockpit_front as CF
import cockpit_controls as K
P = bx.P
C = None
DK = (0.115, 0.115, 0.118)                          # pannellini a parete: nella foto della fig. 1-4 sono scuri come le console
WALL = dict(a=(2520, 4800, 0.130, 0.055), b=(3230, 4800, 0.120, 0.055), c=(3130, 4200, 0.170, 0.100))
WT, WAB = (sin(radians(82)), cos(radians(82))), 0.85  # a e b quasi verticali e ridotti a 0.85: piu' inclinati finivano nascosti dal bordo [STIMA]
FCG_PX = (3000, 152, 270, 90)
# impugnatura di tiro: bordi sinistro e destro della sagoma letti sulla foto della fig. 8-10 (riga, x sinistra, x destra; ingrandita 3 volte)
FCG = ((60, 300, 420), (75, 250, 480), (100, 205, 570), (150, 160, 583), (220, 118, 598), (300, 82, 620), (380, 65, 636), (440, 75, 615), (480, 105, 575),
       (505, 185, 577), (530, 240, 585), (620, 275, 605), (690, 262, 620), (745, 272, 627), (800, 315, 635), (900, 322, 640), (1000, 320, 640), (1150, 316, 637),
       (1240, 308, 636), (1265, 270, 650), (1290, 240, 710), (1340, 228, 718), (1395, 230, 715), (1430, 260, 650), (1450, 300, 500))
WK, LOW_PX, FAT = 5300.0, (0, 8192 + 1480), (3985, 4945, 100.0)


def paint(img, module):
    """disegna sull'atlante e registra i pannelli in piu'"""
    global C
    C = module
    r2 = 0.5 ** 0.5
    for q, O, up, n, col, draw in (("a", P(2.045, -0.3535, 1.6065), (0, -WT[1], WT[0]), (0, WT[0], WT[1]), DK, PN.wall_a), ("b", P(2.285, -0.3535, 1.6065), (0, -WT[1], WT[0]), (0, WT[0], WT[1]), DK, PN.wall_b),
                                   ("c", P(2.475, -0.3755, 1.625), (0, 0, 1), (0, 1, 0), pp.SUB, PN.wall_c)):
        x0, y0, w, h = WALL[q]                      # (6, 9, 11, 12, 14, 15, 16)
        w, h = w * WK, h * WK
        pp.rect(img, x0, y0, x0 + w, y0 + h, col, border=2, bcolor=(0.20, 0.20, 0.20), radius=12, h=125)
        C.region("wall_" + q, x0, y0, w, h, WK if q == "c" else WK / WAB, O, right=(-1, 0, 0), up=up, n=n)
        C.raised(x0, y0, x0 + w, y0 + h, 0.003)
        draw(img, x0, y0, x0 + w, y0 + h)
    # (7) termometro dell'aria esterna: quadrantino fissato al vetro sinistro, dietro all'arco. Scala -70..+40 C [NATOPS 1-33], arg 116
    x, y, R = FAT
    pp.circle(img, x, y, R, pp.BEZEL); pp.circle(img, x, y, R * 0.90, pp.FACE); pp.text(img, x, y - R * 0.30, "C", R * 0.020)
    for t in range(-70, 41, 5):
        pp.ray(img, x, y, OAT(t), R * (.66 if t % 10 == 0 else .74), R * .86, R * (.030 if t % 10 == 0 else .018))
        if (t + 70) % 20 == 0 or t == 40:
            pp.text(img, x + R * .48 * sin(radians(OAT(t))), y + R * .48 * cos(radians(OAT(t))), str(t), R * .020)
    n = Vector((-0.45, -0.89, 0.0)).normalized()
    rt = Vector((0, 0, 1)).cross(n)
    k = R / 0.024
    C.region("fat", x - R, y - R, 2 * R, 2 * R, k, P(2.02, 0.480, 1.85) - rt * 0.024 - Vector((0, 0, 0.024)), right=rt, n=n)
    C.FEAT.append(("ring", x, y, R, None, True))
    # fila bassa del posto dietro (39, 38, 37-34, 33, 25), prima lastra nera vuota
    pd, k, (x0, y0) = C.REAR, C.REAR["k"], LOW_PX
    W, H = pd["W"] * k, 0.14 * k
    pp.rect(img, x0, y0, x0 + W, y0 + H, pp.PANEL)
    C.region("rearlow", x0, y0, W, H, k, P(pd["s"] - 0.002, pd["yl"], pd["h0"] - 0.14))
    import cockpit_dials
    cockpit_dials.rear_low(img, x0, y0, W, H)
    import cockpit_sight
    cockpit_sight.paint(img, C)
    # (8) targhetta LASER dell'impugnatura di tiro
    x, y, w, h = FCG_PX
    pp.rect(img, x, y, x + w, y + h, (0.085, 0.085, 0.088))
    pp.text(img, x + w / 2, y + h / 2, "LASER", 8)


def OAT(t):
    return -120 + 240 * (t + 70) / 110.0            # la scala vera non si legge in figura: qui e' lineare [STIMA]


def lamps():
    """vetrini dell'indicatore d'avvicinamento, dall'alto: troppo lento, giusto, troppo veloce. Ordine e simboli STIMA: il manuale dice solo "red-lighted" [1-34]"""
    for q, (key, sym) in enumerate((("IDX_FAST", "\u039b"), ("IDX_ON", "O"), ("IDX_SLOW", "V"))):
        z, e = 2.064 + q * 0.0205, 0.0170
        CF.quad_lamp(key, CF.RED, sym, [P(1.6408, 0.1405 - a * e, z + b * e) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])


def rivets(name, items, r=0.0032):
    """teste bombate a otto lati: items = [(punto, normale)]"""
    v, f = [], []
    for p, n in items:
        p, n = Vector(p), Vector(n).normalized()
        a = n.orthogonal().normalized()
        b = n.cross(a)
        k = len(v)
        for rr, h in ((1.0, -0.1), (0.62, 0.36)):
            v += [p + (a * cos(pi * i / 4) + b * sin(pi * i / 4)) * r * rr + n * r * h for i in range(8)]
        f += [(k + i, k + (i + 1) % 8, k + 8 + (i + 1) % 8, k + 8 + i) for i in range(8)] + [tuple(k + 8 + i for i in range(8))]
    if v:
        return T.tub_uv(bx.new_object(name, v, f, C.MAT, recalc=False))


def sill_paint(o):
    """faccia interna del bordo: grigia come la vasca, nera resta la cornice dei vetri [foto fig. 1-2 e 1-4]"""
    me = o.data
    me.materials.append(C.TUB)
    uv = me.uv_layers.get("UVMap") or me.uv_layers[0]
    M = o.matrix_world
    for p in me.polygons:
        c, n = M @ p.center, (M.to_3x3() @ p.normal).normalized()
        if n.y * c.y < 0 and abs(n.y) > 0.6 and abs(c.y) < 0.43:
            p.material_index = len(me.materials) - 1
            for li in p.loop_indices:
                w = M @ me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (w.x, w.z)


def build():
    D = bpy.data.objects
    dg = bpy.context.evaluated_depsgraph_get()
    cyl = lambda nm, a, b, r, col, n=16, r2=None: C.swatch(bx.cylinder(nm, a, b, r, C.MAT, n=n, r2=r2), col)
    # rivetti: fianchi delle console, doppia fila sotto il bordo e file verticali [foto fig. 1-4]
    for tag, c0, c1, ch, sd, _ in C.CONSOLES:
        it, n = [], (0, -sd, 0)
        quad = (C.QUAD_S[tag] - 0.13, C.QUAD_S[tag] + 0.13) if sd > 0 else (9, 9)
        for q in range(int((c1 - c0 - 0.03) / 0.022)):
            s = c0 + 0.02 + q * 0.022
            if not quad[0] < s < quad[1]:
                it += [(P(s, sd * 0.2239, ch - 0.030), n)] + ([(P(s + 0.011, sd * 0.2239, ch - 0.042), n)] if q % 2 else [])
        for s in (c0 + 0.045, c0 + 0.30, c0 + 0.52, c1 - 0.02):
            it += [(P(s, sd * 0.2239, ch - 0.11 - 0.024 * q), n) for q in range(11)]
        rivets(f"Rivets_console_{tag}{sd}", it)
    # bordo dell'abitacolo e archi del tettuccio
    sill, sill_bv = {}, {}
    for sd, t in ((1, "L"), (-1, "R")):
        o = D["CanopyFrame_sill_" + t]
        bv = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])

        def top(s, sd=sd, bv=bv):
            z = max((h[0].z for y in (0.352, 0.36, 0.37, 0.38) for h in (bv.ray_cast(P(s, sd * y, 2.3), Vector((0, 0, -1))),) if h[0]), default=None)
            return z
        sill[sd], sill_bv[sd], it = top, bv, []
        sill_paint(o)
        for q in range(46):
            s = 1.68 + q * 0.046
            z = top(s)
            for dz in (0.018, 0.042):
                h = bv.ray_cast(Vector((P(s, 0, 0).x, 0, z - dz)), Vector((0, sd, 0))) if z else (None,)
                if h[0] and abs(h[0].y) < 0.42:
                    it.append((h[0], h[1] if h[1].y * sd < 0 else -h[1]))
        rivets("Rivets_sill_" + t, it, 0.0036)
    for i in (1, 2, 3, 4, "bar"):                    # "bar" = la centina del tetto
        o = D[f"CanopyFrame_{i}"]
        it = []
        for p in o.data.polygons:
            c, n = o.matrix_world @ p.center, (o.matrix_world.to_3x3() @ p.normal).normalized()
            if abs(n.x) < 0.3 and n.dot(Vector((0, -c.y, 0.2 - c.z))) > 0:
                it += [(c + (Vector((1, 0, 0)) - n * n.x) * dx, n) for dx in (-0.009, 0.009) if i != 1 or dx < 0 or c.z < 0.35]   # in alto, davanti, c'e' il parabrezza
        rivets(f"Rivets_bow_{i}", it, 0.0034)
    # (5) chiusura delle porte del tettuccio: aste, squadrette e maniglia lungo il bordo, su entrambe le porte
    for sd, t in ((1, "L"), (-1, "R")):
        for tag, a, b, c, d in (("front", 1.90, 2.12, 2.42, 2.70), ("rear", 2.88, 3.08, 3.34, 3.53)):
            H = lambda s, dz=0.030, y=0.372: Vector((P(s, 0, 0).x, sd * y, sill[sd](s) + dz))
            fo = D[f"CanopyDoor_{t}_{tag}_frame"]                        # maniglie "at the door bottom frames" [1-41]: le squadrette partono dal telaio della porta
            to_frame = lambda p, m=fo.matrix_world.copy(), fo=fo: m @ fo.closest_point_on_mesh(m.inverted() @ p)[1]
            parts = [cyl("lk", H(a), H(b, 0.036), 0.0045, "metal", 10), cyl("lk", H(a), H(a + 0.13), 0.0095, "intgray"), cyl("lk", H(c, 0.036), H(d), 0.0045, "metal", 10)]
            for s in (b, c):
                p = H(s, 0.036)
                parts += [cyl("lk", p + Vector((0, -0.010, 0)), p + Vector((0, 0.010, 0)), 0.0125, "metal", 18), cyl("lk", p + Vector((0, -0.013 * sd, 0)), p, 0.0055, "black", 12),
                          cyl("lk", to_frame(p), p, 0.0065, "intgray", 8, 0.0055)]
            hand = C.reorigin(C.join([T.tube("lk", [H(b, 0.036), H(b + 0.05, 0.050, 0.366), H(b + 0.16, 0.054, 0.362), H(c - 0.12, 0.054, 0.362), H(c - 0.04, 0.046, 0.366), H(c, 0.036)], 0.0062, "black", n=10)], f"Canopy_handle_{tag}{t}"), H(b, 0.036))
            lk = C.join(parts, f"Canopy_lock_{tag}{t}")
            door = D.get(f"CanopyDoor_{t}_{tag}_open")                  # le porte che si aprono (destre) portano con se' la chiusura
            if door:
                lk = lk or D[f"Canopy_lock_{tag}{t}"]
                lk.parent = door
                lk.matrix_parent_inverse = door.matrix_world.inverted()
            arg = {"frontL": 347, "frontR": 348, "rearL": 349, "rearR": 350}[tag + t]     # maniglia: 120 gradi verso l'alto [1-43]
            bx.animate(hand, arg, f"Canopy_handle_{tag}{t}", {0: 0, 1: -sd * 120}, axis=0)
            C.note(arg, "LOCK_" + tag[0].upper() + t, 0, 1, "maniglia della porta: 0 chiusa, 1 aperta; apre la sua porta")
            if door:
                hand.parent = door
                hand.matrix_parent_inverse = door.matrix_world.inverted()
            m = H((b + c) / 2, 0.054, 0.362)
            # mezza scatola: tutta la maniglia meno 17 mm per capo; 14 e 18 mm di spessore = STIMA, per prenderla col mouse (con 0.17 la lunghezza era negativa e la scatola a specchio)
            # sul bordo fisso e non sulla maniglia: DCS riprende il posto del punto solo dopo un clic (clickable_def_doc.txt, updatable), quindi chiudendo la porta
            # il punto restava fuori, dove stava la porta aperta, e non si poteva piu' riaprire [segnalato il 29/12/2026]
            K.connector(arg, D["CanopyFrame_sill_" + t], m, ((c - b) / 2 - 0.017, 0.014, 0.018), world=True)
        # (3) ugello orientabile dello sbrinamento, posato sul bordo; il tubo arriva da davanti, da dietro il cruscotto [foto fig. 1-4, schema fig. 1-16]. Misure e percorso STIMA
        n = Vector((-0.60, -sd * 0.72, 0.25)).normalized()
        p = Vector((P(1.745, 0, 0).x, sd * 0.392, sill[sd](1.745) + 0.045))
        q = p - n * 0.030
        foot, fn = sill_bv[sd].ray_cast(Vector((q.x + 0.012, sd * 0.395, q.z)), Vector((0, 0, -1)))[:2]
        fn = fn if fn.z > 0 else -fn
        C.join([cyl("vn", q, p, 0.026, "black", 28), cyl("vn", p, p + n * 0.006, 0.0285, "black", 28, 0.0265), cyl("vn", p + n * 0.0055, p + n * 0.0085, 0.0215, "ivory", 28, 0.0190),
                cyl("vn", p + n * 0.0080, p + n * 0.0090, 0.0145, "black", 24), cyl("vn", p + n * 0.0085, p + n * 0.0125, 0.0045, "ivory", 12),
                cyl("vn", q, foot - fn * 0.006, 0.018, "black", 20), cyl("vn", foot - fn * 0.004, foot + fn * 0.003, 0.025, "black", 24), cyl("vn", foot + fn * 0.003, foot + fn * 0.007, 0.0215, "black", 24, 0.0185),
                T.tube("vn", [q + n * 0.006] + [Vector((x, sd * y, z)) for x, y, z in ((3.320, 0.399, -0.200), (3.370, 0.388, -0.205), (3.420, 0.345, -0.205), (3.460, 0.295, -0.205))], 0.018, "black", n=20)], "Defrost_nozzle_" + t)
    # termometro: disco di fissaggio sul vetro, gambo, lancetta (arg 116)
    c0, ax = P(2.02, 0.480, 1.85), Vector((0.45, 0.89, 0)).normalized()
    p = c0 + ax * 0.020
    gl = D["CanopyDoor_L_front_glass"]              # il gambo arriva al vetro e il disco ci sta appoggiato (prima si fermava 3 mm prima)
    G = BVHTree.FromPolygons([gl.matrix_world @ v.co for v in gl.data.vertices], [tuple(q.vertices) for q in gl.data.polygons])
    g, gn = G.ray_cast(p, ax)[:2]
    gn = gn if gn.dot(ax) > 0 else -gn
    C.join([cyl("Fat", p, g - gn * 0.0003, 0.0055, "metal", 12), cyl("Fat", g - gn * 0.0035, g - gn * 0.0003, 0.012, "metal", 20), cyl("Fat", c0 - ax * 0.0010, c0 - ax * 0.0030, 0.0022, "metal", 12)], "Fat_stem")
    piv = K.empty("PIV_OAT", K.frame_of(c0, next(g for g in C.REGIONS if g["name"] == "fat")))
    piv.empty_display_size = 0.01
    a = K.local()
    a.add([(-.0010, -.004, .0014), (.0010, -.004, .0014), (.0004, .0180, .0014), (-.0004, .0180, .0014)], [(0, 1, 2, 3)], "white")
    nd = a.build("N_OAT")
    nd.parent, nd.matrix_parent_inverse = piv, Matrix.Identity(4)
    bx.animate(nd, 116, "N_OAT", C.spread({0: -OAT(-70), 1: -OAT(40)}), axis=2)
    C.note(116, "OAT", 0, 1, "aria esterna, (T + 70) / 110, T in gradi C")
    # (8) indicatore d'avvicinamento, tre luci, a sinistra dello schermo FLIR
    b = [T.box("ai", (1.600, 1.640), (0.118, 0.146), (2.058, 2.128), "black", 0.003), T.box("ai", (1.605, 1.625), (0.127, 0.137), (2.03, 2.06), "black")]
    C.join(b, "Approach_indexer")                   # tre lampade rosse [NATOPS 1-34], accese dagli arg 340-342: vedi lamps()
    # (17) luce di servizio, (19) tubo di sfogo
    p = P(2.60, -0.352, 1.772)
    C.join([cyl("ul", p, p + Vector((0.055, 0.012, -0.006)), 0.0125, "black", 18), cyl("ul", p + Vector((0.055, 0.012, -0.006)), p + Vector((0.063, 0.014, -0.007)), 0.0145, "black", 18),
            cyl("ul", p, p + Vector((0, -0.03, 0)), 0.005, "metal", 8)], "Utility_light")
    p = P(2.13, -0.203, 1.500)
    C.join([cyl("rt", p, p + Vector((0.006, 0.010, 0.040)), 0.010, "black", 18, 0.0235), T.tube("rt", [p, p + Vector((-0.02, -0.004, -0.07)), p + Vector((-0.03, -0.010, -0.16)), p + Vector((-0.05, -0.012, -0.26))], 0.0075, "black", n=10)],
           "Relief_tube")
    # (26) impugnatura del visore di tracciamento sulla console destra dell'osservatore
    a = P(3.085, -0.285, 1.706)
    pr = [(0.0, 0.020), (0.012, 0.0165), (0.030, 0.0150), (0.060, 0.0175), (0.088, 0.0195), (0.108, 0.0205), (0.126, 0.0185), (0.138, 0.0120), (0.142, 0.004)]
    ax = Vector((0.18, 0.0, 1.0)).normalized()
    g = [T.box("sg", (3.008, 3.184), (-0.352, -0.229), (1.700, 1.726), "black", 0.004)]
    g += [cyl("sg", P(s_, y_, 1.726), P(s_, y_, 1.7275), 0.0040, "metal", 12) for s_ in (3.020, 3.172) for y_ in (-0.241, -0.340)]
    g += [cyl("sg", P(3.150, -0.330, 1.726), P(3.150, -0.330, 1.730), 0.0055, "metal", 14), cyl("sg", P(3.150, -0.330, 1.730), P(3.156, -0.330, 1.745), 0.0022, "metal", 10, 0.0030)]      # levetta accanto all'impugnatura (27)
    g += [cyl("sg", a + ax * (0.02 + z0), a + ax * (0.02 + z1), r0, "black", 22, r1) for (z0, r0), (z1, r1) in zip(pr, pr[1:])]
    g.append(cyl("sg", a + ax * 0.135 + Vector((-0.017, 0, 0)), a + ax * 0.137 + Vector((-0.024, 0, 0.001)), 0.0055, "red", 14))
    C.join(g, "Sight_control")
    # (28-30) resto delle console dell'osservatore: coperchi avvitati e tubo dell'ossigeno a spirale; niente pannelli, nella figura non ce ne sono
    for nm, s0, s1, sd in (("L", 3.495, 3.712, 1), ("R", 3.268, 3.712, -1)):
        T.box("Console_cover_" + nm, (s0, s1), (sd * 0.231, sd * 0.354), (1.700, 1.7075), None, 0.0015)
        nq = max(int((s1 - s0) / 0.07), 2)
        C.join([cyl("cc", P(s0 + 0.010 + (s1 - s0 - 0.020) * q / nq, sd * y_, 1.7070), P(s0 + 0.010 + (s1 - s0 - 0.020) * q / nq, sd * y_, 1.7088), 0.0040, "metal", 12) for q in range(nq + 1) for y_ in (0.239, 0.346)], "Console_cover_screws_" + nm)
    C.join([T.tube("ho", [P(3.440, -0.300, 1.705), P(3.455, -0.300, 1.790), P(3.505, -0.285, 1.840), P(3.560, -0.262, 1.800), P(3.575, -0.250, 1.700)], 0.0150, "gray", n=12, rings=34, amp=0.07),
            cyl("ho", P(3.440, -0.300, 1.706), P(3.440, -0.300, 1.722), 0.0210, "metal", 24)], "Hose_oxygen_rear")
    gear_handle()
    if C.IS_D:
        fire_grip()
        import cockpit_sight
        cockpit_sight.build()


def hang_oat():
    """il termometro e' fissato al vetro della porta sinistra davanti: quadrante, gambo e lancetta si alzano con lei (arg 87). Dopo build_details()"""
    D = bpy.data.objects
    door = D.get("CanopyDoor_L_front_open")
    if door:
        bpy.context.view_layer.update()
        for nm in ("Detail_fat", "Fat_stem", "PIV_OAT"):
            D[nm].parent = door
            D[nm].matrix_parent_inverse = door.matrix_world.inverted()


def gear_handle():
    """
    (7) leva del carrello dell'osservatore, sotto il bordo sinistro del cruscotto [fig. 1-5]. Solo per estendere, senza sblocco ne' luce [NATOPS 1-32].
    Usa l'argomento 130 della leva del pilota: il manuale parla di rinvii meccanici alla stessa valvola; che le due leve si muovano insieme e' dedotto.
    """
    cyl = lambda a, b, r, col, n=18, r2=None: C.swatch(bx.cylinder("gh", a, b, r, C.MAT, n=n, r2=r2), col)
    s, y, h = 2.885, 0.262, 1.722
    c, V = P(s, y, h), lambda dx, dy, dz=0.0: P(s + dx, y + dy, h + dz)
    br = [T.box("gh", (2.800, 2.850), (y - 0.028, y + 0.028), (1.752, 1.7605), "intgray", 0.001)]
    for sd in (-1, 1):                              # orecchie della forcella e perno
        o = bx.new_object("gh", [P(a, y + sd * d, b) for d in (0.0235, 0.0275) for a, b in ((2.806, 1.754), (2.892, 1.738), (2.899, 1.722), (2.892, 1.709), (2.876, 1.709), (2.806, 1.738))],
                          [tuple(range(6)), tuple(range(6, 12))] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], C.MAT, recalc=True)
        br += [C.swatch(o, "intgray"), cyl(V(0, sd * 0.027), V(0, sd * 0.036), 0.0085, "metal")]
    C.join(br, "Gear_bracket_rear")
    v = []
    for dx, w, t in ((0.0, 0.0125, 0.0085), (0.020, 0.0105, 0.0065), (0.070, 0.0080, 0.0050)):
        v += [V(dx, a * w, b * t) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(0, 1, 2, 3), (8, 9, 10, 11)] + [(q * 4 + i, q * 4 + (i + 1) % 4, q * 4 + 4 + (i + 1) % 4, q * 4 + 4 + i) for q in (0, 1) for i in range(4)]
    parts = [C.swatch(T.bevel(bx.new_object("gh", v, f, C.MAT, recalc=True), 0.0016), "metal"), cyl(V(0, -0.0225), V(0, 0.0225), 0.0105, "metal", 22)]
    k = 0.082                                       # pomello a forma di ruota, come quello del pilota [STIMA]
    for a, b, r, r2, col in ((-0.0095, 0.0095, 0.0180, 0.0180, "ivory"), (0.0095, 0.0130, 0.0180, 0.0135, "ivory"), (-0.0130, -0.0095, 0.0135, 0.0180, "ivory"), (-0.0140, 0.0140, 0.006, 0.006, "metal")):
        parts.append(cyl(V(k, a), V(k, b), r, col, 24, r2))
    o = C.reorigin(C.join(parts, "Gear_lever_rear"), c)
    bx.animate(o, 130, "Gear_lever_rear", {0: 28, 1: -28}, axis=1)
    K.connector(130, o, V(k, 0), (0.0180, 0.0140, 0.0180), "R", world=True)


def fire_grip():
    """(8) impugnatura di tiro dell'osservatore: fissa, un solo pulsante LASER [fig. 8-10, NATOPS 8-14]. Altezza 14 cm, spessore e attacco [STIMA]"""
    K, s0, yc, hb, n = 0.140 / 1390, 2.932, 0.321, 1.800, 28
    ring = lambda: ((2 * pi * i / n) for i in range(n))
    sp = lambda q, e=2 / 2.7: (abs(q) ** e) * (1 if q >= 0 else -1)
    cy = lambda x: yc - (x - 478) * K

    def half(row):                                  # mezzo spessore, dalla testa alla base
        pts = ((60, 0.008), (75, 0.0135), (100, 0.0170), (150, 0.0190), (440, 0.0195), (530, 0.0165), (1000, 0.0160), (1240, 0.0165), (1290, 0.0215), (1395, 0.0225), (1430, 0.0195), (1450, 0.011))
        for (a, u), (b, w) in zip(pts, pts[1:]):
            if a <= row <= b:
                return u + (w - u) * (row - a) / (b - a)
    v = []
    for row, l, r in FCG:
        m, w, d = cy((l + r) / 2), (r - l) / 2 * K, half(row)
        v += [P(s0 + d * sp(sin(a)), m + w * sp(cos(a)), hb + (1450 - row) * K) for a in ring()]
    N = len(FCG)
    f = [(q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i) for q in range(N - 1) for i in range(n)] + [tuple(range(n)), tuple((N - 1) * n + i for i in range(n))]
    body = C.swatch(bx.new_object("fg", v, f, C.MAT, recalc=True), "knob")
    for p in body.data.polygons:
        p.use_smooth = True
    body.data.set_sharp_from_angle(angle=radians(50))
    cyl = lambda a, b, r, col, nn=18, r2=None: C.swatch(bx.cylinder("fg", a, b, r, C.MAT, n=nn, r2=r2), col)
    h = hb + (1450 - 380) * K                       # attacco: staffa sul fianco del cruscotto e perno dietro la testa
    parts = [body, T.box("fg", (2.800, 2.850), (0.341, 0.364), (h - 0.022, h + 0.022), "intgray", 0.002), cyl(P(2.848, 0.3525, h), P(s0, 0.3525, h), 0.0085, "black")]
    parts += [cyl(P(2.848, 0.3525, h + dz), P(2.853, 0.3525, h + dz), 0.0040, "metal", 12) for dz in (-0.015, 0.015)]
    by, bh = cy(400), hb + (1450 - 195) * K         # pulsante sopra la scritta
    face = s0 + 0.0190
    parts.append(cyl(P(face - 0.004, by, bh), P(face + 0.0012, by, bh), 0.0078, "metal", 24, 0.0072))
    C.join(parts, "Fire_grip")
    btn = C.join([cyl(P(face - 0.002, by, bh), P(face + 0.0036, by, bh), 0.0056, "black", 24), cyl(P(face + 0.0036, by, bh), P(face + 0.0044, by, bh), 0.0056, "black", 24, 0.0044)], "Fire_grip_button")
    T.anim_vec(C.reorigin(btn, P(face, by, bh)), 147, "Fire_grip_button", Vector((0.0022, 0, 0)))
    C.note(147, "control", 0, 1, "pulsante LASER dell'impugnatura di tiro dell'osservatore (1 = premuto)")
    x0, y0, w, hh = FCG_PX                          # targhetta
    a, b, z = 0.0085, 0.0085 * hh / w, hb + (1450 - 340) * K
    y = cy(430)
    q = bx.new_object("Fire_grip_label", [P(face + 0.0009, y + a, z - b), P(face + 0.0009, y - a, z - b), P(face + 0.0009, y - a, z + b), P(face + 0.0009, y + a, z + b)], [(0, 1, 2, 3)], C.MAT, recalc=False)
    uv = q.data.uv_layers.get("UVMap") or q.data.uv_layers.new(name="UVMap")
    for l, (px, py) in zip(uv.data, ((x0, y0), (x0 + w, y0), (x0 + w, y0 + hh), (x0, y0 + hh))):
        l.uv = (px / C.SIZE, py / pp.SIZE_Y)
