-- Dispositivi dell'abitacolo. Gli strumenti sono pilotati direttamente dal modello di volo
-- (parametri OV10_* scritti da fm/src/ov10_fm.cpp e letti in mainpanel_init.lua).
local count = 0
local function counter()
	count = count + 1
	return count
end
devices = {}
devices["WEAPON_SYSTEM"] = counter()     -- Systems/weapon_system.lua
devices["FLIR"]          = counter()     -- Systems/flir.lua
-- Numeri fissati dal contratto (reference/dcs/07_contratto.md, cap. 1): mai rinumerare, i nuovi in coda.
devices["SYSTEMS"]         = counter()   -- Systems/systems.lua
devices["NAVCOM"]          = counter()   -- Systems/navcom.lua
devices["COUNTERMEASURES"] = counter()   -- Systems/countermeasures.lua
devices["SOUND_SYSTEM"]    = counter()   -- Systems/sound_system.lua
devices["ELECTRIC_SYSTEM"] = counter()   -- Systems/electric_system.lua, solo con UHF_REAL o FMHF_REAL: alimenta le radio di DCS
devices["INTERCOM"]        = counter()   -- Systems/intercom.lua, solo con UHF_REAL o FMHF_REAL (controls.lua)
devices["UHF_RADIO"]       = counter()   -- Systems/uhf_radio.lua, solo con UHF_REAL
devices["FM1_RADIO"]       = counter()   -- Systems/fm1_radio.lua, solo con FMHF_REAL
devices["FM2_RADIO"]       = counter()   -- Systems/fm2_radio.lua, solo con FMHF_REAL
devices["HF_RADIO"]        = counter()   -- Systems/hf_radio.lua, solo con FMHF_REAL
devices["HELMET_DEVICE"]   = counter()   -- visori notturni del pilota: dispositivo di DCS, senza file nostro
