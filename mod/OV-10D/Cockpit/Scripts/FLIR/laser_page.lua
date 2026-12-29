-- Distanza laser in metri, quattro cifre [NATOPS NAVAIR 01-OV10D-1, pag. 8-13].
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetScale(FOV)

local RED_FONT = MakeFont({ used_DXUnicodeFontData = "font_dejavu_lgc_sans_22" }, { 255, 60, 40, 255 })

local digits = CreateElement "ceStringPoly"
digits.name           = "laser_range"
digits.material       = RED_FONT
digits.init_pos       = { 0, 0, 0 }
digits.alignment      = "CenterCenter"
digits.stringdefs     = { 0.0105, 0.0105 * 0.35, 0, 0 }      -- metri: cifre alte 6.4 mm nella finestra da 41 x 10
digits.formats        = { "%04.0f" }
digits.element_params = { "OV10_FLIR_RANGE", "OV10_FLIR_ARM", "OV10_FLIR_RANGE_BRT" }
digits.controllers    = { { "text_using_parameter", 0, 0 }, { "parameter_in_range", 1, 0.5, 1.5 }, { "opacity_using_parameter", 2 } }
digits.use_mipfilter  = true
Add(digits)
