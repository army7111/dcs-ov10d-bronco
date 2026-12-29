"""Controllo del carrello sul modello esterno: contatto col suolo, urti lungo la corsa, continuita' dei tubi telescopici.
Uso: blender -b blender/ov10d_exterior.blend --python tools/check_gear.py"""
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sc = bpy.context.scene
O = bpy.data.objects
acts = {o.name: (o, int(o.animation_data.action.name.split("_")[0])) for o in O if o.animation_data and o.animation_data.action}


def pose(vals):
    """argomenti -> valori. Ogni oggetto prende la posa dal fotogramma del suo argomento"""
    snap = {}
    for f in {round((v + 1) * 100) for v in vals.values()} | {100}:
        sc.frame_set(f)
        for n, (o, a) in acts.items():
            if round((vals.get(a, 0) + 1) * 100) == f:
                snap[n] = o.rotation_euler.copy()
    return snap


def world(o, snap):
    from mathutils import Matrix
    b = o.matrix_basis.copy()
    if o.name in snap:
        b = Matrix.Translation(o.location) @ snap[o.name].to_matrix().to_4x4()
    m = o.matrix_parent_inverse @ b
    return world(o.parent, snap) @ m if o.parent else m


def tree(o, snap):
    m = world(o, snap)
    return BVHTree.FromPolygons([m @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


def owner(o):
    while o.parent:
        if o.name.endswith("_hinge"): break
        o = o.parent
    return o.name


def link(o):
    """il vuoto animato piu' vicino: pezzi con lo stesso vuoto si muovono insieme. Portelli e lamine fanno da se'"""
    while o.parent:
        if "Door_" in o.name and o.type == 'MESH' and "splitter" not in o.name: return o.name
        o = o.parent
        if o.type == 'EMPTY' and o.name in acts and not o.name.endswith(("_1", "_hinge")): return o.name
    return o.name


# coppie che si toccano per costruzione: perni e tubi che scorrono uno nell'altro. Una riga per giunto; se cambia un perno si aggiorna qui
JOINTS = {frozenset(x) for x in (("MainGear_L", "MainLever_L"), ("MainGear_L", "MainCrank_L"), ("MainGear_L", "MainActuator_L"), ("MainCrank_L", "MainOleo_L"), ("MainCrank_L", "MainRod_L"),
                                ("MainCrank_L", "MainActRod_L"), ("MainActuator_L", "MainActRod_L"), ("MainLever_L", "MainPiston_L"), ("MainOleo_L", "MainPiston_L"), ("MainBrace_L", "MainRod_L"),
                                ("MainLever_L", "MainSpin_L"), ("NoseGear", "NoseSteer"), ("NoseGear", "NoseRod"), ("NoseBrace", "NoseRod"), ("NoseSteer", "NoseTorque"), ("NoseTorque", "NoseFork"),
                                ("NoseFork", "NoseSpin"), ("NoseFork", "NosePiston"), ("NoseGear", "NosePiston"), ("NoseSteer", "NosePiston"))}
# pezzi fissati alle pareti o al portello corto: contatto voluto
MOUNTS = {frozenset(x) for x in (("GearWhite_post_L", "GearBay_L"), ("GearWhite_brace_L", "GearBay_L"), ("GearWhite_brace_L", "GearDoor_L"), ("GearWhite_nose_brace", "GearBay_nose_aft"),
                                ("GearWhite_nose_brace", "GearDoor_nose"), ("GearWhite_doorfit_L", "GearDoor_L"), ("GearWhite_nose_doorfit", "GearDoor_nose"),
                                ("GearWhite_doorfit_L", "GearWhite_brace_L"), ("MainDoor_L_a", "MainDoor_L_b"), ("GearWhite_nose_doorfit", "GearWhite_nose_brace"), ("GearWhite_nose_post", "GearBay_nose_aft"))}
legs = {"NoseGear": (0, 1, "Nose"), "MainGear_L": (5, 6, "Main")}
fixed = {"NoseGear": ["Fuselage", "GearBay_nose", "GearBay_nose_aft", "Cp_tub", "CockpitInterior", "Turret_ball", "Turret_collar", "Belly_U", "Belly_ladder"],
         "MainGear_L": ["Boom_L", "GearBay_L", "GearBay_L_fit", "GearDark_bay_L", "GearCloth_L", "Wing"]}
tot = hits = 0
for g, (a, c, t) in legs.items():
    side = (lambda n: "_L" in n) if t == "Main" else (lambda n: True)
    mov = [o for o in O if o.type == 'MESH' and side(o.name) and not o.name.startswith("Nose_") and link(o).startswith((t, "GearDoor" if t == "Main" else "GearDoor_nose")) and not o.name.endswith("_strip")]
    out_all = {}
    def urti(s, v, tag):
        """tutte le coppie, meno i giunti: pezzi della gamba fra loro, col vano, con trave o fusoliera, coi portelli"""
        T = {o: tree(o, s) for o in mov}
        F = {O[n]: tree(O[n], s) for n in fixed[g] if n in O}
        out = []
        for o, x in T.items():
            for k, y in list(F.items()) + [(k, y) for k, y in T.items() if o.name < k.name and link(o) != link(k) and frozenset((link(o), link(k))) not in JOINTS]:
                door = "Door" in o.name and k in F or frozenset((o.name, k.name)) in MOUNTS                      # il bordo del portello tocca la pelle e la cerniera per costruzione
                q = 0 if door else len(x.overlap(y))
                if q: out.append("%s/%s %d" % (o.name, k.name, q))
        return out
    w = O["NoseWheel" if g == "NoseGear" else "MainWheel_L"]
    for i in range(20, -1, -1):
        v = i / 20
        s = pose({a: v, c: 0})
        out = urti(s, v, "")
        m = world(w, s); q = [m @ p.co for p in w.data.vertices]; ce = sum(q, Vector()) / len(q)
        print("CARRELLO %-10s arg %.2f ruota s %.3f h %.3f" % (g, v, 5 - ce.x, ce.z + 1.9), "; ".join(out) or "libero")
        tot += sum(int(x.split()[-1]) for x in out)
    for v in (0, .25, .5, .75, 1):
        s = pose({a: 1, c: v}); m = world(w, s); q = [m @ p.co for p in w.data.vertices]; ce = sum(q, Vector()) / len(q)
        out = urti(s, v, "")
        print("CARRELLO %-10s ammortizzatore %.2f asse s %.3f h %.3f fondo %.3f" % (g, v, 5 - ce.x, ce.z + 1.9, min(p.z for p in q) + 1.9), "; ".join(out) or "libero")
        tot += sum(int(x.split()[-1]) for x in out)
    # ruota contro tutto il resto della gamba, giunti compresi, lungo la corsa e con lo sterzo a fondo
    for v in (0, .5, .75, 1):
        for y in ((-1, 0, 1) if g == "NoseGear" else (0,)):
            s = pose({a: 1, c: v, 2: y}); x = tree(w, s)
            names = [o for o in mov if "Wheel" not in o.name] + [O[n] for n in fixed[g] if n in O]
            hit = ["%s %d" % (o.name, q) for o in names for q in [len(x.overlap(tree(o, s)))] if q]
            if hit: hits += 1; print("CARRELLO %-10s ammortizzatore %.2f sterzo %+d ruota contro" % (g, v, y), "; ".join(hit))
print("CARRELLO contatti fuori dai giunti, somma su tutte le pose", tot)
print("CARRELLO pose con la ruota che tocca", hits)
