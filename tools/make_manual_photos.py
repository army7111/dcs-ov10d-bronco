"""
Fotografie del manuale: ritagli dei rendering (blender/scripts/render_photos.py) e delle schermate del collaudo in DCS (tools/dcs_test). Le figure coi numeri le fa make_manual_figures.py.

    python -X utf8 tools/make_manual_photos.py                          tutte; quelle senza originale restano come sono, con un avviso
    python -X utf8 tools/make_manual_photos.py --solo 05_stacco 05_finale
    python -X utf8 tools/make_manual_photos.py --rendering              solo dai rendering, --dcs solo dalle schermate
    python -X utf8 tools/make_manual_photos.py --elenco                 scenari DCS e file che servono, comprese le schermate di make_manual_figures.py
    altre opzioni: --collaudo CARTELLA (norma blender/renders/collaudo), --uscita CARTELLA

--elenco controlla anche che ogni scenario esista ancora in tools/dcs_test/scenari e che scatti foto con quei nomi. Rivolati gli scenari:

    pwsh tools/dcs_test/run.ps1 -Scenario NOME                          uno per volta: --elenco scrive in fondo il comando per tutti
    python -X utf8 tools/make_manual_photos.py --dcs
    python -X utf8 tools/make_manual_figures.py --solo a5_mirino 08_mirino 09_schermo

I riquadri inquadrano l'aereo o lo strumento dov'era nelle schermate del 27 e 28 dicembre 2026: dopo un volo nuovo le foto vanno riguardate una per una.
"""
import argparse, json, pathlib, re, sys
from PIL import Image

RADICE = pathlib.Path(__file__).resolve().parent.parent
RENDER, SCENARI = RADICE / "blender/renders", RADICE / "tools/dcs_test/scenari"
SCHERMO = (2560, 1440)                                            # misura delle schermate su cui sono presi i riquadri in pixel
SABBIA, CARTA = "#D9D6C8", "#ECEAE0"

# nome: (originale, riquadro, luce, larghezza). Originale: percorso in blender/renders, oppure (scenario, foto). Riquadro: frazioni, o pixel di SCHERMO.
# Luce: esponente, sotto 1 schiarisce. La foto non si ingrandisce mai, a meno che la larghezza sia negativa
FOTO = {
    "01_apertura": ("amici/3_virata.jpg", (0, .04, 1, .90), 1, 1600),
    "01_a_terra": ("27_dicembre/a_terra.jpg", (0, .05, 1, .95), 1, 1600),
    "01_livrea_grigia": ("ui/volo_grigio.png", (.06, .14, .94, .93), 1, 1300),
    "01_osservatore": ("27_dicembre/cockpit/6_posto_osservatore.jpg", (.05, 0, .95, 1), 1, 1300),
    "01_in_dcs": (("b_volo", "04_livellato_davanti"), (.22, .28, .78, .80), .75, 1300),
    "02_apertura": ("amici/2_controluce.jpg", (0, .10, 1, .86), 1, 1600),
    "02_manette": ("27_dicembre/cockpit/4_manette_console_sinistra.jpg", (.28, 0, 1, .92), 1, 1300),
    "03_apertura": (("p_cabina", "02_flir_pos_cabina"), (.10, 0, .90, .80), 1, 1600),
    "03_schermo_dcs": (("s_ripresa", "02_caldo_nero_cabina"), (1110, 572, 1402, 793), 1, -585),
    "03_notte": (("z_notte", "10_forte_cabina"), (.27, .22, .73, 1), 1, 1600),
    "04_apertura": ("27_dicembre/porte_aperte.jpg", (0, .0833, 1, .8472), 1, 1600),
    "04_elica_bandiera": (("e_incendio", "09_un_motore_motore_sx"), (260, 330, 1860, 1230), 1, 1400),
    "05_apertura": ("27_dicembre/porte_aperte.jpg", (0, .04, 1, .92), 1, 1600),
    "05_parcheggio": (("a_terra", "08_arresto_sx_motore_sx"), (.09, .22, 1, .93), .75, 1500),
    "05_spie": (("a_terra", "06_spie_cabina"), (.18, .42, .76, .97), .7, 1500),
    "05_stacco": (("w_decollo", "03_stacco_sinistra"), (.28, .33, .82, .80), .7, 1400),
    "05_configura": (("x_atterra", "02_finale_tre_quarti_sx"), (.22, .26, .82, .78), .72, 1400),
    "05_finale": (("x_atterra", "03_finale_cabina"), (.12, 0, .88, .97), .75, 1600),
    "05_corsa": (("x_atterra", "06_corsa_sinistra"), (.25, .30, .85, .80), .7, 1400),
    "05_traverso": (("y_traverso", "03_corto_davanti"), (.27, .30, .75, .74), .7, 1300),
    "05_notte": (("z_notte", "04_piene_cabina"), (.22, .27, .78, .97), .8, 1500),
    "05_notte_forte": (("z_notte", "10_forte_cabina"), (.22, .27, .78, .97), .72, 1300),
    "05_pioggia": (("z_pioggia", "08_ferma_sinistra"), (.18, .10, .92, .82), .75, 1500),
    "05_pioggia_cabina": (("z_pioggia", "05_veloce_cabina"), (.30, 0, .70, .62), .75, 1200),
    "06_apertura": ("27_dicembre/in_virata.jpg", (0, .0417, 1, .8611), 1, 1600),
    "06_stacco": (("w_decollo", "03_stacco_sinistra"), (700, 340, 2100, 1040), 1, 1400),
    "06_finale": (("x_atterra", "04_corto_sinistra"), (700, 400, 2100, 1100), 1, 1400),
    "06_traverso": (("y_traverso", "02_corto_dietro"), (480, 320, 2080, 1220), 1, 1400),
    "07_apertura": ("27_dicembre/cockpit/3_radio_e_strumenti.jpg", (0, .1204, 1, .9352), 1 / 1.15, 1600),
    "07_torre_risponde": (("v_radio_volo", "12_chiama_giusta_cabina"), (0, 0, 640, 84), 1 / 1.2, 640),
    "07_radio_nel_cruscotto": (("v_radio_volo", "12_chiama_giusta_cabina"), (820, 900, 1420, 1190), 1 / 1.7, -1200),
    "07_bussola_magnetica": (("p_cabina", "05_spie_cabina"), (1000, 190, 1560, 470), 1 / 1.3, 560),
    "08_apertura": (("m_storiche", "06_gondole_tre_quarti_sx"), (440, 480, 1840, 1130), 1 / 1.3, 1600),
    "08_fronte": (("m_storiche", "07_gondole_davanti"), (900, 480, 1700, 960), 1 / 1.35, 1600),
    "08_carico_da_sotto": (("m_storiche", "01_carico_sotto"), (820, 560, 1760, 1120), 1 / 1.6, 1600),
    "08_missile_partito": (("m_storiche", "10_missile_1_sinistra"), (760, 560, 1760, 1060), 1 / 1.3, 1600),
    "09_apertura": (("s_ripresa", "02_caldo_nero_cabina"), (965, 570, 1615, 890), 1 / 1.5, -1300),
    "09_posto_osservatore": (("s_ripresa", "09_osservatore_cabina"), (700, 620, 1700, 1200), 1 / 1.7, 1600),
    "10_apertura": (("e_incendio", "07_procedura_motore_sx"), (.12, .15, 1, .90), .78, 1600),
    "10_elica_ferma": (("e_incendio", "09_un_motore_motore_sx"), (.12, .20, 1, .86), .75, 1400),
    "10_ala_persa": (("o_fuoco_ala", "08_dopo_tre_quarti_sx"), (.25, .10, .80, .74), .75, 1400),
    "10_deriva": (("n_coda", "05_dopo_sx_coda_alta"), (.24, .28, .96, .80), .75, 1400),
    "10_colpi": ("danni_medio_0.5.png", (0, 0, 1, 1), 1, 1500),
    "10_moncone": ("danni_ala_staccata.png", (0, 0, 1, 1), 1, 1300),
    "10_spie_notte": (("z_notte", "11_spie_cabina"), (.28, .45, .74, .97), .72, 1300),
    "11_apertura": ("27_dicembre/portellone_carico.jpg", (0, .02, 1, .95), 1, 1600),
    "11_sbarco": (("l_truppe", "07_sbarco_dietro"), (.30, .28, .86, .72), .72, 1500),
    "11_aperto": (("l_truppe", "04_a_bordo_vano"), (.22, .30, .78, .84), .62, 1400),
    "11_chiuso": (("l_truppe", "01_chiuso_coda_alta"), (.20, .24, 1, .88), .72, 1400),
    "11_porte": ("27_dicembre/porte_aperte.jpg", (.10, .16, .72, .90), 1, 1300),
    "11_porta_dcs": (("q_porte", "02_foto_davanti_dx_tre_quarti_dx"), (.26, .30, .72, .68), .72, 1300),
    "13_apertura": ("amici/1_da_dietro.jpg", (0, .05, 1, .95), 1, 1600),
    "tavoletta_copertina": (("d_danni", "04_intatto_tre_quarti_sx"), (300, 440, 2100, 1020), .68, 1600),
}

# due schermi affiancati: nome: (luce, spazio in mezzo, colore, altezza, larghezza finale, [(scenario, foto, riquadro in pixel)...])
COPPIE = {
    "09_polarita": (1 / 1.1, 10, "white", 720, 1600, [("s_ripresa", "01_caldo_bianco_cabina", (1190, 650, 1390, 810)), ("s_ripresa", "02_caldo_nero_cabina", (1190, 650, 1390, 810))]),
    "09_aggancio": (1 / 1.1, 10, "white", 720, 1600, [("s_ripresa", "04_aggancio_cabina", (1190, 650, 1390, 810)), ("s_ripresa", "09_osservatore_cabina", (840, 710, 1077, 900))]),
    "tavoletta_flir": (1, 16, CARTA, 520, 1480, [("s_ripresa", "01_caldo_bianco_cabina", (1200, 660, 1381, 774)), ("s_ripresa", "09_osservatore_cabina", (860, 735, 1054, 892))]),
}


def nome_foto(scenario, foto): return f"{scenario}/ov10_collaudo_{scenario}_{foto}.png"


def apri(f):
    im = Image.open(f)
    if im.mode in ("RGBA", "LA", "P"): im = Image.alpha_composite(Image.new("RGBA", im.size, SABBIA), im.convert("RGBA"))
    return im.convert("RGB")


def taglia(im, r):
    if max(r) > 1: r = [v / SCHERMO[i % 2] for i, v in enumerate(r)]
    return im.crop([int(v * im.size[i % 2] + 1e-6) for i, v in enumerate(r)])


def luce(im, g): return im if g == 1 else im.point([round(255 * (i / 255) ** g) for i in range(256)] * 3)


def in_larghezza(im, w): return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def originali(nome, collaudo):
    if nome in COPPIE: return [collaudo / nome_foto(s, f) for s, f, _ in COPPIE[nome][5]]
    o = FOTO[nome][0]
    return [RENDER / o if isinstance(o, str) else collaudo / nome_foto(*o)]


def fai(nome, collaudo):
    if nome in COPPIE:
        g, spazio, colore, h, w, pezzi = COPPIE[nome]
        q = [taglia(apri(f), p[2]) for f, p in zip(originali(nome, collaudo), pezzi)]
        q = [i.resize((round(i.width * h / i.height), h), Image.LANCZOS) for i in q]
        im = Image.new("RGB", (sum(i.width for i in q) + spazio * (len(q) - 1), h), colore)
        x = 0
        for i in q: im.paste(i, (x, 0)); x += i.width + spazio
        return in_larghezza(luce(im, g), w)
    _, r, g, w = FOTO[nome]
    im = luce(taglia(apri(originali(nome, collaudo)[0]), r), g)
    return in_larghezza(im, abs(w)) if w < 0 or im.width > w else im


def scattate(scenario):
    """i nomi delle foto che lo scenario di oggi fara', nell'ordine: come fotografa() in tools/dcs_test/ov10_autotest.lua. None se lo scenario non c'e' piu'"""
    f = SCENARI / f"{scenario}.json"
    if not f.exists(): return None
    s, nomi = json.loads(f.read_text(encoding="utf-8")), []
    for p in s["passi"]:
        for v in p.get("foto") or []:
            vista, _, volte = v.partition("*")
            nomi += [f"{len(nomi) + i + 1:02d}_{p['fase']}_{vista}" for i in range(int(volte or 1))]
        z = p.get("foto_scoppio")
        if z: nomi += [f"{len(nomi) + i + 1:02d}_{p['fase']}_{z['vista']}" for i in range(len(z["a_s"]))]
    return nomi


def elenco(collaudo):
    sys.path.insert(0, str(RADICE / "tools"))
    sys.dont_write_bytecode = True
    import make_manual_figures as figure
    chi, brutti = {}, 0
    for n, (o, *_) in FOTO.items():
        if not isinstance(o, str): chi.setdefault(o[0], {}).setdefault(o[1], []).append(n)
    for n, v in COPPIE.items():
        for s, f, _ in v[5]: chi.setdefault(s, {}).setdefault(f, []).append(n)
    for n, v in figure.SCHERMATE.items():
        for s, f in v: chi.setdefault(s, {}).setdefault(f, []).append(n + " (make_manual_figures)")
    for s in sorted(chi):
        fatte = scattate(s)
        print(s if fatte is not None else f"{s}   ERRORE: manca tools/dcs_test/scenari/{s}.json")
        brutti += fatte is None
        for f in sorted(chi[s]):
            su = collaudo / nome_foto(s, f)
            stato = "c'e'" if su.exists() else "MANCA"
            if fatte is not None and f not in fatte:
                stato += ", ERRORE: lo scenario non scatta piu' questa foto"; brutti += 1
            print(f"    {su.name:62} {stato:6} -> {', '.join(chi[s][f])}")
    r = sorted({o for o, *_ in FOTO.values() if isinstance(o, str)})
    print("\nrendering")
    for o in r: print(f"    blender/renders/{o:52} {'c' + chr(39) + 'e' + chr(39) if (RENDER / o).exists() else 'MANCA'}")
    print(f"\n{len(chi)} scenari, da PowerShell: foreach ($s in '{' '.join(sorted(chi))}'.Split()) {{ ./tools/dcs_test/run.ps1 -Scenario $s }}")
    return brutti


def main():
    ap = argparse.ArgumentParser(description="Fotografie del manuale")
    ap.add_argument("--solo", nargs="*", metavar="NOME")
    ap.add_argument("--rendering", action="store_true")
    ap.add_argument("--dcs", action="store_true")
    ap.add_argument("--elenco", action="store_true")
    ap.add_argument("--collaudo", type=pathlib.Path, default=RENDER / "collaudo")
    ap.add_argument("--uscita", type=pathlib.Path, default=RADICE / "docs/manuale/img")
    a = ap.parse_args()
    if a.elenco: sys.exit(1 if elenco(a.collaudo) else 0)
    tutte = list(FOTO) + list(COPPIE)
    ignote = [n for n in a.solo or [] if n not in tutte]
    if ignote: sys.exit(f"foto sconosciute: {ignote}")
    di_render = lambda n: n in FOTO and isinstance(FOTO[n][0], str)
    nomi = [n for n in a.solo or tutte if a.rendering == a.dcs or di_render(n) == a.rendering]
    a.uscita.mkdir(parents=True, exist_ok=True)
    fatte = 0
    for n in nomi:
        manca = [f.name for f in originali(n, a.collaudo) if not f.exists()]
        if manca:
            print(f"AVVISO {n}: manca {', '.join(manca)}; resta la foto di prima")
            continue
        fai(n, a.collaudo).save(a.uscita / f"{n}.jpg", quality=88, optimize=True)
        fatte += 1
    print(fatte, "foto su", len(nomi), "in", a.uscita)


if __name__ == "__main__":
    main()
