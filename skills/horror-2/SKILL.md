---
name: horror-2
description: >-
  Upgraded V2 Hybrid C horror video pipeline featuring illustrated organic transparent 2D
  silhouettes (wayang/botanical ink extraction with optional lantern glow & glowing eyes),
  dynamic 3-5 word per-phrase ASS Georgia serif subtitles synced via Edge TTS WordBoundary
  timestamps (or ElevenLabs timestamps), cubic ease-out character motion curves, and beat-synced
  multi-layered horror foley SFX (door creak, wet soil thud, hollow breath, footsteps, Javanese
  pelog gong) — while keeping fast ~1 minute per video NVENC render speed. Use when creating
  upgraded high-retention vertical horror videos.
---

# Horror 2 — V2 High-Retention Hybrid C Pipeline

Builds directly on `horror-1`'s blazing-fast 3D Blender EEVEE pre-baked stage loop architecture
while upgrading **visual art, subtitle retention, animation easing, and horror sound design**
at virtually zero extra render time (~50–70 seconds per 80s video on RTX 4060).

## What's Upgraded Over `horror-1`

1. **Illustrated Organic 2D Silhouettes (`scripts/extract_silhouette.py` + `assets/`):**
   - Extracts razor-sharp, anti-aliased RGBA pitch-black silhouettes (`#060506`) from black-ink-on-white
     illustrations (organic human anatomy, blangkon/surjan/sarung cloth folds, royal kuluk & keris,
     gnarled kamboja branches & blossoms).
   - Supports `--lantern-xy 0.755,0.405` to composite a warm golden-amber flame halo **behind** a
     character's black lantern cage, and `--eyes` for subtle eerie pale eyes on ghostly silhouettes.
2. **Dynamic Per-Phrase ASS Subtitles (`scripts/gen_horror2_tts_ass.py`):**
   - Captures Microsoft Edge Neural TTS native **`WordBoundary`** millisecond timestamps (zero WhisperX
     model download required!) and chunks speech into rhythmic **3–5 word phrases** breaking naturally
     on punctuation.
   - Outputs `subtitles_v2.ass` (Georgia serif, `\fad(140,120)`, white narrator vs warm amber dialogue
     + uppercase speaker tag) burned cleanly in a single fast `libass` pass.
3. **Beat-Synced Horror Foley SFX (`scripts/gen_horror2_sfx.py` + `sfx/`):**
   - Triggers layered foley cues directly on story beats (`Hook` → cold wind gust, `Pelanggaran` →
     wooden door creak, `Pemicu` → wet soil drop thud + dramatic ambience silence hole, `Klimaks` →
     chilling slow hollow breath, `Teror` → running wet footsteps, `Twist` → distant Javanese pelog gong).
   - Drop real CC0 WAV files from Openverse/Freesound into `skills/horror-2/sfx/` with matching filenames
     to swap any cue effortlessly.
4. **Chilling Atmospheric Animations v2.1 (`scripts/gen_horror2_fx.py` + `scripts/render_horror2.py`):**
   - **Floating warm/cold dust motes & incense ash** rising slowly across light beams.
   - **Gravity-accelerated falling wet soil clod + darkness impact pulse** synced right to `soil_drop_thud.wav` on `Pemicu` (Shot 5).
   - **Dying-pelita double flicker + chilling near-blackout plunge** on `Klimaks` (Shot 6).
   - **Looming shadow approach + creeping peripheral tunnel-vision shadow vignette** on tense beats (`Larangan`, `Pemicu`, `Klimaks`, `Teror`).
   - **Living warm oil-lantern breathing halo** tracked to Mbah Darso's cubic ease-out glide, plus **dark breath fade transitions** into `Klimaks` & `Twist`.

## Execution Procedure

1. **(Optional) Extract new organic silhouettes from black-on-white art:**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\horror-2\scripts\extract_silhouette.py --src <ink.jpg> --out .\skills\horror-2\assets\<name>.png --w 660 --h 1020
   ```
2. **Generate SFX library (once, or drop CC0 WAVs into `skills/horror-2/sfx/`):**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\horror-2\scripts\gen_horror2_sfx.py
   ```
3. **Generate WordBoundary TTS + Per-Phrase `.ass` Subtitles + SFX-Mixed Audio:**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\horror-2\scripts\gen_horror2_tts_ass.py --story <story.json> --work-dir <work> --sfx-dir .\skills\horror-2\sfx
   ```
4. **Render Final V2 MP4 (reuses pre-baked Blender 3D stage loops from `shared_3d/stage_loops/`):**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" .\skills\horror-2\scripts\render_horror2.py --work-dir <work> --loops-dir <stage_loops> --assets-dir .\skills\horror-2\assets --header-png <overlay_header.png> --out-mp4 <final_v2.mp4>
   ```
5. **Verify visually:** Inspect `previews_v2/v2_shot01.png`, `v2_shot03.png`, `v2_shot04.png`, `v2_shot07.png` with `read_file` to confirm organic silhouette placement, lantern glow, and dynamic phrase subtitle readability.
