"""
Kit per livree, passo 2: il modello leggero da dipingere e le immagini. Lo chiama tools/kit_livree.py. Quattro usi:

    blender -b blender/ov10d_exterior.blend --python blender/scripts/kit_modello.py -- geometria DATI
        scrive DATI/geometria.npz: facce, UV e isole UV dei pezzi che usano le tre tavole, nella posizione in cui sono dipinti
    blender -b --factory-startup --python blender/scripts/kit_modello.py -- costruisci DATI KIT PNG
        scrive KIT/Blender/OV-10D_livrea.blend e .glb. PNG = cartella delle tre immagini, dentro KIT
    blender -b --factory-startup --python blender/scripts/kit_modello.py -- rendi DATI LAVORI.json
        rende il modello con altre immagini (guida, esempio, vernice normale)
    blender -b --factory-startup --python blender/scripts/kit_modello.py -- controlla CARTELLA
        riapre .blend e .glb di una copia del kit: le immagini si devono trovare

Il .blend nasce da un file vuoto e non da quello del progetto: cosi' non ci sono pilota, seggiolini, stiva e percorsi di nessuno.
"""
import json, os, sys
import bpy
import numpy as np

TAVOLE = ("OV10_Paint", "OV10_Paint_B", "OV10_Paint_C")
# oggetti che stanno a parte nel .blend: non si dipingono e coprirebbero il resto col pennello
RESTO = ("Gear", "MainWheel", "NoseWheel", "Prop_", "Spinner", "Exhaust", "Intake_L", "Intake_R", "Cockpit", "Gun_", "SeatRail", "CaseHole", "Static", "Wiper", "Turret", "Dispenser_cap", "Dispenser_plate", "Dispenser_screws", "HF_")
NON_RESTO = ("GearDoor",)


def opzioni():
    return sys.argv[sys.argv.index("--") + 1:]


# ---------------------------------------------------------------- 1. geometria
def isole(facce_v, facce_uv):
    """numero dell'isola UV di ogni faccia: facce vicine che hanno in comune un vertice con la stessa UV"""
    padre = list(range(len(facce_v)))

    def capo(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    visti = {}
    for f, (vv, uu) in enumerate(zip(facce_v, facce_uv)):
        for v, u in zip(vv, uu):
            k = (v, round(u[0], 5), round(u[1], 5))
            if k in visti:
                a, b = capo(visti[k]), capo(f)
                padre[a] = b
            else:
                visti[k] = f
    return [capo(i) for i in range(len(facce_v))]


def geometria(dati):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import texture_paint as tp
    ogg = sorted((o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0]
                  and (o.data.materials[0].name in TAVOLE or o.name in ("Canopy", "Nose_lamp_glass") or (o.name.startswith("CanopyDoor") and o.name.endswith("_glass")))), key=lambda o: o.name)
    nomi, out, base, ultima = [], {k: [] for k in ("co", "nv", "dim", "uv", "nrm", "ogg", "mat", "isola", "liscia")}, 0, 0
    for o in ogg:
        me = o.data
        M = np.array(tp.rest_world(o))
        R = np.linalg.inv(M[:3, :3]).T
        co = np.array([v.co[:] for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
        dim = np.array([len(p.vertices) for p in me.polygons], np.int32)
        nv = np.array([l.vertex_index for l in me.loops], np.int32)
        uv = np.array([d.uv[:] for d in me.uv_layers.active.data], np.float32)
        cn = np.array([n.vector[:] for n in me.corner_normals]) @ R.T
        cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9)
        if np.linalg.det(M[:3, :3]) < 0:
            print("ATTENZIONE matrice specchiata:", o.name)
        k = TAVOLE.index(me.materials[0].name) if me.materials[0].name in TAVOLE else 3
        pi = np.repeat(np.arange(len(dim)), dim)
        fv, fu = [[] for _ in dim], [[] for _ in dim]
        for i, f in enumerate(pi):
            fv[f].append(int(nv[i])); fu[f].append(uv[i])
        isl = np.array(isole(fv, fu)); _, isl = np.unique(isl, return_inverse=True)
        out["co"].append(co); out["nv"].append(nv + base); out["dim"].append(dim); out["uv"].append(uv); out["nrm"].append(cn)
        out["ogg"].append(np.full(len(dim), len(nomi), np.int16)); out["mat"].append(np.full(len(dim), k, np.int8)); out["isola"].append(isl + ultima)
        out["liscia"].append(np.array([p.use_smooth for p in me.polygons]))
        base += len(co); ultima += isl.max() + 1
        nomi.append(o.name)
    np.savez_compressed(os.path.join(dati, "geometria.npz"), nomi=np.array(nomi), **{k: np.concatenate(v) for k, v in out.items()})
    print("KIT geometria:", len(nomi), "oggetti,", sum(map(len, out["dim"])), "facce,", ultima, "isole")


# ---------------------------------------------------------------- 2. modello
def maglia(nome, g, scelta, materiali):
    """un oggetto solo con le facce scelte"""
    inizio = np.concatenate([[0], np.cumsum(g["dim"])])
    f = np.flatnonzero(scelta)
    ang = np.concatenate([np.arange(inizio[i], inizio[i + 1]) for i in f])
    usati, nv = np.unique(g["nv"][ang], return_inverse=True)
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(usati)); me.vertices.foreach_set("co", g["co"][usati].astype(np.float32).ravel())
    me.loops.add(len(ang)); me.loops.foreach_set("vertex_index", nv.astype(np.int32))
    dim = g["dim"][f]
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(dim)[:-1]]).astype(np.int32))
    mat = g["mat"][f]
    usate = sorted(set(mat.tolist()))
    me.update(calc_edges=True)
    for m in usate:
        me.materials.append(materiali[m])
    me.polygons.foreach_set("material_index", np.searchsorted(usate, mat).astype(np.int32))
    me.polygons.foreach_set("use_smooth", g["liscia"][f])
    lay = me.uv_layers.new(name="UVMap")
    lay.data.foreach_set("uv", g["uv"][ang].astype(np.float32).ravel())
    me.normals_split_custom_set([tuple(n) for n in g["nrm"][ang].tolist()])
    me.update()
    o = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def materiale(nome, percorso):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.6
    b.inputs["Specular IOR Level"].default_value = 0.3
    t = nt.nodes.new("ShaderNodeTexImage")
    t.location = (-400, 300)
    t.image = bpy.data.images.load(percorso)
    t.image.name = os.path.basename(percorso)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.nodes.active = t                                   # e' il riquadro che il pennello usa
    return m


def vetro():
    m = bpy.data.materials.new("Vetro")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.05, 0.07, 0.07, 1)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Alpha"].default_value = 0.35
    m.surface_render_method = 'BLENDED'
    m.diffuse_color = (0.05, 0.07, 0.07, 0.35)
    return m


def aereo(dati, png):
    g = dict(np.load(os.path.join(dati, "geometria.npz")))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mat = [materiale(n, os.path.join(png, n + ".png")) for n in TAVOLE] + [vetro()]
    nomi = g["nomi"][g["ogg"]]
    resto = np.char.startswith(nomi, RESTO[0])
    for r in RESTO[1:]:
        resto |= np.char.startswith(nomi, r)
    for r in NON_RESTO:
        resto &= ~np.char.startswith(nomi, r)
    v = g["mat"] == 3
    return maglia("OV-10D_da_dipingere", g, ~resto & ~v, mat), maglia("Non_dipingere", g, resto & ~v, mat), maglia("Vetri", g, v, mat)


def costruisci(dati, kit, png):
    os.makedirs(os.path.join(kit, "Blender"), exist_ok=True)
    a, b, c = aereo(dati, os.path.abspath(png))
    bpy.context.preferences.filepaths.save_version = 0    # niente .blend1
    sc = bpy.context.scene
    b.hide_select = c.hide_select = True
    a.select_set(True)
    bpy.context.view_layer.objects.active = a
    # luci dentro la scena, per chi usa la vista Rendered
    sole = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", 'SUN')); sole.data.energy = 3; sole.rotation_euler = (0.7, 0.3, 0.5)
    sc.collection.objects.link(sole)
    ip = sc.tool_settings.image_paint
    ip.mode = 'MATERIAL'; ip.seam_bleed = 8; ip.use_occlude = ip.use_backface_culling = ip.use_normal_falloff = True
    blend = os.path.join(os.path.abspath(kit), "Blender", "OV-10D_livrea.blend")
    bpy.ops.export_scene.gltf(filepath=blend[:-6] + ".glb", export_format='GLB', export_apply=False, export_lights=False, export_cameras=False, export_image_format='AUTO', export_extras=False)
    # senza finestra Blender non sa cambiare linguetta: si apre su Layout, gia' in modo Texture Paint; nella linguetta Texture Paint c'e' anche l'immagine
    for schermo in bpy.data.screens:
        for area in schermo.areas:
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.type = 'MATERIAL' if schermo.name.startswith(("Texture Paint", "Layout")) else 'SOLID'
                    sp.shading.color_type = 'TEXTURE'
                    sp.clip_start, sp.clip_end = 0.01, 200
                    sp.region_3d.view_perspective = 'PERSP'
                    sp.region_3d.view_location = (-1.2, 0, 0.6); sp.region_3d.view_distance = 17
                    sp.region_3d.view_rotation = (0.62, 0.36, 0.35, 0.60)
                if sp.type == 'IMAGE_EDITOR':
                    sp.image = a.data.materials[0].node_tree.nodes.active.image
                if sp.type == 'FILE_BROWSER' and sp.params:
                    sp.params.directory = b"/" * 900; sp.params.directory = b"//"; sp.params.filename = ""      # come clean_blend.py: "//" da solo lascia la coda del percorso vecchio
    bpy.ops.object.mode_set(mode='TEXTURE_PAINT')
    sc.render.filepath, sc.render.use_stamp_filename = "//", False
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=False, relative_remap=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=False)
    print("KIT modello:", [(i.name, i.filepath) for i in bpy.data.images], len(a.data.polygons), len(b.data.polygons), "facce, modo", a.mode)


# ---------------------------------------------------------------- 3. immagini
def rendi(dati, lavori):
    """lavori: lista di {png: cartella, viste: [{file, da, verso, focale | orto}], larga, alta, piatto}. piatto = colori pieni per la guida"""
    from mathutils import Vector
    sc = bpy.context.scene
    for lav in json.load(open(lavori, encoding="utf-8")):
        for x in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.lights, bpy.data.cameras):
            for q in list(x):
                x.remove(q)
        aereo(dati, lav["png"])
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
        w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
        fondo = w.node_tree.nodes.get("Background")
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = lav["larga"], lav["alta"], 100
        sc.view_settings.view_transform = 'Standard'
        sc.render.film_transparent = False
        fondo.inputs[0].default_value = (.80, .85, .92, 1) if not lav.get("piatto") else (1, 1, 1, 1)
        if lav.get("piatto"):                              # Workbench: tinta della tavola, un po' d'ombra, niente riflessi
            sc.render.engine = 'BLENDER_WORKBENCH'
            sh = sc.display.shading
            segni = lav["piatto"] == "segni"               # tinte esatte, senza luce ne' sfumature: servono a sapere che pezzo e' ogni pixel
            sh.light, sh.color_type, sh.show_cavity, sh.show_object_outline = 'FLAT' if segni else 'STUDIO', 'TEXTURE', not segni, not segni
            sh.background_type, sc.display.render_aa = 'WORLD', 'OFF' if segni else '16'
            w.color = (1, 1, 1)
        else:
            sc.render.engine = 'CYCLES'
            sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'CPU', lav.get("campioni", 40), True
            sc.render.threads_mode, sc.render.threads = 'FIXED', 10
            fondo.inputs[1].default_value = 0.75
            s = bpy.data.objects.new("s", bpy.data.lights.new("s", 'SUN')); s.data.energy = 3.2; s.data.angle = .02
            s.rotation_euler = (0.75, 0.35, 0.6); sc.collection.objects.link(s)
        for v in lav["viste"]:
            da, verso = Vector(v["da"]), Vector(v["verso"])
            cam.location = da
            cam.rotation_euler = (verso - da).to_track_quat('-Z', 'Y').to_euler()
            if "gira" in v:
                cam.rotation_euler = v["gira"]
            cam.data.clip_end = 500
            if "orto" in v:
                cam.data.type, cam.data.ortho_scale = 'ORTHO', v["orto"]
            else:
                cam.data.type, cam.data.lens = 'PERSP', v["focale"]
            sc.render.image_settings.file_format = 'PNG'
            sc.render.filepath = v["file"]
            bpy.ops.render.render(write_still=True)


def controlla(kit):
    """il .blend e il .glb aperti da un'altra cartella: immagini, modo, oggetti"""
    f = os.path.join(kit, "Blender", "OV-10D_livrea")
    bpy.ops.wm.open_mainfile(filepath=f + ".blend")
    for i in bpy.data.images:
        if i.source == 'FILE':
            i.reload(); print("KIT .blend", i.name, i.filepath, i.size[:], "trovata" if i.has_data or i.size[0] else "MANCA")
    if [i for i in bpy.data.images if i.source == 'FILE' and not (i.size[0] == 4096 and i.filepath.startswith("//"))]:
        raise SystemExit(3)
    a = bpy.context.view_layer.objects.active
    print("KIT .blend", [(o.name, o.type, len(o.data.polygons) if o.type == 'MESH' else 0) for o in bpy.data.objects], "attivo:", a.name, a.mode, "spazio:", [w.workspace.name for w in bpy.context.window_manager.windows])
    print("KIT .blend canvas:", [(m.name, len(m.texture_paint_images)) for m in a.data.materials], "librerie:", len(bpy.data.libraries))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f + ".glb")
    print("KIT .glb", [(o.name, len(o.data.polygons)) for o in bpy.data.objects if o.type == 'MESH'], [(i.name, i.size[:]) for i in bpy.data.images])


if __name__ == "__main__":
    modo, *resto = opzioni()
    {"geometria": geometria, "costruisci": costruisci, "rendi": rendi, "controlla": controlla}[modo](*resto)
