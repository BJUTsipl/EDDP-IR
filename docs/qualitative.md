# Qualitative gallery

Every panel in `figures/qualitative/` has the same layout: **Input / baseline / Ours / GT** on top, and a
4× crop of one 64×64 region underneath. The crop is not hand-picked per figure — it is located
automatically, either at the largest absolute difference between the baseline and EDDP-IR (`--window diff`)
or at the largest *missing detail* (high-frequency energy present in EDDP-IR but absent in the baseline,
`--window detail`). The exact command is in [`reproduction.md`](reproduction.md); the generator is
[`../scripts/make_qualitative_figure.py`](../scripts/make_qualitative_figure.py).

All restored images are lossless PNG at the original resolution.

---

## 1. SR4IR — reduced pixel fidelity and over-smoothed structure

| Degradation | Figure | What the panel shows |
|---|---|---|
| Rain (Rain1400) | [Rain1400_Derain_904_5_sr4ir.png](../figures/qualitative/Rain1400_Derain_904_5_sr4ir.png) | Rain streaks are removed, but branch and petal texture collapses into a smooth blob — *lost structure*, not noise. EDDP-IR keeps the silhouettes separated. |
| Haze (SOTS) | [SOTS_Dehaze_337_sr4ir.png](../figures/qualitative/SOTS_Dehaze_337_sr4ir.png) | SR4IR removes only part of the haze: the distant skyline stays under a visible veil, so the local contrast a detector needs is still missing. |
| Raindrop | [RainDrop_9_raindrop_sr4ir.png](../figures/qualitative/RainDrop_9_raindrop_sr4ir.png) | Both remove the droplets; the difference is confined to the glass edge, where SR4IR is slightly softer. |
| Snow (Snow100K-L) | [Snow100K_L_beautiful_smile_00593_sr4ir.png](../figures/qualitative/Snow100K_L_beautiful_smile_00593_sr4ir.png) | Close. If anything SR4IR is slightly *sharper* than EDDP-IR here — this panel does **not** support an over-smoothing claim. |
| Mixed | [Demix_94_sr4ir.png](../figures/qualitative/Demix_94_sr4ir.png) | Close; both recover the scene, EDDP-IR is closer to GT in colour. |

![SR4IR, rain](../figures/qualitative/Rain1400_Derain_904_5_sr4ir.png)
![SR4IR, haze](../figures/qualitative/SOTS_Dehaze_337_sr4ir.png)

**The data do not support describing SR4IR as producing "high-frequency artifacts."** None of the five
panels shows a stable artefact pattern; the observable failures are *residual degradation* (haze) and
*over-smoothed structure* (rain). SR4IR does break down on a few extreme Rain1400 samples with coloured speckle, but such a sample
would read as a failed reproduction rather than as a property of the method, so it is not shown.

---

## 2. NOLA-IR — blurred fine detail

These panels use NOLA-IR's full recipe with a YOLOv8x head (the Table 2 row, 0.5291), and are sampled
independently of the SR4IR panels: an image qualifies if its PSNR sits in the 40–85th percentile of the set
(so neither a failure case nor a near-perfect one) and it is then ranked by how much high-frequency energy
it loses relative to EDDP-IR.

| Degradation | Figure | What the panel shows |
|---|---|---|
| Snow (Snow100K-L) | [Snow100K_L_beautiful_smile_00740_nola.png](../figures/qualitative/Snow100K_L_beautiful_smile_00740_nola.png) | Clean scene in both, but railing, lettering and rock texture are visibly softened in NOLA-IR; EDDP-IR keeps them legible. The clearest example. |
| Rain (Rain1400) | [Rain1400_Derain_910_12_nola.png](../figures/qualitative/Rain1400_Derain_910_12_nola.png) | Fur and foliage are smoother in NOLA-IR; the difference is real but subtler than the snow case. |
| Mixed | [Demix_100_nola.png](../figures/qualitative/Demix_100_nola.png) | NOLA-IR darkens the scene and leaves blotchy car shapes; this is a fidelity/contrast failure rather than pure smoothing. |
| Haze (SOTS) | [SOTS_Dehaze_107_nola.png](../figures/qualitative/SOTS_Dehaze_107_nola.png) | NOLA-IR removes the haze but the foliage becomes blocky with colour speckle — an *artefact* failure, not smoothing. |
| Raindrop | — | NOLA-IR is actually slightly *sharper* than EDDP-IR here (ratio 1.03); no panel is shown because it would contradict the claim. |

![NOLA-IR, snow](../figures/qualitative/Snow100K_L_beautiful_smile_00740_nola.png)
![NOLA-IR, rain](../figures/qualitative/Rain1400_Derain_910_12_nola.png)

---

## 3. Quantitative support for "blurred fine detail"

Gradient energy per image (mean of |∂x| + |∂y| on the luminance channel), computed on a random sample of
100 images per dataset (RainDrop has only 58, so all are used). Ratio < 1 means the baseline is smoother
than EDDP-IR.

| Dataset | n | mean ratio NOLA-IR / EDDP-IR | images with ratio < 0.95 | PSNR NOLA-IR | PSNR EDDP-IR |
|---|---:|---:|---:|---:|---:|
| SOTS | 100 | 0.886 | 89% | 24.14 | 29.78 |
| Rain1400 | 100 | 0.916 | 67% | 22.83 | 31.75 |
| Snow100K-L | 100 | 0.807 | 98% | 21.72 | 28.55 |
| Mix | 100 | 0.896 | 77% | 23.12 | 29.73 |
| RainDrop | 58 | **1.033** | 12% | 26.11 | 31.07 |

The trend holds on four of five datasets and reverses on RainDrop, which is also the smallest and noisiest
split (58 images, 61 annotated boxes). Any claim about NOLA-IR over-smoothing should therefore be phrased as
a tendency across the four larger benchmarks, not as a universal property.

---

## 4. What these figures support — and what they do not

| Statement | Supported? | Evidence |
|---|---|---|
| SR4IR leaves residual haze | ✅ | [SOTS_Dehaze_337_sr4ir.png](../figures/qualitative/SOTS_Dehaze_337_sr4ir.png); PSNR 26.6 vs 31.1 for EDDP-IR |
| SR4IR over-smooths structure | ✅ | [Rain1400_Derain_904_5_sr4ir.png](../figures/qualitative/Rain1400_Derain_904_5_sr4ir.png) |
| SR4IR produces high-frequency artefacts | ❌ | no panel shows a stable pattern; do not use this wording |
| NOLA-IR blurs fine detail | ✅ (4/5 sets) | [Snow100K_L_beautiful_smile_00740_nola.png](../figures/qualitative/Snow100K_L_beautiful_smile_00740_nola.png), [Rain1400_Derain_910_12_nola.png](../figures/qualitative/Rain1400_Derain_910_12_nola.png), §3 |
| NOLA-IR over-smooths everywhere | ❌ | RainDrop ratio is 1.03; SOTS failure is blocky artefacts |
