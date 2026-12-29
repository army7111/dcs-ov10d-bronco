-- Poligono di misura delle armi: build_mission.py lo accoda a missione.lua solo negli scenari col campo "poligono" (usa dico, prova, esiste, suolo, vita, aereo di la').
-- Metodo: si sgancia l'arma vera, la si segue a 50 Hz, dalla velocita' misurata si calcola dove cade e i bersagli si posano ATTORNO A QUEL PUNTO poco prima dell'arrivo. Cosi' mira e
-- dispersione non contano: la distanza scritta e' sempre quella dal punto di scoppio vero. Le esplosioni di riferimento usano le stesse griglie, posate da poco e da molto.
-- API (wiki.hoggitworld.com/view/DCS_...): event_shot, event_hit, func_getPoint, func_getVelocity, func_getDesc, func_getAmmo, func_getIP, func_getHeight, func_searchObjects, func_addGroup,
-- func_addStaticObject, func_getLife, func_getLife0, func_explosion (potenza senza unita' dichiarata), func_setOnOff, option_roe, option_disperseOnAttack, func_destroy.
-- NON PROVATO in DCS: che searchObjects veda i sottomunizionamenti; se non li vede parte il "ripiego", un tappeto di fanti sotto la traiettoria.
local PG, G = DATI.poligono, 9.80665
local famiglie, note, noti, fissi, volano, conta = {}, {}, {}, {}, {}, 0
local LETTURE = PG.letture or { .3, 1, 3, 8 }                       -- s dallo scoppio; l'ultima chiude la misura e toglie i bersagli
local function protegge(n, f) return function(_, t) local ok, r = pcall(f, t); if ok then return r end; dico('ERRORE', 'poligono ' .. n, r) end end
local function fra(s, n, f) timer.scheduleFunction(protegge(n, f), nil, timer.getTime() + math.max(s, .01)) end      -- mai "adesso": in DCS una funzione programmata per l'istante corrente non parte (visto il 29/12)
local function lung(v) return math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z) end
local function lontano(a, b) return lung({ x = a.x - b.x, y = a.y - b.y, z = a.z - b.z }) end
local function xyz(p) return string.format('%.1f %.1f %.1f', p.x, p.y, p.z) end
-- tabella -> righe "chiave=valore; ..." in ordine alfabetico, a pezzi di 400 caratteri: DCS potrebbe tagliare le righe lunghe
local function piatto(t, pre, r)
	local k = {}; for a in pairs(t) do k[#k + 1] = a end; table.sort(k, function(a, b) return tostring(a) < tostring(b) end)
	for _, a in ipairs(k) do local v, n = t[a], pre .. tostring(a); if type(v) == 'table' then if #n < 80 then piatto(v, n .. '.', r) end elseif type(v) ~= 'function' then r[#r + 1] = n .. '=' .. (type(v) == 'number' and string.format('%.6g', v) or tostring(v)) end end
	return r
end
local function scheda(tipo, nome, t)
	if type(t) ~= 'table' then dico(tipo, nome, 'nessun dato'); return end
	local riga = ''; for _, x in ipairs(piatto(t, '', {})) do if #riga + #x > 400 then dico(tipo, nome, riga); riga = '' end; riga = riga .. (riga == '' and '' or '; ') .. x end
	dico(tipo, nome, riga)
end

-- ------------------------------------------------------------------ bersagli
-- fermi e muti: ROE = WEAPON_HOLD (opzione 0, valore 4), DISPERSE_ON_ATTACK = 0 (opzione 8) nel punto di rotta; l'IA si spegne 1 s dopo, perche' toccare subito il controllore di un gruppo nuovo fa cadere DCS [func_addGroup]
local function opzione(i, n, v) return { number = i, auto = false, id = 'WrappedAction', enabled = true, params = { action = { id = 'Option', params = { name = n, value = v } } } } end
local function posa(nome, lista, prua)                              -- lista = { { tipo, x, z, prua, avanti, lato }, ... }
	local g, per = { nome = nome, bersagli = {}, gruppi = {}, nata = timer.getTime() }, {}
	for i, q in ipairs(lista) do
		local b = { tipo = q[1], nome = string.format('%s_%s%02d', nome, q[1], i), x = q[2], z = q[3], avanti = q[5], lato = q[6], viti = {}, colpi = 0 }; g.bersagli[i] = b
		local T = PG.tipi[q[1]]
		if type(T) == 'table' then
			b.statico = true; coalition.addStaticObject(PG.paese, { name = b.nome, type = T.type, shape_name = T.shape_name, category = T.category, x = q[2], y = q[3], heading = q[4] or prua, dead = false })
		else per[q[1]] = per[q[1]] or {}; table.insert(per[q[1]], { type = T, name = b.nome, x = q[2], y = q[3], heading = (q[4] or prua) % (2 * math.pi), skill = 'Average', playerCanDrive = false, coldAtStart = false }) end
	end
	for tipo, us in pairs(per) do
		local n = nome .. '_' .. tipo; g.gruppi[#g.gruppi + 1] = n
		coalition.addGroup(PG.paese, Group.Category.GROUND, { name = n, task = 'Ground Nothing', visible = false, hidden = false, start_time = 0, x = us[1].x, y = us[1].y, units = us,
			route = { points = { { x = us[1].x, y = us[1].y, type = 'Turning Point', action = 'Off Road', speed = 0, task = { id = 'ComboTask', params = { tasks = { opzione(1, 0, 4), opzione(2, 8, 0) } } } } } } })
	end
	fra(.1, 'aggancia', function()
		local manca = 0
		for _, b in ipairs(g.bersagli) do
			b.u = (b.statico and StaticObject or Unit).getByName(b.nome)
			if esiste(b.u) then b.v0 = vita(b.u); b.p = prova(b.u.getPoint, b.u) else manca = manca + 1 end
		end
		dico('GRIGLIA', nome, #g.bersagli .. ' bersagli', 'mancano ' .. manca)
	end)
	fra(1.1, 'spegne', function() for _, n in ipairs(g.gruppi) do local o = Group.getByName(n); if esiste(o) then o:getController():setOnOff(false) end end end)
	return g
end
-- cerchi a spirale: su ogni raggio un bersaglio per voce di PG.anello, di fianco allo scoppio, girati di 25 gradi da un raggio all'altro perche' uno non copra l'altro
local function cerchi(c, prua, raggi)
	local l, n = {}, #PG.anello
	for i, r in ipairs(raggi) do for j, tipo in ipairs(PG.anello) do
		if r >= (PG.minimo[tipo] or 0) then
			local a = 2 * math.pi * (j - 1) / n + math.rad(25) * i; local av, la = r * math.cos(a), r * math.sin(a)
			l[#l + 1] = { tipo, c.x + av * math.cos(prua) - la * math.sin(prua), c.z + av * math.sin(prua) + la * math.cos(prua), prua + a + math.pi / 2, av, la }
		end
	end end
	return l
end
local function reticolo(c, prua, q)                                 -- q = { tipo, da_m, a_m, passo_m, file, fianco_m }: avanti lungo la rotta, file di lato
	local l = {}
	for av = q.da_m, q.a_m, q.passo_m do for j = 1, q.file do
		local la = q.fianco_m * (j - (q.file + 1) / 2); l[#l + 1] = { q.tipo, c.x + av * math.cos(prua) - la * math.sin(prua), c.z + av * math.sin(prua) + la * math.cos(prua), prua, av, la }
	end end
	return l
end
local function togli(g)
	for _, n in ipairs(g.gruppi) do local o = Group.getByName(n); if esiste(o) then prova(o.destroy, o) end end
	for _, b in ipairs(g.bersagli) do if b.statico and esiste(b.u) then prova(b.u.destroy, b.u) end end
end

-- ------------------------------------------------------------------ misura del danno: f = famiglia, cioe' un lancio con tutti i suoi scoppi (la CBU ne ha tre)
local function legge(f, dt)
	for _, b in ipairs(f.g.bersagli) do if b.v0 then b.viti[#b.viti + 1] = string.format('%.1f:%.3f', dt, esiste(b.u) and vita(b.u) or 0); b.v = esiste(b.u) and vita(b.u) or 0 end end
end
local function conclude(f)
	for _, b in ipairs(f.g.bersagli) do if b.v0 then
		local dist; for _, s in ipairs(f.scoppi) do local x = lontano(s, b.p); dist = math.min(dist or x, x) end
		-- una vita sotto 1 vuol dire morto o in fiamme [func_getLife]; il fante parte gia' da circa 1, quindi per lui conta solo lo zero
		local esito = b.v <= 0 and 'distrutto' or b.v0 > 1.5 and b.v < 1 and 'distrutto' or b.v < b.v0 * .999 and 'danneggiato' or 'intatto'
		dico('BERSAGLIO', f.nome, f.arma, b.tipo, b.nome, dist and string.format('%.1f', dist) or '-', string.format('%.1f', b.avanti or 0), string.format('%.1f', b.lato or 0), string.format('%.3f', b.v0), table.concat(b.viti, ' '), esito)
	end end
	togli(f.g)
end
local function misura(f)
	if f.misurata or not f.g then return end; f.misurata = true
	for i, dt in ipairs(LETTURE) do fra(dt, 'legge', function() legge(f, dt); if i == #LETTURE then conclude(f) end end) end
end
local function scoppiato(c, t, p, come)                             -- campi letti dal gancio: nome, arma, t dello scoppio, t del lancio, punto
	local f = c.f; f.scoppi[#f.scoppi + 1] = p
	local v = c.v or { x = 0, y = 0, z = 0 }; local q = lung(v)
	dico('SCOPPIO_ARMA', c.nome, c.arma, string.format('%.2f', t), string.format('%.2f', f.t0), xyz(p), come, string.format('dal suolo %.1f m', p.y - suolo(p)), string.format('volo %.2f s', t - f.t0), string.format('velocita %.0f m/s', q),
		string.format('angolo %.1f', q > 0 and math.deg(math.asin(-v.y / q)) or 0), string.format('gittata %.0f m', math.sqrt((p.x - f.p0.x) ^ 2 + (p.z - f.p0.z) ^ 2)), c.pv and string.format('previsione a %.1f m', lontano(p, c.pv)) or 'senza previsione',
		f.g and string.format('bersagli da %.1f s', t - f.g.nata) or 'senza bersagli')
	misura(f)
end

-- ------------------------------------------------------------------ volo dell'arma
local segui, colpo
-- punto di caduta con la resistenza k (a = k v^2) misurata sul volo stesso; col paracadute (lento) si scende diritti
local function prevedi(c)
	local p, v, k = c.p, c.v, math.max(0, c.k); local s, q = suolo(p), lung(v)
	if q < 30 and v.y < -1 then local t = (p.y - s) / -v.y; return { x = p.x + v.x * math.min(t, 1), y = s, z = p.z + v.z * math.min(t, 1) }, t end
	local x, y, z, a, b, w, t, h = p.x, p.y, p.z, v.x, v.y, v.z, 0, .04
	while y > s and t < 90 do
		local u = k * math.sqrt(a * a + b * b + w * w); a, b, w = a - u * a * h, b - (u * b + G) * h, w - u * w * h
		x, y, z, t = x + a * h, y + b * h, z + w * h, t + h
	end
	if b < 0 and y < s then local r = (s - y) / -b; x, z, t = x - a * r, z - w * r, t - r end      -- l'ultimo passo di un razzo e' lungo 20 m: si torna al suolo
	return { x = x, y = s, z = z }, t
end
local function chiave(w) return tostring(w.id_ or prova(w.getName, w)) end
-- sottomunizionamenti, candele col paracadute: armi nuove vicino al punto dove il contenitore e' sparito
local function figli(c, fino, cerca)
	local trovati = 0
	world.searchObjects(Object.Category.WEAPON, { id = world.VolumeType.SPHERE, params = { point = c.p, radius = 400 } }, function(o)
		if not noti[chiave(o)] then trovati = trovati + 1; c.figli = (c.figli or 0) + 1; colpo(o, c.f, c.nome .. '.' .. c.figli) end
		return true
	end)
	if timer.getTime() < fino then fra(.05, 'figli', function() figli(c, fino, cerca) end); return end
	if c.figli then return end
	dico('SENZA_FIGLI', c.nome, c.arma, 'sparito in aria a ' .. xyz(c.p), 'nessuna arma nuova vista')
	local q = PG.ripiego
	if q and c.arma:find(q.arma, 1, true) then
		c.f.g = posa(c.f.nome, reticolo(c.p, math.atan2(c.v.z, c.v.x), q), math.atan2(c.v.z, c.v.x)); dico('RIPIEGO', c.nome, #c.f.g.bersagli .. ' bersagli sotto la traiettoria')
		fra(q.dopo_s, 'ripiego', function() legge(c.f, q.dopo_s); conclude(c.f) end)
	else scoppiato(c, c.t, c.p, 'in aria') end
end
local function sparita(c)
	volano[c] = nil; local v, q = c.v, lung(c.v); local z = c.p.y - suolo(c.p)
	local ip = q > 1 and prova(land.getIP, c.p, { x = v.x / q, y = v.y / q, z = v.z / q }, q * .04 + 2)
	if ip then scoppiato(c, c.t, ip, 'a terra')
	elseif z < 6 then scoppiato(c, c.t, { x = c.p.x, y = z < 1 and suolo(c.p) or c.p.y, z = c.p.z }, 'a terra')
	elseif c.missile or c.figlio then scoppiato(c, c.t, c.p, 'in aria')
	else dico('SPARITA', c.nome, c.arma, string.format('dopo %.2f s', c.t - c.f.t0), xyz(c.p), string.format('dal suolo %.0f m', z), string.format('%.0f m/s', q)); figli(c, timer.getTime() + 2) end
end
function segui(c)
	local t = timer.getTime(); local p = esiste(c.w) and prova(c.w.getPoint, c.w); local v = p and prova(c.w.getVelocity, c.w)
	if not v then if c.p then sparita(c) else volano[c] = nil; dico('MAI_VISTA', c.nome, c.arma) end; return end
	local q, z = lung(v), p.y - suolo(p); c.p, c.v, c.t = p, v, t
	local r = c.rif; if not r then c.rif = { t = t, v = v }
	elseif t - r.t >= .1 then                                        -- resistenza su un decimo di secondo: a ogni passo il rumore coprirebbe quella di una bomba liscia
		local h, m = t - r.t, { x = (v.x + r.v.x) / 2, y = (v.y + r.v.y) / 2, z = (v.z + r.v.z) / 2 }; local n = math.max(lung(m), .1)
		local a = ((v.x - r.v.x) * m.x + (v.y - r.v.y + G * h) * m.y + (v.z - r.v.z) * m.z) / h / n
		local k = -a / n / n; local simile = c.k and math.abs(k - c.k) < 1e-4 + .3 * math.abs(k)
		c.buone, c.k = simile and (c.buone or 0) + 1 or 0, simile and c.k + .4 * (k - c.k) or k; c.rif = { t = t, v = v }
	end
	if t >= c.dico then dico('VOLO', c.nome, c.arma, string.format('%.2f', t - c.f.t0), xyz(p), string.format('%.1f', z), string.format('%.1f', q), string.format('%.2f', v.y)); c.dico = t + (t - c.t0 < 5 and .25 or t - c.t0 < 20 and .5 or 2) end
	for _, b in ipairs(c.f.altri) do if esiste(b.u) then b.p = prova(b.u.getPoint, b.u) or b.p end end
	local f = c.f
	if c.k and c.k > -2e-4 and c.buone > 0 and t >= (c.calcola or 0) and not c.missile and not f.scoppi[1] and (f.guida == nil or f.guida == c or not volano[f.guida]) then      -- col motore acceso k e' molto negativo, e servono due misure uguali: prima niente previsione
		local s, manca = prevedi(c); c.pv, c.calcola, f.guida = s, t + (manca > 3 and .5 or .1), c
		if t >= (c.punto or 0) then dico('PUNTO', c.nome, xyz(s), string.format('manca %.1f s', manca)); c.punto = t + .5 end
		if not f.g and PG.raggi and not (PG.senza or {})[f.nome] and manca <= (PG.anticipo_s or 4) and (not PG.lento or q < PG.lento) then f.g = posa(f.nome, cerchi(s, math.atan2(v.z, v.x), PG.raggi), math.atan2(v.z, v.x)) end
	end
	return t + (q < 40 and .05 or .02)
end
function colpo(w, f, nome)
	noti[chiave(w)] = true; local t, arma = timer.getTime(), prova(w.getTypeName, w) or '?'
	local d, p = prova(w.getDesc, w), prova(w.getPoint, w)
	if not note[arma] then note[arma] = true; scheda('DESC', arma, d) end
	local figlio = f ~= nil
	if not f then
		conta = conta + 1; nome = string.format('C%02d', conta); f = { nome = nome, arma = arma, t0 = t, p0 = p or { x = 0, y = 0, z = 0 }, scoppi = {}, altri = {} }; famiglie[nome] = f
		for _, n in ipairs(PG.altri or {}) do local u = Unit.getByName(n); if esiste(u) then f.altri[#f.altri + 1] = { u = u, nome = n, tipo = prova(u.getTypeName, u), v0 = vita(u), p = prova(u.getPoint, u), viti = {} } end end
		if f.altri[1] then f.g = { nome = nome, bersagli = f.altri, gruppi = {}, nata = t } end
		local u = aereo(); local m, v = u and prova(u.getPosition, u), u and prova(u.getVelocity, u)
		if m and v then dico('COLPO', nome, arma, string.format('%.2f', t), xyz(m.p), string.format('dal suolo %.0f m', m.p.y - suolo(m.p)), string.format('%.0f kt', lung(v) * 1.94384), string.format('muso %.1f', math.deg(math.asin(m.x.y))), string.format('rotta di volo %.1f', math.deg(math.asin(v.y / math.max(1, lung(v)))))) end
	else dico('FIGLIO', nome, arma, string.format('%.2f', t), p and xyz(p) or '-') end
	local c = { w = w, f = f, nome = nome, arma = arma, t0 = t, t = t, dico = t, figlio = figlio, missile = type(d) == 'table' and d.category == 1 }; volano[c] = true
	fra(0, 'segui', function() return segui(c) end)
end

-- armi nate vicino all'aereo senza un S_EVENT_SHOT (non e' detto che un bengala lo dia): solo dove lo scenario lo chiede
if PG.cerca then fra(1, 'cerca', function()
	local u = aereo(); local p = u and prova(u.getPoint, u); if not p then return end
	world.searchObjects(Object.Category.WEAPON, { id = world.VolumeType.SPHERE, params = { point = p, radius = 200 } }, function(o) if not noti[chiave(o)] then colpo(o) end; return true end)
	return timer.getTime() + .25
end) end

-- ------------------------------------------------------------------ eventi: lanci, e colpi di cannone contati sui bersagli fissi (la posizione del proiettile non si puo' leggere: vale quella del bersaglio)
local function raffica(m)                                          -- 3 s dopo l'ultimo colpo: quanti per arma e su quale bersaglio
	if timer.getTime() < m.fino then return m.fino end
	for arma, s in pairs(m.serie) do
		dico('RAFFICA', m.nome, arma, 'colpi ' .. s.n, string.format('distanza media %.0f m', s.somma / s.n), string.format('durata %.1f s', s.a - s.da))
		for b, n in pairs(s.per) do dico('IMPATTI', m.nome, arma, string.format('%.1f', b.avanti), string.format('%.1f', b.lato), n, b.tipo, esiste(b.u) and string.format('vita %.2f di %.2f', vita(b.u), b.v0 or 0) or 'distrutto') end
	end
	m.serie, m.conta = {}, nil
end
local occhio = {}
function occhio:onEvent(e)
	local ok, err = pcall(function()
		if e.id == world.event.S_EVENT_SHOT and e.weapon and e.initiator and prova(e.initiator.getName, e.initiator) == 'OV10TEST' and not noti[chiave(e.weapon)] then colpo(e.weapon)
		elseif e.id == world.event.S_EVENT_HIT and e.target then
			local b = fissi[prova(e.target.getName, e.target) or '-']; if not b then return end
			local u, t = aereo(), timer.getTime(); local arma = e.weapon_name or e.weapon and prova(e.weapon.getTypeName, e.weapon) or '?'
			local s = b.m.serie[arma] or { n = 0, somma = 0, da = t, per = {} }; b.m.serie[arma] = s
			if not b.m.conta then b.m.conta = true; fra(3, 'raffica', function() return raffica(b.m) end) end
			s.n, s.a, s.per[b] = s.n + 1, t, (s.per[b] or 0) + 1; b.m.fino = t + 3; if u then local x = lontano(u:getPoint(), b.p or { x = b.x, y = suolo(b), z = b.z }); s.somma = s.somma + x end
		end
	end)
	if not ok then dico('ERRORE', 'poligono evento', err) end
end
world.addEventHandler(occhio)
for _, m in ipairs(PG.mire or {}) do if m.reticolo then
	m.serie = {}; m.y = suolo(m); m.g = posa(m.nome, reticolo(m, PG.prua, m.reticolo), PG.prua); for _, b in ipairs(m.g.bersagli) do b.m = m; fissi[b.nome] = b end
end end

-- ------------------------------------------------------------------ esplosioni di riferimento: { t, kg, x, z, attesa_s = eta' dei bersagli allo scoppio, raggi }
for _, q in ipairs(PG.riferimento or {}) do fra(math.max(0, q.t - timer.getTime()), 'riferimento', function()
	local t, p = timer.getTime(), { x = q.x, y = 0, z = q.z }; p.y = suolo(p); conta = conta + 1
	local f = { nome = string.format('C%02d', conta), arma = string.format('ESPLOSIONE_%gkg', q.kg), t0 = t, p0 = p, scoppi = {}, altri = {} }
	f.g = posa(f.nome, cerchi(p, PG.prua, q.raggi or PG.raggi), PG.prua); dico('PUNTO', f.nome, xyz(p), string.format('manca %.1f s', q.attesa_s))
	fra(q.attesa_s, 'esplosione', function() trigger.action.explosion(p, q.kg); scoppiato({ f = f, nome = f.nome, arma = f.arma }, timer.getTime(), p, 'a terra') end)
end) end

-- ------------------------------------------------------------------ quello che DCS dichiara, e il bilancio finale
fra(.5, 'munizioni', function() local u = aereo(); local l = u and prova(u.getAmmo, u); if type(l) ~= 'table' then dico('AMMO', '-', 'nessun dato') end; for i, q in pairs(l or {}) do scheda('AMMO', i .. ' x' .. tostring(q.count), q.desc) end end)
fra(math.max(1, PG.fine_s - timer.getTime()), 'fine', function()
	for c in pairs(volano) do if c.p then dico('ANCORA_IN_VOLO', c.nome, c.arma, string.format('dopo %.0f s', timer.getTime() - c.f.t0), string.format('dal suolo %.0f m', c.p.y - suolo(c.p)), string.format('scende %.1f m/s', -c.v.y)) end end
end)
dico('POLIGONO', 'pronto', #(PG.mire or {}) .. ' mire', PG.raggi and 'raggi ' .. table.concat(PG.raggi, ' ') or 'senza cerchi')
