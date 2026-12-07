# Horror 3 Technique: Single-Timeline Fast Hybrid C + Broadcast Mastering

Combines the deterministic timeline & mastering discipline of `lemo-opuscar/TECHNIQUE.md` with our
RTX NVENC Hybrid C engine (~50–70 seconds per 85-second vertical 1080×1920 24 FPS video).

```text
story.json + styles/<slug>/style.json (Single Source of Truth)
 ├─► 3D Stage Plates (Blender 5.3 EEVEE, 36 frames, pre-baked once into 3s ping-pong loops)
 ├─► Voice Stems (Edge Neural TTS + WordBoundary timestamps, pre-compressed)
 ├─► Timeline & EV Markers (word-triggered stereo foley + J/L-cut anticipation + read-time guardrail)
 ├─► Ambience Bed (style-tuned stereo drone/wind + 2 literal hard-cut horror silences)
 ├─► Sidechain Auto-Ducking + Two-Pass Linear Loudnorm (-14 LUFS / -1.2 dBTP / 192kHz limiter)
 └─► NVENC Compositor (style grading + subtle lamp flicker + cubic ease-out silhouettes + libass burn)
      └─► Automated QC Gate (ebur128 + blackdetect + read-time check + 4-panel contact_sheet_v3.png)
```

## 1. Requirements
- **Blender 5.3+** (uses bundled Python 3.13 + NumPy; no extra `scipy` needed!).
- **FFmpeg 7+** with `h264_nvenc`, `libass`, `loudnorm`, `sidechaincompress`, `alimiter`, `ebur128`, `blackdetect`.
- **edge-tts** installed in `.pydeps/` (optional when running offline with `--reuse-tts-dir`).

## 2. Audio Mastering Pipeline (`gen_horror3_audio.py`)
1. **Per-Shot Voice Conditioning:** Highpass filter, subtle warmth lowshelf, and RMS compressor (`acompressor`) so narration cuts cleanly without harsh peaks.
2. **Word-Triggered Stereo EV Markers:** Scans exact `WordBoundary` timestamps (or waveform-aligned phrase windows in offline mode) against bilingual EN/ID horror keyword rules, triggering panned stereo foley (`pan` left/center/right) right on the spoken word, with beat-based fallbacks and J-cut lead-ins (`-0.25s`).
3. **Two Literal Silences:** Ambience bed drops smoothly (`-24 dB` / near-zero) at Shot 5 (`Pemicu` / Trigger) and Shot 8 (`Twist`), leaving only voice and the lone impact foley inside the void.
4. **Sidechain Auto-Ducking:** `sidechaincompress` uses the voice master as sidechain key to duck ambience by ~8–10 dB during speech and smoothly release (`release=420ms`) during dramatic pauses.
5. **Two-Pass Linear Loudnorm + True-Peak Guard:**
   - Pass 1 measures `input_i`, `input_tp`, `input_lra`, `input_thresh`, `target_offset` via `loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json`.
   - Pass 2 applies `linear=true` loudnorm + `aresample=192000,alimiter=limit=0.8414:attack=10:release=200:level=disabled:latency=1,aresample=48000` (compensating look-ahead latency so frame sync stays sample-accurate!).

## 3. Fast Visual Compositing (`render_horror3.py`)
- Reads every visual knob from `styles/<slug>/style.json`:
  - `color_grade`: warm/cold `colorbalance` and contrast curves.
  - `lamp_flicker`: optional subtle analytic flicker (`0.018 * sin(7.3*t) * sin(3.1*t)`) on lamp-lit stages only (never on cold moonlight exterior shots).
  - `climax_dim_rate`: gradual darkening during Shot 6 (`Klimaks`).
  - `mist_speed` & `mist_y`: calm horizon mist drift.
  - `grain`: defaults to `0` (keeps NVENC blazing fast and clean; set `2` only for `woodcut-noir` if desired).
- Burns dynamic `.ass` captions in a single GPU NVENC pass (`-c:v h264_nvenc -preset p4 -rc vbr -cq 19`) and copies the mastered AAC 256k audio (`-movflags +faststart`).

## 4. Automated QC Gate (`qc_report.json` + `contact_sheet_v3.png`)
Every render finishes by measuring:
- `ebur128=peak=true` on the **final encoded MP4** (catches AAC inter-sample peaks!).
- `blackdetect=d=0.8:pix_th=0.05` (ignores intentional opening/ending fades; flags mid-video black glitches).
- Subtitle read-time compliance across all phrases.
- 2×2 tiled `contact_sheet_v3.png` (Shots 1, 3, 5, 8) for instant visual sign-off.
