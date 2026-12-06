---
name: horror-1
description: >-
  Production-verified V1 Hybrid C batch horror video pipeline (used to produce the 25-episode
  Gelap Gulita East Java series). Uses 10 reusable Blender 5.x EEVEE 3D atmospheric stages
  (pre-baked 3s seamless ping-pong loops), 13 fast procedural 2D silhouettes, Edge Neural TTS
  (id-ID-ArdiNeural & id-ID-GadisNeural), full-sentence serif subtitles, and 3x parallel FFmpeg
  NVENC batch rendering. Use when the user wants the proven, zero-external-art-dependency V1
  batch pipeline for mass production.
---

# Horror 1 — Battle-Tested Hybrid C Batch Pipeline (V1)

This skill preserves the exact V1 architecture verified on the 25-episode **Gelap Gulita (`@gelapgulitaw`)**
East Java grassroots folklore series (~38 minutes total vertical 1080×1920 24 FPS video rendered on RTX 4060).

## Verified Architecture & Speed (RTX 4060 8 GB)

1. **10 Reusable 3D Blender 5.3 EEVEE Stages (`render_10_stages.py`):**
   - Renders 10 East Java locations × 36 frames = 360 frames total in **~3.3 minutes** (`0.25s/frame` warm).
   - Pre-baked once into 3-second seamless ping-pong loops (`shared_3d/stage_loops/*.mp4`) via `h264_nvenc`.
   - Stages: `cungkup_makam_kabut`, `dalam_cungkup_pusara`, `jalan_desa_lampu_redup`, `hutan_jati_berkabut`,
     `jembatan_sungai_brantas`, `pabrik_gula_lorong_tua`, `pantai_selatan_karang`, `pendakian_kabut_gunung`,
     `teras_rumah_limasan`, `tanah_ambang_closeup`.
2. **13 Procedural 2D Silhouettes (`gen_upgraded_2d_library.ps1`):**
   - Zero external image dependencies; generated in ~3 seconds via Windows `.NET System.Drawing`.
3. **Parallel Edge Neural TTS + Ambience (`batch_tts_25.py`):**
   - Uses `edge-tts` (`id-ID-ArdiNeural` narrator/elder + `id-ID-GadisNeural` female dialogue) with `asyncio.Semaphore(6)`, retry logic, dramatic Shot 5 silence drop, and per-episode `timing_manifest.json`.
   - Resumable (skips completed audio).
4. **3× Parallel FFmpeg NVENC Batch Render (`batch_render_25.py`):**
   - Combines pre-baked 3D stage loops + 2D silhouettes + Gelap Gulita header + full-sentence Georgia serif subtitles + mixed audio.
   - Resumable (skips existing MP4s > 2 MB).
   - Surgical watermark/handle patcher (`patch_handle_25.py` + `gen_handle_patch.ps1`) updates handles across all 25 MP4s in ~5 minutes without full re-render.

## Reference Project Location

All V1 scripts, 25 East Java episode `story.json` files, and master 200-shot catalog live in:
`projects/jatim-25-series/`
- `build_jatim_25_catalog.py` — Generates `stage_library.json`, `batch_index.json`, and 25 `episodes/epXX/story.json`
- `render_10_stages.py` — Blender 5.3 EEVEE 10-stage renderer
- `gen_upgraded_2d_library.ps1` — 13 V1 2D silhouette assets
- `batch_tts_25.py` — Parallel resumable Edge Neural TTS + East Java ambience mixer
- `gen_episode_ui.ps1` — Header vignette + per-shot Georgia serif subtitles
- `batch_render_25.py` — 3× parallel NVENC batch video compositor
- `patch_handle_25.py` — Fast watermark handle patcher with `ffprobe` duration safety checks
