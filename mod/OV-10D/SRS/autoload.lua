-- OV-10D Bronco: radio, interfono e IFF per DCS-SimpleRadio Standalone (SRS). Lo carica SRS da solo, a ogni missione, con il meccanismo per le mod
-- (Mods/aircraft/<cartella>/SRS/autoload.lua): niente da copiare. Argomenti e dispositivi: reference/dcs/07_contratto.md, "Aggiunte RADIO" e "Aggiunte IFF".
-- FONTE: NATOPS NAVAIR 01-OV10D-1, 7-2..7-9, 7-12..7-16 e FO-2. Provato senza DCS con SRS 2.5.0.1 e, per la 2.4, con un SRS finto: tools/check_srs.py.
--
-- LIMITI
--   * HF: SRS ha solo AM, FM, interfono, HAVEQUICK, SATCOM, MIDS e SINCGARS, niente banda laterale. USB e LSB viaggiano in AM: due apparati in modi diversi si sentono lo stesso.
--   * RETRAN: ripete il programma di SRS di chi vola, non DCS. Serve un server con "Retransmit Node Limit" ad almeno 1: a 0 butta via i pacchetti ripetuti.
--   * HOT MIKE col selettore su INT: SRS lo ignora, si parla col tasto.
--   * Microfono sulla manetta [7-4]: OV10_MIC, dai tasti "Throttle MIC switch". SRS lo segue se il suo profilo permette il PTT di DCS; il tasto di SRS vale sempre.
local UNIT = "OV-10D-Open"
local MHZ, OFF = 1e6, 1                            -- 1 Hz = radio spenta, per SRS
local AM, FM, INTERCOM, NONE = 0, 1, 2, 3          -- modulazioni di SRS
local GUARD = 243.0 * MHZ                          -- [7-5]
local RETRAN_GAP = 5 * MHZ                         -- [7-8]
local NORMAL = 0.8                                 -- posizione di nascita dei volumi dell'interfono: li' il volume e' quello dell'apparato [contratto]

-- ------------------------------------------------------------ letture prudenti: qui niente puo' dare errore, nemmeno ad aereo non pronto
-- Dalla 2.5 SRS gira fuori da Export.lua: i dispositivi stanno nella tabella Export e i parametri si chiedono a SR.getParam; con la 2.4 valgono le funzioni di sempre
local srs_param
local function device(n) return (Export and Export.GetDevice or GetDevice)(n) end
local function arg(n)
	local ok, v = pcall(function() return device(0):get_argument_value(n) end)
	v = ok and tonumber(v) or 0
	return v > -10 and v < 10 and v or 0           -- scarta anche i "non numeri"
end
local function at(n, steps) return math.floor(arg(n) * steps + 0.5) end
local function unit(v) return math.max(0, math.min(1, v)) end

local function param(name)
	local ok, v = pcall(function() if srs_param then return srs_param(name) end return get_param_handle(name):get() end)
	return ok and tonumber(v) or 0
end
-- come bus() in Systems/switches.lua: senza il modello di volo tutto e' alimentato
local function powered(bus) return param("OV10_FM_SYS") < 0.5 or param("OV10_BUS_" .. bus) > 0.5 end

-- La verita' e' il dispositivo (dopo un cambio la FM resta fuori frequenza circa 5 s [7-7]); se manca si leggono le manopole.
local function tuned(id, knobs)
	local found, on, hz = pcall(function()
		local d = device(id)
		local on = d:is_on()
		return on, on and d:get_frequency()
	end)
	if not found or on == nil then return knobs() or OFF end
	hz = on and tonumber(hz) or 0
	if not (hz > MHZ and hz < 1000 * MHZ) then return OFF end
	return math.floor(hz / 1000 + 0.5) * 1000      -- la HF va a passi di 1 kHz [7-8]
end

-- ------------------------------------------------------------ frequenza dalle manopole
local function uhf_knobs()
	local mode, hz = at(321, 2), GUARD             -- 0 PRESET CHAN, 1 MAN, 2 GD XMIT
	if at(322, 3) == 0 or not powered("SEC") then return end
	if mode == 0 then hz = (250 + at(319, 19) + 1) * MHZ       -- canali del modulo (OV-10D.lua): da qui quelli della missione non si leggono
	elseif mode == 1 then hz = ((22 + at(316, 17)) * 10 + at(317, 10) + at(318, 19) * 0.05) * MHZ end
	return hz >= 225 * MHZ and hz or nil           -- da 220.00 a 224.95 non si usa [7-5]
end
local function fm1_knobs(head)
	if at(head + 2, 3) == 0 or not powered("SEC") then return end
	return (30 + at(head, 45) + at(head + 1, 19) * 0.05) * MHZ
end
local function fm2_knobs()
	if at(518, 3) == 0 or not powered("SEC") then return end
	return (30 + at(514, 4) * 10 + at(515, 10) + at(516, 10) * 0.1 + at(517, 1) * 0.05) * MHZ
end
local function hf_knobs()
	local mode = at(537, 5)                        -- OFF, USB, LSB, AM, DATA, CW: gli ultimi due non usati [7-9]
	if mode < 1 or mode > 3 or not (powered("MON") and powered("ACM")) then return end     -- [FO-2]
	return (2 + at(533, 27)) * MHZ + at(534, 10) * 1e5 + at(535, 10) * 1e4 + at(536, 10) * 1e3
end

-- ------------------------------------------------------------ interfono AN/AIC-18
-- Posto di ogni apparato nella fila 545-552 (pomello) e 553-560 (volume).
local INT, UHF, VHF1, HF, HM, VHF2 = 0, 1, 2, 3, 4, 5
local SELECT = { [0] = INT, UHF, VHF1, HF, VHF2 }              -- ICS_XMIT, foto 7-4
local SRS_RADIO = { [0] = 0, 1, 2, 4, 3 }                      -- lo stesso, come numero di radio di SRS

local function ambient(SR)
	local door = math.max(arg(38), arg(87), arg(426), arg(427))
	local running = SR.getAmbientVolumeEngine() > 10
	-- A-29: l'unico turboelica militare leggero fra i rumori di SRS. Livelli STIMA, sulla misura di quelli degli altri aerei
	return { vol = running and (door > 0.2 and 0.35 or 0.2) or 0, abType = "a29" }
end

local function fill(data, SR)
	local models = SR.RadioModels or {}
	local xmit, live = at(544, 4), powered("MAIN")             -- l'interfono vive sulla barra principale [7-2, FO-2]
	local selected = SELECT[xmit]

	-- La scelta con ICS_XMIT vale anche a pomello premuto [7-4]
	local function heard(i, set)
		if not live or (selected ~= i and arg(545 + i) < 0.5) then return 0 end
		return unit(set * (arg(553 + i) / NORMAL) * (arg(562) / NORMAL))
	end
	local function radio(i, fields)
		local r = data.radios[i] or {}
		data.radios[i] = r
		r.secFreq, r.channel, r.freqMode, r.volMode, r.rtMode, r.retransmit = 0, -1, 0, 0, 2, false
		for k, v in pairs(fields) do r[k] = v end
	end

	data.control = 1                                           -- comandano le manopole: SRS segue "selected" a ogni invio
	local mic = live and param("OV10_MIC") or 0                 -- 1 XMIT: la radio scelta; 2 ICS: l'interfono, qualunque sia la scelta [7-4]
	data.ptt = mic > 0.5
	data.selected = live and (mic > 1.5 and 0 or SRS_RADIO[xmit]) or -1
	data.intercomHotMic = live and arg(561) > 0.5              -- HOT MIKE (TALK)
	data.capabilities = { dcsPtt = true, dcsIFF = false, dcsRadioSwitch = true, intercomHotMic = true,
		desc = "ICS transmit knob selects the radio, throttle MIC switch or SRS PTT keys it. HF USB/LSB are sent as AM. RETRAN needs a server Retransmit Node Limit of 1 or more" }

	-- INT e' l'ascolto normale, HM quello del microfono sempre aperto: in SRS l'interfono e' uno solo, vale il piu' forte
	radio(1, { name = "AN/AIC-18 ICS", freq = 100, modulation = live and INTERCOM or NONE, volume = math.max(heard(INT, 1), heard(HM, 1)), model = models.Intercom })

	local hz = tuned(9, uhf_knobs)
	radio(2, { name = "AN/ARC-51 UHF", freq = hz, modulation = AM, volume = heard(UHF, arg(323)), freqMin = 225 * MHZ, freqMax = 399.95 * MHZ, model = models.AN_ARC51,
		secFreq = hz > OFF and at(322, 3) == 2 and GUARD or 0,     -- solo T/R+G: con ADF il manuale non da' la guardia [7-6]. A radio spenta zero, se no SRS la riceve lo stesso
		channel = hz > OFF and at(321, 2) == 0 and at(319, 19) + 1 or -1 })

	-- Il n. 1 lo comanda il pilota se i due TAKE CMD sono uguali, se no l'osservatore [7-7]
	local head = at(510, 1) == at(511, 1) and 500 or 505
	local one, two = tuned(10, function() return fm1_knobs(head) end), tuned(11, fm2_knobs)
	local retran = at(head + 2, 3) == 2 and at(518, 3) == 2 and one > OFF and two > OFF and math.abs(one - two) >= RETRAN_GAP
	-- rtMode 0: comanda l'abitacolo, il pulsante di SRS si vede ma non si tocca. AN/ARC-54 non ha un suono suo in SRS: vale quello comune
	radio(3, { name = "AN/ARC-54 FM 1", freq = one, modulation = FM, volume = heard(VHF1, arg(head + 4)), freqMin = 30 * MHZ, freqMax = 75.95 * MHZ, rtMode = 0, retransmit = retran, model = models.AN_ARC54 })
	radio(4, { name = "AN/ARC-131 FM 2", freq = two, modulation = FM, volume = heard(VHF2, arg(520)), freqMin = 30 * MHZ, freqMax = 75.95 * MHZ, rtMode = 0, retransmit = retran, model = models.AN_ARC131 })

	-- RF SENS fa da volume: la HF non ne ha uno suo [7-9]
	radio(5, { name = "AN/ARC-120 HF", freq = tuned(12, hf_knobs), modulation = AM, volume = heard(HF, arg(538)), freqMin = 2 * MHZ, freqMax = 29.999 * MHZ })

	-- IFF AN/APX-64(V): lo calcola Systems/iff_panel.lua. Valori di SRS: status 0 spento, 1 normale, 2 IDENT; modi -1 = spento; control 0 = comanda l'abitacolo; mic = la radio il cui tasto da' IDENT, -1 nessuna.
	-- mic e' contato da 0 come "selected": SRS da' IDENT quando trasmette sulla radio di quel numero, se e' maggiore di 0 (letto nel programma di SRS 2.4.1.0; A10C, UH1H e C101EB fanno uguale).
	-- Senza il pannello (mod vecchia, abitacolo non pronto) restano i valori di SRS, con la sua finestra che si puo' usare
	if param("OV10_IFF_ON") > 0.5 then
		data.iff = { status = param("OV10_IFF_STATUS"), mode1 = param("OV10_IFF_M1"), mode2 = param("OV10_IFF_M2"), mode3 = param("OV10_IFF_M3"), mode4 = param("OV10_IFF_M4") > 0.5,
			control = 0, expansion = false, mic = param("OV10_IFF_MIC") }
		data.capabilities.dcsIFF = true
	end

	data.ambient = ambient(SR)
end

local told = false
local function export(data, SR)
	local ok, why = pcall(fill, data, SR)
	if not ok and not told then
		told = true                                -- una volta sola: SRS chiama cinque volte al secondo
		pcall(SR.error, "OV-10: " .. tostring(why))
	end
	return data
end

return { register = function(SR) srs_param = SR.getParam SR.exporters[UNIT] = export end }
