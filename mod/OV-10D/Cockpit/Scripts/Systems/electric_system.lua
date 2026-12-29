-- OV-10D Bronco (open source): impianto elettrico di DCS (avSimpleElectricSystem), solo con UHF_REAL o FMHF_REAL (controls.lua). Serve soltanto ad alimentare
-- radio e interfono di DCS: le radio le collega alla barra in c.c. numero 1 il modello di volo (fm/src/radio.cpp).
-- La corrente vera la calcola il modello di volo: qui si ricopia la barra SECONDARIA in c.c. da OV10_BUS_SEC [NATOPS 7-5, FO-2].
-- La HF sta sulla MONITOR, che c'e' solo quando c'e' la SECONDARIA: la spegne prima fm_hf_panel.lua.
dofile(LockOn_Options.script_path .. "devices.lua")
dofile(LockOn_Options.script_path .. "Systems/switches.lua")      -- bus()
local dev = GetSelf()
make_default_activity(0.2)

local last
local function feed(on)
	if on == last then return end
	last = on
	dev:AC_Generator_1_on(on)
	dev:AC_Generator_2_on(on)
	dev:DC_Battery_on(on)
end

function post_initialize() feed(bus("SEC")) end
function update() feed(bus("SEC")) end
function SetCommand() end

need_to_be_closed = false
