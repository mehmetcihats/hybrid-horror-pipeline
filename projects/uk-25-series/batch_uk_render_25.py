"""
THE LANTERN SHADE — Horror 2 (V2.0 Clean) 3x Parallel NVENC Batch Renderer for 25 UK Episodes
Combines 10 pre-baked UK Gothic 3D Blender stage loops + organic UK 2D silhouettes with
cubic ease-out motion + dynamic per-phrase ASS Georgia serif subtitles + SFX-mixed British English
voiceover into 25 native 1080x1920 24 FPS MP4s! Resumable & polite-waits if TTS is finishing.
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
HDR_SCRIPT = os.path.join(BASE_DIR, "gen_uk_header.ps1")

os.makedirs(LOOPS_DIR, exist_ok=True)
os.makedirs(OUT_ROOT, exist_ok=True)
os.makedirs(PREV_ROOT, exist_ok=True)


def ease_out_x(x0: int, x1: int, dur_move: float) -> str:
    dx = x1 - x0
    return f"round({x0} + ({dx})*(1 - pow(max(0, 1 - t/{dur_move:.2f}), 3)))"


ACTOR_UK = {
    "uk_oak_frame":        ("0", "0", False, 0.0, 0.0),
    "uk_yew_frame":        ("0", "0", False, 0.0, 0.0),
    "uk_watchman_lantern": (ease_out_x(-90, 26, 2.2), "640", True, 0.05, 0.55),
    "uk_traveler_coat":    (ease_out_x(-130, 32, 2.5), "660", True, 0.10, 0.60),
    "uk_victorian_lady":   (ease_out_x(620, 510, 2.6), "640", True, 0.15, 0.70),
    "uk_hooded_monk":      (ease_out_x(210, 260, 3.0), "560", True, 0.40, 1.25),
    "uk_tall_shade":       (ease_out_x(205, 240, 3.2), "470", True, 0.45, 1.35),
    "uk_black_hound":      (ease_out_x(-220, 145, 2.8), "980", True, 0.35, 1.15),
    "uk_coach_phantom":    (ease_out_x(-340, 80, 3.8), "860", True, 0.25, 1.10),
}

WARM_STAGES = {"uk_churchyard_gate", "uk_old_abbey_nave", "uk_cottage_window", "uk_underground_crypt"}


def prebake_uk_loops():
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
    print("UK_STAGE_LOOPS_PREBAKED", flush=True)


def render_episode(ep_row: dict):
    slug = ep_row["slug"]
    ep_num = int(ep_row["episode_number"])
    story_path = ep_row["story_path"]
    ep_dir = os.path.dirname(story_path)
    work = os.path.join(ep_dir, "work")
    manifest_path = os.path.join(work, "timing_manifest_v2.json")
    final_mp4 = os.path.join(OUT_ROOT, f"{slug}.mp4")

    if os.path.exists(final_mp4) and os.path.getsize(final_mp4) > 2_000_000:
        print(f"[SKIP] {slug}.mp4 already rendered", flush=True)
        return

    waited = 0
    while not os.path.exists(manifest_path):
        time.sleep(3)
        waited += 3
        if waited > 1500:
            raise TimeoutError(f"Timed out waiting for {manifest_path}")

    t_ep0 = time.perf_counter()
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    ui_dir = os.path.join(work, "ui")
    shots_dir = os.path.join(work, "shots_v2")
    os.makedirs(shots_dir, exist_ok=True)
    subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", HDR_SCRIPT, "-StoryPath", story_path, "-OutDir", ui_dir],
        check=True, stdout=subprocess.DEVNULL,
    )
    header_png = os.path.join(ui_dir, "overlay_header.png")
    mist_png = os.path.join(ASSETS_2D, "mist_band.png")

    shot_files = []
    n_shots = len(manifest["shots"])

    for sh in manifest["shots"]:
        sid = int(sh["id"])
        loc = sh["location"]
        mood = sh["mood"]
        actor = sh.get("actor_2d", "none")
        dur = float(sh["duration"])
        beat = sh.get("beat", "")

        loop_mp4 = os.path.join(LOOPS_DIR, f"{loc}.mp4")
        shot_mp4 = os.path.join(shots_dir, f"shot_{sid:02d}.mp4")
        shot_files.append(shot_mp4)

        inputs = [
            "-stream_loop", "-1", "-i", loop_mp4,
            "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", mist_png,
            "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", header_png,
        ]
        next_idx = 3
        steps = [f"[0:v]trim=duration={dur:.3f},setpts=PTS-STARTPTS[base]"]
        cur = "base"

        if mood == "kelir_cold_tension" and loc in WARM_STAGES:
            steps.append(f"[{cur}]colorbalance=rs=-0.12:gs=-0.02:bs=0.16:rm=-0.08:bm=0.12,eq=brightness=-0.04:contrast=1.06[gr]")
            cur = "gr"
        elif mood == "kelir_amber_moon" and loc not in WARM_STAGES:
            steps.append(f"[{cur}]colorbalance=rs=0.12:gs=0.04:bs=-0.12:rm=0.08:bm=-0.08,eq=contrast=1.04[gr]")
            cur = "gr"

        if sid == 6 or beat == "Klimaks":
            steps.append(f"[{cur}]eq=brightness='max(-0.20, -0.022*t)':eval=frame[dim]")
            cur = "dim"

        actor_png = os.path.join(ASSETS_2D, f"{actor}.png")
        if actor != "none" and actor in ACTOR_UK and os.path.exists(actor_png):
            ax, ay, do_fade, fst, fdur = ACTOR_UK[actor]
            inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", actor_png]
            if do_fade:
                steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st={fst:.2f}:d={fdur:.2f}:alpha=1[act]")
                steps.append(f"[{cur}][act]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            else:
                steps.append(f"[{cur}][{next_idx}:v]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            cur = "w_act"
            next_idx += 1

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

    concat_txt = os.path.join(shots_dir, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for sf in shot_files:
            f.write(f"file '{sf.replace(chr(92), '/')}'\n")

    ass_escaped = manifest["ass_path"].replace("\\", "/").replace(":", "\\:")
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-i", manifest["audio_path"],
            "-vf", f"ass='{ass_escaped}'",
            "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", final_mp4,
        ],
        check=True,
    )

    hero_sh = manifest["shots"][5]
    ts = hero_sh["speech_start"] + 1.4
    prev_png = os.path.join(PREV_ROOT, f"{slug}.png")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", final_mp4, "-frames:v", "1", prev_png], check=True)

    shutil.rmtree(shots_dir, ignore_errors=True)
    dt = time.perf_counter() - t_ep0
    sz = os.path.getsize(final_mp4) / (1024 * 1024)
    print(f"[UK VIDEO OK] EP{ep_num:02d}/25 {slug}.mp4 | dur={manifest['total_duration']:.1f}s | render={dt:.1f}s | {sz:.1f}MB", flush=True)


def main():
    t0 = time.perf_counter()
    prebake_uk_loops()
    with open(os.path.join(BASE_DIR, "batch_index.json"), "r", encoding="utf-8") as f:
        idx = json.load(f)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = [pool.submit(render_episode, row) for row in idx["episodes"]]
        for fut in futs:
            fut.result()
    print(f"UK_ALL_25_VIDEOS_COMPLETE in {(time.perf_counter() - t0)/60:.2f} min", flush=True)


if __name__ == "__main__":
    main()
