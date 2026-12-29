"""Toglie da un .blend le cartelle di questo PC: quella dell'esploratore di file, percorsi assoluti delle immagini, nome del file nei render.
Uso: blender -b file.blend --python blender/scripts/clean_blend.py   (build_exterior.py e build_cockpit.py lo chiamano da soli)"""
import bpy


def clean():
    for scr in bpy.data.screens:
        for area in scr.areas:
            for sp in area.spaces:
                if sp.type == 'FILE_BROWSER' and sp.params: sp.params.directory = b"/" * 900; sp.params.directory = b"//"; sp.params.filename = ""      # prima riempito: "//" da solo lascia nel file la coda del percorso vecchio
    for sc in bpy.data.scenes: sc.render.use_stamp_filename = False; sc.render.filepath = "//"
    if bpy.data.filepath: bpy.ops.file.make_paths_relative()


if __name__ == "__main__":
    clean(); bpy.ops.wm.save_mainfile()
