"""
East Java 25-Episode Series (Hybrid C) - Blender 5.3 EEVEE 10-Stage 3D Library Renderer
Renders 10 reusable 36-frame (1.5s ping-pong = 3s seamless loop) native 1080x1920 3D plates:
  1. cungkup_makam_kabut     - Javanese joglo cungkup + gapura gate + moon + warm pelita in fog
  2. dalam_cungkup_pusara    - Dim sacred interior + elevated pusara + hanging cloth + floor pelita
  3. jalan_desa_lampu_redup  - Wet East Java village lane + brick wall + lonely warm streetlamp
  4. hutan_jati_berkabut     - Tall teak forest corridor splitting lonely mist-shrouded road
  5. jembatan_sungai_brantas - Dark reflective East Java river/dam/lake + bridge railings in cold mist
  6. pabrik_gula_lorong_tua  - Colonial Dutch arched brick corridor + lori rails + tall barred windows
  7. pantai_selatan_karang   - Southern Java ocean waves + towering karst sea stacks + glowing full moon
  8. pendakian_kabut_gunung  - Volcanic mountain ridge + ancient stone arca shrine + swirling cold fog
  9. teras_rumah_limasan     - Rural Javanese wooden porch/pos kamling + glowing hanging teplok lamp
 10. tanah_ambang_closeup    - Low-angle dramatic wet earth & wooden doorway threshold + cold light shaft
Skips any stage that already has 36 frames (resumable!).
"""
import argparse
import math
import os
import sys
import time
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
parser = argparse.ArgumentParser()
parser.add_argument("--out-dir", required=True)
args = parser.parse_args(argv)

t0 = time.perf_counter()
OUT_ROOT = os.path.abspath(args.out_dir)
PLATES = os.path.join(OUT_ROOT, "stage_plates")
BLEND_PATH = os.path.join(OUT_ROOT, "jatim_10_stages.blend")
LOOP_FRAMES = 36

# ---------------------------------------------------------
# 1. Clean scene & Fast EEVEE 5.3 Setup (Calm Anti-Jitter)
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
scene.render.image_settings.quality = 94

eevee = scene.eevee
eevee.taa_render_samples = 8
eevee.use_raytracing = False
eevee.use_shadows = True
eevee.shadow_resolution_scale = 0.5
eevee.volumetric_start = 1.0
eevee.volumetric_end = 55.0
eevee.volumetric_tile_size = "8"
eevee.volumetric_samples = 16
eevee.use_volumetric_shadows = False

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
except Exception:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.exposure = 0.35

world = bpy.data.worlds.new("JatimNightWorld")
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

# Shared Materials
def make_bsdf(name, color, rough=0.85, bump_scale=0.0, bump_str=0.22, spec=0.5, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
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

def make_emissive(name, color, strength=14.0):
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

def make_calm_fog(name, tint=(0.68, 0.62, 0.56), dens_lo=0.015, dens_hi=0.044):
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
    mp.inputs["Location"].default_value = (0.40, 0.14, 0.0)
    mp.inputs["Location"].keyframe_insert(data_path="default_value", frame=LOOP_FRAMES)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.15
    n.inputs["Detail"].default_value = 2.0
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.36
    r.color_ramp.elements[0].color = (dens_lo, dens_lo, dens_lo, 1.0)
    r.color_ramp.elements[1].position = 0.72
    r.color_ramp.elements[1].color = (dens_hi, dens_hi, dens_hi, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m

def make_calm_water(name, tint=(0.008, 0.012, 0.018)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.12
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 5.2, 1.0)
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mp.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mp.inputs["Location"].default_value = (0.12, 0.38, 0.0)
    mp.inputs["Location"].keyframe_insert(data_path="default_value", frame=LOOP_FRAMES)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.8
    n.inputs["Detail"].default_value = 4.0
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m

mat_stone     = make_bsdf("OldStone", (0.032, 0.028, 0.024), rough=0.86, bump_scale=14.0, bump_str=0.35)
mat_brick     = make_bsdf("OldBrick", (0.042, 0.024, 0.018), rough=0.88, bump_scale=22.0, bump_str=0.35)
mat_wood      = make_bsdf("TeakWood", (0.026, 0.017, 0.012), rough=0.80, bump_scale=20.0, bump_str=0.25)
mat_roof      = make_bsdf("ClayTile", (0.020, 0.014, 0.011), rough=0.75, bump_scale=28.0, bump_str=0.28)
mat_wet_road  = make_bsdf("WetRoad", (0.012, 0.014, 0.017), rough=0.18, bump_scale=12.0, bump_str=0.16, spec=0.9)
mat_soil      = make_bsdf("WetSoil", (0.018, 0.014, 0.011), rough=0.62, bump_scale=26.0, bump_str=0.40, spec=0.45)
mat_bark      = make_bsdf("TeakBark", (0.015, 0.013, 0.010), rough=0.92, bump_scale=16.0, bump_str=0.38)
mat_rock      = make_bsdf("KarstRock", (0.014, 0.016, 0.020), rough=0.88, bump_scale=10.0, bump_str=0.45)
mat_iron      = make_bsdf("DarkIron", (0.020, 0.022, 0.024), rough=0.48, metallic=0.85)
mat_cloth     = make_bsdf("HangingCloth", (0.14, 0.12, 0.095), rough=0.92, bump_scale=8.0, bump_str=0.18)
mat_warm_wall = make_bsdf("WarmInterior", (0.13, 0.075, 0.036), rough=0.90, bump_scale=10.0, bump_str=0.18)
mat_water     = make_calm_water("CalmWater")
mat_moon      = make_emissive("MoonDisc", (0.95, 0.96, 1.0), 12.0)
mat_flame     = make_emissive("PelitaCore", (1.0, 0.65, 0.18), 26.0)
mat_lamp      = make_emissive("WarmLamp", (1.0, 0.72, 0.30), 22.0)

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

def add_cyl(name, loc, radius, depth, mat, rot=(0, 0, 0), verts=12, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o

def add_sphere(name, loc, radius, mat, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=loc)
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
            ld.energy = energy + breathe * math.sin(ang) + (breathe * 0.35) * math.sin(ang * 2.0)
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
# 1. cungkup_makam_kabut (X = 0)
# =========================================================
s1 = new_stage("Stage01_CungkupMakam", 0.0)
add_box("S1_Ground", (0, 2, -0.5), (26, 28, 1.0), mat_soil, parent=s1)
add_box("S1_Fog", (0, 4, 4.5), (24, 24, 11.0), make_calm_fog("Fog01", (0.72, 0.64, 0.54)), parent=s1)
add_sphere("S1_Moon", (-4.4, 28.0, 9.8), 1.55, mat_moon, parent=s1)
cx, cy = 0.8, 3.8
add_box("S1_Base1", (cx, cy, 0.35), (6.4, 5.2, 0.7), mat_stone, parent=s1)
add_box("S1_Base2", (cx, cy, 0.85), (5.6, 4.4, 0.35), mat_stone, parent=s1)
add_box("S1_Back",  (cx, cy + 1.9, 2.5), (5.2, 0.2, 3.0), mat_warm_wall, parent=s1)
add_box("S1_Left",  (cx - 2.5, cy, 2.5), (0.2, 4.0, 3.0), mat_wood, parent=s1)
add_box("S1_Right", (cx + 2.5, cy, 2.5), (0.2, 4.0, 3.0), mat_wood, parent=s1)
add_box("S1_FWL",   (cx - 1.6, cy - 1.9, 2.5), (1.8, 0.2, 3.0), mat_wood, parent=s1)
add_box("S1_FWR",   (cx + 1.6, cy - 1.9, 2.5), (1.8, 0.2, 3.0), mat_wood, parent=s1)
add_box("S1_FWT",   (cx, cy - 1.9, 3.65), (1.6, 0.2, 0.7), mat_wood, parent=s1)
add_box("S1_Door",  (cx + 0.72, cy - 2.25, 2.15), (0.75, 0.08, 2.25), mat_wood, rot=(0, 0, -0.55), parent=s1)
add_box("S1_RoofLF",(cx, cy - 1.3, 4.25), (7.2, 3.4, 0.18), mat_roof, rot=(0.35, 0, 0), parent=s1)
add_box("S1_RoofLB",(cx, cy + 1.3, 4.25), (7.2, 3.4, 0.18), mat_roof, rot=(-0.35, 0, 0), parent=s1)
add_box("S1_RoofTF",(cx, cy - 0.65, 5.45), (3.6, 2.0, 0.18), mat_roof, rot=(0.68, 0, 0), parent=s1)
add_box("S1_RoofTB",(cx, cy + 0.65, 5.45), (3.6, 2.0, 0.18), mat_roof, rot=(-0.68, 0, 0), parent=s1)
add_box("S1_Crown", (cx, cy, 6.25), (3.8, 0.28, 0.28), mat_roof, parent=s1)
add_box("S1_Pusara",(cx, cy + 0.35, 2.10), (1.8, 0.85, 0.45), mat_stone, parent=s1)
add_box("S1_GateL", (-2.1, -1.8, 1.85), (0.65, 0.65, 3.7), mat_brick, parent=s1)
add_box("S1_GateR", (2.6, -1.8, 1.85), (0.65, 0.65, 3.7), mat_brick, parent=s1)
add_box("S1_WallL", (-3.8, -1.8, 1.35), (3.2, 0.45, 2.7), mat_brick, parent=s1)
add_box("S1_WallR", (4.4, -1.8, 1.35), (3.2, 0.45, 2.7), mat_brick, parent=s1)
add_sphere("S1_Flame", (cx, cy - 1.2, 1.55), 0.055, mat_flame, parent=s1)
add_point("S1_Pelita", (cx, cy - 0.4, 2.35), (1.0, 0.55, 0.18), 320.0, 0.25, parent=s1, breathe=18.0)
add_area("S1_Kelir", (0.2, 12.5, 4.5), (-85, 0, 0), (1.0, 0.68, 0.36), 2400.0, 11.0, parent=s1)

# =========================================================
# 2. dalam_cungkup_pusara (X = 60)
# =========================================================
s2 = new_stage("Stage02_DalamCungkup", 60.0)
add_box("S2_Floor", (0, 2, -0.5), (12, 14, 1.0), mat_soil, parent=s2)
add_box("S2_Back",  (0, 5.2, 2.8), (10, 0.3, 6.0), mat_warm_wall, parent=s2)
add_box("S2_Left",  (-4.2, 1.5, 2.8), (0.3, 10, 6.0), mat_wood, parent=s2)
add_box("S2_Right", (4.2, 1.5, 2.8), (0.3, 10, 6.0), mat_wood, parent=s2)
add_box("S2_Ceil",  (0, 1.5, 5.4), (10, 10, 0.3), mat_wood, parent=s2)
add_box("S2_Fog",   (0, 2.0, 2.5), (10, 10, 6.0), make_calm_fog("Fog02", (0.72, 0.60, 0.48), 0.020, 0.052), parent=s2)
for gx in (-1.35, 1.35):
    for gy in (1.75, 2.85):
        add_box(f"S2_Leg_{gx}_{gy}", (gx, gy, 0.62), (0.18, 0.18, 1.24), mat_wood, parent=s2)
add_box("S2_Plat",   (0.0, 2.30, 1.32), (3.2, 1.45, 0.22), mat_stone, parent=s2)
add_box("S2_Pusara", (0.0, 2.30, 1.68), (2.6, 1.05, 0.52), mat_stone, parent=s2)
add_box("S2_NisanL", (-0.95, 2.30, 2.18), (0.20, 0.38, 0.65), mat_stone, parent=s2)
add_box("S2_NisanR", (0.95, 2.30, 2.18), (0.18, 0.32, 0.55), mat_stone, parent=s2)
add_box("S2_Beam",   (0.0, 2.30, 4.35), (6.5, 0.20, 0.22), mat_wood, parent=s2)
cloth = bpy.data.objects.new("S2_ClothRoot", None)
scene.collection.objects.link(cloth); cloth.parent = s2; cloth.location = (0.0, 2.28, 4.25)
add_box("S2_Hanger", (0.0, 0.0, -0.35), (0.95, 0.08, 0.08), mat_wood, parent=cloth)
add_box("S2_Robe",   (0.0, 0.0, -0.95), (0.72, 0.10, 1.15), mat_cloth, parent=cloth)
add_box("S2_SlvL",   (-0.44, 0.0, -0.78), (0.26, 0.10, 0.72), mat_cloth, rot=(0, 0.18, 0), parent=cloth)
add_box("S2_SlvR",   (0.44, 0.0, -0.78), (0.26, 0.10, 0.72), mat_cloth, rot=(0, -0.18, 0), parent=cloth)
for fr in range(1, LOOP_FRAMES + 1, 4):
    cloth.rotation_euler = (0.0, 0.022 * math.sin((fr - 1) / float(LOOP_FRAMES) * 2 * math.pi), 0.0)
    cloth.keyframe_insert(data_path="rotation_euler", frame=fr)
add_box("S2_Stand", (-0.15, 1.45, 0.10), (0.22, 0.22, 0.20), mat_wood, parent=s2)
add_sphere("S2_Flame", (-0.15, 1.45, 0.26), 0.055, mat_flame, parent=s2)
add_point("S2_Pelita", (-0.15, 1.50, 0.55), (1.0, 0.52, 0.16), 200.0, 0.22, parent=s2, breathe=16.0)
add_area("S2_BackRim", (0.0, 4.4, 0.85), (-90, 0, 0), (0.95, 0.58, 0.25), 260.0, 3.2, parent=s2)

# =========================================================
# 3. jalan_desa_lampu_redup (X = 120)
# =========================================================
s3 = new_stage("Stage03_JalanDesa", 120.0)
add_box("S3_Road", (0, 12, -0.5), (10, 42, 1.0), mat_wet_road, parent=s3)
add_box("S3_Fog",  (0, 10, 4.0), (18, 34, 10.0), make_calm_fog("Fog03", (0.48, 0.56, 0.68), 0.018, 0.048), parent=s3)
add_box("S3_WallL", (-3.4, 12, 1.65), (0.5, 36, 3.3), mat_brick, parent=s3)
add_box("S3_CapL",  (-3.4, 12, 3.45), (0.95, 36, 0.25), mat_roof, parent=s3)
add_box("S3_WallR", (3.6, 12, 1.5), (0.6, 36, 3.0), mat_stone, parent=s3)
add_box("S3_HouseR",(5.2, 14, 3.6), (3.4, 12, 3.2), mat_wood, parent=s3)
add_box("S3_Post",  (2.6, 7.5, 2.6), (0.12, 0.12, 5.2), mat_iron, parent=s3)
add_box("S3_Arm",   (1.9, 7.5, 5.05), (1.4, 0.10, 0.10), mat_iron, parent=s3)
add_box("S3_Shade", (1.25, 7.5, 4.92), (0.55, 0.55, 0.12), mat_roof, parent=s3)
add_sphere("S3_Bulb", (1.25, 7.5, 4.78), 0.14, mat_lamp, parent=s3)
add_point("S3_LampL", (1.25, 7.5, 4.55), (1.0, 0.68, 0.28), 380.0, 0.35, parent=s3, breathe=14.0)
add_area("S3_MoonFog", (-0.5, 24.0, 5.5), (-85, 0, 0), (0.32, 0.52, 0.90), 2200.0, 10.0, parent=s3)

# =========================================================
# 4. hutan_jati_berkabut (X = 180)
# =========================================================
s4 = new_stage("Stage04_HutanJati", 180.0)
add_box("S4_Road", (0, 16, -0.5), (7.5, 48, 1.0), mat_wet_road, parent=s4)
add_box("S4_DirtL", (-9.0, 16, -0.45), (12, 48, 1.1), mat_soil, parent=s4)
add_box("S4_DirtR", (9.0, 16, -0.45), (12, 48, 1.1), mat_soil, parent=s4)
add_box("S4_Fog", (0, 14, 4.5), (24, 38, 11.0), make_calm_fog("Fog04", (0.45, 0.54, 0.66), 0.022, 0.056), parent=s4)
add_sphere("S4_Moon", (0.8, 36.0, 10.5), 1.65, mat_moon, parent=s4)
# Rows of towering Javanese teak trunks flanking both sides of the lonely road
tree_coords = [
    (-3.2, 3.0, 0.34, 0.05), (3.4, 4.2, 0.32, -0.04),
    (-4.5, 7.0, 0.38, -0.03), (4.2, 8.5, 0.35, 0.06),
    (-3.0, 11.5, 0.30, 0.04), (3.1, 13.0, 0.36, -0.05),
    (-5.2, 16.0, 0.42, 0.02), (4.8, 17.5, 0.38, 0.03),
    (-3.4, 21.0, 0.33, -0.04), (3.5, 22.5, 0.34, 0.05),
    (-6.0, 6.0, 0.45, 0.01), (6.2, 10.0, 0.44, -0.02),
    (-5.8, 19.0, 0.42, 0.03), (5.9, 25.0, 0.40, -0.03),
]
for idx, (tx, ty, tr, lean) in enumerate(tree_coords):
    add_cyl(f"S4_Tree_{idx}", (tx, ty, 5.2), tr, 11.5, mat_bark, rot=(0, lean, 0), verts=10, parent=s4)
    # High gnarled boughs arching over road
    b_dir = 1.0 if tx < 0 else -1.0
    add_cyl(f"S4_Bough_{idx}", (tx + b_dir * 1.6, ty, 7.4), tr * 0.35, 3.8, mat_bark, rot=(0, b_dir * 1.1, 0), verts=8, parent=s4)
add_area("S4_EndGlow", (0.0, 30.0, 5.0), (-85, 0, 0), (0.36, 0.56, 0.92), 2600.0, 12.0, parent=s4)
add_point("S4_WarmHint", (-2.2, 6.5, 2.2), (0.95, 0.62, 0.28), 90.0, 0.8, parent=s4, breathe=10.0)

# =========================================================
# 5. jembatan_sungai_brantas (X = 240)
# =========================================================
s5 = new_stage("Stage05_SungaiBrantas", 240.0)
bpy.ops.mesh.primitive_plane_add(size=80.0, location=(240.0, 18.0, 0.0))
w5 = bpy.context.active_object; w5.data.materials.append(mat_water)
add_box("S5_Fog", (0, 12, 3.5), (26, 30, 9.0), make_calm_fog("Fog05", (0.42, 0.54, 0.68), 0.018, 0.048), parent=s5)
add_sphere("S5_Moon", (-3.8, 34.0, 9.5), 1.85, mat_moon, parent=s5)
# Foreground stone embankment / old concrete bridge railing on right & bottom
add_box("S5_Deck", (0, -2.2, 0.85), (12, 3.5, 0.35), mat_stone, parent=s5)
add_box("S5_RailTop", (0, -0.6, 1.95), (12, 0.18, 0.14), mat_stone, parent=s5)
for rx in (-4.0, -2.0, 0.0, 2.0, 4.0):
    add_box(f"S5_Post_{rx}", (rx, -0.6, 1.42), (0.22, 0.22, 1.05), mat_stone, parent=s5)
# Distant dark riverbank silhouette across water
add_box("S5_FarBank", (0, 28.0, 1.2), (48, 8.0, 2.8), mat_rock, parent=s5)
# Old bridge pier rising from dark water on right
add_box("S5_Pier", (4.2, 10.0, 1.4), (1.4, 2.2, 3.2), mat_stone, parent=s5)
add_sphere("S5_Lamp", (3.6, 10.0, 3.6), 0.12, mat_lamp, parent=s5)
add_point("S5_LampL", (3.6, 10.0, 3.4), (1.0, 0.65, 0.25), 240.0, 0.4, parent=s5, breathe=14.0)
add_area("S5_MoonWater", (-3.5, 22.0, 6.0), (-78, 0, -12), (0.45, 0.68, 1.0), 2200.0, 10.0, parent=s5)

# =========================================================
# 6. pabrik_gula_lorong_tua (X = 300)
# =========================================================
s6 = new_stage("Stage06_PabrikGula", 300.0)
add_box("S6_Floor", (0, 10, -0.5), (10, 32, 1.0), mat_wet_road, parent=s6)
add_box("S6_WallL", (-3.6, 10, 3.5), (0.5, 30, 7.5), mat_brick, parent=s6)
add_box("S6_WallR", (3.6, 10, 3.5), (0.5, 30, 7.5), mat_brick, parent=s6)
add_box("S6_Roof",  (0, 10, 7.2), (8.5, 30, 0.4), mat_roof, parent=s6)
add_box("S6_Back",  (0, 24, 3.5), (8.0, 0.5, 7.5), mat_brick, parent=s6)
add_box("S6_Fog",   (0, 10, 3.2), (8.5, 26, 7.0), make_calm_fog("Fog06", (0.68, 0.58, 0.48), 0.020, 0.050), parent=s6)
# Repeating colonial pilasters & overhead iron trusses + lori railway tracks on floor
for iy in (2.0, 6.5, 11.0, 15.5, 20.0):
    add_box(f"S6_PilL_{iy}", (-3.25, iy, 3.5), (0.45, 0.45, 7.2), mat_brick, parent=s6)
    add_box(f"S6_PilR_{iy}", (3.25, iy, 3.5), (0.45, 0.45, 7.2), mat_brick, parent=s6)
    add_box(f"S6_Truss_{iy}", (0.0, iy, 6.2), (7.0, 0.22, 0.25), mat_iron, parent=s6)
add_box("S6_RailL", (-0.65, 10, 0.03), (0.08, 28, 0.06), mat_iron, parent=s6)
add_box("S6_RailR", (0.65, 10, 0.03), (0.08, 28, 0.06), mat_iron, parent=s6)
# Large dark industrial boiler/gear silhouette in back
add_cyl("S6_Boiler", (0.0, 19.5, 2.4), 1.65, 3.2, mat_iron, rot=(0, math.radians(90), 0), verts=18, parent=s6)
# Hanging dim vintage factory lamp
add_box("S6_Cord", (0, 8.5, 5.6), (0.04, 0.04, 1.4), mat_iron, parent=s6)
add_sphere("S6_Bulb", (0, 8.5, 4.85), 0.14, mat_lamp, parent=s6)
add_point("S6_FactLight", (0, 8.5, 4.65), (1.0, 0.64, 0.24), 340.0, 0.30, parent=s6, breathe=18.0)
add_area("S6_BackCold", (0, 22.0, 4.8), (-90, 0, 0), (0.38, 0.56, 0.88), 850.0, 4.5, parent=s6)

# =========================================================
# 7. pantai_selatan_karang (X = 360)
# =========================================================
s7 = new_stage("Stage07_PantaiSelatan", 360.0)
bpy.ops.mesh.primitive_plane_add(size=100.0, location=(360.0, 24.0, 0.0))
w7 = bpy.context.active_object; w7.data.materials.append(mat_water)
add_box("S7_Shore", (0, -2.5, -0.35), (26, 10, 1.2), mat_soil, rot=(0.04, 0, 0), parent=s7)
add_box("S7_Fog", (0, 12, 4.0), (28, 30, 10.0), make_calm_fog("Fog07", (0.44, 0.56, 0.72), 0.016, 0.044), parent=s7)
add_sphere("S7_Moon", (-3.2, 36.0, 10.2), 1.95, mat_moon, parent=s7)
# Dramatic dark karst sea stacks & cliff framing right & left
add_box("S7_CliffR1", (4.4, 9.5, 3.2), (4.2, 5.5, 7.2), mat_rock, rot=(0.08, -0.14, 0.15), parent=s7)
add_box("S7_CliffR2", (6.2, 16.0, 4.4), (5.0, 6.0, 9.5), mat_rock, rot=(-0.05, -0.10, -0.2), parent=s7)
add_box("S7_StackL",  (-4.8, 17.5, 2.2), (2.4, 2.6, 5.2), mat_rock, rot=(0.05, 0.12, 0.25), parent=s7)
add_box("S7_LowRock", (1.6, 2.5, 0.35), (2.4, 1.8, 0.9), mat_rock, rot=(0.1, -0.08, 0.3), parent=s7)
add_area("S7_MoonSea", (-3.2, 26.0, 7.5), (-76, 0, -10), (0.44, 0.68, 1.0), 2600.0, 11.0, parent=s7)

# =========================================================
# 8. pendakian_kabut_gunung (X = 420)
# =========================================================
s8 = new_stage("Stage08_PendakianGunung", 420.0)
add_box("S8_Ridge", (0, 6, -0.6), (14, 30, 1.6), mat_soil, rot=(-0.08, 0, 0), parent=s8)
add_box("S8_Fog",   (0, 8, 4.2), (22, 28, 10.0), make_calm_fog("Fog08", (0.50, 0.60, 0.74), 0.022, 0.058), parent=s8)
add_sphere("S8_Moon", (3.2, 34.0, 11.0), 1.65, mat_moon, parent=s8)
# Volcanic boulders & ancient twin stone Arcapada markers flanking misty trail
add_box("S8_RockL", (-3.6, 5.5, 1.2), (3.4, 4.2, 3.2), mat_rock, rot=(0.12, 0.18, 0.3), parent=s8)
add_box("S8_RockR", (3.8, 7.5, 1.5), (3.8, 4.5, 3.8), mat_rock, rot=(-0.10, -0.15, -0.25), parent=s8)
add_box("S8_ArcaL", (-1.55, 6.2, 1.15), (0.65, 0.55, 1.75), mat_stone, rot=(0, 0.06, 0.15), parent=s8)
add_sphere("S8_ArcaHeadL", (-1.52, 6.2, 2.15), 0.28, mat_stone, parent=s8)
add_box("S8_ArcaR", (1.65, 8.0, 1.10), (0.65, 0.55, 1.65), mat_stone, rot=(0, -0.05, -0.18), parent=s8)
add_sphere("S8_ArcaHeadR", (1.62, 8.0, 2.05), 0.27, mat_stone, parent=s8)
# Gnarled mountain pine silhouettes on ridge
add_cyl("S8_PineL", (-4.2, 12.0, 4.5), 0.24, 9.0, mat_bark, rot=(0, 0.14, 0), verts=8, parent=s8)
add_cyl("S8_PineR", (4.5, 14.0, 4.8), 0.26, 9.5, mat_bark, rot=(0, -0.12, 0), verts=8, parent=s8)
add_area("S8_ColdSky", (1.5, 22.0, 7.5), (-78, 0, 12), (0.42, 0.64, 1.0), 2300.0, 11.0, parent=s8)

# =========================================================
# 9. teras_rumah_limasan (X = 480)
# =========================================================
s9 = new_stage("Stage09_TerasLimasan", 480.0)
add_box("S9_Yard",  (0, 4, -0.5), (22, 22, 1.0), mat_soil, parent=s9)
add_box("S9_Porch", (0, 2.2, 0.12), (7.2, 3.8, 0.30), mat_stone, parent=s9)
add_box("S9_BackW", (0, 4.0, 2.2), (7.0, 0.22, 4.2), mat_warm_wall, parent=s9)
# Traditional wooden doorway + window shutter on porch wall
add_box("S9_DoorF", (-1.1, 3.85, 1.45), (1.25, 0.12, 2.45), mat_wood, parent=s9)
add_box("S9_WinF",  (1.45, 3.85, 1.95), (1.35, 0.14, 1.25), mat_wood, parent=s9)
# 4 carved porch wooden pillars + overhanging limasan eaves + bamboo bench (lincak)
for px in (-2.9, -1.0, 1.0, 2.9):
    add_box(f"S9_Pil_{px}", (px, 0.45, 1.85), (0.18, 0.18, 3.3), mat_wood, parent=s9)
add_box("S9_Roof",  (0, 1.6, 3.85), (8.4, 5.2, 0.18), mat_roof, rot=(0.30, 0, 0), parent=s9)
add_box("S9_Bench", (1.55, 1.85, 0.52), (1.9, 0.72, 0.10), mat_wood, parent=s9)
add_box("S9_Fog",   (0, 1.5, 2.8), (18, 18, 7.5), make_calm_fog("Fog09", (0.72, 0.60, 0.46), 0.015, 0.042), parent=s9)
# Warm hanging teplok / 5-watt bulb casting cozy amber pool on porch
add_box("S9_Cord",  (0.0, 1.4, 3.15), (0.03, 0.03, 0.75), mat_iron, parent=s9)
add_sphere("S9_Bulb", (0.0, 1.4, 2.74), 0.09, mat_flame, parent=s9)
add_point("S9_Teplok", (0.0, 1.4, 2.55), (1.0, 0.58, 0.20), 220.0, 0.22, parent=s9, breathe=14.0)
add_area("S9_NightFill", (-3.5, -5.5, 4.5), (65, 0, -25), (0.30, 0.46, 0.80), 240.0, 5.0, parent=s9)

# =========================================================
# 10. tanah_ambang_closeup (X = 540)
# =========================================================
s10 = new_stage("Stage10_TanahAmbang", 540.0)
add_box("S10_Soil", (0, 2, -0.5), (12, 14, 1.0), mat_soil, parent=s10)
add_box("S10_Fog",  (0, 2.0, 1.5), (10, 10, 4.5), make_calm_fog("Fog10", (0.44, 0.58, 0.78), 0.024, 0.060), parent=s10)
add_box("S10_Thresh", (0.0, -0.8, 0.08), (4.5, 0.35, 0.18), mat_wood, parent=s10)
add_box("S10_PilL", (-1.15, 2.0, 0.62), (0.24, 0.24, 1.25), mat_wood, parent=s10)
add_box("S10_PilR", (1.15, 2.0, 0.62), (0.24, 0.24, 1.25), mat_wood, parent=s10)
add_box("S10_Belly", (0.0, 2.2, 1.38), (3.4, 1.6, 0.45), mat_stone, parent=s10)
add_sphere("S10_Mound", (0.05, 1.45, 0.02), 0.45, mat_soil, scale=(1.3, 0.9, 0.28), parent=s10)
add_area("S10_Shaft", (-1.8, -1.6, 2.2), (62, 0, -28), (0.42, 0.68, 1.0), 420.0, 1.4, parent=s10)
add_point("S10_WarmTop", (0.0, 2.3, 2.35), (1.0, 0.52, 0.16), 240.0, 0.35, parent=s10, breathe=16.0)

# ---------------------------------------------------------
# Camera & Render Loop across all 10 Stages
# ---------------------------------------------------------
cam_d = bpy.data.cameras.new("JatimCam")
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 2.8
cam_o = bpy.data.objects.new("JatimCam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

target = bpy.data.objects.new("JatimTarget", None)
scene.collection.objects.link(target)
tr = cam_o.constraints.new(type="TRACK_TO")
tr.target = target
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"

STAGE_CONFIGS = [
    ("cungkup_makam_kabut",     (0.0 - 0.3,   -10.8, 2.8),  (0.0 + 0.4,    3.6, 3.2), 35.0, 12.5, (0.016, 0.012, 0.009)),
    ("dalam_cungkup_pusara",    (60.0,         -3.4, 1.85), (60.0,         2.3, 2.05),32.0,  5.7, (0.014, 0.010, 0.008)),
    ("jalan_desa_lampu_redup",  (120.0 - 0.2,  -3.5, 2.0),  (120.0 + 0.2, 12.0, 2.2), 34.0, 11.0, (0.007, 0.011, 0.019)),
    ("hutan_jati_berkabut",     (180.0,        -3.2, 2.3),  (180.0,       16.0, 3.0), 34.0, 14.0, (0.007, 0.011, 0.018)),
    ("jembatan_sungai_brantas", (240.0,        -5.8, 2.6),  (240.0,       14.0, 2.4), 35.0, 14.0, (0.007, 0.012, 0.020)),
    ("pabrik_gula_lorong_tua",  (300.0,        -2.8, 2.35), (300.0,       15.0, 2.55),32.0, 12.0, (0.010, 0.009, 0.012)),
    ("pantai_selatan_karang",   (360.0 - 0.4,  -8.2, 2.9),  (360.0 + 0.4, 16.0, 3.4), 35.0, 16.0, (0.007, 0.012, 0.022)),
    ("pendakian_kabut_gunung",  (420.0,        -4.0, 2.4),  (420.0,       10.0, 2.8), 34.0, 11.5, (0.008, 0.012, 0.020)),
    ("teras_rumah_limasan",     (480.0 - 0.4,  -6.8, 2.0),  (480.0 + 0.2,  2.4, 1.9), 36.0,  8.5, (0.012, 0.010, 0.009)),
    ("tanah_ambang_closeup",    (540.0 - 0.2,  -3.0, 0.55), (540.0,        1.9, 0.72),36.0,  4.4, (0.006, 0.010, 0.018)),
]

os.makedirs(PLATES, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"SAVED_10_STAGES_BLEND: {BLEND_PATH} ({time.perf_counter() - t0:.2f}s)", flush=True)

t_ren_all = 0.0
for name, cloc, tloc, lens, fdist, bg_col in STAGE_CONFIGS:
    out_dir = os.path.join(PLATES, name)
    os.makedirs(out_dir, exist_ok=True)
    existing = [f for f in os.listdir(out_dir) if f.endswith(".jpg")]
    if len(existing) >= LOOP_FRAMES:
        print(f"STAGE_CACHED: {name}", flush=True)
        continue
    cam_o.location = cloc
    target.location = tloc
    cam_d.lens = lens
    cam_d.dof.focus_distance = fdist
    w_bg.inputs["Color"].default_value = (*bg_col, 1.0)
    scene.render.filepath = os.path.join(out_dir, "frame_")
    ts = time.perf_counter()
    bpy.ops.render.render(animation=True)
    dt = time.perf_counter() - ts
    t_ren_all += dt
    print(f"STAGE_DONE: {name} | 36f in {dt:.2f}s ({dt/LOOP_FRAMES:.3f}s/f)", flush=True)

print(f"ALL_10_STAGES_COMPLETE: {t_ren_all:.2f}s", flush=True)
