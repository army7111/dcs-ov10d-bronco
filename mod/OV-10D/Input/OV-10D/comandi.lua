-- Tutti i comandi dell'OV-10D, una volta sola: li caricano keyboard/default.lua (con le combinazioni) e joystick/default.lua (senza).
-- Numeri: Cockpit/Scripts/command_defs.lua e reference/dcs/07_contratto.md, cap. 4. Controllo dei conflitti: tools/check_input.py.
-- Forma presa dai moduli ufficiali: external_profile su un file comune (SA342, C-101).
dofile(folder .. "../../../Cockpit/Scripts/command_defs.lua")

local SYS, ENG, FLT = _('Systems'), _('Engines'), _('Flight Control')
local WPN, CMS, LTS, FLR = _('Weapons'), _('Countermeasures AN/ALE-39'), _('Lights'), _('Sensor AN/AAS-37')

local function k(key, ...)
	local mods = { ... }
	if #mods == 0 then return { { key = key } } end
	return { { key = key, reformers = mods } }
end
local function k2(a, b) return { a[1], b[1] } end      -- due combinazioni per lo stesso comando

local keys = {
	-- posti: forma e tasti dei biposto ufficiali (C-101, AH-64D)
	{combos = k('1'), down = iCommandViewCockpitChangeSeat, value_down = 1, name = _('Occupy Pilot Seat'), category = _('View Cockpit')},
	{combos = k('2'), down = iCommandViewCockpitChangeSeat, value_down = 2, name = _('Occupy Observer Seat'), category = _('View Cockpit')},
	{combos = k('H', 'RShift'), down = iCommandViewNightVisionGogglesOn, name = _('Night Vision Goggles'), category = _('Night Vision Goggles')},
	{combos = {{key = 'H', reformers = {'RShift', 'RCtrl'}}}, pressed = iCommandPlane_Helmet_Brightess_Up, name = _('Night Vision Goggles Gain Up'), category = _('Night Vision Goggles')},
	{combos = {{key = 'H', reformers = {'RShift', 'RAlt'}}}, pressed = iCommandPlane_Helmet_Brightess_Down, name = _('Night Vision Goggles Gain Down'), category = _('Night Vision Goggles')},
	{combos = k('Back', 'RShift'), down = Keys.SeatDefault, name = _('Seat - return to DEFAULT position'), category = _('View Cockpit')},
	{combos = k('Back'), down = Keys.StickHide, name = _('Control Stick - HIDE/SHOW'), category = _('View Cockpit')},		-- nome e tasto dei moduli ED (F-16C, F-5E)
	{combos = k('M', 'LCtrl'), down = iCommandToggleMirrors, name = _('Toggle Mirrors'), category = _('View Cockpit')},		-- nei moduli ED e' M, qui gia' presa

	-- impianti
	{combos = k('G'), down = iCommandPlaneGear, name = _('LANDING GEAR handle - UP/DOWN'), category = SYS},
	{down = iCommandPlaneGearUp, name = _('LANDING GEAR handle - UP'), category = SYS},
	{down = iCommandPlaneGearDown, name = _('LANDING GEAR handle - DOWN'), category = SYS},
	{combos = k('F'), down = iCommandPlaneFlapsOn, name = _('Flaps Down one step (0 / 20 / 40)'), category = SYS},
	-- le posizioni della leva (UP, T/O, DOWN) sono fra le levette dei pannelli: una voce sola per azione
	{combos = k('F', 'LShift'), down = iCommandPlaneFlapsOff, name = _('Flaps Up one step'), category = SYS},
	{down = iCommandPlaneFlaps, name = _('Flaps cycle'), category = SYS},
	{combos = k('W'), down = iCommandPlaneWheelBrakeOn, up = iCommandPlaneWheelBrakeOff, name = _('Wheel Brakes'), category = SYS},
	-- NATOPS 1-33: si preme sui pedali, si tira la maniglia, si lasciano i pedali
	{combos = k('B', 'RCtrl'), down = Keys.ParkingBrake, name = _('PARKING BRAKE handle - PULLED/IN (hold the brakes first)'), category = SYS},
	{combos = k('S'), down = Keys.SteerOn, up = Keys.SteerOff, name = _('Nose Wheel STEER button (hold)'), category = SYS},
	{combos = k('S', 'LShift'), down = Keys.SteerMode, name = _('Nose Wheel Steering: with pedals (up to 25 kt) / only with STEER button'), category = SYS},
	{combos = k('C', 'RAlt'), down = Keys.CargoDoor, name = _('Cargo Door Open/Close (on ground, stopped)'), category = SYS},
	{combos = k('C', 'RAlt', 'RShift'), down = Keys.CargoDoorOff, name = _('Cargo Door Remove/Refit (on ground, stopped)'), category = SYS},
	{combos = k('J', 'RAlt', 'RCtrl'), down = Keys.JumpReady, name = _('Paradrop READY light - ON/OFF (amber)'), category = SYS},
	{combos = k('J', 'RAlt', 'RShift'), down = Keys.JumpSignal, name = _('Paradrop JUMP light - ON/OFF (green: the men exit)'), category = SYS},
	{combos = k('C', 'LCtrl'), down = Keys.Canopy, name = _('Canopy Side Doors Open/Close (on ground)'), category = SYS},
	{combos = defaultDeviceAssignmentFor("plane_eject"), down = iCommandPlaneEject, name = _('Eject (3 times)'), category = SYS},
	{combos = k('1', 'LAlt'), down = Keys.XferL, name = _('EXT FUEL TRANS switch LEFT - ON/OFF'), category = SYS},
	{combos = k('2', 'LAlt'), down = Keys.XferC, name = _('EXT FUEL TRANS switch CENTER - ON/OFF'), category = SYS},
	{combos = k('3', 'LAlt'), down = Keys.XferR, name = _('EXT FUEL TRANS switch RIGHT - ON/OFF'), category = SYS},

	-- motori
	{combos = k('Num+'), pressed = Keys.ThrottleUp, name = _('Throttles Up'), category = ENG},
	{combos = k('Num-'), pressed = Keys.ThrottleDown, name = _('Throttles Down'), category = ENG},
	{combos = k('R', 'LAlt'), down = Keys.ReverseOn, up = Keys.ReverseOff, name = _('Propeller Reverse (hold, on ground)'), category = ENG},
	{combos = k('R', 'LAlt', 'LShift'), down = Keys.ReverseToggle, name = _('Propeller Reverse (press to engage, press again to release, on ground)'), category = ENG},
	{down = Keys.ReverseOnL, up = Keys.ReverseOffL, name = _('Propeller Reverse LEFT only (hold, on ground)'), category = ENG},
	{down = Keys.ReverseOnR, up = Keys.ReverseOffR, name = _('Propeller Reverse RIGHT only (hold, on ground)'), category = ENG},
	{combos = k('P', 'LAlt'), down = Keys.CondToggle, name = _('Condition levers T.O./LAND <> NORMAL FLIGHT'), category = ENG},
	{down = Keys.CondTOL, name = _('Condition levers T.O./LAND (96-101% rpm)'), category = ENG},
	{down = Keys.CondNormal, name = _('Condition levers NORMAL FLIGHT (79-101% rpm, 65% at ground idle)'), category = ENG},
	-- LWin+Home e LWin+End: avviamento e arresto automatici dei moduli ED (AH-64D)
	{combos = k2(k('Home', 'RShift'), k('Home', 'LWin')), down = iCommandEnginesStart, name = _('Start both engines'), category = ENG},
	{combos = k2(k('End', 'RShift'), k('End', 'LWin')), down = iCommandEnginesStop, name = _('Stop both engines'), category = ENG},
	{combos = k('Home', 'RAlt'), down = iCommandLeftEngineStart, name = _('Start left engine'), category = ENG},
	{combos = k('Home', 'RCtrl'), down = iCommandRightEngineStart, name = _('Start right engine'), category = ENG},
	{combos = k('End', 'RAlt'), down = iCommandLeftEngineStop, name = _('Stop left engine (feathers in flight)'), category = ENG},
	{combos = k('End', 'RCtrl'), down = iCommandRightEngineStop, name = _('Stop right engine (feathers in flight)'), category = ENG},

	-- comandi di volo: nomi e tasti di fabbrica di DCS (Config/Input/Aircrafts/base_keyboard_binding.lua). Li esegue la DLL, comandi 193-204
	{combos = defaultDeviceAssignmentFor("pitch_up"), down = iCommandPlaneUpStart, up = iCommandPlaneUpStop, name = _('Aircraft Pitch Down'), category = FLT},
	{combos = defaultDeviceAssignmentFor("pitch_down"), down = iCommandPlaneDownStart, up = iCommandPlaneDownStop, name = _('Aircraft Pitch Up'), category = FLT},
	{combos = defaultDeviceAssignmentFor("roll_left"), down = iCommandPlaneLeftStart, up = iCommandPlaneLeftStop, name = _('Aircraft Bank Left'), category = FLT},
	{combos = defaultDeviceAssignmentFor("roll_right"), down = iCommandPlaneRightStart, up = iCommandPlaneRightStop, name = _('Aircraft Bank Right'), category = FLT},
	{combos = defaultDeviceAssignmentFor("rudder_left"), down = iCommandPlaneLeftRudderStart, up = iCommandPlaneLeftRudderStop, name = _('Aircraft Rudder Left'), category = FLT},
	{combos = defaultDeviceAssignmentFor("rudder_right"), down = iCommandPlaneRightRudderStart, up = iCommandPlaneRightRudderStop, name = _('Aircraft Rudder Right'), category = FLT},

	-- compensatori e smorzatore
	{combos = k('.', 'RCtrl'), pressed = iCommandPlaneTrimUp, up = iCommandPlaneTrimStop, name = _('Trim Nose Up'), category = FLT},
	{combos = k(';', 'RCtrl'), pressed = iCommandPlaneTrimDown, up = iCommandPlaneTrimStop, name = _('Trim Nose Down'), category = FLT},
	{combos = k(',', 'RCtrl'), pressed = iCommandPlaneTrimLeft, up = iCommandPlaneTrimStop, name = _('Trim Left Wing Down'), category = FLT},
	{combos = k('/', 'RCtrl'), pressed = iCommandPlaneTrimRight, up = iCommandPlaneTrimStop, name = _('Trim Right Wing Down'), category = FLT},
	{combos = k('Z', 'RCtrl'), pressed = iCommandPlaneTrimLeftRudder, up = iCommandPlaneTrimStop, name = _('Trim Rudder Left'), category = FLT},
	{combos = k('X', 'RCtrl'), pressed = iCommandPlaneTrimRightRudder, up = iCommandPlaneTrimStop, name = _('Trim Rudder Right'), category = FLT},
	{combos = k('T', 'LCtrl'), down = Keys.TrimReset, name = _('Trim Reset'), category = FLT},
	{combos = k('Y'), down = Keys.YawDamper, name = _('YAW DAMPER switch - ON/OFF'), category = FLT},

	-- armamento
	{combos = k('M'), down = Keys.MasterArm, name = _('MSTR ARM switch - ON/OFF'), category = WPN},
	{combos = k('M', 'LAlt'), down = Keys.GunsReady, name = _('GUNS switches, both - READY/SAFE'), category = WPN},
	{combos = k('Space'), down = Keys.TriggerOn, up = Keys.TriggerOff, name = _('Trigger (sponson guns)'), category = WPN},
	{combos = k('Space', 'RAlt'), down = Keys.PickleOn, up = Keys.PickleOff, name = _('Stores Release Button (rockets on FIRE, bombs on DROP stations)'), category = WPN},
	{combos = k('N'), down = Keys.StationNext, name = _('Station selector: next station'), category = WPN},
	{combos = k('N', 'LShift'), down = Keys.StationMode, name = _('Station selector: SAFE / DROP / FIRE'), category = WPN},
	{down = Keys.RocketMode, name = _('Rocket launchers RIPPLE / SINGLE (on the ground only)'), category = WPN},
	{combos = k('B'), down = Keys.BombArm, name = _('BOMB ARM switch - SAFE/NOSE & TAIL/TAIL'), category = WPN},
	{combos = k('J', 'LCtrl', 'LShift'), down = Keys.JettisonStores, name = _('STORES EMER REL button (all stores, airborne only)'), category = WPN},
	{combos = k('J', 'LCtrl', 'LAlt'), down = Keys.EmerJettHandle, name = _('EMER ST JETT handle - PULLED/IN (sponson stores)'), category = WPN},
	{combos = k('I', 'RAlt'), down = Keys.SightBrightUp, name = _('Gunsight reticle brighter'), category = WPN},
	{combos = k('I', 'RCtrl'), down = Keys.SightBrightDown, name = _('Gunsight reticle dimmer'), category = WPN},
	{combos = k('O', 'RAlt'), down = Keys.SightDepressUp, name = _('Gunsight depression +5 mil'), category = WPN},
	{combos = k('O', 'RCtrl'), down = Keys.SightDepressDown, name = _('Gunsight depression -5 mil'), category = WPN},

	-- contromisure
	{combos = k('Insert', 'LShift'), down = Keys.CmPower, name = _('ALE-39 power switch - ON/OFF'), category = CMS},
	{combos = k('Insert'), down = Keys.DispenseChaff, name = _('INITIATE switch - CHF (chaff)'), category = CMS},
	{combos = k('Delete'), down = Keys.DispenseFlare, name = _('INITIATE switch - FLARE'), category = CMS},
	{combos = k('Delete', 'LShift'), down = Keys.FlareSalvo, name = _('ALE-39 power switch - FLARE SALVO/ON (airborne only)'), category = CMS},

	-- luci
	{combos = k('L'), down = Keys.ExtLtsMaster, name = _('EXT LTS MASTER switch - OFF/EXT LTS/EXT LTS & LDG LTS'), category = LTS},
	{combos = k('L', 'LShift'), down = Keys.WingTailLts, name = _('WING & TAIL lights switch - OFF/DIM/BRT'), category = LTS},
	{combos = k('L', 'LCtrl'), down = Keys.AntiColl, name = _('ANTI COLLISION switch - ON/OFF'), category = LTS},
	{combos = k('L', 'LCtrl', 'LShift'), down = Keys.FormLts, name = _('FORM lights switch - OFF/DIM/BRT'), category = LTS},
	{combos = k('L', 'LCtrl', 'LAlt'), down = Keys.IntLtsCycle, name = _('Interior lights brightness cycle'), category = LTS},
	{combos = k('L', 'LAlt', 'LShift'), down = Keys.LightsTestOn, up = Keys.LightsTestOff, name = _('TEST switch - WARN LTS (hold)'), category = LTS},

	-- sensore
	{combos = k('F', 'RCtrl'), down = Keys.FlirModeNext, name = _('FLIR MODE selector - next (OFF-STBY-MANTRK-CPTRTRK-POS-FWD)'), category = FLR},
	{combos = k('F', 'RCtrl', 'RShift'), down = Keys.FlirModePrev, name = _('FLIR MODE selector - previous'), category = FLR},
	{combos = k('C', 'RCtrl'), down = Keys.FlirCptrTrk, name = _('FLIR direct to CPTR TRK (FLR CMD to OPERATOR)'), category = FLR},
	{combos = k(';'), down = Keys.FlirSlewUp, up = Keys.FlirSlewUpOff, name = _('Target tracking sight: slew up'), category = FLR},
	{combos = k('.'), down = Keys.FlirSlewDown, up = Keys.FlirSlewDownOff, name = _('Target tracking sight: slew down'), category = FLR},
	{combos = k(','), down = Keys.FlirSlewLeft, up = Keys.FlirSlewLeftOff, name = _('Target tracking sight: slew left'), category = FLR},
	{combos = k('/'), down = Keys.FlirSlewRight, up = Keys.FlirSlewRightOff, name = _('Target tracking sight: slew right'), category = FLR},
	{down = Keys.FlirSlewStop, name = _('Target tracking sight: stop slewing'), category = FLR},
	{combos = k('Enter'), down = Keys.FlirTrigger, name = _('Target tracking sight: trigger (lock / break lock)'), category = FLR},
	{combos = k('V', 'RCtrl'), down = Keys.FlirFov, name = _('FLIR FOV switch - WIDE/NAR'), category = FLR},
	{combos = k('V', 'RCtrl', 'RShift'), down = Keys.FlirPolarity, name = _('FLIR POL switch - WHT HOT/BLK HOT'), category = FLR},
	{combos = k('P', 'RCtrl'), down = Keys.FlirCmd, name = _('FLR CMD switch - OPERATOR/NARROW/WIDE'), category = FLR},
	{combos = k(';', 'RAlt'), pressed = Keys.FlirDepressUp, name = _('FLIR gimbal angle depression: decrease (FWD mode)'), category = FLR},
	{combos = k('.', 'RAlt'), pressed = Keys.FlirDepressDown, name = _('FLIR gimbal angle depression: increase (FWD mode)'), category = FLR},
	{combos = k('L', 'RCtrl'), down = Keys.LaserEnable, name = _('LASER ENABLE switch - ON/OFF'), category = FLR},
	{combos = k('L', 'RCtrl', 'RShift'), down = Keys.LaserArm, name = _('LASER switch - ARM/OFF'), category = FLR},
	{combos = k('L', 'RAlt'), down = Keys.LaserFireOn, up = Keys.LaserFireOff, name = _('LASER fire button (hold)'), category = FLR},
}

-- ------------------------------------------------------------ levette dei pannelli, per scatole di comandi e HOTAS
-- Contratto, par. 3.2: comando = 3000 + argomento, dispositivo per numero fisso di devices.lua. Nessuna combinazione di fabbrica.
-- Una voce per azione: RUDDER TRIM, WARN LTS, STORES EMER REL e INITIATE CHF/FLARE sono gia' nell'elenco sopra, coi loro tasti.
-- Una manopola ha cinque posizioni fisse. Mancano apposta le voci "(no function)" e quelle solo estetiche.
local SYSD, WPND, FLIRD, NAVD, CMD = 3, 1, 2, 4, 5
local function sw(dev, arg, cat, name, pos)
	for _i, p in ipairs(pos) do
		keys[#keys + 1] = { down = 3000 + arg, cockpit_device_id = dev, value_down = p[2], name = name .. ' - ' .. p[1], category = cat }
	end
end
-- forma per una levetta vera a due posizioni (premuto = a, rilasciato = b): solo nel profilo del joystick e in una categoria sua,
-- nomi e categoria dei moduli ED ("(special)", "Special For Joystick"). Fra le altre voci sembrerebbe un doppione.
local special = {}
local function lever(dev, arg, name, a, b, va, vb)
	special[#special + 1] = { down = 3000 + arg, up = 3000 + arg, cockpit_device_id = dev, value_down = va or 1, value_up = vb or 0,
		name = name .. ' (special) - ' .. a .. '/' .. b, category = _('Special For Joystick') }
end
-- interruttore a due posizioni che resta
local function two(dev, arg, cat, name, a, b)
	sw(dev, arg, cat, name, { { a, 1 }, { b, 0 } })
	lever(dev, arg, name, a, b)
end
-- molla: vale finche' e' premuto. Una levetta a molla ha due comandi, come le due meta' del suo elemento nel cruscotto (clickable_defs.lua): il lato a molla di S+, S- e S3
-- risponde solo a 3400 + argomento. Col 3000 DCS taglia il valore a 0 e la levetta non si muove (segnalazione del 29/12/2026: SEAT ADJUST - DOWN).
-- Argomento -> verso del lato col secondo comando; e' SPRING_SIDE di controls.lua, tools/check_input.py controlla che dicano lo stesso.
local SPRING_ARG = {
	[202] = 1, [203] = 1, [218] = 1, [569] = 1, [570] = 1, [571] = 1, [572] = 1, [573] = 1, [574] = 1,
	[206] = -1, [207] = -1, [211] = -1, [215] = -1, [216] = -1, [217] = -1, [219] = -1, [220] = -1, [232] = -1, [343] = -1, [365] = -1,
}
local function hold(dev, arg, cat, name, pos)
	for _i, p in ipairs(pos) do
		local command = (SPRING_ARG[arg] == p[2] and 3400 or 3000) + arg
		keys[#keys + 1] = { down = command, up = command, cockpit_device_id = dev, value_down = p[2], value_up = 0,
			name = name .. ' - ' .. p[1] .. ' (hold)', category = cat }
	end
end

-- selettore a scatti: n posizioni di passo dato, scritta fatta da label(i) con i da 0
local function rot(dev, arg, cat, name, n, step, label)
	local pos = {}
	for i = 0, n - 1 do pos[#pos + 1] = { label(i), i * step } end
	sw(dev, arg, cat, name, pos)
end
local function digit(i) return tostring(i) end
local function knob(dev, arg, cat, name) rot(dev, arg, cat, name, 5, .25, function(i) return (i * 25) .. ' %' end) end

local P1 = _('Panel: electrical and engine start')
two (SYSD, 208, P1, 'AIR START guard LEFT', 'OPEN', 'CLOSED')
two (SYSD, 209, P1, 'AIR START guard RIGHT', 'OPEN', 'CLOSED')
sw  (SYSD, 200, P1, 'AIR START switch LEFT', { { 'ON', 1 }, { 'AUTO', 0 }, { 'CRANK', -1 } })
sw  (SYSD, 201, P1, 'AIR START switch RIGHT', { { 'ON', 1 }, { 'AUTO', 0 }, { 'CRANK', -1 } })
hold(SYSD, 202, P1, 'START switch LEFT', { { 'START', 1 } })
sw  (SYSD, 202, P1, 'START switch LEFT', { { 'RUN', 0 }, { 'ABORT', -1 } })
hold(SYSD, 203, P1, 'START switch RIGHT', { { 'START', 1 } })
sw  (SYSD, 203, P1, 'START switch RIGHT', { { 'RUN', 0 }, { 'ABORT', -1 } })
sw  (SYSD, 204, P1, 'INST PWR switch', { { 'INV NO.1', 1 }, { 'OFF', 0 }, { 'INV NO.2', -1 } })
sw  (SYSD, 205, P1, 'BATTERY switch', { { 'EMERG', 1 }, { 'ON', 0 }, { 'OFF', -1 } })
hold(SYSD, 206, P1, 'GENERATOR switch LEFT', { { 'RESET', 1 }, { 'TRIP', -1 } })
hold(SYSD, 207, P1, 'GENERATOR switch RIGHT', { { 'RESET', 1 }, { 'TRIP', -1 } })
two (SYSD, 248, P1, 'AM SEL switch', 'NO.1 GEN', 'NO.2 GEN')

local P2 = _('Panel: levers, flaps and trim')
lever(SYSD, 130, 'LANDING GEAR handle', 'DOWN', 'UP')     -- UP, DOWN e UP/DOWN sono in Systems
sw  (SYSD, 136, P2, 'CONDITION lever LEFT', { { 'T.O./LAND', 1 }, { 'NORMAL FLIGHT', .667 }, { 'FUEL SHUT-OFF', .333 }, { 'FEATHER', 0 } })
sw  (SYSD, 137, P2, 'CONDITION lever RIGHT', { { 'T.O./LAND', 1 }, { 'NORMAL FLIGHT', .667 }, { 'FUEL SHUT-OFF', .333 }, { 'FEATHER', 0 } })
sw  (SYSD, 222, P2, 'FLAP lever', { { 'UP', 0 }, { 'HOLD', .333 }, { 'T/O', .667 }, { 'DOWN', 1 } })
two (SYSD, 210, P2, 'PARKING BRAKE handle', 'PULLED', 'IN')
sw  (SYSD, 590, P2, 'Control stick FRONT', { { 'HIDDEN', 1 }, { 'SHOWN', 0 } })
sw  (SYSD, 591, P2, 'Control stick REAR', { { 'HIDDEN', 1 }, { 'SHOWN', 0 } })
hold(SYSD, 211, P2, 'SEAT ADJUST switch', { { 'UP', 1 }, { 'DOWN', -1 } })
two (SYSD, 221, P2, 'TRIM selector', 'NORM', 'ALT')
hold(SYSD, 216, P2, 'ALT ELEV TRIM switch', { { 'NOSE DOWN', 1 }, { 'NOSE UP', -1 } })
hold(SYSD, 217, P2, 'ALT AIL TRIM switch', { { 'LEFT WING DOWN', -1 }, { 'RIGHT WING DOWN', 1 } })
hold(SYSD, 220, P2, 'ALT RUDDER TRIM switch', { { 'NOSE LEFT', -1 }, { 'NOSE RIGHT', 1 } })
hold(SYSD, 218, P2, 'ALT FLAPS switch', { { 'UP', 1 } })
sw  (SYSD, 218, P2, 'ALT FLAPS switch', { { 'HOLD', 0 }, { 'DOWN', -1 } })
sw  (SYSD, 219, P2, 'YAW DAMPER switch', { { 'ON', 1 }, { 'OFF', 0 } })
hold(SYSD, 219, P2, 'YAW DAMPER switch', { { 'TEST', -1 } })

for _i, s in ipairs({ { 347, 'FRONT LEFT' }, { 348, 'FRONT RIGHT' }, { 349, 'REAR LEFT' }, { 350, 'REAR RIGHT' } }) do
	two(SYSD, s[1], P2, 'Canopy door handle ' .. s[2], 'OPEN', 'CLOSED')
end

local P3 = _('Panel: fuel')
two (SYSD, 223, P3, 'EXT FUEL TRANS switch LEFT', 'ON', 'OFF')
two (SYSD, 224, P3, 'EXT FUEL TRANS switch CENTER', 'ON', 'OFF')
two (SYSD, 225, P3, 'EXT FUEL TRANS switch RIGHT', 'ON', 'OFF')
two (SYSD, 226, P3, 'EMERG FUEL shutoff switch LEFT', 'SHUT OFF', 'NORMAL')
two (SYSD, 227, P3, 'EMERG FUEL shutoff switch RIGHT', 'SHUT OFF', 'NORMAL')
sw  (SYSD, 228, P3, 'FUEL GAGE selector', { { 'FEED', 0 }, { 'INT', .5 }, { 'CTR EXT', 1 } })
hold(SYSD, 229, P3, 'FUEL GAGE TEST button', { { 'PRESS', 1 } })

local P4 = _('Panel: instruments and tests')
two (SYSD, 230, P4, 'TACAN PWR switch', 'NORM', 'ALT')
hold(SYSD, 231, P4, 'GYRO FAST ERECT button', { { 'PRESS', 1 } })
hold(SYSD, 232, P4, 'TEST switch', { { 'FIRE DET', -1 } })
hold(NAVD, 343, P4, 'COMPASS PUSH TO SET knob', { { 'TO +', 1 }, { 'TO DOT', -1 } })
two (NAVD, 289, P4, 'COMPASS switch', 'SLAVED', 'FREE')
hold(SYSD, 300, P4, 'ACCELEROMETER reset button', { { 'PRESS', 1 } })
two (SYSD, 249, P4, 'BLEED AIR switch LEFT', 'NORM', 'EMERG OFF')
two (SYSD, 250, P4, 'BLEED AIR switch RIGHT', 'NORM', 'EMERG OFF')
two (SYSD, 251, P4, 'PITOT HEAT switch', 'ON', 'OFF')
sw  (NAVD, 298, P4, 'ALTIMETER setting', { { 'UP .01 inHg', .05 }, { 'DOWN .01 inHg', -.05 } })   -- incrementi: contratto, voce BARO
knob(SYSD, 344, P4, 'RADAR ALTIMETER knob')
hold(SYSD, 425, P4, 'RADAR ALTIMETER knob', { { 'PUSH TO TEST', 1 } })
sw  (SYSD, 265, P4, 'WIPER switch', { { 'ON', 1 }, { 'OFF', 0 }, { 'PARK', -1 } })
two (SYSD, 266, P4, 'WIPER speed switch', 'FAST', 'SLOW')
sw  (SYSD, 262, P4, 'COCKPIT TEMP control', { { 'IN', 0 }, { 'HALF', .5 }, { 'OUT', 1 } })
hold(SYSD, 374, P4, 'HYD PUMP light', { { 'PRESS TO TEST', 1 } })
hold(SYSD, 375, P4, 'HYD PRESS light', { { 'PRESS TO TEST', 1 } })
hold(SYSD, 376, P4, 'RUD TRIM NEUTRAL light', { { 'PRESS TO TEST', 1 } })
hold(SYSD, 377, P4, 'AIL TRIM NEUTRAL light', { { 'PRESS TO TEST', 1 } })

local P5 = _('Panel: armament')
two (WPND, 233, P5, 'MSTR ARM switch', 'ON', 'OFF')
two (WPND, 236, P5, 'GUNS switch LEFT', 'READY', 'SAFE')
two (WPND, 237, P5, 'GUNS switch RIGHT', 'READY', 'SAFE')
sw  (WPND, 238, P5, 'BOMB ARM switch', { { 'NOSE & TAIL', 1 }, { 'SAFE', 0 }, { 'TAIL', -1 } })
for _i, s in ipairs({ { 239, 'LEFT WING' }, { 240, '1' }, { 241, '2' }, { 242, '3' }, { 243, '4' }, { 244, '5' }, { 245, 'RIGHT WING' } }) do
	sw(WPND, s[1], P5, 'STATION switch ' .. s[2], { { 'FIRE', 1 }, { 'SAFE', 0 }, { 'DROP', -1 } })
end
two (WPND, 247, P5, 'EMER ST JETT handle', 'PULLED', 'IN')
two (SYSD, 357, P5, 'GUNSIGHT FILAMENT switch', 'NO.1', 'NO.2')
knob(SYSD, 355, P5, 'GUNSIGHT DEPRESSION knob')
knob(SYSD, 356, P5, 'GUNSIGHT BRIGHTNESS knob')

local P6 = _('Panel: lights')
sw  (SYSD, 214, P6, 'EXT LTS MASTER switch', { { 'EXT LTS & LDG LTS', 1 }, { 'EXT LTS', 0 }, { 'OFF', -1 } })
two (SYSD, 252, P6, 'ANTI COLLISION switch', 'ON', 'OFF')
sw  (SYSD, 253, P6, 'FORM lights switch', { { 'BRT', 1 }, { 'OFF', 0 }, { 'DIM', -1 } })
sw  (SYSD, 254, P6, 'WING & TAIL lights switch', { { 'BRT', 1 }, { 'OFF', 0 }, { 'DIM', -1 } })
sw  (SYSD, 258, P6, 'FLOOD lights switch', { { 'BRT', 1 }, { 'OFF', 0 }, { 'DIM', -1 } })
two (SYSD, 259, P6, 'HIGH INTENSITY lights switch', 'ON', 'OFF')
two (SYSD, 260, P6, 'STBY COMPASS light switch', 'ON', 'OFF')
two (SYSD, 261, P6, 'APPROACH INDEXER switch', 'MDM', 'DIM')
hold(SYSD, 288, P6, 'Observer WARN LTS TEST button', { { 'PRESS', 1 } })
knob(SYSD, 255, P6, 'CONSOLES lights knob')
knob(SYSD, 256, P6, 'INSTRUMENTS lights knob')
knob(SYSD, 257, P6, 'FLT INSTR lights knob')
knob(SYSD, 338, P6, 'Observer CONSOLE PANEL lights knob')
knob(SYSD, 339, P6, 'Observer INST PANEL lights knob')

local P7 = _('Panel: AN/ALE-39')
sw  (CMD, 360, P7, 'ALE-39 power switch', { { 'FLARE SALVO', 1 }, { 'ON', 0 }, { 'OFF', -1 } })
sw  (CMD, 361, P7, 'CHF mode switch', { { 'O', 0 }, { 'S', .333 }, { 'P', .667 }, { 'R', 1 } })
rot (CMD, 362, P7, 'FLR mode switch', 8, 1 / 7, function(i) return i .. ' ' .. ({ 'O', 'S', 'M', 'O', 'P', 'G', 'O', 'R' })[i + 1] end)
hold(CMD, 365, P7, 'INITIATE switch', { { 'JMR', 1 } })

local P8 = _('Panel: FLIR and laser')
two (FLIRD, 234, P8, 'LASER ENABLE switch', 'ON', 'OFF')
sw  (FLIRD, 235, P8, 'FLR CMD switch', { { 'NARROW', 1 }, { 'WIDE', 0 }, { 'OPERATOR', -1 } })
sw  (FLIRD, 270, P8, 'FLIR MODE selector', { { 'OFF', 0 }, { 'STBY', .2 }, { 'MAN TRK', .4 }, { 'CPTR TRK', .6 }, { 'POS', .8 }, { 'FWD', 1 } })
two (FLIRD, 271, P8, 'FLIR FOV switch', 'WIDE', 'NAR')
two (FLIRD, 272, P8, 'FLIR POL switch', 'WHT HOT', 'BLK HOT')
two (FLIRD, 273, P8, 'FLIR GRAY SCALE switch', 'ON', 'OFF')
two (FLIRD, 280, P8, 'LASER switch', 'ARM', 'OFF')
two (FLIRD, 282, P8, 'VIDEO PWR switch', 'ON', 'OFF')
two (FLIRD, 287, P8, 'NO.3 INV circuit breaker', 'PULLED', 'IN')
hold(FLIRD, 385, P8, 'FLIR BIT ON button', { { 'PRESS', 1 } })
hold(FLIRD, 386, P8, 'FLIR SYS GO button', { { 'PRESS', 1 } })
hold(FLIRD, 387, P8, 'LRD CODE GENERATOR TST button', { { 'PRESS', 1 } })
knob(FLIRD, 274, P8, 'FLIR POSITION AZ knob')
knob(FLIRD, 275, P8, 'FLIR POSITION EL knob')
knob(FLIRD, 276, P8, 'FLIR GAIN knob')
knob(FLIRD, 277, P8, 'FLIR LEVEL knob')
knob(FLIRD, 278, P8, 'FLIR RETICLE knob')
knob(FLIRD, 281, P8, 'LASER RANGE display brightness knob')
knob(FLIRD, 283, P8, 'VIDEO BRIGHTNESS knob')
knob(FLIRD, 284, P8, 'VIDEO CONTRAST knob')
knob(FLIRD, 423, P8, 'Pilot video indicator BRT knob')
knob(FLIRD, 424, P8, 'Pilot video indicator CTRS knob')
knob(FLIRD, 285, P8, 'FLIR DEPRESSION knob')
rot (FLIRD, 279, P8, 'FLIR FOCUS selector', 5, .25, function(i) return digit(i + 1) end)
rot (FLIRD, 286, P8, 'TRACKER SENSITIVITY selector', 10, 1 / 9, function(i) return i == 0 and '0' or digit(i + 3) end)
for i = 2, 4 do   -- la prima cifra e' fissa a 1
	rot(FLIRD, 324 + i, P8, 'LASER CODE digit ' .. i, 10, .1, digit)
end

local P9 = _('Panel: TACAN and UHF radio')
sw  (NAVD, 309, P9, 'TACAN function selector', { { 'OFF', 0 }, { 'REC', .333 }, { 'T/R', .667 }, { 'A/A', 1 } })
sw  (NAVD, 321, P9, 'UHF mode selector', { { 'PRESET', 0 }, { 'MAN', .5 }, { 'GD XMIT', 1 } })
sw  (NAVD, 322, P9, 'UHF function selector', { { 'OFF', 0 }, { 'T/R', .333 }, { 'T/R+G', .667 }, { 'ADF', 1 } })
two (NAVD, 324, P9, 'UHF SQ DISABLE switch', 'ON', 'OFF')
knob(NAVD, 310, P9, 'TACAN VOLUME knob')
knob(NAVD, 323, P9, 'UHF VOLUME knob')
rot (NAVD, 307, P9, 'TACAN channel tens', 13, 1 / 12, digit)
rot (NAVD, 308, P9, 'TACAN channel units', 10, .1, digit)
rot (NAVD, 316, P9, 'UHF frequency 10 MHz', 18, 1 / 17, function(i) return digit(i + 22) end)
rot (NAVD, 317, P9, 'UHF frequency 1 MHz', 10, .1, digit)
rot (NAVD, 318, P9, 'UHF frequency kHz', 20, 1 / 19, function(i) return string.format('.%02d', i * 5) end)
rot (NAVD, 319, P9, 'UHF PRESET channel', 20, 1 / 19, function(i) return digit(i + 1) end)

local P10 = _('Panel: VHF-FM radios')
local function hundredths(i) return string.format('.%02d', i * 5) end
for _i, h in ipairs({ { 500, 'VHF-FM NO.1' }, { 505, 'Observer VHF-FM NO.1' } }) do      -- due testate uguali
	local a, name = h[1], h[2]
	sw  (NAVD, a + 2, P10, name .. ' mode selector', { { 'OFF', 0 }, { 'PTT', .333 }, { 'RETRAN', .667 }, { 'HOME', 1 } })
	two (NAVD, a + 3, P10, name .. ' SQUELCH', 'DIS', 'CARR')
	knob(NAVD, a + 4, P10, name .. ' VOLUME knob')
	rot (NAVD, a, P10, name .. ' frequency MHz', 46, 1 / 45, function(i) return digit(i + 30) end)
	rot (NAVD, a + 1, P10, name .. ' frequency kHz', 20, 1 / 19, hundredths)
end
two (NAVD, 510, P10, 'VHF-FM TAKE CMD switch', 'UP', 'DOWN')
two (NAVD, 511, P10, 'Observer VHF-FM TAKE CMD switch', 'UP', 'DOWN')
sw  (NAVD, 518, P10, 'VHF-FM NO.2 mode selector', { { 'OFF', 0 }, { 'T/R', .333 }, { 'RETRAN', .667 }, { 'HOME', 1 } })
two (NAVD, 519, P10, 'VHF-FM NO.2 SQUELCH', 'DIS', 'CARR')
knob(NAVD, 520, P10, 'VHF-FM NO.2 VOLUME knob')
rot (NAVD, 514, P10, 'VHF-FM NO.2 frequency 10 MHz', 5, .25, function(i) return digit(i + 3) end)
rot (NAVD, 515, P10, 'VHF-FM NO.2 frequency 1 MHz', 10, .1, digit)
rot (NAVD, 516, P10, 'VHF-FM NO.2 frequency 100 kHz', 10, .1, digit)
two (NAVD, 517, P10, 'VHF-FM NO.2 frequency 50 kHz', '.05', '.00')

local P11 = _('Panel: HF radio')
sw  (NAVD, 537, P11, 'HF mode selector', { { 'OFF', 0 }, { 'USB', .2 }, { 'LSB', .4 }, { 'AM', .6 }, { 'DATA', .8 }, { 'CW', 1 } })
knob(NAVD, 538, P11, 'HF RF SENS knob')
rot (NAVD, 533, P11, 'HF frequency MHz', 28, 1 / 27, function(i) return digit(i + 2) end)
rot (NAVD, 534, P11, 'HF frequency 100 kHz', 10, .1, digit)
rot (NAVD, 535, P11, 'HF frequency 10 kHz', 10, .1, digit)
rot (NAVD, 536, P11, 'HF frequency 1 kHz', 10, .1, digit)

-- Microfono sulla manetta destra [ND 7-4]. Voce e menu sono due voci distinte, come nei moduli ufficiali (F-5E, A-10C, F-16C)
local COM = _('Communications')
keys[#keys + 1] = { combos = k('\\', 'RAlt'), down = Keys.MicMenu, name = _('Throttle MIC switch - XMIT (call radio menu)'), category = COM }
keys[#keys + 1] = { combos = k('\\', 'RCtrl'), down = Keys.MicXmitOn, up = Keys.MicXmitOff, name = _('Throttle MIC switch - XMIT, push to talk (VOIP, SRS)'), category = COM }
keys[#keys + 1] = { combos = k('\\', 'RShift'), down = Keys.MicIcsOn, up = Keys.MicIcsOff, name = _('Throttle MIC switch - ICS, push to talk (SRS)'), category = COM }

local P12 = _('Panel: ICS')
keys[#keys + 1] = { down = Keys.IcsXmitNext, name = _('ICS transmit select: next (INT-UHF-VHF#1-HF-VHF#2)'), category = P12 }
keys[#keys + 1] = { down = Keys.IcsXmitPrev, name = _('ICS transmit select: previous'), category = P12 }
sw  (NAVD, 544, P12, 'ICS transmit select', { { 'INT', 0 }, { 'UHF', .25 }, { 'VHF#1', .5 }, { 'HF', .75 }, { 'VHF#2', 1 } })
for _i, m in ipairs({ { 546, 'UHF' }, { 547, 'VHF#1' }, { 548, 'HF' }, { 550, 'VHF#2' }, { 551, 'TCN' }, { 552, 'MSL' } }) do
	two (NAVD, m[1], P12, 'ICS ' .. m[2] .. ' monitor knob', 'PULL (listen)', 'PUSH (off)')
	knob(NAVD, m[1] + 8, P12, 'ICS ' .. m[2] .. ' monitor VOLUME')
end
knob(NAVD, 562, P12, 'ICS master VOLUME knob')

local P13 = _('Panel: IFF')
keys[#keys + 1] = { down = Keys.IffMasterNext, name = _('IFF MASTER knob: next (OFF-STBY-LOW-NORM, EMER only if pulled)'), category = P13 }
keys[#keys + 1] = { down = Keys.IffMasterPrev, name = _('IFF MASTER knob: previous'), category = P13 }
keys[#keys + 1] = { down = Keys.IffEmer, name = _('IFF MASTER knob: pull and EMER / back to NORM'), category = P13 }
keys[#keys + 1] = { down = Keys.IffMode4, name = _('IFF MODE 4 switch - ON/OUT'), category = P13 }
sw  (NAVD, 564, P13, 'IFF MASTER knob', { { 'OFF', 0 }, { 'STBY', .25 }, { 'LOW', .5 }, { 'NORM', .75 }, { 'EMER', 1 } })
two (NAVD, 565, P13, 'IFF MASTER knob', 'PULLED', 'IN')
sw  (NAVD, 566, P13, 'IFF MODE 4 CODE knob', { { 'ZERO', 0 }, { 'B', .333 }, { 'A', .667 }, { 'HOLD', 1 } })
two (NAVD, 567, P13, 'IFF MODE 4 CODE knob', 'PULLED', 'IN')
sw  (NAVD, 568, P13, 'IFF MODE 4 indication switch', { { 'AUDIO', 1 }, { 'OUT', 0 }, { 'LIGHT', -1 } })
for _i, m in ipairs({ { 569, 'M-1' }, { 570, 'M-2' }, { 571, 'M-3/A' }, { 572, 'M-C' } }) do
	hold(NAVD, m[1], P13, 'IFF ' .. m[2] .. ' switch', { { 'TEST', 1 } })
	sw  (NAVD, m[1], P13, 'IFF ' .. m[2] .. ' switch', { { 'ON', 0 }, { 'OUT', -1 } })
end
hold(NAVD, 574, P13, 'IFF IDENT switch', { { 'IDENT', 1 } })
sw  (NAVD, 574, P13, 'IFF IDENT switch', { { 'OUT', 0 }, { 'MIC', -1 } })
two (NAVD, 575, P13, 'IFF MODE 4 switch', 'ON', 'OUT')
for _i, c in ipairs({ { 576, 'MODE 1 code digit 1', 8 }, { 577, 'MODE 1 code digit 2', 4 }, { 578, 'MODE 3/A code digit 1', 8 }, { 579, 'MODE 3/A code digit 2', 8 },
		{ 580, 'MODE 3/A code digit 3', 8 }, { 581, 'MODE 3/A code digit 4', 8 } }) do
	rot(NAVD, c[1], P13, 'IFF ' .. c[2], c[3], .1, digit)
end
hold(NAVD, 582, P13, 'IFF REPLY light', { { 'PRESS TO TEST', 1 } })
hold(NAVD, 583, P13, 'IFF TEST light', { { 'PRESS TO TEST', 1 } })
two (NAVD, 587, P13, 'Observer EMERGENCY IFF guard', 'OPEN', 'CLOSED')
two (NAVD, 588, P13, 'Observer EMERGENCY IFF switch', 'ON', 'NORMAL')

return { keyCommands = keys, special = special }
