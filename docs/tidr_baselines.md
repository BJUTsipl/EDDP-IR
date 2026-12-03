# TDIR baselines: how they were retrained, and the NOLA-IR stage ladder

The two TDIR baselines in Table 2 were **retrained in-domain on our 20k weather pairs** before being
evaluated. Using their released checkpoints directly would be a zero-shot comparison and would say more
about the domain gap than about the training paradigm. The released checkpoints are reported separately
below, for reference.

## 1. SR4IR — alternating restoration / detection training

Retrained following the released recipe (restoration and detection steps alternate inside one epoch) on
our training pairs. Two versions exist, and they differ only in the detector used **during training**:

| Version | Training detector | Evaluation detector | Five-set mAP@0.5:0.95 | Retention |
|---|---|---|---:|---:|
| Original recipe | FasterRCNN-MobileNetV3 | frozen YOLOv8x | 0.6497 | 94.4% |
| **Table 2 row** | **YOLOv8x** | frozen YOLOv8x | **0.6454** | **93.8%** |

Replacing the trainable detector changes the restored images (no output is pixel-identical; mean PSNR
25.002 → 25.194 dB, because the phase-1 task-driven perceptual loss reads the detector's FPN features) but
moves the downstream metric by −0.004. Per-set values for both versions, plus the "evaluated by its own
trained detector" numbers (0.1575 / 0.2903), are in
[`multi_detector.md`](multi_detector.md#3-detector-substitution-four-quantities-that-must-not-be-mixed) and
[`../data/sr4ir_detector_swap.csv`](../data/sr4ir_detector_swap.csv).

## 2. NOLA-IR — three-stage sequential training

NOLA-IR is not a single network but a three-stage recipe. All three stages were run on our data:

| Stage | What it adds | Steps | Five-set mAP@0.5:0.95 | PSNR (dB) |
|---|---|---:|---:|---:|
| 002 | SwinIR only, pixel L1 | 100k | 0.5841 (84.9%) | 28.54 |
| 008 | + diffusion prior + LoRA + detector in the loop | 100k | 0.5282 (76.7%) | 24.90 |
| 009 | + adversarial (GAN) refinement | 40k | 0.5217 (75.8%) | 24.73 |
| **009 + YOLOv8x head** | Table 2 row: detector replaced by a jointly trained YOLOv8x | 40k | **0.5291 (76.9%)** | 24.91 |

`009` is the **full recipe**; Table 2 uses the variant whose trainable detector is a YOLOv8x
(**0.5291**, +0.007 over the original Faster R-CNN head). Per-dataset values:
[`../data/nolair_stage_ladder.csv`](../data/nolair_stage_ladder.csv) and
[`../data/nolair_detector_swap.csv`](../data/nolair_detector_swap.csv).

### Why stage 002 is *not* a TDIR baseline

Stage 002 has the highest mAP of the three, but it is the **pixel-supervised warm-up** of NOLA-IR's own
training script: a SwinIR trained with plain L1, no diffusion prior, no LoRA, and **no detector anywhere
in the loop**. It is not a task-driven method, and reporting it as "NOLA-IR" would misrepresent the
baseline. It is included here only because it locates *where* the degradation comes from: replacing the
pixel loss with task-feature supervision (002 → 008) costs 3.6 dB PSNR and 0.056 mAP.

### Two caveats on the ladder

* **008 → 009 is not a clean single-variable comparison.** The GAN stage also runs at a smaller crop
  (384 vs 512) and re-initialises the detector, both for memory reasons on a single 24 GB GPU.
* **002 → 008 is clean**: same data, same crop, same number of steps, and 008 starts from 002's
  weights. The only change is the training objective.

## 3. Released checkpoints, applied zero-shot

For completeness, NOLA-IR's public weights evaluated on our test sets without any in-domain training:

| Weights | Five-set mAP@0.5:0.95 | Retention | PSNR vs input |
|---|---:|---:|---|
| `realworld` | 0.3522 | 51.2% | below the input on all five sets |
| `benchmark` | 0.3270 | 47.5% | below the input on all five sets |

Per-dataset values: [`../data/nolair_official_weights.csv`](../data/nolair_official_weights.csv).
These are **negative restoration**: PSNR on every set is lower than the degraded input. They are
reported to show that the in-domain retraining above was necessary, not to rank the method.

## 4. Two further TDIR baselines: EDTR and TaskTok

These two are **not** in Table 2 of the manuscript; they were evaluated for the rebuttal and are released
here so that the claim "the TDIR paradigm does not transfer to an unseen detector" does not rest on two
samples. Per-dataset P / R / mAP: [`../data/tdir_other_baselines.csv`](../data/tdir_other_baselines.csv).

| Method | Ruler | Five-set mAP@0.5:0.95 | Retention |
|---|---|---:|---:|
| EDTR (released weights, zero-shot) | YOLOv8x | 0.3774 | 54.8% |
| EDTR (released weights, zero-shot) | YOLOv8x fine-tuned in-domain (ftdet) | 0.2736 | 73.0% |
| TaskTok (released weights, best token slot `tid=2`) | YOLOv8x | 0.0721 | 10.5% |
| **TaskTok (retrained in-domain, 35k steps, `tid=1`)** | YOLOv8x | **0.0860** | **12.5%** |
| TaskTok (retrained in-domain) | YOLOv8x fine-tuned in-domain (ftdet) | 0.0694 | 18.5% |
| TaskTok (E06: YOLOv8x feature teacher — *ablation*) | YOLOv8x | 0.0615 | 8.9% |

### TaskTok: what was actually run

TaskTok exposes a token index, so "the TaskTok number" is only meaningful if the slot is stated. The full
sweep on the frozen YOLOv8x:

| Configuration | Token slot | Five-set mAP@0.5:0.95 |
|---|---:|---:|
| released weights | `tid=0` | 0.0537 |
| released weights | `tid=1` | 0.0714 |
| released weights | `tid=2` | **0.0721** |
| retrained in-domain, 35k steps | `tid=1` | **0.0860** |
| retrained in-domain + E06 head swap | — | 0.0615 |

The three released-weight rows are the *same checkpoint* with three different token indices. `tid=2` is the
best, but `tid=1` is within noise (0.0714), so the weak score is not an artefact of picking a bad slot. For
the retrained checkpoint the slot is the one its own token predictor targets (`tid=1`). An earlier retrain
that pointed at an empty slot scored 0.0351; it is a configuration error, not a result, and is not reported.

Three points that matter for a fair reading:

* **EDTR is reported zero-shot.** Its official recipe (512², batch 8, two detector forward passes plus a
  VAE-decoder backward) needs more than 24 GB, so an in-domain retrain of EDTR was not completed on our
  single-GPU setup. The row therefore mixes "different training data" with "different paradigm" and should
  not be used to rank EDTR against methods that were retrained. TaskTok covers the retrained case.
* **TaskTok's 35k retrain is its representative number, not E06.** E06 replaces the training-time feature
  teacher with the evaluation detector and is 28.5% *worse* (0.0615 vs 0.0860) on all five sets, so quoting
  E06 as "TaskTok" would pick the second-weakest configuration. It is included only because it is the exact
  experiment a reviewer would ask for ("what if the training detector were the evaluation detector?").
* **TaskTok's absolute mAP is low for a structural reason**, not a threshold artefact: its token selector
  keeps a small number of tokens, which produces smoother images (its PSNR is 0.35–0.43 dB *higher* than the
  35k retrain) while recall collapses to 0.098–0.161. Both configurations were scored with the same
  pseudo-labels and the same frozen detector as every other row.

The second ruler, `ftdet`, is **not** TaskTok's own detection head: it is a YOLOv8x that was
fine-tuned in-domain on our 12k pseudo-labelled images for 20 epochs. Its input baseline is
0.3747, so absolute numbers in that column are much lower than in the frozen-YOLOv8x column and
must only be compared within the column.

## 5. A note on absolute numbers

The stage ladder and the zero-shot rows are all evaluated with the **frozen YOLOv8x** and the shared
pseudo-labels described in [`protocol.md`](protocol.md). Numbers produced with a different detector or a
different evaluation script are not comparable; see [`multi_detector.md`](multi_detector.md).
