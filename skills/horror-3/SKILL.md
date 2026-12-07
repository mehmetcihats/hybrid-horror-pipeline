---
name: horror-3
description: >-
  Director-grade V3 Hybrid C horror video pipeline merging fast Blender 5.x EEVEE 3D stage loops
  and RTX NVENC (~1 min/video) with lemo-opuscar film-craft architecture: modular DIRECTOR.md +
  STYLE.md style packs (kelir-jawa, lantern-gothic, paper-shadowbox, woodcut-noir), single-timeline
  word-triggered stereo foley (EV markers) with J/L-cut bridges, two literal horror silences,
  sidechain auto-ducking, broadcast two-pass -14 LUFS / -1.2 dBTP audio mastering, cognitive
  read-time subtitle guardrails (.ass + .srt), and an automated QC gate (ebur128, blackdetect,
  and 4-panel contact sheet). Use when creating studio-grade, modular, multi-region vertical
  horror videos without sacrificing fast NVENC render speeds.
---

# Horror 3 — Director-Grade Modular Hybrid C Pipeline (V3)

`horror-3` keeps the **clean, calm visual aesthetic** and **~50–70s RTX NVENC speed** of `horror-2`
while adopting the highest-leverage directing, audio mastering, modularity, and QA principles from
`lemomo-ai/lemo-opuscar` — **without** sacrificing speed to frame-by-frame headless browser screenshots.

Read [`DIRECTOR.md`](DIRECTOR.md) for storytelling craft and [`TECHNIQUE.md`](TECHNIQUE.md) for the
deterministic timeline and mastering rules. Choose one style pack under `styles/<slug>/`:

| Style Pack (`--style`) | Visual & Cultural Vibe | Sound Palette |
|---|---|---|
| `kelir-jawa` | Javanese wayang mist, warm oil-lamp amber vs cold indigo | Pelog gong, kentongan bamboo, tropical night crickets, deep drone |
| `lantern-gothic` | British/European folklore, storm lantern amber vs slate moorland fog | Distant church bell, stone footsteps, moorland wind, low strings |
| `paper-shadowbox` | Layered cut-paper lightbox depth, soft lamp flicker, clean dark margin | Music-box/celesta accents, paper rustle, switch click, warm hush |
| `woodcut-noir` | High-contrast charcoal relief print with single amber/oxblood accent | Low contrabass drone, wood knock, knife scrape, tam-tam |

## What's Upgraded Over `horror-2`

1. **Modular `DIRECTOR.md` + `STYLE.md` + `style.json` Architecture:**
   - Swap entire cultural/aesthetic looks (grading, subtitle palette, lamp flicker, voice defaults, ambience recipe, SFX profile) simply via `--style <slug>`.
2. **Word-Triggered Stereo Foley (`EV` Event Markers) + J/L-Cut Bridges:**
   - Scans Microsoft Edge TTS `WordBoundary` (or waveform-aligned phrase) timestamps for narrative trigger words (both Indonesian and English: *door/pintu, knock/ketuk, footsteps/langkah, breath/bisik, bell/lonceng/gong, heartbeat/jantung, lantern/lentera, wind/angin*).
   - Places stereo-panned foley right on the spoken word millisecond, plus J-cut audio anticipation across key shot transitions.
3. **Two Literal Horror Silences + Sidechain Auto-Ducking:**
   - Hard-cuts the ambience bed twice (before **Trigger/Pemicu** and before **Twist**) so a lone sound (thud, heartbeat, breath, bell) slices through dead air.
   - Sidechain-ducks ambience ~8–10 dB whenever the narrator speaks, letting dread swell naturally during pauses.
4. **Broadcast Two-Pass `-14 LUFS` Audio Mastering (Zero-Dependency Python + FFmpeg):**
   - Adapted from `lemo-opuscar/core/render/mux.sh`: voice pre-compression -> sidechain ducking -> two-pass linear `loudnorm` (`I=-14, TP=-1.2, LRA=11`) -> 192 kHz oversampled true-peak limiter (`-1.5 dBFS`, latency compensated) -> post-encode `ebur128` verification.
5. **Cognitive Read-Time Subtitle Guardrail + Dual `.ass` & `.srt` Export:**
   - Enforces minimum readable phrase hold times (preventing rapid subtitle flicker), burns clean Georgia/serif `.ass` captions, and exports a clean `subtitles_<lang>.srt` alongside the video.
6. **Automated QC Gate (`qc_report.json` + `contact_sheet_v3.png`):**
   - Automatically verifies `ebur128` integrated loudness & true peak, checks `blackdetect` for accidental blank frames, and tiles a 4-panel visual QA contact sheet.

## Execution Procedure

1. **Generate the expanded 12-cue Horror 3 SFX library (once, or drop CC0 WAVs into `skills/horror-3/sfx/`):**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\horror-3\scripts\gen_horror3_sfx.py
   ```
2. **Generate Single-Timeline Voice, Word-Triggered Stereo SFX, `-14 LUFS` Master Audio, `.ass`, and `.srt`:**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\horror-3\scripts\gen_horror3_audio.py --story <story.json> --work-dir <work> --style kelir-jawa --sfx-dir .\skills\horror-3\sfx
   ```
   *(Pass `--reuse-tts-dir <existing_tts_shots_dir>` to upgrade audio mastering, word-SFX, and subtitles completely offline without re-calling Edge TTS!)*
3. **Render Final V3 MP4 + Run Automated QC Gate (`ebur128` + `blackdetect` + `contact_sheet_v3.png`):**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\horror-3\scripts\render_horror3.py --work-dir <work> --style kelir-jawa --loops-dir <stage_loops> --assets-dir <assets_2d> --header-png <overlay_header.png> --out-mp4 <final_v3.mp4>
   ```
4. **Verify Visually & Numerically:**
   - Inspect `work/qc_report.json` (confirm `loudness_ok: true`, `black_frames_ok: true`, `readtime_ok: true`).
   - Open `work/contact_sheet_v3.png` with `read_file` to verify framing, contrast, clean shadows (zero clutter particles), and typography in a single glance.
