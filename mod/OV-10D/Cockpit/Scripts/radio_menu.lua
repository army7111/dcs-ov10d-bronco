-- OV-10D Bronco (open source): quale radio vede il menu delle comunicazioni di DCS (tasto \). Non gira nell'abitacolo ma nel menu: lo carica l'ultimo blocco di comm.lua.
-- Con le comunicazioni facilitate il menu (Scripts/UI/RadioCommandDialogPanel/RadioCommandDialogsPanel.lua:202-300) prende la prima radio della banda giusta, nell'ordine
-- casuale di pairs() e senza chiedere se e' accesa: a radio tutte spente, o con la sola UHF, sceglieva la HF (volo del 28/12/2026).
-- Qui una radio ha AM e FM, cioe' puo' trasmettere, solo se e' accesa e se e' quella scelta con ICS_XMIT [ND 7-4]. Con ICS su INT nessuna.
-- data.base, l'ambiente globale del menu, lo usa cosi' anche il comm.lua dell'AV-8B (Mods/aircraft/AV8BNA/Comm/comm.lua:53). DA PROVARE in DCS.
local base = data.base
local ICS_ARG, ICS = 544, { [1] = 9, [2] = 10, [3] = 12, [4] = 11 }      -- posizione di ICS_XMIT -> dispositivo di devices.lua: UHF, VHF1, HF, VHF2; 0 = INT

local function usable(id)
	local ok, on = base.pcall(function() return base.GetDevice(id):is_on() end)
	if ok and not on then return false end
	local read, x = base.pcall(function() return base.GetDevice(0):get_argument_value(ICS_ARG) end)
	if not read or base.type(x) ~= "number" then return true end            -- manopola illeggibile da qui: resta la sola regola della radio accesa
	return ICS[math.floor(x * 4 + 0.5)] == id
end

local function wrap(id, c)
	if c.interphone or c.ov10 then return c end                             -- ov10: gia' avvolta, il menu si ricrea con le stesse tabelle
	return base.setmetatable({}, { __index = function(_, k)
		if k == "ov10" then return true end
		if k == "AM" or k == "FM" then return c[k] and usable(id) end
		return c[k]
	end })
end

local ids = {}
for id in pairs(data.communicators) do ids[#ids + 1] = id end
for _, id in base.ipairs(ids) do data.communicators[id] = wrap(id, data.communicators[id]) end
base.setmetatable(data.communicators, { __newindex = function(t, id, c) base.rawset(t, id, wrap(id, c)) end })      -- radio aggiunte dopo (addRadio)
