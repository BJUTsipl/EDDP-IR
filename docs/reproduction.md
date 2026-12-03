# Reproducing the numbers

## 0. Requirements

```bash
python >= 3.9
torch, torchvision
ultralytics >= 8.1          # YOLOv8x detector
pycocotools                 # only for the native-detector rows
opencv-python, scikit-image, numpy   # PSNR / SSIM
```

A single 24 GB GPU is enough for evaluation (no training is involved). Everything also runs on CPU,
about 0.35 s per 640×640 image.

## 1. Data layout

Create one folder per benchmark, each containing the degraded input, the clean target and the
restored output of a method:

```
<data-root>/
  SOTS/
    input/          degraded images        (the "Input" row)
    target/         clean images           (used only to build the ground truth)
    pred/           restored images        (the method being evaluated)
    labels/         ground-truth YOLO txt  (shared by every method)
  Rain1400/ ...
```

`scripts/eval_map.py` consumes exactly this layout. Image names in `pred/`, `input/` and `labels/`
must share the same stem (`0001.png` ↔ `0001.txt`); images without a label file are skipped, which is
what the paper does.

## 2. Build the ground truth (once)

```python
from ultralytics import YOLO
model = YOLO("yolov8x.pt")                      # frozen COCO weights, never fine-tuned
model.predict(source="SOTS/target", conf=0.25, iou=0.45,
              classes=[0, 2, 3, 5, 7, 9, 11], save_txt=True, save_conf=False)
```

Move the resulting `labels/` next to the images. **Do this once per set and reuse it for every method**
— regenerating labels per restored image would score each method against its own detections.

## 3. Evaluate

```bash
python scripts/eval_map.py \
    --data-root <data-root> \
    --sets SOTS,Rain1400,RainDrop,Snow100K,Mix \
    --weights yolov8x.pt \
    --out results.csv
```

One row per set and condition with `P / R / mAP@0.5 / mAP@0.5:0.95`. The settings are the ones in
[`protocol.md`](protocol.md): `conf=0.25`, `iou=0.45`, seven traffic classes.

Sanity check: on RainDrop with the Table 2 row (NOLA-IR stage 009, YOLOv8x head) as `pred/`, the script
returns

```
mAP@0.5:0.95 = 0.4083   mAP@0.5 = 0.4722   P = 0.744   R = 0.450
```

which matches `data/table2_downstream_yolov8x.csv`. The same stage with its original Faster R-CNN head gives
0.3779 — that is the pre-substitution value, not the Table 2 row.

## 4. PSNR / SSIM

```bash
python scripts/metrics_psnr_ssim.py \
    --gt   SOTS/target \
    --pred SOTS/pred \
    --baseline SOTS/input \
    --tag  SOTS
```

PSNR is computed on the BT.601 **Y** channel and SSIM with `win_size=11` on the same luminance, which
is the convention used in the manuscript. Passing `--baseline` also prints the degraded input and the
delta — always report the delta, because an absolute PSNR is meaningless without it.

## 5. Qualitative figures

The four-column panels are generated, not assembled by hand:

```bash
python scripts/make_qualitative_figure.py \
    --input    SOTS/input/337.jpg \
    --baseline results/NOLA_ours_yolodet_009/SOTS_Dehaze/337.png \
    --ours     results/jty_results/Dehaze/337.png \
    --gt       SOTS/target/337.png \
    --out      figures/qualitative/SOTS_Dehaze_337_nola.png \
    --labels   "Input,NOLA-IR,Ours,GT" \
    --window   detail
```

`--window detail` places the 64×64 crop where high-frequency energy is present in `--ours` but missing in
`--baseline`; the default `--window diff` uses the largest absolute difference instead. Every panel keeps the
same geometry, so figures from different methods can be placed side by side.

## 6. What is not in this repository

* **Restored images.** Every method's outputs (≈2.8k images per method, 1.8 GB for ours) are available
  on request; they are excluded here to keep the repository light.
* **Training code.** It will be released after acceptance. The training pairs are described in the
  paper.
* **Model weights.** NOLA-IR's inference checkpoints are attached to the `tdir-weights-v1` release (see
  [`weights.md`](weights.md)); SR4IR's retrained weights and the task-specific baselines are available on
  request; EDTR and TaskTok use the checkpoints released by their authors.

## 7. Troubleshooting

* `ignoring corrupt image/label` from `ultralytics`: a stale workspace from a previous run is being
  reused. Delete the generated `eval_*` temp folders and rerun.
* A set evaluates to `n=0`: image stems and label stems do not match. Check for a `_gt` suffix or a
  different zero-padding between `pred/` and `labels/`.
* Numbers that are consistently ~0.03 higher than the paper: a different evaluation script is being
  used. See caveat 4 in [`protocol.md`](protocol.md).
