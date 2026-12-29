"""
Scrive un PSD a livelli (8 bit, RGB) senza programmi esterni: livelli RGBA compressi in RLE, nomi unicode, livelli spenti, fusione normale o moltiplica,
immagine composta finale per chi non legge i livelli. Lo usa tools/kit_livree.py. Il formato e' quello pubblico di Adobe ("Photoshop File Formats Specification").
Qui c'e' anche componi(): la stessa somma dei livelli che fanno i programmi di disegno.
"""
import io, struct
import numpy as np
from PIL import Image


def righe_rle(a):
    """PackBits riga per riga di un canale (H, W) uint8: lunghezze delle righe e byte. Lo fa libtiff, una striscia per riga"""
    f = io.BytesIO()
    Image.fromarray(a).save(f, "TIFF", compression="packbits", tiffinfo={278: 1})
    b = f.getvalue()
    with Image.open(io.BytesIO(b)) as t:
        inizio, lung = t.tag_v2[273], t.tag_v2[279]
    if len(lung) != a.shape[0]:
        raise RuntimeError("libtiff non ha fatto una striscia per riga")
    return np.array(lung, ">u2").tobytes(), b"".join(b[i:i + n] for i, n in zip(inizio, lung))


def canale(a):
    n, d = righe_rle(a)
    return struct.pack(">H", 1) + n + d + b"\0" * (len(d) % 2)            # lunghezza pari: Pillow lo da' per scontato, agli altri non da' fastidio


def _livello(liv, W, H):
    """liv: dict(nome, rgba (H, W, 4) uint8 o None = vuoto, acceso, fusione 'norm' | 'mul ')"""
    a = liv["rgba"]
    x0 = y0 = x1 = y1 = 0
    if a is not None:
        r, c = np.flatnonzero(a[:, :, 3].any(1)), np.flatnonzero(a[:, :, 3].any(0))
        if len(r):
            y0, y1, x0, x1 = int(r[0]), int(r[-1]) + 1, int(c[0]), int(c[-1]) + 1
    dati = [canale(np.ascontiguousarray(a[y0:y1, x0:x1, i])) if y1 else struct.pack(">H", 0) for i in (3, 0, 1, 2)]
    corto = liv["nome"].encode("mac_roman", "replace")[:255]
    corto = bytes([len(corto)]) + corto
    corto += b"\0" * (-len(corto) % 4)
    u = liv["nome"].encode("utf-16-be")
    luni = struct.pack(">I", len(u) // 2) + u
    luni += b"\0" * (-len(luni) % 4)
    extra = struct.pack(">II", 0, 0) + corto + b"8BIMluni" + struct.pack(">I", len(luni)) + luni
    testa = struct.pack(">4iH", y0, x0, y1, x1, 4) + b"".join(struct.pack(">hI", i, len(d)) for i, d in zip((-1, 0, 1, 2), dati))
    testa += b"8BIM" + liv.get("fusione", "norm").encode() + bytes([liv.get("opacita", 255), 0, 0 if liv.get("acceso", True) else 2, 0])
    return testa + struct.pack(">I", len(extra)) + extra, b"".join(dati)


def scrivi(percorso, livelli, composta):
    """livelli dal basso verso l'alto; composta (H, W, 3) uint8"""
    H, W = composta.shape[:2]
    pezzi = [_livello(l, W, H) for l in livelli]
    info = struct.pack(">h", len(livelli)) + b"".join(p[0] for p in pezzi) + b"".join(p[1] for p in pezzi)
    info += b"\0" * (-len(info) % 4)
    ris = b"8BIM" + struct.pack(">HHI", 1005, 0, 16) + struct.pack(">IHHIHH", 72 << 16, 1, 1, 72 << 16, 1, 1)
    with open(percorso, "wb") as f:
        f.write(b"8BPS" + struct.pack(">H6xHIIHH", 1, 3, H, W, 8, 3))
        f.write(struct.pack(">I", 0) + struct.pack(">I", len(ris)) + ris)
        f.write(struct.pack(">II", len(info) + 8, len(info)) + info + struct.pack(">I", 0))
        r = [righe_rle(np.ascontiguousarray(composta[:, :, i])) for i in range(3)]
        f.write(struct.pack(">H", 1) + b"".join(x[0] for x in r) + b"".join(x[1] for x in r))


def componi(livelli, solo_accesi=True):
    """somma dei livelli, in virgola mobile 0..1"""
    out = None
    for l in livelli:
        if l["rgba"] is None or (solo_accesi and not l.get("acceso", True)):
            continue
        a = l["rgba"].astype(np.float32) / 255
        if out is None:
            out = np.ones(a.shape[:2] + (3,), np.float32)
        c, o = a[:, :, :3], a[:, :, 3:] * (l.get("opacita", 255) / 255)
        out = out * (1 - o) + (c * out if l.get("fusione") == "mul " else c) * o
    return out


def leggi(percorso):
    """rilegge un PSD con Pillow, che non sa niente di scrivi(): (composta, [(nome, rgba)]) dal basso. Serve al collaudo e all'esempio del kit.
    Pillow crede che i canali siano in ordine R G B A, mentre l'uso (e questo file) e' A R G B: qui si rimettono a posto"""
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(percorso) as im:
        composta = np.asarray(im.convert("RGB")).copy()
        nomi, quadri = [l[0].encode("latin-1").decode("mac_roman") for l in im.layers], [l[2] for l in im.layers]
    out = []
    for n, (nome, (x0, y0, x1, y1)) in enumerate(zip(nomi, quadri), 1):
        a = np.zeros(composta.shape[:2] + (4,), np.uint8)
        if x1 > x0 and y1 > y0:
            with Image.open(percorso) as im:
                im.seek(max(2, len(nomi)) if n == 1 else n)                  # seek(1) da solo resta sulla composta
                if n == 1: im.seek(1)
                a[y0:y1, x0:x1] = np.asarray(im)[y0:y1, x0:x1][:, :, (1, 2, 3, 0)]
        out.append((nome, a))
    return composta, out
