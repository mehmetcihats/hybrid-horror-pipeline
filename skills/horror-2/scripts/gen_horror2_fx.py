"""
Generates crisp transparent RGBA atmospheric horror FX layers for Horror 2 v2.1:
  - fx_dust_motes_warm.png : Tall tileable drifting warm incense/dust motes (1080x2400)
  - fx_dust_motes_cold.png : Tall tileable ghostly pale cold ash/mist specks (1080x2400)
  - fx_soil_clod.png       : Falling dark wet soil clump + trailing crumbs (220x320)
  - fx_dark_tunnel.png     : Heavy creeping peripheral shadow vignette (1080x1920)
  - fx_lantern_halo.png    : Soft pulsing warm oil-lamp glow halo (360x360)
Pure NumPy + stdlib zlib PNG writer (zero extra dependencies!).
"""
import os
import struct
import zlib
import numpy as np


def write_png_rgba(path: str, img: np.ndarray):
    h, w, c = img.shape
    assert c == 4 and img.dtype == np.uint8

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))
    ihdr = struct.pack("!IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def make_dust_sheet(w: int, h: int, color_rgb, seed: int, count: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    for _ in range(count):
        cx = int(rng.integers(30, w - 30))
        cy = int(rng.integers(30, h - 30))
        rad = float(rng.uniform(3.5, 11.0))
        peak = float(rng.uniform(0.22, 0.72))
        r_i = int(np.ceil(rad * 2.2))
        y0, y1 = max(0, cy - r_i), min(h, cy + r_i + 1)
        x0, x1 = max(0, cx - r_i), min(w, cx + r_i + 1)
        yy, xx = np.ogrid[y0:y1, x0:x1]
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2).astype(np.float32)
        blob = peak * np.exp(-d2 / (2.0 * (rad * 0.48) ** 2))
        acc[y0:y1, x0:x1] = np.maximum(acc[y0:y1, x0:x1], blob)
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[:, :, 0] = color_rgb[0]
    out[:, :, 1] = color_rgb[1]
    out[:, :, 2] = color_rgb[2]
    out[:, :, 3] = np.clip(acc * 255.0, 0, 255).astype(np.uint8)
    return out


def make_soil_clod() -> np.ndarray:
    w, h = 240, 340
    rng = np.random.default_rng(77)
    alpha = np.zeros((h, w), dtype=np.float32)
    yy, xx = np.ogrid[:h, :w]
    # Main irregular mud clod at bottom + scattered falling dirt crumbs trailing above!
    blobs = [
        (120, 265, 36, 26, 0.96),
        (102, 255, 22, 18, 0.92),
        (138, 258, 24, 17, 0.90),
        (118, 232, 14, 12, 0.82),
        (95,  212, 9,  8,  0.75),
        (142, 198, 10, 9,  0.72),
        (115, 168, 7,  7,  0.65),
        (132, 134, 6,  6,  0.55),
        (104, 102, 5,  5,  0.48),
        (124, 64,  4,  4,  0.38),
    ]
    for cx, cy, rx, ry, pk in blobs:
        d = ((xx - cx) / float(rx)) ** 2 + ((yy - cy) / float(ry)) ** 2
        m = np.clip(1.0 - d, 0.0, 1.0) ** 0.45 * pk
        alpha = np.maximum(alpha, m)
    # Add fine soil spray specks
    for _ in range(28):
        cx = int(rng.integers(70, 175))
        cy = int(rng.integers(55, 290))
        rad = float(rng.uniform(2.0, 5.5))
        d = ((xx - cx) ** 2 + (yy - cy) ** 2) / (rad ** 2)
        alpha = np.maximum(alpha, np.clip(1.0 - d, 0.0, 1.0) * 0.72)

    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[:, :, 0] = 20
    out[:, :, 1] = 15
    out[:, :, 2] = 11
    out[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return out


def make_dark_tunnel(w: int = 1080, h: int = 1920) -> np.ndarray:
    yy, xx = np.ogrid[:h, :w]
    nx = (xx - w * 0.5) / (w * 0.52)
    ny = (yy - h * 0.48) / (h * 0.52)
    r = np.sqrt(nx ** 2 + ny ** 2).astype(np.float32)
    # Clear center, heavy creeping shadow edges closing in around viewer
    a = np.clip((r - 0.52) / 0.62, 0.0, 1.0) ** 1.75 * 0.88
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[:, :, 0] = 3
    out[:, :, 1] = 4
    out[:, :, 2] = 6
    out[:, :, 3] = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    return out


def make_lantern_halo(size: int = 380) -> np.ndarray:
    yy, xx = np.ogrid[:size, :size]
    c = size * 0.5
    d = np.sqrt(((xx - c) ** 2 + (yy - c) ** 2).astype(np.float32)) / (size * 0.5)
    a = np.clip(1.0 - d, 0.0, 1.0) ** 2.3 * 0.55
    out = np.zeros((size, size, 4), dtype=np.uint8)
    out[:, :, 0] = 255
    out[:, :, 1] = 165
    out[:, :, 2] = 52
    out[:, :, 3] = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    return out


def build_all(assets_dir: str):
    os.makedirs(assets_dir, exist_ok=True)
    write_png_rgba(os.path.join(assets_dir, "fx_dust_motes_warm.png"), make_dust_sheet(1080, 2600, (255, 214, 140), 101, 130))
    write_png_rgba(os.path.join(assets_dir, "fx_dust_motes_cold.png"), make_dust_sheet(1080, 2600, (195, 222, 250), 202, 130))
    write_png_rgba(os.path.join(assets_dir, "fx_soil_clod.png"), make_soil_clod())
    write_png_rgba(os.path.join(assets_dir, "fx_dark_tunnel.png"), make_dark_tunnel())
    write_png_rgba(os.path.join(assets_dir, "fx_lantern_halo.png"), make_lantern_halo())
    print(f"HORROR2_FX_LAYERS_READY: {assets_dir}")


if __name__ == "__main__":
    default_assets = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets"))
    build_all(default_assets)
