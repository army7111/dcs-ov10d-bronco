"""Avviamento da tasto con i dispositivi Lua veri (Systems/*.lua, lua.dll di DCS) e la DLL vera, uno di fronte all'altra senza DCS.
Uso: python fm/test/cold_start.py [percorso della DLL]. Serve fm/obj/CockpitBase.dll, che fa fm/test.ps1."""
import ctypes as C, os, pathlib, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools")); from dcs_lua import DCS
os.environ["USERPROFILE"] = tmp = tempfile.mkdtemp(); logs = pathlib.Path(tmp, "Saved Games/DCS.openbeta/Logs"); logs.mkdir(parents=True)
C.CDLL("ucrtbase")._putenv(f"USERPROFILE={tmp}".encode())
D, bad = C.c_double, 0
cb = C.CDLL(str(ROOT / "fm/obj/CockpitBase.dll")); cb.fake_get.restype = D
dll = C.CDLL(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "mod/OV-10D/bin/OV10D_FM.dll"))
lua = C.CDLL(str(DCS / "bin/lua.dll")); P, S, I = C.c_void_p, C.c_char_p, C.c_int
for n, res, args in (("luaL_newstate", P, []), ("luaL_openlibs", None, [P]), ("luaL_loadstring", I, [P, S]), ("lua_pcall", I, [P, I, I, I]), ("lua_tolstring", S, [P, I, P]), ("lua_settop", None, [P, I])):
    f = getattr(lua, n); f.restype = res; f.argtypes = args
def ok(c, *a):
    global bad; bad += not c; print("ok   " if c else "ERRORE", *a)
def call(n, *a): getattr(dll, "ed_fm_" + n)(*[D(x) if isinstance(x, float) else x for x in a])
def rpm(k): dll.ed_fm_get_param.restype = D; return dll.ed_fm_get_param(C.c_uint(101 + 100 * k))
def par(n): return cb.fake_get(("OV10_" + n).encode())
class Susp(C.Structure): _fields_ = [("f", D * 3), ("p", D * 3), ("i", D), ("c", D), ("v", D)]
class Flight:
    """un volo: birth = GROUND_COLD, GROUND_HOT, AIR_HOT"""
    def __init__(self, birth):
        self.L = lua.luaL_newstate(); lua.luaL_openlibs(self.L); self.air = birth == "AIR_HOT"; self.t = 0.0
        self.lua(f"R=[[{DCS.as_posix()}/]] M=[[{(ROOT / 'mod/OV-10D').as_posix()}/]] S=M..'Cockpit/Scripts/'")
        self.lua((ROOT / "tools/cockpit_stub.lua").read_text(encoding="utf-8"))
        a = self.air; self.world(); call("set_internal_fuel", 600.0); call("set_external_fuel", 2, 300.0, 0.0, -1.2, 0.0)
        call({"GROUND_COLD": "cold_start", "GROUND_HOT": "hot_start", "AIR_HOT": "hot_start_in_air"}[birth]); self.world()
        self.lua(f"world.wow = {0 if a else 1} world.stores = {{ [3] = {{ CLSID = 'x', count = 1 }} }} dev = {{}} for _, n in ipairs({{'SYS:systems', 'WPN:weapon_system:weapon', 'NAV:navcom', 'FLIR:flir', 'CM:countermeasures:weapon'}}) do "
                 f"local k, f, w = n:match('^(%w+):([%w_]+):?(%w*)$') dev[#dev + 1] = device(k, 'Systems/' .. f .. '.lua', '{birth}', w ~= '' and w or nil) end SYS = dev[1]")
    def lua(self, code):
        rc = lua.luaL_loadstring(self.L, code.encode()) or lua.lua_pcall(self.L, 0, 1, 0)
        t = (lua.lua_tolstring(self.L, -1, None) or b"").decode("utf-8", "replace"); lua.lua_settop(self.L, 0)
        if rc: raise RuntimeError(t)
        return t
    def dump(self): return [x.split("=") for x in self.lua("local t = {} for k, v in pairs(param or {}) do if type(v) == 'number' then t[#t + 1] = k .. '=' .. string.format('%.17g', v) end end return table.concat(t, ' ')").split()]
    def world(self):
        v = 100.0 if self.air else 0.0
        call("set_atmosphere", 0.0, 288.15, 340.0, 1.225, 101325.0, 0.0, 0.0, 0.0); call("set_surface", 0.0, 0.0, 0, 0.0, 1.0, 0.0)
        call("set_current_state", *[0.0] * 7, 500.0 if self.air else 1.9, *[0.0] * 11); call("set_current_state_body_axis", 0.0, 0.0, 0.0, v, 0.0, 0.0, *[0.0] * 14)
        on = 0 if self.air else 1
        for k in range(3): dll.ed_fm_suspension_feedback(k, C.byref(Susp((0, 15000.0 * on, 0), (0, 0, 0), 1, .3 * on, 0)))
    def key(self, c):                                            # DCS manda il tasto sia al modello di volo sia ai dispositivi
        call("set_command", c, C.c_float(1)); self.lua(f"for _, q in ipairs(listeners) do if q.keys[{c}] then q.env.SetCommand({c}, 1) end end")
    def run(self, s):
        for _ in range(round(s / .05)):
            own = {}
            for n, v in self.dump(): own[n] = float(v); cb.fake_set(n.encode(), D(own[n]))
            for _ in range(5): call("simulate", .01)
            m = [(n, cb.fake_get(n.encode())) for n in own]
            self.lua(" ".join(f"param['{n}']={v!r}" for n, v in m if v == v) + " run_for(0.05, unpack(dev))"); self.t += .05
    def until(self, test, limit):
        t = self.t
        while self.t - t < limit and not test(): self.run(.5)
        return self.t - t
    def end(self): call("release")
f = Flight("GROUND_COLD"); f.run(2); ok(par("SW_ALIVE") == par("FM_SYS") == 1 and par("BUS_PRI") == 0 and rpm(0) == 0, "a freddo: SYSTEMS vivo, BATTERY OFF, primaria spenta")
f.key(309); t = f.until(lambda: rpm(0) > .6 and rpm(1) > .6, 200); f.run(5); print("      messaggi:", f.lua("return table.concat(calls, ' | ')")[:600])
ok(rpm(0) > .6 and rpm(1) > .6, f"un tasto solo: due motori in moto in {t:.0f} s", round(rpm(0), 2), round(rpm(1), 2)); ok("anyway" not in f.lua("return table.concat(calls, ' | ')"), "il secondo motore ha aspettato i 100 A, non il tempo massimo")
ok(all(par("BUS_" + b) == 1 for b in ("BAT", "MAIN", "PRI", "SEC", "MON", "ACP", "ACM")) and par("L_GEN_L") == par("L_GEN_R") == par("L_BOOST") == par("L_INST") == 0, "barre e invertitore in linea, spie spente")
f.key(10057); f.run(5); ok(rpm(0) > .9 and rpm(1) > .9, "leve su T.O./LAND"); f.key(145); f.run(6); ok(par("FLAPS") == .5, "tasto dei flap: 20 gradi, una volta sola")
f.air = True; f.lua("world.wow = 0"); f.world(); f.run(1); f.key(68); f.run(12); ok(par("GEAR_POS") == 0 and par("SW_GEAR") == 0, "tasto del carrello: rientra"); f.key(68); f.run(9); ok(par("GEAR_POS") == 1, "e scende"); f.key(311); f.run(3); ok(rpm(0) > .9, "tasto d'avviamento a motore acceso: niente")
ok([par("SW_" + n) for n in ("XFER_L", "XFER_C", "XFER_R", "YAW_DAMP", "ANTI_COLL", "WING_TAIL", "EXT_MASTER")] == [1, 1, 1, 1, 1, 1, 0] and par("SW_RALT_KNOB") > 0, "dopo il tasto: travaso, smorzatore, radar altimetro e luci accesi")
f.key(313); f.run(20); ok(rpm(0) < .1 and rpm(1) > .9, "arresto del sinistro in volo", round(rpm(0), 2)); f.key(311); t = f.until(lambda: rpm(0) > .6, 90); f.run(3); ok(rpm(0) > .6 and par("SW_AIR_START_L") == 0 and par("L_GEN_L") == 0, f"riavviamento in volo da tasto in {t:.0f} s", round(rpm(0), 2)); f.end()
# blocchi di passo piatto [ND 1-19, 1-20, 3-16]: tasti e procedura a mano
def lev(k, v): f.lua(f"SYS.env.SetCommand(SYS.env.device_commands.{k}, {v})")
def thr(v): call("set_command", 2004, C.c_float(1 - 2 * v))
f = Flight("GROUND_COLD"); f.run(2); ok(par("PROP_L") == par("PROP_R") == 1, "a freddo: eliche sui blocchi"); f.key(309); f.until(lambda: rpm(0) > .6 and rpm(1) > .6, 200); f.run(12)
ok(par("PROP_L") == par("PROP_R") == par("SW_PROPS_L") == par("SW_PROPS_R") == 0, "dopo l'avviamento da tasto: sbloccate da sole, leve restituite")
thr(.5); f.run(8); ok(par("TQ_L") > .1 and par("TQ_R") > .1, "manette avanti: c'e' coppia", round(par("TQ_L"), 2)); thr(0); f.run(3)
f.key(310); t = f.until(lambda: rpm(0) < .003 and rpm(1) < .003, 60); f.run(5); ok(t < 40 and par("PROP_L") == par("PROP_R") == 1 and par("SW_PROPS_L") == 0, f"arresto da tasto a terra: ferme in {t:.0f} s e sui blocchi")
f.key(311); f.until(lambda: rpm(0) > .6, 90); f.run(8); ok(rpm(0) > .6 and "nfeathering" not in f.lua("return table.concat(calls, ' | ')"), "e riparte senza togliere la bandiera")
lev("COND_L", 0); f.run(40); ok(par("PROP_L") == 2 and rpm(0) < .01, "leva a mano su FEATHER a terra: in bandiera"); f.key(311); t = f.until(lambda: rpm(0) > .6, 120); f.run(8)
ok(rpm(0) > .6 and par("PROP_L") == 0 and par("SW_AIR_START_L") == 0 and "nfeathering propeller No. 1" in f.lua("return table.concat(calls, ' | ')"), f"il tasto toglie la bandiera e avvia in {t:.0f} s", round(rpm(0), 2)); f.end()
f = Flight("GROUND_COLD"); f.run(1); f.lua("SYS.env.SetCommand(10090, -1)"); f.run(.5); f.key(309); f.until(lambda: rpm(0) > .6 and rpm(1) > .6, 200); f.run(15)
ok(rpm(0) > .9 and par("PROP_L") == par("PROP_R") == par("SW_PROPS_L") == par("SW_PROPS_R") == 0, "asse delle leve di condizione su T.O./LAND: eliche sbloccate anche cosi'")
f.key(310); f.run(3); r = rpm(0); f.key(309); f.until(lambda: r > 0 and rpm(0) < .1, 40); t = f.until(lambda: rpm(0) > .6 and rpm(1) > .6, 200); f.run(12)
ok(.1 < r < .9 and rpm(0) > .9 and rpm(1) > .9 and par("PROP_L") == par("PROP_R") == par("SW_PROPS_L") == 0, f"avviamento premuto durante l'arresto: aspetta e riparte in {t:.0f} s", round(r, 2)); f.end()
# tasti premuti a meta' dell'avviamento (revisione del 28/12)
f = Flight("GROUND_COLD"); f.run(2); f.key(309); f.run(8); r = rpm(0); f.key(310); f.run(45)
ok(r > .02 and rpm(0) < .01 and rpm(1) < .01 and par("BUS_PRI") == 1, "arresto durante l'avviamento: motorino staccato, eliche ferme, barra primaria di nuovo in linea", round(r, 2), round(rpm(0), 3))
f.run(130); f.key(309); t = f.until(lambda: rpm(0) > .6 and rpm(1) > .6, 200); f.run(12); ok(rpm(0) > .6 and rpm(1) > .6 and par("PROP_L") == par("PROP_R") == 0, f"e dopo due minuti riparte: motorino sano ({t:.0f} s)"); f.end()
for wait in (1.5, 6):
    f = Flight("GROUND_COLD"); f.run(2); f.key(311); f.run(wait); f.key(312); f.until(lambda: rpm(0) > .6 and rpm(1) > .6, 200); f.run(12)
    ok(rpm(0) > .6 and rpm(1) > .6 and par("PROP_L") == par("PROP_R") == par("SW_PROPS_L") == par("SW_PROPS_R") == 0, f"secondo tasto d'avviamento dopo {wait} s: partono tutti e due, sbloccati", round(rpm(0), 2), round(rpm(1), 2)); f.end()
f = Flight("GROUND_COLD"); f.run(2); f.key(309); f.until(lambda: rpm(0) > .6 and rpm(1) > .6, 200); f.run(12); lev("COND_L", 0); f.run(40); f.key(311); f.run(2); f.key(313); f.run(5)
ok(par("SW_AIR_START_L") == 0 and par("SW_GUARD_AIR_L") == 0 and rpm(1) > .6, "arresto mentre toglie la bandiera: AIR START torna su AUTO, l'altro motore non si tocca"); f.end()
for b in ("GROUND_HOT", "AIR_HOT"):
    f = Flight(b); f.run(1); e = dll.ed_fm_get_external_fuel; e.restype = D; f.run(30)
    ok(rpm(0) > .6 and rpm(1) > .6 and all(par("BUS_" + x) == 1 for x in ("MAIN", "PRI", "SEC", "MON", "ACP", "ACM")) and par("RALT_FLAG") == par("ADI_FLAG") == 0 and par("GEAR_POS") == (b != "AIR_HOT"), f"{b}: tutto in linea senza toccare niente")
    ok(e() < 299, "e il serbatoio esterno travasa", round(e(), 1), "kg"); f.end()
print("AVVIAMENTO: errori", bad); sys.exit(bool(bad))
