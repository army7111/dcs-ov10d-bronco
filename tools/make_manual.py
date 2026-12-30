"""Manuale dell'OV-10D: da docs/manuale/{it,en}/*.md ai due PDF in mod/OV-10D/Doc.

    python -X utf8 tools/make_manual.py                     tutti e due, con i capitoli 12 rigenerati dai comandi veri
    python -X utf8 tools/make_manual.py --lingua it         una lingua sola
    python -X utf8 tools/make_manual.py --capitoli 04,05    solo alcuni capitoli, per guardare una bozza (esce in .bozza.pdf)
    python -X utf8 tools/make_manual.py --prova file.md --uscita x.pdf     una pagina di prova
    python -X utf8 tools/make_manual.py --solo-tasti        riscrive solo 12_tasti.md e 12_controls.md

Strada: Markdown -> HTML (markdown_it) -> PDF (Microsoft Edge senza finestra, profilo temporaneo) -> testatine, linguette, numeri e segnalibri (pymupdf).
I numeri di pagina di indice e rimandi si leggono dal PDF appena fatto: si stampa finche' non cambiano piu' (di solito due volte).
Segni ammessi nel Markdown: docs/manuale/REGOLE.md e l'intestazione di docs/manuale/stile.css.
"""
import argparse, datetime, html, os, pathlib, re, shutil, subprocess, sys, tempfile, unicodedata, urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT                                   # da dove si leggono comandi, versione e rendering (--fonte)
DOC = ROOT / "docs/manuale"
OUT = ROOT / "mod/OV-10D/Doc"
EDGE = [pathlib.Path(os.environ.get(v, "C:/")) / "Microsoft/Edge/Application/msedge.exe" for v in ("ProgramFiles(x86)", "ProgramFiles")]
MM = 72 / 25.4
VERDE, SABBIA, ARANCIO, ROSSO, TESTO = "#34463A", "#ECEAE0", "#D9772B", "#B3261E", "#24282A"

CAPITOLI = [  # numero, file italiano, file inglese, immagine d'apertura di riserva (blender/renders)
    ("01", "01_introduzione", "01_introduction", "esterno/virata.jpg"),
    ("02", "02_installazione", "02_installation", "esterno/a_terra.jpg"),
    ("03", "03_abitacolo", "03_cockpit", "abitacolo/in_volo.jpg"),
    ("04", "04_sistemi", "04_systems", "esterno/porte_aperte.jpg"),
    ("05", "05_procedure", "05_procedures", "esterno/a_terra.jpg"),
    ("06", "06_volo", "06_flight", "esterno/da_dietro.jpg"),
    ("07", "07_radio_navigazione", "07_radio_navigation", "abitacolo/radio_e_strumenti.jpg"),
    ("08", "08_armamento", "08_weapons", "esterno/virata.jpg"),
    ("09", "09_sensore", "09_sensor", "abitacolo/mirino_e_flir.jpg"),
    ("10", "10_emergenze", "10_emergencies", "esterno/motore_danneggiato.png"),
    ("11", "11_carico", "11_cargo", "esterno/portellone_carico.jpg"),
    ("12", "12_tasti", "12_controls", "abitacolo/manette_console_sinistra.jpg"),
    ("13", "13_appendici", "13_appendices", "esterno/controluce.jpg"),
]
PDF = {"it": "OV-10D_Manuale_IT.pdf", "en": "OV-10D_Flight_Manual_EN.pdf"}
TESTI = {
    "it": dict(sotto="Manuale di volo della mod<br>per DCS World", titolo="OV-10D Bronco - Manuale di volo", corto="Manuale di volo",
               avv="Solo per simulazione. Questo manuale descrive una mod gratuita per un gioco: non usarlo mai per volare o per mantenere un aereo vero. "
                   "Progetto indipendente, non affiliato a Eagle Dynamics.",
               ver="Versione", indice="Indice", trova="Trova subito", analitico="Indice analitico", breve="In breve", qui="In questo capitolo", fig="Fig.", pag="pag.", cap="Capitolo",
               pie="Solo per simulazione",
               trova_intro="Parti da quello che ti serve. Nel PDF ogni riga è un collegamento, e le linguette sul bordo destro portano ai capitoli.",
               analitico_intro="In <b>grassetto</b> la pagina che tratta l’argomento. Le voci in <code>MAIUSCOLO</code> sono scritte dei pannelli.",
               mesi="gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()),
    "en": dict(sotto="Flight manual for the<br>DCS World mod", titolo="OV-10D Bronco - Flight manual", corto="Flight manual",
               avv="For simulation use only. This manual describes a free mod for a computer game: never use it to fly or maintain a real aircraft. "
                   "An independent project, not affiliated with Eagle Dynamics.",
               ver="Version", indice="Contents", trova="Quick finder", analitico="Index", breve="At a glance", qui="In this chapter", fig="Fig.", pag="p.", cap="Chapter",
               pie="For simulation use only",
               trova_intro="Start from what you need. In the PDF every line is a link, and the tabs on the right-hand edge take you to the chapters.",
               analitico_intro="<b>Bold</b> marks the page that covers the subject. Entries in <code>CAPITALS</code> are panel markings.",
               mesi="January February March April May June July August September October November December".split()),
}
ETICHETTE = {"IN BREVE": "breve", "AT A GLANCE": "breve", "ATTENZIONE": "pericolo", "WARNING": "pericolo", "NOTA": "nota", "NOTE": "nota", "SUGGERIMENTO": "consiglio", "TIP": "consiglio"}

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
ICONE = {
    "pericolo": ('<path d="M12 3 22.5 21h-21z"/><path d="M12 10v5M12 18v.2"/>', ROSSO),
    "nota": ('<circle cx="12" cy="12" r="9.5"/><path d="M12 11v6M12 7.2v.2"/>', "#B07A00"),
    "consiglio": ('<path d="M9 18h6M10 21.5h4M12 2.5a6.5 6.5 0 0 0-3.8 11.8c.6.5.9 1.200.9 2h5.800c0-.8.3-1.500.9-2A6.500 6.500 0 0 0 12 2.500z"/>', "#5C7263"),
    "chiave": ('<circle cx="7.500" cy="12" r="4"/><path d="M11.500 12h10v3.500M17.500 12v2.500"/>', VERDE),
    "motore": ('<circle cx="12" cy="12" r="2.200"/><path d="M12 9.800C10.500 6 11 3 12.500 2c1.500 1.500 1.500 5-.5 7.800zM13.900 13.100c4 .6 6.400 2.500 6.500 4.300-2 .6-5-1-6.500-4.300zM10.100 13.100c-2.500 3.200-5.400 4.300-7.100 3.500.5-2 3.400-3.900 7.100-3.500z"/>', VERDE),
    "volo": ('<path d="M2 13.500 22 5l-6 15-4-6.500z"/><path d="M12 13.500 22 5"/>', VERDE),
    "radio": ('<path d="M12 21V10M8.500 21h7"/><circle cx="12" cy="8" r="1.800"/><path d="M7.500 12.500a6.400 6.400 0 0 1 0-9M16.500 12.500a6.400 6.400 0 0 0 0-9M4.500 15a10.500 10.500 0 0 1 0-14M19.500 15a10.500 10.500 0 0 0 0-14"/>', VERDE),
    "mira": ('<circle cx="12" cy="12" r="7.500"/><path d="M12 1.500v6M12 16.500v6M1.500 12h6M16.500 12h6"/>', VERDE),
    "occhio": ('<path d="M1.500 12S5.500 5 12 5s10.500 7 10.500 7-4 7-10.500 7S1.500 12 1.500 12z"/><circle cx="12" cy="12" r="3"/>', VERDE),
    "fuoco": ('<path d="M12 2c1 4 6 6 6 12a6 6 0 0 1-12 0c0-2.500 1.500-4 2.500-5.500.5 1.500 1.200 2.200 2 2.500C10.500 8 10.500 5 12 2z"/>', ROSSO),
    "cassa": ('<path d="M3 7.500 12 3l9 4.500v9L12 21l-9-4.500zM3 7.500l9 4.500 9-4.500M12 12v9"/>', VERDE),
}


def icona(n, colore=None):
    d, c = ICONE[n]
    return SVG.format(c=colore or c, d=d)


# "Trova subito": (icona, titolo it, titolo en, [(voce it, voce en, capitolo, parole dei titoli da cercare)]). Se il titolo non c'e' il rimando va all'apertura del capitolo
TROVA = []          # riempito in fondo al file
VOCI = []           # indice analitico: (voce it, espressione it, voce en, espressione en), idem

avvisi = []
def avviso(*a):
    s = " ".join(str(x) for x in a)
    if s not in avvisi: avvisi.append(s); print("AVVISO:", s)


def senza_accenti(s): return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
def slug(s):
    """ancora come la fa GitHub, senza accenti: "T.O./LAND e giri" -> "toland-e-giri" """
    s = senza_accenti(s).lower().replace("’", "").replace("'", "")
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", s).strip())
E_ = lambda s: html.escape(s, quote=False)

# ------------------------------------------------------------------------------------------------ comandi della mod, dalla lua.dll di DCS

LUA = r'''
local function load(file, folder, dev)
	local f = assert(loadfile(file))
	local env = {folder = folder, filename = file, deviceName = dev, _ = function(s) return s end}
	env.external_profile = function(fn, fl) if not fn:match("^%a:") then fn = R..fn end return load(fn, fl or folder, dev) end
	env.join = function(to, from) for _, v in ipairs(from) do table.insert(to, v) end return to end
	env.ignore_features = function() end
	env.defaultFFB = function() return {ignore = true} end
	env.defaultDeviceAssignmentFor = function(n) 
		if n == "plane_eject" then return {{key = "E", reformers = {"LCtrl"}}} end
		local k = ({pitch_up = "Up", pitch_down = "Down", roll_left = "Left", roll_right = "Right", rudder_left = "Z", rudder_right = "X"})[n]     -- DefaultAssignments.lua di DCS
		return dev == "Keyboard" and k and {{key = k}} or nil end
	setmetatable(env, {__index = function(_, n) if _G[n] ~= nil then return _G[n] end if n:match("^[iI]Command") then return n end end})
	setfenv(f, env)
	return f()
end
local function show(tag, list)
	for i, c in ipairs(list) do
		local cb = {}
		for _, k in ipairs(c.combos or {}) do
			local r = {} for _, m in ipairs(k.reformers or {}) do r[#r+1] = m end r[#r+1] = k.key or "?"
			cb[#cb+1] = table.concat(r, " + ") end
		print(table.concat({tag, tostring(c.name), tostring(type(c.category) == "table" and c.category[1] or c.category), table.concat(cb, "\1"), tostring(c.up ~= nil), tostring(c.pressed ~= nil)}, "\t"))
	end
end
local dir = M.."Input/OV-10D/"
local function try(tag, ...) local ok, r = pcall(load, ...) if ok then show(tag, r.keyCommands or {}) return r end end
show("K", load(dir.."comandi.lua", dir.."keyboard/", "Keyboard").keyCommands)
try("C", R.."Config/Input/Aircrafts/common_keyboard_binding.lua", dir.."keyboard/", "Keyboard")
local j = load(dir.."joystick/default.lua", dir.."joystick/", "Joystick")
for i, c in ipairs(j.axisCommands or {}) do print(table.concat({"A", tostring(c.name), "", "", "", ""}, "\t")) end
'''


def comandi():
    """(comandi nostri, comandi comuni di DCS, assi nostri): dizionari con nome, categoria, tasti. None se manca la lua.dll di DCS"""
    import dcs_lua
    dcs_lua.MOD = SRC / "mod/OV-10D"
    try: righe = [r.split("\t") for r in dcs_lua.run(LUA).splitlines()]
    except OSError: return None
    k, c, a = [], [], []
    for t, nome, cat, tasti, _su, _tenuto in righe:
        v = dict(nome=nome, cat=cat, tasti=[x for x in tasti.split("\1") if x])
        (k if t == "K" else c if t == "C" else a).append(v)
    nostri = [v["nome"] for v in a].index("Roll") if "Roll" in [v["nome"] for v in a] else 0
    return k, c, a[nostri:]


def normale(combo):
    """forma unica di una combinazione: "rshift+k" e "RShift + K" sono la stessa"""
    p = [x.strip() for x in re.split(r"\s*\+\s*(?=\S)", combo.strip())]
    return "+".join(sorted(x.lower() for x in p[:-1]) + [p[-1].lower()])


MODIFICATORI = {"lshift", "rshift", "lctrl", "rctrl", "lalt", "ralt", "lwin", "rwin"}
class Tasti:
    noti, comuni = set(), set()
    @classmethod
    def carica(cls):
        r = comandi()
        if r is None: avviso("lua.dll di DCS non trovata: capitoli 12 non rigenerati, tasti non riconosciuti"); return None
        cls.noti = {normale(t) for v in r[0] for t in v["tasti"]}; cls.comuni = {normale(t) for v in r[1] for t in v["tasti"]} | {"\\", "esc", "pause"}      # questi tre sono nell'elenco generale del gioco
        return r
    @classmethod
    def html(cls, s, prima=""):
        """<kbd> se la scritta fra apici inversi e' un tasto, altrimenti None. L, R e le cifre da sole sono quasi sempre "sinistro", "destro" o il numero di una stazione:
        diventano tasti solo se il testo prima lo dice, o nel capitolo 12"""
        if s in ("L", "R", "1", "2", "3", "4", "5") and prima != "12" and not re.search(r"(prem\w+|tast[oi]|press|keys?|con|with)\W*$", prima, re.I): return None
        p = [x.strip() for x in re.split(r"\s*\+\s*(?=\S)", s.strip())]
        mod = len(p) > 1 and all(x.lower() in MODIFICATORI for x in p[:-1])
        if len(p) > 1 and not mod and s != "Num+": return None
        if s in ("Num+", "Num-"): p = [s]
        if not mod and not (normale(s) in cls.noti | cls.comuni and (s in ("Num+", "Num-") or s != s.upper() or len(s) == 1)) and s not in ("LShift", "RShift", "LCtrl", "RCtrl", "LAlt", "RAlt", "Shift", "Ctrl", "Alt"): return None
        return '<span class="combo">' + "<i>+</i>".join(f'<kbd{"" if x.isalnum() or len(x) > 1 else " class=segno"}>{E_(x)}</kbd>' for x in p) + "</span>"


# ------------------------------------------------------------------------------------------------ Markdown -> HTML

class Capitolo:
    def __init__(self, num, stem, lang, testo, riserva):
        self.num, self.stem, self.lang, self.riserva = num, stem, lang, riserva
        self.titolo, self.h2, self.h3, self.titoli = stem, [], [], []            # h2: (id, n, html); titoli: (id, livello, testo)
        self.blocchi_idx = []                                                    # (id, testo, e' un titolo)
        self.testo = testo


class Libro:
    def __init__(self, lang, lavoro):
        from markdown_it import MarkdownIt
        self.md = MarkdownIt("commonmark").enable(["table", "strikethrough"])
        self.lang, self.t, self.lavoro = lang, TESTI[lang], lavoro
        self.ancore, self.capitoli, self.n_id = {}, [], 0
        self.stretti = {}                                                       # capitoli da comporre un filo piu' fitti: l'ultima pagina aveva solo due righe
        self.pagine, self.foto_fatte, self.regole = {}, {}, {}                  # regole: ritocchi alle figure decisi guardando la stampa precedente (aggiusta)

    # -- immagini: copia ridotta in JPEG nella cartella di lavoro; gli SVG passano com'e' scritto
    def foto(self, p, largo=1600, qualita=82):
        p = pathlib.Path(p)
        if (p, largo) in self.foto_fatte: return self.foto_fatte[p, largo]
        if not p.is_file(): avviso("figura mancante:", p.name); return None, 1.6
        if p.suffix.lower() == ".svg":
            s = p.read_text(encoding="utf-8"); m = re.search(r'viewBox="([-\d.\s,]+)"', s)
            v = [float(x) for x in re.split(r"[\s,]+", m[1].strip())] if m else [0, 0, 1600, 1000]
            q = self.lavoro / f"v{len(self.foto_fatte)}_{p.name}"; shutil.copyfile(p, q); r = q.name, v[2] / v[3]
        else:
            from PIL import Image
            im = Image.open(p).convert("RGB"); k = im.width / im.height
            if im.width > largo: im = im.resize((largo, round(largo / k)), Image.LANCZOS)
            q = self.lavoro / f"f{len(self.foto_fatte)}_{p.stem}.jpg"; im.save(q, quality=qualita, optimize=True); r = q.name, k
        self.foto_fatte[p, largo] = r
        return r

    def pag(self, i): return self.pagine.get(i, 100)

    # -- primo giro sui testi: titoli e ancore di tutti i capitoli, cosi' i rimandi in avanti si risolvono
    def leggi(self, cap):
        cap.tok = self.md.parse(cap.testo)
        viste, n2 = {}, 0
        self.ancore[cap.stem] = anc = {"": f"c{cap.num}"}
        for i, t in enumerate(cap.tok):
            if t.type != "heading_open": continue
            testo = "".join(c.content for c in cap.tok[i + 1].children if c.type in ("text", "code_inline"))
            liv = int(t.tag[1])
            if liv == 1: cap.titolo = testo; anc[slug(testo)] = f"c{cap.num}"; continue
            s = slug(testo); viste[s] = viste.get(s, -1) + 1
            if viste[s]: s += f"-{viste[s]}"
            t.attrSet("id", f"c{cap.num}-{s}"); anc[s] = f"c{cap.num}-{s}"
            n = ""
            if liv == 2: n2 += 1; n = f"{int(cap.num)}.{n2}"; cap.h2.append((anc[s], n, testo))
            cap.titoli.append((anc[s], liv, f"{n} {testo}".strip(), testo)); t.meta["n"] = n
        self.capitoli.append(cap)

    def rimando(self, cap, href):
        if re.match(r"[a-z]+:", href): return None
        f, _, a = href.partition("#")
        stem = pathlib.PurePosixPath(f).stem if f else cap.stem
        if stem not in self.ancore:
            if stem not in {x for c in CAPITOLI for x in c[1:3]}: avviso(f"{self.lang}/{cap.stem}: rimando a un capitolo che non esiste: {href}")
            return ""
        s = slug(urllib.parse.unquote(a))
        if s not in self.ancore[stem]: s = next((x for x in self.ancore[stem] if x.replace("-", "") == s.replace("-", "")), s)      # "an-ale-39" per "AN/ALE-39"
        if s not in self.ancore[stem]: avviso(f"{self.lang}/{cap.stem}: rimando senza titolo corrispondente: {href}"); s = ""
        return self.ancore[stem][s]

    # -- figli di un paragrafo: tasti, scritte dei pannelli, rimandi col numero di pagina
    def inline(self, cap, figli):
        from markdown_it.token import Token
        def grezzo(s): t = Token("html_inline", "", 0); t.content = s; return t
        out, coda = [], []
        gia = cap.num == "12"                                                # dopo il primo tasto, "premi `1` o `2`", anche gli altri lo sono
        for i, c in enumerate(figli):
            if c.type == "code_inline":
                k = Tasti.html(c.content, "12" if gia else figli[i - 1].content if i else ""); gia = gia or bool(k and len(c.content) == 1)
                out.append(grezzo(k or f'<code{" class=lunga" if len(c.content) > 26 else ""}>{E_(c.content)}</code>'))
            elif c.type == "link_open":
                r = self.rimando(cap, c.attrGet("href"))
                if r is None: out.append(c); coda.append("</a>")
                elif r == "": coda.append("")
                else: out.append(grezzo(f'<a href="#{r}">')); coda.append(f'&nbsp;<span class="pg">({self.t["pag"]}&nbsp;{self.pag(r)})</span></a>')
            elif c.type == "link_close": out.append(grezzo(coda.pop()))
            else: out.append(c)
        return out

    @staticmethod
    def piano(figli): return re.sub(r"\{\.[\w-]+\}", "", "".join(" " if c.type == "softbreak" else c.content for c in figli or [])).strip()

    def lista(self, cap, testo, ancora=""):
        """blocco ```checklist"""
        r = [x.strip() for x in testo.strip("\n").splitlines()]
        r = [x for x in r if x]
        out, n = [f'<div class="lista {"corta" if len(r) < 24 else ""}"><div class="t"><div>{ancora}{self.riga(cap, r[0])}</div><span>OV-10D</span></div>'], 0
        for x in r[1:]:
            if x.startswith("##"): out.append(f'<div class="h">{self.riga(cap, x.lstrip("# "))}</div>'); n = 0
            elif x.startswith("#"): out.append(f'<div class="c">{self.riga(cap, x.lstrip("# "))}</div>')
            else:
                a, s, b = x.rpartition(" .. ")
                if not s: a, b = x, ""
                n += 1
                out.append(f'<div class="v"><span class="n">{n}</span><span class="a">{self.riga(cap, a.strip(" ."))}</span>'
                           + (f'<span class="p"></span><span class="s">{self.riga(cap, b.strip())}</span>' if b else "") + "</div>")
        return "".join(out) + "</div>"

    def riga(self, cap, s):
        t = self.md.parseInline(s)[0]
        return self.md.renderer.renderInline(self.inline(cap, t.children), self.md.options, {})

    # -- un blocco di primo livello: (tipo, html, dati)
    def blocco(self, cap, tk):
        t = tk[0]
        idx = []
        def segna(testo, titolo=False):
            """punto d'ancoraggio per l'indice analitico"""
            i = f"x{cap.num}-{len(cap.blocchi_idx)}"; cap.blocchi_idx.append((i, testo, titolo))
            return f'<a id="{i}"></a>'
        if t.type == "fence" and t.info.strip() == "checklist":
            a = segna(t.content); return "lista", self.lista(cap, t.content, a), None
        if t.type == "paragraph_open":
            figli = tk[1].children
            imm = [c for c in figli if c.type == "image"]
            resto = [c for c in figli if c.type not in ("image", "softbreak") and not re.fullmatch(r"\s*(\{\.[\w-]+\}\s*)+", c.content or "")]
            if imm and not resto:
                fig, i = [], 0
                for c in figli:
                    if c.type == "image": fig.append([c, ""])
                    elif c.type == "text" and fig: fig[-1][1] += c.content
                return "figure", [(c.attrGet("src"), c.children, next(iter(re.findall(r"\{\.([\w-]+)\}", s)), ""), f"f{cap.num}-{tk[0].map[0]}-{n}") for n, (c, s) in enumerate(fig)], None
        testo_blocco = 0
        for j, x in enumerate(tk):
            if x.type != "inline" or not x.children: continue
            piano = self.piano(x.children); testo_blocco += len(piano)
            tit = tk[j - 1].type == "heading_open"
            a = segna(piano, tit)
            x.children = self.inline(cap, x.children)
            tok = type(x.children[0])("html_inline", "", 0); tok.content = a; x.children.insert(0, tok)
        if t.type == "heading_open":
            if t.meta.get("n"): tok = type(tk[1].children[0])("html_inline", "", 0); tok.content = f'<span class="n">{t.meta["n"]}</span>'; tk[1].children.insert(0, tok)
            if t.tag == "h1": return "h1", self.md.renderer.renderInline(tk[1].children, self.md.options, {}), None
            return t.tag, self.resa(tk), tk[1].content
        if t.type == "blockquote_open":
            p = next((x for x in tk if x.type == "inline"), None)
            f = [c for c in p.children if not (c.type == "html_inline" and c.content.startswith("<a id"))] if p else []
            et = f[1].content.strip(" .:").upper() if len(f) > 1 and f[0].type in ("strong_open", "text") and f[1].type == "text" else ""
            if len(f) > 2 and f[0].type == "text" and not f[0].content and f[1].type == "strong_open": f = f[1:]; et = f[1].content.strip(" .:").upper()
            if et in ETICHETTE:
                ancora = "".join(c.content for c in p.children if c.type == "html_inline" and c.content.startswith("<a id"))
                k = next(i for i, c in enumerate(p.children) if c.type == "strong_close")
                p.children = p.children[k + 1:]
                if p.children and p.children[0].type == "text": p.children[0].content = re.sub(r"^\s*[.:\-–—]*\s*", "", p.children[0].content)
                while p.children and p.children[0].type == "softbreak": p.children.pop(0)
                corpo = self.resa(tk[1:-1]).replace("<p></p>", "")
                tipo = ETICHETTE[et]
                if tipo == "breve": return "breve", f'<div class="breve"><div class="t">{ancora}{self.t["breve"]}</div>{corpo}</div>', None
                return "avviso", f'<div class="avviso {tipo}">{ancora}{icona(tipo)}<div class="t">{et}</div>{corpo}</div>', testo_blocco
            return "avviso", f'<div class="citazione">{self.resa(tk[1:-1])}</div>', testo_blocco
        h = self.resa(tk)
        if t.type == "table_open":
            righe = sum(x.type == "tr_open" for x in tk); col = sum(x.type == "th_open" for x in tk)
            h = h.replace("<table>", f'<table class="{"corta " if righe < 14 else ""}{"tasti " if tk[2].type == "tr_open" and self.piano(tk[4].children) in ("Tasto", "Key") else "comandi " if re.search("nel gioco|in the game", self.piano(tk[4].children)) else ""}{"densa" if col > 6 else ""}">', 1)
            return "table", h, None
        return {"paragraph_open": "p", "bullet_list_open": "ul", "ordered_list_open": "ol"}.get(t.type, "altro"), h, testo_blocco

    def resa(self, tk): return self.md.renderer.render(tk, self.md.options, {})

    def figura(self, cap, f, classe=""):
        src, did, seg, fid = f
        cap.figure.append(fid); alto = self.regole.get(fid, {}).get("alta")
        nome, k = self.foto((DOC / self.lang / src).resolve() if not pathlib.Path(src).is_absolute() else src)
        if not nome: return f'<figure class="{classe}"><div class="avviso pericolo"><div class="t">Figura mancante: {E_(src)}</div></div></figure>'
        cap.nfig += 1
        d = self.md.renderer.renderInline(self.inline(cap, did), self.md.options, {})
        foto = "" if nome.endswith(".svg") else "foto "
        alt = re.sub("<[^>]+>", "", d)
        return (f'<figure id="{fid}" class="{foto}{classe}"><img{f' style="width:{alto * k:.0f}mm;max-width:100%;margin:0 auto"' if alto else ""} src="{nome}" alt="{html.escape(alt)}"><figcaption><b>{self.t["fig"]} {int(cap.num)}-{cap.nfig}</b>{d}</figcaption></figure>')

    def capitolo(self, cap):
        cap.blocchi_idx, cap.nfig, cap.figure = [], 0, []
        tok = self.md.parse(cap.testo)                                   # copia fresca: il giro precedente ha cambiato i figli
        for a, b in zip(tok, cap.tok): a.meta = dict(b.meta); a.attrs = dict(b.attrs)
        gruppi, cur = [], []
        for t in tok:
            cur.append(t)
            if t.level == 0 and t.nesting <= 0: gruppi.append(cur); cur = []
        bl = [list(self.blocco(cap, g)) for g in gruppi if g[0].type != "html_block"]
        # apertura: tutto cio' che sta prima del primo "##"
        k = next((i for i, b in enumerate(bl) if b[0] == "h2"), len(bl))
        testa, bl = bl[:k], bl[k:]
        foto, guida, breve, dopo = None, "", "", []
        for b in testa:
            if b[0] == "h1": continue
            if b[0] == "figure" and foto is None and (len(b[1]) == 1): foto = (DOC / self.lang / b[1][0][0]).resolve() if not pathlib.Path(b[1][0][0]).is_absolute() else b[1][0][0]
            elif b[0] == "breve": breve = b[1]
            elif b[0] == "p" and guida.count("<p>") < 2 and not dopo: guida += b[1]
            else: dopo.append(b)
        if foto is None:
            foto = next(iter(sorted((DOC / "img").glob(f"{cap.num}_apertura.*"))), SRC / "blender/renders" / cap.riserva)
        nome, _ = self.foto(foto, 2000, 84)
        fitta = "fitta" if len(cap.h2) > 14 else ""
        mini = "".join(f'<a href="#{i}"><span>{E_(s)}</span><span class="q">{self.pag(i)}</span></a>' for i, _n, s in cap.h2)
        out = [f'<section class="apertura" id="c{cap.num}"><div class="foto" style="background-image:url({nome})"></div>'
               f'<div class="fascia {'due' if int(cap.num) > 9 else ''}"><div class="num">{int(cap.num)}</div><h1>{E_(cap.titolo)}</h1></div>'
               f'<div class="sotto"><div>{f"<div class=guida>{guida}</div>" if guida else ""}{breve}</div><div class="mini"><div class="t">{self.t["qui"]}</div>{mini}</div></div></section>']
        return "".join(out) + f'<section class="corpo{("", " stretto", " stretto due")[self.stretti.get(cap.num, 0)]}" id="k{cap.num}">' + self.impagina(cap, dopo + bl) + "</section>"

    def impagina(self, cap, bl):
        """figure affiancate, figure col testo accanto, sezione delle fonti in piccolo"""
        # figure di seguito -> un gruppo solo
        g = []
        for b in bl:
            if b[0] == "figure" and g and g[-1][0] == "figure" and all(f[2] != "larga" for f in g[-1][1] + b[1]): g[-1][1] = g[-1][1] + b[1]
            else: g.append(b)
        testo = lambda b: b[2] if b[0] in ("p", "ul", "ol", "avviso") and b[2] else 0
        i = 0
        while i < len(g):                                                # figure rimandate dopo k blocchi di testo per non lasciare mezza pagina bianca
            k = self.regole.get(g[i][1][0][3], {}).get("dopo", 0) if g[i][0] == "figure" and not isinstance(g[i], tuple) else 0
            if k: b = g.pop(i); g.insert(i + k, tuple(b)); continue
            i += 1
        g = [list(b) for b in g]
        presi, i = set(), 0
        while i < len(g):
            b = g[i]
            if b[0] == "figure" and len(b[1]) == 1 and b[1][0][2] in ("", "piccola"):
                src, did, seg, fid = b[1][0]
                _, k = self.foto((DOC / self.lang / src).resolve() if not pathlib.Path(src).is_absolute() else src)
                w = 57 if seg else 83                                    # mm; accanto restano 168 - w - 6
                righe = (w / k + 5 + 4 * (1 + len(self.piano(did)) // (w * .72))) / 5.2
                serve = righe * (168 - w - 6) * .62                      # caratteri che riempiono l'altezza della figura
                def scorre(da, passo):
                    n, j = 0, da
                    while 0 <= j < len(g) and g[j][0] in ("p", "ul", "ol", "avviso") and j not in presi: n += testo(g[j]) + 45; j += passo
                    return n, j
                giu, fine = scorre(i + 1, 1); su, inizio = scorre(i - 1, -1)
                if self.regole.get(fid, {}).get("centro"): b.append("centro")
                elif giu >= .62 * serve: b.append("lato"); presi.update(range(i, fine))
                elif su >= .62 * serve and k > .5:                       # il testo sta prima: la figura sale al suo inizio
                    # non piu' in su del necessario
                    n, j = 0, i - 1
                    while j > inizio and n < serve: n += testo(g[j]) + 45; j -= 1
                    g.insert(j + 1, g.pop(i)); b.append("lato"); presi.update(range(j + 1, i + 1))
                else: b.append("centro")
            i += 1
        cap.ordine = []
        for b in g:
            if b[0] == "figure": cap.ordine.append(("figure", b[1][0][3], b))
            else: m = re.search(r'id="([^"]+)"', b[1]); cap.ordine.append((b[0], m[1] if m else None, b))
        out, fonti = [], False
        for b in g:
            if b[0] == "h2":
                if fonti: out.append("</div>")
                fonti = False
            if b[0] == "h2" and re.match(r"(fonti|sources)\b", b[2].lower()): b[1] = b[1].replace("<h2", '<h2 class="piccolo"', 1)
            if b[0] != "figure": out.append(b[1])
            elif len(b) > 3: f = b[1][0]; out.append(self.figura(cap, f, f"{f[2]} {b[3]}".strip()))
            elif len(b[1]) == 1: out.append(self.figura(cap, b[1][0], b[1][0][2]))
            else:
                per = 3 if any(f[2] == "piccola" for f in b[1]) else 2
                for j in range(0, len(b[1]), per):
                    fila = b[1][j:j + per]
                    if len(fila) == 1: out.append(self.figura(cap, fila[0], "centro"))
                    else: out.append('<div class="fila">' + "".join(self.figura(cap, f) for f in fila) + "</div>")
            if b[0] == "h2" and re.match(r"(fonti|sources)\b", b[2].lower()): out.append('<div class="fonti">'); fonti = True
        return "".join(out) + ("</div>" if fonti else "")

    # -- pagine di servizio
    def copertina(self):
        nome, _ = self.foto(SRC / "blender/renders/esterno/controluce.jpg", 2200, 86)
        oggi = datetime.date.today()
        m = re.search(r'^\s*version\s*=\s*"([^"]+)"', (SRC / "mod/OV-10D/entry.lua").read_text(encoding="utf-8", errors="replace"), re.M)
        self.versione = m[1] if m else "?"
        giorno = f"{oggi.day} {self.t['mesi'][oggi.month - 1]} {oggi.year}"
        return (f'<section class="copertina"><div class="foto" style="background-image:url({nome})"></div><div class="bordo"></div><h1>OV-10D<span>BRONCO</span></h1>'
                f'<div class="sotto">{self.t["sotto"]}</div><div class="avv">{self.t["avv"]}</div><div class="ver">{self.t["ver"]} {self.versione}<br>{giorno}</div></section>')

    def indice(self):
        out = [f'<section class="servizio" id="indice"><h1>{self.t["indice"]}</h1><div class="indice">']
        for c in self.capitoli:
            out.append(f'<div class="cap"><a href="#c{c.num}"><span class="n">{int(c.num)}</span><span class="x">{E_(c.titolo)}</span><span class="q">{self.pag("c" + c.num)}</span></a>')
            out += [f'<a class="s" href="#{i}"><span class="x">{E_(s)}</span><span class="p"></span><span class="q">{self.pag(i)}</span></a>' for i, _n, s in c.h2]
            out.append("</div>")
        for i, s in (("trova", self.t["trova"]), ("analitico", self.t["analitico"])):
            out.append(f'<div class="cap"><a href="#{i}"><span class="n"></span><span class="x">{s}</span><span class="q">{self.pag(i)}</span></a></div>')
        return "".join(out) + "</div></section>"

    def trova(self):
        k = 0 if self.lang == "it" else 1
        cap = {c.num: c for c in self.capitoli}
        out = [f'<section class="servizio" id="trova"><h1>{self.t["trova"]}</h1><p class="intro">{self.t["trova_intro"]}</p><div class="trova">']
        for ic, ti, te, voci in TROVA:
            righe = []
            for v in voci:
                c = cap.get(v[2])
                if not c: continue
                i = next((a for a, _l, _n, s in c.titoli if re.search(v[3], senza_accenti(s), re.I)), None) if v[3] else f"c{v[2]}"
                if not i: avviso(f"{self.lang}: 'Trova subito', nessun titolo nel capitolo {v[2]} per: {v[k]}"); i = f"c{v[2]}"
                righe.append(f'<a href="#{i}"><span class="x">{E_(v[k])}</span><span class="q">{self.pag(i)}</span></a>')
            if righe: out.append(f'<div class="g {"rosso" if ic == "fuoco" else ""}"><div class="t">{icona(ic)}{ti if k == 0 else te}</div>{"".join(righe)}</div>')
        L = {"it": ["Come si legge", "tasto della tastiera, come nel gioco", "scritta su un pannello dell’aereo", "rimando, con la pagina", "danno o perdita dell’aereo", "da sapere", "un modo più comodo", "valore stimato, non preso da un manuale"],
             "en": ["How to read it", "a key, named as in the game", "a marking on an aircraft panel", "cross-reference, with its page", "damage to or loss of the aircraft", "worth knowing", "an easier way", "estimated value, not taken from a manual"]}[self.lang]
        nomi = [x for x in ETICHETTE if (x in ("ATTENZIONE", "NOTA", "SUGGERIMENTO")) == (k == 0) and ETICHETTE[x] != "breve"]
        colori = dict(pericolo=ROSSO, nota="#C98A00", consiglio="#5C7263")
        riga = lambda a, b: f"<div><span>{a}</span><span>{b}</span></div>"
        out.append(f'</div><div class="legenda"><div class="t">{L[0]}</div>' + riga('<span class="combo"><kbd>RShift</kbd><i>+</i><kbd>Home</kbd></span>', L[1]) + riga("<code>CONDITION</code>", L[2])
                   + riga(f'<a><span class="pg">({self.t["pag"]}&nbsp;24)</span></a>', L[3]) + "".join(riga(f'<span class="bol" style="background:{colori[ETICHETTE[x]]}"></span>{x.capitalize()}', d) for x, d in zip(nomi, L[4:7]))
                   + riga("(stima)" if k == 0 else "(estimate)", L[7]) + "</div></section>")
        return "".join(out)

    def analitico(self):
        k = 0 if self.lang == "it" else 2
        bl = [(c, i, senza_accenti(s), tit) for c in self.capitoli for i, s, tit in c.blocchi_idx]
        voci = {}
        def metti(nome, prove, mono=False):
            tit, qui = {}, {}
            for c, i, s, t in bl:
                if c.num == "12" and not t and len(self.capitoli) > 1: continue          # l'elenco dei comandi cita tutto: conta solo se ne parla un titolo
                n = len(re.findall(prove, s, 0 if mono else re.I))
                if n: d = tit if t else qui; p = self.pag(i); d.setdefault(p, [0, i]); d[p][0] += n
            if not tit and not qui: return
            qui = {p: v for p, v in qui.items() if p not in tit}
            tieni = max(0, 6 - len(tit))
            qui = dict(sorted(sorted(qui.items(), key=lambda x: -x[1][0])[:tieni]))
            tutte = sorted([(p, v[1], 1) for p, v in list(tit.items())[:7]] + [(p, v[1], 0) for p, v in qui.items()])
            voci[nome] = (mono, tutte)
        for v in VOCI: metti(v[k], v[k + 1])
        scritte = {}
        for c in self.capitoli:
            if c.num == "12": continue
            for s in set(re.findall(r"`([^`\n]+)`", c.testo)):
                s = s.strip()
                if re.fullmatch(r"[A-Z][A-Z0-9 ./&-]{3,28}", s) and s not in NIENTE_INDICE and normale(s) not in Tasti.noti | Tasti.comuni: scritte[s] = scritte.get(s, 0) + 1
        for s in scritte: metti(s, r"(?<![\w/&])" + re.escape(s) + r"(?![\w/&])", True)
        out, lettera = [f'<section class="servizio" id="analitico"><h1>{self.t["analitico"]}</h1><p class="intro">{self.t["analitico_intro"]}</p><div class="analitico">'], ""
        for nome in sorted(voci, key=lambda s: (senza_accenti(s).lower().lstrip("( "), s)):
            mono, tutte = voci[nome]
            z = senza_accenti(nome)[0].upper(); z = z if z.isalpha() else "0–9"
            if z != lettera: lettera = z; out.append(f'<div class="l">{z}</div>')
            pp = ", ".join(f'<a href="#{i}">{"<b>" if b else ""}{p}{"</b>" if b else ""}</a>' for p, i, b in tutte)
            out.append(f'<p>{f"<code>{E_(nome)}</code>" if mono else E_(nome)}&ensp;{pp}</p>')
        return "".join(out) + "</div></section>"

    def html(self, prova=False):
        corpo = [self.capitolo(c) for c in self.capitoli]
        servizio = [] if prova else [self.copertina(), self.indice(), self.trova()]
        coda = "" if prova else self.analitico()
        tutti = [i for c in self.capitoli for i, *_ in c.titoli + c.blocchi_idx] + [i for c in self.capitoli for i in c.figure] + [x + c.num for c in self.capitoli for x in "ck"] + ["indice", "trova", "analitico"]      # Edge scrive nel PDF solo le ancore a cui porta un collegamento
        rete = '<div style="display:none">' + "".join(f'<a href="#{i}"></a>' for i in dict.fromkeys(tutti)) + "</div>"
        return (f'<!doctype html><html lang="{self.lang}"><head><meta charset="utf-8"><title>{self.t["titolo"]}</title><link rel="stylesheet" href="stile.css"></head><body>'
                + "".join(servizio) + "".join(corpo) + coda + rete + "</body></html>")


# ------------------------------------------------------------------------------------------------ PDF

def stampa(pagina, pdf, profilo):
    edge = next((e for e in EDGE if e.is_file()), None)
    if not edge: sys.exit("Microsoft Edge non trovato")
    pdf.unlink(missing_ok=True)
    subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-background-networking",
                    "--disable-component-update", "--mute-audio", f"--user-data-dir={profilo}", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", pagina.as_uri()],
                   check=False, timeout=600, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not pdf.is_file(): sys.exit("Edge non ha scritto il PDF")


def mappa(pdf):
    import pymupdf
    d = pymupdf.open(pdf); r = {}
    for nome, v in d.resolve_names().items():
        if v.get("page", -1) >= 0: r[nome.lstrip("/")] = (v["page"] + 1, (v.get("to") or (0, 0))[1])
    n = d.page_count; d.close()
    return r, n


def aggiusta(libro, pdf):
    """Guarda la stampa e, un ritocco per capitolo alla volta, toglie i vuoti a pie' di pagina lasciati dalle figure alte: la figura si stringe un poco, o lascia
    passare avanti il testo che segue. Le figure col testo accanto finite da sole nella pagina dopo tornano al centro. Rende il numero di ritocchi."""
    import pymupdf
    d = pymupdf.open(pdf); dove = mappa(pdf)[0]; ritocchi = 0; ALTO, BASSO, FONDO = 23, 278, {}
    def fondo(pg):                                                       # mm dall'alto dell'ultima cosa scritta nella pagina
        if pg not in FONDO: FONDO[pg] = max((b[1][3] / MM for b in d[pg - 1].get_bboxlog() if b[0] != "ignore-text" and b[1][3] / MM < 280 and b[1][3] - b[1][1] < 270 * MM), default=0)
        return FONDO[pg]
    for cap in libro.capitoli:
        o = cap.ordine
        for i, (tipo, idf, b) in enumerate(o):
            if tipo != "figure" or idf not in dove: continue
            regola = libro.regole.setdefault(idf, {}); pf = dove[idf][0]
            if len(b) > 3 and b[3] == "lato":
                vicino = next((x[1] for x in o[i + 1:i + 2] if x[1] in dove), None)
                if vicino and dove[vicino][0] < pf or pf > 1 and i and o[i - 1][1] in dove and dove[o[i - 1][1]][0] < pf and vicino and dove[vicino][0] != pf: regola["centro"] = True; ritocchi += 1; break
                continue
            if regola.get("fatta"): continue
            j = i - 1
            while j >= 0 and o[j][0] in ("h2", "h3", "h4"): j -= 1
            if j < 0 or o[j][1] not in dove or dove[o[j][1]][0] >= pf: continue                  # c'e' gia' del testo sopra, nella stessa pagina
            vuoto = BASSO - fondo(pf - 1)
            if vuoto < 32: continue
            testa = sum({"h2": 22, "h3": 13, "h4": 9}[x[0]] for x in o[j + 1:i])
            f = b[1][0]; src = pathlib.Path(f[0]); nome, k = libro.foto(src if src.is_absolute() else (DOC / libro.lang / src).resolve())
            w = 81.5 if len(b[1]) > 1 else 168 if f[2] == "larga" else 77 if f[2] == "piccola" else 121
            alta = min(w / k, 205); did = 9 + 4 * (1 + len(libro.piano(f[1])) // 105)
            if len(b[1]) > 1: alta = max(min(81.5 / libro.foto((DOC / libro.lang / x[0]).resolve())[1], 205) for x in b[1])
            spazio = vuoto - testa - did - 2
            if spazio / alta >= (.8 if nome and nome.endswith(".svg") else .62) and not regola.get("alta"): regola["alta"] = min(spazio, alta); ritocchi += 1; break
            if regola.pop("alta", None): ritocchi += 1; regola["fatta"] = True; break
            n, somma = 0, 0
            for x in o[i + 1:]:
                if j != i - 1 or x[0] not in ("p", "ul", "ol", "avviso"): break
                h = (x[2][2] or 60) / (95 if x[0] != "avviso" else 85) * 5.4 + (6 if x[0] == "p" else 14)
                if somma + h > vuoto - 3: break
                n += 1; somma += h
            regola["fatta"] = True
            if n: regola["dopo"] = n; ritocchi += 1; break
    if not ritocchi:
        inizi = [dove["c" + c.num][0] for c in libro.capitoli] + [dove["analitico"][0]]
        for c, dopo in zip(libro.capitoli, inizi[1:]):
            if libro.stretti.get(c.num, 0) < 2 and dopo - 1 > dove["c" + c.num][0] + 1 and fondo(dopo - 1) < 75: libro.stretti[c.num] = libro.stretti.get(c.num, 0) + 1; ritocchi += 1
    d.close(); return ritocchi


def rifinisci(libro, grezzo, uscita, prova):
    """testatine, linguette, numeri di pagina, segnalibri, collegamenti delle linguette"""
    import pymupdf
    d = pymupdf.open(grezzo); dove = {k: v[0] for k, v in mappa(grezzo)[0].items()}
    T, F, FS = libro.t, pymupdf.Font(fontfile="C:/Windows/Fonts/bahnschrift.ttf"), pymupdf.Font(fontfile="C:/Windows/Fonts/segoeui.ttf")
    rgb = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5))
    caps = [(int(c.num), c.titolo, dove.get("c" + c.num), dove.get("k" + c.num)) for c in libro.capitoli]
    caps = [c for c in caps if c[2]]
    for n, _t, a, k in caps:
        if k and k != a + 1: avviso(f"{libro.lang}: l'apertura del capitolo {n} non sta in una pagina")
    coda = dove.get("analitico", d.page_count + 1)
    TOT, ALTO, PASSO = 13, 24, 249 / 13
    for i, p in enumerate(d):
        pg = i + 1
        if pg == 1 and not prova: continue
        p.wrap_contents()                                                    # Edge lascia la pagina con la sua scala
        W, H = p.rect.width, p.rect.height
        qui = next((c for c in reversed(caps) if c[2] <= pg), None) if pg < coda else None
        apre = qui and qui[2] == pg
        sh = p.new_shape()
        for n, _t, a, _k in caps:
            y = (ALTO + (n - 1) * PASSO) * MM; mio = qui and qui[0] == n; w = (11 if mio else 5.6) * MM
            r = pymupdf.Rect(W - w, y, W + 2, y + (PASSO - 1.6) * MM)
            sh.draw_rect(r); sh.finish(fill=rgb(SABBIA if apre and mio else (ROSSO if n == 10 else VERDE) if mio else "#DAD7C9"), color=None, fill_opacity=1)
        sh.commit()
        def scrivi(x, y, s, corpo, colore, font=F, a="l"):
            w = font.text_length(s, corpo); x = x - w if a == "r" else x - w / 2 if a == "c" else x
            tw = pymupdf.TextWriter(p.rect); tw.append((x, y), s, font=font, fontsize=corpo); tw.write_text(p, color=rgb(colore)); return x, w
        for n, _t, a, _k in caps:
            y = (ALTO + (n - 1) * PASSO + (PASSO - 1.6) / 2) * MM; mio = qui and qui[0] == n
            scrivi(W - (5.5 if mio else 2.8) * MM, y + (5.5 if mio else 2.8), str(n), 15 if mio else 7.5, (VERDE if apre else "#FFFFFF") if mio else "#5F645F", a="c")
            if not mio:
                yy = (ALTO + (n - 1) * PASSO) * MM
                p.insert_link(dict(kind=pymupdf.LINK_GOTO, **{"from": pymupdf.Rect(W - 7 * MM, yy, W, yy + (PASSO - 1.6) * MM)}, page=a - 1, to=pymupdf.Point(0, 0)))
        L, R = 20 * MM, W - 22 * MM
        if not apre:
            scrivi(L, 14.6 * MM, "OV-10D BRONCO", 8, VERDE)
            scrivi(R, 14.6 * MM, f"{qui[0]}   {qui[1]}" if qui else T["corto"], 8, "#666B69", a="r")
        yb = H - 9.5 * MM
        scrivi(R, yb, str(pg), 11, VERDE, a="r")
        if not prova:
            x = L
            for nome, dest in ((T["indice"], "indice"), (T["trova"], "trova"), (T["analitico"], "analitico")):
                if dest not in dove: continue
                x0, w = scrivi(x, yb, nome, 7.4, "#A9540F", FS)
                p.insert_link(dict(kind=pymupdf.LINK_GOTO, **{"from": pymupdf.Rect(x0 - 2, yb - 9, x0 + w + 2, yb + 4)}, page=dove[dest] - 1, to=pymupdf.Point(0, 0)))
                x = x0 + w + 12
            scrivi(R - 12 * MM, yb, f"{T['pie']}  ·  {T['ver'].lower()} {libro.versione}", 7.4, "#8A8E8A", FS, "r")
    toc = [] if prova else [[1, T["indice"], dove["indice"]], [1, T["trova"], dove["trova"]]]
    for c in libro.capitoli:
        if not dove.get("c" + c.num): continue
        toc.append([1, f"{int(c.num)}  {c.titolo}", dove["c" + c.num]])
        su = 1
        for i, liv, s, _ in c.titoli:
            if liv <= 3 and i in dove: su = min(liv, su + 1); toc.append([su, s, dove[i]])
    if not prova: toc.append([1, T["analitico"], coda])
    d.set_toc(toc)
    d.set_metadata(dict(title=T["titolo"], author="OV-10D Bronco mod", subject=T["avv"], creator="tools/make_manual.py", producer="", keywords="OV-10D, Bronco, DCS World"))
    d.xref_set_key(d.pdf_catalog(), "PageMode", "/UseOutlines")
    uscita.parent.mkdir(parents=True, exist_ok=True)
    d.subset_fonts(fallback=False) if hasattr(d, "subset_fonts") else None
    d.save(uscita, garbage=4, deflate=True, use_objstms=1); d.close()


def costruisci(lang, capitoli, uscita, prova=None):
    lavoro = pathlib.Path(tempfile.mkdtemp(prefix="ov10_manuale_"))
    try:
        libro = Libro(lang, lavoro); libro.versione = ""
        shutil.copyfile(DOC / "stile.css", lavoro / "stile.css")
        if prova: libro.leggi(Capitolo("05", prova.stem, lang, prova.read_text(encoding="utf-8"), CAPITOLI[4][3]))
        for num, it, en, riserva in [] if prova else CAPITOLI:
            f = DOC / lang / f"{it if lang == 'it' else en}.md"
            if capitoli and num not in capitoli: continue
            if not f.is_file(): avviso(f"manca {lang}/{f.name}: capitolo saltato"); continue
            libro.leggi(Capitolo(num, f.stem, lang, f.read_text(encoding="utf-8"), riserva))
        if not libro.capitoli: sys.exit(f"nessun capitolo per {lang}")
        for giro in range(1, 25):
            (lavoro / "m.html").write_text(libro.html(bool(prova)), encoding="utf-8")
            stampa(lavoro / "m.html", lavoro / "m.pdf", lavoro / "profilo")
            dove, n = mappa(lavoro / "m.pdf"); nuove = {k: v[0] for k, v in dove.items()}
            fermo = all(libro.pagine.get(k) == v for k, v in nuove.items())
            libro.pagine = nuove
            ritocchi = aggiusta(libro, lavoro / "m.pdf") if giro < 20 else 0
            print(f"{lang}: stampa {giro}, {n} pagine" + (f", {ritocchi} ritocchi da fare" if ritocchi else "" if fermo else ", numeri da rifare"), flush=True)
            if fermo and not ritocchi: break
        rifinisci(libro, lavoro / "m.pdf", uscita, bool(prova))
        mb = uscita.stat().st_size / 1e6
        print(f"{uscita}  {n} pagine, {mb:.1f} MB")
        if mb > 40: avviso(f"{uscita.name} supera i 40 MB")
    finally:
        shutil.rmtree(lavoro, ignore_errors=True)


NIENTE_INDICE = set()

# ------------------------------------------------------------------------------------------------ capitolo 12: i comandi, da Input/OV-10D/comandi.lua

# nome del comando nel gioco -> che cosa fa. Letto in Systems/*.lua e fm/src/ov10_fm.cpp, non dedotto dal nome
SPIEGA = {
    "Throttle MIC switch - XMIT (call radio menu)": ("Apre il menu radio di DCS, per parlare con torre, JTAC e gregari.", "Opens the DCS radio menu, to talk to tower, JTAC and wingmen."),
    "Throttle MIC switch - XMIT, push to talk (VOIP, SRS)": ("Il PTT: tieni premuto e parli con le persone sulla radio scelta con l’interfono.", "The PTT: hold it to talk to other people on the radio chosen with the intercom knob."),
    "Throttle MIC switch - ICS, push to talk (SRS)": ("Tieni premuto e parli sull’interfono di SRS.", "Hold it to talk on the SRS intercom."),
    "Occupy Pilot Seat": ("Ti porta al posto del pilota, davanti.", "Moves you to the pilot’s seat, in front."),
    "Occupy Observer Seat": ("Ti porta al posto dell’osservatore, dietro.", "Moves you to the observer’s seat, in the rear."),
    "Seat - return to DEFAULT position": ("Rimette il sedile, cioè il tuo punto di vista, dov’era all’inizio.", "Puts the seat, meaning your eye point, back where it started."),
    "Control Stick - HIDE/SHOW": ("Nasconde o rimette le due barre, per vedere i pannelli dietro. Il comando continua a funzionare.", "Hides or shows both sticks so you can see the panels behind them. The stick still works."),
    "Propeller Reverse (press to engage, press again to release, on ground)": ("Come sopra, ma resta inserita: premi ancora per toglierla.", "As above, but it stays engaged: press again to release it."),
    "Aircraft Pitch Down": ("Barra avanti, per chi vola senza joystick.", "Stick forward, for flying without a joystick."),
    "Aircraft Pitch Up": ("Barra indietro.", "Stick back."),
    "Aircraft Bank Left": ("Barra a sinistra.", "Stick left."),
    "Aircraft Bank Right": ("Barra a destra.", "Stick right."),
    "Aircraft Rudder Left": ("Pedale sinistro.", "Left pedal."),
    "Aircraft Rudder Right": ("Pedale destro.", "Right pedal."),
    "FLIR direct to CPTR TRK (FLR CMD to OPERATOR)": ("Porta il sensore dritto su `CPTR TRK` e ne dà il comando all’osservatore, senza passare dagli altri modi.", "Takes the sensor straight to `CPTR TRK` and gives control to the observer, without stepping through the other modes."),
    "Night Vision Goggles": ("Mette e toglie i visori notturni del pilota.", "Puts the pilot’s night vision goggles on or off."),
    "Night Vision Goggles Gain Up": ("Alza la luminosità dei visori notturni.", "Turns the goggles’ brightness up."),
    "Night Vision Goggles Gain Down": ("Abbassa la luminosità dei visori notturni.", "Turns the goggles’ brightness down."),
    "Toggle Mirrors": ("Accende e spegne gli specchi.", "Turns the mirrors on and off."),
    "LANDING GEAR handle - UP/DOWN": ("Sposta la maniglia del carrello. A terra il tasto non lo alza.", "Moves the landing gear handle. On the ground the key will not raise it."),
    "LANDING GEAR handle - UP": ("Carrello su, solo in volo.", "Gear up, in flight only."),
    "LANDING GEAR handle - DOWN": ("Carrello giù.", "Gear down."),
    "Flaps Down one step (0 / 20 / 40)": ("Abbassa la leva dei flap di uno scatto.", "Lowers the flap lever one notch."),
    "Flaps Up one step": ("Alza la leva dei flap di uno scatto.", "Raises the flap lever one notch."),
    "Flaps cycle": ("Uno scatto in giù a ogni pressione; da 40° torna a 0°.", "One notch down per press; from 40° it goes back to 0°."),
    "Wheel Brakes": ("Tutti e due i freni a fondo finché tieni premuto.", "Both brakes fully on while held."),
    "PARKING BRAKE handle - PULLED/IN (hold the brakes first)": ("Tira o rilascia la maniglia. Prende solo se intanto tieni i freni.", "Pulls or releases the handle. It only sets while you hold the brakes."),
    "Nose Wheel STEER button (hold)": ("Pulsante dello sterzo. Serve solo se hai scelto lo sterzo a pulsante.", "Steering button. Only needed if you have selected button steering."),
    "Nose Wheel Steering: with pedals (up to 25 kt) / only with STEER button": ("Sceglie se lo sterzo segue i pedali da solo, fino a circa 25 nodi (com’è alla partenza), o solo col pulsante, come sull’aereo vero.", "Selects whether steering follows the pedals by itself, up to about 25 knots (the default), or only with the button held, as on the real aircraft."),
    "Cargo Door Open/Close (on ground, stopped)": ("Apre o chiude il portellone di carico, solo a terra da fermo.", "Opens or closes the cargo door, only when stopped on the ground."),
    "Cargo Door Remove/Refit (on ground, stopped)": ("Smonta o rimonta il portellone per i lanci, solo a terra da fermo. Smontato, il FLIR resta spento.", "Removes or refits the cargo door for paradrops, only when stopped on the ground. With the door off the FLIR stays off."),
    "Paradrop READY light - ON/OFF (amber)": ("Luce ambra per i paracadutisti: l’avviso dei due minuti. Dice anche chi è a bordo, se la missione ha lo script dei lanci.", "Amber light for the paratroopers: the two-minute warning. It also tells who is on board, if the mission has the paradrop script."),
    "Paradrop JUMP light - ON/OFF (green: the men exit)": ("Luce verde: gli uomini a bordo escono. Solo in volo e a portellone smontato; non servono `MASTER ARM` né carichi. Funziona se la missione ha lo script dei lanci.", "Green light: the men on board exit. Only in flight with the cargo door removed; neither `MASTER ARM` nor a loadout is needed. It works if the mission has the paradrop script."),
    "Canopy Side Doors Open/Close (on ground)": ("Apre tutte e quattro le porte del tettuccio; se una è aperta, le chiude.", "Opens all four canopy doors; if any is open, closes them."),
    "Eject (3 times)": ("Lancio. Premi tre volte.", "Ejection. Press three times."),
    "EXT FUEL TRANS switch LEFT - ON/OFF": ("Travaso dal serbatoio alare sinistro, acceso o spento.", "Transfer from the left wing tank, on or off."),
    "EXT FUEL TRANS switch CENTER - ON/OFF": ("Travaso dal serbatoio centrale, acceso o spento.", "Transfer from the centreline tank, on or off."),
    "EXT FUEL TRANS switch RIGHT - ON/OFF": ("Travaso dal serbatoio alare destro, acceso o spento.", "Transfer from the right wing tank, on or off."),
    "Throttles Up": ("Porta avanti le due leve di potenza finché tieni premuto.", "Advances both power levers while held."),
    "Throttles Down": ("Porta indietro le due leve di potenza finché tieni premuto.", "Retards both power levers while held."),
    "Propeller Reverse (hold, on ground)": ("Passa oltre il fermo, solo a terra. Finché tieni premuto, manetta avanti vuol dire più inversione.", "Goes past the gate, on the ground only. While held, throttle forward means more reverse."),
    "Propeller Reverse LEFT only (hold, on ground)": ("Come sopra, solo l’elica sinistra.", "As above, left propeller only."),
    "Propeller Reverse RIGHT only (hold, on ground)": ("Come sopra, solo l’elica destra.", "As above, right propeller only."),
    "Condition levers T.O./LAND <> NORMAL FLIGHT": ("Scambia le due leve di condizione fra `T.O./LAND` e `NORMAL FLIGHT`.", "Swaps both condition levers between `T.O./LAND` and `NORMAL FLIGHT`."),
    "Condition levers T.O./LAND (96-101% rpm)": ("Le due leve su `T.O./LAND`, per decollo e atterraggio.", "Both levers to `T.O./LAND`, for take-off and landing."),
    "Condition levers NORMAL FLIGHT (79-101% rpm, 65% at ground idle)": ("Le due leve su `NORMAL FLIGHT`, per il resto del volo.", "Both levers to `NORMAL FLIGHT`, for the rest of the flight."),
    "Start both engines": ("Avviamento automatico, prima il sinistro e poi il destro.", "Automatic start, left engine first, then right."),
    "Stop both engines": ("Spegne tutti e due. A terra lascia le eliche sui blocchi, in volo le mette in bandiera.", "Shuts both down. On the ground the propellers stay on the locks, in flight they feather."),
    "Start left engine": ("Avviamento automatico del motore sinistro.", "Automatic start of the left engine."),
    "Start right engine": ("Avviamento automatico del motore destro.", "Automatic start of the right engine."),
    "Stop left engine (feathers in flight)": ("Spegne il sinistro; in volo mette l’elica in bandiera.", "Shuts down the left engine; in flight it feathers the propeller."),
    "Stop right engine (feathers in flight)": ("Spegne il destro; in volo mette l’elica in bandiera.", "Shuts down the right engine; in flight it feathers the propeller."),
    "Trim Nose Up": ("Trim a cabrare. Come gli altri tasti del trim, vale solo con il selettore `TRIM` su `NORM`.", "Nose-up trim. Like the other trim keys, it only works with the `TRIM` selector at `NORM`."),
    "Trim Nose Down": ("Trim a picchiare.", "Nose-down trim."),
    "Trim Left Wing Down": ("Trim d’alettone, ala sinistra giù.", "Aileron trim, left wing down."),
    "Trim Right Wing Down": ("Trim d’alettone, ala destra giù.", "Aileron trim, right wing down."),
    "Trim Rudder Left": ("Trim del timone, muso a sinistra.", "Rudder trim, nose left."),
    "Trim Rudder Right": ("Trim del timone, muso a destra.", "Rudder trim, nose right."),
    "Trim Reset": ("Azzera subito i tre trim. È una comodità: sull’aereo vero non c’è.", "Zeroes all three trims at once. A convenience that the real aircraft does not have."),
    "YAW DAMPER switch - ON/OFF": ("Smorzatore d’imbardata, acceso o spento.", "Yaw damper, on or off."),
    "MSTR ARM switch - ON/OFF": ("`MASTER ARM` su `ON` o `OFF`.", "`MASTER ARM` to `ON` or `OFF`."),
    "GUNS switches, both - READY/SAFE": ("Prepara o mette in sicura le mitragliatrici dei due lati insieme.", "Readies or safes the guns on both sides together."),
    "Trigger (sponson guns)": ("Spara con le mitragliatrici degli sponsoni. Richiede `MASTER ARM` acceso, carrello su e un lato su `READY`.", "Fires the sponson guns. Needs `MASTER ARM` on, gear up and one side at `READY`."),
    "Stores Release Button (rockets on FIRE, bombs on DROP stations)": ("Lancia dalle stazioni su `FIRE` e sgancia da quelle su `DROP`.", "Fires from stations set to `FIRE` and releases from those set to `DROP`."),
    "Station selector: next station": ("Passa alla stazione successiva e ne scrive lo stato a schermo. Non cambia l’interruttore.", "Steps to the next station and shows its state on screen. It does not move the switch."),
    "Station selector: SAFE / DROP / FIRE": ("Cambia l’interruttore della stazione scelta: `SAFE`, `DROP`, `FIRE`.", "Moves the switch of the chosen station: `SAFE`, `DROP`, `FIRE`."),
    "Rocket launchers RIPPLE / SINGLE (on the ground only)": ("Razzi a raffica o uno alla volta. Si sceglie a terra, prima del volo.", "Rockets in ripple or one at a time. Set on the ground, before the flight."),
    "BOMB ARM switch - SAFE/NOSE & TAIL/TAIL": ("Arma le spolette. Con `SAFE` la bomba cade inerte; con `TAIL` si arma solo la CBU-55.", "Arms the fuzes. At `SAFE` the bomb falls inert; at `TAIL` only the CBU-55 is armed."),
    "STORES EMER REL button (all stores, airborne only)": ("Sgancio d’emergenza da tutte le stazioni, solo in volo. Gli AIM-9 e i GPU-2/A restano.", "Emergency release from every station, in flight only. AIM-9s and GPU-2/As stay on."),
    "EMER ST JETT handle - PULLED/IN (sponson stores)": ("Sgancio meccanico delle stazioni 1, 2, 4 e 5, anche a terra e senza corrente.", "Mechanical release of stations 1, 2, 4 and 5, even on the ground and without power."),
    "Gunsight reticle brighter": ("Reticolo del mirino più luminoso.", "Brighter gunsight reticle."),
    "Gunsight reticle dimmer": ("Reticolo del mirino meno luminoso.", "Dimmer gunsight reticle."),
    "Gunsight depression +5 mil": ("Abbassa il reticolo di 5 millesimi.", "Depresses the reticle by 5 mils."),
    "Gunsight depression -5 mil": ("Rialza il reticolo di 5 millesimi.", "Raises the reticle by 5 mils."),
    "ALE-39 power switch - ON/OFF": ("Accende o spegne il lanciatore delle contromisure.", "Turns the countermeasures dispenser on or off."),
    "INITIATE switch - CHF (chaff)": ("Lancia chaff secondo il modo `CHF`.", "Dispenses chaff according to the `CHF` mode."),
    "INITIATE switch - FLARE": ("Lancia bengala secondo il modo `FLR`.", "Dispenses flares according to the `FLR` mode."),
    "ALE-39 power switch - FLARE SALVO/ON (airborne only)": ("Tutti i bengala di seguito, solo in volo. Premi ancora per fermare.", "All flares in rapid sequence, in flight only. Press again to stop."),
    "EXT LTS MASTER switch - OFF/EXT LTS/EXT LTS & LDG LTS": ("Luci esterne: spente, accese, accese col faro.", "Exterior lights: off, on, on with the landing light."),
    "WING & TAIL lights switch - OFF/DIM/BRT": ("Luci di posizione: spente, basse, forti.", "Position lights: off, dim, bright."),
    "ANTI COLLISION switch - ON/OFF": ("Luci anticollisione, accese o spente.", "Anti-collision lights, on or off."),
    "FORM lights switch - OFF/DIM/BRT": ("Luci di formazione: spente, basse, forti.", "Formation lights: off, dim, bright."),
    "Interior lights brightness cycle": ("Luci di pannelli e strumenti del pilota insieme, quattro livelli.", "The pilot’s panel and instrument lights together, four levels."),
    "TEST switch - WARN LTS (hold)": ("Accende le spie per provarle, finché tieni premuto.", "Lights the warning lights for a test, while held."),
    "FLIR MODE selector - next (OFF-STBY-MANTRK-CPTRTRK-POS-FWD)": ("Modo successivo del sensore.", "Next sensor mode."),
    "FLIR MODE selector - previous": ("Modo precedente del sensore.", "Previous sensor mode."),
    "Target tracking sight: slew up": ("Mira in su finché tieni premuto.", "Line of sight up while held."),
    "Target tracking sight: slew down": ("Mira in giù finché tieni premuto.", "Line of sight down while held."),
    "Target tracking sight: slew left": ("Mira a sinistra finché tieni premuto.", "Line of sight left while held."),
    "Target tracking sight: slew right": ("Mira a destra finché tieni premuto.", "Line of sight right while held."),
    "Target tracking sight: stop slewing": ("Ferma il movimento comandato dai tasti.", "Stops the movement commanded by the keys."),
    "Target tracking sight: trigger (lock / break lock)": ("Aggancia il punto inquadrato, o lascia l’aggancio.", "Locks the point in view, or breaks the lock."),
    "FLIR FOV switch - WIDE/NAR": ("Campo largo o stretto.", "Wide or narrow field of view."),
    "FLIR POL switch - WHT HOT/BLK HOT": ("Il caldo appare bianco o nero.", "Hot objects show white or black."),
    "FLR CMD switch - OPERATOR/NARROW/WIDE": ("Chi comanda il sensore: osservatore, oppure pilota in campo stretto o largo.", "Who controls the sensor: the observer, or the pilot in narrow or wide field."),
    "FLIR gimbal angle depression: decrease (FWD mode)": ("Nel modo `FWD` alza la mira di 1° per volta.", "In `FWD` mode, raises the line of sight 1° at a time."),
    "FLIR gimbal angle depression: increase (FWD mode)": ("Nel modo `FWD` abbassa la mira di 1° per volta.", "In `FWD` mode, lowers the line of sight 1° at a time."),
    "LASER ENABLE switch - ON/OFF": ("Consenso del pilota al laser, acceso o spento.", "The pilot’s laser consent, on or off."),
    "LASER switch - ARM/OFF": ("Interruttore del laser dell’osservatore.", "The observer’s laser switch."),
    "LASER fire button (hold)": ("Accende il laser finché tieni premuto, se tutti i consensi ci sono.", "Fires the laser while held, if every interlock is satisfied."),
}
ASSI = {
    "Roll": ("Barra a sinistra e a destra.", "Stick left and right."),
    "Pitch": ("Barra avanti e indietro.", "Stick fore and aft."),
    "Rudder": ("Pedaliera; a terra, da lento, anche lo sterzo del ruotino.", "Rudder pedals; nose wheel steering too on the ground at low speed."),
    "Throttles (both)": ("Le due leve di potenza insieme.", "Both power levers together."),
    "Throttle Left": ("Leva di potenza sinistra.", "Left power lever."),
    "Throttle Right": ("Leva di potenza destra.", "Right power lever."),
    "Condition Levers (both)": ("Le due leve di condizione, fra `NORMAL FLIGHT` e `T.O./LAND`. Non spegne i motori nemmeno a fondo corsa.", "Both condition levers, between `NORMAL FLIGHT` and `T.O./LAND`. It never shuts the engines down, not even at the stop."),
    "Condition Lever Left": ("Leva di condizione sinistra, come sopra.", "Left condition lever, as above."),
    "Condition Lever Right": ("Leva di condizione destra, come sopra.", "Right condition lever, as above."),
    "Target tracking sight: slew horizontal": ("Mira del sensore in orizzontale. Più sposti, più va veloce.", "Sensor line of sight, horizontal. The further you push, the faster it moves."),
    "Target tracking sight: slew vertical": ("Mira del sensore in verticale. Leva avanti: mira in su.", "Sensor line of sight, vertical. Push forward to look up."),
    "Wheel Brakes (both)": ("I due freni insieme.", "Both brakes together."),
    "Wheel Brake Left": ("Freno della ruota sinistra.", "Left wheel brake."),
    "Wheel Brake Right": ("Freno della ruota destra.", "Right wheel brake."),
}
COMUNI = {      # pochi comandi di DCS, dal suo elenco comune: si stampano solo se ci sono davvero
    "Kneeboard ON/OFF": ("Apre e chiude la kneeboard con il riassunto delle procedure.", "Opens and closes the kneeboard with the quick reference pages."),
    "Kneeboard glance view": ("La mostra finché tieni premuto.", "Shows it while held."),
    "Kneeboard Next Page": ("Pagina seguente.", "Next page."),
    "Kneeboard Previous Page": ("Pagina precedente.", "Previous page."),
    "Clickable mouse cockpit mode On/Off": ("Il mouse muove gli interruttori, oppure la testa.", "The mouse works the switches, or moves your head."),
    "Show controls indicator": ("Mostra a schermo la posizione di barra, pedali e manette.", "Shows stick, pedal and throttle positions on screen."),
    "Rearming and Refueling Window": ("Finestra di riarmo e rifornimento, a terra.", "Rearming and refuelling window, on the ground."),
}
SUBITO = ["Start both engines", "Condition levers T.O./LAND <> NORMAL FLIGHT", "Throttles Up", "Throttles Down", "Wheel Brakes", "PARKING BRAKE handle - PULLED/IN (hold the brakes first)", "Flaps Down one step (0 / 20 / 40)",
          "Flaps Up one step", "LANDING GEAR handle - UP/DOWN", "Propeller Reverse (hold, on ground)", "Stop both engines", "Eject (3 times)"]
CATEGORIE = {   # nome nel gioco -> (titolo it, titolo en, colore nella figura, spiegazione it, en)
    "View Cockpit": ("Posti e specchi", "Seats and mirrors", "#8A8F8B", "", ""),
    "Night Vision Goggles": ("Visori notturni", "Night vision goggles", "#6B7F3A", "", ""),
    "Systems": ("Impianti", "Systems", "#34463A", "", ""),
    "Engines": ("Motori", "Engines", "#9A6233", "", ""),
    "Flight Control": ("Comandi di volo e trim", "Flight controls and trim", "#4A8290", "", ""),
    "Weapons": ("Armi", "Weapons", "#8E3B33", "", ""),
    "Countermeasures AN/ALE-39": ("Contromisure", "Countermeasures", "#6E5A8F", "", ""),
    "Communications": ("Microfono", "Microphone", "#3E7C82", "La levetta sulla manetta destra.", "The switch on the right power lever."),
    "Lights": ("Luci", "Lights", "#B9992E", "", ""),
    "Sensor AN/AAS-37": ("Sensore FLIR e laser", "FLIR sensor and laser", "#2F6C9E", "", ""),
}
PANNELLI = {
    "Panel: electrical and engine start": ("Elettrico e avviamento", "Electrical and engine start", "Batteria, generatori, invertitori e avviamento manuale.", "Battery, generators, inverters and manual engine start."),
    "Panel: levers, flaps and trim": ("Leve, flap e trim", "Levers, flaps and trim", "Qui trovi tutte e quattro le posizioni delle leve di condizione, il trim di riserva e le maniglie delle porte.", "All four positions of the condition levers, the alternate trim and the door handles are here."),
    "Panel: fuel": ("Carburante", "Fuel", "Travasi, chiusura d’emergenza e indicatore.", "Transfer, emergency shutoff and the gauge."),
    "Panel: instruments and tests": ("Strumenti e prove", "Instruments and tests", "Regolazione degli strumenti, prova delle spie, tergicristallo e aria.", "Instrument settings, light tests, wiper and air."),
    "Panel: armament": ("Armamento", "Armament", "Un interruttore per stazione, più mirino e sganci d’emergenza.", "One switch per station, plus the gunsight and the emergency releases."),
    "Panel: lights": ("Luci", "Lights", "Luci esterne e interne, posto per posto.", "Exterior and interior lights, seat by seat."),
    "Panel: AN/ALE-39": ("Contromisure AN/ALE-39", "AN/ALE-39 countermeasures", "I modi di lancio di chaff e bengala.", "The chaff and flare dispensing modes."),
    "Panel: FLIR and laser": ("FLIR e laser", "FLIR and laser", "I pannelli dell’osservatore, con immagine, laser e codice, e i due interruttori del pilota.", "The observer’s panels, with picture, laser and code, and the pilot’s two switches."),
    "Panel: VHF-FM radios": ("Radio VHF-FM", "VHF-FM radios", "La radio FM numero 1, con una testata per posto, e la numero 2.", "FM radio number 1, with a control head at each seat, and number 2."),
    "Panel: HF radio": ("Radio HF", "HF radio", "Modo, sensibilità e frequenza.", "Mode, sensitivity and frequency."),
    "Panel: ICS": ("Interfono", "Intercom", "Con quale radio parli, quali ascolti e a che volume.", "Which radio you talk on, which ones you hear, and how loud."),
    "Panel: IFF": ("IFF", "IFF", "Modi, codici e identificazione.", "Modes, codes and identification."),
    "Panel: TACAN and UHF radio": ("TACAN e radio UHF", "TACAN and UHF radio", "Canali, frequenze e volumi.", "Channels, frequencies and volumes."),
}
TESTO12 = {
    "it": dict(
        titolo="Tasti e comandi",
        guida="Questo capitolo esce dallo stesso file che DCS legge: tasti e nomi sono quelli del gioco. I nomi restano in inglese, così li ritrovi nella schermata dei comandi.",
        breve=["{n} comandi, {t} con un tasto già assegnato.", "Per volare bene serve un joystick. Frecce, `Z` e `X` muovono barra e pedali, ma con poca precisione: vanno verso il fondo corsa finché tieni premuto.", "Gli stessi comandi ci sono tutti anche per i pulsanti del joystick, senza assegnazione.",
               "Ogni interruttore dei pannelli ha una voce per posizione, comoda per una scatola di comandi.", "Tutto si muove anche col mouse, direttamente nell’abitacolo."],
        subito="I tasti da sapere subito", subito_t="Con questi {n} fai un volo intero, joystick a parte.",
        tastiera="La tastiera a colpo d’occhio", tastiera_d="Tasti della mod. Il fondo colorato è il tasto da solo; i quadratini sono le combinazioni con `Shift`, `Ctrl` e `Alt`.",
        tastiera_t="La disposizione è quella americana, usata dai nomi dei tasti in DCS. Su una tastiera italiana i simboli `;` `.` `,` `/` cadono altrove: controlla nella schermata dei comandi e, se sono scomodi, riassegnali.",
        cat="Tasti per categoria", cat_t="La L e la R davanti a `Shift`, `Ctrl` e `Alt` vogliono dire sinistro e destro: non sono intercambiabili.",
        comuni="Tasti di DCS che servono anche qui", comuni_t="Questi vengono dall’elenco comune di DCS e sono uguali per tutti gli aerei che lo usano.",
        assi="Assi", assi_t="DCS propone da solo un asse per rollio, beccheggio, timone e manette. Controllali prima del primo volo e assegna gli altri se ti servono.",
        senza="Comandi senza tasto", senza_t="Ci sono, ma li assegni tu. Servono soprattutto ai pulsanti di un joystick o di una manetta.",
        pann="Interruttori dei pannelli", pann_t="Nessuno ha un tasto. Nella schermata dei comandi ogni posizione è una voce a sé: nome dell’interruttore, un trattino, la posizione.",
        pann_n="> **SUGGERIMENTO**\n> Per una levetta vera a due posizioni guarda nella colonna del joystick, categoria `Special For Joystick`: le voci con `(special)` danno la prima posizione quando chiudi la levetta e la seconda quando la apri.",
        molla="La scritta *(molla)* segna le posizioni che valgono solo finché tieni premuto.",
        th=("Tasto", "Comando nel gioco", "Che cosa fa"), th2=("Comando nel gioco", "Che cosa fa"), th3=("Comando nel gioco", "Posizioni"), m="*(molla)*", passi="da `0 %` a `100 %`, a passi di 25", fig="12_tastiera_it.svg",
        fonti="Fonti", fonti_t="- `Input/OV-10D/comandi.lua`, elenco dei comandi della mod.\n- `Input/OV-10D/joystick/default.lua`, assi.\n- Elenco comune dei comandi di DCS World, per i tasti della kneeboard e del mouse."),
    "en": dict(
        titolo="Keys and controls",
        guida="This chapter is generated from the same file DCS reads, so keys and names are the ones you see in the game. Look for these names in the controls screen.",
        breve=["{n} commands, {t} of them with a key already assigned.", "You need a joystick to fly it well. The arrow keys, `Z` and `X` move stick and pedals, but coarsely: they travel towards full deflection for as long as you hold them.", "Every command is also available for joystick buttons, with nothing assigned.",
               "Each panel switch has one entry per position, handy for a button box.", "Everything can also be worked with the mouse, right in the cockpit."],
        subito="The keys to learn first", subito_t="Joystick aside, these {n} take you through a whole flight.",
        tastiera="The keyboard at a glance", tastiera_d="Keys used by the mod. A coloured key works on its own; the small squares are combinations with `Shift`, `Ctrl` and `Alt`.",
        tastiera_t="This is the US layout, which DCS uses to name the keys. On other keyboards the `;` `.` `,` `/` symbols sit elsewhere: check them in the controls screen and reassign them if they are awkward.",
        cat="Keys by category", cat_t="L and R before `Shift`, `Ctrl` and `Alt` mean left and right: the two are not interchangeable.",
        comuni="DCS keys that are useful here too", comuni_t="These come from the common DCS list and are the same for every aircraft that uses it.",
        assi="Axes", assi_t="DCS suggests an axis for roll, pitch, rudder and throttles by itself. Check them before the first flight, and assign the others if you need them.",
        senza="Commands without a key", senza_t="They exist, but the assignment is up to you. They are mostly meant for joystick or throttle buttons.",
        pann="Panel switches", pann_t="None of these has a key. In the controls screen each position is an entry of its own: the switch name, a dash, the position.",
        pann_n="> **TIP**\n> For a real two-position toggle look in the joystick column, category `Special For Joystick`: the `(special)` entries give the first position when the toggle closes and the second when it opens.",
        molla="*(spring)* marks positions that only last while you hold them.",
        th=("Key", "Command in the game", "What it does"), th2=("Command in the game", "What it does"), th3=("Command in the game", "Positions"), m="*(spring)*", passi="`0 %` to `100 %` in steps of 25", fig="12_tastiera_en.svg",
        fonti="Sources", fonti_t="- `Input/OV-10D/comandi.lua`, the mod’s command list.\n- `Input/OV-10D/joystick/default.lua`, axes.\n- The DCS World common command list, for the kneeboard and mouse keys."),
}
TASTIERA = [    # (nome in DCS, scritta, larghezza) per riga, tastiera americana senza la riga dei tasti funzione
    [("`", "`", 1)] + [(c, c, 1) for c in "1234567890-="] + [("Back", "Back", 2), (None, "", .6), ("Insert", "Ins", 1.3), ("Home", "Home", 1.3)],
    [("Tab", "Tab", 1.5)] + [(c, c, 1) for c in "QWERTYUIOP[]"] + [("\\", "\\", 1.5), (None, "", .6), ("Delete", "Del", 1.3), ("End", "End", 1.3), (None, "", .6), ("Num-", "Num−", 1.25)],
    [("CapsLock", "Caps", 1.75)] + [(c, c, 1) for c in "ASDFGHJKL;'"] + [("Enter", "Enter", 2.25), (None, "", 3.8), ("Num+", "Num+", 1.25)],
    [("LShift", "LShift", 2.25)] + [(c, c, 1) for c in "ZXCVBNM,./"] + [("RShift", "RShift", 2.75)],
    [("LCtrl", "LCtrl", 1.5), ("LWin", "Win", 1.25), ("LAlt", "LAlt", 1.5), ("Space", "Space", 5.75), ("RAlt", "RAlt", 1.5), (None, "", 2), ("RCtrl", "RCtrl", 1.5)],
]


def disegna_tastiera(cmds, lang):
    k = 0 if lang == "it" else 1
    U, G, W = 83, 7, 1680                                  # 10 unita' = 1 mm a tutta larghezza
    solo, combo = {}, {}
    for v in cmds:
        for t in v["tasti"]:
            p = normale(t).split("+") if not t.startswith("Num") else [t.lower()]
            if len(p) == 1: solo[p[0]] = v["cat"]
            else: combo.setdefault(p[-1], []).append(v["cat"])
    o, y = [], 10
    for riga in TASTIERA:
        x = 5
        for nome, scritta, w in riga:
            if nome:
                n = nome.lower(); c = solo.get(n); larg = w * U - G; q = list(dict.fromkeys(combo.get(n, [])))
                mod = n in MODIFICATORI
                fondo = CATEGORIE[c][2] if c else "#DAD7C9" if mod else "#FFFFFF"
                usato = c or q or mod
                o.append(f'<rect x="{x:.0f}" y="{y}" width="{larg:.0f}" height="96" rx="9" fill="{fondo}" stroke="{"#24282A" if usato else "#CFCCBD"}" stroke-width="{2.2 if usato else 1.6}"/>')
                corpo = 36 if len(scritta) == 1 else 28.6; rientro = 11
                o.append(f'<text x="{x + rientro:.0f}" y="{y + 38}" font-size="{corpo}" fill="{"#FFFFFF" if c else "#24282A" if usato else "#A3A69F"}">{E_(scritta)}</text>')
                for i, cat in enumerate(q):
                    o.append(f'<rect x="{x + 11 + i * 21:.0f}" y="{y + 66}" width="17" height="17" rx="3" fill="{CATEGORIE[cat][2]}" stroke="#FFFFFF" stroke-width="2"/>')
            x += w * U
        y += 103
    y += 34
    usate = [c for c in CATEGORIE if c in {v["cat"] for v in cmds if v["tasti"]}]
    passo = W / 4
    for i, c in enumerate(usate):
        xx, yy = 5 + i % 4 * passo, y + i // 4 * 48
        o.append(f'<rect x="{xx:.0f}" y="{yy}" width="28" height="28" rx="4" fill="{CATEGORIE[c][2]}"/><text x="{xx + 40:.0f}" y="{yy + 25}" font-size="30" fill="#24282A">{E_(CATEGORIE[c][k])}</text>')
    h = y + (len(usate) + 3) // 4 * 48
    (DOC / "img").mkdir(exist_ok=True)
    (DOC / "img" / f"12_tastiera_{lang}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" font-family="Bahnschrift, Segoe UI, sans-serif">' + "".join(o) + "</svg>\n", encoding="utf-8")


def scrivi_tasti(k, comuni, assi):
    """docs/manuale/it/12_tasti.md e en/12_controls.md"""
    ape = lambda t: f"`{t}`"
    pannello = [v for v in k if v["cat"].startswith("Panel:")]; veri = [v for v in k if not v["cat"].startswith("Panel:")]
    for v in veri:
        if v["nome"] not in SPIEGA: avviso("comando senza spiegazione in make_manual.py (SPIEGA):", v["nome"])
        if v["cat"] not in CATEGORIE: avviso("categoria nuova in comandi.lua:", v["cat"]); CATEGORIE[v["cat"]] = (v["cat"], v["cat"], "#5C7263", "", "")
    for n in SPIEGA:
        if n not in {v["nome"] for v in veri}: avviso("comando spiegato in make_manual.py che non c'e' piu':", n)
    per_nome = {v["nome"]: v for v in k + comuni}
    for lang in ("it", "en"):
        i, T = 0 if lang == "it" else 1, TESTO12[lang]
        d = lambda n, tab: tab.get(n, ("", ""))[i]
        o = [f"<!-- Generato da tools/make_manual.py: non modificare a mano. -->\n\n# {T['titolo']}", T["guida"],
             f"> **{'IN BREVE' if i == 0 else 'AT A GLANCE'}**\n" + "\n".join("> - " + s.format(n=len(k), t=sum(bool(v["tasti"]) for v in k)) for s in T["breve"])]
        def tab(testa, righe): o.append("| " + " | ".join(testa) + " |\n" + "|---" * len(testa) + "|\n" + "\n".join("| " + " | ".join(s.replace("|", "\\|") for s in r) + " |" for r in righe))
        sub = [per_nome[n] for n in SUBITO if n in per_nome and per_nome[n]["tasti"]]
        o += [f"## {T['subito']}", T["subito_t"].format(n=len(sub))]
        tab(T["th"], [(" ".join(map(ape, v["tasti"])), v["nome"], d(v["nome"], SPIEGA)) for v in sub])
        disegna_tastiera(k, lang)
        o += [f"## {T['tastiera']}", f"![{T['tastiera_d']}](../img/{T['fig']}){{.larga}}", T["tastiera_t"], f"## {T['cat']}", T["cat_t"]]
        for c in dict.fromkeys(v["cat"] for v in veri):
            r = [v for v in veri if v["cat"] == c and v["tasti"]]
            if r: o.append(f"### {CATEGORIE[c][i]}"); tab(T["th"], [(" ".join(map(ape, v["tasti"])), v["nome"], d(v["nome"], SPIEGA)) for v in r])
        r = [per_nome[n] for n in COMUNI if n in per_nome and per_nome[n]["tasti"]]
        if r: o += [f"## {T['comuni']}", T["comuni_t"]]; tab(T["th"], [(" ".join(map(ape, v["tasti"])), v["nome"], d(v["nome"], COMUNI)) for v in r])
        o += [f"## {T['assi']}", T["assi_t"]]
        for v in assi:
            if v["nome"] not in ASSI: avviso("asse senza spiegazione in make_manual.py (ASSI):", v["nome"])
        tab(T["th2"], [(v["nome"], d(v["nome"], ASSI)) for v in assi])
        o += [f"## {T['senza']}", T["senza_t"]]
        tab(T["th2"], [(v["nome"], d(v["nome"], SPIEGA)) for v in veri if not v["tasti"]])
        o += [f"## {T['pann']}", T["pann_t"], T["molla"], T["pann_n"]]
        for c in dict.fromkeys(v["cat"] for v in pannello):
            p = PANNELLI.get(c) or (c, c, "", ""); o.append(f"### {p[i]}")
            if p[2 + i]: o.append(p[2 + i])
            else: avviso("gruppo di pannelli nuovo in comandi.lua:", c)
            righe = {}
            for v in pannello:
                if v["cat"] != c: continue
                nome, _, pos = v["nome"].rpartition(" - ")
                if not nome: nome, _, pos = v["nome"].partition(": "); nome += ":"      # "ICS transmit select: next": niente trattino, resta il nome che si legge nel gioco
                molla = pos.endswith(" (hold)")
                righe.setdefault(nome, []).append((pos.removesuffix(" (hold)"), molla))
            def pos(l):
                if len(l) <= 9 and any(len(p) == 1 and (p.isalpha() or p in "12345") for p, _m in l): return " · ".join(f"**{p}**" for p, _m in l)      # L, R e le cifre: non sono tasti
                if all(p.endswith(" %") for p, _m in l[:5]) and len(l) > 4: return T["passi"] + "".join(f" · `{p}` {T['m']}" for p, _m in l[5:])
                if len(l) > 9 and not any(m for _p, m in l): return " … ".join(f"**{p}**" if len(p) == 1 else f"`{p}`" for p in (l[0][0], l[-1][0]))
                return " · ".join(f"`{p}`" + (f" {T['m']}" if m else "") for p, m in l)
            tab(T["th3"], [(n, pos(l)) for n, l in righe.items()])
        o += [f"## {T['fonti']}", T["fonti_t"]]
        (DOC / lang).mkdir(exist_ok=True)
        (DOC / lang / ("12_tasti.md" if i == 0 else "12_controls.md")).write_text("\n\n".join(o) + "\n", encoding="utf-8", newline="\n")


# ------------------------------------------------------------------------------------------------ "Trova subito" e indice analitico

TROVA[:] = [
    ("chiave", "Cominciare", "Getting started", [
        ("Installare la mod", "Install the mod", "02", r"install"),
        ("Assegnare assi e comandi", "Assign axes and controls", "02", r"ass(i|e)\b|axes|axis"),
        ("I tasti da sapere subito", "The keys to learn first", "12", r"sapere subito|learn first"),
        ("Trovare un interruttore nell’abitacolo", "Find a switch in the cockpit", "03", None),
        ("Che cosa la mod non simula", "What the mod does not simulate", "01", r"non (c.e|simula|fa)|semplific|not simulat|does not|simplif"),
    ]),
    ("motore", "Accendere e spegnere", "Starting and stopping", [
        ("Avviare i motori", "Start the engines", "05", r"avviament|avvia|start"),
        ("Capire motori, eliche e leve", "Understand engines, props and levers", "04", r"motor|engine"),
        ("Rullare e sterzare", "Taxi and steer", "05", r"rull|taxi"),
        ("Spegnere e parcheggiare", "Shut down and park", "05", r"spegn|arrest|shut"),
    ]),
    ("volo", "Volare", "Flying", [
        ("Decollare", "Take off", "05", r"decoll|take-?off"),
        ("Atterrare", "Land", "05", r"atterr|landing"),
        ("Usare un campo corto", "Use a short field", "05", r"cort|short"),
        ("Volare di notte", "Fly at night", "05", r"notte|night"),
        ("Velocità di decollo e atterraggio", "Take-off and landing speeds", "06", r"decoll|atterr|take-?off|landing"),
        ("Limiti dell’aereo", "Aircraft limits", "06", r"limit"),
        ("Stallo", "Stall", "06", r"stall"),
    ]),
    ("radio", "Parlare e orientarsi", "Radios and navigation", [
        ("Chiamare la torre in UHF", "Call the tower on UHF", "07", r"UHF|ARC-51"),
        ("FM, HF e interfono", "FM, HF and intercom", "07", r"\bFM\b|\bHF\b|interfon|intercom"),
        ("Collegare SRS", "Connect SRS", "07", r"SRS"),
        ("Seguire un TACAN", "Follow a TACAN", "07", r"TACAN"),
    ]),
    ("mira", "Usare le armi", "Using weapons", [
        ("Preparare il pannello armi", "Set up the armament panel", "08", r"pannell|panel"),
        ("Sparare con le mitragliatrici", "Fire the guns", "08", r"mitragl|M60|gun"),
        ("Razzi", "Rockets", "08", r"razz|rocket"),
        ("Bombe", "Bombs", "08", r"bomb"),
        ("Carichi storici", "Historical loadouts", "08", r"storic|histor"),
        ("Chaff e bengala", "Chaff and flares", "08", r"contromis|ALE-39|countermeas"),
    ]),
    ("occhio", "Vedere di notte", "Seeing in the dark", [
        ("Accendere il FLIR", "Switch on the FLIR", "09", r"accen|avvi|switch|start|turn"),
        ("Agganciare un punto", "Lock a point", "09", r"aggan|insegu|lock|track"),
        ("Misurare con il laser", "Range with the laser", "09", r"laser"),
    ]),
    ("cassa", "Trasportare", "Carrying a load", [
        ("Truppe a bordo", "Troops on board", "11", r"trupp|troop|soldat|parac"),
        ("Aprire il portellone", "Open the cargo door", "11", r"portell|cargo door|door"),
    ]),
    ("fuoco", "Qualcosa non va", "Something is wrong", [
        ("Che cosa vuol dire una spia", "What a warning light means", "10", r"spi[ae]|light"),
        ("Incendio", "Fire", "10", r"incend|fuoco|fire"),
        ("Un motore solo", "One engine out", "10", r"un motore|motore solo|avaria.*motor|one engine|single.?engine|engine (fail|out)"),
        ("Guasto elettrico", "Electrical failure", "10", r"elettr|generat|electr"),
        ("Guasto idraulico", "Hydraulic failure", "10", r"idraul|hydraul"),
        ("Lanciarsi", "Eject", "10", r"lanci|eject|bail"),
    ]),
]

VOCI[:] = [
    ("AIM-9 Sidewinder", r"AIM-9", "AIM-9 Sidewinder", r"AIM-9"), ("Aliante, planata", r"planat|efficienza", "Glide", r"\bglid"), ("Altimetro", r"\baltimetr", "Altimeter", r"(?<!radar )\baltimeter"),
    ("Alimentazione, barre elettriche", r"barr[ae] (primaria|secondaria|monitor|batteria|armament)|sbarr", "Electrical buses", r"\bbus(es)?\b"), ("Amperometro", r"amperometr", "Ammeter", r"ammeter"),
    ("AN/AAS-37", r"AAS-37", "AN/AAS-37", r"AAS-37"), ("AN/ALE-39", r"ALE-39", "AN/ALE-39", r"ALE-39"), ("Angolo d’attacco", r"angolo d.attacco|\bAOA\b", "Angle of attack", r"angle of attack|\bAOA\b"),
    ("Appontaggio, portaerei", r"portaere|appontagg", "Aircraft carrier", r"\bcarrier"), ("Atterraggio", r"atterragg", "Landing", r"\blandings?\b(?! gear| light)"), ("Avviamento", r"avviament", "Engine start", r"engine start|start-up|starting"),
    ("Avviamento in volo", r"riaccen|avviamento in volo|AIR START", "Air start", r"air ?start|relight"), ("Bandiera (elica)", r"bandiera", "Feathering", r"feather"), ("Baricentro", r"baricentr", "Centre of gravity", r"cent(re|er) of gravity|\bCG\b"),
    ("Batteria", r"batteri", "Battery", r"batter(y|ies)"), ("BDHI", r"BDHI", "BDHI", r"BDHI"), ("Bengala", r"bengal", "Flares", r"\bflares?\b(?! path)"), ("Blocchi delle eliche", r"blocc\w+ (delle eliche|dell.elica|di passo|d.avviamento)|sui blocchi", "Propeller locks", r"(start|propeller|prop|pitch) locks?"),
    ("Bombe", r"\bbomb[ae]", "Bombs", r"\bbombs?\b"), ("Bussola", r"bussol", "Compass", r"compass"), ("Campo corto", r"camp[oi] cort|pist[ae] cort", "Short field", r"short[- ](field|strip|runway)"), ("Carburante", r"carburant", "Fuel", r"\bfuel\b"),
    ("Carico, vano", r"vano di carico|\bvano\b", "Cargo bay", r"cargo (bay|compartment|hold)"), ("Carichi storici", r"caric\w+ storic", "Historical loadouts", r"historic\w* load"), ("Carrello", r"\bcarrello", "Landing gear", r"landing gear|\bgear\b"),
    ("CBU-55", r"CBU-55", "CBU-55", r"CBU-55"), ("Chaff", r"chaff", "Chaff", r"chaff"), ("Codice laser", r"codice (del )?laser|codice", "Laser code", r"(laser|LRD) code"), ("Contromisure", r"contromisur", "Countermeasures", r"countermeasure"), ("Coppia", r"\bcoppia\b", "Torque", r"torque"),
    ("Danni", r"\bdann[io]", "Damage", r"\bdamage"), ("Decollo", r"\bdecoll", "Take-off", r"take-?off"), ("Depressione del reticolo", r"depression", "Sight depression", r"depression"), ("EGT", r"\bEGT\b", "EGT", r"\bEGT\b"), ("Eliche", r"\belic[ah]", "Propellers", r"propeller|\bprops?\b"),
    ("Espulsione, lancio", r"espuls|\blanciar[st]i|sedil[ei]|\blancio\b(?= .{0,30}sedil)", "Ejection", r"eject"), ("Flap", r"\bflap\b", "Flaps", r"\bflaps?\b"), ("FLIR", r"\bFLIR\b", "FLIR", r"\bFLIR\b"), ("Freni", r"\bfren[oi]\b", "Brakes", r"\bbrakes?\b"),
    ("Freno di parcheggio", r"freno di parchegg", "Parking brake", r"parking brake"), ("Fumo", r"\bfum[oi]\b", "Smoke", r"\bsmoke"), ("Generatori", r"generator", "Generators", r"generator"), ("Ghiaccio", r"ghiacci", "Icing", r"\bic(e|ing)\b"), ("Giri", r"\bgiri\b", "Rpm", r"\brpm\b"),
    ("HF, radio", r"\bHF\b", "HF radio", r"\bHF\b"), ("Idraulico, impianto", r"idraulic", "Hydraulic system", r"hydraulic"), ("Incendio", r"incendi", "Fire (engine, wing)", r"(engine|wing|nacelle) fires?\b|fire (light|warning|handle)|FIRE DET|on fire|catch(es)? fire"), ("Inversione di spinta", r"inversion", "Reverse thrust", r"\brevers"), ("Inverter", r"inver(titor|ter)", "Inverter", r"inverter"), ("Interfono", r"interfon", "Intercom", r"intercom|\bICS\b"),
    ("Laser", r"\blaser\b", "Laser", r"\blaser\b"), ("Leva di condizione", r"lev[ae] di condizione", "Condition lever", r"condition lever"), ("Leva di potenza, manette", r"\bmanett|lev[ae] di potenza", "Power levers, throttles", r"power lever|throttle"), ("Limiti", r"\blimit[ei]\b", "Limits", r"\blimit(s|ation)"), ("Livree", r"livre", "Liveries", r"liver(y|ies)"),
    ("Luci esterne", r"luc[ei] (esterne|di posizione|anticollisione|di formazione)", "Exterior lights", r"(exterior|position|formation|anti-?collision|navigation) lights?"), ("Luci interne", r"luc[ei] (interne|degli strumenti|dei pannelli|di cabina)", "Interior lights", r"(interior|cockpit|instrument|panel|console) light"),
    ("Mk-81, Mk-82", r"Mk[- ]?8[12]", "Mk-81, Mk-82", r"Mk[- ]?8[12]"), ("Mirino", r"\bmirin", "Gunsight", r"gunsight"), ("Mitragliatrici M60C", r"mitraglia|M60", "M60C guns", r"\bM60|machine gun|\bguns\b"), ("Motori", r"\bmotor[ei]\b", "Engines", r"\bengines?\b"), ("Motore solo, volo con un", r"(un|con un|solo) motore( solo)?\b|monomotor", "Single-engine flight", r"(single|one)[- ]engine"),
    ("Notte", r"\bnott", "Night", r"\bnight"), ("Olio", r"\bolio\b", "Oil", r"\boil\b"), ("Ossigeno", r"ossigen", "Oxygen", r"oxygen"), ("Osservatore, posto dell’", r"osservator|posto dietro|posto posteriore", "Observer’s seat", r"observer|rear seat"), ("Pesi", r"\bpes[oi]\b", "Weights", r"\bweights?\b"), ("Pioggia, tergicristallo", r"pioggia|tergicristall", "Rain, wiper", r"\brain|wiper"),
    ("Pitot, riscaldamento del", r"\bpitot", "Pitot heat", r"\bpitot"), ("Porte del tettuccio", r"\bport[ae]\b(?! (la|il|le|i|a|su|gi))|tettucci", "Canopy doors", r"canopy|side door"), ("Portellone di carico", r"portellon", "Cargo door", r"cargo door"), ("Prestazioni", r"prestazion", "Performance", r"performance"), ("Prova delle spie", r"prova (delle )?(spie|luci)", "Lights test", r"light(s)? test|test the (warning )?lights"),
    ("Radar altimetro", r"radar ?altimetr", "Radar altimeter", r"radar altimeter"), ("Radio FM", r"\bFM\b", "FM radio", r"\bFM\b"), ("Radio UHF", r"\bUHF\b", "UHF radio", r"\bUHF\b"), ("Razzi", r"\brazz[oi]", "Rockets", r"\brockets?\b"), ("Rullaggio", r"\brull(agg|ar|a\b)", "Taxiing", r"\btaxi"), ("Salita", r"\bsalita", "Climb", r"\bclimb"),
    ("Serbatoi esterni", r"serbato\w+ (estern|alar|central|sganciabil)", "External tanks", r"(external|drop|wing|cent(re|er)line) (fuel )?tanks?"), ("Sgancio d’emergenza", r"sganci\w* (d.|di )emergenza|STORES EMER|EMER ST", "Emergency jettison", r"jettison|emergency release|STORES EMER"), ("Smorzatore d’imbardata", r"smorzator", "Yaw damper", r"yaw damp"),
    ("Spegnimento", r"spegniment", "Shutdown", r"shut ?down"), ("Spie", r"\bspi[ae]\b", "Warning lights", r"(warning|caution|advisory) (light|lamp)"), ("SRS, SimpleRadio", r"\bSRS\b", "SRS, SimpleRadio", r"\bSRS\b"), ("Stallo", r"\bstall", "Stall", r"\bstall"), ("Sterzo del ruotino", r"\bsterz|ruotin", "Nose wheel steering", r"steer"), ("SUU-11", r"SUU-11", "SUU-11", r"SUU-11"), ("SUU-25", r"SUU-25", "SUU-25", r"SUU-25"),
    ("TACAN", r"\bTACAN\b", "TACAN", r"\bTACAN\b"), ("Kneeboard", r"kneeboard", "Kneeboard", r"kneeboard"), ("TIT", r"\bTIT\b", "TIT", r"\bTIT\b"), ("Torretta del sensore", r"torrett", "Sensor turret", r"turret"), ("Traverso, vento al", r"travers", "Crosswind", r"cross ?wind"), ("Trim", r"\btrim\b", "Trim", r"\btrim"), ("Truppe", r"\btrupp|\bsoldat|paracadut", "Troops", r"\btroops?\b|\bparatroop"), ("Turbolenza", r"turbolenz", "Turbulence", r"turbulen"),
    ("Un motore, velocità minima con", r"\bVMC\b|velocita minima (di controllo|con un)", "Minimum control speed", r"\bVMC\b|minimum (single-engine )?(control )?speed"), ("Velocità di avvicinamento", r"velocita (di|d.)\s?avvicinament", "Approach speed", r"approach speed"), ("Vite", r"\bvite\b", "Spin", r"\bspins?\b"), ("Vibrazioni", r"vibrazion|scuot", "Vibration, buffet", r"vibrat|buffet|shaker"), ("Zuni, LAU-10", r"zuni|LAU-10", "Zuni, LAU-10", r"zuni|LAU-10"),
]

NIENTE_INDICE.update("DOWN AUTO SAFE FIRE DROP READY OPEN CLOSED NORM PRESS TEST CLOSE BOTH LEFT RIGHT NONE PULLED EMERG START RESET TRIP NAVAIR NATOPS FAST SLOW PARK HOLD PUSH HALF NORMAL WIDE NARROW STBY SHUT OFF SLAVED FREE CRANK ABORT RUN".split())


def main():
    global SRC
    a = argparse.ArgumentParser(description="Manuale dell'OV-10D in PDF")
    a.add_argument("--lingua", choices=["it", "en"]); a.add_argument("--capitoli"); a.add_argument("--fonte", help="radice da cui leggere comandi e rendering (di norma il progetto)")
    a.add_argument("--prova"); a.add_argument("--uscita"); a.add_argument("--solo-tasti", action="store_true"); a = a.parse_args()
    if a.fonte: SRC = pathlib.Path(a.fonte).resolve()
    r = Tasti.carica()
    if a.prova: costruisci(a.lingua or "it", None, pathlib.Path(a.uscita or "prova.pdf").resolve(), pathlib.Path(a.prova).resolve()); return
    if r: scrivi_tasti(*r)
    if a.solo_tasti: return
    cap = a.capitoli.split(",") if a.capitoli else None
    for lang in [a.lingua] if a.lingua else ["it", "en"]:
        costruisci(lang, cap, pathlib.Path(a.uscita).resolve() if a.uscita else OUT / (PDF[lang].replace(".pdf", ".bozza.pdf") if cap else PDF[lang]))


if __name__ == "__main__": main()
