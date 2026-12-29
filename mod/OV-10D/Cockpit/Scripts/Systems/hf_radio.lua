-- OV-10D Bronco (open source): radio HF AN/ARC-120, solo con FMHF_REAL = true in controls.lua. Il dispositivo e' di DCS (avDefaultLuaRadio,
-- device_init.lua); manopole, banda, corrente e volume li da' Systems/fm_hf_panel.lua. DCS ha solo AM e FM: USB e LSB restano AM.
-- FONTI: banda e passo NATOPS NAVAIR 01-OV10D-1, 7-9. Numeri fisici: nessun dato dell'ARC-120, si usano quelli della HF di ED
-- (AH-64D Radio/HF_Radio.lua:9-49, AN/ARC-220) [STIMA], potenza compresa.
dofile(LockOn_Options.common_script_path .. "Radio.lua")

device_timer_dt    = 0.2
innerNoise         = getInnerNoise(3.5E-6, 6)      -- V/m
frequency_accuracy = 500                           -- Hz
band_width         = 16E3                          -- Hz
power              = 10                            -- W
agr = {
	input_signal_deviation   = rangeUtoDb(4E-6, 0.5),
	output_signal_deviation  = 4,
	input_signal_linear_zone = 15,
	regulation_time          = 0.25,
}
default_frequency  = 3.900E6                       -- Hz, le cifre di nascita
modulation         = 0
guard_receiver     = false
goniometer = { isLagElement = true, T1 = 0.3, bias = { { valmin = math.rad(0), valmax = math.rad(360), bias = math.rad(1) } } }
GUI = { range = { min = 2.000E6, max = 29.999E6, step = 0.001E6 }, displayName = "HF AN/ARC-120", AM = true, FM = false }

function post_initialize() end
function SetCommand() end

need_to_be_closed = false
