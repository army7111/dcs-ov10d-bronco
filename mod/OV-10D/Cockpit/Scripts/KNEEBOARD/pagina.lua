-- Kneeboard: sceglie l'immagine della pagina secondo la lingua di DCS. Generato da tools/make_kneeboard.py.
-- La lingua viene da i_18n.get_locale(), come nel Ka-50 di serie (Hint_localizer.lua); qualunque dubbio vale inglese.
-- Per averla sempre in una lingua: FORZA = "it" oppure FORZA = "en".
dofile(LockOn_Options.common_script_path .. "KNEEBOARD/indicator/definitions.lua")

local FORZA = nil

local function lingua()
	if FORZA then return FORZA end
	local trovata
	if pcall then
		pcall(function()
			local i18n = require("i_18n")
			trovata = i18n and i18n.get_locale and i18n.get_locale()
		end)
	end
	if type(trovata) == "string" and string.lower(string.sub(trovata, 1, 2)) == "it" then return "it" end
	return "en"
end

function pagina_ov10(numero)
	SetScale(FOV)
	add_picture(LockOn_Options.script_path .. "KNEEBOARD/" .. lingua() .. "/" .. numero .. ".png")
end
