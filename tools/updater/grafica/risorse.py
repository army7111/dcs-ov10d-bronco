"""Icona, manifesto e dati di versione dell'exe: python -X utf8 tools/updater/grafica/risorse.py
Serve solo se cambiano icona.ico, updater.manifest o updater.rc. Il risultato (risorse_windows_amd64.syso) e' nella repo: per compilare basta Go."""
import glob, os, pathlib, struct, subprocess, tempfile
QUI = pathlib.Path(__file__).resolve().parent.parent
PF = os.environ["ProgramFiles(x86)"]
rc = pathlib.Path(sorted(glob.glob(PF + r"\Windows Kits\10\bin\10.*\x64\rc.exe"))[-1]); inc = pathlib.Path(PF) / "Windows Kits/10/Include" / rc.parent.parent.name
cv = sorted(glob.glob(PF + r"\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*\bin\Hostx64\x64\cvtres.exe") + glob.glob(os.environ["ProgramFiles"] + r"\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*\bin\Hostx64\x64\cvtres.exe"))[-1]
with tempfile.TemporaryDirectory() as t:
    subprocess.run([rc, "/nologo", f"/I{inc / 'um'}", f"/I{inc / 'shared'}", f"/fo{t}\\u.res", "updater.rc"], cwd=QUI, check=True)
    subprocess.run([cv, "/nologo", "/machine:x64", "/readonly", f"/out:{t}\\u.obj", f"{t}\\u.res"], check=True)
    b = bytearray(pathlib.Path(t, "u.obj").read_bytes())
struct.pack_into("<I", b, 4, 0)                          # la data: lo stesso ingresso deve dare gli stessi byte
tab, n = struct.unpack_from("<II", b, 8)
for i in range(n):                                       # i simboli senza sezione (@comp.id, @feat.00) il compilatore di Go non li accetta
    q = tab + 18 * i
    if b[q:q + 8] in (b"@comp.id", b"@feat.00"): struct.pack_into("<Ih", b, q + 8, 0, 1)
for i in range(struct.unpack_from("<H", b, 2)[0]):       # la sezione di debug contiene il percorso della cartella temporanea: si azzera
    q = 20 + 40 * i; mis, da = struct.unpack_from("<II", b, q + 16)
    if b[q:q + 8] == b".debug$S": b[da:da + mis] = bytes(mis)
(QUI / "risorse_windows_amd64.syso").write_bytes(b); print("risorse_windows_amd64.syso", len(b))
