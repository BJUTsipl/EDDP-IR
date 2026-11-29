# Multi-detector analysis: is the TDIR drop a restoration failure or a detector mismatch?

Both TDIR baselines fall below the degraded input in Table 2. A natural objection is that they were
simply scored with the wrong detector: they are *trained* with a detection loss, so their restoration may
be tuned to the head they were trained with, and an unseen frozen YOLOv8x may not see it.

To test this, every method was re-scored **with the detector it was trained against**. If the drop is pure
detector mismatch, the ranking should flip; if it is not, the ranking should survive.

## 1. Results

Five-dataset mean `mAP@0.5:0.95`. Retention is relative to the input row **of the same ruler**.

| Ruler | Input | SR4IR | NOLA-IR | EDDP-IR (Ours) |
|---|---:|---:|---:|---:|
| YOLOv8x, frozen (paper Table 2) | 0.6883 | 0.6497 (94.4%) | 0.5217 (75.8%) | **0.7696 (111.8%)** |
| SR4IR native detector (Faster R-CNN, MobileNetV3-Large-FPN) | 0.1383 | 0.1575 (113.9%) | — | **0.1687 (122.0%)** |
| NOLA-IR native detector (Faster R-CNN, ResNet-50-FPN v2) | 0.6347 | — | 0.7298 (115.0%) | **0.8752 (137.9%)** |

The two TDIR native detectors are the same meta-architecture with a different backbone — MobileNetV3-Large-FPN
(19.41 M parameters) for SR4IR and ResNet-50-FPN v2 (43.71 M) for NOLA-IR — so neither their absolute scores
nor their inputs can be compared across rows.

Per-dataset values for the last ruler:

| Method | SOTS | Rain1400 | RainDrop | Snow100K | Mix | Mean |
|---|---:|---:|---:|---:|---:|---:|
| Input | 0.7246 | 0.7348 | 0.5266 | 0.5121 | 0.6753 | 0.6347 |
| NOLA-IR stage 002 (pixel-L1 warm-up) | 0.8241 | 0.8248 | 0.7913 | 0.6356 | 0.7537 | 0.7659 |
| NOLA-IR stage 008 | 0.7333 | 0.8217 | 0.7450 | 0.6771 | 0.7513 | 0.7457 |
| NOLA-IR stage 009 (full recipe) | 0.7221 | 0.8031 | 0.7407 | 0.6550 | 0.7278 | 0.7298 |
| EDDP-IR (Ours) | 0.9310 | 0.9084 | 0.8861 | 0.7842 | 0.8662 | 0.8752 |

## 2. What it shows

1. **The TDIR baselines are not broken.** On their own detectors both improve over the input
   (+13.9% for SR4IR, +15.0% for NOLA-IR). In-domain retraining worked and the task coupling is real.
2. **The gain does not transfer.** Under the unified frozen YOLOv8x both fall to 94.4% and 75.8% of the
   input. The same checkpoints that help their own head hurt an unseen one.
3. **EDDP-IR wins on every ruler, including the two it was not trained for.** 0.1687 vs 0.1575 on
   SR4IR's detector, and 0.8752 vs 0.7298 on NOLA-IR's — i.e. even on the baselines' home ground, with
   their own detector defining the ground truth, our method is ahead.
4. **EDDP-IR is the only method above the input on all three rulers** (111.8% / 122.0% / 137.9%).

## 3. How each ruler was produced

Absolute values are **not** comparable across rows — the rulers differ in detector architecture, in
class vocabulary, and in the evaluation script. Only the retention inside a row is comparable.

| | Detector | Ground truth | Runner |
|---|---|---|---|
| YOLOv8x | YOLOv8x (COCO), frozen | YOLOv8x on clean targets, conf 0.25 / IoU 0.45 | `ultralytics.val` |
| SR4IR | SR4IR's `net_det` (MobileNetV3-FPN, 8 classes), trained by its own recipe | that detector on clean targets, score ≥ 0.5 | the baseline authors' `pycocotools` loop |
| NOLA-IR | NOLA-IR's Faster R-CNN R50-FPN (COCO-91), trained in its stage 008 | that detector on clean targets, score ≥ 0.5 | `pycocotools` COCOeval |

Two consequences:

* **Within a row** every method shares one detector, one label set and one runner, so the comparison is
  valid.
* **Across rows** nothing is shared. The same restored image scores 0.5282 under YOLOv8x and 0.7457
  under NOLA-IR's detector — a factor of 1.4 — which is why no absolute number in this document should
  be compared with another row's, and why cross-paper comparisons of TDIR mAP are meaningless unless
  the detector is held fixed.

## 4. Caveats

* **RainDrop** carries 58 images and 61 boxes; its per-set ratios move by ±0.05 between reruns. Do not
  build an argument on it.
* **Rain1400** contains 5 of the 7 classes in every ruler, so its mAP averages 5 classes.
* The SR4IR ruler is a much weaker detector overall (input 0.1383), so its ratios have a larger
  relative uncertainty than the other two rows.
* NOLA-IR's own-detector row is reported for its **full recipe (stage 009)**. Stage 002 (its pixel-L1
  warm-up) is a plain L1 restoration network, not a TDIR method; see
  [`tidr_baselines.md`](tidr_baselines.md) for the complete ladder and why it is not used as a
  baseline row.
