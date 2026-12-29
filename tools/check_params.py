"""Ogni parametro dell'abitacolo letto da qualcuno (gauge() di mainpanel_init.lua, dispositivi Lua, pagine, DLL) deve avere chi lo scrive.
Non guarda il testo: i dispositivi girano con la lua.dll di DCS e tools/cockpit_stub.lua, la DLL compilata gira con la CockpitBase.dll finta
di fm/test.ps1; conta chi scrive davvero. Controlla anche che la DLL scriva tutto quello che il contratto, cap. 5, le assegna.
Uso: python tools/check_params.py [percorso della DLL]"""
import ctypes as C, os, pathlib, re, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dcs_lua import run, MOD
R = MOD.parent.parent
CS = MOD / "Cockpit/Scripts"
rd = lambda p: pathlib.Path(p).read_text(encoding="utf8")
code = lambda p: re.sub(r"--[^\n]*", "", rd(p))
err = []
# ---------------- Lua: chi legge e chi scrive, provando ogni comando e ogni tasto nelle tre partenze
stub = rd(R / "tools/cockpit_stub.lua")
for a, b in (("return param[n] end", "reads[n .. '|' .. name] = true return param[n] end"), ("param[n] = v end }", "param[n] = v wrote[n .. '|' .. name] = true end }"),
             ("local function handle(n)", "local function handle(n, name)"), ("env.get_param_handle = handle", "env.get_param_handle = function(n) return handle(n, name) end")):
    assert stub.count(a) == 1, a
    stub = stub.replace(a, b)
for a, b in (("n == 9 and world.radio_dev", "n >= 9 and n <= 12 and world.radio_dev"), ("assert(x >= 225e6 and x <= 399.95e6,", "assert(x >= 2e6 and x <= 399.95e6,")):      # una radio finta per tutte e quattro
    assert stub.count(a) == 1, a
    stub = stub.replace(a, b)
out = run("reads, wrote = {}, {} S = M .. 'Cockpit/Scripts/'\n" + stub + r'''
LockOn_Options = { script_path = S }
create_sound_host = function() return { create_sound = function() local on return { is_playing = function() return on end, play_continue = function() on = true end, play_once = function() end, stop = function() on = false end, update = function() end } end } end
dofile(S .. "controls.lua") dofile(S .. "command_defs.lua")
local list = controls
world.beacons = R .. "Mods/terrains/Caucasus/Beacons.lua"
for _, birth in ipairs({ "GROUND_COLD", "GROUND_HOT", "AIR_HOT" }) do
	reset()
	for _, r in ipairs(list) do elements_ok[3000 + r[1]] = true end
	for i = 1, 7 do world.stores[i] = { CLSID = "x", count = 4 } end
	local d = {}
	for _, q in ipairs({ { "SYS", "systems" }, { "UHF", "uhf_radio", "radio" }, { "NAV", "navcom" }, { "FLIR", "flir" }, { "WPN", "weapon_system", "weapon" }, { "CM", "countermeasures", "weapon" }, { "SND", "sound_system" } }) do
		local ok, v = pcall(device, q[1], "Systems/" .. q[2] .. ".lua", birth, q[3])
		if ok then d[#d + 1] = v else print("salto", q[1], v) end
	end
	local function live() for _, n in ipairs({ "FM_SYS", "BUS_BAT", "BUS_MAIN", "BUS_PRI", "BUS_SEC", "BUS_MON", "BUS_ACP", "BUS_ACM", "BUS_ARM" }) do param["OV10_" .. n] = 1 end param.OV10_WOW = birth == "AIR_HOT" and 0 or 1 end
	live() run_for(2, unpack(d))
	for _, r in ipairs(list) do for _, x in ipairs({ 1, 0.5, 0, -1, 0 }) do for _, q in ipairs(d) do if q.name == r[3] then q.env.SetCommand(3000 + r[1], x) end end end live() run_for(0.05, unpack(d)) end
	for _, k in pairs(Keys) do for _, q in ipairs(d) do if q.keys[k] then q.env.SetCommand(k, 1) end end end
	run_for(3, unpack(d))
	-- TACAN 16 a 20 miglia da Batumi, come in check_cockpit.py: la distanza si scrive solo con un segnale
	world.x, world.y, world.z = -355664.4 + 1852 * 20, 1500, 617386.8 live()
	for _, q in ipairs(d) do if q.name == "NAV" then for id, x in pairs({ TCN_TENS = 1/12, TCN_UNITS = 0.6, TCN_FUNC = 2/3 }) do q.env.SetCommand(device_commands[id], x) end run_for(190, q) end end
end
for k in pairs(reads) do print("r", (k:gsub("|", "\t"))) end
for k in pairs(wrote) do print("w", (k:gsub("|", "\t"))) end
''')
readers, writers = {}, {}
for l in out.splitlines():
    r = l.split("\t")
    if r[0] in "rw": (readers if r[0] == "r" else writers).setdefault(r[1], set()).add(r[2])
    else: err.append(l)
# le maniglie aperte ma mai lette in questa prova contano come lette
for p in CS.rglob("*.lua"):
    t = code(p)
    for n in re.findall(r'gauge\(\d+, "(OV10_\w+)"', t): readers.setdefault(n, set()).add("mainpanel_init")
    if p.parent.name in ("FLIR", "SIGHT", "Systems"):
        for n in re.findall(r'"(OV10_\w*[A-Z0-9])"(?!\s*\.\.)', t):
            if n not in writers: readers.setdefault(n, set()).add(p.stem)
# ---------------- DLL: valore finto in ogni parametro, un passo, e si guarda che cosa e' cambiato
cpp = re.sub(r"//[^\n]*", "", rd(R / "fm/src/ov10_fm.cpp"))
lamps = ["OV10_L_" + n for n in re.findall(r"X\((\w+)\)", re.search(r"define OV10_LAMPS.*?enum Lamp", rd(R / "fm/src/ov10_lights.h"), re.S)[0])]
dll_names = set(re.findall(r'"(OV10_\w*[A-Z0-9])"', cpp)) - {"OV10_FFB", "OV10_DMG_SEED", "OV10_PROVA_EVENTI"} | set(lamps)
contract = rd(R / "reference/dcs/07_contratto.md")
mine = set()                                         # "OV10_A_L, _R" = OV10_A_L e OV10_A_R; "OV10_OAT, _GMAX" = OV10_OAT e OV10_GMAX
GROUP = r"(OV10_(?:BUS|IDX|LT|RPM|TONE)_)\w+"
for cell in re.findall(r"^\| (OV10_[^|]*) \| DLL\b", contract.split("## 5. Parametri")[1].split("\n## 6")[0], re.M):
    head = "OV10_"
    for n in re.findall(r"\b(?:OV10)?_[A-Z0-9_]+", re.sub(r"\(.*?\)", "", cell)):
        if n.startswith("OV10"): g = re.match(GROUP, n); head = g[1] if g else "OV10_"; mine.add(n)
        else: mine.add(head + n[1:])
fake = R / "fm/obj/CockpitBase.dll"
if not fake.exists(): sys.exit("manca fm/obj/CockpitBase.dll: eseguire prima fm/test.ps1")
tmp = tempfile.mkdtemp(); os.environ["USERPROFILE"] = tmp; C.CDLL("ucrtbase")._putenv(f"USERPROFILE={tmp}".encode())
cb = C.CDLL(str(fake)); cb.fake_get.restype = C.c_double
args = [a for a in sys.argv[1:] if a != "-v"]
dll = C.CDLL(args[0] if args else str(MOD / "bin/OV10D_FM.dll"))
D, MARK = C.c_double, -12345.0
dll.ed_fm_set_internal_fuel(D(600)); dll.ed_fm_hot_start(); dll.ed_fm_simulate(D(.01))
every = set(readers) | set(writers) | dll_names | mine
for n in every: cb.fake_set(n.encode(), D(MARK))
dll.ed_fm_simulate(D(.01))
by_dll = {n for n in every if cb.fake_get(n.encode()) != MARK}
# radio.cpp compone i nomi: OV10_<radio>_<parola>
radio = rd(R / "fm/src/radio.cpp")
sets = re.findall(r'\{"(\w+)"\}', re.search(r"Set sets\[\] = \{(.*?)\};", radio)[1])
for n in {f"OV10_{s}_{w}" for s in sets for w in re.findall(r'open\(s\.name, "(\w+)"\)', radio)} | set(re.findall(r'get_handle\("(OV10_\w+)"\)', radio)): readers.setdefault(n, set()).add("radio.cpp")
for h, n in re.findall(r'(\w+) = get_handle\("(OV10_\w+)"\)', radio):
    if re.search(rf"\bwrite\((t\.|tcn\.|a\.|df\.)?{h},", radio): writers.setdefault(n, set()).add("radio.cpp")      # le risposte: OV10_VOICE
for n in dll_names - by_dll: readers.setdefault(n, set()).add("DLL")
for n in by_dll: writers.setdefault(n, set()).add("DLL")
# ---------------- confronto
if ".set(1)" in rd(R / "avionics/src/flir_camera.cpp"): writers.setdefault("OV10_FLIR_READY", set()).add("OV10_AV.dll")
for n in sorted(set(readers) - set(writers)): err.append(f"{n}: letto da {', '.join(sorted(readers[n]))}, non lo scrive nessuno")
for n in sorted(mine - by_dll): err.append(f"{n}: il contratto lo assegna alla DLL, che non lo scrive")
both = sorted(n for n in by_dll if writers[n] - {"DLL"})
for n in both: err.append(f"{n}: lo scrivono la DLL e {', '.join(sorted(writers[n] - {'DLL'}))}")
if "-v" in sys.argv: print(sorted(mine))
print(f"PARAMETRI letti {len(readers)}, scritti {len(writers)} (dalla DLL {len(by_dll)}), della DLL per contratto {len(mine)}")
for e in err: print("ERRORE", e)
print("ERRORI", len(err)); sys.exit(bool(err))
