"""
Particolari piccoli dell'esterno dell'OV-10D: muso e torretta, antenne, scaricatori d'elettricita' statica, moduli AN/ALE-39, maniglie di salita.
Chiamato da build_exterior.py (X). Quote P(s, y, h).

Fonti: NATOPS OV-10D fig. 1-1 (p014-p015: n. 2, 3, 11, 24, 27, 35, 47, 50, 51, 54, 55), fig. 1-6 (p021), fig. 1-19 (p054), testo 1-1, 1-39, 1-43, 7-16.
Scale: fianco di fig. 1-1 101.2 px/m, pianta 74.3, travi 117.6; fig. 1-19 108 px/m. Le STIME sono segnate dove stanno.
"""
from math import sin, cos, pi, radians, atan2
from mathutils import Vector, Matrix
import bpy, bmesh

ALE = dict(s=7.78, h=2.21, fw=0.366, fh=0.340, gw=0.230, gh=0.272)            # contratto cap. 7: centro, cornice, griglia
TUBE_R, TUBE_P = 0.018, 0.042                        # raggio e passo dei tubi [STIMA dalla griglia: 5 x 6 = 30]


def rod(X, name, a, b, r, mat, n=8, r2=None):
    return X.cylinder(name, X.P(*a), X.P(*b), r, mat, n=n, r2=r2)


# ------------------------------------------------------------------ muso
# facce della torretta: azimut (gradi, + a sinistra), distanza dall'asse, quota dello spigolo fra i due pannelli, rientro del pannello basso dalla verticale
FACES, FACE_D, FACE_H, FACE_RAKE = (0.0, 50.0), 0.195, 0.790, radians(38)


def turret(X, s, h, r, body, dark, glass):
    """torretta AN/AAS-37: corpo nero che esce dal ventre del muso, fianco a piombo per un terzo e poi curvo fino a un fondo quasi piatto; due facce piane, una in avanti e una a
    45-50 gradi verso sinistra, ognuna con un pannello verticale e uno rientrante, divise da una costola [foto OV-10D 155477, Cherry Point 1984, Nassau 1983, CV-60 1985; diametro
    e quota minima 0.66 dalla fig. 1-6]. Profilo e facce presi dalla foto del 155477, riportati all'altezza della figura (nella foto il corpo sporge 0.24 m, nelle fig. 1-6 e 1-19
    0.31): STIMA +-15%, il pannello basso a trapezio pure.
    Gira tutto in azimut (argomento 421). Con quelle facce e quel labbro il corpo non puo' beccheggiare: l'elevazione (422) e' del sensore, dietro i vetri scuri, e da fuori non si vede"""
    from exterior_parts import shell
    P = X.P
    ring = lambda rr, hh, n=48: [P(s + rr * cos(2 * pi * i / n), rr * sin(2 * pi * i / n), hh) for i in range(n)]
    X.cylinder("Turret_collar", P(s, 0, 1.06), P(s, 0, 0.98), r - 0.004, dark, n=32)             # chiude il muso sopra il corpo
    # orlo fisso in tinta attorno al foro del ventre (h 0.97)
    shell(X, "Turret_flange", [ring(r + 0.014, 0.985), ring(r + 0.014, 0.9655), ring(r + 0.012, 0.964), ring(r + 0.004, 0.964), ring(r + 0.003, 0.990)], body)          # senza chiusure: dentro passa il corpo
    prof = [(r, 0.988), (r, 0.900), (r, 0.855), (0.210, 0.822), (0.199, 0.790), (0.185, 0.760), (0.166, 0.730), (0.141, 0.702), (0.114, 0.680), (0.095, 0.667), (0.080, 0.660)]
    n = 48
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in ring(rr, hh, n)] for rr, hh in prof]
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    planes = []                                      # (punto, normale, asse orizzontale, asse verso il basso)
    for az in FACES:
        q = radians(az)
        f, w = Vector((cos(q), sin(q), 0)), Vector((-sin(q), cos(q), 0))                          # avanti e a sinistra della faccia, in Blender
        o = P(s, 0, FACE_H) + f * FACE_D
        k = FACE_RAKE
        planes += [(o, f, w, Vector((0, 0, -1))), (o, (f * cos(k) - Vector((0, 0, sin(k)))), w, (-f * sin(k) - Vector((0, 0, cos(k)))))]
    for co, no, _w, _d in planes:                    # il corpo e' convesso: ogni taglio piano lascia una faccia piana sola
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no, clear_outer=True)
        edge = [e for e in bm.edges if e.is_boundary]
        bmesh.ops.contextual_create(bm, geom=edge)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-4)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    idx = {v: i for i, v in enumerate(bm.verts)}
    ball = X.new_object("Turret_ball", [v.co.copy() for v in bm.verts], [tuple(idx[v] for v in f.verts) for f in bm.faces], dark)
    bm.free()
    me = ball.data
    on = [any(abs((p.center - co).dot(no)) < 1e-4 and p.normal.dot(no) > .999 for co, no, _w, _d in planes) for p in me.polygons]
    side = {}
    for p, flat in zip(me.polygons, on):
        for k in p.edge_keys:
            side.setdefault(k, []).append((flat, p.normal.copy()))
    for e in me.edges:                               # spigoli vivi attorno alle facce piane, anche dove l'angolo e' piccolo
        q = side[e.key]
        if any(f for f, _ in q) and len(q) == 2 and q[0][1].dot(q[1][1]) < .9999:
            e.use_edge_sharp = True
    out = [ball]
    # vetri in cornici da 12 mm alte 3 mm
    for j, (co, no, w, d) in enumerate(planes):
        low = j % 2
        top, bot = (.012, .120) if low else (-.152, -.010)                                       # lungo l'asse d: h 0.78-0.69 e 0.94-0.80
        a, b = (.074, .046) if low else (.074, .074)                                             # mezze larghezze: sotto lo spigolo con l'altra faccia le stringe
        ctr = Vector((0, (top + bot) / 2))
        quad = [Vector((-a, top)), Vector((a, top)), Vector((b, bot)), Vector((-b, bot))]

        def loop(grow, up):
            pts = []
            for i, c in enumerate(quad):                                                         # angoli smussati in due tratti
                e0, e1 = (quad[i - 1] - c).normalized(), (quad[(i + 1) % 4] - c).normalized()
                q = c - (e0 + e1) * grow
                for k in ((.008, 0), (.0023, .0023), (0, .008)):
                    pts.append(q + e0 * k[0] + e1 * k[1])
            return [co + w * p.x + d * p.y + no * up for p in pts]
        rows = [loop(.011, -.001), loop(.011, .003), loop(0, .003), loop(0, .0018)]
        fr = shell(X, "bz", rows, dark, smooth=30)
        pane = rows[-1]
        g = X.new_object("Turret_window_%d" % (j + 1), pane, [X.oriented(pane, list(range(len(pane))), no)], glass, recalc=False)
        out += [fr, g]
    import surfaces
    bez = surfaces.join([o for o in out if o.name.startswith("bz")], "Turret_bezel")
    return [ball, bez] + [bpy.data.objects["Turret_window_%d" % k] for k in (1, 2, 3, 4)]


def lamp(X, fus, h0=1.095):
    """faro di atterraggio e rullaggio nella punta [fig. 1-1 n. 29]: anello Ø 0.21 scuro con 12 viti a testa tonda, vetro chiaro Ø 0.15, parabola e bulbo dietro (argomento 208)
    [foto 155477, 155494, 155493: anello 0.206-0.217]. Profondita' della parabola e bulbo STIMA. Va chiamata prima di tagliare altro nel muso"""
    from exterior_parts import shell
    import cargo_bay, gear
    P, N = X.P, 32
    skin = lambda y, h: X.nose_skin(fus, y, h)
    K = cos(atan2(skin(0, h0 - .08) - skin(0, h0 + .08), .16))                                   # la pelle li' e' inclinata: tondo nel suo piano, di fronte schiacciato
    at = lambda r, out, a: (lambda y, h: P(skin(y, h) - out, y, h))(r * cos(a), h0 + r * sin(a) * K)
    ring = lambda r, out, n=N: [at(r, out, 2 * pi * k / n) for k in range(n)]
    # foro nella pelle: prisma a 32 lati lungo l'asse dell'aereo, solo davanti
    ctr = P(0, 0, h0)
    planes = [((5.40, 0, 0), (-1, 0, 0))]
    for k in range(N):
        a = 2 * pi * k / N
        planes.append((tuple(Vector((0, ctr.y + .0765 * cos(a), ctr.z + .0765 * K * sin(a)))), tuple(Vector((0, cos(a), sin(a) / K)).normalized())))
    cargo_bay.cut("Fuselage", planes)
    shell(X, "Nose_lamp_ring", [ring(.105, -.0005), ring(.1035, .0040), ring(.0775, .0040), ring(.0750, .0020), ring(.0750, -.0120)], bpy.data.materials["OV10_Dark"], smooth=30)
    G = gear.Mesh(X)
    for k in range(12):                              # teste tonde Ø 8 mm
        a = 2 * pi * (k + .5) / 12
        y, h = .0905 * cos(a), h0 + .0905 * sin(a) * K
        c, e = P(skin(y, h) - .0038, y, h), []
        u, v = (at(.0945, .0038, a) - c).normalized(), (at(.0905, .0038, a + .02) - c).normalized()
        w = u.cross(v)
        w = w if w.x > 0 else -w
        G.rings([[c + (u * cos(2 * pi * q / 8) + v * sin(2 * pi * q / 8)) * rr + w * z for q in range(8)] for rr, z in ((.0040, 0), (.0037, .0014), (.0022, .0024))])
    G.out("Nose_lamp_screws", bpy.data.materials["OV10_Metal"], 60)
    # parabola e bulbo: un oggetto solo, quello che si accende
    v, f = [], []
    R = (1, .85, .65, .42, .20)
    for q in R:
        v += ring(.0745 * q, -.008 - .050 * (1 - q * q), 24)
    f = [(k * 24 + i, k * 24 + (i + 1) % 24, k * 24 + 24 + (i + 1) % 24, k * 24 + 24 + i) for k in range(len(R) - 1) for i in range(24)]
    o = len(v)
    c = P(skin(0, h0) + .030, 0, h0)                 # bulbo Ø 30 mm
    for z, rr in ((-.030, .010), (-.008, .0145), (.004, .0130), (.012, .0075)):
        v += [c + Vector((z, rr * cos(2 * pi * i / 12), rr * sin(2 * pi * i / 12))) for i in range(12)]
    f += [(o + k * 12 + i, o + k * 12 + (i + 1) % 12, o + k * 12 + 12 + (i + 1) % 12, o + k * 12 + 12 + i) for k in range(3) for i in range(12)] + [tuple(o + 36 + i for i in range(12))]
    fix = []
    for q in f:                                      # parabola verso l'asse e in avanti, bulbo in fuori
        m = sum((Vector(v[i]) for i in q), Vector()) / len(q)
        want = (m - c) if q[0] >= o else Vector((1, 0, 0)) + (Vector((m.x, ctr.y, ctr.z)) - m) * 5
        a, b, d = (Vector(v[i]) for i in q[:3])
        fix.append(q if (b - a).cross(d - a).dot(want) >= 0 else tuple(reversed(q)))
    X.new_object("Nose_lamp_lens", v, fix, bpy.data.materials["OV10_Metal"], smooth_angle=60, recalc=False)
    v = [at(0, .0005, 0)] + [p for r in (.030, .055, .0752) for p in ring(r, .0005 if r < .07 else -.0015, 24)]
    f = [(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)] + [(1 + k * 24 + i, 25 + k * 24 + i, 25 + k * 24 + (i + 1) % 24, 1 + k * 24 + (i + 1) % 24) for k in range(2) for i in range(24)]
    X.new_object("Nose_lamp_glass", v, [X.oriented(v, q, (1, 0, -.6)) for q in f], bpy.data.materials["OV10_Glass"], smooth_angle=60, recalc=False)


def pitot(X, body, metal):
    """asta anemometrica [fig. 1-1 n. 1; foto CV-60 1985 e 155499]: tubo in tinta da Ø 48 a 30 mm con raccordo alla radice, gradino, punta metallica Ø 15 mm con foro da 6"""
    import gear
    L = lambda s: (-.690 - s) / .390                 # frazione lungo il tubo, da s -0.69 a -1.08
    gear.Mesh(X).tube((-.690, 0, 1.20), (-1.080, 0, 1.20), [(0, .036), (L(-.712), .032), (L(-.726), .0275), (L(-.742), .0250), (L(-.765), .0240), (.62, .0185), (.985, .0152), (1, .0140)], 16).out("Pitot_base", body, 50)
    gear.Mesh(X).tube((-1.070, 0, 1.20), (-1.290, 0, 1.20), [(0, .0095), (.060, .0095), (.085, .0075), (.955, .0075), (.985, .0062), (1, .0045), (1, .0030), (.90, .0028)], 16).out("Pitot", metal, 45)


def scoop(X, fus, side, sd, body):
    """presa d'aria sul fianco del muso [fig. 1-1 n. 28; foto 155477, 155499]: bocca rettangolare verticale chiusa a s -0.10, spigoli esterni tondi (raggio 25 mm), labbro da 4 mm,
    condotto nero profondo 12 cm, coda a goccia fino a s 0.19, flangia da 15 mm avvitata. Bocca +-4 cm"""
    from exterior_parts import side_y
    P = X.P
    h0, h1, yo, rc, M = .985, 1.105, .392, .025, -.100
    hc, hh = (h0 + h1) / 2, (h1 - h0) / 2
    skin = lambda s, h: side_y(X, fus, s, h)

    def half(s, k, d=0.0):
        """contorno fuori dalla pelle, dal basso all'alto; k = 1 alla bocca, 0 in coda; d = spessore tolto"""
        a = max(hh * k, .002) - d
        r = min(rc, a * .8) - (d if a > .02 else 0)
        y = lerp(skin(s, hc) + .001, yo, k) - d if s > M + .13 else yo - d
        arc = [(y - r + r * cos(q), a - r + r * sin(q)) for q in (0, pi / 6, pi / 3, pi / 2)]
        arc = [(max(p, skin(s, hc + q) + .0012), q) for p, q in arc]
        return [(p, hc - q) for p, q in reversed(arc)] + [(p, hc + q) for p, q in arc], a
    lerp = lambda a, b, t: a + (b - a) * t
    st = [(M, 1), (M + .012, 1)] + [(s, max(1 - ((s - .02) / .172) ** 2, 0) ** .5) for s in (.030, .070, .105, .135, .160, .178, .188)] + [(.196, 0)]
    rows, nails = [], []
    for i, (s, k) in enumerate(st):
        c, a = half(s, k)
        up = .0003 if i in (0, len(st) - 1) else .0022                          # flangia: dal filo della pelle ai 2 mm
        f = [(skin(s, hc - a - w) + z, hc - a - w) for w, z in ((.015, .0003), (.0135, up), (.001, up))]
        g = [(skin(s, hc + a + w) + z, hc + a + w) for w, z in ((.001, up), (.0135, up), (.015, .0003))]
        rows.append([P(s, sd * y, h) for y, h in f + c + g])
        if 0 < i < len(st) - 1:
            nails += [(s, sd * (skin(s, hc + q * (a + .0075)) + up), hc + q * (a + .0075)) for q in (-1, 1)]
    for s in (-.045, -.005):
        nails += [(s, sd * (skin(s, hc + q * (hh + .0075)) + .0022), hc + q * (hh + .0075)) for q in (-1, 1)]
    n = len(rows[0])
    v = [p for r in rows for p in r]
    f = [(k * n + i, k * n + i + 1, k * n + n + i + 1, k * n + n + i) for k in range(len(rows) - 1) for i in range(n - 1)]
    fix = [X.oriented(v, q, (0, sd, .2 if q[0] % n >= n // 2 else -.2)) for q in f]
    # labbro: dal contorno esterno a quello interno, poi il condotto
    deep = (M, M + .025, M + .055, M + .085, M + .120)
    inn = [[P(s, sd * y, h) for y, h in half(s, 1, .004)[0]] for s in deep]
    wall = [[P(s, sd * (skin(s, hc + q * (hh - .004)) + .0070), hc + q * (hh - .004)) for q in (1, .6, .2, -.2, -.6, -1)] for s in deep]
    o, m = len(v), 8
    v += inn[0]
    fix += [X.oriented(v, (3 + i, 4 + i, o + i + 1, o + i), (1, 0, 0)) for i in range(m - 1)]
    v += [wall[0][-1], wall[0][0]]                                              # il labbro continua sopra e sotto fino alla pelle: li' restava una fessura di 4 mm
    fix += [X.oriented(v, q, (1, 0, 0)) for q in ((2, 3, o, o + m), (10, 11, o + m + 1, o + m - 1))]
    obj = X.new_object(f"Nose_scoop_{side}", v, fix, body, smooth_angle=50, recalc=False)
    import canopy
    canopy.heads(obj, nails, .0030)
    loop = [a + b for a, b in zip(inn, wall)]
    c = len(loop[0])
    d = [p for r in loop for p in r]
    axis = lambda q: P(st[0][0] + .06, sd * (skin(M + .06, hc) + .030), hc) - sum((d[i] for i in q), Vector()) / 4
    f = [(k * c + i, k * c + (i + 1) % c, k * c + c + (i + 1) % c, k * c + c + i) for k in range(4) for i in range(c)]
    want = lambda q: Vector((0, sd, 0)) if m <= q[0] % c < c - 1 else axis(q) * Vector((0, 1, 1))      # la parete contro la pelle guarda sempre in fuori
    f = [X.oriented(d, q, want(q)) for q in f] + [X.oriented(d, tuple(range(4 * c, 5 * c)), (1, 0, 0))]
    X.new_object(f"Intake_Nose_scoop_{side}", d, f, body, recalc=False)                             # nero, vedi texture_paint.py
    return obj


def nose(X, fus, cn, body, dark, metal):
    """sonda d'incidenza, sportello dell'aria dinamica davanti al parabrezza, spirali dell'APR-39, cornici delle luci di formazione, tergicristallo"""
    from exterior_parts import side_y, plates
    import gear
    P = X.P
    # sonda [n. 24]: lato sinistro, disco nero Ø 0.11 [foto 155470], cono di 0.10 [lunghezza e forma STIMA]
    s, h = 1.345, 1.32
    y = side_y(X, fus, s, h)
    rod(X, "AoA_base", (s, y - 0.010, h), (s, y + 0.006, h), 0.055, body, 28, 0.050)
    rod(X, "AoA_probe", (s, y + 0.004, h), (s, y + 0.106, h), 0.0125, metal, 14, 0.007)
    # sportello dell'aria dinamica [n. 2; 1-39 "ram-air door", si blocca dove si vuole]: a filo sulla mezzeria, incernierato dietro. Aperto e con le guance in CV-60 1985, chiuso
    # sul 155477. Qui socchiuso: labbro su di 25 mm. Contorno s 0.73-0.85 e larghezza 0.155: +-3 cm, STIMA
    s0, s1, w, up, t = .732, .850, .0775, .025, .003
    top = lambda q, yy: cn.fus_h(q, yy)
    lid = lambda q, yy, z: P(q, yy, top(q, yy) + .0015 + up * (s1 - q) / (s1 - s0) + z)
    ys, ss = [w * (k / 3 - 1) for k in range(7)], [s0, (s0 + s1) / 2, s1]
    G = gear.Mesh(X)
    v, m = G.v, len(ys)
    for z in (t, 0):
        v += [lid(q, yy, z) for q in ss for yy in ys]
    N = m * len(ss)
    G.f += [(k * N + r * m + c, k * N + r * m + c + 1, k * N + r * m + m + c + 1, k * N + r * m + m + c) for k in (0, 1) for r in range(2) for c in range(m - 1)]
    rim = [(0, c) for c in range(m)] + [(1, m - 1), (2, m - 1)] + [(2, c) for c in range(m - 2, -1, -1)] + [(1, 0)]
    G.f += [(a * m + b, c * m + d, N + c * m + d, N + a * m + b) for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1])]
    for sd in (-1, 1):                               # guance triangolari
        y0, y1 = sorted((sd * (w - .001), sd * (w - .005)))
        G.rings([[P(q, yy, z) for q, z in ((s0 + .004, top(s0, w) - .002), (s1, top(s1, w) - .002), (s0 + .004, top(s0, w) + up))] for yy in (y0, y1)])
    G.out("RamInlet", body, 30)
    v = [P(q, yy, top(q, yy) + .0010) for q in (s0 + .001, (s0 + s1) / 2, s1) for yy in (-w + .004, 0, w - .004)]
    X.new_object("Intake_ram", v, [X.oriented(v, (r * 3 + c, r * 3 + c + 1, r * 3 + c + 4, r * 3 + c + 3), (0, 0, 1)) for r in (0, 1) for c in (0, 1)], dark, recalc=False)
    # AN/APR-39: antenne a spirale ai lati della punta [TACMAN NWP 55-6-OV10A/D 1992 fig. 17-1; foto CV-60 1985, 155470, 155494]. Assenti nel 1984: giuste per la livrea del 1990.
    # Anello Ø 0.12 a doppio gradino, disco Ø 0.08, quattro viti; diametro e angolo +-15%
    for sd, tag in ((1, "L"), (-1, "R")):
        c, o = Vector((-.52, sd * (side_y(X, fus, -.52, 1.13) + .012), 1.13)), Vector((-.82, sd, 0)).normalized()
        u, e = Vector((1, sd * .82, 0)).normalized(), Vector((0, 0, 1))
        ring = lambda rr, z: [P(*(c + o * z + (u * cos(2 * pi * k / 20) + e * sin(2 * pi * k / 20)) * rr)) for k in range(20)]
        G = gear.Mesh(X)
        G.rings([ring(*q) for q in ((.060, -.045), (.060, .010), (.0585, .012), (.050, .012), (.050, .020), (.0485, .022), (.041, .022), (.040, .020), (.038, .0205), (.012, .0225))])
        import canopy
        canopy.heads(G.out(f"APR39_nose_{tag}", dark, 35), [c + o * .012 + (u * cos(a) + e * sin(a)) * .0542 for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)], .0036)
    # cornici nere delle luci di formazione: 8 mm attorno al vetro 0.105 x 0.065 di exterior_parts.lights [foto 155477, CV-60, 155470]
    plates(X, "Nose_form_frame", fus, 0.0, (1, -1), .687, .808, 1.210, .081, dark, off=.0022)
    return wiper(X, cn, dark)


def mirrors(X, dark, metal):
    """due specchietti sull'arco del parabrezza [1-51]: stessi posto e misure di quelli dell'abitacolo (cockpit_tub.py, dal locator delle fig. 1-2 e 1-4), 0.17 x 0.06 STIMA.
    Solo per chi guarda da fuori: in prima persona li nasconde l'argomento 114"""
    parts = {"CockpitMirror": [], "CockpitMirror_glass": []}
    for sd in (1, -1):
        for nm, x, y, z, mat in (("CockpitMirror", (-.012, .012), .085, .030, dark), ("CockpitMirror_glass", (.0122, .0128), .077, .022, metal)):
            fr = Matrix.Translation(X.P(1.722, sd * .205, 2.322)) @ Matrix.Rotation(radians(-sd * 14), 4, 'X') @ Matrix.Rotation(radians(12), 4, 'Y')
            o = X.obox("mr", fr, (-x[1], -x[0]), (-y, y), (-z, z), mat)                          # la faccia guarda il pilota, verso coda
            parts[nm].append(o)
    import surfaces
    for nm, q in parts.items():
        surfaces.join(q, nm)


def belly(X, fus, body, dark):
    """sotto la pancia: staffa a U dietro il portellino del controvento anteriore [foto 155477, 155494: in tinta ventre, basi tonde svasate; s 2.45 +-0.10 dalla
    prospettiva del 155477 con larghezza 0.60 STIMA; piu' avanti toccherebbe il portellino aperto] e braccio della scaletta ripiegato verso coda
    [fig. 1-19: cerniera a s 2.36 sul ventre destro; quota y STIMA]. Il gradino in punta della figura non e' modellato: come si ripiega non si vede in nessuna fonte"""
    import gear
    P = X.P

    def low(s, y):
        top, bot, w, e, eb = X.section_at(fus, s)
        return (top + bot) / 2 - (top - bot) / 2 * (1 - (abs(y) / w) ** eb) ** (1 / eb)

    def tube(G, pts, r, n=12):
        q = [Vector(p) for p in pts]
        rows = []
        for i, p in enumerate(q):
            d = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized()
            a = d.cross(Vector((1, 0, 0)) if abs(d.x) < .9 else Vector((0, 1, 0))).normalized()
            b = d.cross(a)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            rows.append([P(*(p + (a * cos(2 * pi * k / n) + b * sin(2 * pi * k / n)) * rr)) for k in range(n)])
        G.rings(rows)
    s, y, z, c = 2.45, .300, low(2.45, .300), .045
    foot = [(s, y, z + .004), (s, y, z - .004), (s, y, z - .010), (s, y, z - .020)]
    bend = [(s, y - c + c * cos(a), z - .140 + c - c * sin(a)) for a in (0, pi / 8, pi / 4, 3 * pi / 8, pi / 2)]
    half = foot + bend
    G = gear.Mesh(X)
    tube(G, half + [(p, -q, w) for p, q, w in reversed(half)], [.030, .030, .019, .0125] + [.0125] * 10 + [.0125, .019, .030, .030])
    G.out("Belly_U", body, 50)
    y = -.375
    G = gear.Mesh(X)
    a, b = 2.14, 2.37
    G.rings([[P(q, yy, low(q, yy) + dz) for q, yy in ((a, y - .03), (b, y - .03), (b, y + .03), (a, y + .03))] for dz in (.004, -.005)])
    h = lambda q: low(q, y) - .022
    G.tube((2.36, y - .028, h(2.36)), (2.36, y + .028, h(2.36)), .013, 12)                       # cerniera
    G.tube((2.36, y, h(2.36)), (2.75, y, h(2.75)), [(0, .010), (.02, .015), (.97, .015), (1, .011)], 12)
    G.tube((2.735, y, low(2.735, y) + .004), (2.735, y, h(2.735)), .008, 8)                      # fermo in punta
    G.out("Belly_ladder", body, 40)


def wiper(X, cn, dark):
    """tergicristallo [n. 3; 1-39: riposo a destra del vetro anteriore; foto 155477, CV-60, Nassau: due bracci paralleli uniti da un giunto a meta' spazzola, tutto nero].
    Dalla pianta di fig. 1-1, in parti della lunghezza L del vetro centrale (1.09 m): perno sul muso 0.07 L davanti alla base, giunto a 0.40 L, spazzola da 0.12 a 0.68 L (foto).
    Sezioni STIMA (+-20%). Il secondo braccio gira con il primo: nel vero sono un parallelogramma, la differenza e' di pochi gradi. Usata anche da patch_doors_wiper.py"""
    import surfaces
    P = X.P
    c, _ = cn.windshield()
    a, b = Vector(c[0][0]), Vector(c[-1][0])         # spigolo sinistro del vetro centrale: base e cima
    a.y, b.y = -a.y, -b.y                            # quello destro
    L, ax = (b - a).length, (b - a).normalized()
    nn = Vector((-ax.z, 0, ax.x)).normalized()       # verso fuori: avanti e in alto (s cala)
    if nn.z < 0: nn = -nn
    q = lambda along, side, up: P(*(a + ax * along * L + Vector((0, side, 0)) + nn * up))
    def frame(along, side, up):
        fr = Matrix((P(*(a + ax)) - P(*a), Vector((0, 1, 0)), (q(0, 0, 1) - q(0, 0, 0)))).transposed().to_4x4()
        fr.translation = q(along, side, up)
        return fr
    J, Y = .400, .040                                # giunto: lungo il vetro e di lato
    pin = [X.cylinder("wp", q(-.07, .035, .028), q(-.07, .035, .066), .012, dark, n=14)]          # la pelle del muso li' sta 4.5 cm sopra il piano del vetro
    fr = frame(-.07, .0525, .046)
    pin.append(X.obox("wp", fr, (-.020, .020), (-.030, .030), (-.012, .004), dark))               # piastra 0.06 x 0.04
    pin.append(X.cylinder("wp", q(-.07, .070, .034), q(-.07, .070, .062), .008, dark, n=12))
    surfaces.join(pin, "Wiper_pivot")
    arm = [X.cylinder("wa", q(-.07, .035, .060), q(J - .02, Y - .004, .036), .0070, dark, n=10, r2=.0055),
           X.cylinder("wa", q(-.07, .070, .057), q(J - .02, Y + .031, .034), .0035, dark, n=8),
           X.obox("wa", frame(J, Y + .008, .031), (-.020, .020), (-.018, .026), (-.005, .008), dark)]      # giunto 0.04 x 0.03, preso ai due bracci
    surfaces.join(arm, "Wiper_arm")
    fr = frame(J, Y, 0)
    lo, hi = -.28 * L, .28 * L
    bl = [X.obox("wb", fr, (lo, hi), (-.0030, .0030), (.0040, .0170), dark), X.obox("wb", fr, (lo + .012, hi - .012), (-.0075, .0075), (.0165, .0230), dark),
          X.obox("wb", fr, (-.10, .10), (-.0050, .0050), (.0225, .0290), dark)]                   # gomma, dorso, bilanciere
    surfaces.join(bl, "Wiper_blade")
    wiper_axis(X, cn)
    return [bpy.data.objects["Wiper_arm"]]


WIPER_ARG, WIPER_CLEAR = 428, .034                   # contratto cap. 2; distanza della spazzola dallo spigolo sinistro a fondo corsa: cornice .024 piu' 1 cm [STIMA]


def wiper_axis(X, cn):
    """perno del tergicristallo: braccio e spazzola girano nel piano del vetro centrale. Argomento 0 = a riposo a destra [1-39], 1 = a sinistra.
    Il NATOPS non da' la corsa: qui e' la massima che sta nel vetro [STIMA]. Usata anche da patch_doors_wiper.py sul .blend gia' fatto"""
    P, D = X.P, bpy.data.objects
    c, _ = cn.windshield()
    a, b = P(*c[0][0]), P(*c[-1][0])                 # spigolo sinistro del vetro, in Blender
    u = (b - a).normalized()
    w = u.cross(Vector((0, 1, 0))).normalized()
    w = w if w.z > 0 else -w                         # verso fuori
    pin = D["Wiper_pivot"]
    bpy.context.view_layer.update()
    q = sum((pin.matrix_world @ v.co for v in pin.data.vertices), Vector()) / len(pin.data.vertices)
    fr = Matrix((u, w.cross(u), w)).transposed().to_4x4()
    fr.translation = q
    tip = [fr.inverted() @ D["Wiper_blade"].matrix_world @ v.co for v in D["Wiper_blade"].data.vertices]
    a_, u_ = fr.inverted() @ a, fr.inverted().to_3x3() @ u
    side = 1 if a_.y > 0 else -1                     # da che parte sta lo spigolo sinistro
    deg = 0.0
    while deg < 80 and min(side * ((a_ + u_ * ((Matrix.Rotation(radians(side * (deg + .5)), 4, 'Z') @ t).x - a_.x)).y - (Matrix.Rotation(radians(side * (deg + .5)), 4, 'Z') @ t).y) for t in tip) > WIPER_CLEAR:
        deg += .5
    e = [D.new(n, None) for n in ("Wiper_axis", "Wiper_ax")]
    for o in e:
        o.empty_display_size = .05
        bpy.context.scene.collection.objects.link(o)
    e[0].matrix_basis = fr
    e[1].parent = e[0]
    X.animate(e[1], WIPER_ARG, "Wiper", {0: 0, 1: side * deg}, axis=2)
    bpy.context.view_layer.update()
    for n in ("Wiper_arm", "Wiper_blade"):
        m = D[n].matrix_world.copy()
        D[n].parent, D[n].matrix_parent_inverse = e[1], fr.inverted()
        D[n].matrix_world = m
    print("TERGICRISTALLO corsa %.1f gradi, spazzola di %.2f m" % (deg, max(t.x for t in tip) - min(t.x for t in tip)))
    return deg


def access_lines(s, h):
    """distanza dal contorno del pannello d'accesso obliquo ai lati del muso [fig. 1-1 e 1-6]: usata da livery.joints"""
    import numpy as np
    pts = ((-.290, .97), (-.290, 1.153), (-.100, 1.267), (.178, 1.338))
    d = np.full(len(s), 9.0)
    for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
        u, w = a1 - a0, b1 - b0
        t = np.clip(((s - a0) * u + (h - b0) * w) / (u * u + w * w), 0, 1)
        d = np.minimum(d, np.hypot(s - a0 - t * u, h - b0 - t * w))
    return d


# ------------------------------------------------------------------ coda: antenne e scaricatori
def antennas(X, side, sy, by, boom, body, dark):
    from exterior_parts import side_y
    P = X.P
    import empennage
    # VHF-FM [n. 47]: 14 cm all'interno dell'asse trave, base a s 6.73-7.06 (pianta di fig. 1-6)
    y = by - sy * 0.14
    X.loft(f"Antenna_base_{side}", [(6.73, 2.560, 2.535, 0.010, 2.0), (6.81, 2.590, 2.520, 0.030, 2.0), (6.93, 2.590, 2.515, 0.032, 2.0), (7.06, 2.550, 2.510, 0.010, 2.0)],
           y0=y, material=body, n_pts=12)
    if empennage.STILO:
        X.cylinder(f"Antenna_whip_{side}", P(6.87, y, 2.575), P(7.05, y, 3.605), 0.009, dark, n=8, r2=0.004)
    else:
        empennage.comm_antenna(X, side, sy, y, dark)
    low = lambda s: X.section_at(boom, s)[1]
    if side == "L":                                  # UHF [n. 50]
        empennage.uhf_antenna(X, by, low(9.80) + .012, body)
    else:                                            # IFF-SIF [n. 54]
        X.surface("Antenna_iff", [(P(9.14, by, low(9.18) + .012), .100), (P(9.18, by, low(9.18) - .085), .060)], thick_axis=(0, 1, 0), material=body, t=.14, n=8)
    # TACAN a sinistra, IFF a destra, in cima alle derive [n. 51]
    X.surface(f"Antenna_fin_{side}", [(P(11.145, by, 4.530), .080), (P(11.158, by, 4.607), .050)], thick_axis=(0, 1, 0), material=dark, t=.30, n=8)
    if empennage.APR39:
        empennage.warning_antenna(X, side, sy, by, body)
    # scaricatori [n. 35]: punta della deriva 0.24 m, estremita' alare [lunghezza 0.15 STIMA]
    rod(X, f"Static_fin_{side}", (12.15, by - sy * .054, 4.236), (12.44, by - sy * .054, 4.236), .004, dark, 6, .002)
    # alare: asta sotto l'estremita' fissa, su una staffa avvitata al ventre davanti al bordo d'uscita [155494 n. 51 e 93; diametro e lunghezza STIMA]
    rod(X, f"Static_wing_{side}", (6.445, sy * 6.000, 2.4275), (6.740, sy * 6.000, 2.4200), .005, dark, 8, .002)
    wing_fittings(X, side, sy, body)


BLADE_LOW = (5.60, -3.47)                            # sporgenza sotto l'ala destra (s, y): funzione ignota


def wing_fittings(X, side, sy, body):
    """minuteria fissa dell'ala in un oggetto solo: staffa dello scaricatore, attacco dell'asta dell'aletta (surfaces.HORN), sporgenza sotto l'ala destra"""
    import gear, surfaces as sf
    F = sf.Foil(X, X.WING_LE_S, X.WING_CHORD, X.WING_H, 0.15, 0.02)
    skin = lambda s, k: F.at(F.x(s), k)[1]
    G = gear.Mesh(X)
    y = sy * 6.000
    G.plate([(6.435, skin(6.435, -1) + .002), (6.487, skin(6.487, -1) + .002), (6.485, skin(6.485, -1) - .002), (6.437, skin(6.437, -1) - .002)], y - .013, y + .013)
    G.plate([(6.445, skin(6.445, -1)), (6.478, skin(6.478, -1)), (6.474, 2.4205), (6.449, 2.4205)], y - .007, y + .007)
    for s in (6.441, 6.482):                         # due viti
        G.tube((s, y + .0095 * sy, skin(s, -1) - .001), (s, y + .0095 * sy, skin(s, -1) - .0038), [(0, .0032), (.6, .0032), (1, .002)], 6)
    (s, h), y = sf.HORN["fit"], sy * sf.HORN["y"]                                 # base e due guance [155494 n. 73 e 94]
    G.plate([(s - .032, skin(s - .032, 1) - .002), (s + .028, skin(s + .028, 1) - .002), (s + .028, skin(s + .028, 1) + .003), (s - .032, skin(s - .032, 1) + .003)], y - .020, y + .020)
    for k in (-1, 1):
        G.plate([(s - .025, skin(s - .025, 1)), (s + .022, skin(s + .022, 1))] + sf.arc((s, h), .010, 20, 160, 5), y + k * .0125 - .0025, y + k * .0125 + .0025)
    if sy < 0:                                       # solo a destra; il D la mostra piccola e con la punta tonda: forma STIMA, s +-0.2 [155494 n. 47, 93]
        s, y = BLADE_LOW
        G.plate([(s - .025, skin(s - .025, -1) + .002)] + sf.arc((s, skin(s, -1) - .028), .012, 180, 360, 8) + [(s + .025, skin(s + .025, -1) + .002)], y - .003, y + .003)
    return G.out(f"WingFit_{side}", body, 40)


def rudder_wick(X, side, by, dark):
    """sul bordo d'uscita del timone, h 2.69 [fig. 1-1 foglio 2]"""
    return rod(X, f"Static_rudder_{side}", (11.05, by, 2.690), (11.30, by, 2.690), .004, dark, 6, .002)


def hf_wire(X, dark):
    """antenna filare HF [n. 11]: dal ponte accanto alla gobba al ventre del piano di coda, y +0.27 dalla pianta di fig. 1-1. Davanti nessun paletto: un isolatore nero a cono, da 3 a 1 cm,
    posato sul ponte e allineato al filo [OV-10D con ALQ-144, 1983; 155494 foto 68]. Lunghezza del cono, diametro del filo (3 mm) e isolatore dietro STIMA"""
    a, b = Vector((6.54, .27, 2.486)), Vector((11.20, .27, 4.235))      # sopra il ponte fisso: il portellone gira tutto sotto h 2.42
    d = (b - a).normalized()
    rod(X, "HF_wire", a, b, .0015, dark, 6)
    rod(X, "HF_insulator_fwd", a - d * .010, a + d * .090, .015, dark, 14, .005)
    rod(X, "HF_insulator_aft", b - d * .06, b - d * .115, .010, dark, 10, .008)
    rod(X, "HF_post_aft", b + Vector((0, 0, .03)), b - Vector((0, 0, .012)), .008, dark, 8)


# ------------------------------------------------------------------ AN/ALE-39
def dispenser(X, side, sy, by, boom_obj, boom, body, dark):
    """modulo di lancio sul fianco esterno della trave [n. 55; a destra la figura mostra la faccia interna: fuori per simmetria]:
    foro nel guscio, cornice a filo con 24 viti, 30 tubi in sezioni da 10 e 20 [7-16], capsule arretrate di 20 mm"""
    from exterior_parts import side_y
    A = ALE
    P = X.P
    s0, s1, h0, h1 = A["s"] - A["gw"] / 2, A["s"] + A["gw"] / 2, A["h"] - A["gh"] / 2, A["h"] + A["gh"] / 2
    # foro: taglia le facce esterne lungo i quattro lati e toglie quelle in mezzo
    bm = bmesh.new()
    bm.from_mesh(boom_obj.data)
    inv = boom_obj.matrix_world.inverted()
    near = lambda f: (f.calc_center_median() - inv @ P(A["s"], by, A["h"])).y * sy > .08 and abs(f.calc_center_median().x - (inv @ P(A["s"], 0, 0)).x) < .45
    for co, no in ((P(s0, 0, 0), (1, 0, 0)), (P(s1, 0, 0), (1, 0, 0)), (P(0, 0, h0), (0, 0, 1)), (P(0, 0, h1), (0, 0, 1))):
        fs = [f for f in bm.faces if near(f)]
        geo = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
        bmesh.ops.bisect_plane(bm, geom=geo, plane_co=inv @ co, plane_no=Vector(no), dist=1e-5)
    def inside(f):
        c = boom_obj.matrix_world @ f.calc_center_median()
        s, h = X.ORIGIN_S - c.x, c.z + X.ORIGIN_H
        return near(f) and s0 < s < s1 and h0 < h < h1
    gone = [f for f in bm.faces if inside(f)]
    print("ALE-39", side, "facce tolte", len(gone))
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(boom_obj.data)
    bm.free()
    Y = lambda s, h, d: by + sy * (side_y(X, boom, s, h) + d)
    yc = lambda s, d: by + sy * (side_y(X, boom, s, A["h"]) - .012 + d)        # piano della piastra: segue la rastremazione della trave
    v, f = [], []

    def quad(pts, want):
        o = len(v)
        v.extend(P(*p) for p in pts)
        f.append(X.oriented(v, list(range(o, o + len(pts))), want))
    out = (0, sy, 0)
    # cornice: 4 mm fuori dal guscio, con bordo
    a0, a1, b0, b1 = A["s"] - A["fw"] / 2, A["s"] + A["fw"] / 2, A["h"] - A["fh"] / 2, A["h"] + A["fh"] / 2
    S = [a0, (a0 + s0) / 2, s0] + [s0 + (s1 - s0) * k / 4 for k in (1, 2, 3)] + [s1, (a1 + s1) / 2, a1]
    H = [b0, h0] + [h0 + (h1 - h0) * k / 6 for k in range(1, 6)] + [h1, b1]
    for i in range(len(S) - 1):
        for j in range(len(H) - 1):
            if s0 - 1e-6 <= S[i] < s1 - 1e-6 and h0 - 1e-6 <= H[j] < h1 - 1e-6: continue
            quad([(s, Y(s, h, .004), h) for s, h in ((S[i], H[j]), (S[i + 1], H[j]), (S[i + 1], H[j + 1]), (S[i], H[j + 1]))], out)
    for i in range(len(S) - 1):
        for h, k in ((b0, -1), (b1, 1)):
            quad([(S[i], Y(S[i], h, .004), h), (S[i + 1], Y(S[i + 1], h, .004), h), (S[i + 1], Y(S[i + 1], h, -.004), h), (S[i], Y(S[i], h, -.004), h)], (0, 0, k))
    for j in range(len(H) - 1):
        for s, k in ((a0, 1), (a1, -1)):
            quad([(s, Y(s, H[j], .004), H[j]), (s, Y(s, H[j + 1], .004), H[j + 1]), (s, Y(s, H[j + 1], -.004), H[j + 1]), (s, Y(s, H[j], -.004), H[j])], (k, 0, 0))
    frame = X.new_object(f"Dispenser_frame_{side}", v, f, body, recalc=False)
    # viti
    import gear
    G = gear.Mesh(X)
    per = [(a0 + (a1 - a0) * (k + .5) / 6, h) for k in range(6) for h in (b0 + .016, b1 - .016)] + [(s, b0 + (b1 - b0) * (k + .5) / 6) for k in range(6) for s in (a0 + .030, a1 - .030)]
    for s, h in per:
        G.tube((s, Y(s, h, .002), h), (s, Y(s, h, .0055), h), [(0, .0055), (.7, .0055), (1, .0035)], 6)
    G.out(f"Dispenser_screws_{side}", dark)
    # piastra forata, pareti, tubi, capsule
    v, f = [], []
    n = 12
    us = [A["s"] + (c - 2) * TUBE_P for c in range(5)]
    hs = [A["h"] + (r - 2.5) * TUBE_P + (.004 if r >= 4 else -.004) for r in range(6)]          # le due file alte sono la sezione da 10 [quale delle due: STIMA]
    ue = [s0] + [(a + b) / 2 for a, b in zip(us, us[1:])] + [s1]
    he = [h0] + [(a + b) / 2 for a, b in zip(hs, hs[1:])] + [h1]
    caps = [[], []]
    for i, u in enumerate(us):
        for j, w in enumerate(hs):
            o = len(v)
            for q in range(n):                       # bordo della cella e del foro, stessi angoli
                a = 2 * pi * (q + .5) / n
                ca, sa = cos(a), sin(a)
                x0, x1, z0, z1 = ue[i] - u, ue[i + 1] - u, he[j] - w, he[j + 1] - w
                k = min((x1 / ca if ca > 1e-9 else 9), (x0 / ca if ca < -1e-9 else 9), (z1 / sa if sa > 1e-9 else 9), (z0 / sa if sa < -1e-9 else 9))
                v.append(P(u + ca * k, yc(u + ca * k, 0), w + sa * k))
                for d in (0, -.020):
                    v.append(P(u + TUBE_R * ca, yc(u + TUBE_R * ca, d), w + TUBE_R * sa))
            cs = []
            for x, z, a in ((x1, z1, 45), (x0, z1, 135), (x0, z0, 225), (x1, z0, 315)):
                v.append(P(u + x, yc(u + x, 0), w + z))
                cs.append(len(v) - 1)
            for q in range(n):
                r = (q + 1) % n
                f.append(X.oriented(v, (o + q * 3, o + r * 3, o + r * 3 + 1, o + q * 3 + 1), out))
                ctr = Vector((-cos(2 * pi * (q + 1) / n), 0, sin(2 * pi * (q + 1) / n)))       # s cresce verso -X
                f.append(X.oriented(v, (o + q * 3 + 1, o + r * 3 + 1, o + r * 3 + 2, o + q * 3 + 2), -ctr))
                p, z = v[o + q * 3], v[o + r * 3]
                if abs(p.x - z.x) > 1e-5 and abs(p.z - z.z) > 1e-5:             # angolo della cella
                    f.append(X.oriented(v, (o + q * 3, min(cs, key=lambda c: (v[c] - p).length + (v[c] - z).length), o + r * 3), out))
            caps[(i + j) % 2].append([v[o + q * 3 + 2].copy() for q in range(n)])
    for a, b in (((s0, h0), (s1, h0)), ((s1, h0), (s1, h1)), ((s1, h1), (s0, h1)), ((s0, h1), (s0, h0))):
        m = 5
        for k in range(m):
            p, q = [(a[0] + (b[0] - a[0]) * x / m, a[1] + (b[1] - a[1]) * x / m) for x in (k, k + 1)]
            mid = P((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2) - P(A["s"], 0, A["h"])
            quad([(p[0], Y(*p, .004), p[1]), (q[0], Y(*q, .004), q[1]), (q[0], yc(q[0], -.002), q[1]), (p[0], yc(p[0], -.002), p[1])], -mid)
    X.new_object(f"Dispenser_plate_{side}", v, f, dark, recalc=False)
    for nm, cc in zip(("grey", "brown"), caps):
        vv = [p for c in cc for p in c]
        X.new_object(f"Dispenser_cap_{nm}_{side}", vv, [X.oriented(vv, list(range(k * n, k * n + n)), out) for k in range(len(cc))], dark, recalc=False)
    return frame


# ------------------------------------------------------------------ salita a bordo
STEPS = ((1.96, 1.27), (2.61, 1.22), (2.72, 1.22), (3.78, 1.19), (3.95, 1.77))                # (s, h) dei gradini a molla, lato destro, fig. 1-19: +-0.05
STEP_W, STEP_H = 0.10, 0.20
DISCS = ((2.685, 1.505, .040), (3.33, 1.31, .023))    # (s, h, raggio) dischi a filo sul fianco destro [foto 155477, distanze prese dal triangolo e dalla targa: +-5 cm; funzione non nota]
LADDER = ((3.00, 3.54, .965, 1.065), (2.41, 2.87, .885, .935))                                # sportello e scaletta ripiegata lungo il ventre, fig. 1-19
PROPELLER = (3.66, 3.735, 1.25, 1.89)                # targa verticale nel piano dell'elica, su tutti e due i lati [fig. 1-19, foto 155477]: era presa per una striscia antisdrucciolo


def handholds(X, cn, body):
    """due maniglie sul bordo del tetto, lato destro [fig. 1-19: s 3.04 e 4.10]: blocchetti pieni neri smussati 0.10 x 0.03 x 0.045 [foto 155477, CV-60 1985]"""
    import gear
    G = gear.Mesh(X)
    for s in (3.04, 4.10):
        rows = []
        for ds, k in ((-.050, 0), (-.050, .62), (-.040, 1), (.040, 1), (.050, .62), (.050, 0)):
            r = cn.ring(s + ds)
            p = cn.at_y(r, -.356)
            o = Vector((0, p.y, p.z - (r[6] - .05))).normalized()
            e = Vector((0, -o.z, o.y)).normalized()                       # di traverso, lungo la sezione
            rows.append((p, o, e, k))
        sec = lambda p, o, e, k: [X.P(*(p + e * y + o * (.004 + .045 * k * z))) for y, z in ((-.015, 0), (-.015, .85), (-.010, 1), (.010, 1), (.015, .85), (.015, 0))]
        G.rings([sec(*rows[0][:3], .55), sec(*rows[2][:3], 1), sec(*rows[3][:3], 1), sec(*rows[5][:3], .55)])
    return G.out("CanopyFrame_handhold_R", body, 30)
