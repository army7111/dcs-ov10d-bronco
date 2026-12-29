"""Banco dei suoni in cabina senza DCS: la DLL vera, sound_system.lua vero (lua.dll di DCS) e le onde vere, mescolati e misurati.
    python -X utf8 tools/check_sounds.py [percorso della DLL] [--onda cartella]      --onda scrive il miscuglio di ogni prova in WAV, da ascoltare
Serve fm/obj/CockpitBase.dll, che fa fm/test.ps1. I dB sono relativi fra loro: il livello assoluto e' DCS a deciderlo.
Misura: minimo contro militare (dB, dB(A), baricentro dello spettro), battimento delle eliche, volume di ogni suono nuovo, forma degli sdef, vibrazioni."""
import ctypes as C, os, pathlib, re, sys, tempfile, wave
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
from dcs_lua import DCS
SND, SR, DT = ROOT / "mod/OV-10D/Sounds", 44100, .05
args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = pathlib.Path(args.pop()) if "--onda" in sys.argv else None
os.environ["USERPROFILE"] = tmp = tempfile.mkdtemp(); LOGS = pathlib.Path(tmp) / "Saved Games/DCS.openbeta/Logs"; LOGS.mkdir(parents=True); C.CDLL("ucrtbase")._putenv(f"USERPROFILE={tmp}".encode())
D, bad = C.c_double, 0
if not (ROOT / "fm/obj/CockpitBase.dll").exists(): sys.exit("manca fm/obj/CockpitBase.dll: eseguire prima fm/test.ps1")
cb = C.CDLL(str(ROOT / "fm/obj/CockpitBase.dll")); cb.fake_get.restype = D
dll = C.CDLL(args[0] if args else str(ROOT / "mod/OV-10D/bin/OV10D_FM.dll"))
lua = C.CDLL(str(DCS / "bin/lua.dll")); P, S, I = C.c_void_p, C.c_char_p, C.c_int
for n, res, a in (("luaL_newstate", P, []), ("luaL_openlibs", None, [P]), ("luaL_loadstring", I, [P, S]), ("lua_pcall", I, [P, I, I, I]), ("lua_tolstring", S, [P, I, P]), ("lua_settop", None, [P, I])):
    f = getattr(lua, n); f.restype = res; f.argtypes = a
def ok(c, *a):
    global bad; bad += not c; print("ok   " if c else "ERRORE", *a)
def call(n, *a): getattr(dll, "ed_fm_" + n)(*[D(x) if isinstance(x, float) else x for x in a])
def shake(): f = dll.ed_fm_get_shake_amplitude; f.restype = D; return f()
def par(n): return cb.fake_get(("OV10_" + n).encode())
def put(n, v): cb.fake_set(("OV10_" + n).encode(), D(v))
class Susp(C.Structure): _fields_ = [("f", D * 3), ("p", D * 3), ("i", D), ("c", D), ("v", D)]
class Rain(C.Structure): _fields_ = [("density", C.c_float), ("precipation", C.c_float)]

# ---------------- onde e sdef
def sdef(n):
    s = (SND / f"sdef/Aircrafts/OV-10D-Open/{n}.sdef").read_text()
    return {k: v for k, v in re.findall(r"^(\w+) = (.+)$", s, re.M)}
_w = {}
def onda(n):
    if n not in _w:
        d = sdef(n)
        with wave.open(str(SND / (d["wave"].strip('"') + ".wav"))) as w: _w[n] = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768 * float(d["gain"])
    return _w[n]

class Cabin:
    """un volo: la DLL a passi di 10 ms e sound_system.lua a 50 ms, come in DCS"""
    def __init__(self, birth, v=0.0, h=1.9, wheels=1):
        self.v, self.h, self.w, self.t, self.sink = v, h, wheels, 0.0, 0.0; self.log = []; self.sh = []
        for n in ("SW_ALIVE", "SND_GUNS", "SND_ROCKETS"): put(n, 0)
        self.world(); call("set_internal_fuel", 600.0); call(birth); self.L = lua.luaL_newstate(); lua.luaL_openlibs(self.L)
        self.lua("p, L, ev = {}, {}, {} get_param_handle = function(n) p[n] = p[n] or 0 return {get = function() return p[n] end, set = function(_, v) p[n] = v end} end "
                 "GetSelf, make_default_activity = function() end, function() end create_sound_host = function() return {create_sound = function(_, n) local s = {n = n:match('[^/]+$'), i = #L + 1, p = 1, g = 1} L[#L + 1] = s "
                 "function s:play_continue() self.on = true end function s:stop() self.on = false end function s:is_playing() return self.on or false end function s:play_once() self.once = true end "
                 "function s:update(a, b) self.p, self.g = a or self.p, b or self.g end return s end} end")
        self.lua(f"dofile([[{(ROOT / 'mod/OV-10D/Cockpit/Scripts/Systems/sound_system.lua').as_posix()}]]) post_initialize()")
        self.names = self.lua("local t = {} for k in pairs(p) do t[#t + 1] = k end return table.concat(t, ' ')").split()
    def lua(self, code):
        rc = lua.luaL_loadstring(self.L, code.encode()) or lua.lua_pcall(self.L, 0, 1, 0)
        t = (lua.lua_tolstring(self.L, -1, None) or b"").decode("utf-8", "replace"); lua.lua_settop(self.L, 0)
        if rc: raise RuntimeError(t)
        return t
    def world(self, dt=0.0):
        self.h = max(1.9, self.h - self.sink * dt); c = .3 * self.w if self.h < 2.2 or self.sink == 0 else 0
        call("set_atmosphere", 0.0, 288.15, 340.0, 1.225, 101325.0, 0.0, 0.0, 0.0); call("set_surface", 0.0, 0.0, 0, 0.0, 1.0, 0.0)
        call("set_current_state", *[0.0] * 4, -float(self.sink) if self.h > 1.9 else 0.0, 0.0, 0.0, float(self.h), *[0.0] * 11)
        call("set_current_state_body_axis", 0.0, 0.0, 0.0, float(self.v), 0.0, 0.0, *[0.0] * 14)
        if self.w:
            for k in range(3): dll.ed_fm_suspension_feedback(k, C.byref(Susp((0, 5e4 * c, 0), (0, 0, 0), 1, c, 0)))
    def run(self, s, each=None):
        d = (D * 7)()
        for _ in range(round(s / DT)):
            for _ in range(5):
                self.world(.01); call("simulate", .01); self.sh.append(shake())
                while dll.ed_fm_change_mass(*[C.byref(D()) for _ in range(7)]) & 1: pass
            if each: each(self)
            self.lua(" ".join(f"p['{n}']={cb.fake_get(n.encode())!r}" for n in self.names) + " update()"); self.t += DT
            r = self.lua("local t = {} for _, s in ipairs(L) do if s.on or s.once then t[#t + 1] = string.format('%d|%s|%d|%d|%.9g|%.9g', s.i, s.n, s.on and 1 or 0, s.once and 1 or 0, s.p, s.g) end s.once = false end return table.concat(t, ' ')")
            self.log.append([(int(i), n, on == "1", once == "1", float(p), float(g)) for i, n, on, once, p, g in (x.split("|") for x in r.split())])
    def mix(self, a=0, b=None, only=None):
        """somma le sorgenti dal passo a al passo b, con altezza e volume interpolati"""
        m = round(SR * DT); log = self.log[a:b]; x = np.zeros((len(log) + 40) * m); at, last = {}, {}
        for j, row in enumerate(log):
            for i, n, on, once, p, g in row:
                if only and not n.startswith(only): continue
                w = onda(n)
                if once:
                    q = np.arange(0, len(w) - 1, p); y = np.interp(q, np.arange(len(w)), w) * g; e = min(len(x), j * m + len(y)); x[j * m:e] += y[:e - j * m]
                if on:
                    p0, g0 = last.get(i, (p, g)); r = np.linspace(0, 1, m, endpoint=False); q = at.get(i, 0.0) + np.cumsum(p0 + (p - p0) * r); at[i] = q[-1] % len(w); last[i] = (p, g)
                    x[j * m:(j + 1) * m] += np.interp(q % len(w), np.arange(len(w) + 1), np.append(w, w[0])) * (g0 + (g - g0) * r)
        return x[:len(log) * m]
    def end(self, name):
        if OUT:
            OUT.mkdir(parents=True, exist_ok=True); x = self.mix(); x = x / max(np.abs(x).max(), 1) * .95
            with wave.open(str(OUT / f"{name}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
        call("release")

# ---------------- misure
def aw(f):                                           # curva A, IEC 61672
    f2 = np.maximum(f, 1.0) ** 2; return 1.2589 * 12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
db = lambda v: 20 * np.log10(max(v, 1e-9))
def stats(x):
    x = x + 1e-9 * np.cos(np.arange(len(x)))          # il silenzio vale -180 dB, non meno infinito
    s = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); a = s * aw(f) ** 2; n = len(x)
    return dict(db=10 * np.log10(2 * s.sum() / n / n), dba=10 * np.log10(2 * a.sum() / n / n), hz=(f * a).sum() / a.sum(), peak=np.abs(x).max())
def swing(x):
    """ondeggiamento del livello, dB(A) su 0.1 s, fra il 5% e il 95%"""
    y = np.fft.irfft(np.fft.rfft(x) * aw(np.fft.rfftfreq(len(x), 1 / SR)), len(x)); e = np.sqrt(np.convolve(y ** 2, np.ones(SR // 10) / (SR // 10), "valid"))[::SR // 50]
    return db(np.percentile(e, 95)) - db(np.percentile(e, 5))
def beat(x, f0=100.0, half=12.0):
    """inviluppo della riga f0: periodo dominante, s, e profondita', dB fra il 95% e il 5%"""
    X = np.fft.fft(x); f = np.fft.fftfreq(len(x), 1 / SR); e = np.abs(np.fft.ifft(np.where(np.abs(f - f0) < half, X, 0)))[SR // 2:-SR // 2]
    e2 = e ** 2; s = np.abs(np.fft.rfft((e2 - e2.mean()) * np.hanning(len(e2)), 8 * len(e2))); g = np.fft.rfftfreq(8 * len(e2), 1 / SR); k = g > .05
    return 1 / g[k][s[k].argmax()], db(np.percentile(e, 95)) - db(np.percentile(e, 5))
def cmd(c, v=1.0): call("set_command", c, C.c_float(v))
def lever(l, r=None): cmd(2005, 1 - 2 * l); cmd(2006, 1 - 2 * (l if r is None else r))

# ---------------- 1. minimo contro militare
def idle_mil(titolo, birth, v, h, wheels, cond, lo, hi):
    c = Cabin(birth, v, h, wheels); cmd(cond); lever(0); c.run(14); a = stats(c.mix(-160)); n0, q0 = par("RPM_L") * 120, par("TQ_L") * 3500
    lever(1); c.run(14); b = stats(c.mix(-160)); n1, q1 = par("RPM_L") * 120, par("TQ_L") * 3500; c.end("manetta_" + titolo.split()[0])
    # in T.O./LAND il livello non cambia con la potenza [ND 1-19]: entro 1.5 dB(A), appena percepibili; la manetta si sente dal timbro, almeno un quinto d'ottava, se il livello non cambia gia' di oltre 4 dB(A). In NORMAL FLIGHT seguono i giri. Soglie STIMA
    d, da = b["db"] - a["db"], b["dba"] - a["dba"]
    ok(lo <= da <= hi and (da > 4 or abs(np.log2(b["hz"] / a["hz"])) > .2) and b["peak"] < 1, f"{titolo}: minimo {a['db']:.1f} dB, {a['dba']:.1f} dB(A), baricentro {a['hz']:.0f} Hz [{n0:.0f}%, {q0:.0f} lb*ft]; militare {b['db']:.1f} dB, "
       f"{b['dba']:.1f} dB(A), {b['hz']:.0f} Hz [{n1:.0f}%, {q1:.0f} lb*ft]; differenza {d:+.1f} dB, {da:+.1f} dB(A), picco {b['peak']:.2f}")
idle_mil("terra T.O./LAND", "hot_start", 0, 1.9, 1, 10057, -1.5, 1.5)
idle_mil("terra NORMAL FLIGHT", "hot_start", 0, 1.9, 1, 10058, 6, 14)
idle_mil("volo T.O./LAND a 150 kt", "hot_start_in_air", 77, 500, 0, 10057, -1.5, 1.5)
idle_mil("volo NORMAL FLIGHT a 150 kt", "hot_start_in_air", 77, 500, 0, 10058, 4, 12)
c = Cabin("hot_start_in_air", 77, 500, 0); cmd(10057); st = []
for l in (0, .25, .5, .75, 1): lever(l); c.run(12); q = stats(c.mix(-160)); st.append((round(float(q["dba"]), 1), round(float(q["hz"]))))
ok(np.ptp([x[0] for x in st]) < 1.5, "volo T.O./LAND, leve a 0, 25, 50, 75 e 100%: livello costante, (dB(A), baricentro Hz)", st); st = []
lever(.6)
for kt in (90, 150, 200, 250): c.v = kt * .5144; c.run(6); st.append(round(float(stats(c.mix(-80))["dba"]), 1))
call("release"); ok(np.ptp(st) < 2, "T.O./LAND a 90, 150, 200 e 250 kt: la velocita' non cambia il livello [ND 1-19], dB(A)", st)
# da fuori: OV10_T76.lua vero, somma delle potenze sonore di ogni gruppo di sorgenti (la turbina guarda avanti, lo scarico dietro)
L = lua.luaL_newstate(); lua.luaL_openlibs(L)
def ext(rpm, thrust, v):
    code = ("ED_AudioAPI = {createSource = function(_, n) return n:match('[^/]+$') end, isSourcePlaying = function(s) return on[s] end, stopSource = function(s) on[s] = nil end, playSourceLooped = function(s) on[s] = true end, "
            "setSourcePitch = function() end, setSourceGain = function(s, g) G[s] = g end} on, G = {}, {} "
            f"dofile([[{(ROOT / 'mod/OV-10D/Sounds/Sounders/Aircraft/Engines/OV10_T76.lua').as_posix()}]]) local e = OV10_T76:new() e:init(1, 0) e:update(1, {rpm}, 0, {thrust}, 0, {v}) "
            "local t = {} for s in pairs(on) do t[#t + 1] = s .. '=' .. G[s] end return table.concat(t, ' ')")
    rc = lua.luaL_loadstring(L, code.encode()) or lua.lua_pcall(L, 0, 1, 0); r = lua.lua_tolstring(L, -1, None).decode(); lua.lua_settop(L, 0); assert not rc, r
    g = {k: float(x) for k, x in (y.split("=") for y in r.split())}; w = {k: 10 ** (stats(onda(k))["dba"] / 20) * x for k, x in g.items()}
    return [round(float(db(np.sqrt(sum(w.get(k, 0) ** 2 for k in q)))), 1) for q in (("prop_l", "load_l"), ("prop_l", "load_l", "turbine_l"), ("prop_l", "load_l", "exhaust_l"))], max(g.values())
e = [ext(n, T, v) for n, T, v in ((.96, 0, 0), (.99, 3000, 0), (1.01, 11000, 0), (.99, 1000, 77), (1.01, 5500, 77), (1.01, 3500, 120), (.96, -5000, 40))]
ok(all(np.ptp([x[0][k] for x in e]) < 1.5 for k in range(3)) and max(x[1] for x in e) <= 1, "da fuori in T.O./LAND: di fianco, davanti, dietro, dB(A)", [x[0] for x in e])
e = ext(.70, 500, 77)[0], ext(1.01, 5500, 77)[0]; ok(all(b - a > m for a, b, m in zip(*e, (4, 3, 4))), "da fuori in NORMAL FLIGHT, 70% contro 101% (davanti meno: il fischio della turbina resta forte anche al minimo)", e)

# ---------------- 2. battimento
def sync(l, r, cond=10057):
    """due eliche in volo a 150 kt: battito della riga dei 100 Hz sulle sole eliche, ondeggiamento su tutta la cabina"""
    c = Cabin("hot_start_in_air", 77, 500, 0); cmd(cond); lever(l, r); c.run(18); x = c.mix(-320, only=("cpt_prop", "cpt_load")); T_, dp = beat(x); all_ = c.mix(-320)
    row = {n: p for _i, n, _o, _c, p, _g in c.log[-1]}
    needle = abs(par("RPM_L") - par("RPM_R")) * 120; c.end(f"battimento_{l:.2f}_{r:.2f}_{cond}")
    return T_, dp, swing(all_), abs(row["cpt_prop"] - row["cpt_prop_b"]) * 100, needle
r = {k: sync(*k) for k in ((.6, .6), (.7, .6), (.8, .5), (.3, .3), (.6, .6, 10058), (.65, .6, 10058))}
for k, v in r.items(): print(f"      leve {k[0]:.2f} {k[1]:.2f} {'NORMAL' if len(k) > 2 else 'T.O./LAND'}: riga dei 100 Hz ogni {v[0]:.2f} s (atteso {1 / max(v[3], 1e-9):.2f}), profonda {v[1]:.1f} dB; tutto ondeggia di {v[2]:.1f} dB(A); lancette {v[4]:.2f}%")
a = r[.6, .6]; ok(1.5 < a[0] < 4 and a[1] > 6 and 1 < a[2] < 6 and a[4] < .01, "a leve pari battito lento e chiaro, giri veri uguali")
ok(all(abs(v[0] * v[3] - 1) < .15 for v in r.values() if 1 / v[3] < 6), "il periodo e' quello della differenza dei giri"); ok(r[.8, .5][3] != a[3] and r[.65, .6, 10058][3] > 2 * a[3], "e cambia sfasando le leve", [round(v[3], 2) for v in r.values()])
s = (ROOT / "mod/OV-10D/Cockpit/Scripts/Systems/sound_system.lua").read_text(encoding="utf-8"), (ROOT / "mod/OV-10D/Sounds/Sounders/Aircraft/Engines/OV10_T76.lua").read_text(encoding="utf-8")
g = [re.search(r"GOVERNOR, DROOP = (.+?)(?:\s*--|\n)", x)[1].strip() for x in s]; ok(g[0] == g[1], "stessi numeri dentro e fuori", g)

# ---------------- 3. suoni nuovi: volume sul resto della cabina, dB(A)
def playing(c, n): return [j for j, row in enumerate(c.log) if any(x[1] == n and (x[2] or x[3]) for x in row)]
def level(c, n, a, b=None): return round(float(stats(c.mix(a, b, only=(n,)))["dba"]), 1)
# avviamento a freddo di un motore, senza SYSTEMS: tasto 311
c = Cabin("cold_start"); c.run(2.5); cmd(311); c.run(45); q = {n: playing(c, n) for n in ("cpt_starter", "cpt_ign", "cpt_lit")}
ok(all(q.values()) and len(q["cpt_lit"]) == 1 and q["cpt_starter"][0] < q["cpt_ign"][0] <= q["cpt_lit"][0] < q["cpt_starter"][-1], "avviamento: motorino, candela, fiamma (una volta), poi il motorino stacca",
   {n: (round(v[0] * DT, 1), round(v[-1] * DT, 1)) for n, v in q.items()}); i, j = q["cpt_starter"][0], q["cpt_starter"][-1]
p = [x[4] for row in c.log[i:j] for x in row if x[1] == "cpt_starter"]; ok(p[-1] > 3 * p[0], "nota del motorino che sale", round(840 * p[0]), "->", round(840 * p[-1]), "Hz; dB(A) a fine corsa: motorino", level(c, "cpt_starter", j - 20, j), "candela", level(c, "cpt_ign", j - 20, j), "tutto", round(float(stats(c.mix(j - 20, j))["dba"]), 1)); c.end("avviamento")
# rullaggio e corsa
c = Cabin("hot_start"); lever(0); lv = []
for kt in (0, 10, 25, 50, 80):
    c.v = kt * .5144; c.run(3); lv.append((kt, level(c, "cpt_roll", -40), round(float(stats(c.mix(-40))["dba"]), 1), round(max(c.sh[-200:]), 3)))
ok(lv[0][1] < -90 and all(a[1] < b[1] for a, b in zip(lv, lv[1:])), "rullaggio, (kt, ruote dB(A), tutto dB(A), vibrazione):", lv); c.end("rullaggio")
# appoggi
t = []
for fpm in (100, 300, 600, 900):
    c = Cabin("hot_start_in_air", 40, 12, 1); lever(0); c.sink = fpm * .00508; c.run(min(12 / c.sink + 1.5, 30)); n = playing(c, "cpt_touch"); assert n, fpm; k = n[0]
    t.append((fpm, round(par("SND_TOUCH_V"), 2), level(c, "cpt_touch", k, k + 16), round(float(stats(c.mix(k - 30, k))["dba"]), 1), round(max(c.sh[(k - 1) * 5:]), 3), int(par("SND_TOUCH")), len(playing(c, "cpt_chirp")))); c.end(f"appoggio_{fpm}")
ok(all(a[2] < b[2] and a[4] < b[4] for a, b in zip(t, t[1:])) and t[1][2] > t[1][3] - 8 and all(x[5] == 3 and x[6] == 1 for x in t), "appoggio, (ft/min, forza, colpo dB(A), prima dB(A), vibrazione, gambe, stridii):", t)
# cercatore dell'AIM-9 in cuffia: a potenza militare si deve sentire sopra le eliche, e l'aggancio piu' della ricerca. Soglie STIMA
c = Cabin("hot_start_in_air", 77, 500, 0); lever(1); c.run(8); g = float(stats(c.mix(-40))["dba"]); put("ICS_MSL", 1); v = []
for x, n in ((1, "cpt_aim9"), (2, "cpt_aim9_lock")): put("AIM9_TONE", x); c.run(3); v.append(level(c, n, -40)); pk = float(stats(c.mix(-40))["peak"])
put("ICS_MSL", 0); c.run(.5); mute = not any(x[1] == "cpt_aim9_lock" and x[2] for x in c.log[-1]); put("AIM9_TONE", 0); c.run(.1); call("release")
ok(v[0] > g + 6 and v[1] > v[0] + 2 and pk < 1 and mute, "AIM-9 in cuffia, dB(A): ricerca e aggancio", v, "resto della cabina", round(g, 1), "picco", round(pk, 2), "; col pomello MSL a zero tace")
# scia, pioggia
c = Cabin("hot_start_in_air", 77, 500, 0); lever(.5); c.run(3); base = stats(c.mix(-40))["dba"]; ok(not playing(c, "cpt_buffet") and not playing(c, "cpt_rain") and not playing(c, "cpt_roll") and not playing(c, "cpt_touch"), "in crociera nessun suono nuovo")
w = []
def rain(d, p): dll.ed_fm_set_clouds_density(C.byref(Rain(d, p)))          # DCS la chiama a ogni fotogramma
for x in (.1, .5, 1):
    c.run(2, lambda _: rain(.5, x)); w.append((x, round(par("SND_RAIN"), 2), level(c, "cpt_rain", -30)))
ok(w[0][2] < w[1][2] < w[2][2], "pioggia, (dato di DCS, parametro, dB(A)); resto della cabina", round(float(base), 1), w)
rain(-1, -1); c.run(.1); a = par("SND_RAIN"); rain(.5, float("nan")); c.run(.1); b = par("SND_RAIN"); rain(0, 0); c.run(.1)
ok(a == b == 1 and par("SND_RAIN") == 0, "pioggia: dato non valido scartato, zero la ferma"); c.end("pioggia")
n = []
for _ in range(2):                                   # due missioni di fila: la stessa pioggia va scritta nel registro tutte e due le volte; poi solo -1: smette
    c = Cabin("hot_start_in_air", 77, 500, 0); c.run(.5, lambda _: rain(.5, .6)); n.append((round(par("SND_RAIN"), 2), (LOGS / "ov10_fm_input.log").read_text(errors="replace").count("PIOGGIA")))
    c.run(3, lambda _: rain(-1, -1)); n.append(par("SND_RAIN")); call("release")
ok(n == [(.6, 1), 0, (.6, 1), 0], "pioggia: in ogni missione una riga nel registro, e smette dopo 3 s senza dati validi", n)
c = Cabin("hot_start_in_air", 77, 500, 0); lever(.5); c.run(1); c.v = 190; c.run(3); ok(par("SND_BUFFET") > .3 and playing(c, "cpt_buffet"), "oltre la velocita' limite: scuotimento, parametro", round(par("SND_BUFFET"), 2), "suono", level(c, "cpt_buffet", -30), "dB(A), tutto", round(float(stats(c.mix(-30))["dba"]), 1)); c.end("scuotimento")

# ---------------- 4. vibrazioni: DCS non documenta la scala; 0.07 e' "minor_shake_ampl" nei moduli di ED
def sh(c): return max(c.sh[-100:])
c = Cabin("hot_start"); lever(0); c.run(10); g0 = sh(c); lever(1); c.run(10); g1 = sh(c); call("release")
c = Cabin("hot_start_in_air", 100, 500, 0); lever(.6); c.run(5); cr = sh(c); put("SND_GUNS", 1); c.run(1); gun = sh(c); put("SND_GUNS", 0); c.run(.1); off = c.sh[-1]
put("SND_ROCKETS", 1); c.run(.1); rk = max(c.sh[-10:]); c.run(1.5); after = c.sh[-1]
dll.ed_fm_on_damage(11, D(.75)); c.run(1); hurt = sh(c); call("release")
ok(g0 < g1 < .0106 and 0 < cr < .01, "eliche: minimo a terra, militare a terra, crociera", *(round(x, 4) for x in (g0, g1, cr)))
ok(gun > cr + .02 and gun < .07 and abs(off - cr) < .002 and rk > cr + .03 and rk < .07 and abs(after - cr) < .001 and hurt > 1.5 * cr, "M60C, dopo il fuoco, razzo, un secondo e mezzo dopo, motore al 75%", *(round(x, 4) for x in (gun, off, rk, after, hurt)))

# ---------------- 5. sdef: solo voci che DCS usa nei suoi, coi tipi giusti
KNOWN, seen = {}, 0
for p in (DCS / "CoreMods/aircraft").glob("*/Sounds/sdef/**/*.sdef"):
    seen += 1
    for k, v in re.findall(r"^\s*(\w+)\s*=\s*(.+?)\s*$", re.sub(r"--.*", "", p.read_text(errors="replace")), re.M): KNOWN.setdefault(k, set()).add(v[0] if v[0] in '"{' else "n")
wrong = [(p.stem, k, v) for p in (SND / "sdef").rglob("*.sdef") for k, v in re.findall(r"^(\w+) = (.+)$", p.read_text(), re.M) if (v[0] if v[0] in '"{' else "n") not in KNOWN.get(k, ())]
ok(seen > 50 and not wrong, f"sdef: ogni voce e il suo tipo si trovano fra i {seen} di DCS", wrong[:4])
print("SUONI: errori", bad); sys.exit(bool(bad))
