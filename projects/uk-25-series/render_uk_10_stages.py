"""
THE LANTERN SHADE (25 UK Folklore Series) — Blender 5.3 EEVEE 10 UK Gothic 3D Stages
Renders 10 reusable 36-frame (1.5s ping-pong = 3s seamless loop) native 1080x1920 plates:
  1. uk_churchyard_gate      - English stone lychgate, crooked gravestones, warm vestry glow & moon
  2. uk_moorland_crossroads  - Desolate Dartmoor/Yorkshire crossroads + ancient stone cross in fog
  3. uk_victorian_alley      - Wet cobblestone Victorian lane + brick terraces + warm cast-iron gaslamp
  4. uk_coastal_cliff        - Cornish/Whitby sea cliff + dark Atlantic surf + distant lighthouse & moon
  5. uk_old_abbey_nave       - Ruined Gothic stone abbey nave + pointed arches + lone altar candle
  6. uk_woodland_hollow      - Ancient English oak & yew woodland lane receding into cold night fog
  7. uk_stone_bridge_river   - Old arched English stone bridge over dark moonlit river
  8. uk_cottage_window       - Rural English stone cottage exterior + warm glowing mullioned window
  9. uk_underground_crypt    - Dim stone burial vault / Roman cellar + stone steps & oil lamp
 10. uk_threshold_closeup    - Low-angle wet cobblestone & heavy oak door threshold + moonlight crack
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
BLEND_PATH = os.path.join(OUT_ROOT, "uk_10_stages.blend")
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

world = bpy.data.worlds.new("UKGothicWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links; wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.010, 0.012, 0.018, 1.0)
w_bg.inputs["Strength"].default_value = 0.55
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

def make_bsdf(name, color, rough=0.85, bump_scale=0.0, bump_str=0.22, spec=0.5, metallic=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = spec
    if bump_scale > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale; n.inputs["Detail"].default_value = 4.0
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump_str
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def make_emissive(name, color, strength=14.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0); em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m

def make_calm_fog(name, tint=(0.56, 0.62, 0.70), dens_lo=0.015, dens_hi=0.044):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*tint, 1.0); vol.inputs["Anisotropy"].default_value = 0.58
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (0.40, 0.14, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=LOOP_FRAMES)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.15; n.inputs["Detail"].default_value = 2.0
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.36; r.color_ramp.elements[0].color = (dens_lo, dens_lo, dens_lo, 1.0)
    r.color_ramp.elements[1].position = 0.72; r.color_ramp.elements[1].color = (dens_hi, dens_hi, dens_hi, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m

def make_water(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.006, 0.010, 0.016, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.12
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 5.2, 1.0)
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (0.12, 0.38, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=LOOP_FRAMES)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.8; n.inputs["Detail"].default_value = 4.0
    b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], b.inputs["Height"]); nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m

mat_limestone = make_bsdf("UKLimestone", (0.036, 0.035, 0.033), rough=0.88, bump_scale=16.0, bump_str=0.38)
mat_brick     = make_bsdf("VictorianBrick", (0.038, 0.022, 0.018), rough=0.86, bump_scale=24.0, bump_str=0.35)
mat_oak       = make_bsdf("AgedOak", (0.024, 0.017, 0.012), rough=0.82, bump_scale=20.0, bump_str=0.28)
mat_slate     = make_bsdf("SlateRoof", (0.016, 0.018, 0.022), rough=0.68, bump_scale=28.0, bump_str=0.25)
mat_cobble    = make_bsdf("WetCobble", (0.013, 0.014, 0.018), rough=0.18, bump_scale=18.0, bump_str=0.24, spec=0.9)
mat_peat      = make_bsdf("MoorPeat", (0.015, 0.014, 0.012), rough=0.90, bump_scale=14.0, bump_str=0.38)
mat_iron      = make_bsdf("WroughtIron", (0.014, 0.015, 0.017), rough=0.45, metallic=0.85)
mat_warm_win  = make_emissive("WarmWindow", (1.0, 0.64, 0.24), 7.5)
mat_gaslamp   = make_emissive("GasLamp", (1.0, 0.72, 0.30), 22.0)
mat_candle    = make_emissive("CandleFlame", (1.0, 0.66, 0.20), 26.0)
mat_moon      = make_emissive("ColdMoon", (0.94, 0.96, 1.0), 13.0)
mat_water     = make_water("UKWater")

def new_stage(name, x):
    r = bpy.data.objects.new(name, None); scene.collection.objects.link(r); r.location = (x, 0, 0); return r

def add_box(name, loc, scale, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = scale; o.data.materials.append(mat)
    if parent: o.parent = parent
    return o

def add_cyl(name, loc, r, d, mat, rot=(0, 0, 0), verts=12, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    if parent: o.parent = parent
    return o

def add_sphere(name, loc, r, mat, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale; o.data.materials.append(mat)
    if parent: o.parent = parent
    return o

def add_point(name, loc, color, energy, size=0.25, parent=None, breathe=0.0):
    ld = bpy.data.lights.new(name, type="POINT"); ld.color = color; ld.energy = energy; ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo); lo.location = loc
    if parent: lo.parent = parent
    if breathe > 0:
        for fr in range(1, LOOP_FRAMES + 1, 3):
            ang = (fr - 1) / float(LOOP_FRAMES) * 2 * math.pi
            ld.energy = energy + breathe * math.sin(ang) + (breathe * 0.35) * math.sin(ang * 2.0)
            ld.keyframe_insert("energy", frame=fr)
    return lo

def add_area(name, loc, rot_deg, color, energy, size=8.0, parent=None):
    ld = bpy.data.lights.new(name, type="AREA"); ld.shape = "DISK"; ld.size = size; ld.color = color; ld.energy = energy
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if parent: lo.parent = parent
    return lo

# 1. uk_churchyard_gate (X=0): English Parish Church + Lychgate + Crooked Gravestones
s1 = new_stage("UK01_ChurchyardGate", 0.0)
add_box("G1", (0, 6, -0.5), (28, 32, 1.0), mat_peat, parent=s1)
add_box("F1", (0, 6, 4.5), (26, 26, 11.0), make_calm_fog("UKFog1", (0.64, 0.60, 0.54)), parent=s1)
add_sphere("M1", (-4.2, 30.0, 10.0), 1.6, mat_moon, parent=s1)
# Stone Parish Church Tower & Gothic Spire in background
add_box("ChBody", (1.2, 9.5, 2.8), (6.5, 4.2, 5.6), mat_limestone, parent=s1)
add_box("ChTower", (-1.0, 9.5, 5.2), (2.4, 2.4, 9.5), mat_limestone, parent=s1)
add_box("ChRoofF", (1.8, 8.2, 6.2), (5.5, 3.0, 0.25), mat_slate, rot=(0.55, 0, 0), parent=s1)
add_box("ChDoorGlow", (1.4, 7.35, 1.45), (1.15, 0.12, 2.3), mat_warm_win, parent=s1)
add_box("ChWin1", (3.2, 7.35, 2.9), (0.65, 0.12, 1.45), mat_warm_win, parent=s1)
# Foreground iron fence & stone lychgate pillars + crooked tombstones
add_box("WallL", (-4.2, 0.0, 0.8), (4.2, 0.45, 1.6), mat_limestone, parent=s1)
add_box("WallR", (4.2, 0.0, 0.8), (4.2, 0.45, 1.6), mat_limestone, parent=s1)
add_box("GatePL", (-2.0, 0.0, 1.6), (0.55, 0.55, 3.2), mat_limestone, parent=s1)
add_box("GatePR", (2.0, 0.0, 1.6), (0.55, 0.55, 3.2), mat_limestone, parent=s1)
add_box("LychRoofL", (0.0, -0.4, 3.6), (4.9, 1.8, 0.16), mat_slate, rot=(0.45, 0, 0), parent=s1)
add_box("LychRoofR", (0.0,  0.4, 3.6), (4.9, 1.8, 0.16), mat_slate, rot=(-0.45, 0, 0), parent=s1)
for gx, gy, tilt in [(-3.0, 3.6, 0.14), (-1.4, 4.8, -0.09), (2.8, 4.0, 0.11), (3.8, 5.4, -0.15), (0.5, 4.2, 0.08)]:
    add_box(f"Grave_{gx}", (gx, gy, 0.65), (0.55, 0.16, 1.35), mat_limestone, rot=(0, tilt, 0.1), parent=s1)
add_point("P1_Vestry", (1.4, 6.2, 2.0), (1.0, 0.58, 0.22), 340.0, 0.35, parent=s1, breathe=18.0)
add_area("A1_Back", (0.0, 16.0, 5.5), (-85, 0, 0), (0.85, 0.72, 0.54), 2400.0, 12.0, parent=s1)

# 2. uk_moorland_crossroads (X=60): Desolate Dartmoor/Yorkshire Crossroads + Ancient Stone Cross
s2 = new_stage("UK02_Moorland", 60.0)
add_box("G2", (0, 14, -0.5), (34, 42, 1.0), mat_peat, parent=s2)
add_box("Road2", (0, 14, -0.44), (5.0, 42, 1.0), mat_cobble, parent=s2)
add_box("F2", (0, 12, 4.2), (28, 34, 10.5), make_calm_fog("UKFog2", (0.48, 0.58, 0.72), 0.020, 0.054), parent=s2)
add_sphere("M2", (-2.6, 36.0, 10.5), 1.8, mat_moon, parent=s2)
# Weathered ancient wayside stone cross on right of crossroads + granite moor tors
add_box("CrossBase", (2.6, 8.2, 0.4), (1.3, 1.3, 0.8), mat_limestone, parent=s2)
add_box("CrossShaft", (2.6, 8.2, 1.9), (0.34, 0.34, 2.6), mat_limestone, rot=(0, 0.05, 0), parent=s2)
add_box("CrossArm", (2.6, 8.2, 2.65), (1.35, 0.30, 0.32), mat_limestone, rot=(0, 0.05, 0), parent=s2)
add_box("TorL", (-6.2, 14.0, 1.6), (5.5, 6.0, 3.8), mat_slate, rot=(0.08, 0.14, 0.2), parent=s2)
add_box("TorR", (7.4, 18.0, 2.1), (6.0, 7.0, 4.6), mat_slate, rot=(-0.06, -0.12, -0.2), parent=s2)
add_area("A2_Moon", (-1.5, 28.0, 7.5), (-80, 0, -8), (0.42, 0.64, 1.0), 2600.0, 12.0, parent=s2)

# 3. uk_victorian_alley (X=120): Cobblestone Victorian Lane + Single Cast-Iron Gaslamp
s3 = new_stage("UK03_VictorianAlley", 120.0)
add_box("R3", (0, 12, -0.5), (9, 40, 1.0), mat_cobble, parent=s3)
add_box("F3", (0, 10, 4.0), (16, 32, 10.0), make_calm_fog("UKFog3", (0.46, 0.54, 0.66), 0.018, 0.048), parent=s3)
add_box("WL3", (-3.4, 12, 3.2), (0.6, 36, 6.5), mat_brick, parent=s3)
add_box("WR3", (3.6, 12, 3.2), (0.6, 36, 6.5), mat_brick, parent=s3)
# Ornate Victorian cast-iron gaslamp on right
add_cyl("Post3", (2.5, 7.2, 2.4), 0.10, 4.8, mat_iron, parent=s3)
add_box("LanternHead3", (2.5, 7.2, 5.0), (0.48, 0.48, 0.65), mat_iron, parent=s3)
add_sphere("Bulb3", (2.5, 7.2, 4.95), 0.16, mat_gaslamp, parent=s3)
add_point("P3_Gas", (2.3, 7.2, 4.75), (1.0, 0.68, 0.26), 420.0, 0.35, parent=s3, breathe=16.0)
add_area("A3_Cold", (-0.5, 24.0, 5.5), (-85, 0, 0), (0.34, 0.54, 0.92), 2200.0, 10.0, parent=s3)

# 4. uk_coastal_cliff (X=180): Cornish / Whitby Sea Cliff + Lighthouse + Atlantic Moon
s4 = new_stage("UK04_CoastalCliff", 180.0)
bpy.ops.mesh.primitive_plane_add(size=100.0, location=(180.0, 26.0, 0.0))
bpy.context.active_object.data.materials.append(mat_water)
add_box("F4", (0, 12, 4.5), (28, 32, 11.0), make_calm_fog("UKFog4", (0.44, 0.56, 0.72), 0.016, 0.046), parent=s4)
add_sphere("M4", (-3.4, 36.0, 10.5), 1.9, mat_moon, parent=s4)
add_box("CliffR", (4.5, 11.0, 3.0), (5.0, 8.0, 6.8), mat_slate, rot=(0.06, -0.10, 0.15), parent=s4)
add_box("CliffL", (-5.4, 18.0, 2.2), (3.6, 5.0, 5.2), mat_slate, rot=(0.04, 0.12, -0.1), parent=s4)
add_box("Shore4", (0, -2.5, -0.35), (24, 10, 1.2), mat_peat, parent=s4)
# Distant coastal lighthouse silhouette on right cliff top with warm beacon
add_cyl("LH_Tower", (4.1, 13.5, 7.6), 0.55, 3.6, mat_limestone, parent=s4)
add_sphere("LH_Light", (4.1, 13.5, 9.55), 0.28, mat_gaslamp, parent=s4)
add_point("P4_LH", (3.6, 13.0, 9.55), (1.0, 0.72, 0.34), 380.0, 0.5, parent=s4, breathe=35.0)
add_area("A4_SeaMoon", (-3.2, 26.0, 7.5), (-76, 0, -10), (0.44, 0.68, 1.0), 2500.0, 11.0, parent=s4)

# 5. uk_old_abbey_nave (X=240): Ruined Gothic Abbey Interior + Pointed Arches + Altar Candle
s5 = new_stage("UK05_AbbeyNave", 240.0)
add_box("Fl5", (0, 8, -0.5), (12, 28, 1.0), mat_cobble, parent=s5)
add_box("F5", (0, 8, 3.5), (12, 24, 8.5), make_calm_fog("UKFog5", (0.66, 0.60, 0.52), 0.020, 0.050), parent=s5)
for ay in (2.5, 7.0, 11.5, 16.0):
    add_box(f"PilL5_{ay}", (-3.2, ay, 3.2), (0.65, 0.65, 6.8), mat_limestone, parent=s5)
    add_box(f"PilR5_{ay}", (3.2,  ay, 3.2), (0.65, 0.65, 6.8), mat_limestone, parent=s5)
    add_box(f"ArchL5_{ay}", (-1.6, ay, 6.6), (3.8, 0.55, 0.45), mat_limestone, rot=(0, -0.45, 0), parent=s5)
    add_box(f"ArchR5_{ay}", (1.6,  ay, 6.6), (3.8, 0.55, 0.45), mat_limestone, rot=(0,  0.45, 0), parent=s5)
add_box("Altar5", (0, 12.5, 0.65), (2.4, 1.1, 1.3), mat_limestone, parent=s5)
add_sphere("Candle5", (0, 12.2, 1.48), 0.06, mat_candle, parent=s5)
add_point("P5_Candle", (0, 11.8, 1.65), (1.0, 0.56, 0.18), 260.0, 0.22, parent=s5, breathe=18.0)
add_area("A5_Back", (0, 20.0, 5.5), (-85, 0, 0), (0.45, 0.62, 0.92), 1400.0, 7.0, parent=s5)

# 6. uk_woodland_hollow (X=300): Ancient English Oak & Yew Hollow Way
s6 = new_stage("UK06_Woodland", 300.0)
add_box("R6", (0, 16, -0.5), (6.5, 46, 1.0), mat_cobble, parent=s6)
add_box("DL6", (-9, 16, -0.45), (12, 46, 1.1), mat_peat, parent=s6)
add_box("DR6", (9, 16, -0.45), (12, 46, 1.1), mat_peat, parent=s6)
add_box("F6", (0, 14, 4.5), (24, 38, 11.0), make_calm_fog("UKFog6", (0.45, 0.54, 0.66), 0.022, 0.056), parent=s6)
add_sphere("M6", (0.6, 36.0, 10.4), 1.65, mat_moon, parent=s6)
for idx, (tx, ty, tr, lean) in enumerate([
    (-3.0, 3.5, 0.42, 0.08), (3.2, 4.8, 0.38, -0.07),
    (-4.2, 8.2, 0.46, -0.05), (4.0, 9.6, 0.44, 0.06),
    (-3.1, 13.5, 0.38, 0.05), (3.3, 15.0, 0.40, -0.06),
    (-4.8, 19.5, 0.46, 0.04), (4.6, 21.0, 0.45, -0.04),
]):
    add_cyl(f"Oak6_{idx}", (tx, ty, 5.0), tr, 11.0, mat_oak, rot=(0, lean, 0), verts=10, parent=s6)
    bd = 1.0 if tx < 0 else -1.0
    add_cyl(f"Bough6_{idx}", (tx + bd*1.7, ty, 7.0), tr*0.36, 4.0, mat_oak, rot=(0, bd*1.12, 0), verts=8, parent=s6)
add_area("A6_End", (0, 30.0, 5.2), (-85, 0, 0), (0.38, 0.58, 0.94), 2500.0, 12.0, parent=s6)

# 7. uk_stone_bridge_river (X=360): Old Arched English Stone Bridge over Dark River
s7 = new_stage("UK07_StoneBridge", 360.0)
bpy.ops.mesh.primitive_plane_add(size=85.0, location=(360.0, 18.0, 0.0))
bpy.context.active_object.data.materials.append(mat_water)
add_box("F7", (0, 12, 3.5), (26, 30, 9.0), make_calm_fog("UKFog7", (0.42, 0.54, 0.70), 0.018, 0.048), parent=s7)
add_sphere("M7", (-3.5, 34.0, 9.6), 1.85, mat_moon, parent=s7)
add_box("ParapetL", (0, -0.6, 1.35), (14, 0.42, 1.35), mat_limestone, parent=s7)
add_box("BridgeSpan", (0, 9.5, 1.8), (16, 1.8, 0.85), mat_limestone, parent=s7)
add_box("PierL7", (-4.2, 9.5, 0.9), (1.4, 2.0, 2.2), mat_limestone, parent=s7)
add_box("PierR7", (4.2,  9.5, 0.9), (1.4, 2.0, 2.2), mat_limestone, parent=s7)
add_sphere("Lamp7", (4.2, 9.2, 3.0), 0.14, mat_gaslamp, parent=s7)
add_point("P7_Lamp", (4.2, 9.0, 2.85), (1.0, 0.66, 0.25), 260.0, 0.4, parent=s7, breathe=14.0)
add_area("A7_Moon", (-3.5, 22.0, 6.0), (-78, 0, -12), (0.44, 0.68, 1.0), 2300.0, 10.0, parent=s7)

# 8. uk_cottage_window (X=420): Rural English Stone Cottage Exterior + Warm Glowing Window
s8 = new_stage("UK08_Cottage", 420.0)
add_box("G8", (0, 4, -0.5), (24, 24, 1.0), mat_peat, parent=s8)
add_box("F8", (0, 2.5, 3.2), (18, 18, 8.0), make_calm_fog("UKFog8", (0.70, 0.60, 0.46), 0.015, 0.042), parent=s8)
add_box("CotWall", (0.5, 3.5, 2.2), (7.6, 3.8, 4.4), mat_limestone, parent=s8)
add_box("CotRoofF", (0.5, 2.3, 4.8), (8.4, 3.4, 0.25), mat_slate, rot=(0.55, 0, 0), parent=s8)
add_box("CotChimney", (2.8, 3.5, 5.8), (0.95, 0.95, 2.2), mat_brick, parent=s8)
add_box("CotDoor", (-1.4, 1.56, 1.35), (1.15, 0.12, 2.35), mat_oak, parent=s8)
# Warm glowing English mullioned window pane
add_box("CotWinGlow", (1.5, 1.56, 2.05), (1.65, 0.10, 1.35), mat_warm_win, parent=s8)
add_box("CotMulV", (1.5, 1.50, 2.05), (0.08, 0.08, 1.38), mat_oak, parent=s8)
add_box("CotMulH", (1.5, 1.50, 2.05), (1.68, 0.08, 0.08), mat_oak, parent=s8)
add_point("P8_Win", (1.5, 0.6, 2.05), (1.0, 0.60, 0.22), 280.0, 0.35, parent=s8, breathe=16.0)
add_area("A8_Night", (-3.5, -5.5, 4.5), (65, 0, -25), (0.32, 0.48, 0.84), 260.0, 5.0, parent=s8)

# 9. uk_underground_crypt (X=480): Stone Burial Vault / Roman Cellar Beneath Old Inn
s9 = new_stage("UK09_Crypt", 480.0)
add_box("Fl9", (0, 6, -0.5), (10, 22, 1.0), mat_cobble, parent=s9)
add_box("WL9", (-3.2, 6, 2.4), (0.5, 20, 5.2), mat_limestone, parent=s9)
add_box("WR9", (3.2,  6, 2.4), (0.5, 20, 5.2), mat_limestone, parent=s9)
add_box("Ceil9", (0, 6, 4.6), (7.5, 20, 0.5), mat_limestone, parent=s9)
add_box("Back9", (0, 14, 2.4), (7.5, 0.5, 5.2), mat_brick, parent=s9)
add_box("F9", (0, 6, 2.2), (8.0, 18, 5.0), make_calm_fog("UKFog9", (0.68, 0.58, 0.46), 0.022, 0.052), parent=s9)
for ry in (2.5, 6.5, 10.5):
    add_box(f"Rib9_{ry}", (0, ry, 4.2), (6.5, 0.4, 0.45), mat_limestone, parent=s9)
# Heavy stone sarcophagus / vault bench in center
add_box("Vault9", (0, 8.2, 0.55), (2.4, 1.1, 1.1), mat_limestone, parent=s9)
add_sphere("Lamp9", (-1.5, 5.5, 2.5), 0.08, mat_candle, parent=s9)
add_point("P9_Oil", (-1.5, 5.5, 2.35), (1.0, 0.56, 0.18), 240.0, 0.25, parent=s9, breathe=18.0)

# 10. uk_threshold_closeup (X=540): Wet Cobblestone & Heavy Oak Door Threshold
s10 = new_stage("UK10_Threshold", 540.0)
add_box("Fl10", (0, 2, -0.5), (12, 14, 1.0), mat_cobble, parent=s10)
add_box("F10", (0, 2.0, 1.5), (10, 10, 4.5), make_calm_fog("UKFog10", (0.44, 0.58, 0.78), 0.024, 0.058), parent=s10)
add_box("Step10", (0, -0.6, 0.08), (4.6, 0.45, 0.20), mat_limestone, parent=s10)
add_box("JambL10", (-1.2, 2.0, 1.4), (0.35, 0.35, 3.0), mat_limestone, parent=s10)
add_box("JambR10", (1.2,  2.0, 1.4), (0.35, 0.35, 3.0), mat_limestone, parent=s10)
add_box("Door10",  (0.3,  2.1, 1.4), (1.7, 0.14, 2.8), mat_oak, rot=(0, 0, -0.22), parent=s10)
add_area("A10_Crack", (-1.6, -1.6, 2.2), (62, 0, -28), (0.42, 0.68, 1.0), 420.0, 1.4, parent=s10)
add_point("P10_Inside", (0.2, 3.2, 1.6), (1.0, 0.56, 0.18), 260.0, 0.35, parent=s10, breathe=16.0)

# Camera & Render Loop
cam_d = bpy.data.cameras.new("UKCam")
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.8
cam_o = bpy.data.objects.new("UKCam", cam_d); scene.collection.objects.link(cam_o); scene.camera = cam_o
target = bpy.data.objects.new("UKTarget", None); scene.collection.objects.link(target)
tr = cam_o.constraints.new(type="TRACK_TO"); tr.target = target; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"

STAGE_CONFIGS = [
    ("uk_churchyard_gate",      (0.0 - 0.3,   -9.8,  2.6), (0.0 + 0.3,    4.5, 3.0), 35.0, 12.0, (0.012, 0.012, 0.014)),
    ("uk_moorland_crossroads",  (60.0,        -3.8,  2.1), (60.0 + 0.2,  14.0, 2.6), 34.0, 13.0, (0.007, 0.011, 0.019)),
    ("uk_victorian_alley",      (120.0 - 0.2, -3.5,  2.0), (120.0 + 0.2, 12.0, 2.2), 34.0, 11.0, (0.007, 0.011, 0.019)),
    ("uk_coastal_cliff",        (180.0 - 0.4, -8.2,  2.9), (180.0 + 0.4, 16.0, 3.4), 35.0, 16.0, (0.007, 0.012, 0.022)),
    ("uk_old_abbey_nave",       (240.0,       -2.4,  2.3), (240.0,       12.0, 2.4), 32.0, 12.0, (0.010, 0.009, 0.013)),
    ("uk_woodland_hollow",      (300.0,       -3.2,  2.3), (300.0,       16.0, 3.0), 34.0, 14.0, (0.007, 0.011, 0.018)),
    ("uk_stone_bridge_river",   (360.0,       -5.8,  2.6), (360.0,       14.0, 2.4), 35.0, 14.0, (0.007, 0.012, 0.020)),
    ("uk_cottage_window",       (420.0 - 0.4, -7.2,  2.1), (420.0 + 0.3,  2.8, 2.1), 36.0,  9.5, (0.010, 0.010, 0.012)),
    ("uk_underground_crypt",    (480.0,       -2.0,  1.8), (480.0,        8.5, 1.8), 32.0,  8.5, (0.009, 0.008, 0.009)),
    ("uk_threshold_closeup",    (540.0 - 0.2, -3.0,  0.6), (540.0,        1.9, 0.8), 36.0,  4.4, (0.006, 0.010, 0.018)),
]

os.makedirs(PLATES, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"UK_10_STAGES_BLEND_SAVED: {BLEND_PATH} ({time.perf_counter() - t0:.2f}s)", flush=True)

t_ren = 0.0
for name, cloc, tloc, lens, fdist, bg_col in STAGE_CONFIGS:
    od = os.path.join(PLATES, name)
    os.makedirs(od, exist_ok=True)
    if len([f for f in os.listdir(od) if f.endswith(".jpg")]) >= LOOP_FRAMES:
        print(f"STAGE_CACHED: {name}", flush=True)
        continue
    cam_o.location = cloc; target.location = tloc; cam_d.lens = lens; cam_d.dof.focus_distance = fdist
    w_bg.inputs["Color"].default_value = (*bg_col, 1.0)
    scene.render.filepath = os.path.join(od, "frame_")
    ts = time.perf_counter(); bpy.ops.render.render(animation=True); dt = time.perf_counter() - ts
    t_ren += dt
    print(f"UK_STAGE_DONE: {name} | 36f in {dt:.2f}s ({dt/LOOP_FRAMES:.3f}s/f)", flush=True)

print(f"UK_ALL_10_STAGES_DONE: {t_ren:.2f}s", flush=True)
