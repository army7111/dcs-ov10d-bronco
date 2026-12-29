"""
Interno del vano di carico e del portellone (cargo_bay.py) nel .blend dell'esterno gia' fatto, senza ricostruirlo: sedili e altre parti ci sono state
sostituite a mano. build_exterior.py da zero fa la stessa cosa. Si puo' ripetere: toglie il montaggio di prima e lo rifa'.
Uso: blender -b blender/ov10d_exterior.blend --python blender/scripts/patch_cargo_bay.py [-- --prova]       poi tools/make_dds.py ov10d_cargo e export_edm.py
--prova: luce cotta con pochi campioni
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import cargo_bay

cargo_bay.install(bx, os.path.join(bx.PROJECT, "blender", "textures"), samples=12 if "--prova" in sys.argv else 128)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
