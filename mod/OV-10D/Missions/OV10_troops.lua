-- OV-10D Bronco (open source) - troops aboard and paradrop, script for mission makers and server authors. GPL-3.0-or-later, like the rest of the mod.
-- PROTOTYPE: everything marked [DCS?] still has to be confirmed in the game. Instructions with examples: OV10_troops_en.md (OV10_troops_it.md) in this folder.
--
-- HOW TO USE   Mission editor: trigger ONCE / TIME MORE (3) / DO SCRIPT FILE -> this file, after CTLD or MOOSE if the mission has them. Players need nothing. No MIST, no MOOSE needed.
-- WHAT IT DOES Any infantry aboard can jump, wherever it was picked up: DCS "Airborne Troops" menu, CTLD, MOOSE CTLD, or your own script through board() or provider().
--              The same men come out: same group name, unit names, types and country, alive on the ground. No loadout entry, no warehouse stock.
-- PILOT        Cockpit JUMP light, or F10 > Paradrop. The cargo door must have been removed on the ground.
--
-- API          "aircraft" is always the UNIT name of the aircraft (Mission Editor: "Unit", not the group and not the player), or a DCS Unit / MOOSE UNIT object.
--              OV10_TROOPS.set{ stick = 3, ... }                     settings, see S below
--              OV10_TROOPS.board(aircraft, men) -> id                men = a Group, a group name, or { name =, country =, units = { { type =, name = }, ... }, weight = kg }.
--                                                                    With a Group call it while the group still exists, then remove the group; if you forget, we remove it when the men jump.
--                                                                    With weight we set the aircraft's internal cargo, without it we never touch it
--              OV10_TROOPS.unboard(aircraft, id)                     the men left some other way: we only forget them
--              OV10_TROOPS.unload(aircraft, id)                      aircraft parked: the men given by board() get out behind it. Without id: all of them
--              OV10_TROOPS.aboard(aircraft) -> list                  { id, source, name, country, units, jump }; jump = false: passengers (rescued pilots), never dropped
--              OV10_TROOPS.drop(aircraft, { count =, load = name })  -> true, or false and the reason: "door", "ground", "nobody", "not released" (the script that carries them kept them), "limits", "no aircraft"
--              OV10_TROOPS.on_exit(f), OV10_TROOPS.on_landed(f)      f(info) and f(group, info); info = { aircraft, id, source, name, country, coalition, road, men, alive, lost, points }; group is nil when nobody is alive
--              OV10_TROOPS.provider{ name =, list = function(aircraft, unit), take = function(aircraft, load, men), landed = function(group, info) }
--                                                                    for a server that keeps its own table: list returns loads like aboard(), take removes those men and corrects the weight, true if done
--              OV10_TROOPS.use(my_ctld, { takeover = true })         a MOOSE CTLD held in a local variable; takeover: its own "drop troops" in flight starts our drop
-- NAMES        If a living group or unit already has the name of the jumpers, the jumpers take the next free one ("Alpha -2"): DCS would replace the living one. Use the group and info.name you receive, not the old name.
-- HELPER       For about 25 s a drop adds an AI group called "OV10 jump <n>": skip that prefix if your script counts or tasks aircraft.
-- LOG          dcs.log, lines OV10TROOPS|...
-- Riassunto in italiano: qualunque fanteria a bordo si lancia; escono gli stessi uomini. Strada "carrier": un aereo d'appoggio dell'IA, senza forma, fa il lancio di DCS con le calotte vere;
-- strada "virtual": lo script calcola la discesa e la squadra compare a terra. "auto" prova la prima e ripiega da sola sulla seconda. Perso e' solo chi muore in aria o cade in acqua.

OV10_TROOPS = OV10_TROOPS or {}
local T = OV10_TROOPS
if T.running then env.info("OV10TROOPS|ALREADY LOADED") return end
T.running = true

-- ------------------------------------------------------------------ settings
local S = {
	stick     = 3,               -- men in one jump: scelta della mod; il manuale ne ammette quattro piu' l'addetto [TACMAN 10-95]
	interval  = 1.25,            -- s between men, road "virtual" [quattro in 5 s, TACMAN 10-100]
	road      = "auto",          -- "auto": helper aircraft with DCS canopies, then the computed descent for whoever has not come out; "virtual": computed descent only, no canopies
	carrier   = "OV-10D-Jump",   -- helper aircraft without a shape, declared by the mod. "OV-10D-Open" also works but is visible
	run_in    = 400,             -- m flown by the helper before the drop point: fuori in 6.0-6.5 s [l_para_aria, 30/12]. Provati anche 1000 (16-18 s), 2500 e 4000
	behind    = 60,              -- m behind the aircraft where the helper starts. Uguale a run_in: gli uomini escono dov'era l'aereo alla luce verde. STIMA
	below     = 25,              -- m below it. STIMA
	near      = 35,              -- m: con un aereo cosi' vicino all'appoggio, l'appoggio non nasce o sparisce subito, e vale la discesa calcolata. Minore di behind. STIMA
	linger    = 3,               -- s the helper lives after the last man is out. STIMA
	patience  = 12,              -- s after the expected time before giving up on the helper. STIMA
	chutes    = { ["Soldier M4"] = true },      -- types DCS drops with its own canopy: proven only this one. Gli altri scendono come chute_type e a terra tornano se stessi
	chute_type = "Soldier M4",
	own_types = false,           -- true: everybody jumps as his own type [DCS?]
	descent   = 4.3,             -- m/s under canopy [misurati 4.2-4.4, 28/12]
	menu      = true,            -- F10 menu
	messages  = true,
	strict    = false,           -- true: outside the limits the jump is refused instead of advised against
	flag      = nil,             -- user flag raised by one every time a group is on the ground
	skill     = "High",          -- la bravura non si legge da uno script
	agl_min   = 700, kias_max = 130,            -- ft, KIAS, static line [TACMAN 10-99]
	-- aircraft served. door: external argument, 1 = removed; signal: argument with the cockpit light, 0.5 ready, 1 jump. Un altro aereo: ["UH-1H"] = {}
	types     = { ["OV-10D-Open"] = { door = 437, signal = 438 } },
}
function T.set(t) for k, v in pairs(t or {}) do S[k] = v end end
T.set(T.settings)                -- OV10_TROOPS = { settings = { ... } } before this file

-- ------------------------------------------------------------------ tools
local function log(...) local r = { ... } for i = 1, #r do r[i] = tostring(r[i]) end env.info("OV10TROOPS|" .. string.format("%.2f", timer.getTime()) .. "|" .. table.concat(r, "|")) end
local function try(f, ...) if type(f) ~= "function" then return nil end local r = { pcall(f, ...) } if r[1] then return r[2], r[3] end return nil end
local function call(o, m, ...) local ok, f = pcall(function() return o[m] end) if ok then return try(f, o, ...) end return nil end      -- metodi non documentati: possono mancare
local function later(dt, f, ...)
	local a = { ... }
	timer.scheduleFunction(function() local ok, e = pcall(f, a[1], a[2], a[3], a[4]) if not ok then log("ERROR", e) end end, nil, timer.getTime() + math.max(dt, .05))      -- con l'ora di adesso DCS scarta la chiamata senza dirlo [l_para_aria, 30/12]
end
local function alive(o) return o and call(o, "isExist") and o or nil end
local function unit(n) return alive(try(Unit.getByName, n)) end
local function group(n) return alive(try(Group.getByName, n)) end
local function key(a) return type(a) == "string" and a or a and (call(a, "getName") or call(a, "GetName")) or "?" end      -- nome dell'aereo, da un nome, da una Unit di DCS o da una UNIT di MOOSE
local function ground(x, z) return try(land.getHeight, { x = x, y = z }) or 0 end
local function wet(x, z) local s = try(land.getSurfaceType, { x = x, y = z }) return s == 2 or s == 3 end      -- land.SurfaceType: SHALLOW_WATER, WATER
local function draw(u, n) return n and tonumber((call(u, "getDrawArgumentValue", n))) or 0 end
local function tell(name, text)
	if not S.messages then return end
	local u = unit(name) local g = u and call(u, "getGroup") local id = g and call(g, "getID")
	if id then try(trigger.action.outTextForGroup, id, text, 10) end
end
local function country_of(o) return call(o, "getCountry") end
local function fill(o) o = o or {} for k, v in pairs(S) do if o[k] == nil then o[k] = v end end return o end
local exits, landings = {}, {}
local function report(list, ...) for _, f in ipairs(list) do local ok, e = pcall(f, ...) if not ok then log("ERROR", "callback", e) end end end
function T.on_exit(f) exits[#exits + 1] = f end
function T.on_landed(f) landings[#landings + 1] = f end

-- ------------------------------------------------------------------ who is aboard: one provider for every way of boarding
local providers = {}
function T.provider(p) assert(type(p.name) == "string" and p.list and p.take, "OV10_TROOPS.provider: name, list and take are needed") providers[#providers + 1] = p return p end
local function aboard(name)
	name = key(name)
	local u, out = unit(name), {}
	if not u then return out end
	for _, p in ipairs(providers) do
		local ok, l = pcall(p.list, name, u)
		if not ok then if not p.broken then p.broken = true log("ERROR", "provider " .. p.name, l) end      -- una riga sola, e gli altri vanno avanti
		else for _, q in ipairs(l or {}) do
			q.source, q.provider = p.name, p
			if q.jump == nil then q.jump = true end
			if q.units and #q.units > 0 then out[#out + 1] = q end
		end end
	end
	return out
end
T.aboard = aboard

-- our own list: men given by board(), and the rest of a DCS group after the first stick has left
local ledger, last_id = {}, 0
local function snapshot(g)
	local us = {}
	for i, o in ipairs(call(g, "getUnits") or {}) do us[i] = { type = call(o, "getTypeName"), name = call(o, "getName") } end
	local first = (call(g, "getUnits") or {})[1]
	return { name = call(g, "getName"), country = first and country_of(first), units = us }
end
local function own_weight(name)                                  -- setUnitInternalCargo scrive il totale, non aggiunge: si tocca solo se qualcuno ci ha dato un peso
	local kg, mine = 0, false
	for _, q in ipairs(ledger[name] or {}) do if q.weight then kg, mine = kg + q.weight, true end end
	return kg, mine
end
local function set_weight(name) local kg = own_weight(name) try(trigger.action.setUnitInternalCargo, name, kg) log("WEIGHT", name, string.format("%.0f kg", kg)) end
function T.board(name, men)
	name = key(name)
	if type(men) == "string" then men = group(men) end
	assert(men, "OV10_TROOPS.board: no such group")
	local real = not (type(men) == "table" and men.units)
	local q = real and snapshot(men) or men
	if not unit(name) then log("BOARD", "NO AIRCRAFT CALLED", name, "use the unit name") end
	assert(#q.units > 0, "OV10_TROOPS.board: nobody in the group")
	last_id = last_id + 1
	local e = { id = "own" .. last_id, name = q.name or ("Troops " .. last_id), country = q.country, weight = q.weight, jump = q.jump, rest = q.rest, gid = real and call(men, "getID") or nil, t = timer.getTime(), units = {} }
	for i, m in ipairs(q.units) do e.units[i] = { type = m.type, name = m.name or (e.name .. "-" .. i) } end
	ledger[name] = ledger[name] or {}
	table.insert(ledger[name], e)
	if e.weight then set_weight(name) end
	log("BOARD", name, e.name, #e.units .. " men", "id " .. e.id)
	return e.id
end
local function leave(name, id, n)                                -- escono i primi n; nil = tutti
	for i, q in ipairs(ledger[name] or {}) do if q.id == id then
		local all, had = #q.units, q.weight
		n = math.min(n or all, all)
		for _ = 1, n do table.remove(q.units, 1) end
		if had then q.weight = had * (all - n) / all end
		if #q.units == 0 then table.remove(ledger[name], i) end
		if had then set_weight(name) end
		return true
	end end
	return false
end
function T.unboard(name, id) return leave(key(name), id) end
local function next_name(n) local b, k = n:match("^(.-) %-(%d+)$") return (b or n) .. " -" .. ((tonumber(k) or 1) + 1) end      -- "Alpha", "Alpha -2", "Alpha -3"
T.provider{ name = "script",
	list = function(name)
		local out = {}
		for i, q in ipairs(ledger[name] or {}) do out[i] = { id = q.id, name = q.name, country = q.country, units = q.units, jump = q.jump } end
		return out
	end,
	take = function(name, load, men)
		local rest = #load.units > #men
		for _, q in ipairs(ledger[name] or {}) do if q.id == load.id and q.gid then      -- chi ha chiamato board() non ha tolto il gruppo: sono gli stessi uomini, non devono restare anche a terra
			local g = group(q.name) if g and call(g, "getID") == q.gid then log("BOARDED GROUP STILL THERE", q.name, "removed") g:destroy() load.settle = 1 end
			q.gid = nil
		end end
		if not leave(name, load.id, #men) then return false end
		if rest then for _, q in ipairs(ledger[name]) do if q.id == load.id then q.name = next_name(q.name) end end end
		return true
	end }

-- DCS "Airborne Troops": the men aboard are still a live group, at the point where they boarded. In volo DCS non li fa scendere [provato 28/12]: si toglie il gruppo e si ricrea uguale
T.provider{ name = "DCS", settle = 1,
	list = function(_, u)
		local out, l = {}, try(function() return coalition.getDescentsOnBoard(u:getObjectID()) end)
		for _, d in pairs(type(l) == "table" and l or {}) do
			local n = call(d, "getName") local q = snapshot(group(n) or d)
			local first = (call(group(n) or d, "getUnits") or {})[1]
			if q.name and #q.units > 0 and (not first or call(first, "hasAttribute", "Infantry") ~= false) then q.id = "dcs:" .. q.name out[#out + 1] = q end
		end
		return out
	end,
	take = function(name, load, men)
		local u, g = unit(name), group(load.name)
		if not g then return false end
		log("DCS BEFORE", name, load.name, "aboard " .. tostring((call(u, "getDescentOnBoard"))), "reserved " .. tostring(select(2, call(u, "getDescentOnBoard"))))
		g:destroy()
		load.rest = {}
		for i = #men + 1, #load.units do load.rest[#load.rest + 1] = load.units[i] end
		return true
	end,
	check = function(name, load)                                  -- 1 s dopo: se il gruppo c'e' ancora non si crea il doppione
		local u, l = unit(name), nil
		if u then l = try(function() return coalition.getDescentsOnBoard(u:getObjectID()) end) end
		local n = 0 for _ in pairs(type(l) == "table" and l or {}) do n = n + 1 end
		local still = group(load.name) ~= nil
		log("DCS AFTER", name, load.name, still and "STILL THERE" or "removed", "aboard " .. tostring(u and (call(u, "getDescentOnBoard"))), "reserved " .. tostring(u and select(2, call(u, "getDescentOnBoard"))), "groups listed " .. n)
		if still then return false end
		if #load.rest > 0 then
			local others = false for _, q in ipairs(aboard(name)) do if q.source ~= "script" and q.source ~= "DCS" then others = true end end      -- CTLD e MOOSE scrivono loro il peso totale: non lo si copre
			T.board(name, { name = next_name(load.name), country = load.country, units = load.rest, rest = true, weight = not others and 90 * #load.rest or nil })      -- 90 kg: il soldato di DCS [provato 27/12]
		end
		return true
	end }

-- ciribob CTLD (letti i nomi nella 1.6.1): ctld.inTransitTroops[aereo].troops = { units, groupName, country, side, weight, jtac }
T.provider{ name = "CTLD",
	list = function(name)
		local c = rawget(_G, "ctld") local q = type(c) == "table" and type(c.inTransitTroops) == "table" and c.inTransitTroops[name]
		q = type(q) == "table" and q.troops
		if not q or not q.units or #q.units == 0 then return {} end
		return { { id = "ctld", name = q.groupName, country = q.country, units = q.units, ref = q } }
	end,
	take = function(name, load, men)
		local q, all = load.ref, #load.ref.units
		load.jtac, load.side = q.jtac, q.side
		if #men >= all then ctld.inTransitTroops[name].troops = nil
		else
			local rest = {} for i = #men + 1, all do rest[#rest + 1] = q.units[i] end
			local n = {} for k, v in pairs(q) do n[k] = v end
			n.units, n.groupName, n.weight = rest, next_name(q.groupName), (q.weight or 0) * #rest / all
			ctld.inTransitTroops[name].troops = n
		end
		try(ctld.adaptWeightToCargo, name)                          -- il peso lo corregge chi l'ha messo
		return true
	end,
	landed = function(g, info, load)
		local n = g:getName() table.insert(info.coalition == 1 and ctld.droppedTroopsRED or ctld.droppedTroopsBLUE, n)      -- cosi' si possono riprendere a bordo
		if load.jtac or n:lower():find("jtac") then
			local code = table.remove(ctld.jtacGeneratedLaserCodes, 1) table.insert(ctld.jtacGeneratedLaserCodes, code)
			local start = ctld.JTACStart or ctld.JTACAutoLase
			if start then start(n, code) end
		end
		try(ctld.processCallback, { unit = unit(info.aircraft), unloaded = g, action = "dropped_troops" })
	end }

-- MOOSE Ops.CTLD (letti i nomi nella 2.10.0): istanza.Loaded_Cargo[aereo].Cargo, uomini scritti come gruppi modello. Un carico esce tutto insieme
local moose, taken_over = {}, {}
local names = setmetatable({}, { __mode = "k" })                   -- carico -> nome del gruppo: lo stesso a ogni elenco, se no drop{ load = } non lo ritrova
local function moose_find()
	for k, v in pairs(_G) do if type(v) == "table" and k ~= "CTLD" and rawget(v, "ClassName") == "CTLD" and rawget(v, "Loaded_Cargo") and not moose[v] then T.use(v) end end
end
function T.use(inst, o)
	if not moose[inst] then moose[inst] = true log("MOOSE CTLD", tostring(inst.lid or "?")) end
	if o and o.takeover and not taken_over[inst] then                -- anche se l'istanza e' gia' stata trovata da sola
		taken_over[inst] = true
		local old = inst.CanUnloadAllTroops
		inst.CanUnloadAllTroops = function(self, g, u, loaded, grounded, hover)
			local n = u and u.GetName and u:GetName()
			if n and not grounded and S.types[u:GetTypeName()] then T.drop(n) return false end
			if old then return old(self, g, u, loaded, grounded, hover) end return true
		end
	end
end
T.provider{ name = "MOOSE",
	list = function(name)
		local out = {}
		for inst in pairs(moose) do
			local l = inst.Loaded_Cargo and inst.Loaded_Cargo[name]
			for i, c in pairs(l and l.Cargo or {}) do
				local kind = c:GetType()
				if (kind == CTLD_CARGO.Enum.TROOPS or kind == CTLD_CARGO.Enum.ENGINEERS) and not c:WasDropped() then
					local us, first = {}, nil
					for _, t in pairs(c:GetTemplates() or {}) do
						first = first or t
						for _, m in ipairs((try(_DATABASE.GetGroupTemplate, _DATABASE, t) or {}).units or {}) do us[#us + 1] = { type = m.type } end
					end
					if not names[c] then last_id = last_id + 1 names[c] = (first or c:GetName()) .. "-" .. last_id end
					local n = names[c]
					for k, m in ipairs(us) do m.name = n .. "-" .. k end
					out[#out + 1] = { id = "moose" .. tostring(i), name = n, units = us, whole = true, ref = { inst = inst, cargo = c }, jump = kind == CTLD_CARGO.Enum.TROOPS }      -- i genieri hanno bisogno di CTLD_ENGINEERING
				end
			end
		end
		return out
	end,
	take = function(name, load)
		local inst, c = load.ref.inst, load.ref.cargo local l = inst.Loaded_Cargo[name]
		for k, v in pairs(l.Cargo) do if v == c then c:SetWasDropped(true) table.remove(l.Cargo, k) l.Troopsloaded = math.max(0, (l.Troopsloaded or 0) - (c:GetCratesNeeded() or 0)) break end end
		inst:_UpdateUnitCargoMass(UNIT:FindByName(name))
		return true
	end,
	landed = function(g, info, load)
		local inst, w = load.ref.inst, _DATABASE:AddGroup(g:getName()) local u = UNIT:FindByName(info.aircraft)
		inst.TroopCounter = (inst.TroopCounter or 0) + 1 inst.DroppedTroops[inst.TroopCounter] = w
		if u then inst:__TroopsDeployed(1, u:GetGroup(), u, w, load.ref.cargo:GetType()) end
	end }

-- CSAR: rescued pilots are shown as passengers and never jump. ciribob: csar.inTransitGroups[aereo][gruppo] = { desc }; MOOSE Ops.CSAR: la stessa tabella nell'istanza
T.provider{ name = "CSAR",
	list = function(name)
		local out, seen = {}, {}
		local function look(c) if type(c) == "table" and type(rawget(c, "inTransitGroups")) == "table" and not seen[c] then seen[c] = true
			for k, q in pairs(c.inTransitGroups[name] or {}) do out[#out + 1] = { id = "csar:" .. tostring(k), name = type(q) == "table" and q.desc or tostring(k), units = { { type = "?", name = tostring(k) } }, jump = false } end end end
		look(rawget(_G, "csar"))
		for _, v in pairs(T.csar or {}) do look(v) end               -- OV10_TROOPS.csar = { my_csar }
		return out
	end,
	take = function() return false end }

-- ------------------------------------------------------------------ on the ground
local function ground_table(name, men, late)
	local us = {}
	for i, m in ipairs(men) do us[i] = { type = m.as or m.type, name = m.name, x = m.x, y = m.z, heading = m.heading or 0, skill = S.skill, playerCanDrive = false } end
	return { name = name, task = "Ground Nothing", visible = false, hidden = false, uncontrollable = false, lateActivation = late or nil, start_time = 0, x = us[1].x, y = us[1].y, units = us, tasks = {},
		route = { spans = {}, points = { { x = us[1].x, y = us[1].y, alt = ground(us[1].x, us[1].y), alt_type = "BARO", type = "Turning Point", action = "Off Road", speed = 0, ETA = 0, ETA_locked = true, speed_locked = true, formation_template = "", task = { id = "ComboTask", params = { tasks = {} } } } } } }
end
-- DCS sostituisce in silenzio un gruppo o un'unita' viva quando ne nasce un'altra con lo stesso nome: chi salta prende il primo nome libero, contando anche i lanci in corso
local busy = { g = {}, u = {} }
local function free(n, list, find) while list[n] or find(n) do n = next_name(n) end list[n] = true return n end
local function claim(st)
	local was = st.name st.name = free(was, busy.g, group)
	for _, m in ipairs(st.men) do m.name = free(m.name, busy.u, unit) end
	if st.name ~= was then log("RENAMED", was, st.name, "the name is in use") end
end
local function release(st) busy.g[st.name] = nil for _, m in ipairs(st.men) do busy.u[m.name] = nil end end
local function add_men(country, name, men, late) try(coalition.addGroup, country, Group.Category.GROUND, ground_table(name, men, late)) return group(name) end
local function landed(stick, g, down)
	release(stick)
	if not g then down = {} end                                      -- nessun gruppo = nessuno vivo, qualunque sia il motivo: il server non deve contare uomini che non ci sono
	local info = { aircraft = stick.aircraft, id = stick.load.id, source = stick.source, name = stick.name, country = stick.country, coalition = stick.coalition, road = stick.road, men = stick.men, alive = #down, lost = #stick.men - #down, points = {} }
	for i, m in ipairs(down) do info.points[i] = { x = m.x, y = ground(m.x, m.z), z = m.z } end
	log("LANDED", stick.aircraft, stick.name, "road " .. stick.road, "alive " .. info.alive, "lost " .. info.lost, g and "group created" or "NO GROUP")
	tell(stick.aircraft, string.format("%s: %d on the ground%s", stick.name, info.alive, info.lost > 0 and ", " .. info.lost .. " lost" or ""))
	if S.flag and g then try(trigger.action.setUserFlag, S.flag, (tonumber((try(trigger.misc.getUserFlag, S.flag))) or 0) + 1) end
	if g and stick.provider.landed then local ok, e = pcall(stick.provider.landed, g, info, stick.load) if not ok then log("ERROR", "landed " .. stick.source, e) end end
	report(landings, g, info)
end
local function finish(stick)                                       -- tutti arrivati: se sono gia' il gruppo giusto si lascia stare, altrimenti si rifa' coi nomi e i tipi di prima nei punti d'arrivo
	local down = {}
	for _, m in ipairs(stick.men) do
		if m.stood and not unit(m.name) then m.dead = true log("KILLED ON THE GROUND", m.name) end      -- arrivato vivo e ucciso mentre gli altri scendevano: non si risuscita
		if m.x and not m.dead then if wet(m.x, m.z) then log("IN WATER", m.name) else down[#down + 1] = m end end
	end
	local g = group(stick.name)
	local as_is = g and not stick.rebuild and #down == #stick.men
	if as_is or #down == 0 then if #down == 0 and g then g:destroy() g = nil end return landed(stick, g, down) end
	if g then g:destroy() end
	for _, m in ipairs(down) do m.as = nil end
	later(.5, function()
		local n = add_men(stick.country, stick.name, down)
		if not n then log("ERROR", "group not created, second try", stick.name) busy.g[stick.name] = nil stick.name = free(next_name(stick.name), busy.g, group) n = add_men(stick.country, stick.name, down) end
		later(.5, landed, stick, n, down)
	end)
end
local function arrived(stick, m, x, z) if m.done then return end m.done, m.x, m.z = true, x, z stick.air = stick.air - 1 if stick.air == 0 then finish(stick) end end
local function away(stick, m)                                      -- un uomo fuori
	stick.out = stick.out + 1
	log("EXIT", stick.aircraft, m.name, m.type, "road " .. stick.road, stick.out .. " of " .. #stick.men)
	if stick.out == #stick.men then
		tell(stick.aircraft, stick.name .. ": " .. stick.out .. " away")
		report(exits, { aircraft = stick.aircraft, source = stick.source, name = stick.name, country = stick.country, coalition = stick.coalition, road = stick.road, men = stick.men, id = stick.load.id })
	end
end

-- ------------------------------------------------------------------ road "virtual": the descent is computed, the men appear where they land
local THROW, OPENING, FAST = 1.6, 10, 8                            -- s di volo in avanti, s e m/s della prima parte: 97-110 m a 65 m/s e 80 m persi nei primi 10 s [lancio dell'IA, 28/12]; la formula e' una STIMA
local function landing_point(p, v)
	local x, y, z, t = p.x + v.x * THROW, p.y, p.z + v.z * THROW, 0
	while y > ground(x, z) and t < 900 do
		local dt = 2 local w = try(atmosphere.getWind, { x = x, y = y, z = z }) or { x = 0, z = 0 }
		x, z, y, t = x + w.x * dt, z + w.z * dt, y - (t < OPENING and FAST or S.descent) * dt, t + dt
	end
	return x, z, t
end
local function virtual(stick, men)
	stick.rebuild = true
	for i, m in ipairs(men) do later((i - 1) * S.interval, function()
		local u = unit(stick.aircraft)
		if u then stick.p, stick.v = u:getPoint(), u:getVelocity() end      -- aereo perso: vale l'ultimo punto visto
		local x, z, t = landing_point(stick.p, stick.v)
		away(stick, m) later(t, arrived, stick, m, x, z)
	end) end
end

-- ------------------------------------------------------------------ road "carrier": a short-lived AI aircraft does DCS's own ParatroopersDrop
local helpers = 0
local function flyers(own, x, z, r)                                -- aerei ed elicotteri attorno, di chiunque; quello che lancia per primo
	local out = { unit(own) }
	for side = 0, 2 do for _, cat in ipairs({ Group.Category.AIRPLANE, Group.Category.HELICOPTER }) do for _, g in ipairs(try(coalition.getGroups, side, cat) or {}) do
		for _, o in ipairs(call(g, "getUnits") or {}) do
			local n, p = call(o, "getName") or "", call(o, "getPoint")
			if p and n ~= own and not n:find("^OV10 jump") and (p.x - x) ^ 2 + (p.z - z) ^ 2 < r * r then out[#out + 1] = o end
		end
	end end end
	return out
end
local function too_near(list, q, r) for _, o in ipairs(list) do local p = alive(o) and call(o, "getPoint") if p and (p.x - q.x) ^ 2 + (p.y - q.y) ^ 2 + (p.z - q.z) ^ 2 < r * r then return call(o, "getName") or "?" end end end
local function descend(stick, m, s)                                -- segue l'uomo vero fino a terra
	local o = unit(m.name) local p, t = o and o:getPoint(), timer.getTime()
	if not p then                                                    -- sparito: basso = arrivato, alto = perso
		if s.z < 40 then stick.rebuild = true return arrived(stick, m, s.x, s.zz) end
		m.dead = true log("LOST IN THE AIR", m.name, string.format("%.0f m", s.z)) return arrived(stick, m)
	end
	local z = p.y - ground(p.x, p.z)
	if (call(o, "getLife") or 1) <= 0 then m.dead = true log("KILLED", m.name) return arrived(stick, m) end
	if z < 3 and s.y and math.abs(s.y - p.y) < .3 then m.stood = true return arrived(stick, m, p.x, p.z) end
	if t - s.t0 > 900 then stick.rebuild = true return arrived(stick, m, p.x, p.z) end
	s.x, s.y, s.zz, s.z = p.x, p.y, p.z, z later(.5, descend, stick, m, s)
end
local function carrier(jump, o)
	local u = unit(jump.aircraft) local p, v = u:getPoint(), u:getVelocity()
	local hv = math.sqrt(v.x * v.x + v.z * v.z) local dx, dz = v.x / math.max(hv, 1), v.z / math.max(hv, 1)
	local speed, alt = math.max(45, math.min(85, hv)), p.y - o.below                        -- limiti STIMA: dentro quello che l'IA sa volare
	local x0, z0 = p.x - dx * o.behind, p.z - dz * o.behind
	local x1, z1 = x0 + dx * o.run_in, z0 + dz * o.run_in
	for d = 0, o.run_in + 500, 250 do if alt - ground(x0 + dx * d, z0 + dz * d) < 60 then log("CARRIER", "ground too close") return false end end
	local around = flyers(jump.aircraft, x0, z0, 3000)                -- 3 km: chi puo' arrivare all'appoggio finche' vive. STIMA
	local busy_air = too_near(around, { x = x0, y = alt, z = z0 }, o.near)
	if busy_air then log("CARRIER", "start point occupied by " .. busy_air) return false end
	local ids = {}
	for _, st in ipairs(jump.sticks) do
		for i, m in ipairs(st.men) do
			m.as = not (o.own_types or o.chutes[m.type]) and o.chute_type or nil
			if m.as then st.rebuild = true end
			m.x, m.z = x1 - 2 * i * dz, z1 + 2 * i * dx
		end
		local g = add_men(st.country, st.name, st.men, true)
		if not g then log("CARRIER", "group not created", st.name) return false end
		ids[#ids + 1] = g:getID()
	end
	helpers = helpers + 1
	local name, h = "OV10 jump " .. helpers, math.atan2(dz, dx)
	local function wp(x, z, tasks) return { x = x, y = z, alt = alt, alt_type = "BARO", type = "Turning Point", action = "Turning Point", speed = speed, speed_locked = true, ETA = 0, ETA_locked = tasks ~= nil, properties = { addopt = {} }, formation_template = "", task = { id = "ComboTask", params = { tasks = tasks or {} } } } end
	-- compito e campi come in Scripts/GeneratedTasks di DCS e nelle prove del 28/12
	local drop = { enabled = true, auto = false, id = "ParatroopersDrop", number = 1, params = { groupAttack = false, attackQtyLimit = false, attackQty = 1, attackType = "Carpet", altitude = alt, altitudeEnabled = true, altitudeEdited = true, groupsOnBoard = ids, carpetLength = 500, x = x1, y = z1, scriptFileName = "" } }
	try(coalition.addGroup, jump.country, Group.Category.AIRPLANE, {
		name = name, task = "Transport", tasks = {}, uncontrolled = false, hidden = true, hiddenOnMFD = true, hiddenOnPlanner = true, communication = false, radioSet = false, frequency = 251, modulation = 0, start_time = 0, x = x0, y = z0,
		units = { { type = o.carrier, name = name .. "-1", x = x0, y = z0, alt = alt, alt_type = "BARO", speed = speed, heading = h, psi = -h, skill = "High", livery_id = "", onboard_num = "010", callsign = { 1, 1, 1, name = "Enfield11" },
			payload = { pylons = {}, fuel = 300, flare = 0, chaff = 0, gun = 0 } } },
		route = { points = { wp(x0, z0, { drop }), wp(x1 + dx * 12000, z1 + dz * 12000) } } })
	local c = group(name)
	if not c then log("CARRIER", "aircraft not created", o.carrier) return false end
	log("CARRIER", name, o.carrier, string.format("run-in %.0f m", o.run_in), string.format("behind %.0f m", o.behind), string.format("%.0f m/s", speed), "groups " .. #ids)
	later(.3, function()                                             -- comandi dati subito dopo la nascita possono andare persi
		local k = call(c, "getController") if not k then return end
		for _, n in ipairs({ "SetInvisible", "SetImmortal" }) do call(k, "setCommand", { id = n, params = { value = true } }) end
		call(k, "setOption", 0, 4) call(k, "setOption", 7, true)      -- armi ferme, radio muta [AI.Option.Air.id.ROE, SILENCE]
	end)
	local limit, closed = timer.getTime() + o.run_in / speed + o.patience, false
	local function gone(why) if alive(c) then c:destroy() end log("CARRIER", name, "removed", why) end
	later(o.run_in / speed + o.patience + o.linger + 30, function() if alive(c) then gone("SAFETY TIMEOUT") end end)      -- qualunque cosa succeda, l'appoggio non resta in giro
	local function clash() local h1 = alive(c) and (call(c, "getUnits") or {})[1] local q = h1 and call(h1, "getPoint") return q and too_near(around, q, o.near) end
	local function close(inside, why)                                -- fine dell'aereo d'appoggio: chi e' ancora dentro passa alla discesa calcolata
		if closed then return end closed = true
		if inside > 0 then log("CARRIER", name, "FAILED: " .. inside .. " men not out", why, "road virtual") end
		local stop = timer.getTime() + (inside > 0 and 0 or o.linger)      -- con uomini ancora dentro via subito: non deve lanciarli dopo
		local function wait() local n = clash() if n or timer.getTime() >= stop or not alive(c) then return gone(n and "too close to " .. n or "done") end later(.2, wait) end
		wait()
		for _, st in ipairs(jump.sticks) do
			local left = {} for _, m in ipairs(st.men) do if not m.out then m.out = true left[#left + 1] = m end end
			if #left == #st.men then local g = group(st.name) if g then g:destroy() end end      -- nessuno e' uscito: via il gruppo in attesa, se no resterebbe il doppione
			if #left > 0 then if #left == #st.men then st.road = "virtual" end virtual(st, left) end
		end
	end
	local function look()                                            -- quanti sono ancora dentro
		local t, inside = timer.getTime(), 0
		for _, st in ipairs(jump.sticks) do for _, m in ipairs(st.men) do if not m.out then
			local a = unit(m.name) local q = a and call(a, "isActive") ~= false and a:getPoint()
			local z = q and q.y - ground(q.x, q.z)
			if z and z > 10 then
				m.out = true
				local w = unit(jump.aircraft) local pw = w and w:getPoint()
				log("OUT", m.name, m.as or m.type, string.format("%.2f s after the light", t - jump.t), string.format("%.0f m up", z), pw and string.format("%.0f m from the aircraft", math.sqrt((q.x - pw.x) ^ 2 + (q.y - pw.y) ^ 2 + (q.z - pw.z) ^ 2)) or "-")
				away(st, m) descend(st, m, { t0 = t, x = q.x, zz = q.z, z = z })
			else inside = inside + 1 end
		end end end
		return inside
	end
	local function watch()
		local ok, inside = pcall(look)
		if not ok then log("ERROR", "carrier", inside) return close(1, "script error") end
		local n = clash()
		if inside > 0 and not n and timer.getTime() < limit and alive(c) then return later(.2, watch) end
		close(inside, n and "too close to " .. n or alive(c) and "helper alive" or "helper gone")
	end
	watch()
	return true
end

-- ------------------------------------------------------------------ the jump
local function kias(u)                                             -- l'indicata vera ce l'ha solo l'abitacolo: qui si ricava da velocita', vento, temperatura e pressione
	local p, v = u:getPoint(), u:getVelocity() local w = try(atmosphere.getWind, p) or { x = 0, y = 0, z = 0 }
	local tk, pa = try(atmosphere.getTemperatureAndPressure, p) local k = tk and pa and pa / (287.05 * tk) / 1.225 or 1
	return math.sqrt(((v.x - w.x) ^ 2 + (v.y - w.y) ^ 2 + (v.z - w.z) ^ 2) * k) * 1.943844
end
function T.drop(name, o)
	name = key(name)
	local ask = {} for k, v in pairs(o or {}) do ask[k] = v end o = fill(ask)      -- la tabella di chi chiama non si tocca
	local function no(why, text) log("REFUSED", name, why) tell(name, text) return false, why end
	local u = unit(name)
	if not u then return no("no aircraft", "") end
	local p, conf = u:getPoint(), S.types[call(u, "getTypeName")] or {}
	local agl = p.y - ground(p.x, p.z)
	if conf.door and draw(u, conf.door) < .5 then return no("door", "Cannot jump: the cargo door must be removed on the ground") end
	if agl < 10 or call(u, "inAir") == false then return no("ground", "Cannot jump: aircraft on the ground") end
	local loads = {}
	for _, q in ipairs(aboard(name)) do if q.jump and (not o.load or q.name == o.load) then loads[#loads + 1] = q end end
	if #loads == 0 then return no("nobody", "No paratroopers aboard") end
	local k, ft = kias(u), agl / .3048
	local low, fast = ft < S.agl_min, k > S.kias_max
	if low or fast then
		local text = (low and string.format("%.0f ft above the ground, static line minimum %d ft. ", ft, S.agl_min) or "") .. (fast and string.format("%.0f KIAS, never drop above %d KIAS", k, S.kias_max) or "")
		if o.strict then return no("limits", "Cannot jump: " .. text) end
		log("ADVICE", name, string.format("%.0f ft", ft), string.format("%.0f KIAS", k)) tell(name, "WARNING: " .. text)
	end
	local jump = { aircraft = name, country = country_of(u), t = timer.getTime(), sticks = {} } local left, settle = o.count or o.stick, 0
	for _, q in ipairs(loads) do if left > 0 then
		local men = {}
		for i, m in ipairs(q.units) do if q.whole or i <= left then men[#men + 1] = { type = m.type, name = m.name } end end
		local ok, done = pcall(q.provider.take, name, q, men)
		if ok and done then
			left = left - #men settle = math.max(settle, q.settle or q.provider.settle or 0)
			jump.sticks[#jump.sticks + 1] = { aircraft = name, name = q.name, load = q, provider = q.provider, source = q.source, country = q.country or jump.country, coalition = call(u, "getCoalition") or 2, men = men, air = #men, out = 0, road = "carrier", p = p, v = u:getVelocity() }
		else log("ERROR", "take " .. q.source, tostring(done)) end
	end end
	if #jump.sticks == 0 then return no("not released", "The men could not leave the aircraft") end
	log("JUMP", name, #jump.sticks .. " groups", string.format("%.0f ft", ft), string.format("%.0f KIAS", k), "road " .. o.road)
	later(settle, function()
		for i = #jump.sticks, 1, -1 do local st = jump.sticks[i]
			if st.provider.check then local ok, r = pcall(st.provider.check, name, st.load) if not (ok and r) then log("ERROR", "still aboard, not dropped", st.name, ok and "" or r) tell(name, st.name .. " cannot leave the aircraft") table.remove(jump.sticks, i) end end
		end
		if #jump.sticks == 0 then return end
		for _, st in ipairs(jump.sticks) do claim(st) end
		local flying = unit(name) ~= nil local ok, done
		if o.road ~= "virtual" and flying then ok, done = pcall(carrier, jump, o) if not ok then log("ERROR", "carrier", done) end end
		if ok and done then return end
		for _, st in ipairs(jump.sticks) do
			local g = group(st.name) if g then g:destroy() end           -- resto di una strada "carrier" partita a meta'
			for _, m in ipairs(st.men) do m.as = nil end
			st.road = "virtual" virtual(st, st.men)
		end
	end)
	return true
end

-- parked: the men on our own list get out behind the aircraft. Serve anche al resto di una squadra di DCS: per DCS quegli uomini non sono piu' a bordo e Disembark non li vede
function T.unload(name, id, only_rest)
	name = key(name)
	local u = unit(name) if not u then return false, "no aircraft" end
	local p, v = u:getPoint(), u:getVelocity()
	if p.y - ground(p.x, p.z) > 10 or v.x * v.x + v.z * v.z > 1 then tell(name, "Unloading: only when parked") return false, "flying" end
	local a = (call(u, "getPosition") or {}).x or { x = 1, z = 0 } local h, n = math.atan2(a.z, a.x), 0
	local ids = {} for _, q in ipairs(ledger[name] or {}) do if (not id or q.id == id) and (not only_rest or q.rest) then ids[#ids + 1] = q end end
	for _, q in ipairs(ids) do
		local st = { aircraft = name, name = q.name, load = { id = q.id }, provider = {}, source = "script", country = q.country or country_of(u), coalition = call(u, "getCoalition") or 2, men = {}, road = "ground", rebuild = true }
		for i, m in ipairs(q.units) do local d = 9 + 1.5 * (n + i) st.men[i] = { type = m.type, name = m.name, x = p.x - math.cos(h) * d, z = p.z - math.sin(h) * d } end      -- 9 m dietro l'origine e uno ogni 1.5 m: STIMA
		local g = q.gid and group(q.name) if g and call(g, "getID") == q.gid then g:destroy() end
		n = n + #st.men leave(name, q.id) claim(st) finish(st)
	end
	if n == 0 then tell(name, "Nobody to unload here. Men boarded with Airborne Troops or CTLD: use their own menu") return false, "nobody" end
	return true
end

-- ------------------------------------------------------------------ pilot: cockpit light and F10 menu
local function who(name)
	local r = {}
	for _, q in ipairs(aboard(name)) do r[#r + 1] = string.format("%s: %d %s", q.name, #q.units, q.jump and "ready to jump" or "passenger") end
	return #r > 0 and table.concat(r, "\n") or "Nobody aboard"
end
local pilots = {}                                                  -- aereo -> { conf, id del gruppo, menu, segnale }
local function menu_for(name, q)
	if not S.menu or not q.id then return end
	if q.menu then try(missionCommands.removeItemForGroup, q.id, q.menu) end
	q.menu = try(missionCommands.addSubMenuForGroup, q.id, "Paradrop (" .. name .. ")")
	try(missionCommands.addCommandForGroup, q.id, "Who is aboard", q.menu, function() tell(name, who(name)) end)
	try(missionCommands.addCommandForGroup, q.id, "JUMP, JUMP, JUMP", q.menu, function() T.drop(name) end)
	try(missionCommands.addCommandForGroup, q.id, "Parked: the men left over get out", q.menu, function() T.unload(name, nil, true) end)
end
local function scan()
	moose_find()
	for side = 0, 2 do for _, u in ipairs(try(coalition.getPlayers, side) or {}) do
		local name, conf = call(u, "getName"), S.types[call(u, "getTypeName")]
		if name and conf and not pilots[name] then
			local g = call(u, "getGroup") pilots[name] = { conf = conf, id = g and call(g, "getID"), light = 0 }
			menu_for(name, pilots[name]) log("PILOT", name, call(u, "getTypeName"))
		end
	end end
	later(5, scan)
end
-- la luce arriva dalla DLL con un argomento in rete, 438; finche' non si sa se DCS da' alla missione un argomento che il modello non anima [DCS?], la DLL lo ripete nel 437: 1 smontato, 0.75 smontato e verde
local function light(u, conf)
	local a, d = draw(u, conf.signal), draw(u, conf.door)
	if d > .6 and d < .9 then return 1, a, d end
	return a > .9 and 1 or a > .4 and a < .6 and .5 or 0, a, d
end
local function poll()
	for name, q in pairs(pilots) do
		local u = q.conf.signal and unit(name)
		if u then
			local s, a, d = light(u, q.conf)
			if s ~= q.seen then q.seen = s                                -- deve restare uguale due volte di fila: in rete il valore sfuma da 0 a 1
			elseif s ~= q.light then
				q.light = s log("LIGHT", name, s == 1 and "JUMP" or s == .5 and "READY" or "off", string.format("arg %d = %.2f", q.conf.signal, a), string.format("arg %s = %.2f", tostring(q.conf.door), d))
				if s == 1 then T.drop(name) elseif s == .5 then tell(name, who(name)) end
			end
		end
	end
	later(.2, poll)
end
local handler = {}
function handler:onEvent(e)                                        -- aereo nuovo con lo stesso nome: vuoto, e il menu si rifa'
	if e.id ~= world.event.S_EVENT_BIRTH then return end
	local n = e.initiator and call(e.initiator, "getName")
	if not n then return end
	if pilots[n] then if pilots[n].menu then try(missionCommands.removeItemForGroup, pilots[n].id, pilots[n].menu) end pilots[n] = nil end
	local keep = {} for _, q in ipairs(ledger[n] or {}) do if q.t >= (e.time or timer.getTime()) - .01 then keep[#keep + 1] = q end end      -- chi il server ha imbarcato in questo stesso evento resta: l'ordine degli ascoltatori non e' garantito
	ledger[n] = #keep > 0 and keep or nil
end
world.addEventHandler(handler)
scan() poll()
log("READY", "stick " .. S.stick, "road " .. S.road, "carrier " .. S.carrier)
