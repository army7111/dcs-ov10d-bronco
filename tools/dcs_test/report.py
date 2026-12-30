"""Legge una cartella di collaudo e la confronta con le attese dello scenario. Uso: python -X utf8 report.py CARTELLA   (o la cartella madre: tutti gli scenari)
Stampa ok / ERR / ?? (non misurabile). Esce con 1 se c'e' un ERR, con 2 se manca una misura. Scrive anche rapporto.txt nella cartella."""
import collections, csv, json, math, pathlib, re, sys
KT, LB, VUOTO = .514444, .45359237, 4560                # M_empty di OV-10D.lua
CELLE = {0: "muso", 3: "cabina", 9: "sponsone sx", 10: "sponsone dx", 11: "motore sx", 12: "motore dx", 23: "ala esterna sx", 24: "ala esterna dx", 25: "alettone sx", 26: "alettone dx", 31: "flap esterno sx", 32: "flap esterno dx",
         35: "ala sx", 36: "ala dx", 37: "flap sx", 38: "flap dx", 39: "deriva sx", 40: "deriva dx", 51: "equilibratore", 53: "timone sx", 54: "timone dx", 55: "piano di coda", 56: "trave sx", 57: "trave dx",
         82: "fusoliera sotto", 83: "ruota ant", 84: "ruota sx", 85: "ruota dx", 90: "pilota", 91: "osservatore", 99: "tettuccio"}      # 08_danni.md, cap. 1
NOSTRO = re.compile(r"OV-10[AD]-Open|OV10D_FM|ov10[a-z]?_", re.I)

def testo(p): return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""

def statistica(v, come):
    if come == "escursione": return max(v) - min(v)
    if come == "media": return sum(v) / len(v)
    if come == "max_assoluto": return max(map(abs, v))
    if come in ("fine", "fine_assoluto"): x = sum(v[-5:]) / len(v[-5:]); return abs(x) if come == "fine_assoluto" else x      # ultimo secondo
    return {"min": min, "max": max}[come](v)

def srotola(v):
    """prua: senza il salto da 360 a 0"""
    o = v[:1]
    for x in v[1:]: o.append(o[-1] + (x - o[-1] + 180) % 360 - 180)
    return o

def rapporto(d):
    d = pathlib.Path(d); out, conta = [], collections.Counter()
    def dico(esito, *a): conta[esito] += 1; out.append(f"{esito:<4}" + " ".join(map(str, a)))
    def info(*a): out.append("    " + " ".join(map(str, a)))
    s = json.loads(testo(d / "scenario.json") or "{}")
    if not s: print("manca scenario.json in", d); return 2
    out.append(f"== {s['nome']}: {s.get('descr', '')}")
    dcs, ev, reg = testo(d / "dcs.log"), testo(d / "eventi.txt"), testo(d / "ov10_fm_input.log") + testo(d / "ov10_fm_debug.log")
    # ---- la prova e' arrivata in fondo?
    fine = re.findall(r"\|FINE\|(.*)", ev)
    dico("ok" if fine and (fine[-1] == "passi finiti" or s.get("puo_cadere") and fine[-1] == "aereo perso") else "ERR", "fine della prova:", fine[-1] if fine else "il gancio non ha chiuso")
    err = re.findall(r"^.*\|ERRORE\|.*$", ev, re.M); dico("ERR" if err else "ok", "errori del gancio o dello script di missione:", len(err), *err[:3])
    for r in re.findall(r"\|MANCA\|(.*)", ev): info("funzione che non risponde:", r)
    # ---- errori nel registro di DCS: solo i nostri; gli altri moduli si contano soltanto
    if not dcs: dico("??", "dcs.log manca")
    else:
        e = [r for r in dcs.splitlines() if re.search(r"\b(ERROR|ERROR_ONCE|ALERT)\b", r)]; noi = [r for r in e if NOSTRO.search(r) and "BRONCO_V1" not in r and "OV10TEST|" not in r and "OV10TROOPS|" not in r]
        dico("ERR" if noi else "ok", f"errori del modulo in dcs.log: {len(noi)} (degli altri: {len(e) - len(noi)})")
        for r in list(dict.fromkeys(re.sub(r"^\S+ \S+ ", "", x) for x in noi))[:12]: info(r[:400])
        if "OV10TEST|" not in dcs: dico("ERR", "lo script di missione non ha scritto niente")
    # ---- comandi: dal gancio e dal registro della DLL
    for n, via, esito in re.findall(r"\|COMANDO\|([^|]*)\|([^|]*)\|(.*)", ev): info(f"comando {n} via {via}: {esito}")
    for n in re.findall(r"\|COMANDO\|([^|]*)\|[^|]*\|SENZA EFFETTO.*\n.*\|COMANDO\|\1\|-\|FALLITO", ev): dico("ok" if n in s.get("falliti_attesi", []) else "ERR", "comando senza effetto:", n)
    visti = sorted({int(x) for x in re.findall(r"comando (\d+) valore", reg)}); info("comandi arrivati alla DLL:", *visti[:60])
    # ---- telemetria
    fasi, tempi = collections.defaultdict(list), collections.defaultdict(list)
    p = d / "telemetria.csv"
    if p.exists():
        with p.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try: r = {k: (v if k == "fase" else float(v) if v not in ("", None) else math.nan) for k, v in r.items()}
                except ValueError: continue
                fasi[r["fase"]].append(r)
    tot = sum(map(len, fasi.values())); dico("ok" if tot > 20 else "ERR", "righe di telemetria:", tot)
    for k, r in fasi.items():
        a, b = r[0], r[-1]; info(f"{k:<14} t {a['t']:6.1f} .. {b['t']:6.1f}  kt {a['kt']:5.1f} .. {b['kt']:5.1f}  quota {a['alt_m']:6.0f} .. {b['alt_m']:6.0f} m  rollio max {max(abs(x['rollio']) for x in r):5.1f}  barra {a['barra']:+.2f} .. {b['barra']:+.2f}")
    def tempo_fra(fase, su, giu):                       # secondi da su a giu kt, col primo passaggio
        r = fasi.get(fase, []); a = next((x["t"] for x in r if x["kt"] <= su), None); b = next((x["t"] for x in r if x["kt"] <= giu), None)
        return b - a if a is not None and b is not None else None
    danni = [(float(t), int(c), float(i)) for t, c, i in re.findall(r"t ([\d.]+) EVENTO DANNO cella (-?\d+) integrita' ([-\d.]+)", reg)]
    # ---- carichi: quanto resta di ogni cosa alla fine di ogni fase
    resta, ora, fase_c = {}, {}, "-"
    for r in ev.splitlines():
        q = r.split("|")
        if len(q) > 3 and q[2] == "FASE": resta[fase_c] = dict(ora); fase_c = q[3]
        elif len(q) > 4 and q[2] == "CARICO": ora[q[3]] = float(q[4])
    resta[fase_c] = dict(ora)
    if ora: [info(f"carichi a fine {k}:", "  ".join(f"{a} {b:g}" for a, b in sorted(v.items()))) for k, v in resta.items() if v]
    # ---- registro della DLL: tempo e testo; l'orologio e' quello del gancio (scarto 0.02 s, b_volo del 28/12)
    righe = [(float(t), x) for t, x in re.findall(r"^t (-?[\d.]+) (.*)$", reg, re.M)]
    def in_fase(a):                                     # "in_fase": solo le righe scritte durante quella fase
        if "in_fase" not in a: return reg
        r = fasi.get(a["in_fase"]); return "\n".join(x for t, x in righe if r and r[0]["t"] <= t <= r[-1]["t"])
    # ---- attese
    for a in s.get("attese", []):
        fonte = f"[{a.get('fonte', 'senza fonte')}]"
        if "evento" in a:                                   # "volte": quante volte almeno
            n = max(ev.count(a["evento"]), dcs.count(a["evento"])); dico("ok" if n >= a.get("volte", 1) else "ERR", "evento", a["evento"], *([f"{n} volte su {a['volte']}"] if "volte" in a else []), fonte); continue
        if "mai" in a and "in_fase" in a:
            c = [x for x in in_fase(a).splitlines() if a["mai"] in x]; dico("??" if a["in_fase"] not in fasi or not reg else "ERR" if c else "ok", f"non deve succedere in {a['in_fase']}:", a["mai"], c[0][:200] if c else "", fonte); continue
        if "tra" in a:                                      # secondi fra la prima riga del registro che risponde a tra[0] e la prima, da li' in poi, che risponde a tra[1]
            t0 = next((t for t, x in righe if re.search(a["tra"][0], x)), None); t1 = next((t for t, x in righe if t0 is not None and t >= t0 and re.search(a["tra"][1], x)), None); nome = f"da {a['tra'][0]} a {a['tra'][1]}:"
            if t1 is None: dico("??", nome, "non misurato", fonte)
            else: dico("ok" if a["min_s"] <= t1 - t0 <= a["max_s"] else "ERR", nome, f"{t1 - t0:.2f} s [{a['min_s']} .. {a['max_s']}]", fonte)
            continue
        if "mai" in a: c = [x for x in (reg + ev + dcs).splitlines() if a["mai"] in x]; dico("ERR" if c or not reg else "ok", "non deve succedere:", a["mai"], c[0][:200] if c else "", fonte); continue
        if "registro_re" in a: dico("ok" if re.search(a["registro_re"], in_fase(a)) else "ERR", "registro della DLL:", a["registro_re"], *([f"in {a['in_fase']}"] if "in_fase" in a else []), fonte); continue
        if "non_evento" in a: dico("ERR" if a["non_evento"] in ev or a["non_evento"] in dcs else "ok", "mai", a["non_evento"], fonte); continue
        if "non_evento_re" in a:                            # come sopra ma con un'espressione: serve quando in mezzo alla riga c'e' l'ora
            m = re.search(a["non_evento_re"] + ".*", ev) or re.search(a["non_evento_re"] + ".*", dcs); dico("ERR" if m else "ok", "mai", a["non_evento_re"], m[0][:200] if m else "", fonte); continue
        if "numeri" in a:                                   # gruppo 1 dell'espressione, in ogni riga che torna: almeno "quanti", tutti fra min e max
            x = [float(m[1]) for m in re.finditer(a["numeri"], dcs)]; nome = a.get("nome", a["numeri"])
            dico("ok" if len(x) >= a.get("quanti", 1) and all(a["min"] <= v <= a["max"] for v in x) else "ERR", nome, x, f"[{a.get('quanti', 1)} valori fra {a['min']} e {a['max']}]", fonte); continue
        if "registro" in a: # "dopo_s": le righe piu' vecchie non contano (a t 0.01 il carburante iniziale fa gia' un salto di massa)
            c = any(a["registro"] in l and float((re.match(r"t (-?[\d.]+)", l) or [0, "-1"])[1]) >= a.get("dopo_s", 0) for l in reg.splitlines()) if "dopo_s" in a else a["registro"] in reg
            dico("ok" if c else "ERR", "registro della DLL:", a["registro"], fonte); continue
        if "massa_persa" in a:                              # kg tolti da DCS a scatti dopo "dopo_s": un salto qualunque non basta a dire che la squadra e' uscita
            q = a["massa_persa"]; x = sum(float(m) - float(n) for t, m, n in re.findall(r"^t (-?[\d.]+) .*MASSA di colpo (\d+) -> (\d+) kg", reg, re.M) if float(t) >= a.get("dopo_s", 0))
            dico("ok" if q["min"] <= x <= q["max"] else "ERR", f"massa tolta da DCS dopo {a.get('dopo_s', 0)} s:", f"{x:.0f} kg [{q['min']} .. {q['max']}]", fonte); continue
        if "massa_scatti" in a:                             # quante volte la massa e' SCESA di una squadra: la somma e "MASSA di colpo" da sole non distinguono chi sale da chi scende
            q = a["massa_scatti"]; x = [float(m) - float(n) for t, m, n in re.findall(r"^t (-?[\d.]+) .*MASSA di colpo (\d+) -> (\d+) kg", reg, re.M) if float(t) >= a.get("dopo_s", 0)]; giu = [y for y in x if y > 0]
            dico("ok" if sum(q["min"] <= y <= q["max"] for y in giu) == q["quanti"] == len(giu) else "ERR", f"massa scesa {len(giu)} volte su {q['quanti']}:", giu, f"kg [{q['min']} .. {q['max']}]", fonte); continue
        if "carico" in a:
            x = resta.get(a["fase"], {}).get(a["carico"]); nome = f"{a['carico']} a fine {a['fase']}:"
            if x is None: dico("??", nome, "non misurato", fonte)
            else: dico("ok" if a.get("min", -1) <= x <= a.get("max", math.inf) else "ERR", nome, f"{x:g} [{a.get('min', '-')} .. {a.get('max', '-')}]", fonte)
            continue
        if "misura" in a:                                   # numero scritto dal pilota di decollo o atterraggio
            x = re.findall(rf"\|MISURA\|{a['misura']}\|([-\d.]+)", ev); nome = a["misura"]
            if not x: dico("??", nome, "non misurato", fonte)
            else: dico("ok" if a.get("min", -math.inf) <= float(x[-1]) <= a.get("max", math.inf) else "ERR", nome, f"{x[-1]} [{a.get('min', '-')} .. {a.get('max', '-')}]", fonte)
            continue
        if "danni" in a:
            q = a["danni"]; c = {x[1] for x in danni}; giuste = c & set(q["celle"]) if q.get("celle") else c
            dico("ok" if len(giuste) >= q.get("min_celle", 1) else "ERR", f"celle colpite: {len(c)}", sorted(c), fonte); continue
        if "decelera" in a:
            q = a["decelera"]; t = tempo_fra(a["fase"], q["da"], q["a"]); nome = f"{a['fase']}: da {q['da']} a {q['a']} kt"
            if t is None: dico("??", nome, "non misurato", fonte)
            else: dico("ok" if q["min_s"] <= t <= q["max_s"] else "ERR", nome, f"in {t:.1f} s [{q['min_s']} .. {q['max_s']}]", fonte)
            continue
        r = fasi.get(a["fase"], []); r = [x for x in r if x["t"] >= r[0]["t"] + a.get("salta_s", 0)]
        v = [x[a["campo"]] for x in r if x[a["campo"]] == x[a["campo"]]]; nome = f"{a['fase']}: {a['campo']} {a['stat']}"
        if not v: dico("??", nome, "nessun dato", fonte); continue
        if a["campo"] == "prua": v = srotola(v)
        x = statistica(v, a["stat"]); lo, hi = a.get("min", -math.inf), a.get("max", math.inf)
        if "stallo_kt" in a:
            c = [y["carb_int"] for y in r if y["carb_int"] == y["carb_int"]]; m = VUOTO + (c[-1] if c else s.get("carburante_kg", 600))
            m = max([float(z) for z in re.findall(r"MASSA dcs (\d+)", reg)][-1:] or [m]); k = a["stallo_kt"] * math.sqrt(m / (a["peso_lb"] * LB)); lo, hi = k * (1 - a["tolleranza"]), k * (1 + a["tolleranza"]); nome += f" a {m / LB:.0f} lb"
        dico("ok" if lo <= x <= hi else "ERR", nome, f"{x:.2f} [{lo:g} .. {hi:g}]" if "stallo_kt" not in a else f"{x:.1f} [{lo:.1f} .. {hi:.1f}]", fonte)
    # ---- danni: storia per cella, vita vista dalla missione
    if danni:
        storia = collections.OrderedDict()
        for t, c, i in danni: storia.setdefault(c, []).append((t, i))
        for c, l in storia.items(): info(f"cella {c:>3} {CELLE.get(c, '?'):<18}", "  ".join(f"t {t:.1f}: {i:.2f}" for t, i in l[:8]), "..." if len(l) > 8 else "")
    # ---- quello che la DLL dice di se': prime tre righe e ultima per tipo (RUOTE e VENTO solo con OV10_DEBUG 1, ov10_config.h)
    for k in ("INERZIE", "FLAP", "VELOCITA'", "SOVRACCARICO", "G NEGATIVI", "RUOTE", "VENTO"):
        c = [(t, x.removeprefix("EVENTO ")) for t, x in righe if x.removeprefix("EVENTO ").startswith(k + " ")]
        for t, x in c[:3] + c[3:][-1:]: info(f"t {t:.1f} {x[:300]}")
        if len(c) > 4: info(f"    ({k}: {len(c)} righe)")
    for r in dict.fromkeys(re.findall(r"OV10TEST\|([\d.]+\|(?:SCOPPIO|VITA|SCALA|EVENTO|TRUPPE|SALI|CHIAMATA|DOPO|UOMO|ESITO|USCITO|SQUADRA|SALTA|CONTA|CARICO_\w+)\|.*)", dcs or ev)): info("missione", r[:260])
    for r in re.findall(r"\|(STALLO|ASSI|AVVISO|LIMITE|SICUREZZA)\|(.*)", ev): info(*r)
    for r in dict.fromkeys(re.findall(r"OV10TROOPS\|(.*)", dcs or ev)): info("script della mod", r[:260])
    m = re.findall(r"\|MISURA\|([^|]*)\|(.*)", ev)
    if m: info("misure del pilota:", "  ".join(f"{a} {b}" for a, b in m))
    if s.get("poligono"):                                   # arm_*: tabella arma -> distanza -> danno, in effetti.txt
        import effetti; info(*effetti.riassunto(d))
    info("foto:", len(list(d.glob("*.png")) + list(d.glob("*.jpg"))), "in", d.as_posix())
    out.append(f"== {s['nome']}: ok {conta['ok']}, ERR {conta['ERR']}, non misurabili {conta['??']}")
    t = "\n".join(out); print(t); (d / "rapporto.txt").write_text(t + "\n", encoding="utf-8")
    return 1 if conta["ERR"] else 2 if conta["??"] else 0

if __name__ == "__main__":
    base = pathlib.Path(sys.argv[1]); c = [base] if (base / "scenario.json").exists() else sorted(p.parent for p in base.glob("*/scenario.json"))
    if not c: sys.exit(f"nessuno scenario in {base}")
    sys.exit(max(rapporto(x) for x in c))
