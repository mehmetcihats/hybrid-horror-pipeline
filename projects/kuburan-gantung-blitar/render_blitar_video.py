"""
Blitar Kuburan Gantung (Hybrid C) - 8-Shot Calm Anti-Jitter FFmpeg NVENC Compositor
Reads timing_manifest.json (exact speech + silence pause timings from TTS),
ping-pong loops the 4 cached Blender 3D EEVEE plates, layers crisp 2D Javanese silhouettes,
mood color grading, mist, header, synced serif subtitles, and final mixed audio into 1080x1920 MP4!
"""
import argparse
import json
import os
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument("--work-dir", required=True)
args = parser.parse_args()

t0 = time.perf_counter()
WORK = os.path.abspath(args.work_dir)
PLATES = os.path.join(WORK, "plates")
LAYERS = os.path.join(WORK, "layers")
OUT_DIR = os.path.join(WORK, "output")
SHOTS_OUT = os.path.join(WORK, "shots_mp4")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SHOTS_OUT, exist_ok=True)

with open(os.path.join(WORK, "timing_manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)

OUT_MP4 = os.path.join(OUT_DIR, "blitar_kuburan_gantung_full.mp4")

# Render each shot independently (modular shot-based pipeline!) so any single shot can be re-rendered in 2s!
shot_files = []
for shot in manifest["shots"]:
    sid = int(shot["id"])
    loc = shot["location"]
    mood = shot["mood"]
    dur = float(shot["duration"])
    sub_png = os.path.join(LAYERS, f"sub_shot{sid:02d}.png")
    plate_pattern = os.path.join(PLATES, loc, "frame_%04d.jpg")
    shot_mp4 = os.path.join(SHOTS_OUT, f"shot_{sid:02d}.mp4")
    shot_files.append(shot_mp4)

    # Number of 72-frame (3s) ping-pong cycles needed to cover shot duration
    loops = max(1, int(dur // 3.0) + 2)

    inputs = [
        "-framerate", "24", "-start_number", "1", "-i", plate_pattern,                    # 0: 3D plate
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "mist_band.png"),      # 1
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", sub_png,                                    # 2
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "overlay_header.png"), # 3
    ]
    next_idx = 4
    steps = [
        f"[0:v]split[f][r_in]",
        f"[r_in]reverse[r]",
        f"[f][r]concat=n=2:v=1:a=0,loop=loop={loops}:size=72:start=0,trim=duration={dur:.3f},setpts=PTS-STARTPTS[base]",
    ]
    cur = "base"

    # Mood tint adjustment if Shot uses cold tension on a warm plate
    if mood == "kelir_cold_tension" and loc in ("gerbang_cungkup_kabut", "dalam_cungkup_gantung"):
        steps.append(f"[{cur}]colorbalance=rs=-0.12:gs=-0.02:bs=0.16:rm=-0.08:bm=0.12,eq=brightness=-0.04:contrast=1.06[graded]")
        cur = "graded"

    # Per-shot visual storytelling choreography (calm, anti-jitter!)
    if sid == 1:
        # Hook: Kamboja cemetery branches framing cungkup exterior + slow mist
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "kamboja_frame.png")]
        steps.append(f"[{cur}][{next_idx}:v]overlay=0:0:shortest=1[k1]")
        next_idx += 1
        steps.append(f"[k1][1:v]overlay=x='round(-900 + t*34)':y=1020:shortest=1[m1]")
        cur = "m1"
    elif sid == 2:
        # Lore: Lonely Jalan Melati street + drifting mist + kamboja corner
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "kamboja_frame.png")]
        steps.append(f"[{cur}][{next_idx}:v]overlay=0:0:shortest=1[k2]")
        next_idx += 1
        steps.append(f"[k2][1:v]overlay=x='round(-200 - t*32)':y=1040:shortest=1[m2]")
        cur = "m2"
    elif sid == 3:
        # Mbah Darso warning by gate with glowing oil lantern (calm steady stance!)
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "char_mbah.png")]
        steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st=0.0:d=0.4:alpha=1[mbah]")
        steps.append(f"[{cur}][mbah]overlay=x=40:y=630:shortest=1[c3]")
        next_idx += 1
        steps.append(f"[c3][1:v]overlay=x='round(-850 + t*32)':y=1080:shortest=1[m3]")
        cur = "m3"
    elif sid == 4:
        # Raka peeking cautiously from left doorway edge into the suspended grave chamber
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "char_raka.png")]
        steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st=0.15:d=0.5:alpha=1[raka]")
        steps.append(f"[{cur}][raka]overlay=x='round(-165 + min(115, t*28))':y=620:shortest=1[c4]")
        next_idx += 1
        steps.append(f"[c4][1:v]overlay=x='round(-700 + t*26)':y=1120:shortest=1[m4]")
        cur = "m4"
    elif sid == 5:
        # Wet soil falls under suspended grave + dramatic tension darkening right at pause
        steps.append(f"[{cur}][1:v]overlay=x='round(-300 - t*30)':y=980:shortest=1[m5]")
        cur = "m5"
    elif sid == 6:
        # Climax inside cungkup: lantern dims down progressively as heavy breath is heard!
        steps.append(f"[{cur}]eq=brightness='max(-0.22, -0.028*t)':eval=frame[dim6]")
        steps.append(f"[dim6][1:v]overlay=x='round(-800 + t*22)':y=1060:shortest=1[m6]")
        cur = "m6"
    elif sid == 7:
        # Tall royal guardian silhouette slowly materializing out of the mist on Jalan Melati!
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "char_patih_shadow.png")]
        steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st=0.6:d=1.6:alpha=1[patih]")
        steps.append(f"[{cur}][patih]overlay=x=280:y=460:shortest=1[c7]")
        next_idx += 1
        steps.append(f"[c7][1:v]overlay=x='round(-120 - t*42)':y=1020:shortest=1[m7]")
        cur = "m7"
    elif sid == 8:
        # Twist ending: Mbah Darso alone at dawn/misty gate + kamboja branches
        inputs += [
            "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "kamboja_frame.png"),
            "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.join(LAYERS, "char_mbah.png"),
        ]
        steps.append(f"[{cur}][{next_idx}:v]overlay=0:0:shortest=1[k8]")
        steps.append(f"[k8][{next_idx+1}:v]overlay=x=55:y=635:shortest=1[c8]")
        next_idx += 2
        steps.append(f"[c8][1:v]overlay=x='round(-880 + t*28)':y=1080:shortest=1[m8]")
        cur = "m8"

    # Header + synced subtitle fade + subtle grain
    sub_out_st = max(0.5, dur - 0.55)
    steps.append(f"[2:v]format=rgba,fade=t=in:st=0.2:d=0.3:alpha=1,fade=t=out:st={sub_out_st:.2f}:d=0.35:alpha=1[sub]")
    steps.append(f"[{cur}][3:v]overlay=0:0:shortest=1[ui]")
    steps.append(f"[ui][sub]overlay=0:0:shortest=1[with_sub]")
    fade_extra = ""
    if sid == 1:
        fade_extra = ",fade=t=in:st=0:d=0.6"
    elif sid == len(manifest["shots"]):
        fade_extra = f",fade=t=out:st={max(0.5, dur-0.9):.2f}:d=0.9"
    steps.append(f"[with_sub]noise=alls=2:allf=t+u{fade_extra},format=yuv420p[vout]")

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(steps),
        "-map", "[vout]",
        "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19",
        "-t", f"{dur:.3f}",
        shot_mp4,
    ]
    subprocess.run(cmd, check=True)
    print(f"SHOT_{sid:02d}_DONE: {dur:.2f}s ({loc})", flush=True)

# Concatenate all 8 encoded shots + mux final mixed TTS/ambience audio!
concat_txt = os.path.join(SHOTS_OUT, "concat_shots.txt")
with open(concat_txt, "w", encoding="utf-8") as f:
    for sf in shot_files:
        f.write(f"file '{sf.replace(chr(92), '/')}'\n")

subprocess.run(
    [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", manifest["audio_path"],
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", OUT_MP4,
    ],
    check=True,
)

dt = time.perf_counter() - t0
print(f"BLITAR_FINAL_MP4: {OUT_MP4}", flush=True)
print(f"FFMPEG_8SHOT_TOTAL_TIME: {dt:.2f}s | DURATION: {manifest['total_duration']:.2f}s | SIZE_MB: {os.path.getsize(OUT_MP4)/(1024*1024):.2f}", flush=True)

# Extract 4 representative preview keyframes across the 1-minute film (Shots 1, 3, 4, 7)
for idx_shot in (0, 2, 3, 6):
    sh = manifest["shots"][idx_shot]
    mid_t = sh["start"] + sh["duration"] * 0.55
    kp = os.path.join(OUT_DIR, f"preview_shot{sh['id']:02d}.png")
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{mid_t:.2f}", "-i", OUT_MP4, "-frames:v", "1", kp
    ], check=True)
print("BLITAR_PREVIEWS_EXTRACTED", flush=True)
