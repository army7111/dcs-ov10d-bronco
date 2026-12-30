"""Comandi cliccabili: connettori PNT_N nell'EDM, argomento giusto nella catena, scala, sovrapposizioni, visibilita' dagli occhi, accordo con il
contratto (07_contratto.md, 3.2), con clickabledata.lua, con mainpanel_init.lua e con la pagina del mirino.
Uso: blender -b blender/ov10d_cockpit.blend --python tools/check_clicks.py"""
import bpy, os, re, sys
import numpy as np
from mathutils import Vector
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
import edm10
rd = lambda p: open(os.path.join(R, p), encoding="utf8").read()
P = lambda s, y, h: Vector((5.00 - s, y, h - 1.90))
err = []
CLICK = re.compile(r"PNT_(\d+)(R?)$")
RAIL = {347, 348, 349, 350}                         # maniglie delle porte: il connettore sta sul bordo fisso, non sulla porta (cockpit_trim.py)
HIDE = {590: "front", 591: "rear"}                 # barra nascondibile: il connettore sta sulla flangia fissa, fuori da cio' che si nasconde

# --- contratto: righe "| arg | ID | disp | 3000+arg | tipo ..."
rows = {}
for a, i, d, c, t in re.findall(r"^\| ([\d/]+) \| ([A-Z0-9_ /.,]+?) \| (\w+) \| ([\d/]+) \| ([A-Z]\w*)", rd("reference/dcs/07_contratto.md"), re.M):
    for x, y in zip(a.split("/"), c.split("/")):
        rows[int(x)] = (i, t)
        if int(y) != 3000 + int(x): err.append(f"contratto: {x} non ha comando 3000+{x}")

# --- radio e interfono: righe "| arg | ID | tipo | freddo | caldo |", anche a gruppi; i valori OV10_ non sono comandi
MON = ("INT", "UHF", "VHF1", "HF", "HM", "VHF2", "TCN", "MSL")
ONE = {}                                            # girando un pomello dell'ICS si usa il connettore del tirare
for a, i, t in re.findall(r"^\| ([\d, -]+) \| ([^|]+) \| ([^|]+) \|", rd("reference/dcs/07_contratto.md").split("### Aggiunte RADIO")[1], re.M):
    n = [int(x) for x in re.findall(r"\d+", a)]
    n = list(range(n[0], n[-1] + 1))
    if i.startswith("OV10_") or not i.strip(): continue
    ids = ["ICS_%s_V" % m for m in MON] if ".." in i else [x.strip() for x in i.split(",")]
    if len(ids) != len(n): err.append(f"contratto: {a} ha {len(ids)} nomi"); continue
    for x, m in zip(n, ids):
        rows[x] = (m, t)
        if ".." in i: ONE[x] = x - 8

ONE.update({565: 564, 567: 566})                    # MASTER e CODE dell'IFF: si tirano con lo stesso connettore con cui si girano

# --- EDM
L, par, con, world, chain = edm10.load(os.path.join(R, "mod/OV-10D/Cockpit/Shape/Cockpit_ov10d_open.edm"))
edm = {}
for nm, i in con:
    if nm in edm: err.append(f"{nm} due volte nell'EDM")
    m = CLICK.match(nm)
    edm[nm] = i
    if not m: continue
    n, sc = int(m[1]), np.linalg.norm(world(i)[:3, :3], axis=0)
    if n in HIDE:
        if n in chain(i): err.append(f"{nm}: si nasconderebbe con la barra")
    elif n in RAIL:
        if chain(i): err.append(f"{nm}: si sposterebbe con la porta {chain(i)}")
    elif n not in chain(i): err.append(f"{nm}: argomento {n} assente dalla catena {chain(i)}")
    if np.linalg.det(world(i)[:3, :3]) <= 0: err.append(f"{nm}: scatola rovesciata, a specchio: una mezza misura e' negativa")
    if max(sc) > 0.2: err.append(f"{nm}: scala {np.round(sc, 3)}")
    if n not in rows: err.append(f"{nm}: numero assente dal contratto")
    for x in ONE:
        if ONE[x] == n and x not in chain(i): err.append(f"{nm}: l'argomento {x}, che usa lo stesso connettore, manca dalla catena")
have = {int(CLICK.match(n)[1]) for n in edm if CLICK.match(n)}
print("CONNETTORI cliccabili %d, comandi distinti %d" % (sum(bool(CLICK.match(n)) for n in edm), len(have)))
print("COMANDI del contratto senza connettore:", ", ".join(f"{a} {rows[a][0]}" for a in sorted(set(rows) - have - set(ONE))) or "nessuno")

# --- Lua
from dcs_lua import run
cl = run('''LockOn_Options={script_path=M.."Cockpit/Scripts/"}; require=function() return {translate=function(s) return s end} end
dofile(R.."Scripts/Aircrafts/_Common/Cockpit/clickable_common.lua"); dofile(M.."Cockpit/Scripts/clickabledata.lua")
for n in pairs(elements) do print(n) end''')
gau = {int(a) for a in re.findall(r"gauge\((\d+),", rd("mod/OV-10D/Cockpit/Scripts/mainpanel_init.lua"))}
el = set(cl.split())
if el:
    for n in sorted(el - set(edm)): err.append(f"{n} in clickabledata.lua ma non nell'EDM")
    for n in sorted(set(n for n in edm if CLICK.match(n)) - el): err.append(f"{n} nell'EDM ma non in clickabledata.lua")
    for a in sorted(gau & {int(CLICK.match(n)[1]) for n in el}): err.append(f"argomento {a}: gauge() e elemento insieme")
else:
    print("clickabledata.lua ancora vuoto: accordo con gli elementi non provato; gauge e connettore sullo stesso argomento:", sorted(gau & have))

# --- Blender: scatole (scala = mezza misura, STIMA) e raggi dagli occhi
sc = bpy.context.scene
sc.frame_set(100)
dg = bpy.context.evaluated_depsgraph_get()
obs = {o.name: o for o in bpy.data.objects if CLICK.match(o.name)}
for n in sorted(set(n for n in edm if CLICK.match(n)) ^ set(obs)): err.append(f"{n} solo in uno fra EDM e blend")
box = {}
for n, o in obs.items():
    M = o.matrix_world
    ax = [M.col[i].to_3d() for i in range(3)]
    box[n] = (M.translation.copy(), [a.length for a in ax], [a.normalized() for a in ax])


def gap(a, b):
    """distanza fra due scatole orientate lungo l'asse separatore migliore (negativa = compenetrate)"""
    (ca, ha, xa), (cb, hb, xb) = a, b
    axes = xa + xb + [p.cross(q).normalized() for p in xa for q in xb if p.cross(q).length > 1e-3]
    return max(abs((cb - ca).dot(u)) - sum(h * abs(x.dot(u)) for h, x in zip(ha, xa)) - sum(h * abs(x.dot(u)) for h, x in zip(hb, xb)) for u in axes)


near = []
names = sorted(box)
NEST = {("PNT_216", "PNT_217"), ("PNT_364", "PNT_365"), ("PNT_364R", "PNT_365R"),
        ("PNT_200", "PNT_208"), ("PNT_201", "PNT_209"), ("PNT_587", "PNT_588")}     # leve a due assi, e levette sotto la protezione chiusa
for i, a in enumerate(names):
    for b in names[i + 1:]:
        if (box[a][0] - box[b][0]).length < 0.12 and (a, b) not in NEST:
            g = gap(box[a], box[b])
            if g < 0.0: err.append(f"scatole sovrapposte {a} {b} di {-g * 1000:.1f} mm")
            elif g < 0.001: near.append((a, b, round(g * 1000, 2)))
print("SCATOLE a meno di 1 mm:", near or "nessuna")
hidden = []
for n in names:
    c, h, x = box[n]
    rear = c.x < P(2.70, 0, 0).x
    eye = P(3.62, 0, 2.30) if rear else P(2.36, 0, 2.19)
    grp, o = set(), obs[n].parent
    top = o
    while top.parent and top.parent.name.startswith(("SW_", "PIV_")): top = top.parent
    grp = {top.name} | {q.name for q in top.children_recursive}
    stick = list(bpy.data.objects["Stick_vis_" + HIDE[int(CLICK.match(n)[1])]].children_recursive) if int(CLICK.match(n)[1]) in HIDE else []
    if stick:                                       # a barra nascosta il connettore si deve vedere ancora
        if any(q.name == n for q in stick): err.append(f"{n}: figlio del vuoto che si nasconde")
        for q in stick: q.hide_viewport = True
        dg.update()
    seen = tot = 0
    who = {}
    for u in (-.6, 0, .6):
        for v in (-.6, 0, .6):
            for w in (-.6, .6):
                t = c + x[0] * h[0] * u + x[1] * h[1] * v + x[2] * h[2] * w
                d = t - eye
                q, at = eye, None
                for _ in range(6):                  # i vetri non fermano la mano
                    hit = sc.ray_cast(dg, q, d.normalized(), distance=(t - q).length)
                    if hit[0] and hit[4].name.startswith(("Instrument_glass", "Gunsight_glass", "Gunsight_shield", "Canopy", "Standby_compass_glass")): q = hit[1] + d.normalized() * 1e-4
                    else: break
                tot += 1
                ok = not hit[0] or hit[4].name in grp
                seen += ok
                if not ok: who[hit[4].name] = who.get(hit[4].name, 0) + 1
    if stick:
        print(f"BARRA {n}: a barra nascosta visibile in {seen} punti su {tot}, coperto da {who}")
        if seen < tot / 3: err.append(f"{n}: a barra nascosta si vede in {seen} punti su {tot}")
        for q in stick: q.hide_viewport = False
        dg.update()
    if seen == 0: hidden.append((n, max(who, key=who.get)))
print("NASCOSTI dall'occhio (si spostano la testa):", hidden or "nessuno")

# --- verso dei clic: il destro (seconda azione) porta la leva su; se corre in piano, avanti o a destra. Le manopole girano: qui solo le leve
acts = {}
for l in run('''LockOn_Options={script_path=M.."Cockpit/Scripts/"}; require=function() return {translate=function(s) return s end} end
dofile(R.."Scripts/Aircrafts/_Common/Cockpit/clickable_common.lua"); dofile(M.."Cockpit/Scripts/clickabledata.lua")
for _, r in ipairs(controls) do local e = elements["PNT_" .. r[1]]
	if e and #e.class >= 2 and (r[4]:match("^[TS]") or r[2]:match("^COND_") or r[2] == "FLAP" or r[2] == "GAGE_SEL") then
		print("V|" .. r[1] .. "|" .. r[2] .. "|" .. e.arg_value[1] .. "|" .. e.arg_value[2] .. "|" .. math.min(e.arg_lim[1][1], e.arg_lim[2][1])) end end''').splitlines():
    if l.startswith("V|"): _, a, i, v1, v2, lo = l.split("|"); acts[int(a)] = (i, float(v1), float(v2), float(lo))
LATERAL = {517: "manopola a due scatti", 216: "due assi: avanti = muso giu'", 217: "due assi", 343: "manopola a molla", 347: "maniglia con la porta", 348: "", 349: "", 350: "", 590: "barra", 591: ""}
moved, where = {}, {}
for f in (0, 100, 200):
    sc.frame_set(f); bpy.context.view_layer.update()
    for a in acts:
        where[a, f] = [q.matrix_world @ v.co for o in bpy.data.objects if o.animation_data and o.animation_data.action and re.match(r"%d(_|$)" % a, o.animation_data.action.name)
                       for q in [o, *o.children_recursive] if q.type == 'MESH' for v in q.data.vertices]
for a, (i, v1, v2, lo) in sorted(acts.items()):
    if v1 * v2 >= 0: err.append(f"{a} {i}: i due clic vanno dalla stessa parte"); continue
    p, q = where[a, 0 if lo < 0 else 100], where[a, 200]
    if a in LATERAL or not p: continue
    d = max((y - x for x, y in zip(p, q)), key=lambda t: t.length) * (1 if v2 > 0 else -1)      # spostamento della punta col destro
    up = d.z > .003 if abs(d.z) > max(abs(d.x), abs(d.y)) * .5 else d.x > .003 if abs(d.x) > .003 else d.y < 0      # y a sinistra
    if not up: err.append(f"{a} {i}: col destro la leva va avanti {d.x * 1000:+.0f}, sinistra {d.y * 1000:+.0f}, su {d.z * 1000:+.0f} mm")
print("VERSO DEI CLIC: leve provate", len(acts))
sc.frame_set(100)

# --- pagina del mirino: vetro uguale al modello, e la pagina gira in Lua con funzioni finte
pg = rd("mod/OV-10D/Cockpit/Scripts/SIGHT/sight_page.lua")
gv = [tuple(map(float, v)) for v in re.findall(r"\{ ([-\d.]+), ([-\d.]+), ([-\d.]+) \}", pg.split("local corners")[1].split("\n")[0])]
o = bpy.data.objects["Gunsight_glass"]
eye = P(2.36, 0, 2.19)
mv = [o.matrix_world @ v.co - eye for v in o.data.vertices]
for g in gv:
    if min((Vector((-m.y, m.z, m.x)) - Vector(g)).length for m in mv) > 0.0005: err.append(f"vetro del mirino: vertice {g} non coincide col modello")
out = run('''local n=0; LockOn_Options={common_script_path="",script_path=""}; dofile=function() end; SetScale=function() end; GetScale=function() return .001 end; MakeMaterial=function() return {} end
MILLYRADIANS=1; h_clip_relations={}; CreateElement=function() return {} end
Add=function(e) n=n+1; if e.name=="sight_glass" then local w=(e.vertices[2][1]-e.vertices[1][1])*GetScale(); assert(math.abs(w-.1)<.001,"vetro largo "..w.." m: manca 1/GetScale()") end; for _,i in ipairs(e.indices) do assert(e.vertices[i+1],"indice "..i.." in "..e.name) end; assert(#e.indices%3==0) end
local f=assert(loadfile(M.."Cockpit/Scripts/SIGHT/sight_page.lua")); f(); return tostring(n)''')
print("MIRINO elementi", out)
# --- misure degli schermi del sensore scritte nella pagina
fp = rd("mod/OV-10D/Cockpit/Scripts/FLIR/flir_page.lua")
for nm, m in zip(("FLIR_PILOT", "FLIR_OBS"), re.findall(r"HALF_W, HALF_H = ([\d.]+), ([\d.]+)", fp), strict=True):
    c, d, r = (bpy.data.objects[f"PNT_{nm}_{s}"].matrix_world.translation for s in ("CENTER", "DOWN", "RIGHT"))
    if abs((r - c).length - float(m[0])) > .0003 or abs((d - c).length - float(m[1])) > .0003: err.append(f"flir_page.lua: {nm} non misura {m}")
for e in err: print("ERRORE", e)
print("ERRORI", len(err))
sys.exit(1 if err else 0)
