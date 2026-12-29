-- Comandi cliccabili: tutti quelli di controls.lua, costruiti da clickable_defs.lua.
dofile(LockOn_Options.script_path .. "devices.lua")
dofile(LockOn_Options.script_path .. "controls.lua")
local gettext = require("i_18n")
_ = gettext.translate
dofile(LockOn_Options.script_path .. "clickable_defs.lua")

use_pointer_name             = true
clickable_mode_initial_status = 1        -- 1 = si clicca e si guarda intorno
show_element_boxes           = DEBUG_CLICK
enable_commands_log          = DEBUG_CLICK

elements = make_elements()
