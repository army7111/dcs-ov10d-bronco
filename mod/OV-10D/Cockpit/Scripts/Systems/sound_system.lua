-- OV-10D Bronco (open source): suoni in cabina. Legge solo parametri della DLL e degli altri dispositivi (contratto, cap. 5).
-- Onde e sdef li scrive tools/make_sounds.py. Volumi e curve sono STIME, da tarare in DCS.
local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local FOLDER = "Aircrafts/OV-10D-Open/"
local function P(n) return get_param_handle("OV10_" .. n) end
local p = {
	rpm = { P("RPM_L"), P("RPM_R") }, tq = { P("TQ_L"), P("TQ_R") }, asi = P("ASI"), canopy = P("CANOPY"),
	gear = P("GEAR_POS"), flaps = P("FLAPS"), nws = P("NWS"), wow = P("WOW"), shaker = P("SHAKER"), tit = P("TONE_TIT"), tcn = P("TCN_ID"), aim9 = P("AIM9_TONE"), msl = P("ICS_MSL"), fmtone = P("FM_TONE"), creak = P("CREAK"), crack = P("CRACK"),
	roll = P("SND_ROLL"), touch = P("SND_TOUCH"), touch_v = P("SND_TOUCH_V"), start = { P("SND_START_L"), P("SND_START_R") }, ign = { P("SND_IGN_L"), P("SND_IGN_R") },
	lit = { P("SND_LIT_L"), P("SND_LIT_R") }, buffet = P("SND_BUFFET"), rain = P("SND_RAIN"),
}
local TQ_FULL = 0.78          -- 1040 shp a 2000 giri = 2731 lb*ft sul quadrante da 3500
-- Livello: in T.O./LAND "propeller rpm is essentially constant. Changes in airspeed and power setting do not result in sound level variations" [ND 1-19]. Quindi il volume segue i giri e la
-- potenza sposta solo il timbro, dal fischio liscio della turbina al rombo dell'elica caricata, a livello costante. In NORMAL FLIGHT i giri scendono con la manetta e il volume con loro.
-- STIME: il livello (abbastanza basso da lasciar sentire ruote e appoggio), le quote dei tre suoni, il cubo dei giri (il rumore d'elica cala almeno cosi' in fretta: Gutin). Sopra il 95% dei giri non cresce piu'. Stessa regola in OV10_T76.lua
local LEVEL, R_PROP, R_LOAD, R_TURB = 0.027, 0.0604, 0.0534, 0.0187      -- livello di un motore e valori efficaci, curva A, delle onde cpt_prop, cpt_load, cpt_turbine coi loro sdef
local function mix(load)                                       -- volumi di elica, carico e turbina: la somma delle potenze sonore fa sempre LEVEL
	local g_load, g_turb = 0.45 * math.min(load, 1) ^ 1.3, 0.6 - 0.36 * math.min(load, 1)
	return math.sqrt(LEVEL ^ 2 - (g_load * R_LOAD) ^ 2 - (g_turb * R_TURB) ^ 2) / R_PROP, g_load, g_turb
end

-- Battimento: ogni elica ha il suo regolatore e nessun sincronizzatore; il pilota le accorda a orecchio con gli ultimi 2-3 gradi di leva, 100-101% [ND 1-19, "for use during propeller synchronization"].
-- La differenza sta solo nel suono, lancette e trazione restano uguali. STIME dentro il 99-100% del manuale: +-0.2% a leve pari (100 Hz: un battito ogni 2.5 s)
-- e 0.5% in meno da scarica a piena potenza, cosi' sfasando le leve il battito cambia. Gli stessi numeri in Sounds/Sounders/Aircraft/Engines/OV10_T76.lua
local GOVERNOR, DROOP = { 0.002, -0.002 }, 0.005
local function governed(i, n, load) return n * (1 + GOVERNOR[i] + DROOP * (0.5 - load)) end

-- levette, pulsanti e selettori che fanno clic: tutti gli ID del contratto 3.2, manopole escluse
local CLICKS = {
	"AIR_START_L", "AIR_START_R", "INST_PWR", "BATTERY", "GUARD_AIR_L", "GUARD_AIR_R", "GEAR", "COND_L", "COND_R", "PARK", "TRIM_SEL",
	"FLAP", "XFER_L", "XFER_C", "XFER_R", "FUEL_SOV_L", "FUEL_SOV_R", "GAGE_SEL", "GAGE_TEST", "TACAN_PWR", "GYRO_ERECT", "COMP_SET",
	"G_RESET", "MASTER_ARM", "LASER_ENABLE", "FLIR_CMD", "GUNS_L", "GUNS_R", "BOMB_ARM", "STA_LW", "STA_1", "STA_2", "STA_3", "STA_4",
	"STA_5", "STA_RW", "EMER_REL", "EMER_JETT", "EXT_MASTER", "ANTI_COLL", "FORM", "WING_TAIL", "FLOOD", "HIGH_INT", "STBY_COMP",
	"INDEXER", "R_LTS_TEST", "SIGHT_FIL", "CM_PWR", "CM_CHF", "CM_FLR", "CM_JMR", "CM_INIT_F", "FLIR_MODE", "FLIR_FOV", "FLIR_POL",
	"FLIR_GRAY", "FLIR_FOCUS", "LASER_ARM", "VIDEO_PWR", "TRACK_SENS", "INV3_CB", "CODE_1", "CODE_2", "CODE_3", "CODE_4", "TCN_TENS",
	"TCN_UNITS", "TCN_FUNC", "UHF_MHZ10", "UHF_MHZ1", "UHF_KHZ", "UHF_PRESET", "UHF_MODE", "UHF_FUNC", "UHF_SQ", "AM_SEL", "BLEED_L",
	"BLEED_R", "PITOT_HEAT", "TEMP", "RAM_AIR", "CKPT_AIR", "WIPER", "WIPER_FAST", "COMP_SLAVE", "SEAT_PINS", "LOCK_FL", "LOCK_FR",
	"LOCK_RL", "LOCK_RR", "START_L", "START_R", "GEN_L", "GEN_R", "SEAT_ADJ", "RUD_TRIM", "ALT_ELEV", "ALT_AIL", "ALT_RUD", "ALT_FLAPS",
	"YAW_DAMP", "LTS_TEST", "CM_INIT_CJ", "PTT_PUMP", "PTT_HYDP", "PTT_TRIM_R", "PTT_TRIM_A", "FLIR_BIT", "FLIR_SYSGO", "LRD_TST", "RALT_TEST",
	"FM1_MHZ", "FM1_KHZ", "FM1_MODE", "FM1_SQ", "RFM1_MHZ", "RFM1_KHZ", "RFM1_MODE", "RFM1_SQ", "FM_CMD", "RFM_CMD", "FM2_MHZ10", "FM2_MHZ1", "FM2_KHZ100", "FM2_KHZ50",
	"FM2_MODE", "FM2_SQ", "HF_MHZ", "HF_K100", "HF_K10", "HF_K1", "HF_MODE", "ICS_XMIT", "ICS_INT", "ICS_UHF", "ICS_VHF1", "ICS_HF", "ICS_HM", "ICS_VHF2", "ICS_TCN",
	"ICS_MSL", "ICS_HOT", "ICS_CALL",
	"IFF_MASTER", "IFF_MASTER_P", "IFF_CODE", "IFF_CODE_P", "IFF_AUDIO", "IFF_M1", "IFF_M2", "IFF_M3", "IFF_MC", "IFF_RAD", "IFF_IDENT", "IFF_M4", "IFF_1A", "IFF_1B", "IFF_3A", "IFF_3B",
	"IFF_3C", "IFF_3D", "IFF_REPLY_P", "IFF_TEST_P", "IFF_ANT", "IFF_EMER_G", "IFF_EMER",
}

local snd, clicks = {}, {}
local last_touch, touch_n, was_lit = nil, 0, {}
local age, last_gear, last_flaps, gear_t, flaps_t, last_crack = 0, nil, nil, 0, 0, nil

function post_initialize()
	local host = create_sound_host("COCKPIT", "2D", 0, 0, 0)
	for _i, n in ipairs({ "cpt_wind", "cpt_pump", "cpt_flaps", "cpt_shaker", "cpt_tit", "cpt_lock", "cpt_click", "cpt_creak", "cpt_crack",
		"cpt_roll", "cpt_buffet", "cpt_rain" }) do
		snd[n] = host:create_sound(FOLDER .. n)
	end
	-- quello che passa dall'interfono arriva in cuffia [7-4]: canale HEADPHONES di DCS, col suo volume, non attutito come i rumori dell'abitacolo
	local phones = create_sound_host("COCKPIT_ICS", "HEADPHONES", 0, 0, 0)
	for _i, n in ipairs({ "cpt_tacan", "cpt_aim9", "cpt_aim9_lock", "cpt_fmtone" }) do snd[n] = phones:create_sound(FOLDER .. n) end
	for i = 1, 2 do
		local b = i == 2 and "_b" or ""                   -- la destra ha un'onda sua, con altre fasi
		snd["prop" .. i] = host:create_sound(FOLDER .. "cpt_prop" .. b)
		snd["turbine" .. i] = host:create_sound(FOLDER .. "cpt_turbine")
		snd["load" .. i] = host:create_sound(FOLDER .. "cpt_load" .. b)
		for _j, n in ipairs({ "touch", "starter", "ign", "lit" }) do snd[n .. i] = host:create_sound(FOLDER .. "cpt_" .. n) end
	end
	snd.cpt_chirp = host:create_sound(FOLDER .. "cpt_chirp")
	for _i, id in ipairs(CLICKS) do clicks[#clicks + 1] = { P("SW_" .. id) } end
end

local function loop(s, on, pitch, gain)
	if on then
		if not s:is_playing() then s:play_continue() end
		s:update(pitch or 1, gain or 1, nil)
	elseif s:is_playing() then
		s:stop()
	end
end

local function once(s, pitch, gain)
	if s:is_playing() then s:stop() end
	s:update(pitch, gain, nil)
	s:play_once()
end

function update()
	age = age + DT
	local open = 1 + 0.8 * math.min(p.canopy:get() / 0.9, 1)      -- con le porte aperte entra piu' rumore

	for i = 1, 2 do
		local n = p.rpm[i]:get() * 1.2
		local load = math.min(math.max(p.tq[i]:get() / TQ_FULL, 0), 1.1)
		local tone = math.max(governed(i, n, load), 0.05)
		local g_prop, g_load, g_turb = mix(load)
		local spin = math.min(n / 0.95, 1)
		loop(snd["prop" .. i], n > 0.02, tone, spin ^ 3 * g_prop * open)
		loop(snd["load" .. i], n > 0.02 and load > 0.02, tone, spin ^ 3 * g_load * open)
		loop(snd["turbine" .. i], n > 0.02, tone, spin * g_turb * open)

		-- avviamento: il motorino stacca al 50% [ND 1-11] e la sua nota sale coi giri; candela dal 10%, anche con AIR START; il soffio quando prende la fiamma
		loop(snd["starter" .. i], p.start[i]:get() > 0.5, math.max(n / 0.5, 0.12), 0.35 + 0.65 * math.min(n / 0.2, 1))
		loop(snd["ign" .. i], p.ign[i]:get() > 0.5)
		local lit = p.lit[i]:get() > 0.5
		if lit and was_lit[i] == false and age > 2 then once(snd["lit" .. i], 1, 1) end
		was_lit[i] = lit
	end

	-- fruscio dell'aria: cresce con la pressione dinamica; quadrante da 40 a 400 nodi, 350 = limite [NATOPS 1-62]
	local kt = 40 + 360 * p.asi:get()
	local q = kt > 45 and (kt / 350) ^ 2 or 0
	loop(snd.cpt_wind, q > 0, 0.8 + 0.4 * kt / 350, 0.6 * q * open)

	-- scia sulla cellula e oltre i limiti (stesso numero che scuote la testa); pioggia sul plexiglas: piu' forte con la velocita'. Volumi STIMA
	local shake, wet = p.buffet:get(), p.rain:get()
	loop(snd.cpt_buffet, shake > 0.02, 0.9 + 0.2 * shake, shake ^ 0.6)
	loop(snd.cpt_rain, wet > 0.02, 0.95 + 0.1 * math.min(kt / 200, 1), wet ^ 0.7 * (0.45 + 0.55 * math.min(kt / 200, 1)) * open)

	-- ruote: rombo con la velocita' al suolo (centinaia di nodi); a ogni appoggio un colpo secondo la velocita' verticale, e lo stridio se la gomma era ferma
	local roll, touch = p.roll:get(), p.touch:get()
	loop(snd.cpt_roll, roll > 0.02, 0.65 + 0.5 * math.min(roll, 1.2), math.min(roll, 1.2) ^ 0.8)
	if last_touch and touch > last_touch and age > 1 then
		local v = p.touch_v:get()
		touch_n = touch_n % 2 + 1                           -- due voci: la seconda gamba non tronca la prima
		once(snd["touch" .. touch_n], 1.1 - 0.2 * v, math.min(0.25 + v, 1))
		if roll > 0.3 then once(snd.cpt_chirp, 0.9 + 0.2 * math.min(roll, 1), math.min(roll, 1)) end
	end
	last_touch = touch

	-- pompa idraulica elettrica, sopra il vano di carico: gira solo durante la corsa di carrello e ipersostentatori e con lo sterzo [NATOPS 1-28]
	local g, f = p.gear:get(), p.flaps:get()
	if last_gear then
		if math.abs(g - last_gear) > 1e-4 then gear_t = 0.3 else gear_t = gear_t - DT end
		if math.abs(f - last_flaps) > 1e-4 then flaps_t = 0.3 else flaps_t = flaps_t - DT end
		if age > 2 and g ~= last_gear and (g <= 0.001 or g >= 0.999) then snd.cpt_lock:play_once() end   -- blocco a fine corsa
	end
	last_gear, last_flaps = g, f
	loop(snd.cpt_pump, age > 2 and (gear_t > 0 or flaps_t > 0 or p.nws:get() > 0.5))
	loop(snd.cpt_flaps, age > 2 and flaps_t > 0)

	loop(snd.cpt_shaker, p.shaker:get() > 0.5)       -- motorino sulla pedaliera [NATOPS, avviso di stallo]
	loop(snd.cpt_tit, p.tit:get() > 0.5)             -- 1000 Hz, tre al secondo [NATOPS 1-15]
	loop(snd.cpt_tacan, p.tcn:get() > 0.001, 1, p.tcn:get())    -- nominativo in Morse: ritmo e volume li da' navcom.lua

	loop(snd.cpt_fmtone, p.fmtone:get() > 0.001, 1, p.fmtone:get())      -- FM fuori frequenza dopo un cambio [7-7]: volume da fm_hf_panel.lua

	local msl = p.msl:get()                          -- pomello MSL dell'interfono: 1 alla nascita, 0 = non si sente
	loop(snd.cpt_aim9, p.aim9:get() == 1 and msl > 0.001, 1, msl)      -- Sidewinder: ricerca, poi bersaglio agganciato (weapon_system.lua)
	loop(snd.cpt_aim9_lock, p.aim9:get() == 2 and msl > 0.001, 1, msl)

	-- cellula sotto carico, dalla DLL: scricchiola oltre il limite di g, un colpo secco ogni volta che l'ala si deforma o si rompe
	local creak, crack = p.creak:get(), p.crack:get()
	loop(snd.cpt_creak, creak > 0.02, 0.9 + 0.2 * creak, math.min(0.35 + creak, 1))
	if last_crack and crack > last_crack and age > 2 then snd.cpt_crack:play_once() end
	last_crack = crack

	-- clic: qualunque comando cambi valore, col mouse o da tasto. Nei primi secondi i dispositivi pubblicano lo stato di nascita: muto
	local hit = false
	for _i, c in ipairs(clicks) do
		local v = c[1]:get()
		if c[2] and math.abs(v - c[2]) > 0.02 then hit = true end
		c[2] = v
	end
	if hit and age > 3 then snd.cpt_click:play_once() end
end

need_to_be_closed = false
