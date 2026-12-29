-- Menu radio (tasto \): la struttura comune di DCS per gli aerei senza radar, senza contromisure elettroniche e senza rifornimento in volo.
-- Forma del Su-25T (Mods/aircraft/Su-25T/comm.lua). Chi risponde dipende da frequenza e accensione della radio AN/ARC-51
-- (UHF_REAL in controls.lua; Systems/uhf_panel.lua). Senza la radio vera il menu si apre lo stesso, ma la torre non risponde mai (provato in DCS). Aerocisterna: non c'e', l'OV-10D non si rifornisce in volo.
local parameters = {
	fighter   = false,
	radar     = false,
	ECM       = false,
	refueling = false,
}
utils.verifyChunk(utils.loadfileIn('Scripts/UI/RadioCommandDialogPanel/Config/LockOnAirplane.lua', getfenv()))(parameters)
-- JTAC, il mestiere del FAC: stesse due righe dell'AV-8B (AV8BNA/Comm/comm.lua:10-11). Posizione 9: la 4 degli altri moduli qui e' del terzo gregario.
utils.verifyChunk(utils.loadfileIn('Scripts/UI/RadioCommandDialogPanel/Config/Common/JTAC.lua', getfenv()))(9)
-- Truppe da imbarcare e sbarcare (menu "Descent"): posizione 6, quella dell'aerocisterna che qui non c'e'. Gli altri moduli usano la 7, che coprirebbe l'AWACS.
utils.verifyChunk(utils.loadfileIn('Scripts/UI/RadioCommandDialogPanel/Config/Common/Descent.lua', getfenv()))(6)
-- Il menu deve usare la radio accesa e scelta sull'interfono, non la prima della lista. Se qualcosa non va il menu resta quello comune di DCS.
do
	local b = data.base
	local ok, err = b.pcall(function()
		local path = b.Objects['OV-10D-Open'].HumanCommPanelPath:gsub('comm%.lua$', 'Cockpit/Scripts/radio_menu.lua')
		utils.verifyChunk(utils.loadfileIn(path, getfenv()))()
	end)
	if not ok and b.print then b.print('OV-10 menu radio: ' .. b.tostring(err)) end
end
