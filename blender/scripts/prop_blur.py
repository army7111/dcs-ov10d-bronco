"""
Eliche in moto: gradini di scia, al posto del salto pale / disco che c'era fino al 29/12.

Perche' non il sistema di DCS (3ARG_PROC_BLUR): ha un solo verso per tutto l'aereo, le nostre girano una contro l'altra. E gli argomenti 407, 408, 413, 414, 475, 476
non sono tutti nostri: DCS ci scrive sopra ogni tanto e a eliche ferme le pale saltavano (t_elica, 29/12). Percio' due serie di eliche:
  A  407/408 giro, 413/414 passo: le muove DCS negli aerei dell'IA; il disco si vede col ruotino su (argomento 0)
  B  argomenti nostri 490..497, scritti dalla DLL e trasmessi in rete; 498 = 1 mostra B e nasconde A
490/491 giro 0..1; 492/493 passo come 413; 494/495 scia N = angolo spazzato da una pala nel tempo di posa / 120 gradi, 0 ferma .. 1 disco pieno;
496/497 scia F, uguale, con le pale in bandiera; fra -1 e 0 la scia piena di quella serie svanisce (1 e -1 sono la stessa figura): serve al passaggio N <-> F.
Ogni gradino e' la sagoma vera delle pale sfumata lungo il giro: due figure vicine si incrociano con l'opacita' animata. Tempo di posa 1/40 s [STIMA, come l'occhio].
"""
from math import cos, pi, radians, sin

import bpy

IMG, MAT = "ov10d_open_propblur", "OV10_PropBlur"
PHASE, PITCH, SMEAR_N, SMEAR_F, OWN = 490, 492, 494, 496, 498       # sinistra; destra = +1, salvo OWN
N_AT = (.08, .17, .30, .50, .75, 1.0)               # valori di N dove ogni gradino e' pieno; angolo di scia = 120 * valore
F_AT = (.08, .25, 1.0)                              # in bandiera da davanti si vede solo lo spessore: bastano tre
FIRST = .03                                         # sotto, solo pale solide
ROWS = [("N", a) for a in N_AT] + [("F", a) for a in F_AT]
SIZE, ROW = 1024, 112                               # atlante polare: 120 gradi in orizzontale, dal mozzo alla punta in ogni riga
R0 = 0.20
TIP = 2.0                                           # le punte dipinte chiare spiccano piu' della loro superficie [STIMA]


def paint(R, blade, beta, bend, axis, bands):
    """colore e alfa dell'atlante. blade = (raggio, corda, spessore), beta(r, R) svergolamento in volo, bend = gradi in piu' in bandiera,
    axis = asse del passo in frazione di corda, bands = fasce della punta (exterior_parts.BANDS)"""
    import numpy as np
    rgb, alpha = np.full((SIZE, SIZE, 3), .045), np.zeros((SIZE, SIZE))
    r = R0 + (np.arange(ROW) - 3) / (ROW - 7) * (R - R0)
    rb, c, t = (np.array(q) for q in zip(*blade))
    chord, thick = np.interp(r, rb, c), np.interp(r, rb, t)
    phi = ((np.arange(SIZE) + .5) / SIZE - .5) * 2 * pi / 3
    d = phi[1] - phi[0]
    band = np.full((ROW, 3), .045)
    tip, red = r > R - bands[0], (r > R - bands[1]) & (r < R - bands[2])
    band[tip], band[red] = (.82, .82, .80), (.66, .13, .08)
    edge = np.clip((R - r) / .010, 0, 1) * np.clip((r - R0) / .02, 0, 1)
    for k, (kind, a) in enumerate(ROWS):
        b = np.radians([beta(max(q, R0), R) + (bend if kind == "F" else -8) for q in r])      # a terra e in volo il passo sta fra 0 e +25: una via di mezzo
        flat, deep = chord * np.cos(b), .5 * thick * chord * np.abs(np.sin(b))
        lo, hi = np.minimum((axis - 1) * flat, axis * flat) - deep, np.maximum((axis - 1) * flat, axis * flat) + deep
        s = np.clip(((phi[None] - lo[:, None] / r[:, None]) / d + .5), 0, 1) * np.clip(((hi[:, None] / r[:, None] - phi[None]) / d + .5), 0, 1)
        n = max(int(round(radians(120 * a) / d)), 1)
        box = np.zeros(SIZE)
        box[:n] = 1 / n
        s = np.fft.irfft(np.fft.rfft(s, axis=1) * np.fft.rfft(np.roll(box, -(n // 2))), SIZE, axis=1).clip(0, 1)
        if a == 1.0:
            s[:] = s.mean(axis=1, keepdims=True)
        s = np.where(tip[:, None], np.minimum(s * (1 + (TIP - 1) * a), 1), s) * edge[:, None]
        rgb[k * ROW:(k + 1) * ROW], alpha[k * ROW:(k + 1) * ROW] = band[:, None], s
        print("SCIA", kind, a, "alfa media a 0.4 R, 0.75 R, punta: %.2f %.2f %.2f, massima %.2f" % (*(s[int(ROW * q)].mean() for q in (.29, .70, .95)), s.max()))
    return rgb.astype(np.float32), alpha.astype(np.float32)


def disc(name, hub, R, sy, row, mat, seg=60, rings=(R0, .30, .46, .70, 1.0)):
    """disco appena conico con UV polari sulla riga dell'atlante; una pala sta in alto (90 gradi), il giro va nel verso di sy"""
    rings = list(rings) + [R]
    V, F, UV = [], [], []
    for r in rings:
        for s in range(3):
            for i in range(seg // 3 + 1):
                f = (s - .5) * 2 * pi / 3 + 2 * pi * i / seg
                a = pi / 2 + sy * f
                q = r / cos(pi / seg) if r == R else r
                V.append((hub[0] + .02 * r / R, hub[1] + q * cos(a), hub[2] + q * sin(a)))
                UV.append((i * 3 / seg, (row * ROW + 3.5 + (r - R0) / (R - R0) * (ROW - 7)) / SIZE))
    m = seg // 3 + 1
    for g in range(len(rings) - 1):
        for s in range(3):
            for i in range(m - 1):
                p = (g * 3 + s) * m + i
                F.append((p, p + 3 * m, p + 3 * m + 1, p + 1) if sy > 0 else (p + 1, p + 3 * m + 1, p + 3 * m, p))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    lay = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        lay.data[lp.index].uv = UV[lp.vertex_index]
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def fade(k):
    """opacita' del gradino k sul suo argomento: [(valore, opacita')] fra -1 e 1"""
    kind, a = ROWS[k]
    at = N_AT if kind == "N" else F_AT
    i = at.index(a)
    ks = [(at[i - 1], 0.0) if i else (FIRST, 0.0), (a, 1.0)]
    if i + 1 < len(at):
        return [(-1, 0.0)] + ks + [(at[i + 1], 0.0), (1, 0.0)] if at[i + 1] < 1 else [(-1, 0.0)] + ks + [(1, 0.0)]
    return [(-1, 1.0), (-.01, 0.0)] + ks


def shown(k):
    ks = fade(k)
    out, last = {}, None
    for (a, v), nxt in zip(ks, ks[1:] + [(1.1, 0)]):
        on = v > 0 or nxt[1] > 0 and nxt[0] <= 1
        if on != last:
            out[a] = last = on
    if ks[-1][1] > 0:
        out[1.1] = False
    return out


def hang(o, parent):
    """cambia padre senza muovere: "o.parent =" azzera matrix_parent_inverse, e le pale finirebbero a due metri dal mozzo"""
    inv = o.matrix_parent_inverse.copy()
    o.parent = parent
    o.matrix_parent_inverse = inv


def build(level, linked):
    """nella scena da esportare, a semplificazione fatta: materiali, dischi, serie B. A 5 km e oltre solo il disco pieno"""
    import damage
    from objects_custom_props import get_edm_props
    pairs = [(IMG, "Color", "Base Color"), (IMG, "Alpha", "Base Alpha*")]
    mats, total = {}, 0
    for k in range(len(ROWS)):
        mats[k] = bpy.data.materials.new("%s_%s%d" % (MAT, ROWS[k][0], k))
        mats[k].use_nodes = True
        g = linked(mats[k], pairs)
        g.transparency, g.shadow_caster = 'ALPHA_BLENDING', 'SHADOW_CASTER_NO'
        s = g.inputs["Opacity Value"]
        for a, v in fade(k):
            s.default_value = v
            s.keyframe_insert("default_value", frame=100 * (1 + a))
        s.default_value = 1.0
        for fc in mats[k].node_tree.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    g = linked(bpy.data.materials[MAT], pairs)
    g.transparency, g.shadow_caster = 'ALPHA_BLENDING', 'SHADOW_CASTER_NO'
    seg, rings = ((60, (R0, .30, .46, .70, 1.0)), (36, (R0, .46, .90)), (24, (R0, .60)), (12, (R0,)), (12, (R0,)))[level]
    last_n = len(N_AT) - 1

    for j, (side, sy) in enumerate((("L", 1), ("R", -1))):
        hub, old = bpy.data.objects["PropHub_" + side], bpy.data.objects["PropBlur_" + side]
        R = max((v.co.yz.length for v in old.data.vertices), default=0) if not old.get("raggio") else old["raggio"]
        blades = [o for o in bpy.data.objects if o.name.startswith("Prop_%s_blade" % side)]
        # serie A: l'IA riceve da DCS solo il giro (475 resta 0: t_elica_volo), quindi decide il carrello: su = in volo = disco, giu' = pale
        old.data = disc("x", (0, 0, 0), R, sy, last_n, bpy.data.materials[MAT], seg, rings).data
        bpy.data.objects.remove(bpy.data.objects["x"])
        old.matrix_parent_inverse.identity()
        old.matrix_basis.identity()
        get_edm_props(old).TWO_SIDED = True
        a_side = damage.gate(OWN, {-1: True, .5: False}, "PropA_" + side, [], hub)
        old.parent = damage.gate(0, {-1: True, .5: False}, "PropA_%s_disc" % side, [], a_side)
        slow = damage.gate(0, {-1: False, .5: True}, "PropA_%s_slow" % side, [], a_side)
        roots = [o for o in hub.children if o.name.startswith("PropRoot_" + side)]
        # serie B: copia di pale e perni sugli argomenti nostri
        spin = bpy.data.objects.new("PropOwn_" + side, None)
        bpy.context.scene.collection.objects.link(spin)
        spin.parent, spin.location = damage.gate(OWN, {-1: False, .5: True}, "PropB_" + side, [], hub.parent), hub.location
        spin.rotation_mode = 'XYZ'
        for k in range(9):
            spin.rotation_euler[0] = radians(45 * k * sy)
            spin.keyframe_insert("rotation_euler", index=0, frame=round(100 + 12.5 * k, 1))
        spin.rotation_euler[0] = 0
        spin.animation_data.action.name = "%d_PropOwn_%s" % (PHASE + j, side)
        still = damage.gate(SMEAR_N + j, {-1: False, -.01: True, .08: False}, "PropB_%s_slowN" % side, [], spin)
        still = damage.gate(SMEAR_F + j, {-1: False, -.01: True, .08: False}, "PropB_%s_slowF" % side, [], still)
        for root in roots:
            twin = root.copy()
            bpy.context.scene.collection.objects.link(twin)
            hang(twin, still)
            hang(root, slow)
            for pit in root.children:
                p2 = pit.copy()
                bpy.context.scene.collection.objects.link(p2)
                hang(p2, twin)
                p2.animation_data.action = pit.animation_data.action.copy()
                p2.animation_data.action.name = "%d_PropOwnPitch_%s_%s" % (PITCH + j, side, root.name[-1])
                for b in pit.children:
                    b2 = b.copy()
                    b2.name = b.name.replace("Prop_", "PropOwnBlade_")
                    bpy.context.scene.collection.objects.link(b2)
                    hang(b2, p2)
        for k, (kind, a) in enumerate(ROWS):
            if level > 3 and a < 1:
                continue
            arg = (SMEAR_N if kind == "N" else SMEAR_F) + j
            o = disc("PropSmear_%s_%s%d" % (side, kind, k), (0, 0, 0), R, sy, k, mats[k], seg, rings)
            o.parent = damage.gate(arg, shown(k), "PropB_%s_%s%d" % (side, kind, k), [], spin)
            get_edm_props(o).TWO_SIDED = True
            get_edm_props(o).OPACITY_VALUE_ARG = arg
            total += damage.tris(o)
    # le pale nostre stanno dove stanno quelle di prima, col mozzo in mezzo
    bpy.context.view_layer.update()
    for b in [o for o in bpy.data.objects if o.name.startswith("PropOwnBlade_")]:
        a = bpy.data.objects[b.name.replace("PropOwnBlade_", "Prop_")]
        hub = bpy.data.objects["PropHub_" + b.name.split("_")[1]].matrix_world.translation
        reach = [min((o.matrix_world @ v.co - hub).yz.length for v in o.data.vertices) for o in (a, b)]
        assert max(reach) < 0.45, ("pala staccata dal mozzo", b.name, reach)
    print("ELICHE livello %d: scie %d triangoli" % (level, total))
