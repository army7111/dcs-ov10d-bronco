-- OV-10D Bronco (open source): sensore notturno AN/AAS-37 (FLIR + telemetro/designatore laser).
-- Fonte: NATOPS NAVAIR 01-OV10D-1, Sezione VIII (reference/natops_ov10d_aircraft.md, parte B6).
--
-- Dal manuale: modi OFF / STBY / MANTRK / CPTRTRK / POS / FWD, limiti della torretta (200 gradi a sinistra e a destra,
-- da +15 a -84 in elevazione, FWD da 0 a -57), tempi di riscaldamento ("NOT READY" entro 2 minuti, "COOLING" entro 10),
-- comando del pilota (OPERATOR / NARROW / WIDE), interblocchi e inviluppo del laser (fig. 8-12), limite di 15000 ft.
-- [STIMA] perche' il manuale non li da': velocita' di brandeggio, portata massima del laser, tempo di riscaldamento dei rivelatori a impianto spento.
-- Le manopole e gli interruttori sono i comandi 234, 235, 270-287, 325-328 e 385-387 del contratto; i tasti muovono le stesse leve.
-- Alimentazione: barra MONITOR e interruttore NO. 3 INV; il pilota da solo accende l'impianto con FLIR COMD su WIDE [8-16].
--
-- LIMITI DI QUESTA VERSIONE
--   * L'immagine e' quella infrarossa di DCS, ripresa dalla torretta con la nostra bin/OV10_AV.dll (avionics/). Senza DLL, o con FLIR_CAM = false in
--     controls.lua, resta la sola simbologia.
--   * La distanza laser e' calcolata su terreno piano alla quota del suolo sotto l'aereo (dal radar altimetro).
--   * Il laser misura ma non illumina il bersaglio per le armi: dall'abitacolo non si puo' creare il punto laser.
--   * L'inseguitore video aggancia un punto del terreno, non un oggetto.
--   * SPIE. RCVR O TEMP, CONTROL SERVO FAIL, POWER SUPPLY FAIL, CODE FAIL, RANGE FAIL e LOW POWER si vedono solo nella prova luci: nel modello non c'e' il guasto.
--   * GUASTI (08_danni.md, cap. 3). FLIR = torretta: niente immagine ne' laser, resta dov'e', NOT READY acceso (giroscopi fermi [8-8]), con RCVR CONV FAIL [8-9],
--     LRD FAIL e DES FAIL, perche' il laser sta nella torretta [8-8]. INV3 = invertitore 3:
--     tutto spento. GYRO = giroscopio MD-1, che da' beccheggio e rollio al sensore [1-33]: CPTRTRK non compensa piu' le manovre [STIMA].
--   * PORTELLONE SMONTATO (lanci): tutto spento. Convertitore, inseguitore e fusibili stanno nel portellone [8-7, 1-25, 1-27] e i cavi si ripongono [TACMAN 10-98]; lo schermo lo scrive.
--   * AIUTI NOSTRI, non dell'apparato: sullo schermo il modo in corso (o PILOT) e, finche' il sensore si raffredda, NOT TIMED OUT col tempo che manca; a MODE su
--     STBY lo schermo davanti dice come accenderlo [richiesta del pilota, 28/12/2026]. Nel manuale il modo si legge sui pannelli e il tempo non si vede.
--   * CONTRAST e CTRS schiariscono o scuriscono la sola immagine, su fondo nero: la DLL riprende un quadro solo per i due posti, e il livello del nero non cambia.
dofile(LockOn_Options.script_path .. "command_defs.lua")
dofile(LockOn_Options.script_path .. "Systems/switches.lua")

local dev = GetSelf()
local dt = 0.02
make_default_activity(dt)
local sensor_data = get_base_data()

local MODE = { OFF = 0, STBY = 1, MANTRK = 2, CPTRTRK = 3, POS = 4, FWD = 5 }
local AZ_MAX, EL_MAX, EL_MIN = 200.0, 15.0, -84.0      -- gradi [NATOPS 8-7]
local FWD_DEPRESSION_MAX = 57.0                        -- gradi [NATOPS 8-7]
local T_NOT_READY, T_COOLING = 100.0, 480.0            -- s: entro 2 e 10 minuti [NATOPS 8-15]; valori scelti dentro i limiti
local ALT_LIMIT_FT = 15000.0                           -- [NATOPS 8-15, CAUTION]
local RATE_REPOSITION = 60.0                           -- gradi/s, torretta che va in posizione [STIMA]
local RATE_SLEW_WIDE, RATE_SLEW_NAR = 20.0, 5.0        -- gradi/s a comando pieno [STIMA]
-- campo orizzontale in gradi [STIMA: il NATOPS non lo da'. Rapporto 3:1 come l'AN/AAS-36 del P-3C (tesi NPS ADA331245, tab. 4.5); 15 gradi verticali
-- dai FLIR a moduli comuni del 1978 (ADA118043), qui in 4:3]
local FOV_WIDE, FOV_NAR = 20.0, 6.7
local LASER_MAX_RANGE = 9999.0                         -- m: l'indicatore ha quattro cifre in metri [NATOPS 8-13]; portata reale non data

local T_BIT = 40.0                                     -- s, prova BIT: SYS GO "within 1 minute" [8-16]; valore dentro il limite [STIMA]
local LRD_TEST_S, LRD_TEST_RANGE = 20.0, 9985          -- prova del laser: pulsante tenuto almeno 20 s, distanza 9985 [8-17]
local T_WARM_UP = 300.0                                -- s senza corrente perche' i rivelatori tornino caldi [STIMA]
local CMD = { [1] = 1, [0] = 2, [-1] = 0 }             -- FLIR COMD: NARROW, WIDE, OPERATOR

local mode = MODE.OFF
local az, el = -AZ_MAX, EL_MAX                         -- posizione di riposo: "CCW and up limits" [NATOPS 8-17]
local pos_az, pos_el = 0.0, 0.0                        -- manopole POS CONTROL
local slewed = false                                   -- i tasti hanno spostato la mira in POS: le manopole vanno rimesse in pari
local pilot_cmd = 0                                    -- 0 OPERATOR, 1 NARROW, 2 WIDE
local warm_t = 0.0
-- brandeggio: ogni tasto mette e toglie solo la sua direzione, gli assi si sommano. Il comando vero e' a pressione, velocita' proporzionale [8-7, 8-10]
local slew = { u = 0, d = 0, l = 0, r = 0, h = 0, v = 0 }
local SLEW_KEY = { [Keys.FlirSlewUp] = { "u", 1 }, [Keys.FlirSlewDown] = { "d", 1 }, [Keys.FlirSlewLeft] = { "l", 1 }, [Keys.FlirSlewRight] = { "r", 1 },
                   [Keys.FlirSlewUpOff] = { "u", 0 }, [Keys.FlirSlewDownOff] = { "d", 0 }, [Keys.FlirSlewLeftOff] = { "l", 0 }, [Keys.FlirSlewRightOff] = { "r", 0 } }
local SLEW_GAP = 0.05                                  -- zona morta degli assi, da li' in poi proporzionale [STIMA]
local locked = false                                   -- inseguitore video agganciato
local point = nil                                      -- punto del terreno tenuto: {x, y, z} negli assi del mondo
local laser_fire = false
local range = 0.0
local bit_t, sys_go = nil, false                       -- s che mancano alla fine della prova BIT; SYS GO acceso
local lrd_test, lrd_t, lrd_go = false, 0.0, false      -- TST dell'LRD CODE GENERATOR su ON; s di fuoco in prova; GO acceso

local P = {}
for _, n in ipairs({ "AZ", "EL", "AZ_N", "EL_N", "VIDEO", "GATE", "RANGE", "LASING", "INHIB", "NOTREADY", "COOLING",
                     "PLT", "MODE", "NAR", "ARM", "ENABLE", "WHOT", "FIRE", "VIDEO_OBS", "GRAY", "BRT", "BRT_OBS", "RTCL", "RTCL_OBS", "RANGE_BRT",
                     "TAG", "TAG_OBS", "WAIT_M", "WAIT_S", "SYM", "SYM_OBS", "FOV", "IR_GAIN", "IR_BLUR", "PT", "PX", "PY", "PZ" }) do      -- da FOV in poi li legge OV10_AV.dll, che riprende l'immagine
	P[n] = get_param_handle("OV10_FLIR_" .. n)
end
local p_gear, p_gear_pos = get_param_handle("OV10_GEAR_LEVER"), get_param_handle("OV10_GEAR_POS")
local p_code, p_mils = get_param_handle("OV10_LASER_CODE"), {}
-- spie dei pannelli, argomenti 388-406. PLT, LASING e INHIB le accende la DLL
local lamps = {}
for _, n in ipairs({ "NOTRDY", "COOL", "RCVR", "OTEMP", "SERVO", "PSFAIL", "BIT", "SYSGO", "LRDF", "DES", "LOWP", "CODEF", "RNGF", "TST", "TOFF", "TON", "TGO", "STAT", "STAT_P" }) do
	lamps[n] = get_param_handle("OV10_L_" .. n)
end
local p_dim, p_test, p_test_obs = get_param_handle("OV10_LT_DIM"), get_param_handle("OV10_SW_LTS_TEST"), get_param_handle("OV10_SW_R_LTS_TEST")
for i = 1, 3 do p_mils[i] = get_param_handle("OV10_MILS_" .. i) end

for _, k in ipairs({ "FlirModeNext", "FlirModePrev", "FlirSlewUp", "FlirSlewDown", "FlirSlewLeft", "FlirSlewRight",
                     "FlirSlewStop", "FlirSlewUpOff", "FlirSlewDownOff", "FlirSlewLeftOff", "FlirSlewRightOff", "FlirSlewAxisH", "FlirSlewAxisV", "FlirTrigger", "FlirFov", "FlirPolarity", "FlirCmd", "FlirDepressUp",
                     "FlirDepressDown", "FlirCptrTrk", "LaserEnable", "LaserArm", "LaserFireOn", "LaserFireOff" }) do
	dev:listen_command(Keys[k])
end

local function clamp(v, lo, hi) return math.max(lo, math.min(hi, v)) end
local function toward(v, target, rate) return v + clamp(target - v, -rate * dt, rate * dt) end

-- Assi di DCS: x avanti (nord nel mondo), y in alto, z a destra (est nel mondo).
-- Angoli: prua in senso orario da nord, beccheggio + a cabrare, rollio + ala destra giu'.
local function attitude()
	-- getHeading() di DCS cresce in senso antiorario: la prua vera e' 2*pi - valore [DA VERIFICARE IN DCS]
	return 2 * math.pi - sensor_data.getHeading(), sensor_data.getPitch(), sensor_data.getRoll()
end

local function body_to_world(bx, by, bz, psi, theta, phi)
	local y1 = by * math.cos(phi) - bz * math.sin(phi)
	local z1 = by * math.sin(phi) + bz * math.cos(phi)
	local x2 = bx * math.cos(theta) - y1 * math.sin(theta)
	local y2 = bx * math.sin(theta) + y1 * math.cos(theta)
	return x2 * math.cos(psi) - z1 * math.sin(psi), y2, x2 * math.sin(psi) + z1 * math.cos(psi)
end

local function world_to_body(wx, wy, wz, psi, theta, phi)
	local x2 = wx * math.cos(psi) + wz * math.sin(psi)
	local z1 = -wx * math.sin(psi) + wz * math.cos(psi)
	local bx = x2 * math.cos(theta) + wy * math.sin(theta)
	local y1 = -x2 * math.sin(theta) + wy * math.cos(theta)
	return bx, y1 * math.cos(phi) + z1 * math.sin(phi), -y1 * math.sin(phi) + z1 * math.cos(phi)
end

-- centro della torretta nel mondo; negli assi dell'aereo e' lo stesso posto di avionics/src/flir_camera.cpp
local function turret()
	local dx, dy, dz = body_to_world(5.16, -1.035, 0, attitude())
	local x, y, z = sensor_data.getSelfCoordinates()
	return x + dx, y + dy, z + dz, dy
end

-- punto del terreno (piano) colpito dalla linea di mira; nil se la mira non scende verso il suolo
local function ground_point()
	local psi, theta, phi = attitude()
	local a, e = math.rad(az), math.rad(el)
	local wx, wy, wz = body_to_world(math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a), psi, theta, phi)
	local x, y, z, dy = turret()
	local agl = sensor_data.getRadarAltitude() + dy
	if wy > -0.02 or agl < 1.0 then return nil end
	local t = agl / -wy
	return { x + wx * t, y - agl, z + wz * t }, t
end

-- angoli della torretta che puntano un punto del mondo
local function angles_to(pt)
	local psi, theta, phi = attitude()
	local x, y, z = turret()
	local dx, dy, dz = pt[1] - x, pt[2] - y, pt[3] - z
	local d = math.sqrt(dx * dx + dy * dy + dz * dz)
	if d < 1.0 then return nil end
	local bx, by, bz = world_to_body(dx / d, dy / d, dz / d, psi, theta, phi)
	return math.deg(math.atan2(bz, bx)), math.deg(math.asin(clamp(by, -1, 1))), d
end

local function break_lock() locked = false; point = nil end

local function changed(id, x)
	if id == "FLIR_MODE" then
		mode = math.floor(x * 5 + 0.5)
		break_lock()
	elseif id == "FLIR_CMD" then
		pilot_cmd = CMD[x]
		if pilot_cmd ~= 0 then break_lock() end
	elseif id == "FLIR_POS_AZ" then pos_az = (2 * x - 1) * AZ_MAX
	elseif id == "FLIR_POS_EL" then pos_el = EL_MAX - (EL_MAX - EL_MIN) * x
	elseif id == "LRD_TST" and x > 0.5 then lrd_test, lrd_go = not lrd_test, false        -- ogni pressione cambia, e spegne GO [8-15]
	end
end
local sw = make_switches(dev, "FLIR", changed)

local p_door_off = get_param_handle("OV10_DOOR_OFF")
local function door_off() return p_door_off:get() > 0.5 end
local function current() return bus("MON") and sw.v.INV3_CB < 0.5 and not broken("INV3") and not door_off() end
local function powered() return current() and (mode ~= MODE.OFF or pilot_cmd ~= 0) end
local function operating() return powered() and (pilot_cmd ~= 0 or mode >= MODE.MANTRK) end
-- Il video (STATUS, scale, reticolo) c'e' appena il MODE e' su un modo operativo, anche a NOT READY accesa [8-16, passi 4 e 9]; l'immagine vuole i rivelatori freddi
local function video() return operating() and not broken("FLIR") end
local function picture() return video() and warm_t >= T_COOLING end
-- a fine raffreddamento l'immagine affiora dal nero nell'ultimo decimo del tempo [STIMA]
local function contrast() return math.max(0, math.min(1, 10 * warm_t / T_COOLING - 9)) end
local function is_narrow()
	if pilot_cmd ~= 0 then return pilot_cmd == 1 end
	return sw.v.FLIR_FOV < 0.5
end
-- TRACKING SENSITIVITY 0, 4..12: piu' alto il numero, piu' lenta la torretta [8-10]; fattore da 1 a 0.35 [STIMA]
local function sensitivity()
	return 1 - 0.65 * math.max(0, sw.v.TRACK_SENS * 9 - 1) / 8
end

-- FOCUS: 300, 700, 2000, 5000 ft, infinito, solo in campo stretto [NATOPS 8-9]. Sfocatura dalla differenza degli inversi delle distanze [STIMA del fattore]
local FOCUS_M = { 91, 213, 610, 1524, 1e9 }
local function defocus()
	if not is_narrow() then return 0 end
	local _, t = ground_point()
	return math.min(1, 60 * math.abs(1 / FOCUS_M[math.floor(sw.v.FLIR_FOCUS * 4 + 0.5) + 1] - 1 / math.max(t or 1e9, 30)))
end

-- schermi video, BRIGHTNESS (o BRT) e CONTRAST (o CTRS) [8-10, 8-12]: il primo regola tutto lo schermo, il secondo il guadagno della sola immagine.
-- Rende luminosita' e immagine; a .7 il contrasto e' quello di partenza [escursioni STIMA]
local function knobs(brt, con)
	local dim = brt >= 0.7 and 0.2 + 0.8 * brt or math.max(0.02, 0.76 * (brt / 0.7) ^ 3)      -- giu' fino quasi a nero: di notte in DCS 0.2 abbagliava ancora
	return dim, dim * (0.3 + con)
end

local NIGHT_BRT = 0.35      -- di notte gli schermi nascono gia' abbassati: a corsa piena il terreno caldo abbaglia. Misurato in DCS fra .25 e .35 (s_livello_notte); ore STIMA

-- inviluppo del laser [NATOPS fig. 8-12]: sotto +12 gradi fino a 117.5 di azimut, sotto -18 oltre
local function laser_inhibited()
	if math.abs(az) <= 117.5 then return el > 12.0 end
	return el > -18.0
end

function post_initialize()
	sw.birth()                                          -- a caldo STBY: sensore in attesa
	local hour = (LockOn_Options.time or {}).hours or 12
	if hour <= 6 or hour >= 19 then for _i, id in ipairs { "VIDEO_BRT", "PLT_BRT" } do sw.key(id, NIGHT_BRT) end end
	for id, x in pairs(sw.v) do changed(id, x) end
	if not sw.cold then warm_t = T_COOLING end          -- gia' raffreddato
end

local function add(id, d) sw.key(id, sw.v[id] + d) end

function SetCommand(command, value)
	if sw.command(command, value) then return end
	if command == Keys.FlirModeNext then add("FLIR_MODE", 0.2)
	elseif command == Keys.FlirModePrev then add("FLIR_MODE", -0.2)
	elseif SLEW_KEY[command] then slew[SLEW_KEY[command][1]] = SLEW_KEY[command][2]
	elseif command == Keys.FlirSlewAxisH then slew.h = axis_value(command, value)
	elseif command == Keys.FlirSlewAxisV then slew.v = -axis_value(command, value)        -- leva avanti (-1) = mira in su, come la levetta sotto il pollice
	elseif command == Keys.FlirSlewStop then slew.u, slew.d, slew.l, slew.r = 0, 0, 0, 0
	elseif command == Keys.FlirTrigger then
		-- grilletto dell'impugnatura: aggancia, oppure sgancia se gia' agganciato [NATOPS 8-10]
		if locked then
			break_lock()
		elseif picture() and pilot_cmd == 0 and (mode == MODE.MANTRK or mode == MODE.CPTRTRK) then
			point = ground_point()
			locked = point ~= nil
		end
	elseif command == Keys.FlirCptrTrk then sw.key("FLIR_CMD", -1) sw.key("FLIR_MODE", MODE.CPTRTRK / 5)      -- col pilota al comando MODE non vale
	elseif command == Keys.FlirFov then sw.toggle("FLIR_FOV")
	elseif command == Keys.FlirPolarity then sw.toggle("FLIR_POL")
	elseif command == Keys.FlirCmd then sw.cycle("FLIR_CMD", { -1, 1, 0 })
	elseif command == Keys.FlirDepressUp then add("FLIR_DEPR", -1 / FWD_DEPRESSION_MAX)
	elseif command == Keys.FlirDepressDown then add("FLIR_DEPR", 1 / FWD_DEPRESSION_MAX)
	elseif command == Keys.LaserEnable then sw.toggle("LASER_ENABLE")
	elseif command == Keys.LaserArm then sw.toggle("LASER_ARM")
	elseif command == Keys.LaserFireOn then laser_fire = true
	elseif command == Keys.LaserFireOff then laser_fire = false
	end
end

-- comando di brandeggio, -1..1 per asse; quando torna a zero le manopole POS si rimettono in pari
local function steer()
	local function axis(x) return math.abs(x) > SLEW_GAP and (x - (x > 0 and SLEW_GAP or -SLEW_GAP)) / (1 - SLEW_GAP) or 0 end
	local sx, sy = clamp(slew.r - slew.l + axis(slew.h), -1, 1), clamp(slew.u - slew.d + axis(slew.v), -1, 1)
	if slewed and sx == 0 and sy == 0 then
		slewed = false
		sw.key("FLIR_POS_AZ", (pos_az / AZ_MAX + 1) / 2)
		sw.key("FLIR_POS_EL", (EL_MAX - pos_el) / (EL_MAX - EL_MIN))
	end
	return sx, sy
end

-- update() e' vicina al limite di 60 variabili esterne di Lua 5.1: prove e spie stanno a parte
-- prova BIT [8-8, 8-9]: parte solo a NOT READY e COOLING spente e finisce su SYS GO, che si spegne premendolo. Col pilota al comando i tasti dietro non valgono [8-7]
local function bit_test(on, dead)
	if not on then lrd_test, lrd_go = false, false end
	if not on or dead then
		bit_t, sys_go = nil, false
	elseif bit_t then
		bit_t = bit_t - dt
		if bit_t <= 0 then bit_t, sys_go = nil, true end
	elseif sw.v.FLIR_BIT > 0.5 and pilot_cmd == 0 and warm_t >= T_COOLING then
		bit_t, sys_go = T_BIT, false
	elseif sw.v.FLIR_SYSGO > 0.5 then
		sys_go = false
	end
end

-- spie: barra primaria per la prova luci, come le altre [8-15]; con le luci interne accese scendono a OV10_LT_DIM [1-35]
local function panel_lights(on, dead, obs)
	local test = bus("PRI") and (p_test:get() > 0.5 or p_test_obs:get() > 0.5)
	local bright = fm_alive() and p_dim:get() or 1
	local function lamp(n, x) lamps[n]:set((x or test) and bright or 0) end
	local fail = on and dead
	lamp("NOTRDY", fail or on and warm_t < T_NOT_READY); lamp("COOL", on and warm_t < T_COOLING)
	lamp("RCVR", fail); lamp("LRDF", fail); lamp("DES", fail)
	for _, n in ipairs({ "OTEMP", "SERVO", "PSFAIL", "LOWP", "CODEF", "RNGF" }) do lamp(n, false) end
	lamp("BIT", bit_t); lamp("SYSGO", sys_go)
	lamp("TST", on); lamp("TON", on and lrd_test); lamp("TOFF", on and not lrd_test); lamp("TGO", lrd_go)
	test = false                                 -- le STATUS non sono nell'elenco della prova luci [8-15]
	lamp("STAT", obs); lamp("STAT_P", video())
end

-- scritte d'aiuto degli schermi: TAG = 0 niente, 1..5 il MODE, 6 comando al pilota, 7 acceso ma col portellone smontato; WAIT = minuti e secondi alla fine di COOLING, l'ultimo secondo compreso
local function notes(on)
	local tag = not on and 0 or pilot_cmd ~= 0 and 6 or mode
	if door_off() and bus("MON") and (pilot_cmd ~= 0 or mode ~= MODE.OFF) then tag = 7 end
	P.TAG:set(tag); P.TAG_OBS:set(sw.v.VIDEO_PWR > 0.5 and tag or 0)
	local left = math.ceil(T_COOLING - warm_t - 1e-6)
	P.WAIT_M:set(math.floor(left / 60)); P.WAIT_S:set(left % 60)
end

function update()
	sw.tick(dt)
	local on, dead = powered(), broken("FLIR")
	if on then
		warm_t = math.min(warm_t + dt, T_COOLING)
	else
		warm_t = math.max(warm_t - dt * T_COOLING / T_WARM_UP, 0)
	end
	if (dead or not on) and (locked or point) then break_lock() end
	bit_test(on, dead)
	local sx, sy = steer()
	local rate = (is_narrow() and RATE_SLEW_NAR or RATE_SLEW_WIDE) * sensitivity()
	local fwd_depression = sw.v.FLIR_DEPR * FWD_DEPRESSION_MAX

	if not on or dead then
		-- senza alimentazione, o coi servocomandi rotti, la torretta resta dov'e'
	elseif pilot_cmd ~= 0 then
		-- comando del pilota: zero gradi in azimut ed elevazione [NATOPS 8-7]
		az, el = toward(az, 0, RATE_REPOSITION), toward(el, 0, RATE_REPOSITION)
	elseif mode == MODE.STBY then
		az, el = toward(az, -AZ_MAX, RATE_REPOSITION), toward(el, EL_MAX, RATE_REPOSITION)
	elseif mode == MODE.FWD then
		az, el = toward(az, 0, RATE_REPOSITION), toward(el, -fwd_depression, RATE_REPOSITION)
	elseif mode == MODE.POS then
		if sx ~= 0 or sy ~= 0 then
			pos_az = clamp(pos_az + sx * RATE_SLEW_WIDE * dt, -AZ_MAX, AZ_MAX)
			pos_el = clamp(pos_el + sy * RATE_SLEW_WIDE * dt, EL_MIN, EL_MAX)
			slewed = true
		end
		az, el = toward(az, pos_az, RATE_REPOSITION), toward(el, pos_el, RATE_REPOSITION)
	else
		-- MANTRK: la mira segue l'aereo. CPTRTRK: compensata per le manovre, cioe' tiene il punto del terreno.
		local hold = locked or mode == MODE.CPTRTRK and not broken("GYRO")
		if not hold then point = nil end
		if hold and point then
			local a, e = angles_to(point)
			if a then az, el = a, e end
		end
		if not locked and (sx ~= 0 or sy ~= 0) then
			az, el = az + sx * rate * dt, el + sy * rate * dt
			point = nil
		end
		if az > AZ_MAX or az < -AZ_MAX or el > EL_MAX or el < EL_MIN then
			break_lock()                -- fuori dai limiti della torretta l'aggancio si perde
		end
		az, el = clamp(az, -AZ_MAX, AZ_MAX), clamp(el, EL_MIN, EL_MAX)
		if hold and not point then point = ground_point() end
	end

	-- laser [NATOPS 8-13, 8-17..8-19]
	local too_high = sensor_data.getBarometricAltitude() / 0.3048 > ALT_LIMIT_FT
	-- carrello su e bloccato [8-13]
	local gear_up = p_gear:get() < 0.5
	if fm_alive() then gear_up = p_gear_pos:get() < 0.001 end
	local laser_arm, laser_enable = sw.v.LASER_ARM > 0.5, sw.v.LASER_ENABLE > 0.5
	local inhibit = laser_inhibited()
	local lasing = laser_fire and laser_arm and laser_enable and picture() and gear_up and not inhibit and not too_high
	lrd_t = lasing and lrd_test and lrd_t + dt or 0
	if lrd_t >= LRD_TEST_S then lrd_go = true end
	if lrd_test then
		range = lasing and LRD_TEST_RANGE or 0.0
	elseif lasing then
		local _, t = ground_point()
		range = (t and t <= LASER_MAX_RANGE) and t or 0.0
	end

	P.AZ:set(az); P.EL:set(el)
	P.AZ_N:set(az / AZ_MAX); P.EL_N:set(el / 90.0)
	P.VIDEO:set(video() and 1 or 0)
	local gate = 0
	if video() and pilot_cmd == 0 and (mode == MODE.MANTRK or mode == MODE.CPTRTRK) then gate = locked and 2 or 1 end
	P.GATE:set(gate)
	P.RANGE:set(range)
	P.FIRE:set(laser_fire and 1 or 0)            -- pulsante premuto (argomento 147), anche se il laser e' inibito
	P.LASING:set(lasing and 1 or 0)
	P.INHIB:set((on and laser_arm and inhibit) and 1 or 0)
	P.NOTREADY:set((on and (dead or warm_t < T_NOT_READY)) and 1 or 0)
	P.COOLING:set((on and warm_t < T_COOLING) and 1 or 0)
	P.PLT:set((on and pilot_cmd ~= 0) and 1 or 0)
	P.MODE:set(on and mode or 0)
	P.NAR:set(is_narrow() and 1 or 0)
	P.FOV:set(is_narrow() and FOV_NAR or FOV_WIDE)
	-- GAIN: contrasto della ripresa di DCS, c = .5 + (ir - .5) * 16^valore, misurato il 29/12/2026 (scenario s_manopole). A .25, meta' corsa, i mezzi staccano meglio;
	-- escursione STIMA. LEVEL: DCS non ha un livello (provate tutte e 18 le voci), quindi e' la luminosita' della sola immagine, STIMA dichiarata
	P.IR_GAIN:set(-0.15 + 0.8 * sw.v.FLIR_GAIN)
	-- meta' corsa = 0.82: a 1.0 di notte lo schermo abbaglia e i mezzi spariscono (s_livello_notte, 29/12/2026)
	local level = 0.3 + 0.78 * sw.v.FLIR_LEVEL + 0.52 * sw.v.FLIR_LEVEL ^ 2
	P.IR_BLUR:set(video() and defocus() or 0)
	-- punto del terreno tenuto: la DLL lo punta a ogni fotogramma, noi solo 50 volte al secondo
	P.PT:set(point and 1 or 0)
	if point then P.PX:set(point[1]); P.PY:set(point[2]); P.PZ:set(point[3]) end
	P.ARM:set((on and laser_arm) and 1 or 0)
	P.ENABLE:set(laser_enable and 1 or 0)
	P.WHOT:set(sw.v.FLIR_POL)

	-- schermi: quello dell'osservatore ha interruttore e luminosita' propri [8-10]
	local obs = video() and sw.v.VIDEO_PWR > 0.5
	local dim, image = knobs(sw.v.VIDEO_BRT, sw.v.VIDEO_CON)
	local dim_p, image_p = knobs(sw.v.PLT_BRT, sw.v.PLT_CTRS)
	P.VIDEO_OBS:set(obs and 1 or 0)
	P.GRAY:set(sw.v.FLIR_GRAY)
	P.BRT_OBS:set(math.min(1, image * level) * contrast())
	P.BRT:set(math.min(1, image_p * level) * contrast())
	local rtcl = 0.2 + 0.8 * sw.v.FLIR_RTCL
	P.RTCL:set(rtcl * dim_p)
	P.RTCL_OBS:set(rtcl * dim)
	P.SYM:set(math.sqrt(dim_p)); P.SYM_OBS:set(math.sqrt(dim))      -- scale e riquadro: si leggono anche sull'immagine chiara
	P.RANGE_BRT:set(0.2 + 0.8 * sw.v.RANGE_DISP)

	panel_lights(on, dead, obs)
	notes(on and not dead)

	-- codice del designatore e contatore MILS
	local code = 0
	for i = 1, 4 do code = code * 10 + math.floor(sw.v["CODE_" .. i] * 10 + 0.5) end
	p_code:set(code)
	local mils = math.floor(math.rad(fwd_depression) * 1000 + 0.5)
	p_mils[1]:set(math.floor(mils / 100) / 10)
	p_mils[2]:set(math.floor(mils / 10) % 10 / 10)
	p_mils[3]:set(mils % 10 / 10)
end

need_to_be_closed = false
