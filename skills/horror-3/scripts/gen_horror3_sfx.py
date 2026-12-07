"""
Horror 3 Expanded Procedural Foley & SFX Library Builder (48kHz Stereo WAV, Pure NumPy)
Builds 12 atmospheric horror foley cues (drop real CC0 WAVs with matching names to override):
  1.  door_creak.wav       - slow wooden hinge stick-slip creak
  2.  soil_drop_thud.wav   - wet earth clod drop + gravel scatter + sub thump
  3.  deep_breath.wav      - hollow chilling breath in dark chamber
  4.  distant_gong.wav     - Javanese pelog bronze gong shimmer
  5.  kentongan_bamboo.wav - hollow bamboo night-watch strike
  6.  wet_footsteps.wav    - hurried footsteps on wet dark earth/stone
  7.  wind_gust_chill.wav  - sudden cold wind swell
  8.  heartbeat_dread.wav  - slow ominous 4-beat lub-dub sub pulse (inspired by lemo-opuscar sfx.py)
  9.  church_bell.wav      - distant iron English parish bell toll with minor overtones
  10. lantern_ignite.wav   - match strike + warm oil-lamp "fwoomp" ignition
  11. wood_knock.wav       - three hollow eerie knocks on a dark timber door
  12. paper_rustle.wav     - dry cut-paper / parchment slide + crisp fibrous crackle
"""
import os
import wave
import numpy as np

SR = 48000


def save_wav(path: str, stereo: np.ndarray):
    stereo = np.tanh(stereo) * 0.90
    pcm = (stereo * 32767.0).astype(np.int16)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def lowpass(x: np.ndarray, k: int) -> np.ndarray:
    kern = np.ones(k) / float(k)
    return np.convolve(np.convolve(x, kern, mode="same"), kern, mode="same")


def bandpass(x: np.ndarray, k_lo: int, k_hi: int) -> np.ndarray:
    return lowpass(x, k_hi) - lowpass(x, k_lo)


def build_all(sfx_dir: str):
    os.makedirs(sfx_dir, exist_ok=True)
    rng = np.random.default_rng(3030)

    # 1. door_creak.wav
    dur = 2.4; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    rate = 58.0 + 42.0 * np.sin(2 * np.pi * 0.55 * t) + 18.0 * np.sin(2 * np.pi * 1.9 * t)
    phase = np.cumsum(rate) / SR
    saw = 2.0 * (phase - np.floor(phase + 0.5))
    body = (
        0.55 * saw * np.sin(2 * np.pi * (380 + 90 * np.sin(2 * np.pi * 0.6 * t)) * t)
        + 0.35 * np.sin(2 * np.pi * (620 + 130 * np.sin(2 * np.pi * 0.55 * t)) * t) * (0.5 + 0.5 * saw)
    )
    env = np.clip(t / 0.25, 0, 1) * np.clip((dur - t) / 0.45, 0, 1) * (0.65 + 0.35 * np.sin(2 * np.pi * 2.1 * t))
    sig = lowpass(body * env, 14)
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "door_creak.wav"), np.stack([sig * 0.85, np.roll(sig, 180) * 0.80], axis=-1))

    # 2. soil_drop_thud.wav
    dur = 1.8; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    thud = np.exp(-t * 14.0) * np.sin(2 * np.pi * (95.0 * np.exp(-t * 4.0) + 38.0) * t)
    splat = bandpass(rng.normal(0, 1, n), 120, 8) * np.exp(-t * 9.0)
    scatter = np.zeros(n)
    for pt in (0.12, 0.21, 0.34, 0.46, 0.62):
        e = np.exp(-np.maximum(0, t - pt) * 38.0) * (t >= pt)
        scatter += 0.35 * e * bandpass(rng.normal(0, 1, n), 30, 3)
    sig = 0.80 * thud + 0.55 * splat + 0.45 * scatter
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "soil_drop_thud.wav"), np.stack([sig, np.roll(sig, 90) * 0.92], axis=-1))

    # 3. deep_breath.wav
    dur = 3.2; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    raw = rng.normal(0, 1, n)
    form1 = bandpass(raw, 95, 22) * 1.4
    form2 = bandpass(raw, 36, 9) * 0.75
    throat = 0.14 * np.sin(2 * np.pi * (88.0 - 18.0 * (t / dur)) * t) * (0.6 + 0.4 * lowpass(rng.normal(0, 1, n), 400))
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4
    sig = (form1 + form2 + throat) * env
    sig = sig + 0.32 * np.roll(sig, int(SR * 0.16)) + 0.18 * np.roll(sig, int(SR * 0.34))
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "deep_breath.wav"), np.stack([sig * 0.9, np.roll(sig, 220) * 0.85], axis=-1))

    # 4. distant_gong.wav
    dur = 5.0; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    wobble = 1.0 + 0.008 * np.sin(2 * np.pi * 2.2 * t)
    gong = (
        0.70 * np.exp(-t * 0.55) * np.sin(2 * np.pi * 73.4 * t) * (0.75 + 0.25 * np.sin(2 * np.pi * 1.8 * t))
        + 0.42 * np.exp(-t * 0.80) * np.sin(2 * np.pi * 146.8 * wobble * t)
        + 0.22 * np.exp(-t * 1.35) * np.sin(2 * np.pi * 233.1 * t)
        + 0.12 * np.exp(-t * 2.20) * np.sin(2 * np.pi * 392.0 * t)
    ) * np.clip(t / 0.035, 0, 1)
    gong /= np.max(np.abs(gong)) + 1e-9
    save_wav(os.path.join(sfx_dir, "distant_gong.wav"), np.stack([gong, np.roll(gong, 350) * 0.94], axis=-1))

    # 5. kentongan_bamboo.wav
    dur = 2.0; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    sig = np.zeros(n)
    for st in (0.05, 0.38, 0.72, 1.05):
        dt = np.maximum(0, t - st)
        sig += (t >= st) * (
            0.8 * np.exp(-dt * 16.0) * np.sin(2 * np.pi * 435.0 * dt)
            + 0.45 * np.exp(-dt * 22.0) * np.sin(2 * np.pi * 890.0 * dt)
            + 0.25 * np.exp(-dt * 12.0) * np.sin(2 * np.pi * 218.0 * dt)
        )
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "kentongan_bamboo.wav"), np.stack([sig, np.roll(sig, 120) * 0.9], axis=-1))

    # 6. wet_footsteps.wav
    dur = 3.2; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    sig = np.zeros(n)
    for i, st in enumerate(np.linspace(0.15, 2.75, 8)):
        vol = 1.0 - i * 0.08
        dt = np.maximum(0, t - st)
        sig += (t >= st) * vol * (
            0.7 * np.exp(-dt * 24.0) * np.sin(2 * np.pi * 78.0 * dt)
            + 0.5 * np.exp(-dt * 18.0) * bandpass(rng.normal(0, 1, n), 80, 6)
        )
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "wet_footsteps.wav"), np.stack([sig, np.roll(sig, 140) * 0.9], axis=-1))

    # 7. wind_gust_chill.wav
    dur = 3.0; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    w = bandpass(rng.normal(0, 1, n), 180, 18) * (np.sin(np.pi * t / dur) ** 1.6)
    whistle = 0.20 * np.sin(2 * np.pi * (410 + 75 * np.sin(np.pi * t / dur)) * t) * (np.sin(np.pi * t / dur) ** 2.2)
    sig = w + whistle
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "wind_gust_chill.wav"), np.stack([sig, np.roll(sig, 600) * 0.88], axis=-1))

    # 8. heartbeat_dread.wav (4 slow lub-dub sub pulses — tight low-end dread)
    dur = 3.6; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    sig = np.zeros(n)
    for beat_t, amp in [(0.10, 0.80), (0.98, 0.92), (1.84, 1.00), (2.70, 0.78)]:
        for offset, freq, gain in [(0.0, 56.0, 1.0), (0.22, 48.0, 0.72)]:
            st = beat_t + offset
            dt = np.maximum(0, t - st)
            pulse = (t >= st) * (
                np.sin(2 * np.pi * freq * dt * (1.0 - 0.28 * np.minimum(dt, 0.25))) * np.exp(-dt * 15.0)
                + 0.35 * lowpass(rng.normal(0, 1, n), 140) * np.exp(-dt * 28.0)
            )
            sig += pulse * amp * gain
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "heartbeat_dread.wav"), np.stack([sig, np.roll(sig, 45) * 0.96], axis=-1))

    # 9. church_bell.wav (haunting minor-third English iron parish bell toll)
    dur = 5.5; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    partials = [
        (110.0, 0.55, 0.42),   # hum
        (220.0, 0.85, 0.65),   # prime
        (261.6, 0.62, 0.90),   # minor third tierce (classic church bell!)
        (329.6, 0.38, 1.25),   # fifth
        (440.0, 0.45, 1.50),   # nominal
        (659.3, 0.18, 2.40),   # upper shimmer
    ]
    bell = np.zeros(n)
    for f, a, dec in partials:
        bell += a * np.exp(-t * dec) * np.sin(2 * np.pi * f * t + 0.015 * np.sin(2 * np.pi * 1.9 * t))
    clapper = bandpass(rng.normal(0, 1, n), 35, 6) * np.exp(-t * 45.0) * 0.45
    sig = (bell + clapper) * np.clip(t / 0.012, 0, 1)
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "church_bell.wav"), np.stack([sig, np.roll(sig, 380) * 0.92], axis=-1))

    # 10. lantern_ignite.wav (wooden match strike + warm oil-lamp fwoomp)
    dur = 1.6; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    strike = (t >= 0.04) * bandpass(rng.normal(0, 1, n), 22, 3) * np.exp(-np.maximum(0, t - 0.04) * 32.0) * 0.75
    dt_f = np.maximum(0, t - 0.18)
    fwoomp = (t >= 0.18) * (
        lowpass(rng.normal(0, 1, n), 65) * np.exp(-dt_f * 5.2) * (1.0 - np.exp(-dt_f * 35.0)) * 1.15
        + 0.30 * np.sin(2 * np.pi * 78.0 * dt_f * np.exp(-dt_f * 1.8)) * np.exp(-dt_f * 7.5)
    )
    sig = strike + fwoomp
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "lantern_ignite.wav"), np.stack([sig, np.roll(sig, 85) * 0.90], axis=-1))

    # 11. wood_knock.wav (three eerie hollow timber knocks with dark hall decay)
    dur = 2.2; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    sig = np.zeros(n)
    for st, amp in [(0.08, 0.90), (0.58, 1.00), (1.12, 0.85)]:
        dt = np.maximum(0, t - st)
        k_hit = (t >= st) * (
            0.75 * np.exp(-dt * 26.0) * np.sin(2 * np.pi * 165.0 * dt)
            + 0.50 * np.exp(-dt * 34.0) * np.sin(2 * np.pi * 340.0 * dt)
            + 0.35 * np.exp(-dt * 48.0) * bandpass(rng.normal(0, 1, n), 45, 7)
        )
        sig += k_hit * amp
    sig = sig + 0.25 * np.roll(sig, int(SR * 0.11)) + 0.14 * np.roll(sig, int(SR * 0.23))
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "wood_knock.wav"), np.stack([sig, np.roll(sig, 110) * 0.88], axis=-1))

    # 12. paper_rustle.wav (crisp card-stock slide & subtle crackle for shadowbox style)
    dur = 1.4; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    raw = rng.normal(0, 1, n)
    slide = bandpass(raw, 18, 2) * (np.sin(np.pi * t / dur) ** 1.3) * (0.65 + 0.35 * np.sin(2 * np.pi * 4.5 * t))
    crackle = bandpass(rng.normal(0, 1, n), 12, 2) * (rng.random(n) > 0.996).astype(np.float64) * 2.2
    sig = slide + lowpass(crackle, 4) * np.sin(np.pi * t / dur)
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "paper_rustle.wav"), np.stack([sig * 0.92, np.roll(sig, 130) * 0.86], axis=-1))

    print(f"HORROR3_SFX_READY (12 cues): {sfx_dir}")


if __name__ == "__main__":
    default_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "sfx"))
    build_all(default_dir)
