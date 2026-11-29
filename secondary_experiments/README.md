# Secondary experiments

Experiments that were run during the revision but are **not** reported in the manuscript. They are
collected here so that the main tables stay readable and so that nothing is silently dropped.

---

## 1. NOLA-IR with a YOLOv8x detection head, trained jointly

**Question.** In Table 2 both TDIR baselines are trained with their own detection head and then scored
with a frozen YOLOv8x. Could their low score simply be a detector mismatch? The multi-detector analysis
answers this by re-scoring them with their own head, but that changes *both* the detector and the
evaluation protocol. This experiment changes only the detector that is used **during training**, keeping
the evaluator fixed.

**Setup.** Replace NOLA-IR's trainable Faster R-CNN with YOLOv8x — the same architecture, the same
initialisation (`yolov8x.pt`) and the same training pairs as in our own method — and let it be updated
by the detection loss (it is *not* frozen). Its frozen feature-teacher branch is switched to the same
network, otherwise the two branches of the feature-matching loss live in different feature spaces.
Everything else (SwinIR, SD2.1-base, LoRA rank, loss weights, steps) is untouched. Both stages of the
recipe were retrained, so each row below is a single-variable comparison against its counterpart.

**Result** (five-set mean, frozen YOLOv8x evaluator — the same ruler as Table 2):

| Configuration | Train-time detector | P | R | mAP@0.5:0.95 | Retention |
|---|---|---:|---:|---:|---:|
| NOLA-IR stage 008 (task-alignment) | Faster R-CNN | 0.8610 | 0.6229 | 0.5282 | 76.7% |
| NOLA-IR stage 008, YOLOv8x head | YOLOv8x | 0.7839 | 0.6729 | **0.5471** | **79.5%** |
| NOLA-IR stage 009 (full recipe) | Faster R-CNN | 0.8195 | 0.6404 | 0.5217 | 75.8% |
| NOLA-IR stage 009, YOLOv8x head | YOLOv8x | 0.7862 | 0.6712 | **0.5291** | **76.9%** |

Per-dataset values: [`../data/nolair_detector_swap.csv`](../data/nolair_detector_swap.csv).

**Reading.**

* Giving the baseline the *same* detector as the evaluator helps — but only by **+0.019** mAP at the
  task-alignment stage and **+0.007** for the full recipe (retention 76.7% → 79.5% and 75.8% → 76.9%).
* Even in this most favourable configuration the full recipe stays **23 points of retention below the
  no-restoration input**, and below the pixel-L1 warm-up stage of its own recipe (84.9%).
* Precision drops and recall rises in both stages (−0.077/+0.050 and −0.033/+0.031): training the
  detector pushes the restoration towards "detectable" rather than "accurate".
* PSNR moves in the same direction (+0.16 dB and +0.18 dB), so the gain is not bought with image
  quality.

**Why it is not a row in Table 2.** It is no longer the authors' recipe, so it cannot replace the
published-recipe row; it is a control. Note that it makes the baseline *stronger*, not weaker, which
means the conclusion drawn from the main table is the conservative one.

**Scripts.** `run_nolair_008_yolodet.sh` / `run_nolair_009_yolodet.sh` (in the authors' working tree);
the model wrapper and configs are available on request while the training code is under embargo.

---

## 2. NOLA-IR's released checkpoints, zero-shot

Reported in [`../docs/tidr_baselines.md`](../docs/tidr_baselines.md) §3: 0.3522 (realworld weights) and
0.3270 (benchmark weights) five-set mean, i.e. 51.2% and 47.5% of the input, with PSNR **below** the
degraded input on all five sets. They are kept out of the main table because they are a zero-shot
domain-gap measurement rather than an in-domain baseline.

## 3. NOLA-IR stage ladder

The 002 → 008 → 009 progression (0.5841 → 0.5282 → 0.5217) is in
[`../docs/tidr_baselines.md`](../docs/tidr_baselines.md) §2, together with why stage 002 — the
pixel-L1 warm-up, which has the highest mAP of the three — is not a TDIR method and must not be used as
a baseline row.
