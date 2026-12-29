"""Guasti nell'abitacolo (reference/dcs/08_danni.md, cap. 3 e 5), senza DCS. I dispositivi veri girano con la lua.dll di DCS e tools/cockpit_stub.lua:
  1. OV10_DMG_* assenti o illeggibili (nil) = abitacolo identico, parametro per parametro, a quello con tutto a zero;
  2. ogni guasto fa il suo effetto, solo quello, e riparato sparisce;
  3. la tabella Failures di OV-10D.lua ha gli id del contratto, una volta sola, con tutti i campi;
  4. se la DLL pubblica gia' OV10_DMG_*: avaria dell'editor -> DLL vera -> parametro -> dispositivo vero.
Uso: python -X utf8 tools/check_dmg_lua.py [percorso della DLL]. Il punto 4 vuole fm/obj/CockpitBase.dll, che fa fm/test.ps1."""
import ctypes, math, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dcs_lua import run, MOD
from dcs_module import load
R = MOD.parent.parent
rd = lambda p: pathlib.Path(p).read_text(encoding="utf8")
err = []
contract = rd(R / "reference/dcs/08_danni.md")
STUB = "S = M .. 'Cockpit/Scripts/'\n" + rd(R / "tools/cockpit_stub.lua") + r'''
LockOn_Options = { script_path = S }
dofile(S .. "command_defs.lua") dofile(S .. "controls.lua")
function check(c, t) if not c then print("ERR", t) else print("ok", t) end end
world.beacons = R .. "Mods/terrains/Caucasus/Beacons.lua"
LAU68 = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}"
function pod() return { CLSID = LAU68, count = 7, weapon = { level1 = 4, level2 = 7 } } end
function bomb() return { CLSID = "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}", count = 1, weapon = { level1 = 4, level2 = 5 } } end
-- in volo, tutto acceso, TACAN 16 a 20 miglia a nord di Batumi, prua est
function start(uhf)
	reset()
	for _, n in ipairs({ "FM_SYS", "BUS_BAT", "BUS_MAIN", "BUS_PRI", "BUS_SEC", "BUS_MON", "BUS_ACP", "BUS_ACM", "BUS_ARM" }) do param["OV10_" .. n] = 1 end
	param.OV10_WOW, param.OV10_HSI, world.wow, world.time = 0, 0.25, 0, 36930
	world.x, world.y, world.z = -355664.4 + 1852 * 20, 1500, 617386.8
	local d = {}
	if uhf then d.UHF = device("UHF", "Systems/uhf_radio.lua", "AIR_HOT", "radio") d[#d + 1] = d.UHF end
	for _, q in ipairs({ { "SYS", "systems" }, { "NAV", "navcom" }, { "FLIR", "flir" }, { "WPN", "weapon_system", "weapon" }, { "CM", "countermeasures", "weapon" } }) do
		d[q[1]] = device(q[1], "Systems/" .. q[2] .. ".lua", "AIR_HOT", q[3]) d[#d + 1] = d[q[1]] end
	function d.set(id, v) for _, r in ipairs(controls) do if r[2] == id then d[r[3]].env.SetCommand(3000 + r[1], v) end end end
	function d.key(n) d.WPN.env.SetCommand(Keys[n], 1) end
	function d.go(t) run_for(t, unpack(d)) end
	d.set("TCN_TENS", 1/12) d.set("TCN_UNITS", 0.6) d.set("TCN_FUNC", 2/3) d.set("FLIR_MODE", 0.4) d.set("MASTER_ARM", 1)
	return d
end
'''

# ------------------------------------------------ 1. senza parametri, o con parametri che rispondono nil, tutto come con gli zeri
TOUR = r'''
local d = start(true)
world.stores = { pod(), bomb(), bomb(), bomb(), pod(), pod(), pod() }
d.set("GUNS_L", 1) d.set("GUNS_R", 1) d.set("STA_1", 1) d.set("STA_2", -1) d.set("STA_5", 1) d.set("BOMB_ARM", 1) d.set("LASER_ENABLE", 1) d.set("LASER_ARM", 1)
local out = {}
step = function() param.OV10_HSI = (param.OV10_HSI + 0.0007) % 1 local t = {} for k, v in pairs(param) do if not k:find("^OV10_DMG_") then t[#t + 1] = k .. "=" .. string.format("%.12g", v) end end table.sort(t) out[#out + 1] = table.concat(t, " ") end
d.go(3) d.FLIR.env.SetCommand(Keys.LaserFireOn, 1) d.go(1) d.FLIR.env.SetCommand(Keys.LaserFireOff, 1) d.key("TriggerOn") d.go(1) d.key("TriggerOff") d.go(0.5)
d.key("PickleOn") d.go(1) d.key("PickleOff") d.set("FLIR_MODE", 0.6) d.go(3) d.set("COMP_SET", 1) d.go(1) d.set("COMP_SET", 0) d.key("JettisonStores") d.go(2)
step = nil
print(#out) print(table.concat(out, "\n")) print("chiamate " .. table.concat(calls, " | "))
'''
READ = "return { get = function() return param[n] end"
assert STUB.count(READ) == 1
blind = STUB.replace(READ, "return { get = function() if n:find('^OV10_DMG_') then return nil end return param[n] end")
void = blind.replace("then return nil end", "then return end")               # get() che non rende proprio niente
assert void != blind
zero, none = run(STUB + TOUR), run(blind + TOUR)
if zero != none or zero != run(void + TOUR): err.append("parametri OV10_DMG_* illeggibili: l'abitacolo cambia")
old = [l for l in zero.splitlines() if l.startswith("chiamate")][0]
for what in ("dispatch 84", "dispatch 85", "launch 1", "launch 2", "launch 5", "jett 7"):
    if what not in old: err.append(f"giro di prova sano: manca {what}")
print("SANO: %s passi, senza parametri e con parametri illeggibili sono uguali" % zero.splitlines()[0])

# ------------------------------------------------ 2. effetti, uno per volta, e riparazione
out = run(STUB + r'''
local d = start()
local function hit(n, v) param["OV10_DMG_" .. n] = v end
-- TACAN
d.go(5) local good = param.OV10_BDHI_2
check(param.OV10_BDHI_FLAG == 1 and math.abs(good - 0.25) < 0.005, "TACAN sano: agganciato")
hit("TACAN", 1) d.go(0.1) check(param.OV10_BDHI_FLAG == 0, "TACAN guasto: distanza coperta subito")
local a = param.OV10_BDHI_2 d.go(3) check(math.abs((param.OV10_BDHI_2 - a) % 1 - 0.25) < 0.01, "TACAN guasto: la lancetta gira, 90 gradi in 3 s")
local seen = false step = function() seen = seen or param.OV10_TCN_ID > 0 end d.go(35) step = nil check(not seen, "TACAN guasto: niente nominativo")
check(param.OV10_FLIR_VIDEO == 1, "TACAN guasto: il FLIR non ne risente")
hit("TACAN", 0) d.go(5) check(param.OV10_BDHI_FLAG == 1 and math.abs(param.OV10_BDHI_2 - good) < 0.005, "TACAN riparato")
-- bussola: la rosa la ferma la DLL (cap. 3), il Lua non la tocca e il rilevamento si legge giusto lo stesso
hit("COMPASS", 1) d.go(10) check(param.OV10_HSI == 0.25 and math.abs((param.OV10_BDHI_2 + param.OV10_HSI) % 1 - 0.5) < 0.005, "bussola guasta: il Lua non muove la rosa, il rilevamento TACAN letto sulla rosa resta 180") hit("COMPASS", 0)
-- FLIR: torretta, invertitore 3, giroscopio
local f = d.FLIR.env
d.set("LASER_ENABLE", 1) d.set("LASER_ARM", 1) d.set("FLIR_MODE", 0.8) d.set("FLIR_POS_AZ", 0.6) d.set("FLIR_POS_EL", 0.4) d.set("VIDEO_PWR", 1) d.go(8)
f.SetCommand(Keys.LaserFireOn, 1) d.go(0.2) check(param.OV10_FLIR_LASING == 1 and param.OV10_FLIR_VIDEO == 1 and param.OV10_FLIR_VIDEO_OBS == 1, "FLIR sano: immagine e laser")
hit("FLIR", 1) local az = param.OV10_FLIR_AZ d.set("FLIR_POS_AZ", 0.2) d.go(5)
check(param.OV10_FLIR_VIDEO == 0 and param.OV10_FLIR_VIDEO_OBS == 0 and param.OV10_FLIR_LASING == 0, "FLIR guasto: niente immagine nei due posti, niente laser")
check(param.OV10_FLIR_AZ == az and param.OV10_FLIR_NOTREADY == 1 and param.OV10_FLIR_MODE == 4, "FLIR guasto: torretta ferma, NOT READY, impianto ancora acceso")
hit("FLIR", 0) d.go(5) check(param.OV10_FLIR_VIDEO == 1 and math.abs(param.OV10_FLIR_AZ + 120) < 0.1 and param.OV10_FLIR_NOTREADY == 0, "FLIR riparato: torna a puntare")
f.SetCommand(Keys.LaserFireOff, 1) hit("INV3", 1) d.go(1)
check(param.OV10_FLIR_VIDEO == 0 and param.OV10_FLIR_MODE == 0 and param.OV10_FLIR_NOTREADY == 0 and param.OV10_FLIR_ARM == 0, "invertitore 3 guasto: FLIR senza corrente")
check(param.OV10_BDHI_FLAG == 1, "invertitore 3 guasto: il TACAN resta") hit("INV3", 0) d.go(20) check(param.OV10_FLIR_VIDEO == 1, "invertitore 3 riparato")
local function sweep() d.set("FLIR_MODE", 0.4) d.go(0.1) d.set("FLIR_MODE", 0.6) d.go(0.5) local z = param.OV10_FLIR_EL world.x = world.x + 300 d.go(0.2) world.x = world.x - 300 return math.abs(param.OV10_FLIR_EL - z) + 0 end
d.set("FLIR_POS_AZ", 0.5) d.set("FLIR_POS_EL", 0.45) d.set("FLIR_MODE", 0.8) d.go(6)
local ok1 = sweep() d.go(0.2) hit("GYRO", 1) local bad1 = sweep() check(ok1 > 0.5 and bad1 == 0, string.format("giroscopio MD-1: CPTRTRK segue il punto da sano (%.1f gradi), non da guasto", ok1)) hit("GYRO", 0)
-- armi
local function load_all() world.stores = { pod(), bomb(), bomb(), bomb(), pod(), pod(), pod() } calls = {} end
d.set("BOMB_ARM", 1) for _, s in ipairs({ "STA_1", "STA_5", "STA_LW", "STA_RW" }) do d.set(s, 1) end for _, s in ipairs({ "STA_2", "STA_3", "STA_4" }) do d.set(s, -1) end
hit("GUN_L", 1) load_all() d.key("PickleOn") d.go(1) d.key("PickleOff")
check(count_calls("launch 1") == 0 and count_calls("launch 2") == 0, "sponsone sinistro colpito: stazioni 1 e 2 mute")
check(count_calls("launch 3") == 1 and count_calls("launch 4") == 1 and count_calls("launch 5") == 7 and count_calls("launch 6") == 7 and count_calls("launch 7") == 7, "le altre cinque sparano")
load_all() d.key("JettisonStores") d.go(0.5) check(count_calls("jett") == 3 and count_calls("launch 3") == 1 and count_calls("launch 4") == 1 and world.stores[1] and world.stores[2], "STORES EMER REL: restano 1 e 2")
d.key("EmerJettHandle") d.go(0.2) check(not world.stores[1] and not world.stores[2], "EMER ST JETT, meccanico, le sgancia") d.key("EmerJettHandle")
local function burst() calls = {} d.key("TriggerOn") d.go(0.3) d.key("TriggerOff") d.go(0.2) return count_calls("dispatch 84") end
d.set("GUNS_L", 1) d.set("GUNS_R", 0) check(burst() == 0, "cannoni: pronto solo il lato colpito, niente fuoco")
d.set("GUNS_R", 1) check(burst() == 1, "cannoni: l'altro lato pronto spara")
calls = {} d.key("TriggerOn") d.go(0.2) hit("GUN_R", 1) d.go(0.2) check(count_calls("dispatch 85") == 1, "colpito anche l'altro durante la raffica: smette") d.key("TriggerOff")
load_all() d.key("PickleOn") d.go(1) d.key("PickleOff") check(count_calls("launch [1245]") == 0 and count_calls("launch 3") == 1, "tutti e due: resta la 3 e l'ala")
hit("GUN_L", 0) hit("GUN_R", 0) load_all() d.key("PickleOn") d.go(1) d.key("PickleOff") check(count_calls("launch 1") == 7 and burst() == 1, "sponsoni riparati")
-- radio vera (oggi spenta in controls.lua: qui si accende il dispositivo da solo)
d = start(true) d.set("UHF_FUNC", 1/3) d.set("UHF_MODE", 0.5) d.go(1) check(world.radio.on == true, "UHF sana: accesa")
local digits = param.OV10_UHF_D1 hit("UHF", 1) d.go(0.3) check(world.radio.on == false and param.OV10_UHF_D1 == digits, "UHF guasta: muta, le cifre restano")
hit("UHF", 0) d.go(0.3) check(world.radio.on == true, "UHF riparata")
''')
n = 0
for l in out.splitlines():
    k, _, t = l.partition("\t")
    if k == "ERR": err.append(t)
    elif k == "ok": n += 1; "-v" in sys.argv and print("ok  ", t)
print("EFFETTI: prove riuscite", n)

# ------------------------------------------------ 3. avarie dell'editor
five = contract.split("## 5.")[1].split("\n## 6")[0]
want = set(re.findall(r"`([A-Z][A-Z0-9_]+)`", five))
d, _w = load()
rows = {}
for k, v in d.items():
    m = re.match(r"aircraft\.Failures\.(\d+)\.(\w+)$", k)
    if m: rows.setdefault(int(m[1]), {})[m[2]] = v
ids = [r.get("id") for r in rows.values()]
if len(ids) != len(set(ids)): err.append("Failures: id doppi")
if set(ids) != want: err.append(f"Failures: mancano {sorted(want - set(ids))}, in piu' {sorted(set(ids) - want)}")
labels = [r.get("label") for r in rows.values()]
if len(labels) != len(set(labels)): err.append("Failures: etichette doppie")
for r in rows.values():
    if set(r) != {"id", "label", "enable", "hh", "mm", "mmint", "prob"} or not r["label"].isascii(): err.append(f"Failures: voce {r}")
print(f"AVARIE: {len(ids)} voci, {len(want)} nel contratto")

# ------------------------------------------------ 4. con la DLL vera: si riusa il banco di fm/test/cold_start.py, senza le sue prove
args = [a for a in sys.argv[1:] if a != "-v"]
path = pathlib.Path(args[0] if args else MOD / "bin/OV10D_FM.dll")
pub = {m.decode() for m in re.findall(rb"OV10_DMG_\w+", path.read_bytes())}
read = {"OV10_DMG_" + x for p in (MOD / "Cockpit/Scripts/Systems").glob("*.lua") for x in re.findall(r'broken\("(\w+)"\)', re.sub(r"--[^\n]*", "", rd(p)))} | {"OV10_DMG_GUN_L", "OV10_DMG_GUN_R"}
if not pub: print("DLL: non pubblica ancora OV10_DMG_*, catena avaria -> DLL -> dispositivo NON PROVATA")
elif not (R / "fm/obj/CockpitBase.dll").exists(): err.append("manca fm/obj/CockpitBase.dll: eseguire prima fm/test.ps1")
else:
    if read - pub: err.append(f"letti dal Lua ma non pubblicati dalla DLL: {sorted(read - pub)}")
    src = rd(R / "fm/test/cold_start.py"); cut = src.index('\nf = Flight("GROUND_COLD")')
    sys.argv = ["cold_start.py", str(path)]
    G = {"__file__": str(R / "fm/test/cold_start.py"), "__name__": "banco"}
    exec(compile(src[:cut], "cold_start.py", "exec"), G)
    dll, par = G["dll"], G["par"]
    dll.ed_fm_on_planned_failure.argtypes = [ctypes.c_char_p]
    for i in sorted(want):                                            # un volo per avaria: non deve cadere niente
        f = G["Flight"]("AIR_HOT"); f.run(1); dll.ed_fm_on_planned_failure(i.encode()); f.run(1)
        hot = sorted(p[9:] for p in pub if par(p[5:]) > .5)
        if "OV10_DMG_" + i in pub and hot != [i]: err.append(f"avaria {i}: la DLL accende {hot}")
        if i == "INV3" and par("FLIR_MODE") != 0: err.append("avaria INV3: il FLIR resta acceso")
        if i == "FLIR" and par("FLIR_VIDEO") != 0: err.append("avaria FLIR: immagine ancora li'")
        if i == "COMPASS":                                            # virata a guasto in corso: la rosa resta dov'era, riparata torna in pari
            def yaw(deg): a = [0.0] * 20; a[3] = 100.0; a[15] = -math.radians(deg); G["call"]("set_current_state_body_axis", *a); f.run(1)
            was = par("HSI"); yaw(120); still = par("HSI"); dll.ed_fm_repair(); f.run(1)
            if still != was or abs(par("HSI") * 360 - 120) > .5: err.append(f"avaria COMPASS: rosa {was * 360:.1f} -> {still * 360:.1f}, riparata {par('HSI') * 360:.1f} con prua 120")
        dll.ed_fm_repair(); f.run(1); left = sorted(p[9:] for p in pub if par(p[5:]) > 0 and p != "OV10_DMG_SEED")
        if left: err.append(f"avaria {i}: dopo la riparazione restano {left}")
        f.end()
    print(f"DLL: {len(want)} avarie provate su {path.name}, parametri pubblicati {len(pub)}")
for e in err: print("ERRORE", e)
print("ERRORI", len(err)); sys.exit(bool(err))
