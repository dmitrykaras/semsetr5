"""Build the Lab 5 scene (materials, lighting, HDRI, camera, render settings).

Opens the Lab 4 lamp file, upgrades it for Lab 5 and saves table_lamp_lab5.blend.
"""
import math
import os

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = BASE_DIR
LAB4_BLEND = os.path.normpath(os.path.join(BASE_DIR, "..", "laba4", "table_lamp.blend"))
HDRI_PATH = os.path.join(BASE_DIR, "hdri", "studio_small_09_1k.hdr")
BLEND_OUT = os.path.join(OUT_DIR, "table_lamp_lab5.blend")

if not os.path.exists(LAB4_BLEND):
    raise FileNotFoundError(f"Lab 4 scene not found: {LAB4_BLEND}")
if not os.path.exists(HDRI_PATH):
    raise FileNotFoundError(f"HDRI not found: {HDRI_PATH}")

print("OPEN", LAB4_BLEND)
bpy.ops.wm.open_mainfile(filepath=LAB4_BLEND)
scene = bpy.context.scene


def aim(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def principled_nodes(mat):
    """Rebuild a material as a clean Principled BSDF + Material Output."""
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (360, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (-220, 0)
    bsdf.width = 330
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return bsdf, out


def show_only(bsdf, names):
    """Hide unused Principled inputs so the node stays compact in screenshots."""
    for socket in bsdf.inputs:
        socket.hide = socket.name not in names


# ---------------------------------------------------------------- hierarchy
base = bpy.data.objects["Cube"]
base.name = "Lamp_Base"
base.data.name = "Lamp_Base"
base_mat_old = base.data.materials[0] if base.data.materials else None
for coll in list(base.users_collection):
    coll.objects.unlink(base)
bpy.data.collections["01_Base"].objects.link(base)
base.data.materials.clear()

for name in ("Lamp_Base", "Lamp_Stem", "Lamp_Shade"):
    obj = bpy.data.objects[name]
    obj.select_set(False)
    obj.hide_render = False

# ---------------------------------------------------------------- materials
# Matte plastic base: roughness 0.7
mat_base = base_mat_old
mat_base.name = "M_Base_Plastic"
bsdf, _ = principled_nodes(mat_base)
bsdf.label = "Матовый пластик | Roughness 0.7"
bsdf.inputs["Base Color"].default_value = (0.035, 0.036, 0.040, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.7
bsdf.inputs["IOR"].default_value = 1.48
bsdf.inputs["Specular IOR Level"].default_value = 0.5
show_only(bsdf, {"Base Color", "Metallic", "Roughness", "IOR", "Specular IOR Level"})
base.data.materials.append(mat_base)
mat_base.diffuse_color = (0.035, 0.036, 0.040, 1.0)

# Brushed metal stem: metallic 0.9, roughness 0.2
mat_stem = bpy.data.materials["M_Stem_Steel"]
mat_stem.name = "M_Stem_Brass"
bsdf, _ = principled_nodes(mat_stem)
bsdf.label = "Металл | Metallic 0.9 / Roughness 0.2"
bsdf.inputs["Base Color"].default_value = (0.78, 0.54, 0.28, 1.0)
bsdf.inputs["Metallic"].default_value = 0.9
bsdf.inputs["Roughness"].default_value = 0.2
show_only(bsdf, {"Base Color", "Metallic", "Roughness", "IOR"})
mat_stem.diffuse_color = (0.78, 0.54, 0.28, 1.0)

# Translucent shade: transmission 0.4
mat_shade = bpy.data.materials["M_Shade_Cream"]
mat_shade.name = "M_Shade_Translucent"
bsdf, _ = principled_nodes(mat_shade)
bsdf.label = "Абажур | Transmission 0.4"
bsdf.inputs["Base Color"].default_value = (0.95, 0.86, 0.70, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.3
bsdf.inputs["IOR"].default_value = 1.45
bsdf.inputs["Transmission Weight"].default_value = 0.4
bsdf.inputs["Thin Wall"].default_value = True
show_only(bsdf, {"Base Color", "Roughness", "IOR", "Transmission Weight", "Thin Wall"})
mat_shade.diffuse_color = (0.95, 0.86, 0.70, 1.0)
mat_shade.use_backface_culling = False

# Darker matte backdrop so the lamp and the bokeh read clearly
mat_backdrop = bpy.data.materials["M_Backdrop"]
bsdf, _ = principled_nodes(mat_backdrop)
bsdf.label = "Фон студии"
bsdf.inputs["Base Color"].default_value = (0.018, 0.018, 0.020, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.62
mat_backdrop.diffuse_color = (0.018, 0.018, 0.020, 1.0)

# ---------------------------------------------------------------- world HDRI
world = bpy.data.worlds["World"]
nt = world.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld")
out.location = (520, 0)
bg = nt.nodes.new("ShaderNodeBackground")
bg.location = (300, 0)
bg.inputs["Strength"].default_value = 0.28
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.location = (60, 0)
mapping = nt.nodes.new("ShaderNodeMapping")
mapping.location = (-150, 0)
mapping.inputs["Rotation"].default_value[2] = math.radians(35)
texco = nt.nodes.new("ShaderNodeTexCoord")
texco.location = (-360, 0)
nt.links.new(texco.outputs["Generated"], mapping.inputs["Vector"])
nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
nt.links.new(env.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
env.image = bpy.data.images.load(HDRI_PATH, check_existing=True)
env.image.name = "HDRI_Studio_Small_09"
env.label = "HDRI: studio_small_09 (1K)"

# ---------------------------------------------------------------- lighting
light_specs = {
    "LGT_Key": dict(kind="AREA", loc=(1.05, -1.15, 1.35), target=(0, 0, 0.26),
                    energy=30.0, color=(1.0, 0.95, 0.88), size=1.2),
    "LGT_Fill": dict(kind="AREA", loc=(-1.35, -0.75, 0.75), target=(0, 0, 0.18),
                     energy=9.0, color=(0.82, 0.88, 1.0), size=1.8),
    "LGT_Rim": dict(kind="AREA", loc=(-0.35, 1.25, 0.95), target=(0, 0, 0.30),
                    energy=22.0, color=(1.0, 0.93, 0.84), size=0.9),
    "LGT_Bulb": dict(kind="POINT", loc=(0, 0, 0.352), target=None,
                     energy=5.5, color=(1.0, 0.62, 0.32), size=0.03),
}
for name, spec in light_specs.items():
    obj = bpy.data.objects[name]
    obj.location = spec["loc"]
    if spec["target"] is not None:
        aim(obj, spec["target"])
    lamp = obj.data
    lamp.type = spec["kind"]
    lamp.energy = spec["energy"]
    lamp.color = spec["color"]
    if spec["kind"] == "AREA":
        lamp.shape = "SQUARE"
        lamp.size = spec["size"]
    else:
        lamp.shadow_soft_size = spec["size"]
        lamp.use_shadow = True
    lamp.use_custom_distance = False

# ---------------------------------------------------------------- camera
cam_obj = bpy.data.objects["CAM_Beauty"]
cam = cam_obj.data
cam_obj.location = (0.78, -1.00, 0.53)
aim(cam_obj, (0.0, 0.0, 0.225))
cam.lens = 55.0
cam.sensor_width = 36.0
cam.dof.use_dof = True
cam.dof.focus_object = bpy.data.objects["Lamp_Shade"]
cam.dof.aperture_fstop = 1.8
cam.dof.aperture_blades = 7
cam.dof.aperture_rotation = math.radians(12)
scene.camera = cam_obj

# ---------------------------------------------------------------- render
render = scene.render
render.engine = "CYCLES"
render.resolution_x = 1600
render.resolution_y = 1200
render.resolution_percentage = 100
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.film_transparent = False
render.use_persistent_data = True

scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.25
scene.view_settings.gamma = 1.0

cycles = scene.cycles
cycles.device = "GPU"
cycles.samples = 512
cycles.use_adaptive_sampling = False
cycles.use_denoising = True
cycles.denoiser = "OPTIX"
cycles.max_bounces = 10
cycles.diffuse_bounces = 4
cycles.glossy_bounces = 4
cycles.transmission_bounces = 8
cycles.transparent_max_bounces = 8
cycles.caustics_reflective = False
cycles.caustics_refractive = False
cycles.blur_glossy = 1.0
cycles.use_light_tree = True

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type == "OPTIX"

eevee = scene.eevee
eevee.taa_render_samples = 64
eevee.use_raytracing = True
eevee.ray_tracing_method = "SCREEN"
eevee.ray_tracing_options.use_denoise = True
eevee.use_shadows = True

# ---------------------------------------------------------------- bokeh props
# Small emissive spheres behind the lamp. They are only camera-visible and are
# enabled for the Depth of Field shot, where they render as out-of-focus bokeh.
bokeh_specs = [
    ((-2.00, 1.10, 0.26), (1.0, 0.62, 0.30), 0.030),
    ((-1.85, 1.40, 0.36), (0.55, 0.75, 1.0), 0.026),
    ((-0.59, 1.40, 0.24), (1.0, 0.70, 0.38), 0.032),
    ((-0.52, 1.64, 0.40), (0.55, 0.75, 1.0), 0.028),
    ((-1.04, 1.74, 0.48), (1.0, 0.66, 0.34), 0.022),
]


def bokeh_material(name, color):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (0, 0)
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = 12.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


studio = bpy.data.collections["Studio"]
for i, (loc, color, radius) in enumerate(bokeh_specs, start=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = f"Bokeh_{i:02d}"
    obj.data.name = f"Bokeh_{i:02d}"
    obj.location = loc
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    studio.objects.link(obj)
    name = "M_Bokeh_Warm" if i % 2 else "M_Bokeh_Cool"
    obj.data.materials.append(bokeh_material(name, color))
    obj.visible_camera = True
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    obj.visible_volume_scatter = False
    obj.visible_shadow = False
    obj.hide_render = False

# ---------------------------------------------------------------- save
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print("SAVED", BLEND_OUT)
print("MATERIALS", [(m.name, m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value) for m in (mat_base, mat_stem, mat_shade)])
