"""
Batch Free Neural Indonesian TTS (Edge TTS id-ID-ArdiNeural) + East Java Ambience Mixer
Processes all 25 episodes in batch_index.json (resumable & retry-safe!).
"""
import asyncio
import json
import os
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


def probe_duration(path: str) -> float:
    res = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            path,
        ],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


async def synth_with_retry(text: str, voice: str, rate: str, pitch: str, out_mp3: str, retries: int = 3):
    for attempt in range(1, retries + 1):
        try:
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
            await comm.save(out_mp3)
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                return
        except Exception as e:
            if attempt == retries:
                raise
            print(f"  [retry {attempt}] {e}", flush=True)
            await asyncio.sleep(1.5 * attempt)


def build_ambience(total_dur: float, silence_window: tuple, seed: int, out_wav: str):
    SR = 48000
    N = int(SR * (total_dur + 1.0))
    t = np.linspace(0, total_dur + 1.0, N, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(seed)

    base_f = 52.0 + (seed % 7) * 1.5
    drone = (
        0.17 * np.sin(2 * np.pi * base_f * t)
        + 0.10 * np.sin(2 * np.pi * (base_f * 1.5) * t + 0.35 * np.sin(2 * np.pi * 0.17 * t))
        + 0.05 * np.sin(2 * np.pi * (base_f * 2.12) * t)
    )

    white = rng.normal(0, 1, N)
    k = np.ones(72) / 72.0
    wind = np.convolve(np.convolve(white, k, mode="same"), k, mode="same")
    wind /= np.max(np.abs(wind)) + 1e-9
    gust = 0.35 + 0.65 * (0.5 - 0.5 * np.cos(2 * np.pi * 0.14 * t))
    wind = 0.16 * wind * gust

    c_pulse = (np.sin(2 * np.pi * 3.8 * t) > 0.35).astype(np.float64)
    c_burst = (np.sin(2 * np.pi * 0.45 * t) > -0.1).astype(np.float64)
    crickets = 0.016 * c_pulse * c_burst * np.sin(2 * np.pi * 4150.0 * t)

    s0, s1 = silence_window
    env_silence = np.ones(N)
    if s1 > s0:
        drop = np.clip((t - (s0 - 0.35)) / 0.35, 0.0, 1.0)
        recover = np.clip((t - (s1 + 0.2)) / 2.2, 0.0, 1.0)
        env_silence = 1.0 - 0.88 * (drop * (1.0 - recover))

    beats = np.zeros(N)
    bt = s1 + 0.4
    while bt < total_dur - 4.0:
        for off in (0.0, 0.30):
            b = bt + off
            e = np.exp(-np.maximum(0, t - b) * 18.0) * (t >= b)
            beats += 0.20 * e * np.sin(2 * np.pi * 46.0 * np.maximum(0, t - b))
        bt += 1.35

    master = np.clip(t / 1.0, 0.0, 1.0) * np.clip((total_dur - t) / 1.2, 0.0, 1.0)
    left = ((drone + wind * 1.05 + crickets) * env_silence + beats) * master
    right = ((drone * 0.96 + wind * 0.95 + crickets * 0.85) * env_silence + beats) * master
    stereo = np.tanh(np.stack([left, right], axis=-1) * 1.1) * 0.82
    pcm = (stereo * 32767.0).astype(np.int16)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


async def process_episode(ep_row: dict, sem: asyncio.Semaphore):
    story_path = ep_row["story_path"]
    ep_dir = os.path.dirname(story_path)
    work = os.path.join(ep_dir, "work")
    manifest_path = os.path.join(work, "timing_manifest.json")
    final_mix = os.path.join(work, "audio", "final_mix.wav")

    if os.path.exists(manifest_path) and os.path.exists(final_mix) and os.path.getsize(final_mix) > 100000:
        print(f"[SKIP] EP{ep_row['episode_number']:02d} {ep_row['slug']} (audio cached)", flush=True)
        return

    with open(story_path, "r", encoding="utf-8") as f:
        story = json.load(f)

    tts_dir = os.path.join(work, "audio", "tts_shots")
    os.makedirs(tts_dir, exist_ok=True)

    # Synthesize all 8 shots of this episode concurrently (bounded by semaphore)
    async def fetch_shot(shot):
        sid = int(shot["id"])
        role = shot.get("role", "narrator")
        speaker = shot.get("speaker", "")
        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        if role == "dialogue":
            is_female = any(k in speaker.upper() for k in ("BU ", "ISTRI", "TARI", "PUTRI"))
            if is_female:
                voice, rate, pitch = "id-ID-GadisNeural", "-14%", "-4Hz"
            else:
                voice, rate, pitch = "id-ID-ArdiNeural", "-17%", "-15Hz"
        else:
            voice, rate, pitch = "id-ID-ArdiNeural", "-11%", "-6Hz"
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
        "total_duration": 0.0,
    }
    concat_inputs = []
    cursor = 0.0
    silence_window = (0.0, 0.0)

    for shot in story["shots"]:
        sid = int(shot["id"])
        role = shot.get("role", "narrator")
        speaker = shot.get("speaker", "")
        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        padded_wav = os.path.join(tts_dir, f"shot_{sid:02d}.wav")

        if role == "dialogue":
            is_female = any(k in speaker.upper() for k in ("BU ", "ISTRI", "TARI", "PUTRI"))
            fx = "highpass=f=110,treble=g=-2,aecho=0.8:0.7:40:0.14" if is_female else "highpass=f=85,lowshelf=g=4:f=180,treble=g=-2,aecho=0.8:0.7:45:0.16"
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
        if sid == 5:
            silence_window = (cursor + lead_in + speech_dur - 0.1, cursor + shot_dur + 0.6)

        manifest["shots"].append({
            "id": sid,
            "beat": shot["beat"],
            "location": shot["location"],
            "mood": shot["mood"],
            "actor_2d": shot["actor_2d"],
            "role": role,
            "speaker": speaker,
            "text": shot["text"],
            "start": round(cursor, 3),
            "end": round(cursor + shot_dur, 3),
            "duration": round(shot_dur, 3),
        })
        cursor += shot_dur

    manifest["total_duration"] = round(cursor, 3)

    list_txt = os.path.join(tts_dir, "concat.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in concat_inputs:
            f.write(f"file '{p.replace(chr(92), '/')}'\n")

    voice_master = os.path.join(work, "audio", "voice_master.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", list_txt,
            "-c:a", "pcm_s16le", voice_master,
        ],
        check=True,
    )

    amb_wav = os.path.join(work, "audio", "ambience.wav")
    build_ambience(manifest["total_duration"], silence_window, 1900 + int(story["episode_number"]), amb_wav)

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", voice_master,
            "-i", amb_wav,
            "-filter_complex", "[0:a]volume=1.15[v];[1:a]volume=0.30[a];[v][a]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "pcm_s16le", final_mix,
        ],
        check=True,
    )
    # Clean large intermediate wavs (keep raw mp3s & final_mix.wav)
    for tmp in (voice_master, amb_wav):
        if os.path.exists(tmp):
            os.remove(tmp)

    manifest["audio_path"] = final_mix
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"[DONE] EP{story['episode_number']:02d} {story['slug']} | dur={manifest['total_duration']:.1f}s", flush=True)


async def main():
    t0 = time.perf_counter()
    with open(os.path.join(BASE_DIR, "batch_index.json"), "r", encoding="utf-8") as f:
        idx = json.load(f)
    sem = asyncio.Semaphore(6)
    await asyncio.gather(*(process_episode(row, sem) for row in idx["episodes"]))
    print(f"BATCH_TTS_25_ALL_DONE in {time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
