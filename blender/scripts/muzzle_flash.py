"""
Vampa di volata: M60C degli sponsoni (nel .blend dell'esterno), SUU-11A/A e GPU-2/A (nei loro EDM). Chiamato da build_exterior.py, patch_muzzle_flash.py, build_stores.py,
export_edm.py. Il fumo non c'entra: e' lo SmokeEffect di DCS.

Come la accende DCS: l'effetto FireEffect di gun_mount scrive l'argomento "arg" sul modello che porta l'arma. La geometria dei moduli ufficiali (F-86F, MiG-15bis, P-47D, Spitfire,
Ka-50, M134D del CH-47: letti gli intervalli di visibilita', non copiato niente) mostra che i valori vanno da 0 a 1 e che ogni forma compare in piu' fettine; a 0 non c'e' niente.
Se DCS li tira a caso o li percorre in fila non e' scritto da nessuna parte: qui otto forme si danno il cambio due volte fra 0.01 e 1, e va bene in tutti e due i casi, anche con 1 fisso.

Aspetto. Fonti:
- XM197 con M55A2: lampo di 2.9 +- 0.17 ms per colpo, "slightly less severe than cal .50", spettro confrontato con un corpo nero a 2780-2870 K: giallo arancio [Night Vision
  Laboratory, prove di Eglin dell'ottobre 1971, DTIC ADA194986, archive.org/details/DTIC_ADA194986]. Nella stessa relazione un parafiamma sulla cal .50 toglie tre quarti della luce.
- M61 di un Phalanx di notte: lingua a goccia, arancio coi bordi rossi; M134/GAU-17 di notte: palla irregolare bianca e gialla, larga qualche volta il fascio di canne; di giorno, col
  parafiamma, una linguetta [foto solo guardate: commons.wikimedia.org, MOD 45145944, US Navy 100329-N-4153W-384, Gau 17 7.62mm minigun].
- M60: nessuna misura trovata. Il parafiamma a fessure fa uscire i gas a petali: piccola stella e una lingua corta. STIMA.
- Freno di bocca o diffusore a stella sull'M197 del GPU-2/A: nessuna fonte ne parla e nella foto del contenitore c'e' solo il fermo delle canne: niente stella.
Lunghezze, raggi, intensita' e opacita' sono STIME a occhio da quelle foto, da giudicare in DCS.
"""
import os
from math import cos, pi, sin

import numpy as np

import bpy
from mathutils import Vector

import fire

IMG = "ov10d_vampa"                                 # _diff: nera, conta l'alfa (il sole non deve illuminare la fiamma); _glow: colore emesso
T, N = 128, 8                                       # lato di un riquadro, forme diverse
ROWS = ("m60", "m134", "m197", "davanti")           # righe dall'alto; le prime tre di lato (volata a sinistra), l'ultima di fronte: 0-3 stella del parafiamma, 4-7 macchia tonda
BANDS = (.01, .07, .13, .19, .26, .32, .38, .45, .51)       # bordi delle otto fettine; si ripetono a +0.5. Centesimi interi: la visibilita' sta sui fotogrammi
# DCS accende la vampa di un contenitore una volta per raffichetta, non per colpo: con 0.03 s su 0.24 si vedeva in una foto su 46 [vampa_giorno e vampa_notte, 29/12/2026]. Il GPU-2/A
# tira 3 colpi per raffichetta: la durata in Weapons.lua copre tutta la raffichetta e qui ci sono tre lampi staccati, due forme l'uno
SHOTS = tuple((a + d, a + d + .06) for a in (.01, .34, .67) for d in (0, .06))
# tipo -> lunghezza e raggio massimo in m, raggio visto di fronte, intensita' emessa (fuoco 9, spie 6), opacita'
KINDS = {
    "m60":  (.16, .042, .050, 3.5, .38),            # col parafiamma: guizzo piccolo, di giorno quasi niente
    "m134": (.46, .150, .145, 6.0, .80),            # canne nude
    "m197": (.68, .150, .150, 7.0, .85),
}
GUN_ARGS = {"Gun_L_2": 467, "Gun_L_1": 468, "Gun_R_1": 469, "Gun_R_2": 470}       # come Guns in OV-10D.lua, da sinistra a destra
POD_ARG = 436                                       # nel modello del contenitore, come i cannoni in gondola di C-101 e AV-8B: numero gia' provato dai moduli di serie


# ---------------------------------------------------------------- texture

def cell(row, k):
    """un riquadro: calore, opacita'. Zero prima del bordo, cosi' le mipmap non mescolano i vicini"""
    rng = np.random.default_rng(700 + 20 * row + k)
    long = row < 3                                  # di lato i filamenti sono stirati lungo la canna
    big, mid, fine, warp = (fire.noise(rng, T, sy, sx) for sy, sx in (((11, 20), (5, 11), (2.6, 6), (13, 13)) if long else ((14, 14), (7, 7), (3, 3), (13, 13))))
    y, x = (np.mgrid[0:T, 0:T] + .5) / T * 2 - 1
    frame = fire.smooth((1 - np.maximum(np.abs(x), np.abs(y))) / .30 - .15)
    if long:
        u = (x + .90) / 1.80                        # 0 alla volata, 1 in punta
        q = np.clip(u, 0, 1)
        v, tip = y + .13 * warp * q ** .7, rng.uniform(*((.55, .85), (.72, .92), (.80, 1.0))[row]) + .06 * big
        t = np.clip(u / tip, 0, 1)
        if row == 0:                                # M60: lingua sottile e due petali corti che escono dalle fessure
            w = .05 + .15 * np.sin(pi * t ** .8)
            body = np.exp(-(v / w) ** 2) * fire.smooth((1 - t) / .5)
            for s in rng.choice([-1, 1], 2) * rng.uniform(.45, .95, 2):
                along, off = (u * 1.8 + y * s) / np.hypot(1, s), (y - u * 1.8 * s) / np.hypot(1, s)
                body = np.maximum(body, .7 * np.exp(-(off / .075) ** 2) * fire.smooth((.55 - along) / .5) * (along > 0))
            rough = .45
        elif row == 1:                              # M134: si apre subito in una palla irregolare, piu' colpi sovrapposti
            w = .07 + .47 * np.sin(pi * t ** .95) ** 1.3
            body, rough = np.exp(-(np.abs(v) / w) ** 2.0) * fire.smooth((1 - t) / .40), .50 + .30 * q
        else:                                       # 20 mm: goccia, gonfia a un terzo, lingua che si sfrangia
            w = .06 + .34 * np.sin(pi * t ** .80) ** 1.4
            body, rough = np.exp(-(np.abs(v) / w) ** 2.0) * fire.smooth((1 - t) / .60), .45 + .40 * q
        body = body * fire.smooth((u + .015) / .05)
    else:
        r, f = np.hypot(x, y), np.arctan2(y, x)
        if k < 4:                                   # cinque fessure, cinque petali; quali spiccano cambia a ogni colpo
            a0, amp = rng.uniform(0, 2 * pi), rng.uniform(.45, 1.0, 5)
            body = np.exp(-(r / .20) ** 2)
            for j in range(5):
                d = np.angle(np.exp(1j * (f - a0 - 2 * pi * j / 5)))
                body = np.maximum(body, np.exp(-(r * d / (.06 + .10 * r)) ** 2) * fire.smooth((.90 * amp[j] - r) / .75) * (np.abs(d) < 1.2))
            rough = .30
        else:
            body, rough = np.exp(-(np.hypot(x + .08 * warp * r, y + .08 * big * r) / .48) ** 2.0), .60
    body = np.clip(body, 0, 1) * frame
    heat = body * 1.40 - rough * (.5 + .5 * np.tanh(.9 * (.60 * big + .50 * mid + .28 * fine)))
    return heat, fire.smooth(heat / .95) * .92 + .08 * body ** 1.6


def images(force=False):
    """disegna l'atlante 1024 x 512, o lo ricarica da blender/textures"""
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")
    names = (IMG + "_diff", IMG + "_glow")
    if not force and all(os.path.exists(os.path.join(d, n + ".png")) for n in names):
        for n in names:
            if n not in bpy.data.images:
                im = bpy.data.images.load(os.path.join(d, n + ".png"))
                im.name, im.alpha_mode = n, 'CHANNEL_PACKED'
        return
    C = [[cell(r, k) for k in range(N)] for r in range(len(ROWS))]
    heat, alpha = (np.concatenate([np.concatenate([C[r][k][i] for k in range(N)], 1) for r in reversed(range(len(ROWS)))], 0) for i in (0, 1))
    fire.save(names[0], np.zeros(heat.shape + (3,)), alpha)
    # corpo nero sui 2800 K in luce lineare circa (1, .42, .11); bordi piu' freddi e rossi, cuore piu' chiaro perche' satura l'occhio [STIMA]
    fire.save(names[1], fire.ramp(heat, [(-.3, (.45, .045, .002)), (.15, (.80, .13, .010)), (.50, (1, .30, .045)), (.90, (1, .50, .14)), (1.35, (1, .74, .36))]))
    for n in names if bpy.data.filepath else ():    # senza .blend salvato relpath conta dalla cartella corrente. Percorso relativo: il .blend si apre in qualunque copia del progetto
        try: bpy.data.images[n].filepath = bpy.path.relpath(bpy.data.images[n].filepath_raw)
        except ValueError: pass                     # .blend non ancora salvato, o su un altro disco


# ---------------------------------------------------------------- mesh

def material(kind):
    """per i render di Blender: emissione e trasparenza, svanisce di taglio come Opacity Fresnel in DCS"""
    name = "OV10_Flash_" + kind
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    tex = [new("ShaderNodeTexImage") for _ in range(2)]
    for t, s in zip(tex, ("_diff", "_glow")):
        t.image = bpy.data.images[IMG + s]
    geo, dot, face, op, em, tr, mix, out = (new("ShaderNode" + s) for s in ("NewGeometry", "VectorMath", "Math", "Math", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    dot.operation = 'DOT_PRODUCT'
    link(geo.outputs["Normal"], dot.inputs[0]); link(geo.outputs["Incoming"], dot.inputs[1])
    face.operation, face.use_clamp = 'POWER', True
    link(dot.outputs["Value"], face.inputs[0]); face.inputs[1].default_value = FRESNEL[1]
    op.operation, op.use_clamp = 'MULTIPLY', True
    gain, back = new("ShaderNodeMath"), new("ShaderNodeMath")
    gain.operation, gain.use_clamp = 'MULTIPLY', True
    link(face.outputs[0], gain.inputs[0]); gain.inputs[1].default_value = FRESNEL[0]
    back.operation = 'MULTIPLY_ADD'                 # delle due facce opposte si vede solo quella di fronte
    link(geo.outputs["Backfacing"], back.inputs[0]); back.inputs[1].default_value, back.inputs[2].default_value = -KINDS[kind][4], KINDS[kind][4]
    both = new("ShaderNodeMath"); both.operation = 'MULTIPLY'
    link(gain.outputs[0], both.inputs[0]); link(back.outputs[0], both.inputs[1])
    link(tex[0].outputs["Alpha"], op.inputs[0]); link(both.outputs[0], op.inputs[1])
    link(tex[1].outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = KINDS[kind][3]
    link(op.outputs[0], mix.inputs[0]); link(tr.outputs[0], mix.inputs[1]); link(em.outputs[0], mix.inputs[2]); link(mix.outputs[0], out.inputs["Surface"])
    return m


FRESNEL = (1.5, 1.5)                                # fattore ed esponente di Opacity Fresnel, gli stessi delle fiamme di fire.py, gia' visti in DCS


def quads(kind, k):
    """[(centro, lato u, lato v, uv)] nel riferimento della volata, x avanti: tre piani lungo la canna e due di fronte"""
    rng = np.random.default_rng(900 + 10 * list(KINDS).index(kind) + k)
    L, R, F = KINDS[kind][:3]
    L, R, F = L * rng.uniform(.72, 1.12), R * rng.uniform(.80, 1.12), F * rng.uniform(.80, 1.10)
    row, out, a0 = ROWS.index(kind), [], rng.uniform(0, pi)
    h = len(ROWS)
    for j in range(3):                              # ogni piano prende una forma diversa della sua riga
        c, a = (k + 3 * j) % N, a0 + pi * j / 3
        out.append((np.array([L * .5, 0, 0]), np.array([L / 1.8, 0, 0]), np.array([0, cos(a), sin(a)]) * R / .62,
                    (c / N, 1 - (row + 1) / h, (c + 1) / N, 1 - row / h)))
    for j, (x, s) in enumerate(((.18, .85), (.42, 1.0)) if kind != "m60" else ((.06, 1.0), (.40, .5))):
        c, a = (k + j) % 4 + (0 if kind == "m60" else 4), a0 + 1.3 * j
        out.append((np.array([L * x, 0, 0]), np.array([0, cos(a), sin(a)]) * F * s / .62, np.array([0, -sin(a), cos(a)]) * F * s / .62,
                    (c / N, 0, (c + 1) / N, 1 / h)))
    return out


def add(kind, name, at, arg, parent=None):
    """otto forme sullo stesso argomento, una visibile per volta. at = punto di volata, asse x avanti"""
    if "OV10_Flash_" + kind not in bpy.data.materials:
        material(kind)
    made = []
    for k in range(N):
        if kind == "m197" and len(SHOTS) <= k < N - 1:      # senza un suo intervallo la forma resterebbe sempre accesa (0.3.2)
            continue
        V, F, UV = [], [], []
        for c, u, v, (a, b, d, e) in quads(kind, k):
            for sg in (1, -1):                      # due facce opposte invece di TWO_SIDED: Opacity Fresnel guarda il verso della normale (fire.py)
                F.append(tuple(range(len(V), len(V) + 4)))
                V += [tuple(Vector(at) + Vector(p)) for p in (c - sg * u - v, c + sg * u - v, c + sg * u + v, c - sg * u + v)]
                UV += [(a, b), (d, b), (d, e), (a, e)] if sg > 0 else [(d, b), (a, b), (a, e), (d, e)]
        n = "Flash_%s_%d" % (name, k)
        me = bpy.data.meshes.new(n)
        me.from_pydata(V, [], F)
        lay = me.uv_layers.new(name="UVMap")
        for lp in me.loops:
            lay.data[lp.index].uv = UV[lp.vertex_index]
        me.materials.append(bpy.data.materials["OV10_Flash_" + kind])
        o = bpy.data.objects.new(n, me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = parent
        keys = {-1: False}
        for a, b in ([SHOTS[k]] if k < len(SHOTS) else []) if kind == "m197" else [(BANDS[k] + half, BANDS[k + 1] + half) for half in (0, .5)]:
            keys[round(a, 2)] = True
            keys[round(b, 2)] = False
        if k == N - 1:                              # l'ultima forma c'e' ancora con l'argomento a 1, se mai DCS lo tenesse fisso li'
            keys[.98 if kind == "m197" else round(BANDS[k] + .5, 2)] = True
            keys.pop(round(BANDS[N] + .5, 2), None)
        assert any(keys.values()), n + ": nessun intervallo, in DCS si vedrebbe sempre"
        for a, on in sorted(keys.items()):
            o.VISIBLE = on
            o.keyframe_insert("VISIBLE", frame=round((a + 1) * 100))
        o.VISIBLE = True
        o.animation_data.action.name = "%d_%s_vis" % (arg, n)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'
        o.hide_render = o.hide_viewport = True      # nei render e nei controlli a raggi dell'esterno la vampa non c'e'; l'esportatore non ci bada
        made.append(o)
    return made


def install(X):
    """M60C nel .blend dell'esterno. Si puo' ripetere: toglie la vampa di prima e la rifa'"""
    for o in [o for o in bpy.data.objects if o.name.startswith("Flash_")]:
        bpy.data.objects.remove(o)
    for block in (bpy.data.meshes, bpy.data.actions):
        for d in [d for d in block if "Flash_" in d.name and not d.users]:
            block.remove(d)
    images(force=True)
    material("m60")
    for gun, arg in GUN_ARGS.items():
        add("m60", gun, bpy.data.objects["CONN_" + gun].matrix_world.translation, arg)
    print("VAMPA: %d canne, argomenti %s" % (len(GUN_ARGS), sorted(GUN_ARGS.values())))


def to_edm():
    """materiali ED al posto di quelli da render: come le fiamme di fire.py (base nera, emissivo, ALPHA_BLENDING), che in DCS si vedono"""
    from materials.materials import build_material_descriptions
    from materials.material_default import DefaultMaterial
    for kind, (_l, _r, _f, glow, opacity) in KINDS.items():
        m = bpy.data.materials.get("OV10_Flash_" + kind)
        if not m:
            continue
        nt = m.node_tree
        nt.nodes.clear()
        g = nt.nodes.new(type=DefaultMaterial.node_group_name)
        g.post_init(build_material_descriptions()[DefaultMaterial.name])
        t = {}
        for img, out, sock in ((IMG + "_diff", "Color", "Base Color"), (IMG + "_diff", "Alpha", "Base Alpha*"), (IMG + "_glow", "Color", "Emissive")):
            if img not in t:
                t[img] = nt.nodes.new("ShaderNodeTexImage")
                t[img].image = bpy.data.images[img]
            nt.links.new(t[img].outputs[out], g.inputs[sock])
        g.transparency, g.shadow_caster = 'ALPHA_BLENDING', 'SHADOW_CASTER_NO'
        g.inputs["Emissive Value"].default_value, g.inputs["Opacity Value"].default_value = glow, opacity
        g.inputs["Opacity Fresnel Factor"].default_value, g.inputs["Opacity Fresnel Power"].default_value = FRESNEL
        nt.links.new(g.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    for o in bpy.data.objects:
        if o.name.startswith("Flash_"):
            o.hide_render = o.hide_viewport = False


def shown(arg):
    """quale delle otto forme si vede con l'argomento a questo valore; None = nessuna"""
    if arg < BANDS[0]:
        return None
    q = arg - .5 if arg >= BANDS[N] else arg
    return next((k for k in range(N) if q < BANDS[k + 1]), N - 1)
