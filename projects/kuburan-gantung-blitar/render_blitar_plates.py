"""
Blitar Kuburan Gantung (Hybrid C) - Blender 5.3 EEVEE 4-Location 3D Atmospheric Stage Renderer
Builds & renders 4 reusable 36-frame (1.5s ping-pong -> 3s seamless loop) native 1080x1920 plates:
  1. gerbang_cungkup_kabut  - Javanese joglo/limasan cungkup exterior + stone gate + warm pelita in fog
  2. jalan_melati_malam     - Lonely wet night alley in Blitar with single vintage lamp + compound wall
  3. dalam_cungkup_gantung  - Elevated/suspended grave pusara on pillars + hanging ceremonial cloth + pelita
  4. bayangan_tanah_retak   - Low-angle close-up under the elevated grave pillars + cold doorway moonlight
Calm anti-jitter motion + fast EEVEE preset (TAA=8, volumetric_samples=16, no volumetric shadows).
"""
import argparse
import math
import os
import sys
import time
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
parser = argparse.ArgumentParser()
parser.add_argument("--work-dir", required=True)
args = parser.parse_args(argv)

t0 = time.perf_counter()
WORK = os.path.abspath(args.work_dir)
PLATES = os.path.join(WORK, "plates")
BLEND_PATH = os.path.join(WORK, "blitar_kuburan_gantung.blend")
LOOP_FRAMES = 36

LOCS = [
    "gerbang_cungkup_kabut",
    "jalan_melati_malam",
    "dalam_cungkup_gantung",
    "bayangan_tanah_retak",
]
for loc in LOCS:
    os.makedirs(os.path.join(PLATES, loc), exist_ok=True)

# ---------------------------------------------------------
# 1. Clean scene & fast EEVEE 5.3 setup
# ---------------------------------------------------------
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

eevee = scene.eevee
eevee.taa_render_samples = 8
eevee.use_raytracing = False
eevee.use_shadows = True
eevee.shadow_resolution_scale = 0.5
eevee.volumetric_start = 1.0
eevee.volumetric_end = 50.0
eevee.volumetric_tile_size = "8"
eevee.volumetric_samples = 16
eevee.use_volumetric_shadows = False

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
except Exception:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.exposure = 0.35

# World
world = bpy.data.worlds.new("BlitarNightWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.015, 0.012, 0.010, 1.0)
w_bg.inputs["Strength"].default_value = 0.55
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Materials
def make_bsdf(name, color, rough=0.85, bump_scale=0.0, bump_str=0.2, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if bump_scale > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale
        n.inputs["Detail"].default_value = 4.0
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump_str
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def make_emissive(name, color, strength=12.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m

def make_calm_fog(name, tint=(0.68, 0.62, 0.56), dens_lo=0.014, dens_hi=0.044):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*tint, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.58
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mp.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mp.inputs["Location"].default_value = (0.42, 0.14, 0.0)
    mp.inputs["Location"].keyframe_insert(data_path="default_value", frame=LOOP_FRAMES)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.16
    n.inputs["Detail"].default_value = 2.0
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.35
    r.color_ramp.elements[0].color = (dens_lo, dens_lo, dens_lo, 1.0)
    r.color_ramp.elements[1].position = 0.72
    r.color_ramp.elements[1].color = (dens_hi, dens_hi, dens_hi, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m

mat_stone    = make_bsdf("OldStone", (0.032, 0.028, 0.025), rough=0.86, bump_scale=14.0, bump_str=0.35)
mat_wood     = make_bsdf("TeakDark", (0.026, 0.017, 0.012), rough=0.80, bump_scale=22.0, bump_str=0.25)
mat_roof     = make_bsdf("ClayTile", (0.022, 0.015, 0.012), rough=0.75, bump_scale=30.0, bump_str=0.28)
mat_wet_road = make_bsdf("WetRoad", (0.012, 0.013, 0.016), rough=0.18, bump_scale=12.0, bump_str=0.16, spec=0.9)
mat_soil     = make_bsdf("WetSoil", (0.018, 0.014, 0.011), rough=0.62, bump_scale=26.0, bump_str=0.40, spec=0.45)
mat_cloth    = make_bsdf("HangingCloth", (0.14, 0.12, 0.095), rough=0.92, bump_scale=8.0, bump_str=0.18)
mat_warm_wall = make_bsdf("WarmInterior", (0.12, 0.072, 0.036), rough=0.90, bump_scale=10.0, bump_str=0.18)
mat_moon     = make_emissive("MoonDisc", (0.95, 0.96, 1.0), 12.0)
mat_flame    = make_emissive("PelitaCore", (1.0, 0.65, 0.18), 26.0)
mat_lamp     = make_emissive("StreetLamp", (1.0, 0.72, 0.30), 22.0)

def new_stage(name, offset_x):
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root.location = (offset_x, 0.0, 0.0)
    return root

def add_box(name, loc, scale, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o

def add_point(name, loc, color, energy, size=0.25, parent=None, breathe=0.0):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    if parent:
        lo.parent = parent
    if breathe > 0:
        for fr in range(1, LOOP_FRAMES + 1, 3):
            ang = (fr - 1) / float(LOOP_FRAMES) * 2 * math.pi
            ld.energy = energy + breathe * math.sin(ang) + (breathe * 0.4) * math.sin(ang * 2.0)
            ld.keyframe_insert(data_path="energy", frame=fr)
    return lo, ld

def add_area(name, loc, rot_deg, color, energy, size=8.0, parent=None):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "DISK"
    ld.size = size
    ld.color = color
    ld.energy = energy
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if parent:
        lo.parent = parent
    return lo, ld

# =========================================================
# STAGE 1 (X = 0): gerbang_cungkup_kabut
# Javanese Cungkup Makam Gantung + Gapura Gate + Mist
# =========================================================
s1 = new_stage("Stage1_GerbangCungkup", 0.0)
add_box("S1_Ground", (0, 2, -0.5), (26, 28, 1.0), mat_soil, parent=s1)
add_box("S1_Fog", (0, 4, 4.5), (24, 24, 11.0), make_calm_fog("Fog1", (0.72, 0.64, 0.54), 0.015, 0.044), parent=s1)

# Moon upper left
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=1.55, location=(-4.4, 28.0, 9.8))
m1 = bpy.context.active_object; m1.data.materials.append(mat_moon); m1.parent = s1

# Tiered Javanese Cungkup / Pendopo building (offset slightly right)
cx, cy = 0.8, 3.8
add_box("CungkupBase1", (cx, cy, 0.35), (6.4, 5.2, 0.7), mat_stone, parent=s1)
add_box("CungkupBase2", (cx, cy, 0.85), (5.6, 4.4, 0.35), mat_stone, parent=s1)
# Back/side walls & open glowing central doorway
add_box("C_Back",  (cx, cy + 1.9, 2.5), (5.2, 0.2, 3.0), mat_warm_wall, parent=s1)
add_box("C_Left",  (cx - 2.5, cy, 2.5), (0.2, 4.0, 3.0), mat_wood, parent=s1)
add_box("C_Right", (cx + 2.5, cy, 2.5), (0.2, 4.0, 3.0), mat_wood, parent=s1)
add_box("C_FW_L",  (cx - 1.6, cy - 1.9, 2.5), (1.8, 0.2, 3.0), mat_wood, parent=s1)
add_box("C_FW_R",  (cx + 1.6, cy - 1.9, 2.5), (1.8, 0.2, 3.0), mat_wood, parent=s1)
add_box("C_FW_T",  (cx, cy - 1.9, 3.65), (1.6, 0.2, 0.7), mat_wood, parent=s1)
# Half-open wooden door leaf
add_box("C_DoorLeaf", (cx + 0.72, cy - 2.25, 2.15), (0.75, 0.08, 2.25), mat_wood, rot=(0, 0, -0.55), parent=s1)
# 4 carved Javanese pendopo pillars
for px in (-2.2, -0.9, 0.9, 2.2):
    add_box(f"C_Pillar_{px}", (cx + px, cy - 2.05, 2.45), (0.20, 0.20, 2.9), mat_wood, parent=s1)
# Tiered Joglo Roof (lower eaves + upper crown)
add_box("C_RoofLowF", (cx, cy - 1.3, 4.25), (7.2, 3.4, 0.18), mat_roof, rot=(0.35, 0, 0), parent=s1)
add_box("C_RoofLowB", (cx, cy + 1.3, 4.25), (7.2, 3.4, 0.18), mat_roof, rot=(-0.35, 0, 0), parent=s1)
add_box("C_RoofTopF", (cx, cy - 0.65, 5.45), (3.6, 2.0, 0.18), mat_roof, rot=(0.68, 0, 0), parent=s1)
add_box("C_RoofTopB", (cx, cy + 0.65, 5.45), (3.6, 2.0, 0.18), mat_roof, rot=(-0.68, 0, 0), parent=s1)
add_box("C_RoofCrown", (cx, cy, 6.25), (3.8, 0.28, 0.28), mat_roof, parent=s1)

# Elevated grave silhouette dimly visible inside open doorway!
add_box("C_InnerPusara", (cx, cy + 0.35, 2.10), (1.8, 0.85, 0.45), mat_stone, parent=s1)
for gx in (-0.7, 0.7):
    add_box(f"C_InnerLeg_{gx}", (cx + gx, cy + 0.35, 1.45), (0.14, 0.65, 0.85), mat_wood, parent=s1)

# Foreground stone gate pillars (Gapura)
add_box("GateWallL", (-3.8, -1.8, 1.35), (3.2, 0.45, 2.7), mat_stone, parent=s1)
add_box("GatePillarL", (-2.1, -1.8, 1.85), (0.65, 0.65, 3.7), mat_stone, parent=s1)
add_box("GateCapL", (-2.1, -1.8, 3.85), (0.95, 0.95, 0.32), mat_roof, parent=s1)
add_box("GatePillarR", (2.6, -1.8, 1.85), (0.65, 0.65, 3.7), mat_stone, parent=s1)
add_box("GateCapR", (2.6, -1.8, 3.85), (0.95, 0.95, 0.32), mat_roof, parent=s1)
add_box("GateWallR", (4.4, -1.8, 1.35), (3.2, 0.45, 2.7), mat_stone, parent=s1)

# Warm flickering interior pelita + warm backlit kelir fog glow
add_point("S1_Pelita", (cx, cy - 0.4, 2.35), (1.0, 0.55, 0.18), 320.0, 0.25, parent=s1, breathe=22.0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.055, location=(cx, cy - 1.2, 1.55))
fl1 = bpy.context.active_object; fl1.data.materials.append(mat_flame); fl1.parent = s1
add_area("S1_KelirGlow", (0.2, 12.5, 4.5), (-85, 0, 0), (1.0, 0.68, 0.36), 2400.0, 11.0, parent=s1)

# =========================================================
# STAGE 2 (X = 60): jalan_melati_malam
# Lonely wet street at night in Blitar + single vintage lamp
# =========================================================
s2 = new_stage("Stage2_JalanMelati", 60.0)
add_box("S2_Road", (0, 12, -0.5), (10, 42, 1.0), mat_wet_road, parent=s2)
add_box("S2_Fog", (0, 10, 4.0), (18, 34, 10.0), make_calm_fog("Fog2", (0.48, 0.56, 0.68), 0.018, 0.048), parent=s2)
# Left Pesanggrahan dark brick compound wall + top roof trim
add_box("S2_WallL", (-3.4, 12, 1.65), (0.5, 36, 3.3), mat_stone, parent=s2)
add_box("S2_WallCapL", (-3.4, 12, 3.45), (0.95, 36, 0.25), mat_roof, parent=s2)
# Wooden gate recess in left wall
add_box("S2_GateSlats", (-3.1, 6.5, 1.45), (0.15, 2.4, 2.8), mat_wood, parent=s2)
# Right dark fence & old house eaves
add_box("S2_WallR", (3.6, 12, 1.5), (0.6, 36, 3.0), mat_stone, parent=s2)
add_box("S2_HouseR", (5.2, 14, 3.6), (3.4, 12, 3.2), mat_wood, parent=s2)
# Single vintage iron streetlamp post on right casting warm pool on wet asphalt
add_box("S2_Post", (2.6, 7.5, 2.6), (0.12, 0.12, 5.2), mat_wood, parent=s2)
add_box("S2_Arm", (1.9, 7.5, 5.05), (1.4, 0.10, 0.10), mat_wood, parent=s2)
add_box("S2_Shade", (1.25, 7.5, 4.92), (0.55, 0.55, 0.12), mat_roof, parent=s2)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.14, location=(60.0 + 1.25, 7.5, 4.78))
bulb = bpy.context.active_object; bulb.data.materials.append(mat_lamp)
bulb.parent = s2; bulb.location = (1.25, 7.5, 4.78)
add_point("S2_LampLight", (1.25, 7.5, 4.55), (1.0, 0.68, 0.28), 380.0, 0.35, parent=s2, breathe=16.0)
# Cold eerie moonlight haze deep down the alley
add_area("S2_BackMoon", (-0.5, 24.0, 5.5), (-85, 0, 0), (0.32, 0.52, 0.90), 2200.0, 10.0, parent=s2)

# =========================================================
# STAGE 3 (X = 120): dalam_cungkup_gantung
# Interior of Cungkup: Elevated Suspended Grave + Hanging Cloth
# =========================================================
s3 = new_stage("Stage3_DalamCungkup", 120.0)
add_box("S3_Floor", (0, 2, -0.5), (12, 14, 1.0), mat_soil, parent=s3)
add_box("S3_BackWall", (0, 5.2, 2.8), (10, 0.3, 6.0), mat_warm_wall, parent=s3)
add_box("S3_LeftWall", (-4.2, 1.5, 2.8), (0.3, 10, 6.0), mat_wood, parent=s3)
add_box("S3_RightWall", (4.2, 1.5, 2.8), (0.3, 10, 6.0), mat_wood, parent=s3)
add_box("S3_Ceiling", (0, 1.5, 5.4), (10, 10, 0.3), mat_wood, parent=s3)
add_box("S3_Fog", (0, 2.0, 2.5), (10, 10, 6.0), make_calm_fog("Fog3", (0.72, 0.60, 0.48), 0.022, 0.055), parent=s3)

# THE SUSPENDED / ELEVATED GRAVE (KUBURAN GANTUNG) — clear air gap visible beneath!
# Four dark carved teak pillars holding the stone pusara platform at Z = 1.25m
for gx in (-1.35, 1.35):
    for gy in (1.75, 2.85):
        add_box(f"S3_Leg_{gx}_{gy}", (gx, gy, 0.62), (0.18, 0.18, 1.24), mat_wood, parent=s3)
# Heavy crossbeams & elevated stone tomb chest
add_box("S3_Platform", (0.0, 2.30, 1.32), (3.2, 1.45, 0.22), mat_stone, parent=s3)
add_box("S3_Pusara",   (0.0, 2.30, 1.68), (2.6, 1.05, 0.52), mat_stone, parent=s3)
# Headstone & footstone (maesan Jawa)
add_box("S3_NisanL", (-0.95, 2.30, 2.18), (0.20, 0.38, 0.65), mat_stone, parent=s3)
add_box("S3_NisanR", (0.95,  2.30, 2.18), (0.18, 0.32, 0.55), mat_stone, parent=s3)

# Ceremonial robe / cloth hanging gently from wooden beam above the pusara (true Blitar lore!)
add_box("S3_CrossBeam", (0.0, 2.30, 4.35), (6.5, 0.20, 0.22), mat_wood, parent=s3)
cloth_root = bpy.data.objects.new("HangingRobe", None)
scene.collection.objects.link(cloth_root)
cloth_root.parent = s3
cloth_root.location = (0.0, 2.28, 4.25)
add_box("S3_Hanger", (0.0, 0.0, -0.35), (0.95, 0.08, 0.08), mat_wood, parent=cloth_root)
add_box("S3_RobeBody", (0.0, 0.0, -0.95), (0.72, 0.10, 1.15), mat_cloth, parent=cloth_root)
add_box("S3_RobeSleeveL", (-0.44, 0.0, -0.78), (0.26, 0.10, 0.72), mat_cloth, rot=(0, 0.18, 0), parent=cloth_root)
add_box("S3_RobeSleeveR", (0.44, 0.0, -0.78), (0.26, 0.10, 0.72), mat_cloth, rot=(0, -0.18, 0), parent=cloth_root)
# Ultra-gentle eerie sway of hanging robe
for fr in range(1, LOOP_FRAMES + 1, 4):
    ang = (fr - 1) / float(LOOP_FRAMES) * 2 * math.pi
    cloth_root.rotation_euler = (0.0, 0.028 * math.sin(ang), 0.0)
    cloth_root.keyframe_insert(data_path="rotation_euler", frame=fr)

# Flickering floor pelita right beneath/beside the suspended grave (highlights the empty gap under tomb!)
add_box("S3_PelitaStand", (-0.15, 1.45, 0.10), (0.22, 0.22, 0.20), mat_wood, parent=s3)
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.055, location=(0, 0, 0))
fl3 = bpy.context.active_object; fl3.data.materials.append(mat_flame); fl3.parent = s3; fl3.location = (-0.15, 1.45, 0.26)
add_point("S3_PelitaLight", (-0.15, 1.50, 0.55), (1.0, 0.52, 0.16), 190.0, 0.20, parent=s3, breathe=20.0)
# Soft rim backlight behind the grave showing the space underneath clearly
add_area("S3_BackRim", (0.0, 4.4, 0.85), (-90, 0, 0), (0.95, 0.58, 0.25), 260.0, 3.2, parent=s3)

# =========================================================
# STAGE 4 (X = 180): bayangan_tanah_retak
# Low-angle close-up under suspended grave pillars + cold doorway shaft
# =========================================================
s4 = new_stage("Stage4_TanahRetak", 180.0)
add_box("S4_SoilFloor", (0, 2, -0.5), (12, 14, 1.0), mat_soil, parent=s4)
add_box("S4_Fog", (0, 2.0, 1.5), (10, 10, 4.5), make_calm_fog("Fog4", (0.44, 0.58, 0.78), 0.025, 0.062), parent=s4)
# Wooden threshold plank in foreground
add_box("S4_Threshold", (0.0, -0.8, 0.08), (4.5, 0.35, 0.18), mat_wood, parent=s4)
# Suspended grave belly looming overhead at Z = 1.15m with heavy pillars framing left & right
add_box("S4_PillarL", (-1.15, 2.0, 0.62), (0.24, 0.24, 1.25), mat_wood, parent=s4)
add_box("S4_PillarR", (1.15,  2.0, 0.62), (0.24, 0.24, 1.25), mat_wood, parent=s4)
add_box("S4_GraveBelly", (0.0, 2.2, 1.38), (3.4, 1.6, 0.45), mat_stone, parent=s4)
# Dark earthen mound / fallen soil patch dead center underneath the grave!
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.45, location=(0, 0, 0))
mound = bpy.context.active_object; mound.scale = (1.3, 0.9, 0.28); mound.data.materials.append(mat_soil)
mound.parent = s4; mound.location = (0.05, 1.45, 0.02)
# Cold moonlight shaft from doorway hitting the wet soil + eerie warm glow leaking above grave
add_area("S4_MoonShaft", (-1.8, -1.6, 2.2), (62, 0, -28), (0.42, 0.68, 1.0), 420.0, 1.4, parent=s4)
add_point("S4_TopWarm", (0.0, 2.3, 2.35), (1.0, 0.52, 0.16), 240.0, 0.35, parent=s4, breathe=18.0)

# ---------------------------------------------------------
# Camera + Render all 4 stages (4 x 36 = 144 frames total)
# ---------------------------------------------------------
cam_d = bpy.data.cameras.new("BlitarCam")
cam_d.lens = 35.0
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 2.8
cam_o = bpy.data.objects.new("BlitarCam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

target = bpy.data.objects.new("BlitarTarget", None)
scene.collection.objects.link(target)
tr = cam_o.constraints.new(type="TRACK_TO")
tr.target = target
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"

STAGE_CAMERAS = [
    ("gerbang_cungkup_kabut", (0.0 - 0.3, -10.8, 2.8),  (0.0 + 0.4, 3.6, 3.2),  35.0, 12.5, (0.016, 0.012, 0.009)),
    ("jalan_melati_malam",    (60.0 - 0.2, -3.5, 2.0),  (60.0 + 0.2, 12.0, 2.2), 34.0, 11.0, (0.007, 0.011, 0.019)),
    ("dalam_cungkup_gantung", (120.0,      -3.4, 1.85), (120.0,      2.3, 2.05), 32.0, 5.7,  (0.014, 0.010, 0.008)),
    ("bayangan_tanah_retak",  (180.0 - 0.2,-3.0, 0.55), (180.0,      1.9, 0.72), 36.0, 4.4,  (0.006, 0.010, 0.018)),
]

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
t_build = time.perf_counter() - t0
print(f"BLITAR_BLEND_SAVED: {BLEND_PATH} ({t_build:.2f}s)", flush=True)

t_ren_total = 0.0
for name, cloc, tloc, lens, fdist, bg_col in STAGE_CAMERAS:
    cam_o.location = cloc
    target.location = tloc
    cam_d.lens = lens
    cam_d.dof.focus_distance = fdist
    w_bg.inputs["Color"].default_value = (*bg_col, 1.0)
    scene.render.filepath = os.path.join(PLATES, name, "frame_")
    ts = time.perf_counter()
    bpy.ops.render.render(animation=True)
    dt = time.perf_counter() - ts
    t_ren_total += dt
    print(f"PLATE_DONE: {name} | 36f in {dt:.2f}s ({dt/LOOP_FRAMES:.3f}s/f)", flush=True)

print(f"BLITAR_ALL_4_PLATES_DONE: {t_ren_total:.2f}s (144 frames)", flush=True)
