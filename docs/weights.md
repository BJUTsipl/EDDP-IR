# Weights

Every TDIR number in this repository can be regenerated from **three files**, published as assets of the
[`tdir-weights-v1`](https://github.com/BJUTsipl/EDDP-IR/releases/tag/tdir-weights-v1) release. They are not
committed to the repository itself because two of them exceed GitHub's 100 MB per-file limit for git
objects; release assets allow up to 2 GB each.

| Asset | Size | SHA-256 | Needed for |
|---|---:|---|---|
| `res_model_last.pt` | 86 MB | `2b73c375231057f66dfa0d2b1c96497cc05902af83f950fc252a2675522fc24e` | the frozen SwinIR stage shared by **002 / 009 / 009-yolodet** |
| `lora_unet_009.pt` | 248 MB | `de650340f3c3243ff4e812a57a0d032febc9056b8b9ba39317d12a797bc2c109` | **NOLA-IR 009** (Faster R-CNN head) — the Table 2 row |
| `lora_unet_009yolodet.pt` | 248 MB | `7bdf8af68ea1d1a27ad7875beaf110362997a13400eb6b4466783e71103b5d62` | NOLA-IR 009 with a **YOLOv8x head** (secondary experiment) |

All three share the same `res_model`: it is frozen during the NOLA-IR recipe (stage 002 trains it, stages
008/009 load it and never update it), which is why one copy covers all rows.

## Download and verify

```bash
bash scripts/download_weights.sh            # all three, ~580 MB
bash scripts/download_weights.sh lora_unet_009.pt
```

The script writes into `./weights/` and checks each SHA-256 against the table above.

## How they plug in

The evaluation entry point of the NOLA-IR reproduction expects a checkpoint directory shaped like

```
<exp_dir>/checkpoints/
  res_model_last.pt
  lora_unet_last.pt        # rename lora_unet_009.pt (or lora_unet_009yolodet.pt) to this
```

so downloading is enough to reproduce the restored images; no training is required. The restored images of
every method are what the Table 2 numbers are computed from (see [`reproduction.md`](reproduction.md)).

## What is deliberately **not** here

| File | Size | Why it is excluded |
|---|---:|---|
| `disc_*.pt` | 2.3 GB each | discriminator of the GAN stage — needed only to *continue* training, not to run inference |
| `det_model_*.pt` | 167–261 MB | training-time detector; used at inference only to draw boxes on the visualisations, which no number depends on |
| TaskTok retrained checkpoint | ~1.2 GB | hosted by the TaskTok authors' release for the base model; our in-domain retrain is available on request |
| EDTR / TaskTok released weights | 1.3–1.4 GB | third-party releases — please use the official repositories rather than this mirror |
| SR4IR retrained weights | — | available from the authors on request |

## License

These checkpoints are released **for research use only**, as derivatives of the NOLA-IR codebase and of the
Stable Diffusion 2.1 base model; the terms of those upstream licences apply.
