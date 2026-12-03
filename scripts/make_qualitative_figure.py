#!/usr/bin/env python3
"""Build a four-column qualitative comparison panel (Input / baseline / Ours / GT).

Layout matches the figures in `figures/qualitative/`: a top row of full images with the
zoom region outlined in red, and a bottom row of 4x crops of that region.

The crop is the 64x64 window with the largest total absolute difference between the
baseline and our result (integral-image search), so the zoom always lands on the place
where the two methods disagree most.

Usage
-----
    python scripts/make_qualitative_figure.py \
        --input  in.png --baseline nola.png --ours ours.png --gt gt.png \
        --out    figures/qualitative/Rain1400_Derain_904_5_nola.png \
        --labels "Input,NOLA-IR,Ours,GT"
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def load_font(size):
    for p in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def best_window(diff, size=64):
    """Return (x0, y0) of the size x size window with the largest summed difference."""
    h, w = diff.shape
    size = min(size, h, w)
    ii = np.zeros((h + 1, w + 1), dtype=np.float64)
    ii[1:, 1:] = diff.cumsum(0).cumsum(1)
    sums = (ii[size:, size:] - ii[:-size, size:] - ii[size:, :-size] + ii[:-size, :-size])
    y, x = np.unravel_index(int(np.argmax(sums)), sums.shape)
    return int(x), int(y), size


def detail_map(img):
    """Local gradient magnitude (high-frequency energy) of a float array."""
    g = img.mean(axis=2) if img.ndim == 3 else img
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = np.abs(g[:, 2:] - g[:, :-2])
    gy[1:-1, :] = np.abs(g[2:, :] - g[:-2, :])
    return gx + gy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--ours", required=True)
    ap.add_argument("--gt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--labels", default="Input,Baseline,Ours,GT")
    ap.add_argument("--height", type=int, default=300, help="height of the top-row panels")
    ap.add_argument("--zoom", type=int, default=4)
    ap.add_argument("--window", choices=["diff", "detail"], default="diff",
                    help="diff: largest |baseline-ours|; detail: most high-frequency detail "
                         "present in ours but missing in the baseline")
    args = ap.parse_args()

    labels = [s.strip() for s in args.labels.split(",")]
    assert len(labels) == 4, "need four labels"

    ims = [Image.open(p).convert("RGB") for p in (args.input, args.baseline, args.ours, args.gt)]
    w, h = ims[0].size
    if any(im.size != (w, h) for im in ims):
        ims = [im if im.size == (w, h) else im.resize((w, h), Image.BICUBIC) for im in ims]

    base = np.asarray(ims[1], dtype=np.float32)
    ours = np.asarray(ims[2], dtype=np.float32)
    if args.window == "detail":
        diff = np.clip(detail_map(ours) - detail_map(base), 0, None)
    else:
        diff = np.abs(base - ours).mean(axis=2)
    x0, y0, cw = best_window(diff)

    # geometry
    disp_h = args.height
    disp_w = max(1, round(w * disp_h / h))
    pad = 10
    left = 52                     # margin for the "Zoom" label
    title_h = 26
    zoom_px = cw * args.zoom
    bottom_h = zoom_px
    canvas_w = left + 4 * disp_w + 5 * pad
    canvas_h = title_h + disp_h + pad + bottom_h + pad
    canvas = Image.new("RGB", (canvas_w, canvas_h), "white")
    draw = ImageDraw.Draw(canvas)
    font = load_font(16)
    small = load_font(15)

    for i, im in enumerate(ims):
        x = left + pad + i * (disp_w + pad)
        # title
        tw = draw.textlength(labels[i], font=font)
        draw.text((x + (disp_w - tw) / 2, 4), labels[i], fill="black", font=font)
        # top panel
        top = im.resize((disp_w, disp_h), Image.LANCZOS)
        canvas.paste(top, (x, title_h))
        # zoom box (scaled)
        sx = disp_w / w
        sy = disp_h / h
        draw.rectangle([x + x0 * sx, title_h + y0 * sy,
                        x + (x0 + cw) * sx, title_h + (y0 + cw) * sy],
                       outline=(255, 0, 0), width=2)
        # bottom panel
        crop = im.crop((x0, y0, x0 + cw, y0 + cw)).resize((zoom_px, zoom_px), Image.NEAREST)
        canvas.paste(crop, (x, title_h + disp_h + pad))
        draw.rectangle([x, title_h + disp_h + pad,
                        x + zoom_px, title_h + disp_h + pad + zoom_px],
                       outline=(255, 0, 0), width=2)

    draw.text((pad, title_h + disp_h + pad + bottom_h / 2 - 8), "Zoom", fill="black", font=small)
    canvas.save(args.out)
    print(f"wrote {args.out}  {canvas_w}x{canvas_h}  zoom=({x0},{y0},{cw})")


if __name__ == "__main__":
    main()
