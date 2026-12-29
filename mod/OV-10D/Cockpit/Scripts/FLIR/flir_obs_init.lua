-- OV-10D Bronco (open source): schermo video del sensore, posto dell'osservatore.
dofile(LockOn_Options.common_script_path .. "devices_defs.lua")
indicator_type = indicator_types.COMMON
purposes       = { render_purpose.GENERAL }
page_subsets   = { LockOn_Options.script_path .. "FLIR/flir_obs_page.lua" }
pages          = { { 1 } }
init_pageID    = 1
