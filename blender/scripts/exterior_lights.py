"""
Luci esterne del modello, 28/12. Il vetrino acceso (OV10_Lamps) da solo e' un puntino, e per il giocatore lights_data di OV-10D.lua non disegna niente:
ogni lampada ha quindi altre due cose nell'EDM, accese dallo stesso argomento del vetrino.
  alone  Fake Spot / Fake Omni del plugin ED: quello che si VEDE guardando la lampada. Non illumina.
  luce   Omni / Spot vero: ILLUMINA aereo e suolo. La sorgente non si vede.
Chiamato da export_edm.py a ogni livello: measure() sul modello intero, build() dopo i materiali e prima dell'esportazione. Il .blend non cambia.
Posizioni: centro e ingombro dei vetri Lamp_* e Nose_lamp_lens. Padre: quello del vetro, cosi' la luce sparisce con l'ala staccata e segue il carrello.

Misure, luminanze, potenze e portate sono STIME, dagli ordini di grandezza letti nei moduli installati (F-100D, F/A-18C, F-4E) e da giudicare in DCS.
Settori: rossa e verde da prua a 110 gradi di lato, bianca 70 gradi per parte da dietro [MIL-L-6503H, tab. VII; 14 CFR 25.1387].
Shader (Bazar/shaders/model/fake_*_lights2.fx): SIZE = mezzo lato in metri; spostamento negativo = verso chi guarda; piena fino a "far", spenta al doppio;
lo Spot non si disegna oltre 90 gradi dal suo asse, e fra il cono esterno e i 90 resta il 5%.
"""
from math import cos, radians, sin

import numpy as np

import bpy
from mathutils import Vector

import damage, fire
from materials.materials import build_material_descriptions
from materials.material_fake_omni import OmniFakeLightsMaterial
from materials.material_fake_spot import SpotFakeLightsMaterial
from objects_custom_props import get_edm_props

TEX = "ov10d_open_halo"
TINT = {"red": (1, .02, .008), "green": (.01, 1, .22), "white": (1, .93, .80), "amber": (1, .42, .03)}       # luce lineare, STIMA: piu' sature dei vetri perche' la luminanza alta schiarisce
GAP = .015                                          # m, l'alone sta appena fuori dal vetro
SHIFT = {False: -.1, True: -.03}                    # m verso chi guarda, Omni e Spot: i 0.2 predefiniti bastano a passare attraverso il piano di coda. L'Omni ne vuole 0.1, o si smorza contro il suo vetro
DIM_AT, DIM = .3, .10                               # argomento 0.3 = DIM della DLL: un decimo di luce, come vuole la norma per l'ala in formazione [MIL-L-6503H, tab. IX]; per l'OV-10D STIMA
REAL_TO, APPROACH_TO = 3, 2                         # ultimo livello con le luci vere (5 km) e con gli aloni d'avvicinamento (1 km)


def ang(az, el=0.0):
    """verso in assi Blender: az gradi da prua verso sinistra, el verso l'alto"""
    return Vector((cos(radians(az)) * cos(radians(el)), sin(radians(az)) * cos(radians(el)), sin(radians(el))))


FWD, AFT, UP, DOWN, LEFT, RIGHT = ang(0), ang(180), ang(0, 90), ang(0, -90), ang(90), ang(-90)
LENS = ang(0, -39)                                  # il vetro del faro guarda in basso, a filo del muso: di qui sporge
BEAM = ang(0, -8)                                   # faro 8 gradi in basso [STIMA, com'era in OV-10D.lua]

# materiali degli aloni: luminanza, lato minimo in pixel, distanza piena in m, coni esterno e interno in gradi dall'asse (niente coni = Omni)
MATS = {"OV10_HaloNav": (50, 8, 5000, 80, 55), "OV10_HaloTail": (50, 8, 5000, 88, 70), "OV10_HaloBeacon": (60, 12, 10000), "OV10_HaloLanding": (75, 14, 15000, 45, 10), "OV10_HaloApproach": (25, 6, 2000, 60, 25)}
# vetro -> argomento, lato da cui sporge, tinta, materiale, mezzo lato, asse dell'alone
HALO = {
    "Lamp_tip_L": (190, LEFT, "red", "OV10_HaloNav", .6, ang(55)),
    "Lamp_tip_R": (191, RIGHT, "green", "OV10_HaloNav", .6, ang(-55)),
    "Lamp_tail": (192, AFT, "white", "OV10_HaloTail", .5, AFT),
    "Lamp_beacon_up": (193, UP, "red", "OV10_HaloBeacon", 1.0, None),
    "Lamp_beacon_low": (194, DOWN, "red", "OV10_HaloBeacon", 1.0, None),
    "Nose_lamp_lens": (208, LENS, "white", "OV10_HaloLanding", 1.2, BEAM),
    "Lamp_approach_fast": (195, FWD, "red", "OV10_HaloApproach", .15, FWD),
    "Lamp_approach_on": (196, FWD, "amber", "OV10_HaloApproach", .15, FWD),
    "Lamp_approach_slow": (197, FWD, "green", "OV10_HaloApproach", .15, FWD),
}
# luci vere: (vetro, distanza dal vetro, W, portata, asse e cono intero in gradi). Il plugin da' luminosita' (W x 0.02083)^(1/2.9). Nessuna ombra: la portata non deve
# arrivare all'abitacolo (tools/check_ext_lights.py lo misura). Sotto la pancia percio' uno Spot verso terra piu' un Omni cortissimo per la pelle
REAL = [("Lamp_tip_L", .15, 500, 5.0, None, 0), ("Lamp_tip_R", .15, 500, 5.0, None, 0), ("Lamp_tail", .15, 500, 4.0, None, 0), ("Lamp_beacon_up", .5, 5000, 5.0, None, 0),
        ("Lamp_beacon_low", .05, 5000, 10.0, DOWN, 165), ("Lamp_beacon_low", .2, 5000, .6, None, 0), ("Nose_lamp_lens", .05, 1000, 800.0, BEAM, 24)]


def images(n=256):
    """atlante 4x1, una tinta per riquadro: nucleo, alone e velo; nero al bordo, alfa piena (la fusione e' additiva)"""
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1
    r = np.hypot(x, y)
    g = np.exp(-(r / .07) ** 2) + .30 * np.exp(-(r / .18) ** 2) + .06 * np.exp(-(r / .42) ** 2)
    g = np.clip(g, 0, 1) * np.clip((.98 - r) / .45, 0, 1) ** 2
    rgb = np.concatenate([g[..., None] * np.array(c) for c in TINT.values()], 1)               # luce lineare: la gamma la mette fire.save
    fire.save(TEX, rgb)


def measure():
    """prima di lod.simplify: vetro -> (centro, punto piu' sporgente dal suo lato), assi del mondo, e verso di prua a carrello giu' negli assi del padre"""
    sc, out = bpy.context.scene, {}
    was = sc.frame_current
    fwd = {}
    for f in (200, 100):                            # 200 = argomenti a 1 (carrello giu'), 100 = a 0
        sc.frame_set(f)
        bpy.context.view_layer.update()
        if f == 200:
            for n in HALO:
                p = bpy.data.objects[n].parent
                fwd[n] = p.matrix_world.to_3x3().inverted().normalized() if p else None
                if p:
                    out[n] = [p.matrix_world.inverted() @ q for q in edge(n)]
        else:
            for n in HALO:
                if not fwd[n]:
                    out[n] = edge(n)
    sc.frame_set(was)
    return {n: (out[n], fwd[n]) for n in HALO}


def edge(n):
    o, side = bpy.data.objects[n], HALO[n][1]
    c = [o.matrix_world @ v.co for v in o.data.vertices]
    mid = Vector([(min(p[k] for p in c) + max(p[k] for p in c)) / 2 for k in range(3)])
    if n == "Nose_lamp_lens":                       # incassato nel muso: l'alone parte dal bulbo e non dal vetro, o da sopra si vedrebbe oltre il bordo che lo copre
        return [mid, mid + side * (max((p - mid).dot(side) for p in c) - GAP - .010)]
    return [mid, mid + side * max((p - mid).dot(side) for p in c)]


def materials():
    descs = build_material_descriptions()
    for name, (lum, px, far, *cone) in MATS.items():
        kind = SpotFakeLightsMaterial if cone else OmniFakeLightsMaterial
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        g = nt.nodes.new(type=kind.node_group_name)
        g.post_init(descs[kind.name])
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images[TEX]              # l'esportatore scrive il nome dell'immagine
        nt.links.new(t.outputs["Color"], g.inputs["Emissive"])
        nt.links.new(g.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        for k, v in dict(zip(("Luminance", "MinSizePixels", "MaxDistance", "ShiftToCamera", "Outer Angle", "Inner Angle"), (lum, px, far, SHIFT[bool(cone)], *cone))).items():
            g.inputs[k].default_value = v


def steps(arg):
    """argomento -> quota della luce; solo le luci con la posizione DIM hanno il punto in mezzo"""
    return ((0, 0.0), (DIM_AT, DIM), (1, 1.0)) if arg in (190, 191, 192, 195, 196, 197) else ((0, 0.0), (1, 1.0))


def animate(idb, path, arg, name, keys):
    for a, v in keys:
        setattr(idb.path_resolve("EDMProps") if "." in path else idb, path.split(".")[-1], v)
        idb.keyframe_insert(path, frame=100 + 100 * a)
    act = idb.animation_data.action
    act.name = "%d_%s" % (arg, name)                # senza il numero davanti la luce resterebbe sempre accesa, e il plugin non avvisa
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def new(name, data, parent):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def build(level, spots):
    images()
    materials()
    n_halo = n_real = 0
    for k, (n, (arg, side, tint, mat, size, look)) in enumerate(HALO.items()):
        lens = bpy.data.objects.get(n)
        if not lens:
            assert n.startswith("Lamp_approach") and level > APPROACH_TO, "manca il vetro " + n
            continue
        (mid, tip), turn = spots[n]
        local = (lambda v: turn @ v) if turn else (lambda v: v)
        me = bpy.data.meshes.new("Halo_" + n)
        me.from_pydata([tip + local(side) * GAP], [], [])                         # un vertice = un alone; niente facce, UV o gruppi di vertici
        me.materials.append(bpy.data.materials[mat])
        o = new(me.name, me, lens.parent)
        p, u = get_edm_props(o), list(TINT).index(tint) / len(TINT)
        p.SPECIAL_TYPE, p.SURFACE_MODE, p.SIZE, p.UV_LB, p.UV_RT = 'FAKE_LIGHT', False, size, (u, 0), (u + 1 / len(TINT), 1)
        animate(o, "EDMProps.ANIMATED_BRIGHTNESS", arg, me.name, steps(arg))
        if look:
            new("Light_Dir_" + n, None, o).rotation_euler = local(look).to_track_quat('X', 'Z').to_euler()      # nome letto dal plugin; +X = verso della luce
        if n == "Lamp_beacon_low":                   # sta sotto i piedi dell'osservatore: in prima persona non si deve vedere attraverso il pavimento
            damage.gate(114, {-1: True, .99: False}, "Hide_" + o.name, [o], lens.parent)
        n_halo += 1
    for k, (n, off, watt, reach, look, cone) in enumerate(REAL if level <= REAL_TO else ()):
        arg, side = HALO[n][:2]
        d = bpy.data.lights.new("Light_%d_%s" % (k, n), 'SPOT' if look else 'POINT')
        d.color = TINT[HALO[n][2]]
        d.use_custom_distance, d.cutoff_distance = True, reach
        if look:
            d.spot_size, d.spot_blend = radians(cone), .5
        animate(d, "energy", arg, d.name, [(a, watt * q ** 2.9) for a, q in steps(arg)])                # il plugin fa la radice 2.9
        o = new(d.name, d, bpy.data.objects[n].parent)
        o.location = spots[n][0][1] + side * off
        if look:
            o.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
        get_edm_props(o).LIGHT_POWER_ARG = arg
        n_real += 1
    print("LUCI livello %d: aloni %d, luci vere %d" % (level, n_halo, n_real))
