# Multi-detector analysis: is the TDIR drop a restoration failure or a detector mismatch?

Both TDIR baselines fall below the degraded input in Table 2. A natural objection is that they were
simply scored with the wrong detector: they are *trained* with a detection loss, so their restoration may
be tuned to the head they were trained with, and an unseen frozen YOLOv8x may not see it.

To test this, every method was re-scored **with the detector it was trained against**. If the drop is pure
detector mismatch, the ranking should flip; if it is not, the ranking should survive.

## 1. Results

Five-dataset mean `mAP@0.5:0.95`. Retention is relative to the input **of the same ruler**.

Under the unified frozen YOLOv8x (Table 2) both baselines fall below the input: SR4IR 0.6454 (93.8%),
NOLA-IR 0.5291 (76.9%). Re-scored with **their own** detectors, each improves over its own input. The two
native rulers are reported as two separate tables because they share no cell: the detectors differ in
backbone, in class vocabulary and in ground truth.

**SR4IR evaluated with its native detector** (Faster R-CNN, MobileNetV3-Large-FPN)

| Method | Mean mAP@0.5:0.95 | Retention |
|---|---:|---:|
| Input (no restoration) | 0.1383 | 100.0% |
| SR4IR | 0.1575 | 113.9% |
| EDDP-IR (Ours) | **0.1687** | **122.0%** |

**NOLA-IR evaluated with its native detector** (Faster R-CNN, ResNet-50-FPN v2)

| Method | Mean mAP@0.5:0.95 | Retention |
|---|---:|---:|
| Input (no restoration) | 0.6347 | 100.0% |
| NOLA-IR | 0.7298 | 115.0% |
| EDDP-IR (Ours) | **0.8752** | **137.9%** |

The two native detectors are the same meta-architecture with a different backbone — MobileNetV3-Large-FPN
(19.41 M parameters) for SR4IR and ResNet-50-FPN v2 (43.71 M) for NOLA-IR — so neither their absolute scores
nor their inputs can be compared across the two tables.

Per-dataset values for the NOLA-IR ruler:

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
2. **The gain does not transfer.** Under the unified frozen YOLOv8x both fall to 93.8% and 76.9% of the
   input. The same checkpoints that help their own head hurt an unseen one.
3. **EDDP-IR wins on every ruler, including the two it was not trained for.** 0.1687 vs 0.1575 on
   SR4IR's detector, and 0.8752 vs 0.7298 on NOLA-IR's — i.e. even on the baselines' home ground, with
   their own detector defining the ground truth, our method is ahead.
4. **EDDP-IR is the only method above the input on all three rulers** (111.8% / 122.0% / 137.9%).

## 3. Detector substitution: four quantities that must not be mixed

"Retrain SR4IR with YOLOv8x" can mean four different experiments. Only **A′** is comparable with the
frozen-YOLOv8x column of Table 2; **C** is what a jointly trained detector scores against itself.

| # | Detector during training | Detector at evaluation | SR4IR mean mAP@0.5:0.95 | Comparable with Table 2? |
|---|---|---|---:|---|
| A | FasterRCNN-MobileNetV3 (native) | frozen `yolov8x.pt` | 0.6497 | yes (previous row) |
| **A′** | **YOLOv8x** | **frozen `yolov8x.pt`** | **0.6454** | **yes (current row)** |
| B | FasterRCNN-MobileNetV3 (native) | itself (trained) | 0.1575 | no — different ruler |
| C | YOLOv8x | itself (trained) | 0.2903 | no — different ruler |

Three consequences:

* **Replacing the training detector changes almost nothing**: A → A′ is −0.004 (per-set: SOTS +0.047,
  Rain1400 −0.048, RainDrop −0.040, Snow +0.015, Mix +0.003). The restored images do change — none of the
  2812 outputs is pixel-identical, mean PSNR 25.002 → 25.194 dB — because SR4IR's phase-1 task-driven
  perceptual loss is computed on the detector's FPN features. But the downstream effect is noise-level.
* **The same is true for NOLA-IR**: A → A′ is 0.5217 → 0.5291 (+0.007). Both TDIR methods move by less
  than ±0.02 when their detector is swapped, so detector architecture is *not* what separates them from
  EDDP-IR.
* **C must never be read as "SR4IR got worse"**: B → C rises by 84% (0.1575 → 0.2903) because the
  jointly trained detector is graded by itself. It is a statement about detector strength, not about
  restoration quality, and it belongs in a separate table
  ([`../data/sr4ir_detector_swap.csv`](../data/sr4ir_detector_swap.csv)).

## 4. How each ruler was produced

Absolute values are **not** comparable across rulers — they differ in detector architecture, in
class vocabulary, and in the evaluation script. Only the retention inside one ruler is comparable.

| | Detector | Ground truth | Runner |
|---|---|---|---|
| YOLOv8x | YOLOv8x (COCO), frozen | YOLOv8x on clean targets, conf 0.25 / IoU 0.45 | `ultralytics.val` |
| SR4IR | SR4IR's `net_det` (MobileNetV3-FPN, 8 classes), trained by its own recipe | that detector on clean targets, score ≥ 0.5 | the baseline authors' `pycocotools` loop |
| NOLA-IR | NOLA-IR's Faster R-CNN R50-FPN (COCO-91), trained in its stage 008 | that detector on clean targets, score ≥ 0.5 | `pycocotools` COCOeval |

Two consequences:

* **Within one ruler** every method shares one detector, one label set and one runner, so the comparison is
  valid.
* **Across rulers** nothing is shared. The same restored image scores 0.5282 under YOLOv8x and 0.7457
  under NOLA-IR's detector — a factor of 1.4 — which is why no absolute number in this document should
  be compared with another ruler's, and why cross-paper comparisons of TDIR mAP are meaningless unless
  the detector is held fixed.

## 5. Caveats

* **RainDrop** carries 58 images and 61 boxes; its per-set ratios move by ±0.05 between reruns. Do not
  build an argument on it.
* **Rain1400** contains 5 of the 7 classes in every ruler, so its mAP averages 5 classes.
* The SR4IR ruler is a much weaker detector overall (input 0.1383), so its ratios have a larger
  relative uncertainty than the other two rulers.
* NOLA-IR's own-detector result is reported for its **full recipe (stage 009)**. Stage 002 (its pixel-L1
  warm-up) is a plain L1 restoration network, not a TDIR method; see
  [`tidr_baselines.md`](tidr_baselines.md) for the complete ladder and why it is not used as a
  baseline row.
