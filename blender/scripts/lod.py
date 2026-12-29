"""
Livelli di dettaglio dell'esterno: semplifica la scena aperta prima dell'esportazione (export_edm.py, che poi non salva il .blend).

  0  0-100 m       tutto
  1  100-300 m     senza comandi, viti, filo HF, scaricatori; figure e sedili leggeri
  2  300-1000 m    senza interni e sedili; ultimo con la vampa dei cannoni
  3  1000-5000 m   sagoma, carrello, dischi delle eliche, luci; superfici mobili ferme
  4  5000-50000 m  sola sagoma, gambe e ruote, dischi, luci

Ogni livello tiene gli stessi numeri di argomento per cio' che resta; gli atlanti sono quelli del livello 0. I connettori restano in tutti.
Triangoli per livello STIMA: nessun manuale da' un bilancio. Distanze: come i .lods dei moduli ufficiali (Yak-52, F-5E, Mosquito).
"""
import bpy, bmesh
from mathutils import Vector

DIST = (100.0, 300.0, 1000.0, 5000.0, 50000.0)
# (inizio del nome, triangoli) in ordine: vale la prima riga che corrisponde; 0 = tolto; frazione < 1 = quota dei triangoli presenti
SMALL = ("AileronVG_", "AileronHorn_", "AileronRod_", "WingFit_", "CockpitControls", "HF_", "Static_", "Wiper_", "Dispenser_screws", "Gun_L_1_bore", "Gun_L_2_bore", "Gun_R_1_bore", "Gun_R_2_bore", "CanopyDoor_R_front_rod", "CanopyDoor_L_front_rod",
         "CanopyFrame_handhold", "RamInlet", "Intake_ram", "Antenna_fin", "GearDark_nose_lamp", "Turret_bezel", "AoA_base",
         "CanopyFrame_vent", "CanopyFrame_duct", "CanopyFrame_shelf", "CockpitMirror", "CanopyDoor_L_front_oat", "Nose_lamp_screws", "Nose_form_frame", "Belly_ladder",
         "Dorsal_screws", "Dorsal_filler_screws", "Root_screws", "Hinge_message", "CargoDoor_panel", "CargoDoor_boss",
         "GearDark_bay", "GearGrey_post", "GearWhite_pipe", "GearDark_nose_brace", "GearWhite_doorfit", "GearWhite_nose_doorfit")
RULES = {
    1: [(("Flash_",), 1.0), (SMALL, 0), (("CanopyBreak_front_dust", "CanopyBreak_rear_dust"), 0), (("CanopyBreak", "SeatRail"), 1.0), (("AileronTab_", "WingTipBase_"), 1.0), (("AileronBalance_",), 0.45), (("CargoDoor_racks", "CargoDoor_rod", "CargoDoor_pins", "CargoRing"), 0.3), (("CargoBay", "CargoDoor_in"), 0.5), (("CargoDoor",), 0.8), (("Shoulder", "RootFairing", "Dorsal_hump"), 0.7), (("Pilot_",), 4000), (("Seat_",), 2000), (("Fuselage",), 4200), (("Boom_",), 2700), (("Wing",), 0.62), (("Canopy",), 0.40), (("Sponson",), 900),
        (("MainWheel", "NoseWheel"), 480), (("Dispenser_cap",), 1.0), (("Dispenser_plate",), 0.7), (("Fin", "Rudder", "Stabilizer", "Elevator", "Flap", "Aileron", "Spoiler", "NoseDoor"), 0.7), (("MainDoor",), 0.35), (("GearDoor_L_strip", "GearDoor_R_strip"), 1.0),
        (("Prop_",), 0.4), (("PropBlur",), 1.0), (("Cowl",), 0.4), (("",), 0.30)],
    2: [(("Flash_",), 1.0), (SMALL + ("SeatRail", "CanopyBreak_front_dust", "CanopyBreak_rear_dust", "CanopyBreak_front_bit", "CanopyBreak_rear_bit", "AileronBalance_", "WingTipBase_", "WingPylon_L_fit", "WingPylon_R_fit", "CockpitInterior", "CockpitHood", "Seat_", "AoA", "Dispenser_cap", "Dispenser_frame", "Nose_lamp_glass", "APR39_nose", "Belly_U", "CanopyFrame_stop", "Intake_L_oil",
                  "Intake_R_oil", "GearWhite_nose_torque", "GearDark_brake", "CargoDoor_rod", "CargoDoor_pins", "CargoRails", "CargoRing", "CargoHandle", "CanopyDoor_L_front_lever", "CanopyDoor_L_rear_lever",
                  "CanopyDoor_R_front_lever", "CanopyDoor_R_rear_lever", "GearDark_rim", "GearDark_post", "Nose_lamp_ring", "Pylon_L_1_rack", "Pylon_L_2_rack", "Pylon_R_1_rack",
                  "Pylon_R_2_rack", "Pylon_C_rack", "Pylon_C_struts", "WingPylon_L_rack", "WingPylon_R_rack", "Dorsal_flange", "Dorsal_filler", "Case",
                  "GearBay_L_fit", "GearBay_R_fit", "GearCloth", "GearWhite_actuator", "GearChrome_actuator", "GearDoor_L_strip", "GearDoor_R_strip", "NoseDoor_a_splitter", "NoseDoor_b_splitter"), 0),
        (("AileronTab_",), 1.0), (("Pilot_",), 500), (("CargoBay", "CargoDoor_in"), 120), (("CargoDoor_racks",), 36), (("CargoDoor",), 0.45), (("Shoulder", "RootFairing"), 0.35), (("Dorsal_hump",), 120), (("Fuselage",), 1300), (("Boom_",), 800), (("Wing_", "WingPylon"), 0.3), (("Wing",), 900), (("CanopyFrame", "CanopyDoor"), 0.30), (("Canopy",), 0.15),
        (("Sponson",), 220), (("MainWheel", "NoseWheel"), 120), (("Dispenser_plate",), 2), (("Fin_",), 200), (("Rudder", "Stabilizer", "Elevator"), 0.35),
        (("Flap", "Aileron"), 0.45), (("Spoiler", "NoseDoor"), 0.35), (("MainDoor",), 0.10), (("Prop_",), 0.10), (("PropBlur",), 0.35), (("Spinner",), 0.12), (("Lamp", "Nose_lamp"), 0.12),
        (("GearDoor_", "GearBay_nose"), 1.0), (("Exhaust",), 0.25), (("Gear",), 0.12), (("",), 0.12)],
    3: [(("CanopyBreak", "SeatRail"), 0), (("AileronVG_", "AileronHorn_", "AileronRod_", "AileronBalance_", "WingFit_", "WingTipBase_"), 0), (("AileronTab_",), 10), (("Dispenser_plate",), 2), (("Dorsal_hump",), 24), (("ElevatorBalance", "CanopyDoor", "CanopyFrame"), 0), (("Fuselage",), 460), (("Canopy",), 90), (("Boom_",), 260), (("Wing",), 230), (("Fin_",), 64), (("Rudder", "Stabilizer", "Elevator"), 56), (("Flap", "Aileron"), 32),
        (("Sponson",), 60), (("PropBlur",), 32), (("Spinner",), 24), (("MainWheel", "NoseWheel"), 40), (("GearWhite_post", "GearWhite_nose_post", "GearWhite_lever"), 24),
        (("MainDoor", "NoseDoor_a", "NoseDoor_b"), 12), (("Lamp_approach",), 0), (("Lamp", "Nose_lamp_lens"), 12), (("WingPylon_L", "WingPylon_R"), 12), (("Turret_ball",), 24), (("",), 0)],
    4: [(("CanopyBreak", "SeatRail"), 0), (("AileronVG_", "AileronHorn_", "AileronRod_", "AileronBalance_", "WingFit_", "WingTipBase_"), 0), (("AileronTab_",), 10), (("Dispenser_plate",), 2), (("ElevatorBalance", "CanopyDoor", "CanopyFrame"), 0), (("Fuselage",), 80), (("Canopy",), 20), (("Boom_",), 40), (("Wing",), 120), (("Fin_",), 24), (("Stabilizer", "Elevator"), 28), (("Rudder",), 56), (("Flap", "Aileron"), 20), (("PropBlur",), 12), (("MainWheel", "NoseWheel"), 20), (("GearWhite_post", "GearWhite_nose_post", "GearWhite_lever"), 12),
        (("Lamp_approach",), 0), (("Lamp", "Nose_lamp_lens"), 4), (("",), 0)],
}
# coda (empennage.py), davanti alle altre righe: particolari fini fino al livello 1; la deriva comprende la testa, che prima era un pezzo a parte
for _k, _rows in {1: [(("FinApr_",), 0.6), (("StabilizerVG", "FinHinge_"), 1.0), (("ElevatorRods",), 0.5)],
                  2: [(("StabilizerVG", "ElevatorRods", "FinHinge_", "FinApr_"), 0), (("FinFairing_",), 0.35), (("Fin_",), 280)],
                  3: [(("StabilizerVG", "ElevatorRods"), 0), (("Fin_",), 90)], 4: [(("StabilizerVG", "ElevatorRods"), 0), (("Fin_",), 30)]}.items():
    RULES[_k][:0] = _rows
EXACT_OUT = {2: ("_well",), 3: ("_rack", "_fit", "_well", "_splitter", "_frame", "CanopyFrame"), 4: ("_rack", "_fit", "_well", "_splitter", "_frame", "CanopyFrame", "WingPylon")}
LEGS = ("GearWhite_post", "GearWhite_nose_post", "GearWhite_lever")       # livelli 3 e 4: aste di bar()
KEEP_ARGS = {"0", "1", "3", "4", "5", "6", "407", "408", "413", "414", "420", "475", "476"}        # livelli 3 e 4: carrello con le corse (ferme a zero le ruote andrebbero 0.30 m sotto terra), dischi, luci; il resto si ferma nella posa neutra


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def target(name, n, level):
    if any(k in name for k in EXACT_OUT.get(level, ())):
        return 0
    for names, k in RULES[level]:
        if name.startswith(names):
            return 0 if k == 0 else n if k >= n else max(int(n * k), 8) if isinstance(k, float) else k
    return n


def hull(name, parts, uv_from):
    """sostituisce parts con il loro involucro convesso, tinto col primo texel di uv_from. Terna e padre del primo pezzo"""
    first = parts[0]
    inv = first.matrix_world.inverted()
    pts = [inv @ (o.matrix_world @ v.co) for o in parts for v in o.data.vertices]
    uv = uv_from.data.uv_layers.active.data[0].uv.copy()
    mat = uv_from.data.materials[0]
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context='VERTS')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    lay = me.uv_layers.new(name="UVMap")
    for d in lay.data:
        d.uv = uv
    me.materials.append(mat)
    first.data = me
    for o in parts[1:]:
        bpy.data.objects.remove(o)
    first.name = name
    return first


def closed_shapes():
    """da lontano il tettuccio e' una superficie scura opaca (sotto non c'e' piu' niente), le ruote sono dischi pieni e il portellone torna fusoliera"""
    import cargo
    cargo.close_up()
    glass = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("CanopyDoor") and o.name.endswith("_glass")]
    hull("Canopy", [bpy.data.objects["Canopy"]] + glass, bpy.data.objects["CanopyFrame_1"])
    for n in ("MainWheel_L", "MainWheel_R", "NoseWheel"):
        hull(n, [bpy.data.objects[n]], bpy.data.objects[n])


def flat_dispensers():
    """la pelle delle travi e' aperta dietro gli scaricatori ALE-39: da lontano la chiude un rettangolo solo, grande come la cornice e a filo sotto la pelle"""
    for side, sy in (("L", 1), ("R", -1)):
        plate, frame = bpy.data.objects["Dispenser_plate_" + side], bpy.data.objects["Dispenser_frame_" + side]
        pts = [frame.matrix_world @ v.co for v in frame.data.vertices]
        inv = plate.matrix_world.inverted()
        co = []
        for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            m = max(a * p.x + b * p.z for p in pts)
            co.append(inv @ min((p for p in pts if a * p.x + b * p.z > m - 1e-3), key=lambda p: sy * p.y))
        n = (co[1] - co[0]).cross(co[2] - co[1])
        uv, mat = plate.data.uv_layers.active.data[0].uv.copy(), plate.data.materials[0]
        me = bpy.data.meshes.new(plate.name)
        me.from_pydata(co, [], [(0, 1, 2, 3) if (plate.matrix_world.to_3x3() @ n).y * sy > 0 else (3, 2, 1, 0)])
        for d in me.uv_layers.new(name="UVMap").data:
            d.uv = uv
        me.materials.append(mat)
        plate.data = me


def fill_holes(bm, sides=16, uv=None):
    """chiude i fori piccoli della pelle (feritoie dei diruttori, 12 punti l'una); le facce nuove prendono un texel solo, o le UV dei punti vicini"""
    rim = [e for e in bm.edges if e.is_boundary]
    new = bmesh.ops.holes_fill(bm, edges=rim, sides=sides)["faces"] if rim else []
    for lay in bm.loops.layers.uv.values():
        for l in [l for f in new for l in f.loops]:
            near = [q for q in l.vert.link_loops if q.face not in new]
            l[lay].uv = uv if uv is not None else near[0][lay].uv if near else (0, 0)
    for f in new:
        f.smooth = True
    return new


def fill_slots():
    """da lontano le feritoie dei diruttori sono macchie nere sulla pelle chiusa: i pozzetti spariscono e la semplificazione non trova bordi da rispettare"""
    w, well = bpy.data.objects["Wing"], bpy.data.objects["Spoiler_L_well"]
    uv = well.data.uv_layers.active.data[0].uv.copy()
    bm = bmesh.new()
    bm.from_mesh(w.data)
    print("LOD feritoie chiuse:", len(fill_holes(bm, uv=uv)))
    bm.to_mesh(w.data)
    bm.free()


def bar(name, level):
    """gamba o leva di forza da lontano: un'asta a sezione rettangolare lungo l'asse del pezzo, tre sezioni prese dai vertici veri (due al livello 4).
    Decimato, il pezzo diventava qualche scaglia rovescia. Nome, padre e terna restano quelli"""
    import numpy as np
    o = bpy.data.objects[name]
    co = np.array([v.co for v in o.data.vertices])
    big = max(o.data.polygons, key=lambda p: p.area)
    uv, mat = o.data.uv_layers.active.data[big.loop_start].uv.copy(), o.data.materials[big.material_index]
    c = co.mean(0)
    E = np.linalg.eigh(np.cov((co - c).T))[1]
    a, u = E[:, 2], E[:, 1]
    w = np.cross(a, u)                               # terna destra (u, w, a)
    t, x, y = (co - c) @ a, (co - c) @ u, (co - c) @ w
    n = 3 if level < 4 else 2
    ed = np.linspace(t.min(), t.max(), n + 1)
    v = []
    for i in range(n):
        q = (t >= ed[i] - 1e-6) & (t <= ed[i + 1] + 1e-6)
        (x0, x1), (y0, y1) = np.percentile(x[q], (10, 90)), np.percentile(y[q], (10, 90))
        z = ed[0] + (ed[-1] - ed[0]) * i / (n - 1)
        v += [Vector(c + p * u + r * w + z * a) for p, r in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(n - 1) for i in range(4)]
    f += [(3, 2, 1, 0), tuple(range(4 * n - 4, 4 * n))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for d in me.uv_layers.new(name="UVMap").data:
        d.uv = uv
    me.materials.append(mat)
    o.data = me


def plug(name, uv, depth, keep=lambda pts: True):
    """tappo nero incavato su ogni bocca rimasta aperta: a questo livello condotti e vani non ci sono piu' e si vedeva il cielo attraverso la pelle.
    Il fondo sta depth metri in dentro, cosi' non sfarfalla con i portelli chiusi"""
    o = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    todo, n = {e for e in bm.edges if e.is_boundary}, 0
    while todo:
        ring, stack = [], [todo.pop()]
        while stack:
            e = stack.pop()
            ring.append(e)
            for q in {q for v in e.verts for q in v.link_edges} & todo:
                todo.discard(q)
                stack.append(q)
        if len(ring) < 3 or not keep([o.matrix_world @ v.co for e in ring for v in e.verts]):
            continue
        for f in bmesh.ops.holes_fill(bm, edges=ring, sides=0)["faces"]:
            f.normal_update()
            nn = f.normal.copy()
            new = bmesh.ops.poke(bm, faces=[f])
            new["verts"][0].co -= nn * depth
            n += len(new["faces"])
            for q in new["faces"]:
                q.smooth = False
                for lay in bm.loops.layers.uv.values():
                    for l in q.loops:
                        l[lay].uv = uv
    bm.to_mesh(o.data)
    bm.free()
    print("LOD tappi", name, n)


def freeze():
    sc = bpy.context.scene
    sc.frame_set(100)                                # argomenti a zero: superfici neutre, porte chiuse
    bpy.context.view_layer.update()
    num = lambda o: o.animation_data.action.name.split("_")[0] if o.animation_data and o.animation_data.action else None
    pose = {o: o.matrix_basis.copy() for o in bpy.data.objects if num(o) and num(o) not in KEEP_ARGS}
    for o, m in pose.items():
        o.animation_data_clear()
        o.matrix_basis = m
    sc.frame_set(200)


def simplify(level):
    if not level:
        return
    from mount_pilot import reduce
    if level >= 2:
        flat_dispensers()
        fill_slots()
    black = {n: bpy.data.objects[k].data.uv_layers.active.data[0].uv.copy() for n, k in (("Fuselage", "Intake_Nose_scoop_L"), ("Boom_L", "Intake_L"), ("Boom_R", "Intake_R"))}      # texel nero dello stesso atlante
    if level >= 3:
        freeze()
        bpy.context.scene.frame_set(100)
        closed_shapes()
        bpy.context.scene.frame_set(200)
        for n in [o.name for o in bpy.data.objects if o.name.startswith(LEGS)]:
            bar(n, level)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        n = tris(o)
        k = target(o.name, n, level)
        if not k:
            bpy.data.objects.remove(o)
        elif k < n:
            if o.data.users > 1:
                o.data = o.data.copy()
            reduce(o, k)
            for p in o.data.polygons:
                p.use_smooth = True
            o.data.set_sharp_from_angle(angle=1.05 if level < 3 else 1.3)
    if level == 2:                                   # interni e faro tolti: sotto il vetro e nel muso resta un fondo scuro, non la pancia vista da dentro
        plug("Fuselage", black["Fuselage"], .25, lambda p: min(q.x for q in p) > 5.5 or max(q.z for q in p) > -.35 and max(q.x for q in p) - min(q.x for q in p) > 2)
    if level >= 3:
        for n, uv in black.items():
            plug(n, uv, .12)
    while True:                                      # vuoti rimasti senza figli
        gone = [o for o in bpy.data.objects if o.type == 'EMPTY' and not o.children and not o.name.startswith("CONN_") and "connector" not in o]
        if not gone:
            break
        for o in gone:
            bpy.data.objects.remove(o)
    print("LOD", level, "triangoli", sum(tris(o) for o in bpy.data.objects if o.type == 'MESH'), "oggetti", len([o for o in bpy.data.objects if o.type == 'MESH']))
