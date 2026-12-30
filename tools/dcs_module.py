"""Esegue entry.lua e tutto quello che carica (OV-10D.lua, Weapons.lua, Views.lua, Suspension.lua, UnitPayloads) con funzioni finte
al posto di quelle di DCS, e con Damage.lua e Lights.lua veri. Restituisce un dizionario piatto {'aircraft.Guns.1.muzzle_pos.1': '1.4', ..}."""
import re
from dcs_lua import run

LUA = r'''
current_mod_path = M:gsub("/$", "")
local got, mount = {loadout = {}, flyable = {}, views = {}, payloads = {}}, {}
_ = function(s) return s end
WSTYPE_PLACEHOLDER, MODULATION_AM, MODULATION_FM = -9999, 0, 1
CAT_BOMBS, CAT_MISSILES, CAT_ROCKETS, CAT_AIR_TO_AIR, CAT_FUEL_TANKS, CAT_PODS, CAT_GUN_MOUNT = 1, 2, 3, 4, 5, 6, 7
LOOK_GOOD, LOOK_BAD, LOOK_AVERAGE = 1, 0, .5
makeAirplaneCanopyGeometry = function(a, b, c) return {a, b, c} end
declare_plugin = function(id, t) got.plugin = t; t.id = id end
plugin_done = function() got.done = 1 end
make_view_settings = function(n, v, s) got.views[n] = v; got.snap = s end
make_flyable = function(n, p, fm, comm) got.flyable = {name = n, scripts = p, fm = fm, comm = comm} end
CAT_CLUSTER_DESC = 8
Get_Visuals_GUISettings_Preset = function(n) return {preset = n} end
predefined_fm = function(n) return {mass = 60, caliber = .127, L = 2.8, predefined = n} end
predefined_engine = function(n) return {total_mass = 36.1, length = 1.94, predefined = n} end
predefined_warhead = function(n) return {mass = n:match("^Zuni") and 22 or 4.4, length = .8, predefined = n} end
got.weapon = {}
declare_weapon = function(t) assert(t.name and t.wsTypeOfWeapon, "declare_weapon") got.weapon[#got.weapon + 1] = t; t.wsTypeOfWeapon[4] = 100 + #got.weapon; t.descriptor = {t.name} end
declare_loadout = function(t) got.loadout[#got.loadout + 1] = t end
add_aircraft = function(t) if got.aircraft then got.helper = t else got.aircraft = t end end
-- DCS vero, aircraft_gun_mounts.lua:44: "shells" dentro la chiamata ferma l'avvio del gioco se quel colpo non ha ancora round_mass (i 7,62) [29/12/2026]
gun_mount = function(n, a, b) assert(not a.shells, "gun_mount(" .. n .. "): shells dentro la chiamata, DCS non si avvia; metterli in .supply dopo") b.type = n; b.count = a.count; b.supply = {count = a.count, mixes = a.mixes}; return b end
smoke_effect = function() return {name = "SmokeEffect"} end
fire_effect = function(a) return {name = "FireEffect", arg = a} end
pylon = function(n, l, x, y, z, p, s) return {number = n, launch = l, pos = {x, y, z}, params = p, stores = s} end
aircraft_task = function(t) return t end
lfs = {writedir = function() return "" end}
-- quello che Damage.lua e Lights.lua aspettano gia' definito
setmetatable(_G, {__index = function(_, n)
	if n:match("^wsType") or n:match("^[A-Z][%w]*_[%w_]*$") or n:match("^%u[%u%d]+$") or n == "LastPlaneType" then rawset(_G, n, 0) return 0 end
	if n:match("^mount_vfs") then return function(p) mount[#mount + 1] = n .. "|" .. p end end end})
wsTypes = {}
for _i, n in ipairs{"Damage", "Lights"} do
	local ok, e = pcall(dofile, R.."Scripts/Aircrafts/_Common/"..n..".lua")
	if not ok then print("#AVVISO " .. n .. ": " .. tostring(e)) end
end
dofile(current_mod_path .. "/entry.lua")
got.mount = mount
local seen = {}
local function dump(p, v)
	if type(v) == "table" then
		if seen[v] then return end seen[v] = true
		for k, x in pairs(v) do dump(p == "" and tostring(k) or p .. "." .. tostring(k), x) end
		seen[v] = nil
	else print(p .. "=" .. tostring(v):gsub("\n", " ")) end
end
dump("", got)
'''

def load():
    d, warn = {}, []
    for l in run(LUA).splitlines():
        if l.startswith("#"): warn.append(l[1:]); continue
        k, _, v = l.partition("="); d[k] = v
    # anche messi in .supply dopo la chiamata, i nomi dei colpi fermano DCS: ci vogliono le tabelle di weapons_table [29/12/2026]
    male = [k for k in d if re.search(r"supply\.shells\.\d+$", k)]
    assert not male, f"colpi dati per nome, DCS non si avvia: {male}"
    return d, warn

def vec(d, path, n=3):
    return [float(d[f"{path}.{i}"]) for i in range(1, n + 1)]
