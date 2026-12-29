"""
Texture procedurali dell'OV-10D.

1. crea le UV delle parti verniciate in tre atlanti (Smart UV Project);
2. per ogni texel calcola, dalla sua posizione sull'aereo (quote s / y / h come in
   build_exterior.py): colore, rugosita', metallo e intensita' delle linee dei pannelli;
3. salva i PNG in blender/textures, tre per atlante (nessun suffisso, _b, _c: vedi ATLAS):
     ov10d_open_diff      colore
     ov10d_open_roughmet  R = occlusione, G = rugosita', B = metallo (convenzione ED)
     ov10d_open_normal    rilievo di giunti, viti e chiodi (spazio tangente, DirectX)
   piu' le tre piccole texture del vetro del tettuccio. Nella mod vanno i DDS: tools/make_dds.py;
4. assegna i materiali OV10_Paint, OV10_Paint_B, OV10_Paint_C.

Schema: grigio chiaro con dorso alare bianco, generico, senza insegne.
"""
import bpy, os
VARIANT = os.environ.get("OV10_VARIANT", "D").upper()     # scritte: A = USAF, D = US Marine Corps
import numpy as np
from math import radians
from mathutils import Matrix

SIZE = 4096

GRAY    = np.array((0.50, 0.52, 0.52))
WHITE   = np.array((0.84, 0.84, 0.82))
BLACK   = np.array((0.07, 0.07, 0.07))
RED     = np.array((0.62, 0.08, 0.07))
YELLOW  = np.array((0.85, 0.68, 0.10))
TIRE    = np.array((0.06, 0.06, 0.06))
METAL   = np.array((0.60, 0.60, 0.62))
INT_GRAY = np.array((0.20, 0.22, 0.23))          # grigio scuro degli interni (tipo FS 36231)
COCKPIT = np.array((0.16, 0.17, 0.16))
SEAT    = np.array((0.20, 0.21, 0.17))
EXHAUST = np.array((0.50, 0.455, 0.395))         # lamiera nuda del soppressore, grigio paglierino [a occhio sulle foto di Point Mugu 1983 e Cherry Point 1984: STIMA]

INSIGNIA_BLUE = np.array((0.05, 0.09, 0.27))
INSIGNIA_RED  = np.array((0.65, 0.07, 0.10))
INSIGNIA_WHITE = np.array((0.90, 0.90, 0.88))
BAY     = np.array((0.10, 0.11, 0.10))
NAV_RED   = np.array((0.80, 0.05, 0.05))
NAV_GREEN = np.array((0.05, 0.65, 0.20))

WING = ("Wing", "Flap", "Aileron", "Spoiler")


FONT = {
    "U": "10001 10001 10001 10001 10001 10001 01110", "S": "01111 10000 10000 01110 00001 00001 11110",
    ".": "00000 00000 00000 00000 00000 01100 01100", " ": "00000 00000 00000 00000 00000 00000 00000",
    "A": "01110 10001 10001 11111 10001 10001 10001", "I": "01110 00100 00100 00100 00100 00100 01110",
    "R": "11110 10001 10001 11110 10100 10010 10001", "F": "11111 10000 10000 11110 10000 10000 10000",
    "O": "01110 10001 10001 10001 10001 10001 01110", "C": "01110 10001 10000 10000 10000 10001 01110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
}


import panel_paint as _pp
FONT = dict(_pp.FONT, **FONT)        # lettere mancanti dal font dei cruscotti


def stencil(col, u, v, text, height, color):
    """scritta a blocchi (matrice 5x7) centrata in u = v = 0; u nel verso di lettura, v verso l'alto"""
    table = np.array([[[c == "1" for c in row] for row in FONT[ch].split()] for ch in text])
    cell = height / 7.0
    pitch = 6 * cell
    uu = u + (len(text) * pitch - cell) / 2
    ci = np.floor(uu / pitch).astype(int)
    cx = np.floor((uu - ci * pitch) / cell).astype(int)
    cy = np.floor((height / 2 - v) / cell).astype(int)
    ok = (ci >= 0) & (ci < len(text)) & (cx >= 0) & (cx < 5) & (cy >= 0) & (cy < 7)
    hit = np.zeros(len(u), dtype=bool)
    idx = np.where(ok)[0]
    hit[idx] = table[ci[idx], cy[idx], cx[idx]]
    col[hit] = color
    return ok


def star_and_bar(col, u, v, R):
    """coccarda USA (stella, barre, bordo) centrata in u = v = 0; R = raggio del disco. v verso l'alto."""
    x, y = u / R, v / R
    r = np.hypot(x, y)
    t = np.mod(np.arctan2(x, y), 2 * np.pi / 5)
    t = np.minimum(t, 2 * np.pi / 5 - t)
    rin = 0.382
    star = r <= rin * np.sin(np.pi / 5) / (np.sin(t) + rin * np.sin(np.pi / 5 - t))
    disc = r <= 1.0
    bar = (np.abs(x) <= 2.0) & (y <= 0.309) & (y >= -0.191) & ~disc
    stripe = bar & (np.abs(y - 0.059) <= 0.0833)
    border = ((r <= 1.125) | ((np.abs(x) <= 2.125) & (y <= 0.434) & (y >= -0.316))) & ~disc & ~bar
    col[border | disc] = INSIGNIA_BLUE
    col[bar | star] = INSIGNIA_WHITE
    col[stripe] = INSIGNIA_RED
    return border | disc | bar


def rest_world(o):
    if o.name.startswith("GearDoor"):                # si dipingono da chiusi, cosi' la mimetica continua quella attorno
        sc = bpy.context.scene
        f = sc.frame_current
        sc.frame_set(100)
        m = o.matrix_world.copy()
        sc.frame_set(f)
        return m
    """matrice mondo con le animazioni a zero"""
    basis = Matrix.Translation(o.location) if o.animation_data else o.matrix_basis.copy()
    if o.parent:
        return rest_world(o.parent) @ o.matrix_parent_inverse @ basis
    return basis


def gear_marks(name, col, aux, s, y, h):
    """fasce rosse e targhetta delle gambe principali [foto 15, 16, 58, 63]: posti da gear.MARKS, il testo e' finto (righe chiare)"""
    import gear
    m = gear.MARKS.get(name[-1]) if name.endswith(("_L", "_R")) else None
    if m is None:
        return
    if name.startswith("GearWhite_brace_") and "low" not in name:     # fascia di 4 cm verso il fondo del controvento
        a, b = m["BB"], m["BP"]
        n = np.hypot(b[0] - a[0], b[1] - a[1])
        t = ((s - a[0]) * (b[0] - a[0]) + (h - a[1]) * (b[1] - a[1])) / n
        col[(t > n - 0.265) & (t < n - 0.225)] = (0.50, 0.030, 0.025)
    if name.startswith("GearWhite_post"):                             # e una sul braccio interno della Y
        x = (s - m["T"][0]) * m["ux"][0] + (h - m["T"][1]) * m["ux"][1]
        d = (y - m["yp"]) * m["sy"]
        col[(x > 0.320) & (x < 0.360) & (d < -0.03)] = (0.50, 0.030, 0.025)
    if name.startswith("GearWhite_oleo_low"):                         # targhetta nera opaca, alta 10 cm, 150 gradi verso avanti e verso la fusoliera
        a, b = m["SL"], m["SP"]
        n = np.hypot(b[0] - a[0], b[1] - a[1])
        u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
        t = m["head"] - 0.08 - ((s - a[0]) * u[0] + (h - a[1]) * u[1])          # dall'alto della targhetta in giu'
        o = -(s - a[0]) * u[1] + (h - a[1]) * u[0]                    # verso avanti
        g = np.degrees(np.arctan2((y - m["yp"]) * m["sy"], o)) + 35   # centro 35 gradi verso l'interno
        on = (t > 0) & (t < 0.10) & (np.abs(g) < 75)
        col[on] = (0.022, 0.022, 0.022)
        aux[on, 0] = 0.75
        w = np.radians(g) * 0.041                                     # sviluppo sulla canna, in metri
        col[on & ((np.abs(t - 0.030) < 0.0010) | (np.abs(t - 0.066) < 0.0010))] = (0.62, 0.62, 0.58)
        row = np.floor(t / 0.0060)
        word = np.sin(w * 410 + row * 2.7) + 0.6 * np.sin(w * 930 + row * 5.1)
        near = np.minimum(np.abs(t - 0.030), np.abs(t - 0.066))
        col[on & (np.mod(t, 0.0060) < 0.0024) & (word > -0.35) & (near > 0.004) & (np.abs(g) < 64) & (t > 0.006) & (t < 0.095)] = (0.55, 0.55, 0.52)


def is_glass(o):
    return o.name in ("Canopy", "Nose_lamp_glass") or (o.name.startswith("CanopyDoor") and o.name.endswith("_glass"))


# Tre atlanti: fusoliera, tettuccio, interni, sponson (nomi di sempre: li usa anche l'abitacolo); ala e piano di coda; travi, derive, eliche, carrello.
ATLAS = (("", "OV10_Paint"), ("_b", "OV10_Paint_B"), ("_c", "OV10_Paint_C"))
IN_B = WING + ("Stabilizer", "Elevator")
IN_C = ("Boom", "Fin", "Rudder", "Shroud", "Cowl", "Intake_L", "Intake_R", "Exhaust", "Prop", "Spinner", "Main", "NoseWheel", "NoseDoor", "Gear", "WingPylon",
        "Dispenser", "Antenna", "Static", "Beacon", "HF_")
# parti in tinta unita: isole piu' piccole, cosi' il resto ha piu' texel al metro
COARSE = ((0.35, ("Cp_", "Intake", "ExhaustIn", "GearBay", "Cargo", "MainWheel", "NoseWheel", "GearChrome", "GearDark", "Static", "HF_", "Dispenser_plate", "Dispenser_screws",
                  "Dorsal_screws", "Dorsal_filler_screws", "Root_screws", "CaseHole", "Pylon_C_struts", "GearCloth")),
          (0.80, ("GearWhite_oleo_low",)),                           # porta la targhetta
          (0.55, ("GearWhite", "GearGrey", "Gun_", "Turret", "Wiper", "CockpitHood", "Antenna", "CanopyFrame_stop", "CanopyFrame_duct", "CanopyFrame_shelf", "CockpitMirror", "APR39", "Belly", "AoA", "Pitot")))


def atlas_of(name):
    return 1 if name.startswith(IN_B) else 2 if name.startswith(IN_C) else 0


def make_uvs(objs, scale=False):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=radians(66), island_margin=0.0015)
    bpy.ops.object.mode_set(mode='OBJECT')
    if scale:
        for o in objs:
            k = next((k for k, names in COARSE if o.name.startswith(names) and o.name != "CargoDoor" and not o.name.endswith("_oil") or (o.name.endswith("_rack") and k < .5)), 1.0)
            if k != 1:
                lay = o.data.uv_layers.active.data
                a = np.empty(len(lay) * 2, np.float32)
                lay.foreach_get("uv", a)
                lay.foreach_set("uv", a * k)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=0.0012, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')


def density(o, size):
    """texel al metro dell'oggetto"""
    o.data.calc_loop_triangles()
    a = b = 0.0
    lay = o.data.uv_layers.active.data
    for t in o.data.loop_triangles:
        q = [lay[i].uv for i in t.loops]
        a += abs((q[1] - q[0]).cross(q[2] - q[0])) / 2
        b += t.area
    return size * (a / b) ** .5 if b else 0


def skin_h(s):
    """quota del dorso e del ventre dell'ala (il profilo di surfaces.py)"""
    x = np.clip((s - 4.39) / 2.217, 0, 1)
    yt = 0.75 * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    yc = np.where(x < 0.4, 0.02 / 0.16 * (0.8 * x - x * x), 0.02 / 0.36 * (0.2 + 0.8 * x - x * x))
    return 2.45 + 2.217 * (yc + yt), 2.45 + 2.217 * (yc - yt)


def cove(s, y, h):
    """dentro i vani di flap e alettoni, e i fianchi dei tagli: sotto la pelle dell'ala di piu' di 6 mm"""
    up, low = skin_h(s)
    ya = np.abs(y)
    return (((ya < 3.975) & (s > 5.84)) | ((ya < 5.9858) & (s > 6.2))) & (h < up - 0.0045) & (h > low + 0.0045)


def slit(s, h):
    """parti del flap nascoste a flap su: naso e faccia inferiore del deflettore, sotto la pelle del dorso"""
    up, low = skin_h(s)
    return (s < 6.1125) & (h < up - 0.0012) & (h > low + 0.020)


def lines(coord, spacing, width):
    """1 sulle linee, 0 altrove (bordo sfumato)"""
    d = np.abs((coord / spacing + 0.5) % 1.0 - 0.5) * spacing
    return np.clip(1.5 - d / (width / 2), 0.0, 1.0)


def blotch(s, y, h, size, seed=0.0):
    """rumore a chiazze 0..1 senza periodo: reticolo casuale liscio di passo size (metri), due ottave"""
    def lattice(x, y, z):
        v = np.sin(x * 127.1 + y * 311.7 + z * 74.7 + seed) * 43758.5453
        return v - np.floor(v)

    def once(k):
        q = [np.asarray(c) / size * k + 100.0 for c in (s, y, h)]
        i = [np.floor(c) for c in q]
        f = [(c - a) ** 2 * (3 - 2 * (c - a)) for c, a in zip(q, i)]
        out = 0.0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    out = out + lattice(i[0] + a, i[1] + b, i[2] + c) * (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
        return out
    return (once(1.0) + 0.5 * once(2.17)) / 1.5


def shade(name, pos, nrm, cfg):
    """pos: (N,3) coordinate Blender a riposo, nrm: normale della faccia.
    Ritorna colori (N,3) e ausiliari (N,4) = rugosita', metallo, linea, viti."""
    s = cfg["ORIGIN_S"] - pos[:, 0]
    y = pos[:, 1]
    h = pos[:, 2] + cfg["ORIGIN_H"]
    n = len(pos)
    col = np.empty((n, 3))
    aux = np.zeros((n, 4))
    aux[:, 0] = 0.55

    def flat(c, rough, metal=0.0):
        col[:] = c
        aux[:, 0] = rough
        aux[:, 1] = metal
        return col, aux

    if name.startswith(("MainWheel", "NoseWheel")):
        return flat(TIRE, 0.90)
    if name.startswith("GearWhite") or (name.startswith(("MainDoor", "NoseDoor", "GearDoor")) and nrm[2] > 0.3 and not name.endswith(("_splitter", "_strip"))):     # gambe e interno dei portelli
        d = np.sin(s * 23 + h * 17) * np.sin(y * 31 + h * 11) + 0.6 * np.sin(s * 61 + y * 47 + h * 53)
        flat((0.74, 0.75, 0.73), 0.45)
        col[:] *= (0.97 + 0.012 * d)[:, None]
        if name.startswith("MainDoor"):                               # bianco sporco, piu' sporco dietro; chiodi lungo cerniera e bordo libero, denti della cerniera ogni 3 cm [foto 69, 76; passo STIMA]
            import livery
            v = np.abs(np.abs(y) - 2.2)
            half = np.interp(s, *livery.GEAR_DOORS[0][2:4])
            col[:] *= np.array((0.93, 0.91, 0.85)) * (1 - 0.10 * np.clip((s - 5.4) / 1.4, 0, 1) - 0.05 * np.abs(d))[:, None]
            cell = lambda q, p: np.abs(q / p - np.floor(q / p) - 0.5) * p
            for e in (0.012, half - 0.009):
                col[np.hypot(v - e, cell(s, 0.025)) < 0.0030] *= 0.62
            col[(v > half - 0.002) & (np.mod(s, 0.030) < 0.0025)] *= 0.35
        elif name.startswith("GearWhite"):
            gear_marks(name, col, aux, s, y, h)
        return col, aux
    if name == "CockpitHood":                                         # palpebra nera opaca
        return flat(BLACK, 0.92)
    if name in ("CargoRing", "CargoDoor_rod"):
        return flat(METAL * 0.8, 0.40, 1.0)
    if name in ("CargoRails", "CargoDoor_racks", "CargoHandle"):
        return flat(np.array((0.060, 0.062, 0.060)), 0.60)
    if name.startswith("GearGrey"):                                   # fascette e corpo valvola [foto 57, 58]
        return flat(np.array((0.24, 0.25, 0.25)), 0.45, 0.3)
    if name.startswith("GearCloth"):                                  # telo sulla parete dietro del vano [foto 30, 36]
        return flat(np.array((0.105, 0.088, 0.066)), 0.95)
    if name.startswith("GearDark_brake"):                             # dischi del freno, acciaio brunito [foto 14, 21, 64]
        return flat(np.array((0.130, 0.080, 0.050)), 0.60, 0.5)
    if name.startswith("GearBay"):                                    # vani del carrello: bianco crema, sporco in basso [foto 22-37; tinta letta a occhio]
        flat((0.78, 0.75, 0.66), 0.70)
        d = np.sin(s * 19 + h * 13) * np.sin(y * 29 + h * 17) + 0.5 * np.sin(s * 53 + y * 41 + h * 47)
        low = np.clip(1 - (h - (1.50 + 0.155 * (s - 5.35) if s.mean() > 3 else 0.88)) / 0.30, 0, 1)
        col[:] *= (0.95 + 0.02 * d - 0.22 * low * (0.8 + 0.2 * d))[:, None]
        if s.mean() > 3 and nrm[2] < -0.9 and "_fit" not in name:     # chiodi del cielo
            cell = lambda q, p: np.abs(q / p - np.floor(q / p) - 0.5) * p
            r = np.minimum(np.hypot(cell(y, 0.025), np.abs(cell(s - 5.36 + 0.175, 0.35))), np.hypot(cell(s, 0.025), np.abs(np.abs(np.abs(y) - 2.2) - 0.21)))
            col[r < 0.0032] *= 0.6
        return col, aux
    if name in ("CargoBay", "CargoDoor_in"):                          # interno dei vani: tinta STIMATA
        return flat((0.42, 0.44, 0.42), 0.75)
    if name.startswith("GearDark"):
        return flat(BLACK * 1.3, 0.60)
    if name == "Pitot":                                               # sola punta: metallo scurito dal calore del riscaldatore [tinta STIMA]
        return flat(METAL * 0.45, 0.40, 1.0)
    if name.startswith("GearChrome") or name == "CockpitMirror_glass" or name.endswith("_oat"):
        return flat(METAL, 0.08 if name == "CockpitMirror_glass" else 0.35, 1.0)
    if name.startswith("Gun_"):
        return flat(BLACK, 0.50, 1.0)
    if name.endswith("_well"):                                        # pozzetti dei diruttori
        return flat(BLACK * 0.45, 0.90)
    if name.startswith("CaseHole"):                                   # uscite dei bossoli
        return flat(BLACK * 0.4, 0.9)
    if name.endswith("_screws") and name.startswith(("Dorsal", "Root")):
        return flat(METAL * 0.55, 0.45, 0.8)
    if name.endswith(("_rack", "Pylon_C_struts")):                    # ganci e controventi dei piloni
        return flat(np.array((0.13, 0.13, 0.125)), 0.55, 0.4)
    if name == "Nose_lamp_ring":                                      # metallo scuro e sporco, viti piu' chiare [foto 155477]
        d = np.sin(s * 310 + y * 190) * np.sin(h * 270 - y * 150)
        flat(np.array((0.150, 0.150, 0.145)), 0.55, 0.5)
        col[:] *= (1 + 0.14 * d)[:, None]
        return col, aux
    if name == "Nose_lamp_screws":
        return flat(METAL * 0.95, 0.40, 0.7)
    if name.startswith(("Nose_form_frame", "AoA_base", "CockpitMirror", "CanopyFrame_handhold", "CanopyFrame_shelf")):
        return flat(BLACK * 0.75, 0.70)
    if name.startswith("CanopyFrame_ventin"):
        return flat(np.array((0.015, 0.015, 0.015)), 0.9)
    if name.startswith("CanopyFrame_vent"):                           # alluminio satinato
        return flat(METAL * 0.85, 0.45, 0.8)
    if name.startswith("CanopyFrame_duct"):
        d = np.sin(s * 61 + h * 47)
        flat(np.array((0.74, 0.73, 0.68)), 0.65)
        col[:] *= (0.97 + 0.03 * d)[:, None]
        return col, aux
    if name.startswith("APR39"):                                      # spirale nera su anello nero, viti chiare
        flat(BLACK * 0.75, 0.55)
        put_heads(name, pos, col, aux, cfg)
        return col, aux
    if name.startswith("Turret_window"):                              # finestre del sensore: vetro scuro, opaco per DCS
        return flat(np.array((0.020, 0.030, 0.035)), 0.05, 0.6)
    if name.startswith(("Turret_ball", "Turret_bezel", "Turret_collar")):                      # nero opaco [foto]
        return flat(np.array((0.040, 0.041, 0.044)), 0.62)
    if name.startswith(("Wiper", "Static", "HF_", "Antenna_whip", "Antenna_fin")):
        return flat(BLACK, 0.55)
    if name.startswith("FinApr_disc"):                                # AN/APR-39: disco chiaro [foto 90, 155470; tinta STIMA]
        return flat(np.array((0.52, 0.53, 0.51)), 0.60)
    if name == "AoA_probe":
        return flat(METAL * 0.8, 0.35, 1.0)
    if name.startswith("Dispenser_plate"):                            # ALE-39: piastra, viti, capsule grigie e brune [tinte STIMA]
        return flat(np.array((0.115, 0.120, 0.115)), 0.55, 0.3)
    if name.startswith("Dispenser_screws"):
        return flat(METAL * 0.55, 0.45, 0.8)
    if name.startswith("Dispenser_cap"):
        return flat(np.array((0.36, 0.37, 0.36) if "grey" in name else (0.25, 0.16, 0.09)), 0.65)
    if name.startswith("Intake") and name.endswith("_oil"):           # radiatore dell'olio sotto il portello: nero con la rete [foto 18]
        flat(np.array((0.020, 0.020, 0.022)), 0.8)
        net = lambda c: np.clip(1.5 - np.abs((c / 0.0125 + 0.5) % 1.0 - 0.5) * 0.0125 / 0.0013, 0, 1)
        k = np.maximum(net(s), net(y))
        col[:] = col * (1 - k)[:, None] + np.array((0.30, 0.30, 0.29)) * k[:, None]
        return col, aux
    if name.startswith("Intake"):
        return flat(np.array((0.015, 0.015, 0.015)), 0.9)
    if name.startswith("ExhaustIn"):                                  # interno del tubo: fuliggine
        return flat(np.array((0.022, 0.020, 0.019)), 0.95)
    if name.startswith("Exhaust"):                                    # soppressore: lamiera liscia, sopra la saldatura piu' grigia, chiazze di ruggine irregolari in basso e verso l'uscita, fascia chiodata piu' scura [foto 39 e 78; tinte e posto STIMA]
        flat(EXHAUST, 0.45, 0.7)
        dy = np.abs(y) - cfg["BOOM_Y"]
        z = h - 1.96
        d = 2 * blotch(s, y, h, 0.16) - 1                             # velature larghe e leggere
        fine = 2 * blotch(s, y, h, 0.022, 3.0) - 1
        run = blotch(s, y * 0.25, h * 0.25, 0.020, 7.0)               # colature corte: chiazze strette allungate in verticale
        upper = np.clip((z - 0.022) / 0.006, 0, 1)
        k = np.clip(0.10 + 0.30 * (blotch(s, y, h, 0.09, 5.0) - 0.45), 0, 0.25)
        low = np.clip((-0.01 - z) / 0.10, 0, 1) * np.clip(0.35 + (s - 5.05) / 0.45, 0.35, 1)
        rust = np.clip((blotch(s, y, h, 0.026, 11.0) * 0.5 + run * 0.5 - 0.50) / 0.16, 0, 1) * low * 0.48
        col[:] = EXHAUST * (1 + 0.05 * d + 0.03 * fine - 0.10 * upper)[:, None]
        col[:] = col * (1 - k)[:, None] + np.array((0.39, 0.33, 0.27)) * k[:, None]
        col[:] = col * (1 - rust)[:, None] + np.array((0.40, 0.22, 0.13)) * rust[:, None]
        aux[:, 0] = 0.45 + 0.05 * d + 0.15 * rust
        aux[:, 1] = 0.7 - 0.5 * rust
        rim = 5.60 - 0.08 * (dy - 0.405) / 0.333                      # orlo posteriore, obliquo
        band = (s > rim - 0.029) & (dy > 0.38)
        col[band] *= 0.80
        a = np.arctan2(z, dy - 0.58) * 0.125                          # chiodi della fascia, ogni 3 cm
        rv = np.clip(1.5 - np.hypot(s - rim + 0.014, np.abs(a / 0.030 - np.floor(a / 0.030) - 0.5) * 0.030) / 0.0035, 0, 1) * band
        seam = np.clip(1.5 - np.abs(z - 0.022) / 0.0028, 0, 1) * (dy > 0.60)
        col[:] = col * (1 + 0.28 * seam - 0.15 * rv)[:, None]
        root = np.clip((0.47 - dy) / 0.05, 0, 1) * (s < 5.25)         # condotto che esce dalla trave: brunito
        col[:] = col * (1 - 0.55 * root)[:, None]
        aux[:, 2] = 0.5 * seam
        aux[:, 3] = rv
        return np.clip(col, 0, 1), aux
    if name.startswith("Pilot_"):
        if "_helmet" in name:
            return flat(np.array((0.78, 0.78, 0.74)), 0.35)
        if "_visor" in name:
            return flat(np.array((0.02, 0.02, 0.025)), 0.10)
        if "_vest" in name:
            return flat(np.array((0.16, 0.17, 0.12)), 0.9)
        if "_boot" in name:
            return flat(BLACK, 0.7)
        if "_glove" in name:
            return flat(np.array((0.30, 0.32, 0.22)), 0.8)
        return flat(np.array((0.24, 0.26, 0.17)), 0.85)                # tuta di volo verde salvia
    if name.startswith("Cp_"):
        kind = name.split("_")[1]
        if kind == "tub":
            flat(INT_GRAY, 0.75)
            if nrm[2] > 0.5:
                col[:] = INT_GRAY * 0.6
            return col, aux
        if kind == "seatframe":
            return flat(INT_GRAY * 1.25, 0.6, 0.3)
        if kind == "cushion":
            return flat(SEAT, 0.9)
        if kind == "strap":
            return flat(np.array((0.42, 0.42, 0.36)), 0.9)
        if kind == "handle":
            flat(YELLOW, 0.6)
            col[np.mod(y * 45.0, 2.0) < 1.0] = BLACK
            return col, aux
        if kind in ("stick", "sight", "shroud"):
            return flat(BLACK, 0.7)
        if kind in ("lever", "pedal"):
            return flat(METAL * 0.7, 0.45, 1.0)
        if kind == "console":
            flat(INT_GRAY, 0.75)
            if nrm[2] > 0.5:
                col[:] = BLACK
                sw = (np.mod(s * 100.0, 6.0) < 1.4) & (np.mod(np.abs(y) * 100.0 + 1.0, 4.0) < 1.4)
                col[sw] = (0.45, 0.45, 0.42)
            return col, aux
        if kind == "panel":
            flat(BLACK, 0.65)
            if nrm[0] < -0.5:                                          # faccia verso il pilota
                hc = 1.76 if s.mean() < 2.2 else 1.93
                for row, dh in enumerate((0.105, -0.075)):
                    for k, yc in enumerate((-0.23, -0.115, 0.0, 0.115, 0.23)):
                        d = np.hypot(y - yc, h - hc - dh)
                        r = 0.046
                        col[d < r] = (0.30, 0.30, 0.30)
                        face = d < r * 0.82
                        col[face] = (0.012, 0.012, 0.012)
                        if row == 0 and k == 2:                        # orizzonte artificiale
                            col[face & (h > hc + dh)] = (0.10, 0.30, 0.62)
                            col[face & (h <= hc + dh)] = (0.28, 0.17, 0.08)
                            col[face & (np.abs(h - hc - dh) < 0.003)] = (0.85, 0.85, 0.85)
                        else:
                            ang = 0.9 + 1.7 * k + 2.3 * row
                            u = (y - yc) * np.cos(ang) + (h - hc - dh) * np.sin(ang)
                            v = -(y - yc) * np.sin(ang) + (h - hc - dh) * np.cos(ang)
                            col[face & (np.abs(v) < 0.0035) & (u > 0)] = (0.85, 0.85, 0.82)
                            ring = face & (d > r * 0.66) & (np.mod(np.arctan2(h - hc - dh, y - yc), 0.5236) < 0.12)
                            col[ring] = (0.75, 0.75, 0.72)
            return col, aux
        return flat(INT_GRAY, 0.75)
    if name.startswith(("Prop", "Spinner")):
        flat(BLACK, 0.45)
        r = np.sqrt((np.abs(y) - cfg["BOOM_Y"]) ** 2 + (h - cfg["PROP_H"]) ** 2)
        if VARIANT == "A":
            col[r > cfg["PROP_R"] - 0.12] = YELLOW
        else:                                                         # bianco, rosso, bianco: foto dell'OV-10D su CV-60 e 155493
            from exterior_parts import BANDS
            step = lambda q: np.clip((r - cfg["PROP_R"] + q) / 0.003 + 0.5, 0, 1)[:, None]                # bordi sfumati su 3 mm: a soglia secca venivano seghettati
            for q, c in zip(BANDS, ((0.82, 0.82, 0.80), (0.66, 0.13, 0.08), (0.82, 0.82, 0.80))):
                col[:] = col * (1 - step(q)) + np.array(c) * step(q)
        if name.startswith("Spinner"):                                # linea del disco, fori attorno ai codoli, orlo chiaro, vite in punta [foto 17, 43, 45, 89; orlo: AN1236004]
            line = np.clip(1.5 - np.abs(s - 3.86) / 0.0022, 0, 1)
            col *= (1 - 0.75 * line)[:, None]
            aux[:, 2] = line
            for k in range(3):
                a = np.pi / 2 + 2 * np.pi * k / 3
                yy, hh = np.abs(y) - cfg["BOOM_Y"], h - cfg["PROP_H"]
                yy = yy * np.sign(y)
                rad, tan = yy * np.cos(a) + hh * np.sin(a), -yy * np.sin(a) + hh * np.cos(a)
                hole = (np.hypot((s - cfg["PROP_S"]) / 0.065, tan / 0.055) < 1) & (rad > 0.12)
                col[hole], aux[hole, 0] = (0.012, 0.012, 0.012), 0.9
            edge = s > 3.949
            col[edge] = (0.45, 0.45, 0.43)
            tip = (s < 3.4635) & (r < 0.0155)
            col[tip], aux[tip, 0], aux[tip, 1] = METAL, 0.35, 1.0
        else:                                                         # decalcomania ovale rossa a meta' pala, faccia davanti [AN1236004]
            yy, hh = (np.abs(y) - cfg["BOOM_Y"]) * np.sign(y), h - cfg["PROP_H"]
            a = np.pi / 2 + 2 * np.pi * (int(name[-1]) - 1) / 3
            rad, tan = yy * np.cos(a) + hh * np.sin(a), -yy * np.sin(a) + hh * np.cos(a)
            if nrm[0] > 0.3:
                col[np.hypot((rad - 0.70) / 0.035, (tan + np.sign(y) * 0.018) / 0.018) < 1] = (0.55, 0.06, 0.05)
        return col, aux

    if VARIANT != "A":
        return shade_d(name, s, y, h, nrm, col, aux, cfg)
    col[:] = GRAY
    if name.startswith(WING) and nrm[2] > 0.15:
        col[:] = WHITE
    if name.startswith(("CanopyFrame", "CanopyDoor")):
        return col, aux
    if name == "Fuselage":
        if nrm[2] > 0.15:
            anti = (s > 0.06) & (s < 0.92) & (np.abs(y) < 0.10 + 0.17 * np.clip(s / 0.92, 0, 1)) & (h > 1.40)
            col[anti] = BLACK                                         # pannello antiriflesso
            aux[anti, 0] = 0.90
        band = (np.abs(s - cfg["PROP_S"]) < 0.06) & (h < 1.90) & (h > 0.95)
        if abs(nrm[1]) > 0.5:
            col[band] = RED                                           # banda di pericolo eliche

    if name.startswith("Sponson"):                                    # interno degli incavi delle mitragliatrici
        for gy, gh in cfg["GUNS"]:
            pit = (np.hypot(np.abs(y) - gy, h - gh) < 0.0465) & (s < 4.46)
            col[pit] = np.array(BLACK) * 1.6
            aux[pit, 0] = 0.9
    marked = np.zeros(n, dtype=bool)
    if name.startswith("Boom"):
        side = 1.0 if y.mean() > 0 else -1.0
        if nrm[2] < -0.5:                                             # vano del carrello principale
            bay = (s > 5.24) & (s < 6.73) & (np.abs(np.abs(y) - cfg["BOOM_Y"]) < 0.205)
            col[bay] = BAY
            aux[bay, 0] = 0.9
            marked |= bay
        if nrm[1] * side > 0.5:                                       # coccarda e scritta sul fianco esterno della trave
            marked |= star_and_bar(col, s - 8.75, h - 2.345, 0.15)
            marked |= stencil(col, side * (s - 7.35), h - 2.26, "U.S. AIR FORCE" if VARIANT == "A" else "MARINES", 0.15, BLACK)
    if name.startswith("Fin_"):
        side = 1.0 if y.mean() > 0 else -1.0
        if nrm[1] * side > 0.5:                                       # matricola sulla deriva
            marked |= stencil(col, side * (s - 10.56), h - 3.62, "14604" if VARIANT == "A" else "OV-10D", 0.17 if VARIANT == "A" else 0.13, BLACK)
            marked |= stencil(col, side * (s - 10.56), h - 3.86, "AF 67" if VARIANT == "A" else "NAVY", 0.09, BLACK)
    if name.startswith(("Fin_", "Rudder_")):                          # fessura attorno al timone
        import empennage
        col[empennage.dark(name, s, y, h, nrm)] *= 0.35
    if name == "Fuselage" and nrm[2] < -0.5:                          # vano del carrello anteriore
        bay = (s > 0.42) & (s < 1.80) & (np.abs(y) < 0.175)
        col[bay] = BAY
        aux[bay, 0] = 0.9
        marked |= bay
    if name == "Fuselage":                                            # contorno del portellone di coda
        door = np.abs(s - 6.62) < 0.007
        col[door] *= 0.45
    if name == "Wing":
        s_c = cfg["WING_LE_S"] + 0.92
        if nrm[2] > 0.5:                                              # sopra l'ala sinistra
            marked |= star_and_bar(col, y - 4.35, -(s - s_c), 0.40)
        elif nrm[2] < -0.5:                                           # sotto l'ala destra
            marked |= star_and_bar(col, -(y + 4.35), -(s - s_c), 0.40)

    # linee dei pannelli
    ln = lines(s - 0.30, 0.62, 0.009)
    if name == "Fuselage" and VARIANT != "A":                         # sul muso le giunzioni vere [fianco fig. 1-6]
        real = np.clip(1.5 - np.minimum(np.abs(s - 0.178), np.abs(s - 0.955)) / 0.0045, 0.0, 1.0)
        ln = np.where(s < 1.25, real, ln)
    if abs(nrm[2]) > 0.6:
        ln = np.maximum(ln, lines(y, 0.50, 0.009))
    elif not name.startswith(WING):
        ln = np.maximum(ln, lines(h, 0.36, 0.009))
    ln = np.where(marked, ln * 0.35, ln)                              # piu' leggere sopra le insegne
    col *= (1.0 - 0.42 * ln)[:, None]
    aux[:, 2] = ln

    # sporco a bassa frequenza
    dirt = (np.sin(s * 3.1 + y * 1.7) * np.sin(h * 4.3 + s * 0.9) + np.sin(s * 11.0 + h * 7.0 + y * 5.0) * 0.5)
    col *= (0.955 + 0.03 * dirt)[:, None]
    aux[:, 0] = np.clip(aux[:, 0] + 0.05 * dirt, 0, 1)
    return np.clip(col, 0, 1), aux


def put_heads(name, pos, col, aux, cfg, on=None):
    """teste di rivetti e viti nei punti lasciati da canopy.heads (proprieta' "Teste": s, y, h, raggio). Oltre 3.5 mm di raggio la testa e' metallo chiaro"""
    o = bpy.data.objects.get(name)
    T = np.array(o.get("Teste", []) if o else []).reshape(-1, 4)
    if not len(T):
        return
    q = np.stack([cfg["ORIGIN_S"] - T[:, 0], T[:, 1], T[:, 2] - cfg["ORIGIN_H"]], 1)
    lo, hi = pos.min(0) - .01, pos.max(0) + .01
    near = ((q > lo) & (q < hi)).all(1)
    if not near.any():
        return
    q, r = q[near], T[near, 3]
    d = np.linalg.norm(pos[:, None] - q[None], axis=2)
    k = np.clip((r - d) / 0.0012 + 0.5, 0, 1)
    k = np.where(on[:, None], k, 0) if on is not None else k
    big = np.max(np.where(r > .0035, k, 0), axis=1)[:, None]
    col[:] = col * (1 - 0.10 * k.max(1))[:, None]
    col[:] = col * (1 - big) + np.array((0.50, 0.50, 0.47)) * big
    aux[:, 3] = np.maximum(aux[:, 3], k.max(1))


def shade_d(name, s, y, h, nrm, col, aux, cfg):
    """livrea dell'OV-10D: colori, scritte e usura in livery.py; qui vani, fessure e incavi"""
    import livery as lv
    import fuselage
    pos = np.stack([cfg["ORIGIN_S"] - s, y, h - cfg["ORIGIN_H"]], 1)
    col[:] = lv.camo(name, s, y, h)
    aux[:, 0] = 0.72
    if name.startswith(("CanopyFrame", "CanopyDoor")):                # in tinta come la fusoliera accanto; nere le facce interne, i fianchi e la guarnizione lungo i vetri
        aft = name.startswith(("CanopyFrame_aft", "CanopyFrame_sill"))              # [foto 155477, CV-60, 155470]
        c = np.stack([np.where(s < 1.60, 5.0 - 2.1, pos[:, 0]), np.zeros(len(s)), np.where(s < 1.60, 1.45, np.interp(s, (1.65, 2.755, 4.6), (1.95, 2.03, 2.15))) - 1.9], 1)
        o = pos - c
        if name == "CanopyFrame_base":
            o = np.stack([np.zeros(len(s)), y * 1.6, np.full(len(s), .6)], 1)
        elif name.startswith("CanopyFrame_wsh"):
            o = np.tile((.55, .25 if y.mean() > 0 else -.25, .8), (len(s), 1))
        out = (o @ nrm) / np.maximum(np.linalg.norm(o, axis=1), 1e-6)
        inner = out < (0.0 if aft or name.endswith("_handhold_R") else 0.62)
        if aft:                                                       # il piano d'appoggio dei vetri, dentro, resta nero: solo il fianco e la carenatura dietro
            inner |= (s < 3.93) & (abs(nrm[1]) < 0.5) & (h < 2.2)
        if name == "CanopyFrame_stop":
            inner[:] = True
        rough = aux[:, 0]
        if aft and abs(nrm[1]) > 0.3:
            lv.side_marks(col, 1 if nrm[1] > 0 else -1, s, h)
        lv.weather(name, col, rough, s, y, h, cfg)
        col[inner], rough[inner] = lv.DARK * 0.75, 0.80
        if not inner.all():
            put_heads(name, pos, col, aux, cfg, ~inner)
        return np.clip(col, 0, 1), aux
    ln = lv.joints(name, s, y, h, nrm)
    rv = lv.rivets(name, s, y, h, nrm)
    rough = aux[:, 0]
    lv.weather(name, col, rough, s, y, h, cfg)
    if name == "RamInlet":                                            # sta sull'antiriflesso
        col[:] = lv.DARK
    if name == "Fuselage" and nrm[2] > 0.15:                          # antiriflesso davanti al parabrezza
        anti = (s > 0.42) & (s < 0.98) & (np.abs(y) < 0.10 + 0.17 * np.clip(s / 0.92, 0, 1)) & (h > 1.40)
        anti |= (s > 0.86) & (s < 1.60) & (np.abs(y) < np.interp(s, (0.86, 1.03, 1.22, 1.43), (0.150, 0.225, 0.325, 0.375)))      # e tutto cio' che sta sotto il vetro
        col[anti] = lv.DARK
    lv.markings(name, col, s, y, h, nrm)
    import empennage
    dark = empennage.dark(name, s, y, h, nrm)                         # fessura attorno al timone e feritoie delle cerniere
    col[dark] *= 0.35
    rough[dark] = 0.95
    dark[:] = False
    if name.startswith("Spoiler") and abs(nrm[0]) < 0.5:              # costa delle piastre: a riposo e' cio' che si vede nella feritoia, e nelle foto e' nera
        dark[:] = True
    if name.startswith("Flap"):
        col[slit(s, h)] = (0.045, 0.047, 0.043)
        if nrm[2] < 0.3:                                              # tacche delle cerniere
            for q in lv.NOTCH:
                dark |= (np.abs(np.abs(y) - q) < 0.020) & (s > 5.998) & (s < 6.028)
    if name.startswith("WingPylon") and abs(nrm[1]) > 0.5 and not name.endswith("_fit"):
        dark |= np.hypot(s - lv.PYLON_HOLE[0], h - lv.PYLON_HOLE[1]) < lv.PYLON_HOLE[2]
    if name.endswith("_fit"):                                         # foro del tubo di sfiato
        import exterior_parts as xp
        dark |= (np.hypot(np.abs(y) - xp.WS166, h - xp.VENT[1]) < 0.0101) & (s < xp.VENT[0] + 0.035)
    col[dark] *= 0.22
    if name == "Wing":
        inner = cove(s, y, h)
        col[inner] = np.array((0.052, 0.054, 0.048)) * (0.9 + 0.1 * np.sin(y[inner] * 40))[:, None]            # fondo dei vani: nelle foto le fessure sono nere [tinta STIMA]
        rough[inner], ln = 0.8, np.where(inner, 0, ln)
        rv = np.where(inner, 0, rv)
    col *= (1.0 - 0.30 * ln - (0.24 if name.startswith(("Fin_", "Rudder_", "Elevator")) else 0.10) * rv)[:, None]      # in coda le file sono di teste sporgenti e si leggono da lontano [foto 72, 96]
    bay = np.zeros(len(s), dtype=bool)
    if name.startswith("Sponson"):                                    # interno degli incavi delle mitragliatrici
        for gy, gh in cfg["GUNS"]:
            bay |= (np.abs(np.abs(y) - gy) < fuselage.SLOT_W + .001) & (s < fuselage.slot_end(gy) + .001) & (h > gh - fuselage.SLOT_LOW - .0015)
        if y.mean() < 0:                                              # feritoia dei bossoli, solo a destra; il montante resta in tinta
            a, b, c, e = fuselage.CASE_R
            bay |= (s > a - .001) & (s < b + .001) & (h > c - .001) & (h < e + .001) & (np.abs(y) > .960) & (np.abs(s - (a + b) / 2) > .0065)
    col[bay] = BAY
    aux[bay, 0] = 0.9
    aux[:, 0] = np.clip(rough, 0.3, 0.95)
    aux[:, 2] = np.where(bay, 0, ln * 0.7)
    aux[:, 3] = np.where(bay | (ln > 0.5), 0, rv)
    if name.startswith("Nose_scoop"):
        put_heads(name, pos, col, aux, cfg)
    return np.clip(col, 0, 1), aux


SUB = np.array(((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)))     # quattro campioni per texel: bordi di scritte, macchie e giunti senza scalini


def paint(objs, cfg, size=SIZE):
    img = np.zeros((size, size, 3), dtype=np.float32)
    aux = np.zeros((size, size, 4), dtype=np.float32)
    done = np.zeros((size, size), dtype=bool)
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        M = np.array(rest_world(o))
        co = np.array([v.co[:] for v in me.vertices])
        co = co @ M[:3, :3].T + M[:3, 3]
        uv = np.array([d.uv[:] for d in me.uv_layers.active.data]) * size
        for tri in me.loop_triangles:
            p = co[list(tri.vertices)]
            t = uv[list(tri.loops)]
            nrm = M[:3, :3] @ np.array(tri.normal[:])
            x0 = max(int(np.floor(t[:, 0].min())) - 1, 0); x1 = min(int(np.ceil(t[:, 0].max())) + 1, size - 1)
            y0 = max(int(np.floor(t[:, 1].min())) - 1, 0); y1 = min(int(np.ceil(t[:, 1].max())) + 1, size - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
            if abs(d) < 1e-9:
                continue
            g0 = np.array((t[1, 1] - t[2, 1], t[2, 0] - t[1, 0])) / d    # derivate dei pesi per texel
            g1 = np.array((t[2, 1] - t[0, 1], t[0, 0] - t[2, 0])) / d
            w0 = g0[0] * (gx - t[2, 0]) + g0[1] * (gy - t[2, 1])
            w1 = g1[0] * (gx - t[2, 0]) + g1[1] * (gy - t[2, 1])
            w2 = 1 - w0 - w1
            eps = -0.75 / max(np.sqrt(abs(d)), 1.0)                   # allarga di ~1 texel
            mask = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
            if not mask.any():
                continue
            pos = w0[mask][:, None] * p[0] + w1[mask][:, None] * p[1] + w2[mask][:, None] * p[2]
            step = SUB @ (g0[:, None] * (p[0] - p[2]) + g1[:, None] * (p[1] - p[2]))
            rgb, ax = shade(o.name, (pos[None] + step[:, None]).reshape(-1, 3), nrm, cfg)
            ys, xs = np.nonzero(mask)
            img[ys + y0, xs + x0] = rgb.reshape(4, -1, 3).mean(0)
            aux[ys + y0, xs + x0] = ax.reshape(4, -1, 4).mean(0)
            done[ys + y0, xs + x0] = True

    covered = float(done.mean())
    # riempie i bordi delle isole per evitare giunture
    for _ in range(8):
        empty = ~done
        if not empty.any():
            break
        acc_i = np.zeros_like(img); acc_a = np.zeros_like(aux); cnt = np.zeros((size, size), dtype=np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(done, (dy, dx), axis=(0, 1)).astype(np.float32)
            acc_i += np.roll(img, (dy, dx), axis=(0, 1)) * m[:, :, None]
            acc_a += np.roll(aux, (dy, dx), axis=(0, 1)) * m[:, :, None]
            cnt += m
        fill = empty & (cnt > 0)
        img[fill] = acc_i[fill] / cnt[fill][:, None]
        aux[fill] = acc_a[fill] / cnt[fill][:, None]
        done = done | fill
    img[~done] = GRAY
    aux[~done] = (0.55, 0.0, 0.0, 0.0)
    return img, aux, covered


def save_image(name, rgb, out_dir, non_color=False, alpha=None):
    size = rgb.shape[0]
    rgba = np.ones((size, rgb.shape[1], 4), dtype=np.float32)
    rgba[:, :, :3] = rgb
    if alpha is not None:
        rgba[:, :, 3] = alpha
    img = bpy.data.images.new(name, rgb.shape[1], size, alpha=alpha is not None)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(out_dir, name + ".png")
    img.file_format = 'PNG'
    img.save()
    img.use_fake_user = True
    return img


def glass_textures(out_dir):
    """vetro del tettuccio: filtro di colore, velo di sporco (alfa bassa) e rugosita'"""
    one = np.ones((16, 16, 3), dtype=np.float32)
    save_image("ov10d_open_glass_filter", one * (0.80, 0.90, 0.88), out_dir)
    save_image("ov10d_open_glass_dirt", one * (0.55, 0.57, 0.55), out_dir, alpha=0.04)
    save_image("ov10d_open_glass_roughmet", one * (1.00, 0.04, 0.00), out_dir, non_color=True)


def surface_maps(tag, aux, out_dir):
    """RoughMet e normali. Convenzione DirectX: verde verso il basso dell'immagine, misurata sulle normali dei moduli ED (derivate incrociate concordi)"""
    line, rivet = aux[:, :, 2], aux[:, :, 3]
    save_image(f"ov10d_open{tag}_roughmet", np.stack([1.0 - 0.25 * line - 0.10 * rivet, aux[:, :, 0], aux[:, :, 1]], axis=2), out_dir, non_color=True)
    deep = 1.6 * line + 0.40 * rivet                                  # linee dei pannelli e teste delle viti incise. La riga 0 e' v = 0.
    du = (np.roll(deep, -1, axis=1) - np.roll(deep, 1, axis=1)) * 0.5
    dv = (np.roll(deep, -1, axis=0) - np.roll(deep, 1, axis=0)) * 0.5
    inv = 1.0 / np.sqrt(du * du + dv * dv + 1.0)
    save_image(f"ov10d_open{tag}_normal", np.stack([du * inv, -dv * inv, inv], axis=2) * 0.5 + 0.5, out_dir, non_color=True)


def draft(group, cfg, mat_name):
    """prova senza pittura (build_exterior.py -- --solo-geometria): UV vere, colori di shade() in un attributo per angolo di faccia, nessun PNG scritto"""
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Bozza"
    nt.links.new(at.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55
    for o in group:
        me = o.data
        M = np.array(rest_world(o))
        co = np.array([v.co[:] for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
        lay = me.color_attributes.new("Bozza", 'FLOAT_COLOR', 'CORNER')
        rgba = np.ones((len(me.loops), 4), np.float32)
        for p in me.polygons:
            c = co[list(p.vertices)]
            rgba[list(p.loop_indices), :3] = shade(o.name, c * .98 + c.mean(0) * .02, M[:3, :3] @ np.array(p.normal[:]), cfg)[0]
        lay.data.foreach_set("color", (np.where(rgba <= .04045, rgba / 12.92, ((rgba + .055) / 1.055) ** 2.4)).ravel())        # shade() e' in sRGB come i PNG
        me.materials.clear()
        me.materials.append(mat)


def apply(cfg, out_dir, size=SIZE, paint_it=True):
    """out_dir: cartella dei PNG sorgenti; nella mod vanno i DDS di tools/make_dds.py. paint_it=False: draft()"""
    os.makedirs(out_dir, exist_ok=True)
    own = ("OV10_Lamps", "OV10_PropBlur")                             # luci e disco dell'elica: texture e UV proprie (exterior_parts.py)
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and not is_glass(o) and not (o.data.materials and o.data.materials[0].name in own)]
    glass = [o for o in bpy.data.objects if o.type == 'MESH' and is_glass(o)]
    if glass:
        make_uvs(glass)
        if paint_it:
            glass_textures(out_dir)
    for k, (tag, mat_name) in enumerate(ATLAS):
        group = [o for o in objs if atlas_of(o.name) == k]
        make_uvs(group, True)
        if not paint_it:
            draft(group, cfg, mat_name)
            continue
        rgb, aux, covered = paint(group, cfg, size)
        image = save_image(f"ov10d_open{tag}_diff", rgb, out_dir)
        surface_maps(tag, aux, out_dir)
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-400, 300)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.55
        bsdf.inputs["Metallic"].default_value = 0.05
        for o in group:
            o.data.materials.clear()
            o.data.materials.append(mat)
        big = max(group, key=lambda o: sum(p.area for p in o.data.polygons))
        print("TEXTURE %s %dx%d, %d oggetti, atlante usato al %.0f%%, %s %.0f texel al metro" % (mat_name, size, size, len(group), covered * 100, big.name, density(big, size)))
