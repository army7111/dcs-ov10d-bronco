-- Leve e manopole di un dispositivo (contratto, cap. 1): valore pulito, parametro OV10_SW_<ID>, stato di nascita, tasti e molle.
-- Uso: dofile(...) poi sw = make_switches(dev, "SYS", on_change), con on_change(id, valore) facoltativa.
--   sw.command(comando, valore)  in SetCommand; vero se era una levetta di questo dispositivo
--   sw.key(id, valore)           da tasto o da sequenza: pubblica e muove la leva
--   sw.pulse(id, valore)         levetta a molla: valore, poi 0
--   sw.birth() in post_initialize, sw.tick(dt) in update()
-- In piu': axis_value(comando, valore) per gli assi del joystick; bus(nome), on_ground(), fm_alive(), broken(nome) = guasto OV10_DMG_<nome>.
dofile(LockOn_Options.script_path .. "controls.lua")

local PULSE = 0.2              -- s, impulso minimo delle molle: la DLL legge a passi [contratto 1.4, STIMA]
local SETTLE = 0.5             -- s dall'ultimo cambio prima di controllare la leva [STIMA]

-- Barre, peso sulle ruote e posizione del carrello li calcola la DLL; finche' OV10_FM_SYS vale 0 si usa il ripiego [contratto, 1.5]
local p_fm, p_wow = get_param_handle("OV10_FM_SYS"), get_param_handle("OV10_WOW")
local data, buses = get_base_data(), {}

function fm_alive() return p_fm:get() > 0.5 end

function bus(name)
	buses[name] = buses[name] or get_param_handle("OV10_BUS_" .. name)
	return not fm_alive() or buses[name]:get() > 0.5
end

-- guasti dei danni e delle avarie, scritti dalla DLL: 0 sano, 1 guasto (reference/dcs/08_danni.md, cap. 3). Assente o illeggibile = sano
local hurt = {}
function broken(name)
	hurt[name] = hurt[name] or get_param_handle("OV10_DMG_" .. name)
	return (tonumber((hurt[name]:get())) or 0) > 0.5       -- doppia parentesi: se get() non rende niente, tonumber() da solo sarebbe un errore
end

function on_ground()
	if fm_alive() then return p_wow:get() > 0.5 end
	return data.getWOW_LeftMainLandingGear() > 0
end

-- Assi mandati a un dispositivo (cockpit_device_id): valore pulito -1..1, centro 0. I comandi oltre 3999 arrivano impacchettati, dispositivo + 0.25 + x/8: cosi' li
-- riceve la DLL (volo del 28/12/2026: levetta ferma = 2.250) e cosi' la Lua, dedotto dallo stesso volo: a levetta ferma la torretta correva a 20 gradi/s, comando
-- pieno. DA CONFERMARE col registro qui sotto. Un valore gia' sciolto e' -1..1, come lo legge l'A-4E-C (Nav/tacan.lua, Systems/seat.lua) sui suoi comandi 3xxx.
local raw_n, raw_last = {}, {}
function axis_value(command, v)
	local x = v > 1.01 and (v - math.floor(v) - 0.25) * 8 or v
	x = math.max(-1, math.min(1, x))
	if OV10_DEBUG and (raw_n[command] or 0) < 12 and math.abs(v - (raw_last[command] or 99)) > 0.1 then      -- i primi 12 valori diversi di ogni asse
		raw_n[command], raw_last[command] = (raw_n[command] or 0) + 1, v
		log.info(string.format("OV-10 ASSE %d: grezzo %.4f, letto %.3f", command, v, x))
	end
	return x
end

function make_switches(dev, code, on_change)
	local sw = { v = {} }
	local row, by_cmd, param, held, check = {}, {}, {}, {}, {}
	for _i, r in ipairs(controls) do
		if r[3] == code then
			row[r[2]], by_cmd[3000 + r[1]] = r, r
			if SPRING_SIDE[r[4]] then by_cmd[SPRING + r[1]] = r end
			if r[4] ~= "E" then
				param[r[2]] = get_param_handle("OV10_SW_" .. r[2])
				sw.v[r[2]] = 0
			end
		end
	end

	local function clean(r, x)
		local t = r[4]
		if t == "R" then
			if r.fixed then return r[6] end
			return math.max(0, math.min(r.n - 1, math.floor(x / r.step + 0.5))) * r.step
		elseif t == "K" then
			return math.max(0, math.min(1, x))
		elseif t == "T2" or t == "P" or t == "B" then
			return x > 0.5 and 1 or 0
		end
		return math.max(-1, math.min(1, math.floor(x + 0.5)))
	end

	local function put(id, x)
		if sw.v[id] == x then return end
		sw.v[id] = x
		param[id]:set(x)
		check[id] = SETTLE
		if on_change then on_change(id, x) end
	end

	local side = {}                                -- levette a molla: comando del lato su cui sta la leva, che vale anche per il ritorno a 0
	local function move(id)
		local r, x = row[id], sw.v[id]
		if r.no_model then return end
		if x ~= 0 then side[id] = x == SPRING_SIDE[r[4]] and SPRING or 3000 end
		dev:performClickableAction((side[id] or 3000) + r[1], x, false)
	end

	function sw.command(command, value)
		local r = by_cmd[command]
		if not r then return false end
		if DEBUG_CLICK or OV10_DEBUG and SPRING_SIDE[r[4]] then log.info(string.format("OV-10 %s %d = %g", r[2], command, value)) end
		if r[4] == "E" then
			if on_change then on_change(r[2], value) end
		else
			put(r[2], clean(r, value))
		end
		return true
	end

	function sw.key(id, x)
		put(id, clean(row[id], x))
		move(id)
	end

	function sw.pulse(id, x)
		sw.key(id, x)
		held[id] = PULSE
	end

	function sw.toggle(id)
		sw.key(id, sw.v[id] > 0.5 and 0 or 1)
	end

	-- posizione successiva di un ciclo di valori
	function sw.cycle(id, list)
		local at = 0
		for i, x in ipairs(list) do if math.abs(x - sw.v[id]) < 0.01 then at = i end end
		sw.key(id, list[at % #list + 1])
	end

	function sw.birth()
		local place = LockOn_Options.init_conditions.birth_place
		sw.cold = place == "GROUND_COLD"
		sw.air = place == "AIR_HOT"
		for id in pairs(param) do
			local r = row[id]
			local x = r[6]
			if sw.cold then x = r[5] elseif sw.air and r.air then x = r.air end
			if sw.cold and r.no_model then x = r[6] end       -- senza leva il pilota non potrebbe piu' cambiarlo
			sw.v[id] = x
			param[id]:set(x)
			check[id] = SETTLE
			move(id)
		end
	end

	function sw.tick(dt)
		for id, t in pairs(held) do
			held[id] = t > dt and t - dt or nil
			if not held[id] then sw.key(id, 0) end
		end
		-- la leva resta indietro se il comando arriva da un pulsante del joystick, o se alla nascita l'elemento non c'era ancora:
		-- mezzo secondo dopo l'ultimo cambio la si confronta con il valore, una volta sola
		for id, t in pairs(check) do
			check[id] = t > dt and t - dt or nil
			if not check[id] and not row[id].no_model and math.abs(get_cockpit_draw_argument_value(row[id][1]) - sw.v[id]) > 0.02 then
				move(id)
			end
		end
	end
	return sw
end
