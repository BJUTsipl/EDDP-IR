# EDDP-IR

Official repository for **EDDP-IR: Encoder-Decoder Dual Prompt Learning for All-in-One Image Restoration**.

> [!NOTE]
> The paper has received a **major revision** decision from *Pattern Recognition* after the first round of review.
> The complete training code will be released after acceptance — click **Watch → Releases only** to be notified.

> [!IMPORTANT]
> **Scope.** This repository exists to make the **TDIR comparison** (SR4IR, NOLA-IR, EDTR, TaskTok) and the
> downstream-perception protocol behind Table 2 fully inspectable: every number, threshold, label file and
> script needed to re-derive those rows is here. Third-party baseline checkpoints (GridFormer, BaryIR) are
> **not** redistributed — those rows come from retraining the released code on our own 20k pairs. Restored
> images of any method are available on request.

This repository currently hosts **every number and protocol behind the downstream-perception study** of the paper,
so that the comparison against general-restoration and Task-Driven Image Restoration (TDIR) baselines can be
inspected and reproduced without waiting for the training code.

---

## Downstream object detection (paper Table 2)

All methods are **retrained in-domain on our 20k weather pairs** and evaluated with the **same frozen YOLOv8x**
detector, the same pseudo-labels and the same confidence/IoU thresholds. For the two TDIR baselines the
*trainable* detector is also YOLOv8x, so detector architecture is identical in training and evaluation.
`mAP` is `mAP@0.5:0.95`. `Ret.` is the five-dataset mean divided by the degraded input (`Input`), i.e. the
fraction of the no-restoration baseline that a method preserves.

| Method | SOTS | Rain1400 | RainDrop | Snow100K | Mix | Mean | Ret. |
|---|---:|---:|---:|---:|---:|---:|---:|
| Input (no restoration) | 0.7721 | 0.7331 | 0.5989 | 0.6307 | 0.7066 | 0.6883 | 100.0% |
| SR4IR (TDIR, alternating) | 0.7271 | 0.6182 | 0.6410 | 0.5943 | 0.6464 | 0.6454 | 93.8% |
| NOLA-IR (TDIR, sequential) | 0.4676 | 0.7205 | 0.4083 | 0.5374 | 0.5116 | 0.5291 | 76.9% |
| GridFormer | 0.7501 | 0.8502 | 0.6586 | 0.7034 | 0.7529 | 0.7430 | 108.0% |
| BaryIR | 0.7705 | 0.8845 | 0.7111 | 0.7084 | 0.7618 | 0.7673 | 111.5% |
| **EDDP-IR (Ours)** | **0.7765** | **0.8931** | 0.6566 | **0.7401** | **0.7817** | **0.7696** | **111.8%** |

Three observations that the table supports:

1. **EDDP-IR is the only method that improves over the degraded input on all five benchmarks.**
   GridFormer and BaryIR improve on four, SR4IR on one, NOLA-IR on none.
2. It obtains the highest `mAP@0.5:0.95` on **four of five** benchmarks (BaryIR leads on RainDrop).
3. Both TDIR baselines fall **below** the no-restoration input under a unified detector, even though
   they are trained with detection in the loop — see the multi-detector analysis below for why.

Per-dataset P / R / mAP are in [`data/table2_downstream_yolov8x.csv`](data/table2_downstream_yolov8x.csv).
The same two TDIR rows with their **original** detectors (`FasterRCNN-MobileNetV3` for SR4IR, `Faster
R-CNN ResNet-50-FPN` for NOLA-IR) are 0.6497 and 0.5217 respectively; replacing the training detector
moves them by −0.004 and +0.007, i.e. detector substitution is not what separates them from EDDP-IR.

---

## Why do the TDIR baselines drop below the input?

They do **not** drop because they fail to restore. Re-scored with **their own** detection head, both of
them improve over the input — SR4IR by 13.9%, NOLA-IR by 15.0%. The gain simply does not transfer to an
unseen, frozen detector: under YOLOv8x they reach only 93.8% and 76.9% of the input (Table 2).

To further examine their performance under each method's original configuration, we also retrained and
evaluated SR4IR and NOLA-IR with their respective native detectors (MobileNetV3-FPN for SR4IR and
Faster R-CNN for NOLA-IR), comparing each directly against EDDP-IR on the five-benchmark average
`mAP@0.5:0.95`. Retention is relative to the input of the **same** detector.

**SR4IR evaluated with its native detector** — Faster R-CNN, MobileNetV3-Large-FPN (19.41 M parameters)

| Method | mAP@0.5:0.95 | Retention |
|---|---:|---:|
| Input (no restoration) | 0.1383 | 100.0% |
| SR4IR | 0.1575 | 113.9% |
| EDDP-IR (Ours) | 0.1687 | 122.0% |

**NOLA-IR evaluated with its native detector** — Faster R-CNN, ResNet-50-FPN v2 (43.71 M parameters)

| Method | mAP@0.5:0.95 | Retention |
|---|---:|---:|
| Input (no restoration) | 0.6347 | 100.0% |
| NOLA-IR | 0.7298 | 115.0% |
| EDDP-IR (Ours) | 0.8752 | 137.9% |

Each table is **its own ruler**: a different detector, a different class vocabulary and a different
ground truth, so absolute values are only comparable *within* a table — not between the two, and not
with Table 2. The comparable quantity is the retention with respect to that table's own input. Both
native detectors are torchvision Faster R-CNN variants and differ only in their backbone.

Full discussion, per-dataset breakdown and the caveats (class vocabularies, tiny RainDrop split,
ranking formula) are in [`docs/multi_detector.md`](docs/multi_detector.md).

---

## Qualitative comparison

Table 2 attributes the TDIR drop to **compromised pixel fidelity** and to **over-coupling with the
co-adapted detector**. These panels show what that looks like in practice. Each panel shows
**Input / baseline / Ours / GT**; the bottom row is a 4× crop of the region where the baseline and EDDP-IR
diverge most. All restored images are lossless PNG at the original resolution.

**SR4IR — reduced pixel fidelity and over-smoothed structure.** On Rain1400 the rain streaks are gone, but
the branch and petal texture has collapsed into a smooth blob: what is lost is *structure*, not noise.
EDDP-IR keeps the silhouettes separated and the petal boundaries sharp.

![SR4IR on Rain1400](figures/qualitative/Rain1400_Derain_904_5_sr4ir.png)

**NOLA-IR — blurred fine detail.** On Snow100K-L both methods remove the snow, yet the fine structure
(railing, lettering, rock texture) is markedly softer in NOLA-IR than in EDDP-IR; the same happens to fur
and foliage texture on Rain1400.

![NOLA-IR on Snow100K-L](figures/qualitative/Snow100K_L_beautiful_smile_00740_nola.png)
![NOLA-IR on Rain1400](figures/qualitative/Rain1400_Derain_910_12_nola.png)

This is not a hand-picked impression: over a random sample of 100 images per dataset, the mean gradient
energy of NOLA-IR is **0.81–0.92×** that of EDDP-IR on SOTS, Rain1400, Snow100K and Mix (67–98% of the
images are smoother), with RainDrop the exception at 1.03×. All five scenes per method, including the cases
where the trend does not hold, are in [`docs/qualitative.md`](docs/qualitative.md).

---

## Other TDIR baselines: EDTR and TaskTok

The two TDIR methods in Table 2 are not the only ones we ran. Two more were evaluated in full so that the
conclusion does not rest on two samples. Per-dataset P / R / mAP, for both rulers:
[`data/tdir_other_baselines.csv`](data/tdir_other_baselines.csv).

| Method | Ruler | Mean mAP@0.5:0.95 | Ret. | What it is |
|---|---|---:|---:|---|
| EDTR | frozen YOLOv8x | 0.3774 | 54.8% | released weights, **zero-shot** |
| EDTR | ftdet (in-domain YOLOv8x) | 0.2736 | 73.0% | same images, second ruler |
| TaskTok, released weights (`tid=2`) | frozen YOLOv8x | 0.0721 | 10.5% | best of three token slots |
| **TaskTok, retrained in-domain (35k)** | frozen YOLOv8x | **0.0860** | **12.5%** | representative row |
| TaskTok, retrained in-domain (35k) | ftdet (in-domain YOLOv8x) | 0.0694 | 18.5% | same images, second ruler |
| TaskTok E06 (YOLOv8x feature teacher) | frozen YOLOv8x | 0.0615 | 8.9% | ablation, **not** representative |

The two rows need different caveats, and both are stated in full in
[`docs/tidr_baselines.md`](docs/tidr_baselines.md#4-two-further-tdir-baselines-edtr-and-tasktok):

* **EDTR was not retrained.** Its official recipe (512², batch 8, two detector forward passes plus a
  VAE-decoder backward) needs more than 24 GB, which our single 24 GB GPU cannot host; only inference with
  the released weights was possible. That row therefore conflates "trained on different data" with
  "different paradigm" and must not be used to rank EDTR against methods that were retrained in-domain.
* **TaskTok was taken end-to-end**: released weights → in-domain retrain (35k steps) → head-swap ablation
  (E06). E06 is *lower* than the 35k retrain (0.0615 vs 0.0860), so quoting E06 as "TaskTok" would pick its
  second-weakest configuration; it is reported only because it is the exact control a reviewer asks for
  ("what if the training detector were the evaluation detector?").

Both stay below the no-restoration input on **all five** benchmarks, and among the four TDIR methods we ran
(SR4IR, NOLA-IR, EDTR, TaskTok) **EDDP-IR is the only one above the input on all five**.

---

## Repository layout

```
data/
  table2_downstream_yolov8x.csv     per-dataset P / R / mAP for paper Table 2
  multiruler_summary.csv            the three rulers above
  nolair_stage_ladder.csv           NOLA-IR stage-by-stage ablation (see docs/tidr_baselines.md)
  nolair_official_weights.csv       NOLA-IR released checkpoints, zero-shot
  nolair_detector_swap.csv          extra control: NOLA-IR with a YOLOv8x head (secondary)
  sr4ir_detector_swap.csv           SR4IR: native detector vs YOLOv8x head, frozen vs self evaluation
  tdir_other_baselines.csv          EDTR + TaskTok, per dataset and per ruler
docs/
  protocol.md                       exact evaluation protocol (thresholds, labels, AP)
  multi_detector.md                 multi-ruler analysis and its caveats
  tidr_baselines.md                 how the TDIR baselines were retrained and ablated
  qualitative.md                    full qualitative gallery with per-figure notes
  weights.md                        which checkpoint belongs to which row, with SHA-256
  reproduction.md                   how to regenerate every number in this repository
figures/qualitative/                four-column panels used in this README and in docs/qualitative.md
scripts/
  eval_map.py                       mAP from YOLO-format labels + predictions (pycocotools)
  metrics_psnr_ssim.py              PSNR / SSIM in the paper's convention (Y channel, SSIM win=11)
  make_qualitative_figure.py        build the four-column comparison panels
  download_weights.sh               fetch + verify the TDIR checkpoints (release assets)
secondary_experiments/
  README.md                         experiments that are not in the manuscript (yet)
```

---

## Evaluation protocol at a glance

| Item | Setting |
|---|---|
| Detector | YOLOv8x, **frozen** (COCO weights, never fine-tuned on our data) |
| Ground truth | generated **once per test set** by running the same detector on the clean targets (conf 0.25, IoU 0.45, 7 traffic classes) and shared by every method, so no method is scored against its own output |
| Classes | person, car, motorcycle, bus, truck, traffic light, stop sign (YOLO indices 0,2,3,5,7,9,11) |
| mAP | `mAP@0.5:0.95` from `ultralytics.val`, computed on detections that survive NMS at conf 0.25 / IoU 0.45 — the same filter for every method |
| P / R | reported at the per-class confidence that maximises F1 (`ultralytics.val` convention) |
| Retention | mean(mAP over the five sets) ÷ mean(mAP of the degraded input) |

Details and the exact commands: [`docs/protocol.md`](docs/protocol.md).

---

## Reproducing

```bash
# 1) mAP table from predictions in YOLO label format
python scripts/eval_map.py --gt  labels/ --pred predictions/ --datasets SOTS,Rain1400,RainDrop,Snow100K,Mix

# 2) PSNR / SSIM in the paper's convention
python scripts/metrics_psnr_ssim.py --gt SOTS/target --pred SOTS/restored --baseline SOTS/input

# 3) rebuild one qualitative panel
python scripts/make_qualitative_figure.py --input SOTS/input/337.jpg \
    --baseline nola/337.png --ours ours/337.png --gt SOTS/target/337.png \
    --out panel.png --labels "Input,NOLA-IR,Ours,GT" --window detail
```

Our test sets and training pairs are described in the paper; the restored images of every method are
available on request. See [`docs/reproduction.md`](docs/reproduction.md).

---

## Weights

The three files needed to regenerate every TDIR result are published as release assets
([`tdir-weights-v1`](https://github.com/BJUTsipl/EDDP-IR/releases/tag/tdir-weights-v1)) rather than committed,
because two of them exceed GitHub's 100 MB per-file limit for git objects:

| Asset | Size | Used for |
|---|---:|---|
| `res_model_last.pt` | 86 MB | frozen SwinIR stage, shared by 002 / 009 / 009-yolodet |
| `lora_unet_009.pt` | 248 MB | NOLA-IR 009 (Faster R-CNN head) — the Table 2 row |
| `lora_unet_009yolodet.pt` | 248 MB | NOLA-IR 009 with a YOLOv8x head (secondary experiment) |

```bash
bash scripts/download_weights.sh      # ~580 MB, SHA-256 verified
```

The discriminator (`disc_*.pt`, 2.3 GB each) and the training-time detector (`det_model_*.pt`) are **not**
included: they are only needed to continue training or to draw detection boxes, and no number in this
repository depends on them. SHA-256 checksums and the exact placement rules are in
[`docs/weights.md`](docs/weights.md).

---

## Citation

```bibtex
@article{eddpir,
  title   = {EDDP-IR: Encoder-Decoder Dual Prompt Learning for All-in-One Image Restoration},
  journal = {Pattern Recognition},
  note    = {Under major revision}
}
```

## Contact

Open an issue, or reach the authors through the email listed in the manuscript.
