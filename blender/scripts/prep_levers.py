"""
Prepara le leve dal modello generato (potenza e condizione): blender --background --python blender/scripts/prep_levers.py
Uscita: blender/import/manette/leve.blend con Lever_power (interruttore microfono), Lever_power_plain e Lever_condition,
e texture ov10d_levers_*.png. Ogni leva ha l'origine in fondo al braccio, x = avanti, y = sinistra, z = su, in unita' del modello.
"""
import bpy, bmesh, os, time
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
D = os.path.join(PROJECT, "blender", "import", "manette"); TEX = os.path.join(PROJECT, "blender", "textures")
SIZE = 2048; t0 = time.time()
if not os.path.isfile(os.path.join(D, "alta", "modello_texture.fbx")):
    raise SystemExit("MANCA l'originale ad alta risoluzione in " + os.path.join(D, "alta") + ": non e' nella repo pubblica (docs/COMPILARE.md).\nIl pezzo pronto e' gia' in leve.blend: questo script serve solo a rifarlo.")
def log(*a): print("LEVE %.0fs" % (time.time() - t0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(D, "alta", "modello_texture.fbx"))
high = next(o for o in bpy.data.objects if o.type == 'MESH')
high.data.transform(high.matrix_world); high.parent = None; high.matrix_world.identity()
nt = high.data.materials[0].node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
src = {k: (bsdf.inputs[k].links[0].from_socket if bsdf.inputs[k].links else None) for k in ("Base Color", "Roughness", "Metallic")}
V = np.empty(len(high.data.vertices) * 3, np.float32); high.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
sc = bpy.context.scene; low = []
for name, tris, keep in (("Lever_power", 5000, lambda x: x < -0.1), ("Lever_condition", 3500, lambda x: x >= -0.1)):
    o = high.copy(); o.data = high.data.copy(); o.name = o.data.name = name; sc.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co.x)], context='VERTS')
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(o.data); bm.free()
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("d", 'DECIMATE'); m.ratio = tris / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier="d"); low.append(o)
    log(name, "facce", len(o.data.polygons))
lm = bpy.data.materials.new("OV10_Levers"); lm.use_nodes = True; tn = lm.node_tree.nodes.new("ShaderNodeTexImage"); lm.node_tree.nodes.active = tn
bpy.ops.object.select_all(action='DESELECT')
for o in low:
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name="UVMap"); o.data.materials.clear(); o.data.materials.append(lm); o.select_set(True)
    for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
    o.data.set_sharp_from_angle(angle=0.75)
bpy.context.view_layer.objects.active = low[0]
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003); bpy.ops.object.mode_set(mode='OBJECT')
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = 0.006; b.max_ray_distance = 0.015; b.margin = 8
em = nt.nodes.new("ShaderNodeEmission")
def bake(name):
    img = bpy.data.images.new("b_" + name, SIZE, SIZE, alpha=True); img.generated_color = (0, 0, 0, 0); tn.image = img
    if name != "Base Color": img.colorspace_settings.name = 'Non-Color'
    if name == "Normal": nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    else:
        for l in list(em.inputs["Color"].links): nt.links.remove(l)
        if src[name]: nt.links.new(src[name], em.inputs["Color"])
        else: v = bsdf.inputs[name].default_value; em.inputs["Color"].default_value = (v, v, v, 1)
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    for i, o in enumerate(low):
        bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
        b.use_clear = (i == 0); bpy.ops.object.bake(type='NORMAL' if name == "Normal" else 'EMIT')
    a = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(a); log("cotto", name); return a.reshape(SIZE, SIZE, 4)
cc, rou, met, nor = (bake(k) for k in ("Base Color", "Roughness", "Metallic", "Normal"))
def save(name, rgb, nc):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
    if nc: img.colorspace_settings.name = 'Non-Color'
    o = np.ones((SIZE, SIZE, 4), np.float32); o[:, :, :3] = rgb; img.pixels.foreach_set(o.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png"); img.file_format = 'PNG'; img.save(); img.use_fake_user = True; return img
hit = cc[:, :, 3:4] > 0.5
save("ov10d_levers_diff", np.where(hit, cc[:, :, :3], 0.6), False)
r = np.where(hit[:, :, 0], rou[:, :, 0], 0.5); mt = np.where(hit[:, :, 0], met[:, :, 0], 0.0)
save("ov10d_levers_roughmet", np.stack([np.ones_like(r), r, mt], 2), True)
nn = np.where(hit, nor[:, :, :3], (0.5, 0.5, 1.0)); nn[:, :, 1] = 1 - nn[:, :, 1]; save("ov10d_levers_normal", nn, True)
# --- braccio raddrizzato (il modello generato lo piega di lato e non passerebbe nella feritoia) e origine in fondo al braccio
for o, sel in zip(low, (V[:, 0] < -0.1, V[:, 0] >= -0.1)):
    Q = V[sel]; z0 = Q[:, 2].min(); zs, ys, xs = [], [], []
    for z in np.arange(z0 + 0.03, Q[:, 2].max(), 0.02):
        q = Q[np.abs(Q[:, 2] - z) < 0.01]; a, c = q[:, 0].min(), q[:, 0].max()
        e = q[(q[:, 0] < a + 0.2 * (c - a)) | (q[:, 0] > c - 0.2 * (c - a))]            # solo i bordi: la vite sta al centro
        if np.ptp(e[:, 1]) > 0.12: break                                                # qui comincia la maniglia
        zs.append(z); ys.append((e[:, 1].min() + e[:, 1].max()) / 2); xs.append((a + c) / 2)
    top = float(zs[-1]); log(o.name, "braccio da %.3f a %.3f" % (z0, top), "piega laterale %.3f" % np.ptp(ys))
    zs, ys = np.array(zs), np.array(ys)
    for v in o.data.vertices: v.co.y -= float(np.interp(v.co.z, zs, ys))
    for v in o.data.vertices: v.co.x -= float(np.mean(xs[:8])); v.co.z -= float(z0)
    o["braccio"] = top - float(z0); o["altezza"] = max(v.co.z for v in o.data.vertices)
    P_ = np.array([v.co for v in o.data.vertices]); log(o.name, "min", P_.min(0).round(3), "max", P_.max(0).round(3))
# --- leva di potenza senza interruttore: maniglia tagliata a filo della testata e richiusa in tinta
p = low[0].copy(); p.data = low[0].data.copy(); p.name = p.data.name = "Lever_power_plain"; sc.collection.objects.link(p)
P_ = np.array([v.co for v in p.data.vertices]); hd = P_[P_[:, 2] > p["braccio"] + 0.04]
w = hd[:, 0].max(); face = hd[hd[:, 0] > w - 0.03][:, 1].min(); log("testata y", round(float(face), 3), "interruttore y", round(float(hd[:, 1].min()), 3))
bm = bmesh.new(); bm.from_mesh(p.data); uv = bm.loops.layers.uv.active
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, face + 0.012, 0), plane_no=(0, -1, 0), clear_outer=True)
side = max((f for f in bm.faces if f.normal.z < -0.9 and f.calc_center_median().z > p["braccio"]), key=lambda f: f.calc_area())
spot = sum((l[uv].uv for l in side.loops), Vector((0, 0))) / len(side.loops)
cap = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co.y - face - 0.012) < 1e-4 for v in e.verts)], sides=0)["faces"]
for f in cap:
    f.smooth = False
    for l in f.loops: l[uv].uv = spot
log("tappo", len(cap)); bm.to_mesh(p.data); bm.free()
bpy.data.objects.remove(high); bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "leve.blend")); log("fatto")
