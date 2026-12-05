# Hybrid Horror Video Pipeline (Antigravity Plugin & Skill)

Pipeline produksi video horor vertikal (**1080×1920, 24 FPS**) yang menggabungkan:
- **Blender 5.x EEVEE** (khusus 3D atmospheric stage loop pendek 36 frame: kabut volumetrik, cahaya pelita, refleksi laut, kedalaman rumah panggung)
- **2D Cutout Silhouettes & Serif Typography** (framing presisi 100% dari JSON, tanpa jitter)
- **FFmpeg + NVIDIA NVENC (`h264_nvenc`)** untuk komposit cepat & audio mixing.

## Cara Pakai di Akun Gemini / PC Baru (1 Menit Setup)

### 1. Clone ke Global Plugin Antigravity (otomatis aktif di semua workspace)
```powershell
git clone https://github.com/mehmetcihats/hybrid-horror-pipeline.git "$env:USERPROFILE\.gemini\config\plugins\hybrid-horror-pipeline"
```
Atau kalau sudah clone di folder lain, cukup jalankan:
```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### 2. Prasyarat Lokal
- **Blender 5.3+** (kontrol via CLI headless — tidak perlu Blender MCP)
- **FFmpeg** dengan dukungan `h264_nvenc` (GPU NVIDIA)
- **Windows PowerShell** (untuk generator layer 2D `.NET System.Drawing`)

### 3. Benchmark Nyata (RTX 4060 8 GB, 1080×1920 Native)
- **Cold run (lokasi 3D baru di Blender):** ~3,5 menit untuk 1 menit video *(~1,5–2 menit di RTX 5080)*
- **Warm run (`--skip-blender` / pakai ulang library lokasi 3D):** **~25–40 detik** untuk 1 menit video!

## Quick Test
```powershell
$py = "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe"
$sk = "$env:USERPROFILE\.gemini\config\plugins\hybrid-horror-pipeline\skills\hybrid-horror-pipeline"

& $py "$sk\scripts\gen_audio.py" --work-dir .\work
powershell -ExecutionPolicy Bypass -File "$sk\scripts\gen_2d_layers.ps1" -StoryPath "$sk\examples\story.json" -OutDir .\work\layers
& $py "$sk\scripts\render_hybrid.py" --story "$sk\examples\story.json" --work-dir .\work
```
Untuk revisi cepat (ubah teks/posisi/audio tanpa render Blender ulang):
```powershell
& $py "$sk\scripts\render_hybrid.py" --story "$sk\examples\story.json" --work-dir .\work --skip-blender
```
