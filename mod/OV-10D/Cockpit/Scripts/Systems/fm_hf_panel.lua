-- OV-10D Bronco (open source): radio VHF-FM n. 1 AN/ARC-54 (due testate) e n. 2 AN/ARC-131, HF AN/ARC-120. NATOPS NAVAIR 01-OV10D-1, 7-6..7-9.
-- Lo carica navcom.lua. Muove sempre cifre e spie TAKE CMD; le radio di DCS le comanda solo con FMHF_REAL = true in controls.lua. DA PROVARE in DCS.
--
-- LIMITI
--   * RETRAN vale come T/R: DCS non ripete una radio sull'altra. HOME sul n. 2 toglie il rilevamento TACAN [7-8], ma la guida verso la stazione sulla lancetta 2
--     non c'e': DCS non dice da dove arriva il segnale. La lancetta resta ferma.
--   * Nei 5 s fuori frequenza la radio di DCS si spegne: ne' ascolto ne' trasmissione, solo il tono.
--   * n. 2 oltre 75.95: fuori banda, la radio tace e non trasmette [STIMA: il manuale non dice che cosa fa l'apparato].
--   * HF: DCS ha solo AM e FM, quindi USB e LSB suonano e trasmettono in AM. DATA e CW, non usati [7-9], sono muti.
--   * HF: ne' volume ne' silenziamento sul pannello. RF SENS fa da volume [STIMA] e il fruscio resta. Niente tono di 1000 Hz mentre l'antenna si accorda.
--   * I 3 minuti (FM) e 5 minuti (HF) di riscaldamento prima di trasmettere non si impongono, come per la UHF.
local DT = 0.05                -- passo di navcom.lua
local OFF_FREQ = 5             -- s fuori frequenza dopo un cambio, col tono in cuffia [7-7]
local FM_MAX = 75950           -- kHz [7-6]

local function drums(name, n)
	local list = {}
	for i = 1, n do list[i] = get_param_handle("OV10_" .. name .. "_D" .. i) end
	return list
end
local function digits(list, khz)                   -- la prima cifra sono le decine di MHz; valore = cifra / 10
	for i, d in ipairs(list) do d:set(math.floor(khz / 10 ^ (5 - i)) % 10 / 10) end
end

-- testate del n. 1: davanti e dietro, uguali
local function head(name)
	local function S(n) return SW(name .. "_" .. n) end
	return { mhz = S("MHZ"), khz = S("KHZ"), mode = S("MODE"), sq = S("SQ"), vol = S("VOL"), drums = drums(name, 4) }
end
local front, rear = head("FM1"), head("RFM1")
local cmd, r_cmd = SW("FM_CMD"), SW("RFM_CMD")
local lamp, r_lamp = get_param_handle("OV10_L_FM_CMD"), get_param_handle("OV10_L_RFM_CMD")
local dim, test, r_test = get_param_handle("OV10_LT_DIM"), SW("LTS_TEST"), SW("R_LTS_TEST")
local fm2 = { mhz10 = SW("FM2_MHZ10"), mhz1 = SW("FM2_MHZ1"), khz100 = SW("FM2_KHZ100"), khz50 = SW("FM2_KHZ50"), mode = SW("FM2_MODE"), sq = SW("FM2_SQ"), vol = SW("FM2_VOL"),
	drums = drums("FM2", 4) }
local hf = { mhz = SW("HF_MHZ"), k100 = SW("HF_K100"), k10 = SW("HF_K10"), k1 = SW("HF_K1"), mode = SW("HF_MODE"), sens = SW("HF_SENS"), drums = drums("HF", 5) }

local FM_BAND, HF_BAND = { 30.00e6, FM_MAX * 1000, 0.05e6 }, { 2.000e6, 29.999e6, 0.001e6 }            -- [7-6, 7-9], come GUI.range in fm_radio.lua e hf_radio.lua
local function link(code, label, place, id, modulation, format, band)
	return FMHF_REAL and radio_link({ code = code, label = label, place = place, id = id, modulation = modulation, format = format, band = band }) or nil
end
fm2.radio = link("FM2", "FM 2", "VHF2", devices.FM2_RADIO, FM_MODULATION, "%.2f", FM_BAND)
hf.radio = link("HF", "HF", "HF", devices.HF_RADIO, 0, "%.3f", HF_BAND)
local fm1 = { radio = link("FM1", "FM 1", "VHF1", devices.FM1_RADIO, FM_MODULATION, "%.2f", FM_BAND) }

-- una FM: dopo un cambio aspetta OFF_FREQ, solo a radio accesa, e poi sintonizza. Restituisce il volume del tono
local function run_fm(set, on, khz, volume, squelch)
	if not set.radio then return 0 end
	if khz ~= set.want then
		if set.want == nil then set.radio.tune(khz * 1000) set.wait = 0 else set.wait = OFF_FREQ end      -- alla nascita e' gia' in frequenza
		set.want = khz
	end
	if on and set.wait > 0 then
		set.wait = set.wait - DT
		if set.wait < 1e-6 then set.wait = 0 set.radio.tune(khz * 1000) end
	end
	local off = on and set.wait > 0
	set.radio.update(on and not off, khz * 1000, off and 0 or volume, squelch)
	return off and volume or 0
end

function fm_hf_start()
	for _i, set in ipairs({ fm1, fm2, hf }) do if set.radio then set.radio.start() end end
end

-- restituisce il volume del tono fuori frequenza e se il n. 2 e' in HOME
function fm_hf_update()
	local power = bus("SEC")                       -- barra SECONDARIA in c.c. [7-6]
	local khz1 = {}
	for _i, h in ipairs({ front, rear }) do
		khz1[h] = 30000 + notch(h.mhz, 45) * 1000 + notch(h.khz, 19) * 50
		digits(h.drums, khz1[h])
	end
	-- chi sposta il proprio TAKE CMD prende sempre il comando [7-7]. Prova luci e attenuatore come le spie del sensore (flir.lua)
	local pilot = (cmd:get() > 0.5) == (r_cmd:get() > 0.5)
	local all = bus("PRI") and (test:get() > 0.5 or r_test:get() > 0.5)
	local bright = fm_alive() and dim:get() or 1
	lamp:set((power and pilot or all) and bright or 0)
	r_lamp:set((power and not pilot or all) and bright or 0)
	local h = pilot and front or rear
	local on1 = power and notch(h.mode, 3) > 0 and not broken("FM1")      -- OFF, PTT, RETRAN, HOME
	local tone1 = run_fm(fm1, on1, khz1[h], h.vol:get() * ics_gain("VHF1"), h.sq:get() < 0.5)

	local khz2 = (3 + notch(fm2.mhz10, 4)) * 10000 + notch(fm2.mhz1, 10) * 1000 + notch(fm2.khz100, 10) * 100 + notch(fm2.khz50, 1) * 50
	digits(fm2.drums, khz2)
	local mode2 = notch(fm2.mode, 3)               -- OFF, T/R, RETRAN, HOME
	local on2 = power and mode2 > 0 and not broken("FM2")
	local tone2 = 0
	if khz2 <= FM_MAX then
		tone2 = run_fm(fm2, on2, khz2, fm2.vol:get() * ics_gain("VHF2"), fm2.sq:get() < 0.5)
	elseif fm2.radio then
		fm2.radio.update(false, khz2 * 1000, 0, true)
	end

	local khz = (2 + notch(hf.mhz, 27)) * 1000 + notch(hf.k100, 10) * 100 + notch(hf.k10, 10) * 10 + notch(hf.k1, 10)
	digits(hf.drums, khz)
	if hf.radio then
		local mode = notch(hf.mode, 5)             -- OFF, USB, LSB, AM, DATA, CW
		hf.radio.tune(khz * 1000)
		-- c.c. dalla MONITOR (fusibile HF SSB PWR), c.a. dalla MONITOR n. 1 (HF-COMM e HF-COMM COUPLER), cioe' dall'invertitore n. 2 [FO-2 e pannelli dei fusibili]
		hf.radio.update(mode >= 1 and mode <= 3 and bus("MON") and bus("ACM") and not broken("HF"), khz * 1000, hf.sens:get() * ics_gain("HF"), false)
	end
	return math.max(tone1, tone2), on2 and mode2 == 3
end
