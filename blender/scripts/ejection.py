"""
Eiezione: gli oggetti che DCS crea quando l'equipaggio si lancia (crew_members in OV-10D.lua).
  ov10_seat_pilot, ov10_seat_observer   sedile LW-3B con l'uomo             (ejection_seat_name)
  ov10_crew_parachute                   uomo appeso al paracadute, uno per i due posti (pilot_name)
  ov10_parachute_down                   paracadute afflosciato a terra      (drop_parachute_name)

Uso: blender -b --python blender/scripts/ejection.py -- [--solo=nome,nome] [--lod=0,1,2] [--immagini=cartella [--viste=nome,...]] [--texture]
Con --immagini non esporta: rende le fasi. Controllo: tools/check_ejection.py.

CONVENZIONI, misurate sui modelli di F-86F, L-39C, F-15C, C-101, F-15E, F-4E, F-16C, AV-8B, Su-27, MB-339 (nodi, argomenti e ingombri; nessuna geometria copiata):
  assi       X avanti, Y su, Z a destra, metri, scala 1. Origine alla vita dell'uomo: a terra, in piedi, la suola e' a Y -1.00. Sul velivolo l'origine e' "pos".
  sedile     arg 0: 0 sedile e uomo, 1 solo sedile (soglie fra 0.1 e 0.99 secondo il modulo). arg 10: >= 0.5 nasconde la testa (vista in prima persona).
             arg 3: 0..0.3 paracadute che si apre mentre l'uomo lascia il sedile (F-15C, F-15E, F-16C, A-10, AV-8B, Su-27). arg 1: paracadute freno: l'LW-3B non lo ha.
  uomo       arg 3, 0..1: 0 in piedi, 0.01 cade, 0.02-0.2 il paracadute esce e si gonfia, 0.25-0.333 discesa ferma, poi atterraggio, a terra supino,
             0.85 di nuovo in piedi, oltre 0.96 il paracadute sparisce. I fotogrammi dei modelli vanno a 300 per unita': a 30 al secondo sono 10 s [STIMA].
             arg 5 cammina (0..0.233), arg 6 corre (0..0.283), arg 8 cade colpito e resta a terra (0..0.227), arg 10 testa. Linee di collisione LEGS, BODY, SHOULDERS.
  a terra    paracadute fermo dietro l'uomo, da X -1 a -12, suolo a Y -1.

FONTI: sedile, kit e paracadute NATOPS NAVAIR 01-OV10D-1, 1-43..1-47 e fig. 1-20: vela piatta da 28 ft, estratta da un propulsore; la forza delle bretelle stacca lo
schienale dalla vasca. L'uomo scende con schienale e kit addosso [ejectionsite.com/lw3bseat.htm]. 28 spicchi di quattro pezzi [NAVEDTRA 14218, cap. 1]; 14 funi continue da 75 ft 4 in
[tpub.com/1ase2]: tolti i 28 ft sulla vela restano 7.2 m dall'orlo alle maglie. Colori bianco, verde, sabbia, arancio [USAF, 127wg.ang.af.mil, vela C-9].
STIME: che la vela del Bronco avesse quei quattro colori, e la loro disposizione (quattro settori di sette spicchi); diametro gonfio 0.68 di quello piatto; bretelle 0.70 m;
paracadute pilota 0.9 m; pose e tempi delle fasi (quelli dei modelli ufficiali); kit che pende dietro le cosce.
"""
import bpy, bmesh, math, os, sys
import numpy as np
from math import radians, sin, cos, pi, sqrt
from mathutils import Matrix, Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import mount_pilot, mount_seat

SHAPES = os.path.join(PROJECT, "mod", "OV-10D", "Shapes")
TEX = os.path.join(PROJECT, "blender", "textures")
BLEND = os.path.join(PROJECT, "blender", "ov10d_exterior.blend")
ORIGIN = {"front": Vector((2.70, 0.0, -0.10)), "rear": Vector((1.45, 0.0, 0.0))}      # "pos" di crew_members, coordinate Blender dell'aereo (X avanti, Y a sinistra, Z su)
JOINT = {"front": Vector((2.62, 0, -0.43)), "rear": Vector((1.37, 0, -0.33))}          # incontro cuscino-schienale: SEATS di build_exterior.py, posti di mount_seat.mount
GROUND = -1.0
DIST = (100.0, 500.0, 5000.0)                       # come i modelli di serie
SEAT_TRIS, MAN_TRIS = (40000, 9000, 1500), (12000, 3500, 800)
NAMES = {"front": "ov10_seat_pilot", "rear": "ov10_seat_observer"}
RING = Vector((0.23, 0.0, -0.34))                    # anello a D nel sedile, dai texel gialli e neri della sua texture
SIT_HIP = Vector((0.08, 0, -0.225))                 # anca nel sedile: come mount_pilot, P(2.22, 0, 1.575) meno l'origine
OPEN_AT, GONE_AT, RELEASE = 0.012, 0.96, 0.655      # argomento 3: vela visibile, vela sparita, attacchi delle bretelle aperti
STEADY = (0.25, 0.335)
# pugno: centro del foro fra dita e palmo (dal polso) e suo asse (mignolo -> indice), nel riposo del file. Misurati sulle ossa delle dita e sulla mesh
FIST = {"Left": (Vector((0.121, 0.040, -0.058)), Vector((0.050, -0.045, 0.012)).normalized()), "Right": (Vector((0.078, 0.066, -0.007)), Vector((0.012, 0.012, 0.074)).normalized())}
RISER, SPREAD = 0.70, (0.10, 0.25)                   # bretelle; maglie: mezza distanza avanti-dietro e laterale
GRIP, WRIST = 0.50, 55                               # presa: frazione della bretella dalla spalla; gradi che il polso puo' piegarsi


# ------------------------------------------------------------------ utilita'
def clear():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.armatures, bpy.data.actions, bpy.data.materials):
        for x in list(coll):
            coll.remove(x)


def link(name, data):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    return o


def pchip(ts, ys, t):
    """interpolazione cubica che non supera mai i valori dati: due chiavi uguali = fermo"""
    if t <= ts[0]:
        return ys[0]
    if t >= ts[-1]:
        return ys[-1]
    n = len(ts)
    h = [ts[i + 1] - ts[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = max(k for k in range(n - 1) if ts[k] <= t)
    u = (t - ts[i]) / h[i]
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * ys[i] + (u ** 3 - 2 * u ** 2 + u) * h[i] * m[i] + (-2 * u ** 3 + 3 * u ** 2) * ys[i + 1] + (u ** 3 - u ** 2) * h[i] * m[i + 1])


def smooth(a, b, t):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def material(name, tex):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = image(tex + "_diff", False)
    nt.links.new(t.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.75
    m["tex"] = tex
    return m


def image(name, data=True):
    img = bpy.data.images.get(name)
    if not img:
        p = os.path.join(TEX, name + ".png")
        if not os.path.exists(p):
            return None
        img = bpy.data.images.load(p)
        img.name = name
        if data:
            img.colorspace_settings.name = 'Non-Color'
    return img


# ------------------------------------------------------------------ uomo
BONES = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head"] + [s + b for s in ("Left", "Right") for b in ("Shoulder", "Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot", "ToeBase")]
PARENT = {"Hips": None, "Spine": "Hips", "Spine1": "Spine", "Spine2": "Spine1", "Neck": "Spine2", "Head": "Neck"}
for _s in ("Left", "Right"):
    PARENT.update({_s + "Shoulder": "Spine2", _s + "Arm": _s + "Shoulder", _s + "ForeArm": _s + "Arm", _s + "Hand": _s + "ForeArm",
                   _s + "UpLeg": "Hips", _s + "Leg": _s + "UpLeg", _s + "Foot": _s + "Leg", _s + "ToeBase": _s + "Foot"})
TIP = {"Arm": "ForeArm", "ForeArm": "Hand", "UpLeg": "Leg", "Leg": "Foot"}

# Una posa: x, y anche (z la da' il suolo se "g" = 1, altrimenti z); pit, rol, yaw del bacino (pit + = in avanti); sh inclinazione del tronco; sp curvatura della schiena;
# hp, hy testa giu' e a sinistra; lt, ls, rt, rs coscia e stinco (avanti, in fuori) rispetto al bacino, 0 = in giu'; lf, rf punta del piede in giu', rispetto al suolo;
# la, lw, ra, rw braccio e avambraccio rispetto al torace; ik = quanto le mani stanno sul bersaglio; tm = bersaglio, 0 bretelle, 1 fibbie sulle spalle, 2 anello a D.
STAND = dict(x=0, y=0, z=0, g=1, pit=0, rol=0, yaw=0, sh=8, sp=0, hp=4, hy=0, lt=(1, 5), ls=(-3, 2), rt=(1, 5), rs=(-3, 2), lf=0, rf=0,
             la=(2, 12), lw=(16, 6), ra=(2, 12), rw=(16, 6), ik=0, tm=0, kit=0)
# gambe raccolte contro il sedile, mani sull'anello a D fra le gambe [1-46], schiena e testa indietro
SIT = dict(STAND, x=SIT_HIP.x, z=SIT_HIP.z, g=0, sh=-8, sp=0, hp=0, lt=(90, 13), rt=(90, 13), ls=(-14, 0), rs=(-14, 0), lf=22, rf=22, la=(34, 4), lw=(52, -20), ra=(34, 4), rw=(52, -20), ik=1, tm=2)


def P(base, **k):
    return dict(base, **k)


HANG = P(SIT, tm=0, x=0.05, z=0.07, sh=4, sp=4, hp=10, hy=8, lt=(16, 5), ls=(-7, 3), rt=(23, 6), rs=(-1, 4), lf=28, rf=24, la=(150, 22), lw=(170, 6), ra=(150, 22), rw=(170, 6), ik=1, kit=1)
FALL = P(SIT, ik=0, tm=0, x=0.07, z=-0.16, sh=-4, sp=8, hp=8, lt=(78, 11), rt=(70, 12), ls=(6, 6), rs=(-8, 7), lf=30, rf=30, la=(48, 24), lw=(78, 4), ra=(44, 26), rw=(72, 6))
SUPINE = P(SIT, ik=0, tm=0, g=1, x=-0.48, pit=-90, sh=2, sp=3, hp=14, hy=0, lt=(30, 9), ls=(-26, 5), rt=(16, 11), rs=(-14, 6), lf=0, rf=-25, la=(35, 42), lw=(75, 10), ra=(20, 50), rw=(50, 25))
LAND = [(0.0, STAND), (0.008, FALL), (0.022, FALL),
        (0.045, P(FALL, pit=-14, z=-0.12, hp=24, lt=(96, 12), rt=(90, 13), ls=(36, 8), rs=(28, 8), la=(18, 38), lw=(52, 22), ra=(14, 40), rw=(46, 24))),
        (0.075, P(FALL, pit=-24, z=-0.05, hp=26, lt=(72, 10), rt=(62, 12), ls=(44, 9), rs=(36, 9), la=(88, 44), lw=(112, 22), ra=(80, 46), rw=(104, 24), kit=0.3)),
        (0.110, P(HANG, pit=12, hp=12, lt=(-6, 8), rt=(2, 9), ls=(-38, 6), rs=(-30, 6), ik=0.7, kit=0.9)),
        (0.150, P(HANG, pit=-9, lt=(36, 7), rt=(42, 8), ls=(4, 5), rs=(8, 5))),
        (0.195, P(HANG, pit=4, lt=(8, 6), rt=(14, 7), ls=(-14, 4), rs=(-8, 4))),
        (STEADY[0], HANG), (STEADY[1], HANG),
        (0.345, P(HANG, g=1, x=0.02, pit=6, lt=(52, 5), rt=(56, 6), ls=(-42, 3), rs=(-38, 3), lf=4, rf=4, hp=18, kit=0.8)),
        (0.357, P(HANG, g=1, x=-0.10, pit=-14, rol=8, lt=(104, 8), rt=(108, 9), ls=(-26, 5), rs=(-20, 5), lf=0, rf=0, hp=24, sp=14, kit=0.4)),
        (0.378, P(HANG, g=1, x=-0.36, pit=-58, rol=14, lt=(104, 9), rt=(98, 10), ls=(24, 7), rs=(10, 7), lf=-30, rf=-20, hp=28, sp=14, kit=0.2)),
        (0.405, P(SUPINE, pit=-92, rol=5, lt=(66, 10), rt=(54, 12), ls=(18, 8), rs=(4, 8), lf=-60, rf=-50, ik=0.6)),
        (0.450, SUPINE), (0.540, SUPINE), (0.590, P(SUPINE, ik=1, tm=1, hp=22)), (0.650, P(SUPINE, ik=1, tm=1, hp=22)),
        (0.700, P(SUPINE, x=-0.46, pit=-22, sp=20, hp=10, lt=(100, 9), rt=(92, 12), ls=(-8, 6), rs=(12, 8), lf=0, rf=-10, la=(-34, 26), lw=(-18, 16), ra=(38, 14), rw=(60, 0))),
        (0.750, P(STAND, x=-0.40, pit=22, sp=14, hp=-4, rt=(16, 8), rs=(-72, 4), rf=66, lt=(107, 8), ls=(18, 5), lf=0, la=(42, 14), lw=(56, -4), ra=(20, 22), rw=(30, 10))),
        (0.800, P(STAND, x=-0.14, pit=34, sp=16, hp=-14, lt=(80, 6), ls=(9, 4), rt=(50, 6), rs=(-20, 4), rf=34, la=(20, 14), lw=(44, 0), ra=(0, 18), rw=(20, 6))),
        (0.860, P(STAND, sp=3)), (0.900, STAND), (1.0, STAND)]
LEAVE = [(0.0, SIT), (0.022, SIT)] + [k for k in LAND if 0.04 < k[0] <= STEADY[1]]       # sul sedile: stessa apertura, senza atterraggio
PRONE = P(STAND, x=0.62, y=0.16, pit=86, yaw=10, sh=4, hp=-14, hy=40, lt=(-2, 12), ls=(-8, 8), rt=(4, 9), rs=(-3, 6), lf=152, rf=150, la=(172, 52), lw=(176, 8), ra=(8, 32), rw=(6, 18))
KNEEL = P(STAND, x=0.14, pit=10, sp=16, hp=16, lt=(6, 9), ls=(-96, 5), rt=(2, 10), rs=(-100, 5), lf=64, rf=64, la=(-4, 16), lw=(10, 8), ra=(-6, 18), rw=(8, 8))
SHOT = [(0.0, STAND), (0.03, P(STAND, x=0.03, sp=14, hp=20, lt=(24, 7), ls=(-32, 4), rt=(18, 8), rs=(-28, 5), la=(20, 20), lw=(60, -10))), (0.066, KNEEL), (0.133, KNEEL),
        (0.166, P(KNEEL, x=0.38, y=0.08, pit=52, lt=(-6, 10), rt=(-8, 11), ls=(-62, 6), rs=(-66, 6), la=(80, 34), lw=(90, 40))), (0.19, PRONE), (0.2267, PRONE)]


def step(t, period, amp, flex0, flex, lean, arm, elbow, t0, a, b, c, d):
    """passo alternato fra due pose in piedi, piede sinistro avanti a t0"""
    e = smooth(a, b, t) * (1 - smooth(c, d, t))
    p = dict(STAND)
    for s, ph in (("l", 0.0), ("r", pi)):
        w = 2 * pi * (t - t0) / period + ph
        th = e * amp * cos(w)
        kn = e * (flex0 + flex * max(0.0, -sin(w - 0.35)) ** 1.5) + 4 * (1 - e)
        p[s + "t"] = (1 * (1 - e) + th + e * 4, 5 - 2 * e)
        p[s + "s"] = (p[s + "t"][0] - kn, 2)
        p[s + "f"] = e * (max(0.0, -sin(w - 0.35)) * 45 - 14 * max(0.0, cos(w)) ** 3)
        up = 2 * (1 - e) - e * arm * cos(w)
        p[s + "a"], p[s + "w"] = (up, 12), (up + 14 * (1 - e) + e * elbow, 6 - 6 * e)
    p.update(pit=e * lean, sp=e * lean * .5, hp=4 - e * lean)
    return p


def walk(t):
    return step(t, 0.1067, 24, 6, 44, 4, 22, 24, 0.0533, 0.013, 0.045, 0.165, 0.205)


def run(t):
    return step(t, 0.080, 36, 18, 78, 12, 36, 84, 0.0533, 0.013, 0.045, 0.175, 0.235)


def pose_at(keys, t):
    if callable(keys):
        return keys(t)
    ts = [k[0] for k in keys]
    out = {}
    for n in STAND:
        v = [k[1][n] for k in keys]
        out[n] = tuple(pchip(ts, [x[i] for x in v], t) for i in range(2)) if isinstance(v[0], tuple) else pchip(ts, v, t)
    return out


def Ry(a):
    return Matrix.Rotation(radians(a), 3, 'Y')


def direction(f, o, side):
    f, o = radians(f), radians(o)
    return Vector((sin(f) * cos(o), side * sin(o), -cos(f) * cos(o)))


class Man:
    """scheletro e mesh del pilota (mount_pilot.py) in assi nostri: X avanti, Y a sinistra, Z su, anca del file nell'origine"""
    def __init__(self, tris):
        old = set(bpy.data.objects)
        old_img = set(bpy.data.images)
        bpy.ops.import_scene.fbx(filepath=mount_pilot.SRC)
        new = [o for o in bpy.data.objects if o not in old]
        self.arm = next(o for o in new if o.type == 'ARMATURE')
        self.body = next(o for o in new if o.type == 'MESH')
        for i in [i for i in bpy.data.images if i not in old_img]:
            bpy.data.images.remove(i)
        M = Matrix.Rotation(radians(90), 4, 'Z') @ Matrix.Scale(mount_pilot.SCALE, 4) @ Matrix.Translation(-mount_pilot.HIP_FILE)
        for o in (self.body, self.arm):
            W = o.matrix_world.copy()
            o.parent = None
            o.matrix_world.identity()
            o.data.transform(M @ W)
            o.animation_data_clear()
        self.arm.name = self.arm.data.name = "Uomo"
        self.body.modifiers.clear()
        me = self.body.data
        self.groups(me)
        mount_pilot.reduce(self.body, tris)
        me = self.body.data
        self.weights(me)
        self.bones()
        me.materials.clear()
        me.materials.append(material("OV10_Pilot", "ov10d_pilot"))
        self.V = np.array([v.co[:] for v in me.vertices])

    def groups(self, me):
        """dita, punta del piede e della testa finiscono nell'osso che le porta: 22 ossa invece di 54"""
        vg = self.body.vertex_groups
        keep = {n: vg.get("mixamorig:" + n) or vg.new(name="mixamorig:" + n) for n in BONES}
        into = {}
        for g in vg:
            n = g.name.replace("mixamorig:", "")
            if n in BONES:
                into[g.index] = n
            elif "Hand" in n:
                into[g.index] = ("Left" if n.startswith("Left") else "Right") + "Hand"
            elif "Toe" in n:
                into[g.index] = ("Left" if n.startswith("Left") else "Right") + "ToeBase"
            else:
                into[g.index] = "Head"
        W = np.zeros((len(me.vertices), len(BONES)))
        for v in me.vertices:
            for g in v.groups:
                W[v.index, BONES.index(into[g.group])] += g.weight
        self.write(W)

    def write(self, W):
        order = np.argsort(-W, 1)
        for i in range(len(W)):
            W[i, order[i, 4:]] = 0
        W[W < 0.02] = 0
        s = W.sum(1)
        W[s == 0, 0] = 1
        W /= W.sum(1, keepdims=True)
        vg = self.body.vertex_groups
        vg.clear()
        for k, n in enumerate(BONES):
            g = vg.new(name=n)
            for i in np.nonzero(W[:, k])[0]:
                g.add([int(i)], float(W[i, k]), 'REPLACE')
        self.W = W

    def clean(self, W, me):
        """nel file, seduto con le mani in grembo, braccio e mano tirano anche i vertici della coscia e del fianco che toccano: a braccia alzate ne uscivano schegge.
        Coscia e anca: niente braccio. Fianco: il braccio pesa meno lontano dall'omero, col passaggio graduale (la mesh li' e' unita, un taglio netto fa pieghe)"""
        V = np.array([v.co[:] for v in me.vertices])
        col = lambda *w: [k for k, n in enumerate(BONES) if n.endswith(w)]
        arm, fore, leg = col("Arm", "ForeArm", "Hand"), col("ForeArm", "Hand"), col("UpLeg", "Leg", "Foot", "ToeBase", "Hips")
        L, F = W[:, leg].sum(1), W[:, fore].sum(1)
        W[np.ix_((L > F) & (L > 0.35), arm)] = 0
        body = W[:, col("Spine", "Spine1", "Spine2", "Hips")].sum(1)
        W[np.ix_(body > F, fore)] = 0                        # l'avambraccio non nasce dal tronco: sono tubi e tasche che lo toccano
        for s in ("Left", "Right"):
            k = BONES.index(s + "Arm")
            a, b = (np.array(self.arm.data.bones["mixamorig:" + s + n].head_local[:]) for n in ("Arm", "ForeArm"))
            d = b - a
            u = np.clip((V - a) @ d / (d @ d), 0, 1)
            r = np.linalg.norm(V - a - u[:, None] * d, axis=1)
            other = W.sum(1) - W[:, k]
            W[:, k] *= np.where((u > 0.25) & (other > 0.05), (1 - np.clip((r - 0.060) / 0.04, 0, 1)) * (1 - np.clip((u - 0.45) / 0.2, 0, 1) * np.clip(other * 4, 0, 1)), 1)

    def weights(self, me):
        W = np.zeros((len(me.vertices), len(BONES)))
        for v in me.vertices:
            for g in v.groups:
                W[v.index, g.group] = g.weight
        self.clean(W, me)
        self.write(W)

    def bones(self):
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode='EDIT')
        eb = self.arm.data.edit_bones
        for b in list(eb):
            n = b.name.replace("mixamorig:", "")
            if n in BONES:
                b.name = n
            else:
                eb.remove(b)
        for b in eb:
            b.use_connect = False
        bpy.ops.object.mode_set(mode='OBJECT')
        for b in self.arm.pose.bones:
            b.rotation_mode = 'QUATERNION'
        self.B0 = {n: self.arm.data.bones[n].matrix_local.copy() for n in BONES}
        self.B = dict(self.B0)
        self.head = {n: self.B0[n].translation.copy() for n in BONES}
        self.S0 = (self.head["LeftArm"] + self.head["RightArm"]) / 2

    def solve(self, p):
        """posa -> {osso: matrice che porta il punto dal riposo alla posa}"""
        D, T = {}, {}
        yaw = Matrix.Rotation(radians(p["yaw"]), 3, 'Z')
        L = yaw @ Ry(p["pit"]) @ Matrix.Rotation(radians(p["rol"]), 3, 'X')
        hip = Vector((p["x"], p["y"], p["z"]))

        def place(n, rot):
            q = PARENT[n]
            at = T[q] @ self.head[n] if q else hip
            D[n] = rot
            T[n] = Matrix.Translation(at) @ rot.to_4x4() @ Matrix.Translation(-self.head[n])

        def aim(n, d):
            q = PARENT[n]
            rest = (self.head[n.replace("Fore", "") and ("Left" if n.startswith("Left") else "Right") + TIP[n.replace("Left", "").replace("Right", "")]] - self.head[n]).normalized()
            return (D[q] @ rest).rotation_difference(d).to_matrix() @ D[q]

        place("Hips", L @ Ry(p["sh"]))
        for i, n in enumerate(("Spine", "Spine1", "Spine2")):
            place(n, L @ Ry(p["sh"] + p["sp"] * (i + 1) / 3))
        H = L @ Matrix.Rotation(radians(p["hy"]), 3, 'Z') @ Ry(p["hp"])
        place("Neck", D["Spine2"].to_quaternion().slerp(H.to_quaternion(), 0.5).to_matrix())
        place("Head", H)
        chest = D["Spine2"] @ Ry(10)                       # nel file il tronco pende indietro di 10 gradi
        top = T["Spine2"] @ self.S0
        self.chest, self.top = chest, top
        for s, k, side in (("Left", "l", 1), ("Right", "r", -1)):
            place(s + "Shoulder", D["Spine2"])
            hand = None
            du, df = chest @ direction(*p[k + "a"], side), chest @ direction(*p[k + "w"], side)
            if p["ik"] > 0:
                S = T[s + "Shoulder"] @ self.head[s + "Arm"]
                a, b = (self.head[s + "ForeArm"] - self.head[s + "Arm"]).length, (self.head[s + "Hand"] - self.head[s + "ForeArm"]).length
                koch = chest @ Vector((0.17, side * 0.09, -0.03))
                pole = chest @ Vector((0.25, side * 1.0, -0.45)).lerp(Vector((-0.4, side * 0.9, -0.5)), max(p["tm"] - 1.0, 0.0))

                def reach(X):
                    """gomito dal lato di "pole": (direzione del braccio, direzione dell'avambraccio)"""
                    d = X - S
                    r = min(max(d.length, abs(a - b) + .01), a + b - .004)
                    d.normalize()
                    q = (pole - d * pole.dot(d)).normalized()
                    c = (a * a + r * r - b * b) / (2 * a * r)
                    e = d * (a * c) + q * (a * sqrt(max(0, 1 - c * c)))
                    return e.normalized(), (d * r - e).normalized()

                # bretella anteriore, come la mette Chute.at: il pugno la chiude, col polso piegato quanto basta
                y = (Vector((0, 1, 0)) - self.u * self.u.y).normalized()
                low = top + chest @ Vector((0.07, side * 0.115, 0.02))
                high = top + chest @ Vector((0.07, 0, 0.02)) + self.u * RISER + y.cross(self.u) * SPREAD[0] + y * side * SPREAD[1]
                strap, G = (high - low).normalized(), low.lerp(high, GRIP)
                X, onto = G, 1 - min(p["tm"], 1.0)
                for _ in range(12 if onto > 0 else 0):
                    e, f = reach(X)
                    D[s + "ForeArm"] = (D[s + "Shoulder"] @ (self.head[s + "ForeArm"] - self.head[s + "Arm"]).normalized()).rotation_difference(e).to_matrix() @ D[s + "Shoulder"]
                    D[s + "ForeArm"] = (D[s + "ForeArm"] @ (self.head[s + "Hand"] - self.head[s + "ForeArm"]).normalized()).rotation_difference(f).to_matrix() @ D[s + "ForeArm"]
                    # prima il polso gira attorno all'avambraccio (pronazione), poi si piega
                    g = D[s + "ForeArm"] @ FIST[s][1]
                    g0, s0 = (g - f * g.dot(f)).normalized(), (strap - f * strap.dot(f)).normalized()
                    turn = Quaternion(f, max(-1.9, min(1.9, math.atan2(f.dot(g0.cross(s0)), g0.dot(s0)))))
                    bend = (turn @ g).rotation_difference(strap)
                    if bend.angle > radians(WRIST):
                        bend = Quaternion(bend.axis, radians(WRIST))
                    hand = (bend @ turn).to_matrix() @ D[s + "ForeArm"]
                    X = X.lerp(G - hand @ FIST[s][0], 0.7)
                X = X.lerp(top + koch, 1 - onto)
                X = X.lerp(Vector((RING.x - 0.04, side * 0.055, RING.z + 0.150)), max(p["tm"] - 1.0, 0.0))
                e, f = reach(X)
                w = p["ik"]
                du = du.lerp(e, w).normalized()
                df = df.lerp(f, w).normalized()
                self.grip = getattr(self, "grip", {})
                self.grip[s] = (G, strap)
            place(s + "Arm", aim(s + "Arm", du))
            place(s + "ForeArm", aim(s + "ForeArm", df))
            q = D[s + "ForeArm"].to_quaternion()
            place(s + "Hand", q.slerp(hand.to_quaternion(), p["ik"] * onto).to_matrix() if hand else D[s + "ForeArm"])
            place(s + "UpLeg", aim(s + "UpLeg", L @ direction(*p[k + "t"], side)))
            place(s + "Leg", aim(s + "Leg", L @ direction(*p[k + "s"], side)))
            place(s + "Foot", yaw @ Matrix.Rotation(radians(side * 6), 3, 'Z') @ Ry(p[k + "f"]))
            place(s + "ToeBase", D[s + "Foot"])
        return T

    u = Vector((0, 0, 1))                                 # direzione delle bretelle, la da' la vela

    def skin(self, T, V=None):
        V = self.V0 if V is None else V
        h = np.c_[V, np.ones(len(V))]
        out = np.zeros((len(V), 3))
        for k, n in enumerate(BONES):
            i = np.nonzero(self.W[:, k])[0]
            if len(i):
                out[i] += self.W[i, k:k + 1] * (h[i] @ np.array(T[n]).T)[:, :3]
        return out

    def show(self, T):
        """mette lo scheletro nella posa: T riferita al riposo del file (B0)"""
        for n, b in self.basis(T).items():
            q = self.arm.pose.bones[n]
            q.location, q.rotation_quaternion, q.scale = b
        bpy.context.view_layer.update()

    def basis(self, T):
        out = {}
        for n in BONES:
            q = PARENT[n]
            pose = T[n] @ self.B0[n]
            if q:
                m = (self.B[q].inverted() @ self.B[n]).inverted() @ (T[q] @ self.B0[q]).inverted() @ pose
            else:
                m = self.B[n].inverted() @ pose
            loc, rot, _s = m.decompose()
            out[n] = (loc if n == "Hips" else Vector(), rot, Vector((1, 1, 1)))
        return out

    def bake_rest(self, T):
        """la posa T diventa il riposo: con gli argomenti 5, 6 e 8 (e 3 agli estremi) a zero l'uomo e' in piedi, comunque DCS componga gli argomenti"""
        self.body.data.vertices.foreach_set("co", self.skin(T).ravel())
        self.show(T)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.pose.armature_apply(selected=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        self.B = {n: self.arm.data.bones[n].matrix_local.copy() for n in BONES}
        self.body.data.update()


# ------------------------------------------------------------------ vela
GORES, D0 = 28, 28 * 0.3048
LINE = (75 * 0.3048 + 4 * 0.0254 - D0) / 2           # dall'orlo alla maglia
VENT, INFLATED = 0.23, 0.68
RINGS = 11


def profile():
    """raggio e quota (dall'orlo) degli anelli di cucitura: ellisse lunga quanto mezzo diametro piatto, larga 0.68 di quello"""
    a, top = INFLATED * D0 / 2, radians(97)

    def curve(b, n=400):
        th = np.linspace(0, top, n)
        r, z = a * np.sin(th), b * np.cos(th)
        return r, z, np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))]
    lo, hi = 0.5, 6.0
    for _ in range(50):
        b = (lo + hi) / 2
        lo, hi = (b, hi) if curve(b)[2][-1] < D0 / 2 else (lo, b)
    r, z, s = curve(b)
    at = np.linspace(VENT, D0 / 2, RINGS)
    R, Z = np.interp(at, s, r), np.interp(at, s, z)
    return R, Z - Z[-1], at


PR, PZ, PS = profile()
DS = np.hypot(np.diff(PR), np.diff(PZ))
H0 = sqrt(LINE ** 2 - PR[-1] ** 2)                   # quota dell'orlo sulle maglie


class Chute:
    BONES = ["ring%02d" % k for k in range(RINGS)] + ["linkLF", "linkLB", "linkRF", "linkRB", "shoulderL", "shoulderR", "pilot_chute"]

    side = 1                                              # contenitore: 1 a sinistra (pilota), -1 a destra (osservatore) [1-43]

    def __init__(self, level, top):
        """top: punto medio delle spalle nella posa di discesa (riposo della vela)"""
        self.top = Vector(top)
        self.level = level
        C = self.top + Vector((0, 0, RISER))
        self.rest = {n: Matrix.Translation(C + Vector((0, 0, H0 + PZ[k]))) for k, n in enumerate(self.BONES[:RINGS])}
        for n, x, y in (("linkLF", 1, 1), ("linkLB", -1, 1), ("linkRF", 1, -1), ("linkRB", -1, -1)):
            self.rest[n] = Matrix.Translation(C + Vector((x * SPREAD[0], y * SPREAD[1], 0)))
        for n, y in (("shoulderL", 1), ("shoulderR", -1)):
            self.rest[n] = Matrix.Translation(self.top + Vector((0.07, y * 0.115, 0.02)))
        self.rest["pilot_chute"] = Matrix.Translation(C + Vector((0, 0, H0 + PZ[0] + 1.2)))
        self.mesh()

    def mesh(self):
        lv = self.level
        rows = (list(range(RINGS)), [0, 3, 6, 8, 10], [0, 5, 10])[lv]
        across, step_, width = (4, 2, 1)[lv], (1, 1, 2)[lv], (0.005, 0.012, 0.03)[lv]
        v, f, uv, w, loose = [], [], [], [], set()

        def vert(co, bones, st):
            v.append(tuple(co)); w.append(bones); uv.append(st)
            return len(v) - 1

        def seam(k, g):
            a = 2 * pi * (g + 0.5) / GORES
            return Vector((PR[k] * cos(a), PR[k] * sin(a), 0))
        for side in (1, -1):                              # fuori e dentro: DCS disegna una faccia sola
            for g in range(0, GORES, step_):
                color = (g * 4 // GORES)
                grid = []
                for k in rows:
                    a, b = seam(k, g), seam(k, g + step_)
                    chord, flat = (b - a).length, 2 * pi * PS[k] * step_ / GORES
                    sag = 0.7 * chord * sqrt(0.375 * max(flat / chord - 1, 0)) if step_ == 1 else 0
                    out = ((a + b) / 2).normalized()
                    line_ = []
                    for i in range(across + 1):
                        q = i / across
                        co = a.lerp(b, q) + out * (sag * 4 * q * (1 - q) - (0.006 if side < 0 else 0))
                        co.z += PZ[k] * 1.0
                        line_.append(vert(self.top + Vector((0, 0, RISER + H0)) + co, [("ring%02d" % k, 1.0)], ((color + 0.015 + 0.97 * q) * 0.225, 0.01 + 0.98 * PS[k] / PS[-1])))
                    grid.append(line_)
                for A, B in zip(grid, grid[1:]):
                    for i in range(across):
                        q = (A[i], B[i], B[i + 1], A[i + 1])
                        f.append(q if side > 0 else q[::-1])

        def tube(p, q, bp, bq, r, st, flat=None):
            """fune a sezione triangolare, o cinghia (flat = direzione della larghezza)"""
            p, q = Vector(p), Vector(q)
            d = (q - p).normalized()
            s = (flat or d.cross(Vector((0.3, 0.9, 0.1)))).normalized()
            t = d.cross(s).normalized()
            sec = [s * r * cos(2 * pi * i / 3) + t * r * sin(2 * pi * i / 3) for i in range(3)] if flat is None else [s * r + t * .002, s * -r + t * .002, s * -r - t * .002, s * r - t * .002]
            n = len(sec)
            ends = [(p, [(bp, 1.0)], 0.02), (q, [(bq, 1.0)], 0.98)]
            base = len(v)
            for co, b, vv in ends:
                for i, e in enumerate(sec):
                    vert(co + e, b, (st + 0.012 * i / n, vv))
            for j in range(len(ends) - 1):
                for i in range(n):
                    f.append((base + j * n + i, base + j * n + (i + 1) % n, base + (j + 1) * n + (i + 1) % n, base + (j + 1) * n + i))
            loose.update(range(base, len(v)))
        for g in range(0, GORES, step_):                  # funi: quattro gruppi da sette, uno per maglia
            a = 2 * pi * (g + 0.5) / GORES
            n = "link" + ("L" if sin(a) > 0 else "R") + ("F" if cos(a) > 0 else "B")
            tube(self.rest[n].translation, self.top + Vector((0, 0, RISER + H0)) + seam(RINGS - 1, g), n, "ring%02d" % (RINGS - 1), width, 0.915)
        for n in ("linkLF", "linkLB", "linkRF", "linkRB"):          # bretelle: due per spalla
            s = "shoulder" + n[4]
            tube(self.rest[s].translation, self.rest[n].translation, s, n, 0.022, 0.955, flat=Vector((0, 1, 0)))      # nastro largo di traverso, come sta sulla spalla
        if lv < 2:                                        # foro in cima con le sue funi, e paracadute pilota
            for g in range(0, GORES // 2, 2):
                a, b = seam(0, g), seam(0, g + GORES // 2)
                z = self.top + Vector((0, 0, RISER + H0 + PZ[0]))
                tube(z + a, z + b, "ring00", "ring00", width, 0.915)
            c = self.rest["pilot_chute"].translation
            tube(self.top + Vector((0, 0, RISER + H0 + PZ[0])), c, "ring00", "pilot_chute", width * 1.6, 0.915)
            n = 12 if lv == 0 else 8
            for side in (1, -1):
                rr = [[vert(c + Vector((0.45 * sin(th) * cos(2 * pi * i / n), 0.45 * sin(th) * sin(2 * pi * i / n), 0.45 + 0.34 * cos(th) - (0.004 if side < 0 else 0))), [("pilot_chute", 1.0)],
                            (0.23 + 0.2 * i / n, 0.03 + 0.2 * j)) for i in range(n + 1)] for j, th in enumerate((0.02, 0.8, 1.6))]
                for A, B in zip(rr, rr[1:]):
                    for i in range(n):
                        q = (A[i], B[i], B[i + 1], A[i + 1])
                        f.append(q if side > 0 else q[::-1])
            for i in range(0, n, 3 if lv == 0 else 4):
                a = 2 * pi * i / n
                tube(c, c + Vector((0.45 * cos(a), 0.45 * sin(a), 0.44)), "pilot_chute", "pilot_chute", width * .8, 0.915)
        me = bpy.data.meshes.new("Vela")
        me.from_pydata(v, [], f)
        layer = me.uv_layers.new(name="UVMap")
        for lp in me.loops:
            layer.data[lp.index].uv = uv[lp.vertex_index]
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(material("OV10_Parachute", "ov10_parachute"))
        self.obj = link("Vela", me)
        self.V, self.w = np.array(v), w
        groups = {n: self.obj.vertex_groups.new(name=n) for n in self.BONES}
        for i, b in enumerate(w):
            for n, x in b:
                groups[n].add([i], x, 'REPLACE')
        for n in [n for n in self.BONES if not any(n == b[0] for q in w for b in q)]:
            self.obj.vertex_groups.remove(groups[n])
        a = bpy.data.armatures.new("Funi")
        self.arm = link("Funi", a)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode='EDIT')
        for n in self.BONES:
            b = a.edit_bones.new(n)
            b.head = self.rest[n].translation
            b.tail = b.head + Vector((0, 0, 0.2))
            b.roll = 0
        bpy.ops.object.mode_set(mode='OBJECT')
        for b in self.arm.pose.bones:
            b.rotation_mode = 'QUATERNION'
        self.B = {n: a.bones[n].matrix_local.copy() for n in self.BONES}

    # assetto della vela, gradi indietro (dal lato della coda) e a sinistra: in uscita va col vento relativo, poi oscilla e si ferma; a terra il vento la porta indietro
    AFT = [(0.0, 34), (0.03, 34), (0.05, 31), (0.085, 17), (0.130, -6), (0.170, 4), (0.205, -2), (STEADY[0], 0), (0.338, 0), (0.36, 6), (0.40, 20), (0.45, 40), (0.50, 60), (0.55, 76), (0.60, 85), (0.64, 88.5), (1, 88.5)]
    LEFT = [(0.0, 8), (0.04, 7), (0.11, -3), (0.17, 1.5), (0.215, 0), (STEADY[0], 0), (0.36, 0), (0.6, -6), (1, -6)]

    def axis(self, t):
        g, l = (radians(pchip([k[0] for k in K], [k[1] for k in K], t)) for K in (self.AFT, self.LEFT))
        return Vector((-sin(g) * cos(l), sin(l) * 1.0, cos(g) * cos(l))).normalized()

    def at(self, t, tops):
        """{osso: matrice dal riposo alla posa}. tops: attacchi sulle spalle (sinistra, destra)"""
        u = self.axis(t)
        y = Vector((0, 1, 0))
        y = (y - u * y.dot(u)).normalized()
        x = y.cross(u)
        S = (tops[0] + tops[1]) / 2
        # raggi: la calotta si gonfia prima dell'orlo, passa un poco oltre misura, poi si ferma
        grow = [smooth(0.050 + 0.050 * PS[k] / PS[-1], 0.125 + 0.050 * PS[k] / PS[-1], t) * (1 + 0.07 * smooth(0.13, 0.175, t) * (1 - smooth(0.175, 0.225, t))) for k in range(RINGS)]
        R = [0.09 + (PR[k] - 0.09) * grow[k] if t < STEADY[0] else PR[k] for k in range(RINGS)]
        out = smooth(OPEN_AT - 0.002, 0.045, t)
        full = PS[-1] - PS[0] + LINE
        e = full * out                                    # quanta vela e fune e' uscita: prima la cima, tirata dal propulsore
        down = smooth(0.44, 0.63, t)                      # sgonfia e stesa
        riser = RISER * smooth(0.034, 0.045, t)
        h = sqrt(LINE ** 2 - min(R[-1], LINE * .9) ** 2)
        d = [0.0] * RINGS
        d[-1] = h
        for k in range(RINGS - 2, -1, -1):
            dr = R[k + 1] - R[k]
            d[k] = d[k + 1] + sqrt(max(DS[k] ** 2 - dr * dr, 0.0)) * (1 - down) + DS[k] * down
        if out < 1:
            d = [max(0.0, e - (PS[k] - PS[0])) for k in range(RINGS)]
        near = smooth(0.034, 0.045, t)
        pack = S + (tops[1] - tops[0]).normalized().cross(Vector((0, 0, 1))) * 0.27 + Vector((0, self.side * 0.17, 0.02))      # dalla cima del contenitore
        C = pack.lerp(S + u * riser, near)
        M = {}
        fr = Matrix((x, y, u)).transposed()
        for k in range(RINGS):
            n = "ring%02d" % k
            r = R[k] / PR[k] * (1 if d[k] > 0 or t > 0.045 else 0.25)
            qp = r * (1 - down * (0.945 - 0.035 * sin(k * 2.1)))
            qy = r * (1 + down * (0.28 + 0.12 * sin(k * 1.7)))
            co = C + u * d[k] + y * (down * 0.45 * sin(k * 0.9 + 1.0))
            low = PR[k] * 1.12 * qp * abs(x.z)
            if t > STEADY[1]:
                co.z = max(co.z, GROUND + 0.03 + low)
                co.z += (GROUND + 0.03 + low - co.z) * smooth(0.60, 0.685, t)       # si posa
            co.z += down * 0.16 * abs(sin(k * 1.9))           # pieghe
            M[n] = Matrix.Translation(co) @ fr.to_4x4() @ Matrix.Diagonal((qp, qy, 1 - 0.8 * down, 1)) @ Matrix.Translation(-self.rest[n].translation)
        for n, a, b in (("linkLF", 1, 1), ("linkLB", -1, 1), ("linkRF", 1, -1), ("linkRB", -1, -1)):
            co = C + (x * a * SPREAD[0] + y * b * SPREAD[1]) * near
            if t > STEADY[1]:
                co.z = max(co.z, GROUND + 0.02)
            M[n] = Matrix.Translation(co) @ fr.to_4x4() @ Matrix.Translation(-self.rest[n].translation)
        for n, co in (("shoulderL", tops[0]), ("shoulderR", tops[1])):
            M[n] = Matrix.Translation(co) @ Matrix.Translation(-self.rest[n].translation)
        top = M["ring00"] @ self.rest["ring00"].translation
        rest_ = smooth(0.06, 0.15, t)                     # vela gonfia: il pilota si affloscia sulla calotta
        q = Quaternion((0, 1, 0), radians(-100 * rest_ * (1 - down)))
        co = top + u * (1.2 * (1 - rest_) * min(1, out * 8)) + (fr @ Vector((-0.75, 0.15, 0.02)).lerp(Vector((0.0, 0.2, 0.35)), down)) * rest_
        if t > STEADY[1]:
            co.z = max(co.z, GROUND + 0.12 + 0.16 * down)
            co.z += (GROUND + 0.28 - co.z) * smooth(0.60, 0.685, t)
        k = min(1, out * 6) * (1 - 0.45 * rest_)
        M["pilot_chute"] = Matrix.Translation(co) @ (fr @ q.to_matrix()).to_4x4() @ Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation(-self.rest["pilot_chute"].translation)
        return M

    def basis(self, M):
        out = {}
        for n in self.BONES:
            out[n] = tuple((self.B[n].inverted() @ M[n] @ self.B[n]).decompose())
        return out

    def show(self, M):
        for n, b in self.basis(M).items():
            q = self.arm.pose.bones[n]
            q.location, q.rotation_quaternion, q.scale = b
        bpy.context.view_layer.update()

    def points(self, M):
        h = np.c_[self.V, np.ones(len(self.V))]
        out = np.zeros((len(self.V), 3))
        for n in self.BONES:
            i = np.array([k for k, b in enumerate(self.w) for q in b if q[0] == n], int)
            if len(i):
                g = np.array([q[1] for k in i for q in self.w[k] if q[0] == n])
                out[i] += g[:, None] * (h[i] @ np.array(M[n]).T)[:, :3]
        return out


def parachute_texture():
    """1024 x 1024: quattro spicchi (u 0..0.9, uno per colore, v dalla cima all'orlo), poi funi e bretelle. Cuciture dei quattro pezzi, orli, trama antistrappo, nessuna scritta"""
    import texture_paint
    N = 1024
    y, x = np.mgrid[0:N, 0:N]
    u, v = (x + .5) / N, (y + .5) / N
    colors = np.array([(0.76, 0.75, 0.70), (0.33, 0.36, 0.22), (0.66, 0.55, 0.38), (0.90, 0.32, 0.07)])      # bianco, verde, sabbia, arancio [STIMA delle tinte]
    c = np.minimum((u / 0.225).astype(int), 3)
    a = np.clip(u / 0.225 - c, 0, 1)
    col = colors[c]
    rng = np.random.default_rng(10)
    n = np.zeros((N, N))
    for s, k in ((8, 1.0), (32, 0.5), (128, 0.25)):
        g = rng.normal(size=(s + 1, s + 1))
        i, j = v * s, u * s
        i0, j0 = i.astype(int), j.astype(int)
        fi, fj = i - i0, j - j0
        n += k * ((g[i0, j0] * (1 - fj) + g[i0, np.minimum(j0 + 1, s)] * fj) * (1 - fi) + (g[np.minimum(i0 + 1, s), j0] * (1 - fj) + g[np.minimum(i0 + 1, s), np.minimum(j0 + 1, s)] * fj) * fi)
    width = np.maximum(2 * pi * v * D0 / 2 / GORES, .02)                          # metri: larghezza dello spicchio a quella quota
    seam = np.minimum(a, 1 - a) * width
    shade = 1 + 0.035 * n - 0.20 * np.exp(-(seam / 0.018) ** 2)                 # nastro sopra la cucitura radiale
    crow = 0.10 * np.sin(2 * pi * (v * 46 + 3 * np.abs(a - .5))) * np.exp(-seam / 0.07)                       # grinze che partono dalle cuciture
    diag = v + (a - 0.5) * width / (D0 / 2)                                       # pezzi tagliati di sbieco
    for q in (0.34, 0.58, 0.80):
        shade -= 0.16 * np.exp(-(((diag - q) * D0 / 2) / 0.010) ** 2)
    shade -= 0.22 * (np.exp(-(((v - 0.985) * D0 / 2) / 0.02) ** 2) + np.exp(-(((v - 0.055) * D0 / 2) / 0.02) ** 2))
    shade += crow + 0.012 * ((x % 8 == 0) | (y % 8 == 0))
    col = col * shade[:, :, None]
    m = u > 0.90
    col[m] = (np.array((0.78, 0.77, 0.70)) * (1 + 0.05 * np.sin(v * 900))[:, :, None])[m]
    m = u > 0.94
    col[m] = (np.array((0.30, 0.32, 0.22)) * (1 + 0.08 * np.sin(v * 700) + 0.05 * np.sin(u * 3000))[:, :, None])[m]
    texture_paint.save_image("ov10_parachute_diff", np.clip(col, 0, 1).astype(np.float32), TEX)
    rm = np.zeros((64, 64, 3)); rm[:] = (1.0, 0.78, 0.0)
    texture_paint.save_image("ov10_parachute_roughmet", rm.astype(np.float32), TEX, non_color=True)


# ------------------------------------------------------------------ sedile
def crumbs(me, kinds, n, least=0.10):
    """le isole di facce "n" piu' piccole di least (parte dell'area della piu' grande) passano alla vasca. Le facce si toccano se i vertici coincidono: le cuciture UV non contano"""
    root = {}

    def find(a):
        while root.setdefault(a, a) != a:
            root[a] = root[root[a]]
            a = root[a]
        return a
    key = [tuple(round(c * 2000) for c in v.co) for v in me.vertices]
    mine = [p for p, k in zip(me.polygons, kinds) if k == n]
    for p in mine:
        for v in p.vertices[1:]:
            root[find(key[v])] = find(key[p.vertices[0]])
    size = {}
    for p in mine:
        r = find(key[p.vertices[0]])
        size[r] = size.get(r, 0) + p.area
    small = {r for r, a in size.items() if a < least * max(size.values())}
    for p in mine:
        if find(key[p.vertices[0]]) in small:
            kinds[p.index] = "Vasca"


def seat_parts(tag, tris, loose=False):
    """{"Vasca", "Schienale", "Kit"}: il sedile del modello esterno, diviso dove si divide quello vero. Coordinate dall'origine di quel posto"""
    with bpy.data.libraries.load(BLEND, link=False) as (a, b):
        b.objects = ["Seat_" + tag]
    o = b.objects[0]
    bpy.context.scene.collection.objects.link(o)
    old = [m for m in o.data.materials]
    o.animation_data_clear()
    o.parent = None                                          # dopo patch_ejection.py il sedile sta sotto SeatOff_*, col suo argomento 50 o 472: qui non deve venirci dietro
    o.data.transform(Matrix.Translation(-ORIGIN[tag]))
    mount_pilot.reduce(o, tris)
    me = o.data
    me.materials.clear()
    mat = bpy.data.materials.get("OV10_Seat_ej") or material("OV10_Seat_ej", "ov10d_seat")
    me.materials.append(mat)
    for m in old:
        if m and m.users == 0:
            bpy.data.materials.remove(m)
    # dalle coordinate del posto a quelle del file del sedile (mount_seat.py), dove i tagli sono dritti
    at = JOINT[tag] - ORIGIN[tag]
    M = Matrix.Translation(at) @ Matrix.Rotation(radians(-mount_seat.TILT), 4, 'Y') @ Matrix.Rotation(radians(90), 4, 'Z') @ Matrix.Diagonal(mount_seat.SCALE.to_4d()) @ Matrix.Translation(-mount_seat.JOINT)
    if tag == "rear":
        M = Matrix.Diagonal((1, -1, 1, 1)) @ M
    I = M.inverted()

    # nel sedile lo schienale si porta via anche i suoi fianchi, altrimenti restano per aria; addosso all'uomo appeso i fianchi non ci sono
    x0, x1 = (-0.300, 0.255) if loose else (-0.345, 0.315)

    def kind(c):
        q = I @ c
        gap = 0.150 + (q.z - 0.2) * 0.18                                         # fessura fra schienale e trave
        if -0.50 < q.z < 0.315 and q.y < gap and x0 < q.x < x1 and not (q.x > 0.24 and q.y > gap - 0.12 and q.z > 0.0):
            return "Schienale"
        if -0.80 < q.z < -0.44 and q.y < -0.045 and abs(q.x) < 0.355:
            return "Kit"
        return "Vasca"
    # tagli dritti: le facce a cavallo di un confine si dividono sul piano, altrimenti l'orlo viene a denti
    planes = [((0, 0, z), (0, 0, 1)) for z in (-0.50, 0.315, 0.0, -0.80, -0.44)] + [((x, 0, 0), (1, 0, 0)) for x in (x0, x1, 0.24, -0.355, 0.355)] + [((0, -0.045, 0), (0, 1, 0))]
    planes += [((0, 0.150 - 0.2 * 0.18 - d, 0), (0, 1, -0.18)) for d in (0, 0.12)]
    bm = bmesh.new()
    bm.from_mesh(me)
    for co, no in planes if tris > 2000 else ():             # a 500 m i denti non si vedono
        fs = [f for f in bm.faces if len({kind(v.co.lerp(f.calc_center_median(), 0.02)) for v in f.verts}) > 1]
        geom = fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=M @ Vector(co), plane_no=(I.to_3x3().transposed() @ Vector(no)).normalized())
    bm.to_mesh(me)
    bm.free()
    kinds = [kind(p.center) for p in me.polygons]
    if loose:                                                # via i pezzetti staccati che il taglio lascia per aria: contano solo dove schienale e kit si vedono da soli
        for n in ("Schienale", "Kit"):
            crumbs(me, kinds, n)
    out = {}
    for n in ("Vasca", "Schienale", "Kit"):
        x = o.copy()
        x.data = me.copy()
        bpy.context.scene.collection.objects.link(x)
        bm = bmesh.new()
        bm.from_mesh(x.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if kinds[f.index] != n], context='FACES')
        bm.to_mesh(x.data)
        bm.free()
        x.name = x.data.name = n
        out[n] = x
    # dietro ai tagli: fondo della vasca e lato interno, che nel modello intero non si vedono
    uv0 = o.data.uv_layers.active.data
    big = max((p for p, k in zip(o.data.polygons, kinds) if k == "Vasca" and (I.to_3x3() @ p.normal).y > 0.3), key=lambda p: p.area)
    spot = sum((uv0[i].uv for i in big.loop_indices), Vector((0, 0))) / len(big.loop_indices)
    boxes = {"Vasca": (((-0.36, -0.53, -0.80), (0.36, -0.53, -0.80), (0.36, -0.03, -0.80), (-0.36, -0.03, -0.80)), ((-0.36, -0.03, -0.80), (0.36, -0.03, -0.80), (0.36, -0.03, -0.55), (-0.36, -0.03, -0.55))),
             "Kit": tuple(tuple((x * 0.345, y, z) for x, y, z in q) for q in (
                 ((-1, -.46, -.79), (1, -.46, -.79), (1, -.05, -.79), (-1, -.05, -.79)), ((-1, -.05, -.79), (1, -.05, -.79), (1, -.05, -.52), (-1, -.05, -.52)),
                 ((-1, -.46, -.79), (1, -.46, -.79), (1, -.46, -.58), (-1, -.46, -.58)), ((-1, -.46, -.79), (-1, -.05, -.79), (-1, -.05, -.52), (-1, -.46, -.58)),
                 ((1, -.46, -.79), (1, -.05, -.79), (1, -.05, -.52), (1, -.46, -.58)))),
             "Schienale": ()}
    for n, quads in boxes.items():
        if not quads:
            continue
        bm = bmesh.new()
        bm.from_mesh(out[n].data)
        lay = bm.loops.layers.uv.active
        for q in quads:
            vs = [M @ Vector(p) for p in q]
            for flip in (0, 1):
                fc = bm.faces.new([bm.verts.new(p) for p in (vs[::-1] if flip else vs)])
                for lp in fc.loops:
                    lp[lay].uv = spot
        bm.to_mesh(out[n].data)
        bm.free()
    bpy.data.objects.remove(o)
    for x in out.values():
        x.data.calc_loop_triangles()
    print("SEDILE", tag, {n: len(x.data.loop_triangles) for n, x in out.items()})
    return out


def belts(man, T, seat):
    """bretelle prima che il paracadute si apra: dagli attacchi sul petto, sopra le spalle, all'adattatore del rocchetto sullo schienale [1-45, 1-47]. Percorso STIMA, appoggiato al corpo"""
    from mathutils.bvhtree import BVHTree
    V = man.skin(T)
    head = man.W[:, [BONES.index("Neck"), BONES.index("Head")]].sum(1) > 0.3
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(p.vertices) for p in man.body.data.polygons if not any(head[i] for i in p.vertices)])
    bm = bmesh.new()
    for o in seat:
        bm.from_mesh(o.data)
    back = BVHTree.FromBMesh(bm)
    bm.free()
    v, f, uv = [], [], []
    for side in (1, -1):
        y = side * 0.140
        line, top = [], man.top + man.chest @ Vector((0.07, 0, 0.02))
        for i in range(11):                               # contorno della spalla, dal petto verso dietro
            x = top.x + 0.02 - 0.021 * i
            z = [tree.ray_cast(Vector((x, y + q, 1.0)), Vector((0, 0, -1)))[0] for q in (-0.018, 0, 0.018)]
            z = [q.z for q in z if q]
            if z and max(z) > top.z - 0.14:
                line.append(Vector((x, y, max(z) + 0.004)))
        for _ in range(2):                                # teso: niente buche
            line = [line[0]] + [Vector((b.x, y, max(b.z, (a.z + c.z) / 2))) for a, b, c in zip(line, line[1:], line[2:])] + [line[-1]]
        hit = back.ray_cast(line[-1] - Vector((0, side * 0.060, 0.01)), Vector((-1, 0, -0.05)))[0]
        if hit:
            line.append(hit + Vector((-0.004, 0, 0)))
        n = len(v)
        for k, c in enumerate(line):
            t = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
            up = Vector((0, 1, 0)).cross(t).normalized()
            for q, h in ((-0.021, 0), (0.021, 0), (0.021, 0.004), (-0.021, 0.004)):
                v.append(tuple(c + Vector((0, q, 0)) + up * (h if up.z > 0 else -h)))
                uv.append((0.957 + 0.03 * (q > 0), 0.05 * k))
        for k in range(len(line) - 1):
            for i in range(4):
                f.append((n + 4 * k + i, n + 4 * k + (i + 1) % 4, n + 4 * k + 4 + (i + 1) % 4, n + 4 * k + 4 + i))
    me = bpy.data.meshes.new("Cinghie")
    me.from_pydata(v, [], f)
    layer = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        layer.data[lp.index].uv = uv[lp.vertex_index]
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.get("OV10_Parachute") or material("OV10_Parachute", "ov10_parachute"))
    return link("Cinghie", me)


# ------------------------------------------------------------------ insieme: posa -> tutto
class Scene:
    """what: "front", "rear" (sedile con uomo) oppure "man" (uomo col paracadute, schienale e kit del sedile anteriore)"""
    def __init__(self, what, level):
        clear()
        self.what, self.level = what, level
        self.man = Man(MAN_TRIS[level])
        self.keys = LAND if what == "man" else LEAVE
        self.parts = seat_parts("rear" if what == "rear" else "front", SEAT_TRIS[level], loose=what == "man")
        if what == "man":
            bpy.data.objects.remove(self.parts.pop("Vasca"))
        m = self.man
        m.V0 = m.V.copy()
        self.sit = m.solve(dict(SIT, z=SIT_HIP.z))
        self.PV = {n: np.array([v.co[:] for v in x.data.vertices]) for n, x in self.parts.items() if n != "Vasca"}
        kit = self.PV["Kit"]
        self.hinge = Vector((kit[:, 0].min() + 0.02, 0, kit[:, 2].max() - 0.05))
        m.u = Vector((0, 0, 1))
        m.solve(HANG)
        self.chute = Chute(level, m.top)
        self.chute.side = -1 if what == "rear" else 1
        self.belts = None
        if what != "man" and level < 2:
            self.belts = belts(m, m.solve(SIT), list(self.parts.values()))
        self.freeze = None

    def ground(self, T, pads):
        z = self.man.skin(T)[:, 2].min()
        for M in pads:
            for n, V in self.PV.items():
                z = min(z, (V @ np.array(M[n])[:3, :3].T)[:, 2].min() + M[n].translation.z)
        return GROUND - z

    def pads(self, T, p):
        k = self.sit
        kit = Matrix.Translation(self.hinge + Vector((0.13, 0, 0.0)) * p["kit"]) @ Matrix.Rotation(radians(62 * p["kit"]), 4, 'Y') @ Matrix.Translation(-self.hinge)
        return {"Schienale": T["Spine1"] @ k["Spine1"].inverted(), "Kit": T["Hips"] @ k["Hips"].inverted() @ kit}

    def shoulders(self, T):
        c = self.man.chest
        return [self.man.top + c @ Vector((0.07, s * 0.115, 0.02)) for s in (1, -1)]

    def at(self, t, keys=None, chute=True):
        """stato completo al valore t dell'argomento (3, oppure 5, 6, 8 con chiavi proprie)"""
        m = self.man
        p = pose_at(keys or self.keys, t)
        m.u = self.chute.axis(t) if chute else Vector((0, 0, 1))
        T = m.solve(p)
        g = p["g"] if not 0.335 <= t <= 0.345 or not chute else smooth(0.335, 0.345, t)
        pads = self.pads(T, p)
        if g > 0:
            on = chute and 0.3 < t <= RELEASE
            dz = self.ground(T, [pads] if on else []) * min(1, g)
            up = Matrix.Translation((0, 0, dz))
            T = {n: up @ M for n, M in T.items()}
            pads = {n: up @ M for n, M in pads.items()}
            m.top = m.top + Vector((0, 0, dz))
        tops = self.shoulders(T)
        if chute and t > RELEASE:
            if not self.freeze:
                self.freeze = self.at(RELEASE)
            pads = self.freeze["pads"]                       # restano dove li ha lasciati, le bretelle cadono a terra
            fall = smooth(RELEASE, 0.685, t)
            tops = [v.lerp(Vector((v.x - 0.10, v.y * 1.5, GROUND + 0.02)), fall) for v in self.freeze["tops"]]
        st = dict(T=T, pads=pads, tops=tops)
        if chute:
            st["M"] = self.chute.at(t, tops)
        return st

    def show(self, st, seat=True, man=True, chute=True, pads=True):
        self.man.show(st["T"])
        self.man.body.hide_render = not man
        for n, M in st["pads"].items():
            self.parts[n].matrix_world = M
            self.parts[n].hide_render = not pads
        if "Vasca" in self.parts:
            self.parts["Vasca"].hide_render = not seat
        self.chute.obj.hide_render = not chute
        if self.belts:
            self.belts.hide_render = chute or not man
        if chute:
            self.chute.show(st["M"])

    def modifiers(self):
        for o, a in ((self.man.body, self.man.arm), (self.chute.obj, self.chute.arm)):
            o.parent = a
            m = o.modifiers.new("Armature", 'ARMATURE')
            m.object = a


# ------------------------------------------------------------------ esportazione
def fcurve(act, path, index, ts, vs, constant=False):
    c = act.fcurves.new(path, index=index)
    c.keyframe_points.add(len(ts))
    c.keyframe_points.foreach_set("co", np.array([x for t, v in zip(ts, vs) for x in ((t + 1) * 100, v)], np.float32))
    for k in c.keyframe_points:
        k.interpolation = 'CONSTANT' if constant else 'LINEAR'
    c.update()


def continuous(qs):
    out = [qs[0]]
    for q in qs[1:]:
        out.append(-q if q.dot(out[-1]) < 0 else q)
    return out


def bone_action(arm, arg, ts, rows, scale=False, loc=("Hips",)):
    """rows: per ogni t {osso: (posizione, rotazione, scala)}. Una traccia NLA per argomento: per lo scheletro il plugin ED le esporta tutte"""
    act = bpy.data.actions.new("%d_%s" % (arg, arm.name))
    for n in rows[0]:
        path = 'pose.bones["%s"].' % n
        q = continuous([r[n][1] for r in rows])
        for i in range(4):
            fcurve(act, path + "rotation_quaternion", i, ts, [x[i] for x in q])
        if loc is None or n in loc:
            for i in range(3):
                fcurve(act, path + "location", i, ts, [r[n][0][i] for r in rows])
        if scale:
            for i in range(3):
                fcurve(act, path + "scale", i, ts, [r[n][2][i] for r in rows])
    ad = arm.animation_data or arm.animation_data_create()
    ad.use_nla = True
    tr = ad.nla_tracks.new()
    st = tr.strips.new(act.name, 0, act)
    st.name = act.name
    tr.mute = True                                        # non conta per l'esportazione; la posa resta quella di riposo
    return act


def visible(o, arg, keys, act=None):
    act = act or bpy.data.actions.new("%d_%s_vis" % (arg, o.name))
    ks = sorted(keys.items())
    fcurve(act, "VISIBLE", 0, [k for k, _ in ks], [float(v) for _, v in ks], True)
    ad = o.animation_data or o.animation_data_create()
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]


def to_edm():
    from materials.materials import build_material_descriptions
    from materials.material_default import DefaultMaterial
    descs = build_material_descriptions()
    for mat in bpy.data.materials:
        if "tex" not in mat or not mat.users:
            continue
        tex, nt = mat["tex"], mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        grp = nt.nodes.new(type=DefaultMaterial.node_group_name)
        grp.post_init(descs[DefaultMaterial.name])
        for suffix, sock in (("_diff", "Base Color"), ("_roughmet", "RoughMet (Non-Color)"), ("_normal", "Normal (Non-Color)")):
            img = image(tex + suffix, suffix != "_diff")
            if img:
                n = nt.nodes.new("ShaderNodeTexImage")
                n.image = img
                nt.links.new(n.outputs["Color"], grp.inputs[sock])
        nt.links.new(grp.outputs[0], out.inputs["Surface"])


def split_head(body):
    """la testa col casco e' un oggetto a parte: l'argomento 10 la nasconde"""
    me = body.data
    gi = body.vertex_groups["Head"].index
    head = {v.index for v in me.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)}
    x = body.copy()
    x.data = me.copy()
    bpy.context.scene.collection.objects.link(x)
    for o, keep in ((body, False), (x, True)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.index in head for v in f.verts) != keep], context='FACES')
        bm.to_mesh(o.data)
        bm.free()
    x.name = x.data.name = "Testa"
    body.name = me.name = "Corpo"
    return x


def drop_groups(o):
    used = {g.group for v in o.data.vertices for g in v.groups if g.weight > 1e-3}
    for g in [g for g in o.vertex_groups if g.index not in used]:
        o.vertex_groups.remove(g)


def box(points, special='BOUNDING_BOX'):
    from objects_custom_props import get_edm_props
    lo, hi = points.min(0) - 0.05, points.max(0) + 0.05
    e = link("Riquadro_" + special, None)
    e.location, e.scale = (lo + hi) / 2, (hi - lo) / 2
    get_edm_props(e).SPECIAL_TYPE = special


def lines():
    """linee di collisione dell'uomo in piedi: stessi nomi dei piloti di serie, misure nostre"""
    from objects_custom_props import get_edm_props
    for n, a, b in (("LEGS", (0, 0, GROUND + 0.03), (0, 0, 0.0)), ("BODY", (0, 0, 0.0), (0, 0, 0.72)), ("SHOULDERS", (0, -0.24, 0.42), (0, 0.24, 0.42))):
        me = bpy.data.meshes.new(n)
        me.from_pydata([a, b], [(0, 1)], [])
        get_edm_props(link(n, me)).SPECIAL_TYPE = 'COLLISION_LINE'


def write(name, level):
    path = os.path.join(SHAPES, name + ("_lod%d" % level if level else "") + ".edm")
    bpy.context.view_layer.update()
    res = bpy.ops.edm.export(filepath=path, check_existing=False)
    tris = 0
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
    print("EXPORT", res, os.path.basename(path), "triangoli", tris, "byte", os.path.getsize(path) if os.path.exists(path) else "MANCA")


def times(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def export(what, level):
    s = Scene(what, level)
    m, c = s.man, s.chute
    seat = what != "man"
    end = STEADY[0] if seat else 1.0
    ts = sorted(set([round(x, 5) for x in times(0, 0.25, 75)] + ([] if seat else [round(x, 5) for x in times(0.25, 1.0, 150)])))
    st = {t: s.at(t) for t in ts}
    stand = m.solve(dict(STAND, z=0))
    dz = s.ground(stand, [])
    stand = {n: Matrix.Translation((0, 0, dz)) @ M for n, M in stand.items()}
    pts = [m.skin(st[t]["T"]) for t in ts] + [c.points(st[t]["M"]) for t in ts if OPEN_AT <= t <= GONE_AT]
    if not seat:
        m.bake_rest(stand)
    for n in BONES:
        q = m.arm.pose.bones[n]
        q.location, q.rotation_quaternion, q.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    bone_action(m.arm, 3, ts, [m.basis(st[t]["T"]) for t in ts])
    if not seat:
        for arg, keys, b, n in ((5, walk, 0.2333, 70), (6, run, 0.2833, 85), (8, SHOT, 0.2267, 68)):
            tt = times(0, b, n)
            bone_action(m.arm, arg, tt, [m.basis(s.at(t, keys, chute=False)["T"]) for t in tt])
    bone_action(c.arm, 3, ts, [c.basis(st[t]["M"]) for t in ts], scale=True, loc=None)
    head = split_head(m.body)
    s.modifiers()
    head.parent = m.arm
    head.modifiers.new("Armature", 'ARMATURE').object = m.arm
    for o in (m.body, head, c.obj):
        drop_groups(o)
    visible(head, 10, {-1: True, 0.5: False})
    visible(c.obj, 3, {-1: False, OPEN_AT: True, GONE_AT: False})
    for n in ("Schienale", "Kit"):
        o = s.parts[n]
        o.matrix_world.identity()
        o.rotation_mode = 'QUATERNION'
        act = bpy.data.actions.new("3_%s" % n)
        L = [st[t]["pads"][n].decompose() for t in ts]
        q = continuous([x[1] for x in L])
        for i in range(3):
            fcurve(act, "location", i, ts, [x[0][i] for x in L])
        for i in range(4):
            fcurve(act, "rotation_quaternion", i, ts, [x[i] for x in q])
        visible(o, 3, {-1: True, 5: True} if seat else {-1: False, 0.004: True, GONE_AT: False}, act)
    if seat:                                              # argomento 0: a 1 l'uomo, la vela, lo schienale e il kit non ci sono piu'
        e = link("Uomo_e_paracadute", None)
        for o in [m.arm, c.arm, s.parts["Schienale"], s.parts["Kit"]] + ([s.belts] if s.belts else []):
            o.parent = e
        if s.belts:                                       # quando la vela esce, le bretelle sono quelle di "Funi"
            visible(s.belts, 3, {-1: True, OPEN_AT: False})
        visible(e, 0, {-1: True, 0.5: False})
        pts.append(np.array([v.co[:] for v in s.parts["Vasca"].data.vertices]))
    else:
        lines()
    if seat:
        box(np.concatenate([pts[0], pts[-1]]), 'USER_BOX')
    box(np.concatenate(pts))
    bpy.context.scene.frame_set(100)
    to_edm()
    write(NAMES.get(what, "ov10_crew_parachute"), level)


def export_down(level):
    """paracadute, schienale e kit come li lascia l'ultimo fotogramma: senza ossa ne' argomenti"""
    s = Scene("man", level)
    st = s.at(GONE_AT)
    s.show(st)
    V = s.chute.points(st["M"])
    s.chute.obj.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
    s.chute.obj.data.update()
    for o in (s.chute.obj, s.parts["Schienale"], s.parts["Kit"]):
        o.data.transform(o.matrix_world)
        o.matrix_world.identity()
        o.vertex_groups.clear()
    bpy.data.objects.remove(s.man.body)
    bpy.data.objects.remove(s.man.arm)
    bpy.data.objects.remove(s.chute.arm)
    to_edm()
    write("ov10_parachute_down", level)


def lods(name):
    with open(os.path.join(SHAPES, name + ".lods"), "w", newline="\n") as f:
        f.write("model = {\n\tlods = {\n" + "".join('\t\t{ "%s%s.edm", %.1f };\n' % (name, "_lod%d" % k if k else "", d) for k, d in enumerate(DIST)) + '\t};\n\tcollision_shell = "";\n}\n')


# ------------------------------------------------------------------ immagini
def studio(size):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples = 24
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.get("W") or bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.58, 0.75, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.world = w
    sun = link("Sole", bpy.data.lights.new("Sole", 'SUN'))
    sun.data.energy = 3.0
    sun.rotation_euler = (radians(48), radians(12), radians(140))
    cam = link("Camera", bpy.data.cameras.new("Camera"))
    cam.data.type = 'ORTHO'
    sc.camera = cam
    return cam


def shot(cam, path, target, d, scale):
    d = Vector(d).normalized()
    cam.location = Vector(target) + d * 60
    cam.data.clip_end = 200
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def floor():
    me = bpy.data.meshes.new("Suolo")
    me.from_pydata([(-16, -8, GROUND), (6, -8, GROUND), (6, 8, GROUND), (-16, 8, GROUND)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("Suolo")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.22, 0.12, 1)
    me.materials.append(m)
    return link("Suolo", me)


VIEWS = {"sedile": ("front", 0), "sedile_osservatore": ("rear", 0), "apertura": ("man", 0), "appeso": ("man", 0), "terra": ("man", 0), "passi": ("man", 0), "vela": ("man", 0), "lod": ("man", 1)}


def pictures(folder, names):
    os.makedirs(folder, exist_ok=True)
    for name in names or VIEWS:
        what, level = VIEWS[name]
        s = Scene(what, level)
        s.modifiers()
        j = lambda n: os.path.join(folder, name + "_" + n + ".png")
        cam = studio((700, 800))
        D34, SIDE, FRONT, BACK = (1, 0.9, 0.35), (0, 1, 0.02), (1, 0, 0.05), (-1, 0.8, 0.3)
        if name.startswith("sedile"):
            st = s.at(0.0)
            s.show(st, chute=False)
            for n, d in (("tre_quarti", D34), ("fianco", SIDE), ("fronte", FRONT), ("dietro", BACK), ("dietro_destra", (-1, -0.8, 0.3))):
                shot(cam, j(n), (0.08, 0, -0.08), d, 1.75)
            s.show(st, man=False, pads=False, chute=False)
            shot(cam, j("vuoto"), (0, 0, -0.08), D34, 1.5)
        elif name == "apertura":
            cam = studio((640, 900))
            for t in (0.008, 0.022, 0.030, 0.040, 0.060, 0.080, 0.100, 0.125, 0.150, 0.190, 0.250):
                s.show(s.at(t), chute=t >= OPEN_AT)
                shot(cam, j("%04d" % (t * 1000)), (-2.6, 0, 5.2), SIDE, 14.5)
        elif name == "appeso":
            for n, t, d, sc_ in (("tre_quarti", 0.3, D34, 3.0), ("fronte", 0.3, FRONT, 3.0), ("fianco", 0.3, SIDE, 3.0), ("dietro", 0.3, BACK, 3.0), ("strappo", 0.075, SIDE, 3.0), ("cade", 0.015, D34, 2.4)):
                s.show(s.at(t), chute=t >= OPEN_AT)
                shot(cam, j(n), (0.05, 0, 0.25), d, sc_)
        elif name == "vela":
            cam = studio((800, 800))
            s.show(s.at(0.3))
            for n, d in (("tre_quarti", (1, 0.9, 0.5)), ("sotto", (0.5, 0.4, -1)), ("sopra", (-0.4, 0.3, 1)), ("fianco", SIDE)):
                shot(cam, j(n), (0, 0, 4.7), d, 12.5)
        elif name == "terra":
            floor()
            cam = studio((1300, 700))
            for t in (0.335, 0.345, 0.357, 0.378, 0.405, 0.45, 0.50, 0.55, 0.62, 0.70, 0.75, 0.80, 0.90, 0.955):
                s.show(s.at(t))
                shot(cam, j("%03d_largo" % (t * 1000)), (-4.5, 0, 3.8), (0.25, 1, 0.12), 20)
                shot(cam, j("%03d_vicino" % (t * 1000)), (-0.35, 0, -0.35), (0.35, 1, 0.15), 3.6)
        elif name == "passi":
            floor()
            cam = studio((420, 420))
            for a, keys, tt in ((5, walk, (0.0, 0.04, 0.0533, 0.08, 0.1067, 0.13)), (6, run, (0.0533, 0.07, 0.0933, 0.11)), (8, SHOT, (0.03, 0.066, 0.166, 0.2267))):
                for t in tt:
                    s.show(s.at(t, keys, chute=False), chute=False, pads=False)
                    shot(cam, j("%d_%04d" % (a, t * 10000)), (0.1, 0, -0.1), (0.35, 1, 0.12), 2.6)
        elif name == "lod":
            s.show(s.at(0.3))
            shot(cam, j("1"), (0, 0, 4.7), D34, 12.5)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {x[2:].split("=")[0]: (x.split("=")[1] if "=" in x else "1") for x in a if x.startswith("--")}
    if "texture" in opt or not os.path.exists(os.path.join(TEX, "ov10_parachute_diff.png")):
        parachute_texture()
        for i in list(bpy.data.images):
            bpy.data.images.remove(i)
    if "immagini" in opt:
        pictures(opt["immagini"], opt["viste"].split(",") if "viste" in opt else None)
    else:
        only = opt["solo"].split(",") if "solo" in opt else ["ov10_seat_pilot", "ov10_seat_observer", "ov10_crew_parachute", "ov10_parachute_down"]
        for name in only:
            for level in [int(k) for k in opt.get("lod", "0,1,2").split(",")]:
                if name == "ov10_parachute_down":
                    export_down(level)
                else:
                    export({"ov10_seat_pilot": "front", "ov10_seat_observer": "rear"}.get(name, "man"), level)
            lods(name)
