-- OV-10D Bronco (open source): inoltra al modello di volo le leve dei pannelli e fa la sequenza d'avviamento da tasto.
-- Nessuna logica d'impianto qui: la calcola la DLL dai parametri OV10_SW_<ID> (contratto, cap. 1, 4 e 6.4).
dofile(LockOn_Options.script_path .. "command_defs.lua")
dofile(LockOn_Options.script_path .. "Systems/switches.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

-- comandi comuni di DCS (Scripts/Input/command_defs.lua di ED)
local GEAR, FLAPS, FLAPS_ON, FLAPS_OFF, GEAR_UP, GEAR_DOWN = 68, 72, 145, 146, 430, 431
local START_ALL, STOP_ALL, START_L, START_R, STOP_L, STOP_R = 309, 310, 311, 312, 313, 314
local TOL, NORMAL, SHUT_OFF, FEATHER = 1, 2 / 3, 1 / 3, 0      -- leva di condizione
local FLAP_STOPS = { 0, 2 / 3, 1 }                             -- i tasti saltano HOLD
local SIGHT_MILS = 270                                    -- fondo corsa di MIL DEPRESSION [8-3]

local p_break = { [440] = get_param_handle("OV10_BREAK_F"), [441] = get_param_handle("OV10_BREAK_R") }
local p_alive, p_park = get_param_handle("OV10_SW_ALIVE"), get_param_handle("OV10_PARK_SET")
local p_amp, p_lever = get_param_handle("OV10_AMP"), get_param_handle("OV10_GEAR_LEVER")
local p_rpm = { L = get_param_handle("OV10_RPM_L"), R = get_param_handle("OV10_RPM_R") }
-- Blocchi di passo piatto [1-19, 1-20, 3-8, 3-16]: OV10_PROP_x (DLL) 0 libera, 1 sui blocchi, 2 in bandiera a motore spento; OV10_SW_PROPS_x = 1 = "porta tu la leva
-- di potenza in inversione". Lo usano solo i tasti di avviamento e arresto; chi fa la procedura a mano muove la leva vera
local p_prop = { L = get_param_handle("OV10_PROP_L"), R = get_param_handle("OV10_PROP_R") }
local p_props = { L = get_param_handle("OV10_SW_PROPS_L"), R = get_param_handle("OV10_SW_PROPS_R") }
local p_thr = { L = get_param_handle("OV10_THROTTLE_L"), R = get_param_handle("OV10_THROTTLE_R") }
local park_was = 0
local sw

local function other(k) return k == "L" and "R" or "L" end
local function rpm(k) return p_rpm[k]:get() * 1.2 end           -- 1 = 100 %
local function say(text, t) print_message_to_user(text, t or 6) end
local function no(k) return k == "L" and "No. 1" or "No. 2" end

-- la DLL che non legge ancora OV10_SW_* riceve i comandi di prima (OV10_FM_SYS = 0); quando li legge ignora questi numeri.
-- Le leve di condizione non ci sono: la DLL legge gia' OV10_SW_COND_L/R una per una, il comando vecchio le muoverebbe insieme.
local OLD = {
	GEAR = function(x) return x > 0.5 and GEAR_DOWN or GEAR_UP end,
	FLAP = function(x) return x < 0.1 and Keys.Flaps0 or x > 0.9 and Keys.Flaps40 or x > 0.5 and Keys.Flaps20 or nil end,
	LTS_TEST = function(x) return x > 0.5 and Keys.LightsTestOn or Keys.LightsTestOff end,
}
local from_key = false

-- un comando mandato da qui puo' tornare a questo stesso dispositivo, che lo ascolta come tasto: entro ECHO secondi si ignora, una volta sola
local ECHO, echo = 0.2, {}                                    -- [STIMA]
local function send(c)
	echo[c] = ECHO
	dispatch_action(nil, c)
end

-- maniglie delle porte [1-41, 1-43]: la DLL apre solo a terra sotto 30 kt e chiude sotto 90 KIAS (ov10_exterior.h); la maniglia che non puo' muovere la porta
-- torna dov'e' la porta. Si guarda la porta e non il comando: le due velocita' non sono uguali (la DLL toglie l'errore di posizione [ND fig. 11-3]), e una maniglia
-- rimasta su OPEN a porta chiusa la aprirebbe da sola dopo l'atterraggio
local DOORS, p_door = { "LOCK_FR", "LOCK_FL", "LOCK_RR", "LOCK_RL" }, {}
for _i, id in ipairs(DOORS) do p_door[id] = get_param_handle("OV10_DOOR_" .. id:sub(6)) end
local data, door_wait = get_base_data(), 1
local p_door_ground = get_param_handle("OV10_DOOR_GROUND")      -- 1 = fermo a terra, anche di pancia o col carrello rotto (door_ground, ov10_exterior.h)
local function door_free(x)
	local kias = data.getIndicatedAirSpeed() * 1.94384
	return (on_ground() or p_door_ground:get() > 0.5) and (x < 0.5 or kias < 30) or x < 0.5 and kias <= 90
end
-- portellone smontato [TACMAN 10-98]: la casella CargoDoorRemoved dell'editor passa alla DLL (che la prende anche da se', se DCS gliela da'), e un avviso quando cambia.
-- get_aircraft_property c'e' in A-4E-C (Systems/avionics.lua) e UH-60L; quando manca vale la strada della DLL
local p_off, p_off_prop, p_tank_c = get_param_handle("OV10_DOOR_OFF"), get_param_handle("OV10_PROP_DOOR_OFF"), get_param_handle("OV10_TANK_C")
local off_prop, off_was = 0, nil
local function door_off_birth()
	local ok, v = pcall(get_aircraft_property_or_nil or get_aircraft_property, "CargoDoorRemoved")
	off_prop, off_was = ok and (v == true or v == 1) and 1 or 0, nil
end
local function door_off_step()
	p_off_prop:set(off_prop)
	if door_wait > 0 then return end                             -- come sotto: prima della DLL il parametro e' della missione di prima
	local now = p_off:get() > 0.5
	if now and not off_was then
		say("Cargo door REMOVED: FLIR off, max 300 KIAS." .. (p_tank_c:get() > 0.5 and " Remove the centerline tank." or "") ..
			"\nParadrop in flight: not available yet.", 15)
	elseif off_was and not now then say("Cargo door refitted, still open: close it before takeoff.") end
	off_was = now
end
local function doors_return()
	if door_wait > 0 then door_wait = door_wait - DT return end
	for id, p in pairs(p_door) do
		local x, pos = sw.v[id], p:get()                            -- 0 chiusa, 0.9 aperta
		if (x > 0.5 and pos < 0.01 or x < 0.5 and pos > 0.89) and not door_free(x) then sw.key(id, 1 - x) end
	end
end
local function canopy()                                        -- tasto: chiude se ce n'e' una aperta, altrimenti le apre tutte e quattro
	local x = 1
	for _i, id in ipairs(DOORS) do if sw.v[id] > 0.5 then x = 0 end end
	if door_free(x) then for _i, id in ipairs(DOORS) do sw.key(id, x) end end
end

local function changed(id, x)
	-- la protezione chiusa riporta l'interruttore AIR START su AUTO
	for _i, k in ipairs({ "L", "R" }) do
		if (id == "GUARD_AIR_" .. k or id == "AIR_START_" .. k) and sw.v["GUARD_AIR_" .. k] < 0.5 and sw.v["AIR_START_" .. k] ~= 0 then
			sw.key("AIR_START_" .. k, 0)
		end
	end
	if OLD[id] and not from_key and not fm_alive() then
		local c = OLD[id](x)
		if c then send(c) end
	end
end
sw = make_switches(dev, "SYS", changed)

-- ------------------------------------------------------------ sedile: 5 pollici di corsa, barra PRIMARIA [1-46, FO-2]. DCS non muove il sedile ma l'occhio
-- del pilota: comandi iCommandViewPitCameraMoveUp 484, Down 485, Stop 490, Center 491, numeri letti nella tabella di bin/Input.dll [2.9.34]. Tenuto premuto
-- sale di 6 cm in 2 s [misurato in DCS il 28/12/2026]: corsa intera in 4 s, velocita' vera ignota [STIMA]. A impulsi, come fa A-4E-C Systems/seat.lua, faceva 4 mm in 5 s. Fermi = limiti di Views.lua.
local SEAT_UP, SEAT_DOWN, SEAT_STOP, SEAT_CENTER = 484, 485, 490, 491
local seat_moving = 0
local function seat()
	local x = bus("PRI") and sw.v.SEAT_ADJ or 0
	if x ~= 0 then dispatch_action(nil, x > 0 and SEAT_UP or SEAT_DOWN) elseif seat_moving ~= 0 then dispatch_action(nil, SEAT_STOP) end
	seat_moving = x
end

-- ------------------------------------------------------------ avviamento da tasto [NATOPS 3-8, 3-9; contratto 6.4]
local START_LIMIT = 60          -- s, attesa massima dei giri e dell'amperometro [STIMA]
local jobs, step, clock = {}, nil, 0

-- Il manuale, dopo un avviamento a batteria, vuole la ricarica finita e meno di 100 A prima del secondo motore [3-9]. La ricarica e' il picco che cala dopo
-- l'aggancio del generatore: con la batteria scarica la corrente si ferma poco sopra 100 A e "meno di 100" non arriverebbe mai. Si parte quindi a meno di
-- 100 A, oppure ad amperometro fermo: non si muove di piu' di AMP_STILL in un secondo [STIMA nostra, deroga dichiarata; sopra 200 A non si parte, 1-23]
local AMP_OK, AMP_STILL, AMP_TAU = 100, 1, 12                 -- A, A/s, s: costante del picco nella DLL, serve solo a stimare l'attesa
local amp = {}                                               -- lettura di un secondo fa, s da allora, calo in A/s
local function amps() return p_amp:get() * 400 end
local function amp_watch()
	amp.t = (amp.t or 0) + DT
	if not amp.was then amp.was, amp.t = amps(), 0
	elseif amp.t > 0.999 then amp.fall, amp.was, amp.t = amp.was - amps(), amps(), 0 end
end
local function amp_ready()
	return amps() < AMP_OK or amps() < 200 and amp.fall ~= nil and math.abs(amp.fall) <= AMP_STILL
end
-- il picco cala come exp(-t/TAU): dal calo si sa dove arriva e quando
local function amp_left()
	if not amp.fall or amp.fall <= AMP_STILL then return nil end
	local peak = AMP_TAU * amp.fall
	local rest, left = amps() - peak, AMP_TAU * math.log(amp.fall / AMP_STILL)
	if rest < AMP_OK then left = math.min(left, AMP_TAU * math.log(peak / (AMP_OK - rest))) end
	return math.max(left, 0)
end

-- stato a schermo ogni STATUS secondi, con quanto manca: per i giri si stima dalla salita dell'ultimo intervallo
local STATUS, LONG, status = 5, 20, { t = 0 }
local function left_text(s) return s and string.format(", about %.0f s left", s) or "" end
local function report(k)
	status.t = status.t - DT
	if status.t > 0 then return end
	status.t = STATUS
	local r = rpm(k)
	if step == "load" then
		say(string.format("Engine %s running, generator recharging the battery: %.0f A (limit %d)%s. Then engine %s", no(other(k)), amps(), AMP_OK, left_text(amp_left()), no(k)), STATUS)
	elseif step == "light" or step == "spool" then
		local rate = status.was and (r - status.was) / STATUS or 0
		say(string.format("Starting engine %s: %.0f %% rpm, ready at 52 %%%s%s", no(k), r * 100, left_text(r < 0.52 and rate > 0.002 and (0.52 - r) / rate or nil),
			jobs[2] and ". Then engine " .. no(jobs[2]) or ""), STATUS)
		status.was = r
	end
end

local UNFEATHER, UNLOCK, STOP_LIMIT = 4, 1.5, 60              -- s: pompa accesa per togliere la bandiera, leva in inversione per lo sblocco, arresto piu' lungo [STIMA]
local assist, nag = {}, { L = 0, R = 0 }
local function props(k, kind) assist[k] = kind and { kind = kind, t = 0, all = 0 } or nil p_props[k]:set(kind and 1 or 0) end

local function go(name) step, clock = name, 0 end

local function cancel(k)                                       -- toglie dalla coda solo questo motore e rimette a posto AIR START e leva di potenza
	for i = #jobs, 1, -1 do
		if jobs[i] == k then
			table.remove(jobs, i)
			if i == 1 then step = nil end
		end
	end
	if assist[k] and assist[k].kind == "unfeather" then props(k) end
	sw.key("AIR_START_" .. k, 0)
	sw.key("GUARD_AIR_" .. k, 0)
end

local function abort(k)
	sw.key("COND_" .. k, SHUT_OFF)                           -- prima il combustibile, poi ABORT [3-9]
	sw.key("START_" .. k, -1)
	say("Engine start aborted")
	cancel(k)
	jobs, step = {}, nil
end

local function props_step(k)
	local a = assist[k]
	if a then
		if a.kind ~= "unlock" or p_prop[k]:get() ~= 1 then a.t = a.t + DT end      -- il colpo d'inversione si conta da quando le pale si sbloccano: 65 % dei giri, 96 % con l'asse su T.O./LAND
		a.all = a.all + DT
		if not on_ground() or a.kind == "unlock" and (a.t > UNLOCK or a.all > START_LIMIT) or a.kind == "stop" and (rpm(k) < 0.002 or a.t > STOP_LIMIT) then props(k) end
	end
	-- chi ha avviato a mano e apre la manetta con le pale ancora sui blocchi non ha spinta: glielo si dice, una volta ogni 15 s
	nag[k] = math.max(nag[k] - DT, 0)
	if not a and nag[k] == 0 and p_prop[k]:get() == 1 and rpm(k) > 0.6 and p_thr[k]:get() > 0.25 then
		nag[k] = 15
		say("Propeller " .. no(k) .. " is on the start locks: hold REVERSE with the power lever forward for a moment")
	end
end

local STEPS = {}
-- elica in bandiera a terra: AIR START su CRANK con la leva in inversione, poi leva avanti [3-8]
function STEPS.unfeather(k)
	if clock < UNFEATHER then return end
	if sw.v["AIR_START_" .. k] ~= 0 then
		sw.key("AIR_START_" .. k, 0)
		sw.key("GUARD_AIR_" .. k, 0)
		props(k)
	elseif p_prop[k]:get() == 1 then go("begin")
	elseif clock > 3 * UNFEATHER then say("Propeller still feathered") abort(k) end
end
function STEPS.begin(k)
	if assist[k] and assist[k].kind == "stop" then return end      -- premuto durante l'arresto: prima l'elica si ferma sui blocchi
	if rpm(k) >= 0.60 then table.remove(jobs, 1) step = nil return end       -- gia' in moto
	if sw.v.BATTERY < 0 then sw.key("BATTERY", 0) end
	sw.key("FUEL_SOV_" .. k, 0)
	sw.key("COND_" .. k, SHUT_OFF)
	if not on_ground() then                                      -- in volo il motorino e' escluso: AIR START [1-14, 5-6]
		sw.key("GUARD_AIR_" .. k, 1)
		sw.key("AIR_START_" .. k, 1)
		go("light")
		return
	end
	if fm_alive() and p_prop[k]:get() == 2 then                  -- "to avoid hot or hanging starts" [1-19]
		if clock < 0.5 then return end                           -- la batteria appena inserita
		sw.key("GUARD_AIR_" .. k, 1)
		sw.key("AIR_START_" .. k, -1)
		props(k, "unfeather")
		say("Unfeathering propeller " .. no(k))
		go("unfeather")
		return
	end
	sw.key("AM_SEL", k == "L" and rpm("R") > 0.5 and 0 or 1)     -- amperometro sul generatore gia' in linea
	sw.key("START_" .. k, 0)
	amp, status.t = {}, 1.5                                      -- il primo stato quando il calo e' gia' misurato
	go("load")
end
function STEPS.load(k)
	amp_watch()
	if rpm(other(k)) >= 0.5 and not amp_ready() and clock < START_LIMIT then return end      -- ammesso anche allo scadere: il motorino ha la batteria e l'altro generatore
	sw.pulse("START_" .. k, 1)
	say("Starting engine " .. no(k), STATUS)
	status.t, status.was = STATUS, nil
	go("light")
end
function STEPS.light(k)
	if rpm(k) >= 0.10 then
		sw.key("COND_" .. k, NORMAL)
		go("spool")
	elseif clock > 15 then                                       -- una prova dura 15 s [1-59]
		abort(k)
	end
end
function STEPS.spool(k)
	if rpm(k) >= 0.52 and (rpm(other(k)) >= 0.5 or sw.v["AIR_START_" .. k] ~= 0 or bus("MON")) then
		sw.key("AIR_START_" .. k, 0)
		sw.key("GUARD_AIR_" .. k, 0)
		if sw.v.INST_PWR == 0 then sw.key("INST_PWR", 1) end
		if on_ground() then props(k, "unlock") end               -- "retarding the power levers into the reverse range momentarily" [1-19]
		table.remove(jobs, 1)
		step = nil
		if #jobs == 0 and on_ground() then                      -- chi avvia da tasto riceve l'aereo pronto: travaso, smorzatore, radar altimetro, luci
			for id, v in pairs({ XFER_L = 1, XFER_C = 1, XFER_R = 1, YAW_DAMP = 1, RALT_KNOB = .05, ANTI_COLL = 1, WING_TAIL = 1, EXT_MASTER = 0 }) do sw.key(id, v) end
		end
		if #jobs == 0 then
			local both_on = rpm(other(k)) >= 0.5
			local shut = both_on and on_ground() and door_free(0)
			if shut then for _i, id in ipairs(DOORS) do sw.key(id, 0) end end      -- porte chiuse prima di muoversi
			say((both_on and "Engine start complete: both engines running" or "Engine " .. no(k) .. " running") .. (shut and ", canopy doors closed" or "")
				.. ". Before take-off: radios, IFF and lights as required, parking brake, flaps, condition levers T.O./LAND", LONG)
		end
	elseif clock > START_LIMIT then
		abort(k)
	end
end

local shutdown = nil                                           -- arresto completo da tasto in corso: s dall'inizio
local function start(...)
	shutdown = nil
	from_key = true
	if fm_alive() then
		for _i, k in ipairs({ ... }) do                          -- in coda: il motore che si sta gia' avviando non si interrompe
			local queued = false
			for _j, q in ipairs(jobs) do queued = queued or q == k end
			if not queued then jobs[#jobs + 1] = k end
		end
	else                                                         -- la DLL di prima avvia da sola: qui si muovono solo le leve
		sw.key("BATTERY", 0)
		sw.key("INST_PWR", 1)
		for _i, k in ipairs({ ... }) do sw.key("COND_" .. k, TOL) end
	end
	from_key = false
end

local function stop(...)
	from_key = true
	-- a terra FUEL SHUT-OFF con la leva in inversione fino all'arresto, cosi' le pale restano sui blocchi [3-16]; in volo bandiera [5-9]
	for _i, k in ipairs({ ... }) do
		cancel(k)
		sw.key("COND_" .. k, on_ground() and SHUT_OFF or FEATHER)
		if on_ground() and rpm(k) < 0.6 then sw.pulse("START_" .. k, -1) end      -- motorino ancora inserito: ABORT [3-9]
		if on_ground() then props(k, "stop") end
	end
	from_key = false
end

-- arresto completo [3-16]: fermi i motori, interruttori come a freddo; la batteria per ultima. Radio, TACAN e IFF stanno sui loro pannelli e restano al pilota
local OFF, SHUT_LIMIT = { "XFER_L", "XFER_C", "XFER_R", "YAW_DAMP", "RALT_KNOB", "PITOT_HEAT", "ANTI_COLL", "WING_TAIL", "FORM", "EXT_MASTER", "CONSOLES", "INSTRUMENTS", "FLT_INSTR", "FLOOD", "HIGH_INT",
	"R_CONSOLES", "R_INSTR", "INST_PWR", "BATTERY" }, 90        -- s, poi si rinuncia [STIMA]
local cold = {}
for _i, r in ipairs(controls) do cold[r[2]] = r[5] end
local function stop_all()
	local running = on_ground() and (rpm("L") > 0.6 or rpm("R") > 0.6)      -- un avviamento interrotto non toglie corrente
	stop("L", "R")
	shutdown = running and 0 or nil
	status.t, status.was = 0, nil
end
local function shutdown_step()
	shutdown = shutdown + DT
	if not on_ground() or shutdown > SHUT_LIMIT then shutdown = nil return end
	local top = math.max(rpm("L"), rpm("R"))
	if not assist.L and not assist.R and top < 0.05 then
		shutdown = nil
		for _i, id in ipairs(OFF) do sw.key(id, cold[id]) end
		say("Shutdown complete: propellers on the start locks, fuel transfer, lights, inverter and battery OFF. By hand: radios, TACAN and IFF OFF, parking brake, canopy doors", LONG)
		return
	end
	status.t = status.t - DT
	if status.t <= 0 then
		status.t = STATUS
		local left = status.was and status.was > top + 0.005 and STATUS * math.log(top / 0.002) / math.log(status.was / top) or nil      -- i giri calano in proporzione a quanti ne restano
		say(string.format("Shutting down, propellers held on the start locks: No. 1 %.0f %%, No. 2 %.0f %% rpm%s", rpm("L") * 100, rpm("R") * 100, left_text(left)), STATUS)
		status.was = top
	end
end

-- inversione a scatto: la DLL conosce solo inserita e tolta, tenute da un tasto. Vale a terra [3-14]: al distacco si toglie da sola
local reverse = false
local function set_reverse(on)
	if on == reverse then return end
	reverse = on
	send(on and Keys.ReverseOn or Keys.ReverseOff)
	say(on and "REVERSE engaged: press again to release" or "REVERSE released", 3)
end

-- ------------------------------------------------------------ tasti
local function flap_step(d)
	local at = 1
	for i, x in ipairs(FLAP_STOPS) do if sw.v.FLAP >= x - 0.01 then at = i end end
	if d < 0 and sw.v.FLAP > FLAP_STOPS[at] + 0.01 then d = 0 end   -- da HOLD un passo in su porta a UP
	sw.key("FLAP", FLAP_STOPS[math.max(1, math.min(3, at + d))])
end
local function gear(x)
	if x < 0.5 and on_ground() then return end                   -- a terra il tasto non alza; la maniglia col mouse si'
	sw.key("GEAR", x)
end
-- La DLL che ascolta ancora i tasti scarta "su" con peso sulle ruote, dove la maniglia si alza e il carrello resta giu' [1-31]: qui il comando
-- si rimanda quando le ruote si staccano, e comunque ogni volta che la DLL (OV10_GEAR_LEVER) e la maniglia non sono d'accordo.
local GEAR_LAG, gear_off = 0.3, 0                             -- s di disaccordo prima di rimandare [STIMA]
local function gear_sync()
	local off = not fm_alive() and (p_lever:get() > 0.5) ~= (sw.v.GEAR > 0.5) and not (sw.v.GEAR < 0.5 and on_ground())
	gear_off = off and gear_off + DT or 0
	if gear_off >= GEAR_LAG then
		gear_off = 0
		send(OLD.GEAR(sw.v.GEAR))
	end
end
local function both(x) sw.key("COND_L", x) sw.key("COND_R", x) end
-- Leve di condizione su asse. Verso come le manette: leva avanti = -1 = T.O./LAND. Con la leva su FUEL SHUT-OFF o FEATHER l'asse aspetta: il motore
-- si accende e si spegne solo con leva, tasto o avviamento automatico; appena la leva torna su NORMAL FLIGHT prende la posizione dell'asse.
local AXIS, wish = { [Keys.CondAxis] = { "COND_L", "COND_R" }, [Keys.CondAxisL] = { "COND_L" }, [Keys.CondAxisR] = { "COND_R" } }, {}
local AXIS_GAP, was_open = 0.1, {}                            -- mezza zona morta a centro corsa [STIMA]
local function follow(id)
	if wish[id] and sw.v[id] > 0.5 and math.abs(sw.v[id] - wish[id]) > 0.01 then sw.key(id, wish[id]) end
end
local function cond_axis(ids, x)
	local want = x < -AXIS_GAP and TOL or x > AXIS_GAP and NORMAL or nil
	for _i, id in ipairs(ids) do
		if want and want ~= wish[id] then wish[id] = want follow(id) end
	end
end
local function cond_open()                                     -- la leva ha appena lasciato FUEL SHUT-OFF: vale l'asse
	for _i, id in ipairs({ "COND_L", "COND_R" }) do
		local open = sw.v[id] > 0.5
		if open and not was_open[id] then follow(id) end      -- anche al primo giro: DCS manda gli assi appena parte la missione
		was_open[id] = open
	end
end
local function add(id, d) sw.key(id, sw.v[id] + d) end

local KEY = {
	[GEAR] = function() gear(sw.v.GEAR > 0.5 and 0 or 1) end,
	[GEAR_UP] = function() gear(0) end,
	[GEAR_DOWN] = function() gear(1) end,
	[FLAPS] = function() if sw.v.FLAP > 0.9 then sw.key("FLAP", 0) else flap_step(1) end end,
	[FLAPS_ON] = function() flap_step(1) end,
	[FLAPS_OFF] = function() flap_step(-1) end,
	[Keys.Flaps0] = function() sw.key("FLAP", 0) end,
	[Keys.Flaps20] = function() sw.key("FLAP", 2 / 3) end,
	[Keys.Flaps40] = function() sw.key("FLAP", 1) end,
	[Keys.CondTOL] = function() both(TOL) end,
	[Keys.CondNormal] = function() both(NORMAL) end,
	[Keys.CondToggle] = function() both(sw.v.COND_L > 0.9 and NORMAL or TOL) end,
	[Keys.LightsTestOn] = function() sw.key("LTS_TEST", 1) end,
	[Keys.LightsTestOff] = function() sw.key("LTS_TEST", 0) end,
	[Keys.ExtLtsMaster] = function() sw.cycle("EXT_MASTER", { -1, 0, 1 }) end,
	[Keys.WingTailLts] = function() sw.cycle("WING_TAIL", { 0, -1, 1 }) end,
	[Keys.FormLts] = function() sw.cycle("FORM", { 0, -1, 1 }) end,
	[Keys.AntiColl] = function() sw.toggle("ANTI_COLL") end,
	[Keys.XferL] = function() sw.toggle("XFER_L") end,
	[Keys.XferC] = function() sw.toggle("XFER_C") end,
	[Keys.XferR] = function() sw.toggle("XFER_R") end,
	[Keys.ParkingBrake] = function() sw.toggle("PARK") end,
	[Keys.IntLtsCycle] = function()
		sw.cycle("INSTRUMENTS", { 0, 0.35, 0.7, 1 })
		sw.key("CONSOLES", sw.v.INSTRUMENTS)
		sw.key("FLT_INSTR", sw.v.INSTRUMENTS)
	end,
	[Keys.SightBrightUp] = function() add("SIGHT_BRT", 0.1) end,
	[Keys.SightBrightDown] = function() add("SIGHT_BRT", -0.1) end,
	[Keys.SightDepressUp] = function() add("SIGHT_DEPR", 5 / SIGHT_MILS) end,
	[Keys.SightDepressDown] = function() add("SIGHT_DEPR", -5 / SIGHT_MILS) end,
	[Keys.Canopy] = canopy,
	[Keys.ReverseToggle] = function() set_reverse(not reverse and on_ground()) end,
	[Keys.ReverseOff] = function() reverse = false end,          -- lasciato il tasto tenuto: la DLL l'ha gia' tolta
	[Keys.SeatDefault] = function() dispatch_action(nil, SEAT_CENTER) end,      -- comodita' di vista, non un comando dell'aereo: va anche senza corrente
	[Keys.StickHide] = function()                                -- insieme; una sola col clic sulla sua barra
		local x = sw.v.STICK_HIDE_F > 0.5 and 0 or 1
		sw.key("STICK_HIDE_F", x)
		sw.key("STICK_HIDE_R", x)
	end,
	[Keys.YawDamper] = function() sw.key("YAW_DAMP", sw.v.YAW_DAMP > 0.5 and 0 or 1) end,
	[START_ALL] = function() start("L", "R") end,
	[START_L] = function() start("L") end,
	[START_R] = function() start("R") end,
	[STOP_ALL] = stop_all,
	[STOP_L] = function() stop("L") end,
	[STOP_R] = function() stop("R") end,
}
for c in pairs(KEY) do dev:listen_command(c) end
for c in pairs(AXIS) do dev:listen_command(c) end            -- come gli assi del FLIR, che in volo arrivano; quelli non ascoltati non si sono visti

function post_initialize()
	from_key = true                                              -- lo stato di nascita non e' un comando
	sw.birth()
	from_key = false
	door_wait = 1                                                -- s: il primo update() puo' arrivare prima della DLL, coi parametri della missione di prima
	door_off_birth()
	p_off_prop:set(off_prop)
	p_alive:set(1)
	for _i, k in ipairs({ "L", "R" }) do p_props[k]:set(0) end
end

function SetCommand(command, value)
	if sw.command(command, value) then return end
	if AXIS[command] then cond_axis(AXIS[command], axis_value(command, value)) return end
	if echo[command] then echo[command] = nil return end
	local f = KEY[command]
	if f then
		from_key = true
		f()
		from_key = false
	end
end

function update()
	sw.tick(DT)
	for arg, p in pairs(p_break) do p:set(get_aircraft_draw_argument_value(arg)) end      -- eiezione: li muove Bailout in OV-10D.lua, come l'A-4E-C legge il suo tettuccio
	for c, t in pairs(echo) do echo[c] = t > DT and t - DT or nil end
	door_off_step()
	doors_return()
	cond_open()
	props_step("L")
	props_step("R")
	gear_sync()
	seat()
	local set = p_park:get()                                     -- freno liberato dai pedali: la maniglia rientra
	if park_was > 0.5 and set < 0.5 then sw.key("PARK", 0) end
	park_was = set
	if reverse and not on_ground() then set_reverse(false) end
	if shutdown then shutdown_step() end
	if jobs[1] then
		clock = clock + DT
		if not step then go("begin") end
		STEPS[step](jobs[1])
		if jobs[1] then report(jobs[1]) end
	end
	p_alive:set(1)
end

need_to_be_closed = false
