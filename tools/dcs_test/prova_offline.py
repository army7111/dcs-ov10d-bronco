"""Prova di tutto il collaudo automatico SENZA DCS: sintassi Lua, missioni rilette, script di missione e gancio veri dentro un finto DCS, con la DLL vera
che vola come corpo rigido, poi report.py e run.ps1 (a vuoto e con un eseguibile finto).
Uso: python -X utf8 prova_offline.py [scenario ...] [--dll FILE] [--senza-ps]
Il finto DCS dice se la nostra parte e' coerente. NON dice se DCS vero accetta Sim.startMission, LoSetCommand su un EFM, makeScreenShot o le posizioni della camera."""
import contextlib, ctypes as C, io, json, math, os, pathlib, re, shutil, subprocess, sys, tempfile, zipfile
QUI = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(QUI), str(QUI.parent)]
from dcs_lua import DCS
import build_mission as bm
RAD = bm.RAD
DLL = RAD / "mod/OV-10D/bin/OV10D_FM.dll"
D, male = C.c_double, 0
def ok(c, *a):
    global male; male += not c; print("ok   " if c else "ERR  ", *a, flush=True); return c

class Lua:
    def __init__(s):
        s.l = C.CDLL(str(DCS / "bin/lua.dll")); P, S, I = C.c_void_p, C.c_char_p, C.c_int
        for n, r, a in (("luaL_newstate", P, []), ("luaL_openlibs", None, [P]), ("luaL_loadbuffer", I, [P, S, C.c_size_t, S]), ("lua_pcall", I, [P, I, I, I]), ("lua_tolstring", S, [P, I, P]), ("lua_settop", None, [P, I])):
            f = getattr(s.l, n); f.restype = r; f.argtypes = a
        s.L = s.l.luaL_newstate(); s.l.luaL_openlibs(s.L)
    def carica(s, code, nome="=prova"):                 # solo sintassi: None se va bene
        b = code.encode("utf-8"); rc = s.l.luaL_loadbuffer(s.L, b, len(b), nome.encode())
        t = (s.l.lua_tolstring(s.L, -1, None) or b"").decode("utf-8", "replace") if rc else None; s.l.lua_settop(s.L, 0); return t
    def __call__(s, code, nome="=prova"):
        b = code.encode("utf-8"); rc = s.l.luaL_loadbuffer(s.L, b, len(b), nome.encode()) or s.l.lua_pcall(s.L, 0, 1, 0)
        t = (s.l.lua_tolstring(s.L, -1, None) or b"").decode("utf-8", "replace"); s.l.lua_settop(s.L, 0)
        if rc: raise RuntimeError(t)
        return t

# ------------------------------------------------------------------ 1. sintassi e missioni rilette
def rilegge(miz, s):
    L, z = Lua(), zipfile.ZipFile(miz); n = z.namelist(); assert z.testzip() is None
    ok({"mission", "options", "warehouses", "theatre", "l10n/DEFAULT/dictionary", "l10n/DEFAULT/mapResource"} | (set() if s.get("miz") else {"l10n/DEFAULT/ov10_missione.lua"}) <= set(n), miz.name, "file del .miz presenti")
    for f in n:
        if f != "theatre" and not f.lower().endswith((".png", ".jpg", ".ogg", ".wav")): e = L.carica(z.read(f).decode("utf-8")); e and ok(False, miz.name, f, e)
    if s.get("miz"): return                                            # missione vera della mod: niente script di collaudo, la controlla check_missions.py
    for f in ("mission", "options", "warehouses", "l10n/DEFAULT/mapResource"): L(z.read(f).decode("utf-8"))
    r = L("""local t, n = {}, 0
        for i, c in ipairs(mission.trig.conditions) do assert(loadstring(c)); assert(loadstring(mission.trig.actions[i])); assert(loadstring(mission.trig.func[i])); assert(mission.trig.flag[i]); n = n + 1 end
        for _, lato in pairs(mission.coalition) do for _, p in pairs(lato.country) do for _, k in ipairs({'plane', 'vehicle'}) do for _, g in ipairs(p[k] and p[k].group or {}) do for _, u in ipairs(g.units) do
            assert(type(u.x) == 'number' and type(u.y) == 'number'); if u.skill == 'Player' then t[#t + 1] = u.type .. ' ' .. u.name .. ' ' .. g.route.points[1].type .. ' ' .. tostring(g.route.points[1].airdromeId) .. ' ' .. string.format('%.0f', u.alt) end end end end end end
        assert(mapResource['ResKey_Action_1'] == 'ov10_missione.lua')
        return #t .. '|' .. t[1] .. '|' .. n .. '|' .. tostring(mission.theatre)""").split("|")
    tipo = "Name" and "'OV-10D-Open'" in (bm.MOD / "OV-10D.lua").read_text(encoding="utf-8", errors="replace").replace('"', "'")
    ok(r[0] == "1" and r[1].startswith(s.get("tipo", bm.TIPO) + " " + bm.NOME) and tipo and r[3] == "Caucasus", miz.name, "un solo giocatore:", r[1], "| trigger che si compilano:", r[2])

# ------------------------------------------------------------------ 2. finto DCS
FINTO = r"""
W = { t = 0, log = {}, cmd = {}, scoppi = {}, foto = {}, leve = {}, pausa = true, modo = 1 }
local base = os.time(); W.os = 0; os.time = function(a) if a then return a end return base + math.floor(W.os) end
lfs = { writedir = function() return SAVED end }; package.preload.lfs = function() return lfs end
local agg = {}
-- lo stato dei ganci non e' quello della GUI (Scripts/UserHooks.lua): UpdateManager gira solo dopo SetupApplicationUpdateCallback, briefing e editor si raggiungono con net.dostring_in
local coda_um = {}
package.preload.UpdateManager = function() return { add = function(f) coda_um[#coda_um + 1] = f; if collegato then agg[#agg + 1] = f end end } end
package.preload.dxgui = function() return { SetupApplicationUpdateCallback = function() collegato = true end } end
local gui_mod = { BriefingDialog = { Fly_onChange = function() W.pausa = false end }, me_mission = { play = function(p) if VIA == 'play' then W.carica = p.file end end } }
net = { dostring_in = function(st, codice) assert(st == 'gui', st); local f = assert(loadstring(codice)); setfenv(f, setmetatable({ require = function(n) return assert(gui_mod[n], 'manca ' .. n) end }, { __index = _G })); return f() end }
local cb = {}
Sim = { setUserCallbacks = function(t) cb = t end, getModelTime = function() return W.t end, getRealTime = function() return W.os end, getPause = function() return W.pausa end, setPause = function(b) if W.os > W.sblocco then W.pausa = b end end,
    stopMission = function() W.ferma = true end, exitProcess = function() W.esci = true end, makeScreenShot = function(n) W.foto[#W.foto + 1] = n end, getMissionName = function() return 'prova' end, getMissionFilename = function() return W.carica end,
    getLogHistory = function(i) local r = {}; for k = i + 1, #W.log do r[#r + 1] = { 0, 1, 'SCRIPTING', W.log[k] } end return r, #W.log end }
if VIA ~= 'vecchio' then Sim.startMission = function(p) if VIA == 'menu' then W.carica = p end end end
W.arg, W.radio = {}, {}; MAGVAR = 5.2                    -- Krymsk, 1992, dall'IGRF di DCS
local clic = { performClickableAction = function(_, c, v) W.leve[#W.leve + 1] = c .. ' ' .. v end }
local dev = { [0] = { get_argument_value = function(_, n) return W.arg[n] or 0 end }, [3] = clic, [4] = clic }
for n = 9, 12 do local function f(k) return function() return W.radio[n] and W.radio[n][k] end end dev[n] = { is_on = f(1), get_frequency = f(2), get_modulation = f(3) } end
Export = { LoSetCommand = function(c, v) W.cmd[#W.cmd + 1] = c .. ' ' .. (v or 1); if c == 83 then W.lanci = (W.lanci or 0) + 1; if W.lanci == 3 then W.espulsi() end end end, LoSetCameraPosition = function(p) for _, k in ipairs({'x', 'y', 'z'}) do local a = p[k]; assert(math.abs(a.x ^ 2 + a.y ^ 2 + a.z ^ 2 - 1) < 1e-6) end assert(p.x.y == p.x.y and p.p.x) W.camera = true end,
    LoGetSelfData = function() if W.morto then return nil end return { Name = 'OV-10D-Open', Position = { x = M.x, y = M.y, z = M.z }, Heading = M.pru, Pitch = M.bec * VERSO, Bank = M.rol * VERSO } end,
    LoGetMagneticYaw = function() return (M.pru - math.rad(MAGVAR)) % (2 * math.pi) end,
    LoGetIndicatedAirSpeed = function() return M.ias end, LoGetTrueAirSpeed = function() return M.tas end, LoGetAltitudeAboveSeaLevel = function() return M.y end, LoGetAltitude = function() return 20 end, LoGetAltitudeAboveGroundLevel = function() return M.y - 20 end,
    LoGetVectorWindVelocity = function() return { x = M.vn, y = 0, z = M.ve } end, LoGetVerticalVelocity = function() return M.vs end, LoGetAngleOfAttack = function() return M.alfa end, LoGetAngleOfSideSlip = function() return M.beta end, LoGetAccelerationUnits = function() return { x = M.nx, y = M.ny, z = M.nz } end,
    LoGetEngineInfo = function() return { RPM = { left = M.r1, right = M.r2 }, Temperature = { left = M.e1, right = M.e2 }, fuel_internal = M.fi, fuel_external = 0 } end,
    LoGetMechInfo = function() return { gear = { value = M.car }, flaps = { value = 0 } } end, LoGetAircraftDrawArgumentValue = function(n) return M['a' .. n] or 0 end,
    LoGetWorldObjects = function() return { { UnitName = 'GREGARIO', Heading = 1.57, Position = { x = M.x, y = M.y, z = M.z + 150 } } } end }
if ABITACOLO then Export.GetDevice = function(n) return dev[n] end end
-- ambiente di missione: niente os, io, lfs, come in DCS
local prog = {}
local nave = { getName = function() return 'OV10TEST' end, getTypeName = function() return 'OV-10D-Open' end, isExist = function() return true end, getLife = function() return W.vita * 14 end, getLife0 = function() return 14 end,
    getPoint = function() return { x = M.x, y = M.y, z = M.z } end, getPosition = function() return { p = { x = M.x, y = M.y, z = M.z }, x = M.ax, y = M.ay, z = M.az } end }
W.vita = 1
-- eiezione FINTA: due uomini, due eventi, poi DCS non da' piu' i dati dell'aereo (come da morto). Che DCS vero faccia cosi' lo dice solo x_eiezione
W.espulsi = function() for _ = 1, 2 do W.ascolto:onEvent({ id = 6, initiator = nave }) end W.morto = true end
-- truppe: solo per esercitare la sonda di l_truppe e l_lancio. Il lancio e' FINTO: in aria i soldati scendono a 5.5 m/s dal punto del lancio; che DCS vero li lanci si vede solo in DCS. Una funzione manca apposta (checkOpenRamp); che DCS le abbia davvero NON e' dimostrato qui
W.bordo = 0
nave.getObjectID = function() return 77 end; nave.getDrawArgumentValue = function(_, n) return M['a' .. n] or 0 end; nave.getDescentCapacity = function() return 6 end; nave.disembarking = function(_, id) assert(id == 5); if LANCIO == 'niente' and M.y > 50 then return end; W.bordo = 0; if M.y > 50 then W.lancio = { t = W.t, x = M.x, y = M.y, z = M.z } end end; nave.getVelocity = function() return { x = M.tas * math.cos(M.pru), y = M.vs, z = M.tas * math.sin(M.pru) } end; nave.getDescentOnBoard = function() return W.bordo, 0 end
local function quanti() for _, p in ipairs(mission.coalition.blue.country) do for _, g in ipairs(p.vehicle and p.vehicle.group or {}) do if g.name == 'TRUPPE' then return #g.units end end end return 0 end
local function lanciati()
    local l, r = W.lancio, {}; if not l then return r end
    local giu = ({ caduta = 45, a_terra = 1e9 })[LANCIO] or 5.5            -- LANCIO, i lanci andati male che l_lancio deve bocciare: niente, a_terra, caduta, a_bordo (tolti dal conto ma ancora sull'aereo)
    if LANCIO == 'caduta' and l.y - giu * (W.t - l.t) < 20 then return r end
    for i = 1, quanti() do r[i] = { getName = function() return 'TRUPPE' .. i end, getPoint = function() if LANCIO == 'a_bordo' then return { x = M.x - 30, y = M.y, z = M.z } end return { x = l.x + 5 * i, y = math.max(20, l.y - giu * (W.t - l.t)), z = l.z } end, getLife = function() return 1 end } end
    return r
end
local squadra = { isExist = function() return W.bordo == 0 end, getSize = quanti, embarking = function(_, id) assert(id == 77); W.bordo = quanti() end, getID = function() return 5 end, getUnits = lanciati, mai = function() W.bordo = 0 end }
ME = { land = { getHeight = function() return 20 end }, Group = { getByName = function(n) return n == 'TRUPPE' and squadra or nil end }, coalition = { getDescentsOnBoard = function() return { squadra } end }, env = { info = function(s) W.log[#W.log + 1] = s end }, timer = { getTime = function() return W.t end, scheduleFunction = function(f, a, t) assert(type(t) == 'number'); if t <= W.t then return end; prog[#prog + 1] = { f, a, t } end },
    Unit = { getByName = function(n) return n == 'OV10TEST' and nave or nil end }, world = { event = { S_EVENT_HIT = 2, S_EVENT_CRASH = 5, S_EVENT_EJECTION = 6, S_EVENT_BIRTH = 15 }, addEventHandler = function(h) W.ascolto = h end },
    trigger = { action = { explosion = function(p, kg) assert(kg > 0); W.scoppi[#W.scoppi + 1] = string.format('%.17g %.17g %.17g %.17g', p.x, p.y, p.z, kg); W.ascolto:onEvent({ id = 2, target = nave }) end, outText = function() end, radioTransmission = function() end } },
    pcall = pcall, pairs = pairs, ipairs = ipairs, tostring = tostring, select = select, string = string, table = table, math = math, type = type }
local function giro() for i = #agg, 1, -1 do if agg[i]() then table.remove(agg, i) end end end
function menu() giro() end
-- prove del lancio di uomini (l_lancio_tutto, _corto, _paracadute): un mondo a parte, messo solo se lo script ha l'azione "segui", cosi' le altre prove non cambiano.
-- FINTO quanto l'altro: LANCIO = 'riesce' fa uscire col paracadute chi lo chiede; senza, in volo dal giocatore non esce nessuno (come in DCS il 28/12) e lancia solo il C-17A. Non dice che cosa fara' DCS
local function uomini_finti()
    local G, U, su, VENTO = {}, {}, LANCIO == 'riesce', mission.weather.wind.atGround
    local wn, we = VENTO.speed * math.cos(math.rad(VENTO.dir)), VENTO.speed * math.sin(math.rad(VENTO.dir))
    local function scende(l) local q = W.t - l.t; return { x = l.x + wn * q, y = math.max(20, l.y - 6.25 * q), z = l.z + we * q } end
    local function gruppo(g, late, x, y)
        local o = { id = g.groupId, nome = g.name, attivo = not late, uomini = {}, vivo = true }; G[g.name] = o
        for i, u in ipairs(g.units) do
            local m = { x = u.x, z = u.y, nome = u.name, tipo = u.type }; o.uomini[i] = m
            local function dove() if m.via then return scende(m.via) end return { x = m.x, y = 20, z = m.z } end
            U[u.name] = { isExist = function() return o.vivo end, getCountry = function() return 2 end, hasAttribute = function(_, a) return a == 'Infantry' end, getVelocity = function() return { x = 0, y = 0, z = 0 } end, isActive = function() return o.attivo end, getName = function() return u.name end, getTypeName = function() return u.type end, getPoint = dove, getLife = function() return 1 end, getLife0 = function() return 1 end }
        end
        o.api = { isExist = function() return o.vivo end, destroy = function() o.vivo, o.su = false, nil end, getID = function() return o.id end, getName = function() return o.nome end, getSize = function() return #o.uomini end, getUnits = function() local r = {}; for i, m in ipairs(o.uomini) do r[i] = U[m.nome] end return r end,
            embarking = function(_, id) assert(id == 77); prog[#prog + 1] = { function() o.su = 'OV10TEST' end, nil, W.t + 10 } end }
        return o
    end
    local function lancia(o, p) o.su, o.attivo = nil, true; for i, m in ipairs(o.uomini) do m.via = { t = W.t, x = p.x - 5 * i, y = p.y, z = p.z } end end
    local mezzi = { OV10TEST = nave }
    local function controlla() return { pushTask = function(_, c) assert(type(c.id) == 'string' and c.params); if su then for _, o in pairs(G) do for _, i in ipairs(c.params.groupsOnBoard or c.params.groupsForEmbarking) do if i == o.id and o.su then lancia(o, mezzi[o.su]:getPoint()) end end end end end } end
    local function mezzo(n, id, dove)
        return { isExist = function() return true end, getObjectID = function() return id end, getName = function() return n end, getTypeName = function() return n end, getPoint = dove, getVelocity = function() return { x = 30, y = 0, z = 0 } end, getLife = function() return 1 end, getLife0 = function() return 1 end,
            checkOpenRamp = function() return true end, openRamp = function() end, markDisembarkingTask = function() end, getDrawArgumentValue = function() return 1 end, getGroup = function() return { getController = controlla, getID = function() return 7 end } end, getController = controlla, getID = function() return id end,
            getDescentOnBoard = function() local c = 0; for _, o in pairs(G) do if o.su == n then c = c + #o.uomini end end return c, 0 end,
            disembarking = function(_, k) for _, o in pairs(G) do if o.id == k and o.su == n then local p = dove(); if su or p.y < 25 then lancia(o, p) end end end end }
    end
    local bordo = nave.getDescentOnBoard
    for k, f in pairs(mezzo('OV10TEST', 77, nave.getPoint)) do if k ~= 'getVelocity' and k ~= 'getLife' and k ~= 'getLife0' and k ~= 'getTypeName' and k ~= 'getDrawArgumentValue' then nave[k] = f end end
    local ia, carichi = {}, 0
    for _, p in ipairs(mission.coalition.blue.country) do
        for _, g in ipairs(p.vehicle and p.vehicle.group or {}) do gruppo(g, g.lateActivation) end
        for _, k in ipairs({ 'plane', 'helicopter' }) do for _, g in ipairs(p[k] and p[k].group or {}) do
            if g.name ~= 'OV10TEST' then
                local r, u = g.route.points, g.units[1]; local a, b = r[1], r[#r]; local dx, dz = b.x - a.x, b.y - a.y; local L = math.sqrt(dx * dx + dz * dz)
                local function dove() local s = a.speed * W.t; local alt = k == 'helicopter' and math.min(20 + 4 * W.t, 20 + r[#r].alt) or a.alt; return { x = a.x + dx / L * s, y = alt, z = a.y + dz / L * s } end
                mezzi[g.name] = mezzo(g.name, 1000 + u.unitId, dove); ia[#ia + 1] = { g = g, u = u, r = r, dove = dove }
            else for _ in pairs(g.units[1].payload.pylons) do carichi = carichi + 1 end end
        end end
    end
    for _, q in ipairs(ia) do
        local c = q.r[1].task.params.tasks[1]; if c and c.id == 'Embarking' then for _, o in pairs(G) do if o.id == c.params.groupsForEmbarking[1] then o.su = q.g.name end end end
        c = q.r[2].task.params.tasks[1]; if c and c.id == 'ParatroopersDrop' and (su or q.u.type == 'C-17A') then local v = q.r[1].speed; local t = math.sqrt((c.params.x - q.r[1].x) ^ 2 + (c.params.y - q.r[1].y) ^ 2) / v
            prog[#prog + 1] = { function() for _, o in pairs(G) do if o.id == c.params.groupsOnBoard[1] then lancia(o, q.dove()) end end end, nil, t } end
    end
    -- carichi sganciabili: ogni pressione del pulsante ne lascia uno; caduta libera 2 s, poi paracadute. LANCIO = 'caduta': non si apre
    local n, manda = 0, Export.LoSetCommand
    if carichi > 0 then Export.LoSetCommand = function(c, v) manda(c, v); if c == 10023 and n < carichi then
        n = n + 1; local i, l = n, { t = W.t, x = M.x, y = M.y - 1, z = M.z }
        local function dove() if LANCIO == 'caduta' then return { x = l.x, y = l.y - 50 * (W.t - l.t), z = l.z } end return scende(l) end
        W.ascolto_tutti({ id = 1, initiator = nave, weapon = { isExist = function() local p = dove(); return p.y > 20 end, getPoint = dove, getTypeName = function() return 'OV10_PARA_' .. i end, getName = function() return 'arma' end } })
    end end end
    nave.getCountry = function() return 2 end
    local ascolti = {}; ME.world.addEventHandler = function(h) ascolti[#ascolti + 1] = h; W.ascolto = ascolti[1] end; ME.world.event.S_EVENT_SHOT = 1; W.ascolto_tutti = function(e) for _, h in ipairs(ascolti) do h:onEvent(e) end end
    ME.Unit.getByName = function(k) return mezzi[k] or U[k] end; ME.Group.getByName = function(k) return G[k] and G[k].api or k ~= 'OV10TEST' and mezzi[k] or nil end; ME.Group.Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND = 2 }
    ME.coalition.getDescentsOnBoard = function(id) local r = {}; for k, m in pairs(mezzi) do if m:getObjectID() == id then for _, o in pairs(G) do if o.su == k then r[#r + 1] = o.api end end end end return r end
    ME.coalition.getAllDescents = function(id) assert(id == 77); local r = {}; for _, o in pairs(G) do if o.nome == 'TRUPPE' or o.nome == 'PARA_AKS' then r[#r + 1] = o.api end end return r end
    -- lo script della mod: uomini e aereo d'appoggio creati in volo. LANCIO: '' = l'appoggio lancia; 'muto' = vola e non lancia; 'tipo' = DCS non conosce l'aereo; 'rifiuta' = DCS non crea il gruppo a terra; 'orbo' = in piu' la missione non legge gli argomenti dell'aereo
    local nuovi, muto = 900, LANCIO == 'muto'
    ME.coalition.addGroup = function(p, c, g)
        assert(p == 2 and g.units[1].x and g.route.points[1].x); nuovi = nuovi + 1
        if c == 2 and LANCIO == 'rifiuta' and not g.lateActivation then return end
        if c == 2 then gruppo({ groupId = nuovi, name = g.name, units = g.units }, g.lateActivation) return end
        assert(c == 0); if LANCIO == 'tipo' then return end
        local a, b, t0, vivo = g.route.points[1], g.route.points[2], W.t, true; local dx, dz = b.x - a.x, b.y - a.y; local L = math.sqrt(dx * dx + dz * dz)
        local m = mezzo(g.name, 2000 + nuovi, function() local s = a.speed * (W.t - t0); return { x = a.x + dx / L * s, y = a.alt, z = a.y + dz / L * s } end); mezzi[g.name] = m
        m.isExist = function() return vivo end; m.destroy = function() vivo = false; mezzi[g.name] = nil end; m.getUnits = function() return { m } end
        local d = a.task.params.tasks[1].params; local t = math.sqrt((d.x - a.x) ^ 2 + (d.y - a.y) ^ 2) / a.speed
        prog[#prog + 1] = { function() if vivo and not muto then for _, i in ipairs(d.groupsOnBoard) do for _, o in pairs(G) do if o.id == i and o.vivo then lancia(o, m.getPoint()) end end end end end, nil, W.t + t }
    end
    ME.coalition.getGroups = function(_, cat) local r = {}; if cat ~= 0 and cat ~= 1 then for _, o in pairs(G) do r[#r + 1] = o.api end end if cat ~= 1 and cat ~= 2 then for k, m in pairs(mezzi) do if k ~= 'OV10TEST' and m.getUnits then r[#r + 1] = m end end end return r end
    ME.coalition.getPlayers = function(l) return l == 2 and { nave } or {} end; ME.missionCommands = { addSubMenuForGroup = function() return {} end, addCommandForGroup = function() end, removeItemForGroup = function() end }
    ME._G, ME.rawget, ME.tonumber, ME.assert, ME.error, ME.setmetatable = ME, rawget, tonumber, assert, error, setmetatable
    local peso = 0; ME.trigger.action.outTextForGroup = function() end; ME.trigger.action.setUnitInternalCargo = function(n, kg) assert(n == 'OV10TEST'); peso = kg end
    nave.getCoalition = function() return 2 end; nave.inAir = function() return M.y > 24 end; if LANCIO == 'orbo' then nave.getDrawArgumentValue = function(_, n) return n == 437 and M.a437 > .5 and 1 or 0 end end
    ME.land.getSurfaceType = function() return 1 end; ME.atmosphere = { getWind = function() return { x = wn, y = 0, z = we } end }
    W.bordo_finto = function() local c = 0; for _, o in pairs(G) do if o.su == 'OV10TEST' then c = c + #o.uomini end end return c + carichi - n + peso / 90 end
end
-- poligono (arm_*): armi, bersagli e danno FINTI, solo per far girare poligono.lua, il gancio e effetti.py. Le armi cadono con forza e resistenza inventate, il danno arriva fino a 8 kg^(1/3) metri:
-- nessuno di questi numeri dice qualcosa di DCS. LANCIO = 'niente': i sottomunizionamenti non si vedono, deve partire il ripiego
local function poligono_finto()
    local SPECIE = { ['{BCE4E030-38E9-423E-98ED-24BE3DA87C32}'] = { 'Mk_82', 1, 1e-5, 118, 3 }, ['{90321C8E-7ED1-47D4-A160-E074D5ABD902}'] = { 'Mk_81', 1, 1e-5, 61, 3 }, ['{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}'] = { 'HYDRA_70_M151', 7, 3e-4, 1.4, 2, spinta = 600 },
        ['{4F977A2A-CD25-44df-90EF-164BFA2AE72F}'] = { 'HYDRA_70_M156', 7, 3e-4, .1, 2, spinta = 600 }, ['{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}'] = { 'Zuni_127', 4, 2e-4, 5.7, 2, spinta = 500 }, ['{OV10_LAU10_WP}'] = { 'OV10_ZUNI_MK34', 4, 2e-4, .1, 2, spinta = 500 },
        ['{OV10_CBU55}'] = { 'OV10_CBU_55', 1, 1e-5, 0, 3, apre = 1, figli = { 3, 'OV10_BLU_73', 7.6e-3, 65 } }, ['{647C5F26-BDD1-41e6-A371-8DE1E4CC0E94}'] = { 'HYDRA_70_M257', 7, 3e-4, 0, 2, spinta = 600, apre = 10.1, figli = { 1, 'M257_candela', .4, 0 } },
        ['{CAE48299-A294-4bad-8EE6-89EFC5DCDF00}'] = { 'LUU_2B', 8, .4, 0, 3 }, ['{OV10_AIM9L}'] = { 'AIM-9L', 1, 0, 9, 1 }, ['{AIM-9M-ON-ADAPTER}'] = { 'AIM-9M', 1, 0, 9, 1 }, ['{OV10_SUU11}'] = { 'M_134' }, ['{OV10_GPU2A}'] = { 'M_61' } }
    local U, GR, vive, staz, stato, serie, ascolti = {}, {}, {}, {}, {}, 1, {}
    local function evento(e) for _, h in ipairs(ascolti) do h:onEvent(e) end end
    for _, p in ipairs(mission.coalition.blue.country) do for _, g in ipairs(p.plane and p.plane.group or {}) do if g.name == 'OV10TEST' then for i, q in pairs(g.units[1].payload.pylons) do local s = SPECIE[q.CLSID]; staz[i] = { s = s, n = s and s[2] or 0 } end end end end
    local function oggetto(n, tipo, x, z, v0) local o = { x = x, z = z, v = v0 }; U[n] = o
        o.api = { isExist = function() return o.v > 0 end, getName = function() return n end, getTypeName = function() return tipo end, getLife = function() return o.v end, getLife0 = function() return v0 end, getPoint = function() if o.dove then return o.dove() end return { x = o.x, y = 20, z = o.z } end, destroy = function() U[n] = nil; o.v = 0 end } end
    for _, p in ipairs(mission.coalition.red.country) do for _, g in ipairs(p.plane and p.plane.group or {}) do local a, b = g.route.points[1], g.route.points[2]; oggetto(g.name, g.units[1].type, 0, 0, 20)
        local L = math.sqrt((b.x - a.x) ^ 2 + (b.y - a.y) ^ 2); U[g.name].dove = function() local s = a.speed * W.t / L; return { x = a.x + (b.x - a.x) * s, y = a.alt, z = a.y + (b.y - a.y) * s } end
        Export.LoGetWorldObjects = function() local o = U[g.name]; return o and o.v > 0 and { { UnitName = g.name, Position = o.dove() } } or {} end end end
    local function danno(p, kg, arma) if kg <= 0 then return end; local R = 8 * kg ^ (1 / 3)
        for n, o in pairs(U) do local q = o.api.getPoint(); local x = math.sqrt((q.x - p.x) ^ 2 + (q.y - p.y) ^ 2 + (q.z - p.z) ^ 2); if x < R and o.v > 0 then o.v = o.v - 40 * (1 - x / R); if o.v < 0 then o.v = 0 end; evento({ id = 2, initiator = nave, target = o.api, weapon_name = arma }) end end end
    local function arma(s, p, v)
        serie = serie + 1; local w = { p = p, v = v, t = W.t, t0 = W.t, k = s[3] }; local id = 'w' .. serie
        local function avanza()
            while not w.via and w.t < W.t do local h = .01; local q = math.sqrt(w.v.x ^ 2 + w.v.y ^ 2 + w.v.z ^ 2); local a = (s.spinta and w.t - w.t0 < 1.1 and s.spinta / q or 0) - w.k * q; w.t = w.t + h
                if s[5] == 1 then local o = U.BERSAGLIO_IA; local c = o and o.v > 0 and o.dove(); if not c then w.via = true; break end; local x, y, z = c.x - w.p.x, c.y - w.p.y, c.z - w.p.z; local L = math.sqrt(x * x + y * y + z * z); w.v = { x = x / L * 600, y = y / L * 600, z = z / L * 600 }; if L < 8 then w.via = true; danno(w.p, s[4], s[1]) end
                else w.v = { x = w.v.x * (1 + a * h), y = w.v.y * (1 + a * h) - 9.81 * h, z = w.v.z * (1 + a * h) } end
                w.p = { x = w.p.x + w.v.x * h, y = w.p.y + w.v.y * h, z = w.p.z + w.v.z * h }
                if s.apre and w.t - w.t0 >= s.apre then w.via = true; if LANCIO ~= 'niente' then for i = 1, s.figli[1] do arma({ s.figli[2], 1, s.figli[3], s.figli[4], 3 }, { x = w.p.x + 8 * i, y = w.p.y, z = w.p.z + 6 * i }, w.v) end end
                elseif w.p.y <= 20 then w.via = true; danno(w.p, s[4], s[1]) end end
            return not w.via
        end
        w.api = { id_ = serie, isExist = avanza, getName = function() return id end, getTypeName = function() return s[1] end, getPoint = function() assert(avanza(), "Object doesn't exist"); return w.p end, getVelocity = function() assert(avanza(), "Object doesn't exist"); return w.v end,
            getDesc = function() return { category = s[5], typeName = s[1], warhead = { type = 1, explosiveMass = s[4] } } end }
        vive[#vive + 1] = w; return w.api
    end
    local function raffica(nome, n)                      -- n colpi attorno al punto dove guarda il muso: 4 m di lato e 30 lungo la rotta, a caso
        local L = (M.y - 20) / math.max(.02, -M.ax.y)
        for _ = 1, n do local x, z = M.x + M.ax.x * L + 4 * (math.random() + math.random() - 1), M.z + M.ax.z * L + 60 * (math.random() + math.random() - 1); for _, o in pairs(U) do if math.abs(o.x - x) < 1.8 and math.abs(o.z - z) < 10 then evento({ id = 2, initiator = nave, target = o.api, weapon_name = nome }); break end end end
    end
    local LEVA, premuto, manda = { [3239] = 6, [3240] = 1, [3241] = 2, [3242] = 3, [3243] = 4, [3244] = 5, [3245] = 7 }, {}, Export.LoSetCommand
    dev[1] = { performClickableAction = function(_, c, v) if LEVA[c] then stato[LEVA[c]] = v end; W.arg[c - 3000] = v end }
    Export.LoGetAltitude = function() return 20 end
    Export.LoSetCommand = function(c, v) manda(c, v)
        if c == 10021 or c == 10022 then premuto.M_60 = c == 10021 and 40 or nil elseif c == 10024 then premuto.M_134, premuto.M_61 = nil, nil
        elseif c == 10023 and W.arg[233] == 1 then for i, q in pairs(staz) do if (stato[i] or 0) ~= 0 and q.s then
            if not q.s[2] then premuto[q.s[1]] = q.s[1] == 'M_61' and 12 or 90 elseif q.n > 0 then q.n = q.n - 1; evento({ id = 1, initiator = nave, weapon = arma(q.s, { x = M.x, y = M.y - 1, z = M.z }, { x = M.tas * M.ax.x, y = M.vs, z = M.tas * M.ax.z }) }) end end end end
    end
    prog[#prog + 1] = { function(_, t) for n, k in pairs(premuto) do raffica(n, k / 5) end return t + .2 end, nil, 1 }
    nave.getAmmo = function() local r = {}; for _, q in pairs(staz) do if q.s then r[#r + 1] = { count = q.n, desc = { typeName = 'weapons.finta.' .. q.s[1], warhead = { type = 1, explosiveMass = q.s[4] } } } end end return r end
    ME.unpack, ME.Object, ME.StaticObject = unpack, { Category = { UNIT = 1, WEAPON = 2, STATIC = 3 } }, { getByName = function(n) return U[n] and U[n].api end }
    ME.world.event.S_EVENT_SHOT, ME.world.VolumeType = 1, { SEGMENT = 0, BOX = 1, SPHERE = 2 }; ME.world.addEventHandler = function(h) ascolti[#ascolti + 1] = h; W.ascolto = ascolti[1] end
    ME.world.searchObjects = function(c, vol, f) assert(c == 2 and vol.id == 2); for _, w in ipairs(vive) do if w.api.isExist() then local p = vol.params.point; if (p.x - w.p.x) ^ 2 + (p.y - w.p.y) ^ 2 + (p.z - w.p.z) ^ 2 < vol.params.radius ^ 2 then f(w.api) end end end end
    ME.land.getIP = function(p, d, L) if d.y >= 0 then return nil end; local s = (p.y - 20) / -d.y; if s <= L then return { x = p.x + d.x * s, y = 20, z = p.z + d.z * s } end end
    ME.trigger.action.explosion = function(p, kg) assert(kg > 0); danno(p, kg, nil) end
    ME.Group = { Category = { GROUND = 2 }, getByName = function(n) return GR[n] end }; ME.Unit.getByName = function(n) return n == 'OV10TEST' and nave or U[n] and U[n].api end
    ME.coalition.addGroup = function(p, c, g) assert(p == 80 and c == 2 and g.route.points[1].x); for _, u in ipairs(g.units) do assert(not U[u.name], u.name); oggetto(u.name, u.type, u.x, u.y, ({ ['Soldier M4'] = 1, ['Ural-375'] = 4, ['BTR-80'] = 10 })[u.type] or 30) end
        local nata = W.t; GR[g.name] = { isExist = function() return GR[g.name] ~= nil end, destroy = function() for _, u in ipairs(g.units) do U[u.name] = nil end; GR[g.name] = nil end, getController = function() assert(W.t > nata + .5, 'controllore toccato troppo presto: DCS puo\' cadere'); return { setOnOff = function() end } end } end
    ME.coalition.addStaticObject = function(p, o) assert(p == 80 and o.shape_name and o.category and not U[o.name]); oggetto(o.name, o.type, o.x, o.y, 25) end
end
function parte(script) if script:find('["tipo"] = "segui"', 1, true) then uomini_finti() end if script:find('["poligono"] = ', 1, true) then poligono_finto() end cb.onMissionLoadBegin(); cb.onMissionLoadEnd(); W.pausa = true; W.sblocco = W.os + 1; local f = assert(loadstring(script)); setfenv(f, ME); W.script = f; cb.onSimulationStart() end
function fotogramma()
    if W.script and W.t >= 1 then W.script(); W.script = nil end
    if SCRIPT2 and W.t >= 2 then local f = assert(loadstring(SCRIPT2)); SCRIPT2 = nil; setfenv(f, ME); f() end      -- lo script della mod, come nel trigger della missione
    for i = #prog, 1, -1 do local p = prog[i]; if W.t >= p[3] then local n = p[1](p[2], W.t); if n then p[3] = n else table.remove(prog, i) end end end
    cb.onSimulationFrame(); giro(); if W.bordo_finto then W.bordo = W.bordo_finto() end
    local r = table.concat(W.cmd, ';') .. '|' .. table.concat(W.scoppi, ';') .. '|' .. (W.pausa and 1 or 0) .. '|' .. (W.ferma and 1 or 0) .. '|' .. table.concat(W.leve, ';') .. '|' .. W.bordo; W.cmd, W.scoppi, W.leve = {}, {}, {}; return r
end
function schiantato() W.morto = true; if W.ascolto then W.ascolto:onEvent({ id = 5, initiator = nave }) end end
function fermata() cb.onSimulationStop() end
"""
POSTI = {11: (1.5, 0, -2.2), 12: (1.5, 0, 2.2), 23: (.5, .6, -4.4), 24: (.5, .6, 4.4), 55: (-6.5, 1.8, 0), 56: (-4, 0, -2.2), 57: (-4, 0, 2.2), 82: (-.5, -.5, 0), 3: (2.5, 0, 0)}    # centri a occhio: solo per far arrivare qualche cella

# Suolo del finto DCS, come fm/test/sim.h: piano a 20 m, molle e freni di Suspension.lua, gambe di OV-10D.lua. MISURATO in DCS [a_terra/ov10_fm_debug.log, 27/12]: il punto
# di contatto avanza di 0.25 m allo schiacciamento statico (0.317), carico fermo 7.1 kN davanti e 21.8 per gamba dietro. STIMA: aderenza laterale piena a 6 gradi di deriva,
# ruota bloccata quando il freno chiede piu' dell'attrito statico (allora vale quello di strisciamento), niente effetto delle raffiche ne' vento piu' debole vicino al suolo
QUOTA = 20.0
def gambe():
    nudo = lambda f: re.sub(r"--[^\n]*", "", (RAD / "mod/OV-10D" / f).read_text(encoding="utf-8", errors="replace")); S, O = nudo("Suspension.lua"), nudo("OV-10D.lua"); out = []
    num = lambda t, n, d=None: float(m[1]) if (m := re.search(rf"\b{n}\s*=\s*(-?[\d.]+(?:e-?\d+)?)", t)) else d
    for i, b in enumerate(S[S.index("OV10D_suspension"):].split("wheel{")[1:4]):
        x, y, z = (float(q) for q in re.search(r"\b" + ("main" if i else "nose") + r"_gear_pos\s*=\s*\{([^}]*)\}", O)[1].split(",")[:3])
        out.append(dict(p=(x, y, (0, -1, 1)[i] * z), corsa=num(b, "stroke"), k=num(b, "spring"), n=num(b, "rate"), f0=num(b, "preload"), rid=num(b, "reduce"), giu=num(b, "damper"), su=num(b, "back"), freno=num(b, "brake", 0.0) / num(b, "radius")))
    return out
ROTOLA, STATICO, STRISCIA = (float(re.search(rf"wheel_{n}_friction_factor\s*=\s*([\d.]+)", (RAD / "mod/OV-10D/Suspension.lua").read_text(encoding="utf-8", errors="replace"))[1]) for n in ("roll", "static", "glide"))
PANCIA = ((5.16, -1.25, 0.0), (-.8, -.95, -.99), (-.8, -.95, .99))      # torretta e sponsoni [ov10d_exterior.blend]; molla 4e6 N/m, smorzamento 4e4 e attrito 0.5: STIMA, solo per avere un aereo che striscia
class Nuvole(C.Structure): _fields_ = [("density", C.c_float), ("precipation", C.c_float)]                              # atmo_clouds_and_precipation
class Susp(C.Structure): _fields_ = [("f", D * 3), ("p", D * 3), ("i", D), ("c", D), ("v", D)]                           # ed_fm_suspension_info

class Evento(C.Structure): _fields_ = [("tipo", C.c_uint), ("testo", C.c_char * 512), ("p", C.c_float * 16)]          # ed_fm_simulation_event, wHumanCustomPhysicsAPI.h

class Cabina:
    """SYSTEMS e NAVCOM veri (Systems/systems.lua, navcom.lua) su tools/cockpit_stub.lua, unito alla DLL dal finto CockpitBase.dll di fm/test.ps1: come fm/test/cold_start.py"""
    LEVE = {136: "COND_L", 137: "COND_R", 226: "FUEL_SOV_L", 222: "FLAP", 130: "GEAR", 289: "COMP_SLAVE", 343: "COMP_SET", 347: "LOCK_FL", 348: "LOCK_FR", 349: "LOCK_RL", 350: "LOCK_RR", 265: "WIPER", 266: "WIPER_FAST"}; STRUMENTI = {106: "HSI", 123: "BDHI_2", 354: "STBY_COMP", 409: "COMP_ANN", 110: "TQ_L", 111: "TQ_R", 139: "TRIM_E"}
    RADIO = {9: "UHF", 10: "FM1", 11: "FM2", 12: "HF"}                # accese se lo dice OV10_<nome>_ON, sintonizzate dai pannelli veri; che DCS dia loro corrente e risponda NON si prova qui
    def __init__(s, cb, nascita, wow, armi=False):
        s.cb, s.L, s.t, s.presi = cb, Lua(), 0.0, {}; cb.fake_get.restype = D
        s.L(f"R=[[{DCS.as_posix()}/]] M=[[{(RAD / 'mod/OV-10D').as_posix()}/]] S=M..'Cockpit/Scripts/'"); banco = (RAD / "tools/cockpit_stub.lua").read_text(encoding="utf-8")
        assert banco.count("n == 9 and world.radio_dev or nil") == 1; s.L(banco.replace("n == 9 and world.radio_dev or nil", "world.sets[n]"))
        s.L("world.sets = {} for _, n in ipairs({ %s }) do local r = { hz = 0, mod = 0 } world.sets[n] = r r.set_frequency = function(_, x) r.hz = x end r.set_modulation = function(_, x) r.mod = x end r.is_on = function() return false end end" % ", ".join(map(str, s.RADIO)))
        s.leve = s.LEVE | {int(a): n for a, n in re.findall(r'\{ (\d+), "(\w+)", "NAV"', (RAD / "mod/OV-10D/Cockpit/Scripts/controls.lua").read_text(encoding="utf-8")) if 316 <= int(a) <= 324 or int(a) >= 500}
        s.L(f"world.wow = {wow} for c = 3001, 3999 do elements_ok[c] = true end world.magvar = 5.2 SYS = device('SYS', 'Systems/systems.lua', '{nascita}') NAV = device('NAV', 'Systems/navcom.lua', '{nascita}')"); s.armi = armi
        if armi: s.L(f"WPN = device('WPN', 'Systems/weapon_system.lua', '{nascita}', 'weapon') param.OV10_BUS_BAT = param.OV10_BUS_BAT or 0")      # luci di lancio. La barra va chiesta subito: qui un parametro della DLL arriva solo un giro dopo la prima richiesta, in DCS no
        s.passo(0)
    def tasto(s, c): s.L(f"for _, q in ipairs(listeners) do if q.keys[{c}] then q.env.SetCommand({c}, 1) end end"); s.manda()
    def leva(s, c, v): s.L(f"for _, q in ipairs({{ SYS, NAV }}) do q.env.GetSelf():performClickableAction({c}, {v}) end"); s.manda()
    def manda(s):                                          # subito: altrimenti il giro dopo rimette i valori vecchi letti dalla DLL
        for x in s.L("local t = {} for k, v in pairs(param) do if type(v) == 'number' then t[#t + 1] = k .. '=' .. string.format('%.17g', v) end end return table.concat(t, ' ')").split(): n, v = x.split("="); s.presi[n] = float(v); s.cb.fake_set(n.encode(), D(float(v)))
    def passo(s, t, prua=0.0):                                       # 20 volte al secondo: i parametri della Lua alla DLL e quelli della DLL alla Lua
        if t < s.t: return
        s.t = t + .05
        s.L(" ".join(f"param['{n}']={v!r}" for n in s.presi for v in [s.cb.fake_get(n.encode())] if v == v) + f" world.hdg = {prua!r} run_for(0.05, SYS, NAV{', WPN' if s.armi else ''})")
        s.manda()
    def radio(s):
        v = [x.split("/") for x in s.L("local t = {} for n, r in pairs(world.sets) do t[#t + 1] = string.format('%d/%.0f/%d', n, r.hz, r.mod) end return table.concat(t, ' ')").split()]
        return " ".join(f"W.radio[{n}]={{{'true' if s.presi.get(f'OV10_{s.RADIO[int(n)]}_ON') else 'false'},{hz},{mod}}}" for n, hz, mod in v)
    def argomenti(s): return " ".join(f"W.arg[{a}]={s.presi.get('OV10_SW_' + n, 0.0)!r}" for a, n in s.leve.items()) + " " + s.radio() + " " + " ".join(f"W.arg[{a}]={s.cb.fake_get(('OV10_' + n).encode())!r}" for a, n in s.STRUMENTI.items())

class Finto:
    """un avvio di DCS: legge la consegna in SAVED e gioca fino a exitProcess. L'aereo e' la DLL vera piu' un corpo rigido (inerzie di entry.lua senza il prodotto Ixz)."""
    def __init__(s, saved, dll, via="menu", verso=1, abitacolo=False, riga=None, cb=None, lancio=""):
        s.saved, s.via, s.riga, s.verso = pathlib.Path(saved), via, riga, verso; (s.saved / "Logs").mkdir(parents=True, exist_ok=True)
        s.L = Lua(); s.L(f"SAVED = [[{s.saved.as_posix()}/]] VIA = '{via}' VERSO = {verso} ABITACOLO = {str(abitacolo).lower()} LANCIO = '{lancio}'"); s.L(FINTO); s.dll, s.cb, s.cab = dll, cb, None
    def c(s, n, *a): getattr(s.dll, "ed_fm_" + n)(*[D(x) if isinstance(x, float) else x for x in a])
    def leggi(s, n, *a): f = getattr(s.dll, "ed_fm_" + n); f.restype = D; return f(*a)
    def giro(s, f): return s.L(f)
    def gioca(s, gancio):
        s.L("W.sblocco = 0"); s.L(gancio, "=ov10_autotest.lua"); miz, orologio = s.riga, 0.0
        while not miz:
            orologio += .5; s.L(f"W.os = {orologio} menu()"); miz = s.L("return W.carica or ''")
            if s.L("return W.esci and '1' or ''"): return "uscito dal menu"
            if orologio > 200: return "mai partito"
        z = zipfile.ZipFile(miz); s.script = z.read("l10n/DEFAULT/ov10_missione.lua").decode("utf-8")
        s.L(z.read("mission").decode("utf-8"))
        w = [float(x) for x in s.L("local w = mission.weather.wind.atGround return w.speed .. ' ' .. w.dir").split()]; s.vento = (w[0] * math.cos(math.radians(w[1])), 0.0, w[0] * math.sin(math.radians(w[1])))      # dir = dove va [Scripts/utils_common.lua, windToStr]
        p = s.L("""for _, g in ipairs(mission.coalition.blue.country[1].plane.group) do local u, q = g.units[1], g.route.points[1]; local v = ''; for k, a in pairs(mission.failures) do v = v .. ' ' .. k .. ' ' .. (a.hh * 3600 + a.mm * 60) end
                   return table.concat({ u.x, u.y, u.alt, u.speed, u.heading, u.payload.fuel, q.type, v }, '|') end""").split("|")
        n = list(map(float, p[:6])); terra = p[6] == "TakeOff"
        if terra: n[0], n[1], n[4] = *bm.SOGLIA, math.radians(bm.PRUA_PISTA)                      # DCS lo sposta in testa alla pista, qualunque cosa dica la missione
        s.pioggia = .55 if s.L("return mission.weather.clouds.preset or ''").startswith("Rainy") else -1.0      # FINTO: che DCS vero mandi il dato, e su che scala, resta da vedere
        prop = s.L("for _, q in ipairs(mission.coalition.blue.country) do for _, g in ipairs(q.plane and q.plane.group or {}) do for _, u in ipairs(g.units) do local t = {} for k, v in pairs(u.AddPropAircraft or {}) do t[#t + 1] = k .. '=' .. (v == true and 1 or tonumber(v) or 0) end return table.concat(t, ' ') end end end return ''")
        for x in prop.split(): k, v = x.split("="); s.dll.ed_fm_set_property_numeric(k.encode(), C.c_float(float(v)))      # FINTO: che DCS vero la chiami, e con quali nomi, lo dice il registro di l_smontato
        q = [x for x in z.namelist() if x.startswith("l10n/DEFAULT/") and x.endswith(".lua") and not x.endswith("/ov10_missione.lua")]; s.armi = bool(q)
        if q: s.L(f"SCRIPT2 = [==[{z.read(q[0]).decode('utf-8')}]==]")
        s.nasce(*n, terra); w = p[7].split(); avarie = sorted((float(t), n) for n, t in zip(w[::2], w[1::2]))
        s.L(f"SCRIPT = [==[{s.script}]==]"); s.misure(); s.L(f"W.os = {orologio} parte(SCRIPT)")
        dt, n, pausa, stop = .02, 0, True, False
        while orologio < 900:
            orologio += dt; s.misure(); s.L(f"W.os = {orologio:.3f} W.t = {s.t:.4f}")
            cmd, sc, pausa, ferma, leve, bordo = s.L("return fotogramma()").split("|"); s.m += 90 * (float(bordo) - s.bordo); s.bordo = float(bordo)       # 90 kg a testa, visti in DCS il 27/12
            for x in filter(None, cmd.split(";")): a, v = x.split(); s.c("set_command", int(a), C.c_float(float(v))); (s.cab and not 2000 < int(a) < 3000) and s.cab.tasto(int(a))
            for x in filter(None, leve.split(";")): s.cab and s.cab.leva(*x.split())
            if s.armi and s.cab: s.cab.L(f"world.ias = {s.V * math.sqrt(s.rho / 1.225) * 1.94384!r} world.wow = {int(sum(s.cx) > 0)}")
            if s.cab and pausa != "1": s.cab.passo(s.t, s.pru); s.L(s.cab.argomenti())
            for x in filter(None, sc.split(";")): s.scoppio(*map(float, x.split()))
            while avarie and s.t >= avarie[0][0]: s.c("on_planned_failure", avarie.pop(0)[1].encode())
            if ferma == "1": break
            if pausa != "1": s.passo(dt / 2); s.passo(dt / 2)
        s.L("fermata()"); s.c("release")
        if s.cab: s.L(f"for r in ([==[{s.cab.L('local t = {} for _, c in ipairs(calls) do if c:find("^log ") then t[#t + 1] = c end end return table.concat(t, string.char(10))')}]==]):gmatch('[^\\n]+') do W.log[#W.log + 1] = r end")
        for _ in range(20): orologio += .5; s.L(f"W.os = {orologio} menu()")
        (s.saved / "Logs/dcs.log").write_text(s.L("for i, v in ipairs(W.log) do W.log[i] = '2026-01-01 00:00:00.000 INFO    SCRIPTING (Main): ' .. v end return table.concat(W.log, '\\n')") + "\n", encoding="utf-8")
        d = s.saved / "ScreenShots"; d.mkdir(exist_ok=True)
        for f in s.L("return table.concat(W.foto, '|')").split("|"): f and (d / (f + ".png")).write_bytes(b"finta")
        return "uscito" if s.L("return W.esci and '1' or ''") else "non esce"
    def nasce(s, x, z, y, v, h, fuel, terra):
        s.dll.ed_fm_pop_simulation_event.restype = C.c_bool; s.t, s.terra, s.morto, s.schianto = 0.0, terra, False, False; s.g, s.cx, s.blocchi = gambe(), [0.0] * 3, 0; s.x, s.y, s.z = x, QUOTA + 1.9 if terra else y, z; a = 0 if terra else math.radians(3)
        c, q, k, j = math.cos(h), math.sin(h), math.cos(a), math.sin(a); s.R = [[k * c, -j * c, -q], [j, k, 0.0], [k * q, -j * q, c]]     # colonne: avanti, alto, destra
        s.v, s.w, s.acc = [v * k, -v * j, 0.0], [0.0] * 3, [0.0, 9.81, 0.0]; s.v = s.v if terra else [s.v[k] + sum(s.R[i][k] * s.vento[i] for i in range(3)) for k in range(3)]; s.bordo, s.m, s.cg = 0, 4560.0, [.032, .045, 0.0]; s.vita = 1.0; s.celle = {}
        s.mondo(); s.c("set_internal_fuel", fuel); s.c("hot_start" if terra else "hot_start_in_air"); s.massa()
        if s.cb: s.cab = Cabina(s.cb, "GROUND_HOT" if terra else "AIR_HOT", int(terra), s.armi)
    def massa(s):
        s.dll.ed_fm_change_mass.restype = C.c_bool
        for _ in range(50):
            q = [D() for _ in range(7)]
            if not s.dll.ed_fm_change_mass(*[C.byref(i) for i in q]): break
            s.m += q[0].value
        s.c("set_current_mass_state", s.m, *s.cg, 15500.0, 30500.0, 17500.0)
    def mondo(s):
        T = 288.15 - .0065 * s.y; p = 101325 * (T / 288.15) ** 5.2559; s.rho = p / 287.053 / T
        s.c("set_atmosphere", float(s.y), T, 20.05 * math.sqrt(T), s.rho, p, *s.vento); s.c("set_surface", QUOTA, QUOTA, 0, 0.0, 1.0, 0.0); s.dll.ed_fm_set_clouds_density(C.byref(Nuvole(0.0, s.pioggia)))
        R, v = s.R, s.v; b = [sum(R[i][k] * s.vento[i] for i in range(3)) for k in range(3)]; a = [v[k] - b[k] for k in range(3)]      # b, a: vento e velocita' all'aria negli assi dell'aereo
        s.V = math.sqrt(sum(i * i for i in a)); s.al = math.atan2(-a[1], a[0]) if s.V > 1 else 0.0; s.be = math.asin(a[2] / s.V) if s.V > 1 else 0.0
        s.vw = [sum(R[i][k] * v[k] for k in range(3)) for i in range(3)]
        s.pru, s.bec, s.rol = math.atan2(R[2][0], R[0][0]) % (2 * math.pi), math.asin(max(-1, min(1, R[1][0]))), math.atan2(-R[1][2], R[1][1])
        s.c("set_current_state", 0.0, 0.0, 0.0, *s.vw, s.x, float(s.y), s.z, 0.0, 0.0, 0.0, *s.w, 0.0, 0.0, 0.0, 1.0)
        s.c("set_current_state_body_axis", *(s.acc[k] - 9.80665 * R[1][k] for k in range(3)), *map(float, v), *b, 0.0, 0.0, 0.0, *s.w, -s.pru, s.bec, s.rol, s.al, s.be)      # come DCS: imbardata antioraria
    def passo(s, dt):
        if s.schianto: s.t += dt; return                                   # DCS non chiama piu' la DLL dopo il CRASH
        s.mondo()
        Ft, Mt = s.suolo()
        s.c("simulate", dt); s.massa(); s.t += dt
        for _ in range(20):                                                # ED_FM: pop finche' torna vero; il danno chiesto dalla DLL le torna indietro come fa DCS (ov10_fm.cpp)
            e = Evento()
            if not s.dll.ed_fm_pop_simulation_event(C.byref(e)): break
            if e.tipo == 2 and 1 - e.p[1] < s.celle.get(int(e.p[0]), 1):              # misurato in DCS il 27/12: il numero e' il danno totale (1 - integrita') e vale il massimo
                s.celle[int(e.p[0])] = 1 - e.p[1]; s.c("on_damage", int(e.p[0]), round((1 - e.p[1]) * 252) / 252)
        if s.y - QUOTA < 4 and all(s.celle.get(c, 1) <= 0 for c in (3, 82)):      # il CRASH visto in DCS due volte su due il 27/12 con queste celle a zero a terra; che bastino loro e' DA PROVARE
            s.morto = s.schianto = True; s.L("schiantato()"); print(f"      schianto al tempo {s.t:.1f}")
        if s.morto: return
        F, P, M = [D() for _ in range(3)], [D() for _ in range(3)], [D() for _ in range(3)]
        s.dll.ed_fm_add_local_force(*[C.byref(i) for i in F + P]); s.dll.ed_fm_add_local_moment(*[C.byref(i) for i in M])
        F, r, M = [i.value for i in F], [P[i].value - s.cg[i] for i in range(3)], [i.value for i in M]
        M = [M[0] + r[1] * F[2] - r[2] * F[1], M[1] + r[2] * F[0] - r[0] * F[2], M[2] + r[0] * F[1] - r[1] * F[0]]
        F, M = [F[k] + Ft[k] for k in range(3)], [M[k] + Mt[k] for k in range(3)]
        I, w, v, R = (15500.0, 30500.0, 17500.0), s.w, s.v, s.R; s.acc = [i / s.m for i in F]
        a = [s.acc[k] - 9.80665 * R[1][k] for k in range(3)]; a = [a[0] - (w[1] * v[2] - w[2] * v[1]), a[1] - (w[2] * v[0] - w[0] * v[2]), a[2] - (w[0] * v[1] - w[1] * v[0])]
        s.w = [w[0] + dt * (M[0] - (I[2] - I[1]) * w[1] * w[2]) / I[0], w[1] + dt * (M[1] - (I[0] - I[2]) * w[2] * w[0]) / I[1], w[2] + dt * (M[2] - (I[1] - I[0]) * w[0] * w[1]) / I[2]]
        s.v = [v[k] + dt * a[k] for k in range(3)]; w = [i * dt for i in s.w]
        N = [[R[i][0] + R[i][1] * w[2] - R[i][2] * w[1], R[i][1] - R[i][0] * w[2] + R[i][2] * w[0], R[i][2] + R[i][0] * w[1] - R[i][1] * w[0]] for i in range(3)]
        for k in range(3):                                                 # Gram-Schmidt: la matrice resta ortonormale
            for j in range(k): q = sum(N[i][k] * N[i][j] for i in range(3)); [N[i].__setitem__(k, N[i][k] - q * N[i][j]) for i in range(3)]
            q = math.sqrt(sum(N[i][k] ** 2 for i in range(3))); [N[i].__setitem__(k, N[i][k] / q) for i in range(3)]
        s.R = N; s.x += s.vw[0] * dt; s.y += s.vw[1] * dt; s.z += s.vw[2] * dt
        punta = min(s.y + R[1][1] * .55 + z * R[1][2] * 6.09 for z in (-1, 1)) - QUOTA                    # wing_tip_pos di OV-10D.lua
        if (s.y < 20.5 or punta < 0) and not s.morto: s.morto = True; s.L("W.morto = true"); print(f"      caduto al tempo {s.t:.1f}")
    def suolo(s):
        """forza e momento delle tre ruote e della pancia negli assi dell'aereo; avvisa la DLL solo delle ruote che toccano, come fa DCS"""
        F, M, R = [0.0] * 3, [0.0] * 3, s.R; s.cx = [0.0] * 3
        if s.y - QUOTA > 4: return F, M
        for p in PANCIA:
            r = [p[k] - s.cg[k] for k in range(3)]; w = s.w; x = QUOTA - s.y - sum(R[1][k] * p[k] for k in range(3))
            if x <= 0: continue
            u = [s.v[0] + w[1] * r[2] - w[2] * r[1], s.v[1] + w[2] * r[0] - w[0] * r[2], s.v[2] + w[0] * r[1] - w[1] * r[0]]; u = [sum(R[k][j] * u[j] for j in range(3)) for k in range(3)]
            N = max(0.0, 4e6 * x - 4e4 * u[1]); t = math.hypot(u[0], u[2]); q = -.5 * N * min(t / .1, 1) / max(t, 1e-6)
            f = [sum(R[k][j] * (q * u[0], N, q * u[2])[k] for k in range(3)) for j in range(3)]; F = [F[k] + f[k] for k in range(3)]; M = [M[0] + r[1] * f[2] - r[2] * f[1], M[1] + r[2] * f[0] - r[0] * f[2], M[2] + r[0] * f[1] - r[1] * f[0]]
        if s.g_par(2002) < .99: return F, M
        for i, g in enumerate(s.g):
            alto = s.y - QUOTA + sum(R[1][k] * g["p"][k] for k in range(3)); x = -alto / max(R[1][1], .3)
            if x <= 0: continue
            r = [g["p"][0] + .25 * min(x / .317, 1) - s.cg[0], g["p"][1] + x - s.cg[1], g["p"][2] - s.cg[2]]; w = s.w
            u = [s.v[0] + w[1] * r[2] - w[2] * r[1], s.v[1] + w[2] * r[0] - w[0] * r[2], s.v[2] + w[0] * r[1] - w[1] * r[0]]; u = [sum(R[k][j] * u[j] for j in range(3)) for k in range(3)]      # velocita' del contatto nel mondo
            giu, y = -u[1] / max(R[1][1], .3), min(x, g["corsa"]); N = max(0.0, (g["f0"] + g["k"] * y ** g["n"]) * min(y / g["rid"], 1) + (g["giu"] if giu > 0 else g["su"]) * giu + 5e6 * max(0.0, x - g["corsa"]))
            h = s.pru - (s.g_par(2005) if i == 0 else 0.0); c, q = math.cos(h), math.sin(h); vl, vt = u[0] * c + u[2] * q, -u[0] * q + u[2] * c      # WHEEL_YAW della DLL: + = a sinistra
            freno = s.g_par(2001 + 10 * i) * g["freno"]; blocca = freno > STATICO * N and abs(vl) > 1; s.blocchi += blocca
            lato = -STATICO * N * max(-1, min(1, vt / (abs(vl) * .105 + .15))); lungo = -((STRISCIA * N if blocca else ROTOLA * N + freno)) * max(-1, min(1, vl / .1))
            tetto = (STRISCIA if blocca else STATICO) * N; t = math.hypot(lato, lungo)
            if t > tetto: lato *= tetto / t; lungo *= tetto / t
            f = [lungo * c - lato * q, N, lungo * q + lato * c]; f = [sum(R[k][j] * f[k] for k in range(3)) for j in range(3)]
            F = [F[k] + f[k] for k in range(3)]; M = [M[0] + r[1] * f[2] - r[2] * f[1], M[1] + r[2] * f[0] - r[0] * f[2], M[2] + r[0] * f[1] - r[1] * f[0]]
            s.cx[i] = x / g["corsa"]; s.dll.ed_fm_suspension_feedback(i, C.byref(Susp(tuple(f), tuple(r), 0, s.cx[i], vl)))
        return F, M
    def g_par(s, i): return s.leggi("get_param", C.c_uint(i))
    def misure(s):
        a = (C.c_float * 600)(); s.dll.ed_fm_set_draw_args_v2(a, C.c_size_t(600)); q = lambda i: s.leggi("get_param", C.c_uint(i))
        m = dict(x=s.x, y=s.y, z=s.z, pru=s.pru, bec=s.bec, rol=s.rol, ias=s.V * math.sqrt(s.rho / 1.225), tas=s.V, vs=s.vw[1], alfa=math.degrees(s.al), beta=math.degrees(s.be), vn=s.vento[0], ve=s.vento[2], car=q(2002), a1=s.cx[0], a6=s.cx[1], a4=s.cx[2], nx=s.acc[0] / 9.80665, ny=s.acc[1] / 9.80665, nz=s.acc[2] / 9.80665,
                 r1=100 * q(101), r2=100 * q(201), e1=0.0, e2=0.0, fi=s.leggi("get_internal_fuel"), a38=a[38], a9=a[9], a11=a[11], a86=a[86], a87=a[87], a426=a[426], a427=a[427], a428=a[428], a437=a[437], a438=a[438], a190=a[190], a193=a[193], a194=a[194], a200=a[200], a208=a[208])
        ax = " ".join(f"a{n}={{x={s.R[0][k]!r},y={s.R[1][k]!r},z={s.R[2][k]!r}}}," for k, n in enumerate("xyz"))
        s.L("M={" + ",".join(f"{k}={float(v)!r}" for k, v in m.items()) + "," + ax + f"}} W.vita={s.vita!r}")
    def scoppio(s, x, y, z, kg):
        """danno finto: 1/d^2, solo per esercitare la catena fino al rapporto. NON e' la legge di DCS"""
        o = [x - s.x, y - s.y, z - s.z]; b = [sum(s.R[i][k] * o[i] for i in range(3)) for k in range(3)]
        for c, p in POSTI.items():
            k = .25 * kg / max(sum((b[i] - p[i]) ** 2 for i in range(3)), .5)
            if k > .02: s.celle[c] = max(0.0, s.celle.get(c, 1.0) - k); s.c("on_damage", c, s.celle[c]); s.vita = max(.05, s.vita - k / 6)

def carica_dll(saved, sorgente):
    """copia nostra della DLL (chi la compila non trova il file occupato) e registri nel Saved Games finto: il percorso nella DLL viene da USERPROFILE"""
    casa = pathlib.Path(saved).parents[1]; os.environ["USERPROFILE"] = str(casa); C.CDLL("ucrtbase")._putenv(f"USERPROFILE={casa}".encode())
    p = casa / f"fm_{os.getpid()}.dll"; shutil.copy(sorgente, p); q = RAD / "fm/obj/CockpitBase.dll"; cb = None
    if q.exists(): (casa / f"cb_{os.getpid()}").mkdir(); cb = C.CDLL(str(shutil.copy(q, casa / f"cb_{os.getpid()}" / "CockpitBase.dll")))
    else: print("      manca fm/obj/CockpitBase.dll (la fa fm/test.ps1): abitacolo assente")
    return C.CDLL(str(p)), cb

def finto_eseguibile(arg):
    """al posto di DCS.exe per run.ps1: OV10_FINTO_SAVED, OV10_FINTO_VIA = menu | niente (la via dal menu non funziona: deve partire la riserva)"""
    saved = pathlib.Path(os.environ["OV10_FINTO_SAVED"]); riga = arg[arg.index("--mission") + 1] if "--mission" in arg else None
    lib, cb = carica_dll(saved, os.environ["OV10_FINTO_DLL"]); f = Finto(saved, lib, cb=cb, via=os.environ.get("OV10_FINTO_VIA", "menu"), riga=riga); print(f.gioca((saved / "Scripts/Hooks/ov10_autotest.lua").read_text(encoding="utf-8")))

ARMI = r"^ERR evento S_EVENT_SHO|^\?\?  \S+ a fine "
AMMESSI = {"f_zu23": r"S_EVENT_HIT|celle colpite: 0", "g_eventi": "PROVA tipo", "i_armi": ARMI, "arm_cannoni": ARMI, "m_storiche": ARMI, "l_truppe": "checkOpenRamp", "l_lancio": "checkOpenRamp", "n_coda": "celle colpite: 3",
           "l_lancio_tutto": r"SQUADRA_CH47\|disembarking|ESITO\|(PARA_OV10|TRUPPE|PARA_AKS)1", "l_lancio_corto": r"disembarking\|USCITI|ESITO\|PARA_OV101", "l_lancio_paracadute": r"ESITO\|PARA_OV101",
           "q_turbolenza": "scosse: ny", "i_gpu2": ARMI + "|MANIGLIA_JETT", **{n: ARMI for n in ("vampa_giorno", "vampa_notte", "mil_cannoni", "mil_pod", "mil_razzi_10", "mil_razzi_30")}, "arm_em_armata": "MANIGLIA_JETT", "arm_em_sicura": "MANIGLIA_JETT", "mil_foto": "MIRINO_265", "mil_mira": "MIRINO_265",
           "k_schianto_8_ala_persa": r"DISTRUTTO|S_EVENT_CRASH|contatto_vs", "x_eiezione": "S_EVENT_EJECTION", "x_eiezione_volo": "S_EVENT_EJECTION", "y_traverso": "scarto_corsa_m", "z_completa": "aereo perso|righe di telemetria", **{n: r"evento RADIO\|" for n in ("v_radio_facile",)}}      # gli ERR attesi nel finto DCS, uno per uno


def main():
    a = sys.argv[1:]; dll = DLL
    if "--dll" in a: i = a.index("--dll"); dll = str(pathlib.Path(a[i + 1]).resolve()); del a[i:i + 2]
    ps = "--senza-ps" not in a; a = [x for x in a if not x.startswith("--")]; import report
    if ps and subprocess.run(["pwsh", "-v"], capture_output=True).returncode: ps = False; print("pwsh manca: run.ps1 non provato")
    salvataggi = pathlib.Path(os.environ["USERPROFILE"]) / "Saved Games"
    def foto_vera(): return [(salvataggi / c / x).exists() for c in ("DCS", "DCS.openbeta") for x in ("Scripts/Hooks/ov10_autotest.lua", "ov10_collaudo", "Config/autoexec.cfg")]
    prima = foto_vera(); L = Lua()
    for f in ("ov10_autotest.lua", "missione.lua", "poligono.lua"): e = L.carica((QUI / f).read_text(encoding="utf-8")); ok(not e, "sintassi", f, e or "")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ov10_offline_")); gancio = (QUI / "ov10_autotest.lua").read_text(encoding="utf-8")
    # senza consegna, e con la consegna scaduta: il gancio non deve agganciarsi
    for nome, testo in (("senza consegna", None), ("consegna scaduta", 'return { nome = "x", scade = 1, uscita = "", passi = {} }'), ("consegna rotta", "return {")):
        sv = tmp / nome.replace(" ", "_"); (sv / "ov10_collaudo").mkdir(parents=True); testo and (sv / "ov10_collaudo/consegna.lua").write_text(testo)
        L = Lua(); L(f"SAVED = [[{sv.as_posix()}/]] VIA = 'menu' VERSO = 1"); L(FINTO); L("agganciato = false; Sim.setUserCallbacks = function() agganciato = true end"); L(gancio); ok(L("return tostring(agganciato)") == "false", "gancio inattivo:", nome)
    saved = tmp / "casa/Saved Games/DCS.openbeta"; (saved / "Logs").mkdir(parents=True); lib, cb = carica_dll(saved, dll)
    casi = {"a_terra": dict(), "z_menu": dict(abitacolo=True), "b_volo": dict(verso=-1), "c_stallo": dict(via="play"), "d_danni": dict(), "e_incendio": dict(abitacolo=True), "f_zu23": dict(), "z_bussola": dict(abitacolo=True), "q_porte": dict(abitacolo=True), "q_maniglie": dict(abitacolo=True), "z_luci": dict(abitacolo=True), "z_luci_pista": dict(abitacolo=True)}       # verso -1: misure col segno opposto, il gancio deve accorgersene
    for f in sorted((QUI / "scenari").glob("*.json")):
        s = bm.leggi(f); miz = bm.scrivi_miz(s, tmp / "miz"); rilegge(miz, s)
        if s.get("poligono"): casi[f.stem] = dict(abitacolo=True)
        if s.get("miz") or a and f.stem not in a: continue
        out = tmp / "uscita" / f.stem; out.mkdir(parents=True); (saved / "ov10_collaudo").mkdir(exist_ok=True); shutil.copy(f, out / "scenario.json")
        bm.scrivi_consegna(s, miz, saved / "ov10_collaudo", out, 600); k = casi.get(f.stem, dict(abitacolo=True) if f.stem.startswith(("v_radio", "j_", "l_para_")) else {})
        amb = s.get("ambiente", {}) if f.stem.startswith("k_") else {}; os.environ.update(amb)      # come run.ps1
        try: r = Finto(saved, lib, cb=cb, **k).gioca(gancio)
        except RuntimeError as e: r = f"errore: {e}"
        for v in amb: del os.environ[v]
        ok(r == "uscito" and not (saved / "ov10_collaudo/consegna.lua").exists(), "finto DCS", f.stem, k, "->", r)
        for q in (saved / "Logs").glob("*.log"): shutil.copy(q, out)
        for q in (saved / "ScreenShots").glob("*.png"): shutil.move(str(q), out / q.name)
        rc = report.rapporto(out)
        male_qui = [x for x in (out / "rapporto.txt").read_text(encoding="utf-8").splitlines() if x[:3] in ("ERR", "?? ") and not re.search(AMMESSI.get(f.stem, "(?!)"), x)]
        if s.get("poligono") and f.stem not in ("arm_em_armata", "arm_em_sicura", "mil_foto", "mil_mira"):      # ogni arma lanciata arriva e si misura; ogni foto a tempo si fa
            import effetti; e = effetti.leggi(out); foto = sum(len(q["foto_scoppio"]["a_s"]) for q in s["passi"] if q.get("foto_scoppio")); fatte = len(list(out.glob("*.png")))
            ok((e["bersagli"] or e["raffiche"]) and not e["avvisi"] and fatte == foto, "poligono", f.stem, len(e["scoppi"]), "scoppi,", len(e["bersagli"]), "bersagli,", len(e["raffiche"]), "raffiche, foto", fatte, "su", foto, *e["avvisi"][:3])
        ok(not male_qui, "rapporto", f.stem, "uscita", rc, "(gli ZU-23 nel finto DCS non sparano: ERR atteso)" if f.stem == "f_zu23" else "(la variabile d'ambiente la mette run.ps1: ERR atteso)" if f.stem == "g_eventi" else "")      # n_coda: l'esplosione finta non arriva alla deriva sinistra; in DCS vero 7 su 7
    # l_lancio_corto finisce prima che tocchino terra, per restare nei tempi
    for n, q, vuole, mai in (("l_lancio_tutto", "riesce", ("|ESITO|TRUPPE1|LANCIATO_VIVO", "|ESITO|PARA_AKS1|LANCIATO_VIVO", "|ESITO|PARA_OV101|LANCIATO_VIVO", "|DOPO|IA_CH47|SQUADRA_CH47|disembarking|USCITI"), "RIMASTO_A_BORDO"),
                             ("l_lancio_corto", "riesce", ("|ESITO|TRUPPE3|ANCORA_IN_ARIA_COL_PARACADUTE", "|DOPO|OV10TEST|TRUPPE|disembarking|USCITI"), "RIMASTO_A_BORDO"), ("l_lancio_paracadute", "caduta", ("|ESITO|PARA1|CADUTO_SENZA_PARACADUTE", "|ESITO|PARA3|CADUTO_SENZA_PARACADUTE"), "|ESITO|PARA1|LANCIATO_VIVO"),
                             ("arm_cbu55", "niente", ("|SENZA_FIGLI|C01", "|RIPIEGO|C01", "|BERSAGLIO|C01"), "|FIGLIO|")):      # sottomunizionamenti invisibili: il tappeto di riserva
        if a and n not in a: continue                       # le stesse prove in un mondo dove il lancio riesce (o il paracadute non si apre): il verdetto per ogni uomo deve cambiare
        f = QUI / f"scenari/{n}.json"; s = bm.leggi(f); out = tmp / "uscita" / f"{n}_{q}"; out.mkdir(parents=True); shutil.copy(f, out / "scenario.json"); bm.scrivi_consegna(s, bm.scrivi_miz(s, tmp / "miz"), saved / "ov10_collaudo", out, 600)
        r = Finto(saved, lib, cb=cb, lancio=q, abitacolo=n.startswith("arm_")).gioca(gancio); shutil.copy(saved / "Logs/dcs.log", out); shutil.rmtree(saved / "ScreenShots", ignore_errors=True)
        x = (out / "dcs.log").read_text(encoding="utf-8"); ok(r == "uscito" and all(v in x for v in vuole) and mai not in x and "|ERRORE|" not in x, n, "nel mondo finto", q, [v for v in vuole if v not in x], re.findall(r"\|ERRORE\|.*", x)[:2])
    # lancio standard: le attese devono accorgersi dei guasti, e lo script non deve perdere ne' raddoppiare nessuno
    for n, q, tolto, vuole, boccia in (("l_para_aria", "muto", None, ("FAILED: 3 men not out", "|ESITO|Mista1|COMPARSO_A_TERRA|Soldier M249|", "|LANDED|OV10TEST|Visibile|road virtual|alive 3", "|CONTA|fine|uomini vivi 18|appoggi 0|"), ("|ESITO|Mista1|LANCIATO_VIVO", "|Indietro|road carrier")),
                                       ("l_para_aria", "tipo", None, ("aircraft not created", "|CONTA|fine|uomini vivi 18|appoggi 0|"), ("|ESITO|Corta3|LANCIATO_VIVO", "|Mista|road carrier")),
                                       ("l_para_aria", "rifiuta", None, ("|ERROR|group not created", "|LANDED|OV10TEST|Calcolata -2|road virtual|alive 0|lost 3|NO GROUP"), ("mai OV10TROOPS", "|LANDED|OV10TEST|Calcolata", "|CONTA|fine|uomini vivi 18")),
                                       ("l_para_terra", "orbo", None, ("RISERVA: la luce non si e' letta|partito", "|ESITO|TRUPPE1|LANCIATO_VIVO|"), ("|LIGHT|OV10TEST|JUMP|", "|LIGHT|OV10TEST|READY|")),
                                       ("l_para_chiuso", "", True, ("|JUMP|OV10TEST|", "|ESITO|Ferma1|ANCORA_IN_ARIA_COL_PARACADUTE|"), ("|REFUSED|OV10TEST|door", "|USCITO|"))):
        if a and n not in a: continue
        f = QUI / f"scenari/{n}.json"; s = bm.leggi(f); s.update(proprieta={"CargoDoorRemoved": True}) if tolto else None; out = tmp / "uscita" / f"{n}_{q or 'smontato'}"; out.mkdir(parents=True); shutil.copy(f, out / "scenario.json")
        bm.scrivi_consegna(s, bm.scrivi_miz(s, tmp / "miz"), saved / "ov10_collaudo", out, 600); r = Finto(saved, lib, cb=cb, lancio=q, abitacolo=True).gioca(gancio)
        for x in (saved / "Logs").glob("*.log"): shutil.copy(x, out)
        shutil.rmtree(saved / "ScreenShots", ignore_errors=True)
        with contextlib.redirect_stdout(io.StringIO()): report.rapporto(out)
        x = (out / "dcs.log").read_text(encoding="utf-8"); e = [y for y in (out / "rapporto.txt").read_text(encoding="utf-8").splitlines() if y.startswith("ERR")]
        ok(r == "uscito" and all(v in x for v in vuole) and all(any(b in y for y in e) for b in boccia) and (q == "rifiuta" or "|ERROR" not in x), n, "nel mondo guasto", q or "portellone smontato", [v for v in vuole if v not in x], [b for b in boccia if not any(b in y for y in e)], "ERR:", len(e))
    if not a or "l_lancio" in a:                             # le attese di l_lancio devono accorgersi di un lancio andato male
        f = QUI / "scenari/l_lancio.json"
        for q, vuole in (("niente", "a bordo 0"), ("a_terra", "in aria 3"), ("caduta", "col paracadute 3"), ("a_bordo", "col paracadute 3")):
            s = bm.leggi(f); out = tmp / "uscita" / f"l_lancio_{q}"; out.mkdir(parents=True); shutil.copy(f, out / "scenario.json"); bm.scrivi_consegna(s, bm.scrivi_miz(s, tmp / "miz"), saved / "ov10_collaudo", out, 600)
            r = Finto(saved, lib, cb=cb, lancio=q).gioca(gancio)
            for x in (saved / "Logs").glob("*.log"): shutil.copy(x, out)
            shutil.rmtree(saved / "ScreenShots", ignore_errors=True)
            with contextlib.redirect_stdout(io.StringIO()): report.rapporto(out)
            e = [x for x in (out / "rapporto.txt").read_text(encoding="utf-8").splitlines() if x.startswith("ERR")]; ok(r == "uscito" and any(vuole in x for x in e), "l_lancio boccia il lancio finto", q, "ERR:", len(e))
    if ps:
        shutil.rmtree(saved / "ov10_collaudo", ignore_errors=True)
        pw = lambda *q, **e: subprocess.run(["pwsh", "-NoProfile", "-File", str(QUI / "run.ps1"), *q], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "USERPROFILE": str(salvataggi.parent), **e})
        r = pw("-DryRun", "-Scenario", "tutti"); print(r.stdout); ok(r.returncode == 0 and "ERR" not in r.stdout, "run.ps1 -DryRun", r.stderr[-600:])
        exe = tmp / "finto_dcs.cmd"; exe.write_text(f'@"{sys.executable}" -X utf8 "{QUI / "prova_offline.py"}" --finto-dcs %*\n')
        for via in ("menu", "niente"):
            r = pw("-Scenario", "a_terra", "-Prova", str(exe), "-Saved", str(saved), "-Nome", f"_offline_{os.getpid()}", OV10_FINTO_SAVED=str(saved), OV10_FINTO_DLL=str(dll), OV10_FINTO_VIA=via)
            print("\n".join(x for x in r.stdout.splitlines() if x.startswith(("==", "ok", "ERR", "rimesso", "   avviato", "   DCS", "   foto")) or "WARNING" in x)); d = RAD / f"blender/renders/collaudo/_offline_{os.getpid()}"
            ok(r.returncode == 0 and "rimesso a posto" in r.stdout and not (saved / "ov10_collaudo").exists() and not (saved / "Scripts/Hooks/ov10_autotest.lua").exists() and len(list((d / "a_terra").glob("*.png"))) >= 9, f"run.ps1 con DCS finto, via dal menu {'buona' if via == 'menu' else 'che non parte -> riserva'}", r.returncode, r.stderr[-800:])
            shutil.rmtree(d, ignore_errors=True)
            if d.parent.exists() and {q.name for q in d.parent.iterdir()} <= {".gitignore"}: shutil.rmtree(d.parent)      # la cartella dei risultati l'ha fatta run.ps1 adesso
    ok(foto_vera() == prima, "Saved Games vero come prima", prima)
    print("cartella delle prove:", tmp); print("COLLAUDO OFFLINE: errori", male); return bool(male)

if __name__ == "__main__":
    if "--finto-dcs" in sys.argv: finto_eseguibile(sys.argv)
    else: sys.exit(main())
