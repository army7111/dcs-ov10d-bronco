"""
Grafici del manuale presi dal modello di volo: tutti quelli del capitolo 6 (docs/manuale/img/06_*_it.svg e _en.svg) e lo smorzatore del 4.

    python -X utf8 tools/make_manual_charts.py                        compila l'estrattore, rilegge i dati, ridisegna tutto (mezzo minuto)
    python -X utf8 tools/make_manual_charts.py --solo 06_salita       solo questi
    python -X utf8 tools/make_manual_charts.py --ridisegna            coi dati dell'ultima estrazione: solo per ritoccare il disegno

I numeri non si scrivono a mano: fm/test/charts.cpp li chiede al nucleo (fm/src/ov10_core.h) con le stesse funzioni del banco. Va rilanciato dopo ogni
modifica al modello di volo; poi si confrontano le tabelle dei due capitoli. Restano fissi qui sotto, ognuno con la sua fonte: i punti del manuale vero
(cerchi e quadri; ND = NAVAIR 01-OV10D-1) e le misure prese volando in DCS. Dati e anteprime PNG vanno in fm/obj/grafici, che git ignora.
Servono i Build Tools di Visual Studio, numpy, matplotlib e i caratteri di Windows (Segoe UI, Bahnschrift, Consolas).
"""
import argparse, json, os, pathlib, subprocess, sys
import numpy as np, matplotlib
matplotlib.use("svg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib import font_manager
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedFormatter, FixedLocator, FuncFormatter, ScalarFormatter

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG, WORK = ROOT / "docs/manuale/img", ROOT / "fm/obj/grafici"

# ---------------------------------------------------------------- misure prese volando in DCS (tools/dcs_test), 11 000 lb
DCS_DECOLLO = 814              # ft, flap 20, stacco a 84 KIAS
DCS_ATTERRAGGIO = 736          # ft, flap 40, inversione e freni. Coi soli freni manca una misura col modello di oggi

# ---------------------------------------------------------------- manuale vero (trascrizione: reference/natops_ov10d_performance.md)
PESI = [10, 11, 12, 13, 14, 15]                                       # migliaia di libbre
ND_STALLO = {0: ([84, 92, 99], [91, 100, 109], [65, 76, 86]),         # fig. 4-1, a 10, 12, 14 mila lb: al minimo, al minimo col carrello giu', militare
             20: ([72, 85, 95], [76, 88, 98], [55, 65, 73]),
             40: ([68, 79, 90], None, [48, 59, 67])}                  # flap 40 militare a 14000 lb: 67 dal diagramma 11-49, la tabella stampa 77
ND_STALLO_VIRATA = [84, 90, 119]                                      # fig. 4-1, 10000 lb: 0, 30 e 60 gradi
ND_VMAX = ([259, 261, 254], [0, 10, 20])                              # fig. 11-32, 11-33, 11-34: KTAS, migliaia di ft
ND_SALITA = {10000: [1.3, 2.8, 4.7, 7.4, 11.3], 12000: [1.3, 3.4, 6.2, 10.1, 17.0], 14000: [1.8, 4.6, 8.5, 14.9]}      # fig. 11-17: minuti a 5, 10, 15, 20, 25 mila ft
ND_DECOLLO = {0: [1087, 1350, 1650, 2015, 2430, 2950], 20: [630, 785, 1070, 1443, 1970, 2650]}                         # fig. 11-6 e 11-7
ND_ATTERRAGGIO = {0: [1200, 1315, 1465, 1600, 1750, 1925], 20: [872, 1015, 1173, 1330, 1475, 1622]}                    # fig. 11-56 e 11-57
ND_UN_MOTORE = ([118, 122, 129], [1300, 870, 540])                    # fig. 11-20: KIAS e ft/min a 10, 12, 14 mila lb
ND_CROCIERA = {(10000, 0): [(160, 28.1), (241, 23.1)], (10000, 10000): [(153, 36.1), (207, 30.4)], (10000, 20000): [(136, 44.3), (172, 40.7)],
               (14000, 20000): [(161, 36.3)]}                         # fig. 11-32..34: KCAS, miglia ogni 100 lb
ND_LIMITI = {"pulito": 350, "flap20": 158, "flap40": 130}             # KIAS, 1-59 .. 1-64
ND_FINALE = {20: 101, 40: 82}                                         # KIAS a 12000 lb, fig. 11-57 e 11-59
ND_CROCIERA_12000 = 162                                               # KCAS a 10000 ft, fig. 11-33
UN_MOTORE_MINIMA = 120                                                # KIAS a 12000 lb: 110 a 10000 lb e 5 in piu' ogni 1000 lb, la regola del capitolo

# ---------------------------------------------------------------- dati: compila fm/test/charts.cpp come fa fm/test.ps1 e lo lancia
def extract():
    vswhere = pathlib.Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
    vs = subprocess.run([vswhere, "-latest", "-products", "*", "-property", "installationPath"], capture_output=True, text=True).stdout.strip() if vswhere.exists() else ""
    if not vs: sys.exit("Non trovo Visual Studio Build Tools con il compilatore C++ (vedi docs/COMPILARE.md).")
    exe, src, dst = WORK / "charts.exe", ROOT / "fm/test/charts.cpp", WORK / "dati.json"
    dst.unlink(missing_ok=True)                                       # se qualcosa va storto non restano dati vecchi
    cl = f'cl /nologo /std:c++17 /O2 /W3 /EHsc /D_CRT_SECURE_NO_WARNINGS /Fo"{WORK}\\\\" /Fe"{exe}" "{src}"'
    r = subprocess.run(f'cmd /s /c ""{vs}\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul 2>nul && {cl}"', capture_output=True, text=True, errors="replace")
    if r.returncode: sys.exit(r.stdout + r.stderr)
    subprocess.run([exe, dst], check=True)

D = {}
def pick(key, *head):                                                 # le righe di una tabella che cominciano con questi valori, per colonne
    r = [q for q in D[key] if all(abs(a - b) < 1e-6 for a, b in zip(q, head))]
    if not r: sys.exit(f"dati: nessuna riga {key} {head}")
    return np.array(r).T

# ---------------------------------------------------------------- stile
G, SAND, O, R, A, T = "#34463A", "#ECEAE0", "#D9772B", "#B3261E", "#C98A00", "#24282A"
MUT, GRID, PAN = "#666B64", "#CFCCBE", "#F7F5EE"
S1, S2, S3 = "#8AA691", "#55775F", "#20342A"                          # chiaro -> scuro, per grandezze ordinate (peso, flap)
BH, CO = {"fontfamily": "Bahnschrift"}, {"fontfamily": "Consolas", "fontweight": "bold"}
DASH, DOT = (0, (5, 1.6)), (0, (2, 1.5))

def style():
    for f in ("bahnschrift", "segoeui", "segoeuib", "consolab"): font_manager.fontManager.addfont(os.path.join(os.environ["WINDIR"], "Fonts", f + ".ttf"))
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 12.5, "text.color": T, "axes.edgecolor": MUT, "axes.labelcolor": T, "xtick.color": T, "ytick.color": T,
        "axes.facecolor": PAN, "figure.facecolor": SAND, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.spines.top": False, "axes.spines.right": False,
        "axes.axisbelow": True, "svg.fonttype": "path", "svg.hashsalt": "ov10", "xtick.major.size": 0, "ytick.major.size": 0, "lines.linewidth": 2.4, "lines.solid_capstyle": "round",
        "axes.titlelocation": "left"})

class Fig:
    """figura larga 10 pollici: 12 pt qui = 8 pt sulla pagina A4"""
    def __init__(s, name, lang, h, title, sub):
        s.name, s.lang, s.h, s.f = name, lang, h, plt.figure(figsize=(10, h))
        s.f.patches.append(Rectangle((0, 1 - .075 / h), 1, .075 / h, transform=s.f.transFigure, color=G, lw=0))
        s.f.text(.03, 1 - .22 / h, title, fontsize=21, color=G, va="top", **BH); s.f.text(.03, 1 - .62 / h, sub, fontsize=12.5, color=MUT, va="top")
    def ax(s, x, y, w, h, title=None):                                # pollici
        a = s.f.add_axes([x / 10, y / s.h, w / 10, h / s.h])
        if title: a.set_title(title, fontsize=14, color=G, **BH)
        return a
    def side(s, x, y, w, h, title):                                   # riquadro senza assi, da 0 a 1
        a = s.ax(x, y, w, h); a.axis("off"); a.set_xlim(0, 1); a.set_ylim(0, 1); a.text(0, 1, title, fontsize=14, color=G, va="top", **BH); return a
    def save(s):
        if s.lang == "it":                                            # virgola decimale sugli assi
            s.f.canvas.draw()
            for x in (x for a in s.f.axes if a.axison for x in (a.xaxis, a.yaxis) if isinstance(x.get_major_formatter(), ScalarFormatter)):
                t = x.get_ticklocs(); lim = x.get_view_interval().copy(); names = [q.replace(".", ",") for q in x.get_major_formatter().format_ticks(t)]
                x.set_major_locator(FixedLocator(t)); x.set_major_formatter(FixedFormatter(names)); (x.axes.set_xlim if x is x.axes.xaxis else x.axes.set_ylim)(*lim)
        n = f"{s.name}_{s.lang}"
        s.f.savefig(IMG / f"{n}.svg", facecolor=SAND, metadata={"Date": None, "Creator": None}); s.f.savefig(WORK / f"{n}.png", dpi=110, facecolor=SAND); plt.close(s.f); print(n)

def lab(a, x, y, t, c=T, size=12.5, ha="left", va="center", bg=PAN, **k):       # etichetta con l'alone del colore di fondo
    t = a.text(x, y, t, color=c, fontsize=size, ha=ha, va=va, **k); t.set_path_effects([pe.withStroke(linewidth=3, foreground=bg)]); return t
def real(a, x, y): a.plot(x, y, "o", ms=7.5, mfc=PAN, mec=T, mew=1.6, zorder=6)                  # manuale vero
def real2(a, x, y): a.plot(x, y, "s", ms=7, mfc=PAN, mec=S2, mew=1.6, zorder=6)                  # manuale vero, seconda serie
def dcs(a, x, y): a.plot([x], [y], "D", ms=9, mfc=O, mec=PAN, mew=1.5, zorder=7)
def dot(a, x, y, c=O): a.plot([x], [y], "o", ms=9, color=c, mec=PAN, mew=1.5, zorder=8)

# ---------------------------------------------------------------- i grafici: una funzione per nome di file
class Lang:
    def __init__(s, lang): s.lang = lang
    def __call__(s, it, en): return it if s.lang == "it" else en
    def n(s, v): return (f"{v:,.0f}".replace(",", "\u00a0") if abs(v) >= 9999.5 else f"{v:.0f}") if s.lang == "it" else f"{v:,.0f}"      # come nel testo dei due manuali
    def d(s, v, k=1): return f"{v:.{k}f}".replace(".", "," if s.lang == "it" else ".")
    def thousands(s, axis): axis.set_major_formatter(FuncFormatter(lambda v, _: s.n(v).replace("-", "−")))
    kias = property(lambda s: s("nodi indicati (KIAS)", "knots indicated (KIAS)"))
    weight = property(lambda s: s("peso, migliaia di libbre", "weight, thousands of pounds"))
    height = property(lambda s: s("quota, migliaia di piedi", "altitude, thousands of feet"))
    flaps = property(lambda s: s("flap", "flaps"))

def stallo(L):
    F = Fig("06_stallo", L.lang, 5.4, L("Stallo: dipende da peso, flap e potenza", "Stall: weight, flaps and power all matter"), L("Volo dritto a 1 g, livello del mare. Cerchi: manuale vero.", "Straight flight at 1 g, sea level. Circles: real manual."))
    for i, f in enumerate((0, 20, 40)):
        a = F.ax(.7 + 3.12 * i, .65, 2.85, 3.35); _, w, off, on, gd = pick("stall", f); w = w / 1000
        a.set_ylim(28, 117); a.set_xlim(7.8, 15.2); a.set_xticks([8, 10, 12, 14]); a.set_title(f"FLAP {f}°", fontsize=15, color=G, **BH)
        a.fill_between(w, on, off, color=S1, alpha=.28, lw=0); a.plot(w, off, color=S3); a.plot(w, on, color=S2, ls=DASH)
        if f < 40: a.plot(w, gd, color=S1)
        for q in ND_STALLO[f]:
            if q: real(a, [10, 12, 14], q)
        if i: a.set_yticklabels([])
        else: a.set_ylabel(L.kias)
        if i == 1: a.set_xlabel(L.weight)
        mil = L("potenza\nmilitare", "military\npower")
        if f == 0: lab(a, 8.1, 101, L("minimo,\ncarrello giù", "idle, gear\ndown"), MUT, 12); lab(a, 10.75, 80.6, L("minimo, carrello su", "idle, gear up"), S3, 12, ha="center", bg="#DDE2D6", rotation=21); lab(a, 10.5, 55, mil, S2, 12)
        if f == 20: lab(a, 8.1, 86, L("carrello\ngiù", "gear\ndown"), MUT, 12); lab(a, 11.2, 47, mil, S2, 12)
        if f == 40: lab(a, 8.1, 84, L("al minimo\n(carrello su o giù)", "idle (gear\nup or down)"), S3, 12); lab(a, 11.2, 40, mil, S2, 12)
    F.save()

def stallo_virata(L):
    F = Fig("06_stallo_virata", L.lang, 5.0, L("Più stringi la virata, prima arriva lo stallo", "The harder you pull, the sooner it stalls"), L("Motori al minimo, 10 000 lb, livello del mare.", "Engines at idle, 10,000 lb, sea level."))
    a = F.ax(.8, .75, 6.2, 3.15); _, _, n, s, b = pick("stall_n", 10000, 0)
    a.fill_between(n, s, b, color=S1, alpha=.30, lw=0); a.plot(n, b, color=S2, lw=1.6, ls=DOT); a.plot(n, s, color=S3)
    for f, c in ((20, S2), (40, S1)): _, _, m, v, _ = pick("stall_n", 10000, f); a.plot(m, v, color=c); lab(a, m[-1] + .05, v[-1] - (0 if f == 20 else 5), f"{L.flaps} {f}°")
    real(a, [1, 1 / np.cos(np.pi / 6), 2], ND_STALLO_VIRATA); lab(a, 3.75, 144, L.flaps + " 0°"); lab(a, 2.62, 172, L("zona di scuotimento (buffet)", "buffet zone"), G, 13, rotation=16)
    a.set_xlim(.95, 4.6); a.set_ylim(60, 245); a.set_ylabel(L.kias); a.set_xlabel(L("fattore di carico, g", "load factor, g"))
    b = F.side(7.55, .75, 2.15, 3.15, L("Inclinazione in\nvirata livellata", "Bank in a\nlevel turn"))
    for k, (d, g, v) in enumerate(D["bank"]):
        y = .70 - k * .2; b.add_patch(Rectangle((0, y - .085), 1, .17, fc=PAN, ec="none")); b.text(.06, y, f"{d:.0f}°", fontsize=16, va="center", color=G, **BH)
        b.text(.36, y, L.d(g, 2 if d == 30 else 1) + " g", fontsize=12.5, va="center"); b.text(.96, y, f"{v:.0f}" + L(" nodi", " kt"), fontsize=13, va="center", ha="right", color=O, fontweight="bold")
    F.save()

def inviluppo_g(L):
    F = Fig("06_inviluppo_g", L.lang, 5.6, L("Quanti g, e a quale velocità", "How many g, and at what speed"), L("A sinistra: 10 000 lb, pulito, livello del mare. A destra: il limite cala col peso; le soglie di danno sono una stima.", "Left: 10,000 lb, clean, sea level. Right: the limit drops with weight; the damage thresholds are an estimate."))
    a = F.ax(.7, .65, 5.5, 3.75); _, _, n, s, bf = pick("stall_n", 10000, 0); nn, vv = pick("neg"); k = nn < -.45; nn, vv = nn[k], vv[k]; vne = ND_LIMITI["pulito"]
    a.fill([*s, vne, vne, *vv[::-1], s[0]], [*n, 4.5, -1, *nn[::-1], 1], color=S1, alpha=.35, lw=0); a.plot(s, n, color=S3); a.plot(vv, nn, color=S3)
    a.plot([s[-1], vne, vne, vv[-1]], [4.5, 4.5, -1, -1], color=S3); a.plot([vv[0], s[0]], [nn[0], 1], color=S3, lw=1.2, ls=(0, (2, 2)))
    a.plot(bf, n, color=S2, ls=DOT, lw=1.8); a.plot([np.interp(3.6, n, s), vne], [3.6, 3.6], color=G, lw=1.6, ls=(0, (6, 2))); a.plot([vne, vne], [-1, 4.5], color=R, lw=2.2); a.axhline(0, color=MUT, lw=.9)
    lab(a, 262, 4.78, L("limite simmetrico +4,5 g", "symmetric limit +4.5 g"), ha="center"); lab(a, 343, 3.32, L("tirando e rollando insieme: 3,6 g", "pulling and rolling together: 3.6 g"), size=12, ha="right", bg="#D3DBCD")
    lab(a, 230, -1.33, L("limite negativo −1 g", "negative limit −1 g"), ha="center"); lab(a, 66, 2.9, L("qui l'ala\nstalla", "the wing\nstalls here"))
    lab(a, 203, 2.22, L("scuotimento\nsopra la linea", "buffet above\nthis line"), size=12, bg="#D3DBCD"); a.text(358, 1.75, f"{vne} KIAS", rotation=90, va="center", fontsize=12.5, color=R, fontweight="bold")
    a.set_xlim(50, 372); a.set_ylim(-1.7, 5.2); a.set_yticks(range(-1, 6)); a.set_xlabel(L.kias); a.set_ylabel("g")
    b = F.ax(6.95, .65, 2.8, 3.75); w, lim, bend, tear = pick("g_limit"); w = w / 1000
    b.fill_between(w, 0, lim, color=S1, alpha=.40, lw=0); b.fill_between(w, tear, 10.4, color=R, alpha=.20, lw=0); b.fill_between(w, bend, tear, color=A, alpha=.25, lw=0)
    b.plot(w, lim, color=S3); b.plot(w, bend, color=A); b.plot(w, tear, color=R)
    lab(b, 11.6, 2.2, L("consentito", "allowed"), size=13, ha="center", bg="#D3DBCD"); lab(b, 9.15, 5.55, L("scricchiola", "creaks")); lab(b, 9.15, 8.05, L("l'ala si piega", "wing bends"), bg="#F1E4C0")
    lab(b, 11.95, 9.5, L("l'ala si stacca", "a wing\ncomes off"), R, 13, bg="#EFD0CB", fontweight="bold")
    b.set_xlim(9, w[-1]); b.set_ylim(0, 10.4); b.set_yticks([0, 2, 4, 6, 8, 10]); b.set_xticks([10, 12, 14]); b.set_xlabel(L.weight); F.save()

def velocita_massima(L):
    v = {di: pick("vmax", 10000, di)[2:] for di in (50, 100, 150)}; top = f"{v[50][1][0]:.0f}"
    F = Fig("06_velocita_massima", L.lang, 4.7, L(f"Velocità massima: {top} nodi, meno con i carichi", f"Top speed: {top} knots, and stores cost speed"), L("Volo livellato, potenza militare, 10 000 lb. Velocità vera (KTAS). Cerchi: manuale vero.", "Level flight, military power, 10,000 lb. True airspeed (KTAS). Circles: real manual."))
    a = F.ax(.95, .65, 6.1, 2.95); b = F.side(7.5, .65, 2.2, 2.95, L("Indice di resistenza (DI)", "Drag index (DI)"))
    for k, (di, c, t) in enumerate(((50, S3, L("aereo pulito", "clean aircraft")), (100, S2, L("carico medio", "medium load")), (150, S1, L("carico pesante", "heavy load")))):
        h, q = v[di]; m = h <= 28000; a.plot(q[m], h[m] / 1000, color=c); lab(a, np.interp(13, h / 1000, q) - 2.5, 13, f"DI {di}", ha="right"); y = .70 - k * .27
        b.add_patch(Rectangle((0, y - .115), 1, .23, fc=PAN, ec="none")); b.add_patch(Rectangle((0, y - .115), .03, .23, fc=c, ec="none"))
        b.text(.08, y + .045, f"DI {di}", fontsize=14, va="center", color=G, **BH); b.text(.08, y - .055, t, fontsize=12, va="center", color=MUT); b.text(.97, y + .045, L.d(q[0]), fontsize=15, va="center", ha="right", color=O, fontweight="bold")
    real(a, *ND_VMAX); a.set_xlim(192, 272); a.set_ylim(-.8, 28.5); a.set_xlabel(L("velocità vera, nodi", "true airspeed, knots")); a.set_ylabel(L.height); F.save()

def salita(L):
    F = Fig("06_salita", L.lang, 5.0, L("Salita a potenza militare", "Climb at military power"), L("Aereo pulito, giorno standard, due motori.", "Clean aircraft, standard day, two engines."))
    a, b = F.ax(.8, .65, 4.0, 3.0, L("Rateo migliore, ft/min", "Best rate of climb, ft/min")), F.ax(5.7, .65, 4.0, 3.0, L("Tempo dal livello del mare, minuti", "Time from sea level, minutes"))
    for w, c in ((10000, S1), (12000, S2), (14000, S3)):
        _, h, r, _ = pick("climb", w); a.plot(r, h / 1000, color=c); _, h, t = pick("time", w); m = (t <= 20) & (h <= 25500); b.plot(t[m], h[m] / 1000, color=c); real(b, ND_SALITA[w], [5, 10, 15, 20, 25][:len(ND_SALITA[w])])
    lab(a, 2150, 18.6, L.n(10000) + " lb"); lab(a, 2270, 12.0, L.n(12000), ha="center", rotation=-26); lab(a, 1500, 4.0, L.n(14000), ha="center")
    lab(b, 7.2, 23.4, L.n(10000) + " lb", ha="right"); lab(b, 15.7, 22.4, L.n(12000)); lab(b, 12.6, 16.0, L.n(14000)); lab(b, 19.7, 1.7, L("cerchi: manuale vero", "circles: real manual"), MUT, 12, ha="right")
    a.set_ylim(0, 33); b.set_ylim(0, 27); a.set_xlim(0, 4400); L.thousands(a.xaxis); b.set_xlim(0, 20); a.set_ylabel(L.height); F.save()

def decollo(L):
    F = Fig("06_decollo", L.lang, 5.0, L("Decollo: quanta pista, a che velocità", "Take-off: how much runway, at what speed"), L("Livello del mare, 15 °C, vento nullo, pista asciutta e dura, potenza militare.", "Sea level, 15 °C, no wind, dry hard runway, military power."))
    w, r0, r20, v0, v20, vs, st = pick("takeoff"); w = w / 1000
    a = F.ax(.85, .65, 4.55, 3.0, L("Corsa a terra, piedi", "Ground run, feet")); a.plot(w, r0, color=S3); a.plot(w, r20, color=S2); real(a, PESI, ND_DECOLLO[0]); real2(a, PESI, ND_DECOLLO[20])
    dcs(a, 11, DCS_DECOLLO); t = L.n(DCS_DECOLLO); lab(a, 11.12, 560, L(f"volo in DCS: {t} ft", f"flown in DCS: {t} ft"), O, fontweight="bold"); lab(a, 11.75, 1840, L.flaps + " 0°", S3, 13, ha="right"); lab(a, 13.15, 1260, L.flaps + " 20°", S2, 13)
    a.set_ylim(0, 3200); a.set_xlim(9.8, 15.2); L.thousands(a.yaxis); a.set_xlabel(L.weight); lab(a, 9.95, 2960, L("cerchi e quadri: manuale vero", "circles and squares: real manual"), MUT, 12)
    b = F.ax(6.1, .65, 3.6, 3.0, L("Velocità di stacco, KIAS", "Lift-off speed, KIAS"))
    for v, c in ((v0, S3), (v20, S2), (vs, S1)): b.plot(w, v, color=c, marker="o", ms=5)
    b.plot(w, st, color=R, lw=1.8, ls=DOT); lab(b, 10.9, 55.5, L("stallo, flap 20°, militare", "stall, flaps 20°, military"), R, 12)
    lab(b, 10.0, 105.5, L("normale, flap 0°", "normal, flaps 0°")); lab(b, 11.0, 92.3, L("normale, flap 20°", "normal, flaps 20°"), ha="center", rotation=20); lab(b, 12.7, 84.5, L("corto, flap 20°", "short, flaps 20°"))
    b.set_xlim(9.8, 15.2); b.set_ylim(48, 122); b.set_xlabel(L.weight); F.save()

def atterraggio(L):
    F = Fig("06_atterraggio", L.lang, 5.0, L("Atterraggio: con l'inversione ti fermi molto prima", "Landing: reverse stops you much sooner"), L("Livello del mare, 15 °C, vento nullo, freni e inversione 2 s dopo il contatto (stima).", "Sea level, 15 °C, no wind, brakes and reverse 2 s after touchdown (estimate)."))
    w, r0, r20, brakes, rev = pick("landing")[:5]; w = w / 1000; t = L.n(DCS_ATTERRAGGIO)
    a = F.ax(.85, .65, 4.55, 3.0, L("Corsa a terra, piedi", "Ground run, feet")); a.plot(w, r0, color=S3); a.plot(w, r20, color=S2); real(a, PESI, ND_ATTERRAGGIO[0]); real2(a, PESI, ND_ATTERRAGGIO[20])
    dcs(a, 11, DCS_ATTERRAGGIO); lab(a, 11.15, 560, L(f"volo in DCS, flap 40°: {t} ft", f"flown in DCS, flaps 40°: {t} ft"), O, fontweight="bold"); lab(a, 11.8, 1610, L.flaps + " 0°", S3, 13, ha="right"); lab(a, 13.3, 1130, L.flaps + " 20°", S2, 13)
    a.set_ylim(0, 2400); a.set_xlim(9.8, 15.2); L.thousands(a.yaxis); a.set_xlabel(L.weight); lab(a, 9.95, 2220, L("cerchi e quadri: manuale vero", "circles and squares: real manual"), MUT, 12)
    b = F.ax(6.1, .65, 3.6, 3.0, L("A 11 000 lb, piedi", "At 11,000 lb, feet")); b.axis("off"); b.set_ylim(-.7, 4.1)
    rows = ((L("DCS, flap 40°, inversione e freni", "DCS, flaps 40°, reverse and brakes"), DCS_ATTERRAGGIO, O), (L("banco, flap 20°, inversione e freni", "bench, flaps 20°, reverse and brakes"), r20[1], S2),
            (L("banco, flap 20°, solo freni", "bench, flaps 20°, brakes only"), brakes[1], S2), (L("banco, flap 20°, sola inversione", "bench, flaps 20°, reverse only"), rev[1], S2))
    b.set_xlim(0, 1.2 * max(v for _, v, _ in rows))
    for k, (t, v, c) in enumerate(rows): y = 3.4 - k * 1.13; b.add_patch(Rectangle((0, y - .28), v, .36, fc=c, ec="none")); b.text(0, y + .17, t, fontsize=12, va="bottom"); b.text(v + 30, y - .1, L.n(v), fontsize=13.5, va="center", fontweight="bold")
    F.save()

def un_motore(L):
    F = Fig("06_un_motore", L.lang, 4.8, L("Con un motore solo: 110 nodi, carichi sganciati", "On one engine: 110 knots, and drop the stores"), L("Elica ferma in bandiera, aereo pulito, potenza militare, livello del mare. Cerchi: manuale vero.", "Dead propeller feathered, clean aircraft, military power, sea level. Circles: real manual."))
    a = F.ax(.95, .65, 6.0, 3.05); a.axhline(0, color=T, lw=1.2)
    for w, c in ((10000, S1), (12000, S2), (14000, S3)):
        _, v, r = pick("se_climb", w); vmc = pick("se_pedal", w, 0, 0)[3].min(); k = v >= vmc; a.plot(v[k], r[k], color=c); a.plot(v[k][0], r[k][0], "o", ms=8, color=R, mec=PAN, mew=1.5, zorder=8, clip_on=False); i = r.argmax(); dot(a, v[i], r[i])
        lab(a, 146, np.interp(146, v, r) + 75, L.n(w) + " lb", rotation=-22)
        if w == 10000: a.axvspan(70, vmc, color=R, alpha=.16, lw=0)
    real(a, *ND_UN_MOTORE); a.set_xlim(70, 175); a.set_ylim(-250, 1500); L.thousands(a.yaxis); a.set_xlabel(L.kias); a.set_ylabel(L("salita, ft/min", "climb, ft/min"))
    lab(a, 75.5, 620, L("a 10 000 lb qui\nperdi il controllo", "at 10,000 lb control\nis lost here"), R, 12.5, ha="center", rotation=90, bg="#F0D9D2")
    lab(a, 84, -130, L("rosso: minima di controllo, ali livellate", "red: minimum control speed, wings level"), R, 12); lab(a, 173, 1410, L("arancio: salita migliore", "orange: best climb"), O, 12, ha="right", fontweight="bold")
    b = F.side(7.4, .65, 2.3, 3.05, L("Pedale necessario,\nala inclinata di 5°", "Pedal needed,\nbanked 5°")); _, _, _, v, p = pick("se_pedal", 10000, 0, 5)
    for k, q in enumerate((120, 110, 100, 90)):
        y, u = .76 - k * .2, 100 * np.interp(q, v[::-1], p[::-1]); b.text(0, y, f"{q} KIAS", fontsize=12.5, va="center"); b.add_patch(Rectangle((.42, y - .05), .36, .1, fc=GRID, ec="none"))
        b.add_patch(Rectangle((.42, y - .05), .36 * u / 100, .1, fc=S2, ec="none")); b.text(1, y, f"{u:.0f}%", fontsize=13, ha="right", va="center", fontweight="bold")
    F.save()

def resistenza(L):
    F = Fig("06_resistenza", L.lang, 5.0, L("Resistenza ed efficienza", "Drag and lift-to-drag ratio"), L("Volo livellato, livello del mare, 10 000 lb. Con i flap il carrello è giù.", "Level flight, sea level, 10,000 lb. With flaps, the gear is down."))
    a, b = F.ax(.95, .65, 4.4, 3.0, L("Resistenza, libbre", "Drag, pounds")), F.ax(6.1, .65, 3.6, 3.0, L("Efficienza (portanza / resistenza)", "Lift-to-drag ratio"))
    for f, di, c, ls in ((0, 0, S3, "-"), (0, 100, S2, DASH), (20, 0, S2, "-"), (40, 0, S1, "-")):
        _, _, _, v, d, e = pick("drag", 10000, f, di); a.plot(v, d, color=c, ls=ls); b.plot(v, e, color=c, ls=ls)
        if f == di == 0: i = e.argmax(); dot(b, v[i], e[i]); lab(b, v[i] + 7, e[i] + .35, L.d(e[i]) + L(f" a {v[i]:.0f} nodi", f" at {v[i]:.0f} kt"), O, 13, fontweight="bold")
    lab(a, 196, 1230, L("pulito", "clean")); lab(a, 226, 2830, "DI 150", ha="center"); lab(a, 161, 2230, L("flap 20° e\ncarrello", "flaps 20°\nand gear")); lab(a, 162, 3420, L("flap 40° e carrello", "flaps 40° and gear"))
    lab(b, 200, 7.6, L("pulito", "clean")); lab(b, 232, 3.1, "DI 150", size=12); lab(b, 161, 4.45, L.flaps + " 20°", size=12); lab(b, 161, 2.8, L.flaps + " 40°", size=12)
    for q in (a, b): q.set_xlim(60, 265); q.set_xlabel(L.kias)
    a.set_ylim(0, 3700); L.thousands(a.yaxis); b.set_ylim(0, 12); F.save()

def crociera(L):
    F = Fig("06_crociera", L.lang, 4.8, L("Crociera: in quota e a bassa velocità consumi meno", "Cruise: climb and slow down"), L("Miglia nautiche ogni 100 lb di carburante, due motori, aereo pulito.", "Nautical miles per 100 lb of fuel, two engines, clean aircraft."))
    for j, w in enumerate((10000, 14000)):
        a = F.ax(.8 + 4.65 * j, .65, 4.25, 2.95); a.set_title(L.n(w) + " lb", fontsize=15, color=G, **BH)
        for ft, c in ((0, S1), (10000, S2), (20000, S3)):
            _, _, v, n, _ = pick("range", w, ft); a.plot(v, n, color=c); i = n.argmax(); dot(a, v[i], n[i])
            if (w, ft) in ND_CROCIERA: real(a, *zip(*ND_CROCIERA[w, ft]))
            if ft: lab(a, v[-1] + 4, n[-1], L.n(ft) + " ft", size=12)
            else: lab(a, 185, np.interp(185, v, n) - 3.4, L("livello del mare", "sea level"), size=12, ha="center")
        a.set_xlim(98, 268); a.set_ylim(18, 48); a.set_xlabel(L("velocità calibrata, nodi", "calibrated airspeed, knots"))
        if j: a.set_yticklabels([])
        else: lab(a, 264, 45.8, L("arancio: punto migliore\ncerchi: manuale vero", "orange: best point\ncircles: real manual"), MUT, 12, ha="right")
    F.save()

def velocita(L):
    F = Fig("06_velocita", L.lang, 5.6, L("Le velocità da ricordare", "The speeds to remember"), L("A 12 000 lb, nodi indicati (la crociera in nodi calibrati). Il verde è il campo utile, dallo stallo al limite.", "At 12,000 lb, knots indicated (cruise in knots calibrated). Green is the usable range, from stall to limit."))
    a = F.ax(1.75, .45, 7.95, 4.05); a.set_xlim(55, 362); a.set_ylim(-.12, 4.0); a.set_yticks([]); a.spines["left"].set_visible(False); a.set_xticks(range(75, 351, 25))
    clean = pick("stall", 0, 12000)[2, 0]; vmc = pick("se_pedal", 12000, 0, 0)[3].min(); lim = ND_LIMITI
    rows = ((L("Pulito", "Clean"), clean, lim["pulito"], [(pick("climb", 12000, 0)[3, 0], L("salita\nmigliore", "best\nclimb")), (ND_CROCIERA_12000, L("crociera\n10 000 ft", "cruise\n10,000 ft")), (pick("vmax_ias", 12000)[1, 0], L("massima\nlivellata", "level\nmaximum"))]),
            (L("Flap 20°,\ncarrello giù", "Flaps 20°,\ngear down"), pick("stall", 20, 12000)[4, 0], lim["flap20"], [(ND_FINALE[20], L("finale\nnormale", "normal\nfinal"))]),
            (L("Flap 40°,\ncarrello giù", "Flaps 40°,\ngear down"), pick("stall", 40, 12000)[4, 0], lim["flap40"], [(ND_FINALE[40], L("contatto\ncorto", "short\ntouchdown"))]),
            (L("Un motore,\npulito", "One engine,\nclean"), max(clean, vmc), lim["pulito"], [(UN_MOTORE_MINIMA, L("minima da\nmantenere", "minimum\nto hold"))]))      # sotto: lo stallo al minimo o la minima di controllo, la piu' alta
    for k, (t, lo, hi, pts) in enumerate(rows):
        y = 3.62 - k * .98; a.add_patch(Rectangle((55, y - .17), lo - 55, .34, fc=R, alpha=.22, lw=0)); a.add_patch(Rectangle((lo, y - .17), hi - lo, .34, fc=S2, lw=0)); a.text(52, y, t, ha="right", va="center", fontsize=13.5, color=G, **BH)
        a.plot([hi, hi], [y - .25, y + .25], color=R, lw=4); wide = hi >= 350
        a.text(hi - 5 if wide else hi + 4, y, str(hi), va="center", ha="right" if wide else "left", fontsize=13.5, color="white" if wide else R, fontweight="bold"); a.text(lo - 2, y, f"{lo:.0f}", va="center", ha="right", fontsize=13, color=R, fontweight="bold")
        for v, q in pts:
            a.plot([v], [y], "D", ms=9, color=O, mec="white", mew=1.4, zorder=6); a.text(v, y - .21, f"{v:.0f}", ha="center", va="top", fontsize=13.5, color=O, fontweight="bold"); a.text(v, y - .40, q, ha="center", va="top", fontsize=12, linespacing=.95)
    F.save()

def smorzatore(L):
    F = Fig("04_smorzatore", L.lang, 4.2, L("Smorzatore d'imbardata: la coda smette prima", "Yaw damper: the tail settles sooner"), L("Colpo di pedale di mezzo secondo a 190 nodi. Angolo di derapata, gradi.", "Half-second pedal kick at 190 knots. Sideslip angle, degrees."))
    a = F.ax(.8, .65, 8.9, 2.45); _, t, off = pick("dutch", 0); _, t1, on = pick("dutch", 1); a.plot(t, off, color=S1, lw=2.6); a.plot(t1, on, color=S3, lw=2.6)
    a.axhline(0, color=T, lw=1); a.axvspan(0, .5, color=O, alpha=.25, lw=0); a.set_xlim(0, 7); a.set_xlabel(L("secondi", "seconds")); i = off.argmax()
    lab(a, t[i] + .25, off[i] - .1, "YAW DAMPER OFF", MUT, 13, **CO); lab(a, 4.55, .62 * off[i], "YAW DAMPER ON", S3, 13, **CO); a.plot([4.9, 4.55], [.52 * off[i], .06 * off[i]], color=S3, lw=1.2)
    a.text(.25, .55 * off[i], L("pedale", "pedal"), color=O, fontsize=12.5, fontweight="bold", rotation=90, ha="center", va="center"); F.save()

CHARTS = {"04_smorzatore": smorzatore, "06_stallo": stallo, "06_stallo_virata": stallo_virata, "06_inviluppo_g": inviluppo_g, "06_velocita_massima": velocita_massima, "06_salita": salita, "06_decollo": decollo,
          "06_atterraggio": atterraggio, "06_un_motore": un_motore, "06_resistenza": resistenza, "06_crociera": crociera, "06_velocita": velocita}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Grafici del manuale dal modello di volo"); p.add_argument("--solo", nargs="+", choices=CHARTS, default=list(CHARTS), metavar="NOME"); p.add_argument("--ridisegna", action="store_true"); p = p.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if not p.ridisegna: extract()
    D.update(json.loads((WORK / "dati.json").read_text())); style()
    for name in p.solo:
        for lang in ("it", "en"): CHARTS[name](Lang(lang))
