"""
Horror 2 (v2.1) Fast Chilling-Atmosphere Compositor
Upgrades V2 with 6 eerie, zero-jitter horror animations while staying ~1 min render time:
  1. Dual-direction floating warm/cold dust motes & incense ash in light beams
  2. Gravity-accelerated falling wet soil clod + micro-impact shake synced to Shot 5 (Pemicu) SFX
  3. Realistic dying-pelita double flicker + chilling near-blackout plunge on Shot 6 (Klimaks)
  4. Looming shadow presence (slow opacity materialize + subtle scale approach) on Shot 7 (Teror)
  5. Creeping dark peripheral tunnel-vision shadow vignette on tense beats
  6. Dark breath transitions (brief black dip) into Klimaks & Twist + cubic ease-out character glide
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
SHOTS_DIR = os.path.join(WORK, "shots_v21")
os.makedirs(SHOTS_DIR, exist_ok=True)
os.makedirs(os.path.dirname(os.path.abspath(args.out_mp4)), exist_ok=True)

with open(os.path.join(WORK, "timing_manifest_v2.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)


def ease_out_x(x0: int, x1: int, dur_move: float) -> str:
    dx = x1 - x0
    return f"round({x0} + ({dx})*(1 - pow(max(0, 1 - t/{dur_move:.2f}), 3)))"


ACTOR_V2 = {
    "frame_kamboja_organik":   ("0", "0", False, 0.0, 0.0),
    "char_mbah_lentera":       (ease_out_x(-95, 28, 2.2), "740", True, 0.05, 0.55),
    "char_warga_pemuda":       (ease_out_x(-145, 22, 2.6), "740", True, 0.10, 0.60),
    "char_sosok_kuluk_patih":  ("220", "510", True, 0.50, 1.85),
    "char_sosok_tinggi_gelap": ("260", "500", True, 0.45, 1.45),
    "char_perempuan_kebaya":   (ease_out_x(620, 540, 2.8), "740", True, 0.15, 0.70),
    "char_sosok_putih_kabut":  ("280", "560", True, 0.50, 1.50),
}

warm_stages = {"cungkup_makam_kabut", "dalam_cungkup_pusara", "pabrik_gula_lorong_tua", "teras_rumah_limasan"}
mist_png = os.path.join(ASSETS, "mist_band.png")
dust_warm_png = os.path.join(ASSETS, "fx_dust_motes_warm.png")
dust_cold_png = os.path.join(ASSETS, "fx_dust_motes_cold.png")
soil_clod_png = os.path.join(ASSETS, "fx_soil_clod.png")
tunnel_png = os.path.join(ASSETS, "fx_dark_tunnel.png")
lantern_halo_png = os.path.join(ASSETS, "fx_lantern_halo.png")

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

    dust_png = dust_warm_png if mood == "kelir_amber_moon" else dust_cold_png

    inputs = [
        "-stream_loop", "-1", "-i", loop_mp4,                                                 # 0: 3D stage
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", mist_png,                 # 1: mist
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", os.path.abspath(args.header_png),  # 2: header
        "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", dust_png,                 # 3: floating dust motes
    ]
    next_idx = 4
    steps = [f"[0:v]trim=duration={dur:.3f},setpts=PTS-STARTPTS[base]"]
    cur = "base"

    # Mood color grading
    if mood == "kelir_cold_tension" and loc in warm_stages:
        steps.append(f"[{cur}]colorbalance=rs=-0.12:gs=-0.02:bs=0.16:rm=-0.08:bm=0.12,eq=brightness=-0.04:contrast=1.07[gr]")
        cur = "gr"
    elif mood == "kelir_amber_moon" and loc not in warm_stages:
        steps.append(f"[{cur}]colorbalance=rs=0.12:gs=0.04:bs=-0.12:rm=0.08:bm=-0.08,eq=contrast=1.05[gr]")
        cur = "gr"

    # --- ANIMATION 1: Dying-Pelita Double Flicker + Chilling Darkness Plunge (Shot 6 / Klimaks) ---
    if sid == 6 or beat == "Klimaks":
        # Smooth dimming + eerie double lamp stutter at t~3.1s and t~5.4s + deep near-blackout!
        flicker_expr = (
            "max(-0.34, -0.022*t "
            "- 0.16*between(t,2.95,3.18) "
            "- 0.22*between(t,3.30,3.52) "
            "- 0.24*between(t,5.40,5.85) "
            "+ 0.03*sin(t*14)*between(t,2.8,6.2))"
        )
        steps.append(f"[{cur}]eq=brightness='{flicker_expr}':contrast=1.10:eval=frame[flick]")
        cur = "flick"

    # --- ANIMATION 2: Gravity-Accelerated Falling Wet Soil Clod (Shot 5 / Pemicu) ---
    if (sid == 5 or beat == "Pemicu") and os.path.exists(soil_clod_png):
        # Sync drop right at 52% of Shot 5 (matching soil_drop_thud.wav at 55%!)
        t_drop = round(dur * 0.49, 2)
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", soil_clod_png]
        # Gravity curve: y starts at 520 (above frame gap), falls swiftly to 1120 in 0.55s then vanishes on impact!
        y_fall = f"round(520 + 1950*pow(max(0, t-{t_drop:.2f}), 2))"
        steps.append(
            f"[{cur}][{next_idx}:v]overlay=x=420:y='{y_fall}':enable='between(t,{t_drop:.2f},{t_drop+0.58:.2f})':shortest=1[w_soil]"
        )
        cur = "w_soil"
        next_idx += 1
        # Subtle chilling darkness pulse + 2-frame shadow jolt right on impact!
        t_imp = t_drop + 0.56
        steps.append(
            f"[{cur}]eq=brightness='-0.18*between(t,{t_imp:.2f},{t_imp+0.18:.2f}) - 0.08*gt(t,{t_imp+0.18:.2f})':eval=frame[imp]"
        )
        cur = "imp"

    # --- ANIMATION 3: Organic Silhouette Actor + Cubic Ease-Out / Looming Shadow Approach ---
    actor_png = os.path.join(ASSETS, f"{actor}.png")
    if actor != "none" and actor in ACTOR_V2 and os.path.exists(actor_png):
        ax, ay, do_fade, fst, fdur = ACTOR_V2[actor]
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", actor_png]
        act_idx = next_idx
        next_idx += 1

        if actor in ("char_sosok_kuluk_patih", "char_sosok_tinggi_gelap") and (sid == 7 or beat == "Teror"):
            # Chilling Looming Approach: starts ghostly faint in fog, slowly materializes & glides closer
            # with eerie micro-breath vertical rise (purely smooth slow drift!)
            x_loom = ease_out_x(210, 225, dur * 0.85)
            y_loom = f"round(545 - 48*(1 - pow(max(0, 1 - t/{dur*0.85:.2f}), 2)))"
            steps.append(f"[{act_idx}:v]format=rgba,fade=t=in:st=0.45:d=2.2:alpha=1[act]")
            steps.append(f"[{cur}][act]overlay=x='{x_loom}':y='{y_loom}':shortest=1[w_act]")
            cur = "w_act"
        else:
            if do_fade:
                steps.append(f"[{act_idx}:v]format=rgba,fade=t=in:st={fst:.2f}:d={fdur:.2f}:alpha=1[act]")
                steps.append(f"[{cur}][act]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            else:
                steps.append(f"[{cur}][{act_idx}:v]overlay=x='{ax}':y='{ay}':shortest=1[w_act]")
            cur = "w_act"

            # Living warm lantern breathing halo tracked directly to Mbah Darso's lantern!
            if actor == "char_mbah_lentera" and os.path.exists(lantern_halo_png):
                inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", lantern_halo_png]
                lx_expr = ease_out_x(-95 + 310, 28 + 310, 2.2)
                ly_expr = "round(740 + 225 + 4*sin(t*3.2))"
                steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st=0.10:d=0.6:alpha=1[lhalo]")
                steps.append(f"[{cur}][lhalo]overlay=x='{lx_expr}':y='{ly_expr}':shortest=1[w_halo]")
                cur = "w_halo"
                next_idx += 1

    # --- ANIMATION 4: Floating Atmospheric Dust Motes / Incense Ash Rising Slowly ---
    # Slow upward drift (-42px/s) + gentle horizontal breeze sway
    steps.append(f"[{cur}][3:v]overlay=x='round(14*sin(t*0.45))':y='round(-220 - t*38)':shortest=1[w_dust]")
    cur = "w_dust"

    # --- ANIMATION 5: Calm Layered Mist + Creeping Peripheral Dark Tunnel Vignette ---
    mist_speed = 46 if beat in ("Teror", "Klimaks") else 28
    mist_expr = f"round(-900 + t*{mist_speed})" if (sid % 2 == 1) else f"round(-180 - t*{mist_speed})"
    steps.append(f"[{cur}][1:v]overlay=x='{mist_expr}':y=1040:shortest=1[w_mist]")
    cur = "w_mist"

    if beat in ("Larangan", "Pemicu", "Klimaks", "Teror") and os.path.exists(tunnel_png):
        inputs += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", tunnel_png]
        # Tunnel vision slowly tightens in over the first 2.5s of tense beats!
        steps.append(f"[{next_idx}:v]format=rgba,fade=t=in:st=0.2:d=2.4:alpha=1[tun]")
        steps.append(f"[{cur}][tun]overlay=0:0:shortest=1[w_tun]")
        cur = "w_tun"
        next_idx += 1

    # Header overlay
    steps.append(f"[{cur}][2:v]overlay=0:0:shortest=1[ui]")

    # --- ANIMATION 6: Dark Breath Cinematic Transitions on Key Horror Beats ---
    fades = []
    if sid == 1:
        fades.append("fade=t=in:st=0:d=0.75")
    elif beat in ("Klimaks", "Teror", "Twist"):
        fades.append("fade=t=in:st=0:d=0.35")
    if beat in ("Pemicu", "Teror"):
        fades.append(f"fade=t=out:st={max(0.5, dur - 0.35):.2f}:d=0.35")
    elif sid == n_shots:
        fades.append(f"fade=t=out:st={max(0.5, dur - 1.1):.2f}:d=1.1")

    fade_chain = (",".join(fades) + ",") if fades else ""
    steps.append(f"[ui]{fade_chain}format=yuv420p[vout]")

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

# Concat all 8 shots + burn dynamic per-phrase ASS Georgia serif subtitles + mux SFX-mixed audio!
concat_txt = os.path.join(SHOTS_DIR, "concat.txt")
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
        "-shortest", args.out_mp4,
    ],
    check=True,
)

shutil.rmtree(SHOTS_DIR, ignore_errors=True)
dt = time.perf_counter() - t0
sz = os.path.getsize(args.out_mp4) / (1024 * 1024)
print(f"HORROR2_V21_MP4: {args.out_mp4} | dur={manifest['total_duration']:.1f}s | render={dt:.1f}s | {sz:.1f}MB", flush=True)

# Extract 4 keyframe previews specifically highlighting the new chilling animations!
prev_dir = os.path.join(WORK, "previews_v21")
os.makedirs(prev_dir, exist_ok=True)
samples = [
    ("v21_shot03_mbah_lantern.png", manifest["shots"][2]["speech_start"] + 1.8),
    ("v21_shot05_soil_drop.png",    manifest["shots"][4]["start"] + manifest["shots"][4]["duration"] * 0.52),
    ("v21_shot06_pelita_dim.png",   manifest["shots"][5]["start"] + 3.40),
    ("v21_shot07_patih_loom.png",   manifest["shots"][6]["start"] + manifest["shots"][6]["duration"] * 0.65),
]
for fname, ts in samples:
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", args.out_mp4, "-frames:v", "1", os.path.join(prev_dir, fname)],
        check=True,
    )
print("HORROR2_V21_PREVIEWS_DONE", flush=True)
