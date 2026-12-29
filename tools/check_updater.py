"""Prova l'updater (tools/updater) compilato adesso: python -X utf8 tools/check_updater.py [cartella per le foto della finestra]

Tutto in una cartella temporanea dal nome scomodo (spazi, accenti, &, parentesi quadre), con zip finti piccoli e un server HTTP locale al posto di GitHub.
Non tocca la vera Saved Games, non guarda se DCS gira davvero, disegna la finestra fuori dallo schermo. Codice d'uscita 1 se qualcosa non torna."""
import _winapi, hashlib, http.server, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time, zipfile
RAD = pathlib.Path(__file__).resolve().parent; SENZA = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS}
TMP = pathlib.Path(tempfile.mkdtemp(prefix="agg_")); BASE = TMP / "Salvàti è più & [1] (x)"; TEMPORANEI = TMP / "tèmp"; TEMPORANEI.mkdir(parents=True); EXE = TMP / "compilato" / "OV-10D_Updater.exe"
errori = 0; FOTO = sys.argv[1] if len(sys.argv) > 1 else ""


def verifica(nome, *cose):
    global errori; male = [d for ok, d in cose if not ok]; errori += bool(male); print("ERRORE" if male else "ok    ", nome, *(["->"] + male if male else []))


def entry(v, modulo="OV-10D Bronco (open source)"): return f'local self_ID = "{modulo}"\r\ndeclare_plugin(self_ID, {{\r\n\tversion       = "{v}",\r\n}})\r\n'


def fai_zip(v, extra=None, modulo="OV-10D Bronco (open source)"):
    r = f"OV-10D_Bronco_{v}/"; m = r + "OV-10D-Open/"; f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(m + "entry.lua", entry(v, modulo)); z.writestr(m + "bin/OV10D_FM.dll", b"MZ" + os.urandom(3000)); z.writestr(m + f"Shapes/solo_{v}.edm", os.urandom(200000)); z.writestr(m + "Doc/è così.txt", "ciao")
        z.writestr(r + "Missioni/OV10_PRIMO_VOLO.miz", "missione " + v); z.writestr(r + "LEGGIMI.txt", "x")
        for k, c in (extra or {}).items(): z.writestr(k, c)
    return f.getvalue()


def zip_flir(v):                       # con l'interruttore del FLIR acceso, come nella entry.lua vera
    f = io.BytesIO(); a = zipfile.ZipFile(io.BytesIO(fai_zip(v)))
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z: [z.writestr(n, b"local FLIR_DLL = true\n" + a.read(n) if n.endswith("entry.lua") else a.read(n)) for n in a.namelist()]
    return f.getvalue()


class Finto(http.server.BaseHTTPRequestHandler):
    release, file, stato, html, cadute, riprese, fetta, muto = [], {}, 200, False, 0, 0, 5, 0
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/repos/army7111/dcs-ov10d-bronco/releases"): c, b = Finto.stato, b"<html>accedi al Wi-Fi</html>" if Finto.html else json.dumps(Finto.release if Finto.stato == 200 else {"message": "Not Found"}).encode()
        else: b = Finto.file.get(self.path); c = 200 if b is not None else 404; b = b or b""
        if time.time() < Finto.muto and self.path.endswith(".zip"): self.close_connection = True; return      # nessuna risposta: la rete non c'e'
        da = int((self.headers.get("Range") or "bytes=0-")[6:-1])
        if da: c = 206; Finto.riprese += 1
        self.send_response(c); self.send_header("Content-Length", str(len(b) - da)); self.send_header("Content-Range", f"bytes {da}-{len(b) - 1}/{len(b)}") if da else None; self.end_headers()
        if Finto.cadute and self.path.endswith(".zip"): Finto.cadute -= 1; self.wfile.write(b[da:da + len(b) // Finto.fetta]); self.close_connection = True      # la linea cade
        else: self.wfile.write(b[da:])


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Finto); threading.Thread(target=srv.serve_forever, daemon=True).start(); API = f"http://127.0.0.1:{srv.server_port}"


def pubblica(*vv, stato=200, hash_=None, digest=True, byte=None, programma=None, hash_programma=None):
    """vv: (versione, zip). Mette in fila anche una bozza e un'etichetta strana, da ignorare"""
    Finto.stato = stato; Finto.file = {}; Finto.release = [dict(tag_name="v9.9.9", draft=True, prerelease=False, body="", name="", assets=[]), dict(tag_name="prova", draft=False, prerelease=False, body="", name="", assets=[])]
    for v, b in vv:
        h = hash_ or hashlib.sha256(b).hexdigest(); n = f"OV-10D_Bronco_{v}.zip"; Finto.file["/" + n] = b if byte is None else b[:byte]
        Finto.release.append(dict(tag_name="v" + v, draft=False, prerelease=True, name="OV-10D " + v, body=f"## Novità\n- è la {v}\n\nSHA-256: `{h}`", assets=[dict(name=n, state="uploaded", size=len(b), browser_download_url=f"{API}/{n}", digest="sha256:" + h if digest else None)]))
    if programma: Finto.file["/u.exe"] = programma; Finto.release[-1]["assets"].insert(0, dict(name="OV-10D_Updater.exe", state="uploaded", size=len(programma), browser_download_url=f"{API}/u.exe", digest="sha256:" + (hash_programma or hashlib.sha256(programma).hexdigest())))


def lancia(dcs, *arg, processi="nessuno_ov10", exe=None):
    a = [str(exe or EXE), "-silenzioso", "-lingua", "it", "-api", API, "-processi", processi, "-savedgames", str(BASE), *(["-cartella", str(dcs)] if dcs else []), *(str(x).lower() if str(x).startswith("-") else str(x) for x in arg)]
    r = subprocess.run(a, capture_output=True, timeout=90, env={**os.environ, "TEMP": str(TEMPORANEI), "TMP": str(TEMPORANEI)}, **SENZA)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def scrivi(p, b):                      # un programma appena chiuso puo' restare impegnato per un attimo
    for i in range(20):
        try: p.write_bytes(b); return
        except OSError: time.sleep(.5)
    p.write_bytes(b)


n = 0
def nuova(v=None):
    """una cartella DCS finta con tasti, un'altra mod e, se v, la mod installata"""
    global n; n += 1; d = BASE / f"DCS n° {n}"
    for f, t in {"Config/Input/OV-10D-Open/joystick/x.diff.lua": "tasti", "Mods/aircraft/Altra-Mod/entry.lua": 'local self_ID = "Altra"\nversion = "1"'}.items(): (d / f).parent.mkdir(parents=True, exist_ok=True); (d / f).write_text(t)
    if v:
        m = d / "Mods/aircraft/OV-10D-Open"; (m / "bin").mkdir(parents=True); (m / "entry.lua").write_text(entry(v)); (m / "bin/OV10D_FM.dll").write_text("vecchia"); (m / "file_vecchio.txt").write_text("via"); os.chmod(m / "file_vecchio.txt", 0o444)
    return d


def foto(d): return {str(p.relative_to(d)): p.read_bytes() if p.is_file() else None for p in sorted(d.rglob("*")) if "OV-10D_Aggiorna" not in p.parts}
def ver(d):
    f = d / "Mods/aircraft/OV-10D-Open/entry.lua"; return re.search(r'version\s*=\s*"([^"]+)"', f.read_text())[1] if f.exists() else None
def integra(d, prima, c, o, codice): return (c == codice, f"codice {c} invece di {codice}: {o}"), (foto(d) == prima, "la cartella è cambiata"), (not (d / "OV-10D_Aggiorna/nuova").exists() and not (d / "OV-10D_Aggiorna/in_uscita/OV-10D-Open").exists(), "resti"), (not list(TEMPORANEI.glob("OV-10D_*")), "resti in TEMP")


def comune():
    """quello che serve a piu' di una parte"""
    global Z9, Z10, ENORME, fuori
    BASE.mkdir(exist_ok=True); fuori = TMP / "livree"; fuori.mkdir(); (fuori / "mia.dds").write_text("x"); Z9, Z10 = fai_zip("0.1.9"), fai_zip("0.1.10")
    b = bytearray(fai_zip("0.1.10", {f"OV-10D_Bronco_0.1.10/OV-10D-Open/g{i}": "x" for i in range(700)})); i = 0
    while (i := b.find(b"PK\x01\x02", i)) >= 0: b[i + 24:i + 28] = b"\xf0\xff\xff\xff" if b"/g" in b[i + 46:i + 100] else b[i + 24:i + 28]; i += 46
    ENORME = bytes(b); pubblica(("0.1.10", Z10))


W = "OV-10D_Aggiorna"; RIS, RISA = W + "/copia_di_riserva/OV-10D-Open", W + "/copia_di_riserva/OV-10A-Open"; k, kt = "Config/Input/{}/joystick/x.diff.lua", "Config/Input/{}/tastiera/y.diff.lua"
def fermo(nome, codice, *arg, **k):
    d = nuova("0.1.2"); prima = foto(d); c, o = lancia(d, *arg, **k); verifica(nome, *integra(d, prima, c, o, codice)); return o


def prima_del_nome(v="0.1.2"):
    d = nuova(v); a = d / "Mods/aircraft"; (a / "OV-10D-Open").rename(a / "OV-10A-Open"); (a / "OV-10A-Open/entry.lua").write_text(entry(v, "OV-10A Bronco (open source)")); (a / "OV-10A-Open/bin/OV10D_FM.dll").rename(a / "OV-10A-Open/bin/OV10A_FM.dll")
    (d / "Config/Input/OV-10D-Open").rename(d / "Config/Input/OV-10A-Open"); return d


def mano(d, v="0.1.10", coda=""):                      # la versione nuova copiata a mano
    m = d / "Mods/aircraft/OV-10D-Open"; m.mkdir(); (m / "entry.lua").write_text(entry(v) + coda); return m
def tastiera(d): q = d / kt.format("OV-10A-Open"); q.parent.mkdir(); q.write_text("tastiera")


def parte0():
    pubblica(("0.1.10", Z10), ("0.1.9", Z9)); d = nuova("0.1.2"); prima = foto(d)
    c, o = lancia(d, "-Prova"); verifica("prova a vuoto", *integra(d, prima, c, o, 0), ("0.1.10" in o, o))
    c, o = lancia(d); m = d / "Mods/aircraft/OV-10D-Open"
    verifica("aggiornamento, 0.1.10 batte 0.1.9", (c == 0, o), (ver(d) == "0.1.10", ver(d)), (not (m / "file_vecchio.txt").exists(), "resta un file vecchio"), ((d / RIS / "file_vecchio.txt").exists(), "manca la riserva"), ((m / "Doc/è così.txt").exists(), "nome con accenti"),
             ((d / "Config/Input/OV-10D-Open/joystick/x.diff.lua").read_text() == "tasti", "tasti toccati"), ((d / "Mods/aircraft/Altra-Mod/entry.lua").exists(), "altra mod toccata"), ((d / "Missions/OV10_PRIMO_VOLO.miz").read_text() == "missione 0.1.10", "missione"),
             (sorted(p.name for p in (d / "Mods/aircraft").iterdir()) == ["Altra-Mod", "OV-10D-Open"], "cartelle in più fra le mod"), (not list(TEMPORANEI.glob("OV-10D_*")), "resti in TEMP"), ("Fatto" in o, o))
    prima = foto(d); c, o = lancia(d); verifica("già aggiornato", *integra(d, prima, c, o, 10))
    (d / "Missions/OV10_PRIMO_VOLO.miz").write_text("mia"); pubblica(("0.2.0", fai_zip("0.2.0"))); c, o = lancia(d)
    verifica("secondo aggiornamento: una sola riserva", (c == 0 and ver(d) == "0.2.0", o), ([p.name for p in (d / "OV-10D_Aggiorna").rglob("solo_*")] == ["solo_0.1.10.edm"], "riserva"), ((d / "Missions/OV10_PRIMO_VOLO.miz.vecchia").read_text() == "mia", "missione modificata persa"))

    pubblica(("0.1.10", Z10)); d = nuova(); c, o = lancia(d); verifica("prima installazione", (c == 0 and ver(d) == "0.1.10", o), (not (d / RIS).exists(), "riserva inutile"))
    pubblica(("0.1.10", Z10), digest=False); d = BASE / "DCS vuota"; d.mkdir(); c, o = lancia(d); verifica("prima installazione senza Mods, hash dal testo", (c == 0 and ver(d) == "0.1.10", o))
    d = BASE / "DCS.openbeta"; d.mkdir(); c, o = lancia(None); verifica("cartella trovata da sola", (c == 0 and ver(d) == "0.1.10", o)); shutil.rmtree(d)

    pubblica(("0.1.10", Z10))
    for l, v, testo in (("it", "0.1.2", "versione nuova"), ("en", "0.1.2", "new version"), ("it", "0.1.10", "già la versione"), ("it", None, "non è installata")):
        f = TMP / f"finestra_{l}_{v}.png"; a = subprocess.run([str(EXE), "-lingua", l, "-api", API, "-cartella", str(nuova(v)), "-foto", str(f)], capture_output=True, timeout=60, **SENZA); verifica(f"finestra {l} {v}", (a.returncode == 0 and f.exists() and testo in a.stdout.decode("utf-8", "replace"), a.stdout + a.stderr))
        if FOTO and f.exists(): shutil.copy(f, FOTO)


def parte1():
    fermo("DCS aperto", 3, processi=pathlib.Path(sys.executable).stem)
    pubblica(("0.1.10", Z10), hash_="0" * 64); fermo("hash sbagliato", 4)
    pubblica(("0.1.10", Z10), byte=len(Z10) // 2); fermo("scaricamento interrotto", 2)
    b = Z10[:len(Z10) // 2]; pubblica(("0.1.10", b)); fermo("zip troncato ma con hash giusto", 4)
    b = bytearray(fai_zip("0.1.10")); i = b.find(b"solo_0.1.10.edm") + 15; b[i:i + 60000] = b"\xff" * 60000; pubblica(("0.1.10", bytes(b))); fermo("zip rovinato dentro", 4)
    for p in ("../../fuori.txt", "OV-10D_Bronco_0.1.10/OV-10D-Open/../../../fuori.txt", "OV-10D_Bronco_0.1.10/OV-10D-Open/..\\..\\fuori.txt", "/fuori.txt", "C:/fuori.txt", "OV-10D_Bronco_0.1.10/OV-10D-Open/x.txt:flusso"):
        pubblica(("0.1.10", fai_zip("0.1.10", {p: "male"}))); fermo("percorso maligno " + p, 4)
    verifica("niente fuori posto", (not list(TMP.rglob("fuori.txt")), "fuori.txt esiste"))
    pubblica(("0.1.10", fai_zip("0.1.10", modulo="Altro aereo"))); fermo("zip di un'altra mod", 4)
    pubblica(("0.1.10", fai_zip("0.1.8"))); fermo("versione diversa dentro lo zip", 4)
    pubblica(("0.1.10", Z10)); fermo("ripristino dopo un errore a metà", 1, "-Guasto", "scambio")

    d = nuova("0.1.2"); prima = foto(d)
    with open(d / "Mods/aircraft/OV-10D-Open/bin/OV10D_FM.dll", "rb"): c, o = lancia(d)
    verifica("file in uso", *integra(d, prima, c, o, 1))
    d = nuova("0.1.2"); (d / "OV-10D_Aggiorna/in_uscita").mkdir(parents=True); shutil.move(d / "Mods/aircraft/OV-10D-Open", d / "OV-10D_Aggiorna/in_uscita/OV-10D-Open"); c, o = lancia(d)
    verifica("ripresa dopo un arresto a metà", (c == 0 and ver(d) == "0.1.10", o), ((d / RIS / "file_vecchio.txt").exists(), "riserva persa"))

    d = nuova("0.1.2"); mi = d / "Missions/OV10_PRIMO_VOLO.miz"; li = "Liveries/OV-10D-Open/Mia/description.lua"; f = d / "Mods/aircraft/OV-10D-Open" / li; f.parent.mkdir(parents=True); f.write_text("mia"); mi.parent.mkdir(); mi.write_text("mia")
    for v in ("0.1.3", "0.1.4", "0.1.5", "0.1.6"): pubblica((v, fai_zip(v))); c, o = lancia(d)
    tuoi = d / "OV-10D_Aggiorna/file_tuoi"; verifica("dopo quattro aggiornamenti: livrea e missione del pilota ci sono ancora", (c == 0 and ver(d) == "0.1.6", o), ([p.read_text() for p in tuoi.rglob("description.lua")] == ["mia"], "livrea persa"), (any(p.read_text() == "mia" for p in mi.parent.glob("*.vecchia*")), "missione persa"), (sorted(p.name for p in tuoi.rglob("*") if p.is_file()) == ["description.lua", "file_vecchio.txt"], "file nostri messi fra i suoi"), ([p.name for p in (d / "OV-10D_Aggiorna").rglob("solo_*")] == ["solo_0.1.5.edm"], "piu' riserve"))
    pubblica(("0.1.10", Z10)); d = nuova(); (d / "bin").mkdir(); (d / "bin/DCS.exe").write_text("x"); prima = foto(d); c, o = lancia(d); verifica("cartella del programma DCS rifiutata", *integra(d, prima, c, o, 5))
    prima = foto(BASE); c, o = lancia(BASE); verifica("Saved Games al posto di DCS rifiutata", *integra(BASE, prima, c, o, 5));
    pubblica(("0.1.10", ENORME)); o = fermo("disco troppo piccolo", 1); verifica("  lo dice", ("Spazio insufficiente" in o, o))
    pubblica(stato=503); o = fermo("GitHub guasto", 2); verifica("  dice il numero", ("503" in o, o)); Finto.html = True; pubblica(); o = fermo("Wi-Fi con pagina di accesso", 2); verifica("  lo dice", ("Non riesco a collegarmi" in o, o)); Finto.html = False; pubblica(("0.1.10", Z10))

    vera = nuova("0.1.2") / "Mods/aircraft/OV-10D-Open"; d = nuova(); _winapi.CreateJunction(str(vera), str(d / "Mods/aircraft/OV-10D-Open")); prima = foto(vera); c, o = lancia(d)
    verifica("junction", (c == 5, o), (foto(vera) == prima, "cartella vera cambiata"), (os.path.isjunction(d / "Mods/aircraft/OV-10D-Open"), "junction sparita")); os.rmdir(d / "Mods/aircraft/OV-10D-Open")
    d = nuova("0.1.2"); _winapi.CreateJunction(str(fuori), str(d / "Mods/aircraft/OV-10D-Open/Liveries")); lancia(d); lancia(d, "-Forza")
    verifica("junction dentro la mod: non si entra a cancellare", (ver(d) == "0.1.10", ver(d)), ((fuori / "mia.dds").exists(), "cancellato il contenuto collegato"))
    d = nuova("0.1.2"); (d / "Mods/aircraft/OV-10D-Open/.git").write_text("gitdir: x"); prima = foto(d); c, o = lancia(d); verifica("cartella git", *integra(d, prima, c, o, 5))
    d = nuova("0.1.2"); (d / "Mods/aircraft/OV-10D-Open/entry.lua").write_text("altro"); prima = foto(d); c, o = lancia(d); verifica("cartella con un'altra mod", *integra(d, prima, c, o, 5))


def parte2():
    # fino alla 0.2.0 la mod si chiamava OV-10A-Open
    pubblica(("0.1.10", Z10)); d = prima_del_nome(); a = d / "Mods/aircraft"
    l = a / "OV-10A-Open/Liveries/OV-10A-Open/Mia/description.lua"; l.parent.mkdir(parents=True); l.write_text("mia"); r = d / "OV-10D_Aggiorna/copia_di_riserva/OV-10A-Open/mio_prima.txt"; r.parent.mkdir(parents=True); r.write_text("mio")
    c, o = lancia(d, "-Prova"); verifica("nome di prima: prova a vuoto", (c == 0 and (a / "OV-10A-Open").exists() and not (a / "OV-10D-Open").exists(), o), (not (d / k.format("OV-10D-Open")).exists(), "tasti copiati"))
    c, o = lancia(d); verifica("nome di prima: passaggio a OV-10D-Open", (c == 0 and ver(d) == "0.1.10", o), (not (a / "OV-10A-Open").exists(), "resta la cartella di prima"), ((d / RISA / "bin/OV10A_FM.dll").exists(), "manca la riserva"), ((d / k.format("OV-10D-Open")).read_text() == "tasti" and (d / k.format("OV-10A-Open")).read_text() == "tasti", "tasti"),
             ("riportati" in o and "0.1.2" in o and "Attenzione" not in o, o), (len(list((d / "OV-10D_Aggiorna/file_tuoi").rglob("mio_prima.txt"))) == 1 and not r.exists(), "riserva di prima"))
    (d / k.format("OV-10D-Open")).write_text("nuovi"); pubblica(("0.1.11", fai_zip("0.1.11"))); c, o = lancia(d); t = d / "OV-10D_Aggiorna/file_tuoi"
    verifica("  aggiornamento dopo: tasti nuovi salvi, livrea messa da parte, una riserva", (c == 0 and ver(d) == "0.1.11", o), ((d / k.format("OV-10D-Open")).read_text() == "nuovi", "tasti nuovi persi"), (len(list(t.rglob("Liveries/OV-10A-Open/Mia/description.lua"))) == 1, "livrea persa"), (not list(t.rglob("*.dll")), "la DLL di prima presa per un file del pilota"), ([p.name for p in (d / "OV-10D_Aggiorna").rglob("solo_*")] == ["solo_0.1.10.edm"], "riserva"))
    pubblica(("0.1.10", Z10)); d = prima_del_nome(); prima = foto(d); c, o = lancia(d, "-Guasto", "scambio"); verifica("nome di prima: errore a metà, non cambia nulla", *integra(d, prima, c, o, 1))
    d = prima_del_nome(); shutil.copytree(prima_del_nome() / "Mods/aircraft/OV-10A-Open", d / "OV-10D_Aggiorna/in_uscita/OV-10A-Open"); shutil.rmtree(d / "Mods/aircraft/OV-10A-Open", onexc=lambda f, p, e: (os.chmod(p, 0o666), f(p))); c, o = lancia(d)
    verifica("nome di prima: ripresa dopo un arresto a metà", (c == 0 and ver(d) == "0.1.10", o), ((d / RISA / "file_vecchio.txt").exists() and not (d / "Mods/aircraft/OV-10A-Open").exists(), "riserva"))
    d = prima_del_nome(); m = d / "Mods/aircraft/OV-10D-Open"; m.mkdir(); (m / "entry.lua").write_text(entry("0.1.10")); c, o = lancia(d); verifica("copiata a mano accanto a quella di prima: resta solo la nuova", (c == 0 and ver(d) == "0.1.10", o), (not (d / "Mods/aircraft/OV-10A-Open").exists(), "due copie"))


def parte3():
    d = prima_del_nome(); (d / "Liveries/OV-10A-Open/Mia").mkdir(parents=True); (d / "Liveries/OV-10A-Open/Mia/description.lua").write_text("mia"); tenuto = open(d / "Mods/aircraft/OV-10A-Open/bin/OV10A_FM.dll"); c, o = lancia(d); tenuto.close()
    verifica("nome di prima, file in uso: lo dice e non indica riserve inesistenti", (c == 0 and ver(d) == "0.1.10", o), ("Non sono riuscito a spostare" in o and "conservata" not in o and "Toglila" not in o, o), ((d / "Mods/aircraft/OV-10A-Open/entry.lua").exists(), "cartella di prima persa"),
             ((d / "Liveries/OV-10D-Open/Mia/description.lua").exists() and (d / "Liveries/OV-10A-Open/Mia/description.lua").exists() and "livree" in o, "livree"))
    c, o = lancia(d); verifica("  rilanciato, la toglie", (c == 0 and not (d / "Mods/aircraft/OV-10A-Open").exists() and (d / RISA / "entry.lua").exists(), o))
    d = prima_del_nome(); tastiera(d); shutil.rmtree(d / "Mods/aircraft/OV-10A-Open", onexc=lambda f, p, e: (os.chmod(p, 0o666), f(p))); mano(d); c, o = lancia(d, "-Prova"); fatto = (d / k.format("OV-10D-Open")).exists(); c, o = lancia(d)
    verifica("tutto a mano, poi lo strumento: i tasti arrivano lo stesso", (c == 10 and "riportati" in o and not fatto, o), ((d / k.format("OV-10D-Open")).exists() and (d / kt.format("OV-10D-Open")).exists(), "tasti"), (not (d / "Config/Input/OV-10D-Open.copia_in_corso").exists(), "resti"))
    d = prima_del_nome(); tastiera(d); q = d / k.format("OV-10D-Open"); q.parent.mkdir(parents=True); q.write_text("nuovi"); c, o = lancia(d); verifica("tasti già presenti sul nome nuovo: non li tocca e lo dice", (c == 0 and q.read_text() == "nuovi" and not (d / kt.format("OV-10D-Open")).exists() and "non li ho toccati" in o, o))
    d = prima_del_nome(); tastiera(d); q = open(d / kt.format("OV-10A-Open"), "r+b"); import msvcrt; msvcrt.locking(q.fileno(), msvcrt.LK_NBLCK, 5); c, o = lancia(d); q.seek(0); msvcrt.locking(q.fileno(), msvcrt.LK_UNLCK, 5); q.close(); meta = (d / "Config/Input/OV-10D-Open").exists(); c2, o2 = lancia(d)
    verifica("copia dei tasti fallita a metà: niente mezze copie, e riprova dopo", (c == 0 and "copia a mano" in o and not meta, o), ("riportati" in o2 and (d / kt.format("OV-10D-Open")).exists(), o2))
    d = prima_del_nome(); mano(d, coda="-- FLIR_DLL = false"); c, o = lancia(d); verifica("due copie: due riserve, ognuna con la sua versione", ("FLIR_DLL" in (d / RIS / "entry.lua").read_text() and "0.1.2" in (d / RISA / "entry.lua").read_text(), "riserve"), ("(0.1.10) è conservata" in o and "(0.1.2) è conservata" in o, o))
    d = prima_del_nome(); mano(d, "0.1.12"); c, o = lancia(d); verifica("due copie, quella a mano più nuova: avvisa", (c == 10 and "OV-10A-Open" in o and "Attenzione" in o, o))
    d = prima_del_nome(); (d / "OV-10D_Aggiorna/in_uscita").mkdir(parents=True); (d / "Mods/aircraft/OV-10A-Open").rename(d / "OV-10D_Aggiorna/in_uscita/OV-10A-Open"); mano(d, "0.1.5"); pubblica(("0.1.10", ENORME)); c, o = lancia(d); pubblica(("0.1.10", Z10))
    verifica("arresto di prima, copia a mano, errore: non rimette la seconda copia", (c != 0 and not (d / "Mods/aircraft/OV-10A-Open").exists(), o), ((d / RISA / "entry.lua").exists(), "riserva"))
    vera = prima_del_nome() / "Mods/aircraft/OV-10A-Open"; d = nuova(); _winapi.CreateJunction(str(vera), str(d / "Mods/aircraft/OV-10A-Open")); prima = foto(vera); c, o = lancia(d)
    verifica("nome di prima, junction", (c == 5 and ver(d) is None, o), (foto(vera) == prima, "cartella vera cambiata")); os.rmdir(d / "Mods/aircraft/OV-10A-Open")


def parte4():
    (BASE / "Scaricati").mkdir(); z = BASE / "Scaricati/OV-10D_Bronco_0.1.10 (1).zip"; z.write_bytes(Z10)
    pubblica(stato=404); o = fermo("versioni non trovate", 2); verifica("  lo dice", ("Su GitHub non trovo" in o, o))
    d = nuova("0.1.2"); c, o = lancia(d, "-Zip", z); verifica("zip locale senza GitHub", (c == 0 and ver(d) == "0.1.10" and "Nota" in o, o))
    d = nuova("0.1.2"); c, o = lancia(d, z); verifica("zip trascinato sul programma", (c == 0 and ver(d) == "0.1.10", o))
    pubblica(("0.1.10", Z9)); fermo("zip locale diverso da quello pubblicato", 4, "-Zip", z)
    pubblica(("0.1.10", Z10)); d = nuova("0.3"); prima = foto(d); c, o = lancia(d, "-Zip", z); verifica("zip più vecchio rifiutato", *integra(d, prima, c, o, 10)); c, o = lancia(d, "-Zip", z, "-Forza"); verifica("zip più vecchio con -forza", (c == 0 and ver(d) == "0.1.10", o))

    pubblica(("0.1.10", Z10)); Finto.cadute, Finto.riprese = 3, 0; d = nuova("0.1.2"); c, o = lancia(d); verifica("la linea cade tre volte: riprende da dov'era", (c == 0 and ver(d) == "0.1.10", o), (Finto.cadute == 0 and Finto.riprese == 3, f"cadute rimaste {Finto.cadute}, riprese {Finto.riprese}"))
    r = subprocess.run([str(EXE), "-silenzioso", "-api", "http://192.0.2.1:80", "-cartella", str(nuova("0.1.2"))], capture_output=True, timeout=30, **SENZA); verifica("indirizzo di prova solo su questo PC", (r.returncode == 1 and not r.stdout, r.stdout))
    pubblica(("0.1.10", Z10)); Finto.release[-1]["assets"][0]["browser_download_url"] = "https://example.com/z.zip"; fermo("scaricamento da un altro sito", 4)

    pubblica(("0.1.10", Z10)); Finto.cadute, Finto.riprese, Finto.fetta = 60, 0, 70; d = nuova("0.1.2"); c, o = lancia(d); Finto.fetta = 5; verifica("la linea cade sessanta volte ma va avanti", (c == 0 and ver(d) == "0.1.10", o), (Finto.riprese == 60, str(Finto.riprese))); Finto.cadute = 0
    Finto.muto = time.time() + .7; d = nuova("0.1.2"); c, o = lancia(d); verifica("rete assente per un po': aspetta e lo dice", (c == 0 and ver(d) == "0.1.10" and "riprovo" in o, o)); Finto.muto = 0

    # il programma aggiorna se stesso: due compilati diversi solo in coda (Windows ignora i byte in piu')
    q = TMP / "mio"; q.mkdir(); io_ = q / "OV-10D_Updater (1).exe"; vecchio = EXE.read_bytes() + b"vecchio"; nuovo = EXE.read_bytes()
    scrivi(io_, vecchio); pubblica(("0.1.10", Z10), programma=nuovo); d = nuova("0.1.2"); c, o = lancia(d, exe=io_); verifica("aggiorna se stesso, poi la mod", (c == 0 and ver(d) == "0.1.10" and "Aggiorno questo programma" in o, o), (io_.read_bytes() == nuovo, "programma vecchio"))
    c, o = lancia(d, exe=io_); verifica("  al giro dopo pulisce e non si ripete", (c == 10 and "questo programma" not in o, o), ([x.name for x in q.iterdir()] == [io_.name], "resti"))
    scrivi(io_, vecchio); pubblica(("0.1.10", Z10), programma=nuovo, hash_programma="0" * 64); d = nuova("0.1.2"); c, o = lancia(d, exe=io_); verifica("programma nuovo rovinato: resta quello che c'è e la mod si aggiorna", (c == 0 and ver(d) == "0.1.10", o), (io_.read_bytes() == vecchio and len(list(q.iterdir())) == 1, "sostituito"), ("Non ho potuto aggiornare questo programma" in o, o))
    scrivi(io_, vecchio); pubblica(("0.1.10", Z10), programma=b"MZ non parte"); d = nuova("0.1.2"); c, o = lancia(d, exe=io_); verifica("programma nuovo che Windows non fa partire: torna quello di prima e la mod si aggiorna", (c == 0 and ver(d) == "0.1.10" and "Non ho potuto aggiornare questo programma" in o, o), (io_.read_bytes() == vecchio, "sostituito")); lancia(d, exe=io_); verifica("  e non restano pezzi", ([x.name for x in q.iterdir()] == [io_.name], str(list(q.iterdir()))))
    pubblica(("0.1.10", Z10), programma=nuovo); d = nuova("0.1.2"); c, o = lancia(d, "-prova", exe=io_); verifica("prova a vuoto: non tocca il programma", (c == 0 and io_.read_bytes() == vecchio, o))
    q2 = TMP / "sviluppo"; q2.mkdir(); (q2 / "go.mod").write_text("x"); (q2 / "u.exe").write_bytes(vecchio); d = nuova("0.1.2"); c, o = lancia(d, exe=q2 / "u.exe"); verifica("appena compilato: non si sostituisce", (c == 0 and (q2 / "u.exe").read_bytes() == vecchio, o))


def parte5():
    # quello che hanno trovato i revisori
    tolta = lambda d: (not (d / W / "da_finire.txt").exists() and not (d / W / "missioni").exists() and not (d / W / "da_buttare").exists(), "resti")
    o = fermo("l'antivirus toglie una DLL appena estratta", 1, "-Guasto", "antivirus"); verifica("  dice quale", ("bin/OV10D_FM.dll" in o and "antivirus" in o, o))
    o = fermo("l'antivirus la toglie dopo lo scambio: torna quella di prima", 1, "-Guasto", "antivirus dopo"); verifica("  lo dice", ("Ho rimesso la versione di prima" in o, o))
    d = prima_del_nome(); q = d / "Liveries/OV-10A-Open/Mia/a.lua"; q.parent.mkdir(parents=True); q.write_text("x"); c, o = lancia(d, "-Guasto", "ucciso"); a_meta = (c == 9 and ver(d) == "0.1.10" and not (d / "Missions").exists())
    f = TMP / "finire.png"; r = subprocess.run([str(EXE), "-lingua", "it", "-api", API, "-cartella", str(d), "-foto", str(f)], capture_output=True, timeout=60, **SENZA); s = r.stdout.decode("utf-8", "replace"); Finto.riprese = 0; tolto = Finto.file.pop("/OV-10D_Bronco_0.1.10.zip"); c, o = lancia(d); Finto.file["/OV-10D_Bronco_0.1.10.zip"] = tolto
    verifica("programma ucciso dopo lo scambio: la finestra lo dice", (a_meta and "Completa" in s, s)); shutil.copy(f, FOTO) if FOTO else None
    verifica("  e si finisce senza riscaricare", (c == 0 and "Fatto" in o, o), ((d / "Missions/OV10_PRIMO_VOLO.miz").exists(), "missioni"), ((d / k.format("OV-10D-Open")).exists() and (d / "Liveries/OV-10D-Open/Mia/a.lua").exists(), "tasti o livree"), ((d / RISA / "entry.lua").exists() and not (d / "Mods/aircraft/OV-10A-Open").exists(), "riserva"), tolta(d))
    pubblica(stato=503); d = nuova("0.1.2"); (d / W / "in_uscita").mkdir(parents=True); shutil.move(d / "Mods/aircraft/OV-10D-Open", d / W / "in_uscita/OV-10D-Open"); c, o = lancia(d); verifica("PC spento a metà e GitHub guasto: la mod torna lo stesso", (c == 2 and ver(d) == "0.1.2" and "rimesso al suo posto" in o, o))
    pubblica(("0.1.10", zip_flir("0.1.10"))); d = nuova("0.1.2"); e = d / "Mods/aircraft/OV-10D-Open/entry.lua"; e.write_text("local FLIR_DLL = false\n" + entry("0.1.2")); c, o = lancia(d); verifica("FLIR spento dal pilota: resta spento", (c == 0 and "local FLIR_DLL = false" in e.read_text() and "FLIR" in o, o))
    pubblica(("0.1.11", zip_flir("0.1.11"))); c, o = lancia(d); verifica("  anche la volta dopo", (c == 0 and "local FLIR_DLL = false" in e.read_text() and ver(d) == "0.1.11", o)); d = nuova("0.1.2"); lancia(d); verifica("  chi non l'aveva spento lo tiene acceso", ("local FLIR_DLL = true" in (d / "Mods/aircraft/OV-10D-Open/entry.lua").read_text(), ""))
    pubblica(("0.1.10", Z10)); d = nuova(); lancia(d); q = d / "Mods/aircraft/OV-10D-Open/Doc/è così.txt"; time.sleep(3.1); q.write_text("mio"); [(pubblica((v, fai_zip(v))), lancia(d)) for v in ("0.1.11", "0.1.12")]; t = [p for p in (d / W / "file_tuoi").rglob("*") if p.is_file()]
    verifica("file nostro cambiato dal pilota: messo da parte, e solo quello", ([(p.name, p.read_text()) for p in t] == [("è così.txt", "mio")], str(t)), tolta(d))
    d = nuova("0.1.2"); lancia(d); c, o = lancia(d, "-Forza"); verifica("reinstallata la stessa: la riserva resta quella di prima", (c == 0 and "0.1.2" in (d / RIS / "entry.lua").read_text(), o), tolta(d))
    d = nuova("0.1.2"); pubblica(("0.1.3", fai_zip("0.1.3"))); lancia(d); pubblica(("0.1.4", fai_zip("0.1.4")))
    with open(d / RIS / "entry.lua"): c, o = lancia(d)
    verifica("riserva in uso: si indica quella buona, e quella vecchia resta intera", (c == 0 and "(0.1.3) è conservata" in o and "in_uscita" in o, o), ((d / RIS / "bin/OV10D_FM.dll").exists(), "riserva rovinata")); c, o = lancia(d); lancia(d, "-Forza"); verifica("  la volta dopo si mette a posto", ("0.1.3" in (d / RIS / "entry.lua").read_text() and not (d / W / "in_uscita/OV-10D-Open").exists(), o))
    pubblica(("0.1.10", Z10)); d = prima_del_nome(); L = d / "Liveries"; (L / "OV-10A-Open/Vera").mkdir(parents=True); (L / "OV-10A-Open/Vera/a.lua").write_text("x"); _winapi.CreateJunction(str(fuori), str(L / "OV-10A-Open/Mia")); c, o = lancia(d); verifica("livrea collegata: lo dice", (c == 0 and "collegamenti" in o and "Mia" in o and (L / "OV-10D-Open/Vera/a.lua").exists(), o)); os.rmdir(L / "OV-10A-Open/Mia")
    d = prima_del_nome(); L = d / "Liveries"; (L / "OV-10A-Open/Vera").mkdir(parents=True); (L / "OV-10A-Open/Vera/a.lua").write_text("x"); (L / "OV-10D-Open").mkdir(); _winapi.CreateJunction(str(fuori), str(L / "OV-10D-Open/Mia")); c, o = lancia(d); verifica("livree nuove fatte di soli collegamenti: non si toccano", (c == 0 and os.path.isjunction(L / "OV-10D-Open/Mia"), o)); os.rmdir(L / "OV-10D-Open/Mia")
    d = nuova("0.1.2"); q = d / "Missions/OV10_PRIMO_VOLO.miz"; q.parent.mkdir(); q.write_text("mia"); c, o = lancia(d); verifica("missione cambiata dal pilota: dice dove sta", ("OV10_PRIMO_VOLO.miz.vecchia" in o, o))
    d = prima_del_nome(); L = d / "Liveries/OV-10A-Open/Tante"; L.mkdir(parents=True); [(L / f"{i}.dds").write_bytes(b"x" * 20000) for i in range(300)]; r = []; f = threading.Thread(target=lambda: r.append(lancia(d))); f.start()
    while f.is_alive() and ver(d) != "0.1.10": time.sleep(.005)
    r.append(lancia(d)); f.join(); verifica("due insieme durante la copia delle livree", (len(list((d / "Liveries/OV-10D-Open/Tante").iterdir())) == 300, "livree perse"), (sorted(x[0] for x in r) in ([0, 10], [0, 0], [0, 1]), str(r)))
    q = TMP / "accanto"; q.mkdir(); shutil.copy(EXE, q / "u.exe"); [(q / n).write_bytes(b"non e' una DLL") for n in ("dwmapi.dll", "uxtheme.dll", "winhttp.dll", "WindowsCodecs.dll", "comctl32.dll", "version.dll")]; f = q / "f.png"
    r = subprocess.run([str(q / "u.exe"), "-lingua", "it", "-api", API, "-cartella", str(nuova("0.1.2")), "-foto", str(f)], capture_output=True, timeout=60, **SENZA); verifica("DLL estranee accanto al programma: ignorate", (r.returncode == 0 and f.exists(), str(r.returncode) + r.stderr.decode("utf-8", "replace")[:300]))

def parte6():
    # secondo giro dei revisori
    M = "Mods/aircraft/OV-10D-Open"; T = W + "/file_tuoi"; tuoi = lambda d: sorted(p.name for p in (d / T).rglob("*") if p.is_file())
    def lucchetto(d, *arg):                # un altro programma tiene aperto un file della mod nuova, dopo lo scambio
        r = []; f = threading.Thread(target=lambda: r.append(lancia(d, "-Guasto", "antivirus dopo", *arg))); f.start(); q = d / M / "Shapes/solo_0.1.10.edm"; h = None
        while f.is_alive() and h is None:
            try: h = open(q, "rb")
            except OSError: time.sleep(.001)
        f.join(); return r[0], h
    d = nuova("0.1.2"); (c, o), h = lucchetto(d); a_meta = c == 1 and not (d / M / "bin/OV10D_FM.dll").exists() and "Non ho cambiato nulla" not in o; h.close() if h else None
    pubblica(stato=503); c, o2 = lancia(d); verifica("mod rimasta a metà: al rilancio torna quella di prima, anche senza GitHub", (a_meta, o), (ver(d) == "0.1.2" and (d / M / "bin/OV10D_FM.dll").exists(), o2))
    pubblica(("0.1.10", Z10)); d = nuova(); (c, o), h = lucchetto(d); h.close() if h else None; a_meta = c == 1 and "in_uscita" not in o and "incompleta" in o; c, o2 = lancia(d); verifica("  e alla prima installazione si reinstalla da sola", (a_meta, o), (c == 0 and (d / M / "bin/OV10D_FM.dll").exists(), o2))
    d = nuova("0.1.2"); lancia(d); (d / M / "bin/OV10D_FM.dll").unlink(); f = TMP / "ripara.png"; r = subprocess.run([str(EXE), "-lingua", "it", "-api", API, "-cartella", str(d), "-foto", str(f)], capture_output=True, timeout=60, **SENZA); s = r.stdout.decode("utf-8", "replace"); c, o = lancia(d)
    verifica("DLL sparita più tardi: la finestra lo dice e si ripara", ("Ripara" in s and "OV10D_FM.dll" in s, s), (c == 0 and (d / M / "bin/OV10D_FM.dll").exists(), o), ("0.1.2" in (d / RIS / "entry.lua").read_text(), "riserva"))
    d = nuova(); lancia(d); [os.utime(p, (p.stat().st_atime, p.stat().st_mtime + 3600)) for p in (d / M).rglob("*") if p.is_file()]
    for v in ("0.1.11", "0.1.12"): pubblica((v, fai_zip(v))); c, o = lancia(d)
    verifica("date spostate di un'ora: niente falsi file del pilota", (tuoi(d) == [] and "cambiati da te" not in o, o + str(tuoi(d))))
    pubblica(("0.1.10", Z10)); d = nuova(); lancia(d); z = zipfile.ZipFile(io.BytesIO(fai_zip("0.1.11")))
    for n in z.namelist():
        if "/OV-10D-Open/" in n: q = d / M / n.split("/OV-10D-Open/")[1]; q.write_bytes(z.read(n)); os.utime(q, (time.time() - 3e5,) * 2)
    for v in ("0.1.12", "0.1.13"): pubblica((v, fai_zip(v))); c, o = lancia(d)
    verifica("versione estratta a mano sopra la nostra: niente falsi file del pilota", (set(tuoi(d)) <= {"solo_0.1.11.edm"}, str(tuoi(d))))
    d = nuova("0.1.2"); q = d / M / "Doc/è così.txt"; q.parent.mkdir(); q.write_text("mio"); os.utime(q, (time.time() + 600,) * 2)
    for v in ("0.1.11", "0.1.12"): pubblica((v, fai_zip(v))); c, o = lancia(d)
    verifica("mod messa a mano, file nostro modificato dal pilota: conservato", ("è così.txt" in tuoi(d), str(tuoi(d))))
    pubblica(("0.1.10", Z10)); d = nuova(); lancia(d); q = d / M / "Liveries/OV-10D-Open/VMO-1/a.dds"; q.parent.mkdir(parents=True); q.write_text("mio")
    for v in ("0.1.11", "0.1.12"): pubblica((v, fai_zip(v, {f"OV-10D_Bronco_{v}/OV-10D-Open/Liveries/OV-10D-Open/VMO-1/a.dds": "nostro"}))); c, o = lancia(d)
    verifica("livrea del pilota con lo stesso nome di una nostra uscita dopo: conservata", ([p.read_text() for p in (d / T).rglob("a.dds")] == ["mio"], str(tuoi(d))))
    pubblica(("0.1.10", Z10)); d = prima_del_nome(); lancia(d); c, o = lancia(d, "-Forza"); verifica("dopo il cambio di nome, Reinstalla: resta la riserva della versione di prima", (c == 0 and "0.1.2" in (d / RISA / "entry.lua").read_text() and not (d / RIS).exists(), o))
    d = nuova()
    for v in ("0.1.10", "0.1.11", "0.1.12"): pubblica((v, fai_zip(v))); c, o = lancia(d)
    verifica("missioni nostre mai toccate: si sostituiscono senza copie", (sorted(p.name for p in (d / "Missions").iterdir()) == ["OV10_PRIMO_VOLO.miz"] and (d / "Missions/OV10_PRIMO_VOLO.miz").read_text() == "missione 0.1.12", str(list((d / "Missions").iterdir()))), ("era diversa" not in o, o))
    pubblica(("0.1.10", Z10)); d = prima_del_nome(); q = d / "Liveries/OV-10A-Open/Mia/a.lua"; q.parent.mkdir(parents=True); q.write_text("x"); lancia(d); n_ = d / "Liveries/OV-10D-Open"; c_era = n_.exists(); shutil.rmtree(n_); c, o = lancia(d); verifica("livree copiate e poi cancellate: non tornano", (c_era and c == 10 and not n_.exists(), o))
    d = nuova(); [q.unlink() for q in (d / "Config/Input/OV-10D-Open").rglob("*") if q.is_file()]; mano(d); q = d / "Liveries/OV-10A-Open/Mia/a.lua"; q.parent.mkdir(parents=True); q.write_text("x"); r = subprocess.run([str(EXE), "-lingua", "it", "-api", API, "-cartella", str(d), "-foto", str(f)], capture_output=True, timeout=60, **SENZA); s = r.stdout.decode("utf-8", "replace"); verifica("livree da riportare: non parla di installazione interrotta", ("nome vecchio" in s and "fermata" not in s, s))
    d = nuova("0.1.2"); q = TMP / "blocco"; q.mkdir(); scrivi(q / "u.exe", EXE.read_bytes() + b"vecchio"); pubblica(("0.1.10", Z10), programma=EXE.read_bytes()); Finto.file["/u.exe"] = b""; i = time.time(); c, o = lancia(d, exe=q / "u.exe"); verifica("programma nuovo bloccato dall'antivirus: si va avanti subito", (c == 0 and ver(d) == "0.1.10" and "riprovo" not in o and time.time() - i < 15, f"{time.time() - i:.0f} s " + o))


PARTI = [parte0, parte1, parte2, parte3, parte4, parte5, parte6]


def tutte():
    """compila, poi lancia le parti insieme: ognuna e' un processo con le sue cartelle e il suo finto GitHub"""
    foto_ = sys.argv[1:2]
    r = subprocess.run(["pwsh", "-NoProfile", "-File", str(RAD / "updater/compila.ps1"), "-Out", str(EXE)], capture_output=True, text=True, errors="replace"); verifica("compilazione", (r.returncode == 0 and EXE.exists(), r.stdout + r.stderr))
    if errori: return
    go = os.environ.get("OV10_GO") or shutil.which("go") or r"C:\Program Files\Go\bin\go.exe"; p = [subprocess.Popen([go, "test", "."], cwd=RAD / "updater", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)]
    p += [subprocess.Popen([sys.executable, "-X", "utf8", __file__, *(foto_ or [""]), str(i), str(EXE)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **SENZA) for i in range(len(PARTI))]
    r = [x.communicate()[0].decode("utf-8", "replace") for x in p]; verifica("prove in Go", (p[0].returncode == 0, r[0]))
    for i, x in enumerate(p[1:]): print(r[i + 1], end=""); verifica(f"parte {i}", (x.returncode == 0, f"codice {x.returncode}"))


try:
    if len(sys.argv) > 3: EXE.parent.mkdir(parents=True); shutil.copy(sys.argv[3], EXE); comune(); PARTI[int(sys.argv[2])]()
    else: tutte()
finally:
    srv.shutdown()
    shutil.rmtree(TMP, onexc=lambda f, p, e: (os.chmod(p, 0o666), f(p)))
if len(sys.argv) <= 3: print("TUTTO A POSTO" if not errori else f"{errori} ERRORI")
sys.exit(bool(errori))
