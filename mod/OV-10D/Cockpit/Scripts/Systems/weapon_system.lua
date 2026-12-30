-- OV-10D Bronco: armamento [NATOPS NAVAIR 01-OV10D-1, 8-1..8-5; contratto, 6.11].
-- Grilletto = M60C degli sponson, con INTL GUNS su READY. Pulsante di sgancio = tutte le stazioni selezionate: su FIRE razzi, bengala, SUU-11, GPU-2/A e AIM-9, su DROP
-- bombe e serbatoi. Entrambi vogliono la barra ARMAMENT: MASTER ARM su ON e maniglia del carrello su.
-- STORES EMER REL: tutte e sette, solo in volo, barra BATTERY. EMER ST JETT: stazioni 1, 2, 4, 5, a mano, anche a terra e senza corrente.
-- In emergenza le bombe cadono inerti con MASTER ARM su OFF o BOMB ARM su SAFE [TACMAN 1-5]; se no come nello sgancio normale. I solenoidi vogliono la barra ARMAMENT, viva solo
-- con un generatore e la leva del carrello su [NATOPS 8-1]: a impianto spento o a carrello giu' la maniglia le sgancia inerti [deduzione], e cosi' uno sponsone tranciato [STIMA].
-- BOMB ARM comanda i solenoidi d'armamento dei ganci: su SAFE la bomba cade inerte [TACMAN 1-1, NATOPS 8-3]. TAIL alimenta solo quello di coda [TACMAN 1-1]: Mk 81 e Mk 82, che
-- hanno la M904E4 nel naso, cadono inerti [deduzione]; la CBU-55, che ha una spoletta sola, si arma lo stesso, perche' la procedura ammette le due posizioni [4-35]. DROP sgancia qualunque carico, anche i lanciarazzi
-- vuoti o pieni [8-3, 8-4]. RIPPLE o SINGLE si sceglie a terra sul lanciatore [TACMAN 4-12..4-16]: qui tasto RocketMode, solo col peso sulle ruote.
-- SUU-11: spara finche' il pulsante resta premuto [FIRE, NATOPS 8-3]. AIM-9: un missile a pressione, prima il sinistro [STIMA]; il cercatore e' quello di DCS e
-- il tono si sente con ARMAMENT e la stazione alare su FIRE; non si sgancia mai [TACMAN 1-14, nota 4]. Volume: pomello MSL dell'interfono. Raffreddamento non simulato.
-- GPU-2/A: come la SUU-11 [NATOPS 8-4]; ha la batteria sua, dall'aereo prende solo il comando di fuoco. BOMB ARM su NOSE & TAIL la mette in sicura; SAFE da' 750 colpi/min e
-- TAIL 1500 [TACMAN 1-1], ma i 1500 sono ammessi solo con la modifica AAC-716 [NATOPS 1-69]: qui 750 con tutte e due. Si sgancia solo con la maniglia EMER ST JETT [TACMAN 1992, nota 9].
-- Una pressione sgancia tutte le stazioni su DROP: il TACMAN del 1992 vuole le Mk 81 e 82 singole o in coppia e la CBU-55 una alla volta [A-3, A-5], il NATOPS del 1982 ammette
-- anche coppia e salva per la CBU-55 [1-66]. Il limite non e' imposto: sceglie il pilota con le levette.
-- Semplificazioni: il codice non sa quale spoletta e' montata (get_station_info non lo dice), quindi una spoletta di coda messa a mano su una Mk 81 o 82 non si arma con TAIL;
-- con NOSE & TAIL decide DCS. L'unica di coda che il TACMAN ammette sulle lisce e' la Mk 346 a lungo ritardo [4-54], che nei Lua in chiaro di DCS non c'e'. Un solo READY basta per tutti
-- e quattro i cannoni, il vero arma la sola coppia [8-1, 8-3]: iCommandPlaneFire li fa sparare tutti, avSimpleWeaponSystem non ha metodi per i Guns interni e
-- F-86F, F-5E e MiG-15 di serie non dichiarano coppie; la carica dei cannoni non c'e'.
-- Sponsone colpito (OV10_DMG_GUN_L/R, 08_danni.md cap. 3): i suoi cannoni non contano piu' come pronti e le sue stazioni non rispondono ai comandi elettrici,
-- STORES EMER REL compreso [STIMA: impianto tranciato]; EMER ST JETT e' meccanico [8-4] e funziona. Con l'altro lato pronto DCS spara comunque da tutti e quattro.
dofile(LockOn_Options.script_path .. "command_defs.lua")
dofile(LockOn_Options.script_path .. "Systems/switches.lua")

local dev = GetSelf()
local update_time_step = 0.02         -- la raffica piu' svelta e' di un razzo ogni 0.04 s
make_default_activity(update_time_step)

-- comandi standard di DCS (numeri pubblici di Scripts/Input/command_defs.lua di ED)
local iCommandPlaneFire, iCommandPlaneFireOff = 84, 85

-- stazioni 1..5 = sponson da sinistra a destra con la 3 centrale, 6 e 7 = piloni alari. Ordine del pannello, del fuoco e del tasto StationNext, non dello sgancio
local PANEL = { { "STA_LW", 6, "L WING" }, { "STA_1", 1, "1" }, { "STA_2", 2, "2" }, { "STA_3", 3, "3" }, { "STA_4", 4, "4" }, { "STA_5", 5, "5" }, { "STA_RW", 7, "R WING" } }
-- Ordine di sgancio: dall'esterno all'interno per la Mk 81 [NATOPS 1-65] e per la CBU-55 su 1-3-5 [1-66]; per la Mk 82 e per il resto e' una STIMA. Le ali per prime e una
-- dopo l'altra, cosi' due serbatoi non lasciano l'aereo sbilanciato [STIMA]. Con una CBU-55 sulla 2 o sulla 4 la centrale va prima di loro
local DROP_ORDER, DROP_ORDER_CBU = { 6, 7, 1, 5, 2, 4, 3 }, { 6, 7, 1, 5, 3, 2, 4 }
local SPONSON = { "L", "L", nil, "R", "R" }      -- stazione -> sponsone; la 3 e i piloni alari non ne dipendono
local LAU10 = { ["{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}"] = true, ["{OV10_LAU10_WP}"] = true }   -- anche dagli sponson: vietato nel 1982 [NATOPS 1-74], ammesso nel 1992 [TACMAN A-4]
local RIPPLE, RIPPLE10 = 0.040, 0.095   -- s fra due razzi: LAU-61 e LAU-68D/A 40 ms, LAU-10 95 ms [TACMAN 4-12..4-16]
local LAU10_PULSE = 0.5               -- s: il LAU-10 va in raffica completa solo se il pulsante resta premuto di piu' [TACMAN 4-16]
local STATION_Y = { -0.90, -0.46, 0, 0.46, 0.90, -4.216, 4.216 }   -- m, come Pylons in OV-10D.lua
local DROP_INTERVAL = 0.05            -- s fra due stazioni nello stesso sgancio, per non farle urtare [STIMA]
local wsType_Weapon, wsType_NURS = 4, 7
local SUU25  = "{CAE48299-A294-4bad-8EE6-89EFC5DCDF00}"
local GPU2A  = "{OV10_GPU2A}"
local GUN_PODS = { ["{OV10_SUU11}"] = 1.8, [GPU2A] = 4.3 }      -- forza per la vibrazione, vedi p_guns
local AIM9   = { ["{OV10_AIM9L}"] = true, ["{AIM-9M-ON-ADAPTER}"] = true }
AIM9["{OV10_AIM9M}"] = true           -- la M col nostro attacco; quella qui sopra e' di serie, per le missioni gia' salvate
local CBU55  = "{OV10_CBU55}"
local BOMB   = { ["{90321C8E-7ED1-47D4-A160-E074D5ABD902}"] = true, ["{BCE4E030-38E9-423E-98ED-24BE3DA87C32}"] = true, [CBU55] = true }   -- Mk-81, Mk-82, CBU-55: hanno una spoletta da armare

local trigger, pickle, firing = false, false, false
local drop_timer, pressed = 0, 0      -- pressed: da quanto e' premuto il pulsante di sgancio
local ripple, single = {}, false      -- stazione -> secondi al prossimo razzo; selettore dei lanciatori, nasce su RIPPLE [STIMA: il manuale non dice quale fosse l'uso]
local drops = {}                      -- stazioni in attesa di sgancio
local emer, emer_timer = {}, 0        -- bombe armate dello sgancio d'emergenza: una alla volta, e la fila non si ferma se cade la barra
local picked = 0                      -- stazione scelta coi tasti

local p_arm, p_lever = get_param_handle("OV10_MASTER_ARM"), get_param_handle("OV10_GEAR_LEVER")

-- Indice di resistenza dei carichi (NATOPS NAVAIR 01-OV10D-1, tavola FO-5): {solo, con una stazione vicina carica,
-- con entrambe}. Lanciarazzi: DCS li disegna senza ogive, quindi "senza coni, pieno"; da vuoti il valore "sparato".
-- Il modello di volo (fm/src/ov10_core.h, CD_PER_DI) trasforma l'indice in resistenza.
local DI = {
	["{90321C8E-7ED1-47D4-A160-E074D5ABD902}"] = { 4, 5, 6 },                        -- Mk-81
	["{BCE4E030-38E9-423E-98ED-24BE3DA87C32}"] = { 5, 6, 7 },                        -- Mk-82
	["{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}"] = { 15, 16, 17, empty = { 5, 6, 7 } },   -- LAU-68
	["{4F977A2A-CD25-44df-90EF-164BFA2AE72F}"] = { 15, 16, 17, empty = { 5, 6, 7 } },
	["{647C5F26-BDD1-41e6-A371-8DE1E4CC0E94}"] = { 15, 16, 17, empty = { 5, 6, 7 } },
	["{FD90A1DC-9147-49FA-BF56-CB83EF0BD32B}"] = { 29, 35, 40, empty = { 12, 18, 23 } },  -- LAU-61
	["{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}"] = { 26, 30, 34, empty = { 9, 13, 17 } },   -- LAU-10
	["{OV10_LAU10_WP}"]                        = { 26, 30, 34, empty = { 9, 13, 17 } },
	["{OV10_SUU11}"]                           = { 7, 8, 10, empty = { 7, 8, 10 } },   -- senza colpi resta appeso uguale
	["{OV10_GPU2A}"]                           = { 20, 20, 33, empty = { 20, 20, 33 } },   -- il 33 (piu' carichi) non si usa: le vicine vanno vuote, 20 l'uno anche con due [STIMA, la tavola non spiega]
	["{OV10_CBU55}"]                           = { 13, 20, 27 },
	["{OV10_AIM9L}"]                           = { 16, 16, 16, empty = { 6, 6, 6 } },  -- col lanciatore, che resta dopo il lancio
	["{OV10_AIM9M}"]                           = { 16, 16, 16, empty = { 6, 6, 6 } },
	["{AIM-9M-ON-ADAPTER}"]                    = { 16, 16, 16, empty = { 6, 6, 6 } },
	["{CAE48299-A294-4bad-8EE6-89EFC5DCDF00}"] = { 8, 13, 17 },                      -- SUU-25 al posto del SUU-44/A
	["{OV10_TANK_150GAL}"]                     = { 14, 14, 24 },                     -- FPU-3/A: 14 solo, 24 con altri carichi
	["{OV10_TANK_230GAL}"]                     = { 12, 12, 21 },                     -- serbatoio USAF
	["{OV10_TANK_100GAL}"]                     = { 13.5, 13.5, 13.5 },               -- serbatoi alari: 27 la coppia
}
local WING_PYLONS_DI = 15             -- i due piloni alari, contati quando almeno uno e' carico
local p_di, p_di_y = get_param_handle("OV10_STORES_DI"), get_param_handle("OV10_STORES_DI_Y")   -- totale, e somma di indice per distanza laterale (+ a destra)
local p_wing = get_param_handle("OV10_WING_PYLONS")   -- 1 = almeno un pilone alare carico: il modello di volo li mostra
local p_sta_door = get_param_handle("OV10_STA_DOOR")   -- stazione 8: 1 = "portellone smontato" scelto nel riarmo. La DLL agisce quando cambia
p_sta_door:set(0)
local di_timer = 0
local wing_shown, wing_dropped = false, false   -- i piloni sono imbullonati e non si sganciano [8-1]: restano anche dopo il lancio del carico
local TANK = { ["{OV10_TANK_150GAL}"] = true, ["{OV10_TANK_230GAL}"] = true, ["{OV10_TANK_100GAL}"] = true }
-- armi in fuoco, per la vibrazione della DLL: 1 = i quattro M60C, 1.8 per ogni SUU-11 (stesso 7.62: 4000 colpi/min, Weapons.lua, contro 4 x 550 [TACMAN fig. 4-10]),
-- 4.3 per ogni GPU-2/A (circa 155 N s a colpo da 20 mm contro 12 del 7.62, 750 colpi/min: STIMA); conta dei razzi e missili partiti
local p_guns, p_rockets, rockets = get_param_handle("OV10_SND_GUNS"), get_param_handle("OV10_SND_ROCKETS"), 0
local GUN_TIME = 500 / 550 * 60       -- s di fuoco: 500 colpi per arma a 550 al minuto [NATOPS FO-5, TACMAN fig. 4-10]. DCS non dice quanti ne restano
local gun_time = 0
local TANK_AT = { L = 6, C = 3, R = 7 }
local p_tank = {}
for name in pairs(TANK_AT) do p_tank[name] = get_param_handle("OV10_TANK_" .. name) end

local function clsid_at(i)
	local info = dev:get_station_info(i - 1)
	if info and info.CLSID and info.CLSID ~= "" then
		local n = info.count or 0
		local row = DI[info.CLSID]
		if n > 0 or info.CLSID == SUU25 or (row and row.empty) then return info.CLSID, n end      -- bomba o serbatoio a 0: stazione vuota; un lanciatore vuoto resta appeso
	end
	return nil, 0
end

local function update_drag_index()
	local total, side, wing = 0, 0, false
	for st = 1, 7 do
		local id, count = clsid_at(st)
		local row = id and DI[id]
		if row then
			if row.empty and count == 0 then row = row.empty end
			local near = 0
			if st <= 5 then
				if st > 1 and clsid_at(st - 1) then near = near + 1 end
				if st < 5 and clsid_at(st + 1) then near = near + 1 end
			else
				wing = true
			end
			total = total + row[near + 1]
			side = side + row[near + 1] * STATION_Y[st]
		elseif id then
			total = total + 10            -- carico non in tabella [STIMA]
			side = side + 10 * STATION_Y[st]
			if st > 5 then wing = true end
		end
	end
	if wing then wing_shown, wing_dropped = true, false
	elseif not wing_dropped and on_ground() then wing_shown = false end      -- tolto il carico dal personale di terra
	if wing_shown then total = total + WING_PYLONS_DI end
	local door = dev:get_station_info(7)
	p_sta_door:set(door and door.CLSID == "{OV10_DOOR_OFF}" and 1 or 0)
	p_di:set(total)
	p_di_y:set(side)
	p_wing:set(wing_shown and 1 or 0)
	for name, st in pairs(TANK_AT) do                -- serbatoi presenti, anche vuoti: la DLL gestisce travaso e massa
		local id, count = clsid_at(st)
		p_tank[name]:set(TANK[id] and count > 0 and 1 or 0)
	end
end

local function station(i)
	local info = dev:get_station_info(i - 1)          -- le stazioni del dispositivo partono da 0
	if info and info.count and info.count > 0 then
		return info
	end
	return nil
end

local function cut(st) return SPONSON[st] and broken("GUN_" .. SPONSON[st]) end

local function say(text) print_message_to_user(text, 4) end

local sw
local function armed()
	if fm_alive() then return bus("ARM") end
	return sw.v.MASTER_ARM > 0.5 and p_lever:get() < 0.5
end

local function launch(st)
	dev:launch_station(st - 1)
	rockets = rockets + 1
	p_rockets:set(rockets)
end
local function is_rocket(info) local w = info and info.weapon; return w and w.level1 == wsType_Weapon and w.level2 == wsType_NURS end

-- AIM-9: stazione alare su FIRE col missile ancora appeso, prima la sinistra
local p_lock, p_tone = get_param_handle("WS_IR_MISSILE_LOCK"), get_param_handle("OV10_AIM9_TONE")   -- tono: 0 muto, 1 ricerca, 2 agganciato
local seeker = nil                    -- stazione del missile acceso
local function update_seeker(on)
	local st = nil
	for _i, k in ipairs({ { "STA_LW", 6 }, { "STA_RW", 7 } }) do
		local info = not st and on and sw.v[k[1]] > 0.5 and station(k[2])
		if info and AIM9[info.CLSID] then st = k[2] end
	end
	if st ~= seeker then
		seeker = st
		if st then dev:select_station(st - 1) end
	end
	p_tone:set(not st and 0 or p_lock:get() > 0 and 2 or 1)
end

-- pulsante premuto: da ogni stazione su FIRE un bengala, un razzo (SINGLE) o l'inizio della raffica (RIPPLE)
local spinning = {}                   -- SUU-11 e GPU-2/A in fuoco: il comando va ripetuto a ogni passo
local function gun_safe() return sw.v.BOMB_ARM > 0.5 end      -- la GPU-2/A, non la SUU-11
local function fire_stations()
	for _i, q in ipairs(PANEL) do
		local st = q[2]
		local info = sw.v[q[1]] > 0.5 and not cut(st) and station(st)
		if info then
			if AIM9[info.CLSID] then
				if st == seeker then launch(st) end
			elseif info.CLSID == GPU2A and gun_safe() then say("Station " .. q[3] .. ": the GPU-2/A is safe with BOMB ARM at NOSE & TAIL")
			elseif GUN_PODS[info.CLSID] then spinning[st] = true
			elseif info.CLSID == SUU25 then dev:launch_station(st - 1)
			elseif is_rocket(info) and single then launch(st)
			elseif is_rocket(info) then ripple[st] = ripple[st] or 0
			else say("Station " .. q[3] .. ": select DROP for this store") end
		end
	end
end

-- raffiche in corso: finiscono da sole anche se il pulsante e' stato rilasciato; il LAU-10 vuole l'impulso lungo
local function run_ripples(dt)
	for st, t in pairs(ripple) do
		local info = not cut(st) and station(st)
		if not info or not is_rocket(info) or (LAU10[info.CLSID] and not pickle and pressed < LAU10_PULSE) then ripple[st] = nil
		else
			t = t - dt
			if t <= 0.001 then
				launch(st)
				t = t + (LAU10[info.CLSID] and RIPPLE10 or RIPPLE)
			end
			ripple[st] = t
		end
	end
end

local PANEL_AT = {}
for _i, q in ipairs(PANEL) do PANEL_AT[q[2]] = q end
local function drop_order() return (clsid_at(2) == CBU55 or clsid_at(4) == CBU55) and DROP_ORDER_CBU or DROP_ORDER end

local function drop_stations()
	for _i, st in ipairs(drop_order()) do
		local q = PANEL_AT[st]
		local id = sw.v[q[1]] < -0.5 and not cut(st) and clsid_at(st)
		if id and AIM9[id] then say("Station " .. q[3] .. ": the AIM-9 cannot be jettisoned")
		elseif id == GPU2A then say("Station " .. q[3] .. ": the GPU-2/A can only be dropped with the EMER ST JETT handle")
		elseif id then drops[#drops + 1] = st end
	end
end

-- la bomba si arma: NOSE & TAIL tutte, TAIL solo la CBU-55
local function fuzed(id) return sw.v.BOMB_ARM > 0.5 or (sw.v.BOMB_ARM < -0.5 and id == CBU55) end

local function release(st)
	local id = not cut(st) and clsid_at(st)
	if not id then return end
	if st > 5 then wing_dropped = true end
	local row = DI[id]
	-- serbatoi, lanciatori e dispenser si staccano interi; bomba che BOMB ARM non arma: cade inerte
	if TANK[id] or id == SUU25 or (row and row.empty) or not fuzed(id) then dev:emergency_jettison(st - 1) else dev:launch_station(st - 1) end
end

-- sgancio d'emergenza: tutto insieme e inerte, tranne le bombe armate, che escono una alla volta perche' non si tocchino
local function live(st) local id = clsid_at(st) return BOMB[id] and not cut(st) and fuzed(id) and armed() end
local function let_go(st)
	local id = clsid_at(st)
	if not id or AIM9[id] then return end
	if st > 5 then wing_dropped = true end
	if live(st) then dev:launch_station(st - 1) else dev:emergency_jettison(st - 1) end
end
local function jettison(list)                -- list = insieme di stazioni
	for _i, st in ipairs(drop_order()) do
		if list[st] and live(st) then emer[#emer + 1] = st elseif list[st] then let_go(st) end
	end
end

local function changed(id, x)
	if id == "MASTER_ARM" then
		p_arm:set(x)
	elseif id == "EMER_REL" and x > 0.5 then
		if not on_ground() and bus("BAT") then
			local list = {}
			for st = 1, 7 do
				local store = not cut(st) and clsid_at(st)
				list[st] = not cut(st) and store ~= GPU2A
				if store == GPU2A then say("Station " .. PANEL_AT[st][3] .. ": the GPU-2/A can only be dropped with the EMER ST JETT handle")
				elseif store and AIM9[store] then say("Station " .. PANEL_AT[st][3] .. ": the AIM-9 cannot be jettisoned") end      -- let_go() lo lascia appeso
			end
			jettison(list)
		end
	elseif id == "EMER_JETT" and x > 0.5 then
		jettison({ true, true, false, true, true })
	end
end
sw = make_switches(dev, "WPN", changed)

for _i, k in ipairs({ "MasterArm", "TriggerOn", "TriggerOff", "PickleOn", "PickleOff", "JettisonStores", "StationNext", "StationMode",
                      "EmerJettHandle", "GunsReady", "BombArm", "RocketMode" }) do
	dev:listen_command(Keys[k])
end

-- ------------------------------------------------------------------ luci di lancio dei paracadutisti [TACMAN 10-95..10-101]
-- Il vero ha sulla console sinistra del pilota la levetta DROP-JUMP e nel vano due luci: READY ambra e DROP-JUMP verde [NATOPS OV-10A fig. 1-2, 1-5, 1-23 e 1-50]. Sul D la levetta
-- non e' disegnata: due tasti e i messaggi a schermo. Qui si accende solo la luce: chi c'e' a bordo e chi esce lo sa la missione (Missions/OV10_troops.lua), che la vede dall'argomento 438.
-- MASTER ARM e carichi non c'entrano. Bloccano solo portellone montato, aereo a terra e batteria morta [barra BATTERY: STIMA]; velocita' e quota avvisano e basta.
local V_MAX, V_LOW, V_HIGH = 130, 100, 110      -- KIAS: mai oltre 130 [10-99]; consigliati 100-110 livellati; in cabrata si esce prima di scendere sotto 100 [10-100]
local AGL_MIN = 700                              -- ft sul terreno, fune di vincolo [10-99]
local GREEN_TIME = 15                            -- s, poi la verde si spegne da sola: STIMA, quattro uomini escono in 5 s [10-100]
local p_jump, p_door_off = get_param_handle("OV10_JUMP"), get_param_handle("OV10_DOOR_OFF")      -- 0 spente, 0.5 ambra, 1 verde: la DLL lo porta sull'argomento 438
local base = get_base_data()
local jump, green_left = 0, 0
local function lamp(x) jump = x; p_jump:set(x) end
local function jump_key(command)
	local want = command == Keys.JumpSignal and 1 or 0.5
	if jump == want then lamp(0); return say(want == 1 and "JUMP light off" or "READY light off") end
	if not bus("BAT") then return say("Jump signal lights: no electrical power") end
	if want == 0.5 then
		lamp(0.5)
		return say(p_door_off:get() < 0.5 and "READY light (amber) - the cargo door is still fitted: remove it on the ground" or "READY light (amber): two minutes")
	end
	if p_door_off:get() < 0.5 then return say("Cannot jump: the cargo door must be removed on the ground") end
	if on_ground() then return say("Cannot jump: aircraft on the ground") end
	lamp(1); green_left = GREEN_TIME
	say("JUMP, JUMP, JUMP (green light)")            -- il pilota lo dice tre volte [10-100]
	local kias, agl = (base.getIndicatedAirSpeed() or 0) * 1.943844, (base.getRadarAltitude() or 0) / 0.3048
	if kias > V_MAX then say(string.format("WARNING: %.0f KIAS - never drop above %d KIAS, parachute strength", kias, V_MAX))
	elseif kias < V_LOW then say(string.format("CAUTION: %.0f KIAS - recover before %d KIAS", kias, V_LOW))
	elseif kias > V_HIGH then say(string.format("Advisory: %.0f KIAS - level drops are best at %d to %d KIAS", kias, V_LOW, V_HIGH)) end
	if agl < AGL_MIN then say(string.format("WARNING: %.0f ft above the ground - static line minimum %d ft", agl, AGL_MIN)) end
end
local function run_jump(dt)
	if jump == 0 then return end
	if not bus("BAT") then return lamp(0) end
	if jump == 1 then
		green_left = green_left - dt
		if green_left <= 0 or on_ground() then lamp(0) end
	end
end
for _i, k in ipairs({ "JumpReady", "JumpSignal" }) do dev:listen_command(Keys[k]) end

local MODE = { [1] = "FIRE", [0] = "SAFE", [-1] = "DROP" }
local function tell_station()
	local q = PANEL[picked]
	local info = station(q[2])
	say("Station " .. q[3] .. ": " .. MODE[sw.v[q[1]]] .. (info and "" or " (empty)"))
end

function post_initialize()
	local ok, v = pcall(get_aircraft_property_or_nil or get_aircraft_property, "RocketsSingle")      -- casella dell'editor: vale anche per chi parte in volo
	single = ok and (v == true or v == 1)
	p_di:set(0)
	p_di_y:set(0)
	p_wing:set(0)
	p_tone:set(0)
	p_guns:set(0)
	p_rockets:set(0)
	p_jump:set(0)
	for _n, p in pairs(p_tank) do p:set(0) end
	sw.birth()
	p_arm:set(sw.v.MASTER_ARM)
end

function SetCommand(command, value)
	if sw.command(command, value) then return end
	if command == Keys.JumpReady or command == Keys.JumpSignal then jump_key(command)
	elseif command == Keys.MasterArm then sw.toggle("MASTER_ARM")
	elseif command == Keys.TriggerOn then trigger = true
	elseif command == Keys.TriggerOff then trigger = false
	elseif command == Keys.PickleOn then
		if not pickle and armed() then
			fire_stations()
			drop_stations()
		end
		if not pickle then pressed = 0 end
		pickle = true
	elseif command == Keys.PickleOff then pickle = false
	elseif command == Keys.JettisonStores then sw.pulse("EMER_REL", 1)
	elseif command == Keys.EmerJettHandle then sw.toggle("EMER_JETT")
	elseif command == Keys.StationNext then
		picked = picked % #PANEL + 1
		tell_station()
	elseif command == Keys.StationMode then
		if picked == 0 then picked = 1 end
		sw.cycle(PANEL[picked][1], { 0, -1, 1 })
		tell_station()
	elseif command == Keys.GunsReady then
		local x = sw.v.GUNS_L > 0.5 and 0 or 1
		sw.key("GUNS_L", x)
		sw.key("GUNS_R", x)
		say(x > 0.5 and "INTL GUNS: READY" or "INTL GUNS: SAFE")
	elseif command == Keys.RocketMode then
		if on_ground() then single = not single; say("Rocket launchers: " .. (single and "SINGLE" or "RIPPLE"))
		else say("The rocket launcher mode can only be set on the ground") end
	elseif command == Keys.BombArm then
		sw.cycle("BOMB_ARM", { 0, 1, -1 })
		say("BOMB ARM: " .. ({ [0] = "SAFE", [1] = "NOSE & TAIL", [-1] = "TAIL" })[sw.v.BOMB_ARM])
	end
end

function update()
	sw.tick(update_time_step)
	di_timer = di_timer - update_time_step
	if di_timer <= 0 then
		di_timer = 1.0
		update_drag_index()
	end
	local on = armed()
	local function ready(k) return sw.v["GUNS_" .. k] > 0.5 and not broken("GUN_" .. k) end
	local want = trigger and on and (ready("L") or ready("R"))
	if want and not firing then
		dispatch_action(nil, iCommandPlaneFire)
		firing = true
	elseif firing and not want then
		dispatch_action(nil, iCommandPlaneFireOff)
		firing = false
	end
	if pickle then pressed = pressed + update_time_step end
	if on then run_ripples(update_time_step) end
	if not pickle or not on then spinning = {} end
	if firing then gun_time = gun_time + update_time_step elseif on_ground() then gun_time = 0 end      -- a terra si riarma
	local shake = firing and gun_time < GUN_TIME and 1 or 0
	for st in pairs(spinning) do
		local info = not cut(st) and station(st)
		local force = info and GUN_PODS[info.CLSID]
		if force and not (info.CLSID == GPU2A and gun_safe()) then dev:launch_station(st - 1); shake = shake + force end
	end
	p_guns:set(shake)
	update_seeker(on)
	run_jump(update_time_step)
	if not on then drops, ripple = {}, {} end
	drop_timer = drop_timer - update_time_step
	if drops[1] and drop_timer <= 0 then
		release(table.remove(drops, 1))
		drop_timer = DROP_INTERVAL
	end
	emer_timer = emer_timer - update_time_step
	if emer[1] and emer_timer <= 0 then
		let_go(table.remove(emer, 1))
		emer_timer = DROP_INTERVAL
	end
end

need_to_be_closed = false
