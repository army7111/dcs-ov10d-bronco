"""Spie: argomento giusto su ogni vetrino, tutti presenti nell'EDM, visibili dagli occhi dei due piloti.
Uso: blender -b blender/ov10d_cockpit.blend --python tools/check_lamps.py"""
import bpy, collections, os, re, struct, sys
import numpy as np
from mathutils import Vector
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lua = open(os.path.join(R, "mod/OV-10D/Cockpit/Scripts/mainpanel_init.lua"), encoding="utf8").read()
want = {n: int(a) for a, n in re.findall(r'gauge\((\d+), "OV10_(?:L_)?((?<=L_)\w+|IDX_\w+)"', lua)}
edm = open(os.path.join(R, "mod/OV-10D/Cockpit/Shape/Cockpit_ov10d_open.edm"), "rb").read()
P = lambda s, y, h: Vector((5.00 - s, y, h - 1.90))
err, seen = 0, set()
bpy.context.scene.frame_set(100)
dg = bpy.context.evaluated_depsgraph_get()
# nell'EDM ogni argomento ha (l'esportatore unisce i vetrini con lo stesso argomento: verificato il 26/12/2026 esportandone uno e due)
# ogni vetrino ha una proprieta' animata: argomento, numero di chiavi, poi le coppie di LAMP_KEYS (da 0 -> 0 a 1 -> LAMP_ON)
FRONT = open(os.path.join(R, "blender/scripts/cockpit_front.py"), encoding="utf8").read()
LAMP_ON = float(re.search(r"^LAMP_ON = ([\d.]+)", FRONT, re.M)[1])
KEYS = eval(re.search(r"^LAMP_KEYS = (\(.+\))", FRONT, re.M)[1], {"LAMP_ON": LAMP_ON})
pat, found, i = struct.pack("<I" + "df" * len(KEYS), len(KEYS), *(x for a, v in KEYS for x in (float(np.float32(a)), v))), collections.Counter(), -1
while (i := edm.find(pat, i + 1)) >= 0:
    found[struct.unpack("<I", edm[i - 4:i])[0]] += 1
need = collections.Counter(o.EDMProps.EMISSIVE_ARG for o in bpy.data.objects if o.name.startswith("Lamp_"))
rear = [o for o in bpy.data.objects if o.name.startswith("Lamp_")]
sc = bpy.context.scene
for o in sorted(rear, key=lambda o: o.name):
    key = re.match(r"Lamp_(.+)_\d+$", o.name).group(1)
    seen.add(key)
    a = o.EDMProps.EMISSIVE_ARG
    c = sum((o.matrix_world @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
    eye = P(2.36, 0, 2.19) if c.x > P(2.36, 0, 0).x else P(3.62, 0, 2.30)
    n = tot = 0
    who = set()
    for v in o.data.vertices:
        w = c.lerp(o.matrix_world @ v.co, 0.85)
        d = (w - eye)
        hit = sc.ray_cast(dg, eye, d.normalized(), distance=d.length + 0.01)
        tot += 1
        n += bool(hit[0] and hit[4].name.split(".")[0] == o.name)
        if hit[0] and hit[4].name != o.name: who.add(hit[4].name)
    bad = a != want.get(key)
    err += bad
    print(f"SPIA {o.name:16s} arg {a} {'ERRORE' if bad else 'ok'} visibile {n}/{tot} {sorted(who) if n < tot else ''}")
print("SPIE", len(rear), "argomenti", len(seen), "mancanti", sorted(set(want) - seen), "errori", err, "| nel file EDM", sum(found.values()), "argomenti luminosi,", "uguali al modello" if set(found) == set(need) else f"DIVERSI {found} {need}")
# da spente non si devono leggere nemmeno al sole [volo del 28/12: scritte a 0.06-0.11, facce dei tasti a 0.29]; le scritte del pannello stanno a 0.7
im = bpy.data.images["ov10d_cpt_lamps"]; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[:, :, :3]
Y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array((.2126, .7152, .0722)); lit = []
for o in rear:
    uv = np.array([d.uv[:] for d in o.data.uv_layers["UVMap"].data]); (x0, y0), (x1, y1) = uv.min(0), uv.max(0)
    mid, top = np.percentile(Y[int(y0 * h):int(np.ceil(y1 * h)), int(x0 * w):int(np.ceil(x1 * w))], (50, 98))
    if top > (.10 if mid > .05 else .02): lit.append((o.name, round(float(top), 3)))          # mid alto = tasto dalla faccia chiara con scritta scura
print("SPENTE troppo chiare (luminanza lineare):", lit or "nessuna"); err += len(lit)
# luci interne (cockpit_light.py): un argomento per circuito nel materiale, e i sei fari
glow, i = collections.Counter(), -1
pat = struct.pack("<Idfdf", 2, 0, 0, 1, 1.0)
while (i := edm.find(pat, i + 1)) >= 0:
    glow[struct.unpack("<I", edm[i - 4:i])[0]] += 1
circ = {330, 331, 332, 335, 336, 382}
spots = {o.name: o.EDMProps.LIGHT_POWER_ARG for o in bpy.data.objects if o.type == 'LIGHT'}
bad = circ - set(glow) or sorted(spots.values()) != [333] * 4 + [334] * 2 or b"model::LightNode" not in edm
print("LUCI INTERNE nel file EDM", {a: glow[a] for a in sorted(circ)}, "fari", spots, "ERRORE" if bad else "ok")
err += bool(bad)
sys.exit(1 if err or set(found) != set(need) or set(want) - seen else 0)
