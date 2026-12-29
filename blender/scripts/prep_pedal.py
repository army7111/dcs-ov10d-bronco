"""
Prepara il pedale dal modello generato: blender --background --python blender/scripts/prep_pedal.py
Uscita: blender/import/pedale/pedale.blend con "Pedal_plate" (origine sull'asse della cerniera, x = avanti, z = su, unita' del modello)
e texture ov10d_pedal_*.png. Le gambe posteriori inventate dal generatore vengono tolte: il supporto e' in cockpit_tub.py.
"""
import bpy, bmesh, os, time
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
D = os.path.join(PROJECT, "blender", "import", "pedale"); TEX = os.path.join(PROJECT, "blender", "textures")
SIZE = 1024; t0 = time.time()
if not os.path.isfile(os.path.join(D, "alta", "modello_texture.fbx")):
    raise SystemExit("MANCA l'originale ad alta risoluzione in " + os.path.join(D, "alta") + ": non e' nella repo pubblica (docs/COMPILARE.md).\nIl pezzo pronto e' gia' in pedale.blend: questo script serve solo a rifarlo.")
def log(*a): print("PEDALE %.0fs" % (time.time() - t0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(D, "alta", "modello_texture.fbx"))
high = next(o for o in bpy.data.objects if o.type == 'MESH')
high.data.transform(high.matrix_world); high.parent = None; high.matrix_world.identity()
nt = high.data.materials[0].node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
src = {k: (bsdf.inputs[k].links[0].from_socket if bsdf.inputs[k].links else None) for k in ("Base Color", "Roughness", "Metallic")}
V = np.empty(len(high.data.vertices) * 3, np.float32); high.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
sc = bpy.context.scene
# dorso della piastra misurato sui montanti esterni, dove le gambe non arrivano; tutto cio' che sta dietro si toglie
zz = np.arange(-0.70, 0.93, 0.03); edge = np.abs(V[:, 0]) > 0.535
back = np.array([V[edge & (np.abs(V[:, 2] - z) < 0.02)][:, 1].max() for z in zz]); hz = V[(np.abs(V[:, 0]) > 0.575) & (V[:, 2] < -0.7)]
HY, HZ = float((hz[:, 1].min() + hz[:, 1].max()) / 2), float((hz[:, 2].min() + hz[:, 2].max()) / 2); log("cerniera y %.3f z %.3f" % (HY, HZ), "dorso", back[::6].round(2))
lim = np.interp(V[:, 2], zz, back + 0.012); bossy = HY + 0.115; lim = np.where(V[:, 2] < -0.70, bossy, lim); kill = V[:, 1] > lim
bm = bmesh.new(); bm.from_mesh(high.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(kill)[0]], context='VERTS'); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
# pezzi staccati rimasti dal taglio
seen, parts = set(), []
for v in bm.verts:
    if v in seen: continue
    st, comp = [v], []; seen.add(v)
    while st:
        q = st.pop(); comp.append(q)
        for e in q.link_edges:
            w = e.other_vert(q)
            if w not in seen: seen.add(w); st.append(w)
    parts.append(comp)
parts.sort(key=len, reverse=True); log("pezzi", [len(p) for p in parts[:6]])
bmesh.ops.delete(bm, geom=[v for p in parts for v in p if len(p) < 3000], context='VERTS')
uv = bm.loops.layers.uv.active; cap = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)["faces"]; cs = set(cap)
for f in cap:
    sp = next((l[uv].uv.copy() for v in f.verts for l in v.link_loops if l.face not in cs), None)
    for l in f.loops: l[uv].uv = sp if sp else (0.5, 0.5)
bmesh.ops.triangulate(bm, faces=cap); log("tappi", len(cap), "bordi aperti", sum(e.is_boundary for e in bm.edges)); bm.to_mesh(high.data); bm.free()
o = high.copy(); o.data = high.data.copy(); o.name = o.data.name = "Pedal_plate"; sc.collection.objects.link(o); low = [o]
bpy.context.view_layer.objects.active = o
m = o.modifiers.new("d", 'DECIMATE'); m.ratio = 4500 / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier="d"); log("facce", len(o.data.polygons))
lm = bpy.data.materials.new("OV10_Pedal"); lm.use_nodes = True; tn = lm.node_tree.nodes.new("ShaderNodeTexImage"); lm.node_tree.nodes.active = tn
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
save("ov10d_pedal_diff", np.where(hit, cc[:, :, :3], 0.6), False)
r = np.where(hit[:, :, 0], rou[:, :, 0], 0.5); mt = np.where(hit[:, :, 0], met[:, :, 0], 0.0)
save("ov10d_pedal_roughmet", np.stack([np.ones_like(r), r, mt], 2), True)
nn = np.where(hit, nor[:, :, :3], (0.5, 0.5, 1.0)); nn[:, :, 1] = 1 - nn[:, :, 1]; save("ov10d_pedal_normal", nn, True)
# --- fronte del modello (-y) verso il pilota (-x), origine sulla cerniera
from mathutils import Matrix
low[0].data.transform(Matrix.Rotation(-np.pi / 2, 4, 'Z') @ Matrix.Translation((0, -HY, -HZ)))
P_ = np.array([v.co for v in low[0].data.vertices]); log("min", P_.min(0).round(3), "max", P_.max(0).round(3))
bpy.data.objects.remove(high); bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "pedale.blend")); log("fatto")
