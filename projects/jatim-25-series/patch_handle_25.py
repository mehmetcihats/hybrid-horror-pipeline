"""
Ultra-fast surgical watermark patcher for all 25 Gelap Gulita MP4 videos.
Overlays feathered dark cover + 'GELAP GULITA · @gelapgulitaw' using 3 parallel NVENC workers
with audio stream copy (-c:a copy). Supports --only-first for visual QA before full batch.
"""
from concurrent.futures import ThreadPoolExecutor
import glob
import os
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE, "output")
PREV_DIR = os.path.join(OUT_DIR, "previews")
PATCH_PNG = os.path.join(BASE, "brand", "patch_handle_gelapgulitaw.png")
DONE_MARKER_DIR = os.path.join(BASE, "brand", "patched_v2_markers")
os.makedirs(DONE_MARKER_DIR, exist_ok=True)


def probe_video_dur(path: str) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def patch_one(mp4_path: str):
    name = os.path.basename(mp4_path)
    marker = os.path.join(DONE_MARKER_DIR, f"{name}.ok")
    if os.path.exists(marker):
        print(f"[SKIP] {name} already patched", flush=True)
        return

    t0 = time.perf_counter()
    orig_vdur = probe_video_dur(mp4_path)
    tmp_out = mp4_path + ".patching.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", mp4_path,
            "-i", PATCH_PNG,
            "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p[v]",
            "-map", "[v]", "-map", "0:a",
            "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19",
            "-c:a", "copy",
            tmp_out,
        ],
        check=True,
    )
    new_vdur = probe_video_dur(tmp_out)
    new_sz = os.path.getsize(tmp_out)
    if abs(new_vdur - orig_vdur) > 1.5 or new_sz < 8_000_000:
        os.remove(tmp_out)
        raise RuntimeError(f"Safety check failed for {name}: orig={orig_vdur:.1f}s new={new_vdur:.1f}s sz={new_sz}")
    os.replace(tmp_out, mp4_path)

    # Refresh preview thumbnail too
    prev_png = os.path.join(PREV_DIR, os.path.splitext(name)[0] + ".png")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "55", "-i", mp4_path, "-frames:v", "1", prev_png],
        check=True,
    )

    with open(marker, "w", encoding="utf-8") as f:
        f.write("ok")
    print(f"[PATCHED] {name} | vdur={new_vdur:.1f}s | {new_sz/(1024*1024):.1f}MB in {time.perf_counter() - t0:.1f}s", flush=True)


def main():
    t0 = time.perf_counter()
    mp4s = sorted(glob.glob(os.path.join(OUT_DIR, "ep*.mp4")))
    if "--only-ep" in sys.argv:
        idx = sys.argv.index("--only-ep")
        prefix = sys.argv[idx + 1]
        for p in mp4s:
            if os.path.basename(p).startswith(prefix):
                patch_one(p)
        return
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = [pool.submit(patch_one, p) for p in mp4s]
        for fut in futs:
            fut.result()
    print(f"ALL_25_PATCHED_OK in {time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
