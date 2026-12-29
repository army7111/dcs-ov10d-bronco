"""
Vampa di volata dei quattro M60C (muzzle_flash.py, argomenti 467-470) nel .blend dell'esterno gia' fatto, senza ricostruirlo: sedili e altre parti ci sono state
sostituite a mano. build_exterior.py da zero fa la stessa cosa. Si puo' ripetere: toglie la vampa di prima e la rifa', senza toccare altro.
Uso: blender -b blender/ov10d_exterior.blend --python-exit-code 1 --python blender/scripts/patch_muzzle_flash.py       poi tools/make_dds.py ov10d_vampa e export_edm.py -- --lod=0,1,2
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import muzzle_flash

muzzle_flash.install(bx)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
