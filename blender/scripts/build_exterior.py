"""
OV-10D Bronco - modello esterno parametrico (v6).

Uso:
  blender --background --python build_exterior.py -- [--render] [--save] [--solo-geometria] [--blend=C:/.../prova.blend]
  --solo-geometria: niente pittura delle texture ne' luce cotta del vano (colori per vertice, PNG non toccati): per provare le forme in poco tempo.
  --blend=...: salva li' invece che in blender/ov10d_exterior.blend

Convenzioni (plugin EDM di Eagle Dynamics):
  Blender +X = muso, +Z = alto, +Y = ala SINISTRA  ->  DCS x = X, y = Z, z = -Y

Tutte le quote qui sotto sono in metri, espresse come:
  s = distanza dal muso verso coda, y = laterale (+ sinistra), h = altezza dal suolo.
L'origine del modello e' in ORIGIN_S / ORIGIN_H (circa il baricentro).

Fonti delle quote: dati pubblici dell'OV-10A (apertura 12.19 m, lunghezza 12.67 m,
altezza 4.62 m, superficie alare 27.03 m2, elica 2.59 m, carreggiata 4.52 m,
apertura piano orizzontale 4.45 m). Le quote interne sono misurate sul trittico di pubblico
dominio "North American Rockwell OV-10A Bronco 3-view line drawing 2" (Wikimedia
Commons), con l'aereo in assetto a terra. Precisione stimata: 3-5 cm.
"""
import bpy, bmesh, sys, os
from math import sin, cos, pi, radians, sqrt, copysign, hypot, atan
from mathutils import Vector, Matrix

# ------------------------------------------------------------------ quote
SPAN        = 12.19
LENGTH      = 12.88 if os.environ.get("OV10_VARIANT", "D").upper() != "A" else 12.67
HEIGHT      = 4.62
WING_CHORD  = 27.03 / SPAN          # ala rettangolare: 2.217 m
WING_LE_S   = 4.39
WING_H      = 2.45                  # piano della corda
BOOM_Y      = 2.20                  # asse travi di coda / gondole
PROP_R      = 2.59 / 2
PROP_S      = 3.80                  # piano dell'elica, fig. 1-6 (fianco 3.77, pianta 3.86)
PROP_H      = 1.89                  # raggio 1.295 + luce da terra 23.5 in (fig. 1-6)
TRACK       = 4.52
ORIGIN_S    = 5.00
ORIGIN_H    = 1.90

# superfici mobili: escursioni in gradi [NR70H-570 A3-4]; corde, tratti e cerniere in surfaces.py
FLAP_DEG    = 40
AIL_DEG     = 25
RUD_DEG     = 25
ELEV_DEG    = 35                    # bordo d'uscita in su
ELEV_DN     = 25
PROP_ARG    = {"L": 407, "R": 408}    # rotazione eliche (407 e' lo standard DCS per il monomotore)

# Variante: "D" (principale) oppure "A" con la variabile d'ambiente OV10_VARIANT=A.
# OV-10D [NATOPS NAVAIR 01-OV10D-1, pag. 1-1]: lunghezza 42 ft 3 in senza asta (A: 41 ft 7 in) -> muso 0.20 m piu' lungo;
# 44.08 ft con l'asta anemometrica -> asta di 0.56 m; torretta FLIR/laser AN/AAS-37 sotto il muso; scarichi con
# soppressori infrarossi. Diametro della torretta e forma degli scarichi non sono quotati nel manuale [STIMA da figure].
VARIANT = os.environ.get("OV10_VARIANT", "D").upper()

PROJECT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def P(s, y, h):
    """quote aereo -> coordinate Blender"""
    return Vector((ORIGIN_S - s, y, h - ORIGIN_H))


# Figure dei piloti: tolte il 15/12 su richiesta (troppo rozze). Rimettere a True quando ci sara' un modello decente.
WITH_PILOTS = False
WITH_SEAT_MODEL = True                       # sedili LW-3B da blender/import (mount_seat.py)
WITH_CREW_MODEL = True                       # pilota e osservatore da blender/import (mount_pilot.py)
DRAFT = "--solo-geometria" in sys.argv        # vedi Uso

# ------------------------------------------------------------------ utilita'
def new_object(name, verts, faces, material=None, smooth_angle=40, frame=None, recalc=True):
    """frame: matrice mondo dell'oggetto (i vertici, dati in coordinate mondo, vengono portati in locale)"""
    if frame is not None:
        inv = frame.inverted()
        verts = [inv @ Vector(v) for v in verts]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.set_sharp_from_angle(angle=radians(smooth_angle))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if frame is not None:
        obj.matrix_world = frame
    if material:
        mesh.materials.append(material)
    return obj


def catmull(p0, p1, p2, p3, t):
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)


def resample(stations, sub=4):
    """infittisce le sezioni lungo l'asse con una spline Catmull-Rom"""
    out = []
    n = len(stations)
    for i in range(n - 1):
        a = stations[max(i - 1, 0)]
        b = stations[i]
        c = stations[i + 1]
        d = stations[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            row = [catmull(a[j], b[j], c[j], d[j], t) for j in range(len(b))]
            row[0] = b[0] + (c[0] - b[0]) * t          # la stazione resta lineare
            out.append(row)
    out.append(list(stations[-1]))
    return out


def superellipse(n_pts, w, h, e, e_bot=None):
    """e = esponente della meta' alta, e_bot di quella bassa (uguale se manca)"""
    pts = []
    for i in range(n_pts):
        a = 2 * pi * i / n_pts
        ca, sa = cos(a), sin(a)
        k = 2 / (e_bot if e_bot and sa < 0 else e)
        pts.append((copysign(abs(ca) ** k, ca) * w, copysign(abs(sa) ** k, sa) * h))
    return pts


def loft(name, stations, y0=0.0, material=None, n_pts=32, sub=4, cut=None, caps=(True, True)):
    """stations: (s, h_top, h_bot, half_width, exponent[, esponente della meta' bassa])
    cut = (s0, s1, i0, i1), o una lista: lascia aperte le facce tra i punti i0..i1 dell'anello nelle stazioni s0..s1"""
    cuts = [] if not cut else cut if isinstance(cut, list) else [cut]
    st = resample(stations, sub)
    verts, faces = [], []
    for s, top, bot, w, e, *lo in st:
        w = max(w, 0.004)
        hh = max((top - bot) / 2, 0.004)
        hc = (top + bot) / 2
        e = max(e, 2.0)
        for py, pz in superellipse(n_pts, w, hh, e, *lo):
            verts.append(P(s, y0 + py, hc + pz))
    rings = len(st)
    for r in range(rings - 1):
        for i in range(n_pts):
            if any(c[0] <= st[r][0] and st[r + 1][0] <= c[1] and c[2] <= i < c[3] for c in cuts):
                continue
            j = (i + 1) % n_pts
            faces.append((r * n_pts + i, r * n_pts + j, (r + 1) * n_pts + j, (r + 1) * n_pts + i))
    if caps[0]:
        faces.append(tuple(range(n_pts)))
    if caps[1]:
        faces.append(tuple((rings - 1) * n_pts + i for i in reversed(range(n_pts))))
    return new_object(name, verts, faces, material)


def ring_pt(sec, i, n_pts=32):
    """punto i dell'anello di una sezione (top, bot, w, e): (y, h)"""
    top, bot, w, e, *lo = sec
    py, pz = superellipse(n_pts, max(w, 0.004), max((top - bot) / 2, 0.004), max(e, 2.0), *lo)[i]
    return py, (top + bot) / 2 + pz


def oriented(verts, idx, want):
    a, b, c = Vector(verts[idx[0]]), Vector(verts[idx[1]]), Vector(verts[idx[2]])
    return tuple(idx) if (b - a).cross(c - a).dot(Vector(want)) >= 0 else tuple(reversed(idx))


def cockpit_tub(name, stations, s0, s1, floor, material, i0=4, i1=12, inset=0.03, sub=4):
    """vasca dell'abitacolo agganciata al bordo dell'apertura fatta con loft(cut=...)"""
    rows = [r for r in resample(stations, sub) if s0 <= r[0] <= s1]
    verts, faces = [], []
    for row in rows:
        yr, hr = ring_pt(row[1:], i0)
        yl, hl = ring_pt(row[1:], i1)
        f = floor(row[0])
        verts += [P(row[0], yl, hl), P(row[0], yl + inset, f), P(row[0], yr - inset, f), P(row[0], yr, hr)]
    for r in range(len(rows) - 1):
        for k, want in ((0, (0, 1, 0)), (1, (0, 0, 1)), (2, (0, -1, 0))):
            faces.append(oriented(verts, (r * 4 + k, r * 4 + k + 1, (r + 1) * 4 + k + 1, (r + 1) * 4 + k), want))
    for r, want in ((0, (-1, 0, 0)), (len(rows) - 1, (1, 0, 0))):          # paratie
        row = rows[r]
        idx = [r * 4 + 1, r * 4 + 2, r * 4 + 3]
        for i in range(i0 + 1, i1):
            y, h = ring_pt(row[1:], i)
            verts.append(P(row[0], y, h))
            idx.append(len(verts) - 1)
        idx.append(r * 4)
        faces.append(oriented(verts, idx, want))
    return new_object(name, verts, faces, material, recalc=False)


def obox(name, frame, x, y, z, material=None):
    """scatola in un sistema locale 'frame' (x avanti, y sinistra, z alto)"""
    verts = [frame @ Vector((xx, yy, zz)) for xx in x for yy in y for zz in z]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return new_object(name, verts, faces, material)


def ejection_seat(tag, s_ref, h_pan, m_frame, tilt=14):
    """sedile eiettabile tipo LW-3B abbozzato. s_ref/h_pan: incontro tra seduta e schienale"""
    F = Matrix.Translation(P(s_ref, 0, h_pan)) @ Matrix.Rotation(radians(-tilt), 4, 'Y')
    n = f"Cp_seatframe_{tag}"
    obox(n + "_pan", F, (0, 0.42), (-0.215, 0.215), (-0.06, 0.0), m_frame)
    for sd in (-1, 1):
        obox(n + f"_side{sd}", F, (0, 0.42), (sd * 0.20, sd * 0.225), (-0.06, 0.10), m_frame)
        obox(n + f"_rail{sd}", F, (-0.13, -0.07), (sd * 0.13, sd * 0.17), (-0.32, 0.95), m_frame)
        obox(f"Cp_strap_{tag}_{sd}", F, (0.04, 0.048), (sd * 0.05, sd * 0.10), (0.22, 0.62), m_frame)
    obox(n + "_back", F, (-0.07, 0), (-0.215, 0.215), (-0.06, 0.64), m_frame)
    obox(n + "_headbox", F, (-0.10, 0.05), (-0.14, 0.14), (0.64, 0.86), m_frame)
    obox(f"Cp_cushion_{tag}_pan", F, (0.02, 0.41), (-0.195, 0.195), (0.0, 0.05), m_frame)
    obox(f"Cp_cushion_{tag}_back", F, (0.0, 0.04), (-0.185, 0.185), (0.06, 0.58), m_frame)
    obox(f"Cp_cushion_{tag}_head", F, (0.05, 0.08), (-0.09, 0.09), (0.67, 0.83), m_frame)
    obox(f"Cp_handle_{tag}_top", F, (0.0, 0.07), (-0.11, 0.11), (0.86, 0.885), m_frame)
    obox(f"Cp_handle_{tag}_low", F, (0.40, 0.44), (-0.045, 0.045), (0.0, 0.10), m_frame)


def ball(name, c, r, material=None, n=7):
    """sfera centrata nel punto Blender c"""
    c = Vector(c)
    s_c, h_c = ORIGIN_S - c.x, c.z + ORIGIN_H
    st = []
    for k in range(n + 1):
        d = -r * cos(pi * k / n)
        rr = max(sqrt(max(r * r - d * d, 0.0)), 0.002)
        st.append((s_c + d, h_c + rr, h_c - rr, rr, 2.0))
    return loft(name, st, y0=c.y, material=material, n_pts=12, sub=1)


def pilot(tag, s_ref, h_pan, stick, throttle, pedals, material, tilt=14):
    """figura del pilota abbozzata, seduta sul sedile (stesso riferimento di ejection_seat)"""
    F = Matrix.Translation(P(s_ref, 0, h_pan)) @ Matrix.Rotation(radians(-tilt), 4, 'Y')
    n = f"Pilot_{tag}"
    obox(n + "_suit_torso", F, (0.04, 0.25), (-0.18, 0.18), (0.06, 0.56), material)
    obox(n + "_vest", F, (0.25, 0.27), (-0.15, 0.15), (0.22, 0.52), material)
    obox(n + "_suit_neck", F, (0.09, 0.19), (-0.06, 0.06), (0.56, 0.64), material)
    head = F @ Vector((0.13, 0, 0.74))
    ball(n + "_helmet", head, 0.125, material)
    ball(n + "_visor", F @ Vector((0.175, 0, 0.725)), 0.095, material)
    for sd in (-1, 1):
        obox(n + f"_suit_thigh{sd}", F, (0.10, 0.52), (sd * 0.03, sd * 0.17), (0.05, 0.19), material)
        knee = F @ Vector((0.50, sd * 0.10, 0.13))
        foot = P(pedals[0] + 0.04, sd * pedals[1], pedals[2] + 0.05)
        cylinder(n + f"_suit_shin{sd}", knee, foot, 0.06, material, n=8, r2=0.05)
        obox(n + f"_boot{sd}", Matrix.Translation(foot), (-0.04, 0.10), (-0.05, 0.05), (-0.10, 0.03), material)
        shoulder = F @ Vector((0.14, sd * 0.21, 0.50))
        elbow = F @ Vector((0.20, sd * 0.27, 0.24))
        hand = Vector(throttle) if sd > 0 else Vector(stick)
        cylinder(n + f"_suit_arm{sd}", shoulder, elbow, 0.055, material, n=8, r2=0.048)
        cylinder(n + f"_suit_fore{sd}", elbow, hand, 0.048, material, n=8, r2=0.038)
        ball(n + f"_glove{sd}", hand, 0.045, material, n=5)


def section_at(stations, s):
    """sezione (top, bot, w, e) interpolata alla stazione s"""
    rows = resample(stations, 8)
    for a, b in zip(rows, rows[1:]):
        if a[0] <= s <= b[0]:
            t = (s - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0.0
            return [a[i] + (b[i] - a[i]) * t for i in range(1, len(a))]
    return list(rows[0][1:] if s < rows[0][0] else rows[-1][1:])


TIP_S = -0.727
# muso dell'OV-10D: (s, alto, basso, semilarghezza, esponente sopra, esponente sotto) letti sulla fig. 1-6
TIP = [(-0.670, 1.288, 1.088, 0.131, 2.3, 2.5), (-0.620, 1.326, 1.045, 0.183, 2.5, 2.9), (-0.555, 1.366, 1.008, 0.230, 2.7, 3.5),
       (-0.430, 1.420, 0.975, 0.268, 3.0, 4.3), (-0.250, 1.462, 0.970, 0.300, 3.1, 4.8), (-0.030, 1.504, 0.970, 0.337, 3.1, 5.0)]


def nose_tip(n=11):
    """stazioni della punta: polinomi nella radice della distanza dalla punta, cosi' il muso e' tondo e senza increspature"""
    import numpy as np
    q = np.sqrt([row[0] - TIP_S for row in TIP])
    A = np.stack([q, q ** 2, q ** 3, q ** 4], 1)
    fit = [np.linalg.lstsq(A, np.array([row[c] for row in TIP]) - z0, rcond=None)[0] for c, z0 in ((1, 1.190), (2, 1.190), (3, 0.0), (4, 2.0), (5, 2.0))]
    out = []
    for k in range(n + 1):
        x = q[-1] * (0.03 + 0.97 * k / n)
        v = [float(np.dot(f, [x, x ** 2, x ** 3, x ** 4])) for f in fit]
        out.append((TIP_S + x * x, 1.190 + v[0], 1.190 + v[1], v[2], max(2.0 + v[3], 2.0), max(2.0 + v[4], 2.0)))
    return out


def nose_skin(fus, y, h):
    """stazione della pelle del muso vista di fronte nel punto (y, h)"""
    lo, hi = TIP_S, 0.0
    for _ in range(30):
        m = (lo + hi) / 2
        top, bot, w, e, eb = section_at(fus, m)
        dz = h - (top + bot) / 2
        k = eb if dz < 0 else e
        lo, hi = (lo, m) if (abs(y) / w) ** k + (abs(dz) / ((top - bot) / 2)) ** k < 1 else (m, hi)
    return hi


def nose_disc(name, fus, h0, r0, r1, off, material, n=32, rings=4):
    """corona circolare (vista di fronte) posata a filo sulla punta del muso"""
    skin = lambda y, h: nose_skin(fus, y, h)
    v, f = [], []
    for q in range(rings + 1):
        rr = max(r0 + (r1 - r0) * q / rings, 0.0005)
        for i in range(n):
            y, h = rr * cos(2 * pi * i / n), h0 + rr * sin(2 * pi * i / n)
            edge = q == rings or (q == 0 and r0 > 0)            # bordi appoggiati al guscio
            v.append(P(skin(y, h) - (0.0005 if edge else off), y, h))
    for q in range(rings):
        for i in range(n):
            j = (i + 1) % n
            f.append((q * n + i, q * n + j, (q + 1) * n + j, (q + 1) * n + i))
    a, b, c = (Vector(v[i]) for i in f[n][:3])
    if (b - a).cross(c - a).x < 0: f = [tuple(reversed(x)) for x in f]
    return new_object(name, v, f, material, recalc=False)




# Sponson: (|y|, bordo d'attacco, bordo d'uscita, quota del piano medio, mezzo spessore). Pianta, fronte e fianco di fig. 1-6;
# raccordo alla fusoliera ed estremita' tonda dalle foto [STIMA: raggi dei raccordi]
GUNS = ((0.725, 1.08), (0.845, 1.025))               # |y|, quota delle canne, vista frontale


# Deriva: profilo laterale (s, h) da fig. 1-1 (LEFT BOOM) riportata su fig. 1-6: le due concordano entro 2 cm. Il piede della pinna dorsale entra
# 5 cm nella trave. Fessura del timone, testa e tutto il resto della coda: empennage.py
FIN_LE = ((8.62, 2.530), (9.25, 2.784), (9.745, 2.982), (9.80, 3.08), (10.528, 4.374))
RUD_TE = ((10.852, 2.338), (11.760, 3.956))
FIN_T = 0.087                                        # mezzo spessore: 12% di 58.4 in [64A012, NR70H-570 A3-4]


def interp(pts, h):
    """s a quota h lungo una spezzata (s, h) con h crescente"""
    for (s0, h0), (s1, h1) in zip(pts, pts[1:]):
        if h <= h1:
            return s0 + (s1 - s0) * max(0.0, (h - h0) / (h1 - h0))
    return pts[-1][0]


def ruled(name, rows, material, **kw):
    """superficie tra anelli con lo stesso numero di punti, chiusa alle due estremita'"""
    n = len(rows[0])
    verts = [v for row in rows for v in row]
    faces = [(q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i) for q in range(len(rows) - 1) for i in range(n)]
    faces += [tuple(range(n)), tuple((len(rows) - 1) * n + i for i in range(n))]
    return new_object(name, verts, faces, material, **kw)




def box(name, s0, s1, h0, h1, half_w, material=None, y0=0.0):
    return loft(name, [(s0, h1, h0, half_w, 10.0), (s1, h1, h0, half_w, 10.0)], y0=y0, material=material, n_pts=16, sub=1)


def door(name, s0, h0, s1, h1, y_hinge, y_free, material, arg, open_deg, thick=0.012):
    """portello piatto incernierato sul lato y_hinge (asse longitudinale). arg: 0 = chiuso, 1 = aperto"""
    verts = []
    for dz in (0.0, -thick):
        verts += [P(s0, y_hinge, h0 + dz), P(s1, y_hinge, h1 + dz), P(s1, y_free, h1 + dz), P(s0, y_free, h0 + dz)]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    obj = new_object(name, verts, faces, material, frame=Matrix.Translation(P(s0, y_hinge, h0)))
    return animate(obj, arg, name, {0: 0, 1: open_deg}, axis=0)


def connector(name, pos):
    """punto di attacco: export_edm.py lo marca come CONNECTOR"""
    e = bpy.data.objects.new("CONN_" + name, None)
    e.empty_display_size = 0.1
    bpy.context.scene.collection.objects.link(e)
    e.location = pos
    return e


def blob(name, s, y, h, r, material, stretch=2.0):
    """piccolo corpo affusolato (luci, carenature)"""
    return loft(name, [(s - r * stretch, h + 0.001, h - 0.001, 0.001, 2.0), (s - r * stretch * 0.5, h + r * 0.8, h - r * 0.8, r * 0.8, 2.0),
                       (s, h + r, h - r, r, 2.0), (s + r * stretch, h + 0.001, h - 0.001, 0.001, 2.0)],
                y0=y, material=material, n_pts=12, sub=2)


def naca_yt(t, x):
    return 5 * t * (0.2969 * sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)


def naca_yc(m, p, x):
    if m == 0:
        return 0.0
    if x < p:
        return m / p ** 2 * (2 * p * x - x * x)
    return m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x * x)


def naca(t, m=0.0, p=0.4, n=24, x0=0.0, x1=1.0):
    """profilo NACA 4 cifre tra le frazioni di corda x0 e x1: lista chiusa di (x, y)"""
    xs = [x0 + (x1 - x0) * (1 - cos(pi * i / n)) / 2 for i in range(n + 1)]
    upper = [(x, naca_yc(m, p, x) + naca_yt(t, x)) for x in reversed(xs)]
    lower = [(x, naca_yc(m, p, x) - naca_yt(t, x)) for x in xs]
    pts = upper + lower
    out = []
    for q in pts:                                   # toglie i punti coincidenti (BA e BU)
        if not out or abs(q[0] - out[-1][0]) + abs(q[1] - out[-1][1]) > 1e-7:
            out.append(q)
    if abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 1e-7:
        out.pop()
    return out


def surface(name, sections, thick_axis, material=None, t=0.12, m=0.0, x0=0.0, x1=1.0, n=24, hinge=False):
    """superficie portante tra le frazioni di corda x0..x1.
    sections: (bordo d'attacco P(), corda). thick_axis: direzione dello spessore.
    hinge=True: l'origine dell'oggetto va sulla linea di cerniera (a x0) con l'asse Y locale lungo la cerniera;
    se la cerniera non e' parallela a Y viene creato un Empty orientato come genitore."""
    prof = naca(t, m, n=n, x0=x0, x1=x1)
    k = len(prof)
    verts, faces = [], []
    ta = Vector(thick_axis).normalized()
    for le, chord in sections:
        for x, y in prof:
            verts.append(le + Vector((-x * chord, 0, 0)) + ta * (y * chord))
    for r in range(len(sections) - 1):
        for i in range(k):
            j = (i + 1) % k
            faces.append((r * k + i, r * k + j, (r + 1) * k + j, (r + 1) * k + i))
    faces.append(tuple(range(k)))
    faces.append(tuple((len(sections) - 1) * k + i for i in reversed(range(k))))
    if not hinge:
        return new_object(name, verts, faces, material, smooth_angle=60)

    def hp(sec):
        le, chord = sec
        return le + Vector((-x0 * chord, 0, 0)) + ta * (naca_yc(m, 0.4, x0) * chord)
    h0, h1 = hp(sections[0]), hp(sections[-1])
    yax = (h1 - h0).normalized()
    xax = (Vector((1, 0, 0)) - yax * yax.x).normalized()
    zax = xax.cross(yax).normalized()
    rot = Matrix((xax, yax, zax)).transposed().to_4x4()
    frame = Matrix.Translation(h0) @ rot
    if abs(yax.y) > 0.9999:                         # cerniera parallela a Y: basta l'origine
        frame = Matrix.Translation(h0)
        return new_object(name, verts, faces, material, smooth_angle=60, frame=frame)
    pivot = bpy.data.objects.new(name + "_hinge", None)
    pivot.empty_display_size = 0.15
    bpy.context.scene.collection.objects.link(pivot)
    pivot.matrix_world = frame
    obj = new_object(name, verts, faces, material, smooth_angle=60, frame=frame)
    obj.parent = pivot
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Identity(4)
    return obj


def animate(obj, arg, label, keys, axis=1):
    """keys: {valore argomento DCS: angolo in gradi}. Il plugin ED legge l'argomento dal nome
    dell'azione ("<arg>_<nome>") e converte i fotogrammi con arg = frame/100 - 1."""
    obj.rotation_mode = 'XYZ'
    for a, deg in sorted(keys.items()):
        obj.rotation_euler[axis] = radians(deg)
        obj.keyframe_insert("rotation_euler", index=axis, frame=round((a + 1) * 100))
    obj.rotation_euler[axis] = 0.0
    act = obj.animation_data.action
    act.name = f"{arg}_{label}"
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    return obj


def pivot_group(name, origin, children):
    """Empty nel punto 'origin' con i figli agganciati mantenendo la posizione"""
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    bpy.context.scene.collection.objects.link(e)
    e.location = origin
    bpy.context.view_layer.update()
    for c in children:
        c.parent = e
        c.matrix_parent_inverse = e.matrix_world.inverted()
    return e


def cylinder(name, a, b, r, material=None, n=24, r2=None):
    """cilindro (o tronco di cono) tra due punti Blender"""
    a, b = Vector(a), Vector(b)
    r2 = r if r2 is None else r2
    axis = (b - a).normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    v = axis.cross(u)
    verts = []
    for c, rr in ((a, r), (b, r2)):
        for i in range(n):
            ang = 2 * pi * i / n
            verts.append(c + (u * cos(ang) + v * sin(ang)) * max(rr, 0.002))
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faces.append(tuple(range(n)))
    faces.append(tuple(n + i for i in reversed(range(n))))
    return new_object(name, verts, faces, material)


def make_material(name, color, metallic=0.0, rough=0.6, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        mat.surface_render_method = 'BLENDED'
    mat.diffuse_color = (*color, alpha)
    return mat


# ------------------------------------------------------------------ costruzione
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils                              # il ripristino spegne anche il plugin EDM: canopy_break.py scrive le sue proprieta' (DAMAGE_ARG)
    addon_utils.enable("io_scene_edm")

    M_BODY  = make_material("OV10_Body",   (0.42, 0.45, 0.44), 0.1, 0.55)
    M_TOP   = make_material("OV10_White",  (0.85, 0.85, 0.83), 0.0, 0.5)
    M_GLASS = make_material("OV10_Glass",  (0.25, 0.40, 0.45), 0.0, 0.05, 0.35)
    M_DARK  = make_material("OV10_Dark",   (0.03, 0.03, 0.03), 0.0, 0.8)
    M_METAL = make_material("OV10_Metal",  (0.55, 0.55, 0.57), 0.9, 0.35)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gear
    import exterior_parts as xp
    import surfaces, details, fuselage, nacelle, empennage
    TEX = os.path.join(PROJECT, "blender", "textures")                    # PNG sorgenti; nella mod vanno i DDS (tools/make_dds.py)
    os.makedirs(TEX, exist_ok=True)
    M_LAMP, M_BLUR = xp.lamp_material(sys.modules[__name__], TEX), xp.blur_material(sys.modules[__name__], TEX)
    GM = dict(body=M_BODY, dark=M_DARK, metal=M_METAL, lamp=M_LAMP)

    # --- fusoliera: (s, h_top, h_bot, semi-larghezza, esponente)
    # (s, alto, basso, semilarghezza, esponente sopra, esponente sotto). Il vero ha i fianchi piatti e gli spigoli bassi raggiati
    # a circa 18 cm: nella vista frontale della fig. 1-6 equivale a un esponente 6 [stima dalla figura e da foto frontali].
    FUS = [
        (-0.53, 1.21, 1.17, 0.02, 2.0, 2.0),
        (-0.43, 1.36, 1.03, 0.15, 2.2, 2.4),
        (-0.20, 1.44, 0.96, 0.25, 2.6, 3.2),
        (0.30, 1.56, 0.89, 0.35, 2.9, 4.5),
        (0.84, 1.655, 0.87, 0.415, 3.0, 5.5),] if VARIANT == "A" else [
        # Muso dell'OV-10D misurato su fianco e pianta della fig. 1-6 (reference/manuals/natops_ov10d/pages/p021.png, 54.5 px/m).
        # La punta e' in nose_tip().
        *nose_tip(),
        (0.180, 1.541, 0.955, 0.365, 3.1, 5.0),
        (0.360, 1.571, 0.900, 0.386, 3.1, 5.2),
        (0.600, 1.612, 0.882, 0.408, 3.0, 5.5),
        (0.840, 1.660, 0.866, 0.420, 3.0, 5.8),]
    FUS += [
        (1.60, 1.74, 0.87, 0.46, 3.2, 6.0),
        (2.50, 1.84, 0.87, 0.48, 3.5, 6.0),
        (3.35, 1.92, 0.90, 0.485, 3.5, 6.0),
        (4.00, 1.96, 0.94, 0.485, 3.5, 6.0),
        (4.45, 2.04, 0.98, 0.485, 3.5, 6.0),
        (4.62, 2.47, 1.00, 0.485, 3.5, 6.0),
        (4.90, 2.47, 1.026, 0.485, 9.0, 6.0),           # dietro il cupolino una scatola: fianchi dritti e ponte piatto [155494 foto 66-68; fig. 1-6]
        (5.20, 2.47, 1.053, 0.485, 15.4, 6.0),
        (6.06, 2.47, 1.135, 0.485, 15.4, 6.0),
        (6.62, *fuselage.MOUTH),
    ]
    TUB_S0, TUB_S1 = 1.22, 4.00                     # devono coincidere con anelli del loft
    import cargo
    TAIL = fuselage.tail_rows()                     # la coda dietro s 6.62: portellone di carico e, sopra h 2.42, ponte fisso
    fore, tail_cone = cargo.split(resample(FUS, 4) + TAIL)
    FUS += TAIL
    loft("Fuselage", fore, material=M_BODY, sub=1, caps=(True, False), cut=[(TUB_S0 - 0.01, TUB_S1 + 0.01, 4, 12),
                                               (gear.FUS_CUT[0] - 0.01, gear.FUS_CUT[2] + 0.01, *gear.FUS_I)])

    def floor_h(sc):                                # pavimento: posto posteriore rialzato
        t = min(max((sc - 2.45) / 0.20, 0.0), 1.0)
        return 1.10 + 0.12 * t * t * (3 - 2 * t)
    cockpit_tub("Cp_tub", FUS, TUB_S0 - 0.01, TUB_S1 + 0.01, floor_h, M_DARK)
    if VARIANT == "A":
        cylinder("Pitot", P(-1.08, 0, 1.19), P(-0.48, 0, 1.19), 0.012, M_METAL, n=8)
    else:
        details.pitot(sys.modules[__name__], M_BODY, M_METAL)
        details.lamp(sys.modules[__name__], FUS)
        for sd, tag in ((1, "L"), (-1, "R")):
            details.scoop(sys.modules[__name__], FUS, tag, sd, M_BODY)
        details.belly(sys.modules[__name__], FUS, M_BODY, M_DARK)
        # torretta del sensore notturno (FLIR + laser), centro e diametro dal fianco e dalla vista frontale della fig. 1-6. Il centro e' anche in avionics/src/flir_camera.cpp
        T_S, T_H, T_R = -0.16, 0.865, 0.215
        t_body = details.turret(sys.modules[__name__], T_S, T_H, T_R, M_BODY, M_DARK, M_GLASS)
        # brandeggio [NATOPS OV-10D 8-7]: azimut +/-200 gradi (argomento 421, +1 = 200 a destra), elevazione da +15 a -84
        # (argomento 422 = gradi / 90, + in alto): asse del sensore, vuoto perche' sta dietro i vetri. Chiavi ogni 50 gradi: il plugin interpola per la via piu' breve.
        t_el = pivot_group("Turret_el", P(T_S, 0, T_H), [])
        t_az = pivot_group("Turret_az", P(T_S, 0, T_H), [t_el, *t_body])
        animate(t_el, 422, "Turret_el", {e / 90.0: -e for e in (-90, -45, 0, 45, 90)}, axis=1)
        animate(t_az, 421, "Turret_az", {a / 200.0: -a for a in range(-200, 201, 50)}, axis=2)

    # --- cupolino: misure e fonti in canopy.py
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import canopy
    cn = canopy.Canopy(sys.modules[__name__], FUS)
    cn.build(M_GLASS, M_BODY, TUB_S0, TUB_S1)
    if VARIANT != "A":
        details.nose(sys.modules[__name__], FUS, cn, M_BODY, M_DARK, M_METAL)
    details.handholds(sys.modules[__name__], cn, M_BODY)
    details.mirrors(sys.modules[__name__], M_DARK, M_METAL)

    # --- interni abbozzati (tutti gli oggetti "Cp_*" vengono fusi in uno solo dopo la texture)
    I = Matrix.Translation(P(0, 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))     # locale = (s, y, h)

    def ibox(name, s0, s1, y0, y1, h0, h1):
        return obox(name, I, (s0, s1), (y0, y1), (h0, h1), M_DARK)
    SEATS = (("front", 2.30, 1.42), ("rear", 3.55, 1.52))
    for tag, s_ref, h_pan in SEATS:
        if not WITH_SEAT_MODEL:
            ejection_seat(tag, s_ref, h_pan, M_DARK)
    # posto anteriore: cruscotto, palpebra, piedistallo, visore
    ibox("Cp_panel_front", 1.58, 1.626, -0.31, 0.31, 1.745, 1.96)     # sotto ci sono gli archi per le ginocchia (build_cockpit.py)
    ibox("Cp_shroud_front", 1.44, 1.68, -0.31, 0.31, 1.96, 1.985)
    cylinder("Cp_shroud_front_lip", P(1.68, -0.33, 1.972), P(1.68, 0.33, 1.972), 0.017, M_DARK, n=12)   # bordo imbottito
    ibox("Cp_console_front_ped", 1.48, 1.62, -0.08, 0.08, 1.12, 1.56)
    xp.sight(sys.modules[__name__], ibox, M_DARK)
    xp.hood(sys.modules[__name__], M_DARK)
    # posto posteriore: sostegno dietro al sedile anteriore, cruscotto, palpebra
    ibox("Cp_tub_divider", 2.74, 2.78, -0.17, 0.17, 1.20, 1.76)
    ibox("Cp_panel_rear", 2.80, 2.85, -0.30, 0.30, 1.76, 2.10)
    ibox("Cp_shroud_rear", 2.70, 2.90, -0.32, 0.32, 2.10, 2.125)
    for tag, c0, c1, ch, st_s, st_h, ped_s, ped_y, ped_h in (
            ("front", 1.70, 2.42, 1.60, 1.96, 1.12, 1.36, 0.14, 1.18),
            ("rear", 3.00, 3.72, 1.70, 3.20, 1.22, 2.60, 0.275, 1.26)):
        for sd in (-1, 1):                          # console laterali e pedaliera
            ya, yb = sorted((sd * 0.225, sd * 0.335))
            ibox(f"Cp_console_{tag}_{sd}", c0, c1, ya, yb, floor_h(c0) - 0.02, ch)
            ya, yb = sorted((sd * (ped_y - 0.045), sd * (ped_y + 0.045)))
            ibox(f"Cp_pedal_{tag}_{sd}", ped_s, ped_s + 0.025, ya, yb, ped_h, ped_h + 0.16)
            cylinder(f"Cp_pedal_{tag}_arm{sd}", P(ped_s + 0.012, sd * ped_y, ped_h), P(ped_s + 0.05, sd * ped_y, ped_h - 0.09),
                     0.012, M_DARK, n=6)
        # manette (sinistra = +y): due leve di potenza e due di condizione
        ibox(f"Cp_console_{tag}_quad", c0 + 0.12, c0 + 0.36, 0.235, 0.325, ch, ch + 0.05)
        for k, (dy, ds, hh) in enumerate(((0.255, 0.20, 0.17), (0.285, 0.20, 0.17), (0.262, 0.30, 0.11), (0.292, 0.30, 0.11))):
            cylinder(f"Cp_lever_{tag}_{k}", P(c0 + ds, dy, ch + 0.04), P(c0 + ds - 0.04, dy, ch + hh), 0.006, M_DARK, n=6)
            cylinder(f"Cp_stick_{tag}_knob{k}", P(c0 + ds - 0.04, dy - 0.012, ch + hh), P(c0 + ds - 0.04, dy + 0.012, ch + hh),
                     0.014, M_DARK, n=8)
        # barra di comando
        cylinder(f"Cp_lever_{tag}_stick", P(st_s, 0, st_h), P(st_s + 0.03, 0, st_h + 0.50), 0.013, M_DARK, n=8)
        cylinder(f"Cp_stick_{tag}_grip", P(st_s + 0.03, 0, st_h + 0.50), P(st_s + 0.045, 0, st_h + 0.63), 0.02, M_DARK, n=10)
        s_ref, h_pan = [(a, b) for t, a, b in SEATS if t == tag][0]
        if WITH_PILOTS:
            pilot(tag, s_ref, h_pan, P(st_s + 0.04, 0, st_h + 0.58), P(c0 + 0.16, 0.27, ch + 0.19),
                  (ped_s, ped_y, ped_h), M_DARK)

    # --- ala rettangolare (NACA 64A315 approssimato con un 2415), flap, alettoni, diruttori: surfaces.py
    wing = surfaces.wing(sys.modules[__name__], M_TOP)

    for side, sy in (("L", 1), ("R", -1)):
        by = sy * BOOM_Y

        # --- gondola motore + trave di coda
        # Profilo da fig. 1-6 e fig. 1-1 (LEFT BOOM), concordi entro 5 cm; larghezze dalla pianta. Tra s 4.6 e 5.8 la sommita' sta
        # dentro l'ala, che li' e' pulita: la carenatura riemerge dietro. Esponenti delle sezioni [STIMA dalle foto]
        BOOM = [
            (3.965, 2.335, 1.648, 0.252, 3.0, 2.2),          # orlo dietro l'ogiva: la meta' bassa ne segue il giro [foto 17 e 43 di 155494]
            (4.10, 2.435, 1.570, 0.287, 2.9, 2.8),
            (4.25, 2.510, 1.520, 0.312, 3.0, 3.4),           # nacelle.JOIN
            (4.42, 2.575, 1.485, 0.335, 3.2, 4.0),
            (4.62, 2.605, 1.455, 0.348, 3.4, 4.2),
            (5.07, 2.600, 1.440, 0.355, 3.4, 4.4),
            (5.60, 2.640, 1.520, 0.355, 3.0, 4.4),
            (6.10, 2.625, 1.597, 0.355, 2.8, 4.2),
            (6.80, 2.570, 1.705, 0.343, 2.8, 4.0),
            (7.40, 2.525, 1.800, 0.297, 2.8, 3.6),
            (8.20, 2.550, 1.930, 0.234, 2.7, 3.2),
            (8.80, 2.580, 2.030, 0.190, 2.6, 3.0),
            (9.50, 2.590, 2.145, 0.128, 3.0, 3.4),           # da qui in poi fianchi piatti e spigoli raggiati fino alla fessura del timone,
            (9.90, 2.588, 2.190, 0.108, 3.6, 4.0),           # dove la trave e' larga quanto la deriva [foto 72 e 90; larghezze dalla pianta]
            (10.15, 2.585, 2.225, 0.095, 3.8, 4.3),
            (10.55, 2.580, 2.275, 0.088, 4.0, 4.5),
            (10.72, 2.578, 2.297, 0.087, 4.0, 4.5),          # tagliata sulla fessura da empennage.boom_end
        ]
        # guscio unico con le due bocche, presa laterale, raccordi con l'ala, portello del radiatore, soppressore infrarosso, ogiva: nacelle.py
        boom = nacelle.build(sys.modules[__name__], side, sy, by, BOOM, (gear.BOOM_CUT[0] - 0.01, gear.BOOM_CUT[2] + 0.01, *gear.BOOM_I), M_BODY, M_DARK)
        empennage.boom_end(boom)
        if VARIANT == "A":
            cylinder(f"Exhaust_{side}", P(4.95, by + sy * 0.30, 2.02), P(5.42, by + sy * 0.50, 1.99), 0.10, M_DARK, n=16, r2=0.12)

        # --- pale
        hub = P(PROP_S, by, PROP_H)
        # pale, passo e disco dell'elica veloce: exterior_parts.py
        ph = pivot_group(f"PropHub_{side}", hub, xp.propeller(sys.modules[__name__], side, sy, hub, bpy.data.objects[f"Spinner_{side}"], M_DARK, M_BLUR))
        # eliche controrotanti (T76-G-410 / -411): un giro completo sull'argomento 0..1.
        # Numeri di argomento e verso (pale in alto verso la fusoliera) da confermare in DCS.
        animate(ph, PROP_ARG[side], f"Prop_{side}", {k / 8: 45 * k * sy for k in range(9)}, axis=0)

        # --- deriva con la testa + timone (arg 17 destro, 18 sinistro): empennage.py
        empennage.fin(sys.modules[__name__], side, by, BOOM, M_BODY)
        animate(empennage.rudder(sys.modules[__name__], side, by, M_BODY), 18 if side == "L" else 17, f"Rudder_{side}", {-1: -RUD_DEG, 0: 0, 1: RUD_DEG})

        # --- antenne, scaricatori, modulo AN/ALE-39: details.py
        details.antennas(sys.modules[__name__], side, sy, by, BOOM, M_BODY, M_DARK)
        details.dispenser(sys.modules[__name__], side, sy, by, boom, BOOM, M_BODY, M_DARK)

        # --- alette porta-armi (sponson) con diedro negativo
        fuselage.sponson(sys.modules[__name__], f"Sponson_{side}", sy, FUS, M_BODY, GUNS)

        # --- due M60C per sponson, negli incavi, e due attacchi sotto ciascuno
        for k, (yy, hh) in enumerate(GUNS):
            xp.gun(sys.modules[__name__], f"Gun_{side}_{k + 1}", sy * yy, hh, M_DARK)
        fuselage.side_pylons(sys.modules[__name__], side, sy, M_BODY, M_DARK, xp.LUG14)

        # --- pilone alare (stazioni 6 e 7). export_edm.py nasconde gli oggetti WingPylon_* con l'argomento 420 quando il pilone e' scarico
        xp.wing_pylon(sys.modules[__name__], side, sy, M_BODY, M_DARK)

        # --- carrello principale: gear.py (arg 5 sinistro, 3 destro: 0 = su, 1 = giu'; ammortizzatori 6 e 4)
        gear.main_gear(sys.modules[__name__], side, sy, by, BOOM, GM)

    # --- piano orizzontale tra le due derive + equilibratore unico (arg 15)
    surfaces.tail(sys.modules[__name__], M_BODY, M_DARK)
    cargo.build(sys.modules[__name__], fore, tail_cone, BOOM, GM)
    # gobba dorsale, radice dell'ala, bossoli, sportelli: dopo il portellone, perche' il ponte sta gia' nella fusoliera
    fuselage.hump(sys.modules[__name__], M_BODY, M_DARK)
    fuselage.wing_root(sys.modules[__name__], M_BODY, M_DARK)
    fuselage.casing_ports(sys.modules[__name__], FUS, M_BODY, M_DARK)
    fuselage.small_doors(sys.modules[__name__], M_BODY)
    details.hf_wire(sys.modules[__name__], M_DARK)

    # --- luci di posizione, anticollisione, formazione, faro
    xp.lights(sys.modules[__name__], FUS, BOOM, M_BODY, M_LAMP)

    # --- carrello anteriore: si ritrae in avanti nel muso (arg 0: 0 = su, 1 = giu'; ammortizzatore 1)
    gear.nose_gear(sys.modules[__name__], FUS, GM)

    # --- pilone ventrale, antenne
    fuselage.center_pylon(sys.modules[__name__], "Pylon_C", 5.00, 0.86, (xp.LUG14, xp.LUG30), M_BODY, M_DARK)
    # nessuna antenna sotto la pancia: l'elenco del NATOPS (fig. 1-1, n. 47-54) le mette tutte su travi, ala e deriva

    # --- UV + texture procedurale
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import texture_paint
    texture_paint.apply(dict(ORIGIN_S=ORIGIN_S, ORIGIN_H=ORIGIN_H, BOOM_Y=BOOM_Y, PROP_S=PROP_S,
                             PROP_H=PROP_H, PROP_R=PROP_R, WING_LE_S=WING_LE_S, SPAN=SPAN, GUNS=GUNS),
                        TEX, paint_it=not DRAFT)

    CONTROLS = ("Cp_stick", "Cp_lever", "Cp_pedal")   # comandi: oggetto a parte, l'abitacolo in prima persona li anima
    for label, pick in (("CockpitInterior", lambda n: n.startswith("Cp_") and not n.startswith(CONTROLS)),
                        ("CockpitControls", lambda n: n.startswith(CONTROLS))):
        parts = [o for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)]
        with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_objects=parts,
                                       selected_editable_objects=parts):
            bpy.ops.object.join()
        parts[0].name = parts[0].data.name = label
    for tag in ("front", "rear"):                   # un oggetto per pilota (export_edm.py li nasconde in prima persona con l'argomento 114)
        parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(f"Pilot_{tag}_")]
        if not parts:
            continue
        with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_objects=parts,
                                       selected_editable_objects=parts):
            bpy.ops.object.join()
        parts[0].name = parts[0].data.name = f"Pilot_{tag}"

    if WITH_SEAT_MODEL:
        import mount_seat
        mount_seat.mount({t: P(s + 0.08, 0, h + 0.05) for t, s, h in SEATS})
    if WITH_CREW_MODEL:
        import mount_pilot
        # anche sul cuscino del sedile anteriore; polsi dietro l'impugnatura della barra e le manette; caviglie dietro i pedali
        # osservatore: stessi scarti dai suoi comandi (barra a s 3.20, manette, pedali a |y| 0.275, sedile 1.25 m dietro e 0.10 piu' in alto); testa a sinistra [STIMA]
        mount_pilot.mount({
            "front": dict(hip=P(2.22, 0, 1.575), hands={"Right": P(2.10, -0.045, 1.70), "Left": P(2.02, 0.265, 1.79)},
                          feet={"Right": P(1.62, -0.14, 1.26), "Left": P(1.62, 0.14, 1.26)}),
            "rear": dict(hip=P(3.47, 0, 1.675), hands={"Right": P(3.34, -0.045, 1.80), "Left": P(3.32, 0.265, 1.89)},
                         feet={"Right": P(2.86, -0.275, 1.34), "Left": P(2.86, 0.275, 1.34)}, turn=15)})

    import cargo_bay                                # interno del vano e del portellone: materiale e atlanti suoi, dopo sedili e piloti che fanno ombra
    if DRAFT:                                       # le texture del vano sono quelle gia' in blender/textures
        for n in ("ov10d_cargo_diff", "ov10d_cargokit_diff"):
            bpy.data.images.load(os.path.join(TEX, n + ".png")).name = n
        cargo_bay.build(sys.modules[__name__])
    else:
        cargo_bay.install(sys.modules[__name__], TEX)
    import canopy_break                             # eiezione: vetro del tetto, sedili, guide
    canopy_break.install(sys.modules[__name__])

    import muzzle_flash                             # vampa dei quattro M60C, nascosta nei render
    muzzle_flash.install(sys.modules[__name__])

    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, 200
    scene.frame_set(200)                            # carrello giu', superfici a fondo corsa

    return wing


def report():
    xs, ys, zs = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in ("Ground", "Pitot") or o.name.startswith(("CanopyBreak_", "Flash_")):      # vetri in volo e vampa: nascosti a riposo
            continue
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    print("DIM lunghezza %.2f (reale %.2f)  apertura %.2f (reale %.2f)  altezza %.2f (reale %.2f)" % (
        max(xs) - min(xs), LENGTH, max(ys) - min(ys), SPAN, max(zs) + ORIGIN_H, HEIGHT))
    print("TRIS", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons))


def render():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.view_settings.view_transform = 'AgX'

    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.72, 0.85, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    scene.world = world

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN'))
    sun.data.energy = 3.0
    sun.rotation_euler = (radians(50), 0, radians(35))
    scene.collection.objects.link(sun)

    g = 40
    ground = new_object("Ground", [(-g, -g, -ORIGIN_H), (g, -g, -ORIGIN_H), (g, g, -ORIGIN_H), (-g, g, -ORIGIN_H)],
                        [(0, 1, 2, 3)], make_material("Ground", (0.33, 0.34, 0.33), 0, 0.9))

    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = Vector((-1.3, 0, 0.3))
    out = os.path.join(PROJECT, "blender", "renders")
    views = {
        "persp_front": (Vector((13, -11, 3.5)), 50),
        "persp_rear":  (Vector((-15, 10, 5.0)), 50),
        "side":        (Vector((-1.3, -40, 0.3)), 85),
        "front":       (Vector((45, 0, 0.3)), 105),
        "top":         (Vector((-1.3, 0.001, 45)), 95),
        "low_front":   (Vector((8.5, -6.5, -1.55)), 38),
        "cockpit":     (Vector((5.4, -2.3, 1.5)), 38, Vector((2.5, 0, 0.05))),
        "cockpit_top": (Vector((2.9, -0.7, 3.3)), 26, Vector((2.5, 0, -0.3))),
        "cockpit_rear": (Vector((0.2, 2.0, 1.5)), 38, Vector((2.3, 0, 0.0))),
        "low_side":    (Vector((1.0, -9.0, -1.60)), 38),
    }
    # fotogramma 200 = argomenti a +1 (carrello giu', flap giu', superfici a fondo corsa)
    # fotogramma 100 = argomenti a 0  (carrello su, tutto neutro)
    shots = [("cockpit", 100, "su"), ("cockpit_top", 100, "su"), ("cockpit_rear", 100, "su"), ("persp_front", 200, "giu"), ("persp_rear", 200, "giu"), ("top", 200, "giu"),
             ("low_front", 200, "giu"), ("low_side", 150, "meta"), ("low_front", 100, "su"), ("side", 100, "su")]
    only = [a[8:].split(",") for a in sys.argv if a.startswith("--shots=")]
    for name, frame, tag in shots:
        if only and name not in only[0]:
            continue
        loc, lens = views[name][:2]
        tgt = views[name][2] if len(views[name]) > 2 else target
        scene.frame_set(frame)
        cam.location = loc
        cam.data.lens = lens
        cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out, f"v6_{name}_{tag}.png")
        bpy.ops.render.render(write_still=True)
    scene.frame_set(200)
    for o in (ground, sun, cam):
        bpy.data.objects.remove(o)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if WITH_CREW_MODEL:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import mount_pilot
        mount_pilot.controlla()                  # prima di lavorare per niente: il file di partenza dell'equipaggio non e' nella repo pubblica
    build()
    report()
    for a in args:
        if a.startswith("--blend="):
            bpy.ops.wm.save_as_mainfile(filepath=a[8:])
    if "--save" in args:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PROJECT, "blender", "ov10d_exterior.blend"))
        import clean_blend; clean_blend.clean(); bpy.ops.wm.save_mainfile()          # niente cartelle di questo PC nel .blend
    if "--render" in args:
        render()
