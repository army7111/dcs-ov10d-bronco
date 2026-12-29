"""
Apparati del posto anteriore ridisegnati sulle foto del NATOPS NAVAIR 01-OV10D-1, e spie che si accendono in entrambi i posti.
  radio UHF AN/ARC-51: foto fig. 7-4 (crops_sys/C_p164_uhf.png)     TACAN AN/ARN-52: foto fig. 7-10
  AN/ALE-39, LASER ENABLE, FLR CMD, MSTR ARM e pannello armi: disegni della fig. 8-1
  spie: scritte, colori, posizioni e condizioni dalle fig. 5-1 e 5-2
Le misure in metri restano [STIMA]: nessuna figura e' quotata.
"""
import bpy, json, os, shutil, subprocess
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
import build_exterior as bx
import panel_paint as pp
C = None
import cockpit_dials as CD
import cockpit_controls as K
IV, WH, BK = (0.62, 0.61, 0.56), pp.WHITE, (0.035, 0.035, 0.037)
RED, AMB, GRN = (1.0, 0.10, 0.05), (1.0, 0.60, 0.08), (0.15, 0.95, 0.25)
# Luce delle spie. Nei materiali opachi DCS taglia la luce propria a 0.1 per canale (emissiveValueMax in Bazar/shaders/deferred/GBuffer.hlsl): a 10 e a 30 il
# rosso della stessa spia ambra misura uguale nelle foto di giorno (92-97 e 92), a 30 anche il verde tocca il taglio e l'ambra diventa giallo spento.
# Percio' CPT_Lamps e' un materiale "Alpha Blending" (alfa 1, build_cockpit.py): passa da forward_def_ps.hlsl, dove il taglio non c'e'.
LAMP_ON = 75.0                                      # intensita' a spia accesa [STIMA: dalle foto 1 vale circa 0.015 di luce, incerto fra 0.008 e 0.026; 75 = piu' chiara della targhetta bianca accanto, come il bianco al sole]
LAMP_KEYS = ((0.0, 0.0), (0.35, 3.5), (1.0, LAMP_ON))      # valore dell'argomento -> intensita': attenuate (DIM 0.25-0.35, ov10_panel.h) restano come prima, gia' giudicate di notte: li' il taglio non arrivava
ARG = {k: 148 + i for i, k in enumerate(("WHEELS", "TIT_L", "TOR_L", "TIT_R", "TOR_R", "FIRE_L", "FIRE_R", "BOOST", "IGN", "FEED", "GEN_L", "GEN_R", "LOW", "CHIP_L", "CHIP_R",
                                         "IFF", "INST", "MTV_L", "MTV_R", "AUX_L", "AUX_C", "AUX_R", "DOOR", "GEAR", "HYDP", "PUMP", "TRIM_R", "TRIM_A", "PLT", "LASING", "INHIB"))}
ARG.update(IDX_SLOW=340, IDX_ON=341, IDX_FAST=342, RALT=381)
# pannelli del sensore [fig. 8-2, 8-6, 8-7, 8-9, 8-11], accese da Systems/flir.lua. Un argomento ciascuna, anche a quelle che oggi si vedono solo nella prova luci
ARG.update({k: 388 + i for i, k in enumerate(("NOTRDY", "COOL", "RCVR", "OTEMP", "SERVO", "PSFAIL", "BIT", "SYSGO", "LRDF", "DES", "LOWP", "CODEF", "RNGF", "TST", "TOFF", "TON", "TGO", "STAT", "STAT_P"))})
ARG.update(FM_CMD=512, RFM_CMD=513)                 # chi comanda il VHF-FM n. 1: verdi [7-7]
ARG.update(IFF_REPLY=584, IFF_TEST=585)
# spie da premere: comando e argomento della corsa
PRESS = {"PUMP": ("PTT_PUMP", 374), "HYDP": ("PTT_HYDP", 375), "TRIM_R": ("PTT_TRIM_R", 376), "TRIM_A": ("PTT_TRIM_A", 377),
         "IFF_REPLY": ("IFF_REPLY_P", 582), "IFF_TEST": ("IFF_TEST_P", 583), "BIT": ("FLIR_BIT", 385), "SYSGO": ("FLIR_SYSGO", 386), **{k: ("LRD_TST", 387) for k in ("TST", "TOFF", "TON", "TGO")}}
TACAN = dict(px=(440, 3340), k=4810.0, w=0.1385, h=0.0729)
EXTRA_PX = {"AlePanel_front": (1130, 3340, 7000.0), "WeaponsPanel_front": (2200, 3340, 7000.0)}
SUBS = {"AlePanel_front": ((0.0, 0.69, 0.0, 1.0), (0.69, 1.0, 0.0, 0.70)), "WeaponsPanel_front": ((0.0, 1.0, 0.0, 0.5), (0.0, 0.61, 0.5, 1.0))}
LAMPS = []


# ------------------------------------------------------------------ spie
def lamp(img, key, x0, y0, x1, y1, lines, color, face=False, hit=None):
    """face = tasto con la faccia chiara e la scritta nera. Se la spia si preme, hit = riquadro del connettore (None: la spia intera, False: ce l'ha una vicina)"""
    pp.rect(img, x0, y0, x1, y1, BK, clean=True)
    if key not in PRESS:
        C.FEAT.append(("lampbody", (x0 + x1) / 2, (y0 + y1) / 2, x0, y0, x1, y1))
    LAMPS.append(dict(key=key, box=(x0, y0, x1, y1), lines=list(lines), color=color, round=False, face=face, hit=(x0, y0, x1, y1) if hit is None else hit))


def lampr(img, key, x, y, r, color, line="", body=True, z=.0022):
    """z = quota della lente sul pannello; body = False: la ghiera la fa chi chiama"""
    pp.circle(img, x, y, r * (1.3 if body else 1.06), BK)
    if body:
        C.FEAT.append(("lampring", x, y, r))
    LAMPS.append(dict(key=key, box=(x - r, y - r, x + r, y + r), lines=[line] if line else [], color=color, round=True, z=z))


def raster_lamps(tex_dir, work):
    """una casella 256x128 per spia in ov10d_cpt_lamps (spenta) e ov10d_cpt_lamps_on (accesa, alfa = maschera); le tonde, larghe la meta', stanno in due per casella"""
    n, half = 0, None                               # casella libera successiva; casella con una meta' ancora vuota
    for L in LAMPS:
        x0, y0, x1, y1 = L["box"]
        a = (x1 - x0) / (y1 - y0)
        w, h = (252, 252 / a) if a >= 2.04 else (124 * a, 124)
        i, dx = n, 0
        if w <= 124:
            i, dx, half = (n, -64, n) if half is None else (half, 64, None)
        n = max(n, i + 1)
        cx, cy = (i % 8) * 256 + 128 + dx, (i // 8) * 128 + 64
        L["cell"] = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    assert n <= 64, "spie: caselle finite"
    print("SPIE", len(LAMPS), "in", n, "caselle su 64")
    p = os.path.join(work, "spie_disegno.json")
    with open(p, "w", encoding="utf8") as f:
        json.dump([{k: v for k, v in L.items() if not callable(v)} for L in LAMPS], f)
    py = os.environ.get("OV10_PYTHON") or shutil.which("python")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    r = subprocess.run([py, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lamp_raster.py"), p, tex_dir], capture_output=True, text=True, env=env)
    print(r.stdout, r.stderr[-1500:])
    if r.returncode:
        raise RuntimeError("lamp_raster.py non riuscito")


def material(tex_dir):
    mat = bpy.data.materials.new("CPT_Lamps")
    mat.use_nodes = True
    nt, bs = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
    for fn, cs in (("ov10d_cpt_lamps_on", "sRGB"), ("ov10d_cpt_lamps_roughmet", "Non-Color"), ("ov10d_cpt_lamps", "sRGB")):
        im = bpy.data.images.load(os.path.join(tex_dir, fn + ".png"), check_existing=False)
        im.name, im.use_fake_user = fn, True
        im.colorspace_settings.name = cs
        if not fn.endswith("roughmet"):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = im
            nt.links.new(t.outputs["Color"], bs.inputs["Emission Color" if fn.endswith("_on") else "Base Color"])
            nt.nodes.active = t
    bs.inputs["Roughness"].default_value = 0.25
    bs.inputs["Emission Strength"].default_value = 0.0
    return mat


def place(x, y, d):
    """pixel dell'atlante -> punto nello spazio, d metri sopra la faccia del pannello che sta li'"""
    g = next(q for q in C.REGIONS if q["x0"] <= x <= q["x1"] and q["y0"] <= y <= q["y1"])
    return g["O"] + g["right"] * ((x - g["x0"]) / g["k"]) + g["up"] * ((y - g["y0"]) / g["k"]) + g["n"] * (d + C.lift_at(x, y)), g


def lens(name, mat, pts, faces, uvs, arg):
    from objects_custom_props import get_edm_props
    o = bx.new_object(name, pts, faces, mat, recalc=False)
    uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        u, v = uvs[lp.vertex_index]
        uv.data[lp.index].uv = (u / 2048.0, v / 1024.0)
    for p in o.data.polygons:
        p.use_smooth = True
    get_edm_props(o).EMISSIVE_ARG = arg
    return o


def dome(cell, at, r, h=0.0032, n=24):
    """lente bombata: at(a, b, d) da coordinate del disco a punto nello spazio"""
    cx, cy, cr = (cell[0] + cell[2]) / 2, (cell[1] + cell[3]) / 2, (cell[2] - cell[0]) / 2
    pts, uvs = [at(0, 0, h)], [(cx, cy)]
    prof = ((0.45, 0.88), (0.80, 0.50), (1.0, 0.0))
    for f, q in prof:
        for i in range(n):
            a, b = cos(2 * pi * i / n) * f, sin(2 * pi * i / n) * f
            pts.append(at(a * r, b * r, h * q))
            uvs.append((cx + a * cr, cy + b * cr))
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for j in range(len(prof) - 1):
        s, t = 1 + j * n, 1 + (j + 1) * n
        faces += [(s + i, t + i, t + (i + 1) % n, s + (i + 1) % n) for i in range(n)]
    return pts, faces, uvs


def build(tex_dir):
    mat = material(tex_dir)
    for i, L in enumerate(LAMPS):
        x0, y0, x1, y1 = L["box"]
        name = "Lamp_%s_%d" % (L["key"], i)
        if L.get("at"):                             # spia che non sta su un pannello
            pts, faces, uvs = dome(L["cell"], L["at"], L["r"], L.get("h", 0.0032))
        elif L.get("quad"):
            c = L["cell"]
            pts, faces, uvs = L["quad"](), [(0, 1, 2, 3)], ((c[0], c[1]), (c[2], c[1]), (c[2], c[3]), (c[0], c[3]))
        elif L["round"]:
            p, g = place((x0 + x1) / 2, (y0 + y1) / 2, L.get("z", .0022))
            pts, faces, uvs = dome(L["cell"], lambda a, b, d: p + g["right"] * a + g["up"] * b + g["n"] * d, (x1 - x0) / 2 / g["k"])
        else:
            g = place((x0 + x1) / 2, (y0 + y1) / 2, 0)[1]
            e = 0.0006 * g["k"]
            q = ((x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e))
            ptt = L["key"] in PRESS
            m = place((x0 + x1) / 2, (y0 + y1) / 2, 0.0045 if ptt else 0.0025)[0]
            pts = [m + g["right"] * ((x - (x0 + x1) / 2) / g["k"]) + g["up"] * ((y - (y0 + y1) / 2) / g["k"]) for x, y in q]
            c = L["cell"]
            faces, uvs = [(0, 1, 2, 3)], ((c[0], c[1]), (c[2], c[1]), (c[2], c[3]), (c[0], c[3]))
            if ptt:                                 # tasto: la faccia sporge e ha i fianchi, del colore del suo bordo
                pts += [v - g["n"] * 0.0045 for v in pts]
                faces += [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)]
                uvs = uvs + uvs
        o = lens(name, mat, pts, faces, uvs, ARG[L["key"]])
        ptt = PRESS.get(L["key"])
        if ptt:                                     # spie da premere: la lente rientra di 1.5 mm [STIMA], lungo l'asse del mondo piu' vicino alla normale
            n = g["n"]
            ax = max(range(3), key=lambda j: abs(n[j]))
            C.animate_loc(o, ptt[1], ptt[0], {0: 0.0, 1: -0.0015 if n[ax] > 0 else 0.0015}, ax)
            C.note(ptt[1], ptt[0], 0, 1, "spia da premere")
            if L["round"]:
                K.connector(ptt[1], o, p, [0.0050 if j == ax else 0.0065 for j in range(3)], world=True)
            elif L["hit"]:
                a0, b0, a1, b1 = L["hit"]
                K.connector(ptt[1], o, place((a0 + a1) / 2, (b0 + b1) / 2, 0.0045)[0], [abs(g["right"][j]) * (a1 - a0) / 2 / g["k"] + abs(g["up"][j]) * (b1 - b0) / 2 / g["k"] + abs(n[j]) * 0.0050 for j in range(3)], world=True)
        if L.get("parent"):
            par = bpy.data.objects[L["parent"]]
            bpy.context.view_layer.update()
            # la leva puo' essere gia' ruotata dalla sua chiave: conta solo il perno, altrimenti la lente resta staccata dal pomello
            o.parent, o.matrix_parent_inverse = par, Matrix.Translation(-par.matrix_world.translation)
        C.note(ARG[L["key"]], "lamp", 0, 1, "spia " + L["key"])
    P = bx.P
    for y, t in ((C.FRONT["yl"] - 0.273 * C.FW, "L"), (C.FRONT["yl"] - 0.735 * C.FW, "R")):     # 2 e 19: custodie sotto i pannelli alti
        o = [C.swatch(__import__("cockpit_tub").bevel(bx.obox("hs", C.bx_I, (1.630, 1.654), (y - 0.020, y + 0.020), (1.9525, 1.9715), C.MAT), 0.002), "black")]
        o += [C.swatch(bx.cylinder("hs", P(1.653, y + d, 1.9620), P(1.6558, y + d, 1.9620), 0.0088, C.MAT, n=24), "metal") for d in (-0.0095, 0.0095)]
        C.join(o, "Overtemp_housing_" + t)
    print("SPIE", len(LAMPS))


def free_lamp(key, color, line, at, r, parent=None, h=0.0032):
    LAMPS.append(dict(key=key, box=(0, 0, 1, 1), lines=[line] if line else [], color=color, round=True, r=r, h=h, parent=parent, at=at))


def quad_lamp(key, color, line, pts):
    """spia rettangolare fuori dai pannelli: quattro vertici da in basso a sinistra, antiorari per chi guarda"""
    LAMPS.append(dict(key=key, box=(0, 0, 1, 1), lines=[line], color=color, round=False, quad=lambda: pts))


def extra_lamps():
    """2 e 19: a sinistra TOR poi TIT, a destra TIT poi TOR [fig. 5-1]. 6: luce rossa di carrello insicuro nella maniglia"""
    P = bx.P
    for u, keys in ((0.273, ("TOR_L", "TIT_L")), (0.735, ("TIT_R", "TOR_R"))):
        for d, key in zip((0.0095, -0.0095), keys):
            y = C.FRONT["yl"] - u * C.FW + d
            free_lamp(key, RED if "TIT" in key else AMB, key[:3], lambda a, b, e, y=y: P(1.6558 + e, y - a, 1.9620 + b), 0.0076)
    F_ = C.FRONT
    k = gear_lever()[-1]
    free_lamp("GEAR", RED, "", lambda a, b, e: k + Vector((a, -0.0152 - e, b)), 0.0125, "Gear_lever")


def gear_lever():
    """leva del carrello a carrello giu' [fig. 1-3, n. 50]: perno dietro il cruscotto, l'asta gira attorno al suo bordo sinistro accanto alla UHF e scende davanti
    al pannello fino al pomello, all'altezza del quadrante flap e carrello. Nella figura il pomello ne copre il bordo sinistro; qui sta 13 mm piu' in fuori,
    perche' la nostra UHF e' piu' vicina al bordo del pannello e a leva su il suo selettore resterebbe coperto. Misure in proporzione a quel quadrante; altezza
    del perno e 45 gradi di corsa scelti perche' a leva su l'asta resti sotto la tettoia [STIMA; prova: check_regressioni.py]"""
    s, y, h = C.FRONT["s"], C.FRONT["yl"], C.FRONT["h0"]
    return [bx.P(s + a, y + b, h + c) for a, b, c in ((-0.030, 0.0085, 0.084), (0.006, 0.0085, 0.093), (0.038, 0.0050, 0.089), (0.052, -0.012, 0.074), (0.059, -0.029, 0.059))]


# ------------------------------------------------------------------ pezzi in rilievo
def feature(acc, f, c, k):
    kind = f[0]
    if kind == "lampbody":
        g = acc.reg
        acc.box((f[3] - g["x0"]) / k, (f[5] - g["x0"]) / k, (f[4] - g["y0"]) / k, (f[6] - g["y0"]) / k, 0.0, 0.0022, "bezel", chamfer=0.0005)
    elif kind == "lampring":
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r * 1.32, 0.0), (r * 1.32, 0.0022), (r * 1.18, 0.0034), (r * 1.01, 0.0034), (r * 1.01, 0.0022), (0, 0.0022)], "metal", n=24)
    elif kind == "scallop":                         # manopola a lobi, avorio, con vite al centro
        r, n = f[3] / k, 72
        pts = []
        for d, s in ((0.0008, 1.0), (0.0085, 0.97), (0.0098, 0.90), (0.0098, 0.0)):
            pts += [(c[0] + r * s * (0.945 + 0.055 * cos(12 * 2 * pi * i / n)) * cos(2 * pi * i / n), c[1] + r * s * (0.945 + 0.055 * cos(12 * 2 * pi * i / n)) * sin(2 * pi * i / n), d) for i in range(n)]
        acc.add(pts[:3 * n], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))], "ivory")
        acc.revolve(c, [(0, 0.0098), (r * 0.30, 0.0098), (r * 0.30, 0.0104), (0, 0.0104)], "gray", n=16)
    elif kind == "selector":                        # gonna, mozzo e leva: f[4] = angolo indicato, orario da ore 12
        r, col = f[3] / k, f[5] if len(f) > 5 else "ivory"
        if col == "ivory":
            acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0022), (r * 0.90, 0.0034), (r * 0.55, 0.0040), (0, 0.0040)], "ivory", n=40)
        acc.revolve(c, [(0, 0.0036), (r * 0.52, 0.0036), (r * 0.50, 0.0085), (r * 0.36, 0.0105), (0, 0.0108)], "knob", n=28)
        M = Matrix.Translation(Vector((c[0], c[1], 0))) @ Matrix.Rotation(radians(-f[4]), 4, 'Z')
        w, z0, z1 = r * 0.13, 0.0075, 0.0145
        pts = [(-w, -r * 1.45, z0), (w, -r * 1.45, z0), (w, r * 0.45, z0), (0, r * 0.80, z0), (-w, r * 0.45, z0),
               (-w * 0.8, -r * 1.42, z1), (w * 0.8, -r * 1.42, z1), (w * 0.8, r * 0.42, z1), (0, r * 0.72, z1), (-w * 0.8, r * 0.42, z1)]
        acc.add(pts, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)], "ivory", M=M)
    elif kind == "small":                           # manopolina liscia
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0080), (r * 0.85, 0.0092), (0, 0.0094)], f[4], n=24)
    elif kind == "screw":
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0007), (r * 0.72, 0.0015), (0, 0.0017)], "metal", n=16)
        M = Matrix.Translation(Vector((c[0], c[1], 0))) @ Matrix.Rotation(radians(f[4]), 4, 'Z')
        w = r * 0.10
        acc.add([(-r * 0.75, -w, 0.0018), (r * 0.75, -w, 0.0018), (r * 0.75, w, 0.0018), (-r * 0.75, w, 0.0018)], [(0, 1, 2, 3)], "black", M=M)
    elif kind == "tog":                             # interruttore: f[3] = direzione in gradi (orario da ore 12) o None = al centro
        rb = f[4]
        acc.revolve(c, [(0, 0.0), (rb, 0.0), (rb, 0.0020), (rb * 0.70, 0.0020), (rb * 0.66, 0.0042), (0, 0.0042)], "metal", n=20)
        M = Matrix.Translation(Vector((c[0], c[1], 0.002)))
        if f[3] is not None:
            M = M @ Matrix.Rotation(radians(-f[3]), 4, 'Z') @ Matrix.Rotation(radians(-20), 4, 'X')
        M = M @ Matrix.Translation(Vector((-c[0], -c[1], 0)))
        acc.revolve(c, [(0, 0.0), (rb * 0.32, 0.0), (rb * 0.40, 0.0095), (rb * 0.62, 0.0130), (rb * 0.62, 0.0155), (rb * 0.36, 0.0180), (0, 0.0184)], "metal", n=16, M=M)
    elif kind == "button":                          # sgancio d'emergenza: ghiera gialla e nera, pulsante rosso
        r = f[3] / k
        acc.revolve(c, [(r * 0.70, 0.0), (r, 0.0), (r, 0.0070), (r * 0.92, 0.0085), (r * 0.70, 0.0085)], "yellow", n=32, closed=True)
        for i in range(8):
            M = Matrix.Translation(Vector((c[0], c[1], 0))) @ Matrix.Rotation(2 * pi * i / 8, 4, 'Z')
            q = r * 0.16
            acc.add([(r * 0.70, -q, 0.0087), (r * 0.93, -q, 0.0087), (r * 0.93, q, 0.0087), (r * 0.70, q, 0.0087)], [(0, 1, 2, 3)], "black", M=M)
        acc.revolve(c, [(0, 0.0), (r * 0.62, 0.0), (r * 0.62, 0.0050), (r * 0.50, 0.0062), (0, 0.0066)], "red", n=28)
    else:
        return False
    return True


KINDS = ("lampbody", "lampring", "scallop", "selector", "small", "screw", "tog", "button")


# ------------------------------------------------------------------ disegno
def mapper(img, x0, y0, sx, sy=None):
    """disegna in coordinate della foto (origine in alto a sinistra)"""
    sy = sy or sx
    X, Y = (lambda x: x0 + x * sx), (lambda y: y0 - y * sy)

    class D:
        def t(self, x, y, s, cap, color=WH):
            pp.text(img, X(x), Y(y), s, cap * sy / 7.0, color)

        def l(self, *pts, w=4, color=WH):
            for a, b in zip(pts, pts[1:]):
                pp.line(img, X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), max(w * sx, 1.5), color)

        def r(self, xa, ya, xb, yb, color, **k):
            pp.rect(img, X(xa), Y(yb), X(xb), Y(ya), color, **k)

        def c(self, x, y, r, color):
            pp.circle(img, X(x), Y(y), r * sx, color)

        def f(self, kind, x, y, *a):
            C.FEAT.append((kind, X(x), Y(y), *a))

        def k(self, kind, x, y, r, *a):
            C.FEAT.append((kind, X(x), Y(y), r * sx, *a))
    D.X, D.Y, D.sx, D.sy, D.img = staticmethod(X), staticmethod(Y), sx, sy, img
    return D()


def uhf(img, x0, y0, x1, y1):
    """52: AN/ARC-51, copiata dalla foto della fig. 7-4 (1430 x 1210 pixel)"""
    pp.rect(img, x0, y0, x1, y1, (0.055, 0.055, 0.057), border=2, bcolor=(0.20, 0.20, 0.20), radius=6, h=125)
    C.raised(x0, y0, x1, y1, 0.012)
    d = mapper(img, x0 - 12 * (x1 - x0) / 1430, y1 + 18 * (y1 - y0) / 1210, (x1 - x0) / 1430, (y1 - y0) / 1210)
    card, ink = (0.74, 0.73, 0.66), (0.10, 0.10, 0.10)
    d.r(172, 32, 452, 146, card, clean=True)        # cartoncino dei canali
    d.r(450, 32, 1330, 386, card, clean=True)
    for q in range(1, 6):
        y = 32 + 59 * q
        d.l((172 if q == 1 else 450, y), (1330, y), w=3, color=(0.35, 0.35, 0.33))
    for x in (235, 512, 738, 800, 1025, 1090):
        d.l((x, 32), (x, 146 if x < 300 else 386), w=3, color=(0.35, 0.35, 0.33))
    for i in range(20):
        x, y = (203, 61 + 59 * i) if i < 2 else (481 if i < 8 else 769 if i < 14 else 1057, 61 + 59 * ((i - 2) % 6))
        d.t(x, y, str(i + 1), 32, ink)
    d.c(290, 268, 82, WH); d.c(290, 268, 77, BK)    # finestrella del canale
    CD.count_live(d, (290,), 268, 58, (320,), "UHF_CH", "N", wide=1.9)
    d.l((386, 150), (386, 360), w=5); d.l((130, 60), (130, 250), w=5); d.l((130, 250), (80, 300), w=5); d.l((130, 60), (158, 28), w=5)
    d.t(245, 440, "PRESET", 34); d.t(232, 487, "CHAN", 34)
    d.t(740, 450, "SQ DISABLE", 34); d.t(605, 530, "OFF", 34); d.t(866, 530, "ON", 34)
    d.t(1190, 450, "VOL", 34)
    d.l((918, 720), (918, 424), (1052, 424), w=4)
    for c_, y in zip("UHF", (675, 745, 815)):
        d.t(52, y, c_, 54)
    d.l((345, 690), (405, 655), (405, 590)); d.l((368, 737), (408, 737), (470, 659), (500, 659)); d.t(558, 659, "MAN", 34)
    d.l((352, 795), (402, 826), (402, 845)); d.t(402, 868, "GD", 34); d.t(402, 914, "XMIT", 34)
    d.t(1362, 612, "OFF", 32); d.t(1392, 687, "T/R", 32); d.t(1392, 749, "T/R", 32); d.t(1400, 796, "+G", 32); d.t(1366, 855, "ADF", 32)
    for a, b in (((1288, 652), (1318, 630)), ((1330, 702), (1358, 692)), ((1332, 760), (1358, 772)), ((1300, 820), (1328, 840))):
        d.l(a, b)
    d.t(742, 705, "MC", 40)
    d.r(452, 752, 1024, 842, BK, clean=True)
    for q, x in enumerate((490, 610, 715, 860, 975)):
        CD.count_live(d, (x,), 797, 64, (311 + q,), "UHF_D%d" % (q + 1))
    # il punto e' un perno bianco tra i MHz e i decimali
    CD.dot(d, 788, 797, 64)
    d.l((442, 755), (442, 850), (1032, 850), (1032, 755), w=5)
    d.l((655, 880), (467, 880), (467, 1040), (375, 1040)); d.l((700, 880), (780, 880)); d.l((740, 880), (740, 965)); d.l((828, 880), (1017, 880), (1017, 1040), (1110, 1040))
    d.l((100, 950), (130, 985), (130, 1190), w=5)
    for x, y, cid in ((395, 512, "UHF_PRESET"), (280, 1055, "UHF_MHZ10"), (752, 1057, "UHF_MHZ1"), (1207, 1052, "UHF_KHZ")):
        d.k("scallop", x, y, 92); K.bind(cid)
    d.k("selector", 243, 730, 125, 62); K.bind("UHF_MODE")
    d.k("selector", 1215, 735, 125, 74); K.bind("UHF_FUNC")
    d.k("small", 1222, 524, 44, "ivory"); K.bind("UHF_VOL")
    d.f("tog", 740, 530, 90, 0.0046); K.bind("UHF_SQ")
    for i, (x, y) in enumerate(((45, 140), (45, 242), (45, 345), (45, 1000), (45, 1098), (1398, 146), (1398, 246), (1405, 345), (1403, 1000), (1403, 1096))):
        d.k("screw", x, y, 41, (0, 0, 80, -20, 90, 0, 15, 50, 0, 90)[i])
    for x, y in ((80, 462), (1346, 462), (1085, 556), (975, 636), (262, 1166), (362, 1166), (1112, 1166), (1207, 1166)):
        d.k("screw", x, y, 30, x * 7 % 180)


def tacan(img):
    """43: AN/ARN-52, dalla foto della fig. 7-10 (1178 x 620 pixel)"""
    k, (x0, y0) = TACAN["k"], TACAN["px"]
    w, h = TACAN["w"] * k, TACAN["h"] * k
    F_, PD = C.FRONT, C.PED
    yl, zb = F_["yl"] - PD["u0"] * F_["W"] - 0.0034, F_["h0"] - 0.0036 - TACAN["h"]
    C.region("tacan", x0, y0, w, h, k, bx.P(F_["s"], yl, zb))
    pp.rect(img, x0, y0, x0 + w, y0 + h, (0.055, 0.055, 0.057), border=2, bcolor=(0.20, 0.20, 0.20), radius=6, h=125)
    C.raised(x0, y0, x0 + w, y0 + h, 0.012)
    d = mapper(img, x0, y0 + h, w / 1178, h / 620)
    for i, c_ in enumerate("TACAN"):
        d.t(45, 200 + 54 * i, c_, 42)
    d.l((87, 0), (87, 125), w=5); d.l((87, 495), (87, 620), w=5); d.l((8, 150), (8, 460), w=4)
    d.c(385, 300, 205, (0.30, 0.30, 0.30)); d.c(385, 300, 196, (0.11, 0.11, 0.112))
    d.r(285, 52, 490, 575, (0.05, 0.05, 0.052), clean=True)
    d.t(400, 27, "CHAN", 34)
    d.l((285, 50), (490, 50), (490, 115), (530, 145), (575, 205)); d.l((575, 430), (545, 475), (495, 505), (495, 580), (285, 580), w=4)
    CD.count_live(d, (339, 385, 431), 238, 44, (304, 305, 306), "TCN")
    d.t(812, 100, "A/A", 38); d.t(812, 152, "T/R", 38); d.t(806, 218, "REC", 38); d.t(822, 266, "OFF", 38)
    for a, b in (((850, 100), (905, 122)), ((850, 152), (890, 152)), ((848, 218), (890, 190)), ((862, 262), (905, 225))):
        d.l(a, b)
    d.t(912, 352, "VOL", 38); d.l((955, 352), (985, 352), (1010, 375))
    d.k("skirt", 385, 330, 190, 150 * d.sx); K.bind("TCN_TENS")
    d.k("selector", 385, 330, 62, 62, "knob"); K.bind("TCN_UNITS")
    d.k("selector", 1010, 158, 78, -78); K.bind("TCN_FUNC")
    d.k("small", 952, 455, 62, "ivory"); K.bind("TCN_VOL")
    for x in (165, 640):                            # luci di bordo del pannello: cappucci avorio
        d.k("small", x, 100, 58, "ivory")
    for i, (x, y) in enumerate(((32, 105), (32, 505), (1146, 105), (1146, 505))):
        d.k("screw", x, y, 33, 40 * i)
    d.k("screw", 722, 310, 28, 5)


def ale(img, x0, y0, w, h):
    """3, 4, 5, 6, 7, 9: disegno della fig. 8-1, riquadro B"""
    d = mapper(img, x0 + (0.14 - 70 * 0.86 / 815) * w, y0 + h + 628 / 284 * h * 0.985 - 0.008 * h, 0.86 / 815 * w, 0.985 / 284 * h)
    for a, b, c_, e in SUBS["AlePanel_front"]:
        pp.rect(img, x0 + a * w, y0 + c_ * h, x0 + b * w, y0 + e * h, (0.075, 0.075, 0.078), border=2, bcolor=(0.20, 0.20, 0.20), radius=8, h=125)
        C.raised(x0 + a * w, y0 + c_ * h, x0 + b * w, y0 + e * h, C.RAISED_EXTRA)
    G = (0.50, 0.50, 0.49)
    d.l((70, 764), (575, 764), w=1.6, color=G); d.l((690, 724), (690, 910), w=1.6, color=G)
    d.t(210, 646, "AN/ALE-39", 9); d.t(398, 646, "MODE SEL", 9)
    for x, lab in ((140, "CHF"), (211, "FLR"), (283, "JMR")):
        d.r(x - 20, 658, x + 20, 685, BK, border=2, bcolor=G, clean=True)
        q = 366 + 2 * ((x - 140) // 71)
        CD.count_live(d, (x - 8, x + 8), 672, 13, (q, q + 1), "CM_" + lab)
        d.t(x, 694, lab, 8); d.k("screw", x, 709, 7.5, 20)
    d.t(224, 740, "PAYLOADS REMAINING", 8.5)
    d.r(337, 656, 455, 703, BK, border=2, bcolor=G, clean=True)
    for q, x in enumerate((358, 397, 436)):
        CD.count_live(d, (x,), 688, 14, (361 + q,), "CM_MODE%d" % q, "CFC"[q])
        d.k("small", x - 7, 724, 10, "gray"); K.bind(("CM_CHF", "CM_FLR", "CM_JMR")[q]); d.t(x - 7, 747, ("CHF", "FLR", "JMR")[q], 8)
    d.r(462, 640, 535, 704, (0.66, 0.52, 0.08), radius=3)
    for q in range(6):
        d.l((464 + 12 * q, 702), (472 + 12 * q, 642), w=4, color=BK)
    d.r(468, 662, 529, 700, (0.075, 0.075, 0.078)); d.t(498, 672, "SALVO", 9); d.t(498, 689, "FLARE", 9)
    d.t(541, 720, "PWR", 8); d.t(525, 747, "OFF", 8); d.f("tog", 499, 724, 180, 0.0036); K.bind("CM_PWR")
    for x, a, b, e in ((165, "LASER ENABLE", "ON", "OFF"), (325, "FLR CMD", "NARROW", "OPERATOR"), (531, "MSTR ARM", "ON", "OFF")):
        d.t(x - 5, 780, a, 10.5); d.t(x - 5, 800, b, 9); d.t(x, 888, e, 9); d.f("tog", x - 5, 843, 180, 0.0050)
        K.bind({"L": "LASER_ENABLE", "F": "FLIR_CMD", "M": "MASTER_ARM"}[a[0]])
    d.t(372, 846, "WIDE", 9)
    d.t(780, 741, "INITIATE", 10.5); d.t(778, 801, "FLARE", 9); d.t(731, 840, "CHF", 9); d.t(834, 841, "JMR", 9); d.f("tog", 780, 838, None, 0.0046); K.bind("CM_INIT_F", inner="CM_INIT_CJ")
    for x, y in ((722, 776), (846, 776)):
        d.k("small", x, y, 21, "ivory")
    for i, (x, y) in enumerate(((58, 706), (556, 668), (97, 874), (638, 797), (638, 882), (708, 895), (868, 895))):
        d.k("screw", x, y, 13, 35 * i)


def weapons(img, x0, y0, w, h):
    """18: disegno della fig. 8-1, RH WEAPONS CONTROL"""
    d = mapper(img, x0 - 22 * w / 980, y0 + h * (1 + 38 / 430), w / 980, h / 430)
    for a, b, c_, e in SUBS["WeaponsPanel_front"]:
        pp.rect(img, x0 + a * w, y0 + c_ * h, x0 + b * w, y0 + e * h, (0.075, 0.075, 0.078), radius=8, h=125)
        C.raised(x0 + a * w, y0 + c_ * h, x0 + b * w, y0 + e * h, C.RAISED_EXTRA)
    d.t(240, 74, "INTL GUNS", 20); d.t(448, 74, "BOMB ARM", 20); d.t(240, 122, "READY", 17); d.t(456, 122, "NOSE & TAIL", 17)
    d.t(238, 230, "SAFE", 17); d.t(526, 172, "SAFE", 17); d.t(452, 231, "TAIL", 17)
    for x, a, cid in ((166, 180, "GUNS_L"), (314, 180, "GUNS_R"), (450, None, "BOMB_ARM")):
        d.f("tog", x, 172, a, 0.0052); K.bind(cid)
    d.t(505, 304, "WPN STA MODE SELECT", 20)
    for x, xs in ((166, (166, 166, 172)), (876, (876, 880, 880))):
        for y, s, q in zip((330, 370, 410), ("FIRE", "SAFE", "DROP"), xs):
            d.t(q, y, s, 17)
    for i in range(7):
        d.f("tog", 241 + 93.4 * i, 374, None, 0.0048); K.bind(("STA_LW", "STA_1", "STA_2", "STA_3", "STA_4", "STA_5", "STA_RW")[i])
        d.t(241 + 93.4 * i, 452, ("L WING", "1", "2", "3", "4", "5", "R WING")[i], 17)
    for i, (x, y) in enumerate(((100, 110), (544, 209), (98, 321), (944, 335))):
        d.k("screw", x, y, 22, 45 * i)


def annunciators(img, U, V):
    """24, 20, 21, 11, 47 [fig. 5-1]"""
    def cell(key, u, v, w, h, lines, col=AMB):
        lamp(img, key, U(u) + 2, V(v) + 2, U(u + w) - 2, V(v + h) - 2, lines, col)
    c1, w, h = 0.8215, 0.0480, 0.0790
    v = lambda r: 0.947 - (r + 1) * h
    cell("BOOST", c1, v(0), w, h, ("BOOST", "PUMP")); cell("IGN", c1, v(1), w, h, ("START IGN", "ON")); cell("FEED", c1, v(2), w, h, ("FUEL FEED",), RED)
    cell("GEN_L", c1, v(3), w, h, ("L GEN",)); cell("GEN_R", c1 + w, v(3), w, h, ("R GEN",)); cell("LOW", c1 + 2 * w, v(3), w, h, ("FUEL LOW",))
    cell("CHIP_L", c1, v(4), w / 2, h, ("L", "CHIP")); cell("CHIP_R", c1 + w / 2, v(4), w / 2, h, ("R", "CHIP"))
    cell("IFF", c1 + w, v(4), w, h, ("IFF",)); cell("INST", c1 + 2 * w, v(4), w, h, ("INST PWR",))
    for i, (key, ls) in enumerate((("MTV_L", ("L", "MTV", "FUEL")), ("MTV_R", ("R", "MTV", "FUEL")), ("AUX_L", ("L", "AUX", "FUEL")), ("AUX_C", ("CTR", "AUX", "FUEL")),
                                   ("AUX_R", ("R", "AUX", "FUEL")), ("DOOR", ("DOOR", "OPEN")))):
        cell(key, c1 + i * w / 2, v(5), w / 2, h, ls)
    cell("FIRE_L", 0.674, 0.866, 0.062, 0.065, ("<FIRE",), RED); cell("FIRE_R", 0.749, 0.866, 0.062, 0.065, ("FIRE>",), RED)
    cell("WHEELS", 0.350, 0.875, 0.062, 0.065, ("WHEELS",), RED)
    for u, key, lab in ((0.213, "TRIM_R", "RUD"), (0.243, "TRIM_A", "AIL")):
        lampr(img, key, U(u), V(0.215), 0.0078 * C.FW * C.FRONT["k"], GRN)
        pp.text(img, U(u), V(0.266), lab, 2.1)
