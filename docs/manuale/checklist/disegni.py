"""Disegni delle checklist A5: SVG larghi 1000 unita', scritti a mano da noi. Ogni funzione riceve t(italiano, inglese) e restituisce (altezza, contenuto).

I colori sono quelli di REGOLE.md. Le proporzioni dell'aereo vengono dalle misure del nostro modello (apertura 12.2 m, travi a 2.4 m dall'asse).
"""
from math import cos, radians, sin
from pathlib import Path

VERDE, VERDE2, VERDE3, SABBIA, SABBIA2, RIGA = "#34463A", "#5C7263", "#A9B7AC", "#ECEAE0", "#F8F7F2", "#CFCCBD"
ARANCIO, ROSSO, AMBRA, INK, TENUE, CIELO = "#D9772B", "#B3261E", "#C98A00", "#24282A", "#5B615E", "#DCE6E6"


def T(x, y, s, size=28, a="middle", col=INK, w=600, font="Bahnschrift", rot=None):
    r = f' transform="rotate({rot} {x} {y})"' if rot else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" font-weight="{w}" fill="{col}" text-anchor="{a}"{r}>{s}</text>'


def L(pts, col=INK, w=3, dash=None, fill="none", close=False):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + (" Z" if close else "")
    return f'<path d="{d}" fill="{fill}" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"


def P(d, col=INK, w=3, fill="none", dash=None):
    return f'<path d="{d}" fill="{fill}" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"


def R(x, y, w, h, fill, r=0, col="none", sw=0):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{col}" stroke-width="{sw}"/>'


def C(x, y, r, fill="none", col="none", w=0, dash=None):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{col}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"


def freccia(x1, y1, x2, y2, col=ARANCIO, w=6, testa=18):
    d = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
    ux, uy = (x2 - x1) / d, (y2 - y1) / d
    bx, by = x2 - ux * testa, y2 - uy * testa
    return L([(x1, y1), (bx, by)], col, w) + L([(x2, y2), (bx - uy * testa * .55, by + ux * testa * .55), (bx + uy * testa * .55, by - ux * testa * .55)], col, 1, fill=col, close=True)


def G(s, x, y, k=1.0, rot=0):
    return f'<g transform="translate({x} {y}) rotate({rot}) scale({k})">{s}</g>'


def foto(nome, dim, x, y, w, h, taglio=None, r=8):
    """fotografia nostra (docs/manuale/img, fatta da tools/make_manual_figures.py), grande dim; taglio = x, y, larghezza, altezza del pezzo da mostrare"""
    uri = (Path(__file__).resolve().parent.parent / "img" / nome).as_uri()
    a = taglio or (0, 0, *dim)
    q = f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{a[0]} {a[1]} {a[2]} {a[3]}" preserveAspectRatio="xMidYMid slice"><image href="{uri}" width="{dim[0]}" height="{dim[1]}"/></svg>'
    return q + R(x, y, w, h, "none", 0, INK, 3)


def num(x, y, n, r=22, col=ARANCIO):
    return C(x, y, r, col) + T(x, y + r * .42, n, r * 1.25, col="#fff", w=700)


# ------------------------------------------------------------ l'aereo: 1 unita' = 10 cm
def pianta(col=VERDE, bordo="none", sw=0):
    """vista dall'alto, muso verso -y"""
    s = f'fill="{col}" stroke="{bordo}" stroke-width="{sw}"'
    q = f'<path {s} d="M-61 -9 L61 -9 L61 11 L-61 11 Z"/>'
    q += "".join(f'<path {s} d="M{x-3} 66 L{x-3.5} -14 Q{x-3.5} -30 {x} -31 Q{x+3.5} -30 {x+3.5} -14 L{x+3} 66 Z"/>' for x in (-24, 24))
    q += f'<path {s} d="M-24 55 L24 55 L24 67 L-24 67 Z"/>'
    q += f'<path {s} d="M0 -74 Q6 -70 6.5 -52 L7 8 Q5 24 0 27 Q-5 24 -7 8 L-6.5 -52 Q-6 -70 0 -74 Z"/>'
    return q + "".join(f'<path d="M{x-13} -32 L{x+13} -32" stroke="{col}" stroke-width="1.8"/>' for x in (-24, 24))


def fronte(col=VERDE, eliche=True):
    """vista da davanti: 0 = quota dell'asse della fusoliera"""
    q = f'<path fill="{col}" d="M-61 -13 L61 -13 L61 -10.2 L-61 -10.2 Z"/>'
    for x in (-24, 24):
        q += f'<circle cx="{x}" cy="-10" r="5" fill="{col}"/><path d="M{x-.9} -12 L{x-.9} -34 L{x+.9} -34 L{x+.9} -12 Z" fill="{col}"/>'
        if eliche: q += f'<circle cx="{x}" cy="-10" r="13" fill="none" stroke="{col}" stroke-width=".7" stroke-dasharray="2 1.6"/>'
    q += f'<path fill="{col}" d="M-25 -35 L25 -35 L25 -33.2 L-25 -33.2 Z"/>'
    q += f'<path fill="{col}" d="M0 -16 Q8 -15 8 -2 Q8 9 0 9.5 Q-8 9 -8 -2 Q-8 -15 0 -16 Z"/>'
    q += f'<path fill="{col}" d="M-6 1 L-15.5 6 L-15 8.4 L-5 7.5 Z M6 1 L15.5 6 L15 8.4 L5 7.5 Z"/>'
    return q


def fianco(col=VERDE, carrello=False):
    """vista di lato, muso a sinistra; 0,0 = sotto l'ala"""
    q = f'<path fill="{col}" d="M-74 1 Q-72 -5 -58 -8 Q-50 -19 -36 -20 L-12 -20 Q8 -20 20 -8 Q26 -2 22 1 Q10 8 -10 9 L-55 9 Q-72 8 -74 1 Z"/>'
    q += f'<path fill="{col}" d="M-31 -14 Q-30 -19 -14 -20 L66 -14 L66 -8 L-14 -7 Q-30 -9 -31 -14 Z"/><path fill="{col}" d="M42 -13 L58 -38 L72 -38 L67 -10 Z"/>'
    q += f'<path d="M-32 -26 L-32 -1" stroke="{col}" stroke-width="1.8"/><path fill="{SABBIA}" opacity=".55" d="M-55 -8.5 Q-48 -17.5 -36 -18 L-27 -18 L-27 -8 Z"/>'
    q += f'<circle cx="-68" cy="7" r="4" fill="{col}"/>'
    if carrello:
        q += f'<path d="M-50 8 L-50 18 M-4 -6 L2 17" stroke="{col}" stroke-width="2.4"/><circle cx="-50" cy="19" r="4" fill="{INK}"/><circle cx="2" cy="18" r="5.2" fill="{INK}"/>'
    return q


# ------------------------------------------------------------ avviamento e terra
def avviamento(t):
    x = lambda g: 60 + 880 * g / 70
    s = R(60, 74, 880, 34, SABBIA2, 17, VERDE, 3) + R(60, 74, x(65) - 60, 34, VERDE2, 17) + R(x(10), 74, 5, 34, "#fff") + R(x(50), 74, 5, 34, "#fff")
    s += T(60, 58, t("giri", "rpm"), 26, "start", TENUE)
    for g, a, b in ((10, "10 %", t("leva di condizione", "condition lever")), (50, "50 %", t("motorino staccato", "starter drops out")), (65, "65 %", t("minimo", "idle"))):
        s += T(x(g), 58, a, 32, col=ARANCIO, w=700) + L([(x(g), 112), (x(g), 128)], ARANCIO, 4)
        s += T(x(g) - (20 if g == 65 else 0), 156, b, 27)
    return 170, s


def sterzo(t):
    s = R(0, 0, 1000, 200, "#D9D7CB", 10) + L([(30, 100), (970, 100)], "#fff", 6, "46 30")
    s += P("M150 100 C 380 100 420 100 560 60 S 760 26 850 26", ARANCIO, 6, dash="4 16")
    s += G(pianta(VERDE), 190, 100, 1.05, 90) + G(pianta(VERDE2), 610, 52, .8, 74)
    s += T(390, 178, t("dritto: minimo 65 %", "straight: idle 65 %"), 27) + T(790, 146, t("pedali", "pedals"), 27, col=ARANCIO)
    return 200, s


def trim(t):
    s = ""
    for i, (a, b) in enumerate(((t("Trim: ½ a picchiare", "Trim: ½ nose down"), ""), (t("Flap 0", "Flaps 0"), "UP"), (t("Flap 20", "Flaps 20"), "T/O"))):
        x = (30, 390, 690)[i]
        s += foto("a5_trim.jpg", (1440, 480), x, 46, 280, 280, (480 * i, 0, 480, 480))
        s += T(x + 140, 32, a, 30, col=VERDE) + (T(x + 140, 356, t("leva ", "lever ") + b, 26, col=TENUE) if b else T(x + 140, 356, "ELEV TRIM", 24, col=TENUE, font="Consolas"))
    return 366, s


# ------------------------------------------------------------ decollo e crociera
def _suolo(y, x0=0, x1=1000):
    return R(x0, y, x1 - x0, 14, "#8D8F87") + L([(x0 + 20, y + 7), (x1 - 20, y + 7)], "#fff", 3, "34 24")


def decollo(t):
    s = R(0, 0, 1000, 256, CIELO, 10) + _suolo(222, 0, 620) + R(620, 222, 380, 14, "#8FA37F")
    s += P("M90 205 L430 205 C 560 200 700 130 930 60", ARANCIO, 4, dash="4 14")
    for x, y, r, c in ((110, 196, 0, 1), (420, 192, 7, 1), (660, 142, 13, 1), (905, 62, 13, 0)):
        s += G(f'<g transform="scale(-1 1)">{fianco(VERDE, c)}</g>', x, y, .92, -r)
    for x, y, n, a in ((110, 250, 1, ""), (420, 250, 2, ""), (560, 60, 3, ""), (790, 40, 4, "")): s += num(x, y - 118 if n < 3 else y, n, 20)
    s += T(142, 140, t("piena potenza", "full power"), 27, "start") + T(452, 140, t("tira", "rotate"), 27, "start")
    s += T(536, 69, t("carrello su", "gear up"), 27, "end")
    s += T(766, 49, "110 kt: flap UP" if t(1, 0) else "110 kt: flaps UP", 27, "end")
    return 256, s


def carburante(t):
    s = T(500, 34, t("Carburante interno: 1622 lb", "Internal fuel: 1622 lb"), 30, col=VERDE)
    s += R(60, 62, 880, 46, SABBIA2, 8, VERDE, 3) + R(63, 65, 874, 40, VERDE2, 6)
    x = lambda lb: 63 + 874 * lb / 1622
    s += R(63, 65, x(220) - 63, 40, AMBRA, 6) + R(63, 65, x(50) - 63, 40, ROSSO, 6)
    s += L([(x(220), 110), (x(220), 128)], AMBRA, 4) + T(x(220) + 14, 142, "220 lb  FUEL LOW", 27, "start", INK, 700) + L([(x(50), 110), (x(50), 160), (x(50) + 20, 172)], ROSSO, 4) + T(x(50) + 32, 182, "50 lb  FUEL FEED", 27, "start", ROSSO, 700)
    s += T(937, 142, t("al regime continuo: circa 1 h 30", "at continuous power: about 1 h 30"), 27, "end", TENUE)
    return 196, s


# ------------------------------------------------------------ atterraggio
def circuito(t):
    s = R(0, 0, 1000, 560, "#DDE3D3", 12)
    s += R(270, 420, 460, 46, "#7E817B", 4) + L([(300, 443), (700, 443)], "#fff", 4, "30 20") + T(500, 502, t("pista", "runway"), 26, col=TENUE)
    # iniziale da sinistra lungo la pista, apertura a sinistra, sottovento, base, finale
    s += P("M40 443 L640 443 C 900 443 900 120 640 120 L 300 120 C 90 120 90 300 90 330 C 90 420 160 443 262 443", ARANCIO, 6, dash="16 12")
    s += G(pianta(VERDE), 150, 443, .62, 90).replace("translate(150 443)", "translate(196 443)") + G(pianta(VERDE), 804, 190, .62, -48) + G(pianta(VERDE), 480, 120, .62, -90) + G(pianta(VERDE), 97, 270, .62, 187)
    s += num(330, 398, 1) + T(364, 408, t("iniziale 160-200 kt", "initial 160-200 kt"), 29, "start")
    s += num(880, 284, 2) + T(795, 280, t("apertura 45-60°,", "break 45-60°,"), 29, "end") + T(795, 314, t("manette FLIGHT IDLE", "power FLIGHT IDLE"), 27, "end")
    s += num(700, 62, 3) + T(664, 72, t("sotto 158 kt: carrello, flap 20", "below 158 kt: gear, flaps 20"), 29, "end")
    s += num(312, 186, 4) + T(346, 196, t("sottovento 120 kt", "downwind 120 kt"), 29, "start") + T(346, 230, t("sotto 130 kt: flap 40", "below 130 kt: flaps 40"), 27, "start")
    s += num(166, 320, 5) + T(200, 330, t("finale: 1000 ft dritti", "final: 1000 ft straight"), 29, "start") + T(200, 364, t("velocità dalla tabella", "speed from the table"), 27, "start")
    return 520, s


def indicatore(t):
    s = T(500, 32, t("Indicatore d'avvicinamento, a carrello giù", "Approach indexer, gear down"), 28, col=VERDE)
    for i, (a, b) in enumerate(((t("LENTO", "SLOW"), t("più potenza", "add power")), (t("GIUSTO", "ON SPEED"), t("tieni così", "hold it")), (t("VELOCE", "FAST"), t("meno potenza", "less power")))):
        x = 30 + 325 * i
        s += foto("a5_indicatore.jpg", (720, 640), x, 50, 78, 208, (240 * i, 0, 240, 640))
        s += T(x + 94, 148, a, 30, "start", INK, 700) + T(x + 94, 184, b, 27, "start")
    return 264, s


def riattaccata(t):
    s = R(0, 0, 1000, 210, CIELO, 10) + _suolo(184, 420, 1000)
    s += P("M40 30 C 250 110 380 140 480 136 C 640 128 800 80 960 28", ARANCIO, 5, dash="6 14")
    s += G(f'<g transform="scale(-1 1)">{fianco(VERDE, True)}</g>', 180, 80, .8, 14) + G(f'<g transform="scale(-1 1)">{fianco(VERDE, True)}</g>', 505, 130, .8, -4) + G(f'<g transform="scale(-1 1)">{fianco(VERDE)}</g>', 850, 60, .8, -16)
    s += T(505, 80, "MILITARY", 28, font="Consolas", w=700) + T(700, 40, t("carrello su", "gear up"), 27) + T(930, 140, "110 kt", 27, "end", ARANCIO, 700) + T(930, 168, t("flap UP", "flaps UP"), 26, "end")
    return 210, s


# ------------------------------------------------------------ limiti
def anemometro(t):
    x = lambda v: 40 + 920 * v / 360
    s = R(x(0), 70, 920, 40, SABBIA2, 6, VERDE, 3)
    s += R(x(0), 73, x(130) - x(0), 16, "#fff") + R(x(68), 71, x(350) - x(68), 38, VERDE3) + R(x(68), 73, x(130) - x(68), 34, VERDE2)
    s += R(x(130), 73, x(158) - x(130), 34, AMBRA) + R(x(350) - 3, 58, 7, 64, ROSSO)
    for v in range(0, 351, 50): s += L([(x(v), 112), (x(v), 122)], INK, 3) + T(x(v), 150, v, 26)
    for v, a, dx in ((130, "flap 40" if t(1, 0) else "flaps 40", -8), (158, t("carrello, flap 20", "gear, flaps 20"), 8)):
        s += L([(x(v), 70), (x(v), 52)], ARANCIO, 4) + T(x(v) + dx, 42, f"{v}: {a}", 28, "start" if dx > 0 else "end", INK, 700)
    s += T(x(350), 42, "350", 30, "middle", ROSSO, 700)
    return 160, s


def motore(t):
    s = ""
    for i, (nome, a, b, c, d, u) in enumerate((("TIT", 1034, 1108, 1129, 1160, "°C"), (t("Coppia", "Torque"), 2625, 3282, 3348, 3500, "lb-ft"), (t("Giri", "Rpm"), 101, 101, 103, 106, "%"))):
        y = 34 + 84 * i; z = {0: 850, 1: 1000, 2: 60}[i]
        x = lambda v: 190 + 780 * (v - z) / (d - z)
        s += T(20, y + 30, nome, 30, "start", VERDE, 700) + T(20, y + 58, u, 24, "start", TENUE)
        s += R(190, y + 6, x(a) - 190, 34, VERDE2) + R(x(a), y + 6, x(b) - x(a), 34, AMBRA) + R(x(b), y + 6, x(c) - x(b), 34, "#E08A84") + R(x(c), y, 7, 46, ROSSO)
        for v, col, an in ((a, INK, "end"), (b, INK, "end"), (c, ROSSO, "start")):
            if i == 2 and v == b and v == a and an == "end" and s.endswith("<!--a-->"): continue
            s += T(x(v) + (14 if an == "start" else 0), y + (32 if an == "start" else 66), v, 26, an, col, 700)
            if v == a: s += "<!--a-->"
    s += R(190, 288, 30, 22, VERDE2) + T(230, 308, t("libero", "no limit"), 26, "start") + R(370, 288, 30, 22, AMBRA) + T(410, 308, "30 min", 26, "start") + R(530, 288, 30, 22, "#E08A84") + T(570, 308, t("solo un attimo", "momentary only"), 26, "start")
    return 320, s


def _stazioni(s0=5.6):
    return {"L": -42.16, "1": -13, "2": -9, "3": 0, "4": 9, "5": 13, "R": 42.16}


def _fronte_stazioni(t, sotto, alto=226):
    """vista da davanti con le sette stazioni; da davanti la sinistra dell'aereo sta a destra: si disegna come la vede il pilota, da dietro"""
    k = 7.6; s = G(fronte(VERDE), 500, 300 - alto + 212, k)
    y0 = 300 - alto + 212
    for n, x in _stazioni().items():
        X = 500 + x * k; Y = y0 + (-9 * k if n in "LR" else 9.6 * k if n == "3" else 8.6 * k if n in "24" else 8.2 * k)
        s += sotto(n, X, Y)
    return s


def stazioni_peso(t):
    def q(n, X, Y):
        lb = {"L": 750, "R": 750, "3": 1200}.get(n, 600)
        if n in "LR": return L([(X, Y + 6), (X, Y + 26)], ARANCIO, 5) + T(X, Y + 58, lb, 34, w=700) + T(X, Y + 88, t("sinistra", "left") if n == "L" else t("destra", "right"), 24, col=TENUE)
        dx = {"1": -120, "2": -52, "3": 0, "4": 52, "5": 120}[n]
        return L([(X, Y + 4), (X + dx, Y + 44)], ARANCIO, 4) + num(X + dx, Y + 62, n, 20) + T(X + dx + {"1": -30, "2": -4, "3": 0, "4": 4, "5": 30}[n], Y + 116, lb, 32, w=700)
    s = _fronte_stazioni(t, q)
    return 482, s + T(20, 34, t("visto da dietro", "seen from behind"), 25, "start", TENUE) + T(20, 64, t("limiti in lb", "limits in lb"), 25, "start", TENUE)


def un_motore(t):
    s = R(0, 0, 1000, 250, CIELO, 10)
    s += L([(130, 128), (430, 128)], TENUE, 3, "10 10") + G(fronte(VERDE, False) + f'<circle cx="-24" cy="-10" r="13" fill="none" stroke="{ARANCIO}" stroke-width="1.1" stroke-dasharray="2 1.6"/><path d="M24 -24 L24 4" stroke="{TENUE}" stroke-width="1.6"/>', 280, 150, 2.6, -5)
    s += T(280, 236, t("2° verso il motore buono", "2° towards the good engine"), 27)
    s += T(120, 46, t("buono", "good"), 27, "start", ARANCIO, 700) + T(440, 46, t("fermo", "dead"), 27, "end", TENUE)
    s += T(560, 62, "120 kt", 58, "start", ARANCIO, 700) + T(716, 60, t("almeno", "or more"), 30, "start")
    s += T(560, 118, t("motore fermo in bandiera", "dead engine feathered"), 29, "start") + T(560, 158, t("carrello su, flap UP", "gear up, flaps UP"), 29, "start") + T(560, 198, t("niente virate strette", "no steep turns"), 29, "start")
    return 250, s


# ------------------------------------------------------------ armi
def stazioni_armi(t):
    def q(n, X, Y):
        if n in "LR":
            return R(X - 9, Y - 11, 18, 37, VERDE2) + P(f"M{X-8} {Y+34} a8 8 0 1 0 16 0 a8 8 0 1 0 -16 0", INK, 2, SABBIA2) + T(X, Y + 82, f"{n} WING", 27, font="Consolas", w=700)
        dx = {"1": -120, "2": -52, "3": 0, "4": 52, "5": 120}[n]
        return L([(X, Y + 4), (X + dx, Y + 40)], ARANCIO, 4) + num(X + dx, Y + 60, n, 22)
    s = _fronte_stazioni(t, q)
    return 440, s + T(20, 34, t("visto da dietro", "seen from behind"), 25, "start", TENUE)


def mirino(t):
    x, y, k = 6, 6, .43                                 # la schermata e' 1000 x 720; nel vetro 1 mil = 4.35 punti, centro in 500, 496
    s = foto("a5_mirino.jpg", (1000, 720), x, y, 1000 * k, 720 * k)
    p = lambda mx, my: (x + (500 + mx * 4.348) * k, y + (496 + my * 4.348) * k)
    s += L([p(25, 0), (530, 160)], ARANCIO, 3) + C(*p(25, 0), 5, ARANCIO) + L([p(50, 0), (530, 214)], ARANCIO, 3) + C(*p(50, 0), 5, ARANCIO)
    s += T(530, 60, t("reticolo nel vetro", "reticle in the glass"), 26, "start", TENUE)
    s += T(540, 158, t("anello interno: 50 mil", "inner ring: 50 mil"), 29, "start") + T(540, 222, t("anello esterno: 100 mil", "outer ring: 100 mil"), 29, "start")
    s += T(540, 274, t("a 1000 m l'anello interno", "at 1000 m the inner ring"), 27, "start") + T(540, 306, t("copre 50 metri", "spans 50 metres"), 27, "start")
    return 322, s


def aim9(t):
    s = R(0, 0, 1000, 260, CIELO, 10) + L([(255, 175), (890, 60), (890, 190)], "#F0CDAF", 1, fill="#F0CDAF", close=True)
    s += G(f'<g transform="scale(-1 1)">{fianco(VERDE)}</g>', 150, 186, 1.5, -5) + L([(262, 172), (780, 128)], ARANCIO, 4, "10 12")
    s += G(pianta(INK), 850, 122, .55, 80) + C(850, 122, 56, "none", ARANCIO, 6)
    s += T(560, 90, t("entro il cono del cercatore", "inside the seeker cone"), 27) + T(850, 224, t("il tono cambia", "the tone changes"), 28, "middle", ARANCIO, 700)
    return 260, s


def bengala(t):
    s = R(0, 0, 1000, 330, "#26302B", 10) + R(0, 280, 1000, 50, "#3C4A38") + f'<path d="M620 118 L360 282 L900 282 Z" fill="#F2D27A" opacity=".38"/>'
    s += G(f'<g transform="scale(-1 1)">{fianco(VERDE3)}</g>', 180, 72, 1.3)
    s += P("M250 96 C 380 100 520 90 612 100", "#F2D27A", 4, dash="6 12")
    s += P("M590 78 Q620 44 650 78 Z", SABBIA, 3, SABBIA) + L([(592, 78), (620, 112), (648, 78)], SABBIA, 2) + C(620, 118, 12, "#FFE9A8", "#F2B73C", 4)
    s += L([(620, 134), (620, 186)], "#F2D27A", 4) + R(590, 262, 50, 18, SABBIA) + R(660, 268, 34, 12, SABBIA)
    s += T(676, 80, t("LUU-2, con il paracadute", "LUU-2, by parachute"), 26, "start", "#fff") + T(676, 116, t("un bengala per pressione", "one flare per press"), 26, "start", SABBIA)
    return 330, s


# ------------------------------------------------------------ sensore e radio
def raffreddamento(t):
    x = lambda m: 60 + 880 * m / 9
    s = R(60, 66, 880, 40, SABBIA2, 20, VERDE, 3) + R(63, 69, x(1.67) - 63, 34, AMBRA, 17) + R(x(1.67), 69, x(8) - x(1.67), 34, VERDE3) + R(x(8), 69, 937 - x(8), 34, VERDE2, 17)
    s += T(x(.83), 46, "NOT READY", 27, font="Consolas", w=700) + T(x(4.8), 46, "COOLING", 27, font="Consolas", w=700) + T(x(8.5), 46, t("PRONTO", "READY"), 27, w=700)
    for m, a in ((0, "0"), (1.67, "1:40"), (8, "8 min")): s += T(x(m), 140, a, 29, col=ARANCIO, w=700)
    return 152, s


def laser(t):
    s = R(0, 0, 1000, 300, CIELO, 10) + R(0, 262, 1000, 38, "#A9B58F")
    s += L([(0, 48), (1000, 48)], ROSSO, 4, "18 12") + T(985, 36, t("15 000 ft: sopra non spara", "15,000 ft: no firing above"), 27, "end", ROSSO, 700)
    s += L([(200, 122), (770, 262)], ARANCIO, 5) + G(f'<g transform="scale(-1 1)">{fianco(VERDE)}</g>', 150, 114, 1.4)
    s += C(770, 262, 13, "none", ARANCIO, 5) + T(700, 176, t("distanza in metri", "range in metres"), 29, "start", ARANCIO, 700)
    s += T(150, 206, t("carrello su", "gear up"), 27) + T(985, 248, t("terreno piano", "flat ground"), 25, "end", TENUE)
    return 300, s


def bdhi(t):
    k = 320 / 760
    p = lambda x, y: (6 + x * k, 6 + y * k)
    s = foto("a5_bdhi.jpg", (760, 760), 6, 6, 320, 320)
    for (a, b, y) in ((*p(376, 62), 28), (*p(530, 190), 90), (*p(500, 410), 164)): s += L([(a, b), (430, y)], ARANCIO, 3) + C(a, b, 5, ARANCIO)
    s += T(440, 38, t("prua: 060", "heading: 060"), 29, "start") + T(440, 100, t("lancetta 2: verso la stazione", "needle 2: to the station"), 29, "start", ARANCIO, 700)
    s += T(440, 174, t("distanza in miglia nautiche", "range in nautical miles"), 29, "start")
    s += T(440, 246, t("nell'esempio la stazione", "in this example the station"), 26, "start", TENUE) + T(440, 278, t("è a 095, 24 miglia", "is on 095, 24 miles"), 26, "start", TENUE)
    return 332, s


# ------------------------------------------------------------ notte, pioggia, emergenze
def luci(t):
    s = R(0, 0, 1000, 308, "#1E2723", 10) + G(pianta("#4C5F53"), 500, 158, 1.75)
    s += f'<path d="M500 30 L456 0 L544 0 Z" fill="#FFF3C4" opacity=".75"/>'
    for x, y, c, a, an, dx in ((393, 160, "#FF4B3A", t("rossa", "red"), "end", -22), (607, 160, "#45D07A", t("verde", "green"), "start", 22), (458, 276, "#fff", "TAIL", "end", -20), (542, 276, "#fff", "", "start", 20)):
        s += C(x, y, 18, c).replace("/>", ' opacity=".35"/>') + C(x, y, 9, c) + T(x + dx, y + 9, a, 26, an, "#fff")
    s += T(562, 30, t("faro nel muso", "landing light, nose"), 26, "start", "#fff") + T(376, 120, "WING", 25, "end", VERDE3, font="Consolas") + T(624, 120, "WING", 25, "start", VERDE3, font="Consolas")
    return 310, s


def pioggia(t):
    s = foto("a5_pioggia.jpg", (1500, 500), 6, 6, 276, 300, (440, 0, 420, 500)) + foto("a5_pioggia.jpg", (1500, 500), 300, 6, 372, 300, (880, 0, 620, 500))
    s += T(692, 100, "SLOW", 34, "start", font="Consolas", w=700) + T(692, 136, t("pioggia leggera", "light rain"), 28, "start")
    s += T(692, 210, "FAST", 34, "start", font="Consolas", w=700) + T(692, 246, t("pioggia forte", "heavy rain"), 28, "start")
    return 312, s


def carrello(t):
    s = R(0, 0, 1000, 220, CIELO, 10)
    s += G(f'<g transform="scale(-1 1)">{fianco(VERDE)}</g>', 180, 88, 1.55) + G(f'<g transform="scale(-1 1)">{fianco(VERDE, True)}</g>', 790, 88, 1.55)
    s += freccia(370, 90, 610, 90) + T(490, 70, t("sotto 120 kt", "below 120 kt"), 30, col=ARANCIO, w=700) + T(490, 128, t("scende da solo", "falls by itself"), 27)
    s += T(180, 190, t("maniglia DOWN", "handle DOWN"), 28) + T(790, 190, t("spia WHEELS spenta", "WHEELS light out"), 28)
    return 220, s


def abbandono(t):
    s = R(0, 0, 1000, 250, CIELO, 10) + R(0, 226, 1000, 24, "#A9B58F") + G(f'<g transform="scale(-1 1)">{fianco(VERDE)}</g>', 260, 160, 1.7, -6)
    s += P("M330 130 C 344 90 372 60 420 46", ARANCIO, 5, dash="6 12") + P("M300 128 C 306 84 316 58 340 40", ARANCIO, 5, dash="6 12")
    for x, y in ((430, 44), (346, 34)): s += R(x - 9, y - 14, 18, 26, INK, 4) + C(x, y - 20, 8, INK)
    s += num(384, 28, 1, 15) + num(470, 38, 2, 15)
    s += P("M640 70 Q710 0 780 70 Q710 52 640 70 Z", ARANCIO, 2, ARANCIO) + L([(644, 70), (710, 128), (776, 70)], INK, 2) + L([(710, 62), (710, 128)], INK, 2) + R(702, 128, 16, 28, INK, 4) + C(710, 122, 8, INK)
    s += T(710, 200, t("poi il paracadute", "then the parachute"), 27)
    return 250, s


FOTO = {"schermo_flir": "tavoletta_flir.jpg"}         # disegni che sono fotografie nostre, in docs/manuale/img
