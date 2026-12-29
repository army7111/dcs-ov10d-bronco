"""Legge le prove del poligono (scenari arm_*) e stampa: lanci e impatti, arma -> distanza -> danno per tipo di bersaglio, confronto con le esplosioni di riferimento, dispersione dei cannoni, illuminanti.
Uso: python -X utf8 effetti.py CARTELLA   (una prova, o la cartella madre: allora mette insieme tutte le arm_* che trova)
Scrive nella cartella data effetti.txt, effetti.csv (una riga per bersaglio) e armi_dichiarate.txt (quello che DCS dice di ogni arma: Unit:getAmmo e Weapon:getDesc)."""
import collections, csv, math, pathlib, re, statistics, sys
TIPI = ("fanteria", "camion", "blindato", "edificio", "carro")
SEGNO = {"distrutto": "X", "danneggiato": "d", "intatto": "."}

def righe(d):
    """(tempo, tipo, campi) dallo script di missione; dcs.log e' completo, eventi.txt e' la riserva"""
    for f in ("dcs.log", "eventi.txt"):
        p = pathlib.Path(d) / f; l = re.findall(r"OV10TEST\|(-?[\d.]+)\|(\w+)\|?([^\r\n]*)", p.read_text(encoding="utf-8", errors="replace")) if p.exists() else []
        if any(k == "POLIGONO" for _, k, _ in l): return [(float(t), k, r.split("|")) for t, k, r in l]
    return []

def num(s): m = re.search(r"-?\d+(?:\.\d+)?", s or ""); return float(m[0]) if m else math.nan
def netto(a): return a if a.startswith("ESPLOSIONE") else a.rsplit(".", 1)[-1]                          # weapons.bombs.Mk_82 -> Mk_82

def leggi(d):
    r = dict(lanci={}, scoppi=[], bersagli=[], raffiche=[], impatti=[], voli=collections.defaultdict(list), ancora=[], schede=collections.OrderedDict(), avvisi=[], sparite=[])
    for t, k, c in righe(d):
        if k == "COLPO": r["lanci"][c[0]] = dict(arma=netto(c[1]), t=float(c[2]), quota=num(c[4]), kt=num(c[5]), muso=num(c[6]), rotta=num(c[7]))
        elif k == "SCOPPIO_ARMA": r["scoppi"].append(dict(nome=c[0], arma=netto(c[1]), t=float(c[2]), p=tuple(map(float, c[4].split())), come=c[5], alto=num(c[6]), volo=num(c[7]), v=num(c[8]), angolo=num(c[9]), gittata=num(c[10]), errore=num(c[11]), eta=num(c[12])))
        elif k == "BERSAGLIO":
            vite = [tuple(map(float, x.split(":"))) for x in c[8].split()]
            r["bersagli"].append(dict(lancio=c[0], arma=netto(c[1]), tipo=c[2], nome=c[3], dist=float(c[4]) if c[4] != "-" else None, avanti=float(c[5]), lato=float(c[6]), vita0=float(c[7]), vite=vite, esito=c[9]))
        elif k == "RAFFICA": r["raffiche"].append(dict(mira=c[0], arma=netto(c[1]), colpi=num(c[2]), dist=num(c[3]), durata=num(c[4])))
        elif k == "IMPATTI": r["impatti"].append((c[0], netto(c[1]), float(c[2]), float(c[3]), int(c[4]), c[6] if len(c) > 6 else ""))
        elif k == "VOLO": r["voli"][c[0]].append((float(c[2]), float(c[4]), float(c[5]), float(c[6])))
        elif k == "ANCORA_IN_VOLO": r["ancora"].append(c)
        elif k in ("DESC", "AMMO"): r["schede"].setdefault((k, c[0] if k == "DESC" else re.sub(r"^\d+ ", "", c[0]) + " " + (re.search(r"typeName=([^;]*)", "|".join(c)) or [0, ""])[1]), []).append(c[1] if len(c) > 1 else "")
        elif k in ("SENZA_FIGLI", "RIPIEGO", "MAI_VISTA", "ERRORE") or k == "GRIGLIA" and not c[-1].endswith(" 0"): r["avvisi"].append(f"t {t:.1f} {k} {' '.join(c)}")
        elif k == "SPARITA": r["sparite"].append(c)
    return r

def raggi(l):
    """dai bersagli (distanza, esito): raggio entro cui muoiono tutti, il morto piu' lontano, il danneggiato piu' lontano, l'intatto piu' vicino"""
    l = sorted(l); tutti = 0.0
    for x, e in l:
        if e != "distrutto": break
        tutti = x
    m = lambda f, q: (q(x) if (x := [a for a, e in l if f(e)]) else None)
    return tutti, m(lambda e: e == "distrutto", max), m(lambda e: e != "intatto", max), m(lambda e: e == "intatto", min)

def esplosivo(schede, arma):
    """kg dichiarati da DCS (warhead.explosiveMass); per le esplosioni di riferimento la potenza e' nel nome"""
    if m := re.match(r"ESPLOSIONE_([\d.]+)kg", arma): return float(m[1])
    for (k, n), l in schede.items():
        if k == "DESC" and netto(n) == arma and (m := re.search(r"warhead\.explosiveMass=([\d.]+)", "; ".join(l))): return float(m[1])

def tabella(cartelle):
    tutto = [(d, leggi(d)) for d in cartelle]; out, dati = [], []; P = out.append; f = lambda x, n=1: "-" if x is None or x != x else f"{x:.{n}f}"
    schede = collections.OrderedDict(); [schede.update(r["schede"]) for _, r in tutto]
    P("LANCI E IMPATTI   (previsione = distanza fra il punto calcolato e lo scoppio; bersagli = da quanto erano posati)")
    P(f"{'arma':<20}{'lancio':<8}{'quota m':>8}{'kt':>6}{'muso':>7}{'volo s':>8}{'v m/s':>7}{'angolo':>8}{'gittata':>9}{'scoppio':>12}{'previsione':>12}{'bersagli s':>12}")
    for d, r in tutto:
        for s in r["scoppi"]:
            if s["arma"].startswith("ESPLOSIONE"): continue
            l = r["lanci"].get(s["nome"].split(".")[0], {}); come = s["come"] if s["alto"] < 5 else f"a {s['alto']:.0f} m"
            P(f"{s['arma']:<20}{s['nome']:<8}{f(l.get('quota'), 0):>8}{f(l.get('kt'), 0):>6}{f(l.get('muso')):>7}{f(s['volo'], 2):>8}{f(s['v'], 0):>7}{f(s['angolo']):>8}{f(s['gittata'], 0):>9}{come:>12}{f(s['errore']):>12}{f(s['eta']):>12}")
        gruppi = collections.defaultdict(list); [gruppi[s["nome"].split(".")[0]].append(s) for s in r["scoppi"] if "." in s["nome"]]
        for n, g in gruppi.items():
            if len(g) > 1: P(f"   {n}: {len(g)} {g[0]['arma']}, distanze fra loro {' '.join(f(math.dist(a['p'], b['p']), 0) for i, a in enumerate(g) for b in g[i + 1:])} m, scoppi in {max(s['t'] for s in g) - min(s['t'] for s in g):.2f} s")
        for c in r["sparite"]: P(f"   {c[0]} {netto(c[1])}: aperta o sparita in aria {c[2]}, {c[4]}, {c[5]}")
        for a in r["avvisi"]: P(f"   ATTENZIONE {pathlib.Path(d).name}: {a}")
    per = collections.defaultdict(lambda: collections.defaultdict(list)); eta = {}
    for d, r in tutto:
        for b in r["bersagli"]:
            n = pathlib.Path(d).name; dati.append(dict(prova=n, lancio=b["lancio"], arma=b["arma"], tipo=b["tipo"], distanza_m=b["dist"], avanti_m=b["avanti"], lato_m=b["lato"], vita_prima=b["vita0"], vite=" ".join(f"{a:g}s={v:g}" for a, v in b["vite"]), esito=b["esito"]))
            if b["dist"] is None: continue
            e = next((s["eta"] for s in r["scoppi"] if s["nome"].split(".")[0] == b["lancio"]), math.nan); nome = b["arma"] + (f" (bersagli da {e:g} s)" if b["arma"].startswith("ESPLOSIONE") else "")
            per[nome][b["tipo"]].append((b["dist"], b["esito"], b)); eta[nome] = next((s["arma"] for s in r["scoppi"] if s["nome"].startswith(b["lancio"])), b["arma"])      # per la CBU i kg sono quelli di una BLU-73
    P(""); P("DISTANZA -> DANNO   X distrutto, d danneggiato (vita rimasta %), . intatto; metri dal punto di scoppio vero, o dal piu' vicino se sono piu' d'uno")
    for arma, tt in per.items():
        kg = esplosivo(schede, eta[arma]); P(f"-- {arma}" + (f", {kg:g} kg dichiarati" if kg else ""))
        for tipo in sorted(tt, key=lambda x: TIPI.index(x) if x in TIPI else 9):
            P(f"   {tipo:<10}" + "  ".join(f"{x:.0f}{SEGNO[e]}" + (f"{100 * b['vite'][-1][1] / b['vita0']:.0f}%" if e == "danneggiato" else "") for x, e, b in sorted(tt[tipo], key=lambda q: q[0])))
    P(""); P("RAGGI   Z = distanza / kg^(1/3), con i kg della riga sopra: se DCS segue la scala dei cubi (Hopkinson-Cranz) lo stesso danno ha lo stesso Z per tutte le armi")
    P(f"{'arma':<42}{'bersaglio':<11}{'n':>4}{'muoiono tutti entro':>21}{'morto piu lontano':>19}{'danno piu lontano':>19}{'intatto piu vicino':>20}{'Z morto':>9}{'Z danno':>9}")
    for arma, tt in per.items():
        kg = esplosivo(schede, eta[arma])
        for tipo in sorted(tt, key=lambda x: TIPI.index(x) if x in TIPI else 9):
            a, b, c, e = raggi([(x, y) for x, y, _ in tt[tipo]]); z = lambda x: f(x / kg ** (1 / 3), 2) if x and kg else "-"
            P(f"{arma:<42}{tipo:<11}{len(tt[tipo]):>4}{f(a):>21}{f(b):>19}{f(c):>19}{f(e):>20}{z(b):>9}{z(c):>9}")
    for d, r in tutto:
        for a in sorted({b["lancio"] for b in r["bersagli"] if b["dist"] is None}):
            c = [b for b in r["bersagli"] if b["lancio"] == a and b["esito"] == "distrutto"]
            P(f"RIPIEGO {a}: punti di scoppio non visti. Colpiti {len(c)} bersagli su {sum(b['lancio'] == a for b in r['bersagli'])} del tappeto" + (f", avanti {min(b['avanti'] for b in c):.0f}..{max(b['avanti'] for b in c):.0f} m, lato {min(b['lato'] for b in c):.0f}..{max(b['lato'] for b in c):.0f} m" if c else ""))
    if any(r["raffiche"] for _, r in tutto):
        P(""); P("CANNONI   colpi contati sui carri del tappeto (S_EVENT_HIT); la posizione vera e' ignota entro un carro (3.6 m di lato), i colpi fra le file e fuori dal tappeto non si vedono")
        for _, r in tutto:
            for q in r["raffiche"]:
                l = [(la, av, n) for m, a, av, la, n, _ in r["impatti"] if m == q["mira"] and a == q["arma"]]; x = [la for la, _, n in l for _ in range(n)]; y = [av for _, av, n in l for _ in range(n)]
                if len(x) < 2: continue
                s = math.sqrt(max(0, statistics.pvariance(x) - 3.6 ** 2 / 12))      # tolta la larghezza del carro, distribuzione uniforme
                P(f"{q['arma']:<18}{q['colpi']:.0f} colpi in {q['durata']:.1f} s da {q['dist']:.0f} m: di lato media {statistics.mean(x):+.1f} m, scarto tipo {s:.1f} m = {1000 * s / q['dist']:.1f} mil; lungo la rotta media {statistics.mean(y):+.0f} m, scarto tipo {statistics.pstdev(y):.0f} m")
                for la in sorted({a for a, _, _ in l}): P(f"      lato {la:+5.0f} m {sum(n for a, _, n in l if a == la):>5} " + "#" * round(40 * sum(n for a, _, n in l if a == la) / len(x)))
                e = collections.Counter(v for m, a, _, _, _, v in r["impatti"] if m == q["mira"] and a == q["arma"]); P("      carri: " + ", ".join(f"{n} {v}" for v, n in e.most_common(6)))
    lenti = [(r, n, v) for _, r in tutto for n, v in r["voli"].items() if v[-1][0] - v[0][0] > 25 and v[len(v) // 2][2] < 40 and v[0][1] > 100 and "BLU" not in str([s["arma"] for s in r["scoppi"] if s["nome"] == n])]
    if lenti: P(""); P("ILLUMINANTI   la fine della luce non si legge dallo script: si guarda nelle foto")
    for r, n, v in lenti:
        w = [-x[3] for x in v if x[2] < 40][3:] or [math.nan]; P(f"{n:<8}{r['lanci'].get(n.split('.')[0], {}).get('arma', '?'):<18}visto da {v[0][0]:.1f} a {v[-1][0]:.1f} s dal lancio, dal suolo {v[0][1]:.0f} -> {v[-1][1]:.0f} m, lento da {next((x[0] for x in v if x[2] < 40), math.nan):.1f} s a {next((x[1] for x in v if x[2] < 40), math.nan):.0f} m, discesa media {statistics.mean(w):.1f} m/s")
    return out, dati, schede

def scrivi(d, cartelle):
    out, dati, schede = tabella(cartelle); d = pathlib.Path(d); (d / "effetti.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    with (d / "effetti.csv").open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, ["prova", "lancio", "arma", "tipo", "distanza_m", "avanti_m", "lato_m", "vita_prima", "vite", "esito"]); w.writeheader(); w.writerows(dati)
    (d / "armi_dichiarate.txt").write_text("\n".join(f"== {k} {n}\n" + "\n".join("   " + x for x in "; ".join(l).split("; ")) for (k, n), l in schede.items()) + "\n", encoding="utf-8")
    return out, dati, schede

def riassunto(d):
    """per report.py"""
    _, dati, schede = scrivi(d, [d]); return "poligono:", len(dati), "bersagli misurati,", len(schede), "schede d'arma: tabelle in effetti.txt, effetti.csv, armi_dichiarate.txt"

if __name__ == "__main__":
    base = pathlib.Path(sys.argv[1]); c = [base] if righe(base) else [p for p in sorted(base.glob("arm_*")) if righe(p)]
    if not c: sys.exit(f"nessuna prova del poligono in {base}")
    print("\n".join(scrivi(base, c)[0]))
