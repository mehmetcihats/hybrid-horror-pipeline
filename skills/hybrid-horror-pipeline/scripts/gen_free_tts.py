"""
Free Neural Indonesian TTS (Microsoft Edge TTS: id-ID-ArdiNeural) + Horror Soundscape Mixer
Generates separate voiced shots with distinct Narrator vs Mbah Darso pacing/pitch/EQ,
inserts exact dramatic silence pauses (pause_after_sec), mixes custom Blitar night ambience
(crickets, wind, eerie low drone, wooden creak, silence drop on climax), and writes
timing_manifest.json for exact frame-accurate video & subtitle synchronization!
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys
import wave
import numpy as np

# Allow loading edge_tts from local .pydeps if present
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
PYDEPS = os.path.join(REPO_ROOT, ".pydeps")
if os.path.isdir(PYDEPS) and PYDEPS not in sys.path:
    sys.path.insert(0, PYDEPS)

import edge_tts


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


async def synth_edge(text: str, voice: str, rate: str, pitch: str, out_mp3: str):
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(out_mp3)


def build_blitar_ambience(total_dur: float, silence_window: tuple, out_wav: str):
    """Synthesize eerie Blitar night ambience: low pelog-inspired drone, night wind, crickets, heartbeat."""
    SR = 48000
    N = int(SR * (total_dur + 1.0))
    t = np.linspace(0, total_dur + 1.0, N, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(1909)  # Year Eyang Digdo passed

    # 1. Deep dark mystical drone (Javanese slendro/pelog-like eerie intervals: D1 + Eb2 + A1)
    drone = (
        0.18 * np.sin(2 * np.pi * 55.0 * t)
        + 0.10 * np.sin(2 * np.pi * 82.4 * t + 0.35 * np.sin(2 * np.pi * 0.18 * t))
        + 0.05 * np.sin(2 * np.pi * 116.54 * t * (1.0 + 0.002 * np.sin(2 * np.pi * 0.12 * t)))
    )

    # 2. Night breeze through kamboja/banyan leaves (lowpass noise)
    white = rng.normal(0, 1, N)
    k = np.ones(72) / 72.0
    wind = np.convolve(np.convolve(white, k, mode="same"), k, mode="same")
    wind /= np.max(np.abs(wind)) + 1e-9
    gust = 0.35 + 0.65 * (0.5 - 0.5 * np.cos(2 * np.pi * 0.14 * t))
    wind = 0.16 * wind * gust

    # 3. Distant Javanese night crickets (subtle high rhythmic chirps ~4.2kHz)
    cricket_pulse = (np.sin(2 * np.pi * 3.8 * t) > 0.35).astype(np.float64)
    cricket_burst = (np.sin(2 * np.pi * 0.45 * t) > -0.1).astype(np.float64)
    crickets = 0.018 * cricket_pulse * cricket_burst * np.sin(2 * np.pi * 4150.0 * t)

    # 4. Eerie silence drop right when wet soil hits under the grave (Shot 5 pause -> Shot 6 start!)
    s0, s1 = silence_window
    env_silence = np.ones(N)
    if s1 > s0:
        drop = np.clip((t - (s0 - 0.35)) / 0.35, 0.0, 1.0)
        recover = np.clip((t - (s1 + 0.2)) / 2.2, 0.0, 1.0)
        in_hole = drop * (1.0 - recover)
        env_silence = 1.0 - 0.88 * in_hole

    # 5. Subtle slow heartbeat after climax
    beats = np.zeros(N)
    bt = s1 + 0.4
    while bt < total_dur - 4.0:
        for off in (0.0, 0.30):
            b = bt + off
            e = np.exp(-np.maximum(0, t - b) * 18.0) * (t >= b)
            beats += 0.22 * e * np.sin(2 * np.pi * 46.0 * np.maximum(0, t - b))
        bt += 1.35

    fade_in = np.clip(t / 1.0, 0.0, 1.0)
    fade_out = np.clip((total_dur - t) / 1.2, 0.0, 1.0)
    master = fade_in * fade_out

    left = ((drone + wind * 1.05 + crickets) * env_silence + beats) * master
    right = ((drone * 0.96 + wind * 0.95 + crickets * 0.85) * env_silence + beats) * master
    stereo = np.tanh(np.stack([left, right], axis=-1) * 1.1) * 0.82
    pcm = (stereo * 32767.0).astype(np.int16)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


async def main_async(args):
    with open(args.story, "r", encoding="utf-8") as f:
        story = json.load(f)

    work = os.path.abspath(args.work_dir)
    tts_dir = os.path.join(work, "audio", "tts_shots")
    os.makedirs(tts_dir, exist_ok=True)

    manifest = {"title": story["title"], "shots": [], "total_duration": 0.0}
    concat_inputs = []
    cursor = 0.0
    silence_window = (0.0, 0.0)

    for shot in story["shots"]:
        sid = shot["id"]
        role = shot.get("role", "narrator")
        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        padded_wav = os.path.join(tts_dir, f"shot_{sid:02d}.wav")

        if role == "dialogue":
            # Mbah Darso: slower, deeper, weathered elder tone + subtle cave/cungkup warmth
            voice = "id-ID-ArdiNeural"
            rate = "-18%"
            pitch = "-16Hz"
            fx = "highpass=f=85,lowshelf=g=4:f=180,treble=g=-2,aecho=0.8:0.7:45:0.16"
        else:
            # Calm eerie storytelling narrator (Kelir Malam cadence)
            voice = "id-ID-ArdiNeural"
            rate = "-11%"
            pitch = "-6Hz"
            fx = "highpass=f=75,lowshelf=g=3:f=160,acompressor=threshold=-18dB:ratio=2.5"

        print(f"[{sid}/{len(story['shots'])}] Synthesizing ({role}): {shot['text'][:48]}...", flush=True)
        await synth_edge(shot["text"], voice, rate, pitch, raw_mp3)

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
            # Dramatic dead silence right after soil falls under the grave
            silence_window = (cursor + lead_in + speech_dur - 0.1, cursor + shot_dur + 0.6)

        manifest["shots"].append({
            "id": sid,
            "location": shot["location"],
            "mood": shot["mood"],
            "role": role,
            "speaker": shot.get("speaker", ""),
            "text": shot["text"],
            "start": round(cursor, 3),
            "end": round(cursor + shot_dur, 3),
            "speech_start": round(cursor + lead_in, 3),
            "speech_end": round(cursor + lead_in + speech_dur, 3),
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

    amb_wav = os.path.join(work, "audio", "blitar_ambience.wav")
    build_blitar_ambience(manifest["total_duration"], silence_window, amb_wav)

    final_mix = os.path.join(work, "audio", "final_mix.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", voice_master,
            "-i", amb_wav,
            "-filter_complex", "[0:a]volume=1.15[v];[1:a]volume=0.32[a];[v][a]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "pcm_s16le", final_mix,
        ],
        check=True,
    )

    manifest["audio_path"] = final_mix
    manifest_path = os.path.join(work, "timing_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"FREE_TTS_DONE: {final_mix} | TOTAL_DURATION={manifest['total_duration']:.2f}s", flush=True)
    print(f"TIMING_MANIFEST: {manifest_path}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--story", required=True)
    parser.add_argument("--work-dir", required=True)
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
