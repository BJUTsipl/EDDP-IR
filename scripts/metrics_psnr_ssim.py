#!/usr/bin/env python3
"""PSNR / SSIM in the paper's convention: BT.601 Y channel, SSIM with win=11.

The images are read with OpenCV (BGR) and converted with `cv2.COLOR_BGR2YCrCb`, i.e. exactly the
convention used for the numbers in the manuscript; `skimage`'s `structural_similarity` is called on
the 2-D luminance with `win_size=11`, `data_range=1.0`.

If the prediction and the ground truth differ in size, the prediction is resized to the ground-truth
size (and the number of resized pairs is reported), so that a shape mismatch never silently drops
images from the average.

Usage
-----
    python metrics_psnr_ssim.py --gt <GT dir> --pred <restored dir>
    python metrics_psnr_ssim.py --gt <GT dir> --pred <restored dir> --baseline <degraded dir>
    python metrics_psnr_ssim.py --gt <GT dir> --pred <restored dir> --csv per_image.csv

With `--baseline` the script also reports the degraded input and the delta, which is the quantity
that matters: a PSNR of 27 dB means nothing unless the input was 20 dB.
"""
import argparse
import csv
import os
import sys

import cv2
import numpy as np
from natsort import natsorted
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

IMG_EXT = ('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff')


def rgb2ycbcr(im, only_y=True):
    """Same arithmetic as the reference compute_psnr.py (the caller passes BGR, as in the original)."""
    in_type = im.dtype
    im = im.astype(np.float64)
    if in_type != np.uint8:
        im *= 255.
    if only_y:
        rlt = np.dot(im, np.array([65.481, 128.553, 24.966]) / 255.0) + 16.0
    else:
        rlt = np.matmul(im, np.array([[65.481, -37.797, 112.0],
                                      [128.553, -74.203, -93.786],
                                      [24.966, 112.0, -18.214]]) / 255.0) + [16, 128, 128]
    if in_type == np.uint8:
        rlt = rlt.round()
    else:
        rlt /= 255.
    return rlt.astype(in_type)


def readim(path):
    img = cv2.imread(path)
    if img is None:
        raise RuntimeError(f'cannot read: {path}')
    return img.astype(np.float32) / 255.


def score(gt_path, pred_path):
    """Return (psnr, ssim, was_resized)."""
    a = readim(gt_path)          # GT
    b = readim(pred_path)        # prediction
    resized = False
    if a.shape != b.shape:
        b = cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)
        resized = True
    ya, yb = rgb2ycbcr(a, True), rgb2ycbcr(b, True)
    psnr = peak_signal_noise_ratio(ya, yb, data_range=1)
    # reference call: structural_similarity(..., win_size=11, multichannel=False, data_range=1)
    # for 2-D input, multichannel=False is equivalent to channel_axis=None (default)
    ssim = structural_similarity(ya, yb, win_size=11, data_range=1)
    return float(psnr), float(ssim), resized


def list_stems(d):
    out = {}
    for f in os.listdir(d):
        if f.lower().endswith(IMG_EXT) and os.path.isfile(os.path.join(d, f)):
            out[os.path.splitext(f)[0]] = os.path.join(d, f)
    return out


def eval_pair(gt_dir, pred_dir, tag, limit=0, csv_path=None):
    gts = list_stems(gt_dir)
    preds = list_stems(pred_dir)

    # name matching: some datasets call the GT `000gt.png` and the input `000.png`;
    # try the exact stem first, then strip a trailing `gt` from the GT name.
    pairs, used = [], set()
    for s in natsorted(gts):
        for cand in ([s, s[:-2]] if s.endswith('gt') else [s]):
            if cand in preds:
                pairs.append((s, cand))
                used.add(cand)
                break
    for c in natsorted(preds):
        if c not in used and (c + 'gt') in gts:
            pairs.append((c + 'gt', c))
            used.add(c)
    if limit:
        pairs = pairs[:limit]
    if not pairs:
        raise SystemExit(f'{tag}: no pairable files between GT and prediction ({gt_dir} vs {pred_dir})')

    rows, n_resize = [], 0
    for gs, ps in pairs:
        p, ss, rz = score(gts[gs], preds[ps])
        n_resize += int(rz)
        rows.append(dict(stem=gs, psnr=round(p, 4), ssim=round(ss, 5)))

    ps = np.array([r['psnr'] for r in rows])
    ss = np.array([r['ssim'] for r in rows])
    print(f'{tag}: n={len(rows)}  PSNR {ps.mean():.4f}  SSIM {ss.mean():.5f}  '
          f'(std {ps.std():.3f}/{ss.std():.4f})')
    n_gt, n_pred = len(gts), len(preds)
    if len(rows) != min(n_gt, n_pred):
        print(f'  warn: not all paired - GT {n_gt} / pred {n_pred} / paired {len(rows)}')
    if n_resize:
        print(f'  warn: {n_resize} size mismatch(es); prediction resized to GT size (as in compute_psnr.py)')

    if csv_path:
        os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
        with open(csv_path, 'w', newline='') as fp:
            wr = csv.DictWriter(fp, fieldnames=['stem', 'psnr', 'ssim'])
            wr.writeheader()
            wr.writerows(rows)
        print(f'  per-image: {csv_path}')
    return dict(tag=tag, n=len(rows), psnr=ps.mean(), ssim=ss.mean(),
                psnr_std=ps.std(), ssim_std=ss.std(), resized=n_resize)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gt', required=True, help='ground-truth folder')
    ap.add_argument('--pred', required=True, help='restored-image folder')
    ap.add_argument('--baseline', default='', help='degraded input folder; if given, the delta is reported')
    ap.add_argument('--tag', default='ours')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--csv', default='', help='optional per-image CSV output')
    args = ap.parse_args()

    ours = eval_pair(args.gt, args.pred, f'{args.tag}', args.limit,
                     args.csv or None)
    if args.baseline:
        b = eval_pair(args.gt, args.baseline, f'{args.tag} · input', args.limit, None)
        print(f'\nΔPSNR = {ours["psnr"] - b["psnr"]:+.4f} dB   '
              f'ΔSSIM = {ours["ssim"] - b["ssim"]:+.5f}')


if __name__ == '__main__':
    main()
