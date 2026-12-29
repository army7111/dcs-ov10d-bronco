"""
Carichi esterni dell'OV-10D che DCS non ha: serbatoi, gondola SUU-11A/A, contenitore GPU-2/A, CBU-55/B con la sua submunizione (un file EDM ciascuno, origine nel punto d'attacco).

Uso:
    blender --background --python blender/scripts/build_stores.py [-- cartella per salvare i .blend di controllo, o "-" [nomi dei soli carichi da rifare]]

Da 200 m in poi c'e' la versione _lod1 (file .lods accanto).

Fonti: capacita' NATOPS NAVAIR 01-OV10D-1 fig. 1-31 e tavola FO-5. Serbatoio alare da 100 galloni: pianta di fig. 1-1 (n. 37, 74.3 px/m) e fianco e
fronte di fig. 1-6: muso s 3.28, coda s 6.80, diametro 0.455-0.47, tre alette esagonali (due orizzontali, apertura 0.74 m, e una ventrale).
Assetto: parallelo alla fusoliera, cioe' 3 gradi a muso basso rispetto all'ala (incidenza alare NR70H-570 A3-4; il fianco di fig. 1-6 misura 4 +-1).
Aero 1C / FPU-3/A da 150 galloni: disegno Douglas quotato in tailspintopics.blogspot.com (31/7/2011): lunghezza 179.36 in, diametro 21.5 in, golfari a 30 in;
profilo e alette letti sullo stesso disegno. Sull'OV-10 le alette sono due, orizzontali [modello in scala ResKit RSU48-0411 "for OV-10A/D", solo confronto visivo].
Gondola SUU-11: 85 x 12 in, 1500 colpi [T.O. 1L-2A-1, chancefac.net]. CBU-55/B: 2.20 m, diametro 0.356, apertura alette 0.719 [aviationsmilitaires.net].
BLU-73: 27.4 x 13.6 in [designation-systems.net]. GPU-2/A: forma, texture e fonti in gpu2a.py.
STIME: serbatoio USAF da 230 galloni, senza alette: rapporto fra lunghezza e diametro dalla foto del ResKit RSU48-0359, misure dal volume dichiarato;
forma delle punte di SUU-11 e CBU-55; colori, giunti, tappo e golfari.
"""
import bpy, os, sys
import numpy as np
from math import pi, sin, cos, radians
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import gpu2a, muzzle_flash

SHAPES = os.path.join(bx.PROJECT, "mod", "OV-10D", "Shapes")
TEX = os.path.join(bx.PROJECT, "blender", "textures")       # PNG sorgenti; nella mod vanno i DDS (tools/make_dds.py)
# profilo dal fianco di fig. 1-6: (frazione della lunghezza, frazione del raggio massimo)
PROFILE = ((0.0, 0.03), (0.008, 0.17), (0.03, 0.36), (0.083, 0.66), (0.135, 0.80), (0.195, 0.90), (0.28, 1.0), (0.45, 1.0), (0.62, 1.0),
           (0.70, 0.92), (0.77, 0.79), (0.845, 0.57), (0.93, 0.27), (1.0, 0.03))
# aletta: (frazione della lunghezza, distanza dall'asse in metri) dalla pianta di fig. 1-1
FIN = ((0.840, 0.08), (0.898, 0.37), (0.960, 0.37), (1.0, 0.06), (0.985, 0.012), (0.84, 0.012))
P1C = ((0.0, 0.02), (0.012, 0.13), (0.03, 0.24), (0.061, 0.39), (0.12, 0.64), (0.208, 0.87), (0.30, 0.97), (0.42, 1.0), (0.52, 0.965), (0.593, 0.90),
       (0.70, 0.76), (0.823, 0.55), (0.90, 0.34), (0.96, 0.17), (1.0, 0.03))
P230 = ((0.0, 0.05), (0.02, 0.14), (0.08, 0.38), (0.15, 0.64), (0.22, 0.86), (0.30, 1.0), (0.50, 1.0), (0.70, 1.0), (0.82, 0.92), (0.90, 0.72), (0.96, 0.44), (1.0, 0.06))
P11 = ((0.0, 0.42), (0.004, 0.46), (0.06, 0.66), (0.12, 0.83), (0.18, 0.95), (0.23, 1.0), (0.50, 1.0), (0.78, 1.0), (0.86, 0.90), (0.94, 0.66), (0.99, 0.40), (1.0, 0.30))
P55 = ((0.0, 0.10), (0.01, 0.34), (0.03, 0.60), (0.06, 0.82), (0.10, 0.95), (0.14, 1.0), (0.50, 1.0), (0.84, 1.0), (0.90, 0.93), (0.96, 0.78), (0.995, 0.66), (1.0, 0.55))
P73 = ((0.0, 0.30), (0.02, 0.95), (0.04, 1.0), (0.50, 1.0), (0.96, 1.0), (0.98, 0.95), (1.0, 0.30))
# aletta dell'Aero 1C, uguale a quella da 300 galloni (apertura 35.06 in): bordo d'attacco a freccia, estremita' dritta
FIN1C = ((0.831, 0.12), (0.888, 0.445), (0.957, 0.445), (0.957, 0.05), (0.94, 0.03), (0.835, 0.03))
FIN55 = ((0.80, 0.10), (0.87, 0.3595), (0.985, 0.3595), (0.985, 0.05), (0.90, 0.03), (0.81, 0.03))
SIDES, TEE, CROSS = ((1, 0), (-1, 0)), ((1, 0), (-1, 0), (0, -1)), ((.7071, .7071), (-.7071, .7071), (.7071, -.7071), (-.7071, -.7071))
# nome del file, lunghezza m, diametro m, litri dichiarati (0 = non e' un serbatoio), attacco (frazione della lunghezza), assetto a muso basso (gradi), profilo, aletta, direzioni delle alette, texture
TANKS = (("ov10_tank_150gal", 4.556, 0.546, 568.0, 0.42, 0.0, P1C, FIN1C, SIDES, "ov10_tank"),        # FPU-3/A (o Aero 1C), stazione 3
         ("ov10_tank_230gal", 3.20, 0.680, 871.0, 0.47, 0.0, P230, None, (), "ov10_tank"),              # USAF, stazione 3
         ("ov10_tank_100gal", 3.53, 0.457, 379.0, 0.501, 3.0, PROFILE, FIN, TEE, "ov10_tank"),          # P/N 8478-16100-1, piloni alari
         ("ov10_suu11", 2.159, 0.305, 0.0, 0.47, 0.0, P11, None, (), "ov10_store"),
         ("ov10_gpu2a", gpu2a.LENGTH, gpu2a.DIAM, 0.0, gpu2a.AT, 0.0, gpu2a.PROFILE, None, (), "ov10_gpu2a"),
         ("ov10_cbu55", 2.20, 0.356, 0.0, 0.42, 0.0, P55, FIN55, CROSS, "ov10_store"),
         ("ov10_blu73", 0.696, 0.345, 0.0, 0.50, 0.0, P73, None, (), "ov10_store"))


def rows(P):
    """profilo infittito con una spline che non supera mai il raggio massimo"""
    out = bx.resample([list(p) for p in P], 3)
    return [(t, min(max(r, 0.03), 1.0)) for t, r in out]


def volume(P, L, D):
    v, q = 0.0, rows(P)
    for (t0, r0), (t1, r1) in zip(q, q[1:]):
        a, b = r0 * D / 2, r1 * D / 2
        v += pi * (t1 - t0) * L * (a * a + a * b + b * b) / 3.0
    return v


def texture():
    """colore 1024x512: u lungo il serbatoio, v attorno (0.5 = dorso). Giunti, tappo, golfari, polvere, coda delle alette nell'ultima fascia"""
    import texture_paint
    H, W = 512, 1024
    y, x = np.mgrid[0:H, 0:W]
    u, v = (x + .5) / W, (y + .5) / H
    col = np.ones((H, W, 3)) * (0.42, 0.45, 0.44)
    n = np.sin(37 * u + 6.283 * v) * np.sin(6.283 * 3 * v + 1.0) + 0.6 * np.sin(91 * u + 6.283 * 2 * v)
    belly = np.cos(2 * pi * v)                        # 1 sul ventre, -1 sul dorso
    col *= (1 + 0.020 * n - 0.05 * np.clip(belly, 0, 1))[:, :, None]
    line = np.zeros((H, W))
    for q in (0.195, 0.33, 0.67, 0.80):               # giunti circolari
        line = np.maximum(line, np.clip(1.6 - np.abs(u - q) * W / 1.2, 0, 1))
    a, b = (u - 0.40) * 3.53, (v - 0.5) * 1.44         # metri dal tappo, sul dorso
    r = np.hypot(a, b)
    line = np.maximum(line, np.clip(1.5 - np.abs(r - 0.055) / 0.0025, 0, 1))
    line = np.maximum(line, np.clip(1.5 - np.abs(r - 0.030) / 0.0020, 0, 1))
    line[(np.abs(a) < 0.028) & (np.abs(b) < 0.004)] = 1
    streak = np.exp(-(b / 0.03) ** 2) * np.clip((a - 0.05) / 0.05, 0, 1) * np.exp(-np.clip(a, 0, 9) / 0.5)
    col *= (1 - 0.45 * line - 0.12 * streak)[:, :, None]
    texture_paint.save_image("ov10_tank_diff", np.clip(col, 0, 1).astype(np.float32), TEX)
    rm = np.stack([1 - 0.3 * line, 0.50 + 0.05 * n + 0.15 * line, np.zeros((H, W))], 2)
    texture_paint.save_image("ov10_tank_roughmet", np.clip(rm, 0, 1).astype(np.float32), TEX, non_color=True)


def store_texture():
    """verde oliva 1024x512 per gondola e bombe: banda gialla davanti (esplosivo), giunti, sportello delle munizioni"""
    import texture_paint
    H, W = 512, 1024
    y, x = np.mgrid[0:H, 0:W]
    u, v = (x + .5) / W, (y + .5) / H
    col = np.ones((H, W, 3)) * (0.235, 0.25, 0.165)
    n = np.sin(37 * u + 6.283 * v) * np.sin(6.283 * 3 * v + 1.0) + 0.6 * np.sin(91 * u + 6.283 * 2 * v)
    col *= (1 + 0.03 * n)[:, :, None]
    col[(u > 0.155) & (u < 0.185)] = (0.62, 0.47, 0.07)
    line = np.zeros((H, W))
    for q in (0.235, 0.50, 0.775): line = np.maximum(line, np.clip(1.6 - np.abs(u - q) * W / 1.2, 0, 1))
    for k in (0.36, 0.64):                                      # chiusure lungo i fianchi
        line = np.maximum(line, np.clip(1.6 - np.abs(v - k) * H / 1.2, 0, 1) * (u > 0.235) * (u < 0.775))
    col *= (1 - 0.5 * line)[:, :, None]
    col[(u > 0.985) & (v < 0.06)] = (0.05, 0.05, 0.052)        # angolo scuro: canne
    texture_paint.save_image("ov10_store_diff", np.clip(col, 0, 1).astype(np.float32), TEX)
    rm = np.stack([1 - 0.3 * line, 0.60 + 0.05 * n + 0.15 * line, np.zeros((H, W))], 2)
    texture_paint.save_image("ov10_store_roughmet", np.clip(rm, 0, 1).astype(np.float32), TEX, non_color=True)


def build(name, L, D, litres, at, nose_down, P, fin, dirs, tex_name, keep=None, far=False):
    """far: versione da lontano, 8 lati, profilo rado, senza golfari"""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mat = bx.make_material("OV10_Tank", (0.42, 0.45, 0.44), 0.0, 0.5)
    R, n = D / 2, 8 if far else 32
    # origine = punto d'attacco, sul dorso alla frazione "at"; x avanti
    v, f, uvs = [], [], []
    q = [P[k] for k in range(0, len(P), 2)] + ([P[-1]] if len(P) % 2 == 0 else []) if far else rows(P)
    for t, r in q:
        for i in range(n + 1):
            a = 2 * pi * i / n                        # da sotto, attorno
            v.append((at * L - t * L, r * R * sin(a), -R - r * R * cos(a)))
            uvs.append((0.002 + 0.996 * t, i / n))
    m = n + 1
    f = [(k * m + i, k * m + i + 1, (k + 1) * m + i + 1, (k + 1) * m + i) for k in range(len(q) - 1) for i in range(n)]
    for k, (t, r) in ((0, q[0]), (len(q) - 1, q[-1])):   # punte
        v.append((at * L - t * L + (0.004 if k == 0 else -0.004), 0, -R)); uvs.append((0.002 if k == 0 else 0.998, 0.5))
        f += [(len(v) - 1, k * m + i + 1, k * m + i) if k == 0 else (len(v) - 1, k * m + i, k * m + i + 1) for i in range(n)]
    for y_, z_ in dirs:                               # alette, spesse 8 mm
        o, d, w = len(v), Vector((0, y_, z_)), Vector((0, -z_, y_)) * 0.004
        for s in (1, -1):
            for t, dist in fin:
                p = Vector((at * L - t * L, 0, -R)) + d * dist + w * s * (0.35 if t in (fin[0][0], fin[3][0]) and dist > 0.05 else 1)
                v.append(tuple(p)); uvs.append((0.55 + 0.4 * (t - 0.84), 0.25 + 0.1 * dist))
        c = len(fin)
        f += [tuple(o + i for i in range(c)), tuple(o + c + i for i in reversed(range(c)))]
        f += [(o + i, o + c + i, o + c + (i + 1) % c, o + (i + 1) % c) for i in range(c)]
    if name == "ov10_suu11" and not far:              # sei canne a 5 cm dall'asse di rotazione, 8 cm fuori dalla carenatura [STIMA dalle foto]
        for i in range(6):
            o, cy, cz = len(v), 0.045 * sin(2 * pi * i / 6), -R - 0.045 * cos(2 * pi * i / 6)
            for x_ in (at * L + 0.08, at * L - 0.05):
                for j in range(8):
                    v.append((x_, cy + 0.0095 * sin(2 * pi * j / 8), cz + 0.0095 * cos(2 * pi * j / 8))); uvs.append((0.993, 0.03))
            f += [(o + j, o + (j + 1) % 8, o + 8 + (j + 1) % 8, o + 8 + j) for j in range(8)] + [tuple(o + j for j in range(8))]
    if name == "ov10_gpu2a": v, f, uvs = gpu2a.geometry(far)       # naso tagliato e canne: non e' un solido di rotazione
    for s in () if far or name in ("ov10_blu73", "ov10_gpu2a") else (-1, 1):       # golfari a 14 in
        o, x = len(v), s * 7 * 0.0254
        for h in (-0.02, 0.012):
            for i in range(10):
                v.append((x + 0.018 * cos(2 * pi * i / 10), 0.009 * sin(2 * pi * i / 10), h)); uvs.append((0.40, 0.5))
        f += [(o + i, o + (i + 1) % 10, o + 10 + (i + 1) % 10, o + 10 + i) for i in range(10)] + [tuple(o + 10 + i for i in range(10))]
    M = Matrix.Rotation(radians(nose_down), 4, 'Y')    # attorno all'attacco: muso in basso
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(M @ Vector(p)) for p in v], [], f)
    uv = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        uv.data[lp.index].uv = uvs[lp.vertex_index]
    # normali: verso l'esterno del corpo, delle alette e dei golfari
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if name == "ov10_gpu2a":                          # i dischi di volata sono facce isolate, che recalc gira a caso: guardano avanti, o DCS non li disegna
        bm.normal_update()
        for p in bm.faces:
            if p.normal.x < 0 and all(len(e.link_faces) == 1 for e in p.edges): p.normal_flip()
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=radians(40))
    body = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(body)
    me.materials.append(mat)
    zs, xs = [p.co.z for p in me.vertices], [p.co.x for p in me.vertices]
    nose = me.vertices[0].co
    print("TANK %s: lunghezza %.2f m, diametro %.3f m, corpo %.0f l (capacita' dichiarata %.0f l), x %.2f..%.2f, punto piu' basso %.2f, muso z %.3f, triangoli %d"
          % (name, L, D, volume(P, L, D) * 1000, litres, min(xs), max(xs), min(zs), nose.z, sum(len(p.vertices) - 2 for p in me.polygons)))
    from materials.materials import build_material_descriptions
    from materials.material_default import DefaultMaterial
    if keep and not far:
        nt = mat.node_tree
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images[tex_name + "_diff"]
        nt.links.new(t.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(keep, name + ".blend"), copy=True)
    descs = build_material_descriptions()
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    grp = nt.nodes.new(type=DefaultMaterial.node_group_name)
    grp.post_init(descs[DefaultMaterial.name])
    for img, sock in ((tex_name + "_diff", "Base Color"), (tex_name + "_roughmet", "RoughMet (Non-Color)")):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images[img]
        nt.links.new(tex.outputs["Color"], grp.inputs[sock])
    nt.links.new(grp.outputs[0], out.inputs["Surface"])
    if name == "ov10_suu11":                          # volata: connettore letto da gun_mount in Weapons.lua, asse x in avanti
        from objects_custom_props import get_edm_props
        get_edm_props(bx.connector("POINT_GUN", (at * L + 0.09, 0, -R))).SPECIAL_TYPE = 'CONNECTOR'
    if name == "ov10_gpu2a":
        from objects_custom_props import get_edm_props
        get_edm_props(bx.connector("POINT_GUN", gpu2a.MUZZLE_POS)).SPECIAL_TYPE = 'CONNECTOR'
    if name in ("ov10_suu11", "ov10_gpu2a"):          # vampa accesa da FireEffect di Weapons.lua, anche da lontano: di notte si vede
        muzzle_flash.images()
        muzzle_flash.add(*(("m134", name, (at * L + 0.09, 0, -R)) if name == "ov10_suu11" else ("m197", name, gpu2a.MUZZLE_POS)), muzzle_flash.POD_ARG)
        muzzle_flash.to_edm()
    path = os.path.join(SHAPES, name + ("_lod1" if far else "") + ".edm")
    res = bpy.ops.edm.export(filepath=path, check_existing=False)
    print("EXPORT", res, path, os.path.getsize(path) if os.path.exists(path) else "MISSING")
    bpy.data.materials.remove(mat)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = a[1:]
    if not only: texture()
    if not only or any(t[0] in only and t[9] == "ov10_store" for t in TANKS): store_texture()
    if not only or "ov10_gpu2a" in only: gpu2a.texture(TEX)
    for t in TANKS:
        if only and t[0] not in only: continue
        build(*t, keep=a[0] if a and a[0] != "-" else None)
        build(*t, far=True)
        with open(os.path.join(SHAPES, t[0] + ".lods"), "w", newline="\n") as f:          # forma dei .lods dei serbatoi di F-4E e A-6E
            f.write('model = {\n\tlods = {\n\t\t{ "%s.edm", 200.0 };\n\t\t{ "%s_lod1.edm", 20000.0 };\n\t};\n\tcollision_shell = "";\n}\n' % (t[0], t[0]))
