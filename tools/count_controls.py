"""Quanti comandi dell'abitacolo lavorano davvero, contati dal codice: python -X utf8 tools/count_controls.py [--scrivi]

Un comando = una riga di controls.lua. Restano fuori STICK_HIDE_F e STICK_HIDE_R: nascondono la barra, sull'aereo vero non ci sono.
"Letto" = il suo valore lo usa qualcuno, in Lua o nella DLL; il clic (sound_system.lua) e i tasti non contano. Chi non e' letto da nessuno si muove soltanto.
Che un comando letto faccia tutto o solo una parte non si ricava da solo: lo dicono PARTE e SOLO_SRS, con il motivo. Lo script si ferma se un nome non esiste piu',
se un comando "in parte" non e' piu' letto, o se un suggerimento "(no function)" non va d'accordo col codice.
Senza argomenti stampa conto ed elenchi, e controlla il capitolo 1 e le figure 01_stato_*.svg. Con --scrivi li aggiorna; gli elenchi di REALISMO.md si copiano da qui."""
import pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools"))
from dcs_lua import run

FUORI = {"STICK_HIDE_F", "STICK_HIDE_R"}
PARTE = {
    "UHF_FUNC": "T/R+G in DCS vale T/R, la guardia si sente solo con SRS", "GUNS_L": "uno solo fa sparare tutti", "GUNS_R": "uno solo fa sparare tutti",
    "BOMB_ARM": "TAIL arma solo la CBU-55, non guarda la spoletta montata", "TCN_FUNC": "A/A senza distanza", "CM_INIT_CJ": "CHF si', JMR no", "PITOT_HEAT": "solo carico elettrico",
    "TEMP": "toglie solo coppia, due posizioni", "FM1_MODE": "RETRAN solo con SRS, HOME non fa niente", "RFM1_MODE": "come FM1_MODE",
    "FM2_MODE": "RETRAN solo con SRS, HOME non guida", "HF_MODE": "USB e LSB in AM, DATA e CW mute", "IFF_MASTER": "LOW uguale a NORM",
    "IFF_M2": "il codice e' sempre 0", "IFF_MC": "solo la prova, la quota non si trasmette", "IFF_AUDIO": "accende solo la prova di REPLY",
}
SOLO_SRS = {k: "interfono" for k in ("ICS_INT", "ICS_INT_V", "ICS_HM", "ICS_HM_V", "ICS_HOT")}
SOLO_SRS.update({k: "codici e risposte dell'IFF" for k in ("IFF_M1", "IFF_M3", "IFF_M4", "IFF_IDENT", "IFF_EMER", "IFF_1A", "IFF_1B", "IFF_3A", "IFF_3B", "IFF_3C", "IFF_3D")})
MORTI = {f"CODE_{i}": "OV10_LASER_CODE" for i in range(1, 5)}            # letti solo per scrivere questo parametro, che nessuno legge

righe = [r.split("\t") for r in run('dofile(M.."Cockpit/Scripts/controls.lua") for _, r in ipairs(controls) do print(r[1], r[2], r[7]) end').splitlines()]
nomi = [r[1] for r in righe if r[1] not in FUORI]
file = subprocess.check_output(["git", "-C", str(R), "ls-files", "mod/OV-10D/Cockpit", "mod/OV-10D/SRS", "fm/src", "avionics"], text=True).split()
testo = {}
for f in file:
    p = pathlib.Path(f)
    if p.suffix not in (".lua", ".h", ".cpp") or p.name in ("controls.lua", "command_defs.lua", "sound_system.lua", "clickable_defs.lua"): continue
    s = (R / f).read_text(encoding="utf8", errors="replace")
    testo[f] = re.sub(r"--.*" if p.suffix == ".lua" else r"//.*", "", s)
lua = "\n".join(t for f, t in testo.items() if f.endswith(".lua")); tutto = "\n".join(testo.values())
srs = testo["mod/OV-10D/SRS/autoload.lua"]
# nomi composti: SW(name .. "_" .. n) nelle testate della FM 1, SW("UHF_" .. n), "GUARD_AIR_" .. k
composti = set()
for a in re.findall(r'head\("(\w+)"\)', lua): composti |= {a + "_" + x for x in re.findall(r'\bS\("(\w+)"\)', testo["mod/OV-10D/Cockpit/Scripts/Systems/fm_hf_panel.lua"])}
composti |= {"UHF_" + x for x in re.findall(r'\bS\("(\w+)"\)', testo["mod/OV-10D/Cockpit/Scripts/Systems/uhf_panel.lua"])}
for a in re.findall(r'"(\w+_)" \.\. k', lua): composti |= {a + "L", a + "R"}


def letto(n):
    return n in composti or n in MORTI or re.search(rf"(?<![A-Za-z0-9_])(OV10_|SW_|OV10_SW_)?{n}(?![A-Za-z0-9_])", tutto) is not None


err = []
for n in [*PARTE, *SOLO_SRS, *MORTI]:
    if n not in nomi: err.append(f"{n}: non c'e' piu' in controls.lua")
for n in PARTE:
    if n in nomi and not letto(n): err.append(f"{n}: detto in parte, ma nessuno lo legge")
for n, p in MORTI.items():
    if len(re.findall(rf"\b{p}\b", tutto)) != 1: err.append(f"{n}: {p} adesso lo legge qualcuno")
for a, n, h in righe:                                                    # interfono: SRS legge l'argomento, 545 + posto e 553 + posto compresi
    if n in SOLO_SRS and n.startswith("ICS_") and not (re.search(rf"\barg\({a}\)", srs) or re.search(r"arg\(545 \+ i\)", srs) and re.search(r"arg\(553 \+ i\)", srs)): err.append(f"{n}: SRS non lo legge")
if "OV10_IFF_M3" not in srs: err.append("SRS non legge piu' l'IFF")
muti = [n for n in nomi if n not in SOLO_SRS and (n in MORTI or not letto(n))]
for a, n, h in righe:
    if "(no function)" in h and n not in muti and n not in SOLO_SRS: err.append(f"{n}: il suggerimento dice (no function), ma il codice lo legge")
gruppi = {"FUNZIONANO": [n for n in nomi if n not in PARTE and n not in SOLO_SRS and n not in muti], "IN PARTE": [n for n in nomi if n in PARTE],
          "SOLO CON SRS": [n for n in nomi if n in SOLO_SRS], "SI MUOVONO SOLTANTO": muti}
for g, l in gruppi.items(): print(f"{g} ({len(l)}): " + ", ".join(n + (f" ({PARTE[n]})" if n in PARTE else "") for n in l) + "\n")
T, (A, B, C, D) = len(nomi), map(len, gruppi.values())
assert T == A + B + C + D
print(f"TOTALE {T}")

# --- capitolo 1 e figure
FRASE = {"it": f"Dei {T} comandi dell’abitacolo, {A} funzionano davvero, {B} in parte, {C} solo con SRS, {D} si muovono soltanto.",
         "en": f"Of the {T} cockpit controls, {A} really work, {B} work in part, {C} only with SRS and {D} only move."}
CAP = {"it": "it/01_introduzione.md", "en": "en/01_introduction.md"}
RIGA = {"it": r"Dei \d+ comandi dell’abitacolo, .*", "en": r"Of the \d+ cockpit controls, .*"}
DIDA = {"it": (f"{T} comandi dell'abitacolo: quanti lavorano", f"{A} funzionano", ("in parte", "solo con SRS", "si muovono soltanto")),
        "en": (f"{T} cockpit controls: how many do something", f"{A} work", ("partly", "only with SRS", "only move"))}


def barra(l):
    tit, prima, voci = DIDA[l]; g = 'font-family="Bahnschrift, Segoe UI Semibold, Arial, sans-serif" font-size="22"'
    o = [f'<text x="30" y="44" {g} fill="#34463A" text-anchor="start" font-weight="700" xml:space="preserve">{tit}</text>']
    x, w = 30.0, 940 - 9
    for n, c, s in ((A, "#34463A", prima), (B, "#C98A00", B), (C, "#2F6690", C), (D, "#666B69", D)):
        k = w * n / T
        o += [f'<rect x="{x:g}" y="64" width="{k:g}" height="52" rx="0" fill="{c}"/>', f'<text x="{x + k / 2:g}" y="98" {g} fill="#fff" text-anchor="middle" font-weight="700" xml:space="preserve">{s}</text>']
        x += k + 3
    s = "    ".join(f"{n} {v}" for n, v in zip((B, C, D), voci))
    o.append(f'<text x="970" y="142" font-family="Segoe UI, Arial, sans-serif" font-size="17" fill="#666B69" text-anchor="end" xml:space="preserve">{s}</text>')
    return "\n".join(o)


for l in ("it", "en"):
    for p, schema, nuovo in ((R / "docs/manuale" / CAP[l], RIGA[l], FRASE[l]),
                             (R / f"docs/manuale/img/01_stato_{l}.svg", r'<text x="30" y="44"[\s\S]*?(?=\n<rect x="30" y="168")', barra(l))):
        raw = p.read_bytes().decode("utf8"); s = raw.replace("\r\n", "\n"); m = re.findall(schema, s)
        if len(m) != 1: err.append(f"{p.name}: riga del conteggio non trovata")
        elif m[0] != nuovo:
            if "--scrivi" in sys.argv:
                s = s.replace(m[0], nuovo); p.write_bytes((s.replace("\n", "\r\n") if "\r\n" in raw else s).encode("utf8")); print("aggiornato", p.name)
            else: err.append(f"{p.name}: conteggio vecchio, rilancia con --scrivi")
for e in err: print("ERRORE", e)
sys.exit(1 if err else 0)
