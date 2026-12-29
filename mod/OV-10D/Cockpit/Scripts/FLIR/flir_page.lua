-- OV-10D Bronco (open source): simbologia dello schermo video del sensore.
-- NATOPS NAVAIR 01-OV10D-1, Sezione VIII: reticolo al centro (linea di mira del sensore e del laser), riquadro
-- dell'inseguitore che all'aggancio diventa quattro punti, scala di azimut in alto (180..0..180) e di elevazione a
-- sinistra (15, 0, 30, 60, 84). Sul video il manuale non descrive scritte: modo e distanza stanno sui pannelli. Quelle in fondo al file sono aiuti nostri.
-- La forma del reticolo non e' disegnata nel manuale: qui una croce aperta [STIMA].
-- Coordinate: 1 = mezza larghezza dello schermo, sui due assi; in verticale il bordo sta a V. Le scritte invece si misurano in metri. L'immagine viene da bin/OV10_AV.dll (FLIR/cam_init.lua).
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetScale(FOV)

local GREEN = MakeMaterial(nil, { 120, 255, 140, 255 })
local FONT  = MakeFont({ used_DXUnicodeFontData = "font_dejavu_lgc_sans_22" }, { 120, 255, 140, 255 })
-- schermo del pilota, oppure dell'osservatore se la pagina e' caricata da flir_obs_page.lua: acceso, luminosita', reticolo
local S     = SCREEN or ""
-- mezza larghezza e mezza altezza dello schermo in metri: connettori PNT_FLIR_* del modello, controllati da tools/check_clicks.py
local HALF_W, HALF_H = 0.0526, 0.0346
if S == "_OBS" then HALF_W, HALF_H = 0.0661, 0.0522 end
local V     = HALF_H / HALF_W
local TEXT  = 0.0053                     -- metri. Misurato in DCS con questo carattere: cifra alta 0.61 e larga 0.58 di questo numero
local BASE  = { "OV10_FLIR_VIDEO" .. S, "OV10_FLIR_SYM" .. S }
local VIDEO, BRT = { "parameter_in_range", 0, 0.5, 1.5 }, { "opacity_using_parameter", 1 }       -- parametri 0 e 1 di BASE

-- aggiunge parametri e controlli propri a quelli comuni a tutti i segni; i parametri in piu' partono da 2
local function on_video(params, controllers)
	local p, c = { BASE[1], BASE[2] }, { VIDEO, BRT }
	for _, x in ipairs(params or {}) do p[#p + 1] = x end
	for _, x in ipairs(controllers or {}) do c[#c + 1] = x end
	return p, c
end

local function lines(name, verts, params, controllers, pos, brightness)
	local e = CreateElement "ceMeshPoly"
	e.name           = name
	e.material       = GREEN
	e.primitivetype  = "lines"
	e.vertices       = verts
	local idx = {}
	for i = 0, #verts - 1 do idx[#idx + 1] = i end
	e.indices        = idx
	e.init_pos       = pos or { 0, 0, 0 }
	local p, c       = on_video(params, controllers)
	if brightness then p[2] = brightness .. S end          -- prima di assegnarli: in DCS element_params non si rilegge come tabella
	e.element_params = p
	e.controllers    = c
	e.use_mipfilter  = true
	Add(e)
end

local function label(name, text, x, y)
	local e = CreateElement "ceStringPoly"
	e.name           = name
	e.material       = FONT
	e.init_pos       = { x, y, 0 }
	e.alignment      = "CenterCenter"
	e.value          = text
	e.stringdefs     = { TEXT, TEXT * 0.35, 0, 0 }
	local p, c       = on_video()
	e.element_params = p
	e.controllers    = c
	e.use_mipfilter  = true
	Add(e)
end

-- immagine ripresa dalla torretta (OV10_AV.dll), 4:3: riempie lo schermo e se ne taglia il bordo che avanza
dofile(LockOn_Options.script_path .. "controls.lua")
if FLIR_CAM then
	local tv = math.min(1, 4 / 3 * V) / 2                -- schermo piu' largo di 4:3: si taglia sopra e sotto
	local tu = math.min(1, 1 / (4 / 3 * V)) / 2          -- piu' stretto: si taglia ai lati
	local function quad(kind, name, material)
		local e = CreateElement(kind)
		e.name           = name
		e.material       = material
		e.vertices       = { { -1, V }, { 1, V }, { 1, -V }, { -1, -V } }
		e.indices        = { 0, 1, 2, 0, 2, 3 }
		if kind == "ceTexPoly" then e.tex_coords = { { 0.5 - tu, 0.5 - tv }, { 0.5 + tu, 0.5 - tv }, { 0.5 + tu, 0.5 + tv }, { 0.5 - tu, 0.5 + tv } }
		else e.primitivetype = "triangles" end
		return e
	end
	local back = quad("ceMeshPoly", "back", MakeMaterial(nil, { 0, 0, 0, 255 }))        -- fondo nero: la luminosita' scurisce, non rende trasparente
	local READY = { "parameter_in_range", 1, 0.5, 1.5 }        -- 1 quando la DLL c'e' e riprende
	back.element_params, back.controllers = { BASE[1], "OV10_FLIR_READY" }, { VIDEO, READY }
	Add(back)
	-- "mfd0" e' la ripresa cosi' com'e'. Il materiale "render_target_1" passa da un filtro che qui ha contrasto zero: esce grigio uniforme [visto in DCS]
	local pic = quad("ceTexPoly", "picture", MakeMaterial("mfd0", { 165, 165, 165, 255 }))
	pic.element_params, pic.controllers = { BASE[1], "OV10_FLIR_READY", "OV10_FLIR_BRT" .. S }, { VIDEO, READY, { "opacity_using_parameter", 2 } }
	Add(pic)
end

-- reticolo, con luminosita' propria (RTCL BRT)
lines("reticle", { { -0.22, 0 }, { -0.06, 0 }, { 0.06, 0 }, { 0.22, 0 }, { 0, -0.22 }, { 0, -0.06 }, { 0, 0.06 }, { 0, 0.22 } },
      nil, nil, nil, "OV10_FLIR_RTCL")

-- scala dei grigi in basso: nero, dieci mezzetinte, bianco [8-8, 8-17]
for i = 0, 11 do
	local e = CreateElement "ceMeshPoly"
	local x, w = -0.72 + i * 0.12, 0.12
	e.name           = "gray_" .. i
	e.material       = MakeMaterial(nil, { 120 * i / 11, 255 * i / 11, 140 * i / 11, 255 })
	e.primitivetype  = "triangles"
	e.vertices       = { { x, -0.95 * V }, { x + w, -0.95 * V }, { x + w, -0.80 * V }, { x, -0.80 * V } }
	e.indices        = { 0, 1, 2, 2, 3, 0 }
	e.element_params, e.controllers = on_video({ "OV10_FLIR_GRAY" }, { { "parameter_in_range", 2, 0.5, 1.5 } })
	e.use_mipfilter  = true
	Add(e)
end

-- riquadro dell'inseguitore (OV10_FLIR_GATE: 1 = riquadro, 2 = agganciato, quattro punti agli angoli)
local G = 0.16
lines("gate_box", { { -G, -G }, { G, -G }, { G, -G }, { G, G }, { G, G }, { -G, G }, { -G, G }, { -G, -G } },
      { "OV10_FLIR_GATE" }, { { "parameter_in_range", 2, 0.5, 1.5 } })
local d = 0.02
local dots = {}
for _, c in ipairs({ { -G, -G }, { G, -G }, { G, G }, { -G, G } }) do
	dots[#dots + 1] = { c[1] - d, c[2] }; dots[#dots + 1] = { c[1] + d, c[2] }
	dots[#dots + 1] = { c[1], c[2] - d }; dots[#dots + 1] = { c[1], c[2] + d }
end
lines("gate_dots", dots, { "OV10_FLIR_GATE" }, { { "parameter_in_range", 2, 1.5, 2.5 } })

-- scala di azimut in alto: 0.004 di schermo per grado, cioe' +/-0.8 a 200 gradi
local AZ_Y, AZ_K = 0.80 * V, 0.004
local az = { { -200 * AZ_K, AZ_Y }, { 200 * AZ_K, AZ_Y } }
for a = -180, 180, 30 do
	az[#az + 1] = { a * AZ_K, AZ_Y }; az[#az + 1] = { a * AZ_K, AZ_Y - 0.05 }
	if a % 60 == 0 then label("az_" .. a, tostring(math.abs(a)), a * AZ_K, AZ_Y + 0.05) end      -- ogni 30 gradi non ci stanno
end
lines("az_scale", az)
-- indice: si sposta di AZ_K per ogni grado (parametro 2 = OV10_FLIR_AZ in gradi). I controlli move_* vogliono metri [visto in DCS: a 15 gradi finiva 79 mm fuori]
lines("az_index", { { 0, 0 }, { -0.03, -0.07 }, { -0.03, -0.07 }, { 0.03, -0.07 }, { 0.03, -0.07 }, { 0, 0 } },
      { "OV10_FLIR_AZ" }, { { "move_left_right_using_parameter", 2, AZ_K * HALF_W } }, { 0, AZ_Y - 0.06, 0 })

-- scala di elevazione a sinistra: 0.008 di mezza altezza per grado, zero a +0.25
local EL_X, EL_K, EL_0 = -0.84, 0.008 * V, 0.25 * V
local elv = { { EL_X, EL_0 + 15 * EL_K }, { EL_X, EL_0 - 84 * EL_K } }
for _, e in ipairs({ 15, 0, -30, -60, -84 }) do
	elv[#elv + 1] = { EL_X, EL_0 + e * EL_K }; elv[#elv + 1] = { EL_X + 0.05, EL_0 + e * EL_K }
	label("el_" .. e, tostring(math.abs(e)), EL_X - 0.08, EL_0 + e * EL_K)
end
lines("el_scale", elv)
lines("el_index", { { 0, 0 }, { 0.07, 0.03 }, { 0.07, 0.03 }, { 0.07, -0.03 }, { 0.07, -0.03 }, { 0, 0 } },
      { "OV10_FLIR_EL" }, { { "move_up_down_using_parameter", 2, EL_K * HALF_W } }, { EL_X + 0.06, EL_0, 0 })

-- ------------------------------------------------------------ aiuti nostri, non dell'apparato (richiesta del pilota, 28/12/2026): modo in corso, e tempo che manca
-- alla fine di COOLING. Non dipendono da VIDEO: si leggono anche a MODE su STBY, quando lo schermo per il resto e' spento
local function note(name, text, x, y, align, controllers, extra)
	local e = CreateElement "ceStringPoly"
	e.name           = name
	e.material       = FONT
	e.init_pos       = { x, y, 0 }
	e.alignment      = align
	e.stringdefs     = { TEXT, TEXT * 0.35, 0, 0 }
	if extra then e.formats = { text } else e.value = text end          -- extra: parametro da scrivere col formato text
	local p, c       = { "OV10_FLIR_TAG" .. S, BASE[2], "OV10_FLIR_COOLING", extra }, { BRT }
	for _, x in ipairs(controllers) do c[#c + 1] = x end
	if extra then c[#c + 1] = { "text_using_parameter", 3, 0 } end
	e.element_params = p
	e.controllers    = c
	e.use_mipfilter  = true
	Add(e)
end
for i, t in ipairs({ "STBY", "MAN TRK", "CPTR TRK", "POS", "FWD", "PILOT" }) do
	note("mode_" .. i, t, 0.94, -0.66 * V, "RightCenter", { { "parameter_in_range", 0, i - 0.5, i + 0.5 } })
end
local ON, WAIT = { "parameter_in_range", 0, 0.5, 6.5 }, { "parameter_in_range", 2, 0.5, 1.5 }
note("wait", "NOT TIMED OUT", 0, -0.42 * V, "CenterCenter", { ON, WAIT })
note("wait_m", "%.0f:", 0, -0.57 * V, "RightCenter", { ON, WAIT }, "OV10_FLIR_WAIT_M")
note("wait_s", "%02.0f", 0, -0.57 * V, "LeftCenter", { ON, WAIT }, "OV10_FLIR_WAIT_S")
note("door_off", "FLIR OFF: CARGO DOOR REMOVED", 0, 0.12 * V, "CenterCenter", { { "parameter_in_range", 0, 6.5, 7.5 } })      -- lanci [TACMAN 10-98]
if S == "" then            -- davanti, a STBY: perche' e' spento e come si accende [8-16]
	local STBY = { "parameter_in_range", 0, 0.5, 1.5 }
	note("standby", "SENSOR ON STANDBY", 0, 0.30 * V, "CenterCenter", { STBY })
	note("standby_how", "SET FLR CMD WIDE / NARROW", 0, 0.12 * V, "CenterCenter", { STBY })
	note("standby_or", "OR FLIR MODE (REAR)", 0, -0.03 * V, "CenterCenter", { STBY })
end
