-- OV-10D Bronco (open source): reticolo del mirino ottico.
-- NATOPS NAVAIR 01-OV10D-1, 8-1: punto centrale di 2 mil, anelli da 50 e 100 mil divisi in quadranti, linee cardinali di tratti e
-- spazi alternati da 10 mil, abbassamento da 0 a 270 mil inclinando il vetro. Luminosita' e spento sulla stessa manopola.
-- 50 e 100 sono diametri: il manuale tattico da' anelli a 25 e 50 mil dal punto e linee che finiscono a 55 [TACMAN 1-5, fig. 1-4].
-- Archi solo a cavallo delle quattro direzioni: circa 11 mil a 25 e 14 a 50, misurati sul disegno. STIME: spessore 1 mil, colore, tratto corto a meta'.
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetScale(MILLYRADIANS)

local LEVEL    = 8
local DISTANCE = 0.64                    -- metri dall'occhio al vetro: k del movimento = radianti per distanza
local TRAVEL   = 270                     -- mil a fondo corsa della manopola MIL DEPRESSION
local AMBER    = MakeMaterial(nil, { 255, 190, 90, 255 })
local MASK     = MakeMaterial(nil, { 240, 10, 10, 1 })

-- vetro: maschera nello stencil. Vertici di Gunsight_glass rispetto all'occhio { destra, alto, avanti }, controllati da tools/check_clicks.py
local glass = CreateElement "ceMeshPoly"
glass.name            = "sight_glass"
glass.material        = MASK
glass.primitivetype   = "triangles"
local corners         = { { -0.0500, -0.0264, 0.6011 }, { 0.0500, -0.0264, 0.6011 }, { 0.0500, 0.0514, 0.6789 }, { -0.0500, 0.0514, 0.6789 } }
-- con set_origin_to_cockpit_shape i vertici sono in metri, la pagina e' in milliradianti: vanno divisi per la scala della pagina.
-- Senza, la maschera e' mille volte piu' piccola e il reticolo non si vede mai [visto in DCS, 27/12/2026].
-- Il conto va fatto prima di darli all'elemento: in DCS le sue tabelle non si rileggono.
for _, v in ipairs(corners) do for i = 1, 3 do v[i] = v[i] / GetScale() end end
glass.vertices        = corners
glass.indices         = { 0, 1, 2, 2, 3, 0, 0, 2, 1, 2, 0, 3 }
glass.controllers     = { { "set_origin_to_cockpit_shape" } }
glass.h_clip_relation = h_clip_relations.REWRITE_LEVEL
glass.level           = LEVEL
glass.collimated      = false
glass.isvisible       = false
Add(glass)

local verts, idx = {}, {}
local function quad(a, b, c, d)
	local n = #verts
	verts[n + 1], verts[n + 2], verts[n + 3], verts[n + 4] = a, b, c, d
	for _, i in ipairs({ 0, 1, 2, 2, 3, 0 }) do idx[#idx + 1] = n + i end
end
local HALF = 0.5                         -- mezzo spessore in mil
for r, len in pairs({ [25] = 11, [50] = 14 }) do
	for q = 0, 3 do
		local w = len / r / 2
		local a0, a1, n = math.rad(q * 90) - w, math.rad(q * 90) + w, 8
		for i = 0, n - 1 do
			local a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
			quad({ (r - HALF) * math.cos(a), (r - HALF) * math.sin(a) }, { (r + HALF) * math.cos(a), (r + HALF) * math.sin(a) },
			     { (r + HALF) * math.cos(b), (r + HALF) * math.sin(b) }, { (r - HALF) * math.cos(b), (r - HALF) * math.sin(b) })
		end
	end
end
for _, t in ipairs({ { 20, 30 }, { 36, 39 }, { 45, 55 } }) do
	for _, k in ipairs({ -1, 1 }) do
		local a, b = k * t[1], k * t[2]
		quad({ a, -HALF }, { b, -HALF }, { b, HALF }, { a, HALF })
		quad({ -HALF, a }, { HALF, a }, { HALF, b }, { -HALF, b })
	end
end
local n0 = #verts                        -- punto centrale, 2 mil di diametro
verts[n0 + 1] = { 0, 0 }
for i = 0, 11 do verts[n0 + 2 + i] = { math.cos(math.rad(30 * i)), math.sin(math.rad(30 * i)) } end
for i = 0, 11 do
	idx[#idx + 1] = n0; idx[#idx + 1] = n0 + 1 + i; idx[#idx + 1] = n0 + 1 + (i + 1) % 12
end

-- 0 luminosita', 1 abbassamento, 2 comandi vivi (SYSTEMS), 3 impianto elettrico vivo (DLL), 4 barra MONITOR [FO-2]
local PARAMS = { "OV10_SW_SIGHT_BRT", "OV10_SW_SIGHT_DEPR", "OV10_SW_ALIVE", "OV10_FM_SYS", "OV10_BUS_MON" }
local function reticle(name, controllers, opacity)
	local e = CreateElement "ceMeshPoly"
	e.name            = name
	e.material        = opacity and MakeMaterial(nil, { 255, 190, 90, opacity }) or AMBER
	e.primitivetype   = "triangles"
	e.vertices        = verts
	e.indices         = idx
	e.init_pos        = { 0, 0, 0 }
	e.element_params  = PARAMS
	e.controllers     = controllers
	e.h_clip_relation = h_clip_relations.COMPARE
	e.level           = LEVEL
	e.collimated      = true
	e.additive_alpha  = true
	e.use_mipfilter   = true
	Add(e)
end
-- alimentato: la barra MONITOR, o l'impianto non ancora calcolato dalla DLL [contratto, cap. 1.5]
for i, power in ipairs({ { { "parameter_in_range", 3, -0.5, 0.5 } }, { { "parameter_in_range", 3, 0.5, 1.5 }, { "parameter_in_range", 4, 0.5, 1.5 } } }) do
	local function with(...)
		local t = {}
		for _, c in ipairs(power) do t[#t + 1] = c end
		for _, c in ipairs({ ... }) do t[#t + 1] = c end
		return t
	end
	reticle("reticle_" .. i, with({ "parameter_in_range", 2, 0.5, 1.5 }, { "parameter_in_range", 0, 0.02, 1.1 },
		{ "opacity_using_parameter", 0 }, { "move_up_down_using_parameter", 1, -TRAVEL / 1000 * DISTANCE }))
	-- senza il dispositivo dei comandi le manopole non esistono: valore "caldo" della tabella 3.2, 0.7 e nessun abbassamento
	reticle("reticle_default_" .. i, with({ "parameter_in_range", 2, -0.5, 0.5 }), 178)
end
