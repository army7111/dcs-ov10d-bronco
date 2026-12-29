-- La ripresa non ha segni propri: un elemento invisibile, perche' la pagina non sia vuota.
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetScale(FOV)
local e = CreateElement "ceSimple"
e.name = "origin"
Add(e)
