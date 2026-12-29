"""Vano di carico (blender/scripts/cargo_bay.py), sulla geometria del LOD 0:
  1. il portellone gira per tutto l'argomento 86 senza toccare vano, fusoliera, travi e carrello; il corredo di lancio non tocca cio' che resta montato;
  2. a portello chiuso nulla dell'interno buca la pelle; gli apparati stanno nel guscio;
  3. da dentro non si vedono buchi ne' retri (DCS li scarta) e nessuna superficie con un materiale delle livree, sola eccezione l'abitacolo davanti;
  4. ogni pezzo fine ha l'atlante suo e l'EDM esportato ne cita le sei texture, le anse seguono i due attacchi, i connettori dei posti stanno sul pavimento.
Uso: blender -b blender/ov10d_exterior.blend --python-exit-code 1 --python tools/check_cargo.py"""
import bpy, math, os, random, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "blender", "scripts"))
import cargo_bay as B
err = []
def ok(c, *a):
    if not c: err.append(" ".join(map(str, a))); print("ERRORE", *a)
sc, D = bpy.context.scene, bpy.data.objects
B.dress(0); B.strip(0)
def pose(a86, gear=100):
    """argomento 86 dal valore dato, tutto il resto al fotogramma 'gear'"""
    sc.frame_set(gear)
    act = {}
    for o in D:
        if o.animation_data and o.animation_data.action and o.animation_data.action.name.startswith("86_"):
            for fc in o.animation_data.action.fcurves:
                q = getattr(o, fc.data_path); q[fc.array_index] = fc.evaluate(100 + 100 * a86); setattr(o, fc.data_path, q)
            act[o] = o.animation_data.action
    for o in act: o.animation_data.action = None
    bpy.context.view_layer.update()
    return act
def back(act):
    for o, a in act.items(): o.animation_data.action = a
def tree(objs, eps=0.0):
    V, F, own = [], [], []
    for o in objs:
        k = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]
        for p in o.data.polygons: F.append([k + i for i in p.vertices]); own.append((o.name, p.index))
    return BVHTree.FromPolygons(V, F, epsilon=eps), own, V, F
mesh = [o for o in D if o.type == 'MESH' and not o.name.startswith(("PropBlur", "Ground"))]
door = [o for o in D["CargoDoor_ax"].children_recursive if o.type == 'MESH' and o.name != "CargoDoor_rod"]
loop = [o for o in mesh if o.name.startswith("BayLoop_")]
kit = [o for o in mesh if o.name.startswith("BayPara_")]
rest = [o for o in mesh if o not in door + loop + kit and o.name not in ("CargoDoor_rod", "CargoRing", "CargoHandle")]
# 1. giro del portellone
for gear in (100, 200):
    worst = {}
    for i in range(0, 41):
        a = i / 40
        act = pose(a, gear)
        T, own, *_ = tree(door); T2, own2, *_ = tree(rest)
        for x, y in T.overlap(T2):
            k = own[x][0], own2[y][0]
            worst.setdefault(k, []).append(a)
        back(act)
    for k, v in sorted(worst.items()): print("contatto", gear, k, "argomento 86 da %.2f a %.2f" % (min(v), max(v)), len(v))
    bad = {k: v for k, v in worst.items() if not (k == ("CargoDoor_pins", "Bay_hinge"))}           # le due mezze cerniere condividono il perno
    ok(not bad, "il portellone tocca", bad.keys())
act = pose(1); T, own, *_ = tree(kit); T2, own2, *_ = tree(rest)
from collections import Counter
C = Counter((own2[y][0]) for x, y in T.overlap(T2)); print("corredo a contatto con (appoggi e attacchi voluti):", dict(C)); back(act)
ok(set(C) <= {"Bay_struct", "Bay_sys"}, "il corredo tocca", set(C))
# anse: il portellone tira e spinge gli attacchi
for i in range(0, 41):
    act = pose(.08 + .84 * i / 40)
    for nm, _, _ in B.LOOPS:
        s = sorted((o for o in loop if o.name.startswith("BayLoop_" + nm)), key=lambda o: o.name)
        for p, q in zip(s, s[1:]):
            ends = lambda o, z: min((o.matrix_world @ v.co - z.matrix_world.translation).length for v in o.data.vertices)
            ok(ends(p, q) < .022, "ansa", nm, "segmenti staccati", p.name, round(ends(p, q), 4), "argomento 86", round(.08 + .84 * i / 40, 2))
    if i in (0, 20, 40):
        T, own, *_ = tree(loop); T2, own2, *_ = tree([D["Fuselage"], D["CargoDoor"], D["Bay_hinge"], D["CargoDoor_pins"]])
        n = Counter((own[x][0][:9], own2[y][0]) for x, y in T.overlap(T2)); ok(not n, "anse nella lamiera", dict(n))
    back(act)
# 2. chiuso: da fuori non si vede l'interno
act = pose(0)
T, own, V, F = tree([o for o in mesh if o not in kit])
nor = [T_n for T_n in ((V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]) for f in F)]
def see(a, d, tries=12):
    """primo oggetto visibile come in DCS: le facce viste da dietro si attraversano; ritorna (nome, facce saltate)"""
    skip = []
    for _ in range(tries):
        r = T.ray_cast(a, d)
        if r[0] is None: return None, skip, None
        n = nor[r[2]]
        if n.dot(d) < 0: return own[r[2]], skip, r[0]
        skip.append(own[r[2]][0]); a = r[0] + d * 2e-4
    return None, skip, None
rnd = random.Random(1); poke = Counter()
P = B.p
for _ in range(60000):
    s = rnd.uniform(4.0, 7.85); t = P(s, rnd.uniform(-.5, .5), rnd.uniform(-.1, 1.4))
    a, z = rnd.uniform(0, 2 * math.pi), rnd.uniform(-.9, .9)
    d = Vector((rnd.uniform(-.6, .6), math.cos(a), math.sin(a))).normalized()
    o, skip, hit = see(t - d * 3.0, d)
    if o and o[0].startswith(("Bay_", "BayDoor_", "BayLoop_")) and o[0] != "Bay_hinge": poke[o[0], round(5 - hit.x, 1), round(hit.y, 1), round(hit.z + 1.9, 1)] += 1
seen = {k: v for k, v in poke.items() if k[1] > 4.35 and k[1] != 6.6}      # s 6.6: la fessura di 3 mm fra cono e fusoliera                      # davanti si guarda dentro dai vetri del tettuccio: e' voluto
print("interno visto da fuori a portello chiuso: %d raggi, dietro i vetri dell'osservatore %d" % (sum(seen.values()), sum(poke.values()) - sum(seen.values())))
ok(sum(seen.values()) <= 6, "l'interno buca la pelle:", sorted(seen.items(), key=lambda q: -q[1])[:8])
shell = B.Hull("CargoDoor")
out, far = 0, []
for n in ("BayDoor_sys", "BayDoor_in"):
    for v in D[n].data.vertices:
        w = D[n].matrix_world @ v.co
        if w.x < 5 - B.S - .004:
            c = Vector((w.x, 0, .05)); q = w - c
            r = shell.t.ray_cast(c, q.normalized())
            if r[0] is not None and (r[0] - c).length < q.length:
                out += 1; far.append((round(5 - w.x, 3), round(w.y, 3), round(w.z + 1.9, 3), round(q.length - (r[0] - c).length, 4)))
ok(not out, "apparati fuori dal guscio:", out, "vertici", far[:8])
# 3. da dentro, chiuso e aperto, con e senza corredo
for label, a86, extra in (("chiuso", 0, ()), ("aperto", 1, ()), ("lancio", 1, ("kit",))):
    back(act); act = pose(a86)
    gone = set(door + loop) if extra else set(kit)
    T, own, V, F = tree([o for o in mesh if o not in gone and not (extra and o.name == "CargoDoor_rod")])
    nor = [(V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]) for f in F]
    who, holes, through = Counter(), Counter(), Counter()
    for _ in range(60000):
        a = P(rnd.uniform(4.75, 6.45), rnd.uniform(-.27, .27), rnd.uniform(.35, .88))
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        o, skip, hit = see(a, d)
        sd = 5 - a.x
        leave = lambda S1: a + d * ((5 - S1 - a.x) / d.x) if d.x else a      # dove il raggio passa il piano della bocca o quello davanti
        q = leave(B.S) if d.x < 0 else leave(B.FRONT + .3)
        mouth = d.x < 0 and abs(q.y) < .383 and B.H0 - 1.9 - .002 < q.z < B.H0 + B.CLEAR - 1.9 + .003
        front = d.x > 0 and abs(q.y) < .39 and q.z < 2.17 - 1.9
        if front or (mouth and a86): continue
        if o is None: holes[skip[0] if skip else "vuoto", round(sd + (0 if d.x > 0 else .0), 1)] += 1; continue
        m = D[o[0]].data.materials[0].name
        who[o[0] if not m.startswith("OV10_Cargo") else "vano"] += 1
        if skip and not o[0].startswith("Bay"): through[skip[0], o[0]] += 1
    tot = sum(who.values()) + sum(holes.values())
    out = {k: v for k, v in who.items() if k != "vano"}
    print("da dentro,", label, ": vano %.3f %%, altro" % (100 * who["vano"] / tot), out, "buchi", dict(holes.most_common(4)))
    ok(sum(holes.values()) <= tot * .0004, "buchi", label, holes.most_common(5))
    ok(sum(out.values()) <= tot * .0008, "si vede la lamiera delle livree", label, out, through.most_common(4))
back(act); sc.frame_set(100)
# 4. materiali, connettori
for o in mesh:
    if o.name.startswith(B.NEAR) and o.name != "Bay_hinge":
        m = o.data.materials[0].name
        ok(m == ("OV10_CargoKit" if o.name.startswith("BayPara_") else "OV10_Cargo"), o.name, "materiale", m)
        uv = o.data.uv_layers["UVMap"].data
        ok(all(-1e-5 <= c <= 1 + 1e-5 for q in uv for c in q.uv), o.name, "UV fuori dall'atlante")
for i, (s, y) in enumerate(B.SEATS):
    e = D["SIT_POINT_0_%d" % i]
    q = e.matrix_world.translation
    ok(abs(5 - q.x - s) < .01 and abs(q.z + 1.9 - B.floor(s)) < .01, e.name, "non sul pavimento")
edm = open(os.path.join(R, "mod", "OV-10D", "Shapes", "ov10d_open.edm"), "rb").read()
for t in ("ov10d_cargo", "ov10d_cargokit"):
    for q in ("_diff", "_roughmet", "_normal"): ok((t + q).encode() in edm, "l'EDM esportato non cita", t + q)
tri = lambda t: sum(len(p.vertices) - 2 for o in mesh if o.name.startswith(t) for p in o.data.polygons)
print("TRIANGOLI vano %d, portellone %d, anse %d, corredo %d; esterno intero LOD 0 %d" % (tri("Bay_"), tri("BayDoor_"), tri("BayLoop_"), tri("BayPara_"), sum(len(p.vertices) - 2 for o in mesh for p in o.data.polygons)))
print("ERRORI", len(err))
sys.exit(bool(err))
