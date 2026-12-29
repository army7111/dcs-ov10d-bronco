"""
Prepara l'impugnatura della barra dal modello generato: blender --background --python blender/scripts/prep_grip.py
Separa grilletto, trim, pulsante bombe e pulsante sterzo ruotino [NATOPS fig. 1-13], alleggerisce e trasferisce le texture.
Uscita: blender/import/impugnatura/impugnatura.blend (oggetti Grip_body, Grip_trigger, Grip_hat, Grip_bomb, Grip_nws; asse e
perno di ognuno nelle proprieta' "axis" e "pivot") e texture ov10d_grip_*.png.
Assi del file: muso verso -X, sinistra a -Y, z in su. Altezza 1.905 unita'.
"""
import bpy, bmesh, os, glob, time
import numpy as np
from math import radians
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
D = os.path.join(PROJECT, "blender", "import", "impugnatura"); TEX = os.path.join(PROJECT, "blender", "textures")
TRIS, SIZE = 11000, 2048
t0 = time.time()
if not glob.glob(os.path.join(D, "alta", "**", "*texture.fbx"), recursive=True) or not glob.glob(os.path.join(D, "low", "*.fbx")):
    raise SystemExit("MANCA l'originale ad alta risoluzione in " + D + "/alta e low" + ": non e' nella repo pubblica (docs/COMPILARE.md).\nIl pezzo pronto e' gia' in impugnatura.blend: questo script serve solo a rifarlo.")
def log(*a): print("GRIP %.0fs" % (time.time() - t0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p)
    o = next(x for x in bpy.data.objects if x not in before and x.type == 'MESH')
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world.identity(); return o
low = load(glob.glob(os.path.join(D, "low", "*.fbx"))[0])
high = load(glob.glob(os.path.join(D, "alta", "**", "*texture.fbx"), recursive=True)[0])
hm = high.data.materials[0]; nt = hm.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
src = {k: (bsdf.inputs[k].links[0].from_socket if bsdf.inputs[k].links else None) for k in ("Base Color", "Roughness", "Metallic")}

# --- assi dei tasti misurati sulla versione ad alta risoluzione
me = high.data; n = len(me.polygons)
C = np.empty(n * 3, np.float32); me.polygons.foreach_get("center", C); C = C.reshape(n, 3)
N = np.empty(n * 3, np.float32); me.polygons.foreach_get("normal", N); N = N.reshape(n, 3)
A = np.empty(n, np.float32); me.polygons.foreach_get("area", A)
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(n, 3, 2).mean(1) % 1
im = src["Base Color"].node.image; W, H = im.size
px = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(H, W, 4)
col = px[(uv[:, 1] * (H - 1)).astype(int), (uv[:, 0] * (W - 1)).astype(int), :3]
red = (col[:, 0] > 0.18) & (col[:, 0] > 2.2 * col[:, 1]) & (col[:, 0] > 2.2 * col[:, 2])
def unit(v): return v / np.linalg.norm(v)
def button(center):
    s = red & (np.linalg.norm(C - center, axis=1) < 0.09)
    ax = unit((N[s] * A[s, None]).sum(0)); t = C[s] @ ax; top = s.copy(); top[s] = t > t.max() - 0.012
    mid = C[top].mean(0)
    return Vector(ax), Vector(mid), float(np.percentile(t, 3) - mid @ ax)
bomb_ax, bomb_top, bomb_t = button(np.array((0.412, 0.027, 0.456)))
nws_ax, nws_top, nws_t = button(np.array((0.105, 0.195, 0.811)))
hc = np.array((0.32, 0.035, 0.755)); s = (np.linalg.norm(C - hc, axis=1) < 0.13) & (N @ np.array((0.9, 0.0, 0.44)) > 0.1) & ~red
hat_ax = unit((N[s] * A[s, None]).sum(0)); t = C[s] @ hat_ax; tip = C[s][t > t.max() - 0.01].mean(0)
# asse del cono: retta per i centri delle sezioni circolari, ripetuta finche' si assesta
def sections(ax, tip):
    u = unit(np.cross(ax, (0.0, 0.0, 1.0))); w = np.cross(ax, u); near = (np.linalg.norm(C - tip, axis=1) < 0.24) & ~red
    r_ = C[near] - tip; t_ = r_ @ ax; a_, b_ = r_ @ u, r_ @ w; rows = []
    for d in np.arange(0.015, 0.100, 0.006):
        q = (np.abs(t_ + d) < 0.004) & (np.hypot(a_, b_) < 0.05 + 1.0 * d)
        if q.sum() < 60: continue
        x, y = a_[q], b_[q]; k = np.linalg.lstsq(np.c_[2 * x, 2 * y, np.ones(len(x))], x * x + y * y, rcond=None)[0]
        rad = np.sqrt(k[2] + k[0] ** 2 + k[1] ** 2); rows.append((d, rad, *(tip + u * k[0] + w * k[1] - ax * d)))
    return np.array(rows)
for _ in range(6):
    R_ = sections(hat_ax, tip); cs = R_[:, 2:]; m0 = cs.mean(0); v = np.linalg.svd(cs - m0)[2][0]; v = v if v @ hat_ax > 0 else -v
    hat_ax = unit(0.5 * hat_ax + 0.5 * v); tip = m0 + hat_ax * ((tip - m0) @ hat_ax)
log("asse cono", hat_ax.round(3), "punta", tip.round(3)); log("sezioni", [(round(float(r[0]), 3), round(float(r[1]), 3)) for r in sections(hat_ax, tip)])
# fronte del corpo ai lati del grilletto: e' la linea lungo cui staccarlo
from mathutils.bvhtree import BVHTree
bv = BVHTree.FromObject(high, bpy.context.evaluated_depsgraph_get()); front = []
for z in np.arange(0.17, 0.50, 0.03):
    xs = [h[0].x for y in (-0.075, 0.075) for h in (bv.ray_cast(Vector((-1, y, float(z))), Vector((1, 0, 0))),) if h[0]]
    front.append((min(xs), float(z)))
log("fronte corpo", [(round(x, 3), round(z, 2)) for x, z in front])
hat_ax, tip = Vector(hat_ax), Vector(tip)
HAT_D, HAT_R = 0.095, 0.150

# --- tagli booleani
bm = bmesh.new(); bm.from_mesh(low.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(low.data); bm.free()
bpy.context.view_layer.objects.active = low
m = low.modifiers.new("d", 'DECIMATE'); m.ratio = min(1.0, TRIS / len(low.data.polygons)); bpy.ops.object.modifier_apply(modifier="d")
def mesh_obj(name, bm_):
    me_ = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(me_); bm_.free()
    o = bpy.data.objects.new(name, me_); bpy.context.scene.collection.objects.link(o); return o
def cyl(name, base, ax, r, h=0.4):
    b_ = bmesh.new(); bmesh.ops.create_cone(b_, cap_ends=True, segments=32, radius1=r, radius2=r, depth=h)
    b_.transform(Matrix.Translation(base + ax * (h / 2)) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()); return mesh_obj(name, b_)
def prism(name, poly, y0, y1):
    b_ = bmesh.new(); a = [b_.verts.new((x, y0, z)) for x, z in poly]; c = [b_.verts.new((x, y1, z)) for x, z in poly]; k = len(poly)
    b_.faces.new(a); b_.faces.new(c[::-1])
    for i in range(k): b_.faces.new((a[i], a[(i + 1) % k], c[(i + 1) % k], c[i]))
    return mesh_obj(name, b_)
def boolean(o, cutter, op):
    bpy.context.view_layer.objects.active = o; m_ = o.modifiers.new("b", 'BOOLEAN'); m_.object = cutter; m_.operation = op; m_.solver = 'EXACT'; bpy.ops.object.modifier_apply(modifier="b")
parts = []
def split(name, cutter, ax, base, deep):
    """stacca dal corpo cio' che sta nel cutter; il fondo del pezzo rientra di 'deep' cosi' muovendosi non apre fessure"""
    p = low.copy(); p.data = low.data.copy(); p.name = p.data.name = name; bpy.context.scene.collection.objects.link(p)
    boolean(p, cutter, 'INTERSECT'); boolean(low, cutter, 'DIFFERENCE')
    k = 0
    for v in p.data.vertices:
        if abs((v.co - base).dot(ax)) < 1e-4: v.co -= ax * deep; k += 1
    bpy.data.objects.remove(cutter); p["axis"], p["pivot"] = ax[:], base[:]; parts.append(p); log(name, "facce", len(p.data.polygons), "fondo", k)
b0 = nws_top + nws_ax * (nws_t - 0.004); split("Grip_nws", cyl("c", b0, nws_ax, 0.062), nws_ax, b0, 0.03)
b0 = bomb_top + bomb_ax * (bomb_t - 0.004); split("Grip_bomb", cyl("c", b0, bomb_ax, 0.070), bomb_ax, b0, 0.03)
b0 = tip - hat_ax * HAT_D; split("Grip_hat", cyl("c", b0, hat_ax, HAT_R), hat_ax, b0, 0.02)
poly = [(x + 0.004, z) for x, z in front if z < 0.475][::-1]
split("Grip_trigger", prism("c", poly + [(-0.40, poly[-1][1]), (-0.40, poly[0][1])], -0.05, 0.05), Vector((-1, 0, 0)), Vector((9, 0, 0)), 0.0)
parts[-1]["axis"] = (0.0, 1.0, 0.0); parts[-1]["pivot"] = (-0.285, 0.0, 0.47)
low.name = low.data.name = "Grip_body"; allp = [low] + parts

# --- un solo spazio texture per tutti i pezzi, poi cottura
lm = bpy.data.materials.new("OV10_Grip"); lm.use_nodes = True; tn = lm.node_tree.nodes.new("ShaderNodeTexImage"); lm.node_tree.nodes.active = tn
bpy.ops.object.select_all(action='DESELECT')
for o in allp:
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name="UVMap"); o.data.materials.clear(); o.data.materials.append(lm); o.select_set(True)
    for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
    o.data.set_sharp_from_angle(angle=0.75)
bpy.context.view_layer.objects.active = low
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003); bpy.ops.object.mode_set(mode='OBJECT')
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = 0.008; b.max_ray_distance = 0.02; b.margin = 8
em = nt.nodes.new("ShaderNodeEmission")
def bake(kind, name=None):
    img = bpy.data.images.new("b_" + (name or kind), SIZE, SIZE, alpha=True)
    if name != "Base Color": img.colorspace_settings.name = 'Non-Color'
    img.generated_color = (0, 0, 0, 0); tn.image = img
    if name:
        for l in list(em.inputs["Color"].links): nt.links.remove(l)
        if src[name]: nt.links.new(src[name], em.inputs["Color"])
        else: v = bsdf.inputs[name].default_value; em.inputs["Color"].default_value = (v, v, v, 1)
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    else: nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    for i, o in enumerate(allp):
        bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
        b.use_clear = (i == 0); bpy.ops.object.bake(type=kind)
    a = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(a); log("cotto", name or kind); return a.reshape(SIZE, SIZE, 4)
cc, rou, met, nor = bake('EMIT', "Base Color"), bake('EMIT', "Roughness"), bake('EMIT', "Metallic"), bake('NORMAL')
def save(name, rgb, nc):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
    if nc: img.colorspace_settings.name = 'Non-Color'
    o = np.ones((SIZE, SIZE, 4), np.float32); o[:, :, :3] = rgb; img.pixels.foreach_set(o.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png"); img.file_format = 'PNG'; img.save(); img.use_fake_user = True; return img
hit = cc[:, :, 3:4] > 0.5
di = save("ov10d_grip_diff", np.where(hit, cc[:, :, :3], 0.05), False)
r = np.where(hit[:, :, 0], rou[:, :, 0], 0.5); mt = np.where(hit[:, :, 0], met[:, :, 0], 0.0)
save("ov10d_grip_roughmet", np.stack([np.ones_like(r), r, mt], 2), True)
nn = np.where(hit, nor[:, :, :3], (0.5, 0.5, 1.0)); nn[:, :, 1] = 1 - nn[:, :, 1]; save("ov10d_grip_normal", nn, True)
tn.image = di; lb = lm.node_tree.nodes["Principled BSDF"]; lm.node_tree.links.new(tn.outputs["Color"], lb.inputs["Base Color"]); lb.inputs["Roughness"].default_value = 0.35
bpy.data.objects.remove(high); bpy.data.orphans_purge(do_recursive=True)
log("triangoli", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in allp})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "impugnatura.blend"))
# --- anteprima: montata e con i pezzi allontanati
w = bpy.data.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.7, 0.75, 0.8, 1); sc.world = w
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = sc.render.resolution_y = 800
sun = bpy.data.objects.new("S", bpy.data.lights.new("S", 'SUN')); sun.data.energy = 3; sun.rotation_euler = (0.8, 0.5, 0.5); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
def shot(name, d, sz, z):
    d = Vector(d).normalized(); cam.data.ortho_scale = sz; cam.location = d * 5 + Vector((0, 0, z)); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(D, "vista_" + name + ".png"); bpy.ops.render.render(write_still=True)
shot("intera", (0.6, 0.8, 0.25), 2.1, 0); shot("testa", (0.8, 0.5, 0.3), 1.1, 0.55)
for o in parts: o.location = Vector(o["axis"]) * 0.22 if o.name != "Grip_trigger" else Vector((-0.2, 0, -0.05))
shot("staccati", (0.8, 0.5, 0.3), 1.4, 0.55); shot("staccati_lato", (0, 1, 0), 1.4, 0.45)
log("fatto")
