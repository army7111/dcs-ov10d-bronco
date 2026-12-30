-- Elementi cliccabili, un costruttore per tipo del contratto (3.1). Campi: Mods/aircraft/C130J/Cockpit/Scripts/clickable_def_doc.txt;
-- le levette a molla seguono A-10C clickabledata.lua:970-990 e 1378-1382, ma col lato a molla su un comando suo, SPRING + argomento: vedi SPRING_SIDE in
-- controls.lua. class_type lo definisce DCS (clickable_common.lua).
-- Niente campo sound: il clic lo suona Systems/sound_system.lua quando cambia OV10_SW_<ID>.
-- Regola unica dei clic: DESTRO porta la leva su (o avanti, a destra, in senso orario, fuori), SINISTRO la riporta giu'. La prima azione e' il sinistro.
local SPEED = 16               -- corsa di una levetta: 1/16 s

local function element(row, class, values, lims, more)
	local n, cmd, arg = #class, 3000 + row[1], row[1]
	local e = { class = class, hint = _(row[7]), device = devices[DEVICE_OF[row[3]]], action = {}, arg = {}, arg_value = values, arg_lim = lims,
		updatable = true, use_OBB = true, animated = {}, animation_speed = {} }
	for i = 1, n do
		e.action[i], e.arg[i], e.animated[i], e.animation_speed[i] = cmd, arg, true, row.speed or SPEED
	end
	for k, v in pairs(more or {}) do e[k] = v end
	return e
end

DEVICE_OF = { SYS = "SYSTEMS", NAV = "NAVCOM", WPN = "WEAPON_SYSTEM", FLIR = "FLIR", CM = "COUNTERMEASURES" }

local function knob(row, gain, relative)      -- senza animated: la manopola segue il mouse. cycle = false: si ferma ai due capi, se no DCS dal massimo riparte da zero (default_axis_limited dei moduli ufficiali)
	local e = element(row, { class_type.LEV }, { 0 }, { { 0, 1 } }, { gain = { gain }, relative = { relative }, cycle = relative })
	e.animated, e.animation_speed = nil, nil
	return e
end

local make = {}
function make.T2(r)
	local up = r.flip and -1 or 1
	return element(r, { class_type.TUMB, class_type.TUMB }, { -up, up }, { { 0, 1 }, { 0, 1 } }, { cycle = false })
end
make.P = make.T2
function make.T3(r)
	return element(r, { class_type.TUMB, class_type.TUMB }, { -1, 1 }, { { -1, 1 }, { -1, 1 } }, { cycle = false })
end
local function two(row)         -- comandi delle due azioni di una levetta a molla: il secondo comando va al lato di SPRING_SIDE
	if SPRING_SIDE[row[4]] < 0 then return { SPRING + row[1], 3000 + row[1] } end
	return { 3000 + row[1], SPRING + row[1] }
end
function make.S3(r)
	return element(r, { class_type.BTN, class_type.BTN }, { -1, 1 }, { { -1, 0 }, { 0, 1 } },
		{ action = two(r), stop_action = two(r), stop_value = { 0, 0 }, use_release_message = { true, true } })
end
make["S+"] = function(r)       -- sinistro: 0 e -1, resta. Destro: +1 finche' e' premuto
	return element(r, { class_type.TUMB, class_type.BTN }, { -1, 1 }, { { -1, 0 }, { 0, 1 } },
		{ action = two(r), stop_action = { 0, SPRING + r[1] }, stop_value = { nil, 0 }, use_release_message = { false, false } })
end
make["S-"] = function(r)       -- destro: 0 e +1, resta. Sinistro: -1 finche' e' premuto, poi 0
	return element(r, { class_type.BTN, class_type.TUMB }, { -1, 1 }, { { -1, 0 }, { 0, 1 } },
		{ action = two(r), stop_action = { SPRING + r[1], 0 }, stop_value = { 0, nil }, use_release_message = { false, false } })
end
function make.R(r)
	local d, top = r.fixed and 0 or (r.reverse or r.flip) and -r.step or r.step, r.step * (r.n - 1)      -- reverse: la manopola gira al contrario del valore (disco dell'ICS)
	return element(r, { class_type.TUMB, class_type.TUMB }, { -d, d }, { { 0, top }, { 0, top } }, { cycle = false })
end
function make.B(r)
	return element(r, { class_type.BTN }, { 1 }, { { 0, 1 } },
		{ stop_action = { 3000 + r[1] }, stop_value = { 0 }, use_release_message = { true } })
end
function make.K(r)
	return knob(r, 0.1, false)
end
function make.E(r)             -- senza fine: il dispositivo riceve l'incremento
	return knob(r, 0.05, true)
end

function make_elements()
	local out = {}
	for _i, r in ipairs(controls) do
		if not r.no_model and not r.on then
			out["PNT_" .. r[1]] = make[r[4]](r)
			if r.rear then out["PNT_" .. r[1] .. "R"] = make[r[4]](r) end
		end
	end
	-- radar altimetro: la manopola si gira (344) e si preme (425), come il default_button_axis dell'F/A-18C
	local k = out.PNT_344
	k.class, k.action, k.arg = { class_type.BTN, class_type.LEV }, { 3425, 3344 }, { 425, 344 }
	k.arg_value, k.arg_lim, k.gain, k.relative = { 1, 1 }, { { 0, 1 }, { 0, 1 } }, { 1, 0.1 }, { false, false }
	k.stop_action, k.stop_value, k.use_release_message = { 3425, 0 }, { 0, nil }, { true, false }
	k.animated, k.animation_speed = { true, false }, { SPEED, 0 }
	-- due comandi su una manopola sola (campo on). Pomelli d'ascolto dell'interfono: clic = tira o spinge (545..552), rotella = volume (553..560), come intercom_rotate_tumb dell'A-10C.
	-- MASTER e CODE dell'IFF: i clic girano (564, 566), la rotella tira e spinge (565, 567), una tacca = tutta la corsa, come il pannello IFF dell'F-5E [DA PROVARE in DCS]
	for _i, r in ipairs(controls) do
		if r.on then
			local e, click, wheel = out["PNT_" .. r.on], 3000 + r.on, 3000 + r[1]      -- i clic restano quelli del comando di base
			e.class, e.action, e.arg = { class_type.TUMB, class_type.TUMB, class_type.LEV }, { click, click, wheel }, { r.on, r.on, r[1] }
			e.arg_value[3], e.arg_lim[3], e.gain, e.relative = 1, { 0, 1 }, { 1, 1, r[4] == "P" and 1 or 0.1 }, { false, false, false }
			e.animated, e.animation_speed = { true, true, false }, { SPEED, SPEED, 0 }
		end
	end
	-- la maniglia del carrello posteriore abbassa soltanto [NATOPS 1-32]
	local g = out["PNT_130R"]
	g.arg_value, g.cycle = { 1, 0 }, false
	return out
end
