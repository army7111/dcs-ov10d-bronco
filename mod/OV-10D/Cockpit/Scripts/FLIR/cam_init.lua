-- OV-10D Bronco (open source): ripresa del FLIR. Schermo senza posto in cabina (classe OV10FlirCamera, bin/OV10_AV.dll): scrive nel render target 0,
-- che le pagine FLIR leggono come immagine "mfd0". Il target 4 e' della kneeboard.
dofile(LockOn_Options.common_script_path .. "devices_defs.lua")
indicator_type = indicator_types.COMMON
render_target  = 0
purposes       = { render_purpose.GENERAL }
page_subsets   = { LockOn_Options.script_path .. "FLIR/cam_page.lua" }
pages          = { { 1 } }
init_pageID    = 1
