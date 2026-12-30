"""Prova di mod/OV-10D/Missions/OV10_troops.lua in un mondo finto, con la lua.dll di DCS: le due strade, i guasti dell'aereo d'appoggio, gli uomini di DCS, di CTLD, di MOOSE e di uno script qualunque.
Dice che la logica regge (nessuno perso, nessun doppione, stessi nomi e tipi), NON che DCS si comporti cosi'. Uso: python tools/check_troops.py"""
import sys
from dcs_lua import run, MOD
F = (MOD / "Missions/OV10_troops.lua").as_posix()
out = run(r'''
local function mondo(o)
	o = o or {}
	local W = { t = 0, log = {}, prog = {}, gruppi = {}, testi = {}, flag = {}, peso = {}, bordo = {}, arg = { [437] = 1, [438] = 0 }, voci = {}, suolo = 20, quota = 420, v = 65, aerei = {}, ias = 1 }
	local ME = { pcall = pcall, pairs = pairs, ipairs = ipairs, tostring = tostring, tonumber = tonumber, type = type, string = string, table = table, math = math, select = select, assert = assert, error = error, rawget = rawget, setmetatable = setmetatable }
	ME._G = ME; W.ME = ME
	ME.env = { info = function(s) W.log[#W.log + 1] = s end }
	ME.timer = { getTime = function() return W.t end, scheduleFunction = function(f, a, t) assert(type(t) == 'number') if t <= W.t then return end W.prog[#W.prog + 1] = { f, a, t } end }
	ME.land = { getHeight = function(p) assert(p.x and p.y) return W.suolo end, getSurfaceType = function(p) return o.acqua and o.acqua(p) and 3 or 1 end }
	ME.atmosphere = { getWind = function() return { x = 0, y = 0, z = 2 } end, getTemperatureAndPressure = function() return 288, 101325 end }
	ME.world = { event = { S_EVENT_BIRTH = 15 }, addEventHandler = function(h) W.h = h end }
	-- uomini e aerei
	local function uomo(g, u)
		local m = { nome = u.name, tipo = u.type, x = u.x, y = W.suolo, z = u.y, vivo = true, attivo = not g.dopo, g = g }
		function m:isExist() return m.vivo end
		function m:getName() return m.nome end function m:getTypeName() return m.tipo end function m:getCountry() return g.paese end function m:getPoint() assert(m.vivo) return { x = m.x, y = m.y, z = m.z } end
		function m:isActive() return m.attivo end function m:getLife() return 1 end function m:hasAttribute(a) return a == 'Infantry' end
		return m
	end
	local id = 100
	function W.gruppo(paese, t, tutti)
		id = id + 1 local g = { nome = t.name, paese = paese, dopo = t.lateActivation, vivo = true, id = id, u = {} }
		for _, u in ipairs(t.units) do for _, q in pairs(W.gruppi) do for _, m in ipairs(q.vivo and q.u or {}) do assert(not (m.vivo and m.nome == u.name), 'nome doppio ' .. u.name) end end g.u[#g.u + 1] = uomo(g, u) end
		function g:isExist() return g.vivo and #g:getUnits() > 0 end function g:getName() return g.nome end function g:getID() return g.id end
		function g:getUnits() local r = {} for _, m in ipairs(g.u) do if m.vivo then r[#r + 1] = m end end return r end
		function g:destroy() if o.tenace and W.bordo[g.nome] then return end g.vivo = false W.bordo[g.nome] = nil for _, m in ipairs(g.u) do m.vivo = false end end
		assert(not (W.gruppi[t.name] and W.gruppi[t.name]:isExist()), 'gruppo doppio ' .. t.name) W.gruppi[t.name] = g return g
	end
	ME.Group = { Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND = 2 }, getByName = function(n) local g = W.gruppi[n] or W.aerei[n] return g and g:isExist() and g or nil end }
	ME.coalition = { getPlayers = function(l) local r = {} for _, a in pairs(W.mezzi) do if l == 2 and a.vivo then r[#r + 1] = a end end return r end,
		getGroups = function(l, c) local r = {} if l == 2 and c == 0 then for _, a in pairs(W.mezzi) do if a.vivo then r[#r + 1] = { getUnits = function() return { a } end } end end for n, a in pairs(W.aerei) do if a.vivo then r[#r + 1] = a end end end return r end,
		getDescentsOnBoard = function(i) local r = {} if i == 55 then for n in pairs(W.bordo) do r[#r + 1] = W.gruppi[n] end end return r end,
		addGroup = function(p, c, t)
			assert(p == 2, 'paese ' .. tostring(p))
			if c == 2 and o.rifiuta and not t.lateActivation then return end
			if c == 2 then for _, u in ipairs(t.units) do assert(u.x and u.y and u.type and u.type ~= '?' and u.name) end W.gruppo(p, t) return end
			assert(c == 0) local d = t.route.points[1].task.params.tasks[1].params assert(d.x and d.y and #d.groupsOnBoard > 0 and d.altitude < W.quota)
			if o.guasto == 'tipo' then return end
			local a = { vivo = true, t0 = W.t, tipo = t.units[1].type, d = d, run = math.sqrt((d.x - t.x) ^ 2 + (d.y - t.y) ^ 2) / t.units[1].speed }
			function a:isExist() return a.vivo end function a:destroy() a.vivo = false end a.x0, a.vel, a.alt = t.x, t.units[1].speed, d.altitude
			function a:getUnits() return { { getName = function() return t.units[1].name end, getPoint = function() return { x = a.x0 + a.vel * (W.t - a.t0), y = a.alt, z = t.y } end } } end function a:getController() return { setCommand = function() end, setOption = function() end } end
			W.aerei[t.name] = a W.ultimo = a
		end }
	W.mezzi = {}
	function W.aereo(nome, id, dx, dy, dz)                           -- un altro aereo, a dx dy dz dal primo
		local a = { vivo = true, dx = dx or 0, dy = dy or 0, dz = dz or 0 } W.mezzi[nome] = a
		function a:isExist() return a.vivo end function a:getName() return nome end function a:getTypeName() return 'OV-10D-Open' end function a:getPoint() return { x = W.v * W.t + a.dx, y = W.quota + a.dy, z = a.dz } end
		function a:getPosition() return { x = { x = 1, y = 0, z = 0 } } end function a:getVelocity() return { x = W.v, y = 0, z = 0 } end function a:getCountry() return 2 end function a:getCoalition() return 2 end function a:inAir() return W.quota > 25 end function a:getObjectID() return id end
		function a:getGroup() return { getID = function() return id end } end function a:getDescentOnBoard() local n = 0 if id == 55 then for _ in pairs(W.bordo) do n = n + 3 end end return n, 0 end function a:getDrawArgumentValue(n) return W.arg[n] or 0 end
		return a
	end
	W.P = W.aereo('P', 55)
	ME.Unit = { getByName = function(n) if W.mezzi[n] then return W.mezzi[n].vivo and W.mezzi[n] or nil end for _, g in pairs(W.gruppi) do for _, m in ipairs(g.u) do if m.vivo and m.nome == n then return m end end end end }
	ME.trigger = { action = { outTextForGroup = function(_, s) W.testi[#W.testi + 1] = s end, setUserFlag = function(f, v) W.flag[f] = v end, setUnitInternalCargo = function(n, kg) W.peso[n] = kg end }, misc = { getUserFlag = function(f) return W.flag[f] or 0 end } }
	ME.missionCommands = { addSubMenuForGroup = function(_, n) return { n } end, addCommandForGroup = function(_, n, _, f) W.voci[n] = f end, removeItemForGroup = function() end }
	if o.prima then o.prima(ME, W) end
	W.carica = function() local c = assert(loadfile(F)) setfenv(c, ME) c() end W.carica() W.T = ME.OV10_TROOPS
	function W.vai(s) for _ = 1, math.floor(s / .1 + .5) do W.t = W.t + .1
		for _, a in pairs(W.aerei) do if a.vivo and not a.fatto and W.t - a.t0 > a.run then a.fatto = true local k = 0
			for _, i in ipairs(a.d.groupsOnBoard) do for _, g in pairs(W.gruppi) do if g.id == i and g.vivo then for _, m in ipairs(g.u) do k = k + 1
				if o.guasto == 'spariti' then m.vivo = false elseif o.guasto == 'niente' or (o.guasto == 'meta' and k > 1) then else m.cade, m.attivo, m.x, m.y = true, true, W.v * W.t, W.quota - 25 end end end end end end end
		for _, g in pairs(W.gruppi) do for _, m in ipairs(g.u) do if m.cade and m.vivo then m.y = math.max(W.suolo, m.y - (o.cade or 4.3) * .1) if m.y == W.suolo then m.cade = false end end end end
		for i = #W.prog, 1, -1 do local p = W.prog[i] if W.t >= p[3] - 1e-9 then table.remove(W.prog, i) p[1](p[2], W.t) end end end end
	function W.a_terra() local n, nomi = 0, {} for _, g in pairs(W.gruppi) do if g:isExist() and not W.bordo[g.nome] then for _, m in ipairs(g:getUnits()) do if m.y - W.suolo < 1 and (m.attivo) then n = n + 1 nomi[#nomi + 1] = g.nome .. '/' .. m.nome .. '/' .. m.tipo end end end end table.sort(nomi) return n, table.concat(nomi, ' ') end
	function W.dice(s) return table.concat(W.log, '\n'):find(s, 1, true) ~= nil end
	function W.verde() W.arg[438] = 1 W.vai(1) W.arg[438] = 0 end
	return W
end
local errori_attesi = 0
local function ok(c, W, ...) local e = {} for _, r in ipairs(W.log) do if r:find('|ERROR|', 1, true) then e[#e + 1] = r end end local pulito = #e == errori_attesi errori_attesi = 0
	if W.t > 60 then for n, a in pairs(W.aerei) do if a.vivo then pulito = false e[#e + 1] = 'aereo d\'appoggio rimasto: ' .. n end end end      -- in ogni prova, non solo in quelle che lo chiedono
	 print(c and pulito and 'ok  ' or 'ERR ', ...) if not pulito then print('     ', table.concat(e, ' ## ')) end end
local function tre(a, b, c) return { { type = a or 'Soldier M4', name = 'a1' }, { type = b or 'Soldier M4', name = 'a2' }, { type = c or 'Soldier M4', name = 'a3' } } end
local function sali(W, nome, n, tipo) local us = {} for i = 1, n do us[i] = { type = tipo or 'Soldier M4', name = nome .. '-' .. i, x = 0, y = 0 } end W.gruppo(2, { name = nome, units = us }) W.bordo[nome] = true end
local n, q, W, info

W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre(), weight = 300 }); W.vai(1); local p0 = W.peso.P; W.verde(); W.vai(150); n, q = W.a_terra()
ok(n == 3 and q == 'Alpha/a1/Soldier M4 Alpha/a2/Soldier M4 Alpha/a3/Soldier M4' and p0 == 300 and W.peso.P == 0 and W.dice('road carrier|alive 3') and not W.ultimo.vivo and W.ultimo.tipo == 'OV-10D-Jump', W, 'uomini virtuali, luce verde, aereo d\'appoggio: stessi tre a terra, peso tolto, appoggio rimosso', n, q)
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre('Soldier M249', 'Soldier M4', 'Paratrooper RPG-16') }); W.T.on_landed(function(g, i) info = i assert(g) end); W.vai(1); W.verde(); W.vai(20); local m = W.gruppi.Alpha.u[1].tipo; W.vai(130); n, q = W.a_terra()
ok(m == 'Soldier M4' and n == 3 and q:find('a1/Soldier M249') and q:find('a3/Paratrooper RPG%-16', 1) and info.alive == 3 and info.source == 'script' and W.peso.P == nil, W, 'tipi misti: scendono con la calotta di DCS e a terra tornano se stessi; peso mai toccato', m, q)
for _, g in ipairs({ 'tipo', 'niente', 'spariti', 'meta' }) do W = mondo({ guasto = g }); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.verde(); W.vai(200); n, q = W.a_terra(); ok(n == 3 and q:find('^Alpha/a1/Soldier M4 Alpha/a2/Soldier M4 Alpha/a3/Soldier M4$'), W, 'appoggio guasto (' .. g .. '): si ripiega e arrivano in tre, una volta sola', n, q) end
W = mondo(); W.T.set({ road = 'virtual' }); W.T.board('P', { name = 'Alpha', country = 2, units = tre('Soldier RPG') }); W.vai(1); W.verde(); W.vai(150); n, q = W.a_terra(); ok(n == 3 and not W.ultimo and q:find('a1/Soldier RPG') and W.dice('road virtual|alive 3'), W, 'strada calcolata', q)
W = mondo(); sali(W, 'Bravo', 3, 'Infantry AK'); W.vai(1); W.verde(); W.vai(150); n, q = W.a_terra(); ok(n == 3 and q == 'Bravo/Bravo-1/Infantry AK Bravo/Bravo-2/Infantry AK Bravo/Bravo-3/Infantry AK' and next(W.bordo) == nil and W.dice('removed'), W, 'uomini saliti dal menu di DCS', q)
W = mondo({ tenace = true }); sali(W, 'Bravo', 3); W.vai(1); errori_attesi = 1; W.verde(); W.vai(150); ok(W.bordo.Bravo and not W.ultimo and W.dice('STILL THERE'), W, 'DCS non lascia andare il gruppo: nessun doppione, restano a bordo')
W = mondo(); sali(W, 'Bravo', 5); W.vai(1); W.verde(); W.vai(150); n, q = W.a_terra(); local l = W.T.aboard('P'); ok(n == 3 and #l == 1 and #l[1].units == 2 and W.peso.P == 180, W, 'cinque a bordo: ne saltano tre, due restano col loro peso', n, #l); W.verde(); W.vai(150); n, q = W.a_terra(); ok(n == 5 and W.peso.P == 0 and q:find('Bravo %-2/Bravo%-5'), W, 'gli altri due al passaggio dopo', q)
W = mondo(); W.arg[437] = 0; W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.verde(); W.vai(60); local b, r = W.T.drop('P'); ok(W.a_terra() == 0 and b == false and r == 'door' and #W.T.aboard('P') == 1 and not W.ultimo, W, 'portellone montato: nessuno esce', r)
W = mondo(); W.quota = 21; W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); b, r = W.T.drop('P'); ok(r == 'ground', W, 'a terra', r); W.quota = 150; W.v = 80; W.T.set({ strict = true }); b, r = W.T.drop('P'); ok(r == 'limits', W, 'strict: fuori dai limiti si rifiuta', r); W.T.set({ strict = false }); b = W.T.drop('P'); ok(b == true and W.dice('ADVICE'), W, 'di norma solo un avviso')
W = mondo(); b, r = W.T.drop('P'); ok(r == 'nobody', W, 'nessuno a bordo', r)
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.arg[437] = .75; W.vai(1); ok(W.dice('LIGHT|P|JUMP') and W.dice('JUMP|P|1 groups'), W, 'la luce letta anche dal 437 a 0.75')
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.voci['JUMP, JUMP, JUMP'](); W.vai(150); ok(W.a_terra() == 3, W, 'dal menu F10')
W = mondo({ acqua = function() return true end }); W.T.on_landed(function(g, i) info = i assert(g == nil) end); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.verde(); W.vai(150); ok(W.a_terra() == 0 and info.lost == 3, W, 'tutti in acqua: persi, e il server lo sa')
W = mondo(); W.T.set({ road = 'virtual' }); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.verde(); W.vai(2); W.P.vivo = false; W.vai(150); ok(W.a_terra() == 3, W, 'aereo perso a meta\' del lancio: gli uomini arrivano lo stesso')
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.h:onEvent({ id = 15, initiator = W.P }); ok(#W.T.aboard('P') == 0, W, 'aereo rinato: vuoto')
W.carica(); ok(W.log[#W.log] == 'OV10TROOPS|ALREADY LOADED', W, 'caricato due volte')
-- CTLD finto: solo i nomi che lo script usa
local chiamate
local function ctld(ME, W) chiamate = {} ME.ctld = { inTransitTroops = { P = { troops = { units = { { type = 'Soldier M4', name = 'Dropped 1', unitId = 1 }, { type = 'Soldier M4', name = 'Dropped 2', unitId = 2 }, { type = 'Soldier M249', name = 'Dropped 3', unitId = 3 }, { type = 'Soldier M249', name = 'Dropped 4', unitId = 4 } }, groupName = 'Dropped JTAC Group 1', country = 2, side = 2, weight = 480, jtac = true } } },
	droppedTroopsBLUE = {}, droppedTroopsRED = {}, jtacGeneratedLaserCodes = { 1688, 1687 }, adaptWeightToCargo = function(u) local t = ME.ctld.inTransitTroops[u].troops ME.trigger.action.setUnitInternalCargo(u, t and t.weight or 0) end, processCallback = function(a) assert(a.unit and a.unloaded and a.action == 'dropped_troops') chiamate[#chiamate + 1] = a end, JTACStart = function(n, c) chiamate.jtac = n .. c end } end
W = mondo({ prima = ctld }); W.vai(1); W.verde(); W.vai(150); n, q = W.a_terra(); local c = W.ME.ctld; ok(n == 3 and #c.inTransitTroops.P.troops.units == 1 and W.peso.P == 120 and c.droppedTroopsBLUE[1] == 'Dropped JTAC Group 1' and #chiamate == 1 and chiamate.jtac == 'Dropped JTAC Group 11688', W, 'CTLD di ciribob: tabelle, peso, JTAC e richiamo', n, W.peso.P)
W = mondo({ prima = ctld }); W.T.set({ stick = 6 }); W.vai(1); W.verde(); W.vai(150); ok(W.a_terra() == 4 and W.ME.ctld.inTransitTroops.P.troops == nil and W.peso.P == 0, W, 'CTLD: fila intera')
-- MOOSE finto
local ev = {}
local function moose(ME, W)
	ME.CTLD_CARGO = { Enum = { TROOPS = 'Troops', ENGINEERS = 'Engineers', CRATE = 'Crate' } } ME.UNIT = { FindByName = function(_, n) return { GetName = function() return n end, GetGroup = function() return 'G' end, GetTypeName = function() return 'OV-10D-Open' end } end }
	ME._DATABASE = { GetGroupTemplate = function(_, n) assert(n == 'Recon') return { units = { { type = 'Soldier M4' }, { type = 'Soldier M4' }, { type = 'Soldier M249' } } } end, AddGroup = function(_, n) return { nome = n } end }
	local function carico(tipo) local d = false return { GetType = function() return tipo end, WasDropped = function() return d end, SetWasDropped = function() d = true end, GetTemplates = function() return { 'Recon' } end, GetName = function() return 'Recon (3)' end, GetCratesNeeded = function() return 3 end } end
	ME.mio = { ClassName = 'CTLD', lid = 'CTLD |', TroopCounter = 4, DroppedTroops = {}, Loaded_Cargo = { P = { Troopsloaded = 3, Cratesloaded = 1, Cargo = { carico('Crate'), carico('Troops') } } }, _UpdateUnitCargoMass = function(s, u) s.pesato = u:GetName() end, __TroopsDeployed = function(_, dt, g, u, w, k) ev = { dt, g, w.nome, k } end } end
W = mondo({ prima = moose }); W.vai(1); W.verde(); W.vai(150); n, q = W.a_terra(); c = W.ME.mio; ok(n == 3 and q:find('Soldier M249') and c.Loaded_Cargo.P.Troopsloaded == 0 and #c.Loaded_Cargo.P.Cargo == 1 and c.pesato == 'P' and c.DroppedTroops[5].nome == ev[3] and ev[4] == 'Troops', W, 'MOOSE CTLD: trovato da solo, tabelle ed evento', q)
W = mondo({ prima = moose }); W.T.use(W.ME.mio); W.vai(1); W.T.set({ stick = 1 }); W.verde(); W.vai(150); ok(W.a_terra() == 3, W, 'MOOSE: un carico esce tutto insieme')
W = mondo({ prima = function(ME) ME.csar = { inTransitGroups = { P = { g1 = { desc = 'Pilot Rossi' } } } } end }); W.vai(1); b, r = W.T.drop('P'); ok(r == 'nobody' and #W.T.aboard('P') == 1, W, 'CSAR: i soccorsi restano a bordo', r)
W = mondo(); W.T.provider({ name = 'rotto', list = function() error('x') end, take = function() end }); local mie = { { id = 1, name = 'Srv', country = 2, units = tre() } }; W.T.provider({ name = 'server', list = function() return mie end, take = function() mie = {} return true end, landed = function(g, i) info = i end }); errori_attesi = 1; W.vai(1); W.verde(); W.vai(150); ok(W.a_terra() == 3 and info.source == 'server', W, 'script del server, e uno rotto che non ferma gli altri')
W = mondo(); W.T.provider({ name = 'server', list = function() return { { id = 1, name = 'Srv', country = 2, units = tre() } } end, take = function() return false end }); errori_attesi = 1; W.vai(1); W.verde(); W.vai(150); ok(W.a_terra() == 0 and not W.ultimo, W, 'il server non li lascia: nessun doppione')
-- due aerei, nomi gia' in uso, uomini persi, traffico vicino all'appoggio, API
W = mondo(); W.aereo('Q', 56, 0, 0, 400); for _, a in ipairs({ 'P', 'Q' }) do W.T.board(a, { name = 'Alpha', country = 2, units = tre() }) end; W.vai(6); W.verde(); W.vai(150); n, q = W.a_terra(); ok(n == 6 and q == 'Alpha -2/a1 -2/Soldier M4 Alpha -2/a2 -2/Soldier M4 Alpha -2/a3 -2/Soldier M4 Alpha/a1/Soldier M4 Alpha/a2/Soldier M4 Alpha/a3/Soldier M4', W, 'due aerei insieme, stessi nomi: sei uomini, due gruppi', n, q)
W = mondo(); W.T.set({ road = 'virtual' }); W.aereo('Q', 56, 0, 0, 400); for _, a in ipairs({ 'P', 'Q' }) do W.T.board(a, { name = 'Alpha', country = 2, units = tre() }) end; W.vai(6); W.verde(); W.vai(150); n = W.a_terra(); ok(n == 6, W, 'lo stesso con la discesa calcolata: il nome e\' riservato anche se il gruppo non c\'e\' ancora', n)
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.gruppo(2, { name = 'Alpha', units = { { type = 'Soldier M4', name = 'a1', x = 0, y = 0 } } }); W.vai(1); W.T.on_landed(function(g, i) info = i end); W.verde(); W.vai(150); n, q = W.a_terra(); ok(n == 4 and info.name == 'Alpha -2' and W.dice('RENAMED|Alpha|Alpha -2'), W, 'il nome e\' di un gruppo vivo: non lo si sostituisce', n, q)
W = mondo(); sali(W, 'Bravo', 3); W.bordo = {}; local mio = W.T.board(W.P, W.gruppi.Bravo); W.T.on_landed(function(g, i) info = i end); W.T.on_exit(function(i) W.usciti = i end); W.vai(1); W.verde(); W.vai(150); n, q = W.a_terra(); ok(n == 3 and info.name == 'Bravo' and info.id == mio and W.usciti.id == mio, W, 'board() con l\'oggetto aereo e un gruppo mai tolto: nessun doppione; l\'id di board() torna nei richiami', n, q)
W = mondo({ rifiuta = true }); W.T.set({ road = 'virtual' }); W.T.on_landed(function(g, i) info = i assert(g == nil) end); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); errori_attesi = 1; W.verde(); W.vai(150); ok(info.alive == 0 and info.lost == 3, W, 'DCS rifiuta il gruppo: il server legge vivi 0, non 3', info.alive)
W = mondo({ dopo = 1 }); W.T.board('P', { name = 'Alpha', country = 2, units = tre('Soldier M249') }); W.vai(1); W.verde(); W.vai(19); W.gruppi.Alpha.u[1].y = 24 W.vai(4); W.gruppi.Alpha.u[1].vivo = false W.vai(130); n, q = W.a_terra(); ok(n == 2 and W.dice('KILLED ON THE GROUND|a1'), W, 'ucciso a terra mentre gli altri scendono: non risuscita col rifacimento del gruppo', n, q)
W = mondo(); W.aereo('Q', 56, -70, -20, 5); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.verde(); W.vai(150); ok(W.a_terra() == 3 and not W.ultimo and W.dice('start point occupied by Q'), W, 'gregario dove nascerebbe l\'appoggio: non nasce, discesa calcolata')
W = mondo(); W.aereo('Q', 56, -300, -25, 0); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.arg[438] = 1; W.vai(1); W.arg[438] = 0; for _ = 1, 100 do W.mezzi.Q.dx = W.mezzi.Q.dx + 2.4 W.vai(.1) end; local tolto = W.ultimo and not W.ultimo.vivo; W.mezzi.Q.dx = 3000; W.vai(150); ok(tolto and W.a_terra() == 3 and W.dice('too close to Q'), W, 'un aereo si avvicina all\'appoggio: sparisce, e nessuno va perso')
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.verde(); W.vai(5); W.P.vivo = false; W.vai(150); ok(W.a_terra() == 3, W, 'aereo distrutto dopo la luce verde, prima dell\'uscita: gli uomini arrivano')
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); W.P.vivo = false; W.vai(60); b, r = W.T.drop('P'); ok(W.a_terra() == 0 and r == 'no aircraft', W, 'aereo distrutto con gli uomini a bordo: persi con lui', r)
W = mondo(); W.vai(5); W.T.board('P', { name = 'Vecchi', country = 2, units = tre() }); W.vai(5); W.T.board('P', { name = 'Nuovi', country = 2, units = tre() }); W.h:onEvent({ id = 15, initiator = W.P, time = W.t }); l = W.T.aboard('P'); ok(#l == 1 and l[1].name == 'Nuovi', W, 'aereo rinato: via i vecchi, restano quelli imbarcati nello stesso evento', #l)
W = mondo(); sali(W, 'Bravo', 5); W.vai(1); W.verde(); W.vai(150); W.quota, W.v = 21, 0; W.voci['Parked: the men left over get out'](); W.vai(3); n, q = W.a_terra(); ok(n == 5 and #W.T.aboard('P') == 0 and W.peso.P == 0, W, 'i due rimasti scendono a terra dal menu: nessuno resta prigioniero a bordo', n, q)
W = mondo(); W.T.board('P', { name = 'Alpha', country = 2, units = tre() }); W.vai(1); b, r = W.T.unload('P'); ok(b == false and r == 'flying' and #W.T.aboard('P') == 1, W, 'in volo non si scende', r)
W = mondo({ prima = moose }); W.vai(1); W.T.use(W.ME.mio, { takeover = true }); l = W.T.aboard('P')[1].name; b = W.ME.mio:CanUnloadAllTroops('G', W.ME.UNIT:FindByName('P'), {}, false, true); W.vai(150); n, q = W.a_terra(); ok(b == false and n == 3 and q:find(l, 1, true), W, 'MOOSE: takeover vale anche dopo che l\'istanza e\' stata trovata da sola, e il nome non cambia a ogni elenco', q)
W = mondo({ prima = moose }); W.vai(1); b, r = W.T.drop('P', { load = W.T.aboard('P')[1].name }); W.vai(150); ok(b == true and W.a_terra() == 3, W, 'MOOSE: drop{ load = nome letto da aboard() }', r)
W = mondo({ prima = ctld }); W.ME.ctld.inTransitTroops.P.troops = nil; W.ME.ctld.inTransitTroops.P.vehicles = {}; W.T.provider({ name = 'casse', list = function() return { { id = 1, name = 'Casse', units = { { type = 'x', name = 'x' } }, jump = false } } end, take = function() return false end }); sali(W, 'Bravo', 5); W.vai(1); W.verde(); W.vai(150); ok(W.a_terra() == 3 and W.peso.P == nil, W, 'resto di una squadra di DCS con carico di un altro script: il suo peso non si copre')
W = mondo(); W.T.provider({ name = 'server', list = function() return { { id = 1, name = 'Srv', country = 2, units = tre() } } end, take = function() return false end }); W.vai(1); errori_attesi = 1; b, r = W.T.drop('P'); ok(r == 'not released', W, 'il motivo distingue \'nessuno\' da \'non li lascia\'', r)
'''.replace("loadfile(F)", f"loadfile([[{F}]])"))
print(out); n = out.count("ERR "); print("errori", n); sys.exit(bool(n) or out.count("ok  ") != 46)
