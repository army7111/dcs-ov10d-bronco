"""Danni visibili (reference/dcs/08_danni.md, cap. 1 e 6), letti dai file che DCS carichera', senza DCS ne' Blender:
  1. tabella Damage di OV-10D.lua = gusci del modello di collisione, uno a uno; ogni guscio ha le sue linee; argomenti e deps_cells del contratto;
  2. EDM esterni: ogni argomento di danno e' nella mesh (fori) e nelle visibilita' (interni, pezzi che si staccano, monconi, gomme), nei livelli 0-2;
     nei livelli 3 e 4 restano solo i pezzi che si staccano;
  3. giro degli argomenti sulla geometria vera: intatto = nessun interno ne' moncone ne' gomma a terra in vista; pezzo distrutto = sparito, coi suoi figli;
     al taglio dell'ala i bordi dei due pezzi coincidono; a fori aperti dietro la pelle c'e' un guscio;
  4. rottami di DamageParts e droppable_shape: il file c'e', sta dov'era il pezzo sull'aereo, senza argomenti;
  5. texture dei danni citate = DDS presenti; nessun argomento di danno in net_animation; arg_wheel_damage uguale agli argomenti delle ruote.
Uso: python -X utf8 tools/check_damage.py"""
import pathlib, re, struct, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import edm10, edm_lights
from dcs_module import load

R = pathlib.Path(__file__).resolve().parent.parent
MOD, SH = R / "mod/OV-10D", R / "mod/OV-10D/Shapes"
err = []
def ok(c, *a):
    if not c: err.append(" ".join(map(str, a))); print("ERRORE", *a)

# ------------------------------------------------ lettura degli EDM v10: edm10.py da' i nodi, qui le parti disegnate. Formato ricavato dai file del plugin ED: la lettura deve finire esattamente a fine file
def edm_parts(fn):
    """[(numero del materiale, vertici (n, stride), indici (t, 3), [(nodo, primo indice, argomento di danno)])], tabella delle stringhe"""
    b = open(fn, 'rb').read()
    u = lambda p: struct.unpack_from('<I', b, p)[0]
    n = u(5)
    S = [s.decode('latin1') for s in b[9:9 + n].split(b'\0')]
    R, K = S.index('model::RenderNode'), S.index('RENDER_NODES')
    hits = [m.start() for m in re.finditer(re.escape(struct.pack('<I', K)), b) if m.start() + 12 <= len(b) and u(m.start() + 8) == R]
    halo = edm_lights.read(fn)["ends"]
    for i, p in enumerate(hits):                                              # la stessa coppia di numeri puo' capitare anche nei dati: vale l'elenco che finisce a fine file
        try: return edm_list(fn, b, u, R, p, halo), S
        except (ValueError, KeyError, IndexError, struct.error):
            if i == len(hits) - 1: raise


def edm_list(fn, b, u, R, p, halo):
    count, p, out = u(p + 4), p + 8, []
    for _ in range(count):
        if p in halo: p = halo[p]; continue                                   # aloni delle luci esterne: niente triangoli
        if u(p) != R: raise ValueError("%s: RenderNode atteso a %d" % (fn, p))
        p += 8 + u(p + 4)
        mat, k = u(p + 12), u(p + 16)
        p += 20
        if k == 1: par = [(u(p), 0, struct.unpack_from('<i', b, p + 4)[0])]; p += 8
        else: par = [struct.unpack_from('<IIi', b, p + 12 * i) for i in range(k)]; p += 12 * k
        nv, st = struct.unpack_from('<II', b, p); p += 8
        V = np.frombuffer(b, '<f4', nv * st, p).reshape(nv, st); p += nv * st * 4
        kind, ni = b[p], u(p + 1); p += 9
        t = {0: '<u1', 1: '<u2', 2: '<u4'}[kind]
        out.append((mat, V, np.frombuffer(b, t, ni, p).reshape(-1, 3), par)); p += ni * int(t[2])
    if p != len(b): raise ValueError("%s: lettura finita a %d su %d" % (fn, p, len(b)))
    return out


def edm_visible(fn):
    """intervalli dei nodi di visibilita', nell'ordine del file: [(nome, {argomento: [(da, a)]})]. Stessa scansione di edm_visibility.py"""
    b = open(fn, 'rb').read()
    n = struct.unpack_from('<I', b, 5)[0]
    S = b[9:9 + n].split(b'\0')
    if b'model::ArgVisibilityNode' not in S: return []
    out = []
    for m in re.finditer(re.escape(struct.pack('<I', S.index(b'model::ArgVisibilityNode'))) + rb'(.)\x00\x00\x00', b, re.S):
        p = m.end() + m.group(1)[0]
        name = b[m.end():p]
        if len(name) > 64 or not re.fullmatch(rb'[\x20-\x7e]+', name) or struct.unpack_from('<II', b, p) != (0, 0): continue
        items, k, p = {}, struct.unpack_from('<I', b, p + 8)[0], p + 12
        if k > 16: continue
        for _ in range(k):
            arg, r = struct.unpack_from('<II', b, p); p += 8
            items[arg] = [struct.unpack_from('<dd', b, p + 16 * i) for i in range(r)]; p += 16 * r
        out.append((name.decode(), items))
    return out


# contratto, cap. 1: cella -> (id, argomento, si stacca)
C = {"NOSE_CENTER": (0, 146, 0), "CABIN": (3, 65, 0), "FUSELAGE_BOTTOM": (82, 152, 0), "FUSELAGE_TOP": (99, 151, 0), "FUSELAGE_LEFT_SIDE": (9, 154, 0), "FUSELAGE_RIGHT_SIDE": (10, 153, 0),
     "CREW_1": (90, None, 0), "CREW_2": (91, None, 0), "ENGINE": (11, 167, 0), "ENGINE_R": (12, 161, 0), "TAIL_LEFT_SIDE": (56, 158, 0), "TAIL_RIGHT_SIDE": (57, 157, 0),
     "WING_L": (35, 225, 0), "WING_R": (36, 215, 0), "WING_L_OUT": (23, 223, 1), "WING_R_OUT": (24, 213, 1), "FLAP_L": (37, 227, 1), "FLAP_R": (38, 217, 1), "FLAP_L_OUT": (31, 228, 1), "FLAP_R_OUT": (32, 218, 1),
     "AILERON_L": (25, 226, 1), "AILERON_R": (26, 216, 1), "FIN_L_TOP": (39, 244, 0), "FIN_R_TOP": (40, 241, 0), "RUDDER_L": (53, 248, 1), "RUDDER_R": (54, 247, 1), "TAIL": (55, 159, 0), "ELEVATOR_L": (51, 240, 1),
     "WHEEL_F": (83, 134, 0), "WHEEL_L": (84, 136, 0), "WHEEL_R": (85, 135, 0)}
DEPS = {"TAIL": {"ELEVATOR_L"}}
for s in "LR":
    DEPS["WING_" + s] = {f"WING_{s}_OUT", f"FLAP_{s}", f"FLAP_{s}_OUT", f"AILERON_{s}"}
    DEPS[f"WING_{s}_OUT"] = {f"FLAP_{s}_OUT", f"AILERON_{s}"}
    DEPS[f"FIN_{s}_TOP"] = {"RUDDER_" + s}
ID = {v[0]: k for k, v in C.items()}
WHEELS = (134, 135, 136)
HOLES = {v[1] for v in C.values() if v[1]} - set(WHEELS)
DETACH = {v[1] for v in C.values() if v[2]}

# ------------------------------------------------ 1. tabella e gusci
d, _ = load()
cells = {int(k.split(".")[2]) for k in d if re.match(r"aircraft\.Damage\.\d+\.critical_damage$", k)}
ok(cells == set(ID), "celle della tabella Damage diverse dal contratto:", sorted(cells ^ set(ID)))
for n, (i, arg, _s) in C.items():
    a = [int(v) for k, v in d.items() if re.match(rf"aircraft\.Damage\.{i}\.args\.\d+$", k)]
    ok(a == ([arg] if arg else []), n, "argomenti", a, "contratto", arg)
    dep = {ID.get(int(v), v) for k, v in d.items() if re.match(rf"aircraft\.Damage\.{i}\.deps_cells\.\d+$", k)}
    ok(dep == DEPS.get(n, set()), n, "deps_cells", dep)
b = (SH / "ov10d_open-collision.edm").read_bytes()
cut = b.rfind(b"\x00\x00\x00WHEEL_")                                     # prima i gusci, poi le linee: ogni guscio compare una volta, ogni linea una volta per contorno
names = [m.group(2).decode() for m in re.finditer(rb"([\x04-\x28])\x00\x00\x00([A-Z][A-Z0-9_]{3,39})", b) if m.group(1)[0] == len(m.group(2))]
count = {n: names.count(n) for n in set(names)}
ok(set(count) == set(C), "gusci diversi dalla tabella Damage:", sorted(set(count) ^ set(C)))
for n, k in count.items():
    want = 2 if n.startswith("WHEEL") else 3                               # guscio + linea della gamba, guscio + pianta e profilo
    ok(k == want, n, "compare", k, "volte nella collisione, attese", want)
print("CELLE %d in tabella, %d nella collisione, %d linee" % (len(cells), len(count), sum(count.values()) - len(count)))


# ------------------------------------------------ 2 e 3. modelli esterni
class Model:
    def __init__(self, fn):
        self.fn, (self.parts, self.S) = fn, edm_parts(fn)
        self.vis, self.mats, self.tri = {}, {}, sum(len(i) for _, _, i, _ in self.parts)
        self.L, self.par, _c, self.w, _ch = edm10.load(fn)
        v = iter(edm_visible(fn))
        for i, n in enumerate(self.L):
            if n["k"] == "ArgVisibilityNode":
                name, items = next(v)
                assert name == n["name"], (name, n["name"])
                self.vis[i] = items
        assert next(v, None) is None

    def shown(self, node, args):
        while node >= 0:
            for a, rng in self.vis.get(node, {}).items():
                if not any(lo <= args.get(a, 0) < hi for lo, hi in rng): return False
            node = self.par[node]
        return True

    def under(self, node):
        out = []
        while node >= 0: out.append(self.L[node]["name"]); node = self.par[node]
        return out

    def pieces(self):
        """(nodo, argomento di danno, punti dei triangoli in assi DCS (t, 3, 3)): posa di progetto dei nodi, argomenti a zero per rotazioni e posizioni"""
        for mat, V, I, par in self.parts:
            own = np.rint(V[:, 3]).astype(int) if len(par) > 1 else None   # quarto numero della posizione = indice del padre
            for k, (node, _st, arg) in enumerate(par):
                t = I if own is None else I[own[I[:, 0]] == k]
                if node not in self.mats: self.mats[node] = self.w(node)
                M = self.mats[node]
                yield node, arg, V[t][:, :, :3].astype(float) @ M[:3, :3].T + M[:3, 3]


ALL1 = {a: 1.0 for a in HOLES}
BREAK = {440, 441}                 # pannelli superiori del tettuccio, solo eiezione
SPAN = 2.56
report = {}
for lev in range(5):
    m = Model(SH / ("ov10d_open%s.edm" % ("_lod%d" % lev if lev else "")))
    P = list(m.pieces())
    tot = sum(len(t) for _n, _a, t in P)
    ok(tot == m.tri, "livello", lev, "triangoli letti", tot, "su", m.tri)
    vis = {a for it in m.vis.values() for a in it}
    dmg = {a for _n, a, _t in P if a >= 0}
    if lev <= 2:
        ok(dmg - BREAK == HOLES, "livello", lev, "argomenti dei fori", sorted((dmg - BREAK) ^ HOLES))
        ok(HOLES - {151} <= vis, "livello", lev, "interni senza visibilita'", sorted(HOLES - {151} - vis))
        ok(set(WHEELS) <= vis, "livello", lev, "gomme", sorted(set(WHEELS) - vis))
        for i, n in enumerate(m.L):                                      # superfici mobili: il guscio interno deve avere sopra di se' la rotazione del pezzo, altrimenti resta appeso all'ala
            if n["name"].startswith(("v_Inner_Flap", "v_Inner_Aileron", "v_Inner_Rudder", "v_Inner_Elevator")):
                j, mv = m.par[i], set()
                while j >= 0: mv |= m.L[j].get("move", set()); j = m.par[j]
                ok(mv, "livello", lev, n["name"], "non segue la superficie mobile")
        ok(any(n["name"] == "v_Hide_Lining_wing" for n in m.L), "livello", lev, "manca la striscia di struttura sull'ala dentro travi e fusoliera: dai fori si vedrebbe la vernice")
        ok("ov10d_dmg_mask" in m.S and "ov10d_dmg_glass_mask" in m.S, "livello", lev, "maschere dei danni non citate")
    else:
        ok(not dmg, "livello", lev, "fori dove non servono", sorted(dmg))
    ok(DETACH <= vis, "livello", lev, "pezzi che non si staccano", sorted(DETACH - vis))
    def seen(args): return [(n, a, t) for n, a, t in P if len(t) and m.shown(n, args)]
    count = lambda q: sum(len(t) for _n, _a, t in q)
    base = seen({})
    bad = {x for n, _a, _t in base for x in m.under(n) if x.startswith(("v_Inner", "v_Stump", "v_Flat"))}
    ok(not bad, "livello", lev, "intatto ma in vista", sorted(bad)[:5])
    hidden = count(base)
    for a in sorted(BREAK) if BREAK & vis and lev <= 2 else ():         # eiezione (canopy_break.py): intero a 0; appena rotto sparisce il pannello; a 1 resta solo l'orlo
        n = {k: sum(len(t) for _n, _a, t in seen({a: k})) for k in (0, .02, 1.0)}
        bits = {k: [i for i, it in m.vis.items() if a in it and m.shown(i, {a: k})] for k in (0, .02, 1.0)}
        ok(len(bits[0]) == 1 and len(bits[1.0]) == 1 and bits[0] != bits[1.0] and len(bits[.02]) == (1 if lev == 2 else len(bits[.02])) and n[0] != n[1.0],
           "livello", lev, "vetro del tetto", a, {k: len(v) for k, v in bits.items()}, n)
    # ogni pezzo che si stacca: niente piu' triangoli con quell'argomento (o figli), e ricompare solo il moncone
    for cell, (_i, a, det) in C.items():
        if not det: continue
        q9, q1 = seen({a: .98}), seen({a: 1.0})
        off = [n for n in m.vis if a in m.vis[n] and m.vis[n][a][0][0] < 0]
        ok(off and all(abs(m.vis[n][a][0][1] - .99) < 1e-3 for n in off), "livello", lev, cell, "soglia del distacco")
        ok(count(q9) >= hidden, "livello", lev, cell, "a 0.98 manca qualcosa")
        ok(count(q1) < count(q9), "livello", lev, cell, "a 1 non sparisce niente")
    # ala esterna: con 223/213 a 1 e i suoi figli (deps_cells) oltre il taglio resta solo il moncone, meno di 0.4 m
    for s, a, al, fl in ((1, 223, 226, 228), (-1, 213, 216, 218)):
        q = seen({a: 1.0, al: 1.0, fl: 1.0})
        far = 0
        for n, _a, t in q:
            y = -t[:, :, 2] * s
            box = (y.max(1) > SPAN + .42) & (t[:, :, 0].min(1) > -2.4) & (t[:, :, 0].max(1) < 1.2) & (t[:, :, 1].max(1) > -.25)
            far += int(box.sum())
        ok(not far, "livello", lev, "ala staccata %d: %d triangoli ancora la'" % (a, far))
        st = sum(len(t) for n, _a, t in q if any(x.startswith("v_Stump") for x in m.under(n)))
        ok(st > 0, "livello", lev, "ala staccata", a, "senza moncone")
        # stessi punti sui due bordi del taglio: intatto, nessuna fessura
        rim = {0: set(), 1: set()}
        for n, _a, t in base:
            p = t.reshape(-1, 3)
            on = np.abs(-p[:, 2] * s - SPAN) < 2e-4
            on &= (p[:, 1] > .38) & (p[:, 0] > -1.7) & (p[:, 0] < .7)
            if not on.any(): continue
            k = any(x.startswith("v_Off_Wing") for x in m.under(n))
            rim[k] |= {tuple(np.round(x, 3)) for x in p[on]}
        near = lambda A, B: max((min(np.linalg.norm(np.subtract(x, y)) for y in B) for x in A), default=9)
        gap = max(near(rim[0], rim[1]), near(rim[1], rim[0])) if rim[0] and rim[1] else 9
        ok(gap < .002, "livello", lev, "bordi del taglio lontani %.4f m" % gap, len(rim[0]), len(rim[1]))
    # fuoco (fire.py): spento non si vede niente; acceso, un solo fotogramma per attacco a ogni valore del 484 scritto dalla DLL
    fire = [i for i in m.vis if re.fullmatch(r"v_Fire_\d[ab]?_f\d", m.L[i]["name"])]
    if lev <= 3:
        ok(len(fire) == 48 and not any(m.shown(i, {}) for i in fire), "livello", lev, "fuoco:", len(fire), "fotogrammi, o fiamme a fuoco spento")
        on = {480: 1.0, 481: 1.0, 482: 1.0, 483: 1.0}
        ok(all(sum(m.shown(i, {**on, 484: k / 8}) for i in fire) == 6 for k in range(8)), "livello", lev, "fuoco: fotogrammi sovrapposti o mancanti")
        ok({480, 484, 485, 486, 487, 488} <= {a for n in m.L for a in n["args"]}, "livello", lev, "fuoco: argomenti della scia mancanti")
    else:
        ok(not fire, "livello", lev, "fuoco dove non serve")
    # gomme
    if lev <= 2:
        for a in WHEELS:
            k = sorted((it[a][0][0] < 0, round(it[a][0][1 if it[a][0][0] < 0 else 0], 3)) for it in m.vis.values() if a in it)
            ok(k == [(False, .5), (True, .5)], "livello", lev, "gomma", a, k)
        # interni: con tutto a 0.5 la geometria in piu' e' quella dei gusci
        ok(count(seen({a: .5 for a in HOLES})) > hidden, "livello", lev, "a 0.5 nessun interno")
    report[lev] = (m.tri, hidden, count(seen({**ALL1, **{a: 1.0 for a in WHEELS}})))
    print("LIVELLO %d triangoli %d, in vista intatto %d, tutto distrutto %d; argomenti dei fori %d, bordo del taglio %.1f mm" % (lev, *report[lev], len(dmg), gap * 1000))

# ------------------------------------------------ 4. rottami
wreck = {int(k.rsplit(".", 1)[1]) - 1000: v for k, v in d.items() if k.startswith("aircraft.DamageParts.")}
ok(set(wreck) == {23, 24}, "DamageParts", wreck)
for k, v in d.items():
    q = re.match(r"aircraft\.Damage\.(\d+)\.droppable_shape$", k)
    if q: wreck[int(q[1])] = v
    if q: ok(d.get(k[:-6]) == "true", k, "senza droppable")
ok({ID[i] for i in wreck} == {n for n, v in C.items() if v[2]}, "rottami e pezzi che si staccano", sorted(wreck))
m0 = Model(SH / "ov10d_open.edm"); P0 = list(m0.pieces())
for i, name in sorted(wreck.items()):
    f = SH / (name + ".edm")
    if not f.exists(): ok(False, "manca", f.name); continue
    q, S = edm_parts(f)
    ok(not any(s.startswith("model::Arg") for s in S) and all(a < 0 for _m, _v, _i, par in q for _n, _s, a in par), name, "ha argomenti")
    p = np.concatenate([v[:, :3] for _m, v, _i, _p in q]).astype(float)
    ref = np.concatenate([t.reshape(-1, 3) for _n, a, t in P0 if a == C[ID[i]][1]])
    if len(p):                                                        # il rottame contiene il pezzo dell'aereo, alla stessa posizione
        lo, hi = np.maximum(p.min(0) - ref.min(0), 0).max(), np.maximum(ref.max(0) - p.max(0), 0).max()
        ok(max(lo, hi) < .02, name, "fuori posto di %.3f m" % max(lo, hi))
    print("ROTTAME %-28s cella %2d %-12s triangoli %5d  x %.2f..%.2f  z %.2f..%.2f" % (name, i, ID[i], sum(len(t) for _m, _v, t, _p in q), p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max()))

# ------------------------------------------------ 5. texture, rete, carrello
have = {p.stem.lower() for p in (MOD / "Textures").glob("*.dds")}
used = set()
for f in SH.glob("ov10*.edm"):
    b = f.read_bytes()
    n = int.from_bytes(b[5:9], "little")
    used |= {s.decode("latin1").lower() for s in b[9:9 + n].split(b"\0") if re.match(rb"ov10[a-z]?_dmg_", s)}
ok(used <= have, "texture dei danni senza DDS", sorted(used - have))
mine = {h for h in have if h.startswith("ov10d_dmg_")}
ok(mine == used, "DDS dei danni mai citati", sorted(mine - used))
net = {int(v) for k, v in d.items() if k.startswith("aircraft.net_animation.")}
ok(not net & (HOLES | set(WHEELS)), "argomenti di danno in net_animation", sorted(net & (HOLES | set(WHEELS))))
sus = re.sub(r"--.*", "", (MOD / "Suspension.lua").read_text(encoding="utf-8"))
pairs = {int(e): int(a) for e, a in re.findall(r"damage_element = (\d+), arg_damage = (\d+)", sus)}
ok(pairs == {83: 134, 84: 136, 85: 135} and "arg_wheel_damage" in sus, "arg_wheel_damage", pairs)
print("TEXTURE dei danni %d, %.0f MB; argomenti in rete %d, nessuno dei danni" % (len(mine), sum((MOD / "Textures" / (h + ".dds")).stat().st_size for h in mine) / 1e6, len(net)))
print("ERRORI", len(err))
sys.exit(bool(err))
