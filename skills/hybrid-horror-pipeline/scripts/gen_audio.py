"""Generate a 10-second atmospheric horror ambient soundscape (48kHz stereo WAV)."""
import argparse
import os
import wave
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--work-dir", default="work", help="Working directory for generated audio")
parser.add_argument("--duration", type=float, default=10.0, help="Duration in seconds")
args = parser.parse_args()

OUT_PATH = os.path.join(os.path.abspath(args.work_dir), "audio", "horror_ambient.wav")
os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)

SR = 48000
DUR = args.duration
N = int(SR * DUR)
t = np.linspace(0, DUR, N, endpoint=False, dtype=np.float64)
rng = np.random.default_rng(42)

# Deep eerie low drone + minor second tension swell in second half
drone = (
    0.16 * np.sin(2 * np.pi * 55.0 * t)
    + 0.10 * np.sin(2 * np.pi * 82.4 * t + 0.3 * np.sin(2 * np.pi * 0.25 * t))
    + 0.06 * np.sin(2 * np.pi * 110.0 * t)
)
half = DUR * 0.45
tension_env = np.clip((t - half) / max(1.0, DUR * 0.35), 0.0, 1.0) ** 1.6
dissonance = tension_env * (
    0.09 * np.sin(2 * np.pi * 116.54 * t)
    + 0.05 * np.sin(2 * np.pi * 233.08 * t)
)

# Filtered sea-wind gusts
white = rng.normal(0, 1, N)
kernel = np.ones(64) / 64.0
wind_raw = np.convolve(np.convolve(white, kernel, mode="same"), kernel, mode="same")
wind_raw /= np.max(np.abs(wind_raw)) + 1e-9
wind_gust = 0.35 + 0.65 * (0.5 - 0.5 * np.cos(2 * np.pi * 0.22 * t))
wind = 0.20 * wind_raw * wind_gust

# Distant wooden creak around midpoint
creak_t = DUR * 0.53
creak_env = np.exp(-((t - creak_t) ** 2) / (2 * 0.18 ** 2))
creak_freq = 320.0 + 140.0 * np.sin(2 * np.pi * 6.0 * t)
creak = 0.07 * creak_env * np.sin(2 * np.pi * np.cumsum(creak_freq) / SR)

# Slow heartbeat thumps in second half
beats = np.zeros(N)
bt = DUR * 0.60
while bt < DUR - 0.6:
    for offset in (0.0, 0.28):
        b = bt + offset
        env = np.exp(-np.maximum(0, t - b) * 18.0) * (t >= b)
        beats += 0.20 * env * np.sin(2 * np.pi * 48.0 * np.maximum(0, t - b))
    bt += 1.3

fade_in = np.clip(t / 0.6, 0.0, 1.0)
fade_out = np.clip((DUR - t) / 0.8, 0.0, 1.0)
env_master = fade_in * fade_out

left = (drone + dissonance + wind * 1.05 + creak * 0.8 + beats) * env_master
right = (drone + dissonance * 0.9 + wind * 0.95 + creak * 1.15 + beats) * env_master

stereo = np.tanh(np.stack([left, right], axis=-1) * 1.1) * 0.85
pcm = (stereo * 32767.0).astype(np.int16)

with wave.open(OUT_PATH, "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

print(f"AUDIO_READY: {OUT_PATH}")
