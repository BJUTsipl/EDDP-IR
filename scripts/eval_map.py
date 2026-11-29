#!/usr/bin/env python
"""Evaluate a restoration method with a frozen YOLO detector (paper Table 2 protocol).

For each set, the ground truth is a folder of YOLO-format label files that were generated **once**
by the same frozen detector on the clean targets. Every method is scored against that same folder,
so no method is ever measured against its own detections.

Expected input layout:

    <data-root>/
      SOTS/
        input/     degraded images (used only for the "Input" row; optional)
        pred/      images restored by the method
        labels/    ground-truth YOLO txt files, named like the images
      Rain1400/ ...

Usage:

    python eval_map.py --data-root /path/to/root --sets SOTS,RainDrop --out results.csv

The detector is loaded from --weights and is never trained here.
"""

import argparse
import csv
import os
import shutil
import tempfile

import yaml

IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp")
TRAFFIC = [0, 2, 3, 5, 7, 9, 11]          # person, car, motorcycle, bus, truck, traffic light, stop sign


def list_images(d):
    return sorted(f for f in os.listdir(d) if f.lower().endswith(IMG_EXT))


def build_workspace(root, set_name, img_dir, label_dir, ws, copy=False):
    """Lay out images/<split> and labels/<split> the way ultralytics expects."""
    img_out = os.path.join(ws, "images", "val")
    lbl_out = os.path.join(ws, "labels", "val")
    os.makedirs(img_out, exist_ok=True)
    os.makedirs(lbl_out, exist_ok=True)

    n_img = n_lbl = 0
    for f in list_images(img_dir):
        stem = os.path.splitext(f)[0]
        src_lbl = os.path.join(label_dir, stem + ".txt")
        if not os.path.exists(src_lbl):
            continue                      # unlabelled image -> skipped, as in the paper
        dst_img = os.path.join(img_out, f)
        if copy:
            shutil.copy2(os.path.join(img_dir, f), dst_img)
        else:
            if not os.path.exists(dst_img):
                os.symlink(os.path.abspath(os.path.join(img_dir, f)), dst_img)
        shutil.copy2(src_lbl, os.path.join(lbl_out, stem + ".txt"))
        n_img += 1
        n_lbl += 1

    data = {
        "path": os.path.abspath(ws),
        "train": "images/val",
        "val": "images/val",
        "names": {i: n for i, n in enumerate(
            ["person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck",
             "boat", "traffic light", "fire hydrant", "stop sign"])},
    }
    yaml_path = os.path.join(ws, "data.yaml")
    with open(yaml_path, "w") as f:
        yaml.safe_dump(data, f)
    return yaml_path, n_img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True, help="folder containing one subfolder per set")
    ap.add_argument("--sets", default="SOTS,Rain1400,RainDrop,Snow100K,Mix")
    ap.add_argument("--weights", default="yolov8x.pt", help="frozen detector, never fine-tuned here")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--iou", type=float, default=0.45)
    ap.add_argument("--out", default="results.csv")
    ap.add_argument("--copy", action="store_true", help="copy images instead of symlinking")
    ap.add_argument("--keep", action="store_true", help="keep the temporary workspaces")
    args = ap.parse_args()

    from ultralytics import YOLO
    model = YOLO(args.weights)

    rows = []
    for set_name in [s.strip() for s in args.sets.split(",") if s.strip()]:
        base = os.path.join(args.data_root, set_name)
        for cond in ("Input", "Pred"):
            img_dir = os.path.join(base, cond.lower())
            if not os.path.isdir(img_dir):
                continue
            ws = tempfile.mkdtemp(prefix=f"eval_{set_name}_{cond}_")
            try:
                yaml_path, n = build_workspace(base, set_name, img_dir,
                                               os.path.join(base, "labels"), ws, copy=args.copy)
                if n == 0:
                    print(f"  {set_name}-{cond}: no labelled image found, skipped")
                    continue
                m = model.val(data=yaml_path, split="val", conf=args.conf, iou=args.iou,
                              classes=TRAFFIC, verbose=False, plots=False, save_json=False)
                r = m.results_dict
                rows.append({
                    "dataset": set_name, "condition": cond, "images": n,
                    "precision": round(float(r["metrics/precision(B)"]), 4),
                    "recall": round(float(r["metrics/recall(B)"]), 4),
                    "mAP50": round(float(r["metrics/mAP50(B)"]), 4),
                    "mAP50_95": round(float(r["metrics/mAP50-95(B)"]), 4),
                })
                print(f"  {set_name}-{cond}: n={n}  mAP@0.5:0.95={rows[-1]['mAP50_95']:.4f}")
            finally:
                if not args.keep:
                    shutil.rmtree(ws, ignore_errors=True)

    if not rows:
        raise SystemExit("nothing evaluated")

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {args.out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
