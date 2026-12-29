-- Banco dei dispositivi dell'abitacolo senza DCS: ogni dispositivo gira nel suo ambiente, parametri e leve sono comuni.
-- Lo carica tools/check_cockpit.py. S = R .. cartella Cockpit/Scripts del progetto.
param, arg, calls, elements_ok, handled, log_lines, listeners = {}, {}, {}, {}, {}, {}, {}
world = { x = -340000, y = 1500, z = 610000, hdg = 0, wow = 1, time = 36930, chaff = 30, flare = 30, stores = {} }
local function call(...) calls[#calls + 1] = table.concat({ ... }, " ") end
local function handle(n)
	param[n] = param[n] or 0
	return { get = function() return param[n] end, set = function(_, v)
		assert(type(v) == "number" and v == v, "parametro " .. n .. " = " .. tostring(v)); param[n] = v end }
end

function device(name, file, birth, kind)
	local d, env = { name = name, keys = {} }, {}
	setmetatable(env, { __index = _G })
	env.LockOn_Options = { script_path = S, common_script_path = R .. "Scripts/Aircrafts/_Common/Cockpit/", init_conditions = { birth_place = birth } }
	env.dofile = function(f) local c = assert(loadfile(f)); setfenv(c, env); return c() end
	env.make_default_activity = function(t) d.dt = t end
	env.get_param_handle = handle
	env.print_message_to_user = function(t) call("msg", t) end
	env.get_aircraft_property = function(n) return world.props and world.props[n] end
	env.log = { info = function(t) call("log", t) end }
	env.get_cockpit_draw_argument_value = function(a) return arg[a] or 0 end
	env.get_aircraft_draw_argument_value = function(a) return world.ext and world.ext[a] or 0 end
	env.get_absolute_model_time = function() return world.time end
	env.get_terrain_related_data = function(n) return n == "beacons" and world.beacons or nil end
	env.lo_to_geo_coords = function() return { lat = 45, lon = 38 } end          -- Krymsk, dappertutto
	env.require = function(n) if n == "magvar" then return assert(world.magvar_module, "magvar assente") end return require(n) end
	env.dispatch_action = function(_d, c)          -- il comando torna a tutti i dispositivi in ascolto, anche a chi l'ha mandato (cosi' si pensa faccia DCS)
		call("dispatch", c)
		world.loop = (world.loop or 0) + 1
		assert(world.loop < 20, name .. ": comando " .. c .. " che si rincorre")
		for _i, q in ipairs(listeners) do if q.keys[c] then q.env.SetCommand(c, 1) end end
		world.loop = world.loop - 1
	end
	env.get_base_data = function() return { getWOW_LeftMainLandingGear = function() return world.wow end, getHeading = function() return -world.hdg end, getMagneticHeading = function() return (world.hdg - math.rad(world.magvar or 0)) % (2 * math.pi) end, getPitch = function() return 0 end,
		getRoll = function() return 0 end, getRadarAltitude = function() return world.wow > 0 and 2 or 1000 end, getBarometricAltitude = function() return world.y end, getIndicatedAirSpeed = function() return (world.ias or 0) / 1.94384 end,
		getSelfCoordinates = function() return world.x, world.y, world.z end } end
	local self = {}
	function self:listen_command(c) assert(c, name .. ": listen_command(nil)"); d.keys[c] = true end
	function self:performClickableAction(c, v)
		assert(type(v) == "number", "performClickableAction senza valore")
		-- elements_ok: vero, oppure { minimo, massimo } della prima azione con quel comando, che DCS applica a tutte. 3400 + argomento = lato a molla. Fuori da 3001..3999 DCS non fa niente
		assert(c > 3000 and c < 4000, name .. ": comando " .. c .. " fuori da 3001..3999")
		local n = c >= 3600 and c - 3400 or c - 3000                -- argomento
		local e = elements_ok[c] or elements_ok[3000 + n]
		if type(e) == "table" then v = math.max(e[1], math.min(e[2], v)) end
		if e then arg[n] = v; d.env.SetCommand(c, v) end
	end
	if kind == "weapon" then
		function self:get_station_info(i) return world.stores[i + 1] or { CLSID = "", count = 0 } end
		function self:select_station(i) call("select", i + 1) end
		function self:launch_station(i) local w = world.stores[i + 1]; call("launch", i + 1); w.count = w.count - 1 end
		function self:emergency_jettison(i) if world.stores[i + 1] then call("jett", i + 1); world.stores[i + 1] = nil end end
		function self:drop_chaff(n, k) world.chaff = world.chaff - n; call("chaff", k) end
		function self:drop_flare(n, k) world.flare = world.flare - n; call("flare", k) end
		function self:get_chaff_count() return world.chaff end
		function self:get_flare_count() return world.flare end
	end
	env.get_aircraft_mission_data = function(n) return n == "Radio" and world.mission_radio or nil end
	if kind == "radio" then                       -- avUHF_ARC_164: solo i metodi che ha in DCS; corrente, volume e silenziamento li da' la DLL leggendo i parametri
		local r = setmetatable({ sent = 0 }, { __index = function(_, k)
			if k == "on" then return param.OV10_UHF_ON == 1 and param.OV10_UHF_DEV == 9 and param.OV10_UHF_ELEC == 7 end
			if k == "vol" then return param.OV10_UHF_VOL end
			if k == "sq" then return param.OV10_UHF_SQ == 1 end
		end })
		world.radio, world.radio_dev = r, self
		function self:set_frequency(x) assert(x >= 225e6 and x <= 399.95e6, "frequenza " .. x) r.hz, r.sent = x, r.sent + 1 end
		function self:get_frequency() return r.hz end
		if not world.no_mod then function self:set_modulation(x) r.mod = x end end
		function self:is_on() return r.on end
	elseif kind == "intercom" then
		world.intercom = self
		function self:set_communicator(n) world.communicator = n end
		function self:make_setup_for_communicator() return true end
		function self:is_communicator_available() return world.radio.on end
	end
	env.GetDevice = function(n) return n == 8 and world.intercom or n == 9 and world.radio_dev or nil end
	env.GetSelf = function() return self end
	local c = assert(loadfile(S .. file)); setfenv(c, env); c()
	d.env = env
	listeners[#listeners + 1] = d
	env.post_initialize()
	return d
end

function reset() param, arg, calls, listeners = {}, {}, {}, {} world.wow = 1 world.chaff, world.flare, world.stores = 30, 30, {} world.hdg = 0 end
function run_for(t, ...)
	for _ = 1, math.floor(t / 0.05 + 0.5) do
		world.time = world.time + 0.05
		for _i, d in ipairs({ ... }) do 
			d.due = (d.due or 0) + 0.05
			while d.dt and d.due > d.dt - 1e-9 do      -- un dispositivo senza make_default_activity non ha update(), come in DCS
				d.due = d.due - d.dt d.env.update() end
		end
		if step then step(0.05) end
	end
end
function count_calls(pat) local n = 0 for _, c in ipairs(calls) do if c:find(pat) then n = n + 1 end end return n end
