"""Render the Lab 5 comparison pair and the Depth of Field shot."""
import json
import os
import time

import bpy

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = BASE_DIR
BLEND = os.path.join(OUT_DIR, "table_lamp_lab5.blend")

if not os.path.exists(BLEND):
    raise FileNotFoundError(f"Lab 5 scene not found: {BLEND}")

print("OPEN", BLEND)
bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
cam = bpy.data.objects["CAM_Beauty"]

render = scene.render
render.resolution_x = 1600
render.resolution_y = 1200
render.resolution_percentage = 100
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"

results = {}

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type == "OPTIX"
scene.cycles.device = "GPU"
print("DEVICES", [(d.name, d.type, d.use) for d in prefs.devices])


def timed_render(path):
    render.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    elapsed = time.perf_counter() - t0
    results[os.path.basename(path)] = round(elapsed, 2)
    print(f"TIME {os.path.basename(path)}: {elapsed:.2f} s")
    return elapsed


# ---------------------------------------------------------------- warm-up
print("WARMUP cycles")
render.resolution_x = 128
render.resolution_y = 128
scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.cycles.use_adaptive_sampling = True
render.filepath = os.path.join(OUT_DIR, "_warmup.png")
bpy.ops.render.render(write_still=True)

print("WARMUP eevee")
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 2
bpy.ops.render.render(write_still=True)

render.resolution_x = 1600
render.resolution_y = 1200

# ---------------------------------------------------------------- comparison
# Same framing for both engines: no depth of field
cam.data.dof.use_dof = False

scene.render.engine = "CYCLES"
scene.cycles.samples = 512
scene.cycles.use_adaptive_sampling = False
timed_render(os.path.join(OUT_DIR, "render_cycles_512.png"))

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 64
scene.eevee.use_raytracing = True
scene.eevee.ray_tracing_method = "SCREEN"
timed_render(os.path.join(OUT_DIR, "render_eevee_64.png"))

# ---------------------------------------------------------------- DoF shot
cam.data.dof.use_dof = True
cam.data.dof.focus_object = bpy.data.objects["Lamp_Shade"]
cam.data.dof.aperture_fstop = 1.8
cam.data.dof.aperture_blades = 7
cam.data.dof.aperture_rotation = 0.20943951023931953

scene.render.engine = "CYCLES"
scene.cycles.samples = 512
for obj in bpy.data.objects:
    if obj.name.startswith("Bokeh_"):
        obj.hide_render = False
timed_render(os.path.join(OUT_DIR, "render_dof_cycles.png"))
for obj in bpy.data.objects:
    if obj.name.startswith("Bokeh_"):
        obj.hide_render = True

# ---------------------------------------------------------------- report data
info = {
    "blender": bpy.app.version_string,
    "cycles": {
        "samples": 512,
        "adaptive_sampling": False,
        "denoiser": "OptiX",
        "device": "GPU (NVIDIA GeForce RTX 2050)",
        "resolution": "1600x1200",
        "time_seconds": results.get("render_cycles_512.png"),
    },
    "eevee": {
        "taa_render_samples": 64,
        "ray_tracing": "SCREEN (SSR)",
        "resolution": "1600x1200",
        "time_seconds": results.get("render_eevee_64.png"),
    },
    "dof": {
        "engine": "Cycles",
        "samples": 512,
        "aperture_fstop": round(cam.data.dof.aperture_fstop, 2),
        "blades": 7,
        "time_seconds": results.get("render_dof_cycles.png"),
    },
}
with open(os.path.join(OUT_DIR, "render_times.json"), "w", encoding="utf-8") as fh:
    json.dump(info, fh, ensure_ascii=False, indent=2)
print("RESULTS", json.dumps(info, ensure_ascii=False))

# restore and save the delivered blend (DoF enabled, Cycles active)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "table_lamp_lab5.blend"))
try:
    os.remove(os.path.join(OUT_DIR, "_warmup.png"))
except OSError:
    pass
