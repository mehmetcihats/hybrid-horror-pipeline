"""
THE LANTERN SHADE — Batch British English Neural TTS + Dynamic 3-5 Word ASS Subtitles + Horror SFX
Uses en-GB-RyanNeural (narrator), en-GB-ThomasNeural (male elder), en-GB-SoniaNeural (female)
with bounded concurrency (Semaphore(4)) + retry-safe synthesis + audio-envelope phrase alignment
+ 6 beat-synced horror foley SFX per episode. Resumable across all 25 episodes!
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import time
import wave
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PYDEPS = os.path.join(REPO_ROOT, ".pydeps")
if os.path.isdir(PYDEPS) and PYDEPS not in sys.path:
    sys.path.insert(0, PYDEPS)

import edge_tts

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SFX_DIR = os.path.join(REPO_ROOT, "skills", "horror-2", "sfx")


def probe_duration(path: str) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    return f"{int(sec // 3600)}:{int((sec % 3600) // 60):02d}:{sec % 60.0:05.2f}"


def split_text_to_phrases(text: str, max_words: int = 5) -> list:
    raw_clauses = [c.strip() for c in re.split(r"(?<=[.,!?;:—])\s+|(?<=\.\.\.)\s+", text.strip()) if c.strip()]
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
    merged = []
    for p in phrases:
        if len(p.split()) == 1 and merged:
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


def align_phrases_to_audio(text: str, mp3_path: str, speech_dur: float, max_words: int = 5) -> list:
    chunks = split_text_to_phrases(text, max_words=max_words)
    if not chunks:
        return [{"text": text, "start": 0.0, "end": speech_dur}]
    res = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", mp3_path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True, check=True,
    )
    pcm = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    hop = 160
    n_frames = max(1, len(pcm) // hop)
    rms = np.array([np.sqrt(np.mean(pcm[i * hop:(i + 1) * hop] ** 2)) for i in range(n_frames)])

    weights = []
    for ch in chunks:
        w = max(4.0, float(len(re.sub(r"\s+", "", ch))))
        if ch.endswith("..."): w += 7.0
        elif ch.endswith((".", "!", "?")): w += 5.0
        elif ch.endswith((",", ";", ":", "—")): w += 3.0
        weights.append(w)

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
                end_t = max(cur_t + 0.42, min(speech_dur - 0.30, best_f * 0.02))
            else:
                end_t = est_t
        out.append({"text": ch, "start": round(cur_t, 3), "end": round(end_t, 3)})
        cur_t = end_t
    return out


async def synth_with_retry(text: str, voice: str, rate: str, pitch: str, out_mp3: str, retries: int = 5):
    for attempt in range(1, retries + 1):
        try:
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
            await comm.save(out_mp3)
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                return
        except Exception as e:
            if attempt == retries:
                raise
            await asyncio.sleep(2.0 * attempt)


def build_uk_ambience(total_dur: float, silence_window: tuple, seed: int, out_wav: str):
    """Eerie British moorland night wind + low gothic cello-like drone + distant silence drop."""
    SR = 48000
    N = int(SR * (total_dur + 1.0))
    t = np.linspace(0, total_dur + 1.0, N, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(seed)

    base_f = 55.0 + (seed % 5) * 1.8
    drone = (
        0.16 * np.sin(2 * np.pi * base_f * t)
        + 0.09 * np.sin(2 * np.pi * (base_f * 1.498) * t + 0.3 * np.sin(2 * np.pi * 0.16 * t))
        + 0.04 * np.sin(2 * np.pi * (base_f * 1.189) * t)  # eerie minor third dark British mood
    )
    white = rng.normal(0, 1, N)
    k = np.ones(68) / 68.0
    wind = np.convolve(np.convolve(white, k, mode="same"), k, mode="same")
    wind /= np.max(np.abs(wind)) + 1e-9
    wind = 0.17 * wind * (0.35 + 0.65 * (0.5 - 0.5 * np.cos(2 * np.pi * 0.13 * t)))

    s0, s1 = silence_window
    env_silence = np.ones(N)
    if s1 > s0:
        drop = np.clip((t - (s0 - 0.30)) / 0.30, 0.0, 1.0)
        recover = np.clip((t - (s1 + 0.25)) / 2.0, 0.0, 1.0)
        env_silence = 1.0 - 0.90 * (drop * (1.0 - recover))

    master = np.clip(t / 1.0, 0.0, 1.0) * np.clip((total_dur - t) / 1.2, 0.0, 1.0)
    left = ((drone + wind * 1.05) * env_silence) * master
    right = ((drone * 0.96 + wind * 0.95) * env_silence) * master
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
Style: Narrator,Georgia,54,&H00ECF3F6,&H00FFFFFF,&H00060505,&H96000000,0,0,0,0,100,100,1,0,1,2.5,2.5,2,90,90,390,1
Style: Dialogue,Georgia,54,&H0084D6F8,&H00FFFFFF,&H00060505,&H96000000,0,0,0,0,100,100,1,0,1,2.5,2.5,2,90,90,390,1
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


BEAT_SFX = {
    "Hook":        ("wind_gust_chill.wav", 0.10, 0.26),
    "Pelanggaran": ("door_creak.wav",      0.20, 0.38),
    "Pemicu":      ("soil_drop_thud.wav",  0.55, 0.60),
    "Klimaks":     ("deep_breath.wav",     0.42, 0.62),
    "Teror":       ("wet_footsteps.wav",   0.15, 0.45),
    "Twist":       ("distant_gong.wav",    0.72, 0.48),
}


async def process_episode(ep_row: dict, sem: asyncio.Semaphore):
    story_path = ep_row["story_path"]
    ep_dir = os.path.dirname(story_path)
    work = os.path.join(ep_dir, "work")
    manifest_path = os.path.join(work, "timing_manifest_v2.json")
    final_mix = os.path.join(work, "audio", "final_mix_v2.wav")
    ass_path = os.path.join(work, "subtitles_v2.ass")

    if os.path.exists(manifest_path) and os.path.exists(final_mix) and os.path.exists(ass_path) and os.path.getsize(final_mix) > 100000:
        print(f"[SKIP] UK EP{ep_row['episode_number']:02d} {ep_row['slug']} (cached)", flush=True)
        return

    with open(story_path, "r", encoding="utf-8") as f:
        story = json.load(f)

    tts_dir = os.path.join(work, "audio", "tts_shots")
    os.makedirs(tts_dir, exist_ok=True)

    async def fetch_shot(shot):
        sid = int(shot["id"])
        role = shot.get("role", "narrator")
        spk = shot.get("speaker", "").upper()
        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        if role == "dialogue":
            is_female = any(k in spk for k in ("MRS", "GRAN", "MARGARET", "SHEPHERDESS"))
            if is_female:
                voice, rate, pitch = "en-GB-SoniaNeural", "-12%", "-4Hz"
            else:
                voice, rate, pitch = "en-GB-ThomasNeural", "-15%", "-10Hz"
        else:
            voice, rate, pitch = "en-GB-RyanNeural", "-10%", "-6Hz"
        if not (os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 500):
            async with sem:
                await synth_with_retry(shot["text"], voice, rate, pitch, raw_mp3)

    await asyncio.gather(*(fetch_shot(sh) for sh in story["shots"]))

    manifest = {
        "episode_number": story["episode_number"],
        "slug": story["slug"],
        "title": story["title"],
        "region": story["region"],
        "shots": [],
        "sfx_events": [],
        "total_duration": 0.0,
    }
    concat_inputs = []
    cursor = 0.0
    silence_window = (0.0, 0.0)

    for shot in story["shots"]:
        sid = int(shot["id"])
        role = shot.get("role", "narrator")
        spk = shot.get("speaker", "")
        beat = shot.get("beat", "")
        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        padded_wav = os.path.join(tts_dir, f"shot_{sid:02d}.wav")

        if role == "dialogue":
            is_female = any(k in spk.upper() for k in ("MRS", "GRAN", "MARGARET", "SHEPHERDESS"))
            fx = "highpass=f=100,treble=g=-2,aecho=0.8:0.7:40:0.14" if is_female else "highpass=f=85,lowshelf=g=4:f=180,treble=g=-2,aecho=0.8:0.7:45:0.16"
        else:
            fx = "highpass=f=75,lowshelf=g=3:f=160,acompressor=threshold=-18dB:ratio=2.5"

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

        phrases = align_phrases_to_audio(shot["text"], raw_mp3, speech_dur, max_words=5)
        for ph in phrases:
            ph["abs_start"] = round(cursor + lead_in + ph["start"], 3)
            ph["abs_end"] = round(min(cursor + shot_dur - 0.05, cursor + lead_in + ph["end"]), 3)

        if sid == 5 or beat == "Pemicu":
            silence_window = (cursor + lead_in + speech_dur - 0.10, cursor + shot_dur + 0.60)

        if beat in BEAT_SFX:
            sfx_file, rel_pos, gain = BEAT_SFX[beat]
            sfx_path = os.path.join(SFX_DIR, sfx_file)
            if os.path.exists(sfx_path):
                manifest["sfx_events"].append({"file": sfx_path, "at_sec": round(cursor + shot_dur * rel_pos, 3), "gain": gain})

        manifest["shots"].append({
            "id": sid,
            "beat": beat,
            "location": shot["location"],
            "mood": shot["mood"],
            "actor_2d": shot.get("actor_2d", "none"),
            "role": role,
            "speaker": spk,
            "text": shot["text"],
            "start": round(cursor, 3),
            "end": round(cursor + shot_dur, 3),
            "speech_start": round(cursor + lead_in, 3),
            "duration": round(shot_dur, 3),
            "phrases": phrases,
        })
        cursor += shot_dur

    manifest["total_duration"] = round(cursor, 3)

    list_txt = os.path.join(tts_dir, "concat.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in concat_inputs:
            f.write(f"file '{p.replace(chr(92), '/')}'\n")
    voice_master = os.path.join(work, "audio", "voice_master.wav")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list_txt, "-c:a", "pcm_s16le", voice_master], check=True)

    amb_wav = os.path.join(work, "audio", "ambience.wav")
    build_uk_ambience(manifest["total_duration"], silence_window, 1600 + int(story["episode_number"]), amb_wav)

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
    for tmp in (voice_master, amb_wav):
        if os.path.exists(tmp): os.remove(tmp)

    write_ass_file(ass_path, manifest)
    manifest["audio_path"] = final_mix
    manifest["ass_path"] = ass_path
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"[UK TTS DONE] EP{story['episode_number']:02d}/25 {story['slug']} | dur={manifest['total_duration']:.1f}s", flush=True)


async def main():
    t0 = time.perf_counter()
    with open(os.path.join(BASE_DIR, "batch_index.json"), "r", encoding="utf-8") as f:
        idx = json.load(f)
    sem = asyncio.Semaphore(4)
    for row in idx["episodes"]:
        await process_episode(row, sem)
    print(f"UK_BATCH_TTS_25_ALL_DONE in {time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
