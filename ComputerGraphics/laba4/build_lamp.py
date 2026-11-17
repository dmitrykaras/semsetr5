"""Build the desk lamp (lab 4) in Blender.

Run headless:
    blender -b --factory-startup --python build_lamp.py -- <out_dir>

Produces:
    <out_dir>/table_lamp.blend
    <out_dir>/table_lamp.glb
    <out_dir>/table_lamp.fbx
"""
import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

# ----------------------------------------------------------------------------
# parameters (metres)
# ----------------------------------------------------------------------------
BASE_W = 0.240          # base footprint
BASE_H = 0.032          # base thickness
BASE_BEVEL = 0.010
STEM_R = 0.0085
STEM_TOP = 0.430
SHADE_BOTTOM = 0.300
SHADE_HEIGHT = 0.145
SHADE_R_BOTTOM = 0.115
SHADE_R_TOP = 0.020
SHADE_WALL = 0.003

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [sys.argv[-1]]
OUT_DIR = argv[0]
os.makedirs(OUT_DIR, exist_ok=True)


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    return scene


def new_collection(name, parent):
    coll = bpy.data.collections.new(name)
    parent.children.link(coll)
    return coll


def move_to(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_modifiers(obj):
    select_only(obj)
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def smooth_and_sharpen(obj, angle_deg=32.0):
    """Smooth shading, but keep edges sharper than angle_deg hard.

    In Blender 4.1+ the ``use_auto_smooth`` flag is gone: a hard edge is an
    edge marked as sharp, which always splits the normals.
    """
    me = obj.data
    for poly in me.polygons:
        poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.edges.ensure_lookup_table()
    limit = math.radians(angle_deg)
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            try:
                if edge.calc_face_angle(0.0) > limit:
                    edge.smooth = False
            except ValueError:
                pass
    bm.to_mesh(me)
    bm.free()
    me.update()


def make_material(name, color, metallic=0.0, roughness=0.5, coat=0.0,
                  coat_roughness=0.1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    mat.diffuse_color = (*color, 1.0)
    return mat


# ----------------------------------------------------------------------------
# scene
# ----------------------------------------------------------------------------
scene = reset()

lamp_coll = new_collection("Desk_Lamp", scene.collection)
coll_base = new_collection("01_Base", lamp_coll)
coll_stem = new_collection("02_Stem", lamp_coll)
coll_shade = new_collection("03_Shade", lamp_coll)
studio_coll = new_collection("Studio", scene.collection)

mat_base = make_material("M_Base_Graphite", (0.022, 0.023, 0.026),
                         metallic=0.45, roughness=0.38, coat=0.30)
mat_stem = make_material("M_Stem_Steel", (0.58, 0.59, 0.61),
                         metallic=1.0, roughness=0.24)
mat_shade = make_material("M_Shade_Cream", (0.78, 0.70, 0.55),
                          metallic=0.0, roughness=0.62)

# --- 1. base: cube with rounded edges --------------------------------------
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, BASE_H / 2))
base = bpy.context.object
base.name = "Lamp_Base"
base.scale = (BASE_W, BASE_W, BASE_H)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

bev = base.modifiers.new("Bevel", "BEVEL")
bev.width = BASE_BEVEL
bev.segments = 4
bev.limit_method = "ANGLE"
bev.angle_limit = math.radians(30)
bev.miter_outer = "MITER_ARC"

sub = base.modifiers.new("Subdivision Surface", "SUBSURF")
sub.levels = 1
sub.render_levels = 2
sub.quality = 3

apply_modifiers(base)
smooth_and_sharpen(base, 40.0)
base.data.materials.append(mat_base)
move_to(base, coll_base)

# --- 2. stem: bent cylinder (bezier path + round bevel) --------------------
curve = bpy.data.curves.new("Stem_Path", "CURVE")
curve.dimensions = "3D"
curve.resolution_u = 32
curve.bevel_depth = STEM_R
curve.bevel_resolution = 6
curve.use_fill_caps = True

spline = curve.splines.new("BEZIER")
spline.bezier_points.add(3)
points = [(0.0, 0.0, 0.018),
          (0.050, 0.0, 0.135),
          (-0.042, 0.0, 0.275),
          (0.0, 0.0, STEM_TOP)]
for bp, co in zip(spline.bezier_points, points):
    bp.co = co
    bp.handle_left_type = bp.handle_right_type = "AUTO"

# keep the tube vertical where it leaves the base and where it enters the shade
first, last = spline.bezier_points[0], spline.bezier_points[-1]
first.handle_left_type = first.handle_right_type = "FREE"
first.handle_right = (0.0, 0.0, 0.075)
last.handle_left_type = last.handle_right_type = "FREE"
last.handle_left = (0.0, 0.0, STEM_TOP - 0.055)

stem = bpy.data.objects.new("Lamp_Stem", curve)
coll_stem.objects.link(stem)
select_only(stem)
bpy.ops.object.convert(target="MESH")
stem = bpy.context.object

sub = stem.modifiers.new("Subdivision Surface", "SUBSURF")
sub.levels = 1
sub.render_levels = 2
apply_modifiers(stem)
smooth_and_sharpen(stem, 50.0)
stem.data.materials.append(mat_stem)
move_to(stem, coll_stem)

# --- 3. shade: truncated cone ----------------------------------------------
bpy.ops.mesh.primitive_cone_add(vertices=64,
                                radius1=SHADE_R_BOTTOM,
                                radius2=SHADE_R_TOP,
                                depth=SHADE_HEIGHT,
                                end_fill_type="NGON",
                                location=(0.0, 0.0,
                                          SHADE_BOTTOM + SHADE_HEIGHT / 2))
shade = bpy.context.object
shade.name = "Lamp_Shade"

# open the bottom: a real lampshade is hollow and lets the light out downwards
# (mesh is in local coordinates, the object origin is in the middle of the cone)
bottom_z = -SHADE_HEIGHT / 2
bm = bmesh.new()
bm.from_mesh(shade.data)
bottom = [f for f in bm.faces
          if all(v.co.z < bottom_z + 1e-4 for v in f.verts)]
bmesh.ops.delete(bm, geom=bottom, context="FACES")
bm.to_mesh(shade.data)
bm.free()
shade.data.update()

sol = shade.modifiers.new("Solidify", "SOLIDIFY")
sol.thickness = SHADE_WALL
sol.offset = -1.0
sol.use_even_offset = True

bev = shade.modifiers.new("Bevel", "BEVEL")
bev.width = 0.0012
bev.segments = 2
bev.limit_method = "ANGLE"
bev.angle_limit = math.radians(30)
bev.miter_outer = "MITER_ARC"

apply_modifiers(shade)
smooth_and_sharpen(shade, 34.0)
shade.data.materials.append(mat_shade)
move_to(shade, coll_shade)

# --- metadata ---------------------------------------------------------------
for obj, desc in ((base, "Основание: куб 240x240x32 мм, Bevel + Subdivision Surface"),
                  (stem, "Ножка: изогнутый цилиндр d=17 мм, Subdivision Surface"),
                  (shade, "Абажур: усечённый конус R115/R20, h=145 мм, Solidify + Bevel")):
    obj["element"] = desc
    obj["modifiers_applied"] = True

base.data.name = "Lamp_Base"
stem.data.name = "Lamp_Stem"
shade.data.name = "Lamp_Shade"

# ----------------------------------------------------------------------------
# studio: cyclorama, lights, camera (not exported)
# ----------------------------------------------------------------------------
def build_cyclorama(coll, material, width=8.0, depth=3.0, radius=1.2,
                    height=4.5):
    """Floor that bends smoothly into a back wall (photographic studio sweep)."""
    xs = [(-width / 2) + width * i / 16 for i in range(17)]
    ys = []
    steps = 90
    for i in range(steps + 1):
        t = -depth + (height - (-depth)) * i / steps
        if t <= 1.0:
            ys.append((t, 0.0))
        else:
            s = t - 1.0
            quarter = math.pi / 2 * radius
            if s <= quarter:
                ang = s / radius
                ys.append((1.0 + radius * math.sin(ang),
                           radius * (1.0 - math.cos(ang))))
            else:
                ys.append((1.0 + radius,
                           radius + (s - quarter)))

    bm = bmesh.new()
    grid = [[bm.verts.new((x, y, z)) for x in xs] for (y, z) in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1],
                          grid[j + 1][i + 1], grid[j + 1][i]))
    bm.normal_update()
    me = bpy.data.meshes.new("Backdrop")
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    me.materials.append(material)
    obj = bpy.data.objects.new("Backdrop", me)
    coll.objects.link(obj)
    return obj


floor_mat = make_material("M_Backdrop", (0.52, 0.52, 0.53), roughness=0.62)
floor = build_cyclorama(studio_coll, floor_mat)


def add_area_light(name, location, energy, size, target=(0.0, 0.0, 0.22),
                   color=(1.0, 1.0, 1.0)):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    studio_coll.objects.link(obj)
    return obj


add_area_light("LGT_Key", (1.05, -1.15, 1.35), 95.0, 1.4,
               color=(1.0, 0.97, 0.92))
add_area_light("LGT_Fill", (-1.35, -0.75, 0.75), 40.0, 1.8,
               color=(0.86, 0.90, 1.0))
add_area_light("LGT_Rim", (-0.35, 1.25, 0.95), 70.0, 0.9,
               color=(1.0, 0.95, 0.88))

# warm bulb light inside the shade -> pool of light on the floor
bulb = bpy.data.lights.new("LGT_Bulb", type="POINT")
bulb.energy = 9.0
bulb.color = (1.0, 0.72, 0.42)
bulb.shadow_soft_size = 0.02
bulb_obj = bpy.data.objects.new("LGT_Bulb", bulb)
bulb_obj.location = (0.0, 0.0, 0.352)
studio_coll.objects.link(bulb_obj)

cam_data = bpy.data.cameras.new("CAM_Beauty")
cam_data.lens = 60.0
cam = bpy.data.objects.new("CAM_Beauty", cam_data)
cam.location = (0.95, -1.25, 0.62)
cam.rotation_euler = (Vector((0.0, 0.0, 0.215)) - cam.location)\
    .to_track_quat("-Z", "Y").to_euler()
studio_coll.objects.link(cam)
scene.camera = cam

# ----------------------------------------------------------------------------
# render settings
# ----------------------------------------------------------------------------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.render.resolution_x = 1200
scene.render.resolution_y = 1000
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -0.55
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass

world = bpy.data.worlds.new("World")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.55, 0.56, 0.58, 1.0)
bg.inputs[1].default_value = 0.45
scene.world = world

# ----------------------------------------------------------------------------
# save + export
# ----------------------------------------------------------------------------
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "table_lamp.blend"),
                            compress=True)

bpy.ops.object.select_all(action="DESELECT")
for obj in (base, stem, shade):
    obj.select_set(True)
bpy.context.view_layer.objects.active = base

glb = os.path.join(OUT_DIR, "table_lamp.glb")
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB",
                          use_selection=True, export_apply=True,
                          export_yup=True, export_cameras=False,
                          export_lights=False)

fbx = os.path.join(OUT_DIR, "table_lamp.fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True,
                         object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
                         mesh_smooth_type="FACE", bake_space_transform=False,
                         axis_forward="-Z", axis_up="Y")

print("=== BUILD DONE ===")
for obj in (base, stem, shade):
    print(obj.name, "verts", len(obj.data.vertices),
          "polys", len(obj.data.polygons),
          "dims", tuple(round(v, 4) for v in obj.dimensions),
          "z", round(obj.location.z, 4))
print("saved", os.path.join(OUT_DIR, "table_lamp.blend"))
