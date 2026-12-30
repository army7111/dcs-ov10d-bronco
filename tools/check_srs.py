"""Prova del supporto a SRS senza DCS: mod/OV-10D/SRS/autoload.lua vero, con la lua.dll di DCS e dispositivi finti, comandati con i nomi del contratto.
    python -X utf8 tools/check_srs.py        codice d'uscita 1 se qualcosa non va
Se SRS e' installato, le stesse prove passano anche dal suo DCS-SimpleRadioStandalone.lua vero: trova il plugin nella cartella della mod, lo carica,
lo chiama e spedisce il pacchetto JSON che qui si legge al posto del programma di SRS. SRS_DIR = cartella Scripts di DCS-SRS, se non e' quella solita."""
import os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dcs_lua import run, MOD, DCS
rd = lambda p: pathlib.Path(p).read_text(encoding="utf8")
ROOT, bad = MOD.parent.parent, 0
def ok(c, *a):
    global bad; bad += not c; print("ok    " if c else "ERRORE", *a)

# ---------------- argomenti e dispositivi: dal contratto, non dal plugin
contract, ID = rd(ROOT / "reference/dcs/07_contratto.md"), {}
sec = contract.split("### Aggiunte RADIO (28/12/2026)")[1].split("\n### ")[0]
for a, b, names in re.findall(r"^\| (\d+)(?:-(\d+)|, \d+)? \| ([^|]+?) \|", sec, re.M):
    n = names.split(", ")
    if ".." in names: n = [x + "_V" for x in ICS] if a == "553" else []
    if a == "545": ICS = n
    for i, x in enumerate(n): ID[x] = int(a) + i
for a, x in re.findall(r"^\| (\d+) \| (UHF_\w+) \| NAV \|", contract, re.M): ID[x] = int(a)
DEV = {n: int(i) for i, n in re.findall(r"\*\*(\d+)\*\* (\w+_RADIO)", sec)} | {"UHF_RADIO": 9}
ID = {k: v for k, v in ID.items() if not k.startswith("OV10_")}
ok(len(ID) == 53 and DEV == {"UHF_RADIO": 9, "FM1_RADIO": 10, "FM2_RADIO": 11, "HF_RADIO": 12}, f"contratto: {len(ID)} comandi delle radio, dispositivi {DEV}")
cs = MOD / "Cockpit/Scripts"
real = run("dofile(M .. 'Cockpit/Scripts/devices.lua') for k, v in pairs(devices) do print('d', k, v) end dofile(M .. 'Cockpit/Scripts/controls.lua') for _, r in ipairs(controls) do print('c', r[2], r[1]) end")
real = [l.split("\t") for l in real.splitlines()]
for kind, want, what in (("d", DEV, "devices.lua"), ("c", ID, "controls.lua")):
    got = {k: int(v) for t, k, v in real if t == kind}; miss = [k for k in want if k not in got]
    ok(all(got.get(k, v) == v for k, v in want.items()), f"{what}: stessi numeri del contratto" + (f" (non ancora presenti: {len(miss)})" if miss else ""))

# ---------------- banco: abitacolo finto e prove, uguali nei due giri
BENCH = r'''
local W, D, P = {}, {}, {}            -- argomenti, dispositivi, parametri
local unit, panel, eng = "OV-10D-Open", true, 98
local function radio(hz, on) return { is_on = function() return on ~= false end, get_frequency = function() return hz end } end
GetDevice = function(n) if n == 0 then return panel and { get_argument_value = function(_, a) return W[a] or 0 end } or nil end return D[n] end
get_param_handle = function(n) return { get = function() return P[n] or 0 end } end
LoGetEngineInfo = function() return { RPM = { left = eng, right = eng } } end
log = { INFO = 1, ERROR = 2, DEBUG = 3, TRACE = 4 } local errors = {}
log.write = function(_, level, s) if level == log.ERROR then errors[#errors + 1] = s end end
local function set(t) for k, v in pairs(t) do W[assert(ID[k], k)] = v end end
local function hot()                  -- partenza a caldo, valori del contratto
	W, P, unit, panel, eng = {}, {}, "OV-10D-Open", true, 98
	set { UHF_MHZ10 = 8/17, UHF_MHZ1 = .5, UHF_MODE = .5, UHF_FUNC = 1/3, UHF_VOL = .5, FM1_MODE = 1/3, FM1_VOL = .5, RFM1_MODE = 1/3, RFM1_VOL = .5, FM2_MODE = 1/3, FM2_VOL = .5,
		HF_MHZ = 1/27, HF_K100 = .9, HF_MODE = 3/5, HF_SENS = .5, ICS_XMIT = 1/4, ICS_VOL = .8 }
	for _, k in ipairs { "INT", "UHF", "VHF1", "HF", "HM", "VHF2", "TCN", "MSL" } do set { ["ICS_" .. k] = k == "HM" and 0 or 1, ["ICS_" .. k .. "_V"] = .8 } end
	D = { [DEV.UHF_RADIO] = radio(305.8e6), [DEV.FM1_RADIO] = radio(30.05e6), [DEV.FM2_RADIO] = radio(41.5e6), [DEV.HF_RADIO] = radio(3.9e6) }
end
local function ok(c, text) print((c and "ok     " or "ERRORE ") .. TITLE .. text) end
local function near(a, b) return type(a) == "number" and math.abs(a - b) < .001 end
local function F(d) local t = {} for i = 1, 5 do t[i] = d.radios[i].freq end return table.concat(t, " ") end
local function V(d) local t = {} for i = 1, 5 do t[i] = string.format("%.3f", d.radios[i].volume) end return table.concat(t, " ") end
local function is(got, want, text) ok(got == want, text .. ": " .. tostring(got) .. (got == want and "" or "  atteso " .. tostring(want))) end
local globals = {} for k in pairs(_G) do globals[k] = true end

local function tests(step)
	hot() local d = step()
	is(F(d), "100 305800000 30050000 41500000 3900000", "a caldo, frequenze dai dispositivi")
	is(d.radios[1].modulation .. d.radios[2].modulation .. d.radios[3].modulation .. d.radios[4].modulation .. d.radios[5].modulation .. d.radios[6].modulation, "201103", "modulazioni: INT, AM, FM, FM, AM, la sesta spenta")
	is(V(d), "1.000 0.500 0.500 0.500 0.500", "volumi a caldo")
	ok(d.control == 1 and d.ptt == false and d.selected == 1 and not d.intercomHotMic and d.capabilities.dcsRadioSwitch and d.capabilities.intercomHotMic and d.capabilities.dcsPtt, "comanda l'abitacolo, UHF scelta, microfono lasciato")
	hot() set { ICS_XMIT = 1 } P.OV10_MIC = 1 d = step() ok(d.ptt == true and d.selected == 3, "microfono su XMIT: parla sulla FM 2") P.OV10_MIC = 2 d = step() ok(d.ptt == true and d.selected == 0, "microfono su ICS: interfono")
	set { ICS_XMIT = 0 } P.OV10_MIC = 1 d = step() ok(d.ptt == true and d.selected == 0, "XMIT con manopola su INT: interfono") P.OV10_MIC = 0 ok(step().ptt == false, "microfono lasciato") hot() d = step()
	ok(d.radios[2].secFreq == 0 and d.radios[2].channel == -1 and d.radios[2].model == "arc51" and d.radios[4].model == "arc131" and not d.radios[3].retransmit, "T/R in MAN: niente guardia, canale, ritrasmissione")
	ok(d.ambient.abType == "a29" and near(d.ambient.vol, .2), "rumore di cabina a29") AMBIENT = d.ambient.abType
	W[38] = .9 is(step().ambient.vol, .35, "porta aperta, rumore piu' forte") eng = 0 is(step().ambient.vol, 0, "motori fermi, niente rumore")

	hot() for i = 9, 12 do D[i] = radio(300e6, false) end d = step()
	is(F(d), "100 1 1 1 1", "tutte spente")
	set { UHF_FUNC = 2/3, UHF_MODE = 0 } d = step() ok(d.radios[2].secFreq == 0 and d.radios[2].channel == -1, "UHF spenta: niente guardia ne' canale")
	hot() D[10] = radio(0) D[11] = radio(0/0) D[12] = radio("x") is(F(step()), "100 305800000 1 1 1", "frequenze impossibili dal dispositivo = spenta")
	hot() D[9] = radio(251000013.7) D[12] = radio(28123000.4) is(F(step()), "100 251000000 30050000 41500000 28123000", "arrotondamento a 1 kHz")

	-- senza dispositivi: le manopole
	hot() D = {} is(F(step()), "100 305000000 30000000 30000000 3900000", "senza dispositivi, dalle manopole")
	set { UHF_MHZ10 = 17/17, UHF_MHZ1 = .9, UHF_KHZ = 1, FM1_MHZ = 1, FM1_KHZ = 1, FM2_MHZ10 = 1, FM2_MHZ1 = .5, FM2_KHZ100 = .9, FM2_KHZ50 = 1, HF_MHZ = 1, HF_K10 = .9, HF_K1 = .9 }
	is(F(step()), "100 399950000 75950000 75950000 29999000", "manopole in fondo")
	set { UHF_MHZ10 = 0, UHF_MHZ1 = .4, HF_MODE = 4/5 } is(F(step()), "100 1 75950000 75950000 1", "UHF sotto 225 e HF in DATA: niente")
	set { UHF_MODE = 1 } is(step().radios[2].freq, 243e6, "GD XMIT")
	set { UHF_MODE = 0, UHF_PRESET = 6/19 } d = step() is(d.radios[2].freq .. " " .. d.radios[2].channel, "257000000 7", "PRESET, canale 7")
	set { FM_CMD = 1, RFM1_MHZ = 10/45, RFM1_VOL = .25 } d = step() ok(d.radios[3].freq == 40e6 and near(d.radios[3].volume, .25), "n. 1 comandato da dietro")
	set { RFM_CMD = 1 } is(step().radios[3].freq, 75.95e6, "TAKE CMD di nuovo uguali: torna davanti")
	set { UHF_FUNC = 0, FM1_MODE = 0, FM2_MODE = 0, HF_MODE = 0 } is(F(step()), "100 1 1 1 1", "manopole su OFF")
	hot() D = {} P = { OV10_FM_SYS = 1, OV10_BUS_MAIN = 1 } is(F(step()), "100 1 1 1 1", "sola barra MAIN")
	P.OV10_BUS_SEC = 1 is(F(step()), "100 305000000 30000000 30000000 1", "MAIN e SECONDARY: manca la HF")
	P.OV10_BUS_MON = 1 is(step().radios[5].freq, 1, "HF senza la corrente alternata")
	P.OV10_BUS_ACM = 1 is(F(step()), "100 305000000 30000000 30000000 3900000", "tutte le barre")
	P.OV10_BUS_MAIN = 0 d = step() ok(d.selected == -1 and d.radios[1].modulation == 3 and V(d) == "0.000 0.000 0.000 0.000 0.000", "senza MAIN l'interfono e' muto")

	hot() for f, g in pairs { [0] = 0, [1/3] = 0, [2/3] = 243e6, [1] = 0 } do set { UHF_FUNC = f } is(step().radios[2].secFreq, g, string.format("guardia con la funzione a %.2f", f)) end
	set { UHF_MODE = 0 } for _, c in ipairs { 1, 10, 20 } do set { UHF_PRESET = (c - 1) / 19 } is(step().radios[2].channel, c, "canale mostrato in PRESET") end

	-- selettore: numero di SRS, e l'apparato scelto si sente a pomello premuto
	for i, w in ipairs { { 0, 1 }, { 1, 2 }, { 2, 3 }, { 4, 5 }, { 3, 4 } } do
		hot() set { ICS_XMIT = (i - 1) / 4, ICS_INT = 0, ICS_UHF = 0, ICS_VHF1 = 0, ICS_HF = 0, ICS_VHF2 = 0 } d = step()
		local only = true for k = 1, 5 do only = only and (d.radios[k].volume > 0) == (k == w[2]) end
		ok(d.selected == w[1] and only, "ICS_XMIT " .. (i - 1) .. " = radio " .. tostring(d.selected) .. " (" .. d.radios[w[2]].name .. "), pomelli premuti: si sente solo lei")
	end
	hot() set { UHF_VOL = 1, ICS_UHF_V = .4, FM1_VOL = 1, ICS_VHF1_V = 1, FM2_VOL = 0, HF_SENS = .2 } is(V(step()), "1.000 0.500 1.000 0.000 0.200", "volumi: apparato x pomello, tetto a 1")
	set { ICS_VOL = .4 } is(V(step()), "0.500 0.250 0.625 0.000 0.100", "volume generale a meta'")
	hot() set { ICS_INT = 0 } is(step().radios[1].volume, 0, "INT premuto") set { ICS_HM = 1, ICS_HM_V = .4 } is(step().radios[1].volume, .5, "ascolto da HM")
	is(step().intercomHotMic, false, "HOT MIKE premuto") set { ICS_HOT = 1 } is(step().intercomHotMic, true, "HOT MIKE tirato")

	-- IFF: i valori li da' Systems/iff_panel.lua (provato da check_cockpit.py); qui che arrivino a SRS come li vuole
	local function X(d) local x = d.iff return table.concat({ x.status, x.mode1, x.mode2, x.mode3, tostring(x.mode4), x.control, tostring(x.expansion), x.mic }, " ") .. (d.capabilities.dcsIFF and " cabina" or " SRS") end
	local function iff(t) hot() P.OV10_IFF_ON = 1 for k, v in pairs({ STATUS = 1, M1 = 0, M2 = 0, M3 = 1200, M4 = 0, MIC = -1 }) do P["OV10_IFF_" .. k] = t[k] or v end return X(step()) end
	hot() is(X(step()), "0 0 -1 0 false 1 false -1 SRS", "IFF: senza pannello restano i valori di SRS")
	is(iff {}, "1 0 0 1200 false 0 false -1 cabina", "IFF alla nascita") is(iff { STATUS = 0 }, "0 0 0 1200 false 0 false -1 cabina", "IFF in STBY") is(iff { M3 = 7700 }, "1 0 0 7700 false 0 false -1 cabina", "IFF in emergenza")
	is(iff { STATUS = 2, MIC = 1 }, "2 0 0 1200 false 0 false 1 cabina", "IFF IDENT, e microfono sulla UHF") is(iff { M1 = 73, M2 = -1, M3 = -1, M4 = 1 }, "1 73 -1 -1 true 0 false -1 cabina", "IFF modi spenti e modo 4")
	-- MIC conta le radio come "selected": il numero di iff_panel.lua deve essere la radio che SRS da' per scelta
	local mic = {} for _, x in ipairs { 1, 2, 3, 4 } do hot() set { ICS_XMIT = x / 4 } mic[#mic + 1] = step().selected end is(table.concat(mic, ","), MIC, "numeri di radio uguali a quelli di iff_panel.lua")

	-- ritrasmissione
	local function rt(t) hot() set { FM1_MODE = 2/3, FM2_MODE = 2/3 } if t then t() end local d = step() 
		local s = "" for i = 2, 5 do s = s .. d.radios[i].rtMode .. (d.radios[i].retransmit and "R " or " ") end return s end        -- modo di ogni radio, R = ritrasmette
	local yes, no = "2 0R 0R 2 ", "2 0 0 2 "
	is(rt(), yes, "RETRAN: su tutte e due, 11.45 MHz di distanza")
	is(rt(function() D[11] = radio(35.05e6) end), yes, "RETRAN: a 5 MHz giusti") is(rt(function() D[11] = radio(35e6) end), no, "RETRAN: a 4.95 MHz no")
	is(rt(function() set { FM2_MODE = 1/3 } end), no, "RETRAN: una sola") is(rt(function() D[11] = radio(41.5e6, false) end), no, "RETRAN: una spenta")
	is(rt(function() set { FM_CMD = 1 } end), no, "RETRAN: n. 1 comandato da dietro, su PTT") is(rt(function() set { FM_CMD = 1, RFM1_MODE = 2/3, FM1_MODE = 0 } end), yes, "RETRAN: n. 1 comandato da dietro, su RETRAN")
end
'''
# ---------------- primo giro: SR finto, piu' le cose che SRS vero nasconderebbe
STUB = r'''
local n = 0
local SR = { exporters = { ["UH-1H"] = 1 }, RadioModels = { Intercom = "intercom", AN_ARC51 = "arc51", AN_ARC131 = "arc131" }, getAmbientVolumeEngine = function() return eng end, error = function() n = n + 1 end }
local function fresh() local d = { radios = {}, iff = { status = 0, mode1 = 0, mode2 = -1, mode3 = 0, mode4 = false, control = 1, expansion = false, mic = -1 } } for i = 1, 6 do d.radios[i] = { name = "", freq = 0, modulation = 3, volume = 1 } end return d end
dofile(M .. "SRS/autoload.lua").register(SR)
local export, k = SR.exporters["OV-10D-Open"], 0
for _ in pairs(SR.exporters) do k = k + 1 end ok(k == 2 and SR.exporters["UH-1H"] == 1, "registra il solo OV-10D-Open, gli altri aerei non si toccano")
tests(function() return export(fresh(), SR) end)
ok(n == 0, "nessun errore nel registro")
for name, t in pairs {
	["aereo non pronto"] = function() panel = false D = {} end, ["GetDevice che da' numeri"] = function() GetDevice = function() return 0 end end,
	["GetDevice che sbaglia"] = function() GetDevice = function() error("x") end end, ["dispositivi senza metodi"] = function() D = { [9] = {}, [10] = {}, [11] = {}, [12] = {} } end,
	["mod vecchia: solo la UHF"] = function() W = { [322] = 1/3, [321] = .5 } D = { [9] = radio(251e6) } end, ["senza GetDevice ne' parametri"] = function() GetDevice, get_param_handle = nil, nil end,
	["argomenti non numerici"] = function() GetDevice = function() return { get_argument_value = function() return "x" end } end end, ["SRS diverso, senza modelli ne' rumore"] = function() SR.RadioModels, SR.getAmbientVolumeEngine = nil, nil end } do
	local g, p, m, a = GetDevice, get_param_handle, SR.RadioModels, SR.getAmbientVolumeEngine hot() t()
	local d = fresh() local fine, r = pcall(export, d, SR) local clean = fine and r == d
	for i = 1, 6 do local x = clean and d.radios[i] clean = x and x.freq == x.freq and x.volume >= 0 and x.volume <= 1 end
	ok(clean, name .. ": nessun errore, " .. (fine and F(d) or tostring(r))) GetDevice, get_param_handle, SR.RadioModels, SR.getAmbientVolumeEngine = g, p, m, a
end
ok(pcall(export, nil, SR) and pcall(export, {}, SR) and pcall(export, fresh(), nil), "dati mancanti: nessun errore") ok(n == 1, "l'errore si scrive una volta sola: " .. n)
globals.AMBIENT = true local new = {} for k in pairs(_G) do if not globals[k] then new[#new + 1] = k end end ok(#new == 0, "nessuna variabile globale nuova " .. table.concat(new, " "))
return "abType " .. AMBIENT
'''
# ---------------- secondo giro: SRS installato, dal caricamento della mod al pacchetto spedito
REAL = r'''
local sent, now, SR = nil, 0
local sock = { setsockname = function() end, settimeout = function() end, receive = function() end, sendto = function(_, s) sent = s return 1 end }
package.preload.socket = function() return { udp = function() return sock end, try = function(x) return x end } end
package.preload.terrain = function() return { isVisible = function() return true end } end
LoGetSelfData = function() return { Name = unit, UnitName = "prova", Position = { x = 0, y = 100, z = 0 } } end
LoGetPlayerPlaneId = function() return 7 end LoLoCoordinatesToGeoCoordinates = function() return { latitude = 42, longitude = 42 } end
-- disco finto: gli aerei di SRS sono uno spione che prende SR e l'UH-1H vero, le mod dell'utente solo la nostra
local FILES = { ["W\\Mods\\Services\\DCS-SRS\\Scripts\\DCS-SRS-Modules\\UH1H.lua"] = SRS .. "DCS-SRS-Modules/UH1H.lua", ["W\\Mods\\Aircraft\\OV-10D\\SRS\\autoload.lua"] = M .. "SRS/autoload.lua", ["Scripts\\JSON.lua"] = R .. "Scripts/JSON.lua" }
local SPY, load0 = "W\\Mods\\Services\\DCS-SRS\\Scripts\\DCS-SRS-Modules\\spy.lua", loadfile
loadfile = function(p) if p == SPY then return function() return { register = function(s) SR = s end } end end return load0(FILES[p] or p) end
local DIRS = { ["W\\Mods\\Services\\DCS-SRS\\Scripts\\DCS-SRS-Modules"] = { "spy.lua", "UH1H.lua" }, ["W\\Mods\\Aircraft"] = { ".", "..", "OV-10D" }, ["W\\Mods\\Tech"] = {} }
lfs = { writedir = function() return "W\\" end, dir = function(p) local i, t = 0, DIRS[p] or {} return function() i = i + 1 return t[i] end end,
	attributes = function(p) if DIRS[p] then return "directory" end if p == SPY or FILES[p] then return "file" end return nil, "manca" end }
-- dalla 2.5 SRS e' un gancio di DCS: niente GetDevice ne' get_param_handle globali, solo la tabella Export e la sua lua-srs.dll
local NEW = tonumber((SRS_VERSION or ""):match("^%d+%.%d+")) or 0
NEW = NEW >= 2.5
if NEW then
	Export = {} for _, k in ipairs { "GetDevice", "LoGetEngineInfo", "LoGetSelfData", "LoGetPlayerPlaneId", "LoLoCoordinatesToGeoCoordinates" } do Export[k], _G[k] = _G[k], nil end
	get_param_handle = nil
	package.preload["srs.cockpit"] = function() return { get_param = function(k) return P[k] or 0 end, list_indication = function() return "" end, close = function() end } end
	net = { get_my_player_id = function() return 1 end, get_player_info = function() return "7" end }
	DCS = { getRealTime = function() return now end, setUserCallbacks = function() end }
	sock.setsockname, sock.close = function() return true end, function() end
end
local ret = dofile(SRS .. "DCS-SimpleRadioStandalone.lua")
if NEW then SR = ret SR.onSimulationStart() end
ok(SR and SR.exporters["OV-10D-Open"] and SR.exporters["UH-1H"] and #errors == 0, "SRS trova e carica il plugin dalla cartella della mod " .. table.concat(errors, "; "))
SR.lastKnownSlot, SR.lastKnownSeat = "7", 0
local function step() now, sent = now + 1, nil (NEW and SR.onSimulationFrame or LuaExportActivityNextEvent)(now) assert(sent, "niente pacchetto: " .. table.concat(errors, "; ")) return SR.JSON:decode(sent) end
tests(step)
hot() unit = "UH-1H" local uh = step() is(uh.unit .. " " .. uh.radios[2].name .. " " .. uh.radios[3].name, "UH-1H AN/ARC-131 AN/ARC-51BX - UHF", "un altro aereo resta suo")
unit = "Su-25T" is(step().radios[2].name, "FC3 VHF", "un aereo senza plugin prende le radio di SRS")
ok(#errors == 0, "nessun errore nel registro di SRS " .. table.concat(errors, "; "))
return "versione " .. (SRS_VERSION or "?")
'''
lua = lambda d: "{" + ", ".join(f"{k} = {v}" for k, v in d.items()) + "}"
MIC = re.search(r"SRS_RADIO = \{ \[0\] = 1, ([\d, ]+) \}", rd(cs / "Systems/iff_panel.lua"))[1].replace(" ", "")
def go(title, pre, code):
    global bad
    try: out = run(f"ID, DEV, TITLE, MIC = {lua(ID)}, {lua(DEV)}, '{title}', '{MIC}' {pre}\n" + BENCH + code)
    except RuntimeError as e: ok(False, f"{title}{e}"); return ""
    print(out); bad += out.count("ERRORE"); return out
snd = re.search(r"abType (\w+)", go("SR finto: ", "", STUB))

home = pathlib.Path.home() / "Saved Games"
srs = [pathlib.Path(os.environ["SRS_DIR"])] if "SRS_DIR" in os.environ else sorted(home.glob("DCS*/Mods/Services/DCS-SRS/Scripts"), key=lambda p: p.stat().st_mtime, reverse=True)
srs = [p for p in srs if (p / "DCS-SimpleRadioStandalone.lua").is_file()]
if srs:
    v = re.search(r"-- Version ([\d.]+)", rd(srs[0] / "DCS-SimpleRadioStandalone.lua"))
    go("SRS vero: ", f"SRS, SRS_VERSION = [[{srs[0].as_posix()}/]], '{v and v[1]}'", REAL)
else: print("SALTATO il giro con SRS vero: DCS-SimpleRadioStandalone.lua non e' installato")
amb = pathlib.Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "DCS-SimpleRadio-Standalone/Client/AudioEffects/Ambient"
if amb.is_dir() and snd: ok((amb / f"{snd[1]}.wav").is_file(), f"il rumore {snd[1]} esiste nel programma di SRS")
else: print("SALTATO il controllo del rumore di cabina: programma di SRS non installato")
print("\nTUTTO A POSTO" if not bad else f"\n{bad} ERRORI"); sys.exit(bool(bad))
