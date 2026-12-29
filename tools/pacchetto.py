"""Pacchetto per chi prova la mod: uno zip con la mod pulita, due missioni, istruzioni, schede di prova e licenze. Accanto, l'updater (tools/updater) appena compilato.

    python -X utf8 tools/pacchetto.py [--out CARTELLA] [--dll-di PACCHETTO_DI_PRIMA.zip]

--dll-di: se il codice delle DLL non e' cambiato, riprende quelle del pacchetto indicato, gia' volate in DCS, invece di compilarle.

La versione e' sempre quella di entry.lua, la stessa che legge l'updater: l'etichetta della release su GitHub deve essere v<versione>.

La mod e' quella della cartella di lavoro (solo i file tracciati da git), ma con la diagnosi spenta: OV10_DEBUG = false in controls.lua e le due DLL
compilate con -Release, fuori da mod/. Non tocca la mod installata: si puo' fare anche con DCS aperto. In fondo rilegge lo zip e lo confronta.
"""
import argparse, datetime, hashlib, pathlib, re, shutil, subprocess, sys, tempfile, zipfile
RAD = pathlib.Path(__file__).resolve().parent.parent
MOD = RAD / "mod/OV-10D"
sys.path[:0] = [str(RAD / "tools"), str(RAD / "tools/dcs_test")]
import missione_completa, parole


def git(*a): return subprocess.run(["git", "-C", str(RAD), "-c", "core.quotepath=off", *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def dll(script, out):
    r = subprocess.run(["pwsh", "-NoProfile", "-File", str(RAD / script), "-Release", "-Out", str(out)], capture_output=True, text=True, errors="replace")
    assert r.returncode == 0 and out.exists(), r.stdout + r.stderr


def dll_di_prima(z, out):
    """solo se da quando quel pacchetto e' stato fatto il codice in fm/ e avionics/ e' lo stesso: le righe di solo commento non contano"""
    assert not git("status", "--porcelain", "--", "fm", "avionics"), "fm/ o avionics/ hanno modifiche non registrate"
    dove = ("fm/src", "fm/build.ps1", "avionics/src", "avionics/build.ps1")
    def codice(c): return {f: [r for r in git("show", f"{c}:{f}").splitlines() if not r.lstrip().startswith("//")] for f in git("ls-tree", "-r", "--name-only", c, "--", *dove).splitlines()}
    ora = codice("HEAD"); ultima = None
    for r in git("log", "--format=%H %ct", "--", *dove).splitlines():              # si torna indietro finche' il codice e' quello di adesso
        c, s = r.split()
        if codice(c) != ora: break
        ultima = datetime.datetime.fromtimestamp(int(s))
    with zipfile.ZipFile(z) as f:
        for n in ("OV10D_FM.dll", "OV10_AV.dll"):
            i = next(x for x in f.infolist() if x.filename.endswith("/bin/" + n)); fatta = datetime.datetime(*i.date_time)
            assert fatta > ultima, f"{n} e' del {fatta}, il codice del {ultima}: va ricompilata e rivolata"
            (out / n).write_bytes(f.read(i)); print(n, "ripresa da", pathlib.Path(z).name, hashlib.sha256(f.read(i)).hexdigest()[:16])


def main():
    a = argparse.ArgumentParser(); a.add_argument("--out", default=str(pathlib.Path.home() / "Downloads")); a.add_argument("--dll-di"); a = a.parse_args()
    sigla = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', (MOD / "entry.lua").read_text(encoding="utf-8"))[1]
    vietate = parole.carica()                                      # subito: senza elenco non si comincia nemmeno
    sporchi = [r for r in git("status", "--porcelain", "--", "mod", "fm/src", "avionics/src").splitlines()]
    versione = f"{sigla}, {datetime.date.today():%d/%m/%Y}"            # nella scheda: il commit locale no, su GitHub non esiste (pubblica.sh ne crea un altro)
    if sporchi: print("ATTENZIONE, file non registrati:", *sporchi, sep="\n  ")
    nome = f"OV-10D_Bronco_{sigla}"
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="pacchetto_"))
    try:
        base = tmp / nome; mod = base / "OV-10D-Open"
        for f in git("ls-files", "mod/OV-10D").splitlines():
            d = mod / pathlib.Path(f).relative_to("mod/OV-10D"); d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(RAD / f, d)
        c = mod / "Cockpit/Scripts/controls.lua"; t = c.read_bytes().decode("utf-8"); t, n = re.subn(r"(?m)^OV10_DEBUG = true\b", "OV10_DEBUG = false", t); assert n == 1, "OV10_DEBUG non trovato"; c.write_bytes(t.encode("utf-8"))
        for s, f in (("fm/build.ps1", "OV10D_FM.dll"), ("avionics/build.ps1", "OV10_AV.dll")): (mod / "bin" / f).unlink(missing_ok=True); a.dll_di or dll(s, mod / "bin" / f)
        if a.dll_di: dll_di_prima(a.dll_di, mod / "bin")
        for p in (False, True): missione_completa.scrivi(base / "Missioni", p)
        for f in ("LEGGIMI.txt", "SCHEDA_DI_PROVA.txt", "SCHEDA_DI_PROVA_EN.txt"):            # BOM e a capo di Windows: li apre bene anche il Blocco note vecchio
            t = (RAD / "tools/tester" / f).read_text(encoding="utf-8").replace("@VERSIONE@", versione); assert "@" not in t
            (base / f).write_bytes(("\ufeff" + t.replace("\n", "\r\n")).encode("utf-8"))
        (base / "Licenza").mkdir(); shutil.copyfile(RAD / "LICENSE.md", base / "Licenza/LICENSE.md")
        shutil.copytree(RAD / "LICENSES", base / "Licenza/LICENSES")       # stesso posto che nella repo: LICENSE.md rimanda a LICENSES/
        file = sorted(p for p in base.rglob("*") if p.is_file())
        for p in file:
            t = parole.cerca(p.read_bytes(), vietate); assert not t, (p.relative_to(base).as_posix(), t)
        out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True); z = out / (nome + ".zip"); parte = z.with_suffix(".parte")
        with zipfile.ZipFile(parte, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as f:
            for p in file: f.write(p, p.relative_to(tmp).as_posix())
        with zipfile.ZipFile(parte) as f:
            assert len(f.namelist()) == len(file)
            for p in file: assert hashlib.sha1(f.read(p.relative_to(tmp).as_posix())).digest() == hashlib.sha1(p.read_bytes()).digest(), p
        parte.replace(z)
        exe = out / "OV-10D_Updater.exe"; r = subprocess.run(["pwsh", "-NoProfile", "-File", str(RAD / "tools/updater/compila.ps1"), "-Out", str(exe)], capture_output=True, text=True, errors="replace"); assert r.returncode == 0, r.stdout + r.stderr
        b = exe.read_bytes(); t = parole.cerca(b, vietate)
        if b"PRIVATE" + b" KEY" not in b: t = [x for x in t if x != "chiave privata"]      # in minuscolo sono i messaggi d'errore della libreria di Go; una chiave vera e' scritta in maiuscolo
        assert not t, (exe.name, t)
        for p in (z, exe): print(hashlib.sha256(p.read_bytes()).hexdigest(), p.name)
        print(z, len(file), "file,", round(sum(p.stat().st_size for p in file) / 1e6), "MB aperto,", round(z.stat().st_size / 1e6), "MB zip,", versione + ", commit locale", git("rev-parse", "--short", "HEAD").strip() + ("+" if sporchi else ""))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
