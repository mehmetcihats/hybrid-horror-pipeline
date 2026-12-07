"""
Horror 3 Style-Driven NVENC Compositor + Automated QC Gate
Merges our ~50-65s RTX NVENC Hybrid C engine with lemo-opuscar's style-pack architecture
and post-render verification discipline:
  - Reads visual rules from skills/horror-3/styles/<slug>/style.json
  - Rock-steady 3D Blender EEVEE stage loops (zero zoompan jitter, zero particle clutter)
  - Subtle analytic lamp flicker on warm lit stages only
  - Cubic ease-out 2D silhouette entrances (supports both Indonesian Jatim & UK Gothic assets)
  - Single-pass NVENC + libass dynamic Georgia serif subtitles + AAC 256k +faststart
  - Automated QC Gate:
      1. Post-encode ebur128 loudness & true-peak check (auto re-encodes audio with lowered limiter if TP > -1.0 dBTP!)
      2. blackdetect check for accidental mid-video blank frames
      3. Cognitive subtitle read-time compliance check
      4. 2x2 Contact Sheet generator (contact_sheet_v3.png) for instant visual QA
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))


def load_style(style_arg: str) -> dict:
    path = style_arg if os.path.isfile(style_arg) else os.path.join(SKILL_DIR, "styles", style_arg, "style.json")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Horror 3 style not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ease_out_x(x0: int, x1: int, dur_move: float) -> str:
    dx = x1 - x0
    return f"round({x0} + ({dx})*(1 - pow(max(0, 1 - t/{dur_move:.2f}), 3)))"


# Unified cubic ease-out staging rules for both Indonesian (Jatim) and British (UK) 2D silhouettes
ACTOR_V3 = {
    # Indonesian (Gelap Gulita)
    "frame_kamboja_organik":   ("0", "0", False, 0.0, 0.0),
    "frame_kamboja":           ("0", "0", False, 0.0, 0.0),
    "frame_beringin":          ("0", "0", False, 0.0, 0.0),
    "char_mbah_lentera":       (ease_out_x(-90, 28, 2.2), "740", True, 0.05, 0.55),
    "char_warga_pemuda":       (ease_out_x(-140, 20, 2.6), "740", True, 0.10, 0.60),
    "char_sosok_kuluk_patih":  (ease_out_x(210, 270, 3.2), "520", True, 0.45, 1.35),
    "char_sosok_tinggi_gelap": ("260", "500", True, 0.45, 1.30),
    "char_perempuan_kebaya":   (ease_out_x(620, 540, 2.8), "740", True, 0.15, 0.70),
    "char_sosok_putih_kabut":  ("280", "560", True, 0.50, 1.40),
    # British / Gothic (The Lantern Shade)
    "uk_oak_frame":            ("0", "0", False, 0.0, 0.0),
    "uk_yew_frame":            ("0", "0", False, 0.0, 0.0),
    "uk_watchman_lantern":     (ease_out_x(-95, 25, 2.3), "720", True, 0.05, 0.55),
    "uk_traveler_coat":        (ease_out_x(-140, 22, 2.6), "720", True, 0.10, 0.60),
    "uk_victorian_lady":       (ease_out_x(620, 525, 2.8), "720", True, 0.15, 0.70),
    "uk_hooded_monk":          (ease_out_x(220, 275, 3.2), "540", True, 0.40, 1.35),
    "uk_tall_shade":           ("265", "500", True, 0.45, 1.30),
    "uk_black_hound":          (ease_out_x(130, 180, 2.6), "930", True, 0.35, 1.15),
    "uk_coach_phantom":        (ease_out_x(40, 150, 3.8), "860", True, 0.25, 1.00),
}


def measure_ebur128(mp4_path: str) -> dict:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", mp4_path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    txt = res.stderr
    # Grab the Summary block at the end
    summary = txt[txt.rfind("Summary:"):] if "Summary:" in txt else txt[-800:]
    m_i = re.search(r"I:\s*([-+]?\d+\.\d+)\s*LUFS", summary)
    m_lra = re.search(r"LRA:\s*([-+]?\d+\.\d+)\s*LU", summary)
    m_tp = re.search(r"Peak:\s*([-+]?\d+\.\d+)\s*dBFS", summary)
    return {
        "integrated_lufs": float(m_i.group(1)) if m_i else None,
        "lra_lu": float(m_lra.group(1)) if m_lra else None,
        "true_peak_dbtp": float(m_tp.group(1)) if m_tp else None,
    }


def detect_mid_black_frames(mp4_path: str, total_dur: float) -> list:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", mp4_path, "-vf", "blackdetect=d=0.8:pix_th=0.05", "-an", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    issues = []
    for m in re.finditer(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)", res.stderr):
        b0, b1, bd = float(m.group(1)), float(m.group(2)), float(m.group(3))
        # Ignore intentional opening/ending fades
        if b0 > 1.5 and b1 < (total_dur - 1.5):
            issues.append({"start": b0, "end": b1, "duration": bd})
    return issues


def check_subtitle_readtime(manifest: dict, min_sec: float) -> dict:
    short_phrases = []
    total = 0
    for sh in manifest["shots"]:
        for ph in sh["phrases"]:
            total += 1
            dur = round(ph["abs_end"] - ph["abs_start"], 3)
            if dur < (min_sec - 0.15):
                short_phrases.append({"shot": sh["id"], "text": ph["text"], "dur": dur})
    return {"total_phrases": total, "short_count": len(short_phrases), "short_phrases": short_phrases[:5], "ok": len(short_phrases) == 0}


def build_contact_sheet(mp4_path: str, manifest: dict, out_png: str, tmp_dir: str):
    """Extracts 4 key narrative shots (1, 3, 5, 8) and tiles them into a 2x2 QA contact sheet."""
    os.makedirs(tmp_dir, exist_ok=True)
    n = len(manifest["shots"])
    picks = sorted(set([0, min(2, n - 1), min(4, n - 1), n - 1]))
    while len(picks) < 4:
        picks.append(n - 1)
    picks = picks[:4]

    stills = []
    for k, idx in enumerate(picks):
        sh = manifest["shots"][idx]
        ts = min(sh["end"] - 0.6, sh["speech_start"] + 1.4)
        st_p = os.path.join(tmp_dir, f"cs_{k}.png")
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", mp4_path, "-frames:v", "1", st_p],
            check=True,
        )
        stills.append(st_p)

    # Tile 4 portrait frames (each scaled to 540x960) into a crisp 1080x1920 2x2 contact sheet
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", stills[0], "-i", stills[1], "-i", stills[2], "-i", stills[3],
            "-filter_complex",
            "[0:v]scale=540:960[s0];[1:v]scale=540:960[s1];[2:v]scale=540:960[s2];[3:v]scale=540:960[s3];"
            "[s0][s1][s2][s3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[sheet]",
            "-map", "[sheet]", "-frames:v", "1", out_png,
        ],
        check=True,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--work-dir", required=True)
    p.add_argument("--style", default="kelir-jawa")
    p.add_argument("--loops-dir", required=True)
    p.add_argument("--assets-dir", required=True)
    p.add_argument("--header-png", required=True)
    p.add_argument("--out-mp4", required=True)
    args = p.parse_args()

    t0 = time.perf_counter()
    style = load_style(args.style)
    vis = style["visual"]

    WORK = os.path.abspath(args.work_dir)
    LOOPS = os.path.abspath(args.loops_dir)
    ASSETS = os.path.abspath(args.assets_dir)
    SHOTS_DIR = os.path.join(WORK, "shots_v3")
    os.makedirs(SHOTS_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.out_mp4)), exist_ok=True)

    with open(os.path.join(WORK, "timing_manifest_v3.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)

    warm_stages = set(vis.get("warm_stages", []))
    cold_grade = vis.get("cold_grade", "")
    warm_grade = vis.get("warm_grade", "")
    base_grade = vis.get("base_grade", "")
    flicker_amp = float(vis.get("lamp_flicker_amp", 0.0))
    climax_dim = float(vis.get("climax_dim_rate", 0.024))
    mist_speed = int(vis.get("mist_speed", 28))
    mist_y = int(vis.get("mist_y", 1050))
    grain_s = int(vis.get("grain", 0))

    mist_png = os.path.join(ASSETS, "mist_band.png")
    shot_files = []
    n_shots = len(manifest["shots"])

    for sh in manifest["shots"]:
        sid = int(sh["id"])
        loc = sh["location"]
        mood = sh.get("mood", "")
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

        # Style-driven color polarity grading
        is_cold_mood = "cold" in mood or "tension" in mood
        is_warm_mood = "warm" in mood or "amber" in mood
        if is_cold_mood and loc in warm_stages and cold_grade:
            steps.append(f"[{cur}]{cold_grade}[gr]")
            cur = "gr"
        elif is_warm_mood and loc not in warm_stages and warm_grade:
            steps.append(f"[{cur}]{warm_grade}[gr]")
            cur = "gr"
        elif base_grade:
            steps.append(f"[{cur}]{base_grade}[gr]")
            cur = "gr"

        # Climax progressive dim OR subtle warm lamp flicker (never on cold exterior moonlight)
        if sid == 6 or beat in ("Klimaks", "Climax"):
            steps.append(f"[{cur}]eq=brightness='max(-0.20, -{climax_dim:.3f}*t)':eval=frame[dim]")
            cur = "dim"
        elif flicker_amp > 0.0 and (loc in warm_stages or is_warm_mood):
            steps.append(f"[{cur}]eq=brightness='{flicker_amp:.3f}*sin(7.3*t)*sin(3.1*t)':eval=frame[flk]")
            cur = "flk"

        actor_png = os.path.join(ASSETS, f"{actor}.png")
        if actor != "none" and actor in ACTOR_V3 and os.path.exists(actor_png):
            ax, ay, do_fade, fst, fdur = ACTOR_V3[actor]
            inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", actor_png]
            if do_fade:
                steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st={fst:.2f}:d={fdur:.2f}:alpha=1[act]")
                steps.append(f"[{cur}][act]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            else:
                steps.append(f"[{cur}][{next_idx}:v]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            cur = "w_act"
            next_idx += 1

        mist_expr = f"round(-900 + t*{mist_speed})" if (sid % 2 == 1) else f"round(-180 - t*{mist_speed})"
        steps.append(f"[{cur}][1:v]overlay=x='{mist_expr}':y={mist_y}:shortest=1[w_mist]")
        steps.append("[w_mist][2:v]overlay=0:0:shortest=1[ui]")

        tail = []
        if sid == 1:
            tail.append("fade=t=in:st=0:d=0.6")
        elif sid == n_shots:
            tail.append(f"fade=t=out:st={max(0.5, dur - 0.9):.2f}:d=0.9")
        if grain_s > 0:
            tail.append(f"noise=c0s={grain_s}:allf=t")
        tail.append("format=yuv420p")
        steps.append(f"[ui]{','.join(tail)}[vout]")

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

    concat_txt = os.path.join(SHOTS_DIR, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for sf in shot_files:
            f.write(f"file '{sf.replace(chr(92), '/')}'\n")

    ass_escaped = manifest["ass_path"].replace("\\", "/").replace(":", "\\:")
    tmp_out = args.out_mp4 + ".part.mp4"

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-i", manifest["audio_path"],
            "-vf", f"ass='{ass_escaped}'",
            "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19",
            "-c:a", "aac", "-b:a", "256k",
            "-movflags", "+faststart",
            "-shortest", tmp_out,
        ],
        check=True,
    )
    os.replace(tmp_out, args.out_mp4)
    shutil.rmtree(SHOTS_DIR, ignore_errors=True)

    # Automated QC Gate 1: Post-encode ebur128 check + auto true-peak guard re-mux (adapted from lemo-opuscar/mux.sh)
    loud = measure_ebur128(args.out_mp4)
    ceil_db = -1.6
    for _ in range(2):
        tp = loud.get("true_peak_dbtp")
        if tp is not None and tp > -1.0:
            ceil_db = round(ceil_db - (tp + 1.25), 2)
            ceil_lin = 10.0 ** (ceil_db / 20.0)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", args.out_mp4, "-i", manifest["audio_path"],
                    "-filter_complex", f"[1:a]aresample=192000,alimiter=limit={ceil_lin:.4f}:attack=10:release=200:level=disabled:latency=1,aresample=48000[a]",
                    "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", tmp_out,
                ],
                check=True,
            )
            os.replace(tmp_out, args.out_mp4)
            loud = measure_ebur128(args.out_mp4)
        else:
            break

    # Automated QC Gate 2 & 3: blackdetect + subtitle cognitive read-time
    black_issues = detect_mid_black_frames(args.out_mp4, manifest["total_duration"])
    readtime_qc = check_subtitle_readtime(manifest, float(style["subtitles"].get("min_phrase_sec", 0.70)))

    # Automated QC Gate 4: 2x2 Contact Sheet
    cs_path = os.path.join(WORK, "contact_sheet_v3.png")
    prev_tmp = os.path.join(WORK, "previews_v3_tmp")
    build_contact_sheet(args.out_mp4, manifest, cs_path, prev_tmp)
    shutil.rmtree(prev_tmp, ignore_errors=True)

    dt = time.perf_counter() - t0
    sz = os.path.getsize(args.out_mp4) / (1024 * 1024)
    i_val = loud.get("integrated_lufs")
    tp_val = loud.get("true_peak_dbtp")
    loud_ok = (i_val is not None and -15.5 <= i_val <= -12.5) and (tp_val is not None and tp_val <= -1.0)

    qc = {
        "style": style["slug"],
        "out_mp4": os.path.abspath(args.out_mp4),
        "duration_sec": manifest["total_duration"],
        "render_sec": round(dt, 2),
        "size_mb": round(sz, 2),
        "loudness": loud,
        "loudness_ok": loud_ok,
        "mid_black_frames": black_issues,
        "black_frames_ok": len(black_issues) == 0,
        "readtime": readtime_qc,
        "readtime_ok": readtime_qc["ok"],
        "contact_sheet": cs_path,
        "sfx_events_count": len(manifest["sfx_events"]),
        "silences_count": len(manifest["silence_windows"]),
    }
    qc_path = os.path.join(WORK, "qc_report.json")
    with open(qc_path, "w", encoding="utf-8") as f:
        json.dump(qc, f, indent=2)

    print(
        f"HORROR3_FINAL_MP4: {args.out_mp4} | style={style['slug']} | dur={manifest['total_duration']:.1f}s "
        f"| render={dt:.1f}s | {sz:.1f}MB | I={i_val} LUFS | TP={tp_val} dBTP "
        f"| QC={'PASS' if (loud_ok and len(black_issues)==0 and readtime_qc['ok']) else 'WARN'}",
        flush=True,
    )


if __name__ == "__main__":
    main()
