-- OV-10D Bronco (open source): lanciatore AN/ALE-39 [NATOPS NAVAIR 01-OV10D-1, 7-16..7-20].
-- Pannello del pilota: POWER / FLARE SALVO, modi CHF, FLR, JMR, contatori PAYLOADS REMAINING, interruttore INITIATE in entrambi i posti.
-- Il programmatore sta nel vano del carrello destro e si regola a terra: qui i valori sono fissi, scelti fra le posizioni stampate [STIMA].
-- Carico: 30 chaff e 30 flare (OV-10D.lua) in quattro sezioni; una sezione di flare per trave, quindi M e G ne lanciano due insieme [STIMA].
-- I contatori veri si azzerano a mano: qui seguono le cartucce rimaste. Jammer: DCS non ha il carico, resta 00.
dofile(LockOn_Options.script_path .. "command_defs.lua")
dofile(LockOn_Options.script_path .. "Systems/switches.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local CHAFF_B_QTY, CHAFF_B_INTV, CHAFF_S_QTY, CHAFF_S_INTV = 2, 0.5, 4, 2     -- posizioni 1..4, .125..1 s, 2..15, 2..10 s [7-17]
local FLARE_QTY, FLARE_INTV = 4, 2                                            -- posizioni 2..10, 2..10 s [7-19]
local SALVO_INTV = 0.1                                                        -- "rapid-fire sequence" [STIMA]

local cnt = {}
for i = 1, 6 do cnt[i] = get_param_handle("OV10_CM_D" .. i) end
local p_chaff, p_flare = get_param_handle("OV10_CM_CHAFF"), get_param_handle("OV10_CM_FLARE")

local queue = {}               -- { ritardo, "chaff" o "flare", quanti lati }
local side = { chaff = 0, flare = 0 }                                         -- dispenser 0 = trave sinistra, 1 = destra
local salvo_t = 0
local sw

local function left(kind)
	return (kind == "chaff" and dev:get_chaff_count() or dev:get_flare_count()) or 0
end

local function fire(kind)
	if left(kind) <= 0 then return end
	if kind == "chaff" then dev:drop_chaff(1, side[kind]) else dev:drop_flare(1, side[kind]) end
	side[kind] = 1 - side[kind]
end

local function powered() return sw.v.CM_PWR >= 0 and bus("PRI") end

local function add(t, kind, n)
	for _i = 1, n do queue[#queue + 1] = { t, kind } end
end

local function initiate(kind)
	if not powered() then return end
	if kind == "chaff" then
		local mode = math.floor(sw.v.CM_CHF * 3 + 0.5)                -- O, S, P, R; R lancia una cartuccia come S [7-17]
		if mode == 2 then
			for s = 0, CHAFF_S_QTY - 1 do
				for b = 0, CHAFF_B_QTY - 1 do add(s * CHAFF_S_INTV + b * CHAFF_B_INTV, "chaff", 1) end
			end
		elseif mode ~= 0 then
			add(0, "chaff", 1)
		end
	else
		local mode = ({ "O", "S", "M", "O", "P", "G", "O", "S" })[math.floor(sw.v.CM_FLR * 7 + 0.5) + 1]
		if mode == "S" then add(0, "flare", 1)
		elseif mode == "M" then add(0, "flare", 2)
		elseif mode == "P" or mode == "G" then
			for i = 0, FLARE_QTY - 1 do add(i * FLARE_INTV, "flare", mode == "G" and 2 or 1) end
		end
	end
end

local function changed(id, x)
	if id == "CM_INIT_F" and x > 0.5 then initiate("flare")
	elseif id == "CM_INIT_CJ" and x < -0.5 then initiate("chaff")
	elseif id == "CM_PWR" and x < 0 then queue = {}                       -- OFF ferma anche il programma [7-20]
	end
end
sw = make_switches(dev, "CM", changed)

for _i, k in ipairs({ "DispenseChaff", "DispenseFlare", "FlareSalvo", "CmPower" }) do dev:listen_command(Keys[k]) end

function post_initialize()
	sw.birth()
end

function SetCommand(command, value)
	if sw.command(command, value) then return end
	if command == Keys.DispenseChaff then sw.pulse("CM_INIT_CJ", -1)
	elseif command == Keys.DispenseFlare then sw.pulse("CM_INIT_F", 1)
	elseif command == Keys.FlareSalvo then sw.key("CM_PWR", sw.v.CM_PWR > 0.5 and 0 or 1)
	elseif command == Keys.CmPower then sw.key("CM_PWR", sw.v.CM_PWR < 0 and 0 or -1)
	end
end

function update()
	sw.tick(DT)
	if not powered() then queue = {} end
	local rest = {}
	for _i, q in ipairs(queue) do
		q[1] = q[1] - DT
		if q[1] <= 0 then fire(q[2]) else rest[#rest + 1] = q end
	end
	queue = rest
	salvo_t = salvo_t - DT
	if sw.v.CM_PWR > 0.5 and powered() and not on_ground() and salvo_t <= 0 then
		fire("flare")
		salvo_t = SALVO_INTV
	end
	local c, f = left("chaff"), left("flare")
	p_chaff:set(c)
	p_flare:set(f)
	for i, n in ipairs({ c, f, 0 }) do
		n = math.min(n, 99)
		cnt[2 * i - 1]:set(math.floor(n / 10) / 10)
		cnt[2 * i]:set(n % 10 / 10)
	end
end

need_to_be_closed = false
