"""
Hybrid Horror Pipeline - Blender 5.x EEVEE 3D Atmospheric Stage Plate Renderer (Calm Motion)
Renders short seamless 36-frame (1.5s ping-pong -> 3s cycle) 1080x1920 3D plates per location.
Tuned for calm, eerie atmospheric breathing (subtle fog drift, gentle water ripples, soft pelita
glow) so the final composite never feels restless or jittery.
Usage:
  blender --background --python render_blender_plates.py -- --work-dir ./work
"""
import argparse
import math
import os
import sys
import time
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
parser = argparse.ArgumentParser()
parser.add_argument("--work-dir", default="work")
args = parser.parse_args(argv)

t_start = time.perf_counter()
WORK_DIR = os.path.abspath(args.work_dir)
S1_DIR = os.path.join(WORK_DIR, "plate_shot1")
S2_DIR = os.path.join(WORK_DIR, "plate_shot2")
BLEND_PATH = os.path.join(WORK_DIR, "hybrid_stage.blend")
os.makedirs(S1_DIR, exist_ok=True)
os.makedirs(S2_DIR, exist_ok=True)

LOOP_FRAMES = 36

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = LOOP_FRAMES
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 95

# Fast clean EEVEE preset
eevee = scene.eevee
eevee.taa_render_samples = 8
eevee.use_raytracing = False
eevee.use_shadows = True
eevee.shadow_resolution_scale = 0.5
eevee.volumetric_start = 1.5
eevee.volumetric_end = 55.0
eevee.volumetric_tile_size = "8"
eevee.volumetric_samples = 16
eevee.use_volumetric_shadows = False

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
except Exception:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.exposure = 0.30

# World
world = bpy.data.worlds.new("HybridNightWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.018, 0.013, 0.009, 1.0)
w_bg.inputs["Strength"].default_value = 0.65
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

def make_bsdf_mat(name, color, roughness=0.85, bump_scale=0.0, bump_strength=0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if bump_scale > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 4.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_emission_mat(name, color, strength=8.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat

def make_fog_mat():
    mat = bpy.data.materials.new("CalmVolumetricFog")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.72, 0.64, 0.56, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.58

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    # Calm slow fog drift (anti-jitter polished)
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mp.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mp.inputs["Location"].default_value = (0.45, 0.16, 0.0)
    mp.inputs["Location"].keyframe_insert(data_path="default_value", frame=LOOP_FRAMES)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.14
    noise.inputs["Detail"].default_value = 2.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.015, 0.015, 0.015, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.044, 0.044, 0.044, 1.0)

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

mat_wood     = make_bsdf_mat("WoodDark", (0.022, 0.016, 0.012), roughness=0.82, bump_scale=20.0, bump_strength=0.25)
mat_roof     = make_bsdf_mat("RoofDark", (0.015, 0.012, 0.010), roughness=0.72, bump_scale=28.0, bump_strength=0.28)
mat_interior = make_bsdf_mat("InteriorWarm", (0.16, 0.085, 0.035), roughness=0.88, bump_scale=12.0, bump_strength=0.14)
mat_sand     = make_bsdf_mat("ShoreDark", (0.010, 0.009, 0.008), roughness=0.92, bump_scale=8.0, bump_strength=0.2)
mat_sil      = make_bsdf_mat("NeneDark", (0.005, 0.005, 0.007), roughness=0.95)
mat_moon     = make_emission_mat("MoonGlow", (0.96, 0.96, 1.0), strength=12.0)
mat_flame    = make_emission_mat("FlameGlow", (1.0, 0.68, 0.20), strength=28.0)

# Calm dark moonlit ocean
mat_ocean = bpy.data.materials.new("CalmOcean")
mat_ocean.use_nodes = True
ont = mat_ocean.node_tree
obsdf = ont.nodes["Principled BSDF"]
obsdf.inputs["Base Color"].default_value = (0.008, 0.012, 0.016, 1.0)
obsdf.inputs["Roughness"].default_value = 0.14
obsdf.inputs["Specular IOR Level"].default_value = 0.85
otc = ont.nodes.new("ShaderNodeTexCoord")
omap = ont.nodes.new("ShaderNodeMapping")
omap.inputs["Scale"].default_value = (1.6, 5.0, 1.0)
omap.inputs["Location"].default_value = (0.0, 0.0, 0.0)
omap.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
omap.inputs["Location"].default_value = (0.10, 0.35, 0.0)
omap.inputs["Location"].keyframe_insert(data_path="default_value", frame=LOOP_FRAMES)
onoise = ont.nodes.new("ShaderNodeTexNoise")
onoise.inputs["Scale"].default_value = 1.8
onoise.inputs["Detail"].default_value = 4.0
obump = ont.nodes.new("ShaderNodeBump")
obump.inputs["Strength"].default_value = 0.18
ont.links.new(otc.outputs["Object"], omap.inputs["Vector"])
ont.links.new(omap.outputs["Vector"], onoise.inputs["Vector"])
ont.links.new(onoise.outputs["Fac"], obump.inputs["Height"])
ont.links.new(obump.outputs["Normal"], obsdf.inputs["Normal"])

def add_box(name, loc, scale, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj

# 3D Stage
bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 28.0, 0.0))
bpy.context.active_object.data.materials.append(mat_ocean)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3.0, -2.5, -0.35), rotation=(0.03, -0.05, 0.0))
shore = bpy.context.active_object
shore.scale = (26.0, 14.0, 1.2)
shore.data.materials.append(mat_sand)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 6.0, 4.5))
fog = bpy.context.active_object
fog.scale = (36.0, 32.0, 12.0)
fog.data.materials.append(make_fog_mat())

bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.75, location=(-5.8, 34.0, 10.6))
moon = bpy.context.active_object
moon.data.materials.append(mat_moon)

# 3D Rumah Panggung
house = bpy.data.objects.new("RumahPanggung", None)
scene.collection.objects.link(house)
house.location = (1.65, 2.2, 0.25)

add_box("FloorDeck", (0.0, 0.0, 1.25), (4.6, 3.6, 0.16), mat_wood, parent=house)
for sx in (-2.05, 0.0, 2.05):
    for sy in (-1.55, 1.55):
        add_box(f"Stilt_{sx}_{sy}", (sx, sy, 0.55), (0.18, 0.18, 1.5), mat_wood, parent=house)

add_box("StairRailL", (-0.65, -2.3, 0.65), (0.08, 1.8, 0.12), mat_wood, rot=(0.68, 0, 0), parent=house)
add_box("StairRailR", (-0.15, -2.3, 0.65), (0.08, 1.8, 0.12), mat_wood, rot=(0.68, 0, 0), parent=house)
for i in range(5):
    f = (i + 1) / 6.0
    add_box(f"Step_{i}", (-0.40, -1.65 - f * 1.25, 1.15 - f * 0.98), (0.58, 0.16, 0.06), mat_wood, parent=house)

add_box("BackWall",  (0.0, 1.65, 2.55), (4.5, 0.12, 2.5), mat_interior, parent=house)
add_box("LeftWall",  (-2.2, 0.0, 2.55), (0.12, 3.4, 2.5), mat_wood, parent=house)
add_box("RightWall", (2.2, 0.0, 2.55),  (0.12, 3.4, 2.5), mat_wood, parent=house)
add_box("Ceiling",   (0.0, 0.0, 3.80),  (4.5, 3.5, 0.12), mat_interior, parent=house)

add_box("FW_Left",     (-1.88, -1.65, 2.56), (0.66, 0.12, 2.48), mat_wood, parent=house)
add_box("FW_DoorTop",  (-1.05, -1.65, 3.43), (1.02, 0.12, 0.76), mat_wood, parent=house)
add_box("FW_Mid",      (-0.10, -1.65, 2.56), (0.90, 0.12, 2.48), mat_wood, parent=house)
add_box("FW_WinBot",   (0.95,  -1.65, 1.74), (1.22, 0.12, 0.82), mat_wood, parent=house)
add_box("FW_WinTop",   (0.95,  -1.65, 3.45), (1.22, 0.12, 0.70), mat_wood, parent=house)
add_box("FW_Right",    (1.88,  -1.65, 2.56), (0.66, 0.12, 2.48), mat_wood, parent=house)
add_box("WinSill",     (0.95,  -1.72, 2.13), (1.32, 0.24, 0.08), mat_wood, parent=house)
add_box("WinMullion",  (0.95,  -1.66, 2.62), (0.06, 0.08, 0.96), mat_wood, parent=house)
add_box("WinShutter",  (1.62,  -1.85, 2.62), (0.48, 0.05, 0.92), mat_wood, rot=(0, 0, -0.55), parent=house)
add_box("RoofFront",   (0.0,   -1.15, 4.35), (5.3, 2.75, 0.14),  mat_roof, rot=(0.48, 0, 0), parent=house)
add_box("RoofBack",    (0.0,    1.15, 4.35), (5.3, 2.75, 0.14),  mat_roof, rot=(-0.48, 0, 0), parent=house)
add_box("RoofRidge",   (0.0,    0.0,  4.95), (5.4, 0.22, 0.20),  mat_roof, parent=house)

# Pelita + subtle breathing warm light
add_box("PelitaBase", (0.72, -1.55, 2.24), (0.14, 0.14, 0.12), mat_sil, parent=house)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.045, location=(0.72, -1.55, 2.34))
flame = bpy.context.active_object
flame.scale = (0.7, 0.7, 1.45)
flame.data.materials.append(mat_flame)
flame.parent = house

pelita_d = bpy.data.lights.new("PelitaLight", type="POINT")
pelita_d.color = (1.0, 0.56, 0.18)
pelita_d.shadow_soft_size = 0.22
pelita = bpy.data.objects.new("PelitaLight", pelita_d)
scene.collection.objects.link(pelita)
pelita.location = (0.65, -0.95, 2.48)
pelita.parent = house

door_d = bpy.data.lights.new("DoorLight", type="POINT")
door_d.color = (1.0, 0.48, 0.15)
door_d.energy = 210.0
door_d.shadow_soft_size = 0.35
door_l = bpy.data.objects.new("DoorLight", door_d)
scene.collection.objects.link(door_l)
door_l.location = (-1.0, -0.35, 2.45)
door_l.parent = house

# Gentle warm lamp breathing (no strobe flicker)
for fr in range(1, LOOP_FRAMES + 1, 3):
    ang = (fr - 1) / float(LOOP_FRAMES) * 2 * math.pi
    pelita_d.energy = 260.0 + 18.0 * math.sin(ang) + 8.0 * math.sin(ang * 2.0)
    pelita_d.keyframe_insert(data_path="energy", frame=fr)

# 3D Nene silhouette inside window
nene = bpy.data.objects.new("Nene", None)
scene.collection.objects.link(nene)
nene.parent = house
nene.location = (1.18, -0.95, 1.35)
bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.34, radius2=0.14, depth=1.15, location=(0, 0, 0.58))
nb = bpy.context.active_object; nb.data.materials.append(mat_sil); nb.parent = nene
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.14, location=(0, -0.02, 1.24))
nh = bpy.context.active_object; nh.data.materials.append(mat_sil); nh.parent = nene

# Lighting
sun_d = bpy.data.lights.new("MoonSun", type="SUN")
sun_d.color = (0.95, 0.84, 0.66)
sun_d.energy = 1.65
sun_d.angle = math.radians(3.5)
sun_o = bpy.data.objects.new("MoonSun", sun_d)
scene.collection.objects.link(sun_o)
sun_o.rotation_euler = (math.radians(68), math.radians(12), math.radians(-158))

kelir_d = bpy.data.lights.new("KelirBacklight", type="AREA")
kelir_d.shape = "DISK"
kelir_d.size = 11.0
kelir_d.color = (1.0, 0.66, 0.34)
kelir_d.energy = 2400.0
kelir_o = bpy.data.objects.new("KelirBacklight", kelir_d)
scene.collection.objects.link(kelir_o)
kelir_o.location = (0.4, 14.0, 4.4)
kelir_o.rotation_euler = (math.radians(-85), 0.0, 0.0)

# Camera
cam_d = bpy.data.cameras.new("HybridCam")
cam_d.lens = 35.0
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 2.8
cam_o = bpy.data.objects.new("HybridCam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

target = bpy.data.objects.new("CamTarget", None)
scene.collection.objects.link(target)
tr = cam_o.constraints.new(type="TRACK_TO")
tr.target = target
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"

# Plate 1: Warm Kelir Wide Exterior
cam_o.location = (-0.55, -12.2, 3.2)
target.location = (0.35,   2.2,  3.5)
cam_d.dof.focus_distance = 13.0
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
t_setup = time.perf_counter() - t_start

t_r1 = time.perf_counter()
scene.render.filepath = os.path.join(S1_DIR, "frame_")
bpy.ops.render.render(animation=True)
dt_r1 = time.perf_counter() - t_r1

# Plate 2: Cold Tense Window Reveal (left 38% open for 2D creeping shadow)
w_bg.inputs["Color"].default_value = (0.008, 0.015, 0.028, 1.0)
sun_d.color = (0.50, 0.72, 1.0)
kelir_d.color = (0.28, 0.48, 0.88)
kelir_d.energy = 1900.0
moon.location = (-5.2, 34.0, 9.6)
cam_o.location = (-1.95, -7.8, 2.75)
target.location = (0.85,   1.8, 2.75)
cam_d.lens = 38.0
cam_d.dof.focus_distance = 8.6

t_r2 = time.perf_counter()
scene.render.filepath = os.path.join(S2_DIR, "frame_")
bpy.ops.render.render(animation=True)
dt_r2 = time.perf_counter() - t_r2

print(f"HYBRID_BUILD_TIME: {t_setup:.2f}s | SAVED: {BLEND_PATH}", flush=True)
print(f"HYBRID_BLENDER_72F_TIME: {dt_r1 + dt_r2:.2f}s (S1={dt_r1:.2f}s, S2={dt_r2:.2f}s)", flush=True)
