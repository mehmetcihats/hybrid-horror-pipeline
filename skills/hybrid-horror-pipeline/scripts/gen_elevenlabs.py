"""
ElevenLabs TTS + Auto-Timing Generator for Hybrid Horror Pipeline
Reads story.json, calls ElevenLabs API (/v1/text-to-speech/{voice_id}) for each shot,
inserts atmospheric silence pauses (pause_after_sec), builds a single synced master audio
track mixed with subtle horror ambience, and writes timing_manifest.json for exact subtitle
and shot cut synchronization!

Requires environment variable:
  $env:ELEVENLABS_API_KEY = "sk_..."
"""
import argparse
import json
import os
import subprocess
import urllib.request
import urllib.error

API_BASE = "https://api.elevenlabs.io/v1"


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


def list_voices(api_key: str):
    req = urllib.request.Request(
        f"{API_BASE}/voices",
        headers={"xi-api-key": api_key, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    for v in data.get("voices", []):
        labels = v.get("labels") or {}
        print(f"{v['voice_id']}  |  {v['name']}  |  {labels}")


def synthesize_line(api_key: str, voice_cfg: dict, text: str, out_mp3: str):
    voice_id = voice_cfg["voice_id"]
    if not voice_id or voice_id.startswith("REPLACE_"):
        raise ValueError(f"Invalid voice_id '{voice_id}'. Set real ElevenLabs voice_id in story.json.")
    payload = {
        "text": text,
        "model_id": voice_cfg.get("model_id", "eleven_multilingual_v2"),
        "voice_settings": {
            "stability": voice_cfg.get("stability", 0.55),
            "similarity_boost": voice_cfg.get("similarity_boost", 0.78),
            "style": voice_cfg.get("style", 0.35),
            "use_speaker_boost": True,
        },
    }
    req = urllib.request.Request(
        f"{API_BASE}/text-to-speech/{voice_id}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            with open(out_mp3, "wb") as f:
                f.write(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"ElevenLabs API error {e.code}: {body}") from e


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--story", help="Path to story.json")
    parser.add_argument("--work-dir", default="work")
    parser.add_argument("--list-voices", action="store_true", help="List available voices in your ElevenLabs account")
    parser.add_argument("--ambience", help="Optional ambience WAV/MP3 path to mix underneath at -18dB")
    args = parser.parse_args()

    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("ERROR: Set $env:ELEVENLABS_API_KEY before running.")

    if args.list_voices:
        list_voices(api_key)
        return

    if not args.story:
        raise SystemExit("ERROR: --story is required unless using --list-voices.")

    with open(args.story, "r", encoding="utf-8") as f:
        story = json.load(f)

    work = os.path.abspath(args.work_dir)
    tts_dir = os.path.join(work, "audio", "tts_shots")
    os.makedirs(tts_dir, exist_ok=True)

    voices = story["voices"]
    manifest = {"title": story["title"], "shots": [], "total_duration": 0.0}
    concat_inputs = []
    cursor = 0.0

    for shot in story["shots"]:
        sid = shot["id"]
        role = shot.get("role", "narrator")
        voice_key = "narrator" if role == "narrator" else "mbah"
        voice_cfg = voices.get(voice_key, voices["narrator"])

        raw_mp3 = os.path.join(tts_dir, f"shot_{sid:02d}_raw.mp3")
        padded_wav = os.path.join(tts_dir, f"shot_{sid:02d}.wav")

        print(f"[{sid}/{len(story['shots'])}] Generating ElevenLabs TTS ({voice_key})...")
        synthesize_line(api_key, voice_cfg, shot["text"], raw_mp3)

        speech_dur = probe_duration(raw_mp3)
        lead_in = 0.30 if sid == 1 else 0.20
        pause_after = float(shot.get("pause_after_sec", 0.6))
        shot_dur = lead_in + speech_dur + pause_after

        # Pad speech with exact lead-in & dramatic trailing silence (48kHz stereo WAV)
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", raw_mp3,
                "-af", f"adelay={int(lead_in*1000)}|{int(lead_in*1000)},apad=pad_dur={pause_after},aformat=sample_rates=48000:channel_layouts=stereo",
                "-t", f"{shot_dur:.3f}",
                padded_wav,
            ],
            check=True,
        )
        concat_inputs.append(padded_wav)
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

    # Concatenate all padded shot voice tracks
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

    final_audio = os.path.join(work, "audio", "final_mix.wav")
    if args.ambience and os.path.exists(args.ambience):
        # Mix voiceover (0dB) + looped ambience (-17dB) cleanly
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", voice_master,
                "-stream_loop", "-1", "-i", args.ambience,
                "-filter_complex", "[1:a]volume=0.18[amb];[0:a][amb]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]",
                "-map", "[out]", "-c:a", "pcm_s16le", final_audio,
            ],
            check=True,
        )
    else:
        final_audio = voice_master

    manifest["audio_path"] = final_audio
    manifest_path = os.path.join(work, "timing_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"ELEVENLABS_DONE: {final_audio} ({manifest['total_duration']:.2f}s)")
    print(f"TIMING_MANIFEST: {manifest_path}")


if __name__ == "__main__":
    main()
