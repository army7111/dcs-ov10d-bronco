"""
Esporta blender/ov10d_exterior.blend in mod/OV-10D/Shapes: ov10d_open.edm, i livelli di dettaglio ov10d_open_lod1..4.edm (lod.py) e ov10d_open.lods.
Danni (fori, pezzi che si staccano, moncone, gomme a terra) e rottami ov10_rottame_*.edm: damage.py, contratto reference/dcs/08_danni.md

Uso:
  blender --background blender/ov10d_exterior.blend --python blender/scripts/export_edm.py [-- --lod=0,3] [--rottami] [--cartella=C:/.../prova]

Sostituisce i materiali Principled (usati per i render) con i materiali EDM
del plugin ufficiale di Eagle Dynamics, poi esporta. Non salva il .blend.
"""
import bpy, os, sys

PROJECT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SHAPES = next((a[11:] for a in sys.argv if a.startswith("--cartella=")), os.path.join(PROJECT, "mod", "OV-10D", "Shapes"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canopy_break, cargo_bay, damage, exterior_lights, fire, lod, muzzle_flash, prop_blur

from materials.materials import build_material_descriptions
from materials.material_default import DefaultMaterial
from materials.material_glass import GlassMaterial

from objects_custom_props import get_edm_props

descs = build_material_descriptions()


def to_edm(mat, kind):
    color = tuple(mat.diffuse_color)
    nt = mat.node_tree
    image = next((n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image), None)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    grp = nt.nodes.new(type=kind.node_group_name)      # nodo custom "nuovo" del plugin ED
    grp.post_init(descs[kind.name])
    grp.location = (-450, 0)
    for sock in grp.inputs:
        if sock.type == 'RGBA' and "base" in sock.name.lower():
            sock.default_value = (color[0], color[1], color[2], 1.0)
    if image:                                          # texture diffusa collegata a Base Color
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-800, 200)
        base = next(sk for sk in grp.inputs if sk.type == 'RGBA' and "base" in sk.name.lower())
        nt.links.new(tex.outputs["Color"], base)
        pre = image.name.rsplit("_", 1)[0]             # ov10d_open, ov10d_open_b, ov10d_open_c, ov10d_pilot, ov10d_seat
        for img_name, in_name in ((pre + "_roughmet", "RoughMet (Non-Color)"),
                                  (pre + "_normal", "Normal (Non-Color)")):
            extra = bpy.data.images.get(img_name)
            if extra:
                node = nt.nodes.new("ShaderNodeTexImage")
                node.image = extra
                nt.links.new(node.outputs["Color"], grp.inputs[in_name])
    if kind is GlassMaterial:                          # texture del vetro create da texture_paint.py
        def link(img_name, out_sock, in_name):
            img = bpy.data.images.get(img_name)
            if not img:
                return None
            node = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image == img), None)
            if not node:
                node = nt.nodes.new("ShaderNodeTexImage")
                node.image = img
            nt.links.new(node.outputs[out_sock], grp.inputs[in_name])
        link("ov10d_open_glass_filter", "Color", "Glass Color (Color Filter)")
        link("ov10d_open_glass_dirt", "Color", "Diffuse Color (Dirt)")
        link("ov10d_open_glass_dirt", "Alpha", "Diffuse Alpha*")
        link("ov10d_open_glass_roughmet", "Color", "RoughMet (Non-Color)")
    nt.links.new(grp.outputs[0], out.inputs["Surface"])
    print("EDM_MAT", mat.name, kind.name, [s.name for s in grp.inputs][:6])
    return grp


LAMP_ON = 6.0                                       # intensita' a luce BRT [STIMA: da regolare in DCS; nell'abitacolo le spie usano 4]


def linked(mat, pairs):
    """materiale ED con le sole texture indicate: ((immagine, uscita, ingresso), ...)"""
    mat.node_tree.animation_data_clear()
    for n in [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']:
        mat.node_tree.nodes.remove(n)
    grp = to_edm(mat, DefaultMaterial)
    nodes = {}
    for img, out_name, in_name in pairs:
        if img not in nodes:
            nodes[img] = mat.node_tree.nodes.new("ShaderNodeTexImage")
            nodes[img].image = bpy.data.images[img]
        mat.node_tree.links.new(nodes[img].outputs[out_name], grp.inputs[in_name])
    return grp


def show_between(o, arg, keys):
    """visibilita' a gradini: keys = {valore dell'argomento: visibile}"""
    for a, on in sorted(keys.items()):
        o.VISIBLE = on
        o.keyframe_insert("VISIBLE", frame=round((a + 1) * 100))
    o.VISIBLE = True
    o.animation_data.action.name = "%d_%s_vis" % (arg, o.name)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    print("VISIBILITY", arg, o.name, keys)


def hide_with_arg(o, arg):
    """visibile con l'argomento a 0, nascosto a 1 (intervallo di visibilita' 0..1 nell'EDM)"""
    o.VISIBLE = True
    o.keyframe_insert("VISIBLE", frame=100)
    o.VISIBLE = False
    o.keyframe_insert("VISIBLE", frame=200)
    o.VISIBLE = True
    o.animation_data.action.name = "%d_%s_hide" % (arg, o.name)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    print("VISIBILITY", arg, o.name)


# Argomento 114: DCS lo porta a 1 sull'aereo del giocatore nella vista dall'abitacolo, per nascondere cio' che del
# modello esterno e' doppio rispetto al modello dell'abitacolo (piloti, interni, tettuccio). Lo fanno tutti i modelli
# di riferimento (A-4E-C, F-16C, F/A-18C, F-5E, C-101, Yak-52): reference/dcs/06_pilota_in_abitacolo.md.
# Ne' il Lua ne' il modello di volo devono scrivere il 114.
HIDE_IN_COCKPIT = ("Seat_front", "Seat_rear", "Pilot_front", "Pilot_rear", "CockpitInterior", "CockpitControls", "CockpitHood", "Canopy", "Bay_seat", "CockpitMirror", "CockpitMirror_glass",
                   "CanopyTop_front", "CanopyTop_rear", "SeatRail_front", "SeatRail_rear", "CanopyBreak_front", "CanopyBreak_rear")      # gli ultimi due sono vuoti: orlo e frammenti


PAINTED = ("OV10_Paint", "OV10_Paint_B", "OV10_Paint_C", "OV10_Glass", "OV10_GlassBreak")      # i materiali che si bucano; i nomi sono quelli delle livree


def name_of(level):
    return "ov10d_open_lod%d.edm" % level if level else "ov10d_open.edm"


def export(level):
    plan = damage.prepare()                               # sul modello intero: ogni livello ha gli stessi fori negli stessi posti
    spots = exterior_lights.measure()                     # sui vetri interi: aloni e luci nello stesso posto a ogni livello
    cargo_bay.dress(level)                                # dopo il piano dei danni: i tagli del LOD 0 non spostano i fori
    lod.simplify(level)
    damage.apply(level, plan)
    if level <= 2:                                        # oltre 1000 m il tettuccio e' una sagoma sola e resta intera
        import build_exterior
        canopy_break.split(build_exterior)
    cargo_bay.strip(level)
    fire.build(level)
    out = os.path.join(SHAPES, name_of(level))
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.users == 0:
            continue
        if mat.name.startswith("OV10_Fire"):               # fiamme e fumo: fire.py
            continue
        if mat.name.startswith("OV10_PropBlur"):           # eliche in moto: prop_blur.py
            continue
        if mat.name.startswith("OV10_Flash"):              # vampa dei cannoni: muzzle_flash.py
            continue
        if mat.name == "OV10_Lamps":                     # luci: come CPT_Lamps in build_cockpit.py, intensita' = argomento dell'oggetto
            g = linked(mat, (("ov10d_open_lamps", "Color", "Base Color"), ("ov10d_open_lamps_roughmet", "Color", "RoughMet (Non-Color)"),
                             ("ov10d_open_lamps_on", "Color", "Emissive")))
            for q in (0, 1):
                g.inputs["Emissive Value"].default_value = q * LAMP_ON
                g.inputs["Emissive Value"].keyframe_insert("default_value", frame=100 + q * 100)
            for fc in mat.node_tree.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
            g.inputs["Emissive Value"].default_value = 0.0
        else:
            g = to_edm(mat, GlassMaterial if "Glass" in mat.name and mat.name != canopy_break.EDGE else DefaultMaterial)
            if level <= 2 and mat.name in PAINTED:
                damage.link_damage(mat, g)

    if level <= 3:
        fire.finish(linked)
    muzzle_flash.to_edm()

    # punti di attacco: gli Empty "CONN_*" diventano connettori EDM
    n_conn = 0
    for o in bpy.data.objects:
        if o.type == 'EMPTY' and (o.name.startswith("CONN_") or "connector" in o):      # "connector": nome esatto cercato da DCS (SIT_POINT_*, CARGO_VOLUME)
            get_edm_props(o).SPECIAL_TYPE = 'CONNECTOR'
            n_conn += 1
    print("CONNECTORS", n_conn)

    for o in bpy.data.objects:                          # argomento che accende ogni luce (exterior_parts.as_lamp)
        if "emissive_arg" in o:
            get_edm_props(o).EMISSIVE_ARG = o["emissive_arg"]
            print("LAMP", o["emissive_arg"], o.name)

    prop_blur.build(level, linked)                        # eliche dell'IA (407, 413, 475) e nostre (490..498)

    # piloni alari: visibili con l'argomento 420 a 0 (aerei dell'IA), nascosti a 1 (lo mette il modello di volo se sono scarichi)
    for o in bpy.data.objects:
        if o.name.startswith("WingPylon_") and o.type == 'MESH':
            hide_with_arg(o, 420)

    for o in bpy.data.objects:
        if o.type == 'EMPTY' and o.name in HIDE_IN_COCKPIT or o.type == 'MESH' and (o.name in HIDE_IN_COCKPIT or o.name.startswith(("CanopyFrame", "CanopyDoor"))):       # delle porte e' animato il vuoto, non la mesh
            if o.animation_data and o.animation_data.action:
                print("ATTENZIONE: %s ha gia' un'animazione, non nascosto" % o.name)
            else:
                hide_with_arg(o, 114)

    # equipaggio: presente con l'argomento a 0, assente a 1. Il sedile invece resta fino a 0.99 e le guide compaiono da li': vuoti SeatOff_* e SeatRail_*_on, gia' nel .blend (canopy_break.py). Il plugin accetta un argomento per oggetto: 50 e 472 stanno su un vuoto padre
    for tag, arg in (("front", 50), ("rear", 472)):
        o = bpy.data.objects.get("Pilot_" + tag)
        if o:
            e = bpy.data.objects.new("Crew_" + tag, None)
            bpy.context.scene.collection.objects.link(e)
            o.parent = e
            show_between(e, arg, {-1: True, 0.5: False})

    # portellone smontato per i lanci: 437 a 1 lo nasconde con tutto cio' che ne pende (contratto cap. 2). Da _lod3 in poi e' unito alla fusoliera (cargo.close_up) e resta
    ax = bpy.data.objects.get("CargoDoor_ax")
    if ax and "CargoDoor" in bpy.data.objects:
        e = bpy.data.objects.new("CargoDoor_off", None)
        bpy.context.scene.collection.objects.link(e)
        assert ax.parent is None, "CargoDoor_ax ha gia' un padre"
        ax.parent = e
        show_between(e, 437, {-1: True, 0.5: False})
        print("PORTELLONE smontabile:", sorted(o.name for o in ax.children_recursive))
    for n, keys in (("BayLoop_off", {-1: True, 0.5: False}), ("BayPara_on", {-1: False, 0.5: True})):       # solo LOD 0: anse dei cavi e corredo di lancio
        if n in bpy.data.objects:
            show_between(bpy.data.objects[n], 437, keys)

    exterior_lights.build(level, spots)                   # per ultimo: lod.simplify toglierebbe gli aloni (zero triangoli) e il ciclo dei materiali li riscriverebbe

    os.makedirs(SHAPES, exist_ok=True)
    res = bpy.ops.edm.export(filepath=out, check_existing=False)
    print("EXPORT", res, out, os.path.getsize(out) if os.path.exists(out) else "MISSING")


def export_debris():
    """un EDM per pezzo che cade: DamageParts e droppable_shape in OV-10D.lua. Senza animazioni ne' danni: DCS lo crea gia' staccato"""
    sets = damage.debris()
    M = {o: o.matrix_world.copy() for group in sets.values() for o in group if o}
    for o in list(bpy.data.objects):
        if o not in M:
            bpy.data.objects.remove(o)
    for o, m in M.items():
        o.animation_data_clear()
        o.parent, o.matrix_world = None, m
    for mat in bpy.data.materials:
        if mat.use_nodes and mat.users:
            to_edm(mat, DefaultMaterial)
    scene = bpy.context.scene.collection
    for o in M:
        for c in list(o.users_collection):
            c.objects.unlink(o)
    for name, group in sets.items():
        for o in group:
            if o:
                scene.objects.link(o)
        bpy.context.view_layer.update()
        out = os.path.join(SHAPES, name + ".edm")
        res = bpy.ops.edm.export(filepath=out, check_existing=False)
        print("ROTTAME", res, name, "triangoli", sum(damage.tris(o) for o in group if o), os.path.getsize(out) if os.path.exists(out) else "MISSING")
        for o in group:
            if o:
                scene.objects.unlink(o)


blend = bpy.data.filepath
levels = [int(k) for a in sys.argv if a.startswith("--lod=") for k in a[6:].split(",")]
only_debris = "--rottami" in sys.argv and not levels
if not levels and not only_debris:
    levels = list(range(len(lod.DIST)))
for n, level in enumerate(levels):
    if n:
        bpy.ops.wm.open_mainfile(filepath=blend)      # ogni livello riparte dal .blend intero
    export(level)
if "--rottami" in sys.argv or len(levels) == len(lod.DIST):
    if levels:
        bpy.ops.wm.open_mainfile(filepath=blend)
    export_debris()
missing = [name_of(k) for k in range(len(lod.DIST)) if not os.path.exists(os.path.join(SHAPES, name_of(k)))]
if missing:                                           # un file elencato e assente renderebbe l'aereo invisibile a quella distanza
    print("ATTENZIONE: .lods non scritto, mancano", missing)
else:
    with open(os.path.join(SHAPES, "ov10d_open.lods"), "w", newline="\n") as f:
        f.write("model = {\n\tlods = {\n" + "".join('\t\t{ "%s", %.1f };\n' % (name_of(k), d) for k, d in enumerate(lod.DIST)))
        f.write("\t};\n\t-- senza questa riga DCS non carica il modello di collisione: niente ruote ne' celle di danno\n\tcollision_shell = \"ov10d_open-collision.edm\";\n}\n")
