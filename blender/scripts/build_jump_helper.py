"""
Forma minuscola dell'aereo d'appoggio per i lanci (OV-10D-Jump in OV-10D.lua, creato per pochi secondi da Missions/OV10_troops.lua): un triangolo di 1 cm e nient'altro,
perche' un aereo senza file di forma DCS lo segnala nel registro. Nessun modello di collisione. DA PROVARE in DCS che lo accetti.

Uso: blender --background --python blender/scripts/build_jump_helper.py
"""
import bpy, os
from materials.materials import build_material_descriptions
from materials.material_default import DefaultMaterial

SHAPES = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mod", "OV-10D", "Shapes"))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
mat = bpy.data.materials.new("OV10_Jump"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
out, grp = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new(type=DefaultMaterial.node_group_name)
grp.post_init(build_material_descriptions()[DefaultMaterial.name]); nt.links.new(grp.outputs[0], out.inputs[0])
me = bpy.data.meshes.new("jump"); me.from_pydata([(0, 0, 0), (-.01, 0, 0), (0, .01, 0)], [], [(0, 1, 2)]); me.materials.append(mat)
me.uv_layers.new(name="UVMap"); me.update()
bpy.context.scene.collection.objects.link(bpy.data.objects.new("jump", me))
print("EXPORT", bpy.ops.edm.export(filepath=os.path.join(SHAPES, "ov10_jump.edm"), check_existing=False))
with open(os.path.join(SHAPES, "ov10_jump.lods"), "w", newline="\n") as f:
    f.write('model = {\n\tlods = {\n\t\t{ "ov10_jump.edm", 20000.0 };\n\t};\n\tcollision_shell = "";\n}\n')
