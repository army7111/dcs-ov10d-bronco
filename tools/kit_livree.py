"""
Kit per dipingere livree: rifa' tutto da zero dalla vernice e dal modello del progetto.

    python -X utf8 tools/kit_livree.py --out CARTELLA [--blender ESEGUIBILE] [--solo passo ...] [--processi N]

CARTELLA/OV-10D_Kit_Livree.zip e' il risultato (si allega a una release, non va in git); CARTELLA/OV-10D_Kit_Livree la stessa cosa aperta; CARTELLA/lavoro i dati
intermedi; CARTELLA/foto le immagini del collaudo. Le immagini della guida si copiano anche in livree/immagini, per la pagina su GitHub.
Passi, nell'ordine (--solo ne rifa' qualcuno usando i dati gia' pronti in lavoro):
    scomponi   blender/scripts/kit_tavole.py in N processi: livelli presi da shade() e livery.py (3-4 minuti)
    geometria  facce e isole UV dal modello
    tavole     i tre PSD, i PNG di partenza, la tavola dei pezzi; misura l'errore contro blender/textures/ov10d_open*_diff.png
    modello    .blend e .glb
    esempio    la livrea di fantasia, fatta coi livelli riletti dai PSD
    guida      immagini dell'aereo a colori con numeri e nomi
    prova      rendering dell'esempio e della vernice normale; .blend aperto da un'altra cartella
    zip        testi, controllo delle parole personali, zip
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "blender/scripts")]
import psd
Image.MAX_IMAGE_PIXELS = None

TAVOLE = (("", "OV10_Paint", "A"), ("_b", "OV10_Paint_B", "B"), ("_c", "OV10_Paint_C", "C"))
NOME = "OV-10D_Kit_Livree"
MIA, ESEMPIO = "La_mia_livrea", "Esempio/Fantasia_OPEN_01"
GRIGIO = np.array((0.430, 0.455, 0.470))               # la tinta della livrea "Grigio uniforme"
SCURO = np.array((0.105, 0.108, 0.105))                # livery.DARK: antiriflesso
LUCE = 1.05                                            # l'usura scolorisce fino a +15%, ma "moltiplica" sa solo scurire: si divide per questo e il resto va nella mimetica
LATO = 4096
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
PASSI = ("scomponi", "geometria", "tavole", "modello", "esempio", "guida", "prova", "zip")
LIVELLI = dict(colore="1 Colore / Base colour", mimetica="2 Mimetica dei Marines / USMC camouflage", mio="3 IL TUO DISEGNO QUI / PAINT HERE", anti="4 Antiriflesso / Anti-glare",
               usura="5 Usura e pannelli / Wear and panel lines", servizio="6 Scritte di servizio / Service stencils", insegne="7 Insegne e numeri / Insignia and numbers",
               protetto="8 Da non dipingere / Do not paint", linee="9 Linee dei pezzi (UV) / UV lines", nomi="10 Nomi dei pezzi / Part names")


# ================================================================== pezzi: nome, colore, numero
PICCOLI, NASCOSTO, FERMO = ("Pezzi piccoli", "Small parts"), ("Nascosto", "Hidden"), ("Da non dipingere", "Do not paint")


def pezzo(nome, n, c, coperto):
    """(italiano, inglese) del pezzo a cui appartiene un'isola. n = normale media, c = centro (s, y, h), coperto = quota protetta"""
    q, sx = ("sx", "left") if c[1] > 0 else ("dx", "right"), c[1] > 0
    fuori = n[1] * (1 if sx else -1) > 0
    if coperto > .6:
        return FERMO
    su, giu, fianco = n[2] > .5, n[2] < -.5, abs(n[1]) > .6
    alto = ("sopra", "top") if n[2] > 0 else ("sotto", "bottom")
    lato = ("fuori", "outer side") if fuori else ("dentro", "inner side")
    if nome == "Fuselage":
        if fianco and abs(c[0] - 3) < 2.5: return (f"Fusoliera, fianco {('sx','dx')[n[1] < 0]}", f"Fuselage, {('left','right')[n[1] < 0]} side")
        if giu: return ("Fusoliera, sotto", "Fuselage, bottom") if c[0] < 6.6 else ("Fusoliera, sotto la coda", "Fuselage, under tail end")
        if su and c[0] < 1.6: return ("Muso, sopra", "Nose, top")
        if su and c[0] > 4.65: return ("Fusoliera, dorso", "Fuselage, spine")
        if c[0] > 3.9 and n[2] > .2: return ("Dietro il tettuccio", "Behind the canopy")
    if nome.startswith("Shoulder"): return (f"Spalla sotto l'ala {q[0]}", f"Shoulder under wing, {q[1]}")
    if nome.startswith("RootFairing"): return (f"Raccordo dell'ala {q[0]}", f"Wing root fairing, {q[1]}")
    if nome.startswith("Sponson"):
        if su or giu: return (f"Sponson {q[0]}, {alto[0]}", f"Sponson {q[1]}, {alto[1]}")
        return (f"Sponson {q[0]}, fianchi", f"Sponson {q[1]}, sides")
    if nome == "CargoDoor":
        if fianco: return (f"Portellone, fianco {('sx','dx')[n[1] < 0]}", f"Cargo door, {('left','right')[n[1] < 0]} side")
        if abs(n[2]) > .5: return (f"Portellone, {alto[0]}", f"Cargo door, {alto[1]}")
    if nome.startswith("Canopy"): return ("Telai del tettuccio", "Canopy frames")
    if nome.startswith("Dorsal"): return ("Gobba sul dorso", "Dorsal hump")
    if nome.startswith("Pylon"): return ("Piloni degli sponson", "Sponson pylons")
    if nome == "Wing":
        a = abs(c[1])
        if a > 6: return (f"Estremità dell'ala {q[0]}", f"Wing tip, {q[1]}")
        if n[0] > .6: return ("Ala, bordo d'attacco", "Wing, leading edge")
        if abs(n[2]) < .5: return NASCOSTO              # coste fra un tratto d'ala e l'altro, longherone dietro
        if a < .3: return (f"Ala centrale, {alto[0]}", f"Wing centre, {alto[1]}")
        k = ("interna", "inboard") if a < 1.8 else ("sulla trave", "over boom") if a < 2.5 else ("media", "middle") if a < 3.9 else ("esterna", "outboard")
        return (f"Ala {q[0]} {k[0]}, {alto[0]}", f"Wing {q[1]} {k[1]}, {alto[1]}")
    if nome.startswith("Flap_"):
        k = ("interno", "inboard") if nome.endswith("in") else ("esterno", "outboard")
        return (f"Flap {q[0]} {k[0]}, {alto[0]}", f"Flap {q[1]} {k[1]}, {alto[1]}")
    if nome in ("Aileron_L", "Aileron_R", "AileronTab_L", "AileronTab_R"): return (f"Alettone {q[0]}, {alto[0]}", f"Aileron {q[1]}, {alto[1]}")
    if nome.startswith("Spoiler"): return ("Diruttori", "Spoilers")
    if nome == "Stabilizer" and abs(n[2]) > .5: return (f"Piano di coda, {alto[0]}", f"Tailplane, {alto[1]}")
    if nome == "Elevator" and abs(n[2]) > .5: return (f"Equilibratore, {alto[0]}", f"Elevator, {alto[1]}")
    if nome in ("WingPylon_L", "WingPylon_R"): return (f"Pilone alare {q[0]}", f"Wing pylon, {q[1]}")
    lato = ("fuori", "outer side") if n[1] * (1 if sx else -1) > 0 else ("dentro", "inner side")
    if nome.startswith("Boom") and max(abs(n[1]), abs(n[2])) > .5:
        k = lato if abs(n[1]) > abs(n[2]) else alto
        return (f"Trave {q[0]}, {k[0]}", f"Boom {q[1]}, {k[1]}")
    if nome in ("Fin_L", "Fin_R") and fianco: return (f"Deriva {q[0]}, {lato[0]}", f"Fin {q[1]}, {lato[1]}")
    if nome.startswith("Rudder") and fianco: return (f"Timone {q[0]}, {lato[0]}", f"Rudder {q[1]}, {lato[1]}")
    if nome.startswith(("Fin_", "Rudder")): return (f"Deriva e timone {q[0]}, bordi", f"Fin and rudder {q[1]}, edges")
    if nome in ("Stabilizer", "Elevator"): return ("Piano di coda, bordi", "Tailplane, edges")
    if nome.startswith("FinFairing"): return (f"Carenatura della deriva {q[0]}", f"Fin fairing, {q[1]}")
    if nome.startswith(("Cowl",)): return (f"Cofano motore {q[0]}", f"Engine cowling, {q[1]}")
    if nome.startswith("Shroud"): return (f"Carenatura dello scarico {q[0]}", f"Exhaust fairing, {q[1]}")
    if nome.startswith(("MainDoor", "GearDoor_L", "GearDoor_R")): return (f"Portelli del carrello {q[0]}", f"Main gear doors, {q[1]}")
    if nome.startswith(("NoseDoor", "GearDoor_nose")): return ("Portelli del carrello anteriore", "Nose gear doors")
    return PICCOLI


def famiglia(it):
    """famiglia di tinte: sinistra rossi e gialli, destra verdi e azzurri, centro viola e blu, il resto neutro"""
    p = it.replace(",", " ").split()
    return 0 if "sx" in p else 1 if "dx" in p else 2


def leggi_geometria(lavoro):
    """facce, isole e pezzi: i pezzi hanno numero (A1, B7...), nomi e colore"""
    g = dict(np.load(lavoro / "geometria.npz"))
    d = g["dim"]
    ini = np.concatenate([[0], np.cumsum(d)])[:-1]
    fi = np.repeat(np.arange(len(d)), d)
    co, uv = g["co"][g["nv"]], g["uv"].astype(float)
    succ = np.arange(len(fi)) + 1
    succ[ini + d - 1] = ini
    N = np.stack([np.bincount(fi, x) for x in np.cross(co, co[succ]).T], 1) / 2
    A = np.linalg.norm(N, axis=1)
    C = np.stack([np.bincount(fi, x) / d for x in co.T], 1)
    g.update(ini=ini, fi=fi, coang=co, uvang=uv, succ=succ, area_uv=np.abs(np.bincount(fi, uv[:, 0] * uv[succ, 1] - uv[succ, 0] * uv[:, 1])) / 2, N=N, A=A, C=C)
    return g


def isole_id(g, k, lato=LATO):
    """immagine (v in alto) col numero dell'isola + 1 di ogni texel"""
    im = Image.new("I", (lato, lato), 0)
    dr = ImageDraw.Draw(im)
    P = np.stack([g["uvang"][:, 0] * lato - .5, (1 - g["uvang"][:, 1]) * lato - .5], 1)
    for f in np.flatnonzero(g["mat"] == k):
        a = g["ini"][f]
        dr.polygon([tuple(p) for p in P[a:a + g["dim"][f]]], fill=int(g["isola"][f]) + 1)
    return np.asarray(im)


def pezzi(g, k, ids, protetto):
    """isola -> pezzo, e l'elenco dei pezzi della tavola k"""
    n = int(g["isola"].max()) + 2
    area = np.bincount(ids.ravel(), minlength=n)
    cop = np.bincount(ids.ravel(), protetto.ravel(), minlength=n) / np.maximum(area, 1)
    m = g["mat"] == k
    isl = g["isola"][m]
    somma = lambda x: np.bincount(isl, x, minlength=n - 1)
    A = np.maximum(somma(g["A"][m]), 1e-12)
    N = np.stack([somma(x) for x in g["N"][m].T], 1) / A[:, None]
    C = np.stack([somma(x * g["A"][m]) for x in g["C"][m].T], 1) / A[:, None]
    C = np.stack([5.0 - C[:, 0], C[:, 1], C[:, 2] + 1.9], 1)
    primo = {}
    for f in np.flatnonzero(m):
        primo.setdefault(int(g["isola"][f]), str(g["nomi"][g["ogg"][f]]))
    nomi = {i: pezzo(o, N[i].tolist(), C[i].tolist(), cop[i + 1]) for i, o in primo.items()}
    tot = {}
    for i, q in nomi.items():
        tot[q] = tot.get(q, 0) + int(area[i + 1])
    speciali = [PICCOLI, NASCOSTO, FERMO]
    ordine = sorted((q for q in tot if q not in speciali), key=lambda q: -tot[q])
    import colorsys
    conta = [k * 14] * 3                                  # tinte diverse anche fra una tavola e l'altra
    archi = ((-.06, .20), (.24, .50), (.54, .86))
    elenco = []
    for i, q in enumerate(ordine):
        j = famiglia(q[0]); x = conta[j]; conta[j] += 1
        h = archi[j][0] + (archi[j][1] - archi[j][0]) * ((x * 0.618) % 1)
        rgb = colorsys.hsv_to_rgb(h % 1, (.80, .50, .66)[x % 3], (.95, 1.0, .72)[(x // 2 + x) % 3])
        elenco.append(dict(numero=f"{TAVOLE[k][2]}{i + 1}", it=q[0], en=q[1], rgb=[int(v * 255) for v in rgb], area=tot[q]))
    for q, c in zip(speciali, ((205, 205, 200), (150, 150, 160), (70, 70, 74))):
        elenco.append(dict(numero="", it=q[0], en=q[1], rgb=list(c), area=tot.get(q, 0)))
    indice = {(p["it"], p["en"]): i for i, p in enumerate(elenco)}
    mappa = np.full(n, -1)
    for i, q in nomi.items():
        mappa[i + 1] = indice[q]
    return elenco, mappa, area


# ================================================================== scritte che stanno dentro un pezzo
def carattere(px):
    f = ImageFont.truetype(FONT, px)
    try: f.set_variation_by_axes([600, 90])
    except OSError: pass
    return f


def posto(mask, righe, massimo, minimo, giri=(0, 90)):
    """il punto della maschera in cui le righe stanno col corpo piu' grande: (x, y, corpo, giro) nel sistema della maschera, o None"""
    H, W = mask.shape
    S = np.zeros((H + 1, W + 1), np.int32)
    S[1:, 1:] = mask.cumsum(0).cumsum(1)
    if not S[-1, -1]:
        return None
    yy, xx = np.nonzero(mask); cy, cx = yy.mean(), xx.mean()
    corpo, largo = massimo, max(carattere(100).getlength(r) for r in righe) / 100
    while corpo >= minimo:
        w0 = int(largo * corpo + corpo * .6)
        h0 = int(len(righe) * corpo * 1.12 + corpo * .25)
        for giro in giri:
            w, h = (w0, h0) if giro == 0 else (h0, w0)
            if w >= W or h >= H: continue
            ok = (S[h:, w:] - S[:-h, w:] - S[h:, :-w] + S[:-h, :-w]) >= w * h * .995
            if ok.any():
                y, x = np.nonzero(ok)
                i = np.argmin((y + h / 2 - cy) ** 2 + (x + w / 2 - cx) ** 2)
                return x[i] + w / 2, y[i] + h / 2, corpo, giro
        corpo *= .88
    return None


def scrivi(im, x, y, righe, corpo, giro, colore=(255, 255, 255, 255), bordo=(15, 15, 18, 255)):
    f = carattere(corpo)
    w = int(max(f.getlength(r) for r in righe) + corpo); h = int(len(righe) * corpo * 1.12 + corpo * .5)
    t = Image.new("RGBA", (w, h), tuple(bordo[:3]) + (0,))
    d = ImageDraw.Draw(t)
    for i, r in enumerate(righe):
        d.text((w / 2, h / 2 + (i - (len(righe) - 1) / 2) * corpo * 1.12), r, font=f, fill=colore, anchor="mm", stroke_width=max(1, round(corpo / 11)), stroke_fill=bordo)
    if giro: t = t.rotate(giro, expand=True)
    im.alpha_composite(t, (max(0, int(x - t.width / 2)), max(0, int(y - t.height / 2))))


def freccia(im, x, y, vx, vy, lungo, testo, colore):
    """freccia da (x, y) nella direzione (vx, vy), col nome in punta"""
    d = ImageDraw.Draw(im)
    n = np.hypot(vx, vy); vx, vy = vx / n, vy / n
    s = lungo * .085
    a, b = x + vx * lungo, y + vy * lungo
    for g, c in ((s * .8, (15, 15, 18, 255)), (0, colore)):
        d.line([(x - vx * g, y - vy * g), (a, b)], fill=c, width=int(2 * g + s * 1.1))
        p = [(a + vx * (s * 3.4 + g * 1.6), b + vy * (s * 3.4 + g * 1.6)), (a - vy * (s * 1.7 + g * 1.4) - vx * g, b + vx * (s * 1.7 + g * 1.4) - vy * g), (a + vy * (s * 1.7 + g * 1.4) - vx * g, b - vx * (s * 1.7 + g * 1.4) - vy * g)]
        d.polygon(p, fill=c)
    if testo: scrivi(im, x + vx * lungo * 1.8, y + vy * lungo * (1.5 if abs(vy) > .5 else 1.8), [testo], int(lungo * .34), 0, colore)


def nomi_tavola(im, g, k, ids, mappa, elenco, area, scala, minimo):
    """scrive su im (RGBA, LATO / scala) numeri, nomi e frecce. scala = texel per pixel"""
    piccolo = 4                                           # i posti si cercano su una tavola 4 volte piu' piccola dell'immagine
    p = scala * piccolo
    idp = ids[p // 2::p, p // 2::p]
    m = g["mat"] == k
    grandi = [i for i in np.argsort(-area) if i > 0 and area[i] > 9000 and mappa[i] >= 0]
    quota = {}
    for i in grandi:
        e = elenco[mappa[i]]
        if e["it"] == PICCOLI[0]: continue
        yy, xx = np.nonzero(idp == i)
        if not len(yy): continue
        y0, x0 = max(yy.min() - 1, 0), max(xx.min() - 1, 0)
        q = np.pad(idp[y0:yy.max() + 2, x0:xx.max() + 2] == i, 1)
        n = e["numero"]
        frecce = area[i] > 30000 and n
        # prima le frecce: un quadrato libero in un'estremita', poi il nome nel posto che resta
        if frecce:
            lung = min(230 / scala, .36 * min((q.any(1).sum(), q.any(0).sum())) * piccolo)
            f = g["isola"][g["fi"]] == i - 1
            U, X = g["uvang"][f], g["coang"][f]
            U0, X0 = U - U.mean(0), X - X.mean(0)
            G = np.linalg.lstsq(X0, U0, rcond=None)[0]                     # spostamento sulla tavola per un metro in x, y, z
            nn = np.abs(g["N"][m & (g["isola"] == i - 1)].sum(0)); nn /= nn.sum()
            avanti = G[0]
            altro, testo = (G[2], "ALTO/UP") if nn[1] > nn[2] else (G[1] * (1 if X[:, 1].mean() > 0 else -1), "FUORI/OUT")
            centro = abs(X[:, 1].mean()) < .1 and nn[2] >= nn[1]
            if centro: altro, testo = G[1], "SX/LEFT"
            S = np.zeros((q.shape[0] + 1, q.shape[1] + 1), np.int32); S[1:, 1:] = q.cumsum(0).cumsum(1)
            for lung in lung * np.array((1, .82, .66, .52, .4, .3)):             # la freccia piu' grande che ci sta
                r = int(lung * 1.15 / piccolo * 2)
                if r >= min(q.shape): continue
                if r <= 4: break
                ok = (S[r:, r:] - S[:-r, r:] - S[r:, :-r] + S[:-r, :-r]) >= r * r * .97
                if not ok.any(): continue
                y, x = np.nonzero(ok)
                j = np.argmax(y if q.shape[0] > q.shape[1] else x)              # in fondo al pezzo
                X1, Y1 = (x[j] + r / 2 - 1 + x0) * piccolo, (y[j] + r / 2 - 1 + y0) * piccolo
                a, b = np.array((avanti[0], -avanti[1])), np.array((altro[0], -altro[1]))
                a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
                o = np.array((X1, Y1)) - (a + b) * lung * .42
                leggibile = lung * .62 * .34 >= 26 / scala                      # sotto questa misura restano i colori: giallo avanti, azzurro alto o fuori
                freccia(im, *o, *a, lung * .62, "AVANTI/FWD" if leggibile else "", (255, 235, 60, 255))
                freccia(im, *o, *b, lung * .62, testo if leggibile else "", (120, 235, 255, 255))
                q = q.copy(); q[y[j]:y[j] + r, x[j]:x[j] + r] = False
                break
        righe = [[f"{n} {e['it']}", e["en"]], [n]] if n else [["NON DIPINGERE", "DO NOT PAINT"] if e["it"] == FERMO[0] else ["NASCOSTO", "HIDDEN"]]
        for t in righe:
            z = posto(q, t, 100 / scala / piccolo, minimo / piccolo) if len(t) > 1 else posto(q, t, 60 / scala / piccolo, minimo * .8 / piccolo, (0,))
            if z:
                scrivi(im, (z[0] - 1 + x0 + .5) * piccolo, (z[1] - 1 + y0 + .5) * piccolo, t, int(z[2] * piccolo), z[3])
                break


# ================================================================== livelli
def u8(a):
    return np.clip(np.rint(np.asarray(a) * 255), 0, 255).astype(np.uint8)


def pieno(rgb, alfa=None):
    return np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8) if alfa is None else alfa])


def tavola(arg):
    lavoro, kit, k = Path(arg[0]), Path(arg[1]), arg[2]
    import livery as lv
    tag, nome, lettera = TAVOLE[k]
    vero = np.asarray(Image.open(ROOT / f"blender/textures/ov10d_open{tag}_diff.png").convert("RGB"))
    img = ident = None
    for f in sorted(lavoro.glob(f"parte_{k}_*.npz")):
        z = np.load(f)
        q, im = z["q"], z["img"]
        if img is None:
            img, ident, quote = np.zeros((LATO * LATO, im.shape[1]), np.float32), np.full(LATO * LATO, -1, np.int16), np.zeros((LATO * LATO, 3), np.float32)
        img[q], ident[q], quote[q] = im, z["ident"], z["quote"]
    # riga 0 = v 0: si capovolge subito, da qui in poi la riga 0 e' in alto
    giu = lambda a: a.reshape((LATO, LATO) + a.shape[1:])[::-1]
    img, usato, quote = giu(img).copy(), giu(ident).copy() >= 0, giu(quote).copy()
    # i pezzi senza misura (interni riuniti dopo la pittura) hanno vero = 0 e protetto = 1
    rid = np.abs(img[:, :, :3] * 255 - vero).max(2)[usato & (img[:, :, 3] < .001)]
    print(f"{nome}: ridipinto contro PNG del progetto, texel non protetti: medio {rid.mean():.2f}, massimo {rid.max():.2f} su 255")
    # margine di 8 texel attorno alle isole, come texture_paint.paint
    pieni, src = usato.copy(), np.arange(LATO * LATO).reshape(LATO, LATO)
    for _ in range(8):
        prima, da = pieni.copy(), src.copy()
        for asse, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = np.roll(prima, d, asse) & ~pieni
            src[m] = np.roll(da, d, asse)[m]; pieni |= m
    bordo = pieni & ~usato
    img[bordo] = img.reshape(-1, img.shape[2])[src[bordo]]
    quote[bordo] = quote.reshape(-1, 3)[src[bordo]]
    aP, aK, W, N, aS, S, aI, I = img[:, :, 3], img[:, :, 7], img[:, :, 8], img[:, :, 9:12], img[:, :, 12], img[:, :, 13:16], img[:, :, 16], img[:, :, 17:20]
    aP = np.where(aP > .996, 1, np.where(aP < .004, 0, aP))
    lib = np.maximum(1 - aP, 1e-3)
    div = lambda a, b: a / np.maximum(b, 1e-3)[:, :, None]
    O = vero / 255.0
    vivo = pieni & (aP < .9)
    usura = np.where(vivo, np.clip(W / lib / LUCE, 0, 1), 1)
    usura8 = u8(usura); Wq = np.maximum(usura8 / 255.0, .02)
    aK8, aS8, aI8, aP8 = (u8(np.where(pieni, a, 0)) for a in (np.where(vivo, aK / lib, 0), np.where(vivo, aS / lib, 0), np.where(vivo, aI / lib, 0), aP))
    K = SCURO * LUCE
    cS, cI = np.clip(div(S, aS), 0, 1), np.clip(div(I, aI), 0, 1)
    aKq, aSq, aIq, aPq = (a[:, :, None] / 255.0 for a in (aK8, aS8, aI8, aP8))
    cP = np.where(aPq > .5, O, np.clip(div(img[:, :, 4:7], aP), 0, 1))
    # la mimetica si ricava all'indietro dalla tavola vera, tolti i livelli che le stanno sopra
    diretta = np.clip(N / lib[:, :, None] / Wq[:, :, None], 0, 1)
    resta = (1 - aPq) * (1 - aIq) * (1 - aSq) * (1 - aKq)
    T = O - aPq * cP
    T = T / np.maximum(1 - aPq, 1e-3) - aIq * cI
    T = T / np.maximum(1 - aIq, 1e-3) - aSq * cS
    T = T / np.maximum(1 - aSq, 1e-3) / Wq[:, :, None] - aKq * K
    T = T / np.maximum(1 - aKq, 1e-3)
    cam = np.where(resta > .15, np.clip(T, 0, 1), diretta)
    # sotto l'antiriflesso: la mimetica che ci sarebbe
    sotto = vivo & (aK > .02)
    if sotto.any():
        p = quote[sotto].astype(float)
        cam[sotto] = np.where(aKq[sotto] > .85, np.clip(lv.camo("Fuselage", 5.0 - p[:, 0], p[:, 1], p[:, 2] + 1.9), 0, 1), cam[sotto])
    colore = np.empty((LATO, LATO, 3), np.uint8); colore[:] = u8(GRIGIO * LUCE)
    grigio3 = lambda a: np.repeat(a[:, :, None], 3, 2)
    anti = np.empty((LATO, LATO, 3), np.uint8); anti[:] = u8(K)
    strati = [dict(nome=LIVELLI["colore"], rgba=pieno(colore)),
              dict(nome=LIVELLI["mimetica"], rgba=pieno(np.where(vivo[:, :, None], u8(cam), 0).astype(np.uint8), np.where(vivo, 255, 0).astype(np.uint8)), acceso=True),
              dict(nome=LIVELLI["mio"], rgba=None),
              dict(nome=LIVELLI["anti"], rgba=pieno(anti * (aK8 > 0)[:, :, None], aK8)),
              dict(nome=LIVELLI["usura"], rgba=pieno(grigio3(usura8)), fusione="mul "),
              dict(nome=LIVELLI["servizio"], rgba=pieno(u8(cS) * (aS8 > 0)[:, :, None], aS8)),
              dict(nome=LIVELLI["insegne"], rgba=pieno(u8(cI) * (aI8 > 0)[:, :, None], aI8)),
              dict(nome=LIVELLI["protetto"], rgba=pieno(u8(cP) * (aP8 > 0)[:, :, None], aP8))]
    # errore: tutti i livelli della vernice accesi contro la tavola vera
    comp = u8(psd.componi(strati, False))
    e = np.abs(comp.astype(int) - vero.astype(int)).max(2)
    conto = dict(tavola=nome, texel_usati=float(usato.mean()), errore_medio=float(e[pieni].mean()), p99_9=float(np.percentile(e[pieni], 99.9)), massimo=int(e[pieni].max()), oltre_4=int((e[pieni] > 4).sum()),
                 ridipinto_medio=float(rid.mean()), protetto=float((aP[usato]).mean()), scuro_medio=float(np.median(usura[vivo])))
    print("ERRORE", json.dumps(conto))
    # pezzi, linee, nomi
    g = leggi_geometria(lavoro)
    ids = isole_id(g, k)
    elenco, mappa, area = pezzi(g, k, ids, aP * usato)
    tinte = np.array([e_["rgb"] for e_ in elenco] + [[255, 255, 255]], np.uint8)
    quale = mappa[ids]
    q_marg = quale.reshape(-1)[src.reshape(-1)].reshape(LATO, LATO)                    # col margine, per le viste 3D
    num = np.array([k * 60 + i for i in range(len(elenco))] + [215])                                        # e una tinta sicura per ogni pezzo, per riconoscerlo nei rendering
    segni = np.stack([num % 6, num // 6 % 6, num // 36], 1).astype(np.uint8) * 50
    for c, t in (("pezzi", tinte), ("segni", segni), ("vera", None)):
        (lavoro / c).mkdir(exist_ok=True)
        Image.fromarray(vero if t is None else t[q_marg]).save(lavoro / c / f"{nome}.png", compress_level=1)
    np.savez_compressed(lavoro / f"mappa_{k}.npz", quote=quote.astype(np.float32), pieni=pieni)
    (lavoro / f"pezzi_{lettera}.json").write_text(json.dumps(elenco, ensure_ascii=False, indent=1), encoding="utf-8")
    linee = Image.new("RGBA", (LATO, LATO), (0, 230, 255, 0))
    d = ImageDraw.Draw(linee)
    P = np.stack([g["uvang"][:, 0] * LATO - .5, (1 - g["uvang"][:, 1]) * LATO - .5], 1)
    lati = {}
    for f in np.flatnonzero(g["mat"] == k):
        a = g["ini"][f]
        for i in range(a, a + g["dim"][f]):
            u, v = tuple(np.rint(P[i] * 16).astype(int)), tuple(np.rint(P[g["succ"][i]] * 16).astype(int))
            c = (u, v) if u < v else (v, u)
            lati[c] = lati.get(c, 0) + 1
    for forte in (False, True):
        for (u, v), n in lati.items():
            if (n == 1) == forte:
                d.line([u[0] / 16, u[1] / 16, v[0] / 16, v[1] / 16], fill=(0, 230, 255, 255) if forte else (0, 230, 255, 70), width=2 if forte else 1)
    nomi = Image.new("RGBA", (LATO, LATO), (15, 15, 18, 0))
    nomi_tavola(nomi, g, k, ids, mappa, elenco, area, 1, 20)
    strati += [dict(nome=LIVELLI["linee"], rgba=np.asarray(linee), acceso=False), dict(nome=LIVELLI["nomi"], rgba=np.asarray(nomi), acceso=False)]
    strati[1]["acceso"] = False                           # si parte dal colore piatto; mimetica e insegne si riaccendono con un clic
    strati[6]["acceso"] = False
    base = u8(psd.componi(strati))
    for c in ("PSD", MIA, "Guida"):
        (kit / c).mkdir(parents=True, exist_ok=True)
    psd.scrivi(kit / f"PSD/{nome}.psd", strati, base)
    Image.fromarray(base).save(kit / MIA / f"{nome}.png", optimize=False, compress_level=9)
    # tavola dei pezzi, a meta' lato
    guida = Image.fromarray(np.where((quale < 0)[:, :, None], 255, tinte[quale])[::2, ::2].astype(np.uint8)).convert("RGBA")
    g2 = np.asarray(guida).copy()
    tratt = (np.add.outer(np.arange(2048), np.arange(2048)) % 24 < 5) & (quale[::2, ::2] == len(elenco) - 1)
    g2[tratt, :3] = 120
    segno = np.asarray(linee)[:, :, 3] == 255
    segno = segno[::2, ::2] | segno[1::2, 1::2]
    g2[segno, :3] = 30
    guida = Image.fromarray(g2)
    nomi_tavola(guida, g, k, ids, mappa, elenco, area, 2, 11)
    guida.convert("RGB").save(kit / f"Guida/tavola_{lettera}_{nome}.jpg", quality=88, subsampling=0, optimize=True)
    # rilettura con Pillow
    composta, letti = psd.leggi(kit / f"PSD/{nome}.psd")
    vuoto = np.zeros((LATO, LATO, 4), np.uint8)
    male = [s["nome"] for s, (n, a) in zip(strati, letti) if not np.array_equal(np.where(a[:, :, 3:] > 0, a, 0), np.where((s["rgba"] if s["rgba"] is not None else vuoto)[:, :, 3:] > 0, s["rgba"] if s["rgba"] is not None else vuoto, 0))]
    tutti = [dict(rgba=a, fusione=s.get("fusione", "norm")) for s, (n, a) in zip(strati[:8], letti)]
    e2 = np.abs(u8(psd.componi(tutti)).astype(int) - vero.astype(int)).max(2)[pieni]
    conto.update(riletto=[n for n, _ in letti] == [s["nome"] for s in strati] and not male and np.array_equal(composta, base), riletto_medio=float(e2.mean()), riletto_massimo=int(e2.max()), pezzi=len(elenco) - 3)
    print("RILETTO", nome, conto["riletto"], male, "errore", conto["riletto_medio"], conto["riletto_massimo"])
    return conto


# ================================================================== esempio
def esempio(arg):
    """livrea di fantasia: si rileggono i livelli del PSD, si riempie "il tuo disegno" e si esporta, come farebbe una persona. Il disegno e' dato in metri
    sull'aereo (mappa della posizione di ogni texel): e' quello che fa il pennello di Blender attraverso le giunture"""
    lavoro, kit, k = Path(arg[0]), Path(arg[1]), arg[2]
    import livery as lv
    nome = TAVOLE[k][1]
    z = np.load(lavoro / f"mappa_{k}.npz")
    m, p = z["pieni"], z["quote"][z["pieni"]].astype(float)
    s, y, h = 5.0 - p[:, 0], p[:, 1], p[:, 2] + 1.9
    ya = np.abs(y)
    CREMA, PETROLIO, ARANCIO = np.array((.80, .77, .68)), np.array((.07, .29, .35)), np.array((.86, .38, .09))
    col, alfa = np.tile(CREMA, (len(s), 1)), np.zeros(len(s))

    def stendi(d, tinta):                                 # d = distanza dal bordo in metri, positiva dentro
        a = np.clip(d / .003 + .5, 0, 1)
        col[:] = col * (1 - a)[:, None] + tinta * a[:, None]
        alfa[:] = np.maximum(alfa, a)
    coda = (h > 2.30) & (s > 8.4)
    stendi(np.where(coda, h - 3.10 - .30 * (s - 10.6), -1), PETROLIO)                         # cima delle derive e piano di coda
    stendi(np.where((ya > 1.7) & (ya < 2.7), .42 - np.abs(s - 8.05), -1), PETROLIO)           # fascia attorno alle travi, coi bordi
    stendi(np.where((ya > 1.7) & (ya < 2.7), .34 - np.abs(s - 8.05), -1), ARANCIO)
    ala = (s > 4.2) & (s < 6.8) & (h > 2.2) & (h < 2.8)
    stendi(np.where(ala, .43 - np.abs(ya - 5.35), -1), PETROLIO)                              # e attorno alle ali
    stendi(np.where(ala, .35 - np.abs(ya - 5.35), -1), ARANCIO)
    stendi(np.where(ya < .6, .02 - s, -1), PETROLIO)                                          # punta del muso
    fianco = np.where(y > 0, 1.0, -1.0)
    for lato in (1, -1):
        q = np.flatnonzero((fianco == lato) & (ya > 2.18) & (s > 8.6) & (h > 2.0))            # solo le facce di fuori
        for t, s0, h0, alto, tinta in (("OPEN", 9.22, 2.31, .20, PETROLIO), ("01", 11.02, 3.62, .40, CREMA)):
            c = np.zeros((len(q), 3))
            lv.text(c, lato * (s[q] - s0), h[q] - h0, t, alto, np.ones(3), stroke=.19)
            a = c[:, :1]
            col[q] = col[q] * (1 - a) + tinta * a; alfa[q] = np.maximum(alfa[q], a[:, 0])
    mio = np.zeros((LATO, LATO, 4), np.uint8)
    mio[m] = np.concatenate([u8(col), u8(alfa)[:, None]], 1)
    mio[mio[:, :, 3] == 0] = 0
    _, letti = psd.leggi(kit / f"PSD/{nome}.psd")
    acceso = {n: a for n, a in letti}
    colore = acceso[LIVELLI["colore"]]; colore[:, :, :3] = u8(CREMA * LUCE)
    strati = [dict(rgba=colore), dict(rgba=mio)] + [dict(rgba=acceso[LIVELLI[n]], fusione="mul " if n == "usura" else "norm") for n in ("anti", "usura", "servizio", "protetto")]
    (kit / ESEMPIO).mkdir(parents=True, exist_ok=True)
    Image.fromarray(u8(psd.componi(strati))).save(kit / ESEMPIO / f"{nome}.png", compress_level=9)


# ================================================================== immagini dell'aereo
SOPRA, SOTTO = (0, 0, -np.pi / 2), (np.pi, 0, np.pi / 2)
VISTE = dict(sinistra=dict(da=(-.75, 40, .55), verso=(-.75, 0, .55), orto=13.6), destra=dict(da=(-.75, -40, .55), verso=(-.75, 0, .55), orto=13.6),
             sopra=dict(da=(-.75, 0, 40), verso=(-.75, 0, 0), gira=SOPRA, orto=13.9), sotto=dict(da=(-.75, 0, -40), verso=(-.75, 0, 0), gira=SOTTO, orto=13.9),
             dietro_sx=dict(da=(-19, 8.5, 6.0), verso=(-1.0, .3, -.15), focale=52), dietro_dx=dict(da=(-19, -8.5, -4.6), verso=(-1.6, -.1, 1.15), focale=43))
MISURE = dict(sinistra=(2000, 820), destra=(2000, 820), sopra=(1500, 1560), sotto=(1500, 1560), dietro_sx=(1900, 1000), dietro_dx=(1900, 1000))
TITOLI = dict(sinistra="LATO SINISTRO / LEFT SIDE", destra="LATO DESTRO / RIGHT SIDE", sopra="DA SOPRA / FROM ABOVE", sotto="DA SOTTO / FROM BELOW",
              dietro_sx="DA DIETRO, IN ALTO / FROM BEHIND, ABOVE", dietro_dx="DA DIETRO, IN BASSO / FROM BEHIND, BELOW")


def lavori_guida(lavoro):
    return [dict(png=str(lavoro / c), piatto=c, larga=MISURE[v][0], alta=MISURE[v][1], viste=[dict(VISTE[v], file=str(lavoro / f"{c}_{v}.png"))]) for c in ("pezzi", "segni") for v in VISTE]


def etichetta(lavoro, v):
    """la vista a colori coi nomi sopra i pezzi che si vedono"""
    im = Image.open(lavoro / f"pezzi_{v}.png").convert("RGBA")
    s = np.asarray(Image.open(lavoro / f"segni_{v}.png").convert("RGB")).astype(int)
    vicino = np.rint(s / 50).astype(int)
    num = np.where((np.abs(s - vicino * 50).max(2) <= 3) & (vicino.max(2) < 6), vicino @ np.array((1, 6, 36)), -1)
    elenchi = [json.loads((lavoro / f"pezzi_{t[2]}.json").read_text(encoding="utf-8")) for t in TAVOLE]
    tinte = np.full((216, 3), 255.0)
    for k, q in enumerate(elenchi):
        for j, e in enumerate(q): tinte[k * 60 + j] = e["rgb"]
    b = np.asarray(im).copy()                             # ombre a meta': le tinte restano quelle della tavola anche da sotto
    b[num >= 0, :3] = b[num >= 0, :3] * .5 + tinte[num[num >= 0]] * .5
    im = Image.fromarray(b)
    n, a = np.unique(num[num >= 0], return_counts=True)
    for i in n[np.argsort(-a)]:
        k, j = divmod(int(i), 60)
        if k > 2 or j >= len(elenchi[k]) or not elenchi[k][j]["numero"]: continue
        e, q = elenchi[k][j], num == i
        for t in ([f"{e['numero']} {e['it']}", e["en"]], [e["numero"]]):
            z = posto(q, t, 30 if len(t) > 1 else 26, 14 if len(t) > 1 else 13, (0, 90) if len(t) > 1 else (0,))
            if z:
                scrivi(im, z[0], z[1], t, int(z[2]), z[3]); break
    d = ImageDraw.Draw(im)
    d.text((16, 12), TITOLI[v], font=carattere(26), fill=(30, 30, 35, 255))
    return im.convert("RGB")


def guida(lavoro, kit, foto):
    v = {n: etichetta(lavoro, n) for n in VISTE}
    def foglio(nomi, in_riga):
        q = [v[n] for n in nomi]
        W, H = (sum(i.width for i in q), max(i.height for i in q)) if in_riga else (max(i.width for i in q), sum(i.height for i in q))
        f, x = Image.new("RGB", (W, H), "white"), 0
        for i in q:
            f.paste(i, (x, 0) if in_riga else (0, x)); x += i.width if in_riga else i.height
        return f
    for nome, nomi, riga in (("aereo_1_fianchi", ("sinistra", "destra"), 0), ("aereo_2_sopra_sotto", ("sopra", "sotto"), 1), ("aereo_3_da_dietro", ("dietro_sx", "dietro_dx"), 0)):
        foglio(nomi, riga).save(kit / f"Guida/{nome}.jpg", quality=88, subsampling=0, optimize=True)
    # copia leggera per la pagina su GitHub
    dove = ROOT / "livree/immagini"; dove.mkdir(parents=True, exist_ok=True)
    for f in (kit / "Guida").glob("*.jpg"):
        im = Image.open(f)
        im.save(dove / f.name, quality=70, subsampling=0 if f.name.startswith("tavola") else 2, optimize=True, progressive=True)


PROVE = [dict(da=(11.5, 11.0, 4.2), verso=(-.7, 0, .7), focale=43), dict(da=(-15.5, 9.5, 4.8), verso=(-1.0, 0, .7), focale=45),
         dict(da=(-.7, -19.0, 1.6), verso=(-.7, 0, .8), focale=46), dict(da=(9.5, -9.5, -6.5), verso=(-.7, 0, .6), focale=38)]


# ================================================================== passi
def lancia(blender, script, *a, apri=None):
    base = [blender, "-b"] + ([str(ROOT / "blender" / apri)] if apri else ["--factory-startup"])
    amb = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    return subprocess.Popen(base + ["--python-exit-code", "3", "--python", str(ROOT / "blender/scripts" / script), "--", *map(str, a)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=amb)


def aspetta(processi):
    for p in processi:
        t = p.communicate()[0]
        print("\n".join(r for r in t.splitlines() if r.startswith(("KIT", "ATTENZIONE", "Error", "Traceback")) or "Error:" in r))
        if p.returncode:
            sys.exit(f"Blender si e' fermato ({p.returncode}):\n{t[-3000:]}")


def ripulisci(blend, out):
    """Blender scrive nella testata del file il percorso in cui lo ha salvato: si copre con zeri, della stessa lunghezza"""
    b = blend.read_bytes(); n = 0
    for p in {str(out), str(out).replace("\\", "/")}:
        i = b.find(p.encode())
        while i >= 0:
            j = b.index(b"\0", i); b = b[:i] + b"\0" * (j - i) + b[j:]; n += 1
            i = b.find(p.encode())
    blend.write_bytes(b)
    print(f"KIT percorsi coperti nel .blend: {n}")


def impacchetta(out, kit):
    import parole
    testi = ROOT / "livree"
    (kit / "LEGGIMI.txt").write_text((testi / "LEGGIMI.txt").read_text(encoding="utf-8"), encoding="utf-8", newline="\r\n")
    shutil.copyfile(testi / "description.lua", kit / "description.lua")
    shutil.copyfile(ROOT / "LICENSES/CC-BY-NC-SA-4.0.txt", kit / "LICENZA_CC-BY-NC-SA-4.0.txt")
    vietate, file = parole.carica(), sorted(f for f in kit.rglob("*") if f.is_file())
    for f in file:
        t = parole.cerca(f.read_bytes(), vietate)
        if t: sys.exit(f"{f}: contiene {', '.join(t)}")
    z = out / (NOME + ".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as q:
        for f in file:
            q.write(f, f"{NOME}/{f.relative_to(kit).as_posix()}")
    with zipfile.ZipFile(z) as q:
        if q.testzip(): sys.exit("zip rovinato")
        for i in q.infolist(): print(f"  {i.file_size / 1e6:8.1f} MB  {i.compress_size / 1e6:6.1f} nello zip  {i.filename}")
    print(f"{z}: {z.stat().st_size / 1e6:.1f} MB, nessuna parola personale in {len(file)} file")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--blender", default=os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"))
    ap.add_argument("--solo", nargs="+", choices=PASSI, default=PASSI)
    ap.add_argument("--processi", type=int, default=10)
    o = ap.parse_args()
    out = o.out.resolve(); lavoro, kit, foto = out / "lavoro", out / NOME, out / "foto"
    for c in (lavoro, kit, foto):
        c.mkdir(parents=True, exist_ok=True)
    if "scomponi" in o.solo:
        for f in lavoro.glob("parte_*.npz"): f.unlink()
        aspetta([lancia(o.blender, "kit_tavole.py", lavoro, i, o.processi, apri="ov10d_exterior.blend") for i in range(o.processi)])
    if "geometria" in o.solo:
        aspetta([lancia(o.blender, "kit_modello.py", "geometria", lavoro, apri="ov10d_exterior.blend")])
    if "tavole" in o.solo:
        with ProcessPoolExecutor(3) as ex:
            conti = list(ex.map(tavola, [(str(lavoro), str(kit), k) for k in range(3)]))
        (lavoro / "errori.json").write_text(json.dumps(conti, indent=1), encoding="utf-8")
        if not all(c["riletto"] for c in conti): sys.exit("I PSD riletti non sono uguali a quelli scritti")
    if "modello" in o.solo:
        aspetta([lancia(o.blender, "kit_modello.py", "costruisci", lavoro, kit, kit / MIA)])
        ripulisci(kit / "Blender/OV-10D_livrea.blend", out)
    if "esempio" in o.solo:
        with ProcessPoolExecutor(3) as ex:
            list(ex.map(esempio, [(str(lavoro), str(kit), k) for k in range(3)]))
    if "guida" in o.solo:
        (lavoro / "guida.json").write_text(json.dumps(lavori_guida(lavoro)), encoding="utf-8")
        aspetta([lancia(o.blender, "kit_modello.py", "rendi", lavoro, lavoro / "guida.json")])
        guida(lavoro, kit, foto)
    if "prova" in o.solo:
        lav = [dict(png=str(c), larga=1500, alta=850, campioni=32, viste=[dict(v, file=str(lavoro / f"prova_{n}_{i + 1}.png")) for i, v in enumerate(PROVE)])
               for n, c in (("esempio", kit / ESEMPIO), ("originale", lavoro / "vera"), ("partenza", kit / MIA))]
        lav[2]["viste"] = lav[2]["viste"][:1]
        (lavoro / "prova.json").write_text(json.dumps(lav), encoding="utf-8")
        aspetta([lancia(o.blender, "kit_modello.py", "rendi", lavoro, lavoro / "prova.json")])
        for f in lavoro.glob("prova_*.png"):
            Image.open(f).convert("RGB").save(foto / (f.stem + ".jpg"), quality=88)
        shutil.copyfile(foto / "prova_esempio_1.jpg", ROOT / "livree/immagini/esempio.jpg")
        with tempfile.TemporaryDirectory(dir=lavoro) as t:                                 # il kit spostato altrove: le immagini si devono trovare lo stesso
            for c in ("Blender", MIA):
                shutil.copytree(kit / c, Path(t) / "altra cartella" / c)
            aspetta([lancia(o.blender, "kit_modello.py", "controlla", Path(t) / "altra cartella")])
    if "zip" in o.solo:
        impacchetta(out, kit)


if __name__ == "__main__":
    main()
