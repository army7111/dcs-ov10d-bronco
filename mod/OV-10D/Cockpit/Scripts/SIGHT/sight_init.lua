-- OV-10D Bronco (open source): mirino ottico a riflessione, immagine all'infinito [NATOPS 8-1].
dofile(LockOn_Options.common_script_path .. "devices_defs.lua")
indicator_type = indicator_types.COLLIMATOR
purposes       = { render_purpose.GENERAL, render_purpose.HUD_ONLY_VIEW }
page_subsets   = { LockOn_Options.script_path .. "SIGHT/sight_page.lua" }
pages          = { { 1 } }
init_pageID    = 1
collimator_default_distance_factor = { 0.64, 0, 0 }      -- occhio (s 2.36) - vetro (s 1.72) del nostro modello, in metri
