"""
Prepara il sedile LW-3B dal modello generato: blender --background --python blender/scripts/prep_seat.py
 - parte dalla versione ad ALTA risoluzione e la alleggerisce tenendo i ritagli e le texture originali. La prima stesura partiva dalla versione
   low poly e ricopiava i colori su migliaia di ritagli nuovi da 2K: tessuto e fibbie uscivano impastati
 - toglie la calotta in cima (sul vero c'e' il telaio rompitettuccio aperto) e il paracadute di destra (ce n'e' uno solo)
Uscita: blender/import/sedile/sedile.blend (oggetto "Seat") e texture ov10d_seat_*.png
Assi del file: guarda verso -Y, sinistra dell'occupante a +X, z in su.
"""
import bpy, bmesh, os, glob, time
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
D = os.path.join(PROJECT, "blender", "import", "sedile")
TEX = os.path.join(PROJECT, "blender", "textures")
TRIS = 40000                                        # per sedile. A 30000 le fibbie da vicino si smussano, a 60000 non cambia piu' niente
Z_TOP, X_CUT, Y_CUT = 0.815, -0.262, 0.03
t0 = time.time()
if not glob.glob(os.path.join(D, "alta", "**", "*.fbx"), recursive=True):
    raise SystemExit("MANCA l'originale ad alta risoluzione in " + os.path.join(D, "alta") + ": non e' nella repo pubblica (docs/COMPILARE.md).\nIl pezzo pronto e' gia' in sedile.blend: questo script serve solo a rifarlo.")
def log(*a): print("SEDILE %.0fs" % (time.time() - t0), *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p)
    o = next(x for x in bpy.data.objects if x not in before and x.type == 'MESH')
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world.identity(); return o
low = load(glob.glob(os.path.join(D, "alta", "**", "*.fbx"), recursive=True)[0])
log("importato", len(low.data.polygons))
maps = {k: glob.glob(os.path.join(D, "alta", "*", "*texture%s.png" % k))[0] for k in ("", "_normal", "_metallic", "_roughness")}

bpy.context.view_layer.objects.active = low
m = low.modifiers.new("d", 'DECIMATE'); m.ratio = 1.12 * TRIS / len(low.data.polygons)          # il paracadute di destra se ne va dopo
bpy.ops.object.modifier_apply(modifier="d")
log("alleggerito", len(low.data.polygons))

bm = bmesh.new(); bm.from_mesh(low.data)
new = bm.faces.layers.int.new("nuova")                        # 1 = faccia nostra, senza un posto nella texture
def mark(geom):
    for f in geom:
        if isinstance(f, bmesh.types.BMFace): f[new] = 1
def cut(faces, co, no):
    """toglie dalla selezione cio' che sta dal lato della normale e chiude il foro"""
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + list(faces)
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_outer=True)
    ed = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if ed: mark(bmesh.ops.triangle_fill(bm, edges=ed, use_beauty=True, use_dissolve=False)["geom"])
cut(list(bm.faces), Vector((0, 0, Z_TOP)), Vector((0, 0, 1)))
bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, Y_CUT, 0), plane_no=(0, 1, 0))
cut([f for f in bm.faces if f.calc_center_median().y > Y_CUT], Vector((X_CUT, 0, 0)), Vector((-1, 0, 0)))
# cinghia rossa rimasta dallo stesso lato, davanti al piano Y_CUT e sopra la vasca
bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, -0.44), plane_no=(0, 0, 1))
cut([f for f in bm.faces if f.calc_center_median().z > -0.44 and f.calc_center_median().y <= Y_CUT and f.calc_center_median().x < -0.2], Vector((-0.303, 0, 0)), Vector((-1, 0, 0)))
ed = [e for e in bm.edges if e.is_boundary]
mark(bmesh.ops.holes_fill(bm, edges=ed, sides=0)["faces"])
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bm.to_mesh(low.data); bm.free()
log("tagliato", len(low.data.polygons))
# telaio rompitettuccio: trapezio aperto di piatto metallico, proporzioni dalle foto LW-3B
bm = bmesh.new(); bm.from_mesh(low.data); new = bm.faces.layers.int["nuova"]
ys = [v.co.y for v in bm.verts if v.co.z > Z_TOP - 0.02]; yc = min(ys) + 0.07
outer = [(-0.155, 0.79), (-0.150, 0.86), (-0.075, 0.955), (0.075, 0.955), (0.150, 0.86), (0.155, 0.79)]
inner = [(-0.115, 0.79), (-0.112, 0.85), (-0.058, 0.918), (0.058, 0.918), (0.112, 0.85), (0.115, 0.79)]
V = {(k, i, s): bm.verts.new((p[0], yc + s * 0.010, p[1])) for k, ring in (("o", outer), ("i", inner)) for i, p in enumerate(ring) for s in (-1, 1)}
for i in range(5):
    for q in ((("o", i, -1), ("o", i+1, -1), ("i", i+1, -1), ("i", i, -1)), (("o", i, 1), ("i", i, 1), ("i", i+1, 1), ("o", i+1, 1)),
              (("o", i, -1), ("o", i, 1), ("o", i+1, 1), ("o", i+1, -1)), (("i", i, -1), ("i", i+1, -1), ("i", i+1, 1), ("i", i, 1))):
        bm.faces.new([V[k] for k in q])[new] = 1
bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.verts[0] in V.values()])
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
bm.to_mesh(low.data); bm.free()
for p in low.data.polygons: p.use_smooth = True
low.data.set_sharp_from_angle(angle=0.7)
log("pronto", len(low.data.polygons))

# --------------------------------------------------------------------- texture
def pixels(p, size):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'
    if tuple(im.size) != (size, size): im.scale(size, size)
    a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(size, size, 4)[:, :, :3]

def save(name, rgb, nc):
    size = rgb.shape[0]; img = bpy.data.images.new(name, size, size, alpha=False); img.colorspace_settings.name = 'Non-Color'
    o = np.ones((size, size, 4), np.float32); o[:, :, :3] = np.clip(rgb, 0, 1); img.pixels.foreach_set(o.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png"); img.file_format = 'PNG'; img.save(); img.use_fake_user = True
    img.source = 'FILE'
    if not nc: img.colorspace_settings.name = 'sRGB'
    return img
# colore uniforme della struttura per le facce nostre: sopra il secondo poggiatesta, quello sul retro, che sul sedile vero non esiste
uv = low.data.uv_layers.active.data; low.data.uv_layers.active.name = "UVMap"; tag = [d.value for d in low.data.attributes["nuova"].data]
back = [p for p in low.data.polygons if not tag[p.index] and 0.36 < p.center.z < 0.80 and p.center.y > 0.25 and p.normal.y > 0.5]
back_i = {p.index for p in back}
big = max(back, key=lambda p: p.area); SPOT = sum((uv[i].uv for i in big.loop_indices), Vector((0, 0))) / len(big.loop_indices)
def grey(a, rgb):
    n = a.shape[0]; x, y, h = int(SPOT.x * n), int(SPOT.y * n), n // 128
    a[max(0, y - h):y + h, max(0, x - h):x + h] = rgb; return a
# Tinta corretta guardando il sedile in DCS al sole: il tessuto veniva quasi bianco e azzurro acceso. 0.72 in luce lineare e azzurro tolto (28/12: in ombra il cielo di DCS lo caricava troppo) [STIMA a occhio]
col = pixels(maps[""], 4096) * 0.72 ** (1 / 2.2); g = col.mean(2, keepdims=True); blue = np.clip((col[:, :, 2:] - col[:, :, :1]) * 12, 0, 1)
di = save("ov10d_seat_diff", grey(col + (g - col) * blue, (0.36, 0.37, 0.375)), False)
nor = pixels(maps["_normal"], 4096); nor[:, :, 1] = 1 - nor[:, :, 1]                      # il file e' in convenzione OpenGL, DCS vuole DirectX
save("ov10d_seat_normal", grey(nor, (0.5, 0.5, 1.0)), True)
r, me = pixels(maps["_roughness"], 2048)[:, :, 0], pixels(maps["_metallic"], 2048)[:, :, 0]
# il modello generato da' alle cinghie di tela 0.6 di metallo: al sole luccicano. Resta metallo solo quello che lo e' chiaramente, il resto non scende sotto 0.55 di ruvidita'
me = np.clip((me - 0.62) / 0.2, 0, 1); r = np.maximum(r, 0.55 * (1 - me))
save("ov10d_seat_roughmet", grey(np.stack([np.ones_like(r), r, me], 2), (1, 0.5, 0)), True)
for p in low.data.polygons:
    if tag[p.index] or p.index in back_i:
        for i in p.loop_indices: uv[i].uv = SPOT
low.data.attributes.remove(low.data.attributes["nuova"]); log("texture; facce col grigio", sum(tag) + len(back))
lm = bpy.data.materials.new("OV10_Seat"); lm.use_nodes = True; low.data.materials.clear(); low.data.materials.append(lm)
sc = bpy.context.scene; tn = lm.node_tree.nodes.new("ShaderNodeTexImage")
tn.image = di; lb = lm.node_tree.nodes["Principled BSDF"]; lm.node_tree.links.new(tn.outputs["Color"], lb.inputs["Base Color"]); lb.inputs["Roughness"].default_value = 0.6
low.name = low.data.name = "Seat"
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "sedile.blend"))

w = bpy.data.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.7, 0.75, 0.8, 1); sc.world = w
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = sc.render.resolution_y = 800
sun = bpy.data.objects.new("S", bpy.data.lights.new("S", 'SUN')); sun.data.energy = 3; sun.rotation_euler = (0.9, 0, 0.5); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.1
for name, d in (("fronte", (0, -1, 0)), ("destra", (-1, -0.2, 0.1)), ("trequarti", (0.7, -0.7, 0.35)), ("retro", (-0.5, 0.8, 0.3))):
    d = Vector(d).normalized(); cam.location = d * 5; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(D, "vista_" + name + ".png"); bpy.ops.render.render(write_still=True)
log("fatto")
