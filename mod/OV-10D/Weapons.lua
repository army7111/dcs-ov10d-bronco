-- OV-10D Bronco: carichi che DCS non ha di serie.
-- Fonti: pesi da NWP 55-6-OV10A/D 1992, app. A (reference/carichi_ov10d_1992.md) e, dove detto, NATOPS NAVAIR 01-OV10D-1 1982; uso reale in reference/armamento_storico.md.
-- Modelli 3D: blender/scripts/build_stores.py (li' le fonti delle misure).
-- Cx_pil serve solo agli aerei dell'IA: il giocatore usa l'indice di resistenza in Cockpit/Scripts/Systems/weapon_system.lua.
local LB, INCH = 0.45359237, 0.0254

local function shape_row(shape)
	return { { name = shape, file = shape, life = 1, fire = { 0, 1 }, username = shape, index = WSTYPE_PLACEHOLDER } }
end

---------------------------------------------------------------- serbatoi
local function tank(clsid, shape, name, full_lb, empty_lb, cx)
	declare_loadout({
		category     = CAT_FUEL_TANKS,
		CLSID        = clsid,
		attribute    = { 1, 3, 43, WSTYPE_PLACEHOLDER },   -- aria, caduta libera, serbatoio (come i serbatoi di serie)
		Picture      = shape .. ".png",   -- ImagesGui, tools/make_images.py
		displayName  = _(name),
		Weight_Empty = empty_lb * LB,
		Weight       = full_lb * LB,
		Cx_pil       = cx,
		shape_table_data = shape_row(shape),
		Elements = { { ShapeName = shape } },
	})
end

-- FPU-3/A (o Aero 1C) da 150 galloni, stazione 3: 1155 lb pieno, 135 lb vuoto, indice di resistenza 14
tank("{OV10_TANK_150GAL}", "ov10_tank_150gal", "OV-10 FPU-3/A fuel tank 150 gal", 1155, 135, 0.0009)
-- serbatoio USAF da 230 galloni, stazione 3: 1774 lb pieno, 246 vuoto, 1528 di carburante [TACMAN A-9, tavola dell'OV-10A: quella del D, A-12, lascia vuoto il peso pieno]; indice 12
tank("{OV10_TANK_230GAL}", "ov10_tank_230gal", "OV-10 centerline fuel tank 230 gal", 1774, 246, 0.0010)
-- serbatoio alare da 100 galloni P/N 8478-16100-1: 1538 lb pieni e 232 lb vuoti la coppia, indice 27 la coppia
tank("{OV10_TANK_100GAL}", "ov10_tank_100gal", "OV-10 wing fuel tank 100 gal", 769, 116, 0.0009)

---------------------------------------------------------------- portellone di carico smontato [TACMAN 10-98], stazione 8
-- Non e' un'arma: la finestra di riarmo di DCS cambia solo quello che sta sulle stazioni. Senza forma e senza peso (nessun dato); forma vuota come IAFS_ComboPak
-- di AircraftWeaponPack/FuelTanks.lua, attributi come {SA342_Dipole} di SA342_Weapons.lua. La legge weapon_system.lua, che lo dice alla DLL (OV10_STA_DOOR)
declare_loadout({
	category     = CAT_PODS,
	CLSID        = "{OV10_DOOR_OFF}",
	attribute    = { wsType_Weapon, wsType_GContainer, wsType_Support, WSTYPE_PLACEHOLDER },
	Picture      = "ov10_door_off.png",
	displayName  = _("OV-10 cargo door removed (paradrop, no FLIR)"),
	Weight       = 0,
	Cx_pil       = 0,
	shape_table_data = { { name = "ov10_door_off", file = "", username = _("OV-10 cargo door removed"), index = WSTYPE_PLACEHOLDER } },
	Elements     = { { ShapeName = "" } },
})

---------------------------------------------------------------- Zuni al fosforo in LAU-10: il carico documentato dell'OV-10D nel Golfo
-- Motore, volo e modello dello Zuni di DCS; testata: schema fumogeno di serie, lunghezza e calibro della Mk 24 [STIMA].
-- Mk 34 Mod 0: 51 lb, fumo per 4-5 minuti, qui 270 s [TACMAN 4-7]; razzo intero 130.4 lb [4-14]. Intensita' 3, il massimo delle testate fumogene di serie
local function with(base, new)
	local t = {}
	for k, v in pairs(base or {}) do t[k] = v end
	for k, v in pairs(new or {}) do t[k] = v end
	return t
end
local zuni_he, wp = predefined_warhead("Zuni_Mk24Mod1"), with(predefined_warhead("HYDRA_70_M156"))
for _i, k in ipairs({ "mass", "length", "caliber" }) do wp[k] = zuni_he[k] or wp[k] end
wp.mass, wp.duration = 51 * LB, 270
local motor = predefined_engine("Mk71Mod1")
local L, M = (motor.length or 1.94) + (wp.length or 0.8), (motor.total_mass or 36.1) + wp.mass
local ZUNI_WP = {
	category           = CAT_ROCKETS,
	name               = "OV10_ZUNI_MK34",
	user_name          = _("Zuni Mk 34 WP"),
	displayName        = _("Zuni Mk 34 WP"),
	display_name_short = "Zuni WP",
	scheme             = "nurs-marker",
	class_name         = "wAmmunitionNURS",
	model              = "zuni",
	wsTypeOfWeapon     = { wsType_Weapon, wsType_NURS, wsType_Rocket, WSTYPE_PLACEHOLDER },
	engine             = motor,
	fm                 = with(predefined_fm("Zuni_WAFAR"), {
		shapeName = "zuni", freq = motor.induced_RPS or 7, wind_time = motor.work_time, caliber = 0.127, mass = M, L = L, I = M * L * L / 12 }),
	warhead            = wp,
	properties         = { dist_min = 1200, dist_max = 4000 },
	shape_table_data   = { { name = "OV10_ZUNI_MK34", file = "zuni", username = _("Zuni Mk 34 WP"), index = WSTYPE_PLACEHOLDER } },
}
declare_weapon(ZUNI_WP)
local tubes = { { ShapeName = "LAU-10", IsAdapter = true } }
for i = 1, 4 do tubes[i + 1] = { ShapeName = "zuni", connector_name = ("tube_%02d"):format(i) } end
declare_loadout({
	category       = CAT_ROCKETS,
	CLSID          = "{OV10_LAU10_WP}",
	attribute      = { wsType_Weapon, wsType_NURS, wsType_Container, WSTYPE_PLACEHOLDER },
	wsTypeOfWeapon = ZUNI_WP.wsTypeOfWeapon,
	Picture        = "LAU10.png",
	displayName    = _("LAU-10 - 4 x Zuni Mk 34 WP"),
	Count          = 4,
	Cx_pil         = 0.001708984375,
	Weight_Empty   = 142 * LB,
	Weight         = 142 * LB + 4 * M,
	Elements       = tubes,
})

---------------------------------------------------------------- contenitori col cannone: vampa e cadenza
-- Vampa: argomento 436 del modello del contenitore (blender/scripts/muzzle_flash.py). DCS la accende una volta per raffichetta, non per colpo [vampa_notte, 29/12/2026]: la durata copre la
-- raffichetta intera. SUU-11 0.15 s su 0.18: a 66 colpi al secondo la fiamma vera e' quasi continua. GPU-2/A 0.21 su 0.24, coi tre lampi, uno per colpo, disegnati nel modello.
local function flash(duration) return { name = "FireEffect", arg = 436, duration = duration, attenuation = 2, light_pos = { 0.5, 0, 0 } } end
-- Cadenza: weapon_system.lua ripete il comando di fuoco ogni 0.02 s, ma DCS lo accetta solo a raffica finita. Una raffica di N colpi dura D = N / rates; il comando buono e' quello del primo passo
-- dopo D e il fuoco riparte al passo seguente: periodo = (primo multiplo di 0.02 oltre D) + 0.02. Torna con le due misure del 29/12/2026: M_61 con 2 colpi a 750, 0.20 s e non 0.16
-- (600 al minuto, i_gpu2); M_134 con 10 colpi a 4000, 0.18 s (3333, m_storiche). Percio' rates sta sopra la cadenza vera, quanto basta a pagare la pausa, e D cade a meta' di un passo, lontano dal
-- bordo. N basso: lasciato il pulsante, la raffica in corso finisce lo stesso. Da riprovare in DCS con vampa_giorno.

---------------------------------------------------------------- gondola SUU-11A/A: usata in Vietnam dai Black Ponies di VAL-4
-- 325 lb carica, 245 vuota [NATOPS OV-10D 1982, FO-5], 1500 colpi. Cannone M134 di serie. Le canne non girano. Cadenza vera 2000 o 4000 al minuto a scelta
-- [en.wikipedia.org/wiki/List_of_U.S._aircraft_gun_pods]: qui 4000 = 12 colpi ogni 0.18 s (D 0.15), 22.5 s di fuoco.
-- Nastro misto: quattro colpi normali e un tracciante. gun_mount restituisce il nastro di serie, tutto traccianti; qui davanti ci va il 7,62 normale, preso dalla tabella dei proiettili di DCS.
-- Il nome al posto dell'oggetto ("shells = { "7_62x51", ... }") ferma l'avvio del gioco: aircraft_gun_mounts.lua:44, round_mass [provato il 29/12/2026]. Se qualcosa manca resta il nastro di serie.
function ov10_tracer_belt(g)
	local all = weapons_table and weapons_table.weapons and weapons_table.weapons.shells
	local ball, s = all and all["7_62x51"], g.supply and g.supply.shells
	local ok = type(ball) == "table" and ball.round_mass and type(s) == "table" and type(s[1]) == "table" and s[1].round_mass
	if ok then g.supply.shells, g.supply.mixes = { ball, s[1] }, { { 1, 1, 1, 1, 2 } } end
	return g
end
-- Un tracciante ogni cinque: per il SUU-11 e' una STIMA, come per gli M60C
local suu11_gun = ov10_tracer_belt(gun_mount("M_134", { count = 1500 }, { gun = { rates = { 4800 } }, muzzle_pos_connector = "CONN_POINT_GUN", max_burst_length = 12, effects = { flash(0.15), smoke_effect() } }))
declare_loadout({
	category         = CAT_PODS,
	CLSID            = "{OV10_SUU11}",
	attribute        = { wsType_Weapon, wsType_GContainer, wsType_Cannon_Cont, WSTYPE_PLACEHOLDER },
	wsTypeOfWeapon   = { wsType_Weapon, wsType_Shell, wsType_Shell_A, WSTYPE_PLACEHOLDER },
	Picture          = "ov10_suu11.png",
	displayName      = _("SUU-11A/A minigun pod 7.62 mm"),
	Weight           = 325 * LB,
	Weight_Empty     = 245 * LB,
	Cx_pil           = 0.0006,
	kind_of_shipping = 2,             -- munizioni solide, come le gondole di serie
	gun_mounts       = { suu11_gun },
	shape_table_data = shape_row("ov10_suu11"),
	Elements         = { { ShapeName = "ov10_suu11" } },
})

---------------------------------------------------------------- GPU-2/A: cannone M197 a tre canne da 20 mm, VMO-2 in Vietnam dal febbraio 1970
-- 586 lb carico, 417 vuoto, 300 colpi [TACMAN 1992, fig. A-1]. DCS non ha l'M197: M_61 di serie, della stessa famiglia e con le stesse munizioni 20x102 mm. Numeri delle
-- munizioni come in F-16C.lua: 1 = M242 HEI-T tracciante, 2 = M56 HEI. Un tracciante ogni cinque: STIMA. Cadenza: 750 e non 1500, perche' NATOPS 1982 (1-69) e TACMAN 1992 (A-6) ammettono
-- solo quella bassa sui contenitori senza la modifica AAC-716: 24 s di fuoco. rates va in gun, come in F-14B.lua (gun_mount) e F-86.lua: messo coi colpi non conta (1950 al minuto, i_gpu2 del 29/12/2026). Le canne non girano.
-- I 750 si ottengono con 3 colpi ogni 0.24 s: rates 857, D 0.21. Cx_pil: in proporzione all'indice, 20 contro i 14 del serbatoio da 150 [STIMA].
declare_loadout({
	category         = CAT_PODS,
	CLSID            = "{OV10_GPU2A}",
	attribute        = { wsType_Weapon, wsType_GContainer, wsType_Cannon_Cont, WSTYPE_PLACEHOLDER },
	wsTypeOfWeapon   = { wsType_Weapon, wsType_Shell, wsType_Shell_A, WSTYPE_PLACEHOLDER },
	Picture          = "ov10_gpu2a.png",
	displayName      = _("GPU-2/A gun pod 20 mm M197"),
	Weight           = 586 * LB,
	Weight_Empty     = 417 * LB,
	Cx_pil           = 0.0013,
	kind_of_shipping = 2,
	gun_mounts       = { gun_mount("M_61", { count = 300, mixes = { { 2, 2, 2, 2, 1 } } }, { gun = { rates = { 857 } }, muzzle_pos_connector = "CONN_POINT_GUN", max_burst_length = 3, effects = { flash(0.21), smoke_effect() } }) },
	shape_table_data = shape_row("ov10_gpu2a"),
	Elements         = { { ShapeName = "ov10_gpu2a" } },
})

---------------------------------------------------------------- CBU-55/B aria-combustibile: usata nel delta del Mekong, 1971-72
-- 519 lb [TACMAN A-12]; tre BLU-73, 32.6 kg di ossido di etilene ciascuna. DCS non ha l'effetto aria-combustibile: ogni nube e' un'esplosione da
-- 65 kg di tritolo equivalente, il doppio del combustibile [STIMA], senza schegge. Paracadute della BLU-73: frenata forte nei coefficienti [STIMA].
local BLU73 = {
	category = CAT_CLUSTER_DESC,
	scheme = {
		cluster = {
			mass = 59, caliber = 0.345, L = 0.696, I = 2.4, Ma = 0.30, Mw = 2.0,
			cx_coeff = { 8, 0.39, 0.6, 0.168, 1.31 },
			wind_sigma = 5, impulse_sigma = 0.6, moment_sigma = 0.0001,
			count = 3, effect_count = 3, model_name = "ov10_blu73",
		},
		warhead = {
			mass = 45, expl_mass = 65, other_factors = { 1, 1, 1 }, obj_factors = { 1, 1 }, concrete_factors = { 1, 1, 1 },
			cumulative_factor = 0, concrete_obj_factor = 0, cumulative_thickness = 0, piercing_mass = 0, caliber = 345,
		},
	},
	display_name = "BLU-73", mass = 0, model = "ov10_blu73", name = "OV10_BLU_73", cluster_scheme = "cluster", type_name = "cluster",
	wsTypeOfWeapon = { wsType_Weapon, wsType_Bomb, wsType_Bomb_Cluster, WSTYPE_PLACEHOLDER },
}
BLU73.scheme.cluster.model_name = "ov10_blu73"
declare_weapon(BLU73)
local CBU55 = {
	category = CAT_BOMBS, name = "OV10_CBU_55", model = "ov10_cbu55", user_name = _("CBU-55/B FAE"), displayName = _("CBU-55/B - 3 x BLU-73 fuel-air"), display_name_short = "CBU-55",
	wsTypeOfWeapon = { wsType_Weapon, wsType_Bomb, wsType_Bomb_Cluster, WSTYPE_PLACEHOLDER },
	scheme = "bomb-cassette", class_name = "wAmmunition", type = 5, mass = 519 * LB, hMin = 150, hMax = 1500, Cx = 0.0008, VyHold = -100, Ag = -1.23,
	fm = { mass = 519 * LB, caliber = 0.356, cx_coeff = { 1, 0.39, 0.6, 0.168, 1.31 }, L = 2.30, I = 519 * LB * 2.30 ^ 2 / 12, Ma = 0.25, Mw = 2.4, wind_time = 1000, wind_sigma = 15 },
	control = { open_delay = 1.0 },              -- s dopo lo sgancio: il minimo della spoletta FMU-83/B, che si regola a terra da 1.0 a 9.7 [TACMAN 4-59]; la regolazione usata e' una STIMA. L = 90.5 in [4-34]
	launcher = { blocks = { "cluster" }, cluster = BLU73.descriptor },
	targeting_data = { char_time = 21, bomblet_char_time = 40 },
	shape_table_data = shape_row("ov10_cbu55"),
}
declare_weapon(CBU55)
declare_loadout({
	category = CAT_BOMBS, CLSID = "{OV10_CBU55}", attribute = CBU55.wsTypeOfWeapon, Count = 1, Cx_pil = CBU55.Cx, Picture = "ov10_cbu55.png",
	displayName = CBU55.displayName, Weight = CBU55.mass, Elements = { { ShapeName = "ov10_cbu55" } },
})

---------------------------------------------------------------- AIM-9L e M su LAU-7: autodifesa nel Golfo
-- 310 lb col lanciatore e l'adattatore, 114 lb dopo il lancio [TACMAN A-12]. L'attacco di serie della M, {AIM-9M-ON-ADAPTER}, pesa 279 e 90: resta ammesso per le missioni gia' salvate
-- Colore del missile: la stessa scelta dell'attacco di serie, che parte dal grigio (aim9_family.lua); senza, l'argomento 57 resta a 0, bianco [deduzione]
local AIM9_LOOK = Get_Visuals_GUISettings_Preset and Get_Visuals_GUISettings_Preset("MDRN_M_A_AIM9")
declare_loadout({
	category = CAT_AIR_TO_AIR, CLSID = "{OV10_AIM9L}", Picture = "us_AIM-9L.png", displayName = _("LAU-7 - AIM-9L"),
	wsTypeOfWeapon = "weapons.missiles.AIM-9L", attribute = { 4, 4, 32, 111 }, Cx_pil = 0.0007, Count = 1, Weight_Empty = 114 * LB, Weight = 310 * LB,
	Elements = { { ShapeName = "aero-3b", IsAdapter = true }, { ShapeName = "AIM-9L", connector_name = "Point" } }, settings = AIM9_LOOK,
})
declare_loadout({
	category = CAT_AIR_TO_AIR, CLSID = "{OV10_AIM9M}", Picture = "us_AIM-9L.png", displayName = _("LAU-7 - AIM-9M"),
	wsTypeOfWeapon = { wsType_Weapon, wsType_Missile, wsType_AA_Missile, AIM_9 }, attribute = { 4, 4, 32, 111 }, Cx_pil = 0.0007, Count = 1, Weight_Empty = 114 * LB, Weight = 310 * LB,      -- AIM_9 = la M di serie (aim9_family.lua)
	Elements = { { ShapeName = "aero-3b", IsAdapter = true }, { ShapeName = "AIM-9", connector_name = "Point" } }, settings = AIM9_LOOK,
})
