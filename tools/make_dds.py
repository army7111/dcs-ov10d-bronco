"""
Converte le texture PNG (sorgenti, fuori dalla mod) in DDS compressi con le mipmap, dentro la mod.

    python tools/make_dds.py [--force] [nome ...]

Sorgenti: blender/textures/*.png -> mod/OV-10D/Textures/*.dds; blender/textures/liveries/<cartella>/*.png -> Liveries/OV-10D-Open/<cartella>/*.dds.
Formati del manuale del plugin ED, pag. 10: BC1 senza alfa, BC3 con alfa, BC5 per le normali (rosso e verde, il blu lo ricava DCS).
Intestazioni come nei file dei moduli ufficiali: DXT1, DXT5, BC5U. Le mipmap del colore si calcolano in luce lineare, quelle delle normali si rinormalizzano.
Il codificatore e' nostro (nessun programma esterno): asse principale di ogni blocco 4x4 e due passate ai minimi quadrati. Dopo la scrittura il file
viene riletto con Pillow e confrontato col PNG: errore medio sopra 3/255 = fallito.
"""
import os, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
SRC, DST, LIV = ROOT / "blender/textures", ROOT / "mod/OV-10D/Textures", ROOT / "mod/OV-10D/Liveries/OV-10D-Open"
LIMIT = 3.0
ONLY_SOURCE = {f"ov10d_{n}_{s}" for n in ("grip", "levers", "pedal") for s in ("diff", "roughmet")}      # base delle versioni _worn: il modello non le usa
HALF = set()                                                                                              # sorgenti da dimezzare: nessuna. Le maschere delle scritte accese a meta lato erano illeggibili con le texture di DCS su basso


def blocks(a):
    """(H, W, C) -> (n, 16, C), con l'ultima riga e colonna ripetute se il lato non e' multiplo di 4"""
    h, w, c = a.shape
    a = np.pad(a, ((0, -h % 4), (0, -w % 4), (0, 0)), mode="edge")
    h, w, c = a.shape
    return a.reshape(h // 4, 4, w // 4, 4, c).transpose(0, 2, 1, 3, 4).reshape(-1, 16, c)


def q565(c):
    c = np.clip(c, 0, 255)
    r, g, b = np.rint(c[:, 0] * 31 / 255).astype(np.uint32), np.rint(c[:, 1] * 63 / 255).astype(np.uint32), np.rint(c[:, 2] * 31 / 255).astype(np.uint32)
    return r << 11 | g << 5 | b


def d565(v):
    r, g, b = v >> 11 & 31, v >> 5 & 63, v & 31
    return np.stack([r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2], 1).astype(np.float32)


def bc1_part(p):
    n = len(p)
    mean = p.mean(1, keepdims=True)
    d = p - mean
    cov = np.einsum("nij,nik->njk", d, d)
    ax = np.ones((n, 3), np.float32) + d[np.arange(n), np.abs(d).sum(2).argmax(1)] * 0.1
    for _ in range(6):                                # asse principale per potenze
        ax = np.einsum("nij,nj->ni", cov, ax)
        ax /= np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-9)
    t = np.einsum("nij,nj->ni", d, ax)
    c0, c1 = mean[:, 0] + ax * t.max(1, keepdims=True), mean[:, 0] + ax * t.min(1, keepdims=True)
    best, out = np.full(n, np.inf, np.float32), np.zeros((n, 3), np.uint32)
    for step in range(3):
        a, b = q565(c0), q565(c1)
        lo = a < b                                    # a > b = blocco a quattro colori
        a, b = np.where(lo, b, a), np.where(lo, a, b)
        e0, e1 = d565(a), d565(b)
        pal = np.stack([e0, e1, (2 * e0 + e1) / 3, (e0 + 2 * e1) / 3], 1)
        err = ((p[:, :, None] - pal[:, None]) ** 2).sum(3)
        k = err.argmin(2)
        k[a == b] = 0
        tot = np.take_along_axis(err, k[:, :, None], 2).sum((1, 2))
        bits = (k.astype(np.uint32) << (2 * np.arange(16, dtype=np.uint32))).sum(1, dtype=np.uint32)
        win = tot < best
        best = np.where(win, tot, best)
        out[win] = np.stack([a, b, bits], 1)[win]
        w = np.array([1, 0, 2 / 3, 1 / 3], np.float32)[k]                     # estremi migliori a indici fissi
        u = 1 - w
        aa, bb, ab = (w * w).sum(1), (u * u).sum(1), (w * u).sum(1)
        det = aa * bb - ab * ab
        ok = det > 1e-4
        x, y = np.einsum("ni,nij->nj", w, p), np.einsum("ni,nij->nj", u, p)
        det = np.where(ok, det, 1)[:, None]
        c0 = np.where(ok[:, None], (x * bb[:, None] - y * ab[:, None]) / det, mean[:, 0])
        c1 = np.where(ok[:, None], (y * aa[:, None] - x * ab[:, None]) / det, mean[:, 0])
    r = np.empty((n, 8), np.uint8)
    r[:, 0:4] = np.stack([out[:, 0], out[:, 1]], 1).astype("<u2").view(np.uint8).reshape(n, 4)
    r[:, 4:8] = out[:, 2:3].astype("<u4").view(np.uint8).reshape(n, 4)
    return r


def bc4_part(p):
    n = len(p)
    hi, lo = p.max(1), p.min(1)
    a, b = np.rint(hi).astype(np.int64), np.rint(lo).astype(np.int64)
    w = np.array([1, 0] + [(7 - i) / 7 for i in range(1, 7)], np.float32)
    pal = a[:, None] * w + b[:, None] * (1 - w)
    k = np.abs(p[:, :, None] - pal[:, None]).argmin(2).astype(np.uint64)
    k[a == b] = 0
    bits = (k << (3 * np.arange(16, dtype=np.uint64))).sum(1, dtype=np.uint64)
    r = np.empty((n, 8), np.uint8)
    r[:, 0], r[:, 1] = a, b
    r[:, 2:] = bits[:, None].astype("<u8").view(np.uint8).reshape(n, 8)[:, :6]
    return r


def encode(a, kind):
    p = blocks(a.astype(np.float32))
    parts = []
    for i in range(0, len(p), 65536):
        q = p[i:i + 65536]
        if kind == "BC1": parts.append(bc1_part(q[:, :, :3]))
        elif kind == "BC3": parts.append(np.concatenate([bc4_part(q[:, :, 3]), bc1_part(q[:, :, :3])], 1))
        else: parts.append(np.concatenate([bc4_part(q[:, :, 0]), bc4_part(q[:, :, 1])], 1))
    return np.concatenate(parts).tobytes()


def halve(a):
    h, w, c = a.shape
    if h > 1: a = (a[0:h // 2 * 2:2] + a[1:h // 2 * 2:2]) / 2
    if w > 1: a = (a[:, 0:w // 2 * 2:2] + a[:, 1:w // 2 * 2:2]) / 2
    return a


def header(w, h, mips, kind):
    size = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * (8 if kind == "BC1" else 16)
    cc = {"BC1": b"DXT1", "BC3": b"DXT5", "BC5": b"BC5U"}[kind]
    return (b"DDS " + struct.pack("<7I", 124, 0xA1007, h, w, size, 0, mips) + bytes(44) + struct.pack("<2I4s5I", 32, 4, cc, 0, 0, 0, 0, 0)
            + struct.pack("<5I", 0x401008, 0, 0, 0, 0))


def convert(job):
    src, dst = map(Path, job)
    im = Image.open(src)
    name = src.stem.lower()
    kind = "BC5" if name.endswith("_normal") else "BC3" if "A" in im.getbands() and np.asarray(im.getchannel("A")).min() < 255 else "BC1"
    a = np.asarray(im.convert("RGBA" if kind == "BC3" else "RGB"))
    data = any(k in name for k in ("normal", "roughmet", "_mask", "lightmap"))     # numeri, non colori
    f = a.astype(np.float32) / 255
    if not data: f[:, :, :3] **= 2.2
    if kind == "BC5": f = f * 2 - 1
    h, w = a.shape[:2]
    if src.stem in HALF: f = halve(f); a = np.rint(np.concatenate([f[:, :, :3] ** (1 / 2.2), f[:, :, 3:]], 2) * 255).astype(np.uint8)
    h, w = a.shape[:2]
    n = max(w, h).bit_length()
    out = [header(w, h, n, kind)]
    for _ in range(n):
        g = f
        if kind == "BC5": g = f / np.maximum(np.linalg.norm(f, axis=2, keepdims=True), 1e-6) * .5 + .5
        elif not data: g = np.concatenate([f[:, :, :3] ** (1 / 2.2), f[:, :, 3:]], 2)
        out.append(encode(g * 255, kind))
        if kind == "BC3" and not data:                # il colore dei punti trasparenti non deve sporcare i livelli piu' piccoli
            al = f[:, :, 3:]
            m = np.maximum(al, 1e-4)
            f = np.concatenate([halve(f[:, :, :3] * m) / halve(m), halve(al)], 2)
        else: f = halve(f)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    tmp.write_bytes(b"".join(out))
    os.replace(tmp, dst)
    back = np.asarray(Image.open(dst).convert("RGBA" if kind == "BC3" else "RGB"), np.float32)
    c = 2 if kind == "BC5" else back.shape[2]
    ref = a.astype(np.float32)
    if kind == "BC5":                                 # il PNG a 8 bit non e' normalizzato: si confronta con la direzione
        v = ref / 127.5 - 1
        ref = (v / np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6) + 1) * 127.5
    e = np.abs(back[:, :, :c] - ref[:, :, :c])
    return f"{src.name}: {kind} {w}x{h}, {n} livelli, {dst.stat().st_size / 1e6:.1f} MB, errore medio {e.mean():.2f}/255, 99.9% entro {np.percentile(e[::3, ::3], 99.9):.0f}", float(e.mean()) <= LIMIT


def main():
    args = sys.argv[1:]
    names = [a for a in args if a != "--force"]
    jobs = [(p, DST / (p.stem + ".dds")) for p in sorted(SRC.glob("*.png")) if p.stem not in ONLY_SOURCE]
    jobs += [(p, LIV / p.parent.name / (p.stem + ".dds")) for p in sorted((SRC / "liveries").glob("*/*.png"))]
    if names: jobs = [j for j in jobs if any(n in j[0].stem for n in names)]
    if "--force" not in args: jobs = [j for j in jobs if not j[1].exists() or j[1].stat().st_mtime < j[0].stat().st_mtime]
    bad = 0
    with ProcessPoolExecutor(6) as ex:
        for msg, ok in ex.map(convert, [(str(a), str(b)) for a, b in jobs]):
            print(msg, "" if ok else "TROPPO ERRORE")
            bad += not ok
    print(f"{len(jobs)} file convertiti" + (f", {bad} con troppo errore" if bad else ""))
    return bad


if __name__ == "__main__":
    sys.exit(main())
