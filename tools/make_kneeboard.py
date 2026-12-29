"""Kneeboard di DCS (6 pagine) e checklist A5 da stampare, nelle due lingue: python -X utf8 tools/make_kneeboard.py [opzione]

  (niente)                 le 6 pagine: le disegna e le installa in mod/OV-10D/Cockpit/Scripts/KNEEBOARD (it, en, pages, pagina.lua)
  --bozza CARTELLA [n ...] le stesse pagine, solo come immagini in una cartella; in piu' ridotte a 500 px di altezza, come si vedono in gioco
  --a5 [CARTELLA]          le checklist complete: OV-10D_Checklist_A5_IT, _EN.pdf in mod/OV-10D/Doc (o nella cartella) e docs/manuale/checklist/riquadri_it, _en.md

Fonte delle 6 pagine: docs/manuale/kneeboard, un file .html per pagina con le due lingue insieme, e stile.css. Segni:
  [[italiano|english]]   {Comando} = tasto di fabbrica, da Input/OV-10D/comandi.lua   <code>SCRITTA DEL PANNELLO</code>
Fonte dell'A5: docs/manuale/checklist (00_sezioni.yaml spiega la forma delle pagine, disegni.py ha i disegni).
Sotto mod/ non si scrive mentre DCS e' in esecuzione. Impagina Edge senza finestra; il programma si ferma se una pagina trabocca o ha testo sotto TESTO_MIN.
"""
import html, json, pathlib, re, shutil, subprocess, sys, tempfile
import pymupdf, yaml
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTE, IMG = ROOT / "docs/manuale/checklist", ROOT / "docs/manuale/img"
PAGINE = ROOT / "docs/manuale/kneeboard"
KB, DOC = ROOT / "mod/OV-10D/Cockpit/Scripts/KNEEBOARD", ROOT / "mod/OV-10D/Doc"
COMANDI = ROOT / "mod/OV-10D/Input/OV-10D/comandi.lua"
EDGE = [p for p in (pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"), pathlib.Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")) if p.exists()]
KW, KH, TESTO_MIN = 1024, 1536, 26                 # pagina della kneeboard, px
W, H = 1024, 1543                                  # pagina della checklist A5
CORPO_MIN, CORPO_MAX = 25, 37                      # px: 25 = circa 9 pt sull'A5
LINGUE = ("it", "en")
sys.dont_write_bytecode = True
sys.path.insert(0, str(FONTE))
import disegni

PAROLE = {"attenzione": ("ATTENZIONE", "WARNING"), "nota": ("NOTA", "NOTE"), "indice": ("Indice", "Contents"), "sim": ("Solo per simulazione", "For simulation only"),
          "sotto": ("Lista di controllo", "Checklists")}


# ------------------------------------------------------------ fonte
def tasti():
    """nome del comando -> tasto di fabbrica, scritto come nel gioco"""
    src = COMANDI.read_text(encoding="utf-8")
    k = {}
    for m in re.finditer(r"\{\s*combos = (?:k2\()?k\(([^)]*)\)(?:, k\([^)]*\)\))?, (?:down|pressed) = (?:Keys\.)?(\w+)(?:, value_down = (\d))?", src):
        c = [x.replace("\\\\", "\\") for x in re.findall(r"'([^']+)'", m[1])]
        nome = f"SEAT{m[3]}" if m[2] == "iCommandViewCockpitChangeSeat" else m[2]
        assert nome not in k, nome
        k[nome] = " + ".join(c[1:] + c[:1])
    assert 'defaultDeviceAssignmentFor("plane_eject"), down = iCommandPlaneEject' in src
    k["iCommandPlaneEject"] = "LCtrl + E"          # tasto comune di DCS, lo da' defaultDeviceAssignmentFor
    return k


def leggi():
    sezioni = yaml.safe_load((FONTE / "00_sezioni.yaml").read_text(encoding="utf-8"))
    pagine = []
    for f in sorted(FONTE.glob("[0-9][0-9]_*.yaml")):
        if not f.name.startswith("00"): pagine += yaml.safe_load(f.read_text(encoding="utf-8"))
    sigle = [s["sigla"] for s in sezioni]
    assert len({p["id"] for p in pagine}) == len(pagine)
    assert [sigle.index(p["scheda"]) for p in pagine] == sorted(sigle.index(p["scheda"]) for p in pagine), "pagine fuori ordine"
    for n, p in enumerate(pagine): p["n"] = n + 2; p["sez"] = sezioni[sigle.index(p["scheda"])]
    return sezioni, pagine


def pezzi(x):
    """tutte le coppie [it, en] della fonte: servono ai controlli"""
    if isinstance(x, dict):
        for v in x.values(): yield from pezzi(v)
    elif isinstance(x, list):
        if len(x) == 2 and all(isinstance(q, str) for q in x): yield x
        else:
            for v in x: yield from pezzi(v)


def controlla(pagine, K):
    usati = set()
    for p in pagine:
        for b in p["blocchi"]:
            assert len(set(b) & {"lista", "dati", "tabella", "nota", "attenzione", "disegno", "tasti"}) == 1, (p["id"], b)
            for v in b.get("voci", []):
                if "tasti" in b:
                    assert all(q in K or q[0] == "=" for q in v[2:]), (p["id"], v)
                    if p["scheda"] == "tasti": usati |= set(v[2:])
                else: assert len(v) in (3, 4), (p["id"], v)
            for r in b.get("righe", []): assert len(r) == len(b["colonne"]), (p["id"], r)
        testo = json.dumps(p["blocchi"], ensure_ascii=False)
        for m in re.findall(r"\{(\w+)\}", testo): assert m in K, (p["id"], m)
        assert not re.search(r"\b(piu|puo|gia|cosi|perche|giu|finche|velocita|quota')\b'?", testo), p["id"]
    for i, e in ((v[0], v[1]) for p in pagine for b in p["blocchi"] for v in b.get("voci", [])):
        assert re.findall(r"\{\w+\}", i) == re.findall(r"\{\w+\}", e), (i, e)                                   # stessi tasti nelle due lingue
        nn = lambda s: sorted(re.findall(r"\d+", re.sub(r"(?<=\d)[ ,.](?=\d{3}\b)", "", re.sub(r"(?<=\d)[,.](?=5 )", ".", s))))
        assert nn(i) == nn(e), (i, e)                                                                             # stessi numeri
    assert not set(K) - usati, ("tasti che mancano nelle pagine dei tasti", set(K) - usati)


def numeri(s, i):
    """da cinque cifre in su: 13 000 in italiano, 13,000 in inglese; il segno % non va mai a capo da solo"""
    s = re.sub(r"(?<!\d)(\d{2})[ ,](?=\d{3}(?!\d))", "\\1\u00a0" if i == 0 else r"\1,", str(s))
    return re.sub(r"(?<=\d) (?=%)", "\u00a0", s)


# ------------------------------------------------------------ pagina
class Impagina:
    def __init__(self, li, sezioni, pagine, K):
        self.i, self.li, self.sez, self.pag, self.K = LINGUE.index(li), li, sezioni, pagine, K

    def t(self, it, en=None):
        return (it, en)[self.i] if en is not None else (it[self.i] if isinstance(it, (list, tuple)) else str(it))

    def ricco(self, s):
        s = html.escape(numeri(s, self.i), quote=False)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        return re.sub(r"\{(\w+)\}", lambda m: f"<kbd>{html.escape(self.K[m[1]])}</kbd>", s)

    def tasto(self, q):
        return f"<kbd>{html.escape(self.K[q] if q in self.K else q[1:].replace('+', ' + '))}</kbd>"

    def blocco(self, b):
        t, ricco = self.t, self.ricco
        if "disegno" in b:
            nome = b["disegno"]
            if nome in disegni.FOTO: return f'<div class="d foto"><img src="{(IMG / disegni.FOTO[nome]).as_uri()}"></div>'
            h, s = getattr(disegni, nome)(lambda it, en: (it, en)[self.i])
            return f'<div class="d"><svg viewBox="0 0 1000 {h}">{s}</svg></div>'
        for k in ("nota", "attenzione"):
            if k in b: return f'<div class="{k}"><b>{t(PAROLE[k])}</b><span>{ricco(t(b[k]))}</span></div>'
        if "tabella" in b:
            cel = lambda c: ricco(t(c) if isinstance(c, list) else c)
            pari = sum(len(str(c)) for r in b["righe"] for c in r[1:] if not isinstance(c, list)) and all(not isinstance(c, list) or len(t(c)) < 16 for r in b["righe"] for c in r[1:])
            q = f'<table class="{"num" if pari else ""}"><tr><td class="t" colspan="{len(b["colonne"])}">{ricco(t(b["tabella"]))}</td></tr><tr>' + "".join(f"<th>{cel(c)}</th>" for c in b["colonne"]) + "</tr>"
            return q + "".join("<tr>" + "".join(f"<td>{cel(c)}</td>" for c in r) + "</tr>" for r in b["righe"]) + "</table>"
        tipo = next(k for k in ("lista", "dati", "tasti") if k in b)
        q = f'<div class="lista {tipo}{" rosso" if b.get("rosso") else ""}"><div class="t">{ricco(t(b[tipo]))}</div>'
        for n, v in enumerate(b["voci"], 1):
            s = "".join(self.tasto(x) for x in v[2:]) if tipo == "tasti" else ricco(v[2] if len(v) == 3 else v[2 + self.i])
            fermo = ' fermo' if tipo != 'tasti' and len(re.sub(r'[`{}]', '', str(v[2] if len(v) == 3 else v[2 + self.i]))) <= 18 else ''
            q += '<div class="v">' + (f'<i>{n}</i>' if tipo == "lista" else "") + f'<span class="a">{ricco(v[self.i])}</span><span class="p"></span><span class="s{fermo}">{s}</span></div>'
        return q + "</div>"

    def linguette(self, attiva):
        n = len(self.sez); passo = (H - 200) / n; q = ""
        for k, s in enumerate(self.sez):
            on = attiva is s
            q += f'<div class="ling{" on" if on else ""}{" r" if s.get("rosso") else ""}" style="top:{120 + k * passo:.0f}px;height:{passo - 8:.0f}px">' + (f"<span>{self.t(s['corta']) if 'corta' in s else s[self.li]}</span>" if on else "") + "</div>"
        return q

    def pagina(self, p):
        r = " rossa" if p["sez"].get("rosso") else ""
        fonte = p.get("fonte", "")
        if self.i: fonte = (fonte.replace("sez.", "sect.").replace("parte", "part").replace("pag.", "p.")
                            .replace("soglie delle spie dal codice", "light limits from code").replace("carichi ammessi da OV-10D.lua", "allowed stores from OV-10D.lua")
                            .replace("cadenza e colpi dal codice della mod", "rate and rounds from the mod's code").replace("intervalli di lancio dal codice della mod", "firing intervals from the mod's code")
                            .replace("comportamento letto nel codice della mod", "behaviour read in the mod's code").replace("campi visivi stimati", "fields of view estimated")
                            .replace("dati della mappa Caucaso di DCS (torri e radiofari)", "DCS Caucasus map data (towers and beacons)").replace("effetti letti nel codice della mod", "effects read in the mod's code")
                            .replace("durata della batteria stimata", "battery life estimated").replace("tempi di grippaggio e consumo stimati", "seizure time and fuel use estimated"))
        corpo = "".join(self.blocco(b) for b in p["blocchi"])
        return (f'<section class="page{r}" id="{p["id"]}"><header><h1>{self.ricco(p[self.li])}</h1><div class="n">{p["n"]}</div></header>'
                f'<div class="corpo">{corpo}</div>{self.linguette(p["sez"])}<footer><span>{html.escape(fonte)}</span><span>OV-10D &nbsp;·&nbsp; {self.t(PAROLE["sim"])}</span></footer></section>')

    def indice(self):
        q = ""
        for s in self.sez:
            pp = [p for p in self.pag if p["sez"] is s]
            q += f'<div class="gr{" r" if s.get("rosso") else ""}"><h2>{s[self.li]}</h2>' + "".join(f'<a href="#{p["id"]}"><b>{p["n"]}</b><span>{self.ricco(self.breve(p, s))}</span></a>' for p in pp) + "</div>"
        return (f'<section class="page indice" id="indice"><div class="hero"><img src="{(IMG / "tavoletta_copertina.jpg").as_uri()}"><div><h1>OV-10D Bronco</h1><p>{self.t(PAROLE["sotto"])}</p></div></div>'
                f'<div class="corpo"><div class="col">{q}</div></div><footer><span></span><span>{self.t(PAROLE["sim"])}</span></footer></section>')

    def breve(self, p, s):
        q = p[self.li]
        for pre in ("Limiti: ", "Limits: ", "Tasti: ", "Keys: ", "Armi: ", "Weapons: "): q = q.removeprefix(pre)
        return q[0].upper() + q[1:]

    def documento(self, solo=None):
        pp = [self.indice()] * (not solo or "indice" in solo) + [self.pagina(p) for p in self.pag if not solo or p["id"] in solo]
        return f'<!doctype html><html lang="{self.li}"><head><meta charset="utf-8"><title>OV-10D</title><style>{CSS}</style></head><body>{"".join(pp)}<pre id="esito"></pre><script>{JS}</script></body></html>'


CSS = """
@page{size:1024px 1543px;margin:0} .page{break-after:page}
*{box-sizing:border-box;margin:0;padding:0} html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:"Segoe UI",sans-serif;color:#24282A;width:max-content} #esito{display:none}
.page{position:relative;width:1024px;height:1543px;background:#ECEAE0;overflow:hidden}
header{position:absolute;left:0;top:0;width:1024px;height:104px;background:#34463A;display:flex;align-items:center;justify-content:space-between;padding:0 26px 4px 36px}
h1{font:600 47px/1.05 "Bahnschrift";color:#fff;letter-spacing:.2px;white-space:nowrap}
header .n{font:700 44px/72px "Bahnschrift";color:#fff;background:#D9772B;border-radius:10px;min-width:82px;text-align:center}
.rossa header{background:#B3261E} .rossa header .n{background:#fff;color:#B3261E}
.rossa header:after{content:"";position:absolute;left:0;bottom:-12px;width:100%;height:12px;background:repeating-linear-gradient(115deg,#24282A 0 22px,#F2C230 22px 44px)}
.corpo{position:absolute;left:36px;top:122px;width:920px;height:1362px;font-size:34px;line-height:1.24;display:flex;flex-direction:column;--r:.13em;--g:16px;gap:var(--g)}
.rossa .corpo{top:134px;height:1350px}
.lista .t,td.t{font:600 1.02em/1.15 "Bahnschrift";color:#fff;background:#5C7263;padding:.2em .5em .24em;border-radius:6px}
.lista .t code,td.t code{color:inherit;font-size:1em}
.rossa .lista .t,.rosso .t{background:#B3261E} .rossa td.t{background:#B3261E}
.v{display:flex;align-items:baseline;padding:var(--r) .3em 0}
.v i{flex:0 0 1.35em;font:700 .92em "Bahnschrift";color:#C2601A} .rossa .v i{color:#B3261E}
.v .a{flex:0 1 auto} .v .p{flex:1 1 1.2em;min-width:1.2em;border-bottom:3px dotted #9B9C90;margin:0 .32em;transform:translateY(-.18em)}
.v .s{flex:0 1 auto;max-width:47%;text-align:right;font:700 1em/1.2 "Bahnschrift"} .s.fermo{white-space:nowrap;flex-shrink:0;max-width:none} .dati .v,.tasti .v{padding-left:.5em}
code{font:700 .95em "Consolas";color:#1B2A20;letter-spacing:-.3px;white-space:nowrap} .rossa code{color:#5E130E}
kbd{display:inline-block;font:600 .78em/1.25 "Bahnschrift";background:#fff;border:2px solid #7F8681;border-bottom-width:5px;border-radius:7px;padding:0 .4em;white-space:nowrap;color:#24282A;margin-left:.12em}
.tasti .s{max-width:none;flex-shrink:0} .tasti .s kbd{font-size:.86em;margin-left:.25em}
.nota,.attenzione{display:flex;gap:.6em;align-items:baseline;font-size:.9em;line-height:1.25;border-left:10px solid #C98A00;background:#F6EBCB;padding:.36em .6em;border-radius:0 8px 8px 0}
.nota b,.attenzione b{font:700 .82em "Bahnschrift";letter-spacing:.5px;color:#7A5300} .attenzione{border-color:#B3261E;background:#F6DAD5} .attenzione b{color:#B3261E}
.nota kbd,.attenzione kbd{font-size:.8em}
table{border-collapse:separate;border-spacing:0;width:100%} td,th{padding:calc(var(--r) + .04em) .5em;text-align:left;vertical-align:baseline}
th{font:600 .86em/1.15 "Bahnschrift";color:#4B5A50;border-bottom:3px solid #5C7263;padding-top:.34em;vertical-align:bottom}
td{border-bottom:2px solid #D3D0C2} tr:nth-child(even) td{background:#F6F5EF} td.t{border:0} .num td:not(.t):not(:first-child),.num th:not(:first-child){text-align:center}
.num td:not(.t){font-family:"Bahnschrift";font-weight:600} td:first-child:not(.t){font-weight:700}
.rossa th{color:#8E1F18;border-color:#B3261E}
.d svg,.d img{display:block;width:100%} .foto img{border-radius:10px;border:3px solid #24282A}
.ling{position:absolute;right:0;width:14px;background:#C9CBBE;border-radius:8px 0 0 8px} .ling.on{width:46px;background:#34463A} .ling.r{background:#D9A49F} .ling.r.on{background:#B3261E}
.ling span{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%) rotate(90deg);font:600 23px "Bahnschrift";color:#fff;white-space:nowrap}
footer{position:absolute;left:36px;right:70px;bottom:12px;display:flex;justify-content:space-between;gap:30px;font-size:18px;line-height:1.2;color:#5F645F;border-top:2px solid #C4C2B3;padding-top:7px}
footer span:last-child{white-space:nowrap}
.hero{position:absolute;left:0;top:0;width:1024px;height:270px;overflow:hidden;background:#34463A} .hero img{width:1024px;height:270px;object-fit:cover;display:block}
.hero div{position:absolute;left:0;bottom:0;width:100%;padding:60px 40px 18px;background:linear-gradient(transparent,rgba(28,40,32,.88))} .hero h1{font-size:74px} .hero p{font:400 32px "Bahnschrift";color:#ECEAE0}
.indice .corpo{top:284px;height:1184px;width:952px;font-size:29px} .indice footer{right:36px;font-size:24px;align-items:center;bottom:8px} .indice footer kbd{font-size:22px}
.col{columns:2;column-gap:36px;height:100%;column-fill:auto} .gr{break-inside:avoid;margin-bottom:.3em} .gr h2{font:600 1.05em/1.2 "Bahnschrift";color:#fff;background:#5C7263;padding:.08em .4em .12em;border-radius:6px} .gr.r h2{background:#B3261E}
.gr a{display:flex;color:inherit;text-decoration:none;line-height:1.18;padding:.01em .2em;border-bottom:2px solid #D8D6C8;white-space:nowrap} .gr a b{flex:0 0 1.75em;font:700 1em/1.24 "Bahnschrift";color:#C2601A} .gr.r a b{color:#B3261E}
"""
JS = """
addEventListener('load',()=>{const E=[];for(const p of document.querySelectorAll('.page')){const c=p.querySelector('.corpo');const ok=()=>c.scrollHeight<=c.clientHeight&&c.scrollWidth<=c.clientWidth&&[...c.querySelectorAll('.v')].every(v=>v.scrollWidth<=v.clientWidth+1);
let f=%d;if(p.id=='indice'){f=33;while(f>18){c.style.fontSize=f+'px';if(ok()&&[...c.querySelectorAll('.gr a')].every(a=>a.scrollWidth<=a.clientWidth))break;f-=.5}E.push([p.id,f,0]);continue}
while(f>%d){c.style.fontSize=f+'px';if(ok())break;f-=.5}
let r=.13;while(r<.56){c.style.setProperty('--r',(r+.03)+'em');if(!ok()){c.style.setProperty('--r',r+'em');break}r+=.03}
let g=16;while(g<44){c.style.setProperty('--g',(g+2)+'px');if(!ok()){c.style.setProperty('--g',g+'px');break}g+=2}
const u=c.lastElementChild,vuoto=Math.round(c.getBoundingClientRect().bottom-u.getBoundingClientRect().bottom);
const h=p.querySelector('h1');let z=47;while(h.scrollWidth>820&&z>32){z--;h.style.fontSize=z+'px'}
E.push([p.id,ok()?f:0,vuoto])}document.getElementById('esito').textContent=JSON.stringify(E)});
""" % (CORPO_MAX, CORPO_MIN - 1)


# ------------------------------------------------------------ uscita
def edge(testo, tmp, pdf, prova=None):
    src = tmp / "pagina.html"; src.write_text(testo, encoding="utf-8")
    base = [str(EDGE[0]), "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", f"--user-data-dir={tmp / 'profilo'}", "--allow-file-access-from-files"]
    r = subprocess.run(base + ["--dump-dom", src.as_uri()], capture_output=True, timeout=180).stdout.decode("utf-8", "replace")
    esito = json.loads(html.unescape(re.search(r'<pre id="esito">(.*?)</pre>', r, re.S)[1]))
    pdf.unlink(missing_ok=True)
    subprocess.run(base + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri()], capture_output=True, timeout=180)
    assert pdf.exists(), "Edge non ha scritto il PDF"
    if prova: prova(esito); return esito
    stretta = [e for e in esito if e[1] < (18.5 if e[0] == "indice" else CORPO_MIN)]
    assert not stretta, ("pagine troppo piene", stretta)
    return esito


def immagini(pdf, cartella, nomi, ridotte=False):
    cartella.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf) as d:
        assert len(d) == len(nomi), (len(d), len(nomi))
        for pg, nome in zip(d, nomi):
            q = pg.get_pixmap(matrix=pymupdf.Matrix(2 * KW / pg.rect.width, 2 * KH / pg.rect.height), alpha=False)
            im = Image.frombytes("RGB", (q.width, q.height), q.samples).resize((KW, KH), Image.LANCZOS)
            im.save(cartella / f"{nome}.png", optimize=True)
            if ridotte: im.resize((round(500 * KW / KH), 500), Image.LANCZOS).save(cartella / f"{nome}_500.png")


def stampa(pdf, uscita, toc, titolo):
    """la stessa impaginazione su fogli A5, con 10 mm a sinistra per i fori; i collegamenti dell'indice si rifanno a mano"""
    mm = 72 / 25.4; larga = 134 * mm; dove = pymupdf.Rect(10 * mm, 4 * mm, 10 * mm + larga, 4 * mm + larga * H / W)
    uscita.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf) as d, pymupdf.open() as o:
        for n in range(len(d)): o.new_page(width=148 * mm, height=210 * mm).show_pdf_page(dove, d, n)
        k = dove.width / d[0].rect.width; n = 0
        for v in d[0].get_links():
            q = v["from"]; dest = v.get("page", -1)
            if dest < 0: dest = d.resolve_link(v.get("uri") or "#" + v.get("nameddest", ""))[0][0]
            o[0].insert_link({"kind": pymupdf.LINK_GOTO, "from": pymupdf.Rect(dove.x0 + q.x0 * k, dove.y0 + q.y0 * k, dove.x0 + q.x1 * k, dove.y0 + q.y1 * k), "page": dest, "to": pymupdf.Point(0, 0)}); n += 1
        assert n == len(d) - 1, ("collegamenti dell'indice", n)
        o.set_toc(toc); o.set_metadata({"title": f"OV-10D Bronco - {titolo}", "author": "OV-10D Bronco (open source)"})
        o.save(uscita, garbage=4, deflate=True)


def riquadri(li, pagine, K):
    """gli stessi passi nei segni di REGOLE.md"""
    i = LINGUE.index(li); q = [("<!-- Generato da tools/make_kneeboard.py: non si corregge a mano, si corregge la fonte .yaml -->", "<!-- Generated by tools/make_kneeboard.py: do not edit, edit the .yaml source -->")[i], ""]
    s = lambda x: re.sub(r"\{(\w+)\}", lambda m: f"`{K[m[1]]}`", numeri(x, i))
    for p in pagine:
        if p["scheda"] == "tasti": continue
        q += [f"<!-- {p['id']} -->", f"## {p[li]}", ""]
        for b in p["blocchi"]:
            tipo = next((k for k in ("lista", "dati", "tasti") if k in b), None)
            if tipo:
                q += ["```checklist", s(b[tipo][i])]
                for v in b["voci"]: q.append(f"{s(v[i])} .. " + (", ".join(K.get(x, x[1:]) for x in v[2:]) if tipo == "tasti" else s(v[2] if len(v) == 3 else v[2 + i])))
                q += ["```", ""]
            elif "tabella" in b:
                c = lambda x: s(x[i] if isinstance(x, list) else x)
                q += [f"**{s(b['tabella'][i])}**", "", "| " + " | ".join(map(c, b["colonne"])) + " |", "|" + "---|" * len(b["colonne"])] + ["| " + " | ".join(map(c, r)) + " |" for r in b["righe"]] + [""]
            for k, m in (("nota", ("NOTA", "NOTE")), ("attenzione", ("ATTENZIONE", "WARNING"))):
                if k in b: q += [f"> **{m[i]}**", f"> {s(b[k][i])}", ""]
        if p.get("fonte"): q += [f"<!-- {p['fonte']} -->", ""]
    (FONTE / f"riquadri_{li}.md").write_text("\n".join(q), encoding="utf-8", newline="\n")


PAGINA_LUA = """-- Kneeboard: sceglie l'immagine della pagina secondo la lingua di DCS. Generato da tools/make_kneeboard.py.
-- La lingua viene da i_18n.get_locale(), come nel Ka-50 di serie (Hint_localizer.lua); qualunque dubbio vale inglese.
-- Per averla sempre in una lingua: FORZA = "it" oppure FORZA = "en".
dofile(LockOn_Options.common_script_path .. "KNEEBOARD/indicator/definitions.lua")

local FORZA = nil

local function lingua()
	if FORZA then return FORZA end
	local trovata
	if pcall then
		pcall(function()
			local i18n = require("i_18n")
			trovata = i18n and i18n.get_locale and i18n.get_locale()
		end)
	end
	if type(trovata) == "string" and string.lower(string.sub(trovata, 1, 2)) == "it" then return "it" end
	return "en"
end

function pagina_ov10(numero)
	SetScale(FOV)
	add_picture(LockOn_Options.script_path .. "KNEEBOARD/" .. lingua() .. "/" .. numero .. ".png")
end
"""


# ------------------------------------------------------------ le 6 pagine
KJS = """
addEventListener('load',()=>{const E=[];for(const p of document.querySelectorAll('.page')){const c=p.querySelector('.corpo'),q=c.getBoundingClientRect(),m=[];
const alto=[...c.children].reduce((a,x)=>a+x.getBoundingClientRect().height,0)+12*(c.children.length-1);if(alto>q.height+1)m.push('alta '+Math.round(alto-q.height)+' px di troppo');
for(const x of c.querySelectorAll('.p,h2,table,.barra,.cas>div,svg text')){const b=x.getBoundingClientRect(),z=x.closest('.c2>div')||c,w=z.getBoundingClientRect();
if(b.right>w.right+1||b.left<w.left-1||(!(x instanceof SVGElement)&&x.scrollWidth>x.clientWidth+1))m.push('larga: '+x.textContent.trim().slice(0,40))}
const t=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);let n;while(n=t.nextNode())if(n.textContent.trim()&&parseFloat(getComputedStyle(n.parentElement).fontSize)<%d)m.push('piccolo: '+n.textContent.trim().slice(0,30));
const h=p.querySelector('h1');if(h.scrollWidth>860)m.push('titolo largo');
E.push([p.id,Math.round(q.height-alto),m])}document.getElementById('esito').textContent=JSON.stringify(E)});
""" % TESTO_MIN


def kneeboard(li, K, solo=None):
    """il documento html delle pagine in una lingua"""
    i, q = LINGUE.index(li), ""
    for f in sorted(PAGINE.glob("[1-6]_*.html")):
        n, s = f.name[0], f.read_text(encoding="utf-8")
        if solo and n not in solo: continue
        assert not re.search(r"\b(piu|puo|gia|cosi|perche|giu|finche|velocita)\b|tavolett", s), f.name
        for a, b in re.findall(r"\[\[(.*?)\|(.*?)\]\]", s, re.S):             # stessi numeri e stessi tasti nelle due lingue; gli ordinali no
            nn = lambda x: sorted(re.findall(r"\{\w+\}|\d+", re.sub(r"\d(?:°|st|nd)", "", x)))
            assert nn(a) == nn(b), (f.name, a, b)
        rossa = " rossa" if "<!-- rossa -->" in s else ""
        s = re.sub(r"<!--.*?-->\n?", "", s, flags=re.S)
        s = re.sub(r"\[\[(.*?)\|(.*?)\]\]", lambda m: m[i + 1], s, flags=re.S)
        s = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0" if i == 0 else ",", s) if "<svg" not in s else re.sub(r">([^<]+)<", lambda m: ">" + re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0" if i == 0 else ",", m[1]) + "<", s)
        s = re.sub(r"\{(\w+)\}", lambda m: html.escape(K[m[1]]), s)
        h1, corpo = s.split("</h1>", 1)
        q += f'<section class="page{rossa}" id="p{n}"><header>{h1}</h1><b>{n}</b></header><div class="corpo">{corpo}</div></section>'
    stile = (PAGINE / "stile.css").read_text(encoding="utf-8")
    return f'<!doctype html><html lang="{li}"><head><meta charset="utf-8"><style>{stile}</style></head><body>{q}<pre id="esito"></pre><script>{KJS}</script></body></html>'


def dcs_acceso():
    return "dcs.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq DCS.exe"], capture_output=True, text=True, errors="replace").stdout.lower()


def installa(da):
    """toglie le pagine di prima e mette le nuove; si toccano solo i file che questo programma ha scritto, oggi o nelle versioni di prima"""
    assert not dcs_acceso(), "DCS e' in esecuzione: sotto mod/ non si scrive"
    for li in LINGUE:
        (KB / li).mkdir(parents=True, exist_ok=True)
        for f in (KB / li).glob("[0-9][0-9].png"): f.unlink()
        for f in sorted((da / li).glob("0[1-6].png")): shutil.copyfile(f, KB / li / f.name)
    d = KB / "pages"
    d.mkdir(parents=True, exist_ok=True)
    for f in d.iterdir():
        if re.fullmatch(r"\d+\.lua|0\d_\w+\.png", f.name): f.unlink()
        else: print("lasciato in pages:", f.name)
    (KB / "pagina.lua").write_text(PAGINA_LUA, encoding="utf-8", newline="\n")
    for k in range(1, 7):                           # nomi 1.lua .. 6.lua come nel Mi-24P; DCS apre per prima 1.lua
        (d / f"{k}.lua").write_text(f'dofile(LockOn_Options.script_path .. "KNEEBOARD/pagina.lua")\npagina_ov10("{k:02d}")\n', encoding="utf-8", newline="\n")


def fai_kneeboard(tmp, bozza, solo):
    def prova(esito):
        for e in esito: print("  ", *e[:2], *e[2], sep="  ")
        if not bozza: assert not any(e[2] for e in esito), "pagine da correggere"
    K, uscita = tasti(), bozza or tmp / "pagine"
    for li in LINGUE:
        print(li); esito = edge(kneeboard(li, K, solo), tmp, tmp / "kb.pdf", prova)
        immagini(tmp / "kb.pdf", uscita / li, [f"0{e[0][1:]}" for e in esito], ridotte=bool(bozza))
    if not bozza: installa(uscita); print("installate in", KB)


def fai_a5(tmp, cartella):
    sezioni, pagine = leggi(); K = tasti(); controlla(pagine, K)
    assert cartella or not dcs_acceso(), "DCS e' in esecuzione: sotto mod/ non si scrive"
    for li in LINGUE:
        doc = Impagina(li, sezioni, pagine, K)
        edge(doc.documento(), tmp, tmp / "a5.pdf")
        toc = [[1, doc.t(PAROLE["indice"]), 1]]
        for s in sezioni:
            pp = [p for p in pagine if p["sez"] is s]; toc += [[1, s[li], pp[0]["n"]]] + [[2, p[li].replace("`", ""), p["n"]] for p in pp]
        stampa(tmp / "a5.pdf", (cartella or DOC) / f"OV-10D_Checklist_A5_{li.upper()}.pdf", toc, doc.t(PAROLE["sotto"]))
        riquadri(li, pagine, K); print(li, len(pagine) + 1, "pagine A5")


def main():
    assert EDGE, "serve Microsoft Edge"
    che = sys.argv[1] if len(sys.argv) > 1 else ""
    assert che in ("", "--bozza", "--a5") and (che != "--bozza" or len(sys.argv) > 2), __doc__
    cartella = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    if cartella: cartella.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="kneeboard_"))
    try:
        if che == "--a5": fai_a5(tmp, cartella)
        else: fai_kneeboard(tmp, cartella, sys.argv[3:] or None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
