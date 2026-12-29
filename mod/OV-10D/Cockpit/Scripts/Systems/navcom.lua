-- OV-10D Bronco (open source): TACAN AN/ARN-52, indicatore BDHI, cifre e comandi delle radio, interfono, pressione dell'altimetro, orologio.
-- NATOPS NAVAIR 01-OV10D-1: TACAN 7-10..7-12, BDHI 7-12, UHF 7-5, altimetro 7-15, FO-2 per le barre.
--
-- LIMITI DI QUESTA VERSIONE
--   * Stazioni TACAN e VORTAC della mappa, piu' navi e mezzi della missione seguiti lungo la rotta scritta nel file (limiti in mission_beacons.lua). Aerocisterne no.
--   * Il rilevamento TACAN e' magnetico [7-10] con la declinazione del posto dell'aereo, non della stazione: DCS non dice come e' orientata la stazione.
--   * La lancetta 1 (UHF/ADF) si muove solo in ADF: rilevamento della radio UHF di DCS; TACAN aria-aria: nessuna distanza.
--   * Radio: le manopole le leggono Systems/uhf_panel.lua (con UHF_REAL, controls.lua) e fm_hf_panel.lua, l'interfono ics_panel.lua, l'IFF iff_panel.lua: li carica questo file.
--   * Nominativo TACAN: si sente se la stazione e' agganciata e il pomello TCN dell'ICS e' tirato. FM n. 2 su HOME: il rilevamento si perde [7-8], la lancetta 2 resta ferma.
--   * Bussola: SLAVED / FREE, PUSH TO SET e la rosa sono della DLL (fm/src/ov10_compass.h); qui si misurano declinazione e inclinazione del campo.
-- GUASTI (08_danni.md, cap. 3). TACAN: distanza coperta, lancetta che cerca, niente nominativo. Bussola: la rosa la calcola e la guasta
-- la DLL (OV10_HSI resta ferma); qui il rilevamento TACAN continua a leggersi giusto sulla rosa ferma.
dofile(LockOn_Options.script_path .. "command_defs.lua")
dofile(LockOn_Options.script_path .. "Systems/switches.lua")

dofile(LockOn_Options.script_path .. "controls.lua")
dofile(LockOn_Options.script_path .. "Systems/ics_panel.lua")
if UHF_REAL then dofile(LockOn_Options.script_path .. "Systems/uhf_panel.lua") end
dofile(LockOn_Options.script_path .. "Systems/fm_hf_panel.lua")
dofile(LockOn_Options.script_path .. "Systems/iff_panel.lua")
dofile(LockOn_Options.script_path .. "Systems/mission_beacons.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)
local sensor_data = get_base_data()

local function P(n) return get_param_handle("OV10_" .. n) end
local p_hdg, p_baro = P("HSI"), P("BARO")                  -- rosa della BDHI, della DLL
local p_b1, p_b2, p_flag, p_clk_h, p_clk_m, p_ch = P("BDHI_1"), P("BDHI_2"), P("BDHI_FLAG"), P("CLK_H"), P("CLK_M"), P("UHF_CH")
local p_ident = P("TCN_ID")
local p_msl, p_tone = P("ICS_MSL"), P("FM_TONE")            -- per sound_system.lua: volume del tono del Sidewinder e del tono fuori frequenza delle FM
local D = { BARO = {}, DME = {}, TCN = {}, UHF = {} }
for i = 1, 5 do
	if i <= 4 then D.BARO[i] = P("BARO_D" .. i) end
	if i <= 3 then D.DME[i], D.TCN[i] = P("DME_" .. i), P("TCN_D" .. i) end
	D.UHF[i] = P("UHF_D" .. i)
end

local BARO_MIN, BARO_MAX, BARO_STEP = 28.10, 31.00, 0.01      -- inHg [7-15]; passo per tacca del mouse [STIMA]
local baro = 29.92

-- ------------------------------------------------------------ tamburi: valore = cifra / 10, ciascuno gira nell'ultimo decimo del precedente
local function drums(list, x)
	local carry = nil
	for i = #list, 1, -1 do
		local d = x % 10
		if carry == nil then
			carry = d
		else
			carry = math.floor(d) + math.max(0, carry - 9)
		end
		list[i]:set((carry % 10) / 10)
		x = math.floor(x / 10)
	end
end

local function show_baro()
	p_baro:set(baro)
	drums(D.BARO, baro * 100)
end

local sw
local acquired = 0                     -- s di segnale ricevuto
local lost_b, lost_d = 99, 99          -- s dalla perdita
local function changed(id, x)
	if id == "BARO" then
		baro = math.max(BARO_MIN, math.min(BARO_MAX, baro + x / 0.05 * BARO_STEP))
		show_baro()
	elseif id == "TCN_TENS" or id == "TCN_UNITS" or id == "TCN_FUNC" then
		acquired, lost_b, lost_d = 0, 99, 99
	else iff_changed(id, x) end
end
sw = make_switches(dev, "NAV", changed)

-- ------------------------------------------------------------ campo magnetico per la DLL, in gradi
-- Declinazione = prua della griglia - prua magnetica, tutte e due dai sensori di DCS: cosi' la rosa segna la prua magnetica di DCS qualunque sia la convergenza
-- della mappa. getHeading cresce in senso antiorario, getMagneticHeading in senso orario. L'inclinazione viene dal modulo magvar di DCS, che nell'abitacolo e'
-- DA PROVARE; se non c'e', dipolo: tan I = 2 tan(latitudine) [STIMA]
local p_mag_ok, p_var, p_dip, p_lat = P("MAG_OK"), P("MAG_VAR"), P("MAG_DIP"), P("MAG_LAT")
local MAG_EVERY, MAG_PITCH = 1, 60     -- s fra due misure; oltre questo beccheggio la prua non e' affidabile [STIMA]
local mag_t, mag_said = 0, false
local has_magvar, magvar = pcall(require, "magvar")
has_magvar = has_magvar and type(magvar) == "table" and magvar.get_mag_incl ~= nil

local function wrap180(x) return (x + 180) % 360 - 180 end
local function magnetic()
	if math.abs(math.deg(sensor_data.getPitch())) > MAG_PITCH then return end
	local var = wrap180(math.deg(-sensor_data.getHeading() - sensor_data.getMagneticHeading()))
	local x, _y, z = sensor_data.getSelfCoordinates()
	local geo = lo_to_geo_coords(x, z)
	local dip, from = math.deg(math.atan(2 * math.tan(math.rad(geo.lat)))), "dipolo"
	if has_magvar then
		local ok, i = pcall(magvar.get_mag_incl, geo.lat, geo.lon)       -- entrano gradi, escono radianti
		if ok and type(i) == "number" and i ~= 0 and math.abs(i) < math.pi / 2 then dip, from = math.deg(i), "magvar" end
	end
	if var ~= var or dip ~= dip then return end
	p_var:set(var) p_dip:set(dip) p_lat:set(geo.lat) p_mag_ok:set(1)
	if not mag_said and log then
		mag_said = true
		local ok, d = pcall(function() return math.deg(magvar.get_mag_decl(geo.lat, geo.lon)) end)
		log.info(string.format("OV-10 bussola: griglia - magnetica %.2f gradi, magvar %s, inclinazione %.1f da %s, lat %.2f lon %.2f", var, ok and string.format("%.2f", d) or "assente", dip, from, geo.lat, geo.lon))
	end
end

-- ------------------------------------------------------------ stazioni della mappa
local stations = {}                    -- canale -> { x, y, z, call = nominativo }
local function load_stations()
	local file = get_terrain_related_data("beacons") or get_terrain_related_data("beaconsFile")
	local f = file and loadfile(file)
	if not f then return end
	local env = { require = function() return { translate = function(s) return s end } end }
	setmetatable(env, { __index = _G })
	-- i file della mappa caricano prima i loro elenchi di costanti
	env.dofile = function(name)
		local g = loadfile(name)
		if g then setfenv(g, env) g() end
	end
	setfenv(f, env)
	f()
	for _i, b in pairs(env.beacons or {}) do
		if b.channel and b.position and (b.type == env.BEACON_TYPE_TACAN or b.type == env.BEACON_TYPE_VORTAC) then
			local list = stations[b.channel] or {}
			list[#list + 1] = { b.position[1], b.position[2], b.position[3], call = b.callsign }
			stations[b.channel] = list
		end
	end
end

-- ------------------------------------------------------------ TACAN
local MAX_NM = 300                     -- [7-10]
local WARM_BEARING, WARM_RANGE = 90, 180                      -- s [7-11, 7-12]
local LOCK = 3                         -- s: il manuale dice "fino a 12" [STIMA]
local HOLD_BEARING, HOLD_RANGE = 5, 10 -- s di memoria: 3..8 e 8..15 nel manuale
local SEARCH = 30 / 360                -- giri/s della lancetta che cerca [STIMA]
local M_NM, M_FT = 1852, 0.3048
local ANTENNA = 40                     -- m sul mare: antenna TACAN in testa d'albero [STIMA]

local warm, pointer, range = 0, 0, 0

local function channel()
	return math.floor(sw.v.TCN_TENS * 12 + 0.5) * 10 + math.floor(sw.v.TCN_UNITS * 10 + 0.5)
end

-- fari di navi e mezzi della missione: posizione calcolata lungo la rotta (mission_beacons.lua)
local movers, movers_t0, said_t = {}, nil, 0
local function load_movers()
	local list, t0 = mission_beacons()
	movers, movers_t0 = list, t0 or get_absolute_model_time()
	if OV10_DEBUG and log then for _i, m in ipairs(list) do log.info(string.format("OV-10 TACAN: faro di missione %s, canale %d %s", tostring(m.name), m.ch, tostring(m.call))) end end
end

-- rilevamento 0..1, distanza e nominativo della stazione piu' vicina ricevibile sul canale
local function receive()
	local list, ch = {}, channel()
	for _i, s in ipairs(stations[ch] or {}) do list[#list + 1] = s end
	for _i, m in ipairs(movers) do
		if m.ch == ch then
			local mx, mz = m.at(get_absolute_model_time() - movers_t0)
			if mx then list[#list + 1] = { mx, ANTENNA, mz, call = m.call } end
		end
	end
	if not list[1] then return nil end
	local x, y, z = sensor_data.getSelfCoordinates()
	local best, bearing, call
	for _i, s in ipairs(list) do
		local dx, dy, dz = s[1] - x, s[2] - y, s[3] - z
		local nm = math.sqrt(dx * dx + dy * dy + dz * dz) / M_NM
		-- orizzonte radio in miglia con quote in piedi: 1.23 (radice h1 + radice h2) [STIMA: regola generale, senza rilievi]
		local horizon = 1.23 * (math.sqrt(math.max(y, 0) / M_FT) + math.sqrt(math.max(s[2], 0) / M_FT))
		if nm <= math.min(MAX_NM, horizon) and (not best or nm < best) then
			best, bearing, call = nm, (math.atan2(dz, dx) / (2 * math.pi)) % 1, s.call
		end
	end
	said_t = said_t + DT
	if OV10_DEBUG and log and said_t >= 5 then
		said_t = 0
		log.info(string.format("OV-10 TACAN: canale %d, rilevamento %s, distanza %s, %s", ch, bearing and string.format("%.2f", bearing * 360) or "-", best and string.format("%.2f NM", best) or "-", tostring(call)))
	end
	return bearing, best, call
end

-- ------------------------------------------------------------ nominativo in Morse: ogni 15 o 30 s, mai in A/A ne' senza aggancio [7-11]
local MORSE = { A = ".-", B = "-...", C = "-.-.", D = "-..", E = ".", F = "..-.", G = "--.", H = "....", I = "..", J = ".---", K = "-.-", L = ".-..",
	M = "--", N = "-.", O = "---", P = ".--.", Q = "--.-", R = ".-.", S = "...", T = "-", U = "..-", V = "...-", W = ".--", X = "-..-", Y = "-.--", Z = "--..",
	["0"] = "-----", ["1"] = ".----", ["2"] = "..---", ["3"] = "...--", ["4"] = "....-", ["5"] = ".....", ["6"] = "-....", ["7"] = "--...",
	["8"] = "---..", ["9"] = "----." }
local ID_EVERY, DOT = 30, 3            -- s; passi di DT per punto, 0.15 s [STIMA]
local keyed, id_call, id_t = {}, nil, 0

-- acceso o spento per ogni passo: punto 1, linea 3, pausa 1, fra le lettere 3
local function morse(name)
	local out = {}
	local function put(n, x) for _i = 1, n * DOT do out[#out + 1] = x end end
	for letter in name:upper():gmatch("%w") do
		for mark in MORSE[letter]:gmatch(".") do put(mark == "-" and 3 or 1, 1) put(1, 0) end
		put(2, 0)
	end
	return out
end

local function ident(call)
	if call ~= id_call then
		id_call, id_t, keyed = call, 0, call and morse(call) or {}
	end
	local step = math.floor(id_t / DT + 0.5) + 1
	p_ident:set(math.min(1, (keyed[step] or 0) * sw.v.TCN_VOL * ics_gain("TCN")))
	id_t = id_t + DT
	if id_t >= ID_EVERY then id_t = 0 end
end

local bearing_kept, p_tcn_pwr = 0, P("SW_TACAN_PWR")       -- la levetta e' di SYSTEMS
local function tacan()
	local func = math.floor(sw.v.TCN_FUNC * 3 + 0.5)          -- 0 OFF, 1 REC, 2 T/R, 3 A/A
	-- 28 V dal MONITOR; c.a. dal monitor, o dalla primaria con TACAN PWR su ALT [7-11]
	local on = func > 0 and bus("MON") and (bus("ACM") or (p_tcn_pwr:get() < 0.5 and bus("ACP")))
	if not on then
		warm = math.max(warm - DT, 0)
		acquired, lost_b, lost_d = 0, 99, 99
		ident(nil)
		return false, false, false
	end
	warm = math.min(warm + DT, WARM_RANGE)
	if broken("TACAN") then                                    -- con l'apparato muoiono anche le memorie
		acquired, lost_b, lost_d = 0, 99, 99
		ident(nil)
		return true, false, false
	end
	local b, r, call
	if func < 3 and warm >= WARM_BEARING then
		b, r, call = receive()
	end
	if b then
		acquired = acquired + DT
		if acquired >= LOCK then
			bearing_kept, lost_b = b, 0
			if r and func == 2 and warm >= WARM_RANGE then range, lost_d = r, 0 end
		end
	else
		acquired, lost_b, lost_d = 0, lost_b + DT, lost_d + DT
	end
	ident(b and acquired >= LOCK and call or nil)
	return true, lost_b < HOLD_BEARING, func == 2 and lost_d < HOLD_RANGE
end

-- ADF AN/ARA-50: rilevamento della stazione UHF sintonizzata, dal muso, sulla lancetta 1 [7-6]. Lo misura la radio di DCS (fm/src/radio.cpp).
-- Un minuto di riscaldamento prima del rilevamento [fig. 7-3]; interruttore UHF-ADF sulla c.a. primaria [FO-2]. Senza segnale la lancetta resta dov'e' [STIMA]
local A_ON, A_OK, A_B, A_SIG = P("ADF_ON"), P("ADF_OK"), P("ADF_B"), P("ADF_SIG")
local ADF_WARM, ADF_TAU = 60, 0.5                         -- s; inseguimento del servo [STIMA]
local adf_warm, adf_at, said_a = 0, 0, 0
local function adf(wanted)
	adf_warm = bus("ACP") and sw.v.UHF_FUNC > 0.1 and adf_warm + DT or 0
	A_ON:set(wanted and 1 or 0)
	if not wanted or A_OK:get() < 0.5 then return end
	said_a = said_a + DT
	if OV10_DEBUG and log and said_a >= 2 then
		said_a = 0
		log.info(string.format("OV-10 ADF: rilevamento %.4f, segnale %s, lancetta %.1f, prua %.1f", A_B:get(), tostring(A_SIG:get()), adf_at * 360, p_hdg:get() * 360))
	end
	if A_SIG:get() < 0.5 or adf_warm < ADF_WARM or not bus("ACP") or broken("UHF") then return end
	local gap = (A_B:get() / (2 * math.pi) - adf_at + 0.5) % 1 - 0.5
	adf_at = (adf_at + gap * math.min(1, DT / ADF_TAU)) % 1
	p_b1:set(adf_at)
end

function post_initialize()
	if UHF_REAL then uhf_start() end
	fm_hf_start()
	dev:listen_command(Keys.IcsXmitNext)
	dev:listen_command(Keys.IcsXmitPrev)
	for _i, k in ipairs({ "MicXmitOn", "MicXmitOff", "MicIcsOn", "MicIcsOff", "MicMenu" }) do dev:listen_command(Keys[k]) end
	sw.birth()
	iff_start(dev, sw)
	if not sw.cold then warm, adf_warm = WARM_RANGE, ADF_WARM end                 -- aereo gia' in moto: apparati caldi
	show_baro()
	p_b1:set(0)
	local ok, err = pcall(load_stations)
	if not ok and log then log.info("OV-10 TACAN: " .. tostring(err)) end
	ok, err = pcall(load_movers)
	if not ok and log then log.info("OV-10 TACAN, fari di missione: " .. tostring(err)) end
end

function SetCommand(command, value)
	if command == Keys.IcsXmitNext then sw.key("ICS_XMIT", math.min(sw.v.ICS_XMIT + 0.25, 1))        -- la manopola ha i fermi: non ricomincia da capo
	elseif command == Keys.IcsXmitPrev then sw.key("ICS_XMIT", math.max(sw.v.ICS_XMIT - 0.25, 0))
	elseif not ics_key(command) and not iff_key(command) then sw.command(command, value) end
end

function update()
	adf(UHF_REAL and uhf_update())
	local tone, homing = fm_hf_update()
	ics_update()                          -- dopo le radio: aggancia quella scelta, se e' accesa
	p_tone:set(math.min(1, tone))
	p_msl:set(math.min(1, ics_gain("MSL")))
	iff_update()
	sw.tick(DT)
	mag_t = mag_t - DT
	if mag_t <= 0 then mag_t = MAG_EVERY pcall(magnetic) end
	show_baro()                           -- a ogni passo: scritta solo in post_initialize, in DCS la finestrella restava a 0000 (27/12)
	local on, bearing_ok, range_ok = tacan()
	-- servo della BDHI sulla c.a. primaria [FO-2]; senza corrente la lancetta resta dov'e'
	if on and bus("ACP") and not homing then
		if bearing_ok then
			pointer = (bearing_kept - (p_mag_ok:get() > 0.5 and p_var:get() or 0) / 360 - p_hdg:get()) % 1       -- il rilevamento magnetico si legge sulla rosa, anche se la rosa sbaglia
		else
			pointer = (pointer + SEARCH * DT) % 1
		end
		p_b2:set(pointer)
	end
	p_flag:set(range_ok and bus("ACP") and 1 or 0)
	if range_ok then drums(D.DME, math.min(range, 999)) end

	local ch = channel()
	D.TCN[1]:set(math.floor(ch / 100) / 10)
	D.TCN[2]:set(math.floor(ch / 10) % 10 / 10)
	D.TCN[3]:set(ch % 10 / 10)

	local tens, khz = 22 + math.floor(sw.v.UHF_MHZ10 * 17 + 0.5), math.floor(sw.v.UHF_KHZ * 19 + 0.5) * 5
	D.UHF[1]:set(math.floor(tens / 10) / 10)
	D.UHF[2]:set(tens % 10 / 10)
	D.UHF[3]:set(sw.v.UHF_MHZ1)
	D.UHF[4]:set(math.floor(khz / 10) / 10)
	D.UHF[5]:set(khz % 10 / 10)
	p_ch:set(sw.v.UHF_PRESET)

	local t = get_absolute_model_time()
	p_clk_h:set(t % 43200 / 43200)
	p_clk_m:set(t % 3600 / 3600)
end

need_to_be_closed = false
