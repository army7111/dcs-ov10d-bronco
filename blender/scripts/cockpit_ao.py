"""
Ombre di contatto dell'abitacolo: occlusione ambientale calcolata con Cycles in ov10d_cpt_lightmap.png, sulla seconda mappatura
"LightMap" di ogni oggetto [manuale del plugin ED, "LightMap (Unic AO)"]. Le parti mobili non lasciano ombra su quelle fisse.
Due calcoli:
  - contatto: occlusione entro DIST, per strumenti, pannelli e scritte, che devono restare leggibili di giorno
  - cielo: quanta luce del cielo arriva davvero, per vasca, sedili, telai, leve e pedaliera. DCS da' alla luce diffusa un solo colore per ogni direzione, preso
    dal cubo fotografato all'altezza dell'occhio (Bazar/shaders/deferred/environmentCube.hlsl e shadingCockpit.hlsl): verso l'alto li' si vede l'84% di
    cielo, dal pavimento 1-14% (misurato con raggi sul modello). Senza questa mappa il pavimento in ombra prende tutto il cielo e diventa blu.
"""
import bpy, os, re, time
import numpy as np
NAME, UV, SIZE, DIST = "ov10d_cpt_lightmap", "LightMap", 4096, 0.30
RHO = 0.19                  # riflettanza media delle superfici grandi: media lineare delle texture della vasca e della tela 0.18-0.21
SUN = 1.5                   # sole rimbalzato dalle pareti, in volte il cielo rimbalzato [STIMA: a 5 il cuscino tornava chiaro come prima; un conto a raggi a parte vuole circa 0.5 sui cuscini e 0.36 sulle pareti, la mappa da 0.50 e 0.14-0.29]
FLOOR = 0.10                # sotto non si scende [STIMA]
READ = r"(Face|N|Drum|BDHI|HSI|ADI|RALT|Slip_tube|Standby_compass|Gunsight|Lamp)_"
SKY = {"CPT_Tub", "CPT_Cloth", "CPT_Web", "OV10_Seat", "OV10_Pedal", "OV10_Levers", "OV10_Grip", "OV10_Paint"}
DEEP = r"(Pedal_[LR]_|Pedal_r|Tub_heel|Stick_|Foot_|Relief_tube)"      # stanno sul fondo: a meta' strada restavano strisce chiare e blu sul pavimento scuro


def kind(o, m):
    """0 = solo contatto (si legge), 1 = luce del cielo, 2 = manopole, levette e cornici: a meta' strada"""
    from objects_custom_props import get_edm_props
    if re.match(READ, o.name): return 0
    if m in SKY or re.match(DEEP, o.name): return 1                           # prima dell'argomento: i cuscini hanno 331 e 335 solo per la targhetta cucita sopra
    return 2 if m == "CPT_Parts" and (get_edm_props(o).EMISSIVE_ARG < 0 or any(x and x.name in SKY for x in o.data.materials)) else 0


def moving(o):
    while o:
        if o.animation_data and o.animation_data.action:
            return True
        o = o.parent
    return False


def merged(name, objs):
    """copia unica di piu' oggetti in coordinate del mondo; l'ordine degli spigoli resta quello degli originali"""
    V, LV, PS, PT, SM, nv, nl = [], [], [], [], [], 0, 0
    for o in objs:
        me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
        M = np.array(o.matrix_world, np.float32); V.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        a = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", a); LV.append(a + nv)
        a = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", a); PS.append(a + nl)
        a = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", a); PT.append(a)
        a = np.empty(len(me.polygons), bool); me.polygons.foreach_get("use_smooth", a); SM.append(a)
        nv += len(me.vertices); nl += len(me.loops)
    me = bpy.data.meshes.new(name)
    me.vertices.add(nv); me.loops.add(nl); me.polygons.add(sum(map(len, PS)))
    me.vertices.foreach_set("co", np.concatenate(V).ravel()); me.loops.foreach_set("vertex_index", np.concatenate(LV))
    me.polygons.foreach_set("loop_start", np.concatenate(PS)); me.polygons.foreach_set("loop_total", np.concatenate(PT))
    me.polygons.foreach_set("use_smooth", np.concatenate(SM)); me.update(calc_edges=True); me.set_sharp_from_angle(angle=0.7)
    me.uv_layers.new(name=UV)
    K = []
    for o in objs:
        t = np.array([kind(o, m.name if m else "") for m in o.data.materials] or [0], np.int32)
        a = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("material_index", a); K.append(t[np.minimum(a, len(t) - 1)])
    me["kind"] = np.concatenate(K).tolist()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def whole_cloth(J, group):
    """tela dei cuscini: le grinze sparpaglierebbero le facce in isole minuscole con aloni; qui tiene la sua mappatura continua, alla densita' media delle altre"""
    me = J.data; n = len(me.loops); uv = np.empty(n * 2, np.float32); ly = me.uv_layers[UV].data; ly.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    hit = np.zeros(n, bool); own = np.zeros((n, 2), np.float32); k = 0
    for o in group:
        c = [i for i, m in enumerate(o.data.materials) if m and m.name == "CPT_Cloth"]
        if c:
            u = o.data.uv_layers["UVMap"].data
            for p in o.data.polygons:
                if p.material_index in c:
                    for i in p.loop_indices: hit[k + i] = True; own[k + i] = u[i].uv
        k += len(o.data.loops)
    if not hit.any(): return
    st = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", st)
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", tot)
    ar = np.empty(len(me.polygons), np.float32); me.polygons.foreach_get("area", ar)
    nx = np.arange(n) + 1; nx[st + tot - 1] = st
    def size(q): return np.abs(np.add.reduceat(q[:, 0] * q[nx, 1] - q[nx, 0] * q[:, 1], st)) / 2
    f = hit[st]; uv[hit] = own[hit] * np.sqrt((size(uv)[~f].sum() / ar[~f].sum()) / (size(own)[f].sum() / ar[f].sum()))
    ly.foreach_set("uv", uv.ravel())


def fill(c, got, J):
    """texel senza calcolo. Le facce piu' strette di un texel (nervature dei pedali, rivetti) non ne coprono nessuno e pescavano il fondo bianco: prendono il valore
    della faccia calcolata piu' vicina nello spazio, dello stesso tipo e rivolta dalla stessa parte. Poi 3 texel di bordo; il resto si riempie per le mipmap"""
    from mathutils.kdtree import KDTree
    P, N, T, X = [], [], [], []
    w = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)], np.float32) / 6
    for o in J:
        me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[UV].data.foreach_get("uv", u)
        a = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", a); P.append(v.reshape(-1, 3)[a].reshape(-1, 3, 3).mean(1))
        me.loop_triangles.foreach_get("loops", a); x = (np.einsum("kj,njc->nkc", w, u.reshape(-1, 2)[a].reshape(-1, 3, 2)) * SIZE).astype(np.int32).clip(0, SIZE - 1)
        X.append(x[:, :, 1] * SIZE + x[:, :, 0]); b = np.empty(n * 3, np.float32); me.loop_triangles.foreach_get("normal", b); N.append(b.reshape(-1, 3))
        a = np.empty(n, np.int32); me.loop_triangles.foreach_get("polygon_index", a); T.append(np.array(me["kind"], np.int32)[a])
    P, N, T, X = map(np.concatenate, (P, N, T, X)); g = got.ravel()[X]; k = g.sum(1); ok = k > 0
    val = (c.ravel()[X] * g).sum(1) / np.maximum(k, 1); lost = np.nonzero(~ok)[0]; far = 0
    tree = {}
    for q in range(3):
        i = np.nonzero(ok & (T == q))[0]; tree[q] = KDTree(len(i))
        for j in i: tree[q].insert(P[j], j)
        tree[q].balance()
    for t in lost:
        near = tree[T[t]].find_n(P[t], 24); j = next((j for _, j, d in near if N[j] @ N[t] > 0.5), near[0][1]); far = max(far, near[0][2]); val[t] = val[j]
    x = X[lost].ravel(); s = np.bincount(x, np.repeat(val[lost], X.shape[1]), SIZE * SIZE); m = np.bincount(x, minlength=SIZE * SIZE) > 0
    c.ravel()[m] = (s[m] / np.bincount(x, minlength=SIZE * SIZE)[m]); got.ravel()[m] = True
    print("AO facce senza texel %d su %d, la piu' vicina entro %.0f mm" % (len(lost), len(T), 1000 * far))
    for _ in range(3):
        s, m = np.zeros_like(c), np.zeros_like(c); p, h = np.pad(c * got, 1), np.pad(got.astype(np.float32), 1)
        for i in range(3):
            for j in range(3): s += p[i:i + SIZE, j:j + SIZE]; m += h[i:i + SIZE, j:j + SIZE]
        new = ~got & (m > 0); c[new] = s[new] / m[new]; got |= new
    lv = [(c * got, got.astype(np.float32))]        # media dei soli texel buoni a ogni livello, poi si scende
    while lv[-1][0].shape[0] > 1: lv.append(tuple(a.reshape(a.shape[0] // 2, 2, -1, 2).mean((1, 3)) for a in lv[-1]))
    f = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)
    for s, m in lv[-2::-1]: f = np.where(m > 0, s / np.maximum(m, 1e-6), f.repeat(2, 0).repeat(2, 1))
    c[~got] = f[~got]


def bake(tex_dir, samples=96):
    t0 = time.time(); sc = bpy.context.scene; sc.frame_set(100); bpy.context.view_layer.update()
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.polygons and not any(m and "Glass" in m.name for m in o.data.materials)]
    for o in objs:
        if o.data.users > 1: o.data = o.data.copy()
    fixed, mob = [o for o in objs if not moving(o)], [o for o in objs if moving(o)]
    A, B = merged("AO_fixed", fixed), merged("AO_moving", mob)
    mat = bpy.data.materials.new("AO_tmp"); mat.use_nodes = True
    img = bpy.data.images.new(NAME, SIZE, SIZE, alpha=False); img.colorspace_settings.name = 'Non-Color'; img.generated_color = (1, 1, 1, 1)
    tn = mat.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img; mat.node_tree.nodes.active = tn
    bpy.ops.object.select_all(action='DESELECT')
    for o in (A, B): o.data.materials.append(mat); o.select_set(True)
    bpy.context.view_layer.objects.active = A
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, margin_method='ADD', island_margin=0.00035, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT'); whole_cloth(A, fixed); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin_method='ADD', margin=0.00035, rotate=False, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT'); print("AO mappatura %.0fs" % (time.time() - t0), len(A.data.polygons), len(B.data.polygons), flush=True)
    for J, group in ((A, fixed), (B, mob)):
        uv = np.empty(len(J.data.loops) * 2, np.float32); J.data.uv_layers[UV].data.foreach_get("uv", uv); k = 0
        for o in group:
            n = len(o.data.loops) * 2
            if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
            act = o.data.uv_layers.active_index; ly = o.data.uv_layers.get(UV) or o.data.uv_layers.new(name=UV, do_init=False)
            ly.data.foreach_set("uv", uv[k:k + n]); k += n; o.data.uv_layers.active_index = act
    keep = {o: o.hide_render for o in bpy.data.objects if o not in (A, B)}
    for o in bpy.data.objects: o.hide_render = o not in (A, B)
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            p.compute_device_type = kind; p.get_devices(); gpu = [d for d in p.devices if d.type == kind]
            if gpu:
                for d in p.devices: d.use = d.type == kind
                break
        except TypeError: gpu = []
    eng = sc.render.engine; sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU' if gpu else 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    if not sc.world: sc.world = bpy.data.worlds.new("W")
    sc.world.light_settings.distance = DIST
    b = sc.render.bake; b.margin = 0;             # il bordo lo mette fill(): quello di Blender finiva sulle isole accanto, di altro tipo
    b.use_selected_to_active = False
    for J, vis in ((A, (A,)), (B, (A, B))):
        for o in (A, B): o.hide_render = o not in vis
        bpy.ops.object.select_all(action='DESELECT'); J.select_set(True); bpy.context.view_layer.objects.active = J
        b.use_clear = False; bpy.ops.object.bake(type='AO')
        print("AO calcolata %.0fs" % (time.time() - t0), sc.cycles.device, flush=True)
    def grey(im):
        a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(SIZE, SIZE, 4)[:, :, 0].copy()
    c = grey(img); print("AO media %.2f, minimo %.2f" % (c.mean(), c.min()))
    c = 0.20 + 0.80 * c ** 0.8                      # nessun angolo del tutto nero: le pareti grigie rimandano luce [STIMA]
    # luce del cielo: cielo bianco uniforme, diretta e rimbalzata. Il sole, preso in media da tutte le direzioni, rimbalza come il cielo ma SUN volte piu' forte
    w, old = bpy.data.worlds.new("Cielo"), sc.world
    w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 1.0
    sc.world, sc.cycles.samples, sc.cycles.diffuse_bounces, sc.cycles.max_bounces = w, 8 * samples, 4, 4
    tmp, light = [], {}
    for part in ("DIRECT", "INDIRECT"):
        ms = []
        for q in range(3):                          # una immagine per ogni tipo di superficie; -1 = texel di un altro tipo
            m = bpy.data.materials.new("AO_cielo"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); tmp.append(m)
            d, u, t = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexImage")
            d.inputs["Color"].default_value = (RHO, RHO, RHO, 1); nt.links.new(d.outputs[0], u.inputs[0])
            t.image = bpy.data.images.new("AO_%s_%d" % (part, q), SIZE, SIZE, alpha=False, float_buffer=True, is_data=True)
            t.image.pixels.foreach_set(np.full(SIZE * SIZE * 4, -1, np.float32)); nt.nodes.active = t; ms.append(m); light[part, q] = t.image
        for J in (A, B):
            J.data.materials.clear()
            for m in ms: J.data.materials.append(m)
            J.data.polygons.foreach_set("material_index", np.array(J.data["kind"], np.int32))
        for J, vis in ((A, (A,)), (B, (A, B))):
            for o in (A, B): o.hide_render = o not in vis
            bpy.ops.object.select_all(action='DESELECT'); J.select_set(True); bpy.context.view_layer.objects.active = J
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={part})
        print("cielo %s %.0fs" % (part, time.time() - t0), flush=True)
    got = np.max([grey(light["DIRECT", q]) for q in range(3)], 0) >= 0
    for q, half in ((1, 0.0), (2, 0.5)):
        d, r = grey(light["DIRECT", q]), grey(light["INDIRECT", q]); hit = d >= 0
        v = np.clip(d + (1 + SUN) * np.maximum(r, 0), FLOOR, 1)
        print("CIELO tipo", q, "texel %.0f%%" % (100 * hit.mean()), "diretta", np.percentile(d[hit], (10, 50, 90)).round(3), "con i rimbalzi", np.percentile(v[hit], (10, 50, 90)).round(3))
        c[hit] = v[hit] if q == 1 else c[hit] * (half + (1 - half) * v[hit])
    fill(c, got, (A, B)); print("mappa riempita %.0fs" % (time.time() - t0), flush=True)
    sc.world = old; bpy.data.worlds.remove(w)
    for im in light.values(): bpy.data.images.remove(im)
    for J in (A, B): J.data.materials.clear()
    for m in tmp: bpy.data.materials.remove(m)
    a = np.ones((SIZE, SIZE, 4), np.float32); a[:, :, :3] = c[:, :, None]
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = os.path.join(tex_dir, NAME + ".png"); img.file_format = 'PNG'; img.save(); img.use_fake_user = True
    sc.render.engine = eng
    for o in (A, B):
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    bpy.data.materials.remove(mat)
    for o, h in keep.items(): o.hide_render = h
    return img


def preview(img, strength=0.75):
    """solo per i render di Blender: scurisce il colore dove l'ombra e' piu' forte (in DCS agisce sulla luce ambiente)"""
    for mat in bpy.data.materials:
        if not mat.use_nodes or "Glass" in mat.name or mat.users == 0: continue
        nt = mat.node_tree; bs = nt.nodes.get("Principled BSDF")
        if not bs: continue
        uv, tx, mx = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMix")
        uv.uv_map = UV; tx.image = img; nt.links.new(uv.outputs[0], tx.inputs[0]); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        ci = [s for s in mx.inputs if s.type == 'RGBA']; mx.inputs[0].default_value = strength; s = bs.inputs["Base Color"]
        if s.links: nt.links.new(s.links[0].from_socket, ci[0])
        else: ci[0].default_value = s.default_value
        nt.links.new(tx.outputs[0], ci[1]); nt.links.new([o for o in mx.outputs if o.type == 'RGBA'][0], s)
