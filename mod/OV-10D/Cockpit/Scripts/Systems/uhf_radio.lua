-- OV-10D Bronco (open source): radio AN/ARC-51, solo con UHF_REAL = true in controls.lua. Il dispositivo e' di DCS (avUHF_ARC_164): qui ci sono
-- solo i dati dell'apparato. Le manopole le legge Systems/uhf_panel.lua, la corrente la da' fm/src/radio.cpp.
-- FONTI: Uh-1H UHF_ARC_51/UHF_Radio.lua:9-29 (dati fisici dell'ARC-51 di ED), banda e passo NATOPS NAVAIR 01-OV10D-1, 7-5.
dofile(LockOn_Options.common_script_path .. "Radio.lua")

innerNoise         = getInnerNoise(2.5E-6, 6)      -- V/m, come l'ARC-51 di ED
frequency_accuracy = 500                           -- Hz
band_width         = 12E3                          -- Hz
power              = 10                            -- W
agr = {
	input_signal_deviation   = rangeUtoDb(4E-6, 0.5),
	output_signal_deviation  = 5,
	input_signal_linear_zone = 10,
	regulation_time          = 0.16,
}
goniometer = { isLagElement = true, T1 = 0.3, bias = { { valmin = math.rad(0), valmax = math.rad(360), bias = math.rad(1) } } }
GUI = { range = { min = 225.00E6, max = 399.95E6, step = 0.05E6 }, displayName = "UHF AN/ARC-51", AM = true, FM = false }

function post_initialize() end
function SetCommand() end

need_to_be_closed = false
