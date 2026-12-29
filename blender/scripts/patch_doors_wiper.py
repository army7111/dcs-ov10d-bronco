"""
Porte posteriori separate (argomenti 426 e 427) e tergicristallo animato (428) nel .blend dell'esterno gia' fatto, senza ricostruirlo: il sedile e
altre parti ci sono state sostituite a mano. build_exterior.py da zero li fa gia' cosi'. Si puo' ripetere: la seconda volta non cambia niente.
Uso: blender -b blender/ov10d_exterior.blend --python blender/scripts/patch_doors_wiper.py       poi export_edm.py e build_cockpit.py
"""
import bpy, os, re, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import canopy, details

n = 0
bpy.context.scene.frame_set(100)
for o in bpy.data.objects:
    m = re.match(r"CanopyDoor_([LR])_(front|rear)_", o.name)
    if m and o.animation_data and o.animation_data.action:
        act = o.animation_data.action
        arg = canopy.DOOR_ARG[1 if m[1] == "L" else -1, m[2]]
        new = "%d_%s" % (arg, act.name.split("_", 1)[1])
        if act.name != new:
            print("PORTA", o.name, act.name, "->", new)
            act.name = new
            n += 1
D = bpy.data.objects
short = max((v.co - w.co).length for v in D["Wiper_blade"].data.vertices for w in D["Wiper_blade"].data.vertices) < .60
if short or "Wiper_ax" not in D:
    src = open(bx.__file__, encoding="utf8").read()             # la tabella della fusoliera sta dentro build()
    env = dict(vars(bx), fuselage=__import__("fuselage"))
    exec(textwrap.dedent(src[src.index("    FUS = [\n"):src.index("    TUB_S0, TUB_S1")]), env)
    cn = canopy.Canopy(bx, env["FUS"])
    if short:                                                   # spazzola lunga come in fig. 1-1 (28/12): stessa forma, quindi stesse UV
        old = {}
        for k in ("Wiper_pivot", "Wiper_arm", "Wiper_blade"):
            old[k] = D[k].data
            old[k].name += "_old"
            D.remove(D[k])
        for k in ("Wiper_ax", "Wiper_axis"):
            if k in D: D.remove(D[k])
        for a in [a for a in bpy.data.actions if a.name.endswith("_Wiper")]: bpy.data.actions.remove(a)
        details.wiper(bx, cn, old["Wiper_arm"].materials[0])
        for k, me in old.items():
            new = D[k].data
            assert len(new.loops) == len(me.loops), k
            uv = [c for d in me.uv_layers["UVMap"].data for c in d.uv]
            (new.uv_layers.get("UVMap") or new.uv_layers.new(name="UVMap")).data.foreach_set("uv", uv)
    else: details.wiper_axis(bx, cn)
    n += 1
print("CAMBIATI", n)
if n:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile()
