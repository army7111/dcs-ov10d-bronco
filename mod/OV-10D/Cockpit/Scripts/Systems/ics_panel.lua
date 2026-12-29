-- OV-10D Bronco (open source): pannello ICS C-6533 del pilota, NATOPS NAVAIR 01-OV10D-1, 7-2..7-4 e figura 7-4. Lo carica navcom.lua, prima di uhf_panel.lua e fm_hf_panel.lua.
-- Decide su quale radio si trasmette (ICS_XMIT) e quanto si sente ogni apparato; radio_link() lega le manopole di un apparato alla sua radio di DCS.
-- Alla UHF corrente e volume li passa il modello di volo (fm/src/radio.cpp), perche' DCS non li fa dare da Lua; FM e HF li prendono da qui, tranne il silenziamento, che DCS accetta solo dopo una chiamata che da Lua manca. La scelta la fa per tutte il modello di volo.
-- Ogni metodo si cerca prima di chiamarlo e dcs.log dice com'e' andata.
--
-- LIMITI
--   * INT, HM, HOT MIKE e CALL parlano con l'altro posto, che non e' giocabile: si muovono e basta.
--   * Microfono sulla manetta (XMIT / ICS): solo da tasto, la levetta nel modello non si muove. La voce di DCS la manda fm/src/radio.cpp, quella di SRS la prende SRS/autoload.lua.
--   * Con le comunicazioni facilitate e' DCS a scegliere e sintonizzare la radio: la prima manopola toccata riprende il comando.
dofile(LockOn_Options.script_path .. "devices.lua")

function SW(id) return get_param_handle("OV10_SW_" .. id) end
function notch(handle, steps) return math.floor(handle:get() * steps + 0.5) end      -- posizione di un selettore, da 0

-- ------------------------------------------------------------ chi si sente
local XMIT = { "INT", "UHF", "VHF1", "HF", "VHF2" }                                    -- ordine della figura 7-4
local KNOBS = { UHF = { "ICS_UHF", "ICS_UHF_V" }, VHF1 = { "ICS_VHF1", "ICS_VHF1_V" }, HF = { "ICS_HF", "ICS_HF_V" }, VHF2 = { "ICS_VHF2", "ICS_VHF2_V" },
	TCN = { "ICS_TCN", "ICS_TCN_V" }, MSL = { "ICS_MSL", "ICS_MSL_V" } }
local BORN = 0.8 * 0.8                                                                 -- pomello x volume generale alla nascita: li' il guadagno vale 1 [STIMA]
local xmit, master = SW("ICS_XMIT"), SW("ICS_VOL")
for _n, k in pairs(KNOBS) do k[1], k[2] = SW(k[1]), SW(k[2]) end

local function chosen() return XMIT[notch(xmit, 4) + 1] end

-- 0 = non si sente. Il pomello tirato fa ascoltare; l'apparato scelto per trasmettere si sente comunque [7-4]. L'interfono vive sulla barra PRINCIPALE [7-2]
function ics_gain(name)
	local k = KNOBS[name]
	if not bus("MAIN") or (name ~= chosen() and k[1]:get() < 0.5) then return 0 end
	return k[2]:get() * master:get() / BORN
end

-- ------------------------------------------------------------ chiamate prudenti
local told = {}
local function say(label, text) log.info("OV-10 " .. label .. ": " .. text) end
local function once(label, text)
	if not told[label .. text] then told[label .. text] = true say(label, text) end
end
local function call(label, who, object, name, ...)
	local found, f = pcall(function() return object[name] end)
	if not found or type(f) ~= "function" then once(label, who .. ": manca " .. name) return nil end
	local ok, result = pcall(f, object, ...)
	if not ok then once(label, who .. ": " .. name .. " fallito, " .. tostring(result)) return nil end
	return result
end

-- ------------------------------------------------------------ una radio di DCS. q: code = parametri OV10_<code>_*, label = nome in dcs.log, place = posto su ICS_XMIT,
-- id = numero del dispositivo, modulation = 0 AM, 1 FM, format = come si scrive la frequenza, band = { min, max, passo } in Hz solo per le radio generiche (avDefaultLuaRadio)
local radios = {}
local ELECTRIC = get_param_handle("OV10_UHF_ELEC")                                     -- numero dell'impianto elettrico, uno per tutte
function radio_link(q)
	local r = { id = q.id, label = q.label, on = false }
	local function out(n) return get_param_handle("OV10_" .. q.code .. "_" .. n) end
	local POWER, DEVICE, VOLUME, SQUELCH = out("ON"), out("DEV"), out("VOL"), out("SQ")
	local dev, sent = nil, {}                                                          -- il dispositivo si prende alla partenza, quando ci sono tutti
	-- si manda un valore solo quando cambia: fra un cambio e l'altro la radio puo' sintonizzarla DCS
	local function send(key, value, f)
		if sent[key] == value then return end
		sent[key] = value
		f(value)
	end
	local function radio(name, ...) return call(q.label, "radio", dev, name, ...) end

	function r.start()
		local found, d = pcall(GetDevice, q.id)
		if not found or not d then say(q.label, "dispositivo assente") return end
		dev = d
		POWER:set(0) ELECTRIC:set(devices.ELECTRIC_SYSTEM) DEVICE:set(q.id)
		if q.band then radio("push_frequency_range", q.band[1], q.band[2], q.band[3]) end      -- prima della sintonia: fuori banda DCS non ascolta
		radio("set_modulation", q.modulation)
	end
	function r.tune(hz)
		if dev then send("hz", hz, function(x) radio("set_frequency", x) end) end
	end
	-- posizione della funzione, solo AN/ARC-164 di DCS: comando 3008, 0.1 MAIN, 0.2 BOTH (guardia), 0.3 ADF [clickabledata.lua dell'F-5E]. Poi si rida' la frequenza
	function r.mode(v)
		if dev then send("mode", v, function(x) radio("SetCommand", 3008, x) sent.hz = nil end) end
	end
	-- on = accesa e alimentata, hz = frequenza delle cifre, volume e silenziamento (vero = inserito)
	function r.update(on, hz, volume, squelch)
		if not dev then return end
		volume = math.min(1, volume)
		VOLUME:set(volume)
		SQUELCH:set(squelch and 1 or 0)
		if q.band then
			send("volume", volume, function(x) radio("set_volume", x) end)
			send("power", on, function(x) radio("set_on_off", x) end)
		end
		r.on = on
		send("on", on, function(x) POWER:set(x and 1 or 0) end)                        -- per la UHF e' la corrente, per le altre dice a fm/src/radio.cpp se si puo' scegliere
		send("log", string.format("%s " .. q.format .. " MHz", on and "accesa" or "spenta", hz / 1e6), function(x) say(q.label, x .. ", is_on = " .. tostring(radio("is_on"))) end)
	end
	radios[q.place] = r
	return r
end

-- ------------------------------------------------------------ la radio scelta si aggancia all'interfono di DCS: quando si accende e quando si gira ICS_XMIT
local SELECT = get_param_handle("OV10_RADIO_SEL")                                      -- numero del dispositivo per radio.cpp, 0 = nessuna trasmette
local hooked

-- ------------------------------------------------------------ microfono sulla manetta n. 2 [7-4]: XMIT = radio scelta con ICS_XMIT, ICS = interfono. Vive sulla barra PRINCIPALE, come il resto [7-2]
local MENU = 179                                                                       -- iCommandToggleCommandMenu: riserva, in volo con le comunicazioni realistiche non apre niente
local MENU_KEY, MENU_OK = get_param_handle("OV10_MENU"), get_param_handle("OV10_MENU_OK")   -- il menu lo apre radio.cpp premendo il microfono dell'interfono; MENU_OK = 1 se puo'
local menu_until
get_param_handle("OV10_ICS_DEV"):set(devices.INTERCOM or 0)
MENU_KEY:set(0)
local MIC, VOICE = get_param_handle("OV10_MIC"), get_param_handle("OV10_VOICE")        -- 0 lasciato, 1 XMIT, 2 ICS; risposta di radio.cpp: numero della radio che parla, -1 = DCS non l'accetta
local held, spoke = 0, 0
function ics_mic() return MIC:get() end
function ics_key(command)
	if command == Keys.MicXmitOn then held = 1
	elseif command == Keys.MicIcsOn then held = 2
	elseif command == Keys.MicXmitOff then if held == 1 then held = 0 end
	elseif command == Keys.MicIcsOff then if held == 2 then held = 0 end
	elseif command == Keys.MicMenu then
		if MENU_OK:get() == 1 then MENU_KEY:set(1) menu_until = get_absolute_model_time() + 0.3 else dispatch_action(nil, MENU) end
	else return false end
	return true
end

function ics_update()
	if menu_until and get_absolute_model_time() >= menu_until then MENU_KEY:set(0) menu_until = nil end
	MIC:set(bus("MAIN") and held or 0)
	local v = VOICE:get()
	if v ~= spoke then
		spoke = v
		if v ~= 0 then once("ICS", v > 0 and "voce di DCS sulla radio " .. v or "voce di DCS: radio non registrata") end
	end
	local r = radios[chosen()]
	SELECT:set(r and r.id or 0)
	local now = r and r.on and r or nil
	if now == hooked then return end
	hooked = now
	if not now then say("ICS", "nessuna radio in trasmissione") return end
	local found, intercom = pcall(GetDevice, devices.INTERCOM)
	if not found or not intercom then once(now.label, "interfono assente") return end
	call(now.label, "interfono", intercom, "set_communicator", now.id)
	call(now.label, "interfono", intercom, "make_setup_for_communicator", now.id)
	say(now.label, "agganciata all'interfono, disponibile: " .. tostring(call(now.label, "interfono", intercom, "is_communicator_available", now.id)))
end
