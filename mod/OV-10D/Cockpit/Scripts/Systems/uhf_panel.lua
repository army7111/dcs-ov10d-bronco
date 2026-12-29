-- OV-10D Bronco (open source): dalle manopole del pannello UHF AN/ARC-51 alla radio di DCS. NATOPS NAVAIR 01-OV10D-1, 7-5 e 7-6.
-- Lo carica navcom.lua, solo con UHF_REAL = true in controls.lua: il dispositivo della radio (Systems/uhf_radio.lua) non esegue update().
-- Qui si legge OV10_SW_UHF_* e si sintonizza la radio; corrente, volume e interfono passano da Systems/ics_panel.lua.
-- PROVATO IN DCS il 28/12/2026: la torre risponde sulla sua frequenza (scenario v_radio_volo).
--
-- LIMITI
--   * ADF: il rilevamento lo misura la radio di DCS (fm/src/radio.cpp) e muove la lancetta 1 della BDHI (navcom.lua, adf()). Provato in DCS il 29/12/2026 (z_adf).
--   * T/R+G manda BOTH (0.2) alla radio di DCS: che si senta davvero la guardia su 243.00 e' DA PROVARE. GD XMIT invece sintonizza 243.00.
--   * I 3 minuti di riscaldamento prima di trasmettere [7-6] non si impongono.
--   * Con le comunicazioni facilitate e' DCS a sintonizzare: le cifre restano dove sono, la prima manopola toccata riprende il comando.
local MHZ = 1e6
local F_MIN, F_MAX, F_STEP, F_GUARD = 225.00 * MHZ, 399.95 * MHZ, 0.05 * MHZ, 243.00 * MHZ      -- [7-5]
local radio = radio_link({ code = "UHF", label = "UHF", place = "UHF", id = devices.UHF_RADIO, modulation = 0, format = "%.2f" })

local function S(n) return SW("UHF_" .. n) end
local p = { MHZ10 = S("MHZ10"), MHZ1 = S("MHZ1"), KHZ = S("KHZ"), PRESET = S("PRESET"), MODE = S("MODE"), FUNC = S("FUNC"), VOL = S("VOL"), SQ = S("SQ") }

-- ------------------------------------------------------------ canali: quelli della missione, se no gli stessi di OV-10D.lua (panelRadio)
local presets = {}
for i = 1, 20 do presets[i] = (250 + i) * MHZ end
local function load_presets()
	local ok, data = pcall(function() return get_aircraft_mission_data("Radio")[1].channels end)
	if not ok or type(data) ~= "table" then log.info("OV-10 UHF: canali di missione assenti, uso quelli del modulo") return end
	for i = 1, 20 do
		-- l'apparato si ferma ogni 50 kHz [7-5]
		if type(data[i]) == "number" then presets[i] = math.floor(data[i] * MHZ / F_STEP + 0.5) * F_STEP end
	end
end

-- ------------------------------------------------------------ dalle manopole alla frequenza
local function wanted()
	local mode = notch(p.MODE, 2)                  -- 0 PRESET CHAN, 1 MAN, 2 GD XMIT
	if mode == 2 then return F_GUARD end
	if mode == 0 then return presets[notch(p.PRESET, 19) + 1] end
	return (22 + notch(p.MHZ10, 17)) * 10 * MHZ + notch(p.MHZ1, 10) * MHZ + notch(p.KHZ, 19) * F_STEP
end

function uhf_start()
	radio.start()
	load_presets()
end

function uhf_update()
	local func = notch(p.FUNC, 3)                  -- 0 OFF, 1 T/R, 2 T/R+G, 3 ADF
	local hz = wanted()
	local tuned = hz >= F_MIN and hz <= F_MAX      -- da 220.00 a 224.95 le cifre ci sono, la radio no [7-5]
	local on = func > 0 and bus("SEC") and tuned and not broken("UHF")      -- barra SECONDARIA in c.c. [7-5, FO-2]; guasto = muta, le cifre restano
	if on then radio.mode(func / 10) end
	if tuned then radio.tune(hz) end
	radio.update(on, hz, p.VOL:get() * ics_gain("UHF"), p.SQ:get() < 0.5)      -- SQ DISABLE su ON toglie il silenziamento [7-6]
	return on and func == 3
end
