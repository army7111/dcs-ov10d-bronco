"""
Luci interne [NATOPS 1-35, fig. 1-15]: scritte e quadranti a luce rossa, riflettori rossi, luci bianche.
  - paint: la maschera delle scritte chiare la scrive panel_raster.py (ov10d_cpt_panel_glow, ov10d_cpt_panel2_glow)
  - assign: ogni oggetto ha un solo circuito, l'argomento sta in EMISSIVE_ARG [07_contratto.md, 3.3]
  - lights: sei fari Blender, LIGHT_POWER_ARG 333 (rossi) e 334 (bianchi)
GLOW_ON, potenze e portate si giudicano solo in DCS: sono le costanti qui sotto. GLOW_ON = 1 e' il valore di F-5E, F-4E e CH-47F.
"""
import bpy, os, re
from math import radians
from mathutils import Vector
C = None                                            # build_cockpit
GLOW_ON = 1.0                                       # massimo di Emissive Value [STIMA]
# Luce ricevuta a d metri = b * min(10, 0.01 * ((portata / d)^2 - 1)), b = (W / 48)^(1 / 2.9) [shader di DCS, lightsCommon.hlsl; plugin ED].
# Con 20 e 80 W a 1.5 m i rossi davano 0.06 a meta' cruscotto e le bianche 0.02: di notte non si vedevano (foto z_notte del 28/12/2026).
# Ora 0.3 e 1.0; i rossi del F-4E, letti nel suo EDM, stanno intorno a 0.2-0.25 a 20 cm. Da giudicare in DCS [STIMA]
FLOOD_W, FLOOD_R = 81.0, 2.5                        # watt e portata in metri dei fari rossi
HIGH_W, HIGH_R = 358.0, 6.0                         # e delle luci bianche contro i lampi
RED, WHITE = (1.0, 0.10, 0.03), (1.0, 0.93, 0.85)   # rosso delle lampade filtrate [STIMA]
CONS, INST, FLT, RCONS, RINST, SCOMP = 330, 331, 332, 335, 336, 382
NAMES = {330: "LT_CONS", 331: "LT_INST", 332: "LT_FLT", 333: "LT_FLOOD", 334: "LT_HIGH", 335: "LT_RCONS", 336: "LT_RINST", 382: "LT_SCOMP"}
FLIGHT = r"(ASI|ADI|TURN|VSI|ALT|HSI|DME|BDHI)"     # strumenti del comando FLT INSTR [1-35]
UNLIT = r"(Gunsight_|Flap_handle|Fire_grip|N_OAT|Detail_fat|Mirror)"      # nessuna luce propria nel manuale


def circuit(o):
    n = o.name
    s = C.bx.ORIGIN_S - sum((o.matrix_world @ Vector(c)).x for c in o.bound_box) / 8
    if re.match(UNLIT, n): return None
    if n.startswith("Standby_compass"): return SCOMP
    dial = re.match(r"(Face|N|Drum|BDHI|HSI|ADI|Slip_tube)_", n)
    if n.startswith(("Drum_FM", "Drum_HF", "Drum_IFF")): return CONS      # cifre delle radio e dell'IFF di console
    if s < 2.70:
        if dial and re.search("_" + FLIGHT + "|^" + FLIGHT, n): return FLT
        if dial and "VOLT" not in n: return INST
        y, h = [sum((o.matrix_world @ Vector(c))[i] for c in o.bound_box) / 8 + (1.9 if i == 2 else 0) for i in (1, 2)]
        if h < 1.71 or re.match(r"(ConsoleTop|Detail_(console|wall|tacan|pedestal)|Panel_heat|Pedestal|Face_VOLT|N_VOLT)", n): return CONS
        return INST
    if dial and "FLAP" not in n and re.search(r"_rear$", n): return RINST
    if n == "Panel_rear": return RINST
    return RCONS


def preview(mat, img):
    """anteprima in Blender: emissione rossa spenta, la accende night()"""
    nt = mat.node_tree
    t, m = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMix")
    t.image, m.data_type, m.blend_type = img, 'RGBA', 'MULTIPLY'
    ci = [s for s in m.inputs if s.type == 'RGBA']
    m.inputs[0].default_value, ci[0].default_value = 1.0, (*RED, 1)
    nt.links.new(t.outputs["Color"], ci[1])
    b = nt.nodes["Principled BSDF"]
    nt.links.new([x for x in m.outputs if x.type == 'RGBA'][0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.0


def materials(panel, panel2, parts):
    out = {}
    for mat, nm in ((panel, "ov10d_cpt_panel_glow"), (panel2, "ov10d_cpt_panel2_glow")):
        im = bpy.data.images.load(os.path.join(C.TEX_DIR, nm + ".png"), check_existing=False)
        im.name, im.use_fake_user, im.colorspace_settings.name = nm, True, 'Non-Color'
        preview(mat, im)
    # lancette e indici: stesso materiale delle parti, ma acceso su tutta la faccia bianca
    nd = parts.copy()
    nd.name = "CPT_Needles"
    im = bpy.data.images.load(os.path.join(C.TEX_DIR, "ov10d_cpt_parts_glow.png"), check_existing=False)
    im.name, im.use_fake_user, im.colorspace_settings.name = "ov10d_cpt_parts_glow", True, 'Non-Color'
    preview(nd, im)
    return nd


def assign(parts):
    """dopo cockpit_finish: circuito di ogni oggetto e materiale delle lancette"""
    from objects_custom_props import get_edm_props
    nd, stat = bpy.data.materials["CPT_Needles"], {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.materials or o.name.startswith("Lamp_"): continue
        a = circuit(o)
        ms = [m.name if m else "" for m in o.data.materials]
        if a and re.match(r"(N_|ADI_sym|BDHI_ptr|RALT_bug|Slip_tube|Standby_compass)", o.name) and parts.name in ms and "CPT_Panel" not in ms:
            o.data.materials[ms.index(parts.name)] = nd
            ms = [m.name for m in o.data.materials]
        if a and any(m in ("CPT_Panel", "CPT_Panel2", "CPT_Needles") for m in ms):
            get_edm_props(o).EMISSIVE_ARG = a
            stat[a] = stat.get(a, 0) + 1
    for a, t in NAMES.items():
        C.note(a, t, 0, 1, {333: "riflettori rossi", 334: "luci bianche"}.get(a, "luce interna del circuito"))
    print("LUCI INTERNE oggetti per circuito", dict(sorted(stat.items())))


def lights():
    """due rossi sotto la palpebra, uno per console, due bianchi ai lati del sedile [fig. 1-2, n. 1 e 2]; posizioni STIMA"""
    from objects_custom_props import get_edm_props
    P = C.P
    for nm, arg, w, col, at, to in (
            ("Flood_panel_L", 333, FLOOD_W, RED, P(1.75, 0.18, 2.02), P(1.634, 0.15, 1.82)),
            ("Flood_panel_R", 333, FLOOD_W, RED, P(1.75, -0.18, 2.02), P(1.634, -0.15, 1.82)),
            ("Flood_console_L", 333, FLOOD_W, RED, P(2.10, 0.36, 1.98), P(2.08, 0.28, 1.60)),
            ("Flood_console_R", 333, FLOOD_W, RED, P(2.10, -0.36, 1.98), P(2.08, -0.28, 1.60)),
            ("High_L", 334, HIGH_W, WHITE, P(2.42, 0.36, 2.10), P(1.634, 0.05, 1.80)),
            ("High_R", 334, HIGH_W, WHITE, P(2.42, -0.36, 2.10), P(1.634, -0.05, 1.80))):
        d = bpy.data.lights.new(nm, 'SPOT')
        d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = col, 1.6, 0.6, 0.02
        d.use_custom_distance, d.cutoff_distance, d.use_shadow = True, FLOOD_R if arg == 333 else HIGH_R, False
        for f, v in ((100, 0.0), (200, w)):
            d.energy = v
            d.keyframe_insert("energy", frame=f)
        d.animation_data.action.name = "%d_%s" % (arg, nm)
        for fc in d.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        d.energy = 0.0
        o = bpy.data.objects.new(nm, d)
        bpy.context.scene.collection.objects.link(o)
        o.location, o.rotation_euler = at, (to - at).to_track_quat('-Z', 'Y').to_euler()
        get_edm_props(o).LIGHT_POWER_ARG = arg


def edm(mat, group):
    """solo colore e maschera, niente texture in Emissive: l'esportatore sceglie SELF_ILLUMINATION [plugin ED, materials_common.py]"""
    group.inputs["Emissive"].default_value = (*RED, 1.0)
    ev = group.inputs["Emissive Value"]
    for q in (0, 1):
        ev.default_value = q * GLOW_ON
        ev.keyframe_insert("default_value", frame=100 + q * 100)
    ev.default_value = 0.0
