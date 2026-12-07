# Directing a Horror 3 Short Film

Adapted from `lemo-opuscar/DIRECTOR.md` and battle-tested across 50+ vertical folklore horror episodes
(*Gelap Gulita* East Java & *The Lantern Shade* British Folklore).

A horror short is judged in this order: **sound & silence, rhythm, restraint, silhouette clarity**.
Never add visual clutter (snow dots, shaking zoompan, cartoon particle blobs) to compensate for weak pacing.

---

## 1. Story Structure (60–95 Seconds, Vertical 9:16)

- **One subject, one taboo, one chilling turn.** Every story centers on one ordinary person encountering one local warning or uncanny threshold.
- **Hook in the first 3 seconds.** Open immediately with the taboo or strange observation — never waste seconds on a slow channel logo intro.
- **8-Shot Dramatic Arc:**
  1. `Hook` (0–10s): Immediate uncanny rule or eerie visual statement.
  2. `Konteks / Setup` (10–22s): Real-world place, historical folklore root, ordinary routine.
  3. `Peringatan / Warning` (22–34s): Local elder/guide speaks a concrete rule (dialogue voice swap + amber subtitle color).
  4. `Pelanggaran / Crossing` (34–46s): Protagonist breaks the rule or steps past the threshold.
  5. `Pemicu / Trigger` (46–58s): **Literal Silence #1** drops the ambience bed right before the uncanny physical sign (thud, knock, footsteps, whisper).
  6. `Klimaks / Confrontation` (58–70s): Presence manifests; subtle stage dimming + slow silhouette arrival via cubic ease-out.
  7. `Teror / Flight` (70–82s): Panic, hurried movement, cold lighting shift.
  8. `Twist / Echo` (82–92s): **Literal Silence #2** right before the final chilling line that re-frames Shot 1.
- **An ending that echoes.** Return visually or verbally to the opening image so the viewer immediately wants to rewatch.

## 2. Sound Is Half the Horror

- **Three distinct stems:**
  1. **Voice:** Compressed and forward; narrator steady and hushed, dialogue voices distinctly cast and lightly chamber-echoed.
  2. **Ambience Bed:** Cultural room-tone / wind / low sub-drone that **sidechain-ducks ~8–10 dB** whenever the voice speaks and swells gently during pauses.
  3. **Word-Triggered Stereo Foley (`EV`):** Sounds fire on the exact spoken trigger word (not random timings) and pan subtly off-center for headphone immersion.
- **Two literal silences per episode:** Hard-cut the ambience bed before the Trigger and before the Twist. The lone foley sound or whisper inside that silence delivers the shiver.
- **J-cut / L-cut audio bridges:** Let key transition SFX (wind swell, distant bell, creak) enter 0.25–0.40s *before* a shot cut so the edit feels cinematic rather than mechanical.
- **Broadcast target:** `-14 LUFS` integrated loudness, True Peak `<= -1.2 dBTP`.

## 3. Visual Restraint & Camera Grammar

- **Rock-steady 3D stage loops.** Never apply slow FFmpeg `zoompan` (causes pixel-snap jitter) or heavy CPU `noise` overlays. Let Blender 5.x EEVEE volumetric light, water shimmer, and mist drift carry the life of the frame.
- **Clean silhouettes.** Characters glide in with cubic ease-out (`1 - (1 - t/D)^3`) and settle into an eerie dead stop. Keep 60%+ of the stage breathing room empty so lighting and architecture read clearly.
- **No particle clutter.** Never overlay fake floating white dust circles, cartoon rain dots, or heavy black keyhole rings that obscure the 3D stage.
- **Dark bottom contrast band.** Always preserve a clean dark zone in the lower third (`y ≈ 1450–1700`) so serif subtitles remain effortlessly readable on mobile screens.

## 4. Subtitle Pacing & Cognitive Read-Time

- Chunk narration into rhythmic **3–5 word phrases** breaking naturally on punctuation.
- **Cognitive read-time guardrail:** Every subtitle phrase must hold long enough to read comfortably (`>= 0.70s` for short 2–3 word beats, `>= 1.05s` for 4–5 word phrases) with zero flashing gaps between consecutive phrases.
- Use white/ivory serif for narration and warm lantern-gold serif + uppercase speaker tag for dialogue.
- Always export a clean `.srt` sidecar (`subtitles_<lang>.srt`) alongside the burned-in `.ass` master.

## 5. Automated Pre-Delivery QC

Before declaring an episode complete, verify `qc_report.json` and `contact_sheet_v3.png`:
1. Integrated loudness within `-14.0 ± 1.5 LUFS` and True Peak `<= -1.0 dBTP`.
2. Zero unintentional black/blank frames (`blackdetect` clean outside intro/outro fades).
3. All 4 contact-sheet frames show crisp header typography, unobstructed silhouettes, and legible subtitles.
