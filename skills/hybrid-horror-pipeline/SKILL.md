---
name: hybrid-horror-pipeline
description: >-
  Build and render automated vertical (1080x1920, 24 FPS) atmospheric horror storytelling videos
  using the Hybrid C architecture: Blender 5.x EEVEE fast 3D atmospheric stage loops (lighting,
  volumetric fog, water, stilt house/sets), crisp 2D silhouette cutouts & serif typography, and
  FFmpeg NVENC hardware encoding. Use when the user asks to create, edit, or automate horror
  short videos with fast render times (<1-3 min per minute of video) and calm cinematic visuals.
---

# Hybrid Horror Video Pipeline (Blender 3D Stage + 2D Silhouettes + FFmpeg NVENC)

This skill implements a storytelling-first, ultra-fast vertical horror video pipeline inspired by
Indonesian shadow-theater (*kelir*) and dark stylized atmospheric games (*Limbo* / *Inside*).

## Core Architecture (Why Hybrid C)

1. **Blender EEVEE (3D Atmospheric Stage Plates Only):**
   - Renders ONLY short seamless **36-frame (1.5s ping-pong = 3s loop)** native `1080x1920` 3D background plates per unique location.
   - Provides what 2D cannot fake: real volumetric fog, warm flickering oil lamp (*pelita*) light spill, moonlit water reflections, and 3D depth.
   - Cached per location! Reusing cached plates skips Blender completely (`--skip-blender`), dropping 1-minute video render time to **~35–60 seconds**.
2. **2D Layered Cutouts & Typography:**
   - Crisp anti-aliased vector/PNG silhouettes for organic foreground elements (swaying palms, creeping shadow figures) and exact JSON-controlled framing.
   - Clean serif header (`Georgia`), platform handle, and color-coded subtitles (**white** = narrator, **warm amber + uppercase speaker tag** = character dialogue).
3. **FFmpeg + NVIDIA NVENC (`h264_nvenc`):**
   - Seamlessly ping-pong loops the 3D plates, layers 2D silhouettes/mist/subtitles, adds subtle film grain, mixes voiceover/ambience/SFX, and encodes `1080x1920 @ 24fps`.

## Visual Polish & Anti-Jitter Rules (Mandatory)

Keep visuals calm, heavy, and atmospheric — **never jittery or restless**:
- **Avoid FFmpeg `zoompan` on slow pushes** (integer pixel snapping causes visible micro-shake). Keep the 3D stage camera rock-steady (tripod lock) or render camera drift natively inside Blender.
- **No vertical bobbing** on creeping silhouettes (`y` stays fixed; glide smoothly along `x` only).
- **Subtle environmental breathing:** slow volumetric fog drift (`0.0 -> 0.45` over 36 frames), gentle water ripple (`0.0 -> 0.35`), soft pelita flicker (`±18` energy, never strobe-like), and ultra-gentle palm motion (or steady silhouette framing).
- **Depth layering:** Foreground elements that belong *behind* a 3D structure should be placed as Image Planes inside Blender; elements in *front* (creeping shadows, foreground mist, framing silhouettes, UI/subtitles) stay in FFmpeg 2D compositing for instant 5-second revisions.

## Blender 5.x Technical Requirements

- Render engine identifier is **`BLENDER_EEVEE`** (not `BLENDER_EEVEE_NEXT`).
- Fast production EEVEE preset (tested on RTX 4060 8 GB at ~0.55s/frame warm; ~2–3x faster on RTX 5080):
  - `taa_render_samples = 8`
  - `use_raytracing = False`
  - `use_shadows = True`, `shadow_resolution_scale = 0.5`
  - `volumetric_tile_size = "8"`, `volumetric_samples = 16`, `use_volumetric_shadows = False`
  - `view_transform = "AgX"`, `look = "AgX - High Contrast"`
  - Output format: `JPEG` quality `95` (much faster disk I/O than compressed PNG).
- **No Blender MCP required:** invoke Blender directly via CLI:
  `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python <script.py>`

## Step-by-Step Workflow

1. **Author or update `story.json`** following [examples/story.json](./examples/story.json):
   - Define `title`, `handle`, `resolution` (`[1080, 1920]`), `fps` (`24`), and `shots[]` (each with `start`, `end`, `mood`, `subtitles[]` with `role: "narrator" | "dialogue"` and `speaker`).
2. **Prepare voiceover & audio track** (choose one):
   - **ElevenLabs API (best quality, multi-voice narrator + character dialogue + auto-timing):**
     Set `$env:ELEVENLABS_API_KEY` and run [scripts/gen_elevenlabs.py](./scripts/gen_elevenlabs.py) (`--list-voices` to find IDs, then `--story` + `--work-dir` to generate `timing_manifest.json` + mixed audio).
   - **Free Neural Indonesian TTS (`edge-tts` `id-ID-ArdiNeural` + Blitar night ambience + auto-timing):**
     Install `edge-tts` into `.pydeps` and run [scripts/gen_free_tts.py](./scripts/gen_free_tts.py) (`--story` + `--work-dir`).
   - **Ambience-only test:** run [scripts/gen_audio.py](./scripts/gen_audio.py).

For a complete 8-shot (~1m20s), 4-location 3D Blender EEVEE reference production, see `projects/kuburan-gantung-blitar/`.
3. **Generate crisp 2D silhouette & subtitle layers** from `story.json` via [scripts/gen_2d_layers.ps1](./scripts/gen_2d_layers.ps1):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\skills\hybrid-horror-pipeline\scripts\gen_2d_layers.ps1 -StoryPath .\story.json -OutDir .\work\layers
   ```
4. **Render 3D stage plates + composite final MP4** via [scripts/render_hybrid.py](./scripts/render_hybrid.py):
   - **Cold run (new 3D locations):**
     ```powershell
     & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\hybrid-horror-pipeline\scripts\render_hybrid.py --story .\story.json --work-dir .\work
     ```
   - **Fast iteration / location reuse (skips Blender, ~5–15 seconds):**
     ```powershell
     & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\hybrid-horror-pipeline\scripts\render_hybrid.py --story .\story.json --work-dir .\work --skip-blender
     ```
5. **Verify output visually:**
   - Inspect extracted preview keyframes (`work/output/preview_shot1.png`, `work/output/preview_shot2.png`) with `read_file` to verify framing, lighting contrast, subtitle readability, and zero floating silhouettes before handing the MP4 to the user.
