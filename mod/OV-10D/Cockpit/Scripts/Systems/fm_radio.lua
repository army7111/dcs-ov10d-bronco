-- OV-10D Bronco (open source): dati comuni delle due radio VHF-FM, caricati da fm1_radio.lua (AN/ARC-54) e fm2_radio.lua (AN/ARC-131) con NAME gia' scritto.
-- Il dispositivo e' di DCS (avDefaultLuaRadio, device_init.lua); manopole, banda, corrente e volume li da' Systems/fm_hf_panel.lua.
-- FONTI: banda e passo NATOPS NAVAIR 01-OV10D-1, 7-6; numeri fisici dell'ARC-131 di ED, Uh-1H VHF_ARC_131/FM_Radio.lua:9-27. Per l'ARC-54 valgono gli stessi [STIMA].
dofile(LockOn_Options.common_script_path .. "Radio.lua")
dofile(LockOn_Options.script_path .. "controls.lua")                -- FM_MODULATION

device_timer_dt    = 0.2
innerNoise         = getInnerNoise(0.75E-6, 6)     -- V/m
frequency_accuracy = 2000                          -- Hz
band_width         = 32E3                          -- Hz
power              = 10                            -- W
agr = {
	input_signal_deviation   = rangeUtoDb(4E-6, 0.5),
	output_signal_deviation  = 5,
	input_signal_linear_zone = 10,
	regulation_time          = 0.2,
}
goniometer = { isLagElement = true, T1 = 0.3, bias = { { valmin = math.rad(0), valmax = math.rad(360), bias = math.rad(1) } } }
default_frequency  = 30.00E6                       -- Hz, le cifre di nascita
modulation         = FM_MODULATION
guard_receiver     = false
GUI = { range = { min = 30.00E6, max = 75.95E6, step = 0.05E6 }, displayName = NAME, AM = FM_MODULATION == 2, FM = true }

function post_initialize() end
function SetCommand() end

need_to_be_closed = false
