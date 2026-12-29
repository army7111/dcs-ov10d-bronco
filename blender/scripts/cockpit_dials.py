"""
Strumenti con parti rotanti e pannelli dell'osservatore, disegnati sulle foto del NATOPS NAVAIR 01-OV10D-1.
  altimetro AAU-21/A (dietro AAU-24/A): una lancetta, contatore a tre tamburi, barra bianca e nera sotto 10000 ft [testo pag. 1-33]
  BDHI ID-663B/U: rosa numerata, due lancette, contatore della distanza con bandierina [foto fig. 7-11]
  radar altimetro AN/APN-171: scala non lineare letta sulla foto della fig. 7-2     contagiri con quadrantino delle unita' [fig. 1-3]
  indicatore flap-carrello con tre finestrelle UP / tratteggio / DN [pag. 1-31]
  osservatore: FLIR, video, inseguitore, laser, RTC, coder [fig. 8-5..8-10], ICS e FM [fig. 7-4, 7-6], luci [fig. 1-15]
Diametro dei tamburi, verso di rotazione e proporzioni delle finestre: STIMA.
"""
import bpy, bmesh
from math import sin, cos, pi, radians, sqrt, atan2
from mathutils import Vector, Matrix
import build_exterior as bx
import panel_paint as pp
import cockpit_controls as K
C = None
B = 8192                                            # da qui in su i pixel stanno nel secondo atlante (ov10d_cpt_panel2, 4096 x 4096)
CELL_W, CELL_H, STRIP_Y = 90, 140, B + 40
STRIP = {"W": 3605, "K": 3703, "U": 3801, "G": 3899, "F": 3997}  # cifre bianche, decine di migliaia, cifre nere, carrello, modi FLR dell'ALE-39
STRIP2 = {"N": (3612, B + 1650, 90, 84), "C": (3900, B + 1650, 90, 140)}      # canali 1..20, modi CHF e JMR
CELLS = {"N": 20}
LETTERS = {"F": "OSMOPGOR", "C": "OSPR"}


def strip_cell(s):
    return STRIP2.get(s) or (STRIP[s], STRIP_Y, CELL_W, CELL_H)


HUB = (3590, B + 3570, 190)                         # centro fisso del BDHI
OFF_PX = (3712, B + 2100, 156, 66)                  # bandierina OFF di altimetro, orizzonte e indicatore AOA
BAR_T, BAR_H = .72, .0060                           # barre di SQUELCH e MODE delle radio FM: corte e basse, cosi' dall'occhio del pilota si leggono tutte le scritte [altezza STIMA]
WH, BK, INK = pp.WHITE, (0.035, 0.035, 0.037), (0.05, 0.05, 0.05)
RALT_FT = (0, 25, 50, 75, 100, 125, 150, 175, 200, 1000, 2000, 3000, 4000, 5000)
RALT_A = (180, 202.7, 228, 251, 275.5, 302, 326, 354.6, 379, 441, 457, 471, 487.5, 503.4)     # gradi, letti sulla foto; stessa tabella in ov10_fm.cpp
# Quadranti della fig. 1-27 (pag. 1-60): valore -> gradi orari da ore 12, letti sulla figura svolta in coordinate polari (+-1 grado).
# campi: (valore a arg 0, valore a arg 1), {valore: gradi}, scritte, passo delle tacche [(da, a, passo)], segni [(valore, colore)], testi [(y, scritta)], dove cominciano i numeri (raggio)
# STIME: gli zeri di coppia (145) e temperatura (133.5), che la figura non disegna, e i colori dei segni dove il testo non li dice.
YEL = (0.80, 0.62, 0.08)
SCALES = {
    "ASI": ((40, 400), {40: 0, 50: 29, 60: 43, 70: 54, 80: 67, 90: 78, 100: 87.5, 110: 100, 120: 110, 130: 121, 140: 130, 150: 139.5, 200: 187, 250: 221, 300: 257, 350: 301, 400: 329},
            (50, 80, 100, 120, 150, 200, 300, 400), ((50, 400, 10),), ((350, pp.RED),), ((-.22, "KNOTS"),)),       # sotto 50 kt la lancetta torna allo zero: la DLL parte da 40
    "G": ((-4, 10), {-4: 152, -3: 172, -2: 196, -1: 221, 0: 245, 1: 274, 2: 297, 3: 320, 4: 343, 5: 372, 6: 395, 7: 413.5, 8: 432.5, 9: 451, 10: 472},
          (-4, -2, 0, 2, 4, 6, 8, 10), ((-4, 10, .5),), ((4.5, pp.RED), (-1, pp.RED)), ((.30, "ACCELERATION"), (.19, "G UNITS"))),
    "OIL": ((0, 20), {0: 112.5, 2: 145, 4: 180.5, 6: 211, 8: 238, 10: 269.5, 12: 303, 14: 333, 16: 365, 18: 404, 20: 432.5},
            tuple(range(0, 21, 2)), ((0, 20, .5),), ((4.8, pp.RED), (12, pp.RED)), ((.24, "OIL"), (-.26, "PSI X 10"))),
    "RPM": ((0, 120), {0: 47, 10: 68, 20: 89, 30: 111, 40: 134, 50: 156.5, 60: 179, 70: 201.5, 80: 219, 90: 240, 100: 264, 110: 287, 120: 307},
            tuple(range(0, 121, 10)), ((0, 120, 10),), ((101, pp.RED),), ((-.13, "PERCENT"), (-.28, "RPM"))),
    "TQ": ((0, 35), {0: 145, 5: 180, 10: 214.5, 15: 252, 20: 289, 25: 324.5, 30: 360, 35: 398.5},
           (5, 10, 15, 20, 25, 30, 35), ((5, 35, 1),), ((32.82, pp.RED),), ((.22, "TORQUE"), (-.24, "LB-FT X 100"))),
    "EGT": ((0, 12), {0: 133.5, 1: 146.5, 2: 159.5, 3: 173.5, 4: 188, 5: 203, 6: 217, 7: 231, 8: 243, 9: 281, 10: 320, 11: 360, 12: 397},
            tuple(range(1, 13)), ((1, 8, .5), (8, 12, .1)), ((11.08, YEL), (11.29, pp.RED)), ((.22, "TEMP."), (-.24, "C X 100")))}
MAJOR = {"ASI": (50, 80, 100, 150, 200, 250, 300, 400), "G": range(-4, 11), "OIL": range(0, 21)}
SUBDIAL = (.45, .30)                                # quadrantino delle unita' del contagiri: centro sopra il mozzo e raggio [fig. 1-27: .55 e .38, ridotto perche' il mozzo e la ghiera lascino leggere lo 0 e il 120]


def scale(key):
    return SCALES.get(key.split("_")[0]) if C.IS_D else None


def scale_deg(sc, v):
    q = sorted(sc[1].items())
    for (a, d0), (b, d1) in zip(q, q[1:]):
        if v <= b + 1e-9:
            return d0 + (d1 - d0) * (v - a) / (b - a)
    return q[-1][1]


def scale_keys(key):
    """valore dell'argomento -> gradi: la scala non lineare sta nell'animazione, i parametri della DLL restano lineari"""
    sc = scale(key)
    if sc:                                          # chiavi solo ai centesimi: animate() arrotonda al fotogramma, percio' ai due lati di ogni numero con l'angolo giusto li'
        (a, b), q = sc[:2]
        f = {g for v in q for w in ((v - a) / (b - a) * 100,) for g in (int(w + 1e-6), min(int(w + .999999), 100))}
        return {g / 100: scale_deg(sc, a + (b - a) * g / 100) for g in sorted(f)}


def scale_face(img, key, cx, cy, R):
    sc = scale(key)
    pp.circle(img, cx, cy, R, pp.BEZEL); pp.circle(img, cx, cy, R * .90, pp.FACE)
    big = MAJOR.get(key.split("_")[0], sc[2])
    for a, b, st in sc[3]:
        for i in range(int(round((b - a) / st)) + 1):
            v = a + i * st
            m = any(abs(v - q) < 1e-6 for q in big)
            pp.ray(img, cx, cy, scale_deg(sc, v), R * (.71 if m else .78), R * .87, R * (.028 if m else .015))
    if key == "ASI":
        pp.ray(img, cx, cy, 0, R * .71, R * .87, R * .028); pp.text(img, cx, cy + R * .57, "0", R * .0215)
    if key[:3] == "EGT":                            # settore 1000-1108 C della figura
        for i in range(24):
            pp.ray(img, cx, cy, 320 + i * 2.0, R * .72, R * .765, R * .030, YEL)
    for v, col in sc[4]:
        pp.ray(img, cx, cy, scale_deg(sc, v), R * .69, R * .88, R * .050, col)
    cell = R * {"RPM": .0145, "EGT": .0155, "OIL": .0175}.get(key.split("_")[0], .0215)
    for v in sc[2]:
        s, a = str(v), radians(scale_deg(sc, v))
        r = R * (.60 if key[:3] in ("RPM", "EGT") else .565 if len(s) < 3 else .54)
        pp.text(img, cx + r * sin(a), cy + r * cos(a), s, cell)
    for y, s in sc[5]:
        pp.text(img, cx, cy + R * y, s, R * (.0105 if len(s) > 8 else .0125))


#        chiave: finestre (x0, x1, y centro, altezza del passo, striscia, arg, {valore arg: cifra})  in frazioni di R
DRUMS = {"ALT": ((-.520, -.385, 0, .165, "K", 179, {0: 0, 1: 10}), (-.380, -.245, 0, .165, "W", 102, {0: 0, 1: 10}), (-.240, -.105, 0, .165, "W", 101, {0: 0, 1: 10})) + tuple((.05 + q * .10, .15 + q * .10, -.33, .115, "W", 290 + q, {0: 0, 1: 10}) for q in range(4)),
         "HSI": tuple((.10 + q * .10, .20 + q * .10, -.10, .115, "W", 301 + q, {0: 0, 1: 10}) for q in range(3)),
         "FLAP": tuple((x - .125, x + .125, -.42, .235, "G", 182, {0: 0, 0.5: 1, 1: 2}) for x in (-.28, 0, .28))}
# Indicatore AOA: il quadrante si regola perche' l'avvicinamento nominale stia sotto l'indice a ore 3 [1-34]. AOA_ON: unita' del nostro modello a 101 KIAS,
# 12000 lb, flap T/O, discesa di 3 gradi (velocita' di 3-14; il numero non e' stampato: STIMA). 270 gradi per 30 unita'
AOA_ON = 15.0
AOA_A0 = 90.0 - 270.0 * AOA_ON / 30.0
# bandierine dietro una finestra: (x0, x1, y0, y1) in frazioni di R, arg, spostamento quando si nasconde (x, y). Radar altimetro: in basso al centro, a strisce
# [7-2, fig. 7-2]; AOA: "near center" [1-34], lato e misura STIMA
# AAU-21/A davanti: "upper left portion of the instrument face" [7-15]; l'AAU-24/A dietro non ha encoder ne' bandierina
FLAGS = {"ALT": ((-.36, -.10, .16, .27), 589, (0, .13)), "RALT": ((-.15, .15, -.465, -.335), 379, (0, .16)), "AOA": ((-.47, -.17, -.065, .065), 380, (-.33, 0))}
WIN = {"ALT": (-.525, -.100, .096), "FLAP": None}


# ------------------------------------------------------------------ disegno
def _cf():
    import cockpit_front                            # importazione tardiva: i due moduli si usano a vicenda
    return cockpit_front


def paint_strips(img):
    for s, x in STRIP.items():
        back = {"U": (0.74, 0.73, 0.66)}.get(s, (0.045, 0.045, 0.047))
        pp.rect(img, x, STRIP_Y - 20, x + CELL_W, STRIP_Y + 11 * CELL_H + 20, back, clean=True)
        for d_ in range(11):                        # l'undicesima casella ripete la prima: serve alle cifre che passano da 9 a 0
            d = d_ % 10
            y = STRIP_Y + d_ * CELL_H
            pp.line(img, x, y, x + CELL_W, y, 1.5, (0.10, 0.10, 0.10) if s != "U" else (0.45, 0.44, 0.40))    # giunto tra una cifra e l'altra
            if (s == "K" and d == 0) or (s == "G" and d in (1,)):
                for q in range(-2, 5):              # tratteggio: sotto 10000 ft, o carrello in movimento
                    for t in range(0, 24):
                        a, b = x + q * 44 + t * 3.0, y + 6 + t * (CELL_H - 12) / 24
                        lo, hi = max(a, x + 2), min(a + 22, x + CELL_W - 2)
                        if hi > lo:
                            pp.rect(img, lo, b, hi, b + (CELL_H - 12) / 24 + 1, WH, clean=True)
            elif s in LETTERS:
                if d < len(LETTERS[s]):
                    pp.text(img, x + CELL_W / 2, y + CELL_H / 2, LETTERS[s][d], 13.0)
            elif s == "G":
                if d in (0, 2):
                    pp.text(img, x + CELL_W / 2, y + CELL_H / 2, "UP" if d == 0 else "DN", 8.0)
            else:
                pp.text(img, x + CELL_W / 2, y + CELL_H / 2, str(d), 13.0, INK if s == "U" else WH)


    x, y, w, h = OFF_PX
    pp.rect(img, x, y, x + w, y + h, (0.60, 0.12, 0.05), clean=True)
    pp.text(img, x + w / 2, y + h / 2, "OFF", 6.0)
    x, y, w, h = STRIP2["N"]
    pp.rect(img, x, y, x + w, y + 20 * h, (0.045, 0.045, 0.047), clean=True)
    for q in range(20):
        pp.text(img, x + w / 2, y + (q + .5) * h, str(q + 1), 8.4)
    x, y, w, h = STRIP2["C"]
    pp.rect(img, x, y, x + w, y + 10 * h, (0.045, 0.045, 0.047), clean=True)
    for q, ch in enumerate(LETTERS["C"]):
        pp.text(img, x + w / 2, y + (q + .5) * h, ch, 13.0)


def paint_card(img, cx, cy, R):
    """rosa del BDHI: tacche ogni 5 gradi, numeri 0, 3, 6 ... 33 rivolti verso il centro"""
    pp.circle(img, cx, cy, R, (0.06, 0.06, 0.062))
    for k in range(72):
        pp.ray(img, cx, cy, k * 5.0, R * (0.83 if k % 2 == 0 else 0.90), R * 0.98, R * (0.020 if k % 2 == 0 else 0.013))
    for k in range(12):
        a = radians(k * 30.0)
        pp.text(img, cx + R * 0.70 * sin(a), cy + R * 0.70 * cos(a), str(k * 3), R * 0.0245, rot=k * 30.0)
    x, y, r = HUB
    pp.circle(img, x, y, r, (0.10, 0.10, 0.103)); pp.circle(img, x, y, r * 0.965, (0.075, 0.075, 0.077))
    pp.text(img, x + r * 0.50, y - r * 0.52, "MILES", r * 0.013)


def face(img, key, cx, cy, R):
    """quadranti che non sono una semplice scala lineare. Vero se il disegno e' completo"""
    if key == "RALT":
        pp.circle(img, cx, cy, R, pp.BEZEL); pp.circle(img, cx, cy, R * 0.90, pp.FACE)
        for f0, f1, a0, a1 in zip(RALT_FT, RALT_FT[1:], RALT_A, RALT_A[1:]):
            n = 5 if f1 <= 200 else 8 if f1 == 1000 else 5
            for q in range(n + 1):
                pp.ray(img, cx, cy, a0 + (a1 - a0) * q / n, R * (0.70 if q in (0, n) else 0.77), R * 0.86, R * (0.028 if q in (0, n) else 0.016))
        for f, a in zip(RALT_FT, RALT_A):
            r = R * ({0: .60, 125: .60, 150: .60, 175: .60, 4000: .47, 5000: .55}.get(f, 0.52 if f < 1000 else 0.44))     # lo 0 e il 5000 lasciano libera la finestra della bandierina
            pp.text(img, cx + r * sin(radians(a)), cy + r * cos(radians(a)), str(f), R * (0.0165 if f in (0, 100, 200) else 0.0130 if f < 1000 else 0.0115))
        for y, s in ((.25, "RADAR"), (.14, "ALTITUDE"), (-.16, "FEET")):
            pp.text(img, cx, cy + y * R, s, R * 0.0125)
        pp.rect(img, cx + R * .13, cy - R * .80, cx + R * .40, cy - R * .62, (0.02, 0.02, 0.02), clean=True)
        pp.text(img, cx + R * .265, cy - R * .675, "NO", R * 0.0085); pp.text(img, cx + R * .265, cy - R * .755, "TRACK", R * 0.0085)
        return True
    if scale(key):
        scale_face(img, key, cx, cy, R)
    if key in ("RPM_L", "RPM_R"):                   # quadrantino delle unita'
        if C.IS_D:
            y, r = cy + R * SUBDIAL[0], R * SUBDIAL[1]
            pp.circle(img, cx, y, r, (0.09, 0.09, 0.093)); pp.circle(img, cx, y, r * .94, (0.025, 0.025, 0.026))
            for q in range(10):
                a = radians(q * 36)
                pp.ray(img, cx, y, q * 36, r * .74, r * .92, r * .055); pp.text(img, cx + r * .53 * sin(a), y + r * .53 * cos(a), str(q), r * .036)
            return False
        y = cy + R * .27
        pp.circle(img, cx, y, R * .185, (0.025, 0.025, 0.026))
        for q in range(10):
            pp.ray(img, cx, y, q * 36, R * .135, R * .175, R * .012)
        pp.text(img, cx, y + R * .095, "0", R * .0085); pp.text(img, cx, y - R * .095, "5", R * .0085)
    if key == "FLAP":
        pp.text(img, cx, cy - R * .20, "FLAPS", R * .0140); pp.text(img, cx, cy - R * .66, "GEAR", R * .0125)
    return False


def altimeter(img, cx, cy, R):
    pp.circle(img, cx, cy, R, pp.BEZEL); pp.circle(img, cx, cy, R * 0.90, pp.FACE)
    for q in range(20):                             # tacche ogni 50 ft [pag. 1-33], corte ogni 25 omesse
        pp.ray(img, cx, cy, q * 18.0, R * (0.73 if q % 2 == 0 else 0.79), R * 0.87, R * (0.030 if q % 2 == 0 else 0.018))
    for q in range(10):
        a = radians(q * 36)
        pp.text(img, cx + R * .62 * sin(a), cy + R * .62 * cos(a), str(q), R * .0245)
    pp.text(img, cx + R * .10, cy + R * .30, "100 FEET", R * .0110); pp.text(img, cx + R * .24, cy + R * .10, "ALT", R * .0130)
    pp.text(img, cx + R * .20, cy - R * .21, "IN. HG", R * .0095)


# ------------------------------------------------------------------ geometria degli strumenti
def prism(name, c, d0, d1, pts, color, rot=0.0):
    """sagoma piana (r a destra, u in alto, in metri) estrusa davanti al quadrante; rot in gradi orari"""
    M, n = Matrix.Rotation(radians(rot), 4, 'X'), len(pts)
    c = Vector(c)
    v = [c + M @ Vector((-d, -r, u)) for d in (d0, d1) for r, u in pts]
    o = bx.new_object(name, v, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], C.MAT)
    return C.swatch(o, color)


def face_mesh(name, c, R, rects):
    """quadrante tondo con finestre rettangolari; c gia' alla quota del quadrante"""
    bm, ed = bmesh.new(), []
    loops = [[(R * cos(2 * pi * i / 64), R * sin(2 * pi * i / 64)) for i in range(64)]] + [[(a, b), (e, b), (e, f), (a, f)] for a, e, b, f in rects]
    for lp in loops:
        vs = [bm.verts.new((c.x, c.y - r, c.z + u)) for r, u in lp]
        ed += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=ed, normal=(-1, 0, 0))
    for f in bm.faces:
        f.normal_update()
        if f.normal.x > 0: f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.uv_layers.new(name="UVMap"); me.materials.append(C.MAT)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def rects(key, R, front=False):
    if key == "ALT":
        a, b, h = WIN["ALT"]
        return [(a * R, b * R, -h * R, h * R), (.05 * R, .45 * R, -.385 * R, -.275 * R)] + ([tuple(q * R for q in FLAGS["ALT"][0])] if front else [])
    if key == "HSI":
        return [(.10 * R, .40 * R, -.155 * R, -.045 * R)]
    if key in FLAGS:
        return [tuple(q * R for q in FLAGS[key][0])]
    return [(q[0] * R, q[1] * R, (q[2] - .115) * R, (q[2] + .115) * R) for q in DRUMS.get(key, ())]


def drum(name, c, y0, y1, pitch, strip, arg, keys):
    """tamburo di dieci cifre ad asse orizzontale: la cifra piu' alta sta sopra e scende quando il valore cresce [verso: STIMA]"""
    r, N = pitch * 10 / (2 * pi), 60
    ctr = Vector(c) + Vector((0.0005 + r, 0, 0))
    v, f, uv = [], [], []
    for i in range(N):                              # facce separate: ogni tratto ha le sue coordinate nella striscia
        d, q = divmod(i, 6)
        for k, t in ((i, q / 6), (i + 1, (q + 1) / 6)):
            a = 2 * pi * k / N - pi / 10
            for y, u in ((-y0, 0.0), (-y1, 1.0)):
                v.append(ctr + Vector((-r * cos(a), y, r * sin(a))))
                uv.append((STRIP[strip] + 2 + u * (CELL_W - 4), STRIP_Y + (d + t) * CELL_H))
        b = 4 * i
        f.append((b, b + 1, b + 3, b + 2))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(C.MAT)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    l = me.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        x, y = uv[lp.vertex_index]; l.data[lp.index].uv = (x / pp.SIZE, y / pp.SIZE_Y)
    for p in o.data.polygons:
        if p.normal.dot(p.center - ctr) < 0: p.flip()
    caps = [bx.new_object("cap", [ctr + Vector((-r * .998 * cos(2 * pi * i / 24), y, r * .998 * sin(2 * pi * i / 24))) for i in range(24)], [tuple(range(24)) if s else tuple(reversed(range(24)))], C.MAT, recalc=False)
            for y, s in ((-y0, 0), (-y1, 1))]
    o = C.join([o] + [C.swatch(q, "black") for q in caps], name)
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    C.reorigin(o, ctr)
    return bx.animate(o, arg, name, C.spread({a: -36.0 * d for a, d in keys.items()}), axis=1)


def moving_parts(key, tag, c, R):
    """tamburi e lancette in piu'; c = centro alla quota del quadrante"""
    for i, (a, b, y, h, strip, arg, keys) in enumerate(DRUMS.get(key, ())):
        drum(f"Drum_{key}_{i}_{tag}", c + Vector((0, 0, y * R)), a * R + .00015, b * R - .00015, h * R, strip, arg, keys)
        C.note(arg, key, min(keys), max(keys), {179: "altimetro, tamburo delle decine di migliaia", 102: "altimetro, tamburo delle migliaia", **{290 + q: "altimetro, regolazione barometrica, cifra %d (valore = cifra / 10)" % (q + 1) for q in range(4)}, 182: "finestrelle carrello: 0 UP, 0.5 in movimento, 1 DN"}.get(arg, C.MEANING.get(arg, "")))
    if key in ("RPM_L", "RPM_R"):
        arg = 180 if key == "RPM_L" else 181
        p = c + Vector((0, 0, R * (SUBDIAL[0] if C.IS_D else .27)))
        z = SUBDIAL[1] / .185 * .95 if C.IS_D else 1.0
        o = prism(f"N_{key}_{arg}_{tag}", p, .0008, .0011, [(-R * .012 * z, -R * .05 * z), (R * .012 * z, -R * .05 * z), (R * .006 * z, R * .15 * z), (-R * .006 * z, R * .15 * z)], "white")
        C.reorigin(o, p)
        bx.animate(o, arg, f"N_{key}_{arg}_{tag}", C.spread({0: 0, 1: 360}), axis=0)
        C.note(arg, key, 0, 1, "contagiri, quadrantino delle unita' (un giro = 10 %)")
    if key == "RALT":                               # indice della quota minima: stessa scala della lancetta
        o = C.reorigin(prism(f"RALT_bug_{tag}", c, .0010, .0014, [(-R * .06, R * .885), (R * .06, R * .885), (0, R * .77)], "yellow"), c)
        bx.animate(o, 345, f"RALT_bug_{tag}", C.spread({0: RALT_A[0], 1: RALT_A[-1]}), axis=0)
        C.note(345, "RALT", 0, 1, "indice della quota minima, stessa scala dell'arg 107")
    if key == "TURN":                               # tubo curvo con la pallina e base della lancetta, misurati sulla fig. 1-3 n. 17 (raggio dell'arco 2.08 volte quello del quadrante)
        r0 = .88 * R
        a, zc = 2.08 * r0, 1.70 * r0
        A = range(-22, 23, 2)
        v = [C.aft(c, .0006) + Vector((0, -q * sin(radians(t)), zc - q * cos(radians(t)))) for q in (a - .17 * r0, a + .17 * r0) for t in A]
        n = len(A)
        tb = C.swatch(bx.new_object("sl", v, [bx.oriented(v, (i, i + 1, n + i + 1, n + i), (-1, 0, 0)) for i in range(n - 1)], C.MAT, recalc=False), "white")
        lines = [prism("sl", c, .0006, .0010, [(s * .20 * r0 - .012 * r0, zc - a - .17 * r0), (s * .20 * r0 + .012 * r0, zc - a - .17 * r0), (s * .20 * r0 + .012 * r0, zc - a + .175 * r0), (s * .20 * r0 - .012 * r0, zc - a + .175 * r0)], "black") for s in (-1, 1)]
        C.join([tb] + lines, f"Slip_tube_{key}_{tag}")
        b = Vector((c.x, c.y, c.z + zc - a))
        slip_ball(f"Slip_ball_{key}_{tag}", C.swatch(bx.cylinder("sl", C.aft(b, .0011), C.aft(b, .0021), .150 * r0, C.MAT, n=28, r2=.105 * r0), "black"), Vector((b.x, b.y, c.z + zc)))
        prism(f"TURN_base_{tag}", c, .0031, .0036, [(-.36 * R, -.17 * R), (.36 * R, -.17 * R), (.39 * R, -.13 * R), (.39 * R, .02 * R), (.36 * R, .06 * R), (-.36 * R, .06 * R), (-.39 * R, .02 * R), (-.39 * R, -.13 * R)], "gray")
    if key == "G":                                  # lancette di massima e minima, piu' corte [NATOPS 1-33: strumento a tre lancette]
        for arg, d in ((117, .0014), (127, .0019)):
            o = C.reorigin(prism(f"N_{key}_{arg}_{tag}", c, d, d + .0003, [(-R * .022, -R * .12), (R * .022, -R * .12), (R * .030, R * .50), (0, R * .62), (-R * .030, R * .50)], "white"), c)
            bx.animate(o, arg, f"N_{key}_{arg}_{tag}", C.spread(scale_keys(key) or {0: -160, 1: 160}), axis=0)
            C.note(arg, key, 0, 1, "accelerometro, lancetta della %s, -4..10 g" % ("massima" if arg == 117 else "minima"))


def flag_text(o, fn):
    """scritta OFF. fn(punto) -> (0..1, 0..1)"""
    x, y, w_, h_ = OFF_PX
    C.map_uv(o, lambda w: (lambda s, t: (x + w_ * (.02 + .96 * s), y + h_ * (.03 + .94 * t)))(*fn(w)))


def window_flag(key, tag, c, R):
    """bandierina che scorre dietro il quadrante, con il fondo nero della finestra"""
    if key not in FLAGS or (key == "ALT" and tag != "front"):
        return
    (x0, x1, y0, y1), arg, (dx, dy) = FLAGS[key]
    def plate(nm, d, m):
        v = [C.aft(c, d) + Vector((0, -a * R, b * R)) for a, b in ((x0 - m, y0 - m), (x1 + m, y0 - m), (x1 + m, y1 + m), (x0 - m, y1 + m))]
        return bx.new_object(nm, v, [bx.oriented(v, (0, 1, 2, 3), (-1, 0, 0))], C.MAT, recalc=False)
    C.swatch(plate(f"Face_{key}_pit_{tag}", -.0011, .03), "black")
    o = plate(f"{key}_flag_{tag}", -.0006, .01)
    s = lambda w: ((c.y - w.y) / R - x0) / (x1 - x0)
    t = lambda w: ((w.z - c.z) / R - y0) / (y1 - y0)
    if key == "RALT":                               # strisce inclinate: casella tratteggiata del tamburo K
        C.map_uv(o, lambda w: (STRIP["K"] + 6 + s(w) * (CELL_W - 12), STRIP_Y + 10 + t(w) * (CELL_H - 20)))
    else:
        flag_text(o, lambda w: (s(w), t(w)))
    C.reorigin(o, c)
    ax, d = (1, -dx * R) if dx else (2, dy * R)
    C.animate_loc(o, arg, o.name, {0: d, 1: 0.0}, ax)
    C.note(arg, key, 0, 1, "bandierina, 1 = visibile")
    if key == "AOA":                                # indice fisso a ore 3 [1-34]
        prism(f"AOA_index_{tag}", c, .0002, .0008, [(-R * .055, R * .885), (R * .055, R * .885), (0, R * .755)], "yellow", 90)


def adi_flag(tag, c, R):
    """bandierina OFF: spicchio concentrico alla sfera che rientra dietro l'anello [1-34; posto e colore STIMA]"""
    rb = .95 * R
    r, ctr, n = rb + .0045 * R, C.aft(c, -.002 - rb), 6
    zs, az = (-.34 * R, -.20 * R), (14, 38)
    v = [ctr + Vector((-h * cos(a), h * sin(a), z)) for z in zs for h in (sqrt(r * r - z * z),) for a in (radians(az[1] + (az[0] - az[1]) * i / n) for i in range(n + 1))]
    f = [bx.oriented(v, (i, i + 1, n + 2 + i, n + 1 + i), (-1, 0, 0)) for i in range(n)]
    o = bx.new_object(f"ADI_flag_{tag}", v, f, C.MAT, recalc=False)
    flag_text(o, lambda w: ((az[1] - atan2(w.y - ctr.y, ctr.x - w.x) * 180 / pi) / (az[1] - az[0]), (w.z - ctr.z - zs[0]) / (zs[1] - zs[0])))
    C.reorigin(o, ctr)
    bx.animate(o, 378, f"ADI_flag_{tag}", {0: -36, 1: 0}, axis=2)
    C.note(378, "ADI", 0, 1, "bandierina OFF, 1 = visibile")


def bdhi(tag, c, R):
    """parti fisse e lancette sopra la rosa rotante"""
    o = face_mesh(f"BDHI_hub_{tag}", C.aft(c, .0021), R * .46, rects("HSI", R))
    k = HUB[2] / (R * .46)
    C.map_uv(o, lambda w: (HUB[0] + (c.y - w.y) * k, HUB[1] + (w.z - c.z) * k))
    marks = [prism("bm", c, .0017, .0026, [(-R * .028, R * .80), (R * .028, R * .80), (R * .028, R * .90), (-R * .028, R * .90)], "white", a) for a in range(45, 360, 45)]
    marks.append(prism("bm", c, .0017, .0028, [(0, R * .765), (R * .05, R * .83), (R * .05, R * .90), (-R * .05, R * .90), (-R * .05, R * .83)], "white"))
    C.join(marks, f"BDHI_index_{tag}")
    for i, (x0, x1, y, h, strip, arg, keys) in enumerate(DRUMS["HSI"]):
        drum(f"Drum_DME_{i}_{tag}", C.aft(c, .0016) + Vector((0, 0, y * R)), x0 * R + .00015, x1 * R - .00015, h * R, strip, arg, keys)
        C.note(arg, "BDHI", 0, 1, "distanza TACAN, cifra %d, valore = cifra / 10" % (i + 1))
    fl = []                                         # bandierina: scorre dietro il mozzo quando la distanza e' valida
    for q in range(5):
        x = R * (.09 + q * .064)
        v = [C.aft(c, .0018) + Vector((0, -a, u)) for a, u in ((x, -.165 * R), (x + R * .064, -.165 * R), (x + R * .064, -.035 * R), (x, -.035 * R))]
        fl.append(C.swatch(bx.new_object("fl", v, [bx.oriented(v, (0, 1, 2, 3), (-1, 0, 0))], C.MAT, recalc=False), "orange" if q % 2 == 0 else "black"))
    fl = C.reorigin(C.join(fl, f"BDHI_flag_{tag}"), c)
    C.animate_loc(fl, 131, f"BDHI_flag_{tag}", {0: 0.0, 1: .335 * R}, 1)
    C.note(131, "BDHI", 0, 1, "bandierina della distanza, 1 = scostata")
    a, b, w = .74, .40, .05
    two = [prism("p2", c, .0034, .0037, [(s * R * w, -R * a), (s * R * (w + .035), -R * a), (s * R * (w + .035), R * a * .92), (s * R * w, R * a * .92)], "white") for s in (-1, 1)]
    two += [prism("p2", c, .0034, .0037, [(-R * .105, R * a * .90), (R * .105, R * a * .90), (0, R * (a + .07))], "white"), prism("p2", c, .0034, .0037, [(-R * .085, -R * a), (R * .085, -R * a), (R * .085, -R * (a - .05)), (-R * .085, -R * (a - .05))], "white")]
    two = C.reorigin(C.join(two, f"BDHI_ptr2_{tag}"), c)
    one = [prism("p1", c, .0042, .0045, [(-R * .016, -R * a), (R * .016, -R * a), (R * .016, R * .66), (-R * .016, R * .66)], "white"),
           prism("p1", c, .0042, .0045, [(-R * .055, R * .64), (R * .055, R * .64), (0, R * .80)], "white")]
    one = C.reorigin(C.join(one, f"BDHI_ptr1_{tag}"), c)
    for o, arg, s in ((one, 122, "lancetta 1 (ADF)"), (two, 123, "lancetta 2 (TACAN)")):
        bx.animate(o, arg, o.name, C.spread({0: 0, 1: 360}), axis=0)
        C.note(arg, "BDHI", 0, 1, s + ", relativa alla prua, 0..360 gradi")
    C.disc(f"BDHI_cap_{tag}", c, .0019, .0052, R * .062, n=20)
    C.swatch(bpy.data.objects[f"BDHI_cap_{tag}"], "metal")


def dial_details(acc, key, c, R, w, front=False):
    """bordi delle finestre, uniti ai pezzi in rilievo del pannello"""
    acc.lift = -w + (.0021 if key == "HSI" else 0.0)
    for a, b, lo, hi in rects(key, R, front):
        for r0, r1, u0, u1 in ((a - .0005, a, lo - .0005, hi + .0005), (b, b + .0005, lo - .0005, hi + .0005), (a, b, lo - .0005, lo), (a, b, hi, hi + .0005)):
            acc.box(c[0] + r0, c[0] + r1, c[1] + u0, c[1] + u1, -.0002 if key == "HSI" else -.0035, .0004, "black")
    acc.lift = 0.0


def counter(acc, items, u, H, strip, rim=.0006):
    """cifre su tamburelli fermi: spicchi di cilindro dentro una cornice. items: [(r, cifra)], H = passo tra le cifre in metri"""
    R, W = H * 10 / (2 * pi), H * CELL_W / CELL_H * .94
    A, d1 = radians(20), .0004 + R * (1 - cos(radians(20)))
    h = R * sin(A)
    lo, hi = min(q[0] for q in items) - W / 2 - rim * .5, max(q[0] for q in items) + W / 2 + rim * .5
    acc.add([(lo, u - h, .0002), (hi, u - h, .0002), (hi, u + h, .0002), (lo, u + h, .0002)], [(0, 1, 2, 3)], "black")
    for r, ch in items:
        if ch == ".":
            acc.box(r - H * .05, r + H * .05, u - H * .32, u - H * .22, .0002, d1 * .8, "white"); continue
        pts, uv = [], []
        for i in range(9):
            a = -A + 2 * A * i / 8
            t = (int(ch) + .5 + a / (pi / 5)) % 10
            if i and t < uv[-1][2]: t += 10
            for s in (0, 1):
                pts.append((r + (s - .5) * W, u + R * sin(a), d1 - R * (1 - cos(a))))
                uv.append((STRIP[strip] + 2 + s * (CELL_W - 4), STRIP_Y + t * CELL_H, t))
        acc.add(pts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(8)], [q[:2] for q in uv])
    top = d1 + .0004
    for a, b, e, f in ((lo - rim, lo, u - h - rim, u + h + rim), (hi, hi + rim, u - h - rim, u + h + rim), (lo, hi, u - h - rim, u - h), (lo, hi, u + h, u + h + rim)):
        acc.box(a, b, e, f, 0.0, top, "bezel")


def count(d, xs, y, cap, chars, strip="W"):
    """registra un contatore in coordinate della foto; cap = altezza delle cifre"""
    C.FEAT.append(("count", d.X(sum(xs) / len(xs)), d.Y(y), [d.X(x) for x in xs], cap * d.sy / .65, chars, strip))


def count_live(d, xs, y, cap, args, tag, strip="W", codes=(), wide=1.0):
    """contatore con i tamburi veri: finestra aperta nel pannello rialzato, una cornicetta, un argomento per cifra"""
    cw, ch = strip_cell(strip)[2:]
    H = cap * d.sy / (.65 if ch == CELL_H else .70)
    w, h = H * cw / ch * .94 * (1.0 if wide == 1.0 else wide / 1.9), H * .43
    X = [d.X(x) for x in xs]
    x0, x1, y0, y1 = min(X) - w / 2, max(X) + w / 2, d.Y(y) - h, d.Y(y) + h
    C.FEAT.append(("frame", (x0 + x1) / 2, d.Y(y), x0 - 2.5, x1 + 2.5, y0 - 2.5, y1 + 2.5, .0004, .0004))
    K.live(x0, y0, x1, y1, list(zip(X, args)), strip, H, tag, codes)


def instrument_controls(key, x, y, R, front):
    """manopole e pulsanti sulla flangia, in basso a sinistra: regolazione barometrica, radar altimetro [fig. 7-2], azzeramento dell'accelerometro"""
    q, k = R * .80, (C.FRONT if front else C.REAR)["k"]
    if key == "ALT":
        C.FEAT.append(("small", x - q, y - q, .0048 * k, "knob")); K.bind("BARO", rear=not front)
    elif key == "RALT" and front:
        C.FEAT.append(("small", x - q, y - q, .0062 * k, "knob")); K.bind("RALT_TEST", inner="RALT_KNOB")      # si preme e si gira: un perno per ciascun moto
        _cf().lampr(C.ATLAS, "RALT", x + q, y - q, .0042 * k, _cf().AMB, "LOW")      # la figura la mostra oblunga: qui tonda [STIMA]
    elif key == "G":
        C.FEAT.append(("push", x - q, y - q, .0034 * k, "knob")); K.bind("G_RESET")


def dot(d, x, y, cap):
    C.FEAT.append(("dot", d.X(x), d.Y(y - cap * .32), cap * d.sy * .13))


def feature(acc, f, c, k):
    if f[0] == "count":
        counter(acc, [(c[0] + (x - f[1]) / k, ch) for x, ch in zip(f[3], f[5])], c[1], f[4] / k, f[6])
    elif f[0] == "dot":
        acc.revolve(c, [(0, .0004), (f[3] / k, .0004), (f[3] / k, .0014), (0, .0014)], "white", n=10)
    elif f[0] == "tognut":                          # pulsante con dado esagonale
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r * 1.3, 0.0), (r * 1.3, .0026), (r * .85, .0026), (r * .85, .0048), (0, .0048)], "metal", n=6)
        acc.revolve(c, [(0, .0048), (r * .62, .0048), (r * .62, .0072), (r * .5, .0080), (0, .0082)], "gray", n=20)
    elif f[0] == "phil":
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0006), (r * 0.75, 0.0014), (0, 0.0016)], "metal", n=16)
        for a in (20, 110):
            M = Matrix.Translation(Vector((c[0], c[1], 0))) @ Matrix.Rotation(radians(a), 4, 'Z'); w = r * .13
            acc.add([(-r * .55, -w, .0017), (r * .55, -w, .0017), (r * .55, w, .0017), (-r * .55, w, .0017)], [(0, 1, 2, 3)], "black", M=M)
    elif f[0] == "dome":                            # lucetta di bordo del pannello
        r = f[3] / k
        h = r * (f[5] if len(f) > 5 else 1.0)       # f[5] = quanto e' schiacciata
        acc.revolve(c, [(0, 0.0), (r, 0.0), (r, h * .9), (r * .8, h * 1.35), (r * .4, h * 1.6), (0, h * 1.65)], f[4] if len(f) > 4 else "gray", n=18)
    elif f[0] == "capring":                         # spia da premere dell'IFF: ghiera chiara, corona nera con la scritta, foro della lente (f[4] del raggio) [foto fig. 7-12]
        r, n = f[3] / k, 48
        ri, q = r * f[4] * 1.07, r * .87
        for i in range(36):                         # zigrinatura
            M = Matrix.Translation(Vector((c[0], c[1], 0))) @ Matrix.Rotation(2 * pi * i / 36, 4, 'Z')
            acc.add([(x, y, d) for d in (.0002, .0040) for x, y in ((r * .97, -r * .045), (r * 1.015, -r * .022), (r * 1.015, r * .022), (r * .97, r * .045))], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)], "metal", M=M)
        acc.revolve(c, [(q, 0.0), (r * .98, 0.0), (r * .98, .0044), (r * .95, .0052), (q, .0052)], "metal", n=n, closed=True)
        acc.revolve(c, [(ri, 0.0), (q * .999, 0.0), (q * .999, .0044), (ri, .0044)], "black", n=n, closed=True)
        ring = [(rr * cos(2 * pi * i / n), rr * sin(2 * pi * i / n)) for rr in (ri, q * .998) for i in range(n)]
        acc.add([(c[0] + x, c[1] + y, .0045) for x, y in ring], [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [(f[1] + x * k, f[2] + y * k) for x, y in ring])
    elif f[0] == "key":                             # pulsante quadro con la scritta sulla faccia: f[3:7] = riquadro
        x0, y0, x1, y1 = f[3:7]; g = acc.reg
        acc.box((x0 - g["x0"]) / k, (x1 - g["x0"]) / k, (y0 - g["y0"]) / k, (y1 - g["y0"]) / k, 0.0, 0.0050, "ivory" if f[7] else "black", front_px=[(x0 + 2, y0 + 2), (x1 - 2, y0 + 2), (x1 - 2, y1 - 2), (x0 + 2, y1 - 2)], chamfer=.0006)


KINDS = ("dot", "tognut", "count", "phil", "dome", "key", "capring")


# ------------------------------------------------------------------ pannelli dell'osservatore
def plate(img, x0, y0, x1, y1, ph, color, lift):
    """pannello che occupa (x0..y1) dell'atlante, disegnato nelle coordinate ph = (x0, y0, x1, y1) della sua foto"""
    pp.rect(img, x0, y0, x1, y1, color, border=2, bcolor=tuple(q * 1.7 for q in color), radius=8, h=125)
    C.raised(x0, y0, x1, y1, lift)
    sx, sy = (x1 - x0) / (ph[2] - ph[0]), (y1 - y0) / (ph[3] - ph[1])
    return _cf().mapper(img, x0 - ph[0] * sx, y1 + ph[1] * sy, sx, sy)


def lkey(d, cx, cy, w, h, parts):
    """tasto luminoso w x h pixel dell'atlante, diviso in spie: (nome, u0, v0, u1, v1, righe, colore), v dal basso. Un connettore solo, sulla prima"""
    X, Y = d.X(cx) - w / 2, d.Y(cy) - h / 2
    pp.rect(d.img, X, Y, X + w, Y + h, BK, clean=True)
    C.FEAT.append(("frame", X + w / 2, Y + h / 2, X - w * .22, X + w * 1.22, Y - h * .22, Y + h * 1.22, .0016, .0030))
    for i, (k_, u0, v0, u1, v1, ls, col) in enumerate(parts):
        _cf().lamp(d.img, k_, X + u0 * w, Y + v0 * h, X + u1 * w, Y + v1 * h, ls, col, face=True, hit=False if i else (X, Y, X + w, Y + h))


def key(d, cx, cy, w, h, lines, cap, lit=True):
    """w, h in pixel dell'atlante: il pulsante resta quadrato anche se la foto e' stirata"""
    X, Y = d.X(cx), d.Y(cy)
    pp.rect(d.img, X - w / 2, Y - h / 2, X + w / 2, Y + h / 2, (0.70, 0.69, 0.63) if lit else (0.09, 0.09, 0.092), clean=True)
    for i, s in enumerate(lines):
        pp.text(d.img, X, Y - (i - (len(lines) - 1) / 2) * cap * 1.7, s, cap / 7.0, INK if lit else (0.42, 0.41, 0.38))
    C.FEAT.append(("frame", X, Y, X - w * .72, X + w * .72, Y - h * .72, Y + h * .72, .0016, .0030)); C.FEAT.append(("key", X, Y, X - w / 2, Y - h / 2, X + w / 2, Y + h / 2, lit))


def ticks(d, cx, cy, r0, r1, a0, a1, n, major=0):
    for i in range(n + 1):
        a = radians(a0 + (a1 - a0) * i / n); q = r1 + (major and i % major == 0) * (r1 - r0) * .5
        d.l((cx + r0 * sin(a), cy - r0 * cos(a)), (cx + q * sin(a), cy - q * cos(a)), w=4)


FLIR_PH, LASER_PH, VIDEO_PH = (80, 35, 960, 1435), (45, 25, 1440, 755), (20, 22, 1215, 1222)
FLIR_UV, LASER_UV, VIDEO_UV = (.285, .225, .466, .890), (.285, .015, .466, .210), (.018, .215, .272, .978)
SCREEN_PH, RANGE_PH = (165, 201, 1080, 809), (525, 485, 995, 625)     # immagine 4:3 nel tubo; cifre della distanza


def on_photo(box, ph, uv):
    """riquadro della foto -> (u0, u1, v0, v1) sul cruscotto posteriore"""
    fx, fy = (uv[2] - uv[0]) / (ph[2] - ph[0]), (uv[3] - uv[1]) / (ph[3] - ph[1])
    return uv[0] + (box[0] - ph[0]) * fx, uv[0] + (box[2] - ph[0]) * fx, uv[3] - (box[3] - ph[1]) * fy, uv[3] - (box[1] - ph[1]) * fy


def rear_panel(img, U, V):
    q = lambda uv: (U(uv[0]), V(uv[1]), U(uv[2]), V(uv[3]))
    # 12 FLIR control panel [foto fig. 8-5]
    d = plate(img, *q(FLIR_UV), FLIR_PH, (0.150, 0.152, 0.155), .008)
    for x, y, s, cap in ((345, 125, "GRAY SCALE", 25), (345, 166, "ON", 24), (343, 330, "OFF", 24), (660, 70, "MODE", 25), (508, 213, "OFF", 23), (520, 158, "STBY", 23), (572, 110, "MAN TRK", 23),
                         (752, 110, "CPTR TRK", 23), (790, 158, "POS", 23), (808, 213, "FWD", 23), (525, 382, "POS CONTROL", 28), (343, 422, "ELEVATION", 26), (688, 422, "AZIMUTH", 26),
                         (300, 1015, "RTCL BRT", 26), (515, 1018, "WIDE", 24), (430, 1097, "FOV", 26), (515, 1175, "NAR", 24), (642, 1097, "POL", 26), (728, 1018, "WHT HOT", 24), (725, 1177, "BLK HOT", 24),
                         (275, 1180, "FOCUS", 25), (152, 1276, "300", 20), (218, 1218, "700", 20), (345, 1218, "2000", 20), (408, 1272, "5000", 20), (520, 1229, "LEVEL", 26), (770, 1229, "GAIN", 26)):
        d.t(x, y, s, cap)
    for i, c_ in enumerate("FLIR"):
        d.t(103, 290 + i * 50, c_, 34)
    d.l((190, 425), (190, 380), (372, 380)); d.l((680, 382), (840, 382), (840, 420))
    ticks(d, 660, 215, 100, 114, -90, 90, 5)
    ticks(d, 350, 585, 88, 104, -90, -174, 14, 5)
    for a, s in ((-90, "0"), (-120, "30"), (-150, "60"), (-174, "84")):
        d.t(350 + 130 * sin(radians(a)), 585 - 130 * cos(radians(a)), s, 21)
    ticks(d, 688, 585, 86, 102, -150, 150, 36, 3)
    for i in range(-6, 7):
        d.t(688 + 128 * sin(radians(25 * i)), 585 - 128 * cos(radians(25 * i)), str(abs(i) * 30), 20)
    d.r(214, 728, 596, 994, (0.05, 0.05, 0.052), clean=True)
    # blocco delle spie: tre colonne e tre righe, come le frecce 4, 6 e 13-17 della fig. 8-2; due caselle non hanno freccia. Colori [STIMA: il manuale non li da'], SYS GO verde come il GO di BIT ABA [8-10]
    A_, G_, W_ = _cf().AMB, _cf().GRN, (1.0, 0.95, 0.85)
    for i, q_ in enumerate((("OTEMP", ("RCVR", "O TEMP"), A_), ("SERVO", ("CONTROL", "SERVO", "FAIL"), A_), ("SYSGO", ("SYS", "GO"), G_), ("COOL", ("COOLING",), A_), ("RCVR", ("RCVR", "CONV", "FAIL"), A_), None,
                            ("NOTRDY", ("NOT", "READY"), A_), None, ("PSFAIL", ("POWER", "SUPPLY", "FAIL"), A_))):
        x0, y0 = 221 + 124 * (i % 3), 736 + 85 * (i // 3)
        if q_: _cf().lamp(img, q_[0], d.X(x0), d.Y(y0 + 80), d.X(x0 + 120), d.Y(y0), q_[1], q_[2])
        else: C.FEAT.append(("lampbody", d.X(x0 + 60), d.Y(y0 + 40), d.X(x0), d.Y(y0 + 80), d.X(x0 + 120), d.Y(y0)))
    lkey(d, 770, 885, 62, 62, (("BIT", 0, 0, 1, 1, ("BIT", "ON"), W_),))                                  # bianco sulla foto
    d.f("tog", 343, 240, 180, .0048); K.bind("FLIR_GRAY"); d.f("tog", 515, 1092, 180, .0044); K.bind("FLIR_FOV"); d.f("tog", 730, 1092, 180, .0044); K.bind("FLIR_POL")
    d.k("selector", 660, 215, 78, -90, "knob"); K.bind("FLIR_MODE"); d.k("selector", 350, 585, 62, -90, "knob"); K.bind("FLIR_POS_EL"); d.k("selector", 688, 585, 62, 0, "knob"); K.bind("FLIR_POS_AZ")
    d.k("scallop", 302, 1108, 53, "idx"); K.bind("FLIR_RTCL"); d.k("scallop", 527, 1320, 55, "idx"); K.bind("FLIR_LEVEL"); d.k("small", 778, 1315, 55, "knob"); K.bind("FLIR_GAIN"); d.k("base", 275, 1310, 80, "gray")
    inf = [(406 + 17 * cos(t) / (1 + sin(t) ** 2), 1312 + 21 * sin(t) * cos(t) / (1 + sin(t) ** 2)) for t in (2 * pi * i / 28 for i in range(29))]
    for a, b in zip(inf, inf[1:]): d.l(a, b, w=4)         # il segno di infinito non c'e' nel carattere delle scritte
    d.k("dome", 275, 1310, 50, "knob"); K.bind("FLIR_FOCUS")
    for x, y in ((485, 88), (185, 290), (482, 290), (858, 295), (482, 540), (183, 680), (860, 680), (612, 1018), (190, 1125), (418, 1152), (850, 1170)):
        d.k("dome", x, y, 22)
    for x, y in ((195, 83), (850, 90), (187, 473), (857, 478), (517, 640), (195, 1050), (850, 1068), (423, 1380), (680, 1383)):
        d.k("phil", x, y, 23)
    for i, (x, y) in enumerate(((108, 112), (932, 112), (112, 725), (930, 728), (118, 1360), (925, 1360))):
        d.k("screw", x, y, 30, i * 47)
    # 10 laser control panel [fig. 8-9]
    d = plate(img, *q(LASER_UV), LASER_PH, (0.075, 0.075, 0.078), .0018)
    for x, k_, s, col in ((215, "LRDF", "LRD FAIL", A_), (610, "INHIB", "LRD INHIB", _cf().AMB), (1005, "LASING", "LASING", _cf().GRN)):                         # colori [STIMA]
        _cf().lamp(img, k_, d.X(x), d.Y(190), d.X(x + 265), d.Y(65), (s,), col)
    for x, y, s, cap in ((748, 290, "LASER CONT", 50), (750, 385, "LASER RANGE", 40), (745, 695, "- METERS -", 38), (200, 565, "DIM", 38), (468, 565, "BRT", 38), (340, 640, "RANGE", 42), (340, 705, "DISPLAY", 42),
                         (1312, 430, "ARM", 40), (1312, 575, "OFF", 40), (1165, 690, "LASER", 44)):
        d.t(x, y, s, cap)
    d.r(RANGE_PH[0] - 20, RANGE_PH[1] - 22, RANGE_PH[2] + 20, RANGE_PH[3] + 22, (0.02, 0.02, 0.02), border=2, bcolor=(0.20, 0.20, 0.20), clean=True)
    d.k("small", 330, 490, 52, "knob"); K.bind("RANGE_DISP"); d.f("tog", 1165, 500, 180, .0056); K.bind("LASER_ARM")
    for x, y in ((90, 60), (1395, 60), (90, 700), (1395, 600), (90, 380)):
        d.k("phil", x, y, 24)
    # 11 video indicator [foto fig. 8-6]: pannello chiaro, scritte nere
    d = plate(img, *q(VIDEO_UV), VIDEO_PH, (0.40, 0.405, 0.395), .0018)
    d.r(148, 146, 1096, 864, (0.020, 0.024, 0.022), clean=True, radius=46)
    C.FEAT.append(("frame", d.X(620), d.Y(505), d.X(120), d.X(1124), d.Y(890), d.Y(120), .0050, .0100))
    d.l((22, 985), (1213, 985), w=5, color=(0.10, 0.10, 0.10))
    for x, y, s in ((235, 1032, "ETM"), (425, 1043, "BRIGHTNESS"), (620, 1043, "CONTRAST"), (812, 1043, "STATUS"), (1010, 1058, "ON"), (922, 1122, "PWR"), (1010, 1190, "OFF")):
        d.t(x, y, s, 17, INK)
    count(d, (212, 238, 264), 1115, 27, "520")
    for x, cid in ((427, "VIDEO_BRT"), (617, "VIDEO_CON")):
        d.k("small", x, 1118, 43, "knob"); d.c(x, 1118, 52, (0.30, 0.30, 0.29)); K.bind(cid)
    _cf().lampr(img, "STAT", d.X(815), d.Y(1118), 34 * d.sx, G_)                                          # verde [8-10]
    d.f("tog", 1010, 1122, 0, .0046); K.bind("VIDEO_PWR")
    for x, y in ((203, 45), (476, 45), (750, 45), (1030, 45), (45, 185), (1192, 185), (45, 507), (1190, 514), (50, 825), (1185, 833), (217, 958), (483, 960), (752, 963), (1022, 965), (300, 1053), (175, 1180)):
        d.k("phil", x, y, 17)
    # 9 video tracker control [foto fig. 8-7]
    d = plate(img, U(.018), V(.015), U(.272), V(.200), (40, 20, 1470, 875), (0.215, 0.218, 0.220), .006)
    key(d, 370, 440, 84, 84, ("OFFSET", "COMD"), 13); key(d, 665, 440, 84, 84, ("BIT ABA", "GO/NO-GO"), 11, False)
    d.k("small", 1065, 420, 52, "knob"); d.t(1065, 690, "INITIAL GATE", 52); d.t(1065, 790, "SIZE", 52)
    d.k("phil", 868, 440, 36)
    for x in (868, 1285):
        for y in (150, 735): d.k("phil", x, y, 20)
    for i, x in enumerate((75, 1435)):
        for y in (150, 740): d.k("screw", x, y, 32, 30 + i * 50)
    # meta' destra: piastra degli strumenti con la sua cornice, spie e lista
    pp.rect(img, U(.484), V(.012), U(.993), V(.728), pp.PANEL, border=5, bcolor=(0.075, 0.075, 0.077), radius=70, h=106)
    for u in (.497, .980):
        for v in (.040, .690): C.FEAT.append(("phil", U(u), V(v), 15))
    for r, row in enumerate(((("FIRE_L", "<FIRE"), ("FIRE_R", "FIRE>")), (("WHEELS", "WHEELS"), ("FEED", "FUEL FEED")), (("TIT_L", "L ENG HOT"), ("TIT_R", "R ENG HOT")))):   # 19 [fig. 5-2]
        for j, (k_, lab) in enumerate(row):
            _cf().lamp(img, k_, U(.732 + j * .053), V(.640 - r * .053), U(.783 + j * .053), V(.688 - r * .053), (lab,), _cf().RED)
    _cf().lamp(img, "LOW", U(.880), V(.520), U(.944), V(.558), ("FUEL LOW",), _cf().AMB)                    # 22
    _cf().lamp(img, "PLT", U(.330), V(.912), U(.424), V(.958), ("PILOT CONTROL",), _cf().GRN)               # 13
    pp.rect(img, U(.858), V(.566), U(.966), V(.696), pp.SUB, border=2, bcolor=(0.20, 0.20, 0.20), radius=8, h=112)       # 21
    for i, s in enumerate(("LANDING CHECKLIST", "1 HARNESS", "2 WHEELS", "3 FLAPS", "4 COND LEVER", "5 BRAKES")):
        pp.text(img, U(.912), V(.680) - i * 33, s, 2.3)


def ics(d, live=False):
    """comandi dell'interfono [foto fig. 7-4]. live = pannello del pilota, coi comandi veri"""
    bind = K.bind if live else lambda *a, **k: None
    for x, y, s in ((197, 258, "INT"), (368, 258, "UHF"), (530, 262, "VHF#1"), (705, 265, "HF"), (275, 297, "HM"), (453, 299, "VHF#2"), (625, 299, "TCN"), (785, 302, "MSL"), (225, 563, "VOL"), (766, 543, "CALL")):
        d.t(x, y, s, 27)
    for i, c_ in enumerate("INTER"): d.t(63, 340 + 42 * i, c_, 34)
    d.l((35, 600), (35, 255), w=5); d.l((40, 180), (40, 130), (940, 135), (940, 185), w=5); d.l((32, 715), (32, 690), w=5)
    for x, y in ((180, 188), (364, 188), (540, 190), (720, 192), (274, 356), (450, 356), (625, 357), (804, 360), (135, 442)):
        d.c(x, y, 46, (0.30, 0.30, 0.29)); d.c(x, y, 42, (0.05, 0.05, 0.052)); d.k("pullknob", x, y, 36, "gray", y != 442)
        q = {(180, 188): "INT", (364, 188): "UHF", (540, 190): "VHF1", (720, 192): "HF", (274, 356): "HM", (450, 356): "VHF2", (625, 357): "TCN", (804, 360): "MSL"}.get((x, y))
        bind("ICS_" + q, inner="ICS_%s_V" % q) if q else bind("ICS_HOT")
    # disco che gira con la manopola: qui sotto c'e' il suo disegno con HF in alto, come sulla foto; fissa e' solo la tacca sul pannello
    d.c(490, 575, 142, (0.42, 0.42, 0.40)); d.c(490, 575, 138, (0.075, 0.075, 0.077)); d.l((490, 403), (490, 429), w=7)
    X, Y, r = d.X(490), d.Y(575), d.sx
    for a, s, n in ((-90, "INT", ""), (-60, "UHF", ""), (-30, "VHF", "#1"), (0, "HF", ""), (30, "VHF", "#2"), (60, "", ""), (90, "", "")):
        u, v = sin(radians(a)), cos(radians(a))
        pp.line(d.img, X + (128 if n else 112) * r * u, Y + (128 if n else 112) * r * v, X + 138 * r * u, Y + 138 * r * v, 4 * r, WH)
        pp.text(d.img, X + 97 * r * u, Y + 97 * r * v, s, 18 * r / 7, rot=a); pp.text(d.img, X + 119 * r * u, Y + 119 * r * v, n, 15 * r / 7, rot=a)
    d.k("dial", 490, 575, 142, .60, .28, .0095, .49, False, 0); bind("ICS_XMIT"); d.k("small", 225, 645, 62, "knob"); bind("ICS_VOL"); d.k("tognut", 770, 622, 40); bind("ICS_CALL")
    for x, y in ((298, 482), (680, 485)): d.c(x, y, 54, (0.36, 0.36, 0.35)); d.c(x, y, 46, BK); d.k("dome", x, y, 27)
    for x, y in ((185, 345), (842, 468)): d.k("screw", x, y, 24, x)
    for i, (x, y) in enumerate(((55, 205), (920, 215), (50, 645), (920, 652))): d.k("screw", x, y, 34, 10 * i)


def arc54(d, who):
    """VHF-FM AN/ARC-54 [foto fig. 7-6]. who = FM1 (pilota) o RFM1 (osservatore). HOME non si legge sulla foto slavata: c'e' per il testo [7-7]"""
    for x, y, s in ((1240, 163, "CARR"), (1172, 187, "DIS"), (1237, 374, "SQUELCH"), (1515, 160, "VOL"), (1642, 194, "OFF"), (1692, 164, "PTT"), (1792, 164, "RETRAN"), (1851, 194, "HOME"), (1503, 398, "MEGACYCLES")):
        d.t(x, y, s, 23)
    d.t(1072, 335, "F", 34); d.t(1072, 382, "M", 34)
    d.l((1212, 490), (1212, 464), (1418, 464)); d.l((1598, 464), (1802, 464), (1802, 485))
    d.r(1424, 426, 1598, 510, BK, clean=True)
    n, cap = {"FM1": 525, "RFM1": 529}[who], 52 * min(1.0, 1.15 * d.sx / d.sy)
    f = 1.9 * 37 * d.sx / (cap * d.sy / .65 * CELL_W / CELL_H * .94)      # cifre strette e alte come sulla foto: larghe quanto il loro passo
    for q, xs in enumerate(((1450, 1487), (1535, 1572))):
        count_live(d, xs, 468, cap, (n + 2 * q, n + 2 * q + 1), "%s_%s" % (who, ("MHZ", "KHZ")[q]), wide=f)
    dot(d, 1511, 499, 26)
    for x, y, i in ((1238, 270, "SQ"), (1743, 275, "MODE")):
        d.k("bar", x, y, 80, "ivory", "knob", BAR_T, .30, BAR_H); K.bind(who + "_" + i)
    d.k("small", 1512, 237, 52, "gray", "gray"); K.bind(who + "_VOL")
    for x, i in ((1212, "MHZ"), (1815, "KHZ")):
        d.k("bar", x, 535, 45, None, "gray", 1.05, .50); K.bind(who + "_" + i)
    for x, y in ((1400, 335), (1610, 335)): d.c(x, y, 46, BK); d.k("dome", x, y, 24)
    for x in (1377, 1650): d.k("dome", x, 550, 34, "knob")
    for i, (x, y) in enumerate(((1075, 215), (1925, 225), (1072, 520), (1925, 535))): d.k("screw", x, y, 27, 20 * i)


def rear_low(img, x0, y0, W, H):
    """fila bassa: 39 ALE-39 INITIATE, 38 ICS, 37-34 interruttori, 33 VHF-FM, 25 luci"""
    P_ = lambda u0, u1, v0, ph, col=(0.075, 0.075, 0.078): plate(img, x0 + u0 * W, y0 + v0 * H, x0 + u1 * W, y0 + .97 * H, ph, col, .006)
    d = P_(.095, .280, .36, (695, 720, 875, 915))
    for x, y, s, cap in ((785, 741, "INITIATE", 10.5), (785, 799, "FLARE", 9), (742, 842, "CHF", 9), (829, 842, "JMR", 9), (785, 895, "AN/ALE-39", 8)):
        d.t(x, y, s, cap)
    d.f("tog", 785, 842, None, .0052); K.bind("CM_INIT_F", inner="CM_INIT_CJ", rear=True)
    for x in (737, 833): d.k("dome", x, 777, 9, "ivory")
    for i, x in enumerate((707, 863)):
        for y in (735, 900): d.k("screw", x, y, 6, 35 * i + y)
    ics(P_(.285, .470, .36, (25, 115, 950, 740)))    # 38
    # 34-37: posti letti sulla fig. 1-5; li' l'interruttore IFF sta nella meta' bassa della sua guardia, alta il doppio che larga, e a fianco c'e' una luce di bordo
    # EMER IFF [7-13]: guardia chiusa = NORMAL. Le scritte in figura non si leggono, il loro posto e' STIMA
    d = P_(.475, .598, .36, (0, 0, 470, 512))
    for x, y, s in ((82, 66, "FM TAKE"), (82, 90, "CMD"), (100, 246, "FM"), (100, 270, "CMD"), (205, 296, "MIC SEL"), (205, 320, "ICS"), (205, 456, "XMIT"), (303, 130, "EMER"), (303, 155, "IFF"), (402, 208, "ON"), (303, 420, "NORMAL")):
        d.t(x, y, s, 17)
    d.f("tog", 82, 150, None, .0050); K.bind("RFM_CMD"); d.f("tog", 205, 378, None, .0050)
    d.f("tog", 303, 308, None, .0044, "short"); K.bind("IFF_EMER"); d.f("guard", 303, 186, ""); K.bind("IFF_EMER_G")
    _cf().lampr(img, "RFM_CMD", d.X(170), d.Y(232), 26 * d.sx, _cf().GRN)
    for x, y in ((218, 112), (412, 302)): d.k("dome", x, y, 30, "knob")
    for x in (28, 442):
        for y in (28, 484): d.k("screw", x, y, 17, x + y)
    arc54(P_(.603, .787, .40, (1048, 128, 1950, 603), (0.200, 0.202, 0.205)), "RFM1")    # 33
    # 25 LIGHTS DIM/TEST [foto fig. 1-15 F]
    d = P_(.792, .975, .40, (35, 885, 855, 1325))
    for x, y, s, cap in ((405, 918, "LIGHTS DIM/TEST", 27), (790, 1057, "TEST", 22), (795, 1168, "NORM", 22), (170, 1212, "DIM", 21), (332, 1215, "BRT", 21), (484, 1217, "DIM", 21), (645, 1219, "BRT", 21),
                         (252, 1257, "CONSOLE", 26), (252, 1301, "PANEL", 26), (566, 1260, "INST", 26), (566, 1304, "PANEL", 26), (727, 1220, "WARN", 24), (712, 1262, "LTS", 24), (720, 1305, "TEST", 24)):
        d.t(x, y, s, cap)
    d.k("scallop", 248, 1100, 58, "idx"); K.bind("R_CONSOLES"); d.k("scallop", 575, 1100, 58, "idx"); K.bind("R_INSTR"); d.f("tog", 768, 1112, 180, .0042); K.bind("R_LTS_TEST")
    for x, y in ((168, 922), (744, 930), (148, 1277)): d.c(x, y, 24, (0.45, 0.45, 0.43)); d.c(x, y, 18, BK)
    for i, (x, y) in enumerate(((65, 965), (832, 975), (62, 1235), (833, 1250))): d.k("screw", x, y, 24, 40 * i)


def console_art(img, title, a, b, c, e):
    """6 ricevitore-trasmettitore-convertitore e 1 generatore del codice, sulle console posteriori. Vero se disegnato"""
    if title == "FLIR RTC":                         # foto fig. 8-5, in basso
        h = (c - a) * 950 / 1355
        d = plate(img, a, e - h, c, e, (35, 25, 1390, 975), (0.150, 0.152, 0.155), .0045)
        for x, y, s, cap in ((490, 135, "DECREASE", 34), (492, 667, "TRACKING", 34), (492, 713, "SENSITIVITY", 34), (952, 767, "FLIR", 32), (952, 810, "GIMBAL ANGLE", 32), (952, 855, "DEPRESSION", 32), (1262, 377, "MILS", 34)):
            d.t(x, y, s, cap)
        for q, lab in enumerate(("0", "4", "5", "6", "7", "8", "9", "10", "11", "12")):
            an = radians(-130 + 260 * q / 9)
            d.l((487 + 155 * sin(an), 440 - 155 * cos(an)), (487 + 185 * sin(an), 440 - 185 * cos(an)), w=5); d.t(487 + 215 * sin(an), 440 - 215 * cos(an), lab, 30)
        pts = [(487 + 280 * sin(radians(t)), 455 - 280 * cos(radians(t))) for t in range(-42, 43, 6)]
        d.l(*pts, w=6); d.l((650, 205), (685, 245), (632, 240), w=6)
        count_live(d, (950, 1010, 1070), 372, 50, (351, 352, 353), "MILS")
        d.k("selector", 487, 440, 95, 14, "knob"); K.bind("TRACK_SENS"); d.k("scallop", 970, 635, 98); K.bind("FLIR_DEPR")
        for x, y in ((760, 135), (172, 412), (768, 668), (1285, 455)): d.k("dome", x, y, 28)
        for x, y in ((272, 155), (1190, 155), (285, 788), (1220, 782)): d.k("phil", x, y, 30)
        for i, (x, y) in enumerate(((75, 152), (1372, 155), (85, 855), (1358, 858))): d.k("screw", min(max(x, 75), 1345), y, 38, 33 * i)
        return True
    if title == "PULSE CODER":                      # foto fig. 8-11
        h = (c - a) * 1090 / 1215
        d = plate(img, a, e - h, c, e, (40, 15, 1255, 1105), (0.075, 0.075, 0.078), .0045)
        d.t(635, 248, "CODE", 32); d.t(642, 890, "LRD CODE GENERATOR", 52)
        d.l((445, 272), (585, 272)); d.l((745, 275), (895, 275)); d.l((350, 600), (350, 555), (925, 555), (925, 610)); d.l((350, 760), (350, 800), (925, 800), (925, 770))
        for q, x in enumerate((483, 588, 692, 795)):
            count_live(d, (x,), 375, 46, (325 + q,), "CODE_%d" % (q + 1), codes=("CODE_%d" % (q + 1),))
        A_, G_, W_ = _cf().AMB, _cf().GRN, (1.0, 0.95, 0.85)                                              # facce bianche sulla foto; colori delle luci [STIMA]
        for x, q_ in ((460, (("DES", 1, ("DES", "FAIL")), ("LOWP", 0, ("LOW", "POWER")))), (630, (("CODEF", 1, ("CODE", "FAIL")), ("RNGF", 0, ("RANGE", "FAIL"))))):
            X_, Y_ = d.X(x), d.Y(685)
            C.FEAT.append(("frame", X_, Y_, X_ - 42, X_ + 42, Y_ - 42, Y_ + 42, .0016, .0030))
            for k_, v, ls in q_: _cf().lamp(img, k_, X_ - 29, Y_ - 29 + 30 * v, X_ + 29, Y_ - 1 + 30 * v, ls, A_, face=True)
        lkey(d, 800, 685, 58, 58, (("TST", 0, .52, .48, 1, ("TST",), W_), ("TOFF", .52, .52, 1, 1, ("OFF",), W_), ("TON", 0, 0, .48, .48, ("ON",), W_), ("TGO", .52, 0, 1, .48, ("GO",), G_)))
        for i, (x, y) in enumerate(((78, 112), (1215, 118), (78, 998), (1210, 1012))): d.k("screw", x, y, 38, 25 * i)
        return True
    return False


SLIP_DEG = 14.0                                     # inclinazione della verticale apparente a fondo scala dell'argomento 384


def slip_ball(name, ball, pivot):
    """pallina dello sbandamento: sta dove il tubo e' perpendicolare alla verticale apparente, quindi gira attorno al centro dell'arco (+1 = a destra)"""
    ball.name = name
    bx.animate(C.reorigin(ball, pivot), 384, name, {-1: SLIP_DEG, 0: 0, 1: -SLIP_DEG}, axis=0)
    C.note(384, "SLIP", -1, 1, "palline dello sbandamento (cruscotto, mirino, posto dietro), +-14 gradi di verticale apparente, +1 = a destra")


def clinometer():
    """14 pallina dello sbandamento, sulla piastra che sale dietro lo scalino del cruscotto posteriore [fig. 1-5: x 583-655, y 245-325]"""
    P = bx.P
    s, y, h = 2.835, -.0395, 2.118
    bk = C.swatch(bx.obox("cl", C.bx_I, (s - .004, s), (y - .046, y + .046), (2.070, h + .036), C.MAT), "intgray")
    pts = [P(s + .004, y + .026 * sin(radians(a)) / sin(radians(24)), h + .064 * (1 - cos(radians(a))) - .002) for a in range(-24, 25, 6)]
    import cockpit_tub as ct
    tb = ct.tube("cl", pts, .0048, "white", n=12)
    q = [C.swatch(bx.cylinder("cl", P(s + .004, y + t, h - .008), P(s + .004, y + t + .0008, h - .008), .0056, C.MAT, n=14), "black") for t in (-.0055, .0050)]
    ball = C.swatch(bx.cylinder("cl", P(s + .0070, y, h - .0020), P(s + .0098, y, h - .0020), .0041, C.MAT, n=20, r2=.0026), "black")
    C.join([bk, tb] + q, "Clinometer_rear")
    slip_ball("Slip_ball_rear", ball, P(s + .004, y, h + .062))
