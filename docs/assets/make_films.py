"""Render the two README films as frame sequences.

desk: one cube becomes a desk with the moves from the Blender example (scale, loop cut,
      extrude, bevel), then the rest of the scene is added around it.
jump: the same jump twice, as the shot was described and with the review agent's notes applied.

Usage: blender --background --python make_films.py -- desk|jump <frames dir> [first last]
Each run also writes labels.json, the caption for every frame, which make_gifs.py burns in.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
FILM, OUT = ARGS[0], Path(ARGS[1])
RANGE = [int(a) for a in ARGS[2:4]]


def lin(hexa: str) -> tuple:
    """A web colour as the linear values Blender wants."""
    out = []
    for i in (1, 3, 5):
        c = int(hexa[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


RED, SET, CREAM, COAL, SUN, WHITE = (lin(c) for c in
                                     ("#ff2a1c", "#1b1e26", "#f6f0e4", "#262a33", "#ffc42e", "#ffffff"))


def setup(width: int, height: int, fps: int, frames: int):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    render_on = "CPU"
    for kind in ("METAL", "OPTIX", "CUDA"):                 # the first graphics card type this machine has
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(device.type == kind for device in prefs.devices):
            for device in prefs.devices:
                device.use = device.type == kind
            render_on = "GPU"
            break
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = render_on, 128, True, 0.05
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.sample_clamp_indirect = 8, 10
    c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = width, height
    s.render.fps, s.frame_start, s.frame_end = fps, 1, frames
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGB"
    s.render.use_persistent_data = True
    for view in ("Khronos PBR Neutral", "Standard"):
        try:
            s.view_settings.view_transform = view
            break
        except TypeError:
            continue
    s.view_settings.look = "None"
    s.world = bpy.data.worlds.new("world")
    s.world.use_nodes = True
    back = s.world.node_tree.nodes["Background"]
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (*SET, 1), 0.25
    return s


def plastic(name: str, rgb: tuple, rough: float = 0.3, coat: float = 0.6, glow: float = 0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    if glow:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = glow
    return m


def link(name: str, bm, mat, smooth: bool = False):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    mesh.materials.append(mat)
    if smooth:
        for face in mesh.polygons:
            face.use_smooth = True
    return ob


def bevel(ob, width: float, segments: int = 3):
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.angle_limit = width, segments, "ANGLE", math.radians(40)
    return mod


def box(name, size, at, mat, round_by=0.01, parent=None, turn=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = link(name, bm, mat)
    ob.location, ob.rotation_euler, ob.parent = at, turn, parent
    if round_by:
        bevel(ob, round_by)
    return ob


def tube(name, radius, depth, at, mat, parent=None, top=None, turn=(0, 0, 0), segments=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                          radius2=radius if top is None else top, depth=depth)
    ob = link(name, bm, mat)
    for face in ob.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.9
    ob.location, ob.rotation_euler, ob.parent = at, turn, parent
    return ob


def ball(name, radius, at, mat, parent=None, stretch=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(stretch), verts=bm.verts)
    ob = link(name, bm, mat, smooth=True)
    ob.location, ob.parent = at, parent
    return ob


def group(name, at, turn=0.0):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = at, (0, 0, turn)
    return ob


def studio(depth: float = 3.5):
    """A cove: the floor runs up into the back wall with no visible corner."""
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-30, -30, 0), (30, -30, 0), (30, depth, 0), (-30, depth, 0),
                                   (30, depth, 20), (-30, depth, 20))]
    bm.faces.new(v[:4])
    bm.faces.new((v[3], v[2], v[4], v[5]))
    ob = link("cove", bm, plastic("set", SET, rough=0.5, coat=0.0), smooth=True)
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = 2.2, 24, "ANGLE"
    return ob


def lamp(name, at, aim, size, power, colour=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.size, data.energy, data.color = size, power, colour
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    ob.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return ob


def camera(lens: float):
    aim = group("aim", (0, 0, 0))
    data = bpy.data.cameras.new("camera")
    data.lens = lens
    cam = bpy.data.objects.new("camera", data)
    bpy.context.scene.collection.objects.link(cam)
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    bpy.context.scene.camera = cam
    return cam, aim


def key(target, path: str, frame: float, value=None, index: int = -1):
    if value is not None:
        if index >= 0:
            getattr(target, path)[index] = value
        else:
            setattr(target, path, value)
    target.keyframe_insert(path, frame=frame, index=index)


def ease(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def pop(ob, frame: int):
    """Hidden until its frame, then it lands a little too big and settles."""
    for at, size in ((1, 0.0), (frame - 1, 0.0), (frame + 3, 1.14), (frame + 5, 0.96), (frame + 7, 1.0)):
        key(ob, "scale", at, (size, size, size))


def slab_with_legs(sx, sy, thick, leg, inset, back=0.0):
    """The Blender example's table: a cube scaled flat, two loop cuts each way, the four corner
    faces underneath extruded down. With back, the rear row on top is extruded up into a chair back.
    Returns the mesh and the indices of the feet, so the legs can be shown growing."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector((sx, sy, thick)), verts=bm.verts)
    for axis, half in ((Vector((1, 0, 0)), sx / 2), (Vector((0, 1, 0)), sy / 2)):
        for side in (-1, 1):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                   plane_co=axis * side * (half - inset), plane_no=axis)

    def corner(face):
        mid = face.calc_center_median()
        return abs(mid.x) > sx / 2 - inset and abs(mid.y) > sy / 2 - inset

    under = [f for f in bm.faces if f.normal.z < -0.9 and corner(f)]
    pulled = bmesh.ops.extrude_face_region(bm, geom=under)
    feet = [g for g in pulled["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, -leg)), verts=feet)
    bmesh.ops.delete(bm, geom=under, context="FACES")
    if back:
        rear = [f for f in bm.faces if f.normal.z > 0.9 and f.calc_center_median().y > sy / 2 - inset]
        raised = bmesh.ops.extrude_face_region(bm, geom=rear)
        bmesh.ops.translate(bm, vec=Vector((0, 0, back)),
                            verts=[g for g in raised["geom"] if isinstance(g, bmesh.types.BMVert)])
        bmesh.ops.delete(bm, geom=rear, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    return bm, [v.index for v in feet]


def desk_film():
    fps, frames = 15, 132
    s = setup(800, 450, fps, frames)
    studio()
    lamp("key", (-3.4, -3.6, 4.6), (0, 0, 0.6), 3.5, 520, (1.0, 0.92, 0.82))
    lamp("rim", (2.6, 2.2, 4.4), (0, 0, 0.7), 2.0, 420, (0.72, 0.84, 1.0))
    lamp("fill", (2.5, -4.5, 1.8), (0, 0, 0.7), 6, 70, (0.8, 0.88, 1.0))
    cream, coal, sun, red = plastic("cream", CREAM), plastic("coal", COAL, rough=0.35), plastic("sun", SUN), plastic("red", RED)
    steel, leaf = plastic("steel", lin("#b9bec7"), rough=0.35), plastic("leaf", lin("#2fa35f"), rough=0.45)
    labels = []

    # the desk: every step is shown
    sx, sy, thick, leg = 1.5, 0.75, 0.06, 0.72
    bm, feet = slab_with_legs(sx, sy, thick, leg, 0.09)
    desk = link("desk", bm, cream)
    desk.shape_key_add(name="Basis")
    folded = desk.shape_key_add(name="no legs")
    for i in feet:
        folded.data[i].co.z += leg
    round_edges = bevel(desk, 0.0, 3)
    cube = 0.7
    key(folded, "value", 1, 1.0)
    key(desk, "scale", 1, (cube / sx, cube / sy, cube / thick))
    key(desk, "location", 1, (0, 0, cube / 2))
    key(desk, "scale", 10)
    key(desk, "location", 10)
    key(desk, "scale", 22, (1, 1, 1))
    key(desk, "location", 22, (0, 0, thick / 2))
    labels += [(1, "One cube", ""), (10, "Scale", "S5 3:31")]
    glow = plastic("cut", SUN, glow=9.0)
    for n, (along, where) in enumerate((("y", -sx / 2 + 0.09), ("y", sx / 2 - 0.09),
                                        ("x", -sy / 2 + 0.09), ("x", sy / 2 - 0.09))):
        size = (0.014, sy + 0.012, 0.006) if along == "y" else (sx + 0.012, 0.014, 0.006)
        at = (where, 0, thick + 0.004) if along == "y" else (0, where, thick + 0.004)
        cut = box(f"cut{n}", size, at, glow, round_by=0)
        key(cut, "scale", 1, (0, 0, 0))
        key(cut, "scale", 22 + n * 2, (1, 0, 1) if along == "y" else (0, 1, 1))
        key(cut, "scale", 25 + n * 2, (1, 1, 1))
        key(cut, "scale", 33)
        key(cut, "scale", 35, (0, 0, 0))
    labels.append((23, "Loop cut", "S6 1:31"))
    key(folded, "value", 33)
    key(desk, "location", 33)
    key(folded, "value", 45, 0.0)
    key(desk, "location", 45, (0, 0, leg + thick / 2))
    labels.append((33, "Extrude", "S5 1:46"))
    key(round_edges, "width", 45)
    key(round_edges, "width", 51, 0.014)
    labels.append((46, "Bevel", "S7 2:28"))
    top = leg + thick

    # the rest of the studio, one piece at a time
    rug = box("rug", (2.7, 1.9, 0.02), (0.1, -0.15, 0.01), plastic("rug", lin("#2a2e3a"), rough=0.8, coat=0.0), round_by=0.008)
    pop(rug, 50)

    chair = group("chair", (0.95, -0.7, 0), math.radians(122))
    bm, _ = slab_with_legs(0.44, 0.44, 0.05, 0.43, 0.055, back=0.46)
    seat = link("seat", bm, red)
    seat.location, seat.parent = (0, 0, 0.455), chair
    bevel(seat, 0.012)
    pop(chair, 54)
    labels.append((54, "Extrude along normals", "S5 4:36"))

    mat = box("mat", (0.95, 0.4, 0.006), (-0.02, -0.14, top + 0.003), coal, round_by=0.003)
    pop(mat, 59)

    screen = group("screen", (0.0, 0.2, top), math.radians(-5))
    box("foot", (0.3, 0.18, 0.018), (0, 0, 0.009), steel, parent=screen)
    box("neck", (0.05, 0.03, 0.17), (0, 0.03, 0.1), steel, parent=screen)
    box("body", (0.8, 0.035, 0.48), (0, 0.03, 0.41), steel, round_by=0.012, parent=screen)
    box("glass", (0.77, 0.004, 0.45), (0, 0.011, 0.41), coal, round_by=0, parent=screen)
    box("picture", (0.74, 0.004, 0.42), (0, 0.009, 0.41), plastic("picture", lin("#f4f5f7"), glow=1.3), round_by=0, parent=screen)
    box("badge", (0.25, 0.012, 0.17), (0, 0.004, 0.43), plastic("badge", RED, glow=2.6), round_by=0.05, parent=screen)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=0.05, radius2=0.05, depth=0.006)
    play = link("play", bm, plastic("play", WHITE, glow=5.0))
    play.location, play.rotation_euler, play.parent = (0.005, -0.004, 0.43), (math.radians(90), math.radians(90), 0), screen
    box("bar", (0.66, 0.006, 0.012), (0, 0.006, 0.235), plastic("bar", lin("#b9bec7"), glow=0.7), round_by=0, parent=screen)
    box("played", (0.26, 0.008, 0.014), (-0.2, 0.005, 0.235), plastic("played", RED, glow=2.6), round_by=0, parent=screen)
    pop(screen, 63)
    labels.append((63, "Add mesh", "S2 1:38"))

    board = group("board", (-0.1, -0.17, top + 0.006), math.radians(3))
    box("plate", (0.46, 0.16, 0.018), (0, 0, 0.009), cream, round_by=0.006, parent=board)
    cap = plastic("cap", lin("#d9dce2"), rough=0.4)
    for row in range(4):
        for col in range(12):
            box(f"k{row}{col}", (0.028, 0.028, 0.01), (-0.198 + col * 0.036, 0.054 - row * 0.036, 0.023),
                red if (row, col) == (1, 11) else cap, round_by=0.004, parent=board)
    mouse = ball("mouse", 0.035, (0.31, -0.01, 0.014), cream, parent=board, stretch=(0.85, 1.35, 0.5))
    pop(board, 69)

    mug = group("mug", (0.56, -0.2, top), math.radians(30))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.05, radius2=0.05, depth=0.105)
    lid = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.inset_region(bm, faces=lid, thickness=0.008)
    sunk = bmesh.ops.extrude_face_region(bm, geom=lid)
    bmesh.ops.translate(bm, vec=Vector((0, 0, -0.085)), verts=[g for g in sunk["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.delete(bm, geom=lid, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cup = link("cup", bm, sun)
    for face in cup.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.9
    cup.location, cup.parent = (0, 0, 0.0525), mug
    bpy.ops.mesh.primitive_torus_add(major_radius=0.032, minor_radius=0.009, major_segments=40, minor_segments=14)
    handle = bpy.context.object
    handle.data.materials.append(sun)
    bpy.ops.object.shade_smooth()
    handle.location, handle.rotation_euler, handle.parent = (0.055, 0, 0.055), (math.radians(90), 0, 0), mug
    tube("coffee", 0.041, 0.004, (0, 0, 0.088), plastic("coffee", lin("#2a1508"), rough=0.15), parent=mug)
    pop(mug, 75)

    light = group("light", (-0.58, 0.22, top), math.radians(24))
    tube("stand", 0.075, 0.02, (0, 0, 0.01), steel, parent=light)
    box("arm1", (0.02, 0.02, 0.36), (0, 0.045, 0.19), steel, round_by=0.004, parent=light, turn=(math.radians(-15), 0, 0))
    box("arm2", (0.02, 0.02, 0.3), (0, 0.01, 0.47), steel, round_by=0.004, parent=light, turn=(math.radians(52), 0, 0))
    tube("shade", 0.1, 0.13, (0, -0.15, 0.53), sun, parent=light, top=0.045, turn=(math.radians(-38), 0, 0))
    bulb = plastic("bulb", lin("#ffd9a0"))
    ball("bulb", 0.035, (0, -0.165, 0.5), bulb, parent=light)
    warm = bpy.data.lights.new("warm", "SPOT")
    warm.color, warm.spot_size, warm.spot_blend, warm.shadow_soft_size = (1.0, 0.76, 0.48), math.radians(100), 0.6, 0.05
    spot = bpy.data.objects.new("warm", warm)
    s.collection.objects.link(spot)
    spot.parent, spot.location, spot.rotation_euler = light, (0, -0.17, 0.49), (math.radians(38), 0, 0)
    shine = bulb.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    bulb.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*lin("#ffd9a0"), 1)
    for at, watts, level in ((1, 0, 0), (88, 0, 0), (91, 110, 12)):
        warm.energy, shine.default_value = watts, level
        warm.keyframe_insert("energy", frame=at)
        shine.keyframe_insert("default_value", frame=at)
    pop(light, 81)
    labels.append((81, "Bevel", "S7 1:05"))

    mic = group("mic", (0.66, 0.28, top), math.radians(-35))
    tube("clamp", 0.03, 0.03, (0, 0, 0.015), steel, parent=mic)
    tube("pole", 0.01, 0.34, (0, 0, 0.2), steel, parent=mic)
    box("boom", (0.02, 0.36, 0.02), (0, -0.16, 0.4), steel, round_by=0.004, parent=mic, turn=(math.radians(-14), 0, 0))
    tube("capsule", 0.034, 0.12, (0, -0.33, 0.34), coal, parent=mic)
    tube("ring", 0.037, 0.016, (0, -0.33, 0.37), red, parent=mic)
    pop(mic, 87)

    shelf = group("shelf", (-1.42, 0.62, 0), math.radians(26))
    for name, size, at in (("left", (0.03, 0.3, 1.5), (-0.36, 0, 0.75)), ("right", (0.03, 0.3, 1.5), (0.36, 0, 0.75)),
                           ("base", (0.75, 0.3, 0.03), (0, 0, 0.015)), ("lid", (0.75, 0.3, 0.03), (0, 0, 1.485)),
                           ("one", (0.69, 0.3, 0.03), (0, 0, 0.5)), ("two", (0.69, 0.3, 0.03), (0, 0, 1.0)),
                           ("rear", (0.72, 0.012, 1.47), (0, 0.14, 0.75))):
        box(name, size, at, cream, round_by=0.004, parent=shelf)
    shades = (red, sun, cream, steel, coal, plastic("teal", lin("#1f8a8a")))
    for level, height in ((0, 0.03), (1, 0.515), (2, 1.015)):
        x = -0.31
        for n in range(8 if level != 1 else 5):
            wide, tall = 0.04 + 0.012 * ((n * 7 + level * 3) % 3), 0.3 + 0.03 * ((n * 5 + level) % 4)
            box(f"b{level}{n}", (wide, 0.2, tall), (x + wide / 2, -0.02, height + tall / 2), shades[(n * 2 + level) % 6],
                round_by=0.004, parent=shelf)
            x += wide + 0.006
    pot = tube("pot", 0.075, 0.13, (0.2, -0.02, 0.58), plastic("clay", lin("#c8623a"), rough=0.6), parent=shelf, top=0.095)
    for n in range(7):
        turn = n * 2.4
        ball(f"leaf{n}", 0.05, (0.2 + 0.06 * math.cos(turn), -0.02 + 0.06 * math.sin(turn), 0.7 + 0.035 * (n % 3)),
             leaf, parent=shelf, stretch=(0.8, 0.8, 1.6))
    pop(shelf, 93)
    labels.append((93, "Scale", "S5 3:31"))

    soft = group("soft", (1.6, 0.66, 0), math.radians(-58))
    tube("pole", 0.015, 1.1, (0, 0, 0.55), steel, parent=soft)
    tube("weight", 0.16, 0.03, (0, 0, 0.015), steel, parent=soft)
    box("hood", (0.62, 0.16, 0.72), (0, 0, 1.3), plastic("hood", lin("#4a4f5a"), rough=0.4), round_by=0.02, parent=soft)
    panel = plastic("panel", lin("#fff3e2"))
    box("panel", (0.56, 0.01, 0.66), (0, -0.082, 1.3), panel, round_by=0, parent=soft)
    glow_in = panel.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    panel.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*lin("#fff3e2"), 1)
    big = bpy.data.lights.new("soft", "AREA")
    big.shape, big.size, big.size_y, big.color = "RECTANGLE", 0.56, 0.66, (1.0, 0.95, 0.88)
    big_ob = bpy.data.objects.new("soft", big)
    s.collection.objects.link(big_ob)
    big_ob.parent, big_ob.location, big_ob.rotation_euler = soft, (0, -0.1, 1.3), (math.radians(90), 0, 0)
    for at, watts, level in ((1, 0, 0), (107, 0, 0), (111, 380, 7)):
        big.energy, glow_in.default_value = watts, level
        big.keyframe_insert("energy", frame=at)
        glow_in.keyframe_insert("default_value", frame=at)
    pop(soft, 100)
    labels.append((100, "Add mesh", "S2 1:38"))
    labels.append((116, "8 lessons. Every tag points to its minute.", ""))

    cam, aim = camera(46)
    for at, (radius, around, up, look) in ((1, (3.0, -40, 24, 0.36)), (45, (3.9, -34, 20, 0.5)),
                                          (108, (5.3, -24, 17, 0.72)), (132, (5.42, -21, 17, 0.74))):
        a, e = math.radians(around), math.radians(up)
        key(cam, "location", at, (radius * math.sin(a) * math.cos(e), -radius * math.cos(a) * math.cos(e),
                                 look + radius * math.sin(e)))
        key(aim, "location", at, (-0.1, -0.05, look))
    return {"fps": fps, "labels": labels}


def track(frame: float, keys) -> float:
    """A value that eases from one keyed frame to the next."""
    if frame <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if frame <= f1:
            return v0 + (v1 - v0) * ease((frame - f0) / (f1 - f0))
    return keys[-1][1]


START, LAND, CRATE, APEX = -0.62, 0.55, 0.45, 1.02      # where she stands, where she lands, crate top, top of the jump


def pose(frame: int, fixed: bool) -> dict:
    """Where she is and how she is bent on one frame. Not fixed: the shot as it was described,
    even spacing up and down and a frozen landing. Fixed: the review agent's notes applied."""
    p = {"x": START, "z": 0.0, "squash": 1.0, "lean": 0.0, "arms": [(0.0, 0.0), (0.0, 0.0)], "eyes": 1.0}
    if not fixed:
        if 11 < frame <= 35:
            p["x"] = START + (LAND - START) * (frame - 11) / 24
            p["z"] = APEX * (frame - 11) / 12 if frame <= 23 else APEX + (CRATE - APEX) * (frame - 23) / 12
        elif frame > 35:
            p["x"], p["z"] = LAND, CRATE
        return p
    if frame <= 11:                                        # breathe, then crouch before the jump
        p["squash"] = track(frame, [(1, 1.0), (3, 1.015), (6, 1.0), (10, 0.78), (11, 0.82)])
        p["lean"] = track(frame, [(6, 0), (10, -9), (11, -4)])
    elif frame <= 21:                                      # rise, slowing into the top
        u = (frame - 11) / 10
        p["z"] = APEX * (1 - (1 - u) ** 2)
        p["squash"] = track(frame, [(11, 0.82), (13, 1.24), (21, 1.0)])
        p["lean"] = track(frame, [(11, -4), (14, 16), (21, 2)])
    elif frame <= 27:                                      # fall, faster than the rise
        u = (frame - 21) / 6
        p["z"] = APEX - (APEX - CRATE) * u ** 2
        p["squash"] = track(frame, [(21, 1.0), (26, 1.2), (27, 0.76)])
        p["lean"] = track(frame, [(21, 2), (26, -9), (27, -3)])
    else:                                                  # contact held, then a settle
        p["z"] = CRATE
        p["squash"] = track(frame, [(27, 0.76), (29, 0.74), (33, 1.1), (36, 0.95), (40, 1.03), (44, 0.995), (48, 1.0),
                                    (57, 1.012), (66, 1.0)])
        p["lean"] = track(frame, [(27, -3), (29, 5), (33, -3), (38, 1), (43, 0)])
    if 11 < frame <= 27:
        p["x"] = START + (LAND - START) * (frame - 11) / 16
    elif frame > 27:
        p["x"] = LAND
    swing = [(1, (0, 0)), (6, (0, 0)), (10, (-0.16, -0.05)), (14, (0.1, 0.24)), (21, (0.04, 0.3)), (26, (0.0, 0.34)),
             (29, (0.06, -0.14)), (34, (0.0, 0.05)), (40, (0, -0.02)), (46, (0, 0))]
    for n, late in enumerate((0, 2)):                      # the second arm runs two frames behind the first
        p["arms"][n] = (track(frame - late, [(f, v[0]) for f, v in swing]) * (1 - 0.2 * n),
                        track(frame - late, [(f, v[1]) for f, v in swing]) * (1 - 0.2 * n))
    p["eyes"] = track(frame, [(26, 1.0), (27, 0.15), (30, 0.2), (33, 1.0)])
    return p


def jump_film():
    fps, frames, yaw = 24, 66, math.radians(-30)
    s = setup(800, 400, fps, frames)
    studio(depth=3.0)
    lamp("key", (-3.5, -5.0, 5.0), (0, 0, 0.6), 4, 1000, (1.0, 0.92, 0.82))
    lamp("rim", (1.0, 2.4, 5.2), (0, 0, 0.5), 2.5, 420, (0.72, 0.84, 1.0))
    lamp("fill", (4.5, -6, 2.0), (0, 0, 0.7), 7, 160, (0.8, 0.88, 1.0))
    cream, coal, sun, red = plastic("cream", CREAM), plastic("ink", lin("#12141a"), rough=0.2), plastic("sun", SUN), plastic("red", RED)
    band, glint = plastic("band", lin("#d99a12")), plastic("glint", WHITE, glow=3.0)
    links = (0.1, 0.09, 0.08, 0.07)
    hang = Vector((-0.8, 0, -0.6)).normalized()

    def world(local, p, side):
        """A point on her body in the scene, after squash, lean and her turn to camera."""
        wide = 1 / math.sqrt(p["squash"])
        x, y, z = local[0] * wide, local[1] * wide, local[2] * p["squash"]
        t = math.radians(p["lean"])
        x, z = x * math.cos(t) + z * math.sin(t), -x * math.sin(t) + z * math.cos(t)
        return Vector((side + p["x"] + x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw),
                       p["z"] + z))

    for side, fixed in ((-1.25, False), (1.25, True)):
        box("crate", (0.7, 0.7, CRATE), (side + 0.6, 0.05, CRATE / 2), sun, round_by=0.02)
        for across in (-0.2, 0.2):
            box("strap", (0.06, 0.72, CRATE + 0.01), (side + 0.6 + across, 0.05, CRATE / 2), band, round_by=0.008)
        root = group("root", (side + START, 0, 0))
        turn = group("turn", (0, 0, 0), yaw)
        bend = group("bend", (0, 0, 0))
        turn.parent, bend.parent = root, turn
        ball("body", 0.2, (0, 0, 0.25), cream, parent=bend, stretch=(1, 1, 1.25))
        eyes = [ball("eye", 0.038, (0.168, y, 0.33), coal, parent=bend, stretch=(0.6, 1, 1.25)) for y in (-0.078, 0.078)]
        for y in (-0.078, 0.078):
            ball("glint", 0.011, (0.19, y - 0.012, 0.35), glint, parent=bend)
        hands = [ball("hand", 0.058, (0.03, y, 0.21), cream, parent=turn) for y in (-0.26, 0.26)]
        for y in (-0.095, 0.095):
            ball("foot", 0.07, (0.05, y, 0.036), red, parent=turn, stretch=(1.5, 1, 0.55))
        tail = [ball("tail", r, (0, 0, 0), red) for r in (0.075, 0.066, 0.056, 0.046)]
        points, speed = None, [Vector((0, 0, 0)) for _ in links]
        for frame in range(1, frames + 1):
            p = pose(frame, fixed)
            key(root, "location", frame, (side + p["x"], 0, p["z"]))
            wide = 1 / math.sqrt(p["squash"])
            key(bend, "scale", frame, (wide, wide, p["squash"]))
            key(bend, "rotation_euler", frame, (0, math.radians(p["lean"]), 0))
            for hand, y, (fore, up) in zip(hands, (-0.26, 0.26), p["arms"]):
                key(hand, "location", frame, (0.03 + fore, y, 0.21 * p["squash"] + up))
            for eye in eyes:
                key(eye, "scale", frame, (1, 1, p["eyes"]))
            anchor = world((-0.15, 0, 0.42), p, side)
            t = math.radians(p["lean"])
            rest = Vector((hang.x * math.cos(t) + hang.z * math.sin(t), 0, -hang.x * math.sin(t) + hang.z * math.cos(t)))
            rest = Vector((rest.x * math.cos(yaw), rest.x * math.sin(yaw), rest.z))
            if points is None or not fixed:                # locked to the head: no drag, no follow through
                points, before = [], anchor
                for length in links:
                    before = before + rest * length
                    points.append(before.copy())
            else:                                          # each link chases the one above it and overshoots
                for _ in range(2):
                    before = anchor
                    for n, length in enumerate(links):
                        speed[n] = speed[n] * 0.78 + (before + rest * length - points[n]) * 0.2 + Vector((0, 0, -0.004))
                        points[n] = points[n] + speed[n]
                        points[n] = before + (points[n] - before).normalized() * length
                        before = points[n]
            for ob, at in zip(tail, points):
                key(ob, "location", frame, tuple(at))
    cam, aim = camera(110)
    cam.location, aim.location = (0, -14.8, 2.5), (0, 0, 0.9)
    return {"fps": fps, "before": [(11, "No anticipation"), (29, "Even timing"), (36, "Frozen landing")],
            "after": [(6, "Anticipation"), (24, "Faster fall"), (27, "Squash, hold, settle")]}


def write(notes: dict):
    s = bpy.context.scene
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "labels.json").write_text(json.dumps({**notes, "frames": s.frame_end}))
    first, last = RANGE if RANGE else (1, s.frame_end)
    for frame in range(first, last + 1):
        target = OUT / f"{frame:04d}.png"
        if target.exists():
            continue
        s.frame_set(frame)
        s.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)


write(desk_film() if FILM == "desk" else jump_film())
