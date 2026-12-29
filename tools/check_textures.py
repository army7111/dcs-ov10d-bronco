"""
Mipmap di tutte le DDS della mod: python -X utf8 tools/check_textures.py
Con le texture su medio o basso DCS parte da un livello piu' piccolo: la catena deve arrivare a 1x1, il file deve avere la misura esatta
e i livelli 1-3 devono avere le stesse medie del livello 0: colore pesato con l'alfa, trasparenza, dati.
E ogni texture nostra citata da un modello (.edm) deve esistere.
"""
import io, math, re, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
MOD = Path(__file__).resolve().parent.parent / "mod/OV-10D"
LIMIT = 4.0                                         # /255, scarto ammesso fra le medie


def one(f):
    b = f.read_bytes()
    h, w = struct.unpack_from("<II", b, 12)
    n, cc = struct.unpack_from("<I", b, 28)[0], b[84:88]
    if b[:4] != b"DDS " or cc not in (b"DXT1", b"DXT5", b"BC5U"): return [f"formato {cc}"]
    bad, full, p, mean = [], int(math.log2(max(w, h))) + 1, 128, []
    data = cc == b"BC5U" or any(k in f.name for k in ("roughmet", "_mask", "lightmap"))      # numeri, non colori: come in make_dds.py
    if w & (w - 1) or h & (h - 1): bad.append(f"{w}x{h}: lati non potenza di 2")
    if n != full: bad.append(f"{n} livelli invece di {full}")
    for k in range(n):
        W, H = max(1, w >> k), max(1, h >> k)
        size = ((W + 3) // 4) * ((H + 3) // 4) * (8 if cc == b"DXT1" else 16)
        if k < 4 and p + size <= len(b):
            hd = bytearray(b[:128])
            struct.pack_into("<2I", hd, 12, H, W); struct.pack_into("<I", hd, 28, 1)
            a = np.asarray(Image.open(io.BytesIO(bytes(hd) + b[p:p + size])).convert("RGBA"), np.float32)
            if data: mean.append(a.mean((0, 1), dtype=np.float64))
            elif "_glow" in f.name: mean.append(a[..., 3:].mean((0, 1), dtype=np.float64))           # il modello ne usa solo l'alfa
            else:                                   # il colore si media in luce lineare
                al = a[..., 3:]
                mean.append(np.append((((a[..., :3] / 255) ** 2.2 * al).sum((0, 1), dtype=np.float64) / max(al.sum(dtype=np.float64), 1)) ** (1 / 2.2) * 255, al.mean(dtype=np.float64)))
        p += size
    if p != len(b): bad.append(f"{len(b)} byte invece di {p}")
    for k, m in enumerate(mean[1:], 1):
        d = np.abs(m - mean[0]).max()
        if d > LIMIT: bad.append(f"livello {k}: medie diverse di {d:.1f}/255")
    return bad


def modelli(dds):
    """texture ov10* citate dagli .edm e assenti fra le DDS"""
    err, n = [], 0
    for f in sorted(MOD.rglob("*.edm")):
        for s in sorted({x.decode().lower() for x in re.findall(rb"(?i)ov10[a-z0-9]*_\w*?(?:diff|normal|roughmet|_on|glow|lightmap|mask)(?=\0)", f.read_bytes())}):
            n += 1
            if s not in dds: err.append((f.name, f"cita {s}, che non c'e'"))
    return err + ([] if n else [("modelli", "nessuna texture trovata negli .edm: controllo cieco")]), n


if __name__ == "__main__":
    F = sorted(MOD.rglob("*.dds"))
    with ProcessPoolExecutor(6) as ex:
        err = [(f.name, e) for f, l in zip(F, ex.map(one, F)) for e in l]
    em, citate = modelli({f.stem.lower() for f in F}); err += em
    for n, e in err: print("ERRORE", n, e)
    print("texture", len(F), "citate dai modelli", citate, "ERRORI", len(err))
    sys.exit(1 if err or not F else 0)
