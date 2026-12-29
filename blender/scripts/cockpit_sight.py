"""
Visore di mira con il suo pannello, bussola di riserva, sgancio d'emergenza dei carichi, specchietti [foto fig. 8-1 A "OPTICAL SIGHT AND CONTROL PANEL"].
Nessuna misura nella figura: tutte le quote in metri sono STIMA, prese in proporzione al vetro (0.10 x 0.11).
Il vetro riflettente e' inclinato con il bordo basso verso il pilota, come nella foto (la luce sale, si riflette sulla lente in alto e torna).
"""
import bpy
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
import build_exterior as bx
import panel_paint as pp
import cockpit_tub as T
import cockpit_controls as K
P = bx.P
C = None
WH, INK = pp.WHITE, (0.05, 0.05, 0.05)
PLATE = dict(px=(2540, 6040), k=6000.0, w=0.246, h=0.065, O=(1.6785, 0.123, 2.341))
EMER = dict(px=(2540, 6480), k=7400.0, w=0.0240, h=0.0260)      # targhetta chiara STORES / EMER / REL
EMER_N = Vector((-cos(radians(30)), 0, sin(radians(30))))       # il corpo guarda in su, verso il pilota
INV = dict(px=(2940, 6480), k=6000.0, w=0.062, h=0.028, O=(3.196, -0.3600, 1.7045))
MIL_PX, CARD_PX, TAB_PX, FLAP_PX = (2540, 6960, 1500, 200), (2540, 7200, 1500, 190), (2940, 6700, 420, 70), (3400, 6690, 260, 150)
SC, HC, RG = 1.720, 2.2025, 0.052                   # asse del visore, centro del vetro, raggio della corona dei millesimi
MIL_DEG = 0.44                                      # gradi di corona per millesimo: tacche da 10 mil ogni 4 mm


def paint(img, module):
    global C
    C = module
    # pannello di comando
    g = PLATE
    (x0, y0), k = g["px"], g["k"]
    w, h = g["w"] * k, g["h"] * k
    pp.rect(img, x0, y0, x0 + w, y0 + h, (0.115, 0.115, 0.118), border=2, bcolor=(0.22, 0.22, 0.22), radius=22, h=125)
    C.region("sightpanel", x0, y0, w, h, k, P(*g["O"]))
    C.raised(x0, y0, x0 + w, y0 + h, 0.0025)
    X, Y = (lambda f: x0 + f * w), (lambda f: y0 + f * h)
    for fx, fy, s in ((.125, .80, "SMOKE"), (.125, .72, "GEN"), (.225, .72, "ENABLE"), (.225, .12, "OFF"), (.435, .515, "ON"), (.435, .085, "OFF"), (.640, .10, "NO.1"), (.765, .10, "OFF")):
        pp.text(img, X(fx), Y(fy), s, 2.0)
    for fx, fy in ((.115, .40), (.215, .40), (.375, .28)):
        C.FEAT.append(("tog", X(fx), Y(fy), None if fx > .3 else 180, .0050))
    C.FEAT.append(("tog", X(.625), Y(.46), None, .0050, "ball")); K.bind("SIGHT_FIL")
    C.FEAT.append(("knob", X(.725), Y(.50), .0140 * k)); K.bind("SIGHT_BRT")
    for fx, fy in ((.440, .74), (.450, .30)):
        C.FEAT.append(("knob", X(fx), Y(fy), .0085 * k))
    for i, (fx, fy) in enumerate(((.045, .84), (.545, .86), (.835, .90), (.945, .86), (.815, .22), (.045, .14))):
        C.FEAT.append(("phil", X(fx), Y(fy), .0032 * k))
    for fx, fy in ((.945, .60), (.945, .36), (.125, .92)):
        C.FEAT.append(("dome", X(fx), Y(fy), .0032 * k, "ivory"))
    # corona dei millesimi: "MILS X 10", una tacca ogni 10 mil, numeri ogni 50
    x, y, w, h = MIL_PX
    pp.rect(img, x, y, x + w, y + h, (0.045, 0.045, 0.047), clean=True)
    u = lambda m: x + w * (m + 60) / 400.0
    for m in range(0, 271, 10):
        pp.line(img, u(m), y + 22, u(m), y + (105 if m % 50 == 0 else 80), 7, WH)
        if m % 50 == 0:
            pp.text(img, u(m), y + 138, str(m // 10), 7.0)
    pp.text(img, u(-34), y + 60, "MILS X 10", 4.2)
    # rosa della bussola: dalla parte del pilota si legge la prua, i valori calano verso destra come su ogni bussola a liquido
    x, y, w, h = CARD_PX
    pp.rect(img, x, y, x + w, y + h, (0.030, 0.030, 0.032), clean=True)
    for q in range(0, 361, 5):
        a = x + w * (1 - q / 360.0)
        pp.line(img, a, y + 12, a, y + (62 if q % 30 == 0 else 48 if q % 10 == 0 else 32), 5 if q % 10 == 0 else 3, WH)
    for q in range(0, 361, 30):
        pp.text(img, x + w * (1 - q / 360.0), y + 118, {0: "N", 90: "E", 180: "S", 270: "W", 360: "N"}.get(q) or str(q // 10), 10.5)
    x, y, w, h = TAB_PX
    pp.rect(img, x, y, x + w, y + h, (0.74, 0.73, 0.66), clean=True)
    pp.text(img, x + w / 2, y + h / 2, "CLEAR", 6.6, INK)
    x, y, w, h = FLAP_PX
    pp.rect(img, x, y, x + w, y + h, (0.075, 0.075, 0.078), clean=True)
    pp.text(img, x + w / 2, y + h / 2, "FLAP", 9.0)
    # (3) sgancio d'emergenza dei carichi: targhetta alla destra del corpo cilindrico [fig. 1-3 n. 3; foto fig. 8-1 D]
    (x, y), k = EMER["px"], EMER["k"]
    w, h = EMER["w"] * k, EMER["h"] * k
    pp.rect(img, x, y, x + w, y + h, (0.74, 0.73, 0.66), border=2, bcolor=(0.30, 0.30, 0.28), radius=8, h=125)
    g = emer_frame()
    C.region("emerrel", x, y, w, h, k, g["O"] + g["right"] * .0215 - g["up"] * EMER["h"] / 2 - g["n"] * .0060, right=g["right"], up=g["up"], n=g["n"])
    C.raised(x, y, x + w, y + h, 0.0015)
    for i, s in enumerate(("STORES", "EMER", "REL")):
        pp.text(img, x + w * .54, y + h * (.77 - .27 * i), s, 3.5, INK)
    for _, s_, (px_, py_) in T.FOOT:                # scritte delle pedane dell'osservatore
        pp.rect(img, px_, py_, px_ + 168, py_ + 54, (0.10, 0.10, 0.102), radius=4, h=125)
        pp.text(img, px_ + 84, py_ + 27, s_, 3.0)
    # (287) interruttore automatico del terzo invertitore, parete destra dell'osservatore [fig. 1-12 foglio 2; posizione STIMA]
    import cockpit_panels as PN
    (x, y), k = INV["px"], INV["k"]
    w, h = INV["w"] * k, INV["h"] * k
    pp.rect(img, x, y, x + w, y + h, pp.SUB, border=2, bcolor=(0.20, 0.20, 0.20), radius=10, h=125)
    C.region("inv3", x, y, w, h, k, P(*INV["O"]), right=(-1, 0, 0), up=(0, -0.5 ** 0.5, 0.5 ** 0.5), n=(0, 0.5 ** 0.5, 0.5 ** 0.5))
    C.raised(x, y, x + w, y + h, 0.002)
    PN.inverter(img, x, y, x + w, y + h)


def emer_frame():
    """centro della ghiera: sull'angolo basso a sinistra della custodia dell'ALE-39 [fig. 1-3]; metri STIMA"""
    u0, v0 = next((e[1], e[3]) for e in C.EXTRAS if e[0] == "AlePanel_front")
    O = P(1.672, C.FRONT["yl"] - u0 * C.FW + .0120, C.FRONT["h0"] + v0 * C.FH + .0250)
    right = Vector((0, -1, 0))
    return dict(name="emer", O=O, right=right, up=EMER_N.cross(right), n=EMER_N)


def emergency_release():
    """pulsante in fondo a una ghiera svasata a strisce, su un corpo cilindrico inclinato con la sua mensola sulla palpebra [fig. 1-3 n. 3, fig. 8-1 D].
    Il manuale e' in bianco e nero: giallo, nero e rosso sono STIMA (colori d'uso per i comandi d'emergenza)"""
    g = emer_frame()
    a, z = C.Acc(g), (0, 0)
    a.revolve(z, [(0, -.0480), (.0165, -.0480), (.0195, -.0420), (.0195, -.0020), (0, -.0020)], "black", n=36)                      # corpo
    a.revolve(z, [(.0190, -.0040), (.0222, -.0010), (.0230, .0100), (.0222, .0122), (.0206, .0122), (.0140, .0010), (.0140, -.0040)], "yellow", n=40, closed=True)
    for i in range(12):                              # strisce oblique sulla svasatura e sul bordo
        q = [(rr * cos(radians(30 * i + d)), rr * sin(radians(30 * i + d)), h) for rr, h, d in ((.0142, .0016, 14), (.0205, .0123, 0), (.0223, .0124, 0), (.0223, .0124, 13), (.0205, .0123, 13), (.0142, .0016, 27))]
        a.add(q, [(0, 1, 4, 5), (1, 2, 3, 4)], "black")
    a.revolve(z, [(.0142, -.0030), (.0142, .0030), (.0132, .0040), (.0112, .0040), (.0108, .0030), (.0108, -.0030)], "metal", n=36, closed=True)     # collare chiaro
    a.box(.0150, .0215 + EMER["w"], -EMER["h"] / 2, EMER["h"] / 2, -.0130, -.0060, "black", chamfer=.001)                              # sostegno della targhetta
    a.build("Emer_rel_body")
    y, h, top = g["O"].y, g["O"].z, C.FRONT["h0"] + C.FRONT["H"] - 1.90                                                                # mensola a cuneo, scende verso destra
    x = lambda s: 5.00 - s
    v = [(x(s), y + dy, zz) for zz, (s0, s1, l, r_) in ((top - .006, (1.606, 1.652, .010, -.044)), (h - .010, (1.622, 1.660, .017, -.017))) for s, dy in ((s0, l), (s1, l), (s1, r_), (s0, r_))]
    o = C.swatch(bx.new_object("Emer_rel_mount", v, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], C.MAT), "black")
    T.bevel(o, .0025)

    def button(b):
        b.revolve(z, [(0, -.0060), (.0104, -.0060), (.0104, .0020), (.0092, .0036), (.0050, .0046), (0, .0050)], "red", n=32)
        return (0, 0, .0060), (.0200, .0200, .0060)
    K.make(dict(id="EMER_REL"), g["O"], g, button)


def uvmap(o, fn):
    """fn(indice del vertice) -> pixel dell'atlante"""
    me = o.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        a, b = fn(lp.vertex_index)
        uv.data[lp.index].uv = (a / C.SIZE, b / pp.SIZE_Y)
    return o


def raw(name, v, f, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in v], [], f)
    me.materials.append(mat)
    me.uv_layers.new(name="UVMap")
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def cylinder_band(name, r, z0, z1, f0, f1, px, n=72):
    """fascia cilindrica ad asse verticale attorno all'origine; f = angolo dal lato pilota verso destra; px(f, 0|1) -> pixel"""
    v, f, uv = [], [], []
    for i in range(n + 1):
        a = f0 + (f1 - f0) * i / n
        for j, z in enumerate((z0, z1)):
            v.append((-r * cos(radians(a)), -r * sin(radians(a)), z))
            uv.append(px(a, j))
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
    o = raw(name, v, f, C.MAT)
    uvmap(o, lambda i: uv[i])
    for p in o.data.polygons:
        p.use_smooth = True
        if p.normal.dot(Vector((p.center.x, p.center.y, 0))) < 0:
            p.flip()
    return o


def glass(name, pts, mat, want=(-1, 0, 0)):
    o = bx.new_object(name, pts, [bx.oriented(pts, tuple(range(len(pts))), want)], mat, recalc=False)
    return C.map_uv(o, lambda w: (w.y * C.SIZE, w.z * C.SIZE))


def smoke_material():
    import numpy as np
    import texture_paint as tp
    tp.save_image("ov10d_cpt_glass_smoke", np.ones((16, 16, 3), dtype=np.float32) * (0.34, 0.35, 0.33), C.TEX_DIR)
    m = bpy.data.materials["CPT_Glass"].copy()
    m.name = "CPT_Glass_smoke"
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.45
    return m


def combiner_material():
    """vetro riflettente del mirino. E' inclinato di 45 gradi e guarda in su: con il vetro lucido degli strumenti DCS ci specchiava il cielo e il sole sopra la testa, e
    diventava una lastra bianca [segnalazione del 28/12/2026]. Dal vero li' sopra c'e' la lente scura del mirino. La riflessione propria si toglie con metallo 1 e colore nero
    (specularColor = lerp(0.04, colore, metallo), Bazar/shaders/deferred/shading.hlsl), e la rugosita' spegne il lampo del sole: 5.3% -> 0 con la formula EnvBRDFApprox [da guardare in DCS]"""
    import numpy as np
    import texture_paint as tp
    one = np.ones((16, 16, 3), dtype=np.float32)
    tp.save_image("ov10d_cpt_glass_sight", one * 0.0, C.TEX_DIR, alpha=0.02)
    tp.save_image("ov10d_cpt_glass_sight_roughmet", one * (1.00, 0.70, 1.00), C.TEX_DIR, non_color=True)
    m = bpy.data.materials["CPT_Glass"].copy()
    m.name = "CPT_Glass_sight"
    return m


def build():
    MAT = C.MAT
    B = lambda s, y, h, col="black", b=0.002: T.box("si", s, y, h, col, b)
    cyl = lambda a, b, r, col, n=18, r2=None: C.swatch(bx.cylinder("si", a, b, r, MAT, n=n, r2=r2), col)
    gm = combiner_material()
    # --- corpo fisso
    q = [B((1.660, 1.752), (-0.036, 0.036), (2.284, 2.332), b=0.004), B((1.668, 1.690), (-0.030, 0.030), (2.320, 2.345), b=0.002)]
    path = [(.0600, 2.262), (.0600, 2.182), (.0555, 2.166), (.0440, 2.157), (.0265, 2.154)]            # montanti: fianchi che si chiudono in basso
    path += [(-a, b) for a, b in reversed(path)]
    v, f, n = [], [], len(path)
    for i, (y, h) in enumerate(path):
        s0, s1 = 1.678 + .010 * max(0, (2.20 - h) / .046), 1.768 - .012 * max(0, (2.20 - h) / .046)
        e = Vector((0, y, h - 2.21)).normalized() * .0032
        v += [P(s0, y, h), P(s1, y, h), P(s1, y - e.y, h - e.z), P(s0, y - e.y, h - e.z)]
    f = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(n - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(4 * (n - 1) + j for j in range(4))]
    q.append(C.swatch(bx.new_object("si", v, f, MAT), "black"))
    q += [B((1.690, 1.750), (-0.0265, 0.0265), (2.098, 2.1555), b=0.006), B((1.685, 1.755), (-0.062, 0.062), (2.258, 2.264), b=0.001)]
    q += [cyl(P(SC, 0, 2.2510), P(SC, 0, 2.2585), 0.0480, "bezel", 40), cyl(P(1.740, -0.0262, 2.1450), P(1.740, -0.0345, 2.1450), 0.0022, "metal", 10)]      # lente in alto; blocco del filtro
    # sbandometro: piastrina grigia, tubo bianco curvo su cinque piedini, pallina, lucetta sopra
    q += [B((1.752, 1.754), (0.002, 0.064), (2.291, 2.331), "gray", 0.0004)]
    arc = [P(1.7585, .033 + .025 * sin(radians(a)) / sin(radians(20)), 2.3075 + .068 * (1 - cos(radians(a)))) for a in range(-20, 21, 5)]
    q += [T.tube("si", arc, .0042, "white", n=12)] + [cyl(p + Vector((0, 0, -.0095)), p + Vector((0, 0, -.002)), .0014, "white", 8) for p in arc[::2]]
    q += [cyl(P(1.754, .040, 2.3265), P(1.768, .040, 2.3265), .0030, "metal", 12), cyl(P(1.766, .042, 2.3265), P(1.766, .026, 2.3225), .0033, "metal", 12)]
    # leva di blocco, in alto a destra
    q += [cyl(P(1.735, -.036, 2.318), P(1.735, -.052, 2.318), .0050, "metal", 14), B((1.731, 1.739), (-.062, -.050), (2.296, 2.322), "metal", .0015)]
    q += [B((1.700, 1.760), (-.066, -.036), (2.290, 2.300), "black", .001)]
    q += [B((1.7660, 1.7690), (.0238, .0250), (2.2835, 2.2905), "white", .0002)]                                # indice fisso della corona
    C.join(q, "Gunsight")
    import cockpit_dials as CD
    CD.slip_ball("Slip_ball_sight", C.swatch(C.bx.cylinder("si", P(1.7608, .033, 2.3075), P(1.7637, .033, 2.3075), .0036, C.MAT, n=20, r2=.0023), "black"), P(1.7590, .033, 2.3075 + .0783))      # 78.3 mm: raggio dell'arco
    x, y, w, h = TAB_PX
    a, b, z = .0155, .0155 * h / w, 2.1440
    tb = [P(1.7506, a, z - b), P(1.7506, -a, z - b), P(1.7506, -a, z + b), P(1.7506, a, z + b)]
    uvmap(raw("Gunsight_filter_tab", tb, [(0, 1, 2, 3)], MAT), lambda i: ((x, y), (x + w, y), (x + w, y + h), (x, y + h))[i])
    # --- corona dei millesimi: gira con la manopola (0 = zero sotto l'indice)
    x, y, w, h = MIL_PX
    f0 = -28.0                                       # l'indice sta 30 mm a sinistra dell'asse
    px = lambda a, j: (x + w * ((a - f0) / MIL_DEG + 60) / 400.0, y + j * h)
    band = cylinder_band("Gunsight_mil_ring", RG, -.0105, .0105, f0 - 58 * MIL_DEG, f0 + 338 * MIL_DEG, px, 80)
    rest = cylinder_band("si", RG, -.0105, .0105, f0 + 338 * MIL_DEG, f0 + 360 - 58 * MIL_DEG, lambda a, j: (0, 0), 30)
    C.swatch(rest, "black")
    caps = [C.swatch(cylinder_band("si", RG, -.0108 if s < 0 else .0105, -.0105 if s < 0 else .0108, 0, 360, lambda a, j: (0, 0), 72), "bezel") for s in (-1, 1)]
    disc = raw("si", [(RG * cos(2 * pi * i / 48), RG * sin(2 * pi * i / 48), -.0107) for i in range(48)], [tuple(reversed(range(48)))], MAT)
    band = C.join([band, rest, C.swatch(disc, "black")] + caps, "Gunsight_mil_ring")
    band.location = P(SC, 0, 2.2745)
    bx.animate(band, 355, "Gunsight_mil_ring", C.spread({0: 0, 1: -270 * MIL_DEG}), axis=2)
    # manopola della depressione, a destra della corona
    g = dict(right=Vector((0, -1, 0)), up=Vector((0, 0, 1)), n=Vector((-1, 0, 0)))

    def depr(a):
        a.revolve((0, 0), [(0, -.045), (.0030, -.045), (.0030, .001), (0, .001)], "metal", n=12)
        C.knob3d(a, (0, 0), .0120, skirt=False)
        return (0, 0, .006), (.0125, .0125, .0080)
    K.make(dict(id="SIGHT_DEPR"), P(1.7750, -.0560, 2.2830), g, depr)
    # --- vetri
    r = 0.055 * cos(radians(45))
    glass("Gunsight_glass", [P(SC + r, .050, HC - r), P(SC + r, -.050, HC - r), P(SC - r, -.050, HC + r), P(SC - r, .050, HC + r)], gm, (-1, 0, 1))
    rim = [T.tube("gr", [P(SC + r * e, .0505 * sd, HC - r * e) for e in (-1, 0, 1)], .0010, "metal", n=8) for sd in (-1, 1)]
    C.join(rim + [T.tube("gr", [P(SC + r * e, y_, HC - r * e) for y_ in (-.050, 0, .050)], .0010, "metal", n=8) for e in (-1, 1)], "Gunsight_glass_rim")
    glass("Gunsight_sun_shield", [P(1.745, -.0635, 2.160), P(1.735, -.105, 2.160), P(1.735, -.122, 2.250), P(1.745, -.0635, 2.252)], smoke_material())
    C.join([cyl(P(1.738, -.0725, z_), P(1.7455, -.0725, z_), .0030, "metal", 12) for z_ in (2.168, 2.180)] + [B((1.738, 1.7425), (-.0755, -.0600), (2.163, 2.185), "black", .0005)], "Gunsight_shield_clip")
    for suf, p in (("CENTER", P(SC, 0, HC)), ("DOWN", P(SC, 0, HC - .045)), ("RIGHT", P(SC, -.045, HC))):
        c = bx.connector("x", p)
        c.name = "PNT_SIGHT_" + suf                  # per la pagina del reticolo (Scripts/SIGHT)
        C.SCREEN_POINTS.append(c)
    compass()
    placards()
    emergency_release()
    mirrors()


def compass():
    """bussola di riserva: custodia quadra a spigoli tondi, a sinistra del visore sotto il pannello; rosa dall'arg 354"""
    s, y, h = 1.690, 0.100, 2.2500
    cyl = lambda a, b, r, col, n=18, r2=None: C.swatch(bx.cylinder("cp", a, b, r, C.MAT, n=n, r2=r2), col)
    O_ = lambda ds, dy, dh: P(s + ds, y + dy, h + dh)
    # custodia aperta davanti: cornice con finestra, fianchi e fondo
    W, w, R = .0340, .0245, .010
    rr = lambda a, c: [(sx * (a - c) + c * cos(radians(t)), sz * (a - c) + c * sin(radians(t))) for sx, sz, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in range(t0, t0 + 91, 18)]
    out, inn = rr(W, R), rr(w, .007)
    n = len(out)
    rows = [(out, -.052), (out, .0005), ([(a * .955, b * .955) for a, b in out], .0030), (inn, .0030), ([(a * .97, b * .97) for a, b in inn], -.0020), ([(a * .97, b * .97) for a, b in inn], -.049)]
    v = [O_(d, a, b) for lp, d in rows for a, b in lp]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(5) for i in range(n)] + [tuple(range(n)), tuple(5 * n + i for i in reversed(range(n)))]
    body = C.swatch(bx.new_object("cp", v, f, C.MAT), "black")
    parts = [body, T.box("cp", (s - .040, s - .015), (y - .012, y + .012), (h + .030, 2.345), "black", .002), T.box("cp", (s - .0010, s - .0004), (y - .0006, y + .0006), (h - .0200, h + .0200), "orange", .0001)]
    parts += [cyl(O_(.0028, a, b), O_(.0040, a, b), .0022, "metal", 10) for a in (-.0275, .0275) for b in (-.0275, .0275)]
    C.join(parts, "Standby_compass")
    x, y_, w_, h_ = CARD_PX
    r = .0205
    card = cylinder_band("Standby_compass_card", r, -.0085, .0085, 0, 360, lambda a, j: (x + 1 + (w_ - 2) * a / 360.0, y_ + j * h_), 72)
    top = [C.swatch(raw("cp", [(r * cos(2 * pi * i / 40), r * sin(2 * pi * i / 40), z)for i in range(40)], [tuple(range(40)) if z > 0 else tuple(reversed(range(40)))], C.MAT), "black") for z in (-.0085, .0085)]
    card = C.join([card] + top, "Standby_compass_card")
    card.location = O_(-.0250, 0, 0)
    bx.animate(card, 354, "Standby_compass_card", C.spread({0: 0, 1: 360}), axis=2)
    C.note(354, "bussola di riserva", 0, 1, "rosa, 0..360 gradi")
    glass("Standby_compass_glass", [O_(.0004, a, b) for a, b in inn], bpy.data.materials["CPT_Glass"])


def placards():
    """supporti: pannello del visore sull'arco, interruttore dell'invertitore sulla parete"""
    s, y, h = PLATE["O"]
    T.box("Sight_panel_mount", (1.655, s), (y - PLATE["w"] + .006, y - .006), (h + .004, h + PLATE["h"] - .004), "black", .003)


MIRROR_SPAN = 0.574, (0.375, 0.469)                 # larghezza complessiva e quote [m, assi Blender] dei due specchi
MIRROR_FLIP = (False, False)


def mirrors():
    """la faccia dello specchio ha il materiale MIRROR del plugin ED: l'immagine la disegna DCS (mirrors_data in mainpanel_init.lua)"""
    import texture_paint as tp
    m = bpy.data.materials.new("CPT_Mirror")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = (.75, .77, .78, 1), 1.0, .05
    for t in "LR":
        o = bpy.data.objects["Mirror_glass_" + t]
        o.data.materials.clear()
        o.data.materials.append(m)
        # un'immagine sola a cavallo dei due specchi, come nei moduli installati: u da sinistra a destra, v dal basso in alto.
        # Se in DCS appare rovesciata si cambia qui MIRROR_FLIP [DA PROVARE]
        w, (z0, z1) = MIRROR_SPAN
        C.map_uv(o, lambda p: ((0.5 - p.y / w if not MIRROR_FLIP[0] else 0.5 + p.y / w) * C.SIZE,
                               ((p.z - z0) / (z1 - z0) if not MIRROR_FLIP[1] else (z1 - p.z) / (z1 - z0)) * pp.SIZE_Y))
