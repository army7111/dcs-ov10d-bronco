"""Peso al decollo dei carichi pronti e carburante interno massimo: python -X utf8 tools/check_carichi.py

Legge mod/OV-10D/UnitPayloads/OV-10D-Open.lua. Un carico pronto non puo' portarsi il carburante: quando a pieno si passano i 14444 lb il nome deve dirlo ("fuel max 69%"), e con la
percentuale giusta, al numero intero piu' vicino: sbaglia al massimo di 8 lb, meno di quanto si brucia rullando. Uscita 1 se un nome sbaglia. Lo richiama anche tools/check_module.py: chi cambia un peso o una stazione se ne accorge li'.

Pesi nostri: Weapons.lua, attraverso tools/dcs_module.py. Pesi delle armi di serie: datamine di Quaggles, ramo master letto il 29/12/2026; se DCS li cambia vanno riletti."""
import pathlib, re, sys

LB = 0.45359237
MOD = pathlib.Path(__file__).resolve().parent.parent / "mod/OV-10D"
MAX = 14444                   # lb al decollo [NATOPS OV-10D 1-64]
COLPI = 41                    # lb: 19 kg di colpi delle M60C che DCS aggiunge a M_empty [registro di diagnosi, commento a M_empty in OV-10D.lua]
PILONI = 132                  # lb la coppia [NATOPS OV-10D, FO-5]: contati interi con un'ala carica, come sull'aereo vero; DCS aggiunge add_mass per il solo pilone carico
SERIE = {                     # kg, pieno
    "{4F977A2A-CD25-44df-90EF-164BFA2AE72F}": 115.76, "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}": 114.5, "{647C5F26-BDD1-41e6-A371-8DE1E4CC0E94}": 120.1,      # LAU-68: M156, M151, M257
    "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}": 289.02, "{FD90A1DC-9147-49FA-BF56-CB83EF0BD32B}": 290.6, "{CAE48299-A294-4bad-8EE6-89EFC5DCDF00}": 226.8,     # LAU-10, LAU-61, SUU-25
    "{90321C8E-7ED1-47D4-A160-E074D5ABD902}": 118, "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}": 228, "{AIM-9M-ON-ADAPTER}": 126.73,                              # Mk 81, Mk 82, AIM-9M di serie
}


def carichi():
    """[(nome, {stazione: CLSID})] nell'ordine del file"""
    t = (MOD / "UnitPayloads/OV-10D-Open.lua").read_text(encoding="utf-8").replace("\r", "")
    return [(n, {int(s): c for c, s in re.findall(r'\["CLSID"\] = "([^"]+)", \["num"\] = (\d+)', p)}) for n, p in re.findall(r'\["name"\] = "([^"]+)",\n\t\t\t\["pylons"\] = \{(.*?)\n\t\t\t\}', t, re.S)]


def esamina(d):
    """d = dcs_module.load()[0]. Restituisce [(nome, peso dei carichi, peso al decollo, percentuale di carburante, errore o "")], pesi in lb"""
    kg = dict(SERIE)
    for k, v in d.items():
        if m := re.fullmatch(r"loadout\.(\d+)\.CLSID", k): kg[v] = float(d[f"loadout.{m[1]}.Weight"])
    vuoto, fuel = float(d["aircraft.M_empty"]) / LB + COLPI, float(d["aircraft.M_fuel_max"]) / LB
    out = []
    for nome, st in carichi():
        w = sum(kg[c] for c in st.values()) / LB + (PILONI if {6, 7} & set(st) else 0)
        pct = min(100, round((MAX - vuoto - w) / fuel * 100))
        scritto = re.search(r"fuel max (\d+)%$", nome)
        giusto = pct == (int(scritto[1]) if scritto else 100)
        out.append((nome, w, vuoto + w + fuel, pct, "" if giusto else f'nel nome {scritto[0] if scritto else "nessun avviso"}, dovrebbe dire {"fuel max %d%%" % pct if pct < 100 else "niente"}'))
    return out


if __name__ == "__main__":
    from dcs_module import load
    r = esamina(load()[0])
    print(f'{"":3}{"carichi":>8}{"decollo":>9}{"carb.":>7}   lb; decollo col carburante interno pieno; quota massima')
    for i, (nome, w, tot, pct, err) in enumerate(r, 1): print(f"{i:2} {w:8.0f}{tot:9.0f}{pct:6}%   {nome}" + (f"   ERRORE: {err}" if err else ""))
    n = sum(1 for x in r if x[4]); print("carichi pronti:", len(r), "- tutto a posto" if not n else f"- {n} errori"); sys.exit(bool(n or not r))
