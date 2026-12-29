"""
Eiezione nel .blend dell'esterno gia' fatto, senza ricostruirlo (canopy_break.py): vetro del tetto che si rompe, sedili che spariscono, guide che restano, traverse del tetto
come in fig. 1-1. build_exterior.py da zero fa la stessa cosa. Si puo' ripetere, anche su un .blend che nel frattempo ha avuto altri pezzi: toglie il montaggio di prima e lo rifa'.
Uso: blender -b blender/ov10d_exterior.blend --python blender/scripts/patch_ejection.py [-- --copia=C:/.../prova.blend]       poi export_edm.py e build_cockpit.py
--copia: salva li' e lascia stare l'originale
"""
import os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import canopy_break

canopy_break.install(bx)
copy = next((a[8:] for a in sys.argv if a.startswith("--copia=")), None)
bpy.context.preferences.filepaths.save_version = 0
if copy: bpy.ops.wm.save_as_mainfile(filepath=copy, copy=True)
else: bpy.ops.wm.save_mainfile()
