"""Confronta le posizioni scritte in OV-10D.lua (piloni, cannoni, scarichi, luci) con i connettori del modello 3D; oltre 1 cm e' errore.

    python -X utf8 tools/check_positions.py [file.blend]

I connettori CONN_* si leggono dal .blend con Blender (assi Blender -> DCS: x, z, -y). Il Lua resta scritto a numeri: contratto, cap. 8.
Le luci e gli scarichi non hanno connettore: si stampa la distanza dall'oggetto indicato, solo come avviso.
"""
import json, os, pathlib, shutil, subprocess, sys
from dcs_module import load, vec

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLENDER = os.environ.get("BLENDER") or shutil.which("blender") or "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
if not pathlib.Path(BLENDER).is_file(): sys.exit(f"Non trovo Blender in {BLENDER}: imposta la variabile d'ambiente BLENDER con il percorso di blender.exe.")
EXPR = r"""
import bpy, json, sys
from mathutils import Vector
bpy.context.scene.frame_set(100)
dg = bpy.context.evaluated_depsgraph_get(); out = {}
for o in bpy.data.objects:
    if o.name.startswith('CONN_'): p = o.matrix_world.translation; out[o.name] = [[p.x, p.z, -p.y]] * 2
    elif o.type == 'MESH' and o.name.startswith(('Lamp', 'Light', 'Nav', 'Beacon', 'Strobe', 'Exhaust', 'Landing')):
        c = [o.matrix_world @ v.co for v in o.data.vertices]
        if c: out[o.name] = [[f(p.x for p in c), f(p.z for p in c), f(-p.y for p in c)] for f in (min, max)]
print('JSON' + json.dumps(out))
"""
blend = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "blender/ov10d_exterior.blend")
r = subprocess.run([BLENDER, "-b", blend, "--python-expr", EXPR], capture_output=True, text=True, encoding="utf-8", errors="replace")
obj = json.loads(next(l for l in r.stdout.splitlines() if l.startswith("JSON"))[4:])
d, _ = load()
bad = 0

def cmp(what, conn, p):
    global bad
    if conn not in obj: bad += 1; print(f"ERRORE {what}: manca {conn}"); return
    q = obj[conn][0]; e = max(abs(a - b) for a, b in zip(p, q)); bad += e > .01
    print(f"{'ERRORE' if e > .01 else 'ok    '} {what:22} lua {p[0]:7.3f} {p[1]:7.3f} {p[2]:7.3f}   {conn:18} {q[0]:7.3f} {q[1]:7.3f} {q[2]:7.3f}   scarto {e*100:.1f} cm")

for i, c in enumerate(("Pylon_L_2", "Pylon_L_1", "Pylon_C", "Pylon_R_1", "Pylon_R_2", "WingPylon_L", "WingPylon_R"), 1):
    cmp(f"stazione {i}", "CONN_" + c, vec(d, f"aircraft.Pylons.{i}.pos"))
for i, c in enumerate(("Gun_L_2", "Gun_L_1", "Gun_R_1", "Gun_R_2"), 1):
    cmp(f"M60 {i}", "CONN_" + c, vec(d, f"aircraft.Guns.{i}.muzzle_pos"))

rest = {k: v for k, v in obj.items() if not k.startswith("CONN_")}
def near(what, p):
    if not rest: return
    f = lambda b: sum(max(lo - x, 0, x - hi) ** 2 for x, lo, hi in zip(p, *b)) ** .5
    n = min(rest, key=lambda k: f(rest[k])); print(f"{'avviso' if f(rest[n]) > .05 else 'ok    '} {what:22} lua {p[0]:7.3f} {p[1]:7.3f} {p[2]:7.3f}   {n:18} distanza {f(rest[n])*100:.1f} cm")
for i in (1, 2): near(f"scarico {i}", vec(d, f"aircraft.engines_nozzles.{i}.pos"))
seen = set()
for k in sorted(d):
    if k.startswith("aircraft.lights_data") and k.endswith(".position.1"):
        b = k[:-len(".position.1")]; a = d.get(b + ".argument")
        if a not in seen: seen.add(a); near(f"luce {a}", vec(d, b + ".position"))
print("posizioni a posto" if not bad else f"{bad} errori"); sys.exit(bool(bad))
