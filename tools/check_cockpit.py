"""Prova statica dei comandi cliccabili, senza DCS e senza Blender. Ogni elemento di clickabledata.lua deve avere:
il connettore nell'EDM, l'argomento che muove davvero qualcosa, il dispositivo dichiarato, il comando raccolto da quel dispositivo (che gira qui con la
lua.dll di DCS e funzioni finte, tools/cockpit_stub.lua) e il parametro OV10_SW_<ID> col valore giusto. Poi: tabella uguale al contratto, un solo padrone
per argomento, ogni tasto con un gestore, e le prove di funzionamento di avviamento, armamento, contromisure, TACAN e FLIR.
Uso: python tools/check_cockpit.py"""
import pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import edm10
from dcs_lua import run, MOD, DCS
R = MOD.parent.parent
CS = MOD / "Cockpit" / "Scripts"
rd = lambda p: pathlib.Path(p).read_text(encoding="utf8")
err = []
STUB = "S = M .. 'Cockpit/Scripts/'\n" + rd(R / "tools" / "cockpit_stub.lua") + "\n"

# ------------------------------------------------ elementi, cosi' come li costruisce il Lua
out = run(STUB + r'''
LockOn_Options = { script_path = S }
dofile(R .. "Scripts/Aircrafts/_Common/Cockpit/clickable_common.lua")
require = function() return { translate = function(s) return s end } end
dofile(S .. "clickabledata.lua")
dofile(S .. "command_defs.lua")
print("debug", tostring(DEBUG_CLICK), tostring(use_pointer_name))
for n, e in pairs(elements) do
	for i = 1, #e.class do
		local l, sa, sv = e.arg_lim[i], e.stop_action and e.stop_action[i] or 0, e.stop_value and e.stop_value[i]
		print("el", n, e.device, e.action[i], e.arg[i], e.class[i], e.arg_value[i], l[1], l[2], sa, tostring(sv), tostring(e.cycle), e.hint)
	end
end
for _, r in ipairs(controls) do print("ct", r[1], r[2], r[3], r[4], r[5], r[6], r.no_model and 1 or 0, r.n or 0, r.air or "-", r.on or 0) end
for k, v in pairs(device_commands) do print("dc", k, v) end
for k, v in pairs(devices) do print("dv", k, v) end
for k, v in pairs(Keys) do print("ky", k, v) end
''')
rows = [l.split("\t") for l in out.splitlines()]
EL, CT, DC, DV, KY = {}, {}, {}, {}, {}
for r in rows:
    if r[0] == "debug" and (r[1], r[2]) != ("false", "true"): err.append("DEBUG_CLICK acceso, o use_pointer_name spento")
    elif r[0] == "el": EL.setdefault(r[1], []).append(r[2:])
    elif r[0] == "ct": CT[int(r[1])] = r[2:]
    elif r[0] in ("dc", "dv", "ky"): {"dc": DC, "dv": DV, "ky": KY}[r[0]][r[1]] = int(r[2])

# ------------------------------------------------ contratto, 3.2: argomento, sigla, dispositivo, tipo, valori di nascita
contract = rd(R / "reference/dcs/07_contratto.md")
sec = contract.split("### 3.2")[1].split("### 3.3")[0]
seen = set()
def num(v): return {"29.92": 0.0, "1 a terra, 0 in volo": 1.0}.get(v) if v in ("29.92", "1 a terra, 0 in volo") else float(v)
for a, i, d, c, t, cold, hot in re.findall(r"^\| (\d+) \| (\w+) \| (\w+) \| (\d+) \| (\S+) \| .*? \| ([^|]+) \| ([^|]+) \|$", sec, re.M):
    a = int(a); seen.add(a)
    if a not in CT: err.append(f"{a} {i}: manca in controls.lua"); continue
    q = CT[a]
    if q[0] != i or q[1] != d or q[2] != {"G": "T2"}.get(t, "R" if t[0] == "R" else t): err.append(f"{a}: controls.lua {q[:3]} contro contratto {i, d, t}")
    if abs(float(q[3]) - num(cold)) > .002 or abs(float(q[4]) - num(hot)) > .002: err.append(f"{a} {i}: nascita {q[3:5]} contro {cold, hot}")
    if DC.get(i) != 3000 + a or int(c) != 3000 + a: err.append(f"{i}: device_commands {DC.get(i)}")
# radio, interfono e IFF (Aggiunte RADIO, Aggiunte IFF): arg | nomi | tipo | freddo | caldo, anche a gruppi; i nomi OV10_ sono strumenti. "come 500-504" copia le righe di sopra
KNOB = "INT UHF VHF1 HF HM VHF2 TCN MSL".split()
RADIO_ROWS, DRUM = {}, {}
for cells in re.findall(r"^\| (\d{3}(?:[-,] ?\d{3})*) \| (.*) \|$", contract.split("### Aggiunte RADIO")[1], re.M):
    lo, hi = int(cells[0][:3]), int(cells[0][-3:])
    ids, t, cold, hot = [x.strip() for x in cells[1].split("|")][:4]
    if not ids: continue                             # riservati
    if ids.startswith("OV10_"):                      # "OV10_FM2_D1.._D4" o due nomi
        one = re.fullmatch(r"(\w+_D)1\.\._D\d", ids)
        for a in range(lo, hi + 1): DRUM[a] = f"{one[1]}{a - lo + 1}" if one else ids.split(", ")[a - lo]
        continue
    ids = [f"ICS_{m}_V" for m in KNOB] if ".." in ids else ids.split(", ")
    if len(ids) != hi - lo + 1: err.append(f"contratto: {cells[0]} ha {len(ids)} nomi")
    val = lambda s: eval(re.sub(r"(?<!\d)\.", "0.", s))
    if hot == "come a freddo": hot = cold
    each = [s.split(", ") if s.count(",") == len(ids) - 1 and len(ids) > 1 else [s] * len(ids) for s in (cold, hot)]      # ".1, .2, 0, 0": un valore per nome
    for k, (a, i) in enumerate(zip(range(lo, hi + 1), ids)):
        if t.startswith("come"): RADIO_ROWS[a] = (i,) + RADIO_ROWS[int(t[5:8]) + a - lo][1:]; continue
        hm = re.search(r"\(HM (\d)\)", cold)
        v = [float(hm[1]) if hm and i == "ICS_HM" else val(re.sub(r"\(.*?\)", "", s)) for s in (each[0][k], each[1][k])]
        n = re.match(r"R (\d+), passo 1/(\d+)", t)
        RADIO_ROWS[a] = (i, t.split(" ")[0].strip(","), *v, int(n[1]) if n else 0)
for a, (i, t, cold, hot, n) in RADIO_ROWS.items():
    seen.add(a)
    if a not in CT: err.append(f"{a} {i}: manca in controls.lua"); continue
    q = CT[a]
    if q[:3] != [i, "NAV", t] or int(q[6]) != n: err.append(f"{a}: controls.lua {q} contro contratto {i, t, n}")
    if abs(float(q[3]) - cold) > .002 or abs(float(q[4]) - hot) > .002: err.append(f"{a} {i}: nascita {q[3:5]} contro {cold, hot}")
    if DC.get(i) != 3000 + a: err.append(f"{i}: device_commands {DC.get(i)}")
if len(RADIO_ROWS) != 68 or len(DRUM) != 22: err.append(f"contratto RADIO e IFF: letti {len(RADIO_ROWS)} comandi e {len(DRUM)} strumenti")
for a in set(CT) - seen: err.append(f"{a} in controls.lua ma non nel contratto")
if len(DC) != len(CT): err.append(f"device_commands ha {len(DC)} voci, controls {len(CT)}")

# ------------------------------------------------ EDM: connettore e argomento animato nella sua catena
L, par, con, world, chain = edm10.load(str(MOD / "Cockpit/Shape/Cockpit_ov10d_open.edm"))
def moving(i):
    s = set()
    while i >= 0: s |= L[i]["move"]; i = par[i]
    return s
pnt = {n: i for n, i in con if re.match(r"PNT_\d+R?$", n)}
for n, acts in sorted(EL.items()):
    a = int(re.search(r"\d+", n)[0])
    if n not in pnt: err.append(f"{n}: nessun connettore nell'EDM"); continue
    if a in (590, 591, 347, 348, 349, 350):          # barra nascosta e maniglie delle porte: il punto da cliccare resta dov'e'
        if not any(a in q["args"] for q in L): err.append(f"{n}: nell'EDM nessuno usa l'argomento {a}")
    elif a not in moving(pnt[n]): err.append(f"{n}: l'argomento {a} non muove il suo connettore")
    for x in acts:
        if n == "PNT_344" and int(x[1]) == 3425 and int(x[2]) == 425 and 425 in moving(pnt[n]): continue        # si gira e si preme
        if CT.get(int(x[2]), [0])[-1] == str(a) and int(x[1]) == 3000 + int(x[2]) and int(x[2]) in moving(pnt[n]): continue        # pomelli ICS: campo on di controls.lua
        spring = {"S+": 1, "S-": -1, "S3": -1}.get(CT[a][2]) == float(x[4])      # lato a molla: 3400 + argomento (SPRING_SIDE di controls.lua)
        if int(x[1]) != (3400 if spring else 3000) + a or int(x[2]) != a: err.append(f"{n}: comando {x[1]}, argomento {x[2]}")
        if not 3000 < int(x[1]) < 4000: err.append(f"{n}: comando {x[1]} fuori da 3001..3999: DCS non lo consegna")
        if x[9] != "false" and CT.get(int(x[2]), [0, 0, 0])[2] == "K": err.append(f"{n}: la manopola {x[2]} non si ferma a fine corsa (cycle)")
        if float(x[7]) not in (0, float(x[1])): err.append(f"{n}: rilascio {x[7]} diverso dal comando {x[1]}")
for n in set(pnt) - set(EL): err.append(f"{n} nell'EDM senza elemento")
init = rd(CS / "device_init.lua")
made = {DV[d] for d in re.findall(r"^creators\[devices\.(\w+)\]", init, re.M)}
for d in sorted({int(a[0]) for v in EL.values() for a in v} - made): err.append(f"dispositivo {d}: nessun creators in device_init.lua")
if list(DV[k] for k in ("WEAPON_SYSTEM", "FLIR", "SYSTEMS", "NAVCOM", "COUNTERMEASURES", "SOUND_SYSTEM", "ELECTRIC_SYSTEM", "INTERCOM", "UHF_RADIO", "FM1_RADIO", "FM2_RADIO", "HF_RADIO")) != list(range(1, 13)): err.append("devices.lua rinumerato")
ARGS = {int(a[2]) for v in EL.values() for a in v}
# DCS cerca l'elemento dal comando: due azioni con lo stesso comando e limiti diversi, e vale solo la prima (START, volo del 28/12/2026)
DV_NAME = {str(DV[n]): c for n, c in (("SYSTEMS", "SYS"), ("NAVCOM", "NAV"), ("WEAPON_SYSTEM", "WPN"), ("FLIR", "FLIR"), ("COUNTERMEASURES", "CM"))}
LIM = {}
for n, acts in sorted(EL.items()):
    for x in acts:
        if LIM.setdefault(int(x[1]), (x[5], x[6])) != (x[5], x[6]): err.append(f"{n}: comando {x[1]} con limiti {x[5]}..{x[6]} e {'..'.join(LIM[int(x[1])])}: DCS applica i primi")
gau = {int(a) for a in re.findall(r"gauge\((\d+),", rd(CS / "mainpanel_init.lua"))}
for a in sorted(gau & ARGS): err.append(f"argomento {a}: gauge() ed elemento insieme")
GP = re.findall(r'gauge\((\d+), "(OV10_\w+)"', rd(CS / "mainpanel_init.lua"))
for a, p in DRUM.items():
    if (str(a), p) not in GP: err.append(f"{a} {p}: gauge() mancante o diverso in mainpanel_init.lua")

# ------------------------------------------------ comandi: ogni valore possibile arriva al parametro; tasti
DEVS = r'''
for c, l in pairs(EL_LIM) do elements_ok[c] = l end
local function all(birth)
	return { SYS = device("SYS", "Systems/systems.lua", birth), NAV = device("NAV", "Systems/navcom.lua", birth), FLIR = device("FLIR", "Systems/flir.lua", birth),
		WPN = device("WPN", "Systems/weapon_system.lua", birth, "weapon"), CM = device("CM", "Systems/countermeasures.lua", birth, "weapon") }
end
dofile(S .. "controls.lua")
dofile(S .. "command_defs.lua")
world.beacons = R .. "Mods/terrains/Caucasus/Beacons.lua"
local function near(a, b) return math.abs(a - b) < 1e-6 end
local function check(c, t) if not c then print("ERR", t) end end
'''
SPRINGS = [(DV_NAME[x[0]], int(x[1]), float(x[4]), int(float(x[7])), CT[int(x[2])][0]) for n, v in sorted(EL.items()) for x in v if CT.get(int(x[2]), "   ")[2] in ("S+", "S-", "S3", "B") and float(x[7])]
PRE = STUB + "SPRINGS = {" + ",".join(f'{{"{d}",{c},{v},{s},"{i}"}}' for d, c, v, s, i in SPRINGS) + "}\nEL_LIM = {" + ",".join(f"[{c}]={{{a},{b}}}" for c, (a, b) in sorted(LIM.items())) + "}\n" + DEVS
out = run(PRE + r'''
for _, birth in ipairs({ "GROUND_COLD", "GROUND_HOT", "AIR_HOT" }) do
	reset()
	local d = all(birth)
	for _, r in ipairs(controls) do
		if r[4] ~= "E" then
			local want = birth == "GROUND_COLD" and not r.no_model and r[5] or (birth == "AIR_HOT" and r.air) or r[6]
			check(near(param["OV10_SW_" .. r[2]] or -9, want), birth .. " " .. r[2] .. " = " .. tostring(param["OV10_SW_" .. r[2]]))
			check(r.no_model or near(arg[r[1]] or -9, want), birth .. " leva " .. r[2])
		end
	end
	check(param.OV10_SW_ALIVE == 1, "ALIVE")
	run_for(2, d.SYS, d.NAV, d.FLIR, d.WPN, d.CM)
end
reset()
param.OV10_FM_SYS, param.OV10_WOW = 1, 1
local d = all("GROUND_HOT")
d.SYS.env.SetCommand(3208, 1) d.SYS.env.SetCommand(3209, 1)       -- protezioni aperte
for _, id in ipairs({ "IFF_MASTER_P", "IFF_CODE_P", "IFF_EMER_G" }) do d.NAV.env.SetCommand(device_commands[id], 1) end      -- manopole tirate, guardia aperta
local n = 0
for _, r in ipairs(controls) do
	local vals = { T2 = { 1, 0 }, P = { 1, 0 }, B = { 1, 0 }, T3 = { 1, 0, -1 }, S3 = { 1, 0, -1, 0 }, ["S+"] = { 1, 0, -1 }, ["S-"] = { 1, 0, -1, 0 }, K = { 0, 0.37, 1 }, E = { 0.05, -0.05 } }
	local v = vals[r[4]] or {}
	if r[4] == "R" and not r.fixed then for i = 0, r.n - 1 do v[#v + 1] = i * r.step + 0.004 end end
	for _, x in ipairs(v) do
		local dev = d[r[3]]
		local before = param.OV10_BARO
		if r[4] ~= "E" then dev.env.SetCommand(3000 + r[1], x == 0 and 0.5 or -x) param["OV10_SW_" .. r[2]] = -9 end
		dev.env.SetCommand(3000 + r[1], x)
		n = n + 1
		if r[4] == "E" then check(math.abs(param.OV10_BARO - before - (x > 0 and 0.01 or -0.01)) < 1e-6, r[2])
		else
			local want = r[4] == "R" and x - 0.004 or x
			local got = param["OV10_SW_" .. r[2]]
			check(near(got, want) or got == -9, r[2] .. " " .. x .. " -> " .. tostring(got))
			if got == -9 then                         -- gia' su quel valore: basta che ci torni passando per un altro
				dev.env.SetCommand(3000 + r[1], r[4] == "R" and (x < 0.5 and 1 or 0) or (x == 0 and 1 or 0)) dev.env.SetCommand(3000 + r[1], x)
				got = param["OV10_SW_" .. r[2]]
				check(near(got, want), r[2] .. " " .. x .. " -> " .. tostring(got))
			end
		end
	end
	if r[2] == "IFF_EMER_G" then d.NAV.env.SetCommand(3000 + r[1], 1) elseif r[2] == "GUARD_AIR_L" or r[2] == "GUARD_AIR_R" then d.SYS.env.SetCommand(3000 + r[1], 1) end
end
-- clic del mouse su ogni lato a molla, come fa DCS: valore tagliato ai limiti della prima azione con quel comando, poi il rilascio
for _, s in ipairs(SPRINGS) do
	local dev, c, v, stop, id = d[s[1]], s[2], s[3], s[4], s[5]
	local l, m = EL_LIM[c], EL_LIM[stop]
	dev.env.SetCommand(c, math.max(l[1], math.min(l[2], v)))
	check(near(param["OV10_SW_" .. id], v), "clic su " .. id .. ": " .. param["OV10_SW_" .. id] .. " invece di " .. v)
	dev.env.SetCommand(stop, math.max(m[1], math.min(m[2], 0)))
	check(near(param["OV10_SW_" .. id], 0), "rilascio di " .. id)
end
print("provati", n)
for name, x in pairs(d) do for k in pairs(x.keys) do print("key", name, k) end end
for k in pairs(param) do print("par", k) end
''')
listen, pars = {}, set()
for l in out.splitlines():
    r = l.split("\t")
    if r[0] == "ERR": err.append("comando: " + r[1])
    elif r[0] == "key": listen.setdefault(int(r[2]), []).append(r[1])
    elif r[0] == "par": pars.add(r[1])
    elif r[0] == "provati": print("VALORI mandati ai comandi:", r[1])
for k, v in listen.items():
    if len(v) > 1: err.append(f"tasto {k} ascoltato da {v}")
cpp = "\n".join(rd(p) for p in sorted((R / "fm/src").glob("*.*")) + sorted((R / "avionics/src").glob("*.cpp")))
dll = {int(b) for a, b in re.findall(r"\b(Ov\w+) = (\d{5})\b", cpp)}
of_dll = {int(k) for k in re.findall(r"^\| (\d{5}) \| \w+ \| DLL \|", contract, re.M)}
for n, k in sorted(KY.items(), key=lambda q: q[1]):
    if k in listen or k in dll: continue
    if k in of_dll: print(f"ATTESO dal modello di volo: tasto {k} {n}")
    else: err.append(f"tasto {k} {n}: nessun gestore")
print("TASTI: %d, dei dispositivi %d, della DLL %s" % (len(KY), sum(k in listen for k in KY.values()), sorted(k for k in KY.values() if k not in listen)))

# ------------------------------------------------ chi usa ogni levetta, chi scrive ogni strumento
src = {p: rd(p) for p in list((R / "fm/src").glob("*.*")) + list((R / "avionics/src").glob("*.cpp")) + list(CS.rglob("*.lua")) if p.name not in ("sound_system.lua", "controls.lua", "command_defs.lua")}
used = lambda i, t: f"OV10_SW_{i}\"" in t or f"SW_{i}\"" in t or (i[:4] == "UHF_" and f"S(\"{i[4:]}\")" in t) or (i.split("_")[0] in ("FM1", "RFM1") and f"head(\"{i.split('_')[0]}\")" in t) or re.search(rf"sw\.v\.{i}\b|\"{i}\"", t)
idle = [f"{a} {q[0]}" for a, q in sorted(CT.items()) if not any(used(q[0], t) for t in src.values()) and q[0][:4] not in ("STA_", "CODE", "GUAR", "AIR_", "FUEL")]
hint = {int(re.search(r"\d+", n)[0]): v[0][-1] for n, v in EL.items()}
print("SOLO MOVIBILI oggi (nessuno legge il valore):", ", ".join(x + ("" if "(no function)" in hint.get(int(x.split()[0]), "") else " *") for x in idle) or "nessuno")
for x in idle:
    h = hint.get(int(x.split()[0]))                   # senza elemento (346) il pilota non lo vede
    if h is not None and "(no function)" not in h: err.append(f"{x}: si muove ma nessuno lo legge, e la scritta non lo dice")
lost = [f"{a} {p}" for a, p in GP if p not in pars and p not in cpp and not (p.startswith("OV10_L_") and re.search(rf"X\({p[7:]}\)", cpp)) and not any(f'"{p[5:]}"' in t or f'"{p}"' in t for q, t in src.items() if q.name != "mainpanel_init.lua")]
print("STRUMENTI senza nessuno che li scriva:", ", ".join(lost) or "nessuno")
err += [f"{x}: strumento che nessuno scrive" for x in lost]
# nella DLL non basta il nome: ogni P_* dell'elenco vuole un put(), anche dentro un ciclo (P_X + k)
fm = re.sub(r"//[^\n]*", "", rd(R / "fm/src/ov10_fm.cpp"))
names = re.findall(r'"(OV10_\w+)"', re.search(r"PNAME\[\] = \{(.*?)\};", fm, re.S)[1])
ids = re.findall(r"\bP_\w+", re.sub(r"= P_BUS \+ 8", "", re.search(r"enum \{ (P_ASI.*?)\};", fm, re.S)[1]))[:-1]
loops = {"P_TQ_L": 2, "P_RPM_L": 2, "P_RPM1_L": 2, "P_EGT_L": 2, "P_OIL_L": 2, "P_THROTTLE_L": 2, "P_COND_L": 2, "P_PROP_L": 2, "P_IDX_SLOW": 3, "P_DOOR_FR": 4, "P_LT_CONS": 9}
puts = set(re.findall(r"put\((P_\w+),", fm))
for p, n in loops.items():
    if f"put({p} + k," in fm: puts |= set(ids[ids.index(p):ids.index(p) + n])
if len(ids) + 7 != len(names): err.append(f"ov10_fm.cpp: {len(ids)} P_* contro {len(names)} nomi")
if "put(P_BUS + k," in fm: puts.add("P_BUS")
err += [f"{p}: nell'elenco della DLL ma senza put()" for p in ids if p not in puts]

# ------------------------------------------------ pagine: ogni controllo usa un parametro dichiarato
out = run(STUB + r'''
for _, f in ipairs({ "FLIR/flir_page.lua", "FLIR/flir_obs_page.lua", "FLIR/laser_page.lua", "SIGHT/sight_page.lua" }) do
	local env, n, names = { LockOn_Options = { script_path = S, common_script_path = "" }, FOV = 1, MILLYRADIANS = 2, h_clip_relations = {} }, 0, {}
	setmetatable(env, { __index = _G })
	env.SetScale, env.GetScale, env.MakeMaterial, env.MakeFont = function() end, function() return .001 end, function() return {} end, function() return {} end
	-- come in DCS: le tabelle date a un elemento non si rileggono (in Add si')
	local raw = {}
	env.CreateElement = function(k)
		local st, el = { kind = k }, {}
		raw[el] = st
		return setmetatable(el, { __newindex = st, __index = function(_, q) local v = st[q]; if type(v) == "table" then return {} end return v end })
	end
	env.dofile = function(p) if p == "elements_defs.lua" then return end local c = assert(loadfile(p)); setfenv(c, env); c() end
	env.Add = function(e)
		e = raw[e]
		n = n + 1
		if e.stringdefs and e.stringdefs[1] > 0.02 then print("ERR", f .. ": " .. e.name .. ", scritta alta " .. e.stringdefs[1] .. " m: stringdefs e' in metri") end
		if names[e.name] then print("ERR", f .. ": " .. e.name .. " due volte") end
		names[e.name] = true
		for _, p in ipairs(e.element_params or {}) do print("par", p) end
		for _, c in ipairs(e.controllers) do
			local top = ({ OV10_FLIR_AZ = 200, OV10_FLIR_EL = 84 })[c[1]:find("^move_") and e.element_params[c[2] + 1]]
			if top and top * math.abs(c[3]) > .07 then print("ERR", f .. ": " .. e.name .. " si sposta di " .. top * c[3] .. " m: i controlli move_* vogliono metri") end
			if c[2] and c[2] >= #(e.element_params or {}) then print("ERR", f .. ": " .. e.name .. ", " .. c[1] .. " sul parametro " .. c[2]) end
		end
		for _, i in ipairs(e.indices or {}) do if not e.vertices[i + 1] then print("ERR", f .. ": indice in " .. e.name) end end
	end
	env.dofile(S .. f)
	print("pagina", f, n)
end
''')
for l in sorted(set(out.splitlines())):
    r = l.split("\t")
    if r[0] == "ERR": err.append(r[1])
    elif r[0] == "pagina": print("PAGINA", *r[1:])
    elif r[1] not in pars and r[1] not in cpp:
        if r[1] in contract or re.sub(r"^OV10(_BUS)", r"\1", r[1]) in contract: print("ATTESO dal modello di volo: parametro", r[1])
        else: err.append(f"pagina: {r[1]} non lo scrive nessuno")

# ------------------------------------------------ prove di funzionamento
out = run(PRE + r'''
-- avviamento da tasto: un modello finto di motori, barre e amperometro
reset()
param.OV10_FM_SYS, param.OV10_WOW, param.OV10_SW_FAKE = 1, 1, 0
local d = all("GROUND_COLD")
local rpm, crank, seq = { L = 0, R = 0 }, {}, {}
step = function(dt)
	for _, k in ipairs({ "L", "R" }) do
		if param["OV10_SW_START_" .. k] > 0.5 then
			if not crank[k] then seq[#seq + 1] = k .. string.format(" amp=%.3f", param.OV10_AMP) end
			crank[k] = true end
		if crank[k] then
			if rpm[k] < 0.12 or param["OV10_SW_COND_" .. k] > 0.5 then rpm[k] = math.min(rpm[k] + 0.02 * dt * 1.5, 0.7) end
		end
		param["OV10_RPM_" .. k] = rpm[k] / 1.2
	end
	local gen = rpm.L >= 0.5 or rpm.R >= 0.5
	if gen and param.OV10_BUS_MON == 0 then amp_t = 0 end
	param.OV10_BUS_MON = gen and 1 or 0
	if gen then amp_t = (amp_t or 0) + dt end
	param.OV10_AMP = gen and (rpm.R < 0.5 and math.max(0.45 - amp_t / 60, 0.15)) or 0
end
param.OV10_BUS_MON, param.OV10_AMP = 0, 0
d.SYS.env.SetCommand(309, 1)
run_for(120, d.SYS)
check(seq[1] and seq[1]:sub(1, 1) == "L" and seq[2] and seq[2]:sub(1, 1) == "R", "avviamento: ordine " .. table.concat(seq, ", "))
check(seq[2] and tonumber(seq[2]:match("=(.*)")) < 0.251, "secondo avviamento sopra 100 A: " .. tostring(seq[2]))
check(param.OV10_SW_BATTERY == 0 and param.OV10_SW_INST_PWR == 1 and near(param.OV10_SW_COND_L, 2/3) and near(param.OV10_SW_COND_R, 2/3), "avviamento: leve finali")
check(param.OV10_SW_START_L == 0 and param.OV10_SW_START_R == 0, "START non torna a RUN")
print("AVVIAMENTO", table.concat(seq, ", "))
d.SYS.env.SetCommand(310, 1)
check(near(param.OV10_SW_COND_L, 1/3), "spegnimento")
-- batteria scarica: a generatore agganciato l'amperometro cala con costante 12 s ma si ferma a 106 A (volo del 28/12/2026). Il secondo motore parte ad
-- amperometro fermo, entro 35 s, non dopo i 60 del limite; lo stato a schermo dice quanto manca; poi porte chiuse e messaggio finale lungo
for _, rest in ipairs({ 106, 60, 250 }) do
	reset()
	param.OV10_FM_SYS, param.OV10_WOW, param.OV10_AMP, param.OV10_BUS_MON = 1, 1, 0, 0
	d = all("GROUND_COLD")
	local r, on, t, gen, second, long = { L = 0, R = 0 }, {}, 0, nil, nil, 0
	d.SYS.env.print_message_to_user = function(s, n) calls[#calls + 1] = "msg " .. s long = math.max(long, n or 0) end
	step = function(dt)
		t = t + dt
		for _, k in ipairs({ "L", "R" }) do
			if param["OV10_SW_START_" .. k] > 0.5 then on[k] = true if k == "R" and not second then second = t - gen end end
			if on[k] and (r[k] < 0.12 or param["OV10_SW_COND_" .. k] > 0.5) then r[k] = math.min(r[k] + 0.03 * dt, 0.7) elseif param["OV10_SW_COND_" .. k] < 0.5 then on[k] = false r[k] = math.max(r[k] - 0.05 * dt, 0) end
			param["OV10_RPM_" .. k] = r[k] / 1.2
			param["OV10_PROP_" .. k] = 1
		end
		if r.L >= 0.5 and not gen then gen = t end
		param.OV10_BUS_MON = gen and 1 or 0
		param.OV10_AMP = gen and (rest + 120 * math.exp(-(t - gen) / 12)) / 400 or 0
	end
	d.SYS.env.SetCommand(309, 1) run_for(130, d.SYS)
	print(string.format("AVVIAMENTO, amperometro che si ferma a %d A: secondo motore dopo %.0f s", rest, second or -1))
	check(second and (rest == 106 and second < 35 or rest == 60 and second < 16 or rest == 250 and second > 59), "attesa fra i motori a " .. rest .. " A: " .. tostring(second))
	check(count_calls("s left") > 3 and count_calls("generator recharging") > 0 and count_calls("ready at 52") > 3, "stato dell'avviamento")
	check(count_calls("canopy doors closed") == 1 and long >= 15, "messaggio finale")
	for _, id in ipairs({ "LOCK_FL", "LOCK_FR", "LOCK_RL", "LOCK_RR" }) do check(param["OV10_SW_" .. id] == 0, "porta " .. id .. " aperta a fine avviamento") end
	-- arresto completo: a motori fermi gli interruttori tornano come a freddo, batteria per ultima
	if rest == 106 then
		param.OV10_SW_NOTHING = 0 calls = {}
		d.SYS.env.SetCommand(3256, 0.5) for _, c in ipairs({ 3253, 3258, 3259 }) do d.SYS.env.SetCommand(c, 1) end
		check(param.OV10_SW_WING_TAIL == 1 and param.OV10_SW_FORM == 1, "luci di posizione e formazione prima dell'arresto") d.SYS.env.SetCommand(310, 1) run_for(5, d.SYS)
		check(param.OV10_SW_BATTERY == 0 and param.OV10_SW_PROPS_L == 1, "batteria accesa finche' i motori girano")
		run_for(40, d.SYS)
		check(param.OV10_SW_BATTERY == -1 and param.OV10_SW_INST_PWR == 0 and param.OV10_SW_XFER_C == 0 and param.OV10_SW_EXT_MASTER == -1 and param.OV10_SW_INSTRUMENTS == 0, "interruttori dopo l'arresto")
		for _, id in ipairs({ "ANTI_COLL", "WING_TAIL", "FORM", "FLOOD", "HIGH_INT" }) do check(param["OV10_SW_" .. id] == 0, "luce " .. id .. " accesa dopo l'arresto") end      -- "External/interior lights - OFF" [ND 3-16]
		check(count_calls("Shutting down") > 1 and count_calls("Shutdown complete") == 1, "stato dell'arresto")
		for _, c in ipairs(calls) do if c:find("s left") then print("ARRESTO", c) break end end
		d.SYS.env.SetCommand(311, 1) run_for(1, d.SYS) check(param.OV10_SW_BATTERY == 0, "nuovo avviamento dopo l'arresto")
	end
end
-- inversione a scatto: alla DLL 10003 e 10004, solo a terra; al distacco si toglie da sola
calls = {} step = nil
d.SYS.env.SetCommand(Keys.ReverseToggle, 1) check(count_calls("dispatch 10003") == 1, "inversione inserita")
d.SYS.env.SetCommand(Keys.ReverseToggle, 1) check(count_calls("dispatch 10004") == 1, "inversione tolta")
run_for(1, d.SYS) d.SYS.env.SetCommand(Keys.ReverseToggle, 1) param.OV10_WOW = 0 run_for(0.2, d.SYS) check(count_calls("dispatch 10003") == 2 and count_calls("dispatch 10004") == 2, "inversione tolta al distacco")
d.SYS.env.SetCommand(Keys.ReverseToggle, 1) check(count_calls("dispatch 10003") == 2, "in volo non si inserisce") param.OV10_WOW = 1
run_for(1, d.SYS) d.SYS.env.SetCommand(Keys.ReverseToggle, 1) run_for(1, d.SYS) d.SYS.env.SetCommand(Keys.ReverseOff, 1) d.SYS.env.SetCommand(Keys.ReverseToggle, 1)
check(count_calls("dispatch 10003") == 4, "dopo il tasto tenuto si reinserisce") run_for(1, d.SYS) d.SYS.env.SetCommand(Keys.ReverseToggle, 1)
-- barra: tasto per tutte e due, clic per una, la scelta resta
d.SYS.env.SetCommand(Keys.StickHide, 1) check(arg[590] == 1 and arg[591] == 1, "barre nascoste") d.SYS.env.SetCommand(3591, 0) run_for(60, d.SYS)
check(param.OV10_SW_STICK_HIDE_F == 1 and param.OV10_SW_STICK_HIDE_R == 0 and arg[590] == 1, "barra nascosta: resta") d.SYS.env.SetCommand(Keys.StickHide, 1) check(arg[590] == 0 and arg[591] == 0, "barre visibili")
-- assi: ascoltati; impacchettati come alla DLL oppure gia' -1..1, anche appena partiti e fermi a 0; i primi valori grezzi nel registro
for _, k in ipairs({ "CondAxis", "CondAxisL", "CondAxisR" }) do check(d.SYS.keys[Keys[k]], k .. " non ascoltato") end
local ax = d.SYS.env.axis_value
for _, x in ipairs({ 0, 0.5, 1, -0.5, -1 }) do check(near(ax(1, x), x), "asse -1..1: " .. x) end
for _, x in ipairs({ -1, -0.3, 0, 1 }) do check(near(ax(3, 3 + 0.25 + x / 8), x), "asse impacchettato " .. x) end
check(count_calls("OV%-10 ASSE 3: grezzo 3.2500, letto 0.000") == 1, "valori grezzi nel registro") for i = 1, 99 do ax(1, i % 2) end check(count_calls("ASSE 1:") == 12, "registro degli assi limitato")
reset()
param.OV10_FM_SYS, param.OV10_WOW = 1, 1
d = all("GROUND_HOT") run_for(0.1, d.SYS)
-- candela spenta: la sequenza si ferma da sola
param.OV10_RPM_L, param.OV10_RPM_R = 0, 0
step = function() param.OV10_RPM_L, param.OV10_RPM_R = 0.02, 0 end
d.SYS.env.SetCommand(311, 1) run_for(20, d.SYS)
check(param.OV10_SW_START_L == -1 and near(param.OV10_SW_COND_L, 1/3), "ABORT automatico")
step = nil

-- in volo: AIR START
param.OV10_WOW, param.OV10_RPM_L, param.OV10_RPM_R = 0, 0.2, 0.8
d.SYS.env.SetCommand(311, 1) run_for(0.3, d.SYS)
check(param.OV10_SW_AIR_START_L == 1 and near(param.OV10_SW_COND_L, 2/3), "avviamento in volo")
param.OV10_RPM_L = 0.5 run_for(0.2, d.SYS)
check(param.OV10_SW_AIR_START_L == 0 and param.OV10_SW_GUARD_AIR_L == 0, "AIR START rimesso su AUTO")
-- protezione chiusa
d.SYS.env.SetCommand(3200, 1)
check(param.OV10_SW_AIR_START_L == 0 and arg[200] == 0, "AIR START con la protezione chiusa")
-- carrello, flap, freno
param.OV10_WOW = 1 d.SYS.env.SetCommand(68, 1)
check(param.OV10_SW_GEAR == 1, "carrello su a terra da tasto")
param.OV10_WOW = 0 d.SYS.env.SetCommand(68, 1)
check(param.OV10_SW_GEAR == 0 and arg[130] == 0, "carrello su in volo")
for _, x in ipairs({ { 145, 2/3 }, { 145, 1 }, { 145, 1 }, { 146, 2/3 }, { 146, 0 }, { 72, 2/3 }, { 72, 1 }, { 72, 0 } }) do
	d.SYS.env.SetCommand(x[1], 1) check(near(param.OV10_SW_FLAP, x[2]), "flap, tasto " .. x[1] .. " -> " .. param.OV10_SW_FLAP) end
d.SYS.env.SetCommand(3222, 1/3) d.SYS.env.SetCommand(146, 1) check(param.OV10_SW_FLAP == 0, "flap da HOLD in su")
d.SYS.env.SetCommand(3222, 1/3) d.SYS.env.SetCommand(145, 1) check(near(param.OV10_SW_FLAP, 2/3), "flap da HOLD in giu'")
d.SYS.env.SetCommand(3210, 1) param.OV10_PARK_SET = 1 run_for(0.1, d.SYS) param.OV10_PARK_SET = 0 run_for(0.1, d.SYS)
check(param.OV10_SW_PARK == 0, "maniglia del freno dopo il rilascio")
-- con la DLL che ascolta ancora i comandi vecchi (OV10_FM_SYS = 0): ogni leva di condizione per conto suo, prova FIRE DET, carrello sempre d'accordo
reset()
world.wow, param.OV10_GEAR_LEVER = 0, 0
local e = all("AIR_HOT").SYS
local function dll()                            -- come fa la DLL: 430 e 431, "su" scartato a terra
	for _, c in ipairs(calls) do if c == "dispatch 431" then param.OV10_GEAR_LEVER = 1 elseif c == "dispatch 430" and world.wow == 0 then param.OV10_GEAR_LEVER = 0 end end
	calls = {}
end
e.env.SetCommand(3137, 0) e.env.SetCommand(3136, 2/3)
check(near(param.OV10_SW_COND_L, 2/3) and param.OV10_SW_COND_R == 0, "COND_L trascina COND_R in bandiera: " .. param.OV10_SW_COND_R)
e.env.SetCommand(3137, 1/3) e.env.SetCommand(3136, 1) check(near(param.OV10_SW_COND_R, 1/3), "COND_L trascina COND_R: " .. param.OV10_SW_COND_R)
-- leve di condizione su asse (dispositivo 3, valori impacchettati del volo del 28/12): non spengono mai, non accendono da SHUT-OFF, tornano d'accordo appena la leva si apre
local function cond(l, r, what) check(near(param.OV10_SW_COND_L, l) and near(param.OV10_SW_COND_R, r), "asse di condizione, " .. what .. ": " .. param.OV10_SW_COND_L .. " " .. param.OV10_SW_COND_R) end
e.env.SetCommand(3136, 1) e.env.SetCommand(3137, 1/3) e.env.SetCommand(10090, 3.375) cond(2/3, 1/3, "a fondo: NORMAL, il motore spento resta spento")
run_for(0.2, e) e.env.SetCommand(3137, 2/3) e.env.SetCommand(10090, 3.125) run_for(0.2, e) cond(1, 1, "avanti: T.O./LAND")
e.env.SetCommand(10090, 3.256) cond(1, 1, "zona morta") e.env.SetCommand(10091, 3.375) cond(2/3, 1, "solo sinistra")
e.env.SetCommand(3136, 1/3) run_for(0.2, e) e.env.SetCommand(10090, 3.125) cond(1/3, 1, "da SHUT-OFF non riaccende") e.env.SetCommand(3136, 2/3) run_for(0.2, e) cond(1, 1, "leva riaperta: segue l'asse")
e.env.SetCommand(3137, 1/3) e.env.SetCommand(3136, 1) run_for(0.2, e)
do      -- DCS manda gli assi appena parte la missione, forse prima di post_initialize(): a caldo la leva va dov'e' l'asse, a freddo resta su FUEL SHUT-OFF
	for _, k in ipairs({ { "AIR_HOT", 2/3 }, { "GROUND_COLD", 1/3 } }) do local q = device("SYS", "Systems/systems.lua", k[1]) q.env.SetCommand(10090, 3.375) q.env.post_initialize() run_for(0.2, q) cond(k[2], k[2], "alla partenza, " .. k[1]) end
	for _, x in ipairs({ true, false }) do                                       -- casella CargoDoorRemoved, avviso a portellone smontato e rimontato
		world.props = { CargoDoorRemoved = x } local q, n = device("SYS", "Systems/systems.lua", "GROUND_HOT"), #calls run_for(0.2, q)
		check(param.OV10_PROP_DOOR_OFF == (x and 1 or 0), "casella del portellone " .. tostring(x)) param.OV10_DOOR_OFF = 1 run_for(1.5, q) param.OV10_DOOR_OFF = 0 run_for(0.2, q)
		local m = {} for i = n + 1, #calls do if calls[i]:find("^msg Cargo door") then m[#m + 1] = calls[i] end end check(#m == 2 and m[1]:find("300 KIAS") and m[2]:find("refitted"), "avvisi del portellone " .. #m)
	end world.props = nil
	e = device("SYS", "Systems/systems.lua", "AIR_HOT") e.env.SetCommand(3137, 1/3) e.env.SetCommand(3136, 1) run_for(0.2, e)
end
e.env.SetCommand(3232, -1) check(param.OV10_SW_LTS_TEST == -1, "FIRE DET non resta") e.env.SetCommand(3232, 0)
e.env.SetCommand(3130, 1) dll() check(param.OV10_GEAR_LEVER == 1 and param.OV10_SW_GEAR == 1, "carrello giu' col mouse")
world.wow = 1 e.env.SetCommand(3130, 0) run_for(2, e) dll() check(param.OV10_SW_GEAR == 0 and param.OV10_GEAR_LEVER == 1, "maniglia su a terra: il carrello resta giu'")
world.wow = 0 run_for(1, e) dll() check(param.OV10_GEAR_LEVER == 0 and param.OV10_SW_GEAR == 0, "maniglia su a terra: rientra quando le ruote si staccano")
e.env.SetCommand(68, 1) param.OV10_GEAR_LEVER = 1 run_for(1, e) check(#calls == 0 and param.OV10_SW_GEAR == 1, "tasto del carrello in accordo: " .. table.concat(calls, ","))
e.env.SetCommand(Keys.CondNormal, 1) check(near(param.OV10_SW_COND_L, 2/3) and near(param.OV10_SW_COND_R, 2/3), "tasto delle leve di condizione")
param.OV10_FM_SYS, param.OV10_WOW = 1, 1
-- leva mossa da un pulsante del joystick: il comando arriva, la leva 3D no
arg[252] = 1 e.env.SetCommand(3252, 0) e.env.SetCommand(3252, 1) arg[252] = 0 run_for(1, e)
check(arg[252] == 1, "leva riallineata")

-- porte: maniglie e tasto. La DLL (ov10_exterior.h) muove le porte, qui le leve
reset()
param.OV10_FM_SYS, param.OV10_WOW = 1, 1
local p = all("GROUND_HOT").SYS
local HN = { "FL", "FR", "RL", "RR" }
local function doors() local t = "" for _, k in ipairs(HN) do t = t .. param["OV10_SW_LOCK_" .. k] end return t end
run_for(1.2, p)                                                -- systems.lua guarda le porte solo dopo 1 s dalla nascita
p.env.SetCommand(3347, 1) run_for(0.2, p) check(doors() == "1000", "maniglia sinistra davanti: " .. doors())
p.env.SetCommand(Keys.Canopy, 1) check(doors() == "0000", "tasto: chiude quella aperta") p.env.SetCommand(Keys.Canopy, 1) run_for(0.2, p) check(doors() == "1111" and arg[350] == 1, "tasto: apre le quattro")
p.env.SetCommand(Keys.Canopy, 1) param.OV10_WOW, world.ias = 0, 80 p.env.SetCommand(3348, 1) run_for(0.5, p) check(doors() == "0000" and arg[348] == 0, "in volo la maniglia torna chiusa")
p.env.SetCommand(Keys.Canopy, 1) run_for(0.2, p) check(doors() == "0000", "tasto in volo: niente")
param.OV10_WOW, world.ias = 1, 0 p.env.SetCommand(3349, 1) run_for(0.2, p) param.OV10_DOOR_RL = 0.9 param.OV10_WOW, world.ias = 0, 120 p.env.SetCommand(3349, 0) run_for(0.5, p) check(doors() == "0010", "porta aperta a 120 kt: non si chiude")
world.ias = 85 p.env.SetCommand(3349, 0) run_for(0.5, p) check(doors() == "0000", "sotto 90 KIAS si'")
param.OV10_DOOR_RL, world.ias = 0, 130 p.env.SetCommand(3349, 1) p.env.SetCommand(3349, 0) run_for(0.5, p) check(doors() == "0000", "in volo, aperta e chiusa nello stesso passo: " .. doors()) world.ias = nil
param.OV10_WOW, param.OV10_DOOR_GROUND, world.ias = 0, 1, 0 p.env.SetCommand(Keys.Canopy, 1) run_for(0.5, p) check(doors() == "1111", "di pancia, senza peso sulle ruote: " .. doors()) param.OV10_DOOR_GROUND, world.ias = 0, nil

-- armamento
reset()
param.OV10_FM_SYS, param.OV10_WOW = 1, 0
local w = all("AIR_HOT").WPN
calls = {}      -- via le righe di partenza degli altri dispositivi
local function bomb(n) return { CLSID = "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}", count = n, weapon = { level1 = 4, level2 = 5 } } end
local function pod(id, n) return { CLSID = id, count = n, weapon = { level1 = 4, level2 = 7 } } end
local LAU68, LAU10, TANK = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", "{OV10_TANK_150GAL}"
local function K(n) w.env.SetCommand(Keys[n], 1) end
local function C(id, v) w.env.SetCommand(device_commands[id], v) end
world.stores = { bomb(1), pod(LAU68, 7), { CLSID = TANK, count = 1, weapon = { level1 = 1, level2 = 3 } }, pod(LAU10, 4), bomb(1) }
run_for(1.1, w)
check(param.OV10_TANK_C == 1 and param.OV10_TANK_L == 0, "serbatoio centrale")
C("BOMB_ARM", 1) C("STA_1", -1) C("STA_5", -1) C("STA_2", 1) C("STA_4", 1) K("MasterArm")
K("PickleOn") run_for(0.5, w) K("PickleOff") check(#calls == 0, "sgancio senza barra ARMAMENT: " .. table.concat(calls, ","))
param.OV10_BUS_ARM = 1
K("PickleOn") run_for(2, w) K("PickleOff")
check(count_calls("launch 2") == 7 and count_calls("launch 1") == 1 and count_calls("launch 5") == 1 and count_calls("launch 4") == 4, "sgancio: " .. table.concat(calls, ","))
print("ARMAMENTO", table.concat(calls, ", "))
calls = {} C("STA_2", 0) C("STA_1", 0) C("STA_5", 0) C("STA_4", 0) C("STA_3", -1)
K("PickleOn") run_for(0.3, w) K("PickleOff") run_for(1.1, w) check(count_calls("jett 3") == 1 and param.OV10_TANK_C == 0, "serbatoio su DROP")
world.stores[1], world.stores[6] = bomb(1), bomb(1) calls = {}
C("STA_1", -1) C("BOMB_ARM", 0) K("PickleOn") run_for(0.3, w) K("PickleOff") check(count_calls("launch") == 0 and count_calls("jett 1") == 1, "BOMB ARM SAFE: cade inerte") world.stores[1] = bomb(1)
local function rockets(id, n, hold, after) world.stores[2] = pod(id, n) calls = {} C("STA_1", 0) C("STA_2", 1) K("PickleOn") run_for(hold, w) K("PickleOff") run_for(after, w) return count_calls("launch 2") end
check(rockets(LAU68, 7, 0.06, 0.4) == 7, "RIPPLE: un impulso svuota il LAU-68") check(rockets(LAU10, 4, 0.05, 0.6) == 1, "LAU-10, impulso corto") check(rockets(LAU10, 4, 0.6, 0.1) == 4, "LAU-10, impulso lungo")
K("RocketMode") check(rockets(LAU68, 7, 0.5, 0.2) == 7, "RocketMode in volo non cambia") param.OV10_WOW = 1 K("RocketMode") param.OV10_WOW = 0 check(rockets(LAU68, 7, 0.5, 0.2) == 1, "SINGLE: un razzo per pressione") param.OV10_WOW = 1 K("RocketMode") param.OV10_WOW = 0
world.props = { RocketsSingle = true } w.env.post_initialize() check(rockets(LAU68, 7, 0.5, 0.2) == 1, "casella RocketsSingle: un razzo per pressione") world.props = nil w.env.post_initialize() check(rockets(LAU68, 7, 0.06, 0.4) == 7, "senza casella: RIPPLE")
world.stores[2] = pod(LAU68, 0) calls = {} C("STA_2", -1) K("PickleOn") run_for(0.3, w) K("PickleOff") check(count_calls("jett 2") == 1, "lanciatore vuoto su DROP") C("STA_2", 0) world.stores[2] = nil C("STA_1", -1)
calls = {} param.OV10_WOW, param.OV10_BUS_BAT = 1, 1 K("JettisonStores") run_for(0.5, w) check(count_calls("jett") == 0, "EMER REL a terra")
param.OV10_WOW = 0 K("JettisonStores") run_for(0.5, w) check(count_calls("jett 6") == 1 and count_calls("jett 1") == 1 and param.OV10_SW_EMER_REL == 0, "EMER REL in volo")
-- armi storiche: SUU-11, Zuni al fosforo, CBU-55, AIM-9
C("STA_1", 0) C("STA_2", 0) C("STA_3", 0) C("STA_4", 0) C("STA_5", 0)
local function mis(id) return { CLSID = id, count = 1, weapon = { level1 = 4, level2 = 4 } } end
world.stores = { { CLSID = "{OV10_SUU11}", count = 1500, weapon = { level1 = 4, level2 = 6 } }, pod("{OV10_LAU10_WP}", 4), { CLSID = "{OV10_CBU55}", count = 1, weapon = { level1 = 4, level2 = 5 } }, nil, nil, mis("{OV10_AIM9L}"), mis("{AIM-9M-ON-ADAPTER}") }
calls = {} C("STA_1", 1) K("PickleOn") run_for(1.0, w) K("PickleOff") local n11 = count_calls("launch 1") run_for(0.5, w)
check(param.OV10_SND_GUNS == 0, "SUU-11 ferma: niente vibrazione") K("PickleOn") run_for(0.1, w) check(param.OV10_SND_GUNS == 1.8, "SUU-11: vibrazione") K("PickleOff") run_for(0.1, w) n11 = count_calls("launch 1")
check(n11 >= 48 and count_calls("launch 1") <= n11 + 1, "SUU-11: spara solo col pulsante premuto " .. n11) C("STA_1", 0)
-- GPU-2/A: a pulsante tenuto, indice 20 l'uno, si sgancia solo con la maniglia
local historic = world.stores world.stores = {} for _, st in ipairs({ 2, 4 }) do world.stores[st] = { CLSID = "{OV10_GPU2A}", count = 300, weapon = { level1 = 4, level2 = 6 } } end run_for(1.1, w)
check(param.OV10_STORES_DI == 40 + 15 * param.OV10_WING_PYLONS and near(param.OV10_STORES_DI_Y, 0), "GPU-2/A: resistenza " .. param.OV10_STORES_DI)
calls = {} C("STA_2", 1) K("PickleOn") run_for(0.5, w) check(param.OV10_SND_GUNS == 4.3 and count_calls("launch 4") == 0, "GPU-2/A: uno solo") C("STA_4", 1) K("PickleOff") run_for(0.1, w) local g2 = count_calls("launch 2") run_for(0.5, w)
check(g2 >= 23 and count_calls("launch 2") <= g2 + 1 and param.OV10_SND_GUNS == 0, "GPU-2/A: spara solo col pulsante premuto " .. g2) K("PickleOn") run_for(0.1, w) check(param.OV10_SND_GUNS == 8.6 and count_calls("launch 4") >= 4, "GPU-2/A: tutti e due") K("PickleOff") run_for(0.1, w)
world.stores[2].count = 0 calls = {} K("PickleOn") run_for(0.2, w) K("PickleOff") check(count_calls("launch 2") == 0 and param.OV10_SND_GUNS == 4.3, "GPU-2/A: colpi finiti") run_for(1.1, w) check(param.OV10_STORES_DI == 40 + 15 * param.OV10_WING_PYLONS, "GPU-2/A vuoto resta appeso")
C("BOMB_ARM", 1) calls = {} K("PickleOn") run_for(0.2, w) check(count_calls("launch") == 0 and param.OV10_SND_GUNS == 0, "GPU-2/A in sicura con BOMB ARM su NOSE & TAIL") C("BOMB_ARM", -1) K("PickleOff") K("PickleOn") run_for(0.2, w) check(count_calls("launch 4") > 0, "GPU-2/A: con TAIL spara") C("BOMB_ARM", 1) run_for(0.1, w) check(param.OV10_SND_GUNS == 0, "GPU-2/A: la sicura ferma il fuoco") K("PickleOff") run_for(0.1, w) C("BOMB_ARM", 0)
calls = {} C("STA_2", -1) C("STA_4", -1) K("PickleOn") run_for(0.3, w) K("PickleOff") param.OV10_BUS_BAT = 1 K("JettisonStores") run_for(0.5, w) check(count_calls("jett 2") + count_calls("jett 4") + count_calls("launch") == 0, "GPU-2/A: niente DROP ne' EMER REL " .. table.concat(calls, ","):sub(1, 90))
K("EmerJettHandle") run_for(0.1, w) check(count_calls("jett 2") == 1 and count_calls("jett 4") == 1, "GPU-2/A: parte con la maniglia") K("EmerJettHandle") C("STA_2", 0) C("STA_4", 0) param.OV10_BUS_BAT = 0 world.stores = historic run_for(1.1, w)
calls = {} C("STA_2", 1) K("PickleOn") run_for(0.05, w) K("PickleOff") run_for(0.6, w) check(count_calls("launch 2") == 1, "Zuni WP: impulso corto, un razzo") C("STA_2", 0)
calls = {} C("BOMB_ARM", 1) C("STA_3", -1) K("PickleOn") run_for(0.3, w) K("PickleOff") check(count_calls("launch 3") == 1, "CBU-55 su DROP") C("STA_3", 0)
check(param.OV10_AIM9_TONE == 0, "AIM-9 muto con le ali su SAFE") calls = {} C("STA_LW", 1) C("STA_RW", 1) run_for(0.1, w)
check(param.OV10_AIM9_TONE == 1 and count_calls("select 6") == 1, "AIM-9 in ricerca, prima il sinistro") param.WS_IR_MISSILE_LOCK = 1 run_for(0.1, w) check(param.OV10_AIM9_TONE == 2, "AIM-9 agganciato")
local nr = param.OV10_SND_ROCKETS K("PickleOn") run_for(0.3, w) K("PickleOff") check(nr > 20 and param.OV10_SND_ROCKETS == nr + 1, "conta dei lanci " .. nr) check(count_calls("launch 6") == 1 and count_calls("launch 7") == 0 and count_calls("select 7") == 1, "un AIM-9 a pressione")
param.WS_IR_MISSILE_LOCK = 0 run_for(1.1, w) check(param.OV10_WING_PYLONS == 1, "il lanciatore resta appeso") calls = {} C("STA_LW", 0) C("STA_RW", -1) K("PickleOn") run_for(0.3, w) K("PickleOff")
param.OV10_BUS_BAT = 1 K("JettisonStores") run_for(0.5, w) check(count_calls("jett 7") == 0 and count_calls("launch 7") == 0 and count_calls("jett 1") == 1, "gli AIM-9 non si sganciano") C("STA_RW", 0)
world.stores = { bomb(1), bomb(1), bomb(1), bomb(1), bomb(1), bomb(1), bomb(1) } calls = {} param.OV10_WOW, param.OV10_BUS_BAT = 1, 0
local STA = { "STA_1", "STA_2", "STA_3", "STA_4", "STA_5", "STA_LW", "STA_RW" }
local function seq() return table.concat(calls, ",") end
local function seven(...) world.stores = { ... } for st = 1, 7 do world.stores[st] = world.stores[st] or bomb(1) end calls = {} end
local function pull(t) K("EmerJettHandle") run_for(t or 0.5, w) K("EmerJettHandle") end
-- maniglia: armate e una alla volta solo con la barra ARMAMENT viva e BOMB ARM fuori da SAFE [TACMAN 1-5; NATOPS 8-1], se no inerti e tutte insieme
pull(0.04) check(#calls == 1, "maniglia, bombe armate: una alla volta: " .. seq()) run_for(0.5, w)
check(seq() == "launch 1,launch 5,launch 2,launch 4" and world.stores[3].count == 1 and world.stores[6].count == 1, "EMER ST JETT armata: " .. seq())
seven() C("BOMB_ARM", 0) pull(0) check(seq() == "jett 1,jett 5,jett 2,jett 4" and world.stores[3] and world.stores[6] and world.stores[7], "EMER ST JETT con BOMB ARM su SAFE, inerti: " .. seq())
-- TAIL alimenta solo il solenoide di coda [TACMAN 1-1]: Mk 81 e 82 (spoletta nel naso) inerti, CBU-55 armata [4-35]; vale in emergenza e col pulsante armi
local function mista() seven({ CLSID = "{90321C8E-7ED1-47D4-A160-E074D5ABD902}", count = 1, weapon = { level1 = 4, level2 = 5 } }, nil, nil, nil, { CLSID = "{OV10_CBU55}", count = 1, weapon = { level1 = 4, level2 = 5 } }) end
C("BOMB_ARM", -1) mista() pull() check(seq() == "jett 1,jett 2,jett 4,launch 5", "maniglia con BOMB ARM su TAIL: solo la CBU-55 armata: " .. seq())
for _, s in ipairs({ "STA_1", "STA_2", "STA_5" }) do C(s, -1) end mista() K("PickleOn") run_for(0.5, w) K("PickleOff")
check(seq() == "jett 1,launch 5,jett 2", "DROP con BOMB ARM su TAIL: solo la CBU-55 armata: " .. seq()) for _, s in ipairs({ "STA_1", "STA_2", "STA_5" }) do C(s, 0) end C("BOMB_ARM", 1)
param.OV10_BUS_ARM, param.OV10_BUS_MAIN = 0, 0 seven() pull(0) check(seq() == "jett 1,jett 5,jett 2,jett 4", "maniglia a impianto spento: inerti: " .. seq())
param.OV10_BUS_ARM = 1 seven() pull(0.04) param.OV10_BUS_ARM = 0 run_for(0.5, w) check(seq() == "launch 1,jett 5,jett 2,jett 4", "barra caduta a meta': le altre inerti, nessuna resta appesa: " .. seq()) param.OV10_BUS_ARM = 1
param.OV10_DMG_GUN_L = 1 seven() pull() check(count_calls("jett 1") == 1 and count_calls("jett 2") == 1 and count_calls("launch 4") == 1 and count_calls("launch 5") == 1, "sponsone tranciato: solo le sue inerti: " .. seq()) param.OV10_DMG_GUN_L = 0
-- pulsante: serbatoio e lanciatore interi e subito, bombe armate dopo, AIM-9 a bordo
param.OV10_WOW, param.OV10_BUS_BAT = 0, 1 seven(bomb(1), pod(LAU68, 7), { CLSID = TANK, count = 1, weapon = { level1 = 1, level2 = 3 } }, pod(LAU10, 4), { CLSID = "{OV10_CBU55}", count = 1, weapon = { level1 = 4, level2 = 5 } }, mis("{OV10_AIM9M}"), mis("{OV10_AIM9M}"))
K("JettisonStores") run_for(0.5, w) check(seq() == "msg Station L WING: the AIM-9 cannot be jettisoned,msg Station R WING: the AIM-9 cannot be jettisoned,jett 2,jett 4,jett 3,launch 1,launch 5" and world.stores[6] and world.stores[7], "EMER REL misto: " .. seq())
-- ordine di sgancio col pulsante armi [NATOPS 1-65, 1-66]; con una CBU-55 sulla 2 o sulla 4 la centrale va prima
for _, s in ipairs(STA) do C(s, -1) end
local function drop() K("PickleOn") run_for(0.6, w) K("PickleOff") return seq() end
seven() check(drop() == "launch 6,launch 7,launch 1,launch 5,launch 2,launch 4,launch 3", "ordine di sgancio: " .. seq())
local cbu = { CLSID = "{OV10_CBU55}", count = 1, weapon = { level1 = 4, level2 = 5 } }
seven(nil, nil, nil, cbu) check(drop() == "launch 6,launch 7,launch 1,launch 5,launch 3,launch 2,launch 4", "ordine di sgancio con una CBU-55 sulla 4: " .. seq())
for _, s in ipairs(STA) do C(s, 0) end
-- AIM-9M col suo attacco: resistenza, tono, lancio, niente sgancio
do local di = param.OV10_STORES_DI local was = world.stores world.stores = { [8] = { CLSID = "{OV10_DOOR_OFF}", count = 0 } } run_for(1.1, w) check(param.OV10_STA_DOOR == 1 and param.OV10_STORES_DI == 15 * param.OV10_WING_PYLONS, "portellone dal riarmo: " .. param.OV10_STA_DOOR .. ", resistenza " .. param.OV10_STORES_DI)
   calls = {} K("JettisonStores") C("EMER_JETT", 1) run_for(1, w) check(count_calls("jett 8") == 0 and count_calls("launch 8") == 0, "portellone: non si sgancia") C("EMER_JETT", 0) world.stores = {} run_for(1.1, w) check(param.OV10_STA_DOOR == 0, "portellone rimontato dal riarmo") world.stores = was run_for(1.1, w) end
world.stores = { [6] = mis("{OV10_AIM9M}"), [7] = mis("{OV10_AIM9M}") } run_for(1.1, w) check(param.OV10_STORES_DI == 47, "AIM-9M: resistenza " .. param.OV10_STORES_DI)
calls = {} C("STA_RW", 1) run_for(0.1, w) check(param.OV10_AIM9_TONE == 1 and count_calls("select 7") == 1, "AIM-9M in ricerca") K("PickleOn") run_for(0.3, w) K("PickleOff") check(count_calls("launch 7") == 1, "AIM-9M: parte")
C("STA_RW", 0) C("STA_LW", -1) K("PickleOn") run_for(0.3, w) K("PickleOff") K("JettisonStores") run_for(0.5, w) check(world.stores[6] and world.stores[6].count == 1 and count_calls("jett 6") == 0, "AIM-9M: non si sgancia: " .. seq()) run_for(1.1, w) check(param.OV10_STORES_DI == 37, "AIM-9M: lanciatore vuoto " .. param.OV10_STORES_DI)
C("STA_LW", 0) world.stores = {} param.OV10_WOW, param.OV10_BUS_BAT, param.OV10_BUS_MAIN = 1, 0, nil
calls = {} K("TriggerOn") run_for(0.2, w) check(#calls == 0, "cannoni SAFE") K("GunsReady") run_for(0.2, w) check(count_calls("dispatch 84") == 1 and param.OV10_SND_GUNS == 1, "cannoni READY")
run_for(54, w) check(param.OV10_SND_GUNS == 1, "vibrazione per 54 s di fuoco") run_for(1, w) check(param.OV10_SND_GUNS == 0, "colpi finiti") K("TriggerOff") run_for(0.1, w) K("TriggerOn") run_for(0.1, w) check(param.OV10_SND_GUNS == 1, "a terra si riarma") calls = {}
param.OV10_BUS_ARM = 0 run_for(0.2, w) check(count_calls("dispatch 85") == 1, "cannoni senza barra") check(param.OV10_SND_GUNS == 0, "e niente vibrazione") K("TriggerOff")

-- contromisure
reset()
param.OV10_FM_SYS, param.OV10_WOW, param.OV10_BUS_PRI = 1, 0, 1
local c = all("AIR_HOT").CM
c.env.SetCommand(Keys.DispenseChaff, 1) run_for(1, c) c.env.SetCommand(Keys.DispenseChaff, 1) run_for(1, c)
check(world.chaff == 28 and count_calls("chaff 0") == 1 and count_calls("chaff 1") == 1, "chaff singolo alternato")
c.env.SetCommand(3362, 2/7) c.env.SetCommand(3364, 1) run_for(1, c) c.env.SetCommand(3364, 0) check(world.flare == 28, "flare M")
c.env.SetCommand(3361, 2/3) c.env.SetCommand(3365, -1) c.env.SetCommand(3365, 0) run_for(10, c) check(world.chaff == 20, "chaff P: " .. world.chaff)
check(near(param.OV10_CM_D1, 0.2) and near(param.OV10_CM_D2, 0) and near(param.OV10_CM_D4, 0.8), "contatori")
param.OV10_WOW = 1 c.env.SetCommand(3360, 1) run_for(1, c) check(world.flare == 28, "FLARE SALVO a terra")
param.OV10_WOW = 0 run_for(4, c) check(world.flare == 0, "FLARE SALVO in volo")
c.env.SetCommand(3360, -1) c.env.SetCommand(3365, -1) run_for(1, c) check(world.chaff == 20, "spento")
print("CONTROMISURE chaff", world.chaff, "flare", world.flare)

-- TACAN: Batumi, canale 16
reset()
param.OV10_FM_SYS, param.OV10_BUS_MAIN, param.OV10_BUS_MON, param.OV10_BUS_ACM, param.OV10_BUS_ACP = 1, 1, 1, 1, 1
world.x, world.y, world.z = -355664.4 + 1852 * 20, 1500, 617386.8       -- 20 miglia a nord
param.OV10_HSI = 0.25                                                   -- prua est
local n = all("GROUND_HOT").NAV
local function N(id, v) n.env.SetCommand(device_commands[id], v) end
N("TCN_TENS", 1/12) N("TCN_UNITS", 0.6) run_for(5, n)
check(math.abs(param.OV10_BDHI_2 - 0.25) < 0.005, "TACAN lancetta " .. param.OV10_BDHI_2)
-- campo magnetico per la DLL, dai sensori; il rilevamento letto sulla rosa e' magnetico: con 6 gradi E, 180 della griglia = 174 [7-10]
check(param.OV10_MAG_OK == 1 and math.abs(param.OV10_MAG_VAR) < 1e-6 and param.OV10_MAG_LAT == 45 and math.abs(param.OV10_MAG_DIP - 63.43) < 0.01, "campo magnetico, dipolo a 45 N: " .. tostring(param.OV10_MAG_DIP))
for _, h in ipairs({ 1.5, 4.5, 0.02 }) do
	world.magvar, world.hdg, param.OV10_HSI = 6, h, (h / (2 * math.pi) - 6 / 360) % 1 run_for(1.1, n)
	check(math.abs(param.OV10_MAG_VAR - 6) < 1e-6 and math.abs((param.OV10_BDHI_2 + param.OV10_HSI) % 1 * 360 - 174) < 0.5, "declinazione 6 E, prua " .. h .. ": " .. param.OV10_MAG_VAR .. ", rilevamento " .. (param.OV10_BDHI_2 + param.OV10_HSI) % 1 * 360)
end
world.magvar_module = { get_mag_incl = function(lat, lon) return math.rad(lat + 17) end, get_mag_decl = function() return math.rad(6) end }
local nm = all("AIR_HOT").NAV run_for(1.1, nm) check(math.abs(param.OV10_MAG_DIP - 62) < 1e-6 and count_calls("log OV%-10 bussola: griglia %- magnetica 6.00 gradi, magvar 6.00, inclinazione 62.0 da magvar") == 1, "inclinazione da magvar " .. param.OV10_MAG_DIP)
world.magvar, world.magvar_module, world.hdg, param.OV10_HSI = 0, nil, 0, 0.25 run_for(1.1, n)
check(param.OV10_BDHI_FLAG == 1 and near(param.OV10_DME_1, 0) and near(param.OV10_DME_2, 0.2), "TACAN distanza " .. param.OV10_DME_2 .. " " .. param.OV10_DME_3)
print("TACAN canale 16", string.format("lancetta %.3f, distanza %.0f%.0f%.1f", param.OV10_BDHI_2, param.OV10_DME_1 * 10, param.OV10_DME_2 * 10, param.OV10_DME_3 * 10))
N("TCN_FUNC", 1/3) run_for(5, n) check(param.OV10_BDHI_FLAG == 0, "REC: niente distanza")
N("TCN_FUNC", 2/3) run_for(5, n) world.y = 0 run_for(4, n) local p1 = param.OV10_BDHI_2 check(param.OV10_BDHI_FLAG == 1, "memoria") run_for(12, n) check(param.OV10_BDHI_FLAG == 0 and param.OV10_BDHI_2 ~= p1, "perdita del segnale")
world.y = 1500 run_for(5, n) param.OV10_BUS_ACM = 0 run_for(1, n) check(param.OV10_BDHI_FLAG == 0, "senza c.a. MONITOR")
param.OV10_SW_TACAN_PWR = 0 run_for(5, n) check(param.OV10_BDHI_FLAG == 1, "TACAN PWR ALT")
-- navi della missione: una ferma sul 45X, una in moto sul 74X con rotta ad anello, una cisterna e un modo Y che non si devono sentire (mission_beacons.lua)
do
	local wx, wy, wz, when = world.x, world.y, world.z, world.time
	world.time = 36000 param.OV10_BUS_ACM = 1
	local function beacon(ch, call, uid, mode) return { id = "ComboTask", params = { tasks = { { id = "WrappedAction", enabled = true, params = { action = { id = "ActivateBeacon", params = { channel = ch, callsign = call, unitId = uid, modeChannel = mode or "X" } } } } } } } end
	local loop = { id = "ComboTask", params = { tasks = { { id = "WrappedAction", enabled = true, params = { action = { id = "SwitchWaypoint", params = { fromWaypointIndex = 3, goToWaypointIndex = 1 } } } } } } }
	local function ship(uid, x, y, points) return { start_time = 0, route = { points = points }, units = { { unitId = uid, name = "N" .. uid, x = x, y = y } } } end
	mission_table = { start_time = 36000, coalition = { blue = { country = { {
		ship = { group = { ship(1, wx, wz + 1852 * 10, { { x = wx, y = wz + 1852 * 10, speed = 0, task = beacon(45, "TAR", 1) } }),
			ship(2, wx + 18520, wz, { { x = wx + 18520, y = wz, speed = 10, task = beacon(74, "STN", 2) }, { x = wx + 18520, y = wz + 10000, speed = 10 }, { x = wx + 18520, y = wz + 1e-3, speed = 10, task = loop } }),
			ship(3, wx, wz, { { x = wx, y = wz, speed = 0, task = beacon(46, "YYY", 3, "Y") } }) } },
		plane = { group = { ship(4, wx, wz, { { x = wx, y = wz, speed = 0, task = beacon(47, "TKR", 4) } }) } } } } } } }
	local fenv, tab = getfenv, mission_table                    -- l'ambiente del pezzo di missione e' vuoto, come lo prepara mission_beacons.lua
	load_mission_file = function(name) return name == "mission" and function() fenv(1).mission = tab end end
	local env2 = all("AIR_HOT").NAV
	local function M(id, v) env2.env.SetCommand(device_commands[id], v) end
	local function brg() return (param.OV10_BDHI_2 + param.OV10_HSI) % 1 * 360 end
	local function nm() return param.OV10_DME_1 * 1000 + param.OV10_DME_2 * 100 + param.OV10_DME_3 * 10 end
	M("TCN_TENS", 4/12) M("TCN_UNITS", 0.5) run_for(5, env2)
	check(param.OV10_BDHI_FLAG == 1 and math.abs(brg() - 90) < 1 and math.abs(nm() - 10) < 0.2, "TACAN 45X, nave ferma a est: " .. brg() .. " " .. nm())
	M("TCN_TENS", 7/12) M("TCN_UNITS", 0.4) run_for(5, env2) check(math.abs(brg() - 0) < 1 or math.abs(brg() - 360) < 1, "74X alla partenza: nord " .. brg())
	world.time = 36000 + 1000 run_for(8, env2) check(math.abs(brg() - math.deg(math.atan2(10000, 18520))) < 1, "74X dopo 1000 s a 10 m/s: 10 km piu' a est " .. brg())
	world.time = 36000 + 3000 run_for(8, env2) check(math.abs(brg() - math.deg(math.atan2(10000, 18520))) < 1, "74X dopo 3000 s: secondo giro dell'anello " .. brg())
	M("TCN_TENS", 4/12) M("TCN_UNITS", 0.6) run_for(20, env2) check(param.OV10_BDHI_FLAG == 0, "modo Y: niente") M("TCN_UNITS", 0.7) run_for(20, env2) check(param.OV10_BDHI_FLAG == 0, "aereo: niente")
	load_mission_file, world.time = nil, when
	print("TACAN navi della missione: fatto")
	reset() param.OV10_FM_SYS, param.OV10_BUS_MAIN, param.OV10_BUS_MON, param.OV10_BUS_ACM, param.OV10_BUS_ACP, param.OV10_HSI = 1, 1, 1, 1, 1, 0.25
	world.x, world.y, world.z = wx, wy, wz
	n = all("GROUND_HOT").NAV N("TCN_TENS", 1/12) N("TCN_UNITS", 0.6) N("TCN_FUNC", 2/3) run_for(5, n)
end
-- nominativo in Morse: si rilegge dai passi, in unita' di 3 (un punto)
local function listen(t)
	local text, was, len = "", 0, 0
	for _ = 1, t / 0.05 do
		run_for(0.05, n)
		local x = param.OV10_TCN_ID > 0 and 1 or 0
		if x ~= was then
			if was == 1 then text = text .. (len > 6 and "-" or ".") elseif text ~= "" and len > 6 then text = text .. " " end
			was, len = x, 0
		end
		len = len + 1
	end
	return text
end
N("TCN_FUNC", 0) run_for(1, n) N("TCN_FUNC", 1/3) local id = listen(20)
check(id == "-... - --", "nominativo di Batumi BTM: " .. id)
print("TACAN nominativo", id, "volume", param.OV10_SW_TCN_VOL)
check(listen(9) == "", "fra un nominativo e l'altro silenzio") check(listen(10) ~= "", "si ripete ogni 30 s")
N("TCN_VOL", 0) check(listen(35) == "", "VOL a zero") N("TCN_VOL", 0.5)
N("TCN_FUNC", 1) check(listen(35) == "", "A/A: niente nominativo") N("TCN_FUNC", 2/3)
check(near(param.OV10_BARO_D1, 0.2) and near(param.OV10_BARO_D2, 0.9) and near(param.OV10_BARO_D3, 0.9) and math.abs(param.OV10_BARO_D4 - 0.2) < 1e-6, "tamburi 29.92")
for _ = 1, 8 do N("BARO", 0.05) end check(math.abs(param.OV10_BARO - 30.00) < 1e-6 and near(param.OV10_BARO_D1, 0.3), "30.00: " .. param.OV10_BARO_D1)
check(near(param.OV10_UHF_D1, 0.3) and near(param.OV10_UHF_D2, 0) and near(param.OV10_UHF_D3, 0.5), "UHF 305")
check(math.abs(param.OV10_CLK_M * 60 - (world.time / 60) % 60) < 0.01, "orologio")

-- sedile: comandi d'occhio 484 su, 485 giu', 490 fermo, solo con la barra PRIMARIA
reset()
param.OV10_FM_SYS, param.OV10_BUS_PRI = 1, 1
local s = all("GROUND_HOT").SYS
local function last() for i = #calls, 1, -1 do if calls[i]:find("^dispatch") then return calls[i] end end end      -- in mezzo ci sono le righe di registro
s.env.SetCommand(device_commands.SEAT_ADJ, 1) run_for(1, s) s.env.SetCommand(device_commands.SEAT_ADJ, 0) run_for(0.2, s)
check(count_calls("dispatch 484") == 20 and count_calls("dispatch 485") == 0 and last() == "dispatch 490", "sedile su: " .. count_calls("dispatch 484"))
local stops = count_calls("dispatch 490") run_for(2, s) check(count_calls("dispatch 490") == stops, "sedile fermo: nessun comando")
s.env.SetCommand(device_commands.SEAT_ADJ, -1) run_for(1, s) check(count_calls("dispatch 485") == 20, "sedile giu'")
param.OV10_BUS_PRI = 0 run_for(1, s) check(count_calls("dispatch 485") == 20 and last() == "dispatch 490", "sedile senza corrente")
local before = #calls s.env.SetCommand(Keys.SeatDefault, 1) check(calls[#calls] == "dispatch 491" and #calls == before + 1, "sedile alla posizione di partenza, anche senza corrente")
print("SEDILE", "sale e scende finche' si tiene, fermo senza barra PRIMARIA")

-- FLIR
reset()
param.OV10_FM_SYS, param.OV10_BUS_MON, param.OV10_GEAR_POS = 1, 1, 0
world.wow = 0
local f = all("GROUND_COLD").FLIR
local function F(id, v) f.env.SetCommand(device_commands[id], v) end
local function lit() local t = {} for _, n in ipairs({ "NOTRDY", "COOL", "RCVR", "OTEMP", "SERVO", "PSFAIL", "BIT", "SYSGO", "LRDF", "DES", "LOWP", "CODEF", "RNGF", "TST", "TOFF", "TON", "TGO", "STAT", "STAT_P" }) do if param["OV10_L_" .. n] > 0 then t[#t + 1] = n end end return table.concat(t, " ") end
local function lamps(want, what) check(lit() == want, what .. ": accese [" .. lit() .. "], attese [" .. want .. "]") end
run_for(1, f) check(param.OV10_FLIR_VIDEO == 0 and param.OV10_FLIR_NOTREADY == 0, "FLIR spento") lamps("", "spento")
param.OV10_BUS_PRI, param.OV10_LT_DIM, param.OV10_SW_R_LTS_TEST = 1, 0.25, 1 run_for(0.1, f)
lamps("NOTRDY COOL RCVR OTEMP SERVO PSFAIL BIT SYSGO LRDF DES LOWP CODEF RNGF TST TOFF TON TGO", "prova luci a impianto spento") check(param.OV10_L_COOL == 0.25, "spie attenuate")
param.OV10_BUS_PRI = 0 run_for(0.1, f) lamps("", "prova luci senza barra primaria") param.OV10_LT_DIM, param.OV10_SW_R_LTS_TEST = 1, 0
F("FLIR_CMD", 0) run_for(110, f) check(param.OV10_FLIR_WAIT_M == 6 and math.abs(param.OV10_FLIR_WAIT_S - 10) < 1.1 and param.OV10_FLIR_TAG == 6, "a 110 s mancano 6:10: " .. param.OV10_FLIR_WAIT_M .. ":" .. param.OV10_FLIR_WAIT_S)
check(param.OV10_FLIR_NOTREADY == 0 and param.OV10_FLIR_COOLING == 1 and param.OV10_FLIR_PLT == 1, "WIDE da solo accende") lamps("COOL TST TOFF STAT_P", "a 110 s") check(param.OV10_FLIR_VIDEO == 1 and param.OV10_FLIR_BRT == 0, "a 110 s scale senza immagine")
local function press(id) F(id, 1) run_for(0.2, f) F(id, 0) run_for(0.2, f) end
F("FLIR_MODE", 0.2) F("FLIR_CMD", -1) press("FLIR_BIT") lamps("COOL TST TOFF", "BIT a COOLING accesa") F("FLIR_CMD", 0) F("FLIR_MODE", 0)
run_for(380, f) check(param.OV10_FLIR_VIDEO == 1 and math.abs(param.OV10_FLIR_BRT - 0.76 * 0.82) < 1e-6 and math.abs(param.OV10_FLIR_AZ) < 0.1 and param.OV10_FLIR_VIDEO_OBS == 0, "video al pilota")
F("FLIR_CMD", -1) run_for(0.2, f) check(param.OV10_FLIR_VIDEO == 0 and math.abs(param.OV10_FLIR_AZ) < 0.1, "OPERATOR con MODE OFF: spento, torretta avanti") lamps("", "OPERATOR con MODE OFF")
-- prova BIT: non parte a COOLING accesa ne' col pilota al comando; SYS GO entro un minuto, si spegne premendolo [8-9, 8-16]
F("FLIR_MODE", 0.2) run_for(1, f) lamps("TST TOFF", "STBY pronto")
F("FLIR_CMD", 0) press("FLIR_BIT") lamps("TST TOFF STAT_P", "BIT col pilota al comando") F("FLIR_CMD", -1)
press("FLIR_BIT") lamps("BIT TST TOFF", "BIT in corso") run_for(60, f) lamps("SYSGO TST TOFF", "BIT riuscito") press("FLIR_SYSGO") lamps("TST TOFF", "SYS GO premuto")
press("FLIR_BIT") param.OV10_DMG_FLIR = 1 run_for(60, f) lamps("NOTRDY RCVR LRDF DES TST TOFF", "torretta guasta durante il BIT") param.OV10_DMG_FLIR = 0
F("VIDEO_PWR", 1)
F("FLIR_MODE", 0.8) F("FLIR_POS_AZ", 0.75) F("FLIR_POS_EL", 0.25) run_for(5, f)
check(math.abs(param.OV10_FLIR_AZ - 100) < 0.1 and math.abs(param.OV10_FLIR_EL + 9.75) < 0.1, "POS " .. param.OV10_FLIR_AZ .. " " .. param.OV10_FLIR_EL)
f.env.SetCommand(Keys.FlirSlewRight, 1) run_for(1, f) f.env.SetCommand(Keys.FlirSlewRightOff, 1) run_for(0.1, f) check(math.abs(param.OV10_SW_FLIR_POS_AZ - 0.8) < 0.003, "manopola in pari " .. param.OV10_SW_FLIR_POS_AZ)
local function key(n, x) f.env.SetCommand(Keys[n], x or 1) end
local function rates(t) local a, e = param.OV10_FLIR_AZ, param.OV10_FLIR_EL run_for(t, f) return (param.OV10_FLIR_AZ - a) / t, (param.OV10_FLIR_EL - e) / t end
local function same(a, b, t) check(math.abs(a - b) < 0.2, t .. ": " .. a .. " invece di " .. b) end
F("FLIR_MODE", 0.4) F("FLIR_FOV", 1) run_for(0.1, f)                      -- MAN TRK, campo largo: 20 gradi/s a fondo
key("FlirSlewLeft") key("FlirSlewDown") local a, e = rates(1) same(a, -20, "sinistra") same(e, -20, "giu'")
key("FlirSlewLeftOff") a, e = rates(1) same(a, 0, "sinistra lasciata") same(e, -20, "giu' resta premuto")
key("FlirSlewUp") a, e = rates(1) same(e, 0, "opposti insieme") key("FlirSlewDownOff") a, e = rates(1) same(e, 20, "resta su") key("FlirSlewUpOff")
-- assi: dispositivo 2, impacchettati, fermi a 2.25 (axis_value in switches.lua)
key("FlirSlewAxisH", 2.25) key("FlirSlewAxisV", 2.25) a, e = rates(1) same(a, 0, "levetta ferma") same(e, 0, "levetta ferma")
key("FlirSlewLeft") a, e = rates(1) same(a, -20, "tasto con la levetta ferma") key("FlirSlewLeftOff") a, e = rates(1) same(a, 0, "tasto lasciato, levetta ferma") key("FlirSlewRight") rates(1) key("FlirSlewRightOff")
key("FlirSlewAxisH", 2.255) a, e = rates(1) same(a, 0, "zona morta") key("FlirSlewAxisH", 2.31562) a, e = rates(1) same(a, 10, "mezzo asse, meta' velocita'")
key("FlirSlewAxisV", 2.125) a, e = rates(0.5) same(e, 20, "leva avanti: su") key("FlirSlewRight") a, e = rates(0.5) same(a, 20, "asse e tasto non passano il massimo")
key("FlirSlewRightOff") key("FlirSlewAxisV", 2.25) key("FlirSlewAxisH", 2.25) a, e = rates(1) same(a, 0, "fermo") same(e, 0, "fermo")
key("FlirSlewLeft") key("FlirSlewStop") a, e = rates(1) same(a, 0, "FlirSlewStop ferma tutto")
-- scritte d'aiuto: modo in corso, comando al pilota, tasto diretto per CPTR TRK, tempo che manca
local function note(tag, obs, what) run_for(0.1, f) check(param.OV10_FLIR_TAG == tag and param.OV10_FLIR_TAG_OBS == obs, what .. ": " .. param.OV10_FLIR_TAG .. " " .. param.OV10_FLIR_TAG_OBS) end
note(2, 2, "MAN TRK") F("FLIR_CMD", 0) note(6, 6, "PILOT") key("FlirCptrTrk") note(3, 3, "CPTR TRK") check(param.OV10_SW_FLIR_CMD == -1 and near(param.OV10_SW_FLIR_MODE, 0.6), "tasto CPTR TRK")
F("VIDEO_PWR", 0) note(3, 0, "schermo dietro spento") F("VIDEO_PWR", 1) F("FLIR_MODE", 0.2) note(1, 1, "STBY") check(param.OV10_FLIR_VIDEO == 0 and param.OV10_FLIR_SYM > 0, "STBY si legge a schermo spento")
param.OV10_DMG_FLIR = 1 note(0, 0, "torretta guasta") param.OV10_DMG_FLIR = 0
param.OV10_DOOR_OFF = 1 note(7, 7, "portellone smontato") check(param.OV10_FLIR_MODE == 0 and param.OV10_FLIR_VIDEO == 0, "portellone smontato: FLIR spento") param.OV10_DOOR_OFF = 0 note(1, 1, "rimontato")
F("FLIR_MODE", 0) note(0, 0, "OFF") F("FLIR_MODE", 0.4) run_for(2, f)
check(param.OV10_FLIR_WAIT_M == 0 and param.OV10_FLIR_WAIT_S == 0 and param.OV10_FLIR_COOLING == 0, "sensore pronto: " .. param.OV10_FLIR_WAIT_M .. ":" .. param.OV10_FLIR_WAIT_S)
F("PLT_BRT", 0) run_for(0.1, f) check(math.abs(param.OV10_FLIR_BRT - 0.02 * 0.82) < 1e-6 and param.OV10_FLIR_SYM < 0.6, "BRT del pilota al minimo") F("PLT_BRT", 1)
F("FLIR_LEVEL", 0) run_for(0.1, f) check(math.abs(param.OV10_FLIR_BRT - 0.3) < 1e-6 and param.OV10_FLIR_SYM == 1, "LEVEL scurisce solo l'immagine") F("FLIR_LEVEL", .5)
F("FLIR_GAIN", 1) run_for(0.1, f) check(math.abs(param.OV10_FLIR_IR_GAIN - 0.65) < 1e-6, "GAIN al massimo") F("FLIR_GAIN", .5)
F("PLT_CTRS", 0) run_for(0.1, f) check(math.abs(param.OV10_FLIR_BRT - 0.3 * 0.82) < 1e-6 and param.OV10_FLIR_SYM == 1, "CTRS: solo l'immagine") F("PLT_CTRS", 0.7) run_for(0.1, f) check(math.abs(param.OV10_FLIR_BRT - 0.82) < 1e-6, "come nasce")
F("VIDEO_CON", 1) run_for(0.1, f) local b = param.OV10_FLIR_BRT_OBS F("VIDEO_CON", 0.2) run_for(0.1, f) check(b > 0.8 and math.abs(param.OV10_FLIR_BRT_OBS - 0.38 * 0.82) < 1e-6, "CONTRAST dell'osservatore " .. b)
F("FLIR_MODE", 1) F("FLIR_DEPR", 0.5) run_for(5, f) check(math.abs(param.OV10_FLIR_EL + 28.5) < 0.1 and near(param.OV10_MILS_1, 0.4) and near(param.OV10_MILS_2, 0.9) and near(param.OV10_MILS_3, 0.7), "FWD, 497 mil")
F("LASER_ENABLE", 1) F("LASER_ARM", 1) f.env.SetCommand(Keys.LaserFireOn, 1) run_for(0.2, f) check(param.OV10_FLIR_LASING == 1 and param.OV10_FLIR_RANGE > 1000, "laser")
lamps("TST TOFF STAT STAT_P", "laser in funzione")
press("LRD_TST") lamps("TST TON STAT STAT_P", "prova del laser") check(param.OV10_FLIR_RANGE == 9985, "distanza di prova") run_for(21, f) lamps("TST TON TGO STAT STAT_P", "GO dopo 20 s")
f.env.SetCommand(Keys.LaserFireOff, 1) run_for(0.1, f) check(param.OV10_FLIR_RANGE == 0, "rilasciato: 0000") lamps("TST TON TGO STAT STAT_P", "GO resta") press("LRD_TST") lamps("TST TOFF STAT STAT_P", "fine prova")
f.env.SetCommand(Keys.LaserFireOn, 1) run_for(0.1, f)
print("LASER", string.format("%.0f m a -28.5 gradi e 1000 m", param.OV10_FLIR_RANGE), "codice", param.OV10_LASER_CODE)
param.OV10_GEAR_POS = 0.5 run_for(0.2, f) check(param.OV10_FLIR_LASING == 0, "laser col carrello in corsa")
F("INV3_CB", 1) run_for(0.2, f) check(param.OV10_FLIR_MODE == 0 and param.OV10_FLIR_VIDEO == 0, "NO. 3 INV tirato") lamps("", "NO. 3 INV tirato")
check(param.OV10_LASER_CODE == 1688, "codice 1688")
''')
for l in out.splitlines():
    if l.startswith("ERR"): err.append("prova: " + l.split("\t", 1)[1])
    else: print(l)

# ------------------------------------------------ menu radio a freddo: la scelta della radio e' quella vera di DCS (letta qui, non copiata), le quattro radio sono finte
panel = (DCS / "Scripts/UI/RadioCommandDialogPanel/RadioCommandDialogsPanel.lua").read_text(encoding="utf8", errors="replace")
pick = panel[panel.index("local function findCommunicatorChannel"):panel.index("local function selectAndTuneCommunicator")]
menu = rd(CS / "radio_menu.lua")
line = (lambda c: c[c.index("\ndo\n"):])(rd(MOD / "comm.lua").replace("\r\n", "\n"))                 # la riga vera di comm.lua, col suo pcall
def radio_menu(with_filter):
    return run("local LINE = " + (f"[==[{line}]==]" if with_filter else "''") + r'''
base = _G
base.Communicator = { MODULATION_AM = 0, MODULATION_FM = 1 }
dofile(R .. "Scripts/Common/utils.lua")
Objects = { ["OV-10D-Open"] = { HumanCommPanelPath = M .. "comm.lua" } }
COMMUNICATOR_AUTO, COMMUNICATOR_VOID = -1, 0
local on, ics = {}, 0
function GetDevice(id)
	if id == 0 then return { get_argument_value = function(_, a) return a == 544 and ics or 0 end } end
	if id == 8 then return { is_communicator_available = function() return true end } end
	return { is_on = function() return on[id] or false end }
end
local BAND = { [9] = { 225e6, 399.95e6, true, false }, [10] = { 30e6, 75.95e6, false, true }, [11] = { 30e6, 75.95e6, false, true }, [12] = { 2e6, 29.999e6, true, false } }
local function radio(id) local b = BAND[id] return { AM = b[3], FM = b[4], range = { min = b[1], max = b[2] }, displayName = "radio " .. id } end
data = { base = _G, intercomId = 8, curCommunicatorId = COMMUNICATOR_AUTO, communicators = {} }
for id = 11, 12 do data.communicators[id] = radio(id) end                   -- due ci sono gia', due arrivano dopo con addRadio
if LINE ~= "" then
	setfenv(assert(loadstring(LINE)), setmetatable({ data = data, utils = utils, getfenv = function() return { data = data, pairs = pairs, math = math } end }, { __index = _G }))()
end
for id = 9, 10 do data.communicators[id] = radio(id) end
local tower = { checkCommunicator = function() return true end, getFrequenciesModulations = function() return { { frequency = 4.4e6, modulation = 0 }, { frequency = 263e6, modulation = 0 }, { frequency = 40e6, modulation = 1 } } end }
''' + pick + r'''
for _, c in ipairs({ { "tutte spente", {}, .25, nil }, { "UHF accesa e scelta", { 9 }, .25, 9 }, { "UHF e HF accese, ICS su UHF", { 9, 12 }, .25, 9 }, { "UHF e HF accese, ICS su HF", { 9, 12 }, .75, 12 },
	{ "tutte accese, ICS su VHF1", { 9, 10, 11, 12 }, .5, 10 }, { "tutte accese, ICS su VHF2", { 9, 10, 11, 12 }, 1, 11 }, { "tutte accese, ICS su INT", { 9, 10, 11, 12 }, 0, nil }, { "HF accesa, ICS su UHF spenta", { 12 }, .25, nil } }) do
	on, ics = {}, c[3]
	for _, id in ipairs(c[2]) do on[id] = true end
	local got = selectCommunicatorDeviceId(tower)
	if got ~= c[4] then print("ERR", c[1] .. ": il menu sceglie " .. tostring(got) .. " invece di " .. tostring(c[4])) end
end
''').splitlines()
wrong = [l for l in radio_menu(True) if l.startswith("ERR")]
err += ["menu radio: " + l.split("\t")[1] for l in wrong]
print("MENU RADIO a freddo: con radio_menu.lua", len(wrong), "scelte sbagliate su 8, senza", sum(l.startswith("ERR") for l in radio_menu(False)))

# ------------------------------------------------ radio vera AN/ARC-51, accesa di serie: si prova con le manopole vere di navcom.lua
if not re.search(r"^UHF_REAL = true$", rd(CS / "controls.lua"), re.M): err.append("UHF_REAL spento: senza radio vera la torre non risponde")
SHOW = r"""
LockOn_Options = { script_path = S, common_script_path = R .. "Scripts/Aircrafts/_Common/Cockpit/", flight = {} }
mount_vfs_model_path, mount_vfs_texture_path = function() end, function() end
dofile(S .. "device_init.lua")
for i = 7, 12 do print("creators", i, tostring(creators[i] and creators[i][1]), creators[i] and creators[i][3] and table.concat(creators[i][3], ",") or "") end
for _, r in ipairs(controls) do if r[7]:find("no function") and (r[1] >= 500 or r[2]:sub(1, 4) == "UHF_") then print("nf", r[2]) end end
"""
def force(**names):                                  # controls.lua con altri valori, come se fosse stato cambiato a mano
    subs = "".join(f"t, n = t:gsub('\\n{k} = [^\\n]-([ \\r]*[\\-\\n])', '\\n{k} = {v}%1') assert(n == 1, '{k}') " for k, v in names.items())
    return r"""
local plain = loadfile
loadfile = function(f)
	if not f:find("controls.lua", 1, true) then return plain(f) end
	local h = assert(io.open(f, "rb")) local t = h:read("*a") h:close()
	local n """ + subs + r"""
	return loadstring(t, "@" .. f)
end
dofile = function(f) return assert(loadfile(f))() end
"""
def show(**names):
    q = [l.split("\t") for l in run((force(**names) if names else "") + STUB + SHOW).splitlines()]
    return {int(r[1]): (r[2], r[3]) for r in q if r[0] == "creators"}, {r[1] for r in q if r[0] == "nf"}
ARC, OFF, SYS_, ICS_ = ("avUHF_ARC_164", "8,7"), ("nil", ""), ("avSimpleElectricSystem", ""), "avIntercom"
FIXED = {"ICS_INT", "ICS_HM", "ICS_INT_V", "ICS_HM_V", "ICS_HOT", "ICS_CALL", "IFF_RAD", "IFF_ANT"}      # parlano con l'altro posto, che non e' giocabile; IFF: prove a terra e antenne
NF_UHF = {"UHF_MODE", "UHF_FUNC", "UHF_VOL", "UHF_SQ", "ICS_UHF", "ICS_UHF_V"}
LUA_ = ("avDefaultLuaRadio", "8,7")
NF_FM = {f"{h}_{k}" for h in ("FM1", "RFM1", "FM2") for k in ("MODE", "SQ", "VOL")} | {"HF_MODE", "HF_SENS"} | {f"ICS_{m}{v}" for m in ("VHF1", "VHF2", "HF") for v in ("", "_V")}
for names, cre, nf in (({}, [SYS_, (ICS_, "9,10,11,12,7"), ARC, LUA_, LUA_, LUA_], FIXED),
                       ({"UHF_REAL": "false"}, [SYS_, (ICS_, "10,11,12,7"), OFF, LUA_, LUA_, LUA_], FIXED | NF_UHF),
                       ({"FMHF_REAL": "false"}, [SYS_, (ICS_, "9,7"), ARC, OFF, OFF, OFF], FIXED | NF_FM),
                       ({"UHF_REAL": "false", "FMHF_REAL": "false"}, [OFF] * 6, FIXED | NF_UHF | NF_FM)):
    got = show(**names)
    if got != (dict(zip(range(7, 13), cre)), nf): err.append(f"interruttori delle radio {names}: {got}")

# il banco (cockpit_stub.lua) ha una radio sola, la UHF: qui diventano quattro, ognuna coi suoi parametri, la sua banda e il suo numero
RADIO = PRE
for a, b in (('if k == "on" then return param.OV10_UHF_ON == 1 and param.OV10_UHF_DEV == 9 and param.OV10_UHF_ELEC == 7 end',
              'if name ~= "UHF" and (k == "on" or k == "vol") then local x = rawget(r, "is_" .. k) if k == "on" then x = x == true assert(x == (param["OV10_" .. name .. "_ON"] == 1), name .. ": corrente data e dichiarata") end return x end if k == "on" then return param["OV10_" .. name .. "_ON"] == 1 and param["OV10_" .. name .. "_DEV"] == SET[name][1] and param.OV10_UHF_ELEC == 7 end'),
             ('return param.OV10_UHF_VOL end', 'return param["OV10_" .. name .. "_VOL"] end'), ('return param.OV10_UHF_SQ == 1 end', 'return param["OV10_" .. name .. "_SQ"] == 1 end'),
             ("local r = setmetatable(", "local r r = setmetatable("), ("assert(x >= 225e6 and x <= 399.95e6,", "assert(x >= SET[name][2] and x <= SET[name][3] and (name == \"UHF\" or r.band), name .. "),
             ("world.radio, world.radio_dev = r, self", "world.sets = world.sets or {} world.sets[SET[name][1]] = self world.radios = world.radios or {} world.radios[name] = r if name ~= \"UHF\" then function self:push_frequency_range(a, b, s) r.band = { a, b, s } end function self:set_on_off(x) r.is_on = x end function self:set_volume(x) r.is_vol = x end end"),
             ("function self:is_communicator_available() return world.radio.on end", "function self:is_communicator_available(n) for k, q in pairs(SET) do if q[1] == n then return world.radios[k].on end end end"),
             ("n == 9 and world.radio_dev or nil", "world.sets and world.sets[n] or nil")):
    if RADIO.count(a) != 1: err.append("cockpit_stub.lua cambiato, prova delle radio da rivedere: " + a)
    RADIO = RADIO.replace(a, b)
RADIO = "SET = { UHF = { 9, 225e6, 399.95e6 }, FM1 = { 10, 30e6, 75.95e6 }, FM2 = { 11, 30e6, 75.95e6 }, HF = { 12, 2e6, 29.999e6 } }\n" + RADIO + r"""
local n, u
local function start(birth)
	reset() world.communicator, world.sets, world.radios = nil, nil, nil
	for _, b in ipairs({ "FM_SYS", "BUS_MAIN", "BUS_PRI", "BUS_SEC", "BUS_MON", "BUS_ACM", "LT_DIM" }) do param["OV10_" .. b] = 1 end
	device("ICS", "Systems/intercom.lua", birth, "intercom")
	if UHF_REAL then u = device("UHF", "Systems/uhf_radio.lua", birth, "radio") end
	if FMHF_REAL then for _, k in ipairs({ "FM1", "FM2", "HF" }) do device(k, "Systems/" .. k:lower() .. "_radio.lua", birth, "radio") end end
	n = device("NAV", "Systems/navcom.lua", birth)
	run_for(1, n)
	return world.radios and world.radios.UHF
end
local function N(id, v) n.env.SetCommand(device_commands[id], v) run_for(0.3, n) end
local function tuned(r, mhz, what) check(r.hz and math.abs(r.hz - mhz * 1e6) < 1, what .. ": " .. tostring(r.hz)) end
"""
out = run(RADIO + r"""
local r = start("GROUND_COLD") check(not r.on and world.communicator == nil, "a freddo spenta")
N("UHF_FUNC", 1/3) check(r.on and world.communicator == 9 and r.mod == 0, "T/R accende e aggancia l'interfono")
r = start("GROUND_HOT") check(r.on and world.communicator == 9, "a caldo accesa") tuned(r, 305, "MAN 305.00")
N("UHF_MHZ10", 3/17) N("UHF_MHZ1", 0.1) N("UHF_KHZ", 15/19) tuned(r, 251.75, "MAN 251.75")
check(param.OV10_UHF_D1 == 0.2 and param.OV10_UHF_D2 == 0.5 and near(param.OV10_UHF_D3, 0.1) and param.OV10_UHF_D4 == 0.7 and param.OV10_UHF_D5 == 0.5, "cifre come la radio")
N("UHF_MODE", 0) tuned(r, 251, "canale 1") N("UHF_PRESET", 1) tuned(r, 270, "canale 20") N("UHF_PRESET", 9/19) tuned(r, 260, "canale 10")
N("UHF_MODE", 1) tuned(r, 243, "GD XMIT")
-- posizione della funzione e ADF: comando 3008 della radio, 0.1 T/R, 0.2 T/R+G, 0.3 ADF; la lancetta 1 si muove solo in ADF, a caldo, col segnale e con la c.a. primaria
local seen = {} world.sets[9].SetCommand = function(_, c, v) if c == 3008 then seen[#seen + 1] = v end end
local function needle(x, what) check(math.abs((param.OV10_BDHI_1 - x + 0.5) % 1 - 0.5) < 0.005, what .. ": lancetta 1 = " .. tostring(param.OV10_BDHI_1)) end
param.OV10_ADF_OK, param.OV10_ADF_SIG, param.OV10_ADF_B, param.OV10_BUS_ACP = 1, 1, math.pi / 2, 1 run_for(61, n)
N("UHF_FUNC", 2/3) check(r.on and near(seen[#seen], 0.2), "T/R+G: guardia") run_for(5, n) needle(0, "fuori da ADF") check(param.OV10_ADF_ON == 0, "ADF non chiesto")
N("UHF_FUNC", 1) check(r.on and near(seen[#seen], 0.3) and param.OV10_ADF_ON == 1, "ADF chiesto") run_for(5, n) needle(0.25, "stazione a destra")
param.OV10_ADF_B = -math.pi / 2 run_for(5, n) needle(0.75, "stazione a sinistra")
param.OV10_ADF_SIG, param.OV10_ADF_B = 0, 0 run_for(5, n) needle(0.75, "senza segnale resta") param.OV10_ADF_SIG, param.OV10_BUS_ACP = 1, 0 run_for(5, n) needle(0.75, "senza c.a. resta")
param.OV10_BUS_ACP = 1 run_for(30, n) needle(0.75, "si scalda per un minuto") run_for(40, n) needle(0, "caldo, stazione davanti")
N("UHF_FUNC", 1/3) check(near(seen[#seen], 0.1) and param.OV10_ADF_ON == 0, "di nuovo T/R")
N("UHF_VOL", 0.2) check(near(r.vol, 0.2), "volume") check(r.sq == true, "SQ DISABLE OFF alla nascita") N("UHF_SQ", 1) check(r.sq == false, "SQ DISABLE ON")
param.OV10_BUS_SEC = 0 run_for(0.3, n) check(not r.on, "senza barra SECONDARIA") param.OV10_BUS_SEC = 1 run_for(0.3, n) check(r.on, "corrente tornata")
N("UHF_MODE", 0.5) N("UHF_MHZ10", 0) N("UHF_MHZ1", 0.4) check(not r.on, "224.75: fuori banda") tuned(r, 251.75, "fuori banda non si manda")
N("UHF_MHZ1", 0.5) check(r.on, "225.75 di nuovo in banda") tuned(r, 225.75, "225.75")
N("UHF_MHZ10", 1) N("UHF_MHZ1", 0.9) N("UHF_KHZ", 1) tuned(r, 399.95, "399.95")
r.hz = 262e6 run_for(3, n) tuned(r, 262, "la frequenza messa dal menu resta") N("UHF_KHZ", 0) tuned(r, 399, "la manopola riprende il comando")
world.mission_radio = { { channels = { [1] = 260, [2] = 121.5, [3] = 262.975 } } }
r = start("AIR_HOT") N("UHF_MODE", 0) tuned(r, 260, "canale 1 della missione") N("UHF_PRESET", 2/19) check(math.abs(r.hz % 50000) < 1, "canale a 25 kHz sul passo di 50") N("UHF_PRESET", 1/19) check(not r.on, "canale fuori banda")
N("UHF_PRESET", 3/19) tuned(r, 254, "canale 4 non dato dalla missione")
world.mission_radio, world.no_mod = nil, true
r = start("AIR_HOT") N("UHF_FUNC", 2/3) check(r.on, "metodo mancante: la radio va lo stesso") check(count_calls("manca set_modulation") == 4, "metodo mancante detto una volta per radio: " .. count_calls("manca"))
local function tell(what, pat) for _, c in ipairs(calls) do if c:find(pat) then print(what .. c) end end end
tell("UHF_REAL: ", "OV%-10 UHF")

-- ---------------------------- VHF-FM n. 1 e n. 2, HF, interfono
world.no_mod = nil
local q
local function radios(birth) start(birth) q = world.radios end
local function D(name, list, what) for i, x in ipairs(list) do check(near(param["OV10_" .. name .. "_D" .. i] or -1, x / 10), what .. ": cifra " .. i .. " = " .. tostring(param["OV10_" .. name .. "_D" .. i])) end end
local function tone(x, what) check(near(param.OV10_FM_TONE, x), what .. ": tono " .. param.OV10_FM_TONE) end
radios("GROUND_COLD")
check(not q.FM1.on and not q.FM2.on and not q.HF.on and world.communicator == nil, "a freddo tutte spente")
D("FM1", { 3, 0, 0, 0 }, "nascita FM 1") D("RFM1", { 3, 0, 0, 0 }, "nascita FM 1 dietro") D("FM2", { 3, 0, 0, 0 }, "nascita FM 2") D("HF", { 0, 3, 9, 0, 0 }, "nascita HF")
radios("AIR_HOT")
check(q.FM1.on and q.FM2.on and q.HF.on and q.UHF.on, "a caldo tutte accese") tuned(q.FM1, 30, "nascita FM 1") tuned(q.FM2, 30, "nascita FM 2") tuned(q.HF, 3.9, "nascita HF")
check(q.FM1.mod == 1 and q.FM2.mod == 1 and q.HF.mod == 0, "modulazione: FM, FM, AM") tone(0, "a caldo gia' in frequenza")
check(near(q.UHF.vol, 0.5) and near(q.FM1.vol, 0.5) and near(q.FM2.vol, 0.5) and near(q.HF.vol, 0.5), "alla nascita il volume e' quello dell'apparato")
check(q.FM1.sq and q.FM2.sq and not q.HF.sq, "silenziamento: CARR sulle FM, la HF non l'ha")
check(world.communicator == 9 and param.OV10_RADIO_SEL == 9, "nasce sulla UHF")
-- n. 1: 5 s fuori frequenza dall'ultimo cambio, muta e col tono
N("FM1_MHZ", 1) tuned(q.FM1, 30, "ancora sulla vecchia") tone(0.5, "fuori frequenza") check(q.FM1.vol == 0 and not q.FM1.on, "fuori frequenza e' spenta e muta")
run_for(4, n) N("FM1_KHZ", 1) run_for(4.5, n) tuned(q.FM1, 30, "i 5 s ripartono dall'ultimo cambio") tone(0.5, "4.8 s")
run_for(0.3, n) tuned(q.FM1, 75.95, "FM 1 massima") tone(0, "in frequenza") check(near(q.FM1.vol, 0.5) and q.FM1.on, "torna l'ascolto") D("FM1", { 7, 5, 9, 5 }, "FM 1 massima") D("RFM1", { 3, 0, 0, 0 }, "la testata dietro resta")
check(q.FM1.sent == 2, "sintonizzata una volta sola: " .. q.FM1.sent)
N("FM1_MHZ", 0) N("FM1_KHZ", 0) run_for(5, n) tuned(q.FM1, 30, "FM 1 minima")
N("FM1_KHZ", 1/19) D("FM1", { 3, 0, 0, 5 }, "30.05") N("FM1_MODE", 0) run_for(6, n) tuned(q.FM1, 30, "spenta non si accorda") tone(0, "spenta niente tono")
N("FM1_MODE", 1/3) tone(0.5, "riaccesa si accorda") run_for(5, n) tuned(q.FM1, 30.05, "riaccesa")
for i, x in ipairs({ 2/3, 1 }) do N("FM1_MODE", x) check(q.FM1.on and not (param.OV10_BDHI_2 == nil), "RETRAN e HOME del n. 1 come PTT") end
N("FM1_SQ", 1) check(not q.FM1.sq, "DIS toglie il silenziamento") N("FM1_VOL", 0.2) check(near(q.FM1.vol, 0.2) and near(q.FM2.vol, 0.5), "volumi separati")
-- TAKE CMD: comanda il pilota se i due interruttori sono uguali
local function who(p, o, what) check(param.OV10_L_FM_CMD == p and param.OV10_L_RFM_CMD == o, what .. ": spie " .. param.OV10_L_FM_CMD .. " " .. param.OV10_L_RFM_CMD) end
who(1, 0, "nascita") N("RFM1_MHZ", 10/45) N("RFM1_VOL", 0.9) run_for(6, n) tuned(q.FM1, 30.05, "senza comando la testata dietro non sintonizza") D("RFM1", { 4, 0, 0, 0 }, "ma le cifre girano")
N("RFM_CMD", 1) who(0, 1, "l'osservatore prende") run_for(5, n) tuned(q.FM1, 40, "comanda la testata dietro") check(near(q.FM1.vol, 0.9) and q.FM1.sq, "volume e silenziamento della testata che comanda")
N("FM_CMD", 1) who(1, 0, "il pilota riprende") run_for(5, n) tuned(q.FM1, 30.05, "di nuovo davanti") N("RFM_CMD", 0) who(0, 1, "e l'osservatore di nuovo") N("RFM1_MODE", 0) check(not q.FM1.on, "OFF della testata che comanda")
N("FM_CMD", 0) who(1, 0, "pari") run_for(5, n) check(q.FM1.on, "OFF dell'altra non conta")
param.OV10_LT_DIM = 0.4 run_for(0.1, n) who(0.4, 0, "attenuate") param.OV10_SW_LTS_TEST = 1 run_for(0.1, n) who(0.4, 0.4, "prova luci") param.OV10_SW_LTS_TEST, param.OV10_LT_DIM = 0, 1
param.OV10_BUS_SEC = 0 run_for(0.3, n) who(0, 0, "senza corrente") check(not q.FM1.on and not q.FM2.on and not q.UHF.on and q.HF.on, "barra SECONDARIA") param.OV10_BUS_SEC = 1
param.OV10_BUS_MON = 0 run_for(0.3, n) check(q.FM1.on and q.FM2.on and not q.HF.on, "HF sulla barra MONITOR") param.OV10_BUS_MON = 1 run_for(0.3, n) check(q.HF.on, "HF torna")
param.OV10_BUS_ACM = 0 run_for(0.3, n) check(q.FM1.on and q.FM2.on and q.UHF.on and not q.HF.on, "HF anche sulla MONITOR in c.a.") param.OV10_BUS_ACM = 1 run_for(0.3, n)
-- n. 2
radios("AIR_HOT")
N("FM2_MHZ10", 1) N("FM2_MHZ1", 0.5) N("FM2_KHZ100", 0.9) N("FM2_KHZ50", 1) D("FM2", { 7, 5, 9, 5 }, "FM 2 massima") tuned(q.FM2, 30, "FM 2 ancora sulla vecchia") run_for(5, n) tuned(q.FM2, 75.95, "FM 2 massima")
N("FM2_MHZ1", 0.6) check(not q.FM2.on, "76.95 fuori banda") D("FM2", { 7, 6, 9, 5 }, "76.95") tone(0, "fuori banda") run_for(6, n) tuned(q.FM2, 75.95, "fuori banda non si manda")
N("FM2_MHZ1", 0) N("FM2_MHZ10", 0) N("FM2_KHZ100", 0) N("FM2_KHZ50", 0) run_for(5, n) tuned(q.FM2, 30, "FM 2 minima")
N("FM2_SQ", 1) N("FM2_VOL", 1) check(not q.FM2.sq and near(q.FM2.vol, 1), "FM 2 squelch e volume") N("FM2_MODE", 0) check(not q.FM2.on and q.FM1.on, "FM 2 OFF") N("FM2_MODE", 2/3) check(q.FM2.on, "RETRAN come T/R")
-- HF: subito in frequenza
N("HF_MHZ", 0) N("HF_K100", 0) tuned(q.HF, 2, "HF minima") D("HF", { 0, 2, 0, 0, 0 }, "2.000")
N("HF_MHZ", 1) N("HF_K100", 0.9) N("HF_K10", 0.9) N("HF_K1", 0.9) tuned(q.HF, 29.999, "HF massima") D("HF", { 2, 9, 9, 9, 9 }, "29.999")
for i, on in ipairs({ false, true, true, true, false, false }) do N("HF_MODE", (i - 1) / 5) check(q.HF.on == on, "HF modo " .. i) end N("HF_MODE", 1/5) check(q.HF.mod == 0, "USB in AM")
N("HF_SENS", 0.8) check(near(q.HF.vol, 0.8), "RF SENS fa da volume")
-- guasti, uno per uno
for _, k in ipairs({ "FM1", "FM2", "HF", "UHF" }) do
	param["OV10_DMG_" .. k] = 1 run_for(0.3, n)
	for _, j in ipairs({ "FM1", "FM2", "HF", "UHF" }) do check(q[j].on == (j ~= k), "guasto " .. k .. ": " .. j) end
	param["OV10_DMG_" .. k] = 0 run_for(0.3, n)
end
-- interfono: chi trasmette e chi si sente
radios("AIR_HOT")
for i, k in ipairs({ { "VHF1", 10, "FM1" }, { "HF", 12, "HF" }, { "VHF2", 11, "FM2" }, { "UHF", 9, "UHF" } }) do
	N("ICS_" .. k[1], 0) if param.OV10_RADIO_SEL ~= k[2] then check(q[k[3]].vol == 0, k[1] .. " spinto non si sente") end
	N("ICS_XMIT", ({ VHF1 = 2, HF = 3, VHF2 = 4, UHF = 1 })[k[1]] / 4)
	check(world.communicator == k[2] and param.OV10_RADIO_SEL == k[2], "trasmette " .. k[1] .. ": " .. tostring(world.communicator)) check(near(q[k[3]].vol, 0.5), k[1] .. " scelto si sente anche spinto")
end
N("ICS_XMIT", 0) check(param.OV10_RADIO_SEL == 0, "INT: nessuna trasmette") check(q.UHF.vol == 0 and q.UHF.on, "su INT la UHF spinta tace") N("ICS_UHF", 1) check(near(q.UHF.vol, 0.5), "tirata si sente")
N("ICS_VOL", 0.4) check(near(q.UHF.vol, 0.25), "volume generale") N("ICS_UHF_V", 0.4) check(near(q.UHF.vol, 0.125), "volume del pomello") N("ICS_VOL", 1) N("ICS_UHF_V", 1) N("UHF_VOL", 0.9) check(q.UHF.vol == 1, "mai oltre 1")
N("ICS_VHF1", 0) N("FM1_MHZ", 0.2) tone(0, "FM 1 non ascoltata: niente tono") N("ICS_VHF1", 1) check(param.OV10_FM_TONE > 0, "ascoltata: tono")
param.OV10_BUS_MAIN = 0 run_for(0.1, n) check(q.UHF.vol == 0 and param.OV10_ICS_MSL == 0 and param.OV10_FM_TONE == 0, "interfono senza barra PRINCIPALE") param.OV10_BUS_MAIN = 1
-- la radio scelta si accende dopo: si aggancia allora
radios("AIR_HOT") N("FM2_MODE", 0) N("ICS_XMIT", 1) check(world.communicator == 9 and param.OV10_RADIO_SEL == 11, "scelta una radio spenta") N("FM2_MODE", 1/3) check(world.communicator == 11, "accesa: agganciata")
-- tasti: la manopola ha i fermi
local function key(c, want) n.env.SetCommand(Keys[c], 1) run_for(0.3, n) check(near(param.OV10_SW_ICS_XMIT, want) and near(arg[544] or -1, want), c .. " -> " .. param.OV10_SW_ICS_XMIT) end
key("IcsXmitNext", 1) key("IcsXmitPrev", 0.75) key("IcsXmitPrev", 0.5) key("IcsXmitPrev", 0.25) key("IcsXmitPrev", 0) key("IcsXmitPrev", 0) key("IcsXmitNext", 0.25) check(world.communicator == 9, "tornata la UHF")
-- microfono sulla manetta: XMIT, ICS, menu
local function mic(c, want, what) n.env.SetCommand(Keys[c], 1) run_for(0.1, n) check(param.OV10_MIC == want, what .. ": OV10_MIC " .. tostring(param.OV10_MIC)) end
mic("MicXmitOff", 0, "lasciato") mic("MicXmitOn", 1, "XMIT") mic("MicIcsOff", 1, "lasciare ICS non toglie XMIT") mic("MicXmitOff", 0, "XMIT lasciato") mic("MicIcsOn", 2, "ICS") mic("MicXmitOff", 2, "lasciare XMIT non toglie ICS") mic("MicIcsOff", 0, "ICS lasciato")
n.env.SetCommand(Keys.MicXmitOn, 1) param.OV10_BUS_MAIN = 0 run_for(0.1, n) check(param.OV10_MIC == 0, "microfono morto senza barra PRINCIPALE") param.OV10_BUS_MAIN = 1 run_for(0.1, n) check(param.OV10_MIC == 1, "torna la corrente") mic("MicXmitOff", 0, "lasciato")
do local sent = {} local old = n.env.dispatch_action n.env.dispatch_action = function(d, c) sent[#sent + 1] = tostring(d) .. " " .. tostring(c) end
	n.env.SetCommand(Keys.MicMenu, 1) check(#sent == 1 and sent[1] == "nil 179", "tasto del menu radio senza DLL: " .. tostring(sent[1])) param.OV10_MENU_OK = 1 n.env.SetCommand(Keys.MicMenu, 1) check(#sent == 1 and param.OV10_MENU == 1 and param.OV10_ICS_DEV == 8, "menu dal microfono dell'interfono") run_for(0.5, n) check(param.OV10_MENU == 0, "microfono del menu lasciato") param.OV10_MENU_OK = 0 n.env.dispatch_action = old check(param.OV10_MIC == 0, "il menu non apre la voce") end
-- volume da tasto: gira la manopola sul connettore del pomello
N("ICS_TCN_V", 0.25) check(near(param.OV10_SW_ICS_TCN_V, 0.25), "volume TCN")
N("ICS_MSL", 0) check(param.OV10_ICS_MSL == 0, "MSL spinto") N("ICS_MSL", 1) check(near(param.OV10_ICS_MSL, 1), "MSL alla nascita") N("ICS_VOL", 1) N("ICS_MSL_V", 1) check(param.OV10_ICS_MSL == 1, "MSL mai oltre 1") N("FM1_VOL", 1) N("ICS_VHF1_V", 1) N("ICS_VHF1", 1) N("FM1_MHZ", 0.4) tone(1, "tono mai oltre 1") N("ICS_VOL", 0.8)
-- HOME sul n. 2 toglie il rilevamento TACAN [7-8]
radios("AIR_HOT") param.OV10_BUS_ACP, param.OV10_BUS_ACM = 1, 1
world.x, world.y, world.z = -355664.4 + 1852 * 20, 1500, 617386.8                      -- 20 miglia da Batumi, TACAN 16
N("TCN_TENS", 1/12) N("TCN_UNITS", 0.6) N("TCN_FUNC", 2/3)
local loud, i = 0, 0
step = function() loud = math.max(loud, param.OV10_TCN_ID) end
run_for(40, n) check(near(loud, 0.5), "nominativo TACAN: " .. loud) N("ICS_TCN", 0) loud = 0 run_for(35, n) check(loud == 0, "TCN spinto: niente nominativo") N("ICS_TCN", 1) N("ICS_TCN_V", 0.4) run_for(35, n) check(near(loud, 0.25), "volume del pomello TCN: " .. loud)
step = nil
local still = param.OV10_BDHI_2 N("FM2_MODE", 1) world.z = world.z + 1852 * 15 run_for(10, n) check(param.OV10_BDHI_2 == still and param.OV10_BDHI_FLAG == 1, "HOME: lancetta ferma, distanza buona")
N("FM2_MODE", 1/3) run_for(1, n) check(math.abs(param.OV10_BDHI_2 - still) > 0.02, "T/R: il rilevamento torna")
radios("GROUND_HOT") N("FM1_KHZ", 0.5) run_for(5, n) N("ICS_XMIT", 2/4) N("ICS_XMIT", 0) tell("RADIO: ", "OV%-10 [UFHI]")
""")
GUI_ = r"""
start("AIR_HOT")
for name, k in pairs({ UHF = 0.05e6, FM1 = 0.05e6, FM2 = 0.05e6, HF = 0.001e6 }) do
	local g = nil for _, d in ipairs(listeners) do if d.name == name then g = d.env.GUI end end
	local own = world.radios[name].band
	check(name == "UHF" or own and own[1] == g.range.min and own[2] == g.range.max and own[3] == g.range.step, name .. ": banda data a DCS")
	check(g.range.min == SET[name][2] and g.range.max == SET[name][3] and g.range.step == k and #g.displayName > 5, name .. ": dati per il menu radio")
	local fm = name:sub(1, 2) == "FM"
	check(g.FM == fm and g.AM == (not fm or FM_MODULATION == 2) and world.radios[name].mod == (fm and FM_MODULATION or 0), name .. ": modulazione " .. tostring(world.radios[name].mod))
end
"""
OFF_ = r"""
start("AIR_HOT") N("FM1_MHZ", 1) N("RFM_CMD", 1) N("ICS_XMIT", 2/4)
check(near(param.OV10_FM1_D1, 0.7) and param.OV10_L_RFM_CMD == 1 and param.OV10_FM_TONE == 0, "FMHF_REAL spento: cifre e spie vanno, il tono no")
for _, k in ipairs({ "FM1", "FM2", "HF" }) do check((param["OV10_" .. k .. "_DEV"] or 0) == 0 and (param["OV10_" .. k .. "_ON"] or 0) == 0, "FMHF_REAL spento: " .. k) end
check(param.OV10_RADIO_SEL == 0, "FMHF_REAL spento: su VHF#1 non trasmette nessuno") N("ICS_XMIT", 1/4) check(param.OV10_RADIO_SEL == (UHF_REAL and 9 or 0), "UHF")
if UHF_REAL then check(world.radios.UHF.on and near(world.radios.UHF.vol, 0.5) and world.communicator == 9, "FMHF_REAL spento: la UHF va come prima") end
"""
out += "\n" + run(RADIO + GUI_) + "\n" + run(force(FM_MODULATION="2") + RADIO + GUI_) + "\n" + run(force(FMHF_REAL="false") + RADIO + OFF_) + "\n" + run(force(FMHF_REAL="false", UHF_REAL="false") + RADIO + OFF_)
# ------------------------------------------------ IFF [ND 7-12..7-16; contratto, Aggiunte IFF]
for n, base, pull, step in (("PNT_564", 3564, 3565, .25), ("PNT_566", 3566, 3567, -1 / 3)):          # due clic girano, la rotella tira e spinge
    e = EL.get(n, [])
    if [int(x[1]) for x in e] != [base, base, pull] or [int(x[2]) for x in e] != [base - 3000, base - 3000, pull - 3000] or abs(float(e[0][4]) + step) > 1e-6 or abs(float(e[1][4]) - step) > 1e-6: err.append(f"{n}: {e}")
iff = run(PRE + r"""
local n, q
local function N(id, v, t) arg[device_commands[id] - 3000] = v n.env.SetCommand(device_commands[id], v) run_for(t or 0.1, n) end      -- il clic muove prima la leva, come in DCS
local function key(c, t) n.env.SetCommand(Keys[c], 1) run_for(t or 0.1, n) end
local function start(birth)
	reset() for _, b in ipairs({ "FM_SYS", "BUS_BAT", "BUS_MAIN", "BUS_PRI", "BUS_SEC", "BUS_MON", "BUS_ACP", "BUS_ACM", "LT_DIM" }) do param["OV10_" .. b] = 1 end
	param.OV10_WOW = birth == "AIR_HOT" and 0 or 1 n = device("NAV", "Systems/navcom.lua", birth) run_for(0.1, n)
end
local function I(k) return param["OV10_IFF_" .. k] end
local count = 0
local function is(k, want, what) count = count + 1 local got = param["OV10_" .. k] check(near(got or -99, want), what .. ": " .. k .. " = " .. tostring(got) .. ", atteso " .. want) end
local function sw(id, want, what) is("SW_" .. id, want, what) check(near(arg[device_commands[id] - 3000] or -9, want), what .. ": leva " .. id .. " a " .. tostring(arg[device_commands[id] - 3000])) end
-- nascita
start("AIR_HOT") is("IFF_ON", 1, "pannello vivo") is("IFF_STATUS", 1, "in volo nasce pronto") is("IFF_M1", 0, "modo 1") is("IFF_M2", 0, "modo 2") is("IFF_M3", 1200, "codice alla nascita") is("IFF_M4", 1, "modo 4") is("IFF_MIC", -1, "microfono") is("IFF_CAUT", 0, "spia IFF")
is("L_IFF_REPLY", 0, "nessuno interroga") is("L_IFF_TEST", 0, "TEST spenta")
start("GROUND_HOT") is("IFF_STATUS", 1, "a caldo a terra nasce pronto")
-- a freddo: due minuti
start("GROUND_COLD") is("IFF_STATUS", 0, "a freddo") is("IFF_CAUT", 0, "MASTER su OFF: spia spenta") N("IFF_MASTER", 0.75) is("IFF_CAUT", 0, "i codici ci sono dalla nascita, anche se e' nato spento") run_for(119, n) is("IFF_STATUS", 0, "a 119 s non risponde") run_for(1.5, n) is("IFF_STATUS", 1, "a 2 minuti risponde") is("IFF_M4", 0, "MODE 4 nasce su OUT")
N("IFF_MASTER", 0) run_for(30, n) N("IFF_MASTER", 0.75) is("IFF_STATUS", 0, "spento 30 s") run_for(29, n) is("IFF_STATUS", 0, "si riscalda") run_for(2, n) is("IFF_STATUS", 1, "di quanto si era raffreddato")
-- MASTER
start("AIR_HOT") for _, x in ipairs({ { 0.25, 0 }, { 0.5, 1 }, { 0.75, 1 } }) do N("IFF_MASTER", x[1]) is("IFF_STATUS", x[2], "MASTER " .. x[1]) end
N("IFF_MASTER", 1) sw("IFF_MASTER", 0.75, "EMER a manopola spinta torna su NORM") is("IFF_M3", 1200, "niente emergenza") N("IFF_MASTER_P", 1) N("IFF_MASTER", 1) sw("IFF_MASTER", 1, "tirata va su EMER") is("IFF_M3", 7700, "EMER") N("IFF_MASTER_P", 0) sw("IFF_MASTER", 1, "rilasciata resta su EMER")
for _, m in ipairs({ "IFF_M1", "IFF_M2", "IFF_M3" }) do N(m, -1) end is("IFF_M3", 7700, "EMER con M-3/A su OUT") is("IFF_M1", 0, "EMER con M-1 su OUT") is("IFF_M2", 0, "EMER con M-2 su OUT") N("IFF_MASTER", 0.75) for _, m in ipairs({ "IFF_M1", "IFF_M2", "IFF_M3" }) do is(m, -1, "su OUT") end
-- codici, cifra per cifra
start("AIR_HOT") for i, c in ipairs({ { 7, 7, 7, 7 }, { 0, 0, 0, 0 }, { 4, 2, 1, 6 } }) do for k, d in ipairs({ "A", "B", "C", "D" }) do N("IFF_3" .. d, c[k] / 10) end is("IFF_M3", c[1] * 1000 + c[2] * 100 + c[3] * 10 + c[4], "3/A") end
N("IFF_1A", 0.7) N("IFF_1B", 0.3) is("IFF_M1", 73, "modo 1") N("IFF_1B", 0.7) is("IFF_M1", 73, "la seconda cifra arriva a 3") N("IFF_1A", 0.9) is("IFF_M1", 73, "la prima a 7")
-- corrente e guasto
for _, b in ipairs({ "PRI", "ACP" }) do start("AIR_HOT") param["OV10_BUS_" .. b] = 0 run_for(0.2, n) is("IFF_STATUS", 0, "senza " .. b) param["OV10_BUS_" .. b] = 1 run_for(0.2, n) is("IFF_STATUS", 1, "corrente tornata") is("IFF_CAUT", 0, "un buco di 0.2 s non azzera i codici") is("IFF_M4", 1, "ne' toglie il modo 4") end
start("AIR_HOT") param.OV10_DMG_IFF = 1 run_for(0.1, n) is("IFF_STATUS", 0, "guasto") is("IFF_M4", 0, "guasto") is("IFF_CAUT", 1, "guasto: spia") param.OV10_DMG_IFF = 0 run_for(0.1, n) is("IFF_STATUS", 1, "riparato") is("IFF_CAUT", 0, "riparato")
-- IDENT 30 s dallo scatto, e MIC
N("IFF_IDENT", 1) is("IFF_STATUS", 2, "IDENT") run_for(5, n) N("IFF_IDENT", 0) run_for(24.5, n) is("IFF_STATUS", 2, "a 29.7 s") run_for(0.5, n) is("IFF_STATUS", 1, "a 30.2 s, contati dallo scatto")
N("IFF_IDENT", 1) N("IFF_MASTER", 0.25) is("IFF_STATUS", 0, "STBY ferma IDENT") N("IFF_IDENT", 0) N("IFF_IDENT", 1) N("IFF_MASTER", 0.75) is("IFF_STATUS", 1, "IDENT data in STBY non parte dopo") N("IFF_IDENT", -1) is("IFF_STATUS", 1, "MIC da sola non fa IDENT")
for i, r in ipairs({ 1, 1, 2, 4, 3 }) do N("ICS_XMIT", (i - 1) / 4) is("IFF_MIC", r, "MIC con ICS_XMIT " .. i - 1) end N("IFF_IDENT", 0) is("IFF_MIC", -1, "OUT") N("IFF_IDENT", -1) N("IFF_MASTER", 0.25) is("IFF_MIC", -1, "STBY")
-- osservatore: guardia, e vale anche da STBY
start("AIR_HOT") N("IFF_EMER", 1) sw("IFF_EMER", 0, "guardia chiusa") N("IFF_EMER_G", 1) N("IFF_EMER", 1) sw("IFF_EMER", 1, "guardia aperta") is("IFF_M3", 7700, "emergenza da dietro") is("IFF_M4", 1, "emergenza da dietro con MASTER su NORM") N("IFF_MASTER", 0.25) is("IFF_STATUS", 1, "da STBY") is("IFF_M3", 7700, "da STBY") is("IFF_M4", 0, "da STBY il modo 4 resta morto") N("IFF_MASTER", 0) is("IFF_STATUS", 0, "da OFF niente") is("IFF_M3", 1200, "da OFF niente")
start("AIR_HOT") N("IFF_EMER_G", 1) N("IFF_EMER", 1) N("IFF_EMER_G", 0) sw("IFF_EMER", 0, "chiudere la guardia riporta su NORMAL") is("IFF_M3", 1200, "chiudere la guardia")
-- prova dei modi
for _, m in ipairs({ "IFF_M1", "IFF_M2", "IFF_M3", "IFF_MC" }) do start("AIR_HOT") N(m, 1, 0.8) is("L_IFF_TEST", 0, m .. " a 0.8 s") run_for(0.3, n) is("L_IFF_TEST", 1, m .. " a 1.1 s") N(m, 0) is("L_IFF_TEST", 0, m .. " lasciata") end
for _, x in ipairs({ 0, 0.25, 0.5, 1 }) do start("AIR_HOT") N("IFF_MASTER_P", 1) N("IFF_MASTER", x) N("IFF_M1", 1, 3) is("L_IFF_TEST", 0, "prova con MASTER a " .. x) end
start("GROUND_COLD") N("IFF_MASTER", 0.75) N("IFF_M1", 1, 3) is("L_IFF_TEST", 0, "prova a freddo") start("AIR_HOT") param.OV10_DMG_IFF = 1 N("IFF_M3", 1, 3) is("L_IFF_TEST", 0, "prova con l'apparato guasto: no-go") N("IFF_TEST_P", 1) is("L_IFF_TEST", 1, "la lampada pero' va")
start("AIR_HOT") N("IFF_RAD", 1, 3) is("L_IFF_TEST", 0, "RAD TEST senza effetto")
-- spie da premere
N("IFF_TEST_P", 1) is("L_IFF_TEST", 1, "TEST premuta") param.OV10_LT_DIM = 0.3 run_for(0.1, n) is("L_IFF_TEST", 0.3, "attenuata") param.OV10_LT_DIM = 1 N("IFF_TEST_P", 0) is("L_IFF_TEST", 0, "TEST lasciata")
for _, x in ipairs({ { 1, 1 }, { 0, 0 }, { -1, 1 } }) do N("IFF_AUDIO", x[1]) N("IFF_REPLY_P", 1) is("L_IFF_REPLY", x[2], "REPLY premuta con AUDIO a " .. x[1]) N("IFF_REPLY_P", 0) is("L_IFF_REPLY", 0, "REPLY lasciata") end
N("IFF_TEST_P", 1) N("IFF_REPLY_P", 1) param.OV10_BUS_PRI = 0 run_for(0.1, n) is("L_IFF_TEST", 0, "senza corrente") is("L_IFF_REPLY", 0, "senza corrente")
-- modo 4 attivo
start("AIR_HOT") N("IFF_M4", 0) is("IFF_M4", 0, "MODE 4 OUT") N("IFF_M4", 1) is("IFF_M4", 1, "MODE 4 ON") N("IFF_CODE", 1/3) is("IFF_M4", 1, "codice B") N("IFF_MASTER", 0.5) is("IFF_M4", 1, "LOW") N("IFF_MASTER", 0.25) is("IFF_M4", 0, "STBY") is("IFF_CAUT", 0, "STBY: i codici restano")
-- azzerare: ZERO solo tirata
N("IFF_MASTER", 0.75) N("IFF_CODE", 0) sw("IFF_CODE", 1/3, "ZERO a manopola spinta torna su B") is("IFF_M4", 1, "codici salvi") N("IFF_CODE_P", 1) N("IFF_CODE", 0) sw("IFF_CODE", 0, "ZERO tirata") is("IFF_CAUT", 1, "codici azzerati") N("IFF_CODE", 2/3) is("IFF_CAUT", 1, "tornare su A non li rimette") is("IFF_M4", 0, "modo 4 morto") is("IFF_STATUS", 1, "gli altri modi vanno") N("IFF_M4", 0) is("IFF_CAUT", 1, "spia anche con MODE 4 su OUT") N("IFF_MASTER", 0) is("IFF_CAUT", 0, "MASTER su OFF la spegne")
start("AIR_HOT") N("IFF_MASTER", 0) N("IFF_MASTER", 0.75) is("IFF_CAUT", 1, "MASTER su OFF in volo azzera") start("GROUND_HOT") N("IFF_MASTER", 0) N("IFF_MASTER", 0.75) is("IFF_CAUT", 1, "e anche a terra")
start("GROUND_HOT") param.OV10_BUS_ACP = 0 run_for(1, n) param.OV10_BUS_ACP = 1 run_for(0.1, n) is("IFF_CAUT", 1, "senza corrente per 1 s")
start("GROUND_COLD") N("IFF_CODE_P", 1) N("IFF_CODE", 0) N("IFF_CODE", 2/3) N("IFF_MASTER", 0.25) is("IFF_CAUT", 0, "ZERO con MASTER su OFF non azzera")
-- HOLD
local function hold(t) N("IFF_CODE", 1, t) end
local function cycle(what, lost) N("IFF_MASTER", 0) run_for(60, n) N("IFF_MASTER", 0.75) is("IFF_CAUT", lost, what) end
start("GROUND_HOT") hold(2.9) sw("IFF_CODE", 1, "HOLD a 2.9 s") is("IFF_M4", 0, "su HOLD il modo 4 non risponde") run_for(0.2, n) sw("IFF_CODE", 2/3, "HOLD torna su A") run_for(15, n) cycle("HOLD fatto bene", 0) cycle("e vale ancora, a terra", 0)
param.OV10_WOW = 0 run_for(0.2, n) param.OV10_WOW = 1 cycle("il distacco lo scioglie", 1)
start("GROUND_HOT") hold(3.2) run_for(13, n) cycle("spento prima di 15 s", 1) start("GROUND_HOT") hold(1) N("IFF_CODE", 2/3) run_for(20, n) cycle("tenuto 1 s", 1) start("GROUND_HOT") hold(2.1) N("IFF_CODE", 2/3) run_for(16, n) cycle("tenuto 2 s basta", 0)
start("AIR_HOT") hold(3.2) run_for(16, n) cycle("in volo non vale", 1) start("GROUND_HOT") hold(3.2) run_for(16, n) param.OV10_BUS_PRI = 0 run_for(60, n) param.OV10_BUS_PRI = 1 run_for(0.1, n) is("IFF_CAUT", 0, "HOLD tiene anche se la corrente la toglie l'aereo")
start("GROUND_HOT") hold(3.2) run_for(16, n) N("IFF_CODE_P", 1) N("IFF_CODE", 0) is("IFF_CAUT", 1, "ZERO vince su HOLD") cycle("e resta azzerato", 1)
-- tasti
start("AIR_HOT") key("IffMasterNext") sw("IFF_MASTER", 0.75, "tasto avanti si ferma su NORM") for _, x in ipairs({ 0.5, 0.25, 0, 0 }) do key("IffMasterPrev") sw("IFF_MASTER", x, "tasto indietro") end for _, x in ipairs({ 0.25, 0.5, 0.75 }) do key("IffMasterNext") sw("IFF_MASTER", x, "tasto avanti") end
key("IffEmer") sw("IFF_MASTER", 1, "tasto EMER") sw("IFF_MASTER_P", 1, "tasto EMER") is("IFF_M3", 7700, "tasto EMER") key("IffEmer") sw("IFF_MASTER", 0.75, "tasto EMER di nuovo") sw("IFF_MASTER_P", 0, "tasto EMER di nuovo")
N("IFF_IDENT", 0) run_for(31, n) is("IFF_STATUS", 1, "IDENT finita") n.env.SetCommand(Keys.MicXmitOn, 1) run_for(0.2, n) is("IFF_STATUS", 1, "microfono con levetta su OUT: niente IDENT")
N("IFF_IDENT", -1) is("IFF_STATUS", 2, "microfono con levetta su MIC") run_for(35, n) is("IFF_STATUS", 2, "finche' si parla") n.env.SetCommand(Keys.MicXmitOff, 1) run_for(29, n) is("IFF_STATUS", 2, "29 s dopo") run_for(1.5, n) is("IFF_STATUS", 1, "poi basta") N("IFF_IDENT", 0)
key("IffIdentOn") sw("IFF_IDENT", 1, "tasto IDENT") is("IFF_STATUS", 2, "tasto IDENT") key("IffIdentOff") sw("IFF_IDENT", 0, "tasto IDENT lasciato") is("IFF_STATUS", 2, "e dura") key("IffMode4") sw("IFF_M4", 0, "tasto MODE 4") key("IffMode4") sw("IFF_M4", 1, "tasto MODE 4")
print("IFF: valori provati", count)
""")
for l in (out + "\n" + iff).splitlines():
    if l.startswith("ERR"): err.append(("radio: " if l in out else "IFF: ") + l.split("\t", 1)[1])
    elif l: print(l)
print("ELEMENTI %d, connettori %d, comandi %d" % (len(EL), len(pnt), len(CT)))
for e in err: print("ERRORE", e)
print("ERRORI", len(err))
sys.exit(1 if err else 0)
