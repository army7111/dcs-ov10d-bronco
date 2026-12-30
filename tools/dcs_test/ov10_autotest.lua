-- Gancio di collaudo dell'OV-10: Saved Games/DCS.openbeta/Scripts/Hooks/ov10_autotest.lua, SOLO durante la prova (lo mette e lo toglie run.ps1).
-- Senza Saved Games/DCS.openbeta/ov10_collaudo/consegna.lua valida e non scaduta esce subito: nessuna funzione resta agganciata al gioco.
-- API: API/Sim_ControlAPI.md (Sim.*, prima DCS.*) e Scripts/Export.lua (Export.Lo*). Quello che nessun documento dice e' marcato NON PROVATO.
local S, lfs = Sim or DCS, require('lfs')
local BASE = lfs.writedir() .. 'ov10_collaudo/'
local CONSEGNA = BASE .. 'consegna.lua'
local C
do
	local f = loadfile(CONSEGNA)
	if not f then return end
	setfenv(f, {})                                               -- solo dati: la consegna non puo' chiamare niente
	local ok, c = pcall(f)
	if not ok or type(c) ~= 'table' or type(c.scade) ~= 'number' or os.time() > c.scade then os.remove(CONSEGNA); return end
	C = c
end

-- ------------------------------------------------------------------ registro, stato, misure
local reale0, eventi, csv = os.time(), io.open(C.uscita .. 'eventi.txt', 'a'), nil
local tm, fase, stato, finito = 0, '-', 'avvio', false
local function scrivi(...)
	local r = { string.format('%d', os.time() - reale0), string.format('%.2f', tm) }
	for i = 1, select('#', ...) do r[#r + 1] = tostring((select(i, ...))) end
	if eventi then eventi:write(table.concat(r, '|'), '\n'); eventi:flush() end
end
local function segna(s)                                          -- battito letto da run.ps1: stato, tempo del modello, tempo reale, fase
	stato = s or stato
	local f = io.open(C.uscita .. 'stato.txt', 'w')
	if f then f:write(stato, '|', string.format('%.2f', tm), '|', os.time() - reale0, '|', fase, '\n'); f:close() end
end
local mancano, traccia = {}, nil                                 -- traccia: ogni chiamata a DCS attorno all'impatto, per sapere quale lo fa cadere
local function E(n, ...)                                         -- una funzione di Export che manca o sbaglia non ferma la prova: si scrive una volta
	local f = Export and Export[n]
	if traccia then traccia:write(string.format('%.3f', tm), '|', n, '|', tostring((...)), '\n'); traccia:flush() end
	local r = { pcall(f or error, ...) }
	if f and r[1] then return r[2], r[3], r[4] end
	if not mancano[n] then mancano[n] = true; scrivi('MANCA', n, f and r[2] or 'non esiste in Export') end
end
local function lim(v, a, b) return v < a and a or v > b and b or v end
local function cmd(c, v) if v then E('LoSetCommand', c, v) else E('LoSetCommand', c) end end
local KT, DEG = 1.943844, 180 / math.pi

local d, prima = {}, nil
-- posizione rispetto alla pista: dist = metri oltre il punto di mira lungo l'asse, lato = metri a destra, gs = nodi al suolo lungo l'asse, vlato = m/s verso destra,
-- luce = metri fra suolo e ruota principale piu' bassa a gamba estesa (negativa: ruota a terra e molla schiacciata), trav = nodi di vento verso destra
local RUOTA = { x = -.729, y = -2.217, z = 2.26 }                -- main_gear_pos di OV-10D.lua
local segno, segno_b, assi_ok = 1, 1, nil                        -- versi di rollio e beccheggio nelle misure: li trova prova_assi, nessun documento li dice
local function pista(dt)
	local q = C.pista; if not q then return end
	local c, s, x, z = math.cos(q.prua / DEG), math.sin(q.prua / DEG), d.x - q.x, d.z - q.z
	local dist, lato, k = x * c + z * s, z * c - x * s, lim(dt / .15, 0, 1)
	if d.dist and dt > 0 then
		d.gs = (d.gs or (dist - d.dist) / dt * KT) + k * ((dist - d.dist) / dt * KT - (d.gs or 0)); d.vlato = (d.vlato or 0) + k * ((lato - d.lato) / dt - (d.vlato or 0))
	end
	d.dist, d.lato = dist, lato
	d.luce = d.agl + RUOTA.y * math.cos(d.bec) * math.cos(d.rol) + RUOTA.x * math.sin(segno_b * d.bec) - RUOTA.z * math.abs(math.sin(d.rol))
	d.storta = ((d.pru - q.prua / DEG + math.pi) % (2 * math.pi) - math.pi)      -- prua meno asse, + = muso a destra
	local w = E('LoGetVectorWindVelocity'); d.trav = type(w) == 'table' and w.x and (w.z * c - w.x * s) * KT or 0
end
-- velocita' angolari negli assi dell'aereo, dalla rotazione fra due fotogrammi: valgono anche a muso in verticale e in vite, dove le derivate degli angoli di Eulero no. d.P + = destra, d.Q + = muso su, d.R + = muso a destra,
-- d.gira = attorno alla verticale, + = a sinistra; d.su_f, su_u, su_r = la verticale vista negli assi dell'aereo (avanti, alto, destra); d.avanti = m/s lungo il muso, dalle posizioni: negativa quando scivola indietro
local assi0
local function corpo(dt)
	local cp, sp, ct, st, cf, sf = math.cos(d.pru), math.sin(d.pru), math.cos(segno_b * d.bec), math.sin(segno_b * d.bec), math.cos(segno * d.rol), math.sin(segno * d.rol)
	local a = { { ct * cp, st, ct * sp }, { -st * cp * cf - sp * sf, ct * cf, -st * sp * cf + cp * sf }, { -sp * cf + st * cp * sf, -ct * sf, cp * cf + st * sp * sf }, d.x, d.y, d.z }
	d.su_f, d.su_u, d.su_r = a[1][2], a[2][2], a[3][2]
	if assi0 and dt > 0 then
		local function m(i, j) return assi0[i][1] * a[j][1] + assi0[i][2] * a[j][2] + assi0[i][3] * a[j][3] end
		local k, kv, w1, w2, w3 = lim(dt / .1, 0, 1), lim(dt / .2, 0, 1), (m(3, 2) - m(2, 3)) / 2 / dt, (m(1, 3) - m(3, 1)) / 2 / dt, (m(2, 1) - m(1, 2)) / 2 / dt
		d.P, d.Q, d.R = (d.P or 0) + k * (w1 - (d.P or 0)), (d.Q or 0) + k * (w3 - (d.Q or 0)), (d.R or 0) + k * (-w2 - (d.R or 0))
		d.gira = d.P * d.su_f - d.R * d.su_u + d.Q * d.su_r
		d.avanti = (d.avanti or 0) + kv * (((d.x - assi0[4]) * a[1][1] + (d.y - assi0[5]) * a[1][2] + (d.z - assi0[6]) * a[1][3]) / dt - (d.avanti or 0))
	end
	assi0 = a
end
-- ultima misura; vel. angolari per differenza, filtrate a 0.15 s
local function misura(t, dt)
	local s = E('LoGetSelfData')
	if not s or not s.Position then return false end
	d.t, d.tipo, d.x, d.y, d.z, d.pru, d.bec, d.rol = t, s.Name, s.Position.x, s.Position.y, s.Position.z, s.Heading or 0, s.Pitch or 0, s.Bank or 0
	d.kt, d.ktv = (E('LoGetIndicatedAirSpeed') or 0) * KT, (E('LoGetTrueAirSpeed') or 0) * KT
	d.alt, d.agl, d.vs = E('LoGetAltitudeAboveSeaLevel') or 0, E('LoGetAltitudeAboveGroundLevel') or 0, E('LoGetVerticalVelocity') or 0
	d.alfa, d.beta = E('LoGetAngleOfAttack') or 0, E('LoGetAngleOfSideSlip') or 0
	local n = E('LoGetAccelerationUnits') or {}
	d.nx, d.ny, d.nz = n.x or 0, n.y or 0, n.z or 0
	if prima and dt > 0 then
		local k = lim(dt / .15, 0, 1)
		d.q = (d.q or 0) + k * ((d.bec - prima.bec) / dt - (d.q or 0))
		d.p = (d.p or 0) + k * (((d.rol - prima.rol + math.pi) % (2 * math.pi) - math.pi) / dt - (d.p or 0))
		d.r = (d.r or 0) + k * (((d.pru - prima.pru + math.pi) % (2 * math.pi) - math.pi) / dt - (d.r or 0))
	end
	prima = { bec = d.bec, rol = d.rol, pru = d.pru }
	corpo(dt); d.volte = d.kt / (350 - 35 * lim(d.alt / 6096, 0, 1)); pista(dt)      -- volte: rispetto al limite di ND fig. 1-62, come ov10_cues.h
	return true
end
local ass = { bec = 0, rol = 0, ped = 0, man = 0, fre = 0 }      -- assi mandati: barra (+ tirare), alettoni (+ destra), manetta 0..1, freni 0..1
local COLONNE = 't,fase,kt,kt_vera,alt_m,agl_m,vs_ms,beccheggio,rollio,prua,alfa,beta,nx,ny,nz,giri_sx,giri_dx,temp_sx,temp_dx,carb_int,carb_est,carrello,flap,arg38,arg9,arg11,barra,alettoni,manetta,freni,x,z,pedali,dist_m,lato_m,gs_kt,luce_m,traverso_kt,amm_ant,amm_sx,amm_dx,inversione,mag_dcs,rosa_mag,riserva_mag,griglia_mag,tacan_mag,annunciatore,arg87,arg426,arg427,arg428,arg190,arg193,arg194,arg208,rollio_gs,beccheggio_gs,imbardata_gs,coppia_sx,coppia_dx,trim_becc,arg2'
-- strumenti(0) sta piu' sotto: arrivano da fuori. Scarti in gradi, -180..180, dalla prua magnetica di DCS [Export.lua, LoGetMagneticYaw: radianti, verso NON PROVATO]
local argomento
local function scarto(a, b) return a and b and (a - b + 180) % 360 - 180 or nil end
local function riga()
	local e, m = E('LoGetEngineInfo') or {}, E('LoGetMechInfo') or {}
	local R, T = e.RPM or {}, e.Temperature or {}
	local v = { d.kt, d.ktv, d.alt, d.agl, d.vs, d.bec * DEG, d.rol * DEG, d.pru * DEG, d.alfa, d.beta, d.nx, d.ny, d.nz, R.left, R.right, T.left, T.right, e.fuel_internal, e.fuel_external,
		m.gear and m.gear.value, m.flaps and m.flaps.value, E('LoGetAircraftDrawArgumentValue', 38), E('LoGetAircraftDrawArgumentValue', 9), (E('LoGetAircraftDrawArgumentValue', 11)),
		ass.bec, ass.rol, ass.man, ass.fre, d.x, d.z, ass.ped, d.dist, d.lato, d.gs, d.luce, d.trav, E('LoGetAircraftDrawArgumentValue', 1), E('LoGetAircraftDrawArgumentValue', 6), (E('LoGetAircraftDrawArgumentValue', 4)) }
	v[40] = ass.inv and 1 or 0
	local mag, rosa, tac, ris = E('LoGetMagneticYaw'), argomento(106), argomento(123), argomento(354)
	mag = type(mag) == 'number' and mag * DEG % 360 or nil
	v[41], v[42], v[43], v[44], v[45], v[46] = mag, scarto(rosa and rosa * 360, mag), scarto(ris and ris * 360, mag), scarto(d.pru * DEG, mag), rosa and tac and (rosa + tac) % 1 * 360, (argomento(409))
	for i, n in ipairs({ 87, 426, 427, 428, 190, 193, 194, 208 }) do v[46 + i] = (E('LoGetAircraftDrawArgumentValue', n)) end
	v[55], v[56], v[57], v[58], v[59], v[60] = (d.P or 0) * DEG, (d.Q or 0) * DEG, (d.R or 0) * DEG, argomento(110), argomento(111), (argomento(139))      -- strumenti: coppia 1 = 3500 lb*ft, trim 1 = 20 lb a cabrare
	v[61] = (E('LoGetAircraftDrawArgumentValue', 2))                                  -- angolo del ruotino
	local r = { string.format('%.2f', d.t), fase }
	for i = 1, 61 do r[#r + 1] = type(v[i]) == 'number' and string.format('%.4f', v[i]) or '' end
	csv:write(table.concat(r, ','), '\n'); csv:flush()
end

-- ------------------------------------------------------------------ pilota. Guadagni STIMA, tarati al banco (prova_offline.py) con la DLL vera
local P = { ib = 0, im = .3, quota = nil, stallo = 0, picco = 0 }
local function manda()
	cmd(2001, lim(ass.bec, -1, 1)); cmd(2002, lim(ass.rol, -1, 1)); cmd(2003, lim(ass.ped, -1, 1))
	cmd(2004, 1 - 2 * lim(ass.man, 0, 1))                          -- manetta rovesciata: "Thrust values are inverted" [Export.lua]
	cmd(2101, 2 * lim(ass.fre, 0, 1) - 1)                          -- asse dei freni: 0.5 * (v + 1) in ov10_fm.cpp
	if ass.fsx then cmd(2112, 2 * lim(ass.fsx, 0, 1) - 1) end      -- solo il freno sinistro
	if ass.dif and ass.dif ~= 0 and ass.fre > 0 then               -- freni differenziali: + verso destra, cala il sinistro
		cmd(2112, 2 * lim(ass.fre * (1 - math.max(ass.dif, 0)), 0, 1) - 1); cmd(2113, 2 * lim(ass.fre * (1 + math.min(ass.dif, 0)), 0, 1) - 1)
	end
	ass.dif = nil
end
local function manetta(q, dt)
	if q.manetta then ass.man = q.manetta; P.im = q.manetta; return end
	local e = (q.kt or 150) - d.kt
	P.im = lim(P.im + .008 * e * dt, 0, 1); ass.man = lim(P.im + .03 * e, 0, 1)
end
local function timone(q, dt)                                     -- solo dove lo scenario lo chiede ("timone": true, un motore fermo): altrove i pedali fermi fanno vedere se l'aereo tira
	if not q.timone then P.pru, P.iy, ass.ped = nil, 0, 0; return end
	P.pru = P.pru or d.pru
	local e = (P.pru - d.pru + math.pi) % (2 * math.pi) - math.pi      -- prua in senso orario: verso noto, + = a destra come l'asse 2003
	P.iy = lim((P.iy or 0) + .5 * e * dt, -.8, .8); ass.ped = lim(2 * e + P.iy - 1.5 * (d.r or 0), -.95, .95)
end
local function ali(b)                                             -- ali livellate, o inclinate di b radianti; coi comandi molli a bassa velocita' serve piu' corsa
	local g = lim((150 / math.max(d.kt, 60)) ^ 2, .5, 3)
	local storto = math.abs(d.rol) * DEG
	local e = segno * d.rol - (b or 0)
	P.ir = lim((P.ir or 0) - .15 * e * .02, -.6, .6); if storto > 60 then P.ir = 0 end      -- con un'ala mancante la barra resta storta: serve l'integrale (guadagno STIMA)
	ass.rol = lim(P.ir - (.6 * e + .25 * segno * (d.p or 0)) * g, -1, 1)
	if not P.pru then ass.ped = storto > 10 and lim(-segno * d.rol, -.5, .5) * lim((160 / math.max(d.kt, 60)) ^ 4, 0, 1) or 0 end      -- ala bassa che non torna su: pedale dalla parte alta. Sotto 10 gradi i pedali restano fermi e si vede se l'aereo tira
	return g
end
local function verticale(vt, dt, max)                            -- barra per la velocita' verticale vt, m/s
	local g, e, q = ali(), vt - d.vs, segno_b * (d.q or 0)
	P.ib = lim(P.ib + .012 * e * dt * g, -.6, max)
	ass.bec = lim(P.ib + (.02 * e - .5 * q) * g, -.8, max)
	local storto = math.abs(d.rol) * DEG
	if storto > 35 or d.alfa > 14 and max < 1 then P.ib = lim(P.ib, -.6, .1); ass.bec = math.min(ass.bec, storto > 35 and .05 or .1) end      -- prima si raddrizza, poi si tira: tirando inclinati si entra in vite (d_danni, 27/12)
end
local pilota = {
	fermo = function(q) ass.bec, ass.rol, ass.ped, ass.man, ass.fre = 0, 0, 0, q.manetta or 0, 1 end,
	livella = function(q, dt)
		if q.quota_ft then P.quota = q.quota_ft * .3048 end
		P.quota = P.quota or d.alt; ass.fre = 0
		manetta(q, dt); timone(q, dt); verticale(lim((P.quota - d.alt) * .15, -(q.vs_max or 5), q.vs_max or 5), dt, .8)
	end,
	-- tiene la quota finche' puo' tirando sempre di piu'. Stallo: l'aereo affonda a piu' di 3 m/s con la barra oltre meta', oppure il muso cade da solo
	stallo = function(q, dt)
		P.quota = P.quota or d.alt; ass.fre = 0
		manetta(q, dt); verticale(lim((P.quota - d.alt) * .15, -1, 1), dt, 1)
		local cade = ass.bec > .45 and (d.vs < -3 or segno_b * (d.q or 0) < -.10)
		P.stallo = cade and P.stallo + dt or 0
		if P.stallo > .3 and not P.detto then P.detto = true; scrivi('STALLO', string.format('kt %.1f', d.kt), string.format('barra %.2f', ass.bec), string.format('vs %.1f', d.vs), string.format('rollio %.1f', d.rol * DEG)) end
	end,
	recupero = function(q, dt)                                    -- barra avanti fino a 8 gradi di muso giu', potenza; la quota nuova la prende il passo dopo [ND 4-7]
		P.quota, P.ib, ass.fre = nil, 0, 0
		manetta(q, dt); local g = ali()
		ass.bec = lim((.9 * ((q.assetto or -8) / DEG - segno_b * d.bec) - .5 * segno_b * (d.q or 0)) * g, d.kt > 200 and -.28 or -.5, .5)
	end,
	-- tira fino a q.g e li tiene; q.alettoni: barra di lato per tutta la tirata. Guadagni STIMA: mezza corsa vale circa 3.5 g [legge di sforzo della DLL]
	tira = function(q, dt)
		P.quota, ass.fre = nil, 0; manetta(q, dt); ali(); if q.alettoni then ass.rol = q.alettoni end
		P.gt = math.min(q.g, (P.gt or d.ny or 1) + 3.5 * dt)      -- 3.5 g al secondo: con 5 il pilota di prova sforava di 0.8 g
		local e = P.gt - (d.ny or 1); P.ig = lim((P.ig or 0) + .10 * e * dt, -.2, .2); ass.bec = lim(.10 * (P.gt - 1) + .03 * e + P.ig, -.6, 1)
	end,
	-- rullaggio a q.gs nodi rispetto al suolo, pedali fissi q.pedali, freno di sinistra q.freno_sx
	rulla = function(q, dt)
		local v = d.ktv or 0; local e = (q.gs or 8) - v; P.im = lim(P.im + .02 * e * dt, 0, .5); ass.man = lim(P.im + .03 * e, 0, .6)
		ass.bec, ass.rol, ass.ped, ass.fre, ass.fsx = 0, 0, q.pedali or 0, q.freno_sx and 0 or lim(-.08 * (e + 1), 0, .5), q.freno_sx      -- al minimo di volo da solo passa i 18 kt
	end,
	mani_libere = function(q, dt) manetta(q, dt); ass.bec, ass.rol, ass.ped, ass.fre = 0, 0, 0, 0 end,      -- per le frecce della tastiera: gli assi stanno fermi
}
-- q.vento: col vento al traverso l'aereo nasce in derapata e il rollio che ne viene copre l'impulso (28/12: 0.0 gradi con l'aereo ai comandi): vale solo il beccheggio, verso del rollio +1.
-- impulsi di 0.6 s: prima gli alettoni a destra, poi barra indietro. Dicono se gli assi arrivano all'EFM (NON PROVATO) e il verso delle misure
pilota.prova_assi = function(q, dt, tp)
	manetta(q, dt); ass.fre, ass.rol, ass.bec = 0, 0, 0
	if tp < .1 then P.r0, P.b0 = d.rol, d.bec
	elseif tp < .7 then ass.rol = .4; P.dr = d.rol - P.r0
	elseif tp < 1.0 then P.dr = d.rol - P.r0
	elseif tp < 3.5 then
		if not q.vento then segno = P.dr < 0 and -1 or 1 end; verticale(0, dt, .8); P.b0, P.v0, P.bb = d.bec, d.vs, ass.bec
	elseif tp < 4.1 then ali(); ass.bec = P.bb + .12
	elseif tp < 4.3 then ali(); ass.bec = P.bb; P.db = d.bec - P.b0
	else
		if not P.detto_assi then
			P.detto_assi = true; segno_b = P.db < 0 and -1 or 1
			assi_ok = (q.vento or math.abs(P.dr) * DEG > 2) and math.abs(P.db) * DEG > .5
			scrivi('ASSI', assi_ok and 'arrivano' or 'NON ARRIVANO', string.format('rollio %.1f gradi', P.dr * DEG), string.format('beccheggio %.1f gradi', P.db * DEG), 'versi ' .. segno .. ' ' .. segno_b)
		end
		verticale(0, dt, .8)
	end
end

-- ------------------------------------------------------------------ decollo e atterraggio sulla pista di C.pista. Guadagni STIMA, tarati nel finto DCS; ogni misura va in eventi.txt come MISURA|nome|valore e la legge report.py
local FT = .3048
local function misurato(n, v) scrivi('MISURA', n, string.format('%.1f', v)) end
local function asse()                                            -- inclinazione che riporta sull'asse pista: prima una velocita' di lato, poi il rollio che la da'
	return lim(.09 * (lim(-.15 * d.lato, -6, 6) - (d.vlato or 0)), -.26, .26)
end
local function sterzo(dt)                                        -- a terra: pedali per la prua della pista, corretta fino a 4 gradi per tornare sull'asse
	local e = lim(-.006 * d.lato - .012 * (d.vlato or 0), -.07, .07) - d.storta
	P.is = lim((P.is or 0) + 1.2 * e * dt, -.6, .6); ass.ped = lim(5 * e + P.is - 1.8 * (d.r or 0), -1, 1)
	-- sotto gli 80 kt, oltre un terzo di pedale, si alleggerisce il freno del lato opposto: il ruotino e' libero e il timone cala. Il manuale vuole frenata, inversione e sterzo differenziali [ND 3-15]; quanto e' STIMA
	ass.dif = (d.gs or 99) < 80 and lim((math.abs(ass.ped) - .33) * 1.5, 0, 1) * (ass.ped < 0 and -1 or 1) or 0
end
local function muso(th, dt, k)                                   -- barra per l'assetto th, radianti; k = 1 al decollo, .5 in finale: regge 0.2 s di ritardo dei comandi
	local g, e = lim(120 / math.max(d.kt, 50), .5, 2.4), th - segno_b * d.bec
	k = k or 1; P.ib = lim(P.ib + 1.2 * k * g * e * dt, -.6, .8); ass.bec = lim(P.ib + k * g * (5 * e - 2.2 * segno_b * (d.q or 0)), -.8, 1)
end
local function discesa(vt, dt)                                   -- velocita' verticale vt tenuta con l'assetto, non con la barra: coi flap giu' cosi' non pendola
	local e = lim((vt - d.vs) / (math.max(d.ktv, 50) / KT), -.12, .12)
	P.th = lim((P.th or segno_b * d.bec) + .35 * e * dt, -12 / DEG, 14 / DEG); muso(lim(P.th + .7 * e, -12 / DEG, 14 / DEG), dt, .5)
end
local function potenza(kt, dt)                                   -- manetta per la velocita', smorzata dall'accelerazione
	local e = kt - d.kt; if P.kt0 and dt > 0 then P.ak = (P.ak or 0) + lim(dt / .5, 0, 1) * ((d.kt - P.kt0) / dt - (P.ak or 0)) end; P.kt0 = d.kt
	P.im = lim(P.im + (.004 * e - .004 * (P.ak or 0)) * dt, 0, 1); ass.man = lim(P.im + .025 * e - .04 * (P.ak or 0), 0, 1)
end
-- decollo normale [ND 3-12]: potenza tutta coi freni, rilascio, pedali per la prua, barra indietro 5 KIAS sotto la velocita' del diagramma (q.anticipo_kt: meno col vento al limite), alettoni nel vento.
-- In aria q.salita_kt e' la velocita' da tenere con la barra; senza, si accelera a 8 gradi di muso
pilota.decollo = function(q, dt)
	local D = P.D or { t = 0 }; P.D = D; D.t = D.t + dt
	ass.man = lim(D.t / 2, 0, 1); D.fermo = D.fermo or segno_b * d.bec      -- assetto sulle ruote prima di dare potenza
	if not D.via then
		ass.fre, ass.bec, ass.rol, ass.ped = 1, 0, 0, 0
		if D.t > 3 or D.t > .5 and (d.gs or 0) > 2 then D.via, D.x = D.t, d.dist; misurato('rilascio_manetta', ass.man) end      -- sotto 13500 lb i freni possono non tenere [ND 3-17]
		return
	end
	ass.fre = 0
	if not D.su then
		sterzo(dt); ass.rol = lim(-.6 * segno * d.rol - .015 * (d.trav or 0), -.5, .5); ass.bec = 0
		D.scarto = math.max(D.scarto or 0, math.abs(d.lato)); D.storta = math.max(D.storta or 0, math.abs(d.storta))
		if d.kt > q.kt - (q.anticipo_kt or 5) then
			if not D.tira then D.tira = true; D.th, P.ib = segno_b * d.bec, .45; misurato('rotazione_kt', d.kt) end
			D.th = math.min(D.th + 12 / DEG * dt, 8 / DEG); muso(D.th, dt)      -- 12 gradi al secondo, STIMA: a 7 kt/s l'assetto deve arrivare in un secondo
			if not D.muso and segno_b * d.bec - D.fermo > 1.5 / DEG then D.muso = true; misurato('muso_su_kt', d.kt) end
		end
		if d.luce < 0 then D.aria, D.kts, D.xs = 0, d.kt, d.dist else D.aria = (D.aria or 0) + dt end      -- vale l'ultimo istante con le ruote a terra
		if D.aria > .3 and D.xs then
			D.su, D.alt = true, d.alt; misurato('stacco_kt', D.kts); misurato('corsa_decollo_ft', (D.xs - D.x) / FT); misurato('scarto_corsa_m', D.scarto); misurato('storta_corsa_gradi', D.storta * DEG)
			P.ir, D.ped, D.th = 0, ass.ped, nil
		end
		return
	end
	ali(asse()); D.ped = D.ped - D.ped * lim(dt / 1.5, 0, 1); ass.ped = D.ped
	if not D.ostacolo and d.luce > 50 * FT then D.ostacolo = true; misurato('ostacolo_50ft_ft', (d.dist - D.x) / FT) end
	if not D.ricade then D.min = math.min(D.min or 99, d.luce); if d.luce > 10 then D.ricade = true; misurato('luce_minima_dopo_stacco_m', D.min) end end
	if q.salita_kt then
		local e = d.kt - q.salita_kt
		D.th = lim((D.th or 8 / DEG) + .004 * e * dt, 6 / DEG, 20 / DEG); muso(lim(D.th + .008 * e, 6 / DEG, 22 / DEG), dt)      -- mai sotto 6 gradi: accelerando si sale comunque
	else muso(8 / DEG, dt) end
end
-- urti voluti (k_schianto_*): livellato, poi giu' verso un punto della pista (q.punto_m oltre la mira) a q.vs m/s o col muso a q.muso gradi, senza richiamata; toccato il suolo, comandi al centro e manetta al minimo.
-- Le misure si scrivono un metro e mezzo prima (di muso tocca prima la torretta): se l'aereo e' distrutto al contatto DCS non da' piu' dati
pilota.schianto = function(q, dt)
	local S = P.S or { pend = q.muso and math.tan(-q.muso / DEG) or q.vs * KT / q.kt }; P.S = S
	local alto = d.agl - (q.ruote and 2.2 or 1.25)                 -- origine sul suolo al contatto: ruote, o torretta e sponsoni
	if not S.visto and alto < (q.muso and 3.5 or 1.5) then
		S.visto = true; misurato('contatto_vs', -d.vs); misurato('contatto_kt', d.kt); misurato('contatto_assetto_gradi', segno_b * d.bec * DEG); misurato('contatto_rollio_gradi', segno * d.rol * DEG)
	end
	S.giu = S.giu or alto < .02
	if S.giu then ass.bec, ass.rol, ass.ped, ass.man, ass.fre = 0, 0, 0, 0, 0; return end
	S.quota = S.quota or d.alt; S.scende = S.scende or d.dist > (q.punto_m or 400) - alto / S.pend
	ass.fre, ass.ped = 0, 0; ali(asse()); potenza(q.kt, dt)
	if S.scende and q.muso then muso(q.muso / DEG, dt, .5) else discesa(S.scende and -q.vs or lim((S.quota - d.alt) * .15, -4, 4), dt) end
end
-- atterraggio [ND 3-14, 3-15, 3-17]: quota fino al sentiero di 3 gradi, potenza per la velocita', barra per il sentiero, richiamata leggera, potenza al minimo al contatto, muso giu', leve a GROUND START e poi FULL REVERSE,
-- freni crescenti. Col vento al traverso prua nel vento fino a 25 m, poi ala bassa e pedali
pilota.atterraggio = function(q, dt)
	local L = P.L or { t = 0 }; P.L = L
	local tan3, gs = math.tan((q.sentiero or 3) / DEG), math.max(d.gs or q.kt, 30) / KT
	if not L.terra then
		local h, vt = d.alt - C.pista.quota + RUOTA.y, nil
		local sent = -d.dist * tan3                                    -- altezza del sentiero qui
		L.quota = L.quota or d.alt; L.scende = L.scende or sent < h + 1.5 * gs * tan3      -- 1.5 s d'anticipo per la variazione d'assetto
		vt = L.scende and lim(-gs * tan3 + .25 * (sent - h), -6.5, 1) or lim((L.quota - d.alt) * .15, -4, 4)
		local r = q.richiamata_m or 8
		if L.scende and d.luce < r then vt = math.max(vt, -(1.2 + (gs * tan3 - 1.2) * lim(d.luce / r, 0, 1))) end
		local b = asse()
		if L.scende and d.luce < 25 then
			L.granchio = L.granchio or d.storta; b = b + .8 * L.granchio * lim((25 - d.luce) / 10, 0, 1)
			P.is = lim((P.is or 0) - 1.2 * d.storta * dt, -.8, .8); ass.ped = lim(-3 * d.storta - 1.2 * (d.r or 0) + P.is, -1, 1)
			L.ped = ass.ped
		end
		if d.luce > r / 2 then potenza(q.kt, dt) end                  -- negli ultimi metri la potenza resta dov'e': si vola fino al contatto [ND 3-17]
		ali(b); discesa(vt, dt); if L.ped then ass.ped = L.ped else ass.ped = 0 end
		ass.fre = 0
		if d.luce < -.01 then
			L.terra, L.x, L.is, P.is = true, d.dist, 0, .3 * (L.ped or 0)      -- il piede si lascia quasi tutto: tenerlo, col ruotino libero, porta la prua sottovento di 5 gradi [DCS, 29/12]
			misurato('contatto_fpm', -(L.vs or d.vs) / FT * 60); misurato('contatto_kt', d.kt); misurato('contatto_dist_m', d.dist); misurato('contatto_lato_m', d.lato)
			misurato('contatto_storta_gradi', d.storta * DEG); misurato('contatto_assetto_gradi', segno_b * d.bec * DEG); misurato('contatto_rollio_gradi', segno * d.rol * DEG)
		end
		L.vs = d.vs; return
	end
	L.t = L.t + dt; L.su = d.luce > .05 and (L.su or 0) + dt or 0; L.giu = d.luce < -.05 and (L.giu or 0) + dt or 0
	L.rimbalzo = math.max(L.rimbalzo or 0, d.luce); L.scarto = math.max(L.scarto or 0, math.abs(d.lato - (L.y or d.lato))); L.y = L.y or d.lato
	sterzo(dt); ass.rol = lim(-.6 * segno * d.rol + 1.2 * (L.granchio or 0), -.5, .5)      -- barra nel vento
	ass.bec = d.kt > 40 and -.1 or 0
	local giu = segno_b * d.bec < 2.5 / DEG or L.t > 2                -- muso abbassato
	-- inversione: comando ReverseOn (10003), poi la manetta va da GROUND START a FULL REVERSE. Con le ruote staccate la DLL rimette la manetta in avanti: quindi prima si chiude
	if q.inversione == false then                                    -- eliche a GROUND START: leva dietro il fermo ma manetta al minimo, niente inversione [ND 1-19]
		ass.man = 0
		if not ass.inv and not L.fatta and L.giu > .3 then ass.inv = true; cmd(10003); misurato('ground_start_dopo_s', L.t) end
		if ass.inv and L.t > 3 and d.gs < 1 then L.fatta = true; ass.inv = nil; cmd(10004) end
	elseif q.inversione == 'minimo' then ass.man = 0                  -- leva lasciata a FLIGHT IDLE: resta spinta e la corsa si allunga [ND 1-19]
	else
		if not ass.inv and not L.fatta and L.giu > .3 then ass.inv = true; cmd(10003); misurato('inversione_dopo_s', L.t) end
		local piena = ass.inv and giu and d.kt < 100 and L.su < .05 and d.gs > 12
		ass.man = L.su > .05 and 0 or lim(ass.man + (piena and 2 or -2) * dt, 0, ass.inv and 1 or 0)
		if ass.inv and L.t > 3 and d.gs < 12 and ass.man == 0 then L.fatta = true; ass.inv = nil; cmd(10004) end
	end
	ass.fre = giu and L.giu > .2 and (q.freno or .6) * lim(1.1 - .8 * (d.kt / q.kt) ^ 2, .2, 1) or 0      -- quanto regge il peso sulle ruote: ali ancora portanti, frenata moderata [ND 3-17: massima senza slittare]
	if not L.fermo and d.gs < 1 then
		L.fermo = true; misurato('corsa_atterraggio_ft', (d.dist - L.x) / FT); misurato('arresto_s', L.t); misurato('scarto_corsa_m', L.scarto); misurato('rimbalzo_m', math.max(L.rimbalzo, 0)); misurato('arresto_lato_m', d.lato)
	end
	if L.fermo then ass.fre, ass.man = 1, 0 end
end

-- ------------------------------------------------------------------ manovre agli estremi (j_*): stesse manovre dei banchi fm/test/comandi.cpp ed estremi.cpp. Guadagni STIMA, tarati nel finto DCS
-- q.nome = prefisso delle misure; d.fatto = 1 quando la manovra e' finita ("finche": {"campo": "fatto", "piu": 0.5}). Sotto q.minimo_m dal suolo la prova si interrompe, vedi sicurezza()
do
	local function due(n, v) scrivi('MISURA', n, string.format('%.2f', v)) end
	local function giro(a) return (a + math.pi) % (2 * math.pi) - math.pi end
	local function stato(q) local N = P.N or { t = 0 }; P.N = N; return N end
	local function per_g(gt, dt)                                    -- barra per il fattore di carico gt; vicino allo stallo si smette di tirare
		P.gt = P.gt or math.max(d.ny, 0); P.gt = P.gt + lim(gt - P.gt, -4 * dt, 3.5 * dt); local s = lim((190 / math.max(d.kt, 60)) ^ 2, .3, 1)
		local e = P.gt - d.ny; P.ig = lim((P.ig or 0) + .10 * s * e * dt, -.2, .2); ass.bec = lim(s * (.10 * (P.gt - 1) + .03 * e) + P.ig, -.6, .8)      -- a 300 kt la stessa barra da' piu' del doppio dei g
		if d.alfa > 13 then ass.bec = math.min(ass.bec, .35 - .05 * (d.alfa - 13)) end
	end
	local function ali_dritte(b, k)                                 -- rollio verso b radianti per la via piu' corta, da qualunque assetto, senza pedali
		local g = lim((150 / math.max(d.kt, 60)) ^ 2, .4, 3); ass.rol = lim(-(k or 1) * (1.2 * giro(segno * d.rol - (b or 0)) + .35 * (d.P or 0)) * g, -1, 1)
	end
	-- rimessa da qualunque assetto: prima le ali, scaricando se l'aereo e' oltre 60 gradi, poi richiamata a q.g (2.5) e volo livellato a q.kt. Con q.nome misura i colpi di lato e l'imbardata; con q.motori anche dopo quanti secondi a g positivi i giri di sinistra tornano entro il 5% dei destri
	pilota.rimetti = function(q, dt)
		local N, storto = stato(q), math.abs(d.rol) * DEG; ass.fre, ass.ped = 0, 0; N.t = N.t + dt
		if q.nome then N.lato, N.imb = math.max(N.lato or 0, math.abs(d.nz)), math.max(N.imb or 0, math.abs(d.R or 0) * DEG) end
		if q.motori and not N.giri then
			local R = (E('LoGetEngineInfo') or {}).RPM or {}; N.su = N.su or d.ny > .1 and N.t; N.sotto = N.sotto or (R.left or 0) < .95 * (R.right or 0)
			if N.su and N.sotto and (R.left or 0) >= .95 * (R.right or 1e9) then N.giri = N.t - N.su; due(q.nome .. '_giri_tornano_s', N.giri) end
		end
		if not N.liv then
			ali_dritte(0); P.ir = storto < 45 and lim((P.ir or 0) - .3 * segno * d.rol * dt, -.6, .6) or 0; ass.rol = lim(ass.rol + P.ir, -1, 1)      -- integrale: con un pezzo mancante la barra resta storta
			if q.manetta then ass.man = q.manetta elseif d.vs < -8 and d.kt > (q.kt or 150) then ass.man = 0 else ass.man = 1 end
			if storto > 60 then per_g(.5, dt) elseif d.vs > 3 then per_g(.6, dt) else per_g(lim((d.kt / 95) ^ 2 * .7, 1, q.g or 2.5), dt) end
			if storto < 20 and math.abs(d.vs) < 4 then N.liv = true; P.quota, P.ib, P.im = d.alt, lim(ass.bec, -.2, .2), .5; if q.nome then due(q.nome .. '_quota_livellato_m', d.alt); if P.da_vite then due(q.nome .. '_persi_ft', (P.da_vite - d.alt) / FT); P.da_vite = nil end end end
			return
		end
		pilota.livella(q, dt); N.ok = (storto < 6 and math.abs(d.vs) < 3) and (N.ok or 0) + dt or 0
		if N.ok > 1.5 and N.t > (q.almeno_s or 0) and not d.fatto then d.fatto = 1; if q.nome then due(q.nome .. '_lato_g', N.lato); due(q.nome .. '_imbardata_gs', N.imb) end end
	end
	-- picchiata col muso a -q.angolo gradi (4 gradi al secondo) e manetta q.manetta, oppure velocita' q.kt con la potenza; q.volte: velocita' in volte il limite di ND 1-62, d.volte
	pilota.picchia = function(q, dt)
		local N = stato(q); ass.fre, ass.ped, P.quota = 0, 0, nil
		ali(0); ass.ped = 0; N.th = N.th or segno_b * d.bec; N.th = N.th + lim(-q.angolo / DEG - N.th, -(q.gradi_s or 5) / DEG * dt, (q.gradi_s or 5) / DEG * dt); muso(N.th, dt, lim(110 / math.max(d.kt, 60), .3, .6))      -- in velocita' guadagni bassi, o con 0.2 s di ritardo dei comandi pendola
		if q.volte then potenza(q.volte * (350 - 35 * lim(d.alt / FT / 20000, 0, 1)), dt) elseif q.manetta then ass.man, P.im = q.manetta, q.manetta else potenza(q.kt, dt) end
	end
	-- barra laterale a fondo (q.verso 1 destra) finche' l'aereo ha girato di q.gradi, equilibratore fermo dov'era; poi ali livellate. Inclinazione = integrale della velocita' di rollio.
	-- rateo = media dopo 1.3 s, a regime; rateo_slm = lo stesso per KIAS / TAS: a pari KIAS il rollio cresce con la velocita' vera, manuali e banco sono a quota zero
	pilota.rollata = function(q, dt, tp)
		local N, v = stato(q), q.verso or 1; ass.fre, ass.ped = 0, 0; manetta(q, dt)
		if tp < (q.prepara_s or 0) then P.quota = P.quota or d.alt; verticale(lim((P.quota - d.alt) * .15, -3, 3), dt, .8); ass.ped = 0; return end
		if not N.via then N.via, N.gradi, N.max, N.lato, N.kt, N.bec = true, 0, 0, 0, d.kt, lim(P.ib, -.3, .3); due(q.nome .. '_kt', d.kt) end
		N.t = N.t + dt; local p = v * (d.P or 0) * DEG
		if not N.giu then
			N.gradi = N.gradi + p * dt; N.max, N.lato = math.max(N.max, p), math.max(N.lato, math.abs(d.nz)); ass.rol, ass.bec = v, N.bec
			if N.t > 1.3 then N.s, N.e, N.n = (N.s or 0) + p * dt, (N.e or 0) + p * d.kt / math.max(d.ktv, 1) * dt, (N.n or 0) + dt end
			if not N.un and N.t >= 1 then N.un = true; due(q.nome .. '_gradi_1s', N.gradi) end
			if N.gradi >= q.gradi then N.giu = true; due(q.nome .. '_tempo_s', N.t); due(q.nome .. '_rateo_max', N.max); if N.n then due(q.nome .. '_rateo', N.s / N.n); due(q.nome .. '_rateo_slm', N.e / N.n) end; due(q.nome .. '_lato_g', N.lato); d.fatto = 1 end
		end
		if N.giu then ali_dritte(0); per_g(1, dt) end
	end
	-- pedale a fondo (q.verso 1 destro) per q.tieni_s, ali tenute con la barra, equilibratore fermo dov'era come nel banco (a 100 kt, tenendo il muso, si stalla). scatto = quanto cambia il carico laterale in un decimo di secondo
	pilota.piede = function(q, dt, tp)
		local N = stato(q); ass.fre = 0; manetta(q, dt); local prima = tp < (q.prepara_s or 0); if prima then P.quota = P.quota or d.alt; verticale(lim((P.quota - d.alt) * .15, -3, 3), dt, .8) else N.b = N.b or lim(P.ib, -.3, .4); ass.bec = N.b end
		local su = tp >= (q.prepara_s or 0) and tp < (q.prepara_s or 0) + (q.tieni_s or 3)
		ali_dritte(0); ass.ped = su and (q.verso or 1) or 0
		if su and not N.via then N.via, N.lato, N.beta, N.scatto = true, 0, 0, 0; due(q.nome .. '_kt', d.kt) end
		if N.via then
			if su then N.lato, N.beta = math.max(N.lato, math.abs(d.nz)), math.max(N.beta, math.abs(d.beta)) end
			N.t = N.t + dt; if N.t >= .1 then if N.z then N.scatto = math.max(N.scatto, math.abs(d.nz - N.z)) end; N.z, N.t = d.nz, 0 end
			N.fine = not su and (N.fine or 0) + dt or 0
			if N.fine > 2 and not d.fatto then d.fatto = 1; due(q.nome .. '_lato_g', N.lato); due(q.nome .. '_derapata', N.beta); due(q.nome .. '_scatto_g', N.scatto) end
		end
	end
	-- si vola a velocita' verticale q.vs con la barra e si trimma finche' la barra non serve piu', come fa un pilota (un colpetto ogni mezzo secondo, lungo quanto serve: il trim fa tutta la corsa in 10 s). Finito dopo 2 s con la barra al centro e la velocita' giusta: libbre dall'indicatore (fondo scala 20 lb, ND 4-1)
	pilota.trimma = function(q, dt)
		local N = stato(q); ass.fre = 0; if q.manetta then manetta(q, dt) else potenza(q.kt, dt) end; N.t = N.t + dt; verticale(q.vs or 0, dt, .8); ass.ped = 0
		N.b = (N.b or ass.bec) + lim(dt / 1.5, 0, 1) * (ass.bec - (N.b or ass.bec)); local w = N.b
		if N.t > (N.poi or 1) and math.abs(w) > .004 then N.poi, N.stacca, N.tasto = N.t + .5, N.t + lim(4 * math.abs(w), .02, .4), w > 0 and 95 or 96 end
		if N.stacca then if N.t < N.stacca then cmd(N.tasto) else N.stacca = nil; cmd(215) end end
		N.ok = N.t > 5 and math.abs(d.vs - (q.vs or 0)) < 1 and math.abs(w) < .006 and math.abs(d.kt - (q.kt or d.kt)) < 2 and (N.ok or 0) + dt or 0
		if N.ok > 2 and not d.fatto then d.fatto = 1; cmd(215); local x = argomento(139); if x then due(q.nome .. '_trim_lb', 20 * x) end; due(q.nome .. '_kt', d.kt) end
	end
	-- comandi del tutto liberi, manetta ferma dov'era: quanto si allontana da solo
	pilota.molla = function(q, dt)
		local N = stato(q); ass.bec, ass.rol, ass.ped, ass.fre = 0, 0, 0, 0; N.t = N.t + dt; N.y, N.k = N.y or d.alt, N.k or d.kt
		N.vs, N.dk = math.max(N.vs or 0, math.abs(d.vs - (q.vs or 0))), math.max(N.dk or 0, math.abs(d.kt - N.k))
		if N.t > q.durata - .3 and not N.detto then N.detto = true; due(q.nome .. '_vs_max', N.vs); due(q.nome .. '_kt_persi', N.dk); due(q.nome .. '_rollio', math.abs(d.rol) * DEG) end
	end
	-- manetta a gradino: q.da per q.prepara_s, poi q.a. Coppia dallo strumento sinistro (1 = 3500 lb*ft, ND fig. 1-27), spinta dal carico longitudinale (nx tolta la resistenza di prima)
	pilota.manettata = function(q, dt, tp)
		local N = stato(q); P.quota, ass.fre = P.quota or d.alt, 0; verticale(lim((P.quota - d.alt) * .15, -3, 3), dt, .8); ass.ped = 0
		local su = tp >= q.prepara_s; ass.man = su and q.a or q.da; P.im = ass.man; local c = argomento(110) or 0; c = c * 3500
		if not su then N.c0, N.x0 = c, d.nx; return end
		N.t = N.t + dt; N[#N + 1] = { N.t, c, d.nx }; N.max, N.xmax = math.max(N.max or 0, c), math.max(N.xmax or -9, d.nx)
		if N.t > (q.guarda_s or 8) and not d.fatto then
			d.fatto = 1; local cf, tc, tx, xf = c, 0, 0, q.a > q.da and N.xmax or d.nx
			for _, s in ipairs(N) do if math.abs(s[2] - cf) > .05 * math.abs(cf - N.c0) then tc = s[1] end; if tx == 0 and math.abs(s[3] - N.x0) >= .95 * math.abs(xf - N.x0) then tx = s[1] end end
			due(q.nome .. '_coppia_prima', N.c0); due(q.nome .. '_coppia_dopo', cf); due(q.nome .. '_coppia_95_s', tc); due(q.nome .. '_spinta_95_s', tx); due(q.nome .. '_coppia_max', N.max); due(q.nome .. '_coppia_colpo', N.max / math.max(N.c0, 1)); due(q.nome .. '_colpo_nx', N.xmax - N.x0)
		end
	end
	-- vite [ND 4-6, 4-7] come estremi.cpp: minimo, barra tutta indietro in 1.5 s, allo stallo pedale a fondo (q.verso 1 destro), q.giri giri; poi carrello e flap su, piede contrario, barra appena avanti, finche' smette.
	-- q.rovescia: entra gia' rovescio, barra avanti e in rimessa al centro
	pilota.vite = function(q, dt)
		local N, v = stato(q), q.verso or 1; N.t = N.t + dt; ass.fre, ass.rol, ass.man = 0, 0, 0; local w = -(d.gira or 0) * v      -- + = nel verso del piede
		if not N.via then
			if q.rovescia then N.via, N.t = true, 0
			else
				P.quota = P.quota or d.alt; verticale(lim((P.quota - d.alt) * .15, -1, 1), dt, 1); ass.ped = 0; ass.man = 0
				if d.kt < (q.kt or 100) then N.via, N.t, N.b = true, 0, ass.bec end
			end
			if N.via then N.giri, N.alt, N.n, N.g, N.a, N.ng = 0, d.alt, 0, 0, 0, 0; due(q.nome .. '_entrata_kt', d.kt) end
			return
		end
		N.giri = N.giri + w * dt / (2 * math.pi)
		if not N.esce then
			local k = lim(N.t / 1.5, 0, 1); ass.bec = q.rovescia and -k or N.b + (1 - N.b) * k; ass.ped = (q.rovescia or N.t > 1) and v * lim(N.t - (q.rovescia and 0 or 1), 0, 1) or 0
			if N.giri > (q.giri or 4) * .4 then N.n, N.g, N.a, N.ng = N.n + dt, N.g + w * dt, N.a + d.alfa * dt, N.ng + d.ny * dt; N.y0, N.g0 = N.y0 or d.alt, N.g0 or N.giri end
			if N.giri >= (q.giri or 4) or N.t > (q.tieni_s or 40) then
				N.esce, N.t, N.g1, N.y1 = true, 0, N.giri, d.alt; cmd(10006); cmd(430)
				due(q.nome .. '_giri', N.giri); if N.n > 0 then due(q.nome .. '_gradi_s', N.g / N.n * DEG); due(q.nome .. '_incidenza', N.a / N.n); due(q.nome .. '_ny', N.ng / N.n) end
				if N.g0 and N.giri - N.g0 > .3 then due(q.nome .. '_ft_giro', (N.y0 - d.alt) / FT / (N.giri - N.g0)) end
			end
			return
		end
		N.ferma = N.ferma or w < 5 / DEG and math.abs(d.alfa) < 16                                                                    -- rotazione ferma: pedali al centro, come dice ND 4-7; tenuti a fondo, in picchiata fanno rollare
		ass.ped, ass.bec = N.ferma and 0 or -v, q.rovescia and 0 or -.15
		if math.abs(w) < 15 / DEG and math.abs(d.alfa) < 16 and math.abs(d.P or 0) < 40 / DEG and not d.fatto then
			d.fatto = 1; ass.ped = 0; due(q.nome .. '_giri_rimessa', math.abs(N.giri - N.g1)); due(q.nome .. '_rimessa_s', N.t); P.da_vite = N.y1
		end
	end
	-- tira a q.g fino alla verticale (q.assetto gradi), la tiene a manetta q.manetta, a q.lascia_kt minimo e comandi al centro finche' il muso non e' tornato 30 gradi sotto l'orizzonte.
	-- La direzione della verticale si legge negli assi dell'aereo: gli angoli di Eulero la' non servono
	pilota.verticale_su = function(q, dt)
		local N = stato(q); ass.fre, ass.rol, ass.ped = 0, 0, 0; P.quota = nil
		if not N.lascia then
			ass.man = q.manetta or 1; local e = math.atan2(d.su_u, d.su_f) - (90 - (q.assetto or 85)) / DEG; local lato = math.atan2(d.su_r, math.max(d.su_f, .2))
			if e > .35 then per_g(q.g or 3, dt); N.b = ass.bec; ali_dritte(0, d.su_f < .5 and 1 or 0)
			else local g = lim((150 / math.max(d.kt, 50)) ^ 2, .5, 4); N.i = lim((N.i or 0) + .3 * e * dt, -.4, .4); ass.bec = lim(N.i + (1.2 * e - .8 * (d.Q or 0)) * g, -.8, .8); ass.ped = lim(.8 * lato * g - .6 * (d.R or 0) * g, -.6, .6); ass.rol = lim(-.3 * (d.P or 0) * g, -.5, .5) end
			if d.su_f > .9 and d.kt < q.lascia_kt then N.lascia, N.t, N.dietro, N.q = true, 0, 0, 0; due(q.nome .. '_assetto', math.asin(lim(d.su_f, -1, 1)) * DEG); due(q.nome .. '_quota_lascia_m', d.alt) end
			return
		end
		N.t = N.t + dt; ass.man, ass.bec = 0, 0; N.dietro, N.q = math.max(N.dietro, -(d.avanti or 0) * KT), math.max(N.q, math.abs(d.Q or 0) * DEG); N.cima = math.max(N.cima or 0, d.alt)
		if d.su_f < -.5 and not d.fatto then d.fatto = 1; due(q.nome .. '_indietro_kt', N.dietro); due(q.nome .. '_muso_giu_s', N.t); due(q.nome .. '_beccheggio_max', N.q); due(q.nome .. '_cima_m', N.cima) end
	end
	-- muso su di 8 gradi, mezzo rollio e volo rovescio livellato: il muso si tiene spingendo, e ci arriva piano (0.12 rad/s) per restare verso -1 g. Finito dopo q.negativi_s sotto 0.1 g (la soglia di ov10_negg.h). Pedali contro l'imbardata, per quando manca un motore
	pilota.rovescio = function(q, dt)
		local N = stato(q); N.t = N.t + dt; ass.fre = 0; manetta(q, dt); P.quota = P.quota or d.alt
		local e = giro(segno * d.rol - math.pi); local g = lim((150 / math.max(d.kt, 60)) ^ 2, .4, 2.5)
		ass.rol = lim(-(1.2 * e + .35 * (d.P or 0)) * g, -1, 1)
		if not N.via then N.via = segno_b * d.bec > .13 or N.t > 4; ali(0); muso(.15, dt, .7); return end
		N.su = N.su or math.abs(e) < .5
		if not N.su then ass.ped, ass.bec = 0, 0
		else
			local v = math.max(d.ktv, 60) / KT; local x = lim((lim((P.quota - d.alt) * .1, -6, 6) - d.vs) / v, -.12, .12); N.th = lim((N.th or .1) + .3 * x * dt, -.05, .35)
			N.tg = N.tg or segno_b * d.bec; N.tg = N.tg + lim(N.th + .7 * x - N.tg, -.12 * dt, .12 * dt); local th = N.tg - segno_b * d.bec; N.i = lim((N.i or -.12) - .4 * th * dt, -.8, .1); ass.bec = lim(N.i - (1.2 * th + .6 * (d.Q or 0)) * g, -.9, .3)
			if d.alfa < -12 then ass.bec = math.max(ass.bec, -.35) end      -- oltre si stalla rovesci
			N.ip = lim((N.ip or 0) - .5 * (d.R or 0) * dt, -.8, .8); ass.ped = lim(N.ip - 1.5 * (d.R or 0), -1, 1)
		end
		N.neg = (N.neg or 0) + (d.ny < .1 and dt or 0); N.min = math.min(N.min or 9, d.ny); N.nm = (N.nm or 0) + (d.ny < .1 and d.ny * dt or 0)
		if N.neg >= q.negativi_s and not d.fatto then d.fatto = 1; due(q.nome .. '_negativi_s', N.neg); due(q.nome .. '_ny_medio', N.nm / N.neg); due(q.nome .. '_ny_min', N.min) end
	end
	-- un motore: potenza militare su quello vivo, ali livellate, prua tenuta coi pedali, un nodo al secondo in meno finche' il pedale e' a fondo, l'incidenza arriva a q.alfa_max o la prua scappa [ND 4-8]
	pilota.un_motore = function(q, dt)
		local N = stato(q); N.t = N.t + dt; ass.fre, ass.man = 0, 1; P.quota = nil
		P.pru = P.pru or d.pru; local e = giro(P.pru - d.pru); N.ip = lim((N.ip or ass.ped) + .8 * e * dt, -1, 1); ass.ped = lim(N.ip + 2.5 * e - 2 * (d.R or 0), -1, 1)
		ali(0); N.kt = (N.kt or d.kt) - (q.rallenta or 1) * dt; N.kt = math.max(N.kt, d.kt - 4)
		N.th = lim((N.th or segno_b * d.bec) + .0035 * (d.kt - N.kt) * dt, 0, .4); muso(lim(N.th + .010 * (d.kt - N.kt), 0, .45), dt, .7)
		N.fondo = math.abs(ass.ped) > .985 and (N.fondo or 0) + dt or 0; N.ped = (N.ped or math.abs(ass.ped)) + lim(dt / .5, 0, 1) * (math.abs(ass.ped) - (N.ped or math.abs(ass.ped))); N.rol = math.max(N.rol or 0, math.abs(d.rol) * DEG)
		local perche = N.fondo > .5 and 'pedale a fondo' or d.alfa > (q.alfa_max or 16) and 'incidenza' or math.abs(e) > 8 / DEG and 'prua'
		if perche and not d.fatto then d.fatto = 1; scrivi('LIMITE', q.nome, perche); due(q.nome .. '_limite_kt', d.kt); due(q.nome .. '_pedale', N.ped); due(q.nome .. '_alfa', d.alfa); due(q.nome .. '_rollio_max', N.rol) end
	end
end

-- ------------------------------------------------------------------ poligono (arm_*): mire a terra dalla consegna, o un'altra unita'; tuffo col muso sulla mira. Guadagni STIMA, tarati nel finto DCS
local function mira_a(n)
	local m = C.poligono and C.poligono.mire[n]; if not m then return nil end
	if m.unita then
		if d.t >= (m.poi or 0) then m.poi = d.t + .1; for _, o in pairs(E('LoGetWorldObjects') or {}) do if o.UnitName == m.unita and o.Position then m.p = { x = o.Position.x, y = o.Position.y, z = o.Position.z } end end end
	elseif not m.p then m.p = { x = m.x, y = E('LoGetAltitude', m.x, m.z) or d.alt - d.agl, z = m.z } end
	return m.p
end
-- q.mira, q.angolo (gradi: si tiene la quota finche' la mira non sta tanto sotto l'orizzonte; assente = subito), q.minimo_m sul suolo: sotto si richiama comunque. d.mira_m = distanza dalla mira, per "finche"
pilota.tuffo = function(q, dt)
	local p = mira_a(q.mira); if not p then return pilota.livella(q, dt) end
	local T = P.T; if not T or T.mira ~= q.mira then T = { mira = q.mira, giu = T and T.giu, th = T and T.th }; P.T = T end
	local x, y, z = p.x - d.x, d.y - p.y, p.z - d.z; local lung = math.sqrt(x * x + z * z)
	d.mira_m = math.sqrt(lung * lung + y * y)
	local sotto, e = math.atan2(y, lung), (math.atan2(z, x) - d.pru + math.pi) % (2 * math.pi) - math.pi
	T.giu = T.giu or not q.angolo or sotto * DEG >= q.angolo
	T.su = T.su or d.agl < (q.minimo_m or 130)
	if T.giu then
		P.quota, ass.fre = nil, 0; ali(lim(1.5 * e, -.4, .4)); potenza(q.kt, dt)
		T.th = T.th or segno_b * d.bec; T.th = T.th + lim((T.su and .17 or -sotto) - T.th, -(T.su and 12 or 4) / DEG * dt, (T.su and 12 or 4) / DEG * dt); muso(T.th, dt)
	else pilota.livella(q, dt); ali(lim(1.5 * e, -.4, .4)) end
end
-- picchiata dritta a q.angolo, come pilota.picchia, con la prua sulla mira. d.mira_mil = quanti mil la mira sta sotto l'asse dell'aereo: "finche": {"campo": "mira_mil", "piu": 265} sgancia quando il punto del reticolo ci arriva sopra
pilota.bombarda = function(q, dt)
	pilota.picchia(q, dt); local p = mira_a(q.mira); if not p then return end
	local x, z = p.x - d.x, p.z - d.z
	ali(lim(1.5 * ((math.atan2(z, x) - d.pru + math.pi) % (2 * math.pi) - math.pi), -.4, .4)); d.mira_mil = 1000 * (math.atan2(d.y - p.y, math.sqrt(x * x + z * z)) + segno_b * d.bec)
end
-- richiamata e salita a potenza piena fino a q.quota_ft, poi livellato; muso a 10 gradi, meno se la velocita' scende sotto q.kt
pilota.sali = function(q, dt)
	P.T = nil; d.mira_m = nil; local su = q.quota_ft * .3048
	if P.liv or d.alt > su - 25 then P.liv = true; return pilota.livella(q, dt) end
	ass.fre, ass.man, P.im = 0, 1, .8; ali(0); P.ths = P.ths or segno_b * d.bec
	P.ths = P.ths + lim(lim(10 + .4 * (d.kt - q.kt), 2, 12) / DEG - P.ths, -4 / DEG * dt, 10 / DEG * dt); muso(P.ths, dt)
end

-- ------------------------------------------------------------------ comandi: tasto, poi leva cliccata; la terza via e' nei trigger della missione
local coda_c = {}
local function strumenti(n) local g = Export and Export.GetDevice; if not g then return nil end; local ok, r = pcall(g, n); return ok and type(r) == 'table' and r or nil end
argomento = function(n) local p = strumenti(0); if p and p.get_argument_value then local ok, v = pcall(p.get_argument_value, p, n); if ok and type(v) == 'number' then return v end end end
local function legge(c)
	if c.int then local p = strumenti(0); if p and p.get_argument_value then local ok, v = pcall(p.get_argument_value, p, c.int); if ok then return v end end
	elseif c.est then return (E('LoGetAircraftDrawArgumentValue', c.est)) end
end
-- numero di un comando dal suo nome: la tabella Actions con cui DCS legge i file dei tasti (Scripts/Input), nello stato della GUI
local function numero(nome)
	if not nome then return nil end
	local ok, r = pcall(net.dostring_in, 'gui', string.format("return tostring(require('Input').getEnvTable().Actions[%q])", nome))
	local n = ok and tonumber(r); if not n then scrivi('AZIONE', nome, 'numero non trovato', tostring(r)) end
	return n
end
-- radio lette dal dispositivo, come fa chi esporta le frequenze: una riga a ogni cambio di ognuna. C.radio = { { 9, '' }, { 10, 'FM1 ' }, ... }: la UHF non ha nome, come prima che ci fossero le altre
local radio_viste = {}
local function radio(id, nome)
	local r = strumenti(id); if not r then return end
	local function f(n) local ok, v = pcall(function() return r[n](r) end); return ok and tostring(v) or 'manca' end
	local hz = tonumber(f('get_frequency')); local passo = hz and hz < 30e6 and 1000 or 5000                -- DCS ci mette l'errore dell'apparato, fino a 2 kHz: si arrotonda al passo delle radio
	local v = string.format('accesa %s, frequenza %s, modulazione %s', f('is_on'), hz and string.format('%.0f', math.floor(hz / passo + .5) * passo) or 'manca', f('get_modulation'))
	if v ~= radio_viste[id] then radio_viste[id] = v; scrivi('RADIO', nome .. v) end
end
local vie = {
	tasto = function(c)
		local n = c.tasto or numero(c.azione)
		if not n then return false end
		cmd(n, c.valore); return true
	end,
	vero = function(c)                                          -- tasti veri: li preme run.ps1, solo se la finestra davanti e' il nostro DCS
		local f = io.open(BASE .. 'tasti', 'w'); if not f then return false end
		f:write(c.vero); f:close(); return true
	end,
	leve = function(c)
		local s = c.leve and strumenti(c.disp or 3)
		if not s or not s.performClickableAction then return false end
		for _, l in ipairs(c.leve) do pcall(l[3] and s.SetCommand or s.performClickableAction, s, l[1], l[2]) end      -- terzo valore: rilascio di un pulsante, come fa DCS al dito che si alza
		return true
	end,
}
local function comandi(t)
	for i = #coda_c, 1, -1 do
		local c = coda_c[i]
		if t >= c.quando then
			if c.provata then
				local v = legge(c)
				if v and math.abs(v - c.val) < .1 then scrivi('COMANDO', c.id, c.provata, 'riuscito', string.format('%.3f', v)); c.fatto = true
				elseif not v then scrivi('COMANDO', c.id, c.provata, 'non verificabile da qui: vedere ov10_fm_input.log'); c.fatto = true
				else scrivi('COMANDO', c.id, c.provata, 'SENZA EFFETTO', string.format('%.3f invece di %.3f', v, c.val)) end
			end
			c.provata = nil
			while not c.fatto and #c.ordine > 0 and not c.provata do local n = table.remove(c.ordine, 1); if vie[n](c) then c.provata = n end end
			if c.provata then c.quando = t + c.dopo; if not c.val then scrivi('COMANDO', c.id, c.provata, 'mandato'); c.fatto = true end
			elseif not c.fatto then scrivi('COMANDO', c.id, '-', 'FALLITO: resta il trigger di missione'); c.fatto = true end
			if c.fatto then table.remove(coda_c, i) end
		end
	end
end

-- Clic scritti nel passo: clic = { { s dall'inizio del passo, dispositivo, comando, valore }, ... }. performClickableAction ritrova l'elemento dal comando, come il mouse:
-- 0.4 s dopo si scrive dove sta la leva (argomento = comando - 3000, o - 3400 per il lato a molla). E "fermi" = argomenti esterni che nel passo non si devono muovere
local coda_clic, fermo = {}, {}
local function prepara(q, t)
	coda_clic, fermo = {}, {}
	for _, c in ipairs(q.clic or {}) do coda_clic[#coda_clic + 1] = { quando = t + c[1], disp = c[2], com = c[3], val = c[4] } end
	for _, n in ipairs(q.fermi or {}) do fermo[n] = {} end
end
local function clicca(t)
	for i = #coda_clic, 1, -1 do
		local c = coda_clic[i]
		if t >= c.quando then
			local s = strumenti(c.disp)
			if not c.fatto then
				local ok, err = false, 'dispositivo assente'
				if s and s.performClickableAction then ok, err = pcall(s.performClickableAction, s, c.com, c.val) end
				scrivi('CLIC', c.disp, c.com, c.val, ok and 'mandato' or tostring(err)); c.fatto, c.quando = true, t + .4
			else
				local n = c.com - (c.com >= 3600 and 3400 or 3000); local v = argomento(n)
				scrivi('LEVA', n, v and string.format('%.3f', v) or 'non leggibile', 'dopo ' .. c.com .. ' = ' .. c.val); table.remove(coda_clic, i)
			end
		end
	end
	for n, x in pairs(fermo) do
		local v = E('LoGetAircraftDrawArgumentValue', n)
		if type(v) == 'number' then x.min, x.max = math.min(x.min or v, v), math.max(x.max or v, v) end
	end
end
local function misura_fermi()                                   -- alla fine del passo
	for n, x in pairs(fermo) do if x.min then scrivi(x.max - x.min < .01 and 'FERMO' or 'MOSSO', n, string.format('%.4f %.4f', x.min, x.max)) end end
	fermo = {}
end

-- mira: { gruppo = 'B1_', alza = gradi }: le manopole POS del FLIR (274, 275) tengono la torretta sul centro dei mezzi col nome che comincia cosi', alza gradi piu' in alto del centro del quadro
-- per toglierli da sotto il reticolo. Stessi assi di Systems/flir.lua, world_to_body. A ogni foto si scrive tutto quello che serve a ritrovarli nell'immagine
local mira = {}
local function punta(m, t)
	if not m then mira.az = nil; return end
	if t >= (mira.poi or 0) or mira.gruppo ~= m.gruppo then
		mira.poi, mira.gruppo, mira.mezzi = t + .5, m.gruppo, {}
		local n, x, y, z = 0, 0, 0, 0
		for _, o in pairs(E('LoGetWorldObjects') or {}) do
			if type(o.UnitName) == 'string' and o.UnitName:sub(1, #m.gruppo) == m.gruppo and o.Position then
				n, x, y, z = n + 1, x + o.Position.x, y + o.Position.y, z + o.Position.z; mira.mezzi[n] = o.UnitName .. ' ' .. tostring(o.Name) .. string.format(' %.1f %.1f %.1f', o.Position.x, o.Position.y, o.Position.z)
			end
		end
		mira.c = n > 0 and { x / n, y / n, z / n } or nil
		if n ~= mira.n then mira.n = n; scrivi('MIRA', m.gruppo, n .. ' mezzi') end
		if m.traccia and mira.az then scrivi('TRACCIA', string.format('%.3f %.3f %.1f', mira.az, mira.el, mira.dist), table.concat(mira.mezzi, ';')) end      -- ogni mezzo secondo, per chi registra lo schermo
	end
	local s = strumenti(2); if not mira.c or not s then return end
	local th, ph = segno_b * d.bec, segno * d.rol
	local x, y, z = mira.c[1] - d.x, mira.c[2] - d.y, mira.c[3] - d.z
	local x2, z1 = x * math.cos(d.pru) + z * math.sin(d.pru), -x * math.sin(d.pru) + z * math.cos(d.pru)
	local bx, y1 = x2 * math.cos(th) + y * math.sin(th), -x2 * math.sin(th) + y * math.cos(th)
	local by, bz = y1 * math.cos(ph) + z1 * math.sin(ph), -y1 * math.sin(ph) + z1 * math.cos(ph)
	bx, by = bx - 5.16, by + 1.035                                 -- centro della torretta [flir.lua, turret]
	mira.dist = math.sqrt(bx * bx + by * by + bz * bz); mira.az, mira.el = math.atan2(bz, bx) * DEG, math.asin(by / mira.dist) * DEG - (m.alza or 0)
	pcall(s.performClickableAction, s, 3274, lim(.5 + mira.az / 400, 0, 1)); pcall(s.performClickableAction, s, 3275, lim((15 - mira.el) / 99, 0, 1))
end

-- ------------------------------------------------------------------ foto: la camera libera va rimessa a ogni fotogramma
local VISTE = {                                                  -- metri dall'aereo: avanti, alto, destra
	sinistra = { 0, 1, -15 }, destra = { 0, 1, 15 }, davanti = { 16, 1.5, 0 }, dietro = { -17, 3, 0 }, sopra = { -.5, 17, 0 }, sotto = { -.5, -13, 0 },
	tre_quarti_sx = { 9, 3, -10 }, tre_quarti_dx = { 9, 3, 10 }, motore_sx = { 3, 1, -7 }, motore_dx = { 3, 1, 7 },
	lato_lontano = { 0, 1, -45 }, fronte_lontano = { 50, 1.5, 0 }, tre_quarti_lontano = { 30, 8, -32 },      -- per le proporzioni: da vicino il grandangolo le deforma
	cannoni_sx = { 4, -.4, -3.6 }, gondola_sx = { 5, -1.3, -3.2 },                                           -- volate degli M60C e dei contenitori delle stazioni 2 e 4
	vano = { -8, .3, -1.2 }, coda_alta = { -10, 3, -5 },
	sinistra_100 = { 0, 2, -100 }, destra_100 = { 0, 2, 100 }, davanti_100 = { 100, 2, 0 }, dietro_100 = { -100, 4, 0 }, sinistra_300 = { 0, 5, -300 }, davanti_300 = { 300, 5, 0 },      -- luci esterne
	pista = { -30, 14, -10 }, pista_avanti = { 45, 5, -18 },                                                -- il faro sull'asfalto, visto da dietro e di lato
	gregario_sx = { 9, 3, -10, 'GREGARIO' }, gregario_dietro = { -17, 3, 0, 'GREGARIO' }, gregario_100 = { 0, 2, -100, 'GREGARIO' },       -- quarta voce: attorno a quell'unita' e non a noi
	-- attorno al punto dello scoppio, o alla mira: assi della rotta dello scenario, si guarda sempre il centro
	scoppio_25 = { -5, 5, 25, 'PUNTO' }, scoppio_50 = { -10, 9, 49, 'PUNTO' }, scoppio_100 = { -20, 18, 98, 'PUNTO' }, scoppio_200 = { -40, 35, 196, 'PUNTO' }, scoppio_500 = { -100, 90, 490, 'PUNTO' },
	zenit_80 = { -1, 80, 0, 'PUNTO' }, zenit_200 = { -2, 200, 0, 'PUNTO' },
	-- attorno a un paracadutista (di = numero nella squadra), non all'aereo: dov'e' lo scrive missione.lua, righe PARA. Senza uomini in aria si guarda l'aereo da dietro
	para1_vicino = { 9, 1.5, -6, di = 1 }, para1_lontano = { 24, 5, -20, di = 1 }, para1_sotto = { 6, -8, -4, di = 1 }, para1_fila = { -30, 12, -60, di = 1 }, para1_terra = { 7, 2.2, -6, di = 1 },
}
local uomini = {}                                               -- numero -> { t, posizione, velocita' }: fra una riga e l'altra si va avanti con la velocita'
local function uomo(n, t) local u = uomini[n]; if not u or t - u.t > 5 then return nil end; local s = math.min(t - u.t, 1); return { x = u.x + u.vx * s, y = u.y + u.vy * s, z = u.z + u.vz * s } end
local coda_f, foto, n_foto = {}, nil, 0
local fuoco, ripresa = {}, nil                                   -- fuoco.dove = { x, y, z, pru } inquadrato dalle viste "PUNTO"; ripresa = foto a tempo sullo scoppio, vedi riprendi()
local function vers(a) local l = math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z); return { x = a.x / l, y = a.y / l, z = a.z / l } end
local function croce(a, b) return { x = a.y * b.z - a.z * b.y, y = a.z * b.x - a.x * b.z, z = a.x * b.y - a.y * b.x } end
local function camera(v, t)
	local q, alto = v.di and uomo(v.di, t), 0
	if v.di and not q then v = { -20, 2, -6 } end
	local b = q and { x = q.x, y = q.y, z = q.z, pru = d.pru } or d
	if v[4] == 'PUNTO' then b = fuoco.dove; if not b then return end
	elseif v[4] then                                                  -- [Export.lua, LoGetWorldObjects: UnitName, Heading in radianti, Position]
		b = nil
		for _, o in pairs(E('LoGetWorldObjects') or {}) do if o.UnitName == v[4] and o.Position then b = { x = o.Position.x, y = o.Position.y, z = o.Position.z, pru = o.Heading or 0 } end end
		if not b then return end
	end
	local c, s = math.cos(b.pru), math.sin(b.pru)
	local o = { x = v[1] * c - v[3] * s, y = v[2], z = v[1] * s + v[3] * c }
	if q then                                                    -- mai sotto terra, e la mira e' al petto
		local h = E('LoGetAltitude', q.x + o.x, q.z + o.z); if type(h) == 'number' then o.y = math.max(o.y, h + 1.5 - q.y) end; alto = 1
	end
	local x = vers({ x = -o.x, y = alto - o.y, z = -o.z })
	local z = vers(croce(x, math.abs(x.y) > .98 and { x = c, y = 0, z = s } or { x = 0, y = 1, z = 0 }))
	E('LoSetCameraPosition', { x = x, y = croce(z, x), z = z, p = { x = b.x + o.x, y = b.y + o.y, z = b.z + o.z } })
	return true
end
local function fotografa(t)
	if not foto then
		if #coda_f == 0 then return end
		local n = table.remove(coda_f, 1); local v, k = n:match('^(.-)%*(%d+)$')
		foto = { v = v or n, resta = tonumber(k) or 1, t = t, prossima = t + 1.2 }    -- 1.2 s perche' la vista si assesti e le texture arrivino: STIMA
		-- aereo distrutto: la vista la sceglie DCS. LoSetCameraPosition senza piu' l'aereo fa cadere DCS [28/12/2026, k_schianto_4, due volte]
		if not d.perso then cmd(foto.v == 'cabina' and 7 or foto.v == 'esterna' and 8 or 158) end    -- F1, F2, vista libera [Export.lua]
	end
	local v = VISTE[foto.v]
	local vista = not v or d.perso or camera(v, t)
	if foto.resta > 0 and t > foto.prossima then
		-- raffica: 0.75 s = un lampo e un ottavo dell'anticollisione (1.5 Hz), cosi' otto foto ne percorrono tutto il giro anche se DCS e' lento a salvarle
		n_foto = n_foto + 1; foto.resta = foto.resta - 1; foto.prossima = foto.prossima + (foto.ogni or .75)
		local n = string.format('ov10_collaudo_%s_%02d_%s_%s', C.nome, n_foto, fase, foto.v)
		local ok, err = pcall(S.makeScreenShot, n); scrivi('FOTO', n, ok and string.format('t %.2f arg193 %.2f arg194 %.2f%s', t, E('LoGetAircraftDrawArgumentValue', 193) or -1, E('LoGetAircraftDrawArgumentValue', 194) or -1, vista and '' or ' VISTA MANCATA') or err)
		foto.fine = t + .8
		if mira.az then scrivi('QUADRO', n, string.format('%.3f %.3f %.1f | %.2f %.2f %.2f %.5f %.5f %.5f', mira.az, mira.el, mira.dist, d.x, d.y, d.z, d.pru, segno_b * d.bec, segno * d.rol), table.concat(mira.mezzi, ';')) end
	end
	if foto.resta == 0 and t > foto.fine then foto = nil; if #coda_f == 0 and not d.perso then cmd(7) end end
end

-- "foto_scoppio" in un passo: { "vista": .., "a_s": [secondi], "da": "scoppio" (norma) | "colpo" | "passo", "mira": n, "quale": k }. Vale dal passo fino all'ultima foto, anche nei passi dopo.
-- Lo script di missione (poligono.lua) scrive dove cadra' l'arma (PUNTO) e dove e quando e' scoppiata (SCOPPIO_ARMA, coi tempi del lancio e dello scoppio): la camera va la' prima dell'arrivo.
-- "quale": il k-esimo scoppio fra le armi lanciate dopo l'inizio del passo
local function ascolta(m)
	local r = ripresa; if not r then return end
	local x, y, z = m:match('^OV10TEST|[%d.]+|PUNTO|[^|]*|([^ |]+) ([^ |]+) ([^ |]+)')
	if x then if not r.t0 or r.da ~= 'scoppio' then r.p = { x = tonumber(x), y = tonumber(y), z = tonumber(z) } end; return end
	local ts, tl, a, b, c = m:match('^OV10TEST|[%d.]+|SCOPPIO_ARMA|[^|]*|[^|]*|([%d.]+)|([%d.]+)|([^ |]+) ([^ |]+) ([^ |]+)')
	if ts and tonumber(tl) >= r.da_t - .3 and r.da == 'scoppio' and not r.t0 then
		r.n = (r.n or 0) + 1; if r.n == (r.quale or 1) then r.t0, r.p = tonumber(ts), { x = tonumber(a), y = tonumber(b), z = tonumber(c) } end
	end
	tl = m:match('^OV10TEST|[%d.]+|COLPO|[^|]*|[^|]*|([%d.]+)')
	if tl and r.da == 'colpo' and not r.t0 and tonumber(tl) >= r.da_t - .3 then r.t0 = tonumber(tl) end
end
local function riprendi(t)                                       -- vero = la camera e' nostra in questo fotogramma
	local r = ripresa; if not r then return false end
	local p = r.mira and mira_a(r.mira) or r.p
	if p then
		fuoco.dove = { x = p.x, y = p.y, z = p.z, pru = C.poligono.prua }
		if not r.libera then r.libera = true; cmd(158) end
		camera(VISTE[r.vista])
	end
	if r.t0 and p and r.a_s[r.i] and t >= r.t0 + r.a_s[r.i] then
		n_foto = n_foto + 1; local n = string.format('ov10_collaudo_%s_%02d_%s_%s_%s', C.nome, n_foto, r.fase, r.vista, (string.format('%04.1fs', r.a_s[r.i]):gsub('%.', '_')))
		local ok, err = pcall(S.makeScreenShot, n); scrivi('FOTO', n, ok and string.format('t %.2f dopo %.2f s', t, t - r.t0) or err); r.i, r.fine = r.i + 1, t + .8
	end
	if not r.a_s[r.i] and t > r.fine then ripresa = nil; cmd(7) elseif t > r.scade then scrivi('AVVISO', r.fase, r.t0 and 'foto dello scoppio interrotte' or 'nessuno scoppio da fotografare'); ripresa = nil; cmd(7) end
	return p ~= nil
end

-- ------------------------------------------------------------------ carichi: colpi, contromisure e pezzi per stazione, scritti a ogni cambio [Export.lua, LoGetPayloadInfo e LoGetSnares]
local visti = {}
local function carichi()
	local p, s = E('LoGetPayloadInfo'), E('LoGetSnares') or {}
	if type(p) ~= 'table' then return end
	local v = { colpi = p.Cannon and p.Cannon.shells, chaff = s.chaff, bengala = s.flare }
	for i, q in pairs(p.Stations or {}) do if type(q) == 'table' then v['st' .. i] = q.count; if not visti['st' .. i] and q.weapon then
		local w = q.weapon; scrivi('STAZIONE', i, string.format('%s.%s.%s.%s', tostring(w.level1), tostring(w.level2), tostring(w.level3), tostring(w.level4)), tostring(q.container)) end end end
	for k in pairs(visti) do if v[k] == nil then v[k] = 0 end end
	for k, n in pairs(v) do if visti[k] ~= n then visti[k] = n; scrivi('CARICO', k, n) end end
end

-- ------------------------------------------------------------------ passi
local i_passo, t_passo, conta = 0, 0, 0
local function chiudi(perche)
	if finito then return end
	finito = os.time(); scrivi('FINE', perche); segna('finito')
	pcall(cmd, 2001, 0); pcall(cmd, 2002, 0); cmd(7)
	if C.chiudi then pcall(S.stopMission) end                     -- cosi' DCS scrive debrief.log; la chiusura la fa battito() 5 s dopo
end
-- "elica": true nel passo = giri e argomenti delle due eliche, e vampa dei quattro M60C (467-470), a ogni fotogramma, in elica.csv
local ELICA, f_elica = { 407, 408, 413, 414, 475, 476, 490, 492, 494, 496, 467, 468, 469, 470 }, nil
local function elica(t)
	if not f_elica then f_elica = io.open(C.uscita .. 'elica.csv', 'w'); f_elica:write('t,fase,giri_sx,giri_dx,', table.concat(ELICA, ','), '\n') end
	local R = (E('LoGetEngineInfo') or {}).RPM or {}
	local v = { string.format('%.3f', t), fase, string.format('%.3f', R.left or -1), string.format('%.3f', R.right or -1) }
	for i, n in ipairs(ELICA) do v[4 + i] = string.format('%.4f', E('LoGetAircraftDrawArgumentValue', n) or -99) end
	f_elica:write(table.concat(v, ','), '\n')
end
local function passo(t)
	misura_fermi()
	i_passo, t_passo = i_passo + 1, t
	local q = C.passi[i_passo]
	if not q then return chiudi('passi finiti') end
	fase = q.fase; P.stallo, P.detto, P.ig, P.gt = 0, nil, 0, nil
	if q.quota == 'nuova' then P.quota = nil end
	P.liv, P.ths, P.N, d.fatto = nil, nil, nil, nil
	for i, c in ipairs(q.comandi or {}) do
		local k = {}; for a, b in pairs(c) do k[a] = b end
		k.quando, k.ordine = t + (i - 1) * .5, c.vero and { 'vero' } or c.prima == 'leve' and { 'leve', 'tasto' } or { 'tasto', 'leve' }; coda_c[#coda_c + 1] = k
	end
	for _, v in ipairs(q.foto or {}) do coda_f[#coda_f + 1] = v end
	if q.foto_scoppio then
		local z = q.foto_scoppio; ripresa = { fase = fase, vista = z.vista, a_s = z.a_s, mira = z.mira, quale = z.quale, da = z.da or 'scoppio', da_t = t, i = 1, scade = t + (z.entro_s or 60), t0 = z.da == 'passo' and t or nil }; foto, coda_f = nil, {}
	end
	prepara(q, t)
	scrivi('FASE', fase, q.pilota)
end
local function finche(f, t)
	if not f or t - t_passo < (f.almeno_s or 1) then return false end
	if f.stallo then return P.stallo > .3 end
	local v = d[f.campo]
	return v and ((f.meno and v < f.meno) or (f.piu and v > f.piu)) or false
end

-- "minimo_m" dello scenario o del passo: sotto quella luce dal suolo, scendendo, la manovra si interrompe; si rimette l'aereo e la prova finisce li' (nel rapporto: ERR)
local sicura
local function sicurezza(q, t, dt)
	local minimo = q.minimo_m or C.minimo_m
	if not sicura and minimo and d.agl < minimo and d.vs < 0 then sicura = t; P.N, d.fatto, P.gt, P.ig = nil, nil, nil, 0; cmd(10006); cmd(430); scrivi('SICUREZZA', fase, string.format('%.0f m dal suolo, minimo %.0f', d.agl, minimo)) end
	if not sicura then return false end
	pilota.rimetti({ kt = 150, g = 3 }, dt); manda()
	if d.fatto or t - sicura > 40 then chiudi('quota minima in ' .. fase) end
	return true
end
local ultimo, prossima_riga, indice, mio_tipo, perso = nil, 0, 0, false, 0
local function volo()                                            -- un fotogramma di gioco
	if finito then return end
	local t = S.getModelTime()
	tm = t
	if ultimo and t <= ultimo then return end
	local dt = lim(t - (ultimo or t), 0, .1); ultimo = t
	if C.foto_perso and not traccia and d.agl and d.agl < 3 and perso == 0 and t > 2 then traccia = io.open(C.uscita .. 'chiamate.txt', 'a') end
	if misura(t, dt) then perso, d.perso = 0, nil
	else                                                           -- aereo distrutto o pilota fuori: DCS non da' piu' i suoi dati
		-- 2 s d'attesa (perso_attesa_s), cosi' si vede il relitto e non solo la vampata
		d.perso = true
		if perso == 0 then foto, coda_f = nil, {}; for _, v in ipairs(C.foto_perso or {}) do coda_f[#coda_f + 1] = v end end      -- il relitto si fotografa dall'ultimo punto noto
		perso = perso + dt; if C.foto_perso and C.foto_perso[1] and perso > (C.perso_attesa_s or 2) then fotografa(t) end
		if t > C.limite_s then chiudi('limite di tempo del modello') elseif perso > (C.perso_s or 5) and i_passo > 0 then chiudi('aereo perso') end
		return
	end
	if not mio_tipo then mio_tipo = true; scrivi('AEREO', d.tipo, 'GetDevice ' .. type(Export.GetDevice), 'abitacolo ' .. type(strumenti(0))); segna('in volo') end
	if i_passo == 0 then passo(t) end
	local q = C.passi[i_passo]
	if q and not sicura and (t - t_passo >= q.durata or finche(q.finche, t)) then
		if q.finche and t - t_passo >= q.durata then scrivi('AVVISO', fase, 'finita per tempo, la condizione non e\' arrivata') end
		passo(t); q = C.passi[i_passo]
	end
	if not q or finito then return end
	if foto then foto.ogni = q.ogni_s end
	if q.elica then elica(t) end
	if not sicurezza(q, t, dt) then pilota[q.pilota](q, dt, t - t_passo); manda() end; if finito then return end
	comandi(t); clicca(t); if q.pilota ~= 'tuffo' and q.pilota ~= 'bombarda' then punta(q.mira, t) end; if not riprendi(t) then fotografa(t) end
	if t >= prossima_riga then prossima_riga = t + .2; riga(); if C.carichi then carichi() end; for _, x in ipairs(C.radio or {}) do radio(x[1], x[2]) end end
	if t > C.limite_s then chiudi('limite di tempo del modello') end
end

-- ------------------------------------------------------------------ menu, pausa, chiusura: chiamato a ogni fotogramma della GUI (UpdateManager) e del gioco
local menu_t, tentativo, in_missione, partita_t, visto_t, visto_m, volo_premuto, uscito = nil, 0, false, nil, nil, -1, false, false
local ultimo_battito = 0
local function carica()
	tentativo = tentativo + 1
	if tentativo == 1 and S.startMission then                      -- via A1. NON DOCUMENTATA da ED (GameGUI.lua la dice "not implemented yet"); dcsctl la usa su 2.9.31, tslua-dcs su 2.9.29, tutte e due dal menu; con una missione gia' in corso non fa niente
		scrivi('CARICA', 'startMission', C.missione); local ok, r = pcall(S.startMission, C.missione); scrivi('CARICA', 'risposta', ok, r)
	else                                                           -- via A2: la stessa funzione del tasto Fly dell'editor (me_mission.lua, play)
		scrivi('CARICA', 'me_mission.play', C.missione)              -- me_mission sta nello stato della GUI, non in quello dei ganci
		local ok, r = pcall(function() return net.dostring_in('gui', string.format("require('me_mission').play({ file = %q, command = '--mission' }, '', %q); return 'ok'", C.missione, C.missione)) end)
		scrivi('CARICA', 'risposta', ok, r); tentativo = 2
	end
end
local function esci() if not uscito then uscito = true; segna('esco'); pcall(S.exitProcess) end end
local function battito()
	local ora = os.time()
	if ora ~= ultimo_battito then
		ultimo_battito = ora; if not uscito then segna() end
		local f = io.open(BASE .. 'ferma', 'r')                      -- run.ps1 vuole chiudere: meglio uscire da soli che farsi uccidere mentre DCS scrive un file dell'utente
		if f then f:close(); C.chiudi = true; if partita_t then chiudi('richiesta di run.ps1') else scrivi('FINE', 'richiesta di run.ps1'); esci(); return end end
	end
	if finito then if C.chiudi and ora - finito >= 5 then esci() end; return end
	if not in_missione then
		if C.riga then return end                                    -- via B: la missione arriva dalla riga di comando
		menu_t = menu_t or ora
		if tentativo == 0 and ora - menu_t >= 8 then os.remove(CONSEGNA); carica(); menu_t = ora      -- 8 s: il menu si assesta, STIMA
		elseif tentativo == 1 and ora - menu_t >= 30 then carica(); menu_t = ora
		elseif tentativo == 2 and ora - menu_t >= 40 then scrivi('CARICA', 'fallita: missione non caricata, serve la via di riserva'); segna('missione non caricata'); uscito = true; pcall(S.exitProcess) end
		return
	end
	if not partita_t then return end
	if tm ~= visto_m then visto_m, visto_t = tm, ora end
	if ora - (visto_t or ora) >= 1 or S.getPause() then
		if S.getPause() then pcall(S.setPause, false) end
		if ora - partita_t > 10 and tm <= .1 and not volo_premuto then    -- il tasto FLY del briefing: sceglie il posto e toglie la pausa (BriefingDialog.lua)
			volo_premuto = true; local ok, r = pcall(function() return net.dostring_in('gui', "require('BriefingDialog').Fly_onChange(); return 'ok'") end); scrivi('PAUSA', 'premuto FLY', ok, r)      -- i ganci hanno uno stato Lua loro (Scripts/UserHooks.lua): il briefing sta in quello della GUI
		end
	end
	if ora - partita_t > C.limite_reale_s then chiudi('limite di tempo reale') end
end
local function protetto(n, f) return function(...) local ok, r = pcall(f, ...); if not ok then scrivi('ERRORE', n, r); if n == 'volo' then chiudi('errore del gancio') end end end end
local giro = protetto('battito', battito)
local gioco = protetto('volo', volo)

S.setUserCallbacks({
	onMissionLoadBegin = function() in_missione = true; os.remove(CONSEGNA); segna('carico'); scrivi('CARICAMENTO', 'inizio') end,
	onMissionLoadEnd = function() scrivi('CARICAMENTO', 'fine', S.getMissionFilename and S.getMissionFilename() or '') end,
	onSimulationStart = function()
		partita_t, visto_t, in_missione = os.time(), os.time(), true
		csv = csv or io.open(C.uscita .. 'telemetria.csv', 'w'); csv:write(COLONNE, '\n')
		scrivi('PARTITA', S.getMissionName and S.getMissionName() or ''); segna('partita'); pcall(S.setPause, false)
	end,
	onSimulationFrame = function()                                  -- gira anche al menu (tslua-dcs)
		giro()
		if not csv then return end
		gioco()
		if S.getLogHistory and not finito then                        -- le righe dello script di missione, sullo stesso orologio delle fasi
			local ok, r, n = pcall(S.getLogHistory, indice)
			if ok and type(r) == 'table' then
				indice = n or indice
				for _, l in ipairs(r) do local m = type(l) == 'table' and tostring(l[4] or l.message or ''); if m and m:find('^OV10TEST|[^|]*|PARA|') then
					local a = {}; for x in m:gmatch('[^|]+') do a[#a + 1] = tonumber(x) or 0 end; uomini[a[4]] = { t = a[2], x = a[5], y = a[6], z = a[7], vx = a[8], vy = a[9], vz = a[10] }
				elseif m and (m:find('^OV10TROOPS|') or m:find('^OV10TEST|')) then scrivi('MISSIONE', m); if ripresa then ascolta(m) end end end
			end
		end
	end,
	onSimulationStop = function() scrivi('PARTITA', 'fermata'); if not finito then finito = os.time(); scrivi('FINE', 'missione chiusa da altri'); segna('finito') end end,
})
-- Scripts/UserHooks.lua aggiunge UpdateManager.update ma non collega lo stato dei ganci al ciclo della finestra: senza questa riga al menu non gira niente (visto il 27/12; la chiama anche dcsctl)
local ok, err = pcall(function()
	local g = require('dxgui'); if g.SetupApplicationUpdateCallback then g.SetupApplicationUpdateCallback() end
	require('UpdateManager').add(function() giro(); return uscito end)
end)
scrivi('GANCIO', 'attivo', C.nome, C.riga and 'missione dalla riga di comando' or 'missione dal menu', ok and 'UpdateManager' or err)
segna('gancio attivo')
