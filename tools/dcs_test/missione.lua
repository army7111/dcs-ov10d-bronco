-- Script di collaudo dentro la missione. Gira nell'ambiente di missione, dove os, io e lfs sono tolti: scrive solo con env.info, cioe' in dcs.log.
-- Righe: OV10TEST|tempo|TIPO|...   Le leggono il gancio (Sim.getLogHistory) e report.py.
--@DATI@
local T0 = timer.getTime()
local function dico(tipo, ...)
	local r = { 'OV10TEST', string.format('%.2f', timer.getTime()), tipo }
	for i = 1, select('#', ...) do r[#r + 1] = tostring((select(i, ...))) end
	env.info(table.concat(r, '|'))
end
local function prova(f, ...) local ok, r = pcall(f, ...); if ok then return r end; return nil end
local function aereo() local u = Unit.getByName('OV10TEST'); if u and prova(u.isExist, u) then return u end end
local function vita(u) return u and prova(u.getLife, u) or 0 end
local function vita0(u) local v = u and prova(u.getLife0, u); return v and v > 0 and v or 1 end

-- ogni evento finisce nel registro: il numero e' anche il nome cercato in world.event, che cambia fra le versioni di DCS
local nomi = {}
for k, v in pairs(world.event or {}) do nomi[v] = k end
local ascolto = {}
function ascolto:onEvent(e)
	local ok, err = pcall(function()
		local function chi(o) return o and (prova(o.getName, o) or prova(o.getTypeName, o)) or '-' end
		dico('EVENTO', nomi[e.id] or e.id, 'da ' .. chi(e.initiator), 'a ' .. chi(e.target), 'arma ' .. (e.weapon_name or (e.weapon and prova(e.weapon.getTypeName, e.weapon)) or '-'))
	end)
	if not ok then dico('ERRORE', err) end
end
world.addEventHandler(ascolto)

-- scoppio a (dx, dy, dz) metri dall'aereo nei SUOI assi: x avanti, y alto, z destra. kg = trigger.action.explosion.
-- Quanto danno fa un kg a una data distanza non e' scritto da nessuna parte: per questo la scala. Si ripete ogni `ogni` secondi moltiplicando per `fattore`,
-- al massimo `volte` volte, e ci si ferma quando la vita scende sotto `vita_min` (frazione dell'intera).
local function scoppio(a, n, kg)
	local u = aereo()
	if not u then dico('SCOPPIO', 'saltato: aereo assente'); return end
	local f = vita(u) / vita0(u)
	if a.vita_min and f < a.vita_min then dico('SCALA', a.nome or '-', 'ferma', 'colpi ' .. (n - 1), string.format('vita %.3f', f)); return end
	local m = u:getPosition()
	local p = {}
	for _, k in ipairs({ 'x', 'y', 'z' }) do p[k] = m.p[k] + m.x[k] * (a.dx or 0) + m.y[k] * (a.dy or 0) + m.z[k] * (a.dz or 0) end
	trigger.action.explosion(p, kg)
	dico('SCOPPIO', a.nome or '-', string.format('kg %.3f', kg), string.format('a %.1f %.1f %.1f', a.dx or 0, a.dy or 0, a.dz or 0), string.format('vita prima %.3f', f))
	timer.scheduleFunction(function() local q = aereo(); dico('VITA', a.nome or '-', string.format('%.3f', vita(q) / vita0(q))) end, nil, timer.getTime() + .5)
	if n < (a.volte or 1) then timer.scheduleFunction(function() scoppio(a, n + 1, kg * (a.fattore or 1)) end, nil, timer.getTime() + (a.ogni or 3)) end
end
-- truppe: sonda dell'imbarco. Le funzioni sono quelle del menu radio di DCS (Config/Common/Descent.lua, RadioCommandDialogsPanel.lua); solo getDescentCapacity e'
-- documentata per le missioni (wiki Hoggit), le altre possono non esserci: ogni risposta va nel registro. a.fa: "guarda", "imbarca" o "sbarca"
-- Lancio (l_lancio): a.quando = { sopra_m, sotto_kt, vs_max } aspetta 3 s di volo livellato a quella quota sul suolo e sotto quella velocita' al suolo, al massimo a.entro secondi;
-- a.poi = secondi dopo i quali si riguarda. Dopo lo sbarco: "in aria" = oltre 5 m dal suolo e 20 m dall'aereo, "a terra vivi" = sotto 5 m con vita e nessuno piu' a bordo (chi e' a bordo DCS lo tiene a quota zero sotto l'aereo);
-- "col paracadute" = visti scendere fra 2 e 12 m/s [STIMA] fra due sguardi in aria: chi e' ancora a bordo resta in quota, chi cade senza paracadute va piu' svelto
local function chiama(o, f, ...)
	local c, m = pcall(function() return o[f] end)
	if not c or type(m) ~= 'function' then dico('TRUPPE', f, 'non esiste'); return nil end
	local r = { pcall(m, o, ...) }
	dico('TRUPPE', f, r[1] and 'risponde' or 'errore', r[2], r[3])
	if r[1] then return r[2], r[3] end
end
local sbarcati, cala = nil, {}            -- cala: nome del soldato -> ultimo punto in aria { t, y }, piano = visto scendere col paracadute
local function truppe(a)
	local u, g = aereo(), Group.getByName('TRUPPE')
	if not u then dico('TRUPPE', 'aereo assente'); return end
	dico('TRUPPE', a.fa, 'squadra a terra', g and prova(g.isExist, g) and prova(g.getSize, g) or 0, 'portellone', prova(u.getDrawArgumentValue, u, 86))
	chiama(u, 'getDescentCapacity'); chiama(u, 'checkOpenRamp')
	local id = prova(u.getObjectID, u) or prova(u.getID, u)
	if a.fa ~= 'guarda' then
		local lista = a.fa == 'sbarca' and prova(function() return coalition.getDescentsOnBoard(id) end) or prova(function() return coalition.getAllDescents(id, true) end)
		local n = 0
		-- come il menu di DCS (RadioCommandDialogsPanel.lua): sale squadra:embarking(aereo), scende aereo:disembarking(squadra)
		for _, d in pairs(type(lista) == 'table' and lista or {}) do n = n + 1; if a.fa == 'sbarca' then chiama(u, 'disembarking', prova(d.getID, d)) else chiama(d, 'embarking', id) end end
		dico('TRUPPE', a.fa, 'gruppi offerti da DCS', n)
		if n == 0 and g and a.fa ~= 'sbarca' then chiama(g, 'embarking', id) end
		sbarcati = sbarcati or a.fa == 'sbarca'
	end
	-- dove sono i soldati negli assi dell'aereo (avanti, destra), in metri: dice se camminano, dove si fermano e se spariscono salendo
	local m, r, h, su, giu, piano, t = u:getPosition(), {}, {}, 0, 0, 0, timer.getTime()
	for i, o in ipairs(g and prova(g.getUnits, g) or {}) do
		local q = prova(o.getPoint, o)
		if q then local dx, dz = q.x - m.p.x, q.z - m.p.z; r[#r + 1] = string.format('%.1f/%.1f', dx * m.x.x + dz * m.x.z, dx * m.z.x + dz * m.z.z)
			local z = q.y - (prova(land.getHeight, { x = q.x, y = q.z }) or 0)
			local k, w = prova(o.getName, o) or i, '-'
			if z > 5 and dx * dx + dz * dz + (q.y - m.p.y) ^ 2 > 400 then
				su = su + 1
				local c = cala[k]
				if c and t > c.t then w = (c.y - q.y) / (t - c.t) end
				cala[k] = sbarcati and { t = t, y = q.y, piano = c and c.piano or w ~= '-' and w >= 2 and w <= 12 } or nil
			elseif z <= 5 and vita(o) > 0 then giu = giu + 1 end
			h[#h + 1] = string.format('%.0f/%.2f/%s', z, vita(o), w == '-' and w or string.format('%.1f', w))
		end
	end
	dico('TRUPPE', 'soldati a', table.concat(r, ' '))
	local n = chiama(u, 'getDescentOnBoard')
	if type(n) == 'number' then dico('TRUPPE', (sbarcati and 'dopo lo sbarco ' or '') .. 'a bordo ' .. n) end
	for _, c in pairs(cala) do if c.piano then piano = piano + 1 end end
	if a.lancio then
		dico('TRUPPE', 'metri dal suolo/vita/discesa m/s', table.concat(h, ' '))
		if sbarcati then dico('TRUPPE', 'in aria ' .. su); dico('TRUPPE', 'col paracadute ' .. piano); dico('TRUPPE', 'a terra vivi ' .. (type(n) == 'number' and n > 0 and 0 or giu)) end
	end
end
local function lancio(a)
	local u = aereo(); if not u then dico('TRUPPE', 'aereo assente'); return end
	local p, v, q, t = u:getPoint(), u:getVelocity(), a.quando, timer.getTime()
	local agl, kt = p.y - land.getHeight({ x = p.x, y = p.z }), math.sqrt(v.x * v.x + v.z * v.z) * 1.94384
	local cosi = agl >= q.sopra_m and kt <= q.sotto_kt and math.abs(v.y) <= q.vs_max
	a.da = cosi and (a.da or t) or nil
	if a.da and t - a.da >= 3 or t > a.t + a.entro then
		dico('TRUPPE', a.da and 'lancio' or 'mai in assetto di lancio', string.format('agl %.0f m', agl), string.format('al suolo %.0f kt', kt), string.format('vs %.1f', v.y))
		if not a.da then return end
		truppe({ fa = a.fa, lancio = true })
		for _, s in ipairs(a.poi or {}) do timer.scheduleFunction(function() local ok, err = pcall(truppe, { fa = 'guarda', lancio = true }); if not ok then dico('ERRORE', 'truppe', err) end end, nil, t + s) end
	else timer.scheduleFunction(function() local ok, err = pcall(lancio, a); if not ok then dico('ERRORE', 'lancio', err) end end, nil, t + .5) end
end
-- ------------------------------------------------------------------ prove del lancio di uomini (l_lancio_*)
-- "segui": ogni 2 s lo stato di ogni uomo; una riga UOMO a ogni cambio e ogni 10 s in aria, alla fine una riga ESITO a testa. "a bordo" lo dice DCS (coalition.getDescentsOnBoard):
-- a bordo il punto dell'uomo resta dove e' salito, a terra e vivo [l_lancio, 28/12], percio' la posizione da sola non prova niente
local function esiste(o) return o and prova(o.isExist, o) end
local function suolo(p) return prova(land.getHeight, { x = p.x, y = p.z }) or 0 end
local acqua = { [2] = 'acqua bassa', [3] = 'acqua' }                -- land.SurfaceType
local function sotto(p) local n = prova(land.getSurfaceType, { x = p.x, y = p.z }); return acqua[n] or 'terra' end
-- lo stesso gruppo dentro una lista di DCS: le chiamate del menu radio usano gli oggetti di queste liste, e con quelli sono provate [l_truppe, 27/12]
local function in_lista(l, g)
	local id, n = tostring(prova(g.getID, g)), prova(g.getName, g)
	for _, d in pairs(l) do if tostring(prova(d.getID, d)) == id or n and prova(d.getName, d) == n then return d end end
end
local function a_bordo(mezzo, g)
	local u = Unit.getByName(mezzo); if not esiste(u) or not g then return nil end
	local l = prova(function() return coalition.getDescentsOnBoard(u:getObjectID()) end)
	if type(l) ~= 'table' then return nil end
	local d = in_lista(l, g); return d ~= nil, d
end
local function sul_suolo(u) local p = prova(u.getPoint, u); return p and p.y - suolo(p), p end
local schede = {}
local function guarda_uomo(k, q, sopra)                             -- k = nome, q = { gruppo, mezzo }, sopra = quota sul suolo dell'aereo
	local s, o, t = schede[k], Unit.getByName(k), timer.getTime()
	if not s then s = { visti = {}, giu = 0, n = 0, max = 0, tipo = o and prova(o.getTypeName, o) or '?' }; schede[k] = s end
	local st, z, p = 'sparito', 0, nil
	if esiste(o) then
		z, p = sul_suolo(o); z = z or 0
		-- il conto di DCS e' per gruppo: chi e' in aria lontano dall'aereo, o ci e' gia' stato, e' uscito anche se il gruppo risulta ancora a bordo
		local m = Unit.getByName(q.mezzo); local c = z > 5 and esiste(m) and prova(m.getPoint, m); local fuori = c and (c.x - p.x) ^ 2 + (c.y - p.y) ^ 2 + (c.z - p.z) ^ 2 > 400
		if prova(o.isActive, o) == false then st = 'non attivo'
		elseif not fuori and not s.visti['in aria'] and a_bordo(q.mezzo, Group.getByName(q.gruppo)) then st = 'a bordo'
		elseif vita(o) <= 0 then st = 'morto'
		elseif z > 5 then st = 'in aria' else st = 'a terra' end
	end
	local w
	if st == 'in aria' and s.st == 'in aria' and t > s.t then
		w = (s.p.y - p.y) / (t - s.t); s.max = math.max(s.max, w)
		if w >= 2 and w <= 12 then s.giu, s.n = s.giu + w, s.n + 1 end      -- discesa da paracadute: STIMA, come in l_lancio
	end
	if st ~= s.st then
		if st == 'in aria' then s.uscita, s.t_uscita = p, t end
		if st == 'a terra' and (s.visti['a bordo'] or s.visti['non attivo']) and not s.visti['in aria'] then s.di_colpo = (sopra or 0) > 30 end
		if st == 'a terra' and s.visti['in aria'] and not s.t_terra then s.t_terra, s.terra = t, p end
	end
	if st ~= s.st or st == 'in aria' and t >= (s.dico or 0) then
		dico('UOMO', k, s.tipo, st, string.format('dal suolo %.0f m', z), w and string.format('scende %.1f m/s', w) or '-', string.format('vita %.2f', vita(o)), 'aereo a ' .. (sopra and string.format('%.0f m', sopra) or '?'), p and string.format('punto %.0f %.0f', p.x, p.z) or '-')
		s.dico = t + 10
	end
	s.visti[st], s.st, s.t, s.p = true, st, t, p or s.p
end
local function esito_uomo(k)
	local s = schede[k]; if not s then dico('ESITO', k, 'MAI_VISTO'); return end
	local v, st, e = s.visti, s.st, nil
	if st == 'a bordo' then e = 'RIMASTO_A_BORDO'
	elseif st == 'non attivo' then e = 'MAI_ATTIVATO'
	elseif st == 'morto' then e = v['in aria'] and 'LANCIATO_MORTO' or 'MORTO'
	elseif st == 'sparito' then e = v['in aria'] and 'SPARITO_IN_ARIA' or 'SPARITO'
	elseif st == 'in aria' then e = s.n > 0 and 'ANCORA_IN_ARIA_COL_PARACADUTE' or 'ANCORA_IN_ARIA_SENZA_PARACADUTE'
	elseif v['in aria'] then e = s.n > 0 and 'LANCIATO_VIVO' or 'CADUTO_SENZA_PARACADUTE_VIVO'
	elseif s.di_colpo then e = 'APPARSO_A_TERRA'
	else e = (v['a bordo'] or v['non attivo']) and 'SBARCATO_A_TERRA' or 'MAI_SALITO' end
	local d = s.uscita and s.terra and math.sqrt((s.terra.x - s.uscita.x) ^ 2 + (s.terra.z - s.uscita.z) ^ 2)
	dico('ESITO', k, e, s.tipo, s.n > 0 and string.format('discesa media %.1f m/s', s.giu / s.n) or 'nessuna discesa vista', string.format('massima %.1f m/s', s.max),
		s.t_uscita and string.format('uscito a t %.0f', s.t_uscita) or '-', s.t_terra and string.format('a terra dopo %.0f s', s.t_terra - s.t_uscita) or '-', d and string.format('%.0f m dal punto di uscita', d) or '-', s.p and sotto(s.p) or '-')
end
local function segui(a)
	local sopra = {}
	for _, q in ipairs(DATI.uomini or {}) do
		local u = Unit.getByName(q.mezzo); if sopra[q.mezzo] == nil and esiste(u) then sopra[q.mezzo] = sul_suolo(u) end
		for _, k in ipairs(q.nomi) do guarda_uomo(k, q, sopra[q.mezzo]) end
	end
	local t = timer.getTime()
	if t >= a.fino then for _, q in ipairs(DATI.uomini or {}) do for _, k in ipairs(q.nomi) do esito_uomo(k) end end; return end
	timer.scheduleFunction(function() local ok, err = pcall(segui, a); if not ok then dico('ERRORE', 'segui', err) end end, nil, t + (a.ogni or 2))
end
-- "sali": ogni gruppo di a.gruppi sale sull'aereo, con la chiamata del menu radio. Se DCS non lo offre ancora si riprova ogni 2 s, cinque volte, poi si chiede lo stesso
local sali
function sali(a)
	local u = Unit.getByName(a.aereo or 'OV10TEST'); if not esiste(u) then dico('SALI', 'aereo assente'); return end
	dico('SALI', 'capienza ' .. tostring(prova(u.getDescentCapacity, u)), 'rampa ' .. tostring(prova(u.checkOpenRamp, u)))
	local l = prova(function() return coalition.getAllDescents(u:getObjectID(), true) end)
	for _, n in ipairs(a.gruppi) do
		local g = Group.getByName(n); local d = g and type(l) == 'table' and in_lista(l, g)
		if g and not d and (a.volte or 0) < 5 then
			timer.scheduleFunction(function() local ok, err = pcall(sali, { aereo = a.aereo, gruppi = { n }, volte = (a.volte or 0) + 1 }); if not ok then dico('ERRORE', 'sali', err) end end, nil, timer.getTime() + 2)
		elseif g then local ok, err = pcall(function() (d or g):embarking(u:getObjectID()) end); dico('SALI', n, ok and 'chiesto' or err, d and 'offerto da DCS' or 'non nella lista di DCS') else dico('SALI', n, 'gruppo assente') end
	end
end
-- "prova_lancio": quando l'aereo e' nell'assetto a.quando, una chiamata alla volta ogni a.ogni secondi; dopo ognuna si guarda se il gruppo e' ancora a bordo
local function spingi(u, compito) u:getGroup():getController():pushTask(compito); return 'compito dato' end
local modi = {
	disembarking = function(u, id) return u:disembarking(id) end,                                                    -- la chiamata del menu radio
	rampa_e_disembarking = function(u, id) u:openRamp(true); return u:disembarking(id) end,                          -- openRamp: voce "Open Ramp" del menu radio
	segna_e_disembarking = function(u, id) u:markDisembarkingTask(id); return u:disembarking(id) end,                -- come il menu quando segna la zona
	compito_disembarking = function(u, id, p) return spingi(u, { id = 'Disembarking', params = { x = p.x, y = p.z, groupsForEmbarking = { id } } }) end,
	compito_lancio = function(u, id, p)                                                                              -- il compito dell'IA, 1200 m piu' avanti
		local v = u:getVelocity(); local k = 1200 / math.max(20, math.sqrt(v.x * v.x + v.z * v.z))
		return spingi(u, { id = 'ParatroopersDrop', params = { groupsOnBoard = { id }, x = p.x + v.x * k, y = p.z + v.z * k, altitude = p.y, altitudeEnabled = true, altitudeEdited = true, attackType = 'Carpet', carpetLength = 500, attackQty = 1, attackQtyLimit = false, groupAttack = false, scriptFileName = '' } })
	end,
}
local function prova_lancio(a)
	local n, t = a.aereo or 'OV10TEST', timer.getTime()
	local dopo = function(s) timer.scheduleFunction(function() local ok, err = pcall(prova_lancio, a); if not ok then dico('ERRORE', 'prova_lancio', err) end end, nil, t + s) end
	local u = Unit.getByName(n); if not esiste(u) then dico('CHIAMATA', n, 'aereo assente'); return end
	local sopra, p = sul_suolo(u); local v = u:getVelocity(); local kt = math.sqrt(v.x * v.x + v.z * v.z) * 1.94384
	if not a.i then                                                  -- aspetta l'assetto per 3 s di fila
		local q = a.quando; local cosi = sopra >= q.sopra_m and kt <= q.sotto_kt and math.abs(v.y) <= q.vs_max
		a.da = cosi and (a.da or t) or nil
		if a.da and t - a.da >= 3 then a.i = 1 elseif t > a.t + a.entro then dico('CHIAMATA', n, 'MAI IN ASSETTO', string.format('dal suolo %.0f m', sopra), string.format('%.0f kt', kt), string.format('vs %.1f', v.y)); return else return dopo(.5) end
	end
	local c = a.chiamate[a.i]
	if a.vista then
		local g = Group.getByName(c[1]); local ancora = a_bordo(n, g)
		dico('DOPO', n, c[1], c[2], ancora and 'SENZA EFFETTO: ancora a bordo' or ancora == false and 'USCITI' or 'non si sa', 'a bordo in tutto ' .. tostring(prova(u.getDescentOnBoard, u)), string.format('dal suolo %.0f m', sopra))
		a.vista = nil; a.i = a.i + 1; c = a.chiamate[a.i]
	end
	while c and not a_bordo(n, Group.getByName(c[1])) do dico('CHIAMATA', n, c[1], c[2], 'saltata: il gruppo non e\' a bordo'); a.i = a.i + 1; c = a.chiamate[a.i] end
	if not c then return end
	local _, d = a_bordo(n, Group.getByName(c[1]))
	local ok, r = pcall(modi[c[2]], u, d:getID(), p)
	dico('CHIAMATA', n, c[1], c[2], ok and 'risponde ' .. tostring(r) or 'errore ' .. tostring(r), string.format('dal suolo %.0f m', sopra), string.format('%.0f kt', kt), string.format('vs %.1f', v.y), 'rampa ' .. tostring(prova(u.checkOpenRamp, u)), 'arg 86 ' .. tostring(prova(u.getDrawArgumentValue, u, 86)))
	a.vista = true; dopo(c[3] or a.ogni or 8)                        -- c[3]: il compito di lancio vuole il tempo di arrivare sul punto
end
-- "insegui": il ripiego. Ogni carico col nome a.arma sganciato si segue fino a terra; quando sono giu' tutti (a.quanti), una squadra viva nei punti d'arrivo
local caccia, giunti, partiti, persi = nil, {}, 0, 0
local function squadra_viva(a, paese)
	local us, righe = {}, {}
	for _, g in ipairs(giunti) do if sotto(g.p) == 'terra' then us[#us + 1] = { type = 'Soldier M4', name = g.nome .. '_VIVO', x = g.p.x, y = g.p.z, heading = 0, skill = 'High', playerCanDrive = false }; righe[#righe + 1] = g else dico('ESITO', g.nome, 'CADUTO_IN_ACQUA') end end
	if #us == 0 then return end
	coalition.addGroup(paese, Group.Category.GROUND, { name = 'SBARCATI', task = 'Ground Nothing', visible = false, hidden = false, start_time = 0, x = us[1].x, y = us[1].y, units = us, route = { points = { { x = us[1].x, y = us[1].y, type = 'Turning Point', action = 'Off Road', speed = 0, task = { id = 'ComboTask', params = { tasks = {} } } } } } })
	timer.scheduleFunction(function() for _, g in ipairs(righe) do
		local o = Unit.getByName(g.nome .. '_VIVO'); local q = esiste(o) and prova(o.getPoint, o)
		dico('ESITO', g.nome, q and vita(o) > 0 and 'LANCIATO_VIVO' or 'SOLDATO_NON_CREATO', g.arma, string.format('discesa media %.1f m/s', g.media), string.format('deriva %.1f m/s verso %.0f gradi', g.deriva, g.verso), string.format('a terra dopo %.0f s', g.durata), q and string.format('soldato a %.1f m dal punto d\'arrivo', math.sqrt((q.x - g.p.x) ^ 2 + (q.z - g.p.z) ^ 2)) or '-', 'fine: ' .. g.fine)
	end end, nil, timer.getTime() + 3)
end
local function chiudi(a, paese)                                    -- la squadra nasce una volta sola, quando non c'e' piu' nessuno in aria
	if a.fatta or #giunti == 0 or #giunti + persi < partiti or partiti < a.quanti and timer.getTime() < a.entro then return end
	a.fatta = true; squadra_viva(a, paese)
end
local function segui_carico(a, w, s)
	local t = timer.getTime(); local vivo = esiste(w); local p = vivo and prova(w.getPoint, w)
	if p then
		local z = p.y - suolo(p)
		if s.p and t > s.t then
			local giu, vx, vz = (s.p.y - p.y) / (t - s.t), (p.x - s.p.x) / (t - s.t), (p.z - s.p.z) / (t - s.t)
			if z < 150 and z > 3 then s.n, s.giu, s.vx, s.vz = s.n + 1, s.giu + giu, s.vx + vx, s.vz + vz end      -- la media si fa negli ultimi 150 m: STIMA, la calotta e' aperta da un pezzo
			if t >= s.dico then dico('CARICO_IN_ARIA', s.nome, s.arma, string.format('dal suolo %.0f m', z), string.format('scende %.1f m/s', giu), string.format('avanza %.1f m/s', math.sqrt(vx * vx + vz * vz))); s.dico = t + (t - s.t0 < 8 and 1 or 5) end
			s.fermo = z < 3 and math.abs(giu) < .3 and (s.fermo or t) or nil
		end
		s.vy = s.p and t > s.t and (s.p.y - p.y) / (t - s.t) or 0; s.p, s.z, s.t = p, z, t
	end
	if vivo and not (s.fermo and t - s.fermo > 2) and t - s.t0 < (a.massimo_s or 120) then
		timer.scheduleFunction(function() local ok, err = pcall(segui_carico, a, w, s); if not ok then dico('ERRORE', 'segui_carico', err) end end, nil, t + .25); return
	end
	if not s.p then dico('ESITO', s.nome, 'CARICO_MAI_VISTO', s.arma); persi = persi + 1; return chiudi(a, s.paese) end
	local n = math.max(1, s.n); local vx, vz = s.vx / n, s.vz / n
	local g = { nome = s.nome, arma = s.arma, p = s.p, media = s.giu / n, deriva = math.sqrt(vx * vx + vz * vz), verso = math.deg(math.atan2(vz, vx)) % 360, durata = s.t - s.t0, fine = (vivo and (s.fermo and 'resta a terra' or 'tempo scaduto') or 'sparito') .. string.format(' a %.0f m dal suolo', s.z) }
	dico('CARICO_FINE', g.nome, g.arma, g.fine, string.format('dopo %.0f s', g.durata), string.format('discesa media %.1f m/s', g.media), string.format('deriva %.1f m/s verso %.0f gradi', g.deriva, g.verso), sotto(g.p))
	if s.z - .5 * s.vy > 5 then dico('ESITO', g.nome, 'CARICO_PERSO_IN_ARIA', g.arma, g.fine); persi = persi + 1
	elseif s.n > 0 and g.media > 12 then dico('ESITO', g.nome, 'CADUTO_SENZA_PARACADUTE', g.arma, string.format('discesa media %.1f m/s', g.media)); persi = persi + 1
	else giunti[#giunti + 1] = g end
	chiudi(a, s.paese)
end
local function insegui(a)
	caccia = function(e)
		if e.id ~= world.event.S_EVENT_SHOT or not e.weapon then return end
		local arma = prova(e.weapon.getTypeName, e.weapon) or e.weapon_name or '?'; if not arma:find(a.arma, 1, true) then return end
		partiti = partiti + 1; local t = timer.getTime(); local u = e.initiator; local p = prova(e.weapon.getPoint, e.weapon); local v = p and prova(atmosphere.getWind, p)
		dico('CARICO_VIA', 'PARA' .. partiti, arma, p and string.format('dal suolo %.0f m', p.y - suolo(p)) or '-', v and string.format('vento %.1f m/s verso %.0f gradi', math.sqrt(v.x * v.x + v.z * v.z), math.deg(math.atan2(v.z, v.x)) % 360) or '-')
		segui_carico(a, e.weapon, { nome = 'PARA' .. partiti, arma = arma, t0 = t, t = t, dico = t, n = 0, giu = 0, vx = 0, vz = 0, paese = u and prova(u.getCountry, u) or 2 })
	end
	timer.scheduleFunction(function() for i = partiti + 1, a.quanti do dico('ESITO', 'PARA' .. i, 'MAI_SGANCIATO') end; chiudi(a, 2) end, nil, a.entro)
end
local cacciatore = {}
function cacciatore:onEvent(e) if caccia then local ok, err = pcall(caccia, e); if not ok then dico('ERRORE', 'insegui', err) end end end
if DATI.uomini or (function() for _, a in ipairs(DATI.azioni) do if a.tipo == 'insegui' then return true end end end)() then world.addEventHandler(cacciatore) end
local fare = {
	truppe = function(a) if a.quando then lancio(a) else truppe(a) end end,
	segui = segui, sali = sali, prova_lancio = prova_lancio, insegui = insegui,
	scoppio = function(a) scoppio(a, 1, a.kg or 1) end,
	-- radiofaro che ripete un tono: come fanno gli script di soccorso (CSAR) per l'ADF. gradi e km dal posto di partenza dell'aereo, 0 = nord della griglia
	faro = function(a)
		local u = aereo(); local p = prova(u.getPoint, u); local r = math.rad(a.gradi)
		local q = { x = p.x + a.km * 1000 * math.cos(r), z = p.z + a.km * 1000 * math.sin(r) }; q.y = suolo(q) + 10
		trigger.action.radioTransmission('l10n/DEFAULT/faro.wav', q, a.fm and 1 or 0, true, a.mhz * 1e6, a.w or 100, a.nome or 'FARO')
		dico('FARO', string.format('%.2f MHz', a.mhz), string.format('punto %.0f %.0f %.0f', q.x, q.y, q.z))
	end,
	-- argomenti del modello di un'altra unita', come li vede DCS: a.unita, a.lista, a.volte, a.ogni
	argomenti = function(a)
		for n = 0, (a.volte or 5) - 1 do timer.scheduleFunction(function()
			local u = Unit.getByName(a.unita); local v = {}
			for i, k in ipairs(a.lista) do v[i] = k .. '=' .. string.format('%.4f', u and prova(u.getDrawArgumentValue, u, k) or -99) end
			dico('ARGOMENTI', a.unita, table.concat(v, ' '))
		end, nil, timer.getTime() + n * (a.ogni or 1)) end
	end,
	messaggio = function(a) trigger.action.outText(a.testo or '', 5); dico('MESSAGGIO', a.testo or '') end,
}
for _, a in ipairs(DATI.azioni) do
	timer.scheduleFunction(function()
		local ok, err = pcall(fare[a.tipo], a)
		if not ok then dico('ERRORE', a.tipo, err) end
	end, nil, math.max(a.t, T0 + .1))
end

-- vita e punto dell'aereo ogni 10 s, e subito quando la vita cambia
local ultima, prossima = -1, 0
timer.scheduleFunction(function(_, t)
	local u = aereo(); local v = vita(u)
	if v ~= ultima or t >= prossima then
		local p = u and prova(u.getPoint, u)
		dico('STATO', string.format('vita %.3f di %.3f', v, vita0(u)), p and string.format('punto %.0f %.0f %.0f', p.x, p.y, p.z) or 'aereo assente')
		ultima, prossima = v, t + 10
	end
	return t + .5
end, nil, T0 + .5)
dico('PARTENZA', DATI.nome, 'aereo ' .. (aereo() and prova(function() return aereo():getTypeName() end) or 'ASSENTE'), 'azioni ' .. #DATI.azioni)
