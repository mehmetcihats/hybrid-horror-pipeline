"""
Horror 2 TTS + Dynamic Per-Phrase ASS Subtitles + Beat-Synced Horror SFX Mixer
Uses Microsoft Edge Neural TTS native WordBoundary events (exact millisecond timestamps per word!)
to automatically chunk narration/dialogue into punchy 3-5 word cinematic Georgia serif phrases
with smooth fade transitions (\fad) — zero WhisperX model download needed!
Also mixes beat-synced horror SFX cues (door_creak, soil_drop_thud, deep_breath, wet_footsteps,
distant_gong) right onto exact narrative trigger beats!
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

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
PYDEPS = os.path.join(REPO_ROOT, ".pydeps")
if os.path.isdir(PYDEPS) and PYDEPS not in sys.path:
    sys.path.insert(0, PYDEPS)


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


def split_text_to_phrases(text: str, max_words: int = 5) -> list:
    """Split Indonesian narration naturally on clauses (.,!?;: and ...) into punchy 3-5 word chunks."""
    # First split on strong punctuation while keeping punctuation attached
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
            take = max_words if rem > max_words + 1 else (rem // 2 + rem % 2)
            phrases.append(" ".join(toks[i:i + take]))
            i += take
    # Merge tiny 1-word orphans cleanly
    merged = []
    for p in phrases:
        if len(p.split()) == 1 and merged:
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


def align_phrases_to_audio(text: str, mp3_path: str, speech_dur: float, max_words: int = 5) -> list:
    """Syllable-weighted phrase timing snapped to nearby low-energy pauses in the real audio waveform."""
    chunks = split_text_to_phrases(text, max_words=max_words)
    if not chunks:
        return [{"text": text, "start": 0.0, "end": speech_dur}]

    # Decode mono 8kHz waveform via ffmpeg to find natural pause dips
    res = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", mp3_path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True, check=True,
    )
    pcm = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    hop = 160  # 20ms frames
    n_frames = max(1, len(pcm) // hop)
    rms = np.array([np.sqrt(np.mean(pcm[i * hop:(i + 1) * hop] ** 2)) for i in range(n_frames)])

    # Weight each chunk by spoken length + punctuation pause bonus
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
            # Snap boundary within +/- 0.25s to the quietest 20ms frame (natural speech pause!)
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
    """Stream Edge TTS audio AND capture WordBoundary timestamps with retry fallback."""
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
    """Group word timestamps into natural 3-5 word cinematic phrases breaking on punctuation."""
    if not words:
        # Fallback if boundary metadata empty: split evenly by punctuation/words
        tokens = fallback_text.split()
        groups = [" ".join(tokens[i:i + max_words]) for i in range(0, len(tokens), max_words)]
        step = speech_dur / max(1, len(groups))
        return [{"text": g, "start": i * step, "end": (i + 1) * step} for i, g in enumerate(groups)]

    # Re-attach punctuation from original text roughly if Edge strips it
    phrases = []
    cur = []
    for w in words:
        cur.append(w)
        txt = w["text"]
        ends_clause = bool(re.search(r"[.,!?;:]$", txt))
        if len(cur) >= max_words or (ends_clause and len(cur) >= 2):
            phrases.append({
                "text": " ".join(x["text"] for x in cur),
                "start": cur[0]["start"],
                "end": cur[-1]["end"],
            })
            cur = []
    if cur:
        if len(cur) == 1 and phrases:
            phrases[-1]["text"] += " " + cur[0]["text"]
            phrases[-1]["end"] = cur[0]["end"]
        else:
            phrases.append({
                "text": " ".join(x["text"] for x in cur),
                "start": cur[0]["start"],
                "end": cur[-1]["end"],
            })
    # Extend phrase end slightly to next phrase start (prevents flicker gaps)
    for i in range(len(phrases) - 1):
        phrases[i]["end"] = max(phrases[i]["end"], phrases[i + 1]["start"] - 0.04)
    if phrases:
        phrases[-1]["end"] = max(phrases[-1]["end"] + 0.35, speech_dur)
    return phrases


def build_ambience(total_dur: float, silence_window: tuple, out_wav: str):
    SR = 48000
    N = int(SR * (total_dur + 1.0))
    t = np.linspace(0, total_dur + 1.0, N, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(1909)

    drone = (
        0.16 * np.sin(2 * np.pi * 55.0 * t)
        + 0.09 * np.sin(2 * np.pi * 82.4 * t + 0.35 * np.sin(2 * np.pi * 0.18 * t))
        + 0.04 * np.sin(2 * np.pi * 116.54 * t)
    )
    white = rng.normal(0, 1, N)
    k = np.ones(72) / 72.0
    wind = np.convolve(np.convolve(white, k, mode="same"), k, mode="same")
    wind /= np.max(np.abs(wind)) + 1e-9
    wind = 0.14 * wind * (0.35 + 0.65 * (0.5 - 0.5 * np.cos(2 * np.pi * 0.14 * t)))

    c_pulse = (np.sin(2 * np.pi * 3.8 * t) > 0.35).astype(np.float64)
    c_burst = (np.sin(2 * np.pi * 0.45 * t) > -0.1).astype(np.float64)
    crickets = 0.015 * c_pulse * c_burst * np.sin(2 * np.pi * 4150.0 * t)

    s0, s1 = silence_window
    env_silence = np.ones(N)
    if s1 > s0:
        drop = np.clip((t - (s0 - 0.30)) / 0.30, 0.0, 1.0)
        recover = np.clip((t - (s1 + 0.25)) / 2.0, 0.0, 1.0)
        env_silence = 1.0 - 0.92 * (drop * (1.0 - recover))

    master = np.clip(t / 1.0, 0.0, 1.0) * np.clip((total_dur - t) / 1.2, 0.0, 1.0)
    left = ((drone + wind * 1.05 + crickets) * env_silence) * master
    right = ((drone * 0.96 + wind * 0.95 + crickets * 0.85) * env_silence) * master
    stereo = np.tanh(np.stack([left, right], axis=-1) * 1.1) * 0.80
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())


def write_ass_file(ass_path: str, manifest: dict):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narrator,Georgia,56,&H00ECF3F6,&H00FFFFFF,&H00060505,&H96000000,0,0,0,0,100,100,1,0,1,2.5,2.5,2,90,90,390,1
Style: Dialogue,Georgia,56,&H0084D6F8,&H00FFFFFF,&H00060505,&H96000000,0,0,0,0,100,100,1,0,1,2.5,2.5,2,90,90,390,1
Style: Speaker,Georgia,32,&H0062B8E8,&H00FFFFFF,&H00060505,&H96000000,1,0,0,0,100,100,3,0,1,2.0,2.0,2,90,90,515,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header.strip()]
    for sh in manifest["shots"]:
        style = "Dialogue" if sh["role"] == "dialogue" else "Narrator"
        spk = sh.get("speaker", "").strip()
        if spk:
            lines.append(
                f"Dialogue: 1,{fmt_ass_time(sh['speech_start'])},{fmt_ass_time(sh['end'] - 0.15)},Speaker,,0,0,0,,{{\\fad(160,180)}}{spk}"
            )
        for ph in sh["phrases"]:
            txt = ph["text"].replace("\n", "\\N")
            lines.append(
                f"Dialogue: 2,{fmt_ass_time(ph['abs_start'])},{fmt_ass_time(ph['abs_end'])},{style},,0,0,0,,{{\\fad(140,120)}}{txt}"
            )
    with open(ass_path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lines) + "\n")


def run_all(args):
    with open(args.story, "r", encoding="utf-8") as f:
        story = json.load(f)

    work = os.path.abspath(args.work_dir)
    tts_dir = os.path.join(work, "audio", "tts_shots")
    os.makedirs(tts_dir, exist_ok=True)
    sfx_dir = os.path.abspath(args.sfx_dir)

    manifest = {
        "title": story["title"],
        "subtitle_tag": story.get("subtitle_tag", ""),
        "handle": story.get("handle", "@gelapgulitaw"),
        "shots": [],
        "sfx_events": [],
        "total_duration": 0.0,
    }
    concat_inputs = []
    cursor = 0.0
    silence_window = (0.0, 0.0)

    # Beat-to-SFX automatic mapping for authentic horror storytelling punch!
    BEAT_SFX = {
        "Hook":       ("wind_gust_chill.wav", 0.10, 0.28),
        "Pelanggaran":("door_creak.wav",      0.20, 0.42),
        "Pemicu":     ("soil_drop_thud.wav",  0.55, 0.72),
        "Klimaks":    ("deep_breath.wav",     0.42, 0.65),
        "Teror":      ("wet_footsteps.wav",   0.15, 0.48),
        "Twist":      ("distant_gong.wav",    0.72, 0.55),
    }

    for shot in story["shots"]:
        sid = int(shot["id"])
        role = shot.get("role", "narrator")
        speaker = shot.get("speaker", "")
        beat = shot.get("beat", "")
        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        padded_wav = os.path.join(tts_dir, f"shot_{sid:02d}.wav")

        if role == "dialogue":
            is_female = any(k in speaker.upper() for k in ("BU ", "ISTRI", "TARI", "PUTRI"))
            if is_female:
                voice, rate, pitch = "id-ID-GadisNeural", "-14%", "-4Hz"
                fx = "highpass=f=110,treble=g=-2,aecho=0.8:0.7:40:0.14"
            else:
                voice, rate, pitch = "id-ID-ArdiNeural", "-17%", "-15Hz"
                fx = "highpass=f=85,lowshelf=g=4:f=180,treble=g=-2,aecho=0.8:0.7:45:0.16"
        else:
            voice, rate, pitch = "id-ID-ArdiNeural", "-11%", "-6Hz"
            fx = "highpass=f=75,lowshelf=g=3:f=160,acompressor=threshold=-18dB:ratio=2.5"

        reuse_mp3 = os.path.join(args.reuse_tts_dir, f"shot_{sid:02d}_raw.mp3") if args.reuse_tts_dir else ""
        words = []
        if reuse_mp3 and os.path.exists(reuse_mp3) and os.path.getsize(reuse_mp3) > 500:
            raw_mp3 = reuse_mp3
            print(f"[H2 AUDIO {sid}/{len(story['shots'])}] Reusing cached TTS ({beat})...", flush=True)
        else:
            print(f"[H2 TTS {sid}/{len(story['shots'])}] {beat} ({role})...", flush=True)
            words = asyncio.run(synth_with_word_timestamps(shot["text"], voice, rate, pitch, raw_mp3))

        speech_dur = probe_duration(raw_mp3)
        lead_in = 0.45 if sid == 1 else 0.25
        pause_after = float(shot.get("pause_after_sec", 0.6))
        shot_dur = lead_in + speech_dur + pause_after

        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", raw_mp3,
                "-af", f"{fx},adelay={int(lead_in*1000)}|{int(lead_in*1000)},apad=pad_dur={pause_after},aformat=sample_rates=48000:channel_layouts=stereo",
                "-t", f"{shot_dur:.3f}",
                padded_wav,
            ],
            check=True,
        )
        concat_inputs.append(padded_wav)

        if words:
            phrases = chunk_words_to_phrases(words, shot["text"], speech_dur, max_words=5)
        else:
            phrases = align_phrases_to_audio(shot["text"], raw_mp3, speech_dur, max_words=5)
        for ph in phrases:
            ph["abs_start"] = round(cursor + lead_in + ph["start"], 3)
            ph["abs_end"] = round(min(cursor + shot_dur - 0.05, cursor + lead_in + ph["end"]), 3)

        if sid == 5 or beat == "Pemicu":
            silence_window = (cursor + lead_in + speech_dur - 0.10, cursor + shot_dur + 0.60)

        if beat in BEAT_SFX:
            sfx_file, rel_pos, gain = BEAT_SFX[beat]
            sfx_path = os.path.join(sfx_dir, sfx_file)
            if os.path.exists(sfx_path):
                manifest["sfx_events"].append({
                    "file": sfx_path,
                    "at_sec": round(cursor + shot_dur * rel_pos, 3),
                    "gain": gain,
                })

        manifest["shots"].append({
            "id": sid,
            "beat": beat,
            "location": shot["location"],
            "mood": shot["mood"],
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

    # Concat voices
    list_txt = os.path.join(tts_dir, "concat.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in concat_inputs:
            f.write(f"file '{p.replace(chr(92), '/')}'\n")
    voice_master = os.path.join(work, "audio", "voice_master.wav")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list_txt, "-c:a", "pcm_s16le", voice_master], check=True)

    # Build ambience & mix Voice + Ambience + all Beat-Synced Horror SFX!
    amb_wav = os.path.join(work, "audio", "ambience.wav")
    build_ambience(manifest["total_duration"], silence_window, amb_wav)

    final_mix = os.path.join(work, "audio", "final_mix_v2.wav")
    ff_in = ["-i", voice_master, "-i", amb_wav]
    fc = ["[0:a]volume=1.18[v0]", "[1:a]volume=0.28[a0]"]
    mix_labels = ["[v0]", "[a0]"]
    for i, ev in enumerate(manifest["sfx_events"]):
        idx = 2 + i
        ff_in += ["-i", ev["file"]]
        ms = int(ev["at_sec"] * 1000)
        fc.append(f"[{idx}:a]volume={ev['gain']},adelay={ms}|{ms}[s{i}]")
        mix_labels.append(f"[s{i}]")
    fc.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,alimiter=limit=0.95[out]")

    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *ff_in, "-filter_complex", ";".join(fc), "-map", "[out]", "-c:a", "pcm_s16le", final_mix],
        check=True,
    )

    ass_path = os.path.join(work, "subtitles_v2.ass")
    write_ass_file(ass_path, manifest)
    manifest["audio_path"] = final_mix
    manifest["ass_path"] = ass_path

    manifest_path = os.path.join(work, "timing_manifest_v2.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"HORROR2_AUDIO_ASS_DONE: {final_mix} | {ass_path} | dur={manifest['total_duration']:.2f}s | sfx={len(manifest['sfx_events'])}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--story", required=True)
    p.add_argument("--work-dir", required=True)
    p.add_argument("--sfx-dir", required=True)
    p.add_argument("--reuse-tts-dir", default="", help="Optional folder with existing shot_XX_raw.mp3 to reuse offline")
    args = p.parse_args()
    run_all(args)


if __name__ == "__main__":
    main()
