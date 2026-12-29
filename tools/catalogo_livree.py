"""Prepara il catalogo delle livree che l'updater mostra: python -X utf8 tools/catalogo_livree.py --zip CARTELLA --out CARTELLA [--updater OV-10D_Updater.exe]

Per ogni livree/<id>/scheda.json (nome, nota, autore, anno; `mod` se e' una di quelle della mod) con accanto foto.jpg, prende CARTELLA/<id>.zip o la cartella
CARTELLA/<id>, la fa passare dall'updater vero (stessi controlli che fara' da chi la installa, immagini convertite in DDS) e scrive in --out:
<id>.zip, <id>.jpg e catalogo.json. Vanno tutti nella release `livree` di GitHub, che non deve essere "latest":

    gh release upload livree --clobber OUT/*          (la prima volta: gh release create livree --latest=false ...)

Il catalogo si carica per ultimo: finche' non c'e', nessuno vede gli zip nuovi."""
import argparse, hashlib, io, json, os, pathlib, re, subprocess, sys, tempfile, zipfile
from PIL import Image
RAD = pathlib.Path(__file__).resolve().parent.parent
FOTO = (640, 360)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--zip", type=pathlib.Path, required=True); p.add_argument("--out", type=pathlib.Path, required=True); p.add_argument("--updater", type=pathlib.Path, default=RAD / "tools/updater/OV-10D_Updater.exe")
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); voci = []
    schede = sorted((RAD / "livree").glob("*/scheda.json"), key=lambda f: (json.loads(f.read_text(encoding="utf-8")).get("ordine", 50), f.parent.name))
    for f in schede:
        i = f.parent.name; s = json.loads(f.read_text(encoding="utf-8"))
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,40}", i): sys.exit(f"{i}: il nome della cartella puo' avere solo minuscole, cifre, - e _")
        for k in ("nome", "nota"):
            if not all(s.get(k, {}).get(l) for l in ("it", "en")): sys.exit(f"{i}: manca {k} in italiano o in inglese")
        im = Image.open(f.parent / "foto.jpg").convert("RGB")
        if im.size != FOTO: sys.exit(f"{i}: foto.jpg e' {im.size}, deve essere {FOTO}")
        b = io.BytesIO(); im.save(b, "JPEG", quality=88, optimize=True); (a.out / f"{i}.jpg").write_bytes(b.getvalue())
        v = dict(id=i, nome=s["nome"], nota=s["nota"], autore=s.get("autore", ""), anno=str(s.get("anno", "")), foto=f"{i}.jpg")
        if s.get("mod"):
            if not (RAD / "mod/OV-10D/Liveries/OV-10D-Open" / s["mod"] / "description.lua").exists(): sys.exit(f"{i}: la mod non ha la livrea {s['mod']}")
            voci.append(v | dict(mod=s["mod"])); print("nella mod ", i); continue
        da = next((x for x in (a.zip / f"{i}.zip", a.zip / i) if x.exists()), None) or sys.exit(f"{i}: non trovo {a.zip / i}.zip")
        with tempfile.TemporaryDirectory(prefix="livree_") as t:
            m = pathlib.Path(t) / "DCS/Mods/aircraft/OV-10D-Open"; m.mkdir(parents=True); (m / "entry.lua").write_text('local self_ID = "OV-10D Bronco (open source)"\nversion = "99.0",\n'); (pathlib.Path(t) / "DCS/Logs").mkdir()
            tx = m / "Textures"; tx.mkdir(); [os.link(x, tx / x.name) if x.drive == tx.drive else (tx / x.name).write_bytes(x.read_bytes()) for x in (RAD / "mod/OV-10D/Textures").glob("ov10d_open*_diff.dds")]
            r = subprocess.run([str(a.updater), "-silenzioso", "-lingua", "it", "-cartella", str(pathlib.Path(t) / "DCS"), "-livrea", str(da)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW); testo = r.stdout.decode("utf-8", "replace")
            q = list((pathlib.Path(t) / "DCS/Liveries/OV-10D-Open").glob("*")) if r.returncode == 0 else []
            if len(q) != 1 or "Mancano" in testo: sys.exit(f"{i}: l'updater non la accetta: {testo}")
            d = (q[0] / "description.lua").read_text(encoding="utf-8-sig"); d = re.sub(r'(?m)^[ \t]*name\s*=.*$', lambda _: f'name = {json.dumps(s["nome"]["en"], ensure_ascii=False)}', d, count=1); (q[0] / "description.lua").write_text(d, encoding="utf-8", newline="\n"); (q[0] / "anteprima.jpg").write_bytes(b.getvalue())
            f_ = io.BytesIO()
            with zipfile.ZipFile(f_, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for x in sorted(q[0].iterdir()): z.writestr(zipfile.ZipInfo(f"{i}/{x.name}", (2026, 1, 1, 0, 0, 0)), x.read_bytes(), zipfile.ZIP_DEFLATED)      # data fissa: stessi file, stessa impronta
        (a.out / f"{i}.zip").write_bytes(f_.getvalue()); voci.append(v | dict(zip=f"{i}.zip", sha256=hashlib.sha256(f_.getvalue()).hexdigest(), byte=len(f_.getvalue()))); print(f"{len(f_.getvalue()) / 1e6:6.1f} MB ", i)
    (a.out / "catalogo.json").write_text(json.dumps(dict(versione=1, livree=voci), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"); print(len(voci), "livree nel catalogo")


main()
