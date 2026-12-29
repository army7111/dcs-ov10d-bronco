import bpy, sys
from mathutils import Vector
sc=bpy.context.scene; out=sys.argv[-1]
import re
for o in sc.objects:
    if re.match('(?i)CanopyDoor|Cargo|.*(cargo|rear).*door|Door|Antenna|.*wire',o.name): o.hide_render=True; o.hide_set(True)
vis=[o for o in sc.objects if o.type=='MESH' and o.visible_get() and not o.hide_render]
print('OGG',len(vis),[o.name for o in vis][:60])
P=[o.matrix_world@Vector(c) for o in vis for c in o.bound_box]
lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)]); print('BOX',lo,hi)
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=max(hi-lo)*1.04; cam.data.clip_end=500
c=(lo+hi)/2; cam.location=(c.x,c.y,hi.z+50); cam.rotation_euler=(0,0,0)
sc.render.engine='BLENDER_WORKBENCH'; sc.render.film_transparent=True; sc.display.shading.light='FLAT'; sc.display.shading.color_type='SINGLE'; sc.display.shading.single_color=(1,1,1)
sc.render.resolution_x=sc.render.resolution_y=2048; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath=out; bpy.ops.render.render(write_still=True)
