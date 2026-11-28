"""Model and render the table from the Blender example, by following the steps the skill gave.

The example's test answer (examples/blender-modeling-basics/references/example.md) lists seven
steps for a four-legged table, written for a person at the keyboard. This script does the same
operations through Blender's Python interface, in the same order, so the picture in the README
is the thing those steps build.

Usage: blender --background --python make_table.py -- <out.png>
"""
import math
import sys

import bmesh
import bpy
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Steps 1 and 2: the default cube, in edit mode, everything selected.
bpy.ops.mesh.primitive_cube_add(size=2)
table = bpy.context.object
bm = bmesh.new()
bm.from_mesh(table.data)

# Step 3: scale on Z to flatten the cube into the tabletop.
bmesh.ops.scale(bm, vec=Vector((1, 1, 0.07)), verts=bm.verts)

# Step 4: two loop cuts each way, slid toward the edges, for a 3 by 3 grid of faces.
for axis in (Vector((1, 0, 0)), Vector((0, 1, 0))):
    for at in (-0.76, 0.76):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=axis * at, plane_no=axis)

# Step 5: face mode, the four corner faces underneath.
bm.faces.ensure_lookup_table()
legs = [f for f in bm.faces if f.normal.z < -0.9 and abs(f.calc_center_median().x) > 0.8
        and abs(f.calc_center_median().y) > 0.8]
assert len(legs) == 4, len(legs)

# Step 6: extrude them downward.
pulled = bmesh.ops.extrude_face_region(bm, geom=legs)
bmesh.ops.translate(bm, vec=Vector((0, 0, -1.5)), verts=[v for v in pulled["geom"] if isinstance(v, bmesh.types.BMVert)])
bmesh.ops.delete(bm, geom=legs, context="FACES")

# Step 7, optional: bevel every edge a little.
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.018, segments=2, affect="EDGES", profile=0.5)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(table.data)
bm.free()
table.location.z = 1.57

clay = bpy.data.materials.new("clay")
clay.use_nodes = True
shader = clay.node_tree.nodes["Principled BSDF"]
shader.inputs["Base Color"].default_value = (0.78, 0.47, 0.26, 1)
shader.inputs["Roughness"].default_value = 0.6
table.data.materials.append(clay)

# The picture: a soft key light and a plain grey floor that runs to the horizon.
bpy.ops.mesh.primitive_plane_add(size=400)
floor = bpy.data.materials.new("floor")
floor.use_nodes = True
floor.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.44, 0.47, 1)
floor.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
bpy.context.object.data.materials.append(floor)
for name, where, size, power in (("key", (4.5, -3.5, 6.5), 5, 420), ("fill", (-5, -4, 3), 8, 90), ("rim", (-1, 6, 4), 4, 160)):
    bpy.ops.object.light_add(type="AREA", location=where)
    light = bpy.context.object
    light.data.size, light.data.energy = size, power
    light.rotation_euler = (Vector((0, 0, 0.8)) - Vector(where)).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.camera_add(location=(5.6, -6.4, 4.1))
camera = bpy.context.object
camera.rotation_euler = (Vector((0, 0, 0.72)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 62
scene.camera = camera
scene.world = bpy.data.worlds.new("world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.44, 0.47, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5

scene.render.engine = "CYCLES"
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 900, 600
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("wrote", out, "faces", len(table.data.polygons), math.degrees(camera.data.angle))
