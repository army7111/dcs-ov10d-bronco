-- OV-10D Bronco (open source): comandi da tastiera. L'elenco e le combinazioni sono in ../comandi.lua.
local res = external_profile("Config/Input/Aircrafts/common_keyboard_binding.lua")
join(res.keyCommands, external_profile(folder .. "../comandi.lua").keyCommands)
return res
