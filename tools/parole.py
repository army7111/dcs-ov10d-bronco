"""Parole e percorsi di chi sviluppa: non devono finire nello zip (pacchetto.py) ne' su GitHub (pubblica.sh).

    python -X utf8 tools/parole.py --albero SHA       controlla ogni file di un albero di git, binari compresi; uscita 1 se trova qualcosa
    python -X utf8 tools/parole.py FILE ...           controlla dei file

Le parole personali stanno fuori dalla repo, in ~/.ov10/parole_vietate.txt (una per riga, # = commento): se il file manca ci si ferma. Qui e nei messaggi
non si scrivono mai: si dice "parola personale n. 1". Una parola che e' anche comune va scritta nel file col separatore di percorso, senno' ferma tutto.
"""
import getpass, io, pathlib, subprocess, sys, zipfile
ELENCO = pathlib.Path.home() / ".ov10/parole_vietate.txt"
PROGETTO = ("github.com/army7111/", "army7111/dcs-ov10d-bronco")          # l'indirizzo del progetto e' voluto, anche se somiglia a un nome utente
NOSTRA = "OV" + "-10"                                                     # spezzato: questo file non deve trovare se stesso
GENERICHE = (("cartella utente di Windows", "C:/" + "Users/"), ("cartella di lavoro", "E:/" + NOSTRA), ("cartella dei rami", NOSTRA + "_rami"), ("cartella provvisoria", "scratch" + "pad"),
             ("chiave privata", "PRIVATE" + " KEY"))


def carica():
    if not ELENCO.is_file():
        sys.exit(f"MANCA {ELENCO}: servono le parole personali da tenere fuori (una per riga). Senza quel file non si controlla niente, quindi ci si ferma.")
    mie = [r.strip() for r in ELENCO.read_text(encoding="utf-8-sig").splitlines() if r.strip() and not r.startswith("#")]
    if not mie: sys.exit(f"{ELENCO} e' vuoto: ci si ferma.")
    v = [(f"parola personale n. {i}", p) for i, p in enumerate(mie, 1)] + [("nome utente di Windows", getpass.getuser()), *GENERICHE]
    return [(n, p.lower().replace("\\", "/")) for n, p in v]


def cerca(b, parole):
    """nomi delle parole trovate nei byte b, in UTF-8 e in UTF-16, con le barre girate in un verso solo (anche quelle raddoppiate dei testi di programma)"""
    if b[:4] == b"PK\x03\x04":                                                # missioni .miz: sono zip, si guarda anche dentro
        with zipfile.ZipFile(io.BytesIO(b)) as z: b += b"".join(b"\n" + i.filename.encode() + b"\n" + z.read(i) for i in z.infolist())
    b = b.lower(); trovate = []
    for cod in ("utf-8", "utf-16-le"):
        u, d = "\\".encode(cod), "/".encode(cod); t = b.replace(u + u, d).replace(u, d)
        for p in PROGETTO: t = t.replace(p.encode(cod), b"")
        trovate += [n for n, p in parole if p.encode(cod) in t and n not in trovate]
    return trovate


def albero(sha):
    """(nome, byte) di ogni file dell'albero"""
    righe = [r.split("\t", 1) for r in subprocess.run(["git", "ls-tree", "-r", "-z", sha], capture_output=True, check=True).stdout.decode("utf-8").split("\0") if r]
    with subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as g:
        for testa, nome in righe:
            g.stdin.write(testa.split()[2].encode() + b"\n"); g.stdin.flush()
            n = int(g.stdout.readline().split()[2]); b = g.stdout.read(n); g.stdout.read(1); yield nome, b
        g.stdin.close()


def main():
    parole = carica(); a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    cose = albero(a[1]) if a[0] == "--albero" else ((f, pathlib.Path(f).read_bytes()) for f in a)
    n = male = 0
    for nome, b in cose:
        n += 1; t = cerca(b, parole) + [f"{x} (nel nome)" for x in cerca(nome.encode("utf-8"), parole)]
        if t: male += 1; print(f"  {nome}: {', '.join(t)}")
    print(f"parole e percorsi personali: {n} file letti, {male} da ripulire")
    sys.exit(1 if male else 0)


if __name__ == "__main__":
    main()
