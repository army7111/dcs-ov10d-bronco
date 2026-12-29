-- Turboelica T76-G-420/421 dell'OV-10D: elica, turbina e scarico. Onde e sdef li scrive tools/make_sounds.py.
-- Il volume segue i giri (95-100% in T.O./LAND, 70-100% in NORMAL FLIGHT) e la potenza cambia solo il timbro: "changes in airspeed and power setting do not result in sound level
-- variations" [ND 1-19]. Turbina davanti e scarico dietro restano costanti, cosi' il livello non cambia da nessuna parte; elica e carico si scambiano a somma costante.
-- Al minimo a terra restano il fischio della turbina e poco altro: misurato su un avviamento vero (make_sounds.py, whine); le pale calano con la quinta potenza dei giri [STIMA].
-- STIME: ripartizione 40/60, rendimenti, volumi. L'unita' di fanRPM e thrust non e' documentata: si accettano assoluta e relativa.
local P_MAX  = 775500       -- W, 1040 shp [NATOPS 1-11]
local DISC   = 5.27         -- m2, elica da 2.59 m
local T_REL  = 12000        -- N, stessa normalizzazione di ED_FM_ENGINE_1_RELATED_THRUST in fm/src/ov10_fm.cpp
local RPM    = 2000         -- giri dell'elica al 100%
local FOLDER = "Aircrafts/OV-10D-Open/"
local LEVEL, R_PROP, R_LOAD = 0.078, 0.1001, 0.0948      -- valori efficaci, curva A, delle onde prop e load (media dei due lati)
local GOVERNOR, DROOP = { 0.002, -0.002 }, 0.005      -- battimento delle eliche: numeri e ragioni in Cockpit/Scripts/Systems/sound_system.lua, da cambiare insieme

OV10_T76 = { number = 0 }

function OV10_T76:new()
	local o = { number = 1, snd = {} }
	setmetatable(o, self)
	self.__index = self
	return o
end

function OV10_T76:init(number_, host_)
	self.number = number_
	local side = number_ == 1 and "_l" or "_r"
	for _i, n in ipairs({ "prop", "turbine", "exhaust", "load" }) do
		self.snd[n] = ED_AudioAPI.createSource(host_, FOLDER .. n .. side)
	end
end

-- I suoni in cabina li fa il dispositivo SOUND_SYSTEM (Cockpit/Scripts/Systems/sound_system.lua)
function OV10_T76:initCptNames() end
function OV10_T76:createSoundsCpt(hostCpt) end
function OV10_T76:destroySoundsCpt() end

function OV10_T76:DBGstop()
	for _n, s in pairs(self.snd) do
		if ED_AudioAPI.isSourcePlaying(s) then ED_AudioAPI.stopSource(s) end
	end
end

function OV10_T76:control(s, pitch, gain)
	if gain < 0.01 then
		if ED_AudioAPI.isSourcePlaying(s) then ED_AudioAPI.stopSource(s) end
		return
	end
	ED_AudioAPI.setSourcePitch(s, math.max(pitch, 0.05))
	ED_AudioAPI.setSourceGain(s, gain)
	if not ED_AudioAPI.isSourcePlaying(s) then
		ED_AudioAPI.playSourceLooped(s, self.number == 2 and 0.5 or 0)   -- sfasati, perche' le due eliche non suonino come una sola
	end
end

function OV10_T76:update(coreRPM, fanRPM, turbPower, thrust, flame, vTrue)
	local n = math.abs(fanRPM or 0)
	if n > 3 then n = n / RPM end
	local T = thrust or 0
	if math.abs(T) <= 1.5 then T = T * T_REL end
	local V = math.abs(vTrue or 0)
	-- potenza all'albero dalla spinta: velocita' indotta del disco e rendimento da 0.5 da fermo a 0.8 oltre 60 m/s
	local A = math.abs(T)
	local vi = -V / 2 + math.sqrt(V * V / 4 + A / (2 * 1.225 * DISC))
	local load = math.min(A * (V + vi) / (P_MAX * (0.5 + 0.3 * math.min(V / 60, 1))), 1)
	if T < 0 then load = math.min(load + 0.2, 1) end                      -- in inversione l'elica batte nella propria scia
	local spin, g_load = math.min(n / 0.95, 1), 0.74 * load ^ 1.3
	local g_prop = math.sqrt(LEVEL ^ 2 - (g_load * R_LOAD) ^ 2) / R_PROP
	n = n * (1 + (GOVERNOR[self.number] or 0) + DROOP * (0.5 - load))
	self:control(self.snd.prop,    n, spin ^ 5 * g_prop)
	self:control(self.snd.load,    n, spin ^ 5 * g_load)
	self:control(self.snd.turbine, n, spin * 0.85)
	self:control(self.snd.exhaust, 0.8 + 0.2 * n, spin ^ 2 * 0.55)
end
