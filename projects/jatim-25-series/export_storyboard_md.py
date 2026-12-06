"""Exports all 25 East Java episode story.json files into a master Markdown storyboard catalog."""
import json
import os

base = os.path.dirname(os.path.abspath(__file__))
lib = json.load(open(os.path.join(base, "stage_library.json"), encoding="utf-8"))
idx = json.load(open(os.path.join(base, "batch_index.json"), encoding="utf-8"))

lines = [
    "# Katalog Storyboard 25 Episode — Tahayul & Cerita Rakyat Jawa Timur",
    "",
    "> **Arsitektur:** Hybrid C (10 Stage 3D Blender EEVEE Reusable + 13 Aset Siluet 2D Upgraded + Edge Neural TTS + FFmpeg NVENC)",
    "> **Format:** 1080×1920 (9:16), 24 FPS, ~65–80 detik/episode, 8 shot/episode, kamera tenang anti-jitter",
    "",
    "## 1. Peta 10 Stage 3D Blender EEVEE Reusable",
    "",
    "| No | ID Stage 3D | Deskripsi Visual | Mood Default |",
    "|---|---|---|---|",
]
for i, st in enumerate(lib["stages_3d"], 1):
    lines.append(f"| {i} | `{st['id']}` | {st['desc']} | `{st['default_mood']}` |")

lines += [
    "",
    "## 2. Daftar 25 Episode (Overview)",
    "",
    "| EP | Daerah | Judul | Tokoh (Masyarakat Kecil) | Basis Tahayul Nyata | File JSON |",
    "|---|---|---|---|---|---|",
]

eps_data = []
for row in idx["episodes"]:
    d = json.load(open(row["story_path"], encoding="utf-8"))
    eps_data.append((row, d))
    uri = "file:///" + row["story_path"].replace("\\", "/")
    lines.append(
        f"| **EP{d['episode_number']:02d}** | {d['region']} | **{d['title']}** | "
        f"{d['fictional_protagonist']} | {d['real_folklore_basis']} | [story.json]({uri}) |"
    )

lines += [
    "",
    "---",
    "",
    "## 3. Detail Storyboard Lengkap 8-Shot (EP01 – EP25)",
]

for row, d in eps_data:
    lines += [
        "",
        f"### EP{d['episode_number']:02d} — {d['title']} ({d['region']})",
        f"- **Basis Cerita Nyata / Tahayul:** {d['real_folklore_basis']}",
        f"- **Tokoh Karangan:** {d['fictional_protagonist']}",
        "",
        "| Shot | Beat | Stage 3D | Aktor 2D | Peran | Jeda | Visual Note | Naskah (TTS) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in d["shots"]:
        role_lbl = f"**{s['speaker']}** (Kuning)" if s["role"] == "dialogue" else "Narator (Putih)"
        lines.append(
            f"| {s['id']} | {s['beat']} | `{s['location']}` | `{s['actor_2d']}` | "
            f"{role_lbl} | {s['pause_after_sec']}s | {s['visual_note']} | \"{s['text']}\" |"
        )

out_repo = os.path.join(base, "STORYBOARDS_25_JATIM.md")
with open(out_repo, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"WROTE: {out_repo} ({len(lines)} lines)")
