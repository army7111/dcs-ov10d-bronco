"""Prova la DLL compilata senza DCS: massa del carburante, ciclo di ed_fm_change_mass, serbatoi esterni, avviamento, valori mai NaN.
Uso: python fm/test/dll.py [percorso della DLL]. Il registro di diagnosi finisce in una cartella temporanea."""
import ctypes as C, math, os, pathlib, re, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools")); from dcs_lua import DCS
os.environ["USERPROFILE"] = tmp = tempfile.mkdtemp()
logs = pathlib.Path(tmp, "Saved Games/DCS.openbeta/Logs"); logs.mkdir(parents=True)
C.CDLL("ucrtbase")._putenv(f"USERPROFILE={tmp}".encode())
C.CDLL("ucrtbase")._putenv(b"OV10_DMG_SEED=3")      # guasti sempre uguali: a seme libero la perdita del motore a 0.2 a volte passa la soglia di un niente
dll = C.CDLL(sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).parents[2] / "mod/OV-10D/bin/OV10D_FM.dll"))
D, bad = C.c_double, 0
def ok(c, *a):
    global bad; bad += not c; print("ok   " if c else "ERRORE", *a)
told = []                                   # registro di ogni missione: la DLL lo ricomincia a ogni partenza
def call(n, *a):
    getattr(dll, "ed_fm_" + n)(*[D(x) if isinstance(x, float) else x for x in a])
    if n == "release" and (logs / "ov10_fm_input.log").exists(): told.append((logs / "ov10_fm_input.log").read_text())
    elif n == "release" and "--pubblica" in sys.argv: told.append("")           # versione pubblica (build.ps1 -Release): senza registro, le sue sette prove danno errore
def get(n):
    f = getattr(dll, "ed_fm_" + n); f.restype = D; return f()
def param(i): f = dll.ed_fm_get_param; f.restype = D; return f(C.c_uint(i))
ENUM = {}                                   # numeri degli ED_FM_*, letti dall'intestazione di DCS
def read_enum():
    p = DCS / "API/include/FM/wHumanCustomPhysicsAPI.h"
    s = re.sub(r"/\*.*?\*/|//[^\n]*", "", p.read_text(errors="replace"), flags=re.S)
    for body in re.findall(r"enum\s+\w*\s*\{(.*?)\}", s, re.S):
        n = -1
        for item in body.split(","):
            if not item.strip(): continue
            k, _, v = item.partition("="); n = eval(v, {}, ENUM) if v.strip() else n + 1; ENUM[k.strip()] = n
read_enum()
total = 0.0
dll.ed_fm_change_mass.restype = C.c_bool
def drain():
    """il ciclo while di DCS; ritorna l'elenco delle variazioni"""
    global total; out = []
    for _ in range(100):
        v = [D() for _ in range(7)]
        if not dll.ed_fm_change_mass(*[C.byref(x) for x in v]): break
        out.append([x.value for x in v]); total += v[0].value
    else: ok(False, "il ciclo non finisce")
    return out
def world(agl, v, t=288.15, p=101325.0):
    call("set_atmosphere", 0.0, t, 340.0, p / 287.053 / t, p, 0.0, 0.0, 0.0)
    call("set_surface", 0.0, 0.0, 0, 0.0, 1.0, 0.0)
    call("set_current_state", *[0.0] * 7, float(agl), *[0.0] * 11)
    call("set_current_state_body_axis", 0.0, 0.0, 0.0, float(v), 0.0, 0.0, *[0.0] * 14)
class Susp(C.Structure): _fields_ = [("f", D * 3), ("p", D * 3), ("i", D), ("c", D), ("v", D)]
def weight(on):
    for k in range(3): dll.ed_fm_suspension_feedback(k, C.byref(Susp((0, 15000.0 * on, 0), (0, 0, 0), 1, .3 * on, 0)))
def run(s, dt=0.02):
    n = 0
    for _ in range(round(s / dt)): call("simulate", dt); n += len(drain())
    return n

ok(not drain(), "nessuna massa prima della partenza")
world(1.9, 0); call("set_internal_fuel", 735.9); call("cold_start")
d = drain(); ok(len(d) == 1 and abs(total - 735.9) < .01, "primo giro: tutto il carburante, con segno piu'", d[0][:4])
ok(not drain(), "secondo giro vuoto")
call("set_external_fuel", 2, 462.7, .02, -1.2, 0.0); d = drain(); ok(len(d) == 1 and abs(d[0][0] - 462.7) < .01 and abs(d[0][2] + 1.2) < 1e-6, "serbatoio centrale alla sua posizione", d[0][:4])
ok(abs(get("get_external_fuel") - 462.7) < .1, "carburante esterno")
run(5); ok(abs(total - 735.9 - 462.7) < .01, "a motori spenti la massa non cambia (niente travaso)")
call("set_command", 309, C.c_float(1)); run(60); rpm = [param(100 * k + 101) for k in (0, 1)]
print("      giri dopo 60 s:", [round(param(i), 3) for i in range(100, 104)])
run(540)
left = get("get_internal_fuel") + get("get_external_fuel")
ok(abs(total - left) < .05 and left < 1198, f"dopo 10 min: somma comunicata {total:.1f} = carburante rimasto {left:.1f} kg")
ok(get("get_external_fuel") < 462.7 - 5, f"travaso: esterno {get('get_external_fuel'):.1f}")
call("release"); total = 0.0; ok(not drain(), "dopo release non comunica")
world(500, 100); call("set_internal_fuel", 300.0); call("hot_start_in_air"); d = drain(); ok(len(d) == 1 and abs(total - 300) < .01, "seconda missione, in volo: riparte da capo")
run(10)
for i in range(1300):
    v = param(i)
    if not math.isfinite(v): ok(False, "parametro non finito", i)
f = [D() for _ in range(6)]; dll.ed_fm_add_local_force(*[C.byref(x) for x in f]); ok(all(math.isfinite(x.value) for x in f) and f[0].value != 0, "forze finite", [round(x.value) for x in f])
call("release")
# ---- un solo NaN in ingresso: si scarta, e il passo dopo tutto e' come prima. Sterzo e carburante illimitato non passano alla missione dopo
def forces():
    f, m = [D() for _ in range(6)], [D() for _ in range(3)]; dll.ed_fm_add_local_force(*[C.byref(x) for x in f]); dll.ed_fm_add_local_moment(*[C.byref(x) for x in m]); return [x.value for x in f[:3] + m]
STATE = [0.0, 0.0, 0.0, 100.0, 0.0, 0.0] + [0.0] * 14
def flight(kind=None, i=0, v=math.nan):
    world(500, 100); call("set_internal_fuel", 500.0); call("hot_start_in_air"); run(2)
    if kind == "state": s = list(STATE); s[i] = v; call("set_current_state_body_axis", *s)
    if kind == "cmd": call("set_command", i, C.c_float(v))
    if kind == "atm": call("set_atmosphere", 0.0, *[v if k == i else x for k, x in enumerate((288.15, 340.0, 1.225, 101325.0))], 0.0, 0.0, 0.0)
    if kind == "pos": call("set_current_state", *[0.0] * i, v, *[0.0] * (18 - i))
    if kind == "fuel": call("set_internal_fuel", v)
    call("simulate", v if kind == "dt" else .02); drain(); mid = forces() + [get("get_shake_amplitude")]
    world(500, 100); run(2); out = forces(), get("get_shake_amplitude"), param(101), get("get_internal_fuel"); call("release"); return mid, out
ref = flight()[1]; worst = []
for kind, i in [("state", k) for k in (1, 2, 3, 4, 5, 6, 7, 8, 12, 13, 14, 15, 16, 17)] + [("cmd", k) for k in (2001, 2002, 2003, 2004, 2101)] + [("atm", k) for k in (0, 2, 3)] + [("pos", 4), ("pos", 7), ("fuel", 0), ("dt", 0)]:
    for v in (math.nan, math.inf):
        mid, out = flight(kind, i, v); vals = [*out[0], *out[1:]]; rv = [*ref[0], *ref[1:]]
        if not all(map(math.isfinite, mid + vals)) or any(abs(a - b) > 1e-3 * abs(b) + 1 for a, b in zip(vals, rv)): worst.append((kind, i, v, [round(x, 1) for x in vals]))
ok(not worst and ref[0][0] != 0, "NaN e infinito in ingresso: 2 s dopo forze, giri e carburante come senza", worst[:3])
mid, out = flight("state", 3, 1e200); ok(all(map(math.isfinite, mid)) and abs(out[0][0] - ref[0][0]) < 1 + 1e-3 * abs(ref[0][0]), "velocita' assurda ma finita: lo stato torna al passo buono", [round(x) for x in out[0]])
def steer(): return param(ENUM["ED_FM_SUSPENSION_0_WHEEL_YAW"])
def taxi(): world(1.9, 0); weight(1); call("set_internal_fuel", 300.0); call("hot_start"); weight(1); call("set_command", 2003, C.c_float(1)); run(1); return steer()
a = taxi(); call("set_command", 10085, C.c_float(1)); run(.1); b = steer(); dll.ed_fm_unlimited_fuel(C.c_bool(True)); f0 = get("get_internal_fuel"); run(20); f1 = get("get_internal_fuel"); call("release")
c = taxi(); f2 = get("get_internal_fuel"); run(20); ok(a != 0 and b == 0 and c == a, "SteerMode non passa alla missione dopo", round(a, 2), b, round(c, 2)); ok(f0 == f1 and get("get_internal_fuel") < f2, "carburante illimitato nemmeno", f1 - f0, round(get("get_internal_fuel") - f2, 3)); call("release"); call("set_command", 2003, C.c_float(0)); total = 0.0
# ---- abitacolo finto: gli interruttori OV10_SW_* arrivano al nucleo
fake = pathlib.Path(__file__).parents[1] / "obj/CockpitBase.dll"
if fake.exists():
    cb = C.CDLL(str(fake)); cb.fake_get.restype = D
    def put(**k):
        for n, v in k.items(): cb.fake_set(("OV10_" + n).encode(), D(v))
    def par(n): return cb.fake_get(("OV10_" + n).encode())
    COLD = dict(SW_START_L=0, SW_START_R=0, SW_AIR_START_L=0, SW_AIR_START_R=0, SW_COND_L=1/3, SW_COND_R=1/3, SW_FUEL_SOV_L=0, SW_FUEL_SOV_R=0,
                SW_XFER_L=0, SW_XFER_C=0, SW_XFER_R=0, SW_YAW_DAMP=0, SW_PARK=1, SW_TRIM_SEL=1, SW_RUD_TRIM=0, SW_ALT_ELEV=0, SW_ALT_AIL=0, SW_ALT_RUD=0, SW_GEAR=1, SW_FLAP=0, SW_BATTERY=0, SW_BLEED_L=1, SW_BLEED_R=1, SW_TEMP=0)
    total = 0.0; put(SW_ALIVE=1); world(1.9, 0); weight(1); call("set_internal_fuel", 700.0); call("set_external_fuel", 2, 400.0, 0.0, -1.2, 0.0); call("cold_start"); weight(1); call("simulate", .02)
    ok(par("SW_ALIVE") == 0, "ALIVE azzerato alla partenza")
    call("set_command", 2101, C.c_float(-1)); put(SW_ALIVE=1, TANK_C=1, **COLD); run(5)
    ok(par("PARK_SET") == 1, "a freddo il freno di parcheggio tiene")
    call("set_command", 74, C.c_float(1)); run(.1); call("set_command", 75, C.c_float(0)); run(.1); ok(par("PARK_SET") == 0, "una frenata piena lo libera")
    put(SW_PARK=0); run(.1); call("set_command", 74, C.c_float(1)); run(.1); put(SW_PARK=1); run(.1); call("set_command", 75, C.c_float(0)); run(.1); ok(par("PARK_SET") == 1, "pedali premuti e maniglia: tiene di nuovo")
    put(SW_START_L=1); run(.2); put(SW_START_L=0); run(20); ok(abs(param(101) - .2) < .02, "START senza leva di condizione: resta al 20%", round(param(101), 3))
    put(SW_COND_L=2/3); run(35); ok(abs(param(101) - .65) < .02, "leva su NORMAL FLIGHT: in moto al 65%", round(param(101), 3))
    e = get("get_external_fuel"); run(60); ok(e == get("get_external_fuel") == 400, "travaso fermo a interruttore OFF"); put(SW_XFER_C=1); run(60); ok(get("get_external_fuel") < 399, "travaso a interruttore ON", round(get("get_external_fuel"), 1))
    drain(); before = total; ext = get("get_external_fuel"); put(TANK_C=0); run(1)
    ok(get("get_external_fuel") == 0 and before - total < 1, "serbatoio sganciato: vuoto, senza togliere la massa due volte", round(before - total, 2), "kg; erano", round(ext, 1))
    t0 = par("TRIM_E"); put(SW_TRIM_SEL=0); run(.1); call("set_command", 96, C.c_float(1)); run(.2); t1 = par("TRIM_E"); put(SW_ALT_ELEV=-1); run(1); put(SW_ALT_ELEV=0); ok(t0 == t1 and par("TRIM_E") != t1, "TRIM SELECT su ALT: cloche esclusa, leva attiva", t0, t1, round(par("TRIM_E"), 3))
    put(SW_COND_L=1/3); run(2); ok(param(101) < .6, "leva su FUEL SHUT-OFF: spento", round(param(101), 3))
    call("release")

    # ---- luci, porte, barre, danni, argomenti
    HOT = dict(COLD, SW_COND_L=1, SW_COND_R=1, SW_PARK=0, SW_YAW_DAMP=1, SW_BATTERY=0, SW_INST_PWR=1, SW_GEN_L=0, SW_GEN_R=0, SW_MASTER_ARM=0, SW_EXT_MASTER=0, SW_ANTI_COLL=1, SW_FORM=0, SW_WING_TAIL=1, SW_FLAP=0, SW_ALT_FLAPS=0, SW_INDEXER=1, SW_RALT_KNOB=.05, SW_GAGE_SEL=.5, SW_AM_SEL=1)
    def draw(size=500):
        a = (C.c_float * 500)(*[-77.0] * 500); dll.ed_fm_set_draw_args_v2(a, C.c_size_t(size)); return list(a)
    NET = [2, 0, 3, 5, 50, 472, 440, 441]                            # di net_animation (440 e 441: vetri dell'eiezione, mechanimations), questi li muove DCS e non la DLL
    lua = (pathlib.Path(__file__).parents[2] / "mod/OV-10D/OV-10D.lua").read_text(encoding="utf-8")
    net = [int(x) for x in lua.split("net_animation = {")[1].split("}")[0].split(",")]
    def start(kind, air=False):
        global total; total = 0.0; put(SW_ALIVE=0, TANK_L=0, TANK_C=0, TANK_R=0); world(500 if air else 1.9, 100 if air else 0); weight(0 if air else 1); call("set_internal_fuel", 700.0); call(kind); weight(0 if air else 1); call("simulate", .02); put(SW_ALIVE=1, **HOT, **{"SW_LOCK_" + q: kind == "cold_start" for q in ("FR", "FL", "RR", "RL")}); run(1)
    start("cold_start"); a = draw(); ok(all(abs(a[i] - .9) < 1e-6 for i in (38, 87, 426, 427)) and abs(par("CANOPY") - .9) < 1e-6, "a freddo porte aperte, fuori e dentro")
    # corrente: BATTERY OFF, solo batteria, avviamento a batteria
    put(SW_BATTERY=-1, SW_INST_PWR=0, SW_COND_L=1/3, SW_COND_R=1/3); run(5)
    ok(all(par("BUS_" + b) == 0 for b in ("MAIN", "PRI", "SEC", "MON", "ACP", "ACM")) and par("BUS_BAT") == 1 and par("VOLT") == 0 and all(par("L_" + n) == 0 for n in ("GEN_L", "INST", "BOOST", "GEAR", "TRIM_R")) and par("GEAR_IND") == .5, "BATTERY OFF: tutto spento")
    put(SW_START_L=1); run(.2); put(SW_START_L=0); run(5); ok(param(101) == 0, "BATTERY OFF: il motorino non gira")
    put(SW_BATTERY=0); run(1); ok(abs(par("VOLT") * 30 - 24) < .5 and par("L_GEN_L") == par("L_GEN_R") == par("L_BOOST") == par("L_INST") == 1 and par("GEAR_IND") == 1 and par("ADI_FLAG") == 1, "BATTERY ON: 24 V, spie GEN, BOOST PUMP, INST PWR", round(par("VOLT") * 30, 1))
    ok(par("BUS_ACP") == 0 and par("ALT_FLAG") == 1, "a batteria, senza corrente alternata: bandierina OFF dell'altimetro")
    put(SW_START_L=1); run(.2); put(SW_START_L=0); run(3); ok(par("VOLT") == 0 and par("L_GEN_L") == 0 and par("L_BOOST") == 1 and par("BUS_MAIN") == 1, "motorino a batteria: primaria staccata, GEN spente"); run(3); ok(par("L_IGN") == 1, "START IGN dal 10%"); put(SW_COND_L=2/3); run(40)
    ok(abs(par("VOLT") * 30 - 28) < .01 and par("L_IGN") == par("L_BOOST") == par("L_GEN_L") == 0 and par("L_GEN_R") == 1, "primo motore in moto: 28 V, resta R GEN"); a0 = par("EGT_L") * 1200; put(SW_INST_PWR=1); run(3); ok(abs(par("EGT_L") * 1200 - a0 - 200) < 2 and par("L_INST") == 0, "INST PWR su INV NO.1: da scarico a ingresso turbina", round(a0), round(par("EGT_L") * 1200)); run(20); ok(par("AMP") < .25, "un generatore, sotto i 100 A", round(par("AMP") * 400))
    put(SW_GEAR=0); run(1); ok(par("GEAR_LEVER") == 0 and par("GEAR_POS") == 1 and par("L_GEAR") == 1 and par("L_PUMP") == 0, "maniglia su a terra: carrello fermo, rossa accesa"); put(SW_GEAR=1)
    for x, w in ((1, 1), (1/3, 1), (2/3, .5), (0, 0)):
        put(SW_FLAP=x); run(9); ok(abs(par("FLAPS") - w) < 1e-6, f"leva dei flap a {x:.2f}: flap a {w * 40:.0f} gradi")
    put(BARO=30.92); run(.1); ok(abs(par("ALT1000") * 10 + par("ALT100") - .92) < .05 or abs(par("ALT100") - .92) < .05, "regolazione 30.92: circa 920 ft", round(par("ALT100"), 2)); put(BARO=0)
    call("set_command", 310, C.c_float(1)); run(3); ok(param(101) > .64, "tasto di arresto ignorato con SYSTEMS vivo: lo esegue la Lua")
    put(SW_LTS_TEST=1); run(.1); ok(par("L_LOW") == par("L_IFF") == par("TONE_TIT") == par("SHAKER") == 1 and par("L_PUMP") == 0, "WARN LTS: spie, tono, scuotitore"); put(SW_LTS_TEST=0)
    # SYSTEMS morto a freddo: il tasto avvia lo stesso
    call("release"); total = 0.0; put(**dict({n: 0 for n in COLD}, SW_ALIVE=0, SW_BATTERY=-1)); world(1.9, 0); weight(1); call("set_internal_fuel", 700.0); call("cold_start"); weight(1); run(1)
    ok(all(par("BUS_" + b) == 1 for b in ("BAT", "MAIN", "PRI", "SEC", "MON", "ACP", "ACM")), "SYSTEMS morto: barre tutte alimentate"); call("set_command", 309, C.c_float(1)); run(60); ok(param(101) > .9 and param(201) > .9, "e il tasto avvia i due motori", round(param(101), 2), round(param(201), 2))
    call("set_command", 145, C.c_float(1)); run(6); ok(par("FLAPS") == .5, "e i tasti dei flap funzionano")
    call("release"); start("hot_start"); a = draw()
    run(1); ok(par("BUS_ACP") == 1 and par("ALT_FLAG") == 0, "con la corrente la bandierina sparisce")
    put(IFF_CAUT=1); run(.1); on_ = par("L_IFF"); put(IFF_CAUT=0); run(.1); ok(on_ == 1 and par("L_IFF") == 0, "spia IFF: la decide l'abitacolo")
    ok(len(net) <= 53 and {86, 87, 426, 427, 428, 437, 438} <= set(net) and all((a[i] == -77) == (i in NET) for i in net), f"net_animation: {len(net)} voci, scritte tutte quelle della DLL"); ok(a[114] == a[1] == a[4] == a[6] == -77, "114 e ammortizzatori mai scritti")
    for n in (0, 12, 191, 209, 422, 476): b = draw(n); ok(all(x == -77 for x in b[n:]), f"array di {n}: niente scritto oltre la fine")
    ok(a[38] == 0 and a[190] == a[191] == a[192] == 1 and a[200] == a[208] == 0, "a caldo: porte chiuse, posizione accese, formazione e faro spenti")
    lampi = []
    for _ in range(100): call("simulate", .02); b = draw(); lampi.append((b[193], b[194]))                  # 2 s = tre giri
    ok(all(min(x) < .01 and max(x) > .95 and sum(p <= .5 < q for p, q in zip(x, x[1:])) == 3 for x in zip(*lampi)) and max(map(min, lampi)) < .02, "anticollisione: 193 e 194 lampeggiano alternati, tre volte in 2 s")
    put(SW_EXT_MASTER=1, SW_WING_TAIL=-1, SW_FORM=1); run(.1); a = draw(); ok([round(a[i], 2) for i in (190, 191, 192, 200, 208, 195, 196, 197)] == [.3, .3, .3, 1, 1, 0, 0, 0], "WING & TAIL DIM, FORM BRT, faro; avvicinamento spente a terra")
    LUCI = (190, 191, 192, 193, 194, 200, 208); buio = lambda: max(max(draw()[i] for i in LUCI) for _ in range(40) if not call("simulate", .02))      # 0.8 s: piu' di un lampo
    ok(buio() > .9, "luci esterne accese prima dei due spegnimenti"); put(SW_EXT_MASTER=-1); run(.1); ok(buio() == 0, "EXT LTS MASTER su OFF: tutte le luci esterne a 0")
    put(SW_EXT_MASTER=1, SW_BATTERY=-1, SW_GEN_L=-1, SW_GEN_R=-1); run(.3); ok(par("BUS_SEC") == 0 and buio() == 0, "senza corrente: tutte le luci esterne a 0")
    put(SW_BATTERY=0, SW_GEN_L=1, SW_GEN_R=1); run(.2); put(SW_GEN_L=0, SW_GEN_R=0); run(.2); ok(buio() > .9, "corrente tornata: riaccese")
    ok(all(par("BUS_" + b) == 1 for b in ("BAT", "MAIN", "PRI", "SEC", "MON", "ACP", "ACM")) and par("BUS_ARM") == 0 and abs(par("VOLT") - 28 / 30) < 1e-6 and par("FM_SYS") == 1, "barre alimentate, 28 V, FM_SYS 1")
    ok(par("LT_CONS") == par("LT_HIGH") == 0 and par("LT_DIM") == 1 and par("ADI_FLAG") == par("AOA_FLAG") == par("RALT_FLAG") == 0 and abs(par("OAT") - 85 / 110) < 1e-6, "a caldo: luci interne spente, bandierine nascoste, 15 C")
    put(SW_CONSOLES=.6, SW_INSTRUMENTS=.5, SW_FLT_INSTR=.4, SW_FLOOD=1, SW_HIGH_INT=1, SW_R_CONSOLES=.3, SW_R_INSTR=.2, SW_STBY_COMP=1); run(2)
    ok([round(par("LT_" + n), 2) for n in ("CONS", "INST", "FLT", "FLOOD", "HIGH", "RCONS", "RINST", "SCOMP", "DIM")] == [.6, .5, .4, .6, 1, .3, .2, 1, .25], "ogni manopola accende il suo circuito")
    put(SW_PTT_PUMP=1, SW_LTS_TEST=-1); run(.1); ok(par("L_PUMP") == .25 and par("L_FIRE_L") == par("L_FIRE_R") == 1 and par("L_LOW") == 0, "spia premuta (attenuata) e FIRE DET"); put(SW_PTT_PUMP=0, SW_LTS_TEST=0, SW_CONSOLES=0, SW_INSTRUMENTS=0, SW_FLT_INSTR=0, SW_FLOOD=0, SW_HIGH_INT=0, SW_R_CONSOLES=0, SW_R_INSTR=0, SW_STBY_COMP=0); run(.1)
    call("set_current_state_body_axis", *[0.0] * 17, math.radians(7), 0.0, 0.0); run(3); ok(abs(par("SLIP") - .5) < .01 and par("ADI_BANK") > 0, "ala destra giu' 7 gradi: pallina a destra", round(par("SLIP"), 3)); world(1.9, 0); run(1)
    call("set_command", 10074, C.c_float(1)); run(3.1); ok(draw()[38] == 0, "tasto Canopy con SYSTEMS vivo: lo esegue la Lua")
    for q, i in (("FR", 38), ("FL", 87), ("RR", 426), ("RL", 427)):
        put(**{"SW_LOCK_" + q: 1}); run(3.1); a = draw(); ok([round(a[k], 3) for k in (38, 87, 426, 427)] == [.9 * (k == i) for k in (38, 87, 426, 427)] and abs(par("DOOR_" + q) - .9) < 1e-6 and abs(par("CANOPY") - .9) < 1e-6, f"maniglia {q}: si apre solo la sua porta ({i})"); put(**{"SW_LOCK_" + q: 0}); run(3.1)
    ok(draw()[38] == draw()[87] == draw()[426] == draw()[427] == 0, "richiuse"); put(SW_ALIVE=0); run(.1); call("set_command", 10074, C.c_float(1)); run(3.1); ok(all(abs(draw()[i] - .9) < 1e-6 for i in (38, 87, 426, 427)), "senza SYSTEMS il tasto le apre tutte"); call("set_command", 10074, C.c_float(1)); run(3.1); put(SW_ALIVE=1)
    ok(draw()[428] == 0, "tergicristallo a riposo"); put(SW_WIPER=1, SW_WIPER_FAST=1); run(.12); ok(abs(draw()[428] - 1) < .05, "FAST: a fondo corsa in 0.12 s", round(draw()[428], 3)); put(SW_WIPER=0); x = draw()[428]; run(1); ok(draw()[428] == x, "OFF: resta dov'e'"); put(SW_WIPER=-1); run(1); ok(draw()[428] == 0, "PARK: a destra"); put(SW_WIPER=0, SW_WIPER_FAST=0)
    ok(par("L_DOOR") == 0, "DOOR OPEN spenta a portellone chiuso"); call("set_command", 10089, C.c_float(1)); run(.1); ok(par("L_DOOR") > 0, "DOOR OPEN appena si stacca"); run(2.4); ok(abs(draw()[86] - .5) < .02, "tasto CargoDoor: portellone a meta' in 2.5 s", round(draw()[86], 3)); run(3); ok(draw()[86] == 1, "aperto"); call("set_command", 10089, C.c_float(1)); run(5.1); ok(draw()[86] == 0, "richiuso")
    call("set_command", 10107, C.c_float(1)); run(14); s_ = par("DOOR_OFF"), draw()[437]; run(1.2); ok(s_ == (0, 0) and par("DOOR_OFF") == draw()[437] == draw()[86] == 1 and par("L_DOOR") > 0, "tasto CargoDoorOff: smontato in 15 s, 437 e 86 a 1, DOOR OPEN accesa")
    q_ = []
    for j in (0, .5, 1, 0): put(JUMP=j); run(.1); q_.append((draw()[438], draw()[437], par("DOOR_OFF")))
    ok(q_ == [(0, 1, 1), (.5, 1, 1), (1, .75, 1), (0, 1, 1)], "luce di lancio: 438 spenta, ambra, verde; con la verde il 437 va a 0.75", q_)
    call("set_command", 10107, C.c_float(1)); run(10.2); ok(par("DOOR_OFF") == draw()[437] == 0 and draw()[86] == 1, "rimontato, aperto"); call("set_command", 10089, C.c_float(1)); run(5.1); ok(draw()[86] == 0, "e richiuso")
    call("set_command", 2101, C.c_float(1)); run(.1); ok(par("BRAKE_L") == par("BRAKE_R") == 1, "pedali dei freni in cabina"); dll.ed_fm_need_to_be_repaired.restype = C.c_bool
    ok(not dll.ed_fm_need_to_be_repaired(), "aereo intero")
    dll.ed_fm_set_immortal(C.c_bool(True)); call("on_damage", 84, 0.0); ok(not dll.ed_fm_need_to_be_repaired(), "immortale: danno ignorato"); dll.ed_fm_set_immortal(C.c_bool(False))
    for c in (-1, 200, 99999): call("on_damage", c, 0.0)
    ok(not dll.ed_fm_need_to_be_repaired(), "celle fuori campo ignorate")
    f0 = get("get_internal_fuel"); call("on_damage", 11, 0.2); run(10); ok(par("L_FIRE_L") == 1 and par("L_FIRE_R") == 0 and .3 < f0 - get("get_internal_fuel") < 1.2, "motore sinistro a 0.2: FIRE e perdita", round(f0 - get("get_internal_fuel"), 2), "kg in 10 s")
    call("on_damage", 11, 0.0); run(30); ok(param(101) < .3 and param(201) > .9, "motore sinistro a 0: si ferma, l'altro no", round(param(101), 2), round(param(201), 2))
    dll.ed_fm_repair(); run(.1); ok(not dll.ed_fm_need_to_be_repaired() and par("L_FIRE_L") == 0, "riparato"); put(SW_COND_L=1/3); run(1); put(SW_START_L=1); run(.2); put(SW_START_L=0); run(4); put(SW_COND_L=2/3); run(35); ok(param(101) > .64, "dopo la riparazione riparte", round(param(101), 2))
    dll.ed_fm_on_planned_failure(b"BOOST_PUMP"); run(.1); ok(par("L_BOOST") == 1, "avaria BOOST_PUMP"); dll.ed_fm_on_planned_failure(b"R_ENGINE"); run(20); ok(param(201) < .5 and par("L_FIRE_R") == 0, "avaria R_ENGINE: spento senza incendio", round(param(201), 2))
    ids = re.findall(r'id = "(\w+)"', lua.split("Failures = {")[1].split("\n\t},")[0]); core = ["BOOST_PUMP", "FLAPS", "HYD", "L_ENGINE", "R_ENGINE"]
    head = (pathlib.Path(__file__).parents[1] / "src/ov10_damage.h").read_text(encoding="utf-8"); known = set(core + ["L_FIRE", "R_FIRE"]) | set(re.findall(r'\{"(\w+)", K_', head.split("LIST[] = {")[1].split("};")[0]))
    ok(len(known) == 32 and set(core) <= set(ids) <= known and len(ids) == len(set(ids)), f"Failures di OV-10D.lua: {len(ids)} voci, tutte note alla DLL", set(ids) - known, "mancano", known - set(ids))
    call("release"); start("hot_start_in_air", True); run(.5)
    put(SW_GEAR=0, SW_MASTER_ARM=1); run(12); ok(par("GEAR_POS") == 0 and par("BUS_ARM") == 1, "carrello su, MASTER ARM: barra d'armamento"); put(SW_GEN_L=-1, SW_GEN_R=-1); run(.2); put(SW_GEN_L=0, SW_GEN_R=0); run(.2); ok(par("BUS_ARM") == par("BUS_MON") == 0 and par("BUS_PRI") == 1, "generatori sganciati: niente armamento"); put(SW_GEN_L=1, SW_GEN_R=1); run(.1); put(SW_GEN_L=0, SW_GEN_R=0)
    call("set_command", 430, C.c_float(1)); put(SW_GEAR=1); run(8); a = draw(); ok(sum(x > 0 for x in a[195:198]) == 1, "in volo a carrello giu': una sola luce d'avvicinamento", a[195:198])
    call("on_damage", 23, 0.0); run(.1); a = draw(); ok(a[190] == 0 and a[191] == a[192] == 1, "ala sinistra staccata: spenta la sua luce, non le altre", a[190:193]); dll.ed_fm_repair(); run(.1); ok(draw()[190] == 1, "riparata: riaccesa")
    # bussole: la declinazione arriva dal Lua (OV10_MAG_*), prua della griglia 090, 5 E, 60 di inclinazione, 45 N
    def fly(yaw, ax=0.0): a = [0.0] * 20; a[0], a[3], a[15] = ax, 100.0, -math.radians(yaw); call("set_current_state_body_axis", *a)
    call("release"); put(MAG_OK=1, MAG_VAR=40); start("hot_start_in_air", True); fly(90); run(.1); ok(par("MAG_OK") == 0 and abs(par("HSI") - .25) < 1e-6 and abs(par("STBY_COMP") - .25) < 1e-6, "senza NAVCOM: griglia, e la declinazione della missione di prima non conta", par("HSI") * 360)
    put(MAG_VAR=5, MAG_DIP=60, MAG_LAT=45, MAG_OK=1, SW_COMP_SLAVE=1, SW_COMP_SET=0); run(20); ok(abs(par("HSI") * 360 - 85) < .1 and abs(par("STBY_COMP") * 360 - 85) < .1, "declinazione 5 E: rosa e riserva a 085", round(par("HSI") * 360, 2), round(par("STBY_COMP") * 360, 2))
    put(SW_COMP_SET=1); run(1); put(SW_COMP_SET=0); run(.1); ok(abs(par("HSI") * 360 - 80) < .3 and par("COMP_ANN") == -1, "PUSH TO SET verso +: rosa a 080, indice sul punto", round(par("HSI") * 360, 2)); run(60); ok(abs(par("HSI") * 360 - 82.3) < .3, "SLAVED: dopo un minuto 2.5 gradi in meno d'errore", round(par("HSI") * 360, 2))
    put(SW_COMP_SLAVE=0); h = par("HSI"); run(60); ok(par("COMP_ANN") == 0 and abs((h - par("HSI")) * 360 - .177) < .01, "FREE: precessione 0.18 gradi al minuto", round((h - par("HSI")) * 360, 3)); put(SW_COMP_SLAVE=1)
    fly(90, 1.0); run(20); ok(par("STBY_COMP") * 360 < 80 and abs(par("HSI") * 360 - 85) < 5, "accelerando verso est la riserva segna verso nord, la rosa no", round(par("STBY_COMP") * 360, 1)); fly(90); put(MAG_OK=0, MAG_VAR=0)
    dll.ed_fm_on_planned_failure(b"HYD"); put(SW_GEAR=0); run(5); ok(par("GEAR_POS") == 1 and par("L_HYDP") == 1 and par("L_PUMP") == 0, "HYD: carrello bloccato giu', spia HYD PRESS")
    dll.ed_fm_repair(); run(12); ok(par("GEAR_POS") == 0 and par("L_HYDP") == 0, "riparato: rientra")
    class Ev(C.Structure): _fields_ = [("type", C.c_uint), ("msg", C.c_char * 512), ("p", C.c_float * 16)]
    ev = Ev(); dll.ed_fm_pop_simulation_event.restype = C.c_bool
    for n in (9, 1): call("set_current_state_body_axis", 0.0, 9.80665 * (n - 1.0), 0.0, 100.0, 0.0, 0.0, *[0.0] * 14); run(1)
    got = []
    while dll.ed_fm_pop_simulation_event(C.byref(ev)) and len(got) < 40: got.append((ev.type, ev.p[0], round(ev.p[1], 2)))
    E_, S_ = param(ENUM["ED_FM_STICK_FORCE_CENTRAL_PITCH"]), param(ENUM["ED_FM_STICK_FORCE_FACTOR_PITCH"])
    if "--opzioni" in sys.argv:
        ok(got == [] and not dll.ed_fm_need_to_be_repaired(), "9 g di urto (accelerazione di DCS, non portanza): nessun danno", got)
        dll.ed_fm_repair(); world(500, 100); call("set_command", 95, C.c_float(1)); run(.3); t = par("TRIM_E"); c = param(ENUM["ED_FM_STICK_FORCE_CENTRAL_PITCH"])
        ok(t > 0 and abs(c - t / 2) < 1e-6 and .15 < S_ < 1 and param(ENUM["ED_FM_STICK_FORCE_SHAKE_FREQUENCY_PITCH"]) == 12, "ritorno di forza: centro = trim, durezza", round(c, 3), round(S_, 2))
        ok(abs(draw()[15]) < 1e-6, "il trim non si somma piu' alla barra")
    else:
        ok(got == [] and not dll.ed_fm_need_to_be_repaired(), "9 g di urto (accelerazione di DCS, non portanza): nessun danno", got); ok(E_ == S_ == 0, "ritorno di forza spento")
    call("release")

    # ---- danni [reference/dcs/08_danni.md]
    def seed(n): C.CDLL("ucrtbase")._putenv(f"OV10_DMG_SEED={n}".encode())
    def events():
        out = []
        while dll.ed_fm_pop_simulation_event(C.byref(ev)):
            out.append((ev.type, int(ev.p[0]), [round(x, 3) for x in ev.p[1:9]]))
            if len(out) > 100: ok(False, "il giro degli eventi non finisce"); break
        return out
    def hit(c, x): call("on_damage", c, x)
    def fail(n): dll.ed_fm_on_planned_failure(n.encode())
    DMG = ["PITOT", "AOA", "GYRO", "FLIR", "UHF", "TACAN", "COMPASS", "INV3", "OXY", "LAMP", "GUN_L", "GUN_R", "PILOT", "OBS", "SMOKE", "FM1", "FM2", "HF", "IFF"]
    def dmg(): return {n: par("DMG_" + n) for n in DMG if par("DMG_" + n)}
    def fly(n=1):
        seed(n); start("hot_start_in_air", True); put(SW_GEAR=0); events(); run(1)
    def level(v=100.0): world(500, v); call("set_current_state_body_axis", 0.0, 0.0, 0.0, float(v), 0.0, 0.0, *[0.0] * 14)
    fly(); ok(dmg() == {} and events() == [] and not dll.ed_fm_need_to_be_repaired(), "aereo intero: nessun parametro di danno, nessun evento")
    for f_, want in (("PITOT", "PITOT"), ("AOA", "AOA"), ("GYRO", "GYRO"), ("FLIR", "FLIR"), ("UHF", "UHF"), ("TACAN", "TACAN"), ("COMPASS", "COMPASS"), ("INV3", "INV3"), ("FM1", "FM1"), ("FM2", "FM2"), ("HF", "HF"), ("IFF", "IFF")):
        fail(f_); run(.1); x = dmg(); dll.ed_fm_repair(); run(.1)
        if x != {want: 1} or dmg(): ok(False, "avaria", f_, x, dmg())
    ok(True, "12 avarie d'impianto: ognuna solo il suo parametro, riparate a zero")
    fail("NIENTE"); run(.1); ok(not dll.ed_fm_need_to_be_repaired(), "avaria sconosciuta ignorata")
    hit(90, .4); hit(91, .7); run(.1); x = dmg(); ok(abs(x["PILOT"] - .6) < 1e-6 and abs(x["OBS"] - .3) < 1e-6 and len(x) == 2, "equipaggio ferito: sfumato", x); dll.ed_fm_repair()
    # stesso seme stessi guasti; semi diversi, guasti diversi
    def salvo(n):
        fly(n); [hit(c, .4) for c in (0, 3, 9, 10, 82, 56, 57)]; run(.1); x = tuple(sorted(dmg())); call("release"); return x
    S = [salvo(n) for n in (1, 1, 2, 3, 4, 5, 6)]; ok(S[0] == S[1] and len(set(S)) > 3, "seme fissato: guasti ripetibili; altri semi, altri guasti", S[0], len(set(S)), "diversi su 6")
    # incendio di gondola: spia, fuoco visibile, danno raccontato una volta sola, spegnimento
    fly(); fail("L_FIRE"); run(.1); e0 = events(); ok([(t_, i) for t_, i, _ in e0] == [(3, 1)] and e0[0][2][:3] == [.3, 0, -2.2] and e0[0][2][7] > 0 and par("L_FIRE_L") == 1 and par("L_FIRE_R") == 0, "incendio a sinistra: evento di fuoco e spia", e0)
    seen_, sizes = {}, []
    for _ in range(240):
        run(.5)
        for t_, i, q in events():
            if t_ == 3: sizes.append((i, q[7]))
            else: x = round(1 - q[0], 3); seen_.setdefault(i, []).append(x); hit(i, round(x * 252) / 252)      # DCS rimanda indietro l'integrita' a scatti
    ok(seen_.get(11, [1])[-1] == 0 and all(a > b for v in seen_.values() for a, b in zip(v, v[1:])) and len(seen_[11]) <= 21 and 35 in seen_ and 84 in seen_, "non combattuto: motore, gomma, ala; ogni valore una volta sola e sempre in calo", {k: (len(v), v[-1]) for k, v in seen_.items()}, "fuochi", len(sizes))
    ok(all(map(math.isfinite, forces())) and get("get_shake_amplitude") > 0, "forze finite e scuotimento", round(get("get_shake_amplitude"), 3))
    dll.ed_fm_repair(); e1 = events(); ok(e1 and all(t_ == 3 and q[7] == 0 for t_, i, q in e1) and events() == [], "riparazione: DCS riceve lo spegnimento dei fuochi", [i for _, i, _ in e1]); call("release")
    out_ = 0
    for n in range(1, 13):
        fly(n); fail("R_FIRE"); run(8); events(); put(SW_COND_R=0, SW_FUEL_SOV_R=1); run(40); out_ += par("L_FIRE_R") == 0; off = [q[7] for t_, i, q in events() if t_ == 3 and i == 2][-1:] == [0]; bad += off != (par("L_FIRE_R") == 0); put(SW_COND_R=1, SW_FUEL_SOV_R=0); call("release")
    ok(9 <= out_ <= 12, "FEATHER & FUEL SHUT-OFF e FUEL EMERG SHUT OFF dopo 8 s: domato", out_, "volte su 12")
    fly(); dll.ed_fm_set_immortal(C.c_bool(True)); hit(11, .1); run(30); ok(par("L_FIRE_L") == 0 and events() == [] and not dll.ed_fm_need_to_be_repaired(), "immortale: ne' danni ne' incendio"); fail("L_FIRE"); run(60); ok([t_ for t_, *_ in events() if t_ == 2] == [], "immortale con avaria L_FIRE: brucia senza consumare le celle"); dll.ed_fm_set_immortal(C.c_bool(False)); call("release")
    # olio: lancetta, bandiera
    fly(); fail("L_OIL"); p0 = param(ENUM["ED_FM_ENGINE_1_OIL_PRESSURE"]) / 6894.76; psi = []
    for _ in range(80): run(1); psi.append(param(ENUM["ED_FM_ENGINE_1_OIL_PRESSURE"]) / 6894.76)
    wob = sum((a - b) * (b - c) < 0 for a, b, c in zip(psi, psi[1:], psi[2:])); ok(p0 > 60 and wob > 5 and psi[-1] == 0 and param(201) > .9 and param(101) < .9, "L_OIL: la pressione oscilla, poi zero e giri giu'; l'altro motore gira", round(p0), wob, round(param(101), 2)); call("release")
    # corrente
    fly(); fail("L_GEN"); run(1); ok(par("L_GEN_L") == 1 and par("L_GEN_R") == 0 and par("BUS_MON") == 1, "L_GEN: spia, le barre restano"); fail("R_GEN"); run(1); ok(par("L_GEN_R") == 1 and par("BUS_MON") == par("BUS_SEC") == 0 and par("BUS_PRI") == 1, "anche R_GEN: solo la primaria"); dll.ed_fm_repair(); run(1)
    fail("INV1"); run(.5); a_ = par("BUS_ACP"), par("L_INST"); put(SW_INST_PWR=-1); run(.5); ok(a_ == (0, 1) and par("BUS_ACP") == 1 and par("L_INST") == 0, "INV1: spia INST PWR, INV NO.2 rimedia"); put(SW_INST_PWR=1); dll.ed_fm_repair(); fail("INV2"); run(.5); ok(par("BUS_ACM") == 0 and par("BUS_ACP") == 1, "INV2: resta la c.a. degli strumenti"); call("release")
    # strumenti
    fly(); level(100); run(2); v0 = par("ASI"); fail("PITOT"); run(.5); level(130); run(3); v1 = par("ASI"); dll.ed_fm_repair(); run(2); ok(abs(v1 - v0) < .005 and par("ASI") > v0 + .05, "PITOT: velocita' ferma mentre l'aereo accelera", round(v0, 3), round(v1, 3), round(par("ASI"), 3))
    fly(); level(100); run(1); u0 = par("AOA_UNITS"); fail("AOA"); call("set_current_state_body_axis", 0.0, 0.0, 0.0, 100.0, -20.0, 0.0, *[0.0] * 14); run(2); u1 = par("AOA_UNITS"); dll.ed_fm_repair(); run(2); ok(abs(u0 - u1) < 1e-6 and abs(par("AOA_UNITS") - u0) > 1e-3, "AOA: indice incastrato", u0, u1, par("AOA_UNITS"))
    fly(); level(); run(1); b0 = par("ADI_BANK"); fail("GYRO"); run(60); b1 = par("ADI_BANK"); dll.ed_fm_repair(); run(5); ok(abs(b1 - b0) > .1 and abs(par("ADI_BANK") - b0) < .02 and par("ADI_FLAG") == 0, "GYRO: orizzonte che si corica senza bandierina", round(b0, 3), round(b1, 3)); call("release")
    # idraulica e sterzo; comandi
    fly(); level(); fail("L_TAIL_CABLE"); call("set_command", 2001, C.c_float(1)); run(1); a_ = draw()[15]; fail("R_TAIL_CABLE"); run(1); ok(a_ != 0 and draw()[15] == 0, "comandi di coda: una via basta, due tagli e l'equilibratore non risponde", round(a_, 2)); call("set_command", 2001, C.c_float(0)); dll.ed_fm_repair()
    fail("R_AIL_CABLE"); call("set_command", 2002, C.c_float(1)); run(1); a_ = draw(); ok(a_[11] == 0 and a_[12] != 0, "R_AIL_CABLE: fermo solo il destro"); call("set_command", 2002, C.c_float(0)); call("release")
    ok(taxi() != 0, "sterzo sano"); fail("NWS"); run(.1); ok(steer() == 0 and param(ENUM["ED_FM_SUSPENSION_0_WHEEL_SELF_ATTITUDE"]) == 1, "NWS: ruotino libero"); call("release"); call("set_command", 2003, C.c_float(0))
    # carburante: perdita da un lato, ala esterna persa, conti della massa sempre in pari
    fly(); drain(); g0 = get("get_internal_fuel"); fail("L_FUEL_LEAK"); mom = 0
    tot0 = total
    for _ in range(60):
        call("simulate", 1/50)
        for v in drain(): mom += v[0] * v[3]
        for _ in range(49):
            call("simulate", 1/50)
            for v in drain(): mom += v[0] * v[3]
    lost = g0 - get("get_internal_fuel"); ok(lost > 15 and abs(total - tot0 + lost) < .05 and mom > 15, f"L_FUEL_LEAK, 60 s: usciti {lost:.1f} kg, massa in pari ({total - tot0:.1f}), destra piu' pesante di {mom:.1f} kg*m")
    dll.ed_fm_unlimited_fuel(C.c_bool(True)); g1 = get("get_internal_fuel"); run(30); ok(get("get_internal_fuel") == g1, "carburante illimitato: i fori non lo consumano"); dll.ed_fm_unlimited_fuel(C.c_bool(False)); call("release")
    fly(); drain(); m0, g0 = total, get("get_internal_fuel"); hit(24, 0.0); run(.1); lost = g0 - get("get_internal_fuel"); r_ = forces(); ok(100 < lost < 115 and abs(m0 - total - lost - 120) < .3, "ala esterna destra persa: via il serbatoio e 120 kg di struttura", round(lost, 1), round(total - m0, 1))
    call("set_internal_fuel", 735.9); ok(get("get_internal_fuel") < 735.9 - 100, "non si riempie piu' del possibile", round(get("get_internal_fuel"))); dll.ed_fm_repair(); run(.1); drain(); call("release")
    fly(); hit(23, 0.0); run(.1); l_ = forces(); call("release"); ok(l_[3] * r_[3] < 0 and abs(l_[3] + r_[3]) < .02 * abs(r_[3]) and abs(r_[3]) > 3000, "ali esterne: rollio opposto e uguale, N*m", round(l_[3]), round(r_[3]))
    # riparazione e missione dopo: serbatoi pari e capienza intera. DCS da' il carburante prima della partenza
    def side(f_, s):
        global total; total = 0.0; world(500, 100); call("set_internal_fuel", 735.9); call("hot_start_in_air"); m = 0.0
        def go(t):
            nonlocal m
            for _ in range(round(t / .02)):
                call("simulate", .02)
                for v in drain(): m += v[0] * v[3]
        go(.1); f_(); go(s); a = m; dll.ed_fm_repair(); go(5); call("release"); return a, m
    for t_, f_, s in (("perdita", lambda: fail("L_FUEL_LEAK"), 60), ("ala esterna persa", lambda: hit(24, 0.0), 1)):
        a_, b_ = side(f_, s); ok(abs(a_) > 15 and abs(b_) < .1, f"{t_}, poi riparato: nessuno sbilanciamento, kg*m", round(a_, 1), round(b_, 3))
    world(500, 100); call("set_internal_fuel", 735.9); call("hot_start_in_air"); hit(23, 0.0); run(1); call("release"); call("set_internal_fuel", 735.9); call("hot_start_in_air"); ok(abs(get("get_internal_fuel") - 735.9) < .01, "ala persa e missione nuova: di nuovo il pieno intero", round(get("get_internal_fuel"), 1)); call("release")
    # volo del 28/12: sonda ferma da fermo e col vento in coda, pedali a riposo, un tocco di trim, passo dell'elica, registro
    start("hot_start"); seen_ = set()
    for i in range(300):
        call("set_current_state_body_axis", 0.0, 0.0, 0.0, *((.01, -.02, 0.0), (-.02, .01, 0.0), (-4.0, .1, 0.0))[i % 3], *[0.0] * 14); call("simulate", .02); seen_.add(round(par("AOA_UNITS"), 3))
    ok(len(seen_) == 1, "sonda AOA: da fermo e col vento in coda non si muove", sorted(seen_)[:3], sorted(seen_)[-1])
    call("set_command", 2112, C.c_float(-.86)); call("set_command", 2113, C.c_float(-.8)); run(.1); r_ = par("BRAKE_L"), par("BRAKE_R"), param(ENUM["ED_FM_SUSPENSION_1_RELATIVE_BRAKE_MOMENT"]); call("set_command", 2112, C.c_float(1)); run(.1); ok(r_ == (0, 0, 0) and par("BRAKE_L") == 1, "pedali a riposo a 0.07 e 0.10: ruote libere; a fondo 1", r_); call("set_command", 2101, C.c_float(-1))
    t0 = par("TRIM_E")
    for _ in range(8): call("set_command", 95, C.c_float(1)); run(.0125, .0125)
    call("set_command", 215, C.c_float(1)); run(.1); t1 = par("TRIM_E"); ok(0 < t1 - t0 < .008, "un tocco di trim di 0.1 s: meno di mezzo punto su cento", round(t1 - t0, 4))
    a_ = draw(); ok(a_[498] == 1 and a_[490:492] == a_[407:409] and a_[492:494] == a_[413:415] and a_[494] > .99 and a_[496] == 0, "eliche nostre: 490..498", a_[490:499])
    p_ = [(param(ENUM[f"ED_FM_PROPELLER_{k}_PITCH"]), draw()[412 + k]) for k in (1, 2)]; ok(all(a_ != 0 and abs(a_ - b_) < 1e-6 for a_, b_ in p_), "passo dell'elica: DCS riceve lo stesso valore di 413 e 414", p_)
    for i in range(4000): call("set_command", 2001, C.c_float(math.sin(i / 60))); [call("set_command", c_, C.c_float(d_ + .25 + math.sin(i / 80) / 8)) for c_, d_ in ((10090, 3), (10114, 2))]; call("set_command", 95, C.c_float(1)); run(.0125, .0125)
    call("set_command", 2001, C.c_float(0)); call("release"); n_ = sum("comando" in x for x in told[-1].splitlines()); ok(150 < n_ < 900, "registro: 50 s di assi e trim mossi a ogni fotogramma, righe", n_); n_ = [told[-1].count(f"comando {c_} ") for c_ in (10090, 10114)]; ok(min(n_) > 100, "registro: gli assi impacchettati si seguono come gli altri, righe", n_)
    # sterzo: conta la velocita' al suolo, non il vento
    start("hot_start"); call("set_command", 2003, C.c_float(1)); w_ = []
    for v_, a_ in ((0.0, 0.0), (0.0, -10.3), (10.3, 0.0), (10.3, -10.3)):
        call("set_current_state_body_axis", 0.0, 0.0, 0.0, v_, 0.0, 0.0, a_, *[0.0] * 13); run(2); w_.append(round(-math.degrees(param(ENUM["ED_FM_SUSPENSION_0_WHEEL_YAW"])), 1))
    ok(w_[0] == w_[1] == 55 and w_[2] == w_[3] < 12, "sterzo: 55 gradi da fermo e meno a 20 kt, con e senza 20 kt di vento contro", w_); call("set_command", 2003, C.c_float(0)); call("release")
    # ---- urto col suolo [ov10_crash.h]: si scende a velocita' costante fino al contatto, poi fermi per 3 s. Ritorna le celle mandate a DCS con il danno, in ordine
    def arrive(vs, v=40.0, wheels=False, roll=0.0, celle=(), dt=.006, dopo=3.0):
        if wheels: put(SW_GEAR=1); run(8)
        [hit(c, 0.0) for c in celle]; events(); out, agl, t = [], 6.0, 0.0
        while t < 6.0 / vs + dopo:
            fermo = agl <= (1.9 if wheels else 1.2)
            call("set_current_state", 0.0, 0.0, 0.0, float(v), 0.0 if fermo else -float(vs), 0.0, 0.0, agl, *[0.0] * 11); call("set_current_state_body_axis", 0.0, 0.0, 0.0, float(v), 0.0, 0.0, *[0.0] * 11, roll, 0.0, 0.0)
            if wheels and agl < 2.2: weight(1)
            call("simulate", dt); drain(); out += [(i, round(q[0], 3)) for t_, i, q in events() if t_ == 2]; agl -= 0 if fermo else vs * dt; t += dt
        weight(0); return out
    SCHIANTO = {0, 3, 9, 10, 11, 12, 82, 90, 91}; CODA = {35, 36, 55, 56, 57}
    def distrutto(e): z = [i for i, x in e if x == 1]; return len(z) == len(set(z)) and SCHIANTO | CODA <= set(z) and set(z[:9]) == SCHIANTO
    fly(); ok(arrive(5.5, wheels=True) == [] and not dll.ed_fm_need_to_be_repaired(), "sulle ruote a 5.5 m/s: nessun danno"); call("release")
    fly(); e0 = arrive(2.7); ok({i for i, _ in e0} == {9, 10, 11, 12, 82} and max(x for _, x in e0) < .5 and param(101) < .5 and param(201) < .5, "pancia a 2.7 m/s: danni, motori fermi, non distrutto", e0); dll.ed_fm_repair(); ok([x for x in events() if x[0] == 2] == [] and not dll.ed_fm_need_to_be_repaired(), "riparato"); call("release")
    fly(); e0 = arrive(7); ok({i for i, x in e0 if x == .7} == {9, 10, 82} and not any(x > .7 for _, x in e0), "pancia a 7 m/s: cella 82 a danno 0.7, sotto quello che accende il fuoco di DCS", e0); call("release")
    for n_, k_ in (("pancia a 9.5 m/s", dict(vs=9.5)), ("in picchiata a 30 m/s", dict(vs=30, v=70.0)), ("sulle ruote a 12 m/s", dict(vs=12, wheels=True)), ("di taglio", dict(vs=2, roll=1.5)), ("ala esterna gia' persa, 5 m/s", dict(vs=5, celle=(24,)))):
        fly(); e0 = arrive(**k_); ok(distrutto(e0), n_ + ": distrutto, ogni cella a zero una volta sola, ali e coda dopo un secondo", len(e0)); call("release")
    fly(); arrive(9.5); dll.ed_fm_repair(); run(.1); e0 = [x for x in events() if x[0] == 2]; ok(e0 == [] and not dll.ed_fm_need_to_be_repaired() and dmg() == {}, "riparato dopo lo schianto: tutto a zero"); level(); run(2); ok([x for x in events() if x[0] == 2] == [] and distrutto(arrive(9.5)), "e un altro schianto conta di nuovo"); call("release")
    fly(); dll.ed_fm_set_immortal(C.c_bool(True)); e0 = arrive(30); ok(e0 == [] and not dll.ed_fm_need_to_be_repaired(), "immortale: niente"); dll.ed_fm_set_immortal(C.c_bool(False)); call("release")
    fly(); arrive(3.5, celle=(23, 24)); call("release")
    # verso delle fiamme, argomenti 485-488
    fly(); level(); run(3); a_ = draw(); ok(a_[485] < .04 and a_[487] == 1 and 0 <= a_[488] < 1, "scia delle fiamme in volo: indietro, distesa", a_[485:489]); call("release"); start("hot_start"); run(3); a_ = draw(); ok(abs(a_[485] - .5) < 1e-3 and abs(a_[486]) < 1e-3 and a_[487] == 0, "da fermo: in su", a_[485:489]); fail("L_FIRE"); run(3); f_ = draw()[480]; hit(82, .1); run(1.1); ok(f_ > 0 and draw()[480] == 0, "quando brucia DCS le nostre fiamme si spengono", round(f_, 2)); call("release")
    # la missione dopo parte pulita
    fly(); fail("L_FIRE"); fail("PITOT"); [hit(c, 0.0) for c in (23, 56, 85, 90)]; run(5); call("release"); total = 0.0; fly(); clean = forces(); ok(dmg() == {} and events() == [] and not dll.ed_fm_need_to_be_repaired() and par("L_FIRE_L") == 0, "missione dopo: nessun danno rimasto"); call("release"); fly(); ok(forces() == clean, "e vola identica"); call("release")
    # ogni cella a caso: mai NaN, sempre riparabile
    good = True
    for c in list(range(0, 100)):
        fly(c + 1); hit(c, .5); run(.2); hit(c, 0.0); run(1); events(); good = good and all(map(math.isfinite, forces())) and all(math.isfinite(par("DMG_" + n)) for n in DMG); dll.ed_fm_repair(); events(); good = good and not dll.ed_fm_need_to_be_repaired(); call("release")
    ok(good, "100 celle distrutte una alla volta: forze finite, riparabili")
    # ---- portellone di carico aperto in volo [ND 5-14]: DOOR OPEN, tremolio, flap interno sinistro a rischio; massa e carichi diversi sotto le ali
    def bay_flight(n, opened=True, immortal=False):
        seed(n); start("hot_start")
        if opened: call("set_command", 10089, C.c_float(1)); run(5.2)
        weight(0); level(); put(SW_GEAR=0); run(6); events(); dll.ed_fm_set_immortal(C.c_bool(immortal))
        sh, yaw = [], []
        for _ in range(100): call("simulate", .02); drain(); sh.append(get("get_shake_amplitude")); yaw.append(forces()[4])
        lamp, arg = par("L_DOOR"), draw()[86]; level(62); put(SW_FLAP=1); run(9); e = [x for x in events() if x[0] == 2]; dll.ed_fm_set_immortal(C.c_bool(False)); dll.ed_fm_repair(); put(SW_FLAP=0); call("release")
        return lamp, arg, max(sh), max(yaw) - min(yaw), e
    shut, open_ = bay_flight(1, False), bay_flight(1)
    ok(shut[:2] == (0, 0) and shut[4] == [] and open_[0] > 0 and open_[1] == 1, "portellone in volo: chiuso spia spenta, aperto spia accesa e resta aperto")
    ok(open_[2] - shut[2] > .04 and open_[3] > shut[3] + 1000, "aperto a 100 m/s: scuotimento e imbardata alterna, N*m", round(open_[2] - shut[2], 3), round(open_[3]), "chiuso", round(shut[3]))
    many = [bay_flight(n)[4] for n in range(1, 25)]; hurt = [e for e in many if e]
    ok(5 <= len(hurt) <= 19 and all(len(e) == 1 and e[0][1] == 37 and .3 <= e[0][2][0] <= .7 for e in hurt), f"flap giu' col portellone aperto: flap interno sinistro colpito in {len(hurt)} voli su 24", hurt[:1])
    # smontato per i lanci [TACMAN 10-98]: le due strade della casella dell'editor, una volta per missione
    prop = lambda x: dll.ed_fm_set_property_numeric(b"CargoDoorRemoved", C.c_float(x))
    prop(1); off_ = bay_flight(1, False); ok(off_[0] > 0 and off_[1] == 1 and abs(off_[2] - shut[2]) < .01 and abs(off_[3] - shut[3]) < 100 and "ed_fm_set_property_numeric" in told[-1], "smontato dall'editor: spia accesa, 86 a 1, vola come chiuso", off_[:4], shut[:4])
    many = []
    for n in range(1, 13): prop(1); many += bay_flight(n, False)[4]
    ok(many == [], "smontato: flap giu' in volo senza danni"); ok(bay_flight(1, False)[1] == 0, "missione dopo: di nuovo montato")
    put(PROP_DOOR_OFF=1); start("hot_start"); run(.1); a_ = draw()[437]; call("set_command", 10107, C.c_float(1)); run(10.2); ok(a_ == 1 and draw()[437] == 0, "da systems.lua: smontato subito, e il rimontaggio vale"); put(PROP_DOOR_OFF=0); call("release")
    # stazione 8, finestra di riarmo: conta il cambio, il tasto resta valido, in volo non si rimonta
    start("hot_start"); run(.1); a_ = draw()[437]; put(STA_DOOR=1); run(.1); b_ = draw()[437]; put(STA_DOOR=0); run(.1); c_ = draw()[437], draw()[86]
    ok(a_ == 0 and b_ == 1 and c_ == (0, 1), "riarmo: smontato e rimontato (aperto) subito", a_, b_, c_)
    put(STA_DOOR=1); run(.1); call("set_command", 10107, C.c_float(1)); run(10.2); ok(draw()[437] == 0, "riarmo e poi tasto: vince l'ultimo"); put(STA_DOOR=0); run(.1); ok(draw()[437] == 0 and draw()[86] == 1, "stazione svuotata a portellone gia' rimontato: niente cambia"); call("release")
    put(STA_DOOR=1); fly(); run(.1); a_ = draw()[437]; put(STA_DOOR=0); run(.5); ok(a_ == 1 and draw()[437] == 1, "partenza in volo gia' smontato; in volo non si rimonta"); call("release"); start("hot_start"); run(.1); ok(draw()[437] == 0, "missione dopo: montato"); call("release")
    ok(not any(bay_flight(n, immortal=True)[4] for n in range(1, 9)), "immortale: nessun danno")
    fly(); level(); run(1); y0 = forces()[4]; put(STORES_DI_Y=100); run(.1); y1 = forces()[4]; put(STORES_DI_Y=-100); run(.1); y2 = forces()[4]; put(STORES_DI_Y=0); run(.1)
    ok(y1 < y0 - 50 and abs((y1 - y0) + (y2 - y0)) < .1 * abs(y1 - y0), "STORES_DI_Y + (piu' resistenza a destra): muso a destra, momento y di DCS negativo", round(y1 - y0), round(y2 - y0), "N*m"); call("release")
    fly(); mass = lambda m, x=.03: call("set_current_mass_state", float(m), x, 0.0, 0.0, 15500.0, 30500.0, 17500.0); n0 = len(told); [mass(m) for m in (4600, 4640, 4680)]; mass(5180, -.05); mass(4700); call("release")
    ok(told[-1].count("MASSA di colpo") == 2 and "MASSA di colpo 4680 -> 5180 kg, cg x 0.030 -> -0.050" in told[-1], "massa cambiata di colpo di oltre 50 kg: una riga nel registro; la prima e i passi piccoli no")
    ok(told[-1].count("INERZIE di DCS") == 3, "inerzie di DCS nel registro: alla prima chiamata e quando la massa cambia di oltre 200 kg", told[-1].count("INERZIE di DCS"))
    # velocita' oltre i limiti [ND 1-62]: flap a 40 gradi (130 KIAS) e aereo pulito (350 KIAS)
    def fast(v, secs, flap=0, immortal=False):
        fly(); level(62); put(SW_FLAP=flap); run(12); level(v); events(); dll.ed_fm_set_immortal(C.c_bool(immortal)); run(secs)
        e = {i for t_, i, q in events()}; need = bool(dll.ed_fm_need_to_be_repaired()); dll.ed_fm_set_immortal(C.c_bool(False)); put(SW_FLAP=0); call("release"); return len(e), need, told[-1]
    a_, b_, c_ = fast(75, 5, 1), fast(90, 5, 1), fast(90, 5, 1, True)
    ok(a_[:2] == (0, False) and b_[0] == 1 and "flap esterno" in b_[2] and c_[:2] == (0, False), "flap 40: a 146 kt niente, a 175 se ne stacca uno, immortale niente", a_[:2], b_[:2], c_[:2])
    a_, b_, c_, d_ = fast(200, 60), fast(217, 30), fast(235, 5), fast(235, 5, 0, True)
    ok(a_[:2] == (0, False), "389 kt per un minuto (1.11 volte il limite): solo scuotimento", a_[:2])
    ok(b_[1] and "usura" in b_[2] and "staccata" not in b_[2] and "distrutto" not in b_[2], "422 kt per 30 s (1.20 volte): usura, nessun pezzo perso", b_[:2])
    ok(c_[0] > 0 and ("staccata" in c_[2] or "distrutto" in c_[2]) and d_[:2] == (0, False), "457 kt (1.3 volte): un pezzo se ne va entro 5 s, immortale niente", c_[:2], d_[:2])

    # ---- raffiche distribuite [ov10_gust.h]: vento di DCS in assi terra, quattro punti in assi corpo; variometro in ritardo
    class Pnt(C.Structure): _fields_ = [("pos", D * 3), ("wind", D * 3)]
    class Fld(C.Structure): _fields_ = [("field", C.POINTER(Pnt)), ("n", C.c_uint), ("size", C.c_uint), ("space", C.c_int)]
    def air(w=(0.0, 0.0, 0.0), points=None, body=(0.0, 0.0, 0.0)):
        """un passo col vento w; points(pos) -> vento in quel punto, come farebbe DCS. Il vento dell'aereo (body) resta a parte: cosi' si vede solo l'effetto della differenza"""
        if points:
            f = Fld(None, 0, 48, 0); dll.ed_fm_wind_vector_field_update_request(C.byref(f)); assert f.n == 4 and f.size == 48 and f.space == 0
            for j in range(f.n): f.field[j].wind[:] = points(list(f.field[j].pos))
            dll.ed_fm_wind_vector_field_done()
        call("set_atmosphere", 0.0, 288.15, 340.0, 1.225, 101325.0, *map(float, w)); call("set_current_state_body_axis", 0.0, 0.0, 0.0, 100.0, 0.0, 0.0, *map(float, body), *[0.0] * 11); call("simulate", .01); drain(); return forces()
    if hasattr(dll, "ed_fm_wind_vector_field_update_request"):
        n0 = len(told)
        def calm(**k): fly(); level(); run(2); [air() for _ in range(50)]; f = air(**k); call("release"); return f
        f0 = calm(); f1 = calm(w=(0.0, 0.0, 4.0)); f2 = calm(points=lambda q: (0.0, .5 * q[2], 0.0)); f3 = calm(points=lambda q: (0.0, 50 + .5 * q[2], 0.0)); f4 = calm(points=lambda q: (0.0, 0.0, 0.0))
        ok(f0 == f4, "vento uguale nei quattro punti: forze identiche a prima"); ok(f1[4] - f0[4] < -500, "raffica laterale verso destra: la coda la sente dopo, momento y di DCS negativo; rollio", round(f1[4] - f0[4]), round(f1[3] - f0[3]))
        usa = "--opzioni" in sys.argv      # OV10_GUST_FIELD: 2 nella DLL delle opzioni, 1 (solo registro) in quella normale
        ok(f2[3] - f0[3] < -5000 if usa else f2 == f0, "aria che sale sotto l'ala destra: rollio a sinistra" if usa else "vento diverso nei punti: solo misurato, forze identiche", round(f2[3] - f0[3]), "N*m"); ok(f3 == f0, "se al centro il vento dei punti non torna, i punti si scartano")
        t = "".join(told[n0:]); ok(t.count("VENTO in quattro punti: DCS risponde") == 3 and t.count("SCARTATO") == 1 and t.count("usato" if usa else "solo misurato") == 2, "vento in quattro punti: riga nel registro")
    fly(); level(); run(1); v0 = par("VSI")
    for k in range(300): call("set_atmosphere", 0.0, 288.15, 340.0, 1.225, 101325.0 - 1.2 * k, 0.0, 0.0, 0.0); call("simulate", .01); drain()       # 10 m/s = 1970 ft/min per 3 s
    v1 = par("VSI") * 6000; ok(v0 == 0 and .55 * 1970 < v1 < .75 * 1970, "variometro: dopo 3 s di salita a 1970 ft/min segna circa il 63%", round(v1)); call("release")

    # ---- voce di DCS: microfono sulla manetta, sulla radio scelta e accesa
    def talk(): return int(cb.fake_get(b"FAKE_TALK")), int(cb.fake_get(b"FAKE_CALLS")), int(par("VOICE"))
    def mic(**k): put(**k); run(.05); return talk()
    put(MIC=0, RADIO_SEL=9, UHF_DEV=9, FM1_DEV=10, FM2_DEV=11, HF_DEV=12, UHF_ON=1, FM1_ON=1, FM2_ON=0, HF_ON=1); fly(); level(); run(.1); v = talk(); ok(v[0] == 0 and v[2] == 0, "microfono lasciato: nessuno parla", v)
    n0 = v[1]; v = mic(MIC=1); run(1); ok(v == (9, n0 + 1, 9) == talk() and cb.fake_get(b"FAKE_ALLOW") == 9, "premuto: parla la UHF, chiesto una volta sola", v)
    v = mic(RADIO_SEL=10); ok(v == (10, n0 + 3, 10), "manopola girata parlando: tace la UHF, parla la FM 1", v)
    v = mic(FM1_ON=0); ok(v == (0, n0 + 4, 0), "radio spenta parlando: tace", v); v = mic(FM1_ON=1); ok(v[0] == 10, "riaccesa: riprende", v)
    v = mic(MIC=0); ok(v == (0, n0 + 6, 0), "lasciato: tace", v)
    ok(mic(MIC=2) == v, "su ICS nessuna radio parla"); ok(mic(MIC=1, RADIO_SEL=0) == v, "manopola su INT: nessuna"); ok(mic(RADIO_SEL=11) == v, "radio scelta ma spenta: nessuna")
    put(HF_DEV=20); w_ = mic(RADIO_SEL=20); run(1); ok(w_[0] == 0 and w_[2] == -1 and talk() == w_, "radio che DCS non conosce: rifiutata, senza insistere", w_); put(HF_DEV=12)
    mic(MIC=0); ok(mic(MIC=1, RADIO_SEL=9)[0] == 9, "poi la UHF va"); call("release"); ok(talk()[0] == 0, "fine missione col tasto premuto: tace", talk()); put(MIC=0, RADIO_SEL=0)

    # ---- g nulli o negativi [ND 1-62, 4-7]: fino a 10 s niente, poi l'olio, poi il carburante
    OILP = [ENUM[f"ED_FM_ENGINE_{k}_OIL_PRESSURE"] for k in (1, 2)]
    def gee(n, s): call("set_current_state_body_axis", 0.0, (n - 1) * 9.80665, 0.0, 100.0, 0.0, 0.0, *[0.0] * 14); run(s)
    def eng(): return [round(param(i)) for i in OILP], [round(param(100 * k + 101), 2) for k in (0, 1)]
    def neg(*steps, free=False, imm=False):
        fly(); level(); dll.ed_fm_unlimited_fuel(C.c_bool(free)); dll.ed_fm_set_immortal(C.c_bool(imm)); run(3); r = [eng()]
        for n, s in steps: gee(n, s); r.append(eng())
        call("release"); dll.ed_fm_unlimited_fuel(C.c_bool(False)); dll.ed_fm_set_immortal(C.c_bool(False)); return r
    a = neg((-1, 9), (-1, 7), (-1, 24)); ok(a[1] == a[0], "9 s a -1 g: olio e giri come prima", a[0], a[1])
    ok(a[2][0][0] == 0 < a[2][0][1] < a[0][0][1] and a[2][1][0] < a[2][1][1], "16 s: a sinistra niente pressione, giu' i giri; a destra sta calando", a[2]); ok(max(a[3][1]) < .45, "40 s: motori spenti", a[3])
    b = neg((-1, 9), (1, 3), (-1, 9), (1, 3)); ok(all(x == b[0] for x in b), "due tuffi da 9 s con 3 s in mezzo: niente"); b = neg(*[(-.5, .4), (2.5, .4)] * 60); ok(b[-1] == b[0], "turbolenza forte per 48 s: niente", b[-1])
    b = neg((-1, 30), free=True); ok(b[1][0] == [0, 0] and min(b[1][1]) > .3, "carburante illimitato: manca solo l'olio", b[1]); b = neg((-1, 30), imm=True); ok(b[1] == b[0], "immortale: niente")
    fly(); level(); run(3); gee(-1, 16); fx = [forces()[0]]; gee(1, 0)                                # l'olio torna: la spinta segue le pale che escono dalla bandiera in 2 s, niente scatto
    for _ in range(400): run(.01, .01); fx.append(forces()[0])
    jump = max(abs(q - p) for p, q in zip(fx, fx[1:])); ok(jump < 300 and fx[-1] - fx[0] > 3000, "olio che torna dopo 16 s a -1 g: la spinta risale senza scatti, N in 10 ms", round(jump), round(fx[0]), round(fx[-1])); call("release")

    # ---- ponte di una nave: velocita' rispetto alla superficie; calore dei freni dalla forza lungo la ruota
    def deck(vx, along=0.0, h_obj=20.0):
        call("set_surface", 0.0, h_obj, 0, 0.0, 1.0, 0.0); call("set_current_state", 0.0, 0.0, 0.0, float(vx), 0.0, 0.0, 0.0, h_obj + 1.9, *[0.0] * 11); call("set_current_state_body_axis", 0.0, 0.0, 0.0, float(vx), 0.0, 0.0, *[0.0] * 14)
        for k in range(3): dll.ed_fm_suspension_feedback(k, C.byref(Susp((along if k else 0, 15000.0, 0), (0, 0, 0), 1, .3, 0)))
    MOM = ENUM["ED_FM_SUSPENSION_1_RELATIVE_BRAKE_MOMENT"]; put(SW_ALIVE=0)
    def aboard(kind, vx, h_obj=20.0): deck(vx, 0, h_obj); call("set_internal_fuel", 300.0); call(kind); deck(vx, 0, h_obj); run(1.5); call("set_command", 2003, C.c_float(1)); run(2); return round(abs(steer()), 3)
    s0 = aboard("hot_start", 0.0, 0.0); call("release"); s1 = aboard("hot_start", 10.0); call("set_command", 74, C.c_float(1)); deck(10.0, 9000.0); run(300); m1 = param(MOM); call("release"); ok(s0 == s1 > .5 and m1 == 1, "partenza su una nave a 19 nodi: sterzo intero, freni freddi dopo 5 minuti", s0, s1, round(m1, 2))
    s2 = aboard("hot_start", 10.0, 0.0); call("release"); ok(s2 < s0, "la stessa velocita' in pista: lo sterzo si chiude", s2)
    aboard("hot_start_in_air", 25.0); call("set_command", 68, C.c_float(1)); run(9); s3 = round(abs(steer()), 3); deck(10.0); run(1); s4 = round(abs(steer()), 3); call("set_command", 74, C.c_float(1)); run(5); s5 = round(abs(steer()), 3); call("release"); ok(s3 < s4 < s5 == s0, "appontato: alla prima fermata coi freni il ponte e' riconosciuto", s3, s4, s5)
    def stop(along): aboard("hot_start", 40.0, 0.0); call("set_command", 74, C.c_float(1)); deck(40.0, along, 0.0); run(30); m = param(MOM); call("release"); return round(m, 2)
    h = stop(-13000.0), stop(0.0); ok(h[0] < .9 and h[1] == 1, "freni: 30 s a 78 nodi scaldano solo se la ruota frena davvero", h)

t = "".join(told); ok(all(x in t for x in ("MASSA", "prima della partenza: set_internal_fuel", "RIPARAZIONE", "AVARIA HYD", "GUASTO ", "EVENTO fuoco 1", "ALA ESTERNA destra persa", "URTO: cellula", "DISTRUTTO per urto: cellula", "DISTRUTTO per ala o coda gia' persa", "DOPO L'URTO", "DISTRUTTO ma DCS chiama ancora")), "registro:", (t.splitlines() or [""])[-1][:230])
print("DLL: errori", bad); sys.exit(bool(bad))
