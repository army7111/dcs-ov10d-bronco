"""Suoni dell'OV-10D, sintetizzati da zero (nessuna registrazione, nessun file di altri; eliche in cabina e toni dell'AIM-9 tarati su misure di registrazioni vere): onde WAV mono 16 bit e file sdef.

    python tools/make_sounds.py            scrive mod/OV-10D/Sounds/Effects e Sounds/sdef
    python tools/make_sounds.py --check    rilegge i file: livello, giunzione dei cicli, riga piu' forte dello spettro

Dati: 3 pale a 2000 giri = 100 Hz di passaggio pale [contratto, geo::PROP_RPM]; nucleo 41730 giri = 695.5 Hz [NATOPS]; tono di
sovratemperatura 1000 Hz, tre al secondo [NATOPS 1-15]. Il resto (numero e pendenza delle armoniche, spettri dei rumori, livelli, raggi
di udibilita') e' STIMA, da tarare a orecchio in DCS. Avviamento, ruote, scia e pioggia: nessuna registrazione ne' misura, tutto STIMA.
Livelli e battimento si misurano con tools/check_sounds.py. I cicli durano 6 s: un numero intero di periodi per ogni riga, quindi senza scatto.
"""
import pathlib, sys, wave
import numpy as np

SR, T = 44100, 6.0
N = int(SR * T)
t = np.arange(N) / SR
ROOT = pathlib.Path(__file__).resolve().parent.parent / "mod/OV-10D/Sounds"
SUB = "Aircrafts/OV-10D-Open"
BLADE, SHAFT, CORE = 100.0, 100.0 / 3, 695.5
rng = np.random.default_rng(10)          # seme fisso: file sempre uguali


def noise(shape, n=N):
    """rumore periodico in n campioni con spettro d'ampiezza shape(f); valore efficace 1"""
    f = np.fft.rfftfreq(n, 1 / SR)
    a = shape(np.maximum(f, 1.0)) * np.exp(2j * np.pi * rng.random(len(f)))
    a[0] = 0
    x = np.fft.irfft(a, n)
    return x / x.std()


def band(lo, hi, slope=0.0):
    """passa banda morbido; slope in dB per ottava"""
    return lambda f: 1 / np.sqrt((1 + (lo / f) ** 4) * (1 + (f / hi) ** 4)) * (f / lo) ** (slope / 6.02)


def wander(depth, fmax=3.0):
    """modulazione lenta e periodica attorno a 1"""
    return 1 + depth * noise(lambda f: 1.0 * (f < fmax))


def tone(f, phase=None):
    f = round(f * T) / T                 # periodi interi nel ciclo
    return np.sin(2 * np.pi * (f * t + (rng.random() if phase is None else phase)))


def propeller(n_harm, db_step, broad):
    x = sum(10 ** (-db_step * k / 20) * tone(BLADE * (k + 1)) * wander(.10) for k in range(n_harm))
    x = x + .10 * tone(SHAFT) + .06 * tone(2 * SHAFT) + .06 * tone(4 * SHAFT)      # pale non proprio uguali
    chop = .65 + .35 * np.cos(2 * np.pi * BLADE * t)                               # il rumore di pala pulsa al passaggio
    return x + broad * noise(band(250, 2200, -3)) * chop


# Armoniche di pala sentite in cabina, dB: MISURATE il 29/12/2026 sull'audio di un volo vero (Bronco Demo Team, OV-10B a tre pale, Duxford-Kortrijk 2016, video YouTube
# iUcmjItCWeQ, da 2:00 a 2:40, riga di base 99 Hz). La prima e' alzata di 3 dB: la telecamera taglia i bassi [STIMA]. Seconda e terza forti come la prima, poi un gradino.
CABIN_DB = (-.5, -1, 0, -8, -8, -12, -15, -18, -22, -24, -27, -30)


def cabin_prop(broad):
    x = sum(10 ** (d / 20) * tone(BLADE * (k + 1)) * wander(.10) for k, d in enumerate(CABIN_DB))
    x = x + .10 * tone(SHAFT) + .06 * tone(2 * SHAFT) + .06 * tone(4 * SHAFT)
    return x + broad * noise(band(250, 2200, -3)) * (.65 + .35 * np.cos(2 * np.pi * BLADE * t))


def loaded():
    """elica sotto carico: i giri non cambiano, quindi la manetta si sente dal timbro. Armoniche alte di pala e rombo roco dello scarico [STIMA]"""
    x = sum(10 ** (-2.2 * k / 20) * tone(BLADE * (k + 1)) * wander(.16, 6) for k in range(12))
    x = x + .5 * tone(SHAFT) + .35 * tone(2 * SHAFT) + .3 * tone(4 * SHAFT) + .2 * tone(5 * SHAFT)
    chop = .45 + .55 * np.cos(2 * np.pi * BLADE * t)
    return x + 1.1 * noise(band(200, 2600, -3)) * chop + .6 * noise(band(45, 260, -2)) * wander(.2, 8)


def turbine():
    x = tone(CORE) * wander(.08) + .5 * tone(2 * CORE) * wander(.12) + .30 * tone(3 * CORE) * wander(.15) + .15 * tone(5 * CORE)
    return x + .5 * noise(band(1500, 6000, -2))


def whine():
    """turbina da fuori: il fischio delle Garrett. MISURATO il 29/12/2026 su un avviamento vero (OV-10B, Montagnana 2016, video YouTube 7Z8d5RXU2ZY): al minimo a terra, pale a 72 Hz,
    riga del nucleo a 500-520 Hz (695 al 100%, come il NATOPS), righe a circa 1360 e 4060 Hz, rumore piu' forte fra 700 e 2800 Hz, 13-18 dB sopra le pale. Qui tutto al 100% dei giri.
    Rapporti fra le righe e distanza del microfono: STIMA"""
    x = .5 * tone(CORE) * wander(.1) + .8 * tone(1870) * wander(.2) + .35 * tone(5450) * wander(.2)
    return x + 1.6 * noise(band(1000, 3300)) * wander(.08)


def decay(n, tau):
    return np.exp(-np.arange(n) / SR / tau)


def click():
    n = int(.12 * SR)
    x = noise(band(1800, 7000), n) * decay(n, .0035)
    m = int(.022 * SR)                                                             # seconda battuta: la leva a fine corsa
    x[m:] += .6 * noise(band(900, 4500), n)[m:] * decay(n - m, .006)
    return x * np.minimum(1, np.arange(n) / 20)


def thump():
    n = int(.6 * SR)
    s = np.arange(n) / SR
    x = np.sin(2 * np.pi * 58 * s) * decay(n, .07) + .5 * noise(band(120, 900), n) * decay(n, .03) + .25 * np.sin(2 * np.pi * 410 * s) * decay(n, .05)
    return x * np.minimum(1, np.arange(n) / 60)


def shaker():
    """motorino con massa eccentrica sulla pedaliera: battito a 25 Hz (STIMA)"""
    beat = np.maximum(0, np.cos(2 * np.pi * 25 * t)) ** 6
    return beat * (noise(band(150, 1200)) + tone(125)) + .25 * tone(75)


def tit():
    """1000 Hz, tre al secondo [NATOPS 1-15]; acceso per meta' del tempo: STIMA"""
    ph = np.mod(3 * t, 1)
    gate = np.clip(np.minimum(ph, .5 - ph) / .012, 0, 1)
    return tone(1000, 0) * gate


def seeker(f, beat, index, am, drift, hiss):
    """cercatore dell'AIM-9: una nota modulata in frequenza e in ampiezza a ogni giro del reticolo, cioe' un pettine di righe distanti beat Hz.
    Aggancio, MISURATO il 29/12/2026 sul nastro vero dell'F-14 del 4/1/1989 (AIM-9M; video YouTube PIUowqD0uY8, minuti 7:38-7:48): righe a 1125, 1250, 1375, 1500, 1625 e 1750 Hz,
    la piu' forte fra 1375 e 1625, distanza 125 Hz. Ricerca: righe fra 625 e 935 Hz distanti 62 Hz, da una raccolta di toni senza origine dichiarata (YouTube DzsIBqYYJHA), il cui
    tono di aggancio coincide col nastro: percio' la ricerca resta STIMA. Indice e ampiezza della modulazione tarati per ritrovare quelle righe. Nessuna registrazione copiata."""
    ph = 2 * np.pi * beat * t
    slow = noise(lambda q: 1.0 * (q < 2.5))                                         # il bersaglio non sta mai fermo nel reticolo
    m = index * (1 + .25 * slow)
    f = round(f * T) / T
    wob = np.cumsum(noise(lambda q: 1.0 * (q < 1.5))); wob = (wob - np.linspace(wob[0], wob[-1], N)) / SR * 2 * np.pi * drift
    x = np.sin(2 * np.pi * f * t + wob + m * np.sin(ph)) * (1 - am * (.5 - .5 * np.sin(ph)))
    return x + hiss * noise(band(400, 3000))


def creak():
    """lamiera e chiodature sotto carico: scatti radi e irregolari, ognuno un colpetto che fa risuonare i pannelli [STIMA]"""
    x = np.zeros(N); m = int(.11 * SR); s = np.arange(m) / SR
    for at in np.sort(rng.random(34)) * (N - m):
        f = 170 + 520 * rng.random(); i = int(at)
        k = np.sin(2 * np.pi * f * s * (1 - .5 * s)) + .6 * np.sin(2 * np.pi * 2.31 * f * s) + .5 * noise(band(300, 2600), m)
        x[i:i + m] += (.25 + .75 * rng.random()) * k * decay(m, .012 + .02 * rng.random()) * np.minimum(1, np.arange(m) / 30)
    return x + .04 * noise(band(80, 400, -3))


def crack():
    """colpo secco del longherone che cede, poi la cellula che vibra [STIMA]"""
    n = int(.9 * SR); s = np.arange(n) / SR
    x = 1.4 * noise(band(700, 7000), n) * decay(n, .009) + np.sin(2 * np.pi * 47 * s) * decay(n, .12) + .5 * np.sin(2 * np.pi * 233 * s) * decay(n, .06) + .5 * noise(band(90, 900), n) * decay(n, .08)
    return x * np.minimum(1, np.arange(n) / 12)


def ring(x, k):
    """convoluzione circolare: il ciclo resta senza giunzione"""
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(k, len(x)), len(x))


def hits(rate, spread=1.0):
    """colpi radi a caso, rate al secondo, ampiezze lognormali"""
    x = np.zeros(N); at = (rng.random(int(rate * T)) * N).astype(int)
    np.add.at(x, at, np.exp(spread * rng.standard_normal(len(at)))); return x


def rolling():
    """pneumatici sull'asfalto: rombo basso, giunti della pista, ferraglia del carrello [STIMA]"""
    s = np.arange(int(.12 * SR)) / SR
    joint = np.sin(2 * np.pi * 62 * s) * np.exp(-s / .022) + .5 * np.sin(2 * np.pi * 148 * s) * np.exp(-s / .012)
    j = ring(hits(7, .5), joint)
    return noise(band(28, 170, -3)) * wander(.22, 9) + .35 * noise(band(300, 1500, -4)) * wander(.3, 14) + .5 * j / j.std()


def touch():
    """appoggio di una gamba: colpo sordo, ammortizzatore, abitacolo che sbatte [STIMA]"""
    n = int(.8 * SR); s = np.arange(n) / SR
    x = 1.2 * np.sin(2 * np.pi * (44 - 14 * s) * s) * decay(n, .10) + .7 * np.sin(2 * np.pi * 96 * s) * decay(n, .05) + .8 * noise(band(80, 700, -2), n) * decay(n, .05)
    m = int(.045 * SR); x[m:] += .35 * noise(band(700, 4200), n)[m:] * decay(n - m, .035)
    return x * np.minimum(1, np.arange(n) / 80)


def chirp():
    """gomma ferma che prende i giri: stridio che cala in un quarto di secondo [STIMA]"""
    n = int(.42 * SR); s = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(620 + 480 * np.exp(-s / .06)) / SR
    x = (np.sin(ph) + .5 * np.sin(2 * ph)) * (.7 + .3 * noise(band(20, 90), n)) + .9 * noise(band(700, 2600), n)
    return x * decay(n, .07) * np.minimum(1, np.arange(n) / 500)


def starter():
    """motorino-generatore e suoi ingranaggi al 50% dei giri del motore; l'altezza la fa il Lua coi giri. Note STIMA: il manuale non da' rapporti"""
    return tone(840) * wander(.06) + .5 * tone(1680) * wander(.1) + .22 * tone(2520) + .5 * tone(140) + .3 * tone(280) + .35 * noise(band(500, 3500, -2))


def igniter():
    """scarica della candela: ticchettio, 2 al secondo [STIMA: il manuale dice solo una centralina e una candela per motore, ND 1-11]"""
    x = np.zeros(N); m = int(.03 * SR)
    for i in range(12): x[(SR // 2) * i + 200:(SR // 2) * i + 200 + m] += (.85 + .15 * rng.random()) * noise(band(1500, 7000), m) * decay(m, .0025)
    return x


def lightoff():
    """accensione: soffio cupo che monta e si spegne nel rombo [STIMA]"""
    n = int(1.3 * SR); s = np.arange(n) / SR
    return (noise(band(35, 260, -2), n) + .3 * noise(band(300, 1200, -3), n)) * (1 - np.exp(-s / .07)) * np.exp(-s / .28) * np.minimum(1, (n - np.arange(n)) / 2000)


def shudder():
    """scia staccata su ala e coda: colpi irregolari sotto i 15 Hz e pannelli che vibrano [STIMA]"""
    pound = np.maximum(0, noise(band(6, 14))) ** 1.5
    x = pound * noise(band(30, 240, -2)) + .30 * pound * noise(band(500, 2600, -2)) + .12 * noise(band(25, 120))
    return np.tanh(.8 * x / x.std())                                               # i pannelli battono a fine corsa: picchi tagliati morbidi


def rain():
    """gocce sul plexiglas: molti colpetti brevi, ognuno col suo tono, e il fruscio di fondo [STIMA]"""
    x = np.zeros(N); s = np.arange(int(.02 * SR)) / SR
    for f, tau, rate in ((1100, .0040, 60), (1900, .0028, 140), (3100, .0018, 260), (5200, .0010, 420)):
        y = ring(hits(rate, .7), np.sin(2 * np.pi * f * s) * np.exp(-s / tau) * np.minimum(1, s / .0002)); x += y / y.std()
    return x + .9 * noise(band(900, 7000, -1)) * wander(.12)


# nome: (onda, valore di picco, voci dello sdef). Posizioni in assi DCS: x avanti, y in alto, z a destra; eliche a z = -+2.2
MIX = {
    "prop":        (lambda: propeller(14, 4.0, .45), .85, dict(inner_radius=25, outer_radius=3000, gain=1.0)),
    "turbine":     (whine, .8, dict(inner_radius=12, outer_radius=1200, gain=.8, direction="{1, 0, 0}", cone_inner_angle=100, cone_outer_angle=220, cone_outer_gain=.35)),
    "exhaust":     (lambda: noise(band(60, 700, -4)) * wander(.12), .7, dict(inner_radius=15, outer_radius=1500, gain=.7, direction="{-1, 0, 0}", cone_inner_angle=90, cone_outer_angle=220, cone_outer_gain=.3)),
    "cpt_prop":    (lambda: cabin_prop(.22), .8, dict(inner_radius=10, outer_radius=100, gain=.66)),
    "cpt_turbine": (turbine, .5, dict(inner_radius=10, outer_radius=100, gain=.16)),
    "cpt_wind":    (lambda: noise(band(180, 1500, -3)) * wander(.10), .7, dict(inner_radius=10, outer_radius=100, gain=.6)),
    "cpt_pump":    (lambda: tone(190) + .5 * tone(380) + .35 * tone(1140) * wander(.1) + .4 * noise(band(300, 2500, -3)), .6, dict(inner_radius=10, outer_radius=100, gain=.25)),
    "cpt_flaps":   (lambda: tone(96) + .5 * tone(288) + .6 * noise(band(200, 1200, -3)), .6, dict(inner_radius=10, outer_radius=100, gain=.2)),
    "cpt_shaker":  (shaker, .8, dict(inner_radius=10, outer_radius=100, gain=.5)),
    "cpt_tit":     (tit, .5, dict(inner_radius=10, outer_radius=100, gain=.4)),
    "cpt_lock":    (thump, .85, dict(inner_radius=10, outer_radius=100, gain=.6)),
    "cpt_click":   (click, .7, dict(inner_radius=10, outer_radius=100, gain=.35)),
    # i nuovi in coda: il seme e' uno solo, cosi' le onde di prima restano uguali. Nominativo TACAN: 1350 Hz e' STIMA, il NATOPS non da' la nota
    "cpt_tacan":   (lambda: tone(1350, 0), .5, dict(inner_radius=10, outer_radius=100, gain=.3)),
    "cpt_load":    (loaded, .85, dict(inner_radius=10, outer_radius=100, gain=.75)),
    "load":        (loaded, .85, dict(inner_radius=25, outer_radius=3000, gain=1.0)),
    # in cuffia: sopra le eliche, ricerca almeno 6 dB(A) e aggancio di piu' (check_sounds.py) [STIMA]
    "cpt_aim9":      (lambda: seeker(790, 62.5, 2.2, .95, 6, .08), .9, dict(inner_radius=10, outer_radius=100, gain=.5)),
    "cpt_aim9_lock": (lambda: seeker(1500, 125, 1.6, .9, 5, .04), .9, dict(inner_radius=10, outer_radius=100, gain=.6)),
    "cpt_creak":     (creak, .8, dict(inner_radius=10, outer_radius=100, gain=.6)),
    "cpt_crack":     (crack, .95, dict(inner_radius=10, outer_radius=100, gain=1.0)),
    # seconda elica: stesse righe, altre fasi e altro rumore. Con la stessa onda le armoniche si annullerebbero tutte insieme e il fruscio farebbe da filtro a pettine
    "cpt_prop_b":    (lambda: cabin_prop(.22), .8, dict(inner_radius=10, outer_radius=100, gain=.66)),
    "cpt_load_b":    (loaded, .85, dict(inner_radius=10, outer_radius=100, gain=.75)),
    "prop_b":        (lambda: propeller(14, 4.0, .45), .85, None),
    "load_b":        (loaded, .85, None),
    # attack e release in secondi, come Aircrafts/I-16/Starter.sdef di DCS
    "cpt_roll":      (rolling, .85, dict(inner_radius=10, outer_radius=100, release=.3, gain=.9)),
    "cpt_touch":     (touch, .95, dict(inner_radius=10, outer_radius=100, gain=1.0)),
    "cpt_chirp":     (chirp, .7, dict(inner_radius=10, outer_radius=100, gain=.35)),
    "cpt_starter":   (starter, .7, dict(inner_radius=10, outer_radius=100, attack=.1, release=.5, gain=.22)),
    "cpt_ign":       (igniter, .6, dict(inner_radius=10, outer_radius=100, gain=.3)),
    "cpt_lit":       (lightoff, .9, dict(inner_radius=10, outer_radius=100, gain=.45)),
    "cpt_buffet":    (shudder, .9, dict(inner_radius=10, outer_radius=100, release=.3, gain=.4)),
    "cpt_rain":      (rain, .8, dict(inner_radius=10, outer_radius=100, release=.5, gain=.5)),
    # tono delle FM fuori frequenza [NATOPS 7-7]: il manuale non da' la nota; 400 Hz e' quella dell'analogo tono della UHF [7-5], STIMA. Livello come cpt_tacan
    "cpt_fmtone":    (lambda: tone(400, 0), .5, dict(inner_radius=10, outer_radius=100, gain=.3)),
}
RIGHT = {"prop": "prop_b", "load": "load_b"}                 # onda del motore destro
TWO = ("prop", "turbine", "exhaust", "load")                 # uno sdef per motore: _l e _r
POS = {"prop": (1.2, 0.0), "load": (1.2, 0.0), "turbine": (.6, 0.0), "exhaust": (-.52, -.04)}   # elica; compressore (STIMA); bocca dello scarico


def write():
    eff, sde = ROOT / "Effects" / SUB, ROOT / "sdef" / SUB
    eff.mkdir(parents=True, exist_ok=True); sde.mkdir(parents=True, exist_ok=True)
    for name, (f, peak, d) in MIX.items():
        x = f(); x = x / np.abs(x).max() * peak
        with wave.open(str(eff / f"{name}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        for side in ((("_l", -1), ("_r", 1)) if name in TWO else (("", 0),) if d else ()):
            rows = [f'wave = "Effects/{SUB}/{RIGHT.get(name, name) if side[1] > 0 else name}"'] + [f"{k} = {v}" for k, v in d.items()]
            if side[1]: rows.append("position = {%g, %g, %g}" % (*POS[name], side[1] * (2.77 if name == "exhaust" else 2.2)))
            (sde / f"{name}{side[0]}.sdef").write_text("\n".join(rows) + "\n", encoding="ascii", newline="\n")


def check():
    bad = 0
    for name in MIX:
        with wave.open(str(ROOT / "Effects" / SUB / f"{name}.wav")) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        loop = len(x) == N
        step = np.abs(np.diff(x)).max(); seam = abs(x[0] - x[-1])
        sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))); sp[:int(20 * len(x) / SR)] = 0
        ok = np.abs(x).max() < 1 and (seam <= step * 1.01 if loop else abs(x[-1]) < .01)
        bad += not ok
        print(f"{name:12} {len(x)/SR:4.2f} s  picco {np.abs(x).max():.2f}  efficace {20*np.log10(x.std()):6.1f} dB  giunzione {seam:.4f} (passo massimo {step:.4f})"
              f"  riga {sp.argmax()*SR/len(x):7.1f} Hz  {'ok' if ok else 'ERRORE'}")
    return bad


if __name__ == "__main__":
    if "--check" not in sys.argv: write()
    sys.exit(bool(check()))
