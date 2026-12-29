-- OV-10D Bronco (open source): fari TACAN della missione su navi e mezzi (portaerei, Tarawa, stazioni campali). Restituisce la lista { ch, call, at(t) }.
-- Il ricevitore TACAN di DCS (avTACAN_ARN118) una mod non lo puo' creare ("Failed to create instance ... by unknown reason", prova z_tacan_nave del 29/12/2026) e a Lua DCS non da' la
-- posizione delle altre unita': si legge il file della missione, con la stessa funzione usata da Scripts/Aircrafts/_Common/Cockpit/tools.lua, e la nave si segue lungo la sua rotta.
-- LIMITI: una nave spostata, creata o dirottata da uno script o da un trigger, o affondata, resta dove la vuole la rotta del file. Aerocisterne escluse: volano in circuito, e il loro
-- TACAN e' di solito in modo Y, che l'AN/ARN-52 non ha come lo abbiamo noi (solo X).

-- strada fatta dopo t secondi: spezzata dei punti di rotta; la velocita' e' quella del punto d'arrivo [STIMA: come l'editor calcola gli orari]
local function follow(points, t)
	local i = 1
	local x, z = points[1].x, points[1].y
	for _n = 1, 400 do
		local jump
		for _k, task in pairs(points[i].jumps) do jump = task end          -- SwitchWaypoint: rotta ad anello
		local q = points[jump or i + 1]
		if not q then return x, z end
		local d = math.sqrt((q.x - x) ^ 2 + (q.y - z) ^ 2)
		local v = q.speed or 0
		if v < 0.1 then return x, z end
		local need = d / v
		if need > t then return x + (q.x - x) * t / need, z + (q.y - z) * t / need end
		t, x, z, i = t - need, q.x, q.y, jump or i + 1
	end
	return x, z
end

-- azioni di un punto o di un gruppo, anche dentro ControlledTask e ComboTask
local function actions(task, out)
	if type(task) ~= "table" then return end
	local p = task.params
	if task.enabled ~= false and type(p) == "table" then
		if task.id == "WrappedAction" and type(p.action) == "table" then out[#out + 1] = p.action end
		if type(p.task) == "table" then actions(p.task, out) end
		if type(p.tasks) == "table" then for _k, q in pairs(p.tasks) do actions(q, out) end end
	end
end

local function read_group(g, out)
	local points = g.route and g.route.points
	if type(points) ~= "table" or not points[1] or g.lateActivation or type(g.units) ~= "table" or not g.units[1] then return end
	local way, found = {}, {}
	for i, p in ipairs(points) do
		local list = {}
		actions(p.task, list)
		way[i] = { x = p.x, y = p.y, speed = p.speed, jumps = {} }
		for _k, a in ipairs(list) do
			local q = a.params
			if a.id == "ActivateBeacon" and type(q) == "table" and q.channel and q.modeChannel ~= "Y" and not q.AA then found[#found + 1] = q end
			if a.id == "SwitchWaypoint" and type(q) == "table" and q.goToWaypointIndex and q.goToWaypointIndex ~= i then way[i].jumps[1] = q.goToWaypointIndex end
		end
	end
	local extra = {}
	for _k, t in pairs(type(g.tasks) == "table" and g.tasks or {}) do actions(t, extra) end
	for _k, a in ipairs(extra) do
		if a.id == "ActivateBeacon" and type(a.params) == "table" and a.params.channel and a.params.modeChannel ~= "Y" and not a.params.AA then found[#found + 1] = a.params end
	end
	for _k, q in ipairs(found) do
		local u = g.units[1]
		for _j, w in pairs(g.units) do if w.unitId == q.unitId then u = w end end
		local dx, dz, from = u.x - way[1].x, u.y - way[1].y, g.start_time or 0      -- posto in formazione, tenuto fisso
		out[#out + 1] = { ch = q.channel, call = q.callsign, name = u.name, at = function(t)
			if t < from then return nil end
			local x, z = follow(way, t - from)
			return x + dx, z + dz
		end }
	end
end

function mission_beacons()
	local out = {}
	local chunk = load_mission_file and load_mission_file("mission")
	if type(chunk) ~= "function" then return out, nil end
	local env = {}
	setfenv(chunk, env)
	if not pcall(chunk) or type(env.mission) ~= "table" then return out, nil end
	for _s, side in pairs(env.mission.coalition or {}) do
		for _c, country in pairs(side.country or {}) do
			for _k, kind in ipairs({ "ship", "vehicle" }) do
				for _g, g in pairs(country[kind] and country[kind].group or {}) do pcall(read_group, g, out) end
			end
		end
	end
	return out, env.mission.start_time
end
