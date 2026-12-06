"""
Horror 2 SFX Library Builder (48kHz Stereo WAV)
Generates realistic multi-layered horror foley cues if external CC0 WAVs are not provided:
  - door_creak.wav       (resonant slow wooden hinge friction)
  - soil_drop_thud.wav   (wet mud clod impact + gravel scatter + sub thump)
  - deep_breath.wav      (chilling slow hollow breath exhale in dark chamber)
  - distant_gong.wav     (Javanese pelog bronze gong strike with long eerie shimmer)
  - kentongan_bamboo.wav (hollow Javanese bamboo night-watch strike)
  - wet_footsteps.wav    (running footsteps on wet dark earth)
  - wind_gust_chill.wav  (sudden eerie cold wind swell)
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
    rng = np.random.default_rng(2026)

    # 1. door_creak.wav (2.4s slow eerie wooden door creak)
    dur = 2.4; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    # Stick-slip impulse train modulated slowly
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

    # 2. soil_drop_thud.wav (1.8s wet soil clump hitting ground + tiny pebble scatter)
    dur = 1.8; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    thud = np.exp(-t * 14.0) * np.sin(2 * np.pi * (95.0 * np.exp(-t * 4.0) + 38.0) * t)
    splat_noise = bandpass(rng.normal(0, 1, n), 120, 8) * np.exp(-t * 9.0)
    scatter = np.zeros(n)
    for pt in (0.12, 0.21, 0.34, 0.46, 0.62):
        e = np.exp(-np.maximum(0, t - pt) * 38.0) * (t >= pt)
        scatter += 0.35 * e * bandpass(rng.normal(0, 1, n), 30, 3)
    sig = 0.80 * thud + 0.55 * splat_noise + 0.45 * scatter
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "soil_drop_thud.wav"), np.stack([sig, np.roll(sig, 90) * 0.92], axis=-1))

    # 3. deep_breath.wav (3.2s chilling hollow breath exhale in dark chamber)
    dur = 3.2; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    raw = rng.normal(0, 1, n)
    form1 = bandpass(raw, 95, 22) * 1.4
    form2 = bandpass(raw, 36, 9) * 0.75
    throat = 0.14 * np.sin(2 * np.pi * (88.0 - 18.0 * (t / dur)) * t) * (0.6 + 0.4 * lowpass(rng.normal(0, 1, n), 400))
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4
    sig = (form1 + form2 + throat) * env
    # Subtle chamber echo
    sig = sig + 0.32 * np.roll(sig, int(SR * 0.16)) + 0.18 * np.roll(sig, int(SR * 0.34))
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "deep_breath.wav"), np.stack([sig * 0.9, np.roll(sig, 220) * 0.85], axis=-1))

    # 4. distant_gong.wav (5.0s eerie Javanese pelog bronze gong shimmer)
    dur = 5.0; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    wobble = 1.0 + 0.008 * np.sin(2 * np.pi * 2.2 * t)
    gong = (
        0.70 * np.exp(-t * 0.55) * np.sin(2 * np.pi * 73.4 * t) * (0.75 + 0.25 * np.sin(2 * np.pi * 1.8 * t))
        + 0.42 * np.exp(-t * 0.80) * np.sin(2 * np.pi * 146.8 * wobble * t)
        + 0.22 * np.exp(-t * 1.35) * np.sin(2 * np.pi * 233.1 * t)
        + 0.12 * np.exp(-t * 2.20) * np.sin(2 * np.pi * 392.0 * t)
    )
    attack = np.clip(t / 0.035, 0, 1)
    sig = gong * attack
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "distant_gong.wav"), np.stack([sig, np.roll(sig, 350) * 0.94], axis=-1))

    # 5. wet_footsteps.wav (3.2s hurried footsteps fading away on wet ground)
    dur = 3.2; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    sig = np.zeros(n)
    for i, st in enumerate(np.linspace(0.15, 2.75, 8)):
        vol = 1.0 - i * 0.09
        dt = np.maximum(0, t - st)
        m = (t >= st)
        step = (
            0.7 * np.exp(-dt * 24.0) * np.sin(2 * np.pi * 78.0 * dt)
            + 0.5 * np.exp(-dt * 18.0) * bandpass(rng.normal(0, 1, n), 80, 6)
        ) * m * vol
        sig += step
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "wet_footsteps.wav"), np.stack([sig, np.roll(sig, 140) * 0.9], axis=-1))

    # 6. wind_gust_chill.wav (3.0s sudden eerie wind swell)
    dur = 3.0; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    w = bandpass(rng.normal(0, 1, n), 180, 18) * (np.sin(np.pi * t / dur) ** 1.6)
    whistle = 0.20 * np.sin(2 * np.pi * (410 + 75 * np.sin(np.pi * t / dur)) * t) * (np.sin(np.pi * t / dur) ** 2.2)
    sig = w + whistle
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "wind_gust_chill.wav"), np.stack([sig, np.roll(sig, 600) * 0.88], axis=-1))

    # 7. kentongan_bamboo.wav (2.0s hollow Javanese bamboo slit-drum warning strike)
    dur = 2.0; n = int(SR * dur); t = np.linspace(0, dur, n, endpoint=False)
    sig = np.zeros(n)
    for st in (0.05, 0.38, 0.72, 1.05):
        dt = np.maximum(0, t - st)
        hit = (t >= st) * (
            0.8 * np.exp(-dt * 16.0) * np.sin(2 * np.pi * 435.0 * dt)
            + 0.45 * np.exp(-dt * 22.0) * np.sin(2 * np.pi * 890.0 * dt)
            + 0.25 * np.exp(-dt * 12.0) * np.sin(2 * np.pi * 218.0 * dt)
        )
        sig += hit
    sig /= np.max(np.abs(sig)) + 1e-9
    save_wav(os.path.join(sfx_dir, "kentongan_bamboo.wav"), np.stack([sig, np.roll(sig, 120) * 0.9], axis=-1))

    print(f"HORROR2_SFX_READY: {sfx_dir}")


if __name__ == "__main__":
    default_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "sfx"))
    build_all(default_dir)
