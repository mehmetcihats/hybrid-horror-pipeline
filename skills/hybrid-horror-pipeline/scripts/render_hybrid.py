"""
Hybrid Horror Pipeline - Polished Calm-Motion FFmpeg NVENC Orchestrator
Combines cached or freshly rendered 3D Blender EEVEE volumetric stage loops with crisp 2D
silhouettes, rock-steady tripod framing (zero zoompan jitter!), smooth horizontal shadow glide,
subtle mist drift, serif header/subtitles, and audio via h264_nvenc.
"""
import argparse
import os
import subprocess
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

parser = argparse.ArgumentParser()
parser.add_argument("--story", required=True, help="Path to story.json")
parser.add_argument("--work-dir", default="work", help="Working directory for plates, layers, audio, output")
parser.add_argument("--blender-exe", default=DEFAULT_BLENDER, help="Path to blender.exe")
parser.add_argument("--skip-blender", action="store_true", help="Reuse existing cached 3D Blender plates")
args = parser.parse_args()

WORK = os.path.abspath(args.work_dir)
LAYERS = os.path.join(WORK, "layers")
AUDIO = os.path.join(WORK, "audio", "horror_ambient.wav")
OUT_DIR = os.path.join(WORK, "output")
os.makedirs(OUT_DIR, exist_ok=True)
OUT_MP4 = os.path.join(OUT_DIR, "hybrid_horror_final.mp4")

S1_PATTERN = os.path.join(WORK, "plate_shot1", "frame_%04d.jpg")
S2_PATTERN = os.path.join(WORK, "plate_shot2", "frame_%04d.jpg")

t_all0 = time.perf_counter()

# Step 1: 3D Blender EEVEE Plates (skip if cached)
if not args.skip_blender:
    t_b0 = time.perf_counter()
    blender_script = os.path.join(SCRIPT_DIR, "render_blender_plates.py")
    res = subprocess.run(
        [args.blender_exe, "--background", "--python", blender_script, "--", "--work-dir", WORK],
        capture_output=True, text=True
    )
    t_blender = time.perf_counter() - t_b0
    for line in res.stdout.splitlines():
        if any(k in line for k in ("HYBRID_BUILD_TIME", "HYBRID_BLENDER_72F_TIME", "Error", "Traceback")):
            print(line)
    if res.returncode != 0:
        print("BLENDER_STDERR:", res.stderr[-2000:])
        raise SystemExit(res.returncode)
else:
    t_blender = 0.0
    print("BLENDER_SKIPPED: reusing cached 3D plates")

# Step 2: Calm, Rock-Steady FFmpeg NVENC Compositing (no jagged zoompan, no vertical bobbing!)
t_ff0 = time.perf_counter()

fc = ";".join([
    # Shot 1: Rock-steady 3D stage ping-pong loop + steady framing palms + slow calm mist drift
    "[0:v]split[s1f][s1r_in]",
    "[s1r_in]reverse[s1r]",
    "[s1f][s1r]concat=n=2:v=1:a=0,loop=loop=2:size=72:start=0,trim=duration=5,setpts=PTS-STARTPTS[s1_3d]",
    "[s1_3d][2:v]overlay=0:0:shortest=1[s1_palms]",
    "[s1_palms][3:v]overlay=x='round(-920 + t*38)':y=980:shortest=1[s1_mist]",
    "[5:v]format=rgba,fade=t=in:st=0.4:d=0.35:alpha=1,fade=t=out:st=4.4:d=0.4:alpha=1[sub1]",
    "[s1_mist][sub1]overlay=0:0:shortest=1[shot1]",

    # Shot 2: Rock-steady cold 3D window plate + smooth calm shadow slide (zero vertical bob!) + slow mist
    "[1:v]split[s2f][s2r_in]",
    "[s2r_in]reverse[s2r]",
    "[s2f][s2r]concat=n=2:v=1:a=0,loop=loop=2:size=72:start=0,trim=duration=5,setpts=PTS-STARTPTS[s2_3d]",
    "[4:v]format=rgba,fade=t=in:st=0.4:d=1.0:alpha=1[ghost]",
    "[s2_3d][ghost]overlay=x='round(-150 + min(210, t*48))':y=590:shortest=1[s2_ghost]",
    "[s2_ghost][3:v]overlay=x='round(-140 - t*42)':y=1030:shortest=1[s2_mist]",
    "[6:v]format=rgba,fade=t=in:st=0.35:d=0.35:alpha=1,fade=t=out:st=4.4:d=0.4:alpha=1[sub2]",
    "[s2_mist][sub2]overlay=0:0:shortest=1[shot2]",

    # Concat + global header/vignette + subtle film grain
    "[shot1][shot2]concat=n=2:v=1:a=0[joined]",
    "[joined][7:v]overlay=0:0:shortest=1[with_ui]",
    "[with_ui]noise=alls=2:allf=t+u,fade=t=in:st=0:d=0.5,fade=t=out:st=9.4:d=0.6,format=yuv420p[vout]"
])

cmd = [
    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
    "-framerate", "24", "-start_number", "1", "-i", S1_PATTERN,
    "-framerate", "24", "-start_number", "1", "-i", S2_PATTERN,
    "-loop", "1", "-framerate", "24", "-t", "5", "-i", os.path.join(LAYERS, "palms.png"),
    "-loop", "1", "-framerate", "24", "-t", "5", "-i", os.path.join(LAYERS, "mist_band.png"),
    "-loop", "1", "-framerate", "24", "-t", "5", "-i", os.path.join(LAYERS, "creeping_figure.png"),
    "-loop", "1", "-framerate", "24", "-t", "5", "-i", os.path.join(LAYERS, "sub_shot1_1.png"),
    "-loop", "1", "-framerate", "24", "-t", "5", "-i", os.path.join(LAYERS, "sub_shot2_1.png"),
    "-loop", "1", "-framerate", "24", "-t", "10", "-i", os.path.join(LAYERS, "overlay_header.png"),
    "-i", AUDIO,
    "-filter_complex", fc,
    "-map", "[vout]", "-map", "8:a",
    "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19",
    "-c:a", "aac", "-b:a", "192k",
    "-shortest", OUT_MP4
]

subprocess.run(cmd, check=True)
t_ff = time.perf_counter() - t_ff0
t_total = time.perf_counter() - t_all0

print(f"HYBRID_OUTPUT: {OUT_MP4}")
print(f"BLENDER_TIME: {t_blender:.2f}s | FFMPEG_TIME: {t_ff:.2f}s | TOTAL: {t_total:.2f}s")
print(f"EST_60S_WARM: {t_ff * 6:.2f}s ({(t_ff * 6)/60:.2f} min)")

for label, ts in [("shot1", "2.5"), ("shot2", "7.8")]:
    kp = os.path.join(OUT_DIR, f"preview_{label}.png")
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", ts, "-i", OUT_MP4, "-frames:v", "1", kp
    ], check=True)
print("PREVIEWS_READY")
