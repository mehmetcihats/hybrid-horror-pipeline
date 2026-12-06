"""
Batch Render Engine for Gelap Gulita (25 East Java Episodes)
Combines the 10 pre-rendered Blender 3D EEVEE stage plates + 13 upgraded 2D organic silhouettes
+ per-episode Gelap Gulita headers & synced serif subtitles + Edge Neural TTS mixes into 25
polished, calm anti-jitter 1080x1920 24 FPS MP4 videos via FFmpeg h264_nvenc!
Resumable: skips any episode whose final MP4 already exists.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import shutil
import subprocess
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLATES_DIR = os.path.join(BASE_DIR, "shared_3d", "stage_plates")
LOOPS_DIR = os.path.join(BASE_DIR, "shared_3d", "stage_loops")
ASSETS_2D = os.path.join(BASE_DIR, "assets_2d")
OUT_ROOT = os.path.join(BASE_DIR, "output")
PREV_ROOT = os.path.join(OUT_ROOT, "previews")
UI_SCRIPT = os.path.join(BASE_DIR, "gen_episode_ui.ps1")

os.makedirs(LOOPS_DIR, exist_ok=True)
os.makedirs(OUT_ROOT, exist_ok=True)
os.makedirs(PREV_ROOT, exist_ok=True)


def prebake_stage_loops():
    """Pre-encode each 36-frame 3D stage into a seamless 3s ping-pong MP4 once (huge speedup!)."""
    for name in sorted(os.listdir(PLATES_DIR)):
        pdir = os.path.join(PLATES_DIR, name)
        if not os.path.isdir(pdir):
            continue
        loop_mp4 = os.path.join(LOOPS_DIR, f"{name}.mp4")
        if os.path.exists(loop_mp4) and os.path.getsize(loop_mp4) > 50_000:
            continue
        pat = os.path.join(pdir, "frame_%04d.jpg")
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", "24", "-start_number", "1", "-i", pat,
                "-filter_complex", "[0:v]split[f][r_in];[r_in]reverse[r];[f][r]concat=n=2:v=1:a=0,format=yuv420p[v]",
                "-map", "[v]", "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "14",
                loop_mp4,
            ],
            check=True,
        )
    print("STAGE_LOOPS_PREBAKED", flush=True)

# Clean framing coordinates & calm motion rules per upgraded 2D silhouette asset
ACTOR_LAYOUT = {
    "frame_kamboja_organik":  ("0", "0", False),
    "frame_bambu_rimbun":     ("0", "0", False),
    "frame_beringin_akar":    ("0", "0", False),
    "char_mbah_lentera":      ("38", "615", True),
    "char_warga_pemuda":      ("round(-110 + min(130, t*26))", "620", True),
    "char_perempuan_kebaya":  ("560", "625", True),
    "char_sopir_pekerja":     ("round(-100 + min(125, t*24))", "620", True),
    "char_pendaki_ransel":    ("round(-120 + min(155, t*26))", "620", True),
    "char_sosok_kuluk_patih": ("270", "450", True),
    "char_sosok_tinggi_gelap":("270", "420", True),
    "char_sosok_putih_kabut": ("280", "510", True),
    "prop_keranda_bayangan":  ("round(-60 + min(180, t*24))", "320", True),
}


def render_episode(ep_row: dict):
    slug = ep_row["slug"]
    ep_num = int(ep_row["episode_number"])
    story_path = ep_row["story_path"]
    ep_dir = os.path.dirname(story_path)
    work = os.path.join(ep_dir, "work")
    manifest_path = os.path.join(work, "timing_manifest.json")
    final_mp4 = os.path.join(OUT_ROOT, f"{slug}.mp4")

    if os.path.exists(final_mp4) and os.path.getsize(final_mp4) > 2_000_000:
        print(f"[SKIP] {slug}.mp4 already rendered", flush=True)
        return

    # Wait politely if parallel TTS batch is still finishing this episode
    waited = 0
    while not os.path.exists(manifest_path):
        time.sleep(3)
        waited += 3
        if waited > 900:
            raise TimeoutError(f"Timed out waiting for {manifest_path}")

    t_ep0 = time.perf_counter()
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    ui_dir = os.path.join(work, "ui")
    shots_dir = os.path.join(work, "shots_mp4")
    os.makedirs(shots_dir, exist_ok=True)

    # Generate Gelap Gulita header + 8 crisp serif subtitles
    subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", UI_SCRIPT, "-StoryPath", story_path, "-OutDir", ui_dir],
        check=True, stdout=subprocess.DEVNULL,
    )

    shot_files = []
    n_shots = len(manifest["shots"])

    for shot in manifest["shots"]:
        sid = int(shot["id"])
        loc = shot["location"]
        mood = shot["mood"]
        actor = shot.get("actor_2d", "none")
        dur = float(shot["duration"])
        beat = shot.get("beat", "")

        loop_mp4 = os.path.join(LOOPS_DIR, f"{loc}.mp4")
        sub_png = os.path.join(ui_dir, f"sub_shot{sid:02d}.png")
        header_png = os.path.join(ui_dir, "overlay_header.png")
        mist_png = os.path.join(ASSETS_2D, "mist_band.png")
        shot_mp4 = os.path.join(shots_dir, f"shot_{sid:02d}.mp4")
        shot_files.append(shot_mp4)

        inputs = [
            "-stream_loop", "-1", "-i", loop_mp4,
            "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", mist_png,
            "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", sub_png,
            "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", header_png,
        ]
        next_idx = 4
        steps = [
            f"[0:v]trim=duration={dur:.3f},setpts=PTS-STARTPTS[base]",
        ]
        cur = "base"

        # Subtle color grading shift when mood contrasts with stage's default warmth
        warm_stages = {"cungkup_makam_kabut", "dalam_cungkup_pusara", "pabrik_gula_lorong_tua", "teras_rumah_limasan"}
        if mood == "kelir_cold_tension" and loc in warm_stages:
            steps.append(f"[{cur}]colorbalance=rs=-0.12:gs=-0.02:bs=0.16:rm=-0.08:bm=0.12,eq=brightness=-0.04:contrast=1.06[gr]")
            cur = "gr"
        elif mood == "kelir_amber_moon" and loc not in warm_stages:
            steps.append(f"[{cur}]colorbalance=rs=0.12:gs=0.04:bs=-0.12:rm=0.08:bm=-0.08,eq=contrast=1.04[gr]")
            cur = "gr"

        # Subtle climax dim on Shot 6 for horror tension
        if sid == 6 or beat == "Klimaks":
            steps.append(f"[{cur}]eq=brightness='max(-0.18, -0.022*t)':eval=frame[dim]")
            cur = "dim"

        # Overlay upgraded 2D organic silhouette actor/frame if specified
        actor_png = os.path.join(ASSETS_2D, f"{actor}.png")
        if actor != "none" and actor in ACTOR_LAYOUT and os.path.exists(actor_png):
            ax, ay, do_fade = ACTOR_LAYOUT[actor]
            inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", actor_png]
            if do_fade:
                fade_st = 0.45 if actor.startswith("char_sosok_") else 0.05
                fade_d = 1.2 if actor.startswith("char_sosok_") else 0.40
                steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st={fade_st:.2f}:d={fade_d:.2f}:alpha=1[act]")
                steps.append(f"[{cur}][act]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            else:
                steps.append(f"[{cur}][{next_idx}:v]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            cur = "w_act"
            next_idx += 1

        # Slow calm mist drift (alternate direction per shot for subtle life)
        mist_expr = f"round(-900 + t*32)" if (sid % 2 == 1) else f"round(-180 - t*32)"
        steps.append(f"[{cur}][1:v]overlay=x='{mist_expr}':y=1030:shortest=1[w_mist]")
        cur = "w_mist"

        # Header + synced serif subtitle + ultra-subtle film grain
        sub_out = max(0.5, dur - 0.55)
        steps.append(f"[2:v]format=rgba,fade=t=in:st=0.20:d=0.30:alpha=1,fade=t=out:st={sub_out:.2f}:d=0.35:alpha=1[sub]")
        steps.append(f"[{cur}][3:v]overlay=0:0:shortest=1[ui]")
        steps.append("[ui][sub]overlay=0:0:shortest=1[ws]")

        fade_extra = ""
        if sid == 1:
            fade_extra = "fade=t=in:st=0:d=0.6,"
        elif sid == n_shots:
            fade_extra = f"fade=t=out:st={max(0.5, dur - 0.9):.2f}:d=0.9,"
        steps.append(f"[ws]{fade_extra}format=yuv420p[vout]")

        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *inputs,
            "-filter_complex", ";".join(steps),
            "-map", "[vout]",
            "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "20",
            "-t", f"{dur:.3f}",
            shot_mp4,
        ]
        subprocess.run(cmd, check=True)

    # Concat all 8 shots + mux audio
    concat_txt = os.path.join(shots_dir, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for sf in shot_files:
            f.write(f"file '{sf.replace(chr(92), '/')}'\n")

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-i", manifest["audio_path"],
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", final_mp4,
        ],
        check=True,
    )

    # Extract hero preview thumbnail from Shot 6/7 climax
    hero_shot = manifest["shots"][5]
    ts = hero_shot["start"] + hero_shot["duration"] * 0.55
    prev_png = os.path.join(PREV_ROOT, f"{slug}.png")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", final_mp4, "-frames:v", "1", prev_png],
        check=True,
    )

    # Clean intermediate per-shot clips to keep disk tidy
    shutil.rmtree(shots_dir, ignore_errors=True)

    dt = time.perf_counter() - t_ep0
    sz = os.path.getsize(final_mp4) / (1024 * 1024)
    print(f"[VIDEO OK] EP{ep_num:02d}/25 {slug}.mp4 | dur={manifest['total_duration']:.1f}s | render={dt:.1f}s | {sz:.1f}MB", flush=True)


def main():
    t0 = time.perf_counter()
    prebake_stage_loops()
    with open(os.path.join(BASE_DIR, "batch_index.json"), "r", encoding="utf-8") as f:
        idx = json.load(f)
    # Run 3 parallel NVENC pipelines for maximum RTX 4060 throughput
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = [pool.submit(render_episode, row) for row in idx["episodes"]]
        for fut in futs:
            fut.result()
    print(f"ALL_25_VIDEOS_COMPLETE in {(time.perf_counter() - t0)/60:.2f} min", flush=True)


if __name__ == "__main__":
    main()
