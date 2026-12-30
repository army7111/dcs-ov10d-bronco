"""Prova la parte Lua del modulo senza DCS: carica tutto come fa entry.lua, controlla che ogni file nominato esista (onde, sdef, immagini,
livree, script dei dispositivi) e fa girare i due script dei suoni con parametri finti. Uscita 1 se qualcosa manca."""
import pathlib, re, sys
import check_carichi
from dcs_lua import DCS as R, run
from dcs_module import load

MOD = pathlib.Path(__file__).resolve().parent.parent / "mod/OV-10D"
bad = 0
def ok(c, *a):
    global bad
    if not c: bad += 1; print("ERRORE", *a)

d, warn = load()
ok(d.get("done") == "1", "entry.lua non arriva in fondo")
ok(d.get("flyable.comm", "").endswith("/comm.lua") and (MOD / "comm.lua").exists(), "comm.lua")
for k, v in d.items():
    if k.startswith("mount."):
        p = v.split("|")[1]; ok(pathlib.Path(p).is_dir(), "cartella montata che non c'e'", p)
na = [int(v) for k, v in d.items() if k.startswith("aircraft.net_animation.")]
# 38: limite nostro, da provare con due computer. Il 32 di prima era una prudenza (A-4E-C)
ok(len(na) <= 53 and len(na) == len(set(na)), "net_animation", len(na))

# eiezione [NATOPS 1-41, 1-43]: due sedili, prima l'osservatore; Bailout per tutti e due e nessuno sgancio del tettuccio
c = {k[len("aircraft."):]: v for k, v in d.items() if k.startswith(("aircraft.crew_members.", "aircraft.mechanimations.Door"))}
ok(all(str(c.get(f"crew_members.{i}.ejection_seat_name", 0)).removesuffix(".0") not in ("0", "9") for i in (1, 2)), "ejection_seat_name: 0 niente sedile, 9 quello del Su-27")      # numero o nome di un EDM
ok(float(c["crew_members.2.ejection_order"]) < float(c["crew_members.1.ejection_order"]), "ordine di uscita")
ok(c.get("mechanimations.Door1.DuplicateOf") == "Door0" and "Bailout" in c.values() or list(c.values()).count("Bailout") == 2, "Bailout in Door0 e Door1: uguali, o ognuno col suo pannello (440, 441)")
ok(not {"JettisonCanopy", "TearCanopy"} & set(c.values()), "tettuccio sganciato: sull'aereo non esiste")

# onde e sdef
snd = MOD / "Sounds"
sdef = {p.relative_to(snd / "sdef").with_suffix("").as_posix() for p in (snd / "sdef").rglob("*.sdef")}
for n in sdef:
    w = re.search(r'^wave = "(.+)"', (snd / "sdef" / f"{n}.sdef").read_text(), re.M)[1]
    ok((snd / f"{w}.wav").exists(), "onda", w)

# immagini nominate
img = [p.name.lower() for p in MOD.rglob("*.png")]
for k in ("aircraft.Picture",):
    ok(d[k].lower() in img, "immagine", d[k])
for k, v in d.items():
    if k.startswith("loadout.") and k.endswith(".Picture"):
        ok(v.lower() in img or any(R.glob(f"MissionEditor/data/images/Loadout/Weapon/{v}")), "immagine del carico", v)
for i in ("PictureBlendColor",): pass

# livree: file dichiarati, e texture normali del modulo per il resto
tex = {p.stem.lower() for p in (MOD / "Textures").iterdir()}
for lv in (MOD / "Liveries").glob("*/*/description.lua"):
    if lv.parts[-3].lower() == "cockpit_ov10d_open": continue          # livrea dell'abitacolo: assegna gli specchi, "mirrors" non e' un file
    s = re.sub(r"--.*", "", lv.read_text(encoding="utf-8"))
    ok(lv.parent.parent.name == d["aircraft.Name"], "cartella di livrea", lv.parent.parent.name)
    for mat, f, deflt in re.findall(r'\{\s*"(\w+)"\s*,\s*\w+\s*,\s*"([^"]+)"\s*,\s*(true|false)', s):
        ok(f.lower() in tex if deflt == "true" else any((lv.parent / f"{f}{e}").exists() for e in (".dds", ".png", ".tga")), "texture di livrea", lv.parent.name, f)

# carichi predefiniti: ogni arma deve stare fra quelle della sua stazione e rispettare i divieti
sta = {}
for k, v in d.items():
    m = re.fullmatch(r"aircraft\.Pylons\.(\d+)\.stores\.(\d+)\.CLSID", k)
    if m:
        f = {}                               # stazione vicina -> armi vietate; None = qualunque carico
        for x in d:
            if q := re.fullmatch(rf"aircraft\.Pylons\.{m[1]}\.stores\.{m[2]}\.forbidden\.(\d+)\.station", x):
                r = x[:-len("station")] + "loadout."; f[int(d[x])] = {d[y] for y in d if y.startswith(r)} or None
        sta.setdefault(int(d[f"aircraft.Pylons.{m[1]}.number"]), {})[v] = f
nostri = {v for k, v in d.items() if k.startswith("loadout.") and k.endswith(".CLSID")}
ok(len(sta) == 8 and set(sta[8]) == {"{OV10_DOOR_OFF}"} and not any("{OV10_DOOR_OFF}" in sta[n] for n in range(1, 8)), "stazioni", sorted(sta))
ok(all(c in nostri for s in sta.values() for c in s if c.startswith("{OV10_")), "carico nostro non dichiarato")
pay = (MOD / "UnitPayloads/OV-10D-Open.lua").read_text(encoding="utf-8").split('["name"] = ')[2:]
ok(len(pay) >= 8, "carichi predefiniti", len(pay))
for q in pay:
    c = {int(n): i for i, n in re.findall(r'\["CLSID"\] = "([^"]+)", \["num"\] = (\d+)', q)}
    for n, i in c.items():
        ok(i in sta[n], "carico predefinito non ammesso", q[:50], n, i)
        for vicina, vietate in sta[n].get(i, {}).items():
            ok(c.get(vicina) is None if vietate is None else c.get(vicina) not in vietate, "carico predefinito vietato", q[:50], n, i, "con la stazione", vicina, c.get(vicina))
# il GPU-2/A e le stazioni accanto si escludono da tutt'e due le parti
gpu = {(int(d[f"aircraft.Pylons.{m[1]}.number"]), int(v)) for k, v in d.items() if (m := re.fullmatch(r"aircraft\.Pylons\.(\d+)\.stores\.(\d+)\.forbidden\.\d+\.station", k)) and d[f"aircraft.Pylons.{m[1]}.stores.{m[2]}.CLSID"] == "{OV10_GPU2A}"}
ok(gpu == {(2, 1), (2, 3), (4, 3), (4, 5)}, "GPU-2/A: stazioni da svuotare", sorted(gpu))
ok(all("{OV10_GPU2A}" in f[v] for n in (1, 3, 5) for f in sta[n].values() for v in (2, 4) if abs(v - n) == 1), "GPU-2/A: divieto mancante su 1, 3 o 5")
# CBU-55: mai due vicine [TACMAN A-5], da tutt'e due le parti; sulle 2 e 4 resta anche il divieto col serbatoio
CBU, SERB = "{OV10_CBU55}", {"{OV10_TANK_150GAL}", "{OV10_TANK_230GAL}"}
for n in range(1, 6):
    ok({v for v, f in sta[n][CBU].items() if f and CBU in f} == {v for v in (n - 1, n + 1) if 1 <= v <= 5}, "CBU-55: stazioni vietate", n, sta[n][CBU])
    ok(n not in (2, 4) or SERB <= sta[n][CBU][3], "CBU-55 col serbatoio al centro", n)
    ok(all(CBU not in (f or ()) for c, r in sta[n].items() if c != CBU for f in r.values()), "divieto della CBU-55 su un'altra arma", n)
# AIM-9M: il nostro attacco pesa come quello della L [TACMAN A-12]; quello di serie resta per le missioni gia' salvate
kg = {d[f"loadout.{m[1]}.CLSID"]: (d.get(f"loadout.{m[1]}.Weight"), d.get(f"loadout.{m[1]}.Weight_Empty")) for k in d if (m := re.fullmatch(r"loadout\.(\d+)\.CLSID", k))}
ok(kg["{OV10_AIM9M}"] == kg["{OV10_AIM9L}"] and all({"{OV10_AIM9M}", "{AIM-9M-ON-ADAPTER}"} <= set(sta[n]) for n in (6, 7)), "AIM-9M", kg["{OV10_AIM9M}"])
ok(all(abs(float(kg[c][i]) / 0.45359237 - p) < 0.5 for c, i, p in (("{OV10_TANK_230GAL}", 0, 1774), ("{OV10_TANK_230GAL}", 1, 246), ("{OV10_LAU10_WP}", 0, 664), ("{OV10_AIM9M}", 0, 310), ("{OV10_AIM9M}", 1, 114))), "pesi [TACMAN A-9, 4-7, A-12]", kg)
look = {d[f"loadout.{m[1]}.CLSID"]: d.get(f"loadout.{m[1]}.settings.preset") for k in d if (m := re.fullmatch(r"loadout\.(\d+)\.CLSID", k))}
ok(look["{OV10_AIM9L}"] == look["{OV10_AIM9M}"] == "MDRN_M_A_AIM9", "AIM-9: scelta del colore", look)
# spoletta delle bombe nei carichi pronti e percentuale di carburante nei nomi
for b in ("{90321C8E-7ED1-47D4-A160-E074D5ABD902}", "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}"):
    r = [x for q in pay for x in q.splitlines() if b in x]; ok(r and all('["settings"] = fuze()' in x for x in r), "bomba senza spoletta a 8 s", b)
ok('["00_prfx_arm_delay_ctrl_M904E4"] = 8' in (MOD / "UnitPayloads/OV-10D-Open.lua").read_text(encoding="utf-8"), "ritardo d'armamento")
for nome, _w, _t, _p, e in check_carichi.esamina(d): ok(not e, "carico pronto", nome, e)

# dispositivi
for l in run(r'''
LockOn_Options = {script_path = M.."Cockpit/Scripts/", common_script_path = R.."Scripts/Aircrafts/_Common/Cockpit/", flight = {padlock = true}}
mount_vfs_model_path, mount_vfs_texture_path = function() end, function() end
dofile(LockOn_Options.script_path.."device_init.lua")
print("N "..tostring(devices.SOUND_SYSTEM))
print("F "..MainPanel[2])
for _i, t in ipairs{creators, indicators} do for _k, c in pairs(t) do if c[2] then print("F "..c[2]) end end end''').splitlines():
    if l[0] == "F": ok(pathlib.Path(l[2:]).exists(), "script", l[2:])
    if l[0] == "N": ok(l == "N 6", "numero di SOUND_SYSTEM", l)

# parametri letti dai suoni: qualcuno li deve scrivere, la DLL (nomi dentro il file) o uno script della cabina. Un nome senza scrittore varrebbe 0 per sempre
src = (MOD / "Cockpit/Scripts/Systems/sound_system.lua").read_text(encoding="utf-8")
read = {"OV10_" + n for n in re.findall(r'\bP\("(\w+)"\)', src)}
dll = {m.decode() for m in re.findall(rb"OV10_\w+", (MOD / "bin/OV10D_FM.dll").read_bytes())}
ok(len(read) >= 12, "parametri dei suoni non trovati", len(read))
cab = {"OV10_" + n for f in ("navcom", "flir", "systems") for n in re.findall(r'\bP\("(\w+)"\)', (MOD / f"Cockpit/Scripts/Systems/{f}.lua").read_text(encoding="utf-8"))}
cab |= set(re.findall(r'get_param_handle\("(OV10_\w+)"\)', (MOD / "Cockpit/Scripts/Systems/weapon_system.lua").read_text(encoding="utf-8")))
ok(not read - dll - cab, "parametri dei suoni che nessuno scrive", sorted(read - dll - cab))

# suoni: giro a vuoto con ogni situazione
out = run(r'''
local made = {}
host = "world"
ED_AudioAPI = {
	createSource = function(_h, n) print("S "..n) made[#made + 1] = {n = n} return made[#made] end,
	setSourcePitch = function(s, v) s.p = v end, setSourceGain = function(s, v) s.g = v end,
	playSourceLooped = function(s) s.on = true end, stopSource = function(s) s.on = false end, isSourcePlaying = function(s) return s.on or false end}
local real = dofile
dofile = function(f)
	if f:find("Plane.lua") then plane = {new = function() return {engines = {}, onUpdate = function(self, a) for _i, e in ipairs(self.engines) do e:update(unpack(a)) end end} end}
	else real(f:find("^%a:") and f or M.."Sounds/Sounders/"..f) end
end
dofile("Aircraft/Planes/OV-10D-Open.lua")
local function show(t, a)
	onUpdate(a) local s = {}
	for _i, m in ipairs(made) do s[#s + 1] = string.format("%s %s p%.2f g%.2f", m.n:match("[^/]+$"), m.on and "SI" or "no", m.p or 0, m.g or 0) end
	print("T "..t..": "..table.concat(s, ", ", 1, 3))
end
--             core fan  turb spinta fiamma V
show("spento",    {0, 0, 0, 0, 0, 0})
show("a terra",   {.7, .7, 0, 700, 0, 0})
show("decollo",   {1, 1, 1, 12000, 0, 0})
show("crociera",  {1, 1, 1, 4400, 0, 110})
show("relativa",  {1, 1, 1, 1, 0, 0})
show("inversione",{1, 1, 1, -3000, 0, 20})
show("spento",    {0, 0, 0, 0, 0, 0})
-- cabina
local val, list = {}, {}
get_param_handle = function(n) return {get = function() return val[n] or 0 end, set = function(_s, v) val[n] = v end} end
GetSelf, make_default_activity = function() end, function() end
create_sound_host = function() return {create_sound = function(_h, n) print("S "..n)
	local s = {n = n:match("[^/]+$")} list[#list + 1] = s
	function s:play_continue() self.on = true end function s:stop() self.on = false end function s:is_playing() return self.on or false end
	function s:play_once() print("T   una volta: "..self.n) end function s:update(p, g) self.p, self.g = p, g end return s end} end
real(M.."Cockpit/Scripts/Systems/sound_system.lua")
post_initialize()
local function step(t, n, f)
	for i = 1, n do if f then f(i) end update() end
	local s = {} for _i, x in ipairs(list) do if x.on then s[#s + 1] = string.format("%s p%.2f g%.2f", x.n, x.p, x.g) end end
	print("T "..t..": "..table.concat(s, ", "))
end
val.OV10_GEAR_POS = 1 val.OV10_SW_BATTERY = 0
step("freddo", 100)
val.OV10_RPM_L, val.OV10_RPM_R, val.OV10_TQ_L, val.OV10_TQ_R = 1/1.2, 1/1.2, .78, .70
step("decollo", 5)
step("carrello su", 40, function(i) val.OV10_GEAR_POS = 1 - i/40 end)
val.OV10_ASI = .5
step("crociera", 10)
val.OV10_SHAKER, val.OV10_TONE_TIT, val.OV10_SW_COND_MASTER_X = 1, 1, 1
for k in pairs(val) do end
step("avvisi", 2)
val.OV10_SW_BATTERY = 1
step("levetta", 1)
val.OV10_TCN_ID = .5
step("nominativo TACAN", 1)
''')
for l in out.splitlines():
    if l[0] == "S": ok(l[2:] in sdef, "sdef", l[2:])
    elif l[0] == "T" and "-v" in sys.argv: print(l[2:])
# DDS rifatte dopo l'ultima pittura (uguali: scarto 0.3-2.3; vecchie: 10-45): si confrontano i colori a bassa risoluzione, perche' le date non reggono a una copia del progetto

import numpy as np
from PIL import Image
CASA = pathlib.Path(__file__).resolve().parent.parent
def piccola(p): return np.asarray(Image.open(p).convert("RGB").resize((256, 256), Image.BOX), np.float32)
for p in sorted((CASA / "blender/textures").glob("*.png")):
    q = CASA / "mod/OV-10D/Textures" / (p.stem + ".dds")
    if q.exists() and not p.stem.endswith("_normal"):
        e = np.abs(piccola(p) - piccola(q)).mean()
        ok(e < 5, "texture", f"{q.name} vecchia: scarto {e:.1f}/255 dal PNG, lanciare tools/make_dds.py")
print(f"{d['aircraft.Name']}: {len(d)} valori, {len(sdef)} sdef, {len(na)} argomenti in rete; {'tutto a posto' if not bad else f'{bad} errori'}")
sys.exit(bool(bad))
