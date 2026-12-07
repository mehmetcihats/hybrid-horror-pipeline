"""
Horror 3 Director-Grade Audio, Subtitle & Word-Triggered EV Timeline Engine
Upgrades over Horror 2 (inspired by lemo-opuscar DIRECTOR.md, TECHNIQUE.md, and mux.sh):
  1. Style-pack driven (reads skills/horror-3/styles/<slug>/style.json)
  2. Cognitive Read-Time Subtitle Guardrail (enforces minimum hold times & zero flicker)
     + Dual export: burned-in .ass + clean sidecar subtitles_<lang>.srt
  3. Word-Triggered Stereo Foley (EV markers) scanning exact Edge TTS WordBoundary
     or waveform-aligned phrase windows for EN/ID horror trigger words + J-cut anticipation
     + stereo panning (-0.4..+0.4) + beat-based fallback
  4. Two Literal Horror Silences (hard-cut ambience before Trigger & before Twist)
  5. Sidechain Auto-Ducking (ambience smoothly ducks ~8-10 dB when narrator speaks)
  6. Broadcast Two-Pass Linear Loudnorm (-14 LUFS / TP -1.2 dBTP / LRA 11)
     + 192 kHz 4x oversampled true-peak limiter with latency compensation
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import wave
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
REPO_ROOT = os.path.abspath(os.path.join(SKILL_DIR, "..", ".."))
PYDEPS = os.path.join(REPO_ROOT, ".pydeps")
if os.path.isdir(PYDEPS) and PYDEPS not in sys.path:
    sys.path.insert(0, PYDEPS)

# Bilingual (ID + EN) word-triggered foley rules: (regex, sfx_wav, gain, stereo_pan, j_cut_lead_sec)
WORD_SFX_RULES = [
    (r"\b(pintu|gerbang|engsel|door|gate|hinge|creak|latch|porch)\b", "door_creak.wav", 0.44, -0.35, 0.15),
    (r"\b(ketuk|diketuk|mengetuk|knock|knocked|knocking|tap|tapped|rapped)\b", "wood_knock.wav", 0.64, 0.25, 0.05),
    (r"\b(langkah|berjalan|berlari|lari|footstep|footsteps|steps|ran|running|marched|walked)\b", "wet_footsteps.wav", 0.48, -0.30, 0.10),
    (r"\b(jatuh|tanah|gumpalan|debuk|thud|dropped|fell|mud|soil|earth|stone)\b", "soil_drop_thud.wav", 0.68, 0.15, 0.04),
    (r"\b(nafas|napas|bisik|berbisik|hembusan|breath|whisper|whispered|breathed|exhale|sigh)\b", "deep_breath.wav", 0.60, 0.30, 0.08),
    (r"\b(jantung|degup|sunyi|hening|senyap|heartbeat|silence|silent|still|froze|breathless)\b", "heartbeat_dread.wav", 0.58, 0.0, 0.05),
    (r"\b(lonceng|bell|tolled|toll|chime|abbey|church)\b", "church_bell.wav", 0.54, 0.0, 0.20),
    (r"\b(gong|gamelan|kentongan|klenengan|pusara|keris)\b", "distant_gong.wav", 0.54, 0.0, 0.18),
    (r"\b(lentera|pelita|lilin|api|korek|lantern|candle|lamp|flame|match|lit)\b", "lantern_ignite.wav", 0.38, 0.25, 0.08),
    (r"\b(angin|kabut|dingin|badai|wind|mist|fog|gale|moor|cold)\b", "wind_gust_chill.wav", 0.32, -0.25, 0.25),
    (r"\b(kertas|surat|buku|catatan|paper|letter|page|parchment|ledger)\b", "paper_rustle.wav", 0.40, -0.20, 0.05),
]


def load_style(style_arg: str) -> dict:
    if os.path.isfile(style_arg):
        path = style_arg
    else:
        path = os.path.join(SKILL_DIR, "styles", style_arg, "style.json")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Horror 3 style not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def probe_duration(path: str) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def fmt_srt_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    if ms >= 1000:
        s += 1
        ms -= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_text_to_phrases(text: str, max_words: int = 5) -> list:
    raw_clauses = [c.strip() for c in re.split(r"(?<=[.,!?;:])\s+|(?<=\.\.\.)\s+", text.strip()) if c.strip()]
    phrases = []
    for clause in raw_clauses:
        toks = clause.split()
        i = 0
        while i < len(toks):
            rem = len(toks) - i
            if rem <= max_words:
                phrases.append(" ".join(toks[i:]))
                break
            take = (rem // 2 + rem % 2) if rem <= max_words + 2 else max_words
            phrases.append(" ".join(toks[i:i + take]))
            i += take
    merged = []
    for p in phrases:
        w = p.split()
        if merged and (len(w) == 1 or (len(w) == 2 and len(p) <= 13 and len(merged[-1].split()) <= max_words)):
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


def align_phrases_to_audio(text: str, audio_path: str, speech_dur: float, max_words: int = 5) -> list:
    chunks = split_text_to_phrases(text, max_words=max_words)
    if not chunks:
        return [{"text": text, "start": 0.0, "end": speech_dur}]

    res = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", audio_path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True, check=True,
    )
    pcm = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    hop = 160
    n_frames = max(1, len(pcm) // hop)
    rms = np.array([np.sqrt(np.mean(pcm[i * hop:(i + 1) * hop] ** 2)) for i in range(n_frames)])

    weights = []
    for ch in chunks:
        base_w = max(4.0, float(len(re.sub(r"\s+", "", ch))))
        if ch.endswith("..."):
            base_w += 7.0
        elif ch.endswith((".", "!", "?")):
            base_w += 5.0
        elif ch.endswith((",", ";", ":")):
            base_w += 3.0
        weights.append(base_w)

    total_w = sum(weights)
    out = []
    cur_t = 0.0
    acc_w = 0.0
    for idx, (ch, w) in enumerate(zip(chunks, weights)):
        acc_w += w
        if idx == len(chunks) - 1:
            end_t = speech_dur
        else:
            est_t = speech_dur * (acc_w / total_w)
            f_lo = max(0, int((est_t - 0.25) / 0.02))
            f_hi = min(n_frames - 1, int((est_t + 0.25) / 0.02))
            if f_hi > f_lo:
                best_f = f_lo + int(np.argmin(rms[f_lo:f_hi + 1]))
                end_t = max(cur_t + 0.45, min(speech_dur - 0.35, best_f * 0.02))
            else:
                end_t = est_t
        out.append({"text": ch, "start": round(cur_t, 3), "end": round(end_t, 3)})
        cur_t = end_t
    return out


async def synth_with_word_timestamps(text: str, voice: str, rate: str, pitch: str, out_mp3: str, retries: int = 3):
    import edge_tts
    for attempt in range(1, retries + 1):
        try:
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
            words = []
            with open(out_mp3, "wb") as f:
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        f.write(chunk["data"])
                    elif ctype == "WordBoundary":
                        start_s = chunk["offset"] / 10_000_000.0
                        dur_s = chunk["duration"] / 10_000_000.0
                        words.append({"text": chunk["text"], "start": start_s, "end": start_s + dur_s})
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                return words
        except Exception as e:
            if attempt == retries:
                raise
            print(f"  [tts retry {attempt}] {e}", flush=True)
            await asyncio.sleep(1.5 * attempt)
    return []


def chunk_words_to_phrases(words: list, fallback_text: str, speech_dur: float, max_words: int = 5):
    if not words:
        tokens = fallback_text.split()
        groups = [" ".join(tokens[i:i + max_words]) for i in range(0, len(tokens), max_words)]
        step = speech_dur / max(1, len(groups))
        return [{"text": g, "start": i * step, "end": (i + 1) * step} for i, g in enumerate(groups)]

    phrases = []
    cur = []
    for w in words:
        cur.append(w)
        ends_clause = bool(re.search(r"[.,!?;:]$", w["text"]))
        if len(cur) >= max_words or (ends_clause and len(cur) >= 2):
            phrases.append({"text": " ".join(x["text"] for x in cur), "start": cur[0]["start"], "end": cur[-1]["end"]})
            cur = []
    if cur:
        if len(cur) == 1 and phrases:
            phrases[-1]["text"] += " " + cur[0]["text"]
            phrases[-1]["end"] = cur[0]["end"]
        else:
            phrases.append({"text": " ".join(x["text"] for x in cur), "start": cur[0]["start"], "end": cur[-1]["end"]})
    return phrases


def enforce_read_time_guardrail(phrases: list, speech_dur: float, shot_dur: float, lead_in: float, min_sec: float = 0.70):
    """Cognitive read-time guardrail (adapted from lemo-opuscar DIRECTOR.md §7):
    ensures zero flicker gaps and minimum legible hold per phrase without overlapping the next phrase."""
    if not phrases:
        return phrases
    max_local_end = max(speech_dur + 0.35, shot_dur - lead_in - 0.06)
    for i, ph in enumerate(phrases):
        min_need = max(min_sec, min(1.35, 0.38 + len(ph["text"]) * 0.028))
        if ph["end"] - ph["start"] < min_need:
            ph["end"] = ph["start"] + min_need
        if i < len(phrases) - 1:
            nxt = phrases[i + 1]
            # If current phrase is still shorter than min_sec and next phrase has slack, nudge boundary cleanly
            if ph["end"] > nxt["start"] - 0.03:
                needed_end = ph["start"] + min_sec
                nxt_dur = nxt["end"] - nxt["start"]
                if needed_end > nxt["start"] - 0.03 and nxt_dur > (min_sec + 0.35):
                    shift = min(needed_end - (nxt["start"] - 0.03), nxt_dur - (min_sec + 0.15))
                    if shift > 0:
                        nxt["start"] = round(nxt["start"] + shift, 3)
                ph["end"] = max(ph["start"] + 0.45, round(nxt["start"] - 0.03, 3))
            elif nxt["start"] - ph["end"] < 0.25:
                ph["end"] = round(nxt["start"] - 0.03, 3)
        else:
            ph["end"] = min(max_local_end, max(ph["end"] + 0.30, speech_dur + 0.15))
    return phrases


def detect_word_sfx_events(phrases: list, words: list, cursor: float, lead_in: float, sfx_dir: str, style_slug: str) -> list:
    """Scan spoken words/phrases for narrative foley triggers (EV markers) with J-cut anticipation."""
    found = []
    used_files = set()
    # Prefer exact WordBoundary items if available, else scan phrases
    items = words if words else phrases
    for item in items:
        txt = item["text"]
        for pattern, wav_name, gain, pan, j_lead in WORD_SFX_RULES:
            if wav_name in used_files:
                continue
            if re.search(pattern, txt, flags=re.IGNORECASE):
                # Prefer church_bell over distant_gong for gothic/shadowbox and vice-versa
                if wav_name == "church_bell.wav" and style_slug == "kelir-jawa":
                    wav_name = "distant_gong.wav"
                elif wav_name == "distant_gong.wav" and style_slug == "lantern-gothic":
                    wav_name = "church_bell.wav"
                full_p = os.path.join(sfx_dir, wav_name)
                if os.path.exists(full_p):
                    at_sec = max(0.05, cursor + lead_in + float(item["start"]) - j_lead)
                    found.append({
                        "file": full_p,
                        "wav": wav_name,
                        "at_sec": round(at_sec, 3),
                        "gain": gain,
                        "pan": pan,
                        "trigger": f"word:{txt.strip()}",
                    })
                    used_files.add(wav_name)
                    break
        if len(found) >= 2:  # max 2 word-triggered foley hits per shot to keep mix clean
            break
    return found


def build_ambience_v3(total_dur: float, silence_windows: list, amb_cfg: dict, out_wav: str):
    """Builds cultural horror ambience bed with TWO literal horror silences (DIRECTOR.md §2)."""
    SR = 48000
    N = int(SR * (total_dur + 1.0))
    t = np.linspace(0, total_dur + 1.0, N, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(3031)

    f1, f2, f3 = amb_cfg.get("drone_hz", [55.0, 82.4, 116.54])
    drone = (
        0.16 * np.sin(2 * np.pi * f1 * t)
        + 0.09 * np.sin(2 * np.pi * f2 * t + 0.35 * np.sin(2 * np.pi * 0.16 * t))
        + 0.04 * np.sin(2 * np.pi * f3 * t)
    )
    white = rng.normal(0, 1, N)
    k = np.ones(72) / 72.0
    wind = np.convolve(np.convolve(white, k, mode="same"), k, mode="same")
    wind /= np.max(np.abs(wind)) + 1e-9
    wind = float(amb_cfg.get("wind_gain", 0.14)) * wind * (0.35 + 0.65 * (0.5 - 0.5 * np.cos(2 * np.pi * 0.13 * t)))

    crick_g = float(amb_cfg.get("crickets_gain", 0.0))
    if crick_g > 0.0:
        c_pulse = (np.sin(2 * np.pi * 3.8 * t) > 0.35).astype(np.float64)
        c_burst = (np.sin(2 * np.pi * 0.45 * t) > -0.1).astype(np.float64)
        crickets = crick_g * c_pulse * c_burst * np.sin(2 * np.pi * 4150.0 * t)
    else:
        crickets = 0.0

    # Apply TWO literal horror silences (hard-cut fade down to -30 dB, then slow recovery)
    env_silence = np.ones(N)
    for (s0, s1) in silence_windows:
        if s1 > s0:
            drop = np.clip((t - (s0 - 0.12)) / 0.12, 0.0, 1.0)
            recover = np.clip((t - (s1 + 0.15)) / 1.4, 0.0, 1.0)
            env_silence *= (1.0 - 0.96 * (drop * (1.0 - recover)))

    master = np.clip(t / 1.0, 0.0, 1.0) * np.clip((total_dur - t) / 1.2, 0.0, 1.0)
    left = ((drone + wind * 1.06 + crickets) * env_silence) * master
    right = ((drone * 0.95 + wind * 0.94 + crickets * 0.85) * env_silence) * master
    stereo = np.tanh(np.stack([left, right], axis=-1) * 1.1) * 0.82
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())


def two_pass_loudnorm_master(raw_mix_wav: str, out_master_wav: str, target_i: float = -14.0, target_tp: float = -1.2, target_lra: float = 11.0) -> dict:
    """Broadcast two-pass linear loudnorm + 192 kHz oversampled true-peak limiter (adapted from lemo-opuscar/mux.sh)."""
    pass1 = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-nostats", "-i", raw_mix_wav,
            "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    # Extract JSON block from stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", pass1.stderr, flags=re.DOTALL)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm pass-1 stats:\n{pass1.stderr[-500:]}")
    stats = json.loads(m.group(0))

    # Ceiling -1.5 dBFS at 192 kHz oversampling with look-ahead latency compensation (keeps frame sync exact!)
    ceil_lin = 10.0 ** (-1.5 / 20.0)
    ln_filter = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"
        f":measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}:linear=true"
        f",aresample=192000,alimiter=limit={ceil_lin:.4f}:attack=10:release=200:level=disabled:latency=1,aresample=48000"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", raw_mix_wav, "-af", ln_filter, "-c:a", "pcm_s16le", out_master_wav],
        check=True,
    )
    return stats


def write_ass_and_srt(ass_path: str, srt_path: str, manifest: dict, sub_cfg: dict):
    font = sub_cfg.get("font", "Georgia")
    sz = int(sub_cfg.get("size", 56))
    sp_sz = int(sub_cfg.get("speaker_size", 32))
    c_nar = sub_cfg.get("narrator_ass_color", "&H00ECF3F6")
    c_dia = sub_cfg.get("dialogue_ass_color", "&H0084D6F8")
    c_spk = sub_cfg.get("speaker_ass_color", "&H0062B8E8")
    mv = int(sub_cfg.get("margin_v", 390))
    sp_mv = int(sub_cfg.get("speaker_margin_v", 515))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narrator,{font},{sz},{c_nar},&H00FFFFFF,&H00060505,&H96000000,0,0,0,0,100,100,1,0,1,2.5,2.5,2,90,90,{mv},1
Style: Dialogue,{font},{sz},{c_dia},&H00FFFFFF,&H00060505,&H96000000,0,0,0,0,100,100,1,0,1,2.5,2.5,2,90,90,{mv},1
Style: Speaker,{font},{sp_sz},{c_spk},&H00FFFFFF,&H00060505,&H96000000,1,0,0,0,100,100,3,0,1,2.0,2.0,2,90,90,{sp_mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_lines = [header.strip()]
    srt_blocks = []
    srt_idx = 1

    for sh in manifest["shots"]:
        style = "Dialogue" if sh["role"] == "dialogue" else "Narrator"
        spk = sh.get("speaker", "").strip()
        if spk:
            ass_lines.append(
                f"Dialogue: 1,{fmt_ass_time(sh['speech_start'])},{fmt_ass_time(sh['end'] - 0.15)},Speaker,,0,0,0,,{{\\fad(160,180)}}{spk}"
            )
        for ph in sh["phrases"]:
            txt = ph["text"].replace("\n", "\\N")
            ass_lines.append(
                f"Dialogue: 2,{fmt_ass_time(ph['abs_start'])},{fmt_ass_time(ph['abs_end'])},{style},,0,0,0,,{{\\fad(140,120)}}{txt}"
            )
            srt_text = f"{spk}: {ph['text']}" if spk and ph is sh["phrases"][0] else ph["text"]
            srt_blocks.append(f"{srt_idx}\n{fmt_srt_time(ph['abs_start'])} --> {fmt_srt_time(ph['abs_end'])}\n{srt_text}\n")
            srt_idx += 1

    with open(ass_path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(ass_lines) + "\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_blocks))


def run_all(args):
    style = load_style(args.style)
    with open(args.story, "r", encoding="utf-8") as f:
        story = json.load(f)

    work = os.path.abspath(args.work_dir)
    tts_dir = os.path.join(work, "audio", "tts_shots")
    os.makedirs(tts_dir, exist_ok=True)
    sfx_dir = os.path.abspath(args.sfx_dir)

    sub_cfg = style["subtitles"]
    voices_cfg = style["voices"]
    female_kws = [k.upper() for k in style.get("female_speaker_keywords", [])]
    beat_fallback = style.get("beat_sfx_fallback", {})

    manifest = {
        "pipeline": "horror-3",
        "style": style["slug"],
        "language": style.get("language", "en"),
        "title": story["title"],
        "subtitle_tag": story.get("subtitle_tag", ""),
        "handle": story.get("handle", "@lanternshade"),
        "shots": [],
        "sfx_events": [],
        "silence_windows": [],
        "total_duration": 0.0,
    }

    concat_inputs = []
    cursor = 0.0
    n_shots = len(story["shots"])
    silence_windows = []

    for shot in story["shots"]:
        sid = int(shot["id"])
        role = shot.get("role", "narrator")
        speaker = shot.get("speaker", "")
        beat = shot.get("beat", "")
        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        padded_wav = os.path.join(tts_dir, f"shot_{sid:02d}.wav")

        if role == "dialogue":
            is_female = any(k in speaker.upper() for k in female_kws)
            vcfg = voices_cfg["dialogue_female"] if is_female else voices_cfg["dialogue_male"]
        else:
            vcfg = voices_cfg["narrator"]

        reuse_mp3 = os.path.join(args.reuse_tts_dir, f"shot_{sid:02d}_raw.mp3") if args.reuse_tts_dir else ""
        words = []
        if reuse_mp3 and os.path.exists(reuse_mp3) and os.path.getsize(reuse_mp3) > 500:
            raw_mp3 = reuse_mp3
            print(f"[H3 AUDIO {sid}/{n_shots}] Reusing cached TTS ({beat})...", flush=True)
        elif os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 500 and args.resume:
            print(f"[H3 AUDIO {sid}/{n_shots}] Resuming existing TTS ({beat})...", flush=True)
        else:
            print(f"[H3 TTS {sid}/{n_shots}] {beat} ({vcfg['voice']})...", flush=True)
            words = asyncio.run(synth_with_word_timestamps(shot["text"], vcfg["voice"], vcfg["rate"], vcfg["pitch"], raw_mp3))

        speech_dur = probe_duration(raw_mp3)
        lead_in = 0.45 if sid == 1 else 0.25
        pause_after = float(shot.get("pause_after_sec", 0.65))
        shot_dur = lead_in + speech_dur + pause_after

        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", raw_mp3,
                "-af", f"{vcfg['fx']},adelay={int(lead_in*1000)}|{int(lead_in*1000)},apad=pad_dur={pause_after},aformat=sample_rates=48000:channel_layouts=stereo",
                "-t", f"{shot_dur:.3f}",
                padded_wav,
            ],
            check=True,
        )
        concat_inputs.append(padded_wav)

        max_w = int(sub_cfg.get("max_words", 5))
        min_s = float(sub_cfg.get("min_phrase_sec", 0.70))
        if words:
            phrases = chunk_words_to_phrases(words, shot["text"], speech_dur, max_words=max_w)
        else:
            phrases = align_phrases_to_audio(shot["text"], raw_mp3, speech_dur, max_words=max_w)
        phrases = enforce_read_time_guardrail(phrases, speech_dur, shot_dur, lead_in, min_sec=min_s)

        for ph in phrases:
            ph["abs_start"] = round(cursor + lead_in + ph["start"], 3)
            ph["abs_end"] = round(min(cursor + shot_dur - 0.04, cursor + lead_in + ph["end"]), 3)

        # Two literal horror silences: before Trigger (Shot 5) and right before Twist punchline (final shot)
        if sid == 5 or beat in ("Pemicu", "Trigger"):
            silence_windows.append((round(cursor + lead_in + speech_dur * 0.72, 3), round(cursor + shot_dur + 0.55, 3)))
        elif sid == n_shots or beat == "Twist":
            silence_windows.append((round(cursor + 0.15, 3), round(cursor + lead_in + speech_dur * 0.48, 3)))

        # Word-triggered EV foley first; fallback to beat-based cue if no keyword matched
        word_evs = detect_word_sfx_events(phrases, words, cursor, lead_in, sfx_dir, style["slug"])
        if word_evs:
            manifest["sfx_events"].extend(word_evs)
        elif beat in beat_fallback:
            sfx_file, rel_pos, gain, pan = beat_fallback[beat]
            sfx_path = os.path.join(sfx_dir, sfx_file)
            if os.path.exists(sfx_path):
                manifest["sfx_events"].append({
                    "file": sfx_path,
                    "wav": sfx_file,
                    "at_sec": round(max(0.05, cursor + shot_dur * rel_pos), 3),
                    "gain": gain,
                    "pan": pan,
                    "trigger": f"beat:{beat}",
                })

        manifest["shots"].append({
            "id": sid,
            "beat": beat,
            "location": shot["location"],
            "mood": shot.get("mood", ""),
            "actor_2d": shot.get("actor_2d", "none"),
            "role": role,
            "speaker": speaker,
            "text": shot["text"],
            "start": round(cursor, 3),
            "end": round(cursor + shot_dur, 3),
            "speech_start": round(cursor + lead_in, 3),
            "duration": round(shot_dur, 3),
            "phrases": phrases,
        })
        cursor += shot_dur

    manifest["total_duration"] = round(cursor, 3)
    manifest["silence_windows"] = silence_windows

    # Concat voices into voice_master.wav
    list_txt = os.path.join(tts_dir, "concat.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in concat_inputs:
            f.write(f"file '{p.replace(chr(92), '/')}'\n")
    voice_master = os.path.join(work, "audio", "voice_master.wav")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list_txt, "-c:a", "pcm_s16le", voice_master], check=True)

    # Build style ambience with 2 literal horror silences
    amb_cfg = style["ambience"]
    amb_wav = os.path.join(work, "audio", "ambience_v3.wav")
    build_ambience_v3(manifest["total_duration"], silence_windows, amb_cfg, amb_wav)

    # Sidechain auto-ducking: ambience ducks ~8-10 dB when voice speaks, swells back during pauses!
    raw_mix = os.path.join(work, "audio", "raw_mix_v3.wav")
    ff_in = ["-i", voice_master, "-i", amb_wav]
    duck_thr = float(amb_cfg.get("duck_threshold", 0.03))
    duck_rat = float(amb_cfg.get("duck_ratio", 5.0))
    bed_gain = float(amb_cfg.get("bed_gain", 0.34))

    fc = [
        "[0:a]asplit=2[v_mix][v_sc]",
        f"[1:a]volume={bed_gain}[a_pre]",
        f"[a_pre][v_sc]sidechaincompress=threshold={duck_thr}:ratio={duck_rat}:attack=25:release=420:makeup=1[a_duck]",
    ]
    mix_labels = ["[v_mix]", "[a_duck]"]

    # Add stereo-panned word-triggered & beat SFX (EV markers)
    for i, ev in enumerate(manifest["sfx_events"]):
        idx = 2 + i
        ff_in += ["-i", ev["file"]]
        ms = int(ev["at_sec"] * 1000)
        pan = max(-0.85, min(0.85, float(ev.get("pan", 0.0))))
        g_l = round(ev["gain"] * (1.0 - pan) * 0.707, 4)
        g_r = round(ev["gain"] * (1.0 + pan) * 0.707, 4)
        fc.append(f"[{idx}:a]pan=stereo|c0={g_l}*c0|c1={g_r}*c1,adelay={ms}|{ms}[s{i}]")
        mix_labels.append(f"[s{i}]")

    fc.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[out]")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *ff_in, "-filter_complex", ";".join(fc), "-map", "[out]", "-c:a", "pcm_s16le", raw_mix],
        check=True,
    )

    # Broadcast Two-Pass Linear Loudnorm (-14 LUFS / TP -1.2 dBTP) + 192kHz oversampled true-peak limiter!
    final_master = os.path.join(work, "audio", "final_mix_v3.wav")
    ln_stats = two_pass_loudnorm_master(raw_mix, final_master)

    lang = style.get("language", "en")
    ass_path = os.path.join(work, "subtitles_v3.ass")
    srt_path = os.path.join(work, f"subtitles_{lang}.srt")
    write_ass_and_srt(ass_path, srt_path, manifest, sub_cfg)

    manifest["audio_path"] = final_master
    manifest["ass_path"] = ass_path
    manifest["srt_path"] = srt_path
    manifest["loudnorm_pass1"] = ln_stats

    manifest_path = os.path.join(work, "timing_manifest_v3.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(
        f"HORROR3_AUDIO_DONE: style={style['slug']} | dur={manifest['total_duration']:.2f}s "
        f"| ev_sfx={len(manifest['sfx_events'])} | silences={len(silence_windows)} "
        f"| raw_i={ln_stats['input_i']} LUFS -> mastered -14 LUFS",
        flush=True,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--story", required=True)
    p.add_argument("--work-dir", required=True)
    p.add_argument("--style", default="kelir-jawa", help="Style slug under skills/horror-3/styles/ or path to style.json")
    p.add_argument("--sfx-dir", default=os.path.join(SKILL_DIR, "sfx"))
    p.add_argument("--reuse-tts-dir", default="", help="Optional existing tts_shots folder to run completely offline")
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    run_all(args)


if __name__ == "__main__":
    main()
