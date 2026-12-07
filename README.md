# Hybrid Horror Video Pipeline (Antigravity Plugin & Skills v3.0)

Pipeline produksi video horor vertikal (**1080×1920, 24 FPS**) yang menggabungkan:
- **Blender 5.x EEVEE** (stage loop 3D atmosferik 36 frame: kabut volumetrik, cahaya pelita/lentera, arsitektur Nusantara & Inggris)
- **2D Organic Silhouettes & Serif Typography** (framing presisi 100% dari JSON, kamera stabil tanpa jitter atau partikel berlebih)
- **FFmpeg + NVIDIA NVENC (`h264_nvenc`)** untuk komposit cepat (~50–70 detik per video 85 detik di RTX 4060).

## 3 Level Skill di Dalam Plugin Ini

| Skill | Kegunaan & Keunggulan Utama |
|---|---|
| **`horror-1`** | Pipeline batch V1 teruji produksi (25 episode *Gelap Gulita* Jawa Timur), 10 stage 3D pre-baked, render batch 3x paralel NVENC tanpa ketergantungan gambar eksternal. |
| **`horror-2`** | Upgrade V2: siluet organik PNG transparan, subtitle dinamis `.ass` Georgia serif per 3–5 kata via Edge TTS `WordBoundary`, kurva gerak *cubic ease-out*, dan 7 SFX horor sinkron beat (dipakai untuk 25 episode *The Lantern Shade* Inggris). |
| **`horror-3`** | **Upgrade V3 (terinspirasi arsitektur `lemomo-ai/lemo-opuscar`):** `DIRECTOR.md` + `TECHNIQUE.md` + **4 Style Pack modular** (`kelir-jawa`, `lantern-gothic`, `paper-shadowbox`, `woodcut-noir`), **Word-Triggered Stereo SFX (`EV` markers)** + 12 SFX prosedural, **2 literal horror silences**, **sidechain auto-ducking**, **broadcast two-pass `-14 LUFS` / `-1.2 dBTP` mastering**, ekspor ganda `.ass` + `.srt`, serta **Automated QC Gate** (`ebur128`, `blackdetect`, read-time check, & 2×2 Contact Sheet). |

## Cara Install di PC / Akun Baru (1 Menit)

```powershell
git clone https://github.com/mehmetcihats/hybrid-horror-pipeline.git "$env:USERPROFILE\.gemini\config\plugins\hybrid-horror-pipeline"
```
Atau jika sudah clone di workspace lain:
```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

## Prasyarat Lokal
- **Blender 5.3+** (CLI headless + bundled Python 3.13 + NumPy — tidak butuh `scipy` atau Blender MCP)
- **FFmpeg 7+** dengan dukungan `h264_nvenc`, `libass`, `loudnorm`, `sidechaincompress`, `ebur128`, `blackdetect`
- **Windows PowerShell** (untuk generator header & aset 2D `.NET System.Drawing`)

## Quick Test `horror-3`
```powershell
$py = "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe"
$sk = "$env:USERPROFILE\.gemini\config\plugins\hybrid-horror-pipeline\skills\horror-3"

& $py "$sk\scripts\gen_horror3_sfx.py"
& $py "$sk\scripts\gen_horror3_audio.py" --story <story.json> --work-dir .\work_v3 --style woodcut-noir --sfx-dir "$sk\sfx"
& $py "$sk\scripts\render_horror3.py" --work-dir .\work_v3 --style woodcut-noir --loops-dir <stage_loops> --assets-dir <assets_2d> --header-png <overlay_header.png> --out-mp4 .\work_v3\final_v3.mp4
```
