"""
Horror 2 (V2) Fast Compositor — Organic Illustrated Silhouettes + Cubic Ease-Out Motion
+ Dynamic Per-Phrase ASS Georgia Serif Subtitles + Beat-Synced Horror SFX + FFmpeg NVENC!
Renders a full ~80s 1080x1920 24 FPS video in ~45-60 seconds on RTX 4060!
"""
import argparse
import json
import os
import shutil
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument("--work-dir", required=True)
parser.add_argument("--loops-dir", required=True)
parser.add_argument("--assets-dir", required=True)
parser.add_argument("--header-png", required=True)
parser.add_argument("--out-mp4", required=True)
args = parser.parse_args()

t0 = time.perf_counter()
WORK = os.path.abspath(args.work_dir)
LOOPS = os.path.abspath(args.loops_dir)
ASSETS = os.path.abspath(args.assets_dir)
SHOTS_DIR = os.path.join(WORK, "shots_v2")
os.makedirs(SHOTS_DIR, exist_ok=True)
os.makedirs(os.path.dirname(os.path.abspath(args.out_mp4)), exist_ok=True)

with open(os.path.join(WORK, "timing_manifest_v2.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)

# Cubic Ease-Out formula helper: smoothly glides from x0 -> x1 over D seconds then holds dead still!
def ease_out_x(x0: int, x1: int, dur_move: float) -> str:
    dx = x1 - x0
    return f"round({x0} + ({dx})*(1 - pow(max(0, 1 - t/{dur_move:.2f}), 3)))"

# Layout & cubic ease-out motion rules for V2 organic silhouettes
ACTOR_V2 = {
    "frame_kamboja_organik":   ("0", "0", False, 0.0, 0.0),
    "char_mbah_lentera":       (ease_out_x(-90, 28, 2.2), "740", True, 0.05, 0.55),
    "char_warga_pemuda":       (ease_out_x(-140, 20, 2.6), "740", True, 0.10, 0.60),
    "char_sosok_kuluk_patih":  (ease_out_x(210, 270, 3.2), "520", True, 0.45, 1.35),
    "char_sosok_tinggi_gelap": ("260", "500", True, 0.45, 1.30),
    "char_perempuan_kebaya":   (ease_out_x(620, 540, 2.8), "740", True, 0.15, 0.70),
    "char_sosok_putih_kabut":  ("280", "560", True, 0.50, 1.40),
}

warm_stages = {"cungkup_makam_kabut", "dalam_cungkup_pusara", "pabrik_gula_lorong_tua", "teras_rumah_limasan"}
mist_png = os.path.join(ASSETS, "mist_band.png")
shot_files = []
n_shots = len(manifest["shots"])

for sh in manifest["shots"]:
    sid = int(sh["id"])
    loc = sh["location"]
    mood = sh["mood"]
    actor = sh.get("actor_2d", "none")
    dur = float(sh["duration"])
    beat = sh.get("beat", "")

    loop_mp4 = os.path.join(LOOPS, f"{loc}.mp4")
    shot_mp4 = os.path.join(SHOTS_DIR, f"shot_{sid:02d}.mp4")
    shot_files.append(shot_mp4)

    inputs = [
        "-stream_loop", "-1", "-i", loop_mp4,
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", mist_png,
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.abspath(args.header_png),
    ]
    next_idx = 3
    steps = [f"[0:v]trim=duration={dur:.3f},setpts=PTS-STARTPTS[base]"]
    cur = "base"

    if mood == "kelir_cold_tension" and loc in warm_stages:
        steps.append(f"[{cur}]colorbalance=rs=-0.12:gs=-0.02:bs=0.16:rm=-0.08:bm=0.12,eq=brightness=-0.04:contrast=1.06[gr]")
        cur = "gr"
    elif mood == "kelir_amber_moon" and loc not in warm_stages:
        steps.append(f"[{cur}]colorbalance=rs=0.12:gs=0.04:bs=-0.12:rm=0.08:bm=-0.08,eq=contrast=1.04[gr]")
        cur = "gr"

    if sid == 6 or beat == "Klimaks":
        steps.append(f"[{cur}]eq=brightness='max(-0.20, -0.024*t)':eval=frame[dim]")
        cur = "dim"

    actor_png = os.path.join(ASSETS, f"{actor}.png")
    if actor != "none" and actor in ACTOR_V2 and os.path.exists(actor_png):
        ax, ay, do_fade, fst, fdur = ACTOR_V2[actor]
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", actor_png]
        if do_fade:
            steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st={fst:.2f}:d={fdur:.2f}:alpha=1[act]")
            steps.append(f"[{cur}][act]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
        else:
            steps.append(f"[{cur}][{next_idx}:v]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
        cur = "w_act"
        next_idx += 1

    # Calm mist + header vignette
    mist_expr = "round(-900 + t*30)" if (sid % 2 == 1) else "round(-180 - t*30)"
    steps.append(f"[{cur}][1:v]overlay=x='{mist_expr}':y=1050:shortest=1[w_mist]")
    steps.append(f"[w_mist][2:v]overlay=0:0:shortest=1[ui]")
    fade_extra = ""
    if sid == 1:
        fade_extra = "fade=t=in:st=0:d=0.6,"
    elif sid == n_shots:
        fade_extra = f"fade=t=out:st={max(0.5, dur - 0.9):.2f}:d=0.9,"
    steps.append(f"[ui]{fade_extra}format=yuv420p[vout]")

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *inputs,
            "-filter_complex", ";".join(steps),
            "-map", "[vout]",
            "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19",
            "-t", f"{dur:.3f}",
            shot_mp4,
        ],
        check=True,
    )

# Concat all 8 shots, burn dynamic per-phrase ASS Georgia serif subtitles in ONE fast pass, & mux audio!
concat_txt = os.path.join(SHOTS_DIR, "concat.txt")
with open(concat_txt, "w", encoding="utf-8") as f:
    for sf in shot_files:
        f.write(f"file '{sf.replace(chr(92), '/')}'\n")

# Escape Windows drive colon for FFmpeg libass filter syntax: C:/... -> C\:/...
ass_escaped = manifest["ass_path"].replace("\\", "/").replace(":", "\\:")

subprocess.run(
    [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", manifest["audio_path"],
        "-vf", f"ass='{ass_escaped}'",
        "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", args.out_mp4,
    ],
    check=True,
)

shutil.rmtree(SHOTS_DIR, ignore_errors=True)
dt = time.perf_counter() - t0
sz = os.path.getsize(args.out_mp4) / (1024 * 1024)
print(f"HORROR2_FINAL_MP4: {args.out_mp4} | dur={manifest['total_duration']:.1f}s | render={dt:.1f}s | {sz:.1f}MB", flush=True)

# Extract 4 comparison keyframes (Shots 1, 3, 4, 7)
prev_dir = os.path.join(WORK, "previews_v2")
os.makedirs(prev_dir, exist_ok=True)
for idx in (0, 2, 3, 6):
    sh = manifest["shots"][idx]
    ts = sh["speech_start"] + 1.4
    out_p = os.path.join(prev_dir, f"v2_shot{sh['id']:02d}.png")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", args.out_mp4, "-frames:v", "1", out_p], check=True)
print("HORROR2_PREVIEWS_DONE", flush=True)
