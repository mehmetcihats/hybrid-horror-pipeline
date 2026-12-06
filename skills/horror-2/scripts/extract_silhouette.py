"""
Extracts crisp transparent RGBA pitch-black silhouettes from black-ink-on-white AI illustrations.
Uses FFmpeg rawvideo decode + NumPy smooth anti-aliased luminance-to-alpha matting + pure Python
PNG writer (zero PIL/cv2 dependency!). Also supports optional warm lantern glow & eerie eyes!
"""
import argparse
import os
import struct
import subprocess
import zlib
import numpy as np


def read_image_rgba(path: str, target_w: int, target_h: int) -> np.ndarray:
    """Decode any PNG/JPG to (target_h, target_w, 4) uint8 RGBA fitted cleanly inside target box."""
    vf = f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2:color=white"
    res = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", path,
            "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgba", "-"
        ],
        capture_output=True, check=True,
    )
    return np.frombuffer(res.stdout, dtype=np.uint8).reshape((target_h, target_w, 4)).copy()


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


def extract_silhouette(src_path: str, out_path: str, w: int, h: int, add_eyes: bool = False, trim_pad: bool = True, lantern_xy=None):
    rgba = read_image_rgba(src_path, w, h)
    # Luminance (0 = pure black ink, 255 = pure white bg)
    lum = (0.299 * rgba[:, :, 0] + 0.587 * rgba[:, :, 1] + 0.114 * rgba[:, :, 2]).astype(np.float32)

    # Smooth anti-aliased alpha curve: <120 => solid opaque (255), >215 => transparent (0)
    alpha = np.clip((215.0 - lum) / (215.0 - 115.0), 0.0, 1.0)
    alpha = np.power(alpha, 1.25)

    if trim_pad:
        alpha[:4, :] = 0.0
        alpha[-4:, :] = 0.0
        alpha[:, :4] = 0.0
        alpha[:, -4:] = 0.0

    out = np.zeros((h, w, 4), dtype=np.uint8)

    # Optional warm glowing oil lantern BEHIND the black silhouette cage!
    if lantern_xy is not None:
        lx, ly = int(w * lantern_xy[0]), int(h * lantern_xy[1])
        yy, xx = np.ogrid[:h, :w]
        dist = np.sqrt(((xx - lx) ** 2 + (yy - ly) ** 2).astype(np.float32))
        halo = np.clip(1.0 - dist / (w * 0.28), 0.0, 1.0) ** 2.1
        core = np.clip(1.0 - dist / (w * 0.065), 0.0, 1.0) ** 1.5
        glow_a = np.clip(halo * 0.85 + core * 0.95, 0.0, 1.0)
        out[:, :, 0] = np.clip(255 * (0.95 + 0.05 * core), 0, 255).astype(np.uint8)
        out[:, :, 1] = np.clip(158 + 92 * core, 0, 255).astype(np.uint8)
        out[:, :, 2] = np.clip(45 + 150 * core, 0, 255).astype(np.uint8)
        out[:, :, 3] = (glow_a * 255.0).astype(np.uint8)

    # Composite crisp charcoal-black ink (#060506) OVER any lantern glow so lantern cage stays razor sharp!
    ink_a = alpha[:, :, None]
    dst_a = (out[:, :, 3:4].astype(np.float32) / 255.0)
    out_a = ink_a + dst_a * (1.0 - ink_a)
    safe_a = np.maximum(out_a, 1e-6)
    ink_rgb = np.array([6.0, 5.0, 6.0], dtype=np.float32)
    dst_rgb = out[:, :, :3].astype(np.float32)
    comp_rgb = (ink_rgb * ink_a + dst_rgb * dst_a * (1.0 - ink_a)) / safe_a
    out[:, :, :3] = np.clip(comp_rgb, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(out_a[:, :, 0] * 255.0, 0, 255).astype(np.uint8)

    if add_eyes:
        ys, xs = np.where(alpha > 0.78)
        if len(ys) > 0:
            y_min, y_max = ys.min(), ys.max()
            head_y = int(y_min + (y_max - y_min) * 0.148)
            row_xs = xs[np.abs(ys - head_y) < 12]
            if len(row_xs) > 0:
                cx = int(np.median(row_xs))
                yy, xx = np.ogrid[:h, :w]
                for dx in (-15, 15):
                    mask = ((xx - (cx + dx)) ** 2) / 18.0 + ((yy - head_y) ** 2) / 8.0 <= 1.0
                    out[mask, 0] = 220
                    out[mask, 1] = 236
                    out[mask, 2] = 255
                    out[mask, 3] = 225

    write_png_rgba(out_path, out)
    cov = (alpha > 0.5).mean() * 100.0
    print(f"SILHOUETTE_EXTRACTED: {out_path} ({w}x{h}, ink={cov:.1f}%)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--w", type=int, default=560)
    p.add_argument("--h", type=int, default=1000)
    p.add_argument("--eyes", action="store_true")
    p.add_argument("--no-trim", action="store_true")
    p.add_argument("--lantern-xy", default="", help="Optional normalized x,y e.g. 0.75,0.41 for warm oil lantern glow")
    args = p.parse_args()
    lxy = tuple(float(v) for v in args.lantern_xy.split(",")) if args.lantern_xy else None
    extract_silhouette(args.src, args.out, args.w, args.h, add_eyes=args.eyes, trim_pad=not args.no_trim, lantern_xy=lxy)


if __name__ == "__main__":
    main()
