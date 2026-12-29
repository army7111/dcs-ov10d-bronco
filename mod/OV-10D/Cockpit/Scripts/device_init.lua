mount_vfs_model_path  (LockOn_Options.script_path .. "../Shape")
mount_vfs_texture_path(LockOn_Options.script_path .. "../../Textures")
dofile(LockOn_Options.script_path .. "devices.lua")

layoutGeometry = {}
MainPanel = { "ccMainPanel", LockOn_Options.script_path .. "mainpanel_init.lua" }
creators   = {}
creators[devices.WEAPON_SYSTEM] = { "avSimpleWeaponSystem", LockOn_Options.script_path .. "Systems/weapon_system.lua" }
creators[devices.FLIR] = { "avLuaDevice", LockOn_Options.script_path .. "Systems/flir.lua" }
creators[devices.SYSTEMS] = { "avLuaDevice", LockOn_Options.script_path .. "Systems/systems.lua" }
creators[devices.NAVCOM] = { "avLuaDevice", LockOn_Options.script_path .. "Systems/navcom.lua" }
creators[devices.COUNTERMEASURES] = { "avSimpleWeaponSystem", LockOn_Options.script_path .. "Systems/countermeasures.lua" }
creators[devices.SOUND_SYSTEM] = { "avLuaDevice", LockOn_Options.script_path .. "Systems/sound_system.lua" }
-- Radio vere e interfono, dispositivi di DCS (UHF_REAL e FMHF_REAL in controls.lua). La corrente alla UHF la da' il modello di volo (fm/src/radio.cpp).
-- FM e HF sono avDefaultLuaRadio, la radio generica di DCS: banda, corrente e volume si danno da Lua. avUHF_ARC_164 accetta solo la banda UHF (provato in DCS il 28/12/2026: restava a 251 MHz).
dofile(LockOn_Options.script_path .. "controls.lua")
local sets = {}
local function add_radio(id, class, file)
	sets[#sets + 1] = id
	creators[id] = { class, LockOn_Options.script_path .. "Systems/" .. file, { devices.INTERCOM, devices.ELECTRIC_SYSTEM } }
end
if UHF_REAL then add_radio(devices.UHF_RADIO, "avUHF_ARC_164", "uhf_radio.lua") end
if FMHF_REAL then
	add_radio(devices.FM1_RADIO, "avDefaultLuaRadio", "fm1_radio.lua")
	add_radio(devices.FM2_RADIO, "avDefaultLuaRadio", "fm2_radio.lua")
	add_radio(devices.HF_RADIO, "avDefaultLuaRadio", "hf_radio.lua")
end
if UHF_REAL or FMHF_REAL then
	sets[#sets + 1] = devices.ELECTRIC_SYSTEM
	creators[devices.ELECTRIC_SYSTEM] = { "avSimpleElectricSystem", LockOn_Options.script_path .. "Systems/electric_system.lua" }
	creators[devices.INTERCOM] = { "avIntercom", LockOn_Options.script_path .. "Systems/intercom.lua", sets }
end
indicators = {}
if FLIR_CAM then indicators[#indicators + 1] = { "OV10FlirCamera", LockOn_Options.script_path .. "FLIR/cam_init.lua", nil, { {} } } end
-- Schermi del sensore: ciascuno e' posato su tre punti del modello dell'abitacolo (centro, bordo inferiore, bordo destro).
indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "FLIR/flir_init.lua", nil,
	{ { "PNT_FLIR_PILOT_CENTER", "PNT_FLIR_PILOT_DOWN", "PNT_FLIR_PILOT_RIGHT" } } }
indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "FLIR/flir_obs_init.lua", nil,
	{ { "PNT_FLIR_OBS_CENTER", "PNT_FLIR_OBS_DOWN", "PNT_FLIR_OBS_RIGHT" } } }
indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "FLIR/laser_init.lua", nil,
	{ { "PNT_LASER_RANGE_CENTER", "PNT_LASER_RANGE_DOWN", "PNT_LASER_RANGE_RIGHT" } } }

-- Mirino ottico: reticolo collimato sul vetro (tre punti sul piano verticale al centro del vetro).
indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "SIGHT/sight_init.lua", nil,
	{ { "PNT_SIGHT_CENTER", "PNT_SIGHT_DOWN", "PNT_SIGHT_RIGHT" } } }

-- Visori notturni del pilota (RShift+H): dispositivo di serie, come UH-1H e TF-51D. Uso reale: VMO-2, meta' anni '80, il pilota coi visori e l'osservatore al FLIR
-- [D. M. Brown, viewfromthecockpit.blogspot.com, "Chapter 18: Night Owl"]. Modello e resa dell'immagine: quelli di DCS [STIMA].
creators[devices.HELMET_DEVICE] = { "avNightVisionGogglesV2" }

-- Kneeboard e lucchetto della vista: dispositivi comuni di DCS. Le pagine nostre stanno in KNEEBOARD/pages (tools/make_kneeboard.py).
dofile(LockOn_Options.common_script_path .. "KNEEBOARD/declare_kneeboard_device.lua")
dofile(LockOn_Options.common_script_path .. "PADLOCK/PADLOCK_declare.lua")
