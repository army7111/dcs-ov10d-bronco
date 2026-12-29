"""Luci esterne (blender/scripts/exterior_lights.py), senza DCS:
  1. EDM di ogni livello: per ogni lampada un alone acceso dal suo argomento e spento a 0, le luci vere fino al LOD 3, sempre negli stessi punti; tinta, attenuazione,
     lato (assi DCS: x avanti, y alto, z destra), verso dei fasci e nodo dell'ala che si stacca, riletti dal file; texture dell'alone presente;
  2. lights_data di OV-10D.lua: solo argumentlight e argnatostrobelight, gli stessi argomenti del modello (con un omnilight l'IA avrebbe la luce doppia);
  3. geometria sul modello intero, carrello su: da 2000 direzioni l'alone si disegna solo dove il vetro si vede davvero (tolleranza un palmo di spigolo), rossa da sinistra
     e davanti, verde da destra, bianca da dietro; nessun alone arriva agli occhi dei due piloti attraverso l'aereo; nessuna luce vera arriva all'abitacolo (non fanno ombra).
Uso: blender -b blender/ov10d_exterior.blend --python-exit-code 1 --python tools/check_ext_lights.py"""
import bpy, math, os, re, sys
from mathutils import Vector
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(R, "tools"), os.path.join(R, "blender", "scripts")]
import edm10, edm_lights, exterior_lights as X

bad = 0
def ok(c, *a):
    global bad
    bad += not c
    print("ok    " if c else "ERRORE", *a)

# ---------------------------------------------------------------- 1. file EDM
SH = os.path.join(R, "mod/OV-10D/Shapes")
ref = {}
for level in range(5):
    r = edm_lights.read(os.path.join(SH, "ov10d_open_lod%d.edm" % level if level else "ov10d_open.edm"))
    want = {n: v for n, v in X.HALO.items() if level <= X.APPROACH_TO or not n.startswith("Lamp_approach")}
    halo = {h["name"][5:]: h for h in r["halo"]}
    lum = sorted(m["luminance"][0] for m in r["mat"] if isinstance(m["luminance"], tuple))
    ok(set(halo) == set(want) and lum == sorted(v[0] for v in want.values()) and all(m["luminance"][1][0] == (0.0, 0.0) and m["tex"][0] == X.TEX for m in r["mat"]), "LOD", level, "aloni", len(halo), "argomenti", lum)
    real = sorted(x["power"][0] for x in r["real"] if isinstance(x["power"], tuple) and x["power"][1][0] == (0.0, 0.0))
    ok(real == (sorted(X.HALO[q[0]][0] for q in X.REAL) if level <= X.REAL_TO else []) and len(real) == len(r["real"]), "LOD", level, "luci vere", real)
    for n, h in halo.items():
        p = ref.setdefault(n, h["pos"])
        if math.dist(p, h["pos"]) > .001: ok(False, "LOD", level, n, "spostato", p, h["pos"])
    # tinta = riquadro dell'atlante per gli aloni, colore per le luci vere; rossa a sinistra (z < 0), verde a destra
    for n, h in halo.items():
        k, m = list(X.TINT).index(X.HALO[n][2]) / len(X.TINT), next(m for m in r["mat"] if m["luminance"][0] == X.HALO[n][0])
        dim = X.DIM * X.MATS[X.HALO[n][3]][0]
        if abs(h["uv"][0] - k) > 1e-4 or dict(m["luminance"][1]).get(X.DIM_AT, dim) != dim: ok(False, "LOD", level, n, "tinta o attenuazione", h["uv"], m["luminance"])
    sides = {n: h["pos"][2] for n, h in halo.items()}
    ok(sides["Lamp_tip_L"] < -6 and sides["Lamp_tip_R"] > 6 and -2.3 < sides["Lamp_tail"] < -2.1, "LOD", level, "rossa a sinistra, verde a destra, bianca sulla deriva sinistra")
    ok(halo["Lamp_tip_L"]["dir"][2] < 0 < halo["Lamp_tip_R"]["dir"][2] and halo["Lamp_tail"]["dir"][0] < -.99 and halo["Nose_lamp_lens"]["dir"][0] > .9 and halo["Nose_lamp_lens"]["dir"][1] < -.1, "LOD", level, "aloni: versi giusti, faro avanti e in basso")
    if r["real"]:
        _L, _par, _con, world, chain = edm10.load(os.path.join(SH, "ov10d_open_lod%d.edm" % level if level else "ov10d_open.edm"))
        for x in r["real"]:
            n = x["name"].split("_", 2)[2]
            M, q = world(x["node"]), next(q for q in X.REAL if q[0] == n and bool(q[4]) == x["spot"])
            c, beam = tuple(round(v, 4) for v in X.TINT[X.HALO[n][2]]), tuple(M[:3, 0])
            good = math.dist(M[:3, 3], halo[n]["pos"]) < q[1] + .02 and x["color"] == c and abs(x["reach"] - q[3]) < .01
            if n.startswith("Lamp_tip"): good &= chain(x["node"]) == [223 if n.endswith("L") else 213]          # sparisce con l'ala
            if n == "Nose_lamp_lens": good &= beam[0] > .9 and beam[1] < -.1
            elif x["spot"]: good &= beam[1] < -.99                                                              # quella sotto la pancia guarda a terra
            if not good: ok(False, "LOD", level, "luce vera", x["name"], M[:3, 3], beam, x["color"], x["reach"], chain(x["node"]))
ok(os.path.exists(os.path.join(R, "mod/OV-10D/Textures", X.TEX + ".dds")), "texture", X.TEX + ".dds")

# ---------------------------------------------------------------- 2. lights_data
lua = open(os.path.join(R, "mod/OV-10D/OV-10D.lua"), encoding="utf-8").read()
data = re.sub(r"--[^\n]*", "", lua[lua.index("local nose_lamp"):].split("\n", 1)[0] + lua[lua.index("lights_data = {"):])
types = re.findall(r'typename = "(\w+)"', data)
args = {int(a) for a in re.findall(r"argument = (\d+)", data)}
ok(set(types) == {"collection", "argumentlight", "argnatostrobelight"}, "lights_data: tipi", sorted(set(types)))
ok(args == {v[0] for n, v in X.HALO.items() if not n.startswith("Lamp_approach")} | {200}, "lights_data: argomenti", sorted(args))
hz = float(re.search(r"BEACON_HZ = ([\d.]+)", open(os.path.join(R, "fm/src/ov10_exterior.h"), encoding="utf-8").read())[1])
per = {float(x) for x in re.findall(r"period = ([\d.]+)", data)}
ok(all(abs(p * hz - 1) < .01 for p in per) and per, "lampeggio: IA", sorted(per), "s, DLL", round(1 / hz, 3), "s")

# ---------------------------------------------------------------- 3. geometria
sc = bpy.context.scene
spots = X.measure()
sc.frame_set(100)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:                                                  # i dischi delle eliche sono veli trasparenti, il vetro del faro pure
    if o.name.startswith(("PropBlur", "Nose_lamp_glass")): o.hide_set(True); o.hide_viewport = True
dg.update()


def free(p, d, skip=(), far=60.0):
    """il raggio esce senza toccare niente; contano solo le facce viste di fronte da chi guarda, cioe' con la normale verso d"""
    p = p.copy()
    while far > 0:
        hit, loc, nor, _i, ob, _m = sc.ray_cast(dg, p, d, distance=far)
        if not hit: return True
        if nor.dot(d) > 0 and ob.name not in skip: return False
        far -= (loc - p).length + 1e-4
        p = loc + d * 1e-4
    return True


N = 2000
sphere = [Vector((math.sqrt(1 - z * z) * math.cos(i * 2.399963), math.sqrt(1 - z * z) * math.sin(i * 2.399963), z)) for i in range(N) for z in [1 - (2 * i + 1) / N]]
for n, (arg, side, _t, mat, size, look) in X.HALO.items():
    if n.startswith("Lamp_approach"): continue
    p = spots[n][0][1] + side * X.GAP
    o = bpy.data.objects[n]
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    nor = [(o.matrix_world.to_3x3() @ v.normal).normalized() for v in o.data.vertices]
    drawn = {k for k, d in enumerate(sphere) if (not look or d.dot(look) > 0) and free(p - d * X.SHIFT[bool(look)], d)}
    seen = {k for k, d in enumerate(sphere) if any(q.dot(d) > .05 and free(v + q * .002, d, (n,)) for v, q in zip(pts, nor))}
    wrong = [math.degrees(math.asin(sphere[k].z)) for k in drawn - seen]                    # si disegna e il vetro e' coperto
    ok(len(wrong) < .02 * N, n, "alone da %d direzioni su %d, vetro in vista da %d, alone a vetro coperto %d" % (len(drawn), N, len(seen), len(wrong)), "(elevazioni %.0f..%.0f)" % (min(wrong), max(wrong)) if wrong else "")
    if n in ("Lamp_tip_L", "Lamp_tip_R", "Lamp_tail"):
        flat = {a: (not look or X.ang(a).dot(look) > .001) and free(p - X.ang(a) * X.SHIFT[bool(look)], X.ang(a)) for a in range(-180, 180, 5)}
        on = [a for a in flat if flat[a]]
        lo, hi, no = {"Lamp_tip_L": (0, 110, range(-170, -40)), "Lamp_tip_R": (-110, 0, range(41, 171)), "Lamp_tail": (110, 180, range(-85, 86))}[n]
        ok(all(flat[a] for a in range(lo, hi, 5)) and not any(a in no for a in on), n, "in piano: si vede fra", min(on), "e", max(on), "gradi (0 = prua, + = sinistra)")
eyes = {"pilota": Vector((5.00 - 2.36, 0, .29)), "osservatore": Vector((5.00 - 3.62, 0, .40))}      # occhi come in check_lamps.py
HIDE = re.compile("Seat_|Pilot_|Cockpit|Canopy|Bay_seat|Shoulder")                               # in prima persona non ci sono (argomento 114)
for who, e in eyes.items():
    for n, (arg, side, _t, mat, size, look) in X.HALO.items():
        if n.startswith("Lamp_approach") or n == "Lamp_beacon_low": continue                   # quella sotto e' tolta dal 114
        p = spots[n][0][1] + side * X.GAP
        d = (e - p).normalized()
        if look and d.dot(look) <= 0: ok(True, n, "dagli occhi del", who, "-> non si disegna"); continue
        def cover(q, skip=None):                                              # nome di cio' che sta fra il punto e l'occhio
            d = (e - q).normalized()
            while True:
                hit, loc, nor, _i, ob, _m = sc.ray_cast(dg, q, d, distance=(e - q).length)
                if not hit: return None
                if not HIDE.match(ob.name) and ob.name != skip and nor.dot(d) > 0: return ob.name
                q = loc + d * 1e-4
        o = bpy.data.objects[n]
        halo, glass = cover(p - d * X.SHIFT[bool(look)]), all(cover(o.matrix_world @ v.co, n) for v in o.data.vertices)
        ok(halo or not glass, n, "dagli occhi del", who, "->", "coperto da " + halo if halo else "ATTRAVERSO L'AEREO" if glass else "in vista a %.1f m, come il suo vetro" % (e - p).length)
inside = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' and re.match("Seat_|Pilot_|CockpitInterior|CockpitControls|CockpitHood", o.name) for v in o.data.vertices]
for n, off, _w, reach, look, cone in X.REAL:
    at = spots[n][0][1] + X.HALO[n][1] * off
    q = [(v - at).length for v in inside if not look or (v - at).normalized().dot(look) > math.cos(math.radians(cone / 2))]
    ok(not q or min(q) > reach, "luce vera", n, "portata %.1f m," % reach, "abitacolo a %.2f m" % min(q) if q else "abitacolo fuori dal cono")
print("LUCI ESTERNE errori", bad)
if bad: raise SystemExit(1)
