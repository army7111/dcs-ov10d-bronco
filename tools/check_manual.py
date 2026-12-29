"""Confronta il manuale italiano e quello inglese senza stamparli: python -X utf8 tools/check_manual.py [--fonte DIR] [capitoli, per esempio 04 05]

Per ogni coppia it/en: titoli (numero e livello), tabelle (righe e colonne), figure, liste di procedura, riquadri e numeri uguali. Poi: figure esistenti e della
misura giusta, rimandi che trovano il loro titolo, tasti citati che esistono in Input/OV-10D/comandi.lua, accenti veri, nessun percorso o nome personale.
ERRORE = da correggere, codice d'uscita 1. AVVISO = da guardare."""
import argparse, collections, getpass, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make_manual as mm

a = argparse.ArgumentParser(description="Controllo del manuale"); a.add_argument("capitoli", nargs="*"); a.add_argument("--fonte"); a = a.parse_args()
if a.fonte: mm.SRC = pathlib.Path(a.fonte).resolve()
errori = avvisi = 0
def err(*x):
    global errori; errori += 1; print("ERRORE", *x)
def avv(*x):
    global avvisi; avvisi += 1; print("AVVISO", *x)

LARGHEZZE = {"larga": 168, "apertura": 210, "": 83, "piccola": 57}      # mm a stampa, come in stile.css
CHI = {x.lower() for x in (getpass.getuser(), os.environ.get("COMPUTERNAME", ""), os.environ.get("USERNAME", "")) if len(x) > 3}
PERSONALE = re.compile(r"[A-Za-z]:[\\/]+(Users|Utenti)[\\/]+(?!<|%|tuo|your|nome|name)[\w.-]+|/(home|Users)/[a-z][\w.-]+|\b[EF]:[\\/]|[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I)
FALSI = re.compile(r"(?<![\w`])(perche|poiche|cioe|piu|puo|gia|cosi|giu|e|sara|verra|velocita|quantita|citta|meta|unita|qualita|possibilita|densita|umidita)'(?=[\s.,;:)]|$)", re.I)


def righe_testo(tok):
    """testo da leggere di ogni blocco, senza indirizzi dei collegamenti e nomi dei file"""
    for t in tok:
        if t.type == "inline": yield mm.Libro.piano(t.children)
        elif t.type == "fence": yield t.content


def numeri(s):
    s = re.sub(r"(?<=\d)[\u00a0\u202f\u2009 ](?=\d{3}(?!\d))", "", s)              # 1 040 = 1040
    s = re.sub(r"(?<=\d)[.,](?=\d)", "", s)                                        # 1.040 = 1,040 e 0,5 = 0.5: i separatori non contano
    return re.findall(r"\d+", s)


def esamina(f):
    testo = f.read_text(encoding="utf-8"); tok = libro.md.parse(testo)
    r = dict(testo=testo, tok=tok, titoli=[], tabelle=[], figure=[], liste=[], avvisi=[], sezioni=[])
    sez, tab = ["(apertura)", []], None
    r["sezioni"].append(sez)
    for i, t in enumerate(tok):
        if t.type == "heading_open":
            n = mm.Libro.piano(tok[i + 1].children); r["titoli"].append((t.tag, n))
            if t.tag == "h2": sez = [n, []]; r["sezioni"].append(sez)
        elif t.type == "table_open": tab = [0, 0]; r["tabelle"].append(tab)
        elif t.type == "tr_open": tab[0] += 1
        elif t.type == "th_open": tab[1] += 1
        elif t.type == "fence":
            if t.info.strip() != "checklist": err(f"{f.parent.name}/{f.name}: blocco fra tre apici inversi senza la parola checklist (riga {t.map[0] + 1})")
            v = [x.strip() for x in t.content.splitlines() if x.strip()]
            r["liste"].append("".join("#" if x.startswith("#") else "v" if " .. " in x else "-" for x in v[1:])); sez[1].append(t.content)
            for x in v[1:]:
                if not x.startswith("#") and " .. " not in x: err(f"{f.parent.name}/{f.name}: riga di procedura senza ' .. POSIZIONE': {x[:60]}")
        elif t.type == "inline":
            sez[1].append(mm.Libro.piano(t.children))
            for j, c in enumerate(t.children):
                if c.type == "image":
                    seg = re.match(r"\s*\{\.([\w-]+)\}", t.children[j + 1].content) if j + 1 < len(t.children) and t.children[j + 1].type == "text" else None
                    r["figure"].append((c.attrGet("src"), seg[1] if seg else "", c.content))
        elif t.type == "blockquote_open":
            m = re.match(r"\*\*(.+?)\*\*", tok[i + 2].content if tok[i + 2].type == "inline" else "")
            et = m[1].strip(" .:").upper() if m else ""
            r["avvisi"].append(mm.ETICHETTE.get(et, "citazione"))
            if not et in mm.ETICHETTE: avv(f"{f.parent.name}/{f.name}: riquadro senza etichetta conosciuta: {tok[i + 2].content[:50]}")
    return r


def figura(nome, src, classe, did, visti={}):
    if classe not in LARGHEZZE: err(f"{nome}: segno di figura sconosciuto {{.{classe}}}")
    p = (mm.DOC / "it" / src).resolve()
    if not p.is_file(): err(f"{nome}: figura mancante {src}"); return
    if not did.strip() and classe != "apertura": avv(f"{nome}: figura senza didascalia {src}")
    if p.suffix.lower() == ".svg":
        s = p.read_text(encoding="utf-8")
        import xml.etree.ElementTree as ET
        try: ET.fromstring(s)
        except ET.ParseError as e: err(f"{nome}: {p.name} non e' un SVG valido: {e}"); return
        m = re.search(r'viewBox="[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)', s)
        corpi = [float(x) for x in re.findall(r"font-size\s*[=:]\s*[\"']?\s*([\d.]+)", s)]
        if not m: avv(f"{nome}: {p.name} senza viewBox")
        elif corpi:
            pt = min(corpi) / float(m[1]) * LARGHEZZE.get(classe, 168) / 25.4 * 72
            if pt < 7.4: avv(f"{nome}: {p.name}, testo piu' piccolo circa {pt:.1f} pt a stampa (almeno 8)")
        if re.search(r'href="(https?:|file:)', s): err(f"{nome}: {p.name} contiene un collegamento esterno")
        controlla_nomi(p.name, s)
    elif p not in visti:
        visti[p] = 1
        from PIL import Image
        with Image.open(p) as im:
            if im.width > 1600: avv(f"{nome}: {p.name} e' larga {im.width} px (massimo 1600)")
        if p.suffix.lower() not in (".jpg", ".jpeg"): avv(f"{nome}: {p.name} non e' JPEG")


def controlla_nomi(nome, s):
    for m in PERSONALE.finditer(s): err(f"{nome}: percorso o indirizzo personale: {m[0]}")
    for x in CHI:
        if x in s.lower(): err(f"{nome}: contiene il nome dell'utente o del computer")


import tempfile
libro = mm.Libro("it", pathlib.Path(tempfile.gettempdir())); libri = {"it": libro, "en": mm.Libro("en", libro.lavoro)}
coppie = []
for num, it, en, _ in mm.CAPITOLI:
    ff = {"it": mm.DOC / "it" / f"{it}.md", "en": mm.DOC / "en" / f"{en}.md"}
    for lang, f in ff.items():
        if f.is_file(): libri[lang].leggi(mm.Capitolo(num, f.stem, lang, f.read_text(encoding="utf-8"), ""))
        elif ff["en" if lang == "it" else "it"].is_file(): err(f"manca {lang}/{f.name}")
    if not any(f.is_file() for f in ff.values()): avv(f"capitolo {num} non ancora scritto")
    elif all(f.is_file() for f in ff.values()) and (not a.capitoli or num in a.capitoli): coppie.append((num, ff))
mm.Tasti.carica()
conosciuti = {f.name for l in ("it", "en") for f in (mm.DOC / l).glob("*.md")} - {f"{x}.md" for c in mm.CAPITOLI for x in c[1:3]}
for x in conosciuti: avv(f"file fuori dall'elenco dei capitoli: {x}")

for num, ff in coppie:
    d = {l: esamina(f) for l, f in ff.items()}; I, E = d["it"], d["en"]
    for lang, f in ff.items():
        nome = f"{lang}/{f.name}"; r = d[lang]
        if [t for t, _ in r["titoli"]].count("h1") != 1: err(f"{nome}: ci vuole un solo titolo '#'")
        if "breve" not in r["avvisi"]: avv(f"{nome}: manca il riquadro IN BREVE / AT A GLANCE")
        controlla_nomi(nome, r["testo"])
        for m in re.finditer(r"\b(TODO|FIXME|XXX|DA FARE|DA SCRIVERE)\b", r["testo"]): err(f"{nome}: segnaposto rimasto: {m[0]}")
        if lang == "it":
            for m in FALSI.finditer(re.sub(r"`[^`]*`", "", r["testo"])): err(f"{nome}: apostrofo al posto dell'accento: {m[0]}")
        for src, classe, did in r["figure"]:
            figura(nome, src, classe, did)
            if re.search(r"_(it|en)\.\w+$", src) and not re.search(rf"_{lang}\.\w+$", src): err(f"{nome}: figura dell'altra lingua: {src}")
        cap = next(c for c in libri[lang].capitoli if c.num == num)
        for t in r["tok"]:
            if t.type != "inline": continue
            for c in t.children:
                if c.type == "link_open": libri[lang].rimando(cap, c.attrGet("href"))
                elif c.type == "code_inline" and mm.Tasti.noti:
                    p = [x.strip() for x in c.content.split("+")]
                    if len(p) > 1 and p[0].lower() in mm.MODIFICATORI and mm.normale(c.content) not in mm.Tasti.noti | mm.Tasti.comuni: err(f"{nome}: tasto che non esiste nei comandi: {c.content}")
    n = ff["it"].name
    if [t for t, _ in I["titoli"]] != [t for t, _ in E["titoli"]]:
        k = next((i for i, (x, y) in enumerate(zip(I["titoli"], E["titoli"])) if x[0] != y[0]), min(len(I["titoli"]), len(E["titoli"])))
        err(f"{n}: titoli diversi, it {len(I['titoli'])} en {len(E['titoli'])}; dal numero {k + 1}: {I['titoli'][k:k + 1]} / {E['titoli'][k:k + 1]}")
    if len(I["tabelle"]) != len(E["tabelle"]): err(f"{n}: tabelle it {len(I['tabelle'])}, en {len(E['tabelle'])}")
    for i, (x, y) in enumerate(zip(I["tabelle"], E["tabelle"]), 1):
        if x != y: err(f"{n}: tabella {i}, righe e colonne it {x} en {y}")
    neutro = lambda l: [(re.sub(r"_(it|en)(\.\w+)$", r"\2", s), c) for s, c, _ in l]
    if neutro(I["figure"]) != neutro(E["figure"]): err(f"{n}: figure diverse: {sorted(set(neutro(I['figure'])) ^ set(neutro(E['figure']))) or 'ordine'}")
    if I["liste"] != E["liste"]:
        k = next((i for i, (x, y) in enumerate(zip(I["liste"], E["liste"])) if x != y), None)
        err(f"{n}: liste di procedura diverse, it {len(I['liste'])} en {len(E['liste'])}" + (f"; lista {k + 1}: {I['liste'][k]} / {E['liste'][k]}" if k is not None else ""))
    if I["avvisi"] != E["avvisi"]: err(f"{n}: riquadri diversi: {I['avvisi']} / {E['avvisi']}")
    if I["sezioni"] and E["sezioni"]:
        pari = len(I["sezioni"]) == len(E["sezioni"])                          # sezioni spaiate: si confrontano i numeri del capitolo intero
        tutto = lambda z: [("capitolo intero", [s for _t, p in z["sezioni"] for s in p])]
        for (tx, x), (_ty, y) in zip(I["sezioni"], E["sezioni"]) if pari else zip(tutto(I), tutto(E)):
            cx, cy = (collections.Counter(q for s in z for q in numeri(s)) for z in (x, y))
            piu_it, piu_en = cx - cy, cy - cx
            grandi = lambda c: sorted(k for k in c if int(k) > 12)
            if grandi(piu_it) or grandi(piu_en): err(f"{n}, {tx}: numeri diversi, solo it {grandi(piu_it)}, solo en {grandi(piu_en)}")
            elif piu_it or piu_en: avv(f"{n}, {tx}: numeri piccoli diversi, solo it {sorted(piu_it.elements())}, solo en {sorted(piu_en.elements())}")

errori += sum("rimando" in x for x in mm.avvisi)          # li ha gia' scritti Libro.rimando
print(f"{len(coppie)} capitoli confrontati, {errori} errori, {avvisi} avvisi")
sys.exit(1 if errori else 0)
