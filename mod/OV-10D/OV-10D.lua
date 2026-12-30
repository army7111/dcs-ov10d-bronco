-- OV-10D Bronco - definizione dell'aereo per DCS World.
-- Il nome interno e' "OV-10D-Open" ("OV-10A-Open" fino alla 0.2.0): finisce nelle missioni salvate e nei profili dei comandi, non va piu' cambiato.
-- Fonti dei numeri in reference/flight_data.md. Dove e' scritto STIMA il valore non viene da un documento.
-- I campi "per l'IA" servono solo agli aerei pilotati dal computer; il giocatore usa il modello di volo esterno (fm/).
-- Assi: x avanti, y in alto, z a destra, in metri dall'origine del modello 3D.

-- Carichi esterni: solo quelli che un Bronco ha portato davvero in servizio (reference/armamento_storico.md) e che il manuale ammette sull'OV-10D, stazione per
-- stazione (reference/carichi_ov10d_1992.md; per il SUU-11 il NATOPS del 1982). Autorizzati ma senza impiego trovato, quindi esclusi: Mk 83, Snakeye, Mk 77,
-- razzi controcarro e a freccette, SUU-44/A, serbatoio da 300 galloni. {OV10_...} = Weapons.lua.
local TANK_150, TANK_230 = "{OV10_TANK_150GAL}", "{OV10_TANK_230GAL}"
-- con il serbatoio da 150 galloni le stazioni 2 e 4 accettano carichi fino a 12 pollici di diametro [TACMAN A-8, nota 13]: fuori i piu' grossi.
-- Per il 230, piu' largo, la stessa regola e' una STIMA
local NO_TANK = { { station = 3, loadout = { TANK_150, TANK_230 } } }
local bombs = {                                                                     -- Bronco venezuelani (1992) e filippini (2017)
	{ CLSID = "{90321C8E-7ED1-47D4-A160-E074D5ABD902}" },                            -- Mk-81
	{ CLSID = "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}" },                            -- Mk-82
}
local rockets_7 = {
	{ CLSID = "{4F977A2A-CD25-44df-90EF-164BFA2AE72F}" },                            -- LAU-68, 7 M156 al fosforo: segnalazione, Vietnam e Golfo
	{ CLSID = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}" },                            -- LAU-68, 7 M151 esplosivi: Vietnam e Golfo
	{ CLSID = "{647C5F26-BDD1-41e6-A371-8DE1E4CC0E94}" },                            -- LAU-68, 7 M257 illuminanti: Golfo, VMO-2
}
local zuni = {
	{ CLSID = "{OV10_LAU10_WP}", wide = true },                                       -- LAU-10, 4 Zuni al fosforo: Marines, Vietnam e Golfo
	{ CLSID = "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", wide = true },                -- LAU-10, 4 Zuni esplosivi: VAL-4, Vietnam
}
local lau61  = { CLSID = "{FD90A1DC-9147-49FA-BF56-CB83EF0BD32B}", wide = true }     -- LAU-61, 19 M151: VAL-4, solo sponsoni
local flares = { CLSID = "{CAE48299-A294-4bad-8EE6-89EFC5DCDF00}", wide = true }     -- SUU-25, 8 LUU-2: Golfo. Ali escluse: il TACMAN si contraddice (1-14 contro A-7)
local suu11  = { CLSID = "{OV10_SUU11}" }                                            -- minigun: VAL-4
-- CBU-55, aria-combustibile: VAL-4. Con le alette aperte, come nel nostro modello, sta su 1-3-5 oppure su 2-4: mai due vicine [TACMAN A-5]. Lo stesso foglio ne ammette
-- cinque con le alette ripiegate, che il modello non ha: aperte sono larghe 0.51 m e le stazioni distano 0.44-0.46 m, due vicine si compenetrano
local CBU55 = "{OV10_CBU55}"
local cbu55  = { CLSID = CBU55, wide = true }
-- GPU-2/A: solo stazioni 2 e 4, con le vicine vuote [TACMAN A-1; NATOPS 1-69]. L'editor applica solo le regole dell'arma appena messa (me_loadout.lua, applyRulesToPylons):
-- il divieto sta percio' da tutt'e due le parti. Senza loadout vale per qualunque carico, come in F-15E.lua
local GPU2A = "{OV10_GPU2A}"
local function gpu2a(st) return { CLSID = GPU2A, forbidden = { { station = st - 1 }, { station = st + 1 } } } end
local function beside(...)                                                           -- regola delle stazioni 1, 3 e 5
	local near = { ... }
	return function(e)
		local no = {}
		for i, st in ipairs(near) do no[i] = { station = st, loadout = { GPU2A, e.CLSID == CBU55 and CBU55 or nil } } end
		return { CLSID = e.CLSID, forbidden = no }
	end
end
-- copie delle voci con le regole della stazione: DCS vuole tabelle separate
local function list(rule, ...)
	local out = {}
	for _i, t in ipairs({ ... }) do
		for _j, e in ipairs(t.CLSID and { t } or t) do out[#out + 1] = rule(e) end
	end
	return out
end
local function inner(st)                                                             -- regola delle stazioni 2 e 4
	return function(e)
		if e.CLSID ~= CBU55 then return { CLSID = e.CLSID, forbidden = e.wide and NO_TANK or nil } end
		return { CLSID = CBU55, forbidden = { { station = 3, loadout = { TANK_150, TANK_230, CBU55 } }, { station = st == 2 and 1 or 5, loadout = { CBU55 } } } }
	end
end
-- add_mass = il pilone alare, 132 lb la coppia [FO-5], che si monta solo con un carico; campo come in F-5E.lua
local function wing(e) return { CLSID = e.CLSID, add_mass = 29.9 } end
local function outer_stores(near) return list(beside(near), rockets_7, zuni, lau61, flares, suu11, cbu55, bombs) end      -- stazioni 1 e 5
local function inner_stores(st)                                                                                           -- stazioni 2 e 4
	local out = list(inner(st), rockets_7, zuni, lau61, flares, suu11, cbu55, bombs)
	out[#out + 1] = gpu2a(st)
	return out
end
local center_stores = list(beside(2, 4), { CLSID = TANK_150 }, { CLSID = TANK_230 }, flares, cbu55, bombs)   -- stazione 3: niente razzi
-- Il SUU-11 al centro il NATOPS lo ammette (fig. 1-31), ma le canne stanno fra 1.14 e 1.24 m sotto l'origine e la torretta scende a 1.25: i colpi la attraversano. L'uso storico al centro e' dell'OV-10A, senza torretta
local wing_stores   = list(wing, rockets_7, zuni, { CLSID = "{OV10_AIM9L}" }, { CLSID = "{OV10_AIM9M}" },
                            { CLSID = "{AIM-9M-ON-ADAPTER}" },                     -- la M di serie: solo per le missioni gia' salvate
                            { CLSID = "{OV10_TANK_100GAL}" })

-- Vampa di uno degli M60C: arg = argomento del modello (blender/scripts/muzzle_flash.py, reference/dcs/07_contratto.md), uno per canna perche' le quattro non sparano insieme.
-- Campi e numeri come nei moduli di serie (F-5E.lua, F-100D.lua: duration 0.02, attenuation 2, light_pos mezzo metro davanti alla volata). Il lampo vero dura 3 ms [DTIC ADA194986, per
-- il 20 mm]: 0.03 s sono uno o due fotogrammi, il meno che si veda sempre [STIMA]; a 550 colpi al minuto ne passano 0.11 da un colpo all'altro, quindi lampeggia e non resta accesa.
local function flash(arg) return { name = "FireEffect", arg = arg, duration = 0.03, attenuation = 2, light_pos = { 0.5, 0, 0 } } end

-- Un solo faro fisso nella punta del muso, per atterraggio e rullaggio [NATOPS 1-37, fig. 1-1 n. 29]
local nose_lamp = { typename = "collection", lights = { { typename = "argumentlight", argument = 208 } } }

-- Nastro degli M60C: un tracciante ogni cinque colpi [Project CHECO, DTIC ADA487280, pag. 13: OV-10A dell'USAF, Misty Bronco, aprile 1969; per i Marines nel 1991 STIMA]
local function m60c(arg, pos)     -- ov10_tracer_belt: Weapons.lua
	return ov10_tracer_belt(gun_mount("M_60", { count = 500 }, { gun = { rates = { 550 } }, muzzle_pos = pos, max_burst_length = 500, effects = { flash(arg), smoke_effect() } }))
end
local uhf_channels = {}
for i = 1, 20 do uhf_channels[i] = { name = _("Channel " .. i), default = 250.0 + i, modulation = _("AM"), connect = i == 1 or nil } end

local OV10D = {
	Name                 = "OV-10D-Open",
	DisplayName          = _("OV-10D Bronco (open)"),
	date_of_introduction = 1968.07,
	country_of_origin    = "USA",
	Picture              = "OV-10D-Open.png",
	Rate                 = 30,
	Shape                = "ov10d_open",
	WorldID              = WSTYPE_PLACEHOLDER,

	shape_table_data = {
		{
			file        = "ov10d_open",
			life        = 16,
			vis         = 3,
			desrt       = "Fighter-2-crush",
			fire        = { 300, 2 },
			username    = "OV-10D-Open",
			index       = WSTYPE_PLACEHOLDER,
			classname   = "lLandPlane",
			positioning = "BYNORMAL",
			drawonmap   = true,
		},
	},

	mapclasskey = "P0091000025",
	attribute   = { wsType_Air, wsType_Airplane, wsType_Battleplane, WSTYPE_PLACEHOLDER, "Battleplanes", "Transports" },      -- "Transports": l'editor lo chiede per i compiti di carico
	Categories  = {},

	-- ------------------------------------------------------------ pesi
	M_empty       = 4560,   -- 9816 lb con equipaggio e senza carburante [NATOPS OV-10D, cap. 11] + 150 lb delle quattro M60C [FO-5] + 40 kg di nastri e bossoli che DCS non conta (59 kg i 2000 colpi, 19 nel registro) [STIMA]
	M_nominal     = 5296,   -- M_empty e carburante interno pieno; il NATOPS OV-10D da' 11370 lb (5157 kg) senza armi
	M_max         = 6552,   -- 14444 lb [NATOPS OV-10D 1-62]
	M_fuel_max    = 736,          -- 1622 lb utilizzabili in cinque serbatoi alari [NATOPS 1-21]
	defFuelRatio  = 1.0,
	H_max         = 9000,   -- circa 29500 ft a 11400 lb [NATOPS OV-10D fig. 11-27: 32500 ft a 10000 lb, 28100 a 12000]
	average_fuel_consumption = 0.072,   -- kg/s in crociera: circa 570 lb/h [NATOPS OV-10D fig. 11-32]

	-- ------------------------------------------------------------ prestazioni per l'IA
	CAS_min         = 38,         -- circa 74 kt
	V_opt           = 82,   -- 160 KCAS: massima autonomia chilometrica s.l.m. [NATOPS OV-10D fig. 11-32]
	V_take_off      = 43,   -- circa 84 KIAS a 11400 lb, flap 20 [NATOPS OV-10D: 80 a 10000 lb]
	V_land          = 40,   -- circa 78 KIAS [STIMA: 1.15 volte lo stallo con flap 40]
	V_max_sea_level = 133.2,   -- 259 kt a potenza militare [NATOPS OV-10D fig. 11-32]
	V_max_h         = 134,   -- circa 261 KTAS a 10000 ft [NATOPS OV-10D fig. 11-33]
	Vy_max          = 17.0,   -- circa 3350 ft/min a 11400 lb [banco di prova; NATOPS OV-10D: 5000 ft in 1.3 min a 10000 lb]
	Mach_max        = 0.55,   -- 350 KIAS [NATOPS OV-10D 1-62]
	Ny_min          = -1.0,   -- [NATOPS OV-10D fig. 1-30]
	Ny_max          = 4.5,   -- [NATOPS OV-10D fig. 1-30, fino a 13142 lb]
	Ny_max_e        = 4.5,
	AOA_take_off    = 0.14,
	bank_angle_max  = 60,
	range           = 970,   -- circa 525 nmi con carburante interno a 10000 ft [calcolata da NATOPS OV-10D fig. 11-33, riserva 10%]

	has_afteburner              = false,
	has_speedbrake              = false,
	has_differential_stabilizer = false,
	bigParkingRamp              = false,
	stores_number               = 8,
	tand_gear_max               = math.tan(math.rad(55)),   -- sterzo del ruotino 55 gradi [secondario]

	-- ------------------------------------------------------------ carrello
	-- Misurato col registro di diagnosi (14/12): *_gear_pos e' il punto di contatto della ruota ad ammortizzatore
	-- esteso; l'aereo compare a (-gear_pos.y - |normal_weight_stroke|) dal suolo, cioe' con gli ammortizzatori gia'
	-- schiacciati di |normal_weight_stroke| (misure: 1.806 m con -1.90/-0.10; 1.450 m con -1.672/-0.228).
	-- La compressione che DCS riferisce al modello di volo e' una frazione della corsa (0..1).
	-- normal_weight_stroke = schiacciamento d'equilibrio a 5315 kg coi valori di Suspension.lua (banco fm/test/gear.cpp).
	-- x degli assi ruota esteso-statico dal trittico [NR70H-570 pag. A3-3, quota zero = bordo d'attacco FS 166.07; NATOPS OV-10D fig. 1-6];
	-- y = -(1.90 + schiacciamento), cosi' a terra l'aereo sta alla quota del trittico; stessi numeri in blender/scripts/gear.py.
	nose_gear_pos                            = { 2.82, -2.209, 0.0 },
	nose_gear_amortizer_direct_stroke        = 0.0,
	nose_gear_amortizer_reversal_stroke      = -0.420,       -- corsa della ruota 16.5 in [NR70H-570]
	nose_gear_amortizer_normal_weight_stroke = -0.309,
	nose_gear_wheel_diameter                 = 0.564,        -- raggio di rotolamento 11.09 in [NR70H-570]
	main_gear_pos                            = { -0.729, -2.217, 2.26 },
	main_gear_amortizer_direct_stroke        = 0.0,
	main_gear_amortizer_reversal_stroke      = -0.442,       -- corsa della ruota 17.4 in [NR70H-570]
	main_gear_amortizer_normal_weight_stroke = -0.317,
	main_gear_wheel_diameter                 = 0.656,        -- raggio di rotolamento 12.9 in [NR70H-570]

	-- ------------------------------------------------------------ geometria
	wing_area   = 27.03,          -- 291 sq ft [NR70H-570]
	wing_span   = 12.19,          -- 40 ft [NR70H-570]
	wing_type   = 0,
	wing_tip_pos = { 0.0, 0.55, 6.09 },   -- mezza apertura, piano alare del modello 3D (h 2.45): scie d'estremita'
	length      = 12.88,   -- 42 ft 3 in senza asta anemometrica [NATOPS OV-10D 1-1]
	height      = 4.62,           -- 15 ft 2 in [musei]
	thrust_sum_max = 3180,   -- kgf, spinta statica delle due eliche [calcolata dal banco di prova]
	thrust_sum_ab  = 3180,
	flaps_maneuver = 0.5,
	RCS            = 4.0,         -- STIMA
	IR_emission_coeff    = 0.15,  -- STIMA
	IR_emission_coeff_ab = 0.0,
	brakeshute_name      = 0,
	is_tanker            = false,
	air_refuel_receptacle_pos = { 0, 0, 0 },

	engines_count = 2,
	-- Bocca dei soppressori infrarossi, sul fianco esterno delle gondole: contratto cap. 7, dal modello 3D (controllo: tools/check_positions.py).
	-- Bocca posteriore a uovo, 0.35 x 0.25 m, che guarda indietro (blender/scripts/nacelle.py, NOZZLE): il diametro e' quello del cerchio di pari area.
	engines_nozzles = {
		[1] = { pos = { -0.56, 0.06, -2.775 }, elevation = 0, diameter = 0.264, exhaust_length_ab = 1.0, exhaust_length_ab_K = 0.76, smokiness_level = 0.02 },
		[2] = { pos = { -0.56, 0.06,  2.775 }, elevation = 0, diameter = 0.264, exhaust_length_ab = 1.0, exhaust_length_ab_K = 0.76, smokiness_level = 0.02 },
	},
	sounderName = "Aircraft/Planes/OV-10D-Open",   -- Sounds/Sounders: suoni sintetizzati da tools/make_sounds.py

	crew_size = 2,
	-- Eiezione. Sedili LW-3B [NATOPS 1-43], uomini e paracadute nostri: blender/scripts/ejection.py, controllo tools/check_ejection.py.
	-- Campi e forma: C-101.lua 218-267 e MB-339A.lua 118-165, biposto coi sedili che sfondano il tettuccio come qui [1-41]. drop_canopy_name = 0: niente tettuccio da staccare [MB-339A.lua 126].
	-- Osservatore per primo, pilota 0.4 s dopo [1-43]: qui si dichiara solo l'ordine, per i ritardi non c'e' un campo noto.
	-- pos = origine dei sedili negli EDM: con questi numeri coincidono con quelli del modello esterno. Se si sposta il punto di vista, guardare qui (A-4E-C: "changes the position of the cockpit view").
	-- Velocita' aggiunta { avanti, alto, destra } m/s: 15 gradi indietro come lo schienale del modello, modulo del MB-339 = STIMA. Lato: quello del paracadute, pilota a sinistra e osservatore a destra [1-43].
	-- ejection_play_arg (440 e 441) resta fuori: C-101 e MB-339 ce l'hanno, ma potrebbe portare l'argomento a 1 di colpo e saltare i vetri che volano. Da mettere solo se il Bailout qui sotto non rompe il vetro.
	crew_members = {
		[1] = {
			ejection_seat_name = "ov10_seat_pilot", pilot_name = "ov10_crew_parachute", drop_parachute_name = "ov10_parachute_down", drop_canopy_name = 0,
			ejection_through_canopy = true, bailout_arg = -1, ejection_added_speed = { -4.0, 15, -0.4 }, pos = { 2.70, -0.10, 0.0 },
			canopy_pos = { 2.70, 0.75, 0.0 }, ejection_order = 2, can_be_playable = true,
			role = "pilot", role_display_name = _("Pilot"),
			pilot_body_arg = 50,       -- modello esterno: 0 tutto, da 0.5 senza figura, da 0.99 senza sedile e con le guide (come MB-339A.lua 131)
		},
		[2] = {
			ejection_seat_name = "ov10_seat_observer", pilot_name = "ov10_crew_parachute", drop_parachute_name = "ov10_parachute_down", drop_canopy_name = 0,
			ejection_through_canopy = true, bailout_arg = -1, ejection_added_speed = { -3.9, 14.5, 0.4 }, pos = { 1.45, 0.0, 0.0 },
			canopy_pos = { 1.45, 0.85, 0.0 }, ejection_order = 1, can_be_playable = false,
			role = "observer", role_display_name = _("Observer"),
			pilot_body_arg = 472,
		},
	},

	-- Ordine letto nei moduli installati (C-101, A-6E, A-10A): fusoliera, ala interna destra, sinistra, media destra, sinistra, esterna destra, sinistra, motori
	fires_pos = {
		[1] = {  0.0, 0.5,   0.0 },
		[2] = { -0.6, 0.55,  1.21 },
		[3] = { -0.6, 0.55, -1.21 },
		[4] = { -0.6, 0.55,  3.2 },
		[5] = { -0.6, 0.55, -3.2 },
		[6] = { -0.6, 0.55,  4.8 },
		[7] = { -0.6, 0.55, -4.8 },
		[8] = {  0.3, 0.0,   2.2 },
		[9] = {  0.3, 0.0,  -2.2 },
	},

	-- Animazioni trasmesse in rete: contratto, cap. 2. Sono 50 (la 438, luce di lancio, serve a Missions/OV10_troops.lua sul server); il 32 di prima era una prudenza presa dall'A-4E-C, altri moduli installati ne
	-- dichiarano di piu' (FA-18C 34, AH-64D 41, CH-47F 52). DA PROVARE con due computer: per questo 86 (portellone) e 87 (porte sinistre) stanno davanti. Una voce entra qui solo quando esiste nel modello esterno.
	net_animation = { 0, 86, 87, 2, 3, 5, 9, 10, 11, 12, 15, 17, 18, 38, 50, 120, 123, 190, 191, 192, 193, 194, 200, 208, 407, 408, 413, 414, 420, 421, 422, 426, 427, 428, 437, 438, 440, 441, 472, 475, 476, 490, 491, 492, 493, 494, 495, 496, 497, 498 },

	-- Porte destre del tettuccio, quelle usate di solito [NATOPS 1-41]; 3 s e' una STIMA (sono a mano). Bailout senza JettisonCanopy ne' TearCanopy: i sedili
	-- sfondano i pannelli superiori [1-41], porte e telai restano. Door0 = pilota, Door1 = osservatore, come C-101.lua 275-290 e MB-339A.lua 168-180 (li' tutte e due col 38, come qui).
	-- 440 e 441: vetro sopra il pilota e sopra l'osservatore, 0 intero, 1 solo l'orlo rotto. "to ... in" dentro Bailout come I-16 (entry.lua 881). 0.9 s = T di canopy_break.py, STIMA:
	-- cambiarlo qui rallenta o accelera i pezzi. Lo Sleep di 0.33 s aspetta il sedile: senza, in DCS il vetro parte circa 0.3 s prima. Provato il 29/12.
	mechanimations = {
		Door0 = {
			{ Transition = { "Close", "Open" }, Sequence = { { C = { { "Arg", 38, "to", 0.9, "in", 3.0 }, { "Arg", 426, "to", 0.9, "in", 3.0 } } } }, Flags = { "Reversible" } },
			{ Transition = { "Open", "Close" }, Sequence = { { C = { { "Arg", 38, "to", 0.0, "in", 3.0 }, { "Arg", 426, "to", 0.0, "in", 3.0 } } } }, Flags = { "Reversible", "StepsBackwards" } },
			{ Transition = { "Any", "Bailout" }, Sequence = { { C = { { "Sleep", "for", 0.33 } } }, { C = { { "Arg", 440, "to", 1.0, "in", 0.9 } } } } },
		},
		Door1 = {
			{ Transition = { "Close", "Open" }, Sequence = { { C = { { "Arg", 38, "to", 0.9, "in", 3.0 }, { "Arg", 426, "to", 0.9, "in", 3.0 } } } }, Flags = { "Reversible" } },
			{ Transition = { "Open", "Close" }, Sequence = { { C = { { "Arg", 38, "to", 0.0, "in", 3.0 }, { "Arg", 426, "to", 0.0, "in", 3.0 } } } }, Flags = { "Reversible", "StepsBackwards" } },
			{ Transition = { "Any", "Bailout" }, Sequence = { { C = { { "Sleep", "for", 0.33 } } }, { C = { { "Arg", 441, "to", 1.0, "in", 0.9 } } } } },
		},
		-- Portellone di carico: a mano, solo da terra [NATOPS OV-10D 1-47]; 5 s STIMA. Serve a InternalCargo per sapere se e' aperto.
		-- L'argomento 86 lo scrive la DLL a ogni passo (CargoDoor, ov10_exterior.h), come il 38 di Door0: DA VERIFICARE in DCS che il motore legga quello.
		CargoBayGates = {
			{ Transition = { "Close", "Open" }, Sequence = { { C = { { "Arg", 86, "to", 1.0, "in", 5.0 } } } }, Flags = { "Reversible" } },
			{ Transition = { "Open", "Close" }, Sequence = { { C = { { "Arg", 86, "to", 0.0, "in", 5.0 } } } }, Flags = { "Reversible", "StepsBackwards" } },
		},
	},

	-- Vano di carico: 105 x 30 x 39 in [NATOPS OV-10D 1-47], dalla soglia a s 6.62 del modello 3D in avanti. Uomini: 6 soldati [NATOPS OV-10A 1-4];
	-- 3 para', una squadra da ricognizione: scelta della mod. Il manuale ne da' 5 [NATOPS OV-10A 1-4], quello tattico 4 piu' un accompagnatore [TACMAN 10-95]; quello dell'OV-10D
	-- parla solo di merci (3200 lb al massimo, 200 lb/ft2). Capienza 6 x 100 kg; in DCS un soldato ne pesa 90 [provato il 27/12].
	-- Lanci: il portellone si smonta a terra [TACMAN 10-98] (437, comando 10107) e l'86 resta a 1. "deployable" guarda l'86, forma della rampa del C-130J: che DCS lanci dal menu di un
	-- aereo del giocatore e' DA PROVARE. Per DCS quindi basta il portellone aperto, che in volo resta un'emergenza [5-14]: se il lancio va, stringere con un meccanismo sul 437.
	-- para_unit_point: DA PROVARE anche se limita davvero qualcosa.
	-- seat_connector, deck_connector, unit_block: DA PROVARE IN DCS. Nomi e campi come nel Lua del CH-47F; orientamento letto dai connettori del suo EDM: origine sul pavimento,
	-- X = dove guarda l'uomo, Y = su. Qui SIT_POINT_0_0 ... _0_5, tutti rivolti a coda [TACMAN 10-95], i primi tre per il lancio; CARGO_VOLUME = scatola del vano (cargo_bay.seats).
	-- Se gli uomini finiscono storti o fuori, basta togliere queste tre righe: si torna a com'era.
	InternalCargo = {
		nominalCapacity = 600,
		maximalCapacity = 600,
		para_unit_point = 3,
		unit_point      = 6,
		area            = { 2.67, 0.76, 0.99 },
		far_wall_pos    = { 1.05, -0.805, 0 },		-- pavimento in fondo al vano, in mezzeria: la soglia (x -1.62) piu' 105 in; il pavimento scende di 3 gradi verso prua
		seat_connector  = "SIT_POINT",
		deck_connector  = "CARGO_VOLUME",
		unit_block      = { 0.44, 0.74 },			-- ingombro di un uomo, valori delle prove di lancio del 28/12: STIMA. DA RIVEDERE A TERRA: con { 0.50, 0.38 } sei uomini sedevano in due file
		out_door = {
			cargo_generic = {
				large = true, x = -1.62, z = 0, heading = math.rad(180),
				mechanicals = {
					close      = { "CargoBayGates", "Close" },
					deploy     = { "CargoBayGates", "Open" },
					board      = { "CargoBayGates", "Open" },
					deployable = { { mechanism = "CargoBayGates", states = { "Open" } } },
					boardable  = { { mechanism = "CargoBayGates", states = { "Open" } } },
				},
			},
			-- Uscita dei lanci di DCS (compito ParatroopersDrop dell'IA): senza, gli uomini spariscono; con questa escono e la calotta si apre [provato il 28/12].
			-- La usa l'aereo d'appoggio di Missions/OV10_troops.lua, che ricopia questa tabella
			rampa = {
				large = false, x = -1.62, z = 0, heading = math.rad(180),
				mechanicals = {
					close      = { "CargoBayGates", "Close" },
					deploy     = { "CargoBayGates", "Open" },
					board      = { "CargoBayGates", "Open" },
					deployable = { { mechanism = "CargoBayGates", states = { "Open" } } },
					boardable  = { { mechanism = "CargoBayGates", states = { "Open" } } },
				},
			},
		},
	},

	-- Casella dell'editor: parte col portellone gia' smontato. Il 437 qui serve all'anteprima e all'IA; al giocatore lo scrive la DLL. Peso del portellone NON TROVATO: nessuna massa
	AddPropAircraft = {
		{ id = "CargoDoorRemoved", control = "checkbox", label = _("Cargo Door Removed (no FLIR)"), defValue = false, arg = 437 },
		{ id = "RocketsSingle", control = "checkbox", label = _("Rocket launchers set to SINGLE (unchecked: RIPPLE)"), defValue = false },      -- si sceglie a terra sul lanciatore [TACMAN 4-12..4-16]: letta in weapon_system.lua
	},

	-- AN/ALE-39: 30 tubi per trave, sezioni da 10 e 20 [NATOPS 7-16]; c'e' solo sugli aerei con la modifica AFC 82. Meta' e meta': STIMA.
	passivCounterm = {
		CMDS_Edit = true, SingleChargeTotal = 60,
		chaff = { default = 30, increment = 10, chargeSz = 1 },
		flare = { default = 30, increment = 10, chargeSz = 1 },
	},
	-- Fianco esterno delle travi, dietro il vano del carrello [NATOPS fig. 1-1 n. 55]: contratto, cap. 7. Direzione STIMA. Nel Lua si contano da 0.
	chaff_flare_dispenser = {
		[1] = { dir = { 0, -0.3, -1 }, pos = { -2.78, 0.31, -2.47 } },
		[2] = { dir = { 0, -0.3,  1 }, pos = { -2.78, 0.31,  2.47 } },
	},

	detection_range_max  = 0,
	radar_can_see_ground = false,
	CanopyGeometry       = makeAirplaneCanopyGeometry(LOOK_GOOD, LOOK_GOOD, LOOK_GOOD),
	Sensors              = {},

	-- AN/ARC-51: 225.00-399.95 MHz a passi di 50 kHz [NATOPS 7-5]
	HumanRadio = {
		frequency = 251.0, editable = true, minFrequency = 225.0, maxFrequency = 399.95, modulation = MODULATION_AM,
	},
	-- I 20 canali [NATOPS 7-5], forma del F-5E (F-5E-3.lua:501). Il manuale non da' frequenze: 251..270 MHz sono le torri UHF del Caucaso
	-- (Mods/terrains/Caucasus/Radio.lua di DCS). Li usa solo Systems/uhf_radio.lua (UHF_REAL in controls.lua), che ripete gli stessi numeri.
	panelRadio = { [1] = { name = "UHF AN/ARC-51", range = { min = 225.0, max = 399.95 }, channels = uhf_channels } },

	-- Armamento. Fonte: NATOPS NAVAIR 01-OV10D-1, FO-5 (quattro M60C, 2000 colpi in tutto; cadenza 550 colpi al minuto, TACMAN fig. 4-10).
	-- Posizioni dai punti d'attacco del modello 3D (blender/scripts/build_exterior.py).
	-- max_burst_length: il nastro intero. Senza, la M_60 di DCS si ferma dopo 25 colpi a canna (provato il 27/12); il NATOPS non da' limiti di raffica.
	Guns = {
		m60c(467, { 1.40, -0.875, -0.845 }),
		m60c(468, { 1.40, -0.820, -0.725 }),
		m60c(469, { 1.40, -0.820,  0.725 }),
		m60c(470, { 1.40, -0.875,  0.845 }),
	},
	-- Stazioni 1..5: quattro sotto gli sponson e la 3 in mezzeria; 6 e 7: piloni alari.
	-- Numerazione da sinistra a destra [TACMAN 1-1 e fig. 1-10].
	Pylons = {
		pylon(1, 0, 0.020, -1.100, -0.90, { DisplayName = "1" }, outer_stores(2)),
		pylon(2, 0, 0.160, -1.050, -0.46, { DisplayName = "2" }, inner_stores(2)),
		pylon(3, 0, 0.000, -1.040,  0.00, { DisplayName = "3" }, center_stores),
		pylon(4, 0, 0.160, -1.050,  0.46, { DisplayName = "4" }, inner_stores(4)),
		pylon(5, 0, 0.020, -1.100,  0.90, { DisplayName = "5" }, outer_stores(4)),
		-- piloni alari: nel modello 3D compaiono solo se carichi (argomento 420, vedi fm/src/ov10_fm.cpp)
		-- W.S. 166.00 = 4.216 m [NR70H-570]. Order e DisplayName: nella pagina dei carichi stanno alle due estremita' (me_loadoututils.lua)
		pylon(6, 0, -0.050, 0.050, -4.216, { DisplayName = "L", Order = 0 }, wing_stores),
		pylon(7, 0, -0.050, 0.050,  4.216, { DisplayName = "R", Order = 8 }, wing_stores),
		-- stazione 8: non e' un pilone. "Portellone smontato" si sceglie anche a terra, dalla finestra di riarmo (Weapons.lua, {OV10_DOOR_OFF})
		pylon(8, 0, -3.000, -0.300, 0.00, { DisplayName = "DOOR", Order = 9 }, { { CLSID = "{OV10_DOOR_OFF}" } }),
	},

	Tasks = {
		aircraft_task(AFAC),
		aircraft_task(Reconnaissance),
		aircraft_task(CAS),
		aircraft_task(GroundAttack),
		aircraft_task(Transport),		-- truppe e merci nel vano [NATOPS OV-10A 1-4, OV-10D 1-47]
	},
	DefaultTask = aircraft_task(AFAC),

	-- ------------------------------------------------------------ modello di volo semplificato, SOLO per l'IA
	SFM_Data = {
		aerodynamics = {
			Cy0      = 0.18,     -- portanza ad alpha zero: profilo 64(2)A-315 calettato a +3 gradi
			Mzalfa   = 5.0,
			Mzalfadt = 0.9,
			kjx      = 2.3,
			kjz      = 0.0012,
			Czbe     = -0.016,
			cx_gear  = 0.027,    -- come nel modello esterno (CD_GEAR) [tarato sulla planata del NATOPS]
			cx_flap  = 0.050,
			cy_flap  = 0.70,     -- aumento di CL massimo con flap 40 [tarato sulle velocita' di avvicinamento]
			cx_brk   = 0.0,
			table_data = {
				-- M     Cx0     Cya     B      B4     Omxmax  Aldop  Cymax
				{ 0.00, 0.0255, 0.077, 0.072, 0.020, 1.75,  16.0,  1.45 },
				{ 0.10, 0.0255, 0.077, 0.072, 0.020, 1.75,  16.0,  1.45 },
				{ 0.20, 0.0255, 0.077, 0.072, 0.020, 1.75,  16.0,  1.45 },
				{ 0.30, 0.0255, 0.078, 0.072, 0.020, 1.75,  16.0,  1.43 },
				{ 0.40, 0.0260, 0.080, 0.072, 0.022, 1.60,  15.0,  1.38 },
				{ 0.50, 0.0275, 0.083, 0.074, 0.025, 1.40,  14.0,  1.30 },
				{ 0.60, 0.0330, 0.085, 0.080, 0.035, 1.00,  12.0,  1.15 },
			},
		},
		engine = {
			Nmg     = 65.0,      -- giri al minimo, % [secondario: circa 60% a terra]
			MinRUD  = 0,
			MaxRUD  = 1,
			MaksRUD = 1,
			ForsRUD = 1,
			type    = "TurboProp",   -- come C-130J e KC-130; typeng = 3, usato prima, li' non compare
			Nominal_RPM       = 100,
			Nominal_Fan_RPM   = 2000,   -- giri dell'elica (geo::PROP_RPM in fm/src/ov10_core.h)
			engines_count     = 2,
			prop_blades_count = 3,      -- passi delle pale e prop_direction: omessi come nel KC-130, nessuna fonte e le eliche sono controrotanti
			Startup_Prework   = 15.0,   -- come C-130J
			hMaxEng = 12,
			dcx_eng = 0.0085,
			cemax   = 0.37,
			cefor   = 0.37,
			dpdh_m  = 1000,
			dpdh_f  = 1000,
			table_data = {
				-- M     spinta totale delle due eliche a potenza militare, N [dal banco di prova]
				{ 0.00, 24300 },
				{ 0.09, 18800 },
				{ 0.18, 13400 },
				{ 0.27, 9600 },
				{ 0.36, 7400 },
				{ 0.45, 5900 },
				{ 0.60, 4300 },
			},
		},
	},

	-- una voce per ogni guscio del modello di collisione (nomi in blender/scripts/make_collision.py);
	-- DCS rifiuta il modello di danno se ne manca anche una, in un senso o nell'altro
	-- critical_damage: tutti STIMA per l'OV-10, dentro l'intervallo dei moduli ufficiali per la stessa cella (MB-339, MiG-21, F/A-18C, A-10, F4U: 1-10).
	-- args e deps_cells: contratto reference/dcs/08_danni.md, cap. 1. L'argomento vale il danno (0 intatto, 1 distrutto) e lo scrive DCS
	Damage = verbose_to_dmg_properties({
		["NOSE_CENTER"]         = { critical_damage = 5,  args = { 146 } }, -- muso con torretta e tubo di Pitot
		["CABIN"]               = { critical_damage = 10, args = { 65 } },
		["FUSELAGE_BOTTOM"]     = { critical_damage = 8,  args = { 152 } }, -- fusoliera sotto e dietro l'ala, vano di carico
		["FUSELAGE_TOP"]        = { critical_damage = 4,  args = { 151 } }, -- tettuccio e porte
		["FUSELAGE_LEFT_SIDE"]  = { critical_damage = 5,  args = { 154 } }, -- sponsone sinistro
		["FUSELAGE_RIGHT_SIDE"] = { critical_damage = 5,  args = { 153 } }, -- sponsone destro
		["CREW_1"]              = { critical_damage = 3 },                  -- pilota: nessun argomento, gli effetti li fa la DLL
		["CREW_2"]              = { critical_damage = 3 },                  -- osservatore
		["ENGINE"]              = { critical_damage = 3,  args = { 167 } }, -- gondola sinistra: motore, ogiva, scarico
		["ENGINE_R"]            = { critical_damage = 3,  args = { 161 } }, -- gondola destra
		["TAIL_LEFT_SIDE"]      = { critical_damage = 6,  args = { 158 } }, -- trave sinistra dietro il motore: non trascina la coda, la regge anche l'altra
		["TAIL_RIGHT_SIDE"]     = { critical_damage = 6,  args = { 157 } }, -- trave destra
		["WING_L"]              = { critical_damage = 6,  args = { 225 }, deps_cells = { "WING_L_OUT", "FLAP_L", "FLAP_L_OUT", "AILERON_L" } },
		["WING_R"]              = { critical_damage = 6,  args = { 215 }, deps_cells = { "WING_R_OUT", "FLAP_R", "FLAP_R_OUT", "AILERON_R" } },
		["WING_L_OUT"]          = { critical_damage = 5,  args = { 223 }, deps_cells = { "FLAP_L_OUT", "AILERON_L" } }, -- si stacca: rottame in DamageParts
		["WING_R_OUT"]          = { critical_damage = 5,  args = { 213 }, deps_cells = { "FLAP_R_OUT", "AILERON_R" } },
		["FLAP_L"]              = { critical_damage = 3,  args = { 227 }, droppable = true, droppable_shape = "ov10_rottame_flap_int_sx" },
		["FLAP_L_OUT"]          = { critical_damage = 3,  args = { 228 }, droppable = true, droppable_shape = "ov10_rottame_flap_est_sx" },
		["FLAP_R"]              = { critical_damage = 3,  args = { 217 }, droppable = true, droppable_shape = "ov10_rottame_flap_int_dx" },
		["FLAP_R_OUT"]          = { critical_damage = 3,  args = { 218 }, droppable = true, droppable_shape = "ov10_rottame_flap_est_dx" },
		["AILERON_L"]           = { critical_damage = 3,  args = { 226 }, droppable = true, droppable_shape = "ov10_rottame_alettone_sx" },
		["AILERON_R"]           = { critical_damage = 3,  args = { 216 }, droppable = true, droppable_shape = "ov10_rottame_alettone_dx" },
		["FIN_L_TOP"]           = { critical_damage = 4,  args = { 244 }, deps_cells = { "RUDDER_L" } },
		["FIN_R_TOP"]           = { critical_damage = 4,  args = { 241 }, deps_cells = { "RUDDER_R" } },
		["RUDDER_L"]            = { critical_damage = 2,  args = { 248 }, droppable = true, droppable_shape = "ov10_rottame_timone_sx" },
		["RUDDER_R"]            = { critical_damage = 2,  args = { 247 }, droppable = true, droppable_shape = "ov10_rottame_timone_dx" },
		["TAIL"]                = { critical_damage = 5,  args = { 159 }, deps_cells = { "ELEVATOR_L" } }, -- piano orizzontale
		["ELEVATOR_L"]          = { critical_damage = 3,  args = { 240 }, droppable = true, droppable_shape = "ov10_rottame_equilibratore" }, -- pezzo unico
		-- ruote: celle 83/84/85 di Damage.lua, a cui sono legate le gambe in Suspension.lua (damage_element).
		-- critical_damage = 3 come nell'A-4E-C; per l'OV-10 e' una STIMA
		["WHEEL_F"]             = { critical_damage = 3,  args = { 134 } }, -- gomma a terra oltre 0.5
		["WHEEL_L"]             = { critical_damage = 3,  args = { 136 } },
		["WHEEL_R"]             = { critical_damage = 3,  args = { 135 } },
	}),
	-- rottami delle ali: chiave 1000 + cella (23 WING_L_OUT, 24 WING_R_OUT) come in F-4E, C-101, F-104, AJS37. Le forme le fa blender/scripts/export_edm.py
	DamageParts = {
		[1000 + 23] = "ov10_rottame_ala_sx",
		[1000 + 24] = "ov10_rottame_ala_dx",
	},

	-- Avarie dell'editor di missione: gli id arrivano a ed_fm_on_planned_failure (Damage::fail in fm/src/ov10_damage.h). Forma della voce come in A-4E-C, C-101 e MB-339.
	-- L'elenco e' quello di reference/dcs/08_danni.md, cap. 5: un id in piu' o in meno lo trova tools/check_dmg_lua.py
	Failures = {
		{ id = "L_ENGINE",     label = _("Left Engine Failure"),                   enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "R_ENGINE",     label = _("Right Engine Failure"),                  enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "L_OIL",        label = _("Left Engine Oil System Failure"),        enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "R_OIL",        label = _("Right Engine Oil System Failure"),       enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "L_FIRE",       label = _("Left Nacelle Fire"),                     enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "R_FIRE",       label = _("Right Nacelle Fire"),                    enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "BOOST_PUMP",   label = _("Fuel Boost Pump Failure"),               enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "L_FUEL_LEAK",  label = _("Left Wing Fuel Leak"),                   enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "R_FUEL_LEAK",  label = _("Right Wing Fuel Leak"),                  enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "L_GEN",        label = _("Left Generator Failure"),                enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "R_GEN",        label = _("Right Generator Failure"),               enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "INV1",         label = _("No. 1 Inverter Failure"),                enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "INV2",         label = _("No. 2 Inverter Failure"),                enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "INV3",         label = _("No. 3 Inverter Failure (FLIR)"),         enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "HYD",          label = _("Hydraulic System Failure"),              enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "FLAPS",        label = _("Normal Flap System Failure"),            enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "NWS",          label = _("Nose Wheel Steering Failure"),           enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "L_AIL_CABLE",  label = _("Left Aileron Cable Failure"),            enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "R_AIL_CABLE",  label = _("Right Aileron Cable Failure"),           enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "L_TAIL_CABLE", label = _("Left Boom Tail Control Cable Failure"),  enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "R_TAIL_CABLE", label = _("Right Boom Tail Control Cable Failure"), enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "PITOT",        label = _("Pitot Tube Failure"),                    enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "AOA",          label = _("Angle of Attack Probe Failure"),         enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "GYRO",         label = _("MD-1 Attitude Gyro Failure"),            enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "COMPASS",      label = _("AN/ASN-75 Compass Failure"),             enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "TACAN",        label = _("AN/ARN-52 TACAN Failure"),               enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "UHF",          label = _("AN/ARC-51 UHF Radio Failure"),           enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "FM1",          label = _("AN/ARC-54 VHF-FM No. 1 Radio Failure"),  enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "FM2",          label = _("AN/ARC-131 VHF-FM No. 2 Radio Failure"), enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "HF",           label = _("AN/ARC-120 HF Radio Failure"),           enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "IFF",          label = _("AN/APX-64 IFF Transponder Failure"),     enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "FLIR",         label = _("AN/AAS-37 FLIR Turret Failure"),         enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
	},

	-- Luci esterne [NATOPS fig. 1-1, 1-37]. Vetri, aloni e luci vere stanno nel modello (blender/scripts/exterior_lights.py), accesi dagli argomenti: qui niente
	-- omnilight o spotlight, che all'IA darebbero una seconda luce. Questa tabella serve all'IA: dice a DCS quali argomenti muovere. Per il giocatore
	-- non disegna e non fa lampeggiare niente (foto di z_notte): gli argomenti, lampo compreso, li scrive la DLL secondo gli interruttori.
	-- Le tre d'avvicinamento (195-197) mancano apposta: DCS all'IA le accenderebbe tutte insieme.
	-- exposure = spenta se l'ala esterna e' distrutta (223 sinistra, 213 destra), stesse soglie dell'A-10A di DCS: DA PROVARE.
	lights_data = {
		typename = "collection",
		lights = {
			[WOLALIGHT_NAVLIGHTS] = {
				typename = "collection",
				lights = {
					{ typename = "argumentlight", argument = 190, exposure = { { 223, 0.245, 0.255, 1, 0 } } },   -- rossa, ala sinistra
					{ typename = "argumentlight", argument = 191, exposure = { { 213, 0.245, 0.255, 1, 0 } } },   -- verde, ala destra
					{ typename = "argumentlight", argument = 192 },                                               -- bianca, solo sulla deriva sinistra [n. 52]
				},
			},
			[WOLALIGHT_STROBES] = {   -- anticollisione sopra il piano di coda [n. 42] e sotto la fusoliera [n. 53]
				-- 90 lampi al minuto e mezzo periodo fra le due, come nella DLL (BEACON_HZ); durata del lampo STIMA
				typename = "collection",
				lights = {
					{ typename = "argnatostrobelight", argument = 193, period = 0.667, flash_time = 0.15, phase_shift = 0.0 },
					{ typename = "argnatostrobelight", argument = 194, period = 0.667, flash_time = 0.15, phase_shift = 0.5 },
				},
			},
			[WOLALIGHT_LANDING_LIGHTS]  = nose_lamp,
			[WOLALIGHT_TAXI_LIGHTS]     = nose_lamp,
			[WOLALIGHT_FORMATION_LIGHTS] = { typename = "collection", lights = { { typename = "argumentlight", argument = 200 } } },
		},
	},
}

-- Aereo d'appoggio per i lanci: DCS non fa saltare nessuno dall'aereo di un giocatore, solo da quelli dell'IA [provato il 28/12]. Missions/OV10_troops.lua ne crea uno per pochi secondi,
-- senza forma, senza armi e senza suoni, e poi lo toglie. Va ricopiato PRIMA di add_aircraft, che completa la tabella. Provato in volo il 30/12: tre usciti, tre vivi. In rete DA PROVARE
local function copy(t) if type(t) ~= "table" then return t end local r = {} for k, v in pairs(t) do r[k] = copy(v) end return r end
local JUMP = copy(OV10D)
JUMP.Name, JUMP.DisplayName, JUMP.Shape = "OV-10D-Jump", _("OV-10D paradrop helper (do not place)"), "ov10_jump"
JUMP.shape_table_data[1].file, JUMP.shape_table_data[1].username, JUMP.shape_table_data[1].drawonmap = "ov10_jump", "OV-10D-Jump", false
JUMP.Pylons, JUMP.Guns, JUMP.engines_nozzles = {}, {}, copy(OV10D.engines_nozzles)
for _i, n in ipairs(JUMP.engines_nozzles) do n.smokiness_level = 0 end
JUMP.stores_number, JUMP.RCS, JUMP.IR_emission_coeff = 0, 0.01, 0
for _i, k in ipairs({ "sounderName", "AddPropAircraft", "Failures", "lights_data", "net_animation", "passivCounterm", "chaff_flare_dispenser", "HumanRadio", "panelRadio", "Picture",
	"Damage", "DamageParts" }) do JUMP[k] = nil end      -- senza forma non ci sono celle: con la tabella DCS scrive "Corrupt damage model" [30/12]. Senza tabella anche CH-47F_bl1.lua

add_aircraft(OV10D)
add_aircraft(JUMP)
