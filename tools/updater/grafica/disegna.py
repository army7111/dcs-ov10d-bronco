"""Icona e testata dell'updater, dai nostri modelli e dai nostri render: python -X utf8 tools/updater/grafica/disegna.py
La sagoma (sagoma.png) viene da sagoma.py, che la ricava con Blender da blender/ov10d_exterior.blend; resa simmetrica, senza portelli."""
import io, pathlib, struct
from PIL import Image, ImageChops, ImageDraw, ImageFilter
QUI = pathlib.Path(__file__).resolve().parent; RAD = QUI.parents[2]
AMBRA, CHIARO, ALTO, BASSO = (242, 163, 58), (244, 243, 234), (92, 106, 66), (36, 42, 30)


def sfuma(w, h, a, b, oriz=False):
    g = Image.linear_gradient("L"); g = (g.rotate(90) if oriz else g).resize((w, h)); return Image.composite(Image.new("RGB", (w, h), b), Image.new("RGB", (w, h), a), g)


def icona(n):
    """disegnata quattro volte piu' grande e ridotta; sotto i 32 pixel solo l'aereo, piu' grosso"""
    k = 1024; piccola = n < 32
    im = Image.new("RGBA", (k, k)); m = Image.new("L", (k, k)); ImageDraw.Draw(m).rounded_rectangle((16, 16, k - 17, k - 17), 210, fill=255)
    fondo = sfuma(k, k, ALTO, BASSO)
    if not piccola:
        sole = Image.new("L", (k, k)); ImageDraw.Draw(sole).ellipse((190, 150, 834, 794), fill=255); fondo.paste(sfuma(k, k, (255, 196, 96), (214, 110, 38)), mask=sole)
    im.paste(fondo, mask=m)
    a = Image.open(QUI / "sagoma.png").convert("L"); lato = 980 if piccola else 850; a = a.resize((lato, lato), Image.LANCZOS)
    spesso = {16: 19, 20: 15, 24: 13}.get(n, 9 if n <= 48 else 5); a = a.filter(ImageFilter.MaxFilter(spesso))
    s = Image.new("L", (k, k)); s.paste(a, ((k - lato) // 2, (k - lato) // 2 + (0 if piccola else -14)))
    if not piccola:
        ombra = ImageChops.multiply(ImageChops.offset(s, 0, 22).filter(ImageFilter.GaussianBlur(16)), m).point(lambda v: v * 6 // 10); im.paste((16, 18, 12), mask=ombra)
    im.paste(CHIARO, mask=ImageChops.multiply(s, m))
    if n >= 32:                                      # la freccia: scarica e aggiorna
        d = ImageDraw.Draw(im); x, y, r = 838, 838, 158; d.ellipse((x - r - 26, y - r - 26, x + r + 26, y + r + 26), fill=(30, 34, 25, 255)); d.ellipse((x - r, y - r, x + r, y + r), fill=AMBRA + (255,))
        d.rounded_rectangle((x - 25, y - 98, x + 25, y + 16), 12, fill=(30, 34, 25, 255)); d.polygon(((x - 80, y - 2), (x + 80, y - 2), (x, y + 94)), fill=(30, 34, 25, 255))
    return im.resize((n, n), Image.LANCZOS)


def ico(p, misure=(16, 20, 24, 32, 40, 48, 64, 128, 256)):
    pezzi = []
    for n in misure:
        b = io.BytesIO(); icona(n).save(b, "PNG", optimize=True); pezzi.append((n, b.getvalue()))
    o = 6 + 16 * len(pezzi); t = struct.pack("<HHH", 0, 1, len(pezzi)); c = b""
    for n, b in pezzi: t += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(b), o + len(c)); c += b
    p.write_bytes(t + c)


def testata(w=1440, h=380):
    """l'aereo in controluce a destra, a sinistra il cielo si scurisce per il titolo; in basso si fonde col fondo della finestra (27, 30, 25)"""
    r = Image.open(RAD / "blender/renders/amici/2_controluce.jpg").convert("RGB").crop((180, 330, 2560, 1130)); r = r.resize((round(r.width * .405), round(r.height * .405)), Image.LANCZOS)
    im = r.crop((0, 0, r.width, 2)).resize((w, h)); x = w - r.width + 60; lato = r.crop((0, 0, 4, r.height)).resize((x, r.height)); im.paste(lato, (0, 24)); im.paste(r, (x, 24))
    im = ImageChops.multiply(im, sfuma(w, h, (238, 178, 120), (214, 118, 66)))
    buio = Image.new("RGB", (w, h), (27, 30, 25)); g = Image.new("L", (w, h)); px = g.load()
    for i in range(w):
        u = max(0., 1 - i / (w * .7)); lx = u * u * (3 - 2 * u) * .96
        for j in range(h):
            ly = max(0., (j / h - .62) / .38) ** 1.6; px[i, j] = round(255 * (1 - (1 - lx) * (1 - ly)))
    im = Image.composite(buio, im, g); im.save(QUI.parent / "testata.jpg", quality=90, optimize=True); return im


if __name__ == "__main__":
    ico(QUI.parent / "icona.ico"); testata(); print("icona.ico", (QUI.parent / "icona.ico").stat().st_size, "testata.jpg", (QUI.parent / "testata.jpg").stat().st_size)
