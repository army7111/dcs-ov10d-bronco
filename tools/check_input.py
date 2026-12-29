"""Carica i profili dei comandi come fa DCS (Scripts/Input/Data.lua) insieme ai file comuni veri e controlla:
conflitti di tasti, comandi inesistenti, voci doppie, tasti del contratto (cap. 4) e levette (par. 3.2) mancanti.
Uso: python tools/check_input.py"""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dcs_lua import run, DCS

LUA = r'''
local DA = assert(loadfile(R.."Scripts/Input/DefaultAssignments.lua"))() or default_assignments
local used = {}
local function load(file, folder, dev)
	local f = assert(loadfile(file))
	local env = {folder = folder, filename = file, deviceName = dev, _ = function(s) return s end}
	env.external_profile = function(fn, fl)
		if not fn:match("^%a:") then fn = R..fn end
		return load(fn, fl or folder, dev) end
	env.join = function(to, from) for _, v in ipairs(from) do table.insert(to, v) end return to end
	env.ignore_features = function() end
	env.defaultFFB = function() return {ignore = true} end
	env.defaultDeviceAssignmentFor = function(n, fb)
		local a = DA and DA[dev] and DA[dev][n] or (dev ~= "Keyboard" and DA and DA.default[n]) or nil
		if type(a) == "string" then return {{key = a}} end
		if a then return {a} end
		return fb and {{key = fb}} or nil end
	setmetatable(env, {__index = function(_, n)
		if _G[n] ~= nil then return _G[n] end
		if n:match("^[iI]Command") then used[n] = file; return n end end})
	setfenv(f, env)
	return f()
end
for _, dev in ipairs{"Keyboard", "Joystick"} do
	local dir = M.."Input/OV-10D/"..dev:lower().."/"
	local res = load(dir.."default.lua", dir, dev)
	for i, c in ipairs(res.keyCommands) do
		local cb = {}
		for _, k in ipairs(c.combos or {}) do local r = {} for _, m in ipairs(k.reformers or {}) do r[#r+1] = m end table.sort(r) cb[#cb+1] = table.concat(r, "+").."|"..k.key end
		print(table.concat({"K", dev, tostring(c.name), tostring(c.down or c.pressed), tostring(c.up), tostring(c.cockpit_device_id), tostring(c.value_down), table.concat(cb, " "),
			tostring(type(c.category) == "table" and c.category[1] or c.category)}, "\t"))
	end
	for i, c in ipairs(res.axisCommands or {}) do print(table.concat({"A", dev, tostring(c.name), tostring(c.action), tostring(c.cockpit_device_id)}, "\t")) end
end
for n, f in pairs(used) do if f:find("OV-10D", 1, true) then print("I\t"..n) end end
for n, v in pairs(Keys) do print("N\t"..n.."\t"..v) end
'''
rows = [l.split("\t") for l in run(LUA).splitlines()]
bad = 0
def err(*a):
    global bad; bad += 1; print("ERRORE", *a)
keys = {int(r[2]): r[1] for r in rows if r[0] == "N"}
contract = (pathlib.Path(__file__).parent.parent / "reference/dcs/07_contratto.md").read_text(encoding="utf-8")
sec = contract[contract.index("### 3.2"):contract.index("### 3.3")]
sw = {}
for m in re.finditer(r"^\| (\d{3}) \| (\w+) \| (\w+) \| (\d{4}) \| (\S+) \| (.*?) \|", sec, re.M):
    sw[int(m[4])] = (m[2], {"SYS": 3, "WPN": 1, "FLIR": 2, "NAV": 4, "CM": 5}[m[3]], m[5], m[6])
# radio e interfono: "| 505-509 | RFM1_MHZ, ... | come 500-504 |"; i nomi OV10_ sono parametri, non levette. Il volume dei pomelli ICS e' scritto "ICS_INT_V .. ICS_MSL_V"
MON = "INT UHF VHF1 HF HM VHF2 TCN MSL".split()
for a, ids, t in re.findall(r"^\| ([\d, -]+) \| ([^|]+) \| ([^|]+) \|", contract.split("### Aggiunte RADIO")[1], re.M):      # anche l'IFF, che sta dopo
    if "OV10_" in ids or not ids.strip(): continue
    first = int(re.match(r"\d+", a)[0])
    for k, i in enumerate([f"ICS_{m}_V" for m in MON] if ".." in ids else ids.split(", ")): sw[3000 + first + k] = (i.strip(), 4, t.split(",")[0], "")
# Una voce per azione. Queste erano doppie: la stessa cosa la fa gia' un'altra voce
SENZA_VOCE = {"Flaps0": "FLAP lever - UP", "Flaps20": "FLAP lever - T/O", "Flaps40": "FLAP lever - DOWN", "IffIdentOn": "IFF IDENT switch - IDENT (hold)", "IffIdentOff": "IFF IDENT switch - IDENT (hold)"}
def azione(nome):
    """il nome senza quello che non cambia l'azione: note fra parentesi, PRESS, maiuscole, segni"""
    if "(special)" in nome: return nome
    n = re.sub(r"\((?:hold|[^()]*(?:only|first|chaff|stores)[^()]*)\)|- PRESS\b", "", nome)
    return re.sub(r"[^a-z0-9+<>/.%&-]+", " ", n.lower().replace(" - ", " ")).strip()
assi = [r for r in rows if r[0] == "A" and r[1] == "Joystick"]
for i in (2, 3):
    v = [(r[i], r[4]) if i == 3 else r[i].lower() for r in assi]
    for x in {x for x in v if v.count(x) > 1}: err("asse doppio", x)
for dev in ("Keyboard", "Joystick"):
    nomi = {r[2] for r in rows if r[0] == "K" and r[1] == dev}
    for n, v in SENZA_VOCE.items():
        if v not in nomi: err(dev, "manca la voce che sostituisce", n, v)
    k = [r for r in rows if r[0] == "K" and r[1] == dev]
    combos, names, atti = {}, {}, {}
    for r in k:
        for c in r[7].split(" ") if r[7] else []: combos.setdefault(c, []).append(r[2])
        names.setdefault(azione(r[2]), []).append(r)
        if r[8] != "Special For Joystick": atti.setdefault((r[3], r[5], r[6]), []).append(r[2])
        elif dev == "Keyboard": err(dev, "levetta da joystick fra i tasti", r[2])
    dup = {c: n for c, n in combos.items() if len(n) > 1}
    for c, n in dup.items(): err(dev, "combinazione doppia", c, n)
    ours = [r for r in k if r[3].isdigit() and 3000 <= int(r[3]) < 20000 and r[5] not in ("0", "100")]   # 0 e 100: torcia e kneeboard di DCS
    for v in names.values():        # senza guardare la categoria: chi cerca un comando le vede tutte insieme
        if len(v) > 1: err(dev, "voce doppia", " = ".join(f"{x[2]} [{x[8]}]" for x in v))
    for v in atti.values():
        if len(v) > 1: err(dev, "stesso comando due volte", v)
    for r in k:
        if r[3] == "nil": err(dev, "comando nil", r[2])
    have = {int(x) for r in k for x in (r[3], r[4]) if x.isdigit()}
    axes = {int(r[3]): r[4] for r in rows if r[0] == "A" and r[3].isdigit()}
    for n, d in axes.items():
        if n not in keys or d != ("2" if keys[n].startswith("Flir") else "3"): err("asse senza numero o dispositivo", n, d)
    have |= set(axes)
    for n, name in sorted(keys.items()):
        if n not in have and name not in SENZA_VOCE: err(dev, "tasto del contratto senza voce", n, name)
    for r in ours:
        n = int(r[3])
        if n < 4000:
            # levetta a molla: il lato a molla risponde solo a 3400 + argomento, l'altro solo a 3000 + argomento. Col comando sbagliato il tasto non fa niente
            base = n - 400 if n not in sw and n - 400 in sw else n
            lato = {"S+": 1, "S-": -1, "S3": -1}.get(sw[base][2]) if base in sw else None
            if (n != base) != (lato is not None and r[6] not in ("nil", "0") and float(r[6]) == lato): err(dev, "levetta a molla col comando dell'altro lato", n, r[6], r[2])
            have.add(base); n = base
            if n not in sw: err(dev, "levetta fuori contratto", n, r[2])
            elif str(sw[n][1]) != r[5]: err(dev, "dispositivo sbagliato", n, r[2], r[5])
    miss = [f"{v[0]}({v[2]})" for n, v in sorted(sw.items()) if n not in have]
    print(f"{dev}: {len(k)} voci, {sum(bool(r[7]) for r in k)} con combinazione, {len(dup)} conflitti; levette senza voce: {' '.join(miss)}")
sec4 = contract[contract.index("### 4.2"):contract.index("### 4.3")]
for n, name in re.findall(r"^\| (10\d{3}) \| (\w+) \|", sec4, re.M):
    if keys.get(int(n)) != name: err("command_defs.lua diverso dal contratto", n, name, keys.get(int(n)))
blob = "".join(p.read_text(encoding="utf-8", errors="ignore") for d in ("Config/Input", "Mods/aircraft/TF-51D/Input", "Mods/aircraft/F-15C/Input",
        "Mods/aircraft/A-10A/Input", "Mods/aircraft/Su-25T/Input", "Mods/aircraft/A-10C/Input", "Mods/aircraft/F-5E/Input", "Mods/aircraft/C130J/Input", "Mods/aircraft/MB-339/Input", "Mods/aircraft/C-101/Input")
        for p in (DCS / d).rglob("*.lua"))
for r in rows:
    if r[0] == "I" and not re.search(r"\b" + r[1] + r"\b", blob): err("iCommand non trovato nei file ufficiali", r[1])
auto = {r[2]: r[7] for r in rows if r[0] == "K" and r[1] == "Keyboard"}
if "LWin|Home" not in auto.get("Start both engines", "") or "LWin|End" not in auto.get("Stop both engines", ""): err("avviamento e arresto automatici senza LWin+Home / LWin+End")
print("tutto a posto" if not bad else f"{bad} errori"); sys.exit(bool(bad))
