"""Immagini dell'interfaccia di DCS, composte dai rendering nostri (blender/scripts/render_ui.py -> blender/renders/ui):

    python tools/make_images.py

ImagesGui (carichi e scheda dell'aereo), Encyclopedia/Plane, Skins/1 (icone e finestre). Misure in pixel come quelle dei moduli installati.
Le sagome dei serbatoi usano il profilo di blender/scripts/build_stores.py.
"""
import ast, pathlib, re, types
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
UI, MOD = ROOT / "blender/renders/ui", ROOT / "mod/OV-10D"
GUI, ENC, SKIN = MOD / "ImagesGui", MOD / "Encyclopedia/Plane", MOD / "Skins/1"
for d in (GUI, ENC, SKIN / "ME"): d.mkdir(parents=True, exist_ok=True)


def font(px, bold=True):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("arialbd.ttf" if bold else "arial.ttf"), px)


def load(name):
    im = Image.open(UI / f"{name}.png").convert("RGBA")
    return im


def fit(im, w, h):
    im = im.crop(im.getbbox()); k = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def sky(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top) * (1 - t) + np.array(bottom) * t
    a = np.repeat(a, w, axis=1) + np.random.default_rng(1).normal(0, .8, (h, w, 1))     # grana: niente gradini
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def paste(bg, im, cx, cy):
    bg.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))


# scheda dei carichi: vista frontale con le stazioni; visto di fronte, il pilone sinistro sta a destra
front = load("fronte").resize((1024, 512), Image.LANCZOS)
d = ImageDraw.Draw(front)
S = 1024 / 15.5                                        # pixel al metro (ortho_scale di render_ui.py)
for name, y in (("L", 4.216), ("1", .90), ("2", .46), ("3", 0), ("4", -.46), ("5", -.90), ("R", -4.216)):
    x = 512 + y * S
    d.line((x, 384, x, 402), fill=(235, 235, 235, 255), width=2)
    d.text((x, 416), name, font=font(20), fill=(235, 235, 235, 255), anchor="mm")
front.save(GUI / "OV-10D-Open.png")

# serbatoi, gondola e bomba: sagoma bianca, come le immagini dei carichi di serie
src = (ROOT / "blender/scripts/build_stores.py").read_text(encoding="utf-8")
g = types.ModuleType("gpu2a"); exec((ROOT / "blender/scripts/gpu2a.py").read_text(encoding="utf-8"), g.__dict__)       # le sue misure
def const(n): return g.PROFILE if n == "GPU2A" else ast.literal_eval(re.search(rf"^{n} = (\(.*?\)\))\n", src, re.S | re.M)[1])
for name, L, D, prof, fin in (("ov10_tank_150gal", 4.556, .546, "P1C", "FIN1C"), ("ov10_tank_230gal", 3.20, .68, "P230", None), ("ov10_tank_100gal", 3.53, .457, "PROFILE", "FIN"),
                              ("ov10_suu11", 2.159, .305, "P11", None), ("ov10_gpu2a", g.LENGTH, g.DIAM, "GPU2A", None), ("ov10_cbu55", 2.20, .356, "P55", "FIN55")):
    k = 8; W = 64 * k; im = Image.new("L", (W, W)); dr = ImageDraw.Draw(im)
    px = 60 * k / max(L, 3.2)
    x0 = W / 2 - L * px / 2
    top = [(x0 + t * L * px, W / 2 - r * D * px / 2) for t, r in const(prof)]
    if fin:
        for s in (-1, 1): dr.polygon([(x0 + t * L * px, W / 2 + s * d * px) for t, d in const(fin)], fill=215)
    dr.polygon(top + [(x, W - y) for x, y in reversed(top)], fill=255)
    if name == "ov10_suu11": dr.rectangle((x0 - .08 * px, W / 2 - .05 * px, x0, W / 2 + .05 * px), fill=235)
    if name == "ov10_gpu2a":                               # naso tagliato dal basso, volata che spunta
        dr.polygon([(x0 + t * L * px, W / 2 - r * D * px / 2) for t, r in g.CUT] + [(x0 + .127 * L * px, W / 2 + D * px), (x0 - 9, W / 2 + D * px), (x0 - 9, W / 2 - .32 * D * px / 2)], fill=0)
        z = W / 2 + g.DROP * px; dr.rectangle((x0 + g.MUZZLE * L * px, z - g.CLAMP * px, x0 + .058 * L * px, z + g.CLAMP * px), fill=225); dr.rectangle((x0 + .058 * L * px, z - .04 * px, x0 + .12 * L * px, z + .05 * px), fill=200)
    im = im.resize((64, 64), Image.LANCZOS)
    out = Image.new("RGBA", (64, 64), (255, 255, 255, 0)); out.putalpha(im); out.save(GUI / f"{name}.png")

# portellone smontato: coda della fusoliera di fianco, il cono che manca e' solo il contorno
im = Image.new("L", (512, 512), 0); dr = ImageDraw.Draw(im)
dr.polygon([(16, 176), (270, 176), (270, 336), (16, 336)], fill=255); dr.line([(284, 180), (400, 214), (492, 256), (400, 304), (284, 332), (284, 180)], fill=150, width=12, joint="curve")
im = im.resize((64, 64), Image.LANCZOS); out = Image.new("RGBA", (64, 64), (255, 255, 255, 0)); out.putalpha(im); out.save(GUI / "ov10_door_off.png")

# enciclopedia
bg = sky(1024, 576, (70, 104, 150), (176, 196, 214)); paste(bg, fit(load("volo"), 960, 500), 512, 290)
bg.convert("RGB").save(ENC / "OV-10D-Open.png")

# icone
def icon(size, frame=None, grey=False):
    k = 4; n = size * k
    bg = sky(n, n, (62, 92, 70), (30, 44, 36))
    paste(bg, fit(load("volo_grigio"), n * .92, n * .70), n / 2, n * .42)
    ImageDraw.Draw(bg).text((n * .5, n * .84), "OV-10D", font=font(round(n * .21)), fill=(255, 255, 255, 255), anchor="mm")
    if grey:
        bg = bg.convert("L").convert("RGBA")
    mask = Image.new("L", (n, n)); ImageDraw.Draw(mask).rounded_rectangle((k, k, n - k, n - k), n * .09, fill=255); bg.putalpha(mask)
    if frame: ImageDraw.Draw(bg).rounded_rectangle((k, k, n - k, n - k), n * .09, outline=frame, width=round(n * .035))
    return bg.resize((size, size), Image.LANCZOS)
icon(86).save(SKIN / "icon.png"); icon(86, (255, 255, 255, 255)).save(SKIN / "icon_select.png")
icon(86, (120, 220, 240, 255)).save(SKIN / "icon_active.png"); icon(86, None, True).save(SKIN / "icon_noactive.png")
icon(38).save(SKIN / "icon-38x38.png"); icon(76).save(SKIN / "icon 76x76.png")

# finestre: menu, caricamento, mappa del briefing, titolo
ME = SKIN / "ME"
bg = sky(2560, 2048, (44, 78, 128), (196, 206, 212)); paste(bg, fit(load("volo"), 1750, 1100), 1420, 980); bg.convert("RGB").save(ME / "base-menu-window.png")
bg = sky(2880, 2880, (96, 128, 160), (204, 204, 196)); paste(bg, fit(load("volo_grigio"), 2100, 1300), 1440, 1440); bg.convert("RGB").save(ME / "loading-window.png")
bg = sky(512, 512, (78, 96, 80), (54, 66, 56)); paste(bg, fit(load("fronte"), 440, 300), 256, 250); bg.save(ME / "briefing-map-default.png")
logo = Image.new("RGBA", (256, 128)); dr = ImageDraw.Draw(logo)
dr.text((128, 52), "OV-10D", font=font(62), fill=(235, 235, 235, 255), anchor="mm")
dr.text((128, 102), "BRONCO", font=font(19), fill=(190, 200, 160, 255), anchor="mm")
logo.save(ME / "MainMenulogo.png")
print("immagini scritte:", ", ".join(p.relative_to(MOD).as_posix() for d in (GUI, ENC, SKIN) for p in sorted(d.rglob("*.png"))))
