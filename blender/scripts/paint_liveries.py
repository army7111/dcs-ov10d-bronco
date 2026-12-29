"""
Livree aggiuntive: ridipinge l'atlante dell'esterno gia' costruito, con le stesse UV, e scrive i PNG in blender/textures/liveries.
Va rilanciato dopo ogni build_exterior.py, perche' le UV possono cambiare, seguito da tools/make_dds.py:

    blender -b blender/ov10d_exterior.blend --python blender/scripts/paint_liveries.py

La mimetica dei Marines (livery.py) resta quella predefinita, nelle texture normali del modulo. Qui:
  - "Grigio uniforme": grigio chiaro opaco, stesse macchie d'uso, solo coccarde a bassa visibilita' e triangoli dei seggiolini.
    STIMA: tinta e schema generici, non riproducono un reparto o un esemplare.
"""
import os, sys
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livery, texture_paint as tp, build_exterior as be

LIVERIES = os.path.join(be.PROJECT, "blender", "textures", "liveries")      # PNG; tools/make_dds.py scrive i DDS nella mod
JOINED = ("Cockpit", "Pilot", "CanopyBreak")          # interni e piloti: oggetti riuniti dopo la pittura, restano i texel di prima. I telai del tettuccio sono in tinta e si ridipingono
GREY = np.array((0.430, 0.455, 0.470))
HOLE = -9.0


def base_image(tag):
    img = bpy.data.images.load(os.path.join(be.PROJECT, "blender", "textures", f"ov10d_open{tag}_diff.png"))
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)[:, :, :3]


def main():
    livery.camo = lambda name, s, y, h: np.tile(GREY, (len(s), 1)) * (1 + 0.03 * livery.noise(s, y, h))[:, None]
    write = livery.text                               # niente nome del corpo, matricola, codici; restano le scritte di servizio (DANGER, PROPELLER, HYDR...), tutte sotto i 6 cm
    livery.text = lambda col, u, v, t, height, *a, **k: write(col, u, v, t, height, *a, **k) if height < 0.06 and t != "OV-10D" else None
    livery.GREEN = GREY                               # lettere delle targhe nere: colore di fondo
    tp.GRAY = np.full(3, HOLE)                         # segna i texel non dipinti
    cfg = {k: getattr(be, k) for k in ("ORIGIN_S", "ORIGIN_H", "BOOM_Y", "PROP_S", "PROP_H", "PROP_R", "WING_LE_S", "SPAN", "GUNS")}
    out = os.path.join(LIVERIES, "Grigio uniforme")
    os.makedirs(out, exist_ok=True)
    for tag, mat in tp.ATLAS:
        objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0]
                and o.data.materials[0].name == mat and not o.name.startswith(JOINED)]
        base = base_image(tag)
        rgb, _aux, covered = tp.paint(objs, cfg, base.shape[0])
        hole = rgb[:, :, 0] < -1
        rgb[hole] = base[hole]
        tp.save_image(f"ov10d_grigio{tag}_diff", rgb, out)
        print(f"LIVREA grigia {mat}: {len(objs)} oggetti, copertura {covered:.3f}")


main()
