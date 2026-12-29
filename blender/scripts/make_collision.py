"""
Modello di collisione dell'OV-10, fatto come quelli che funzionano (reference/dcs/00_LEGGIMI.md):

  1. GUSCI con i nomi delle celle di danno di DCS (Scripts/Aircrafts/_Common/Damage.lua), uno a uno con la tabella
     Damage di OV-10D.lua, altrimenti DCS segnala "Corrupt damage model".
  2. RUOTE: gusci WHEEL_F / WHEEL_L / WHEEL_R (celle 83/84/85) figli di un vuoto animato con l'argomento della gamba
     (0, 5, 3), come nell'A-4E-C e nell'F-5E.
  3. LINEE di collisione (manuale del plugin, pag. 8-9: "Line for line collision, e.g. used for aircraft landing gear
     collision"): una linea di un segmento per gamba, dal perno al punto di contatto della ruota, figlia dello stesso
     vuoto animato e con il nome della cella della ruota (come f-5e3_collision.edm); per ogni cella il contorno in
     pianta e di profilo, con il nome della cella (come fa Eagle Dynamics nell'F-5E).

Tagli delle celle (contratto reference/dcs/08_danni.md, cap. 1): fusoliera a x = 4.15 e 0.75, travi a x = -0.65, ala a y = 0 e a 2.56 m per lato; ogni taglio
e' tappato, cosi' un colpo non trova varchi fra una cella e l'altra. Occupanti: involucro convesso delle due figure (CREW_1 davanti, CREW_2 dietro). Torretta, tubo di Pitot,
raccordi dell'ala, ogive e scarichi entrano come involucri convessi nel guscio della loro cella.

Semplificazioni dichiarate: le superfici mobili sono ferme in posizione neutra; le ruote seguono la gamba
ma non il ripiegamento del braccio e della forcella mentre rientrano.

Uso:
    blender --background blender/ov10d_exterior.blend --python blender/scripts/make_collision.py
"""
import bpy, bmesh, os, sys
from mathutils import Matrix, Vector
from mathutils.geometry import convex_hull_2d
from objects_custom_props import get_edm_props

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(PROJECT, "mod", "OV-10D", "Shapes", "ov10d_open-collision.edm")
# nome nel modello esterno -> cella di danno (Fuselage, Boom_*, Wing: vedi CUTS)
NAMES = {"Fuselage": None, "Canopy": "FUSELAGE_TOP", "Boom_L": None, "Boom_R": None,
         "Fin_L": "FIN_L_TOP", "Fin_R": "FIN_R_TOP", "Rudder_L": "RUDDER_L", "Rudder_R": "RUDDER_R",
         "Stabilizer": "TAIL", "Elevator": "ELEVATOR_L",
         "Sponson_L": "FUSELAGE_LEFT_SIDE", "Sponson_R": "FUSELAGE_RIGHT_SIDE",
         "Flap_L_in": "FLAP_L", "Flap_L_out": "FLAP_L_OUT", "Flap_R_in": "FLAP_R", "Flap_R_out": "FLAP_R_OUT",
         "Aileron_L": "AILERON_L", "Aileron_R": "AILERON_R",
         "Wing": None}
# pezzo -> (asse, [(da, a, cella)]): None = senza limite
CUTS = {"Fuselage": (0, [(4.15, None, "NOSE_CENTER"), (.75, 4.15, "CABIN"), (None, .75, "FUSELAGE_BOTTOM")]),
        "Boom_L": (0, [(-.65, None, "ENGINE"), (None, -.65, "TAIL_LEFT_SIDE")]), "Boom_R": (0, [(-.65, None, "ENGINE_R"), (None, -.65, "TAIL_RIGHT_SIDE")]),
        "Wing": (1, [(2.56, None, "WING_L_OUT"), (0, 2.56, "WING_L"), (-2.56, 0, "WING_R"), (None, -2.56, "WING_R_OUT")])}
# pezzi aggiunti come involucro convesso: cella -> gruppi di oggetti, un involucro per gruppo
HULLS = {"NOSE_CENTER": [("Turret_ball", "Turret_collar", "Turret_flange"), ("Pitot", "Pitot_base")], "FUSELAGE_BOTTOM": [("Shoulder_L",), ("Shoulder_R",), ("Dorsal_hump",)],
         "ENGINE": [("Spinner_L",), ("Exhaust_L",)], "ENGINE_R": [("Spinner_R",), ("Exhaust_R",)],
         "AILERON_L": [("AileronTab_L",)], "AILERON_R": [("AileronTab_R",)],
         "CREW_1": [("Pilot_front",)], "CREW_2": [("Pilot_rear",)]}
# ruota nel modello esterno -> (cella, vuoto animato della gamba)
WHEELS = {"NoseWheel": ("WHEEL_F", "NoseGear"), "MainWheel_L": ("WHEEL_L", "MainGear_L"),
          "MainWheel_R": ("WHEEL_R", "MainGear_R")}
MAX_OUTLINE = 14          # punti al massimo per ogni contorno
scene = bpy.context.scene


def set_frame(f):
    scene.frame_set(f)
    bpy.context.view_layer.update()


# --- posizioni nel sistema del modello: ruote a carrello esteso (fotogramma 200), il resto neutro (fotogramma 100)
world = {}
set_frame(100)                       # ammortizzatori estesi (argomenti 1, 4, 6), sterzo diritto (2) e ruote ferme (101-103): si fissano nella posa a zero
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action and o.animation_data.action.name.split("_")[0] in ("1", "2", "4", "6", "101", "102", "103"):
        o.animation_data_clear()
        o.rotation_euler = (0, 0, 0)
doors = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("CanopyDoor") and o.name.endswith("_glass")]
bpy.ops.object.select_all(action='DESELECT')         # porte chiuse: il loro vetro torna parte del tettuccio
for o in doors:
    w = o.matrix_world.copy()
    o.parent, o.matrix_world = None, w
    o.select_set(True)
bpy.data.objects["Canopy"].select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects["Canopy"]
bpy.ops.object.join()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cargo
from lod import fill_holes
import gear as gear_py
cargo.close_up()                     # portellone chiuso: torna parte della cella CABIN
set_frame(200)
gear_world = {g: bpy.data.objects[g].matrix_world.copy() for _, g in WHEELS.values()}
for n in WHEELS:
    world[n] = bpy.data.objects[n].matrix_world.copy()
set_frame(100)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name in NAMES:
        world[o.name] = o.matrix_world.copy()

hull_pts = {c: [[tuple(bpy.data.objects[n].matrix_world @ v.co) for n in names for v in bpy.data.objects[n].data.vertices] for names in groups] for c, groups in HULLS.items()}

keep = set(NAMES) | set(WHEELS) | set(gear_world)
for o in list(bpy.data.objects):
    if o.name not in keep:
        bpy.data.objects.remove(o)

# --- gusci fissi: coordinate portate nei vertici, oggetto senza trasformazione
for n in NAMES:
    o = bpy.data.objects[n]
    o.animation_data_clear()
    o.parent = None
    o.data = o.data.copy()
    o.data.transform(world[n])
    o.matrix_world = Matrix.Identity(4)
    o.data.materials.clear()

# --- ruote: vertici nel sistema del vuoto della gamba (a carrello esteso), oggetto senza trasformazione propria.
#     Il vuoto conserva la sua azione "<argomento>_<nome>", quindi il guscio segue la gamba.
set_frame(200)
contact = {}
for n, (cell, gear) in WHEELS.items():
    o, g = bpy.data.objects[n], bpy.data.objects[gear]
    o.data = o.data.copy()
    # gear.py disegna la gomma scarica (RV); il guscio e il punto di contatto restano al raggio schiacciato R, quello di Suspension.lua e OV-10D.lua
    D = gear_py.NOSE if n == "NoseWheel" else gear_py.MAIN
    zs = [(world[n] @ v.co).z for v in o.data.vertices]
    k = D["R"] / ((max(zs) - min(zs)) / 2)           # misurato sul poligono, non su RV: il fondo cade su un lato, qualche mm piu' in alto
    cx, cz = (sum(f(v.co[i] for v in o.data.vertices) for f in (min, max)) / 2 for i in (0, 2))
    for v in o.data.vertices:
        v.co.x, v.co.z = cx + (v.co.x - cx) * k, cz + (v.co.z - cz) * k
    o.data.transform(gear_world[gear].inverted() @ world[n])
    o.data.materials.clear()
    o.parent = g
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Identity(4)
    o.name = cell
    get_edm_props(o).SPECIAL_TYPE = 'COLLISION_SHELL'
    # punto di contatto: sotto il centro della ruota, alla quota piu' bassa
    ws = [gear_world[gear] @ v.co for v in o.data.vertices]
    c = sum(ws, Vector()) / len(ws)
    contact[cell] = (g, Vector((c.x, c.y, min(w.z for w in ws))))
bpy.context.view_layer.update()


def line_object(name, points, closed, parent=None):
    """Linea di collisione: mesh di soli lati. Il nome puo' ripetere quello di un guscio: Blender aggiunge .001 e
    l'esportatore lo toglie (export_collision.py, get_collision_name)."""
    me = bpy.data.meshes.new(name + "_line")
    n = len(points)
    edges = [(i, i + 1) for i in range(n - 1)] + ([(n - 1, 0)] if closed and n > 2 else [])
    me.from_pydata([tuple(p) for p in points], edges, [])
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    get_edm_props(o).SPECIAL_TYPE = 'COLLISION_LINE'
    return o


# --- una linea per gamba, dal perno al punto di contatto, nel sistema del vuoto animato
for cell, (g, p) in contact.items():
    inv = gear_world[g.name].inverted()
    line_object(cell, [inv @ gear_world[g.name].translation, inv @ p], False, parent=g)
    print("GAMBA %-8s perno (%.2f %.2f %.2f) contatto (%.2f %.2f %.2f)" % ((cell,) + tuple(gear_world[g.name].translation) + tuple(p)))

def side_of(bm, axis, at, keep_above):
    """tiene la parte oltre il piano e tappa il taglio"""
    no = Vector((0, 0, 0)); no[axis] = 1.0
    co = Vector((0, 0, 0)); co[axis] = at
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no, clear_inner=keep_above, clear_outer=not keep_above)
    rim = [e for e in bm.edges if e.is_boundary and all(abs(v.co[axis] - at) < 1e-4 for v in e.verts)]
    new = bmesh.ops.triangle_fill(bm, edges=rim, use_beauty=True, use_dissolve=False)["geom"]
    caps = [f for f in new if isinstance(f, bmesh.types.BMFace)]
    if not caps:                                      # sezione aperta (vano della ruota, apertura del tettuccio): il tappo e' il suo contorno convesso
        vs = list({v for e in rim for v in e.verts})
        a, b = [k for k in range(3) if k != axis]
        caps = [bm.faces.new([vs[i] for i in convex_hull_2d([(v.co[a], v.co[b]) for v in vs])])]
    for f in caps:                                    # il tappo guarda fuori dal pezzo
        f.normal_update()
        if (f.normal[axis] > 0) == keep_above:
            f.normal_flip()
    return len(rim), sum(f.calc_area() for f in caps)


def plug_mouths(bm):
    """tappa le bocche della cappottatura (aria motore, radiatore olio, presa laterale): i condotti di nacelle.py qui non ci sono e un colpo entrerebbe"""
    rim = [e for e in bm.edges if e.is_boundary and all(v.co.x > .1 for v in e.verts)]
    caps = bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]
    for f in caps:
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.dot(c - Vector((.3, 2.2 if c.y > 0 else -2.2, 0))) < 0:
            f.normal_flip()
    bmesh.ops.triangulate(bm, faces=caps)
    return len(caps)


# --- pezzi unici divisi nelle loro celle (in Blender +y e' la sinistra)
for n, (axis, pieces) in CUTS.items():
    src = bpy.data.objects[n]
    for lo, hi, cell in pieces:
        o = src.copy(); o.data = src.data.copy(); o.name = cell
        scene.collection.objects.link(o)
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        if n == "Wing":                              # guscio chiuso e leggero: via i fori delle feritoie e i punti quasi in piano della calotta d'estremita'
            fill_holes(bm)
            bmesh.ops.dissolve_limit(bm, angle_limit=.10, verts=bm.verts, edges=bm.edges)
        if cell.startswith("ENGINE"):
            print("BOCCHE", cell, plug_mouths(bm))
        for at, above in ((lo, True), (hi, False)):
            if at is not None:
                print("TAGLIO %-16s a %5.2f: %d lati, tappo %.3f m2" % ((cell, at) + side_of(bm, axis, at, above)))
        bm.to_mesh(o.data); bm.free()
    bpy.data.objects.remove(src)

for o in bpy.data.objects:
    if o.type == 'MESH' and o.name in NAMES:
        o.name = NAMES[o.name]
for cell, groups in hull_pts.items():
    o = bpy.data.objects.get(cell)
    if o is None:
        o = bpy.data.objects.new(cell, bpy.data.meshes.new(cell))
        scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for pts in groups:
        hb = bmesh.new()
        for p in pts:
            hb.verts.new(p)
        res = bmesh.ops.convex_hull(hb, input=hb.verts)
        bmesh.ops.delete(hb, geom=list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context='VERTS')
        bmesh.ops.dissolve_limit(hb, angle_limit=.20, verts=hb.verts, edges=hb.edges)       # poche facce: bastano a ricevere un colpo
        bmesh.ops.triangulate(hb, faces=hb.faces)
        bmesh.ops.recalc_face_normals(hb, faces=hb.faces)
        me = bpy.data.meshes.new("hull"); hb.to_mesh(me); hb.free()
        bm.from_mesh(me)
    bm.to_mesh(o.data); bm.free()

for o in bpy.data.objects:
    if o.type == 'MESH' and get_edm_props(o).SPECIAL_TYPE != 'COLLISION_LINE':
        get_edm_props(o).SPECIAL_TYPE = 'COLLISION_SHELL'


def outline(verts, a, b):
    """Contorno convesso dei vertici proiettati sugli assi a, b; ogni punto conserva la sua terza coordinata."""
    idx = convex_hull_2d([(v[a], v[b]) for v in verts])
    if len(idx) > MAX_OUTLINE:
        step = len(idx) / MAX_OUTLINE
        idx = [idx[int(i * step)] for i in range(MAX_OUTLINE)]
    return [verts[i] for i in idx]


# --- contorni di ogni cella fissa: in pianta (x, y) e di profilo (x, z)
n_seg = 0
for o in [o for o in bpy.data.objects if o.type == 'MESH' and get_edm_props(o).SPECIAL_TYPE == 'COLLISION_SHELL'
          and o.parent is None]:
    vs = [v.co.copy() for v in o.data.vertices]
    for a, b in ((0, 1), (0, 2)):
        pts = outline(vs, a, b)
        if len(pts) >= 3:
            line_object(o.name, pts, True)
            n_seg += len(pts)

set_frame(200)
for o in bpy.data.objects:
    if o.type == 'MESH':
        ws = [o.matrix_world @ v.co for v in o.data.vertices]
        print("%-5s %-22s verts %5d  x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  parent %s" % (
            "LINEA" if get_edm_props(o).SPECIAL_TYPE == 'COLLISION_LINE' else "GUSCIO", o.name, len(ws),
            min(w.x for w in ws), max(w.x for w in ws), min(w.y for w in ws), max(w.y for w in ws),
            min(w.z for w in ws), max(w.z for w in ws), o.parent.name if o.parent else "-"))
print("segmenti di contorno:", n_seg)
res = bpy.ops.edm.export(filepath=OUT, check_existing=False)
print("EXPORT", res, OUT, os.path.getsize(OUT) if os.path.exists(OUT) else "MISSING")
