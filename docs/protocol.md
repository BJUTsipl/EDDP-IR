# Evaluation protocol

Everything in this repository was produced with the protocol below. It is deliberately simple, and the
two decisions that matter most are **(i) the ground truth is generated once per test set and shared by
every method**, and **(ii) the detector is never fine-tuned on our data**.

## 1. Test sets

| Set | Images | Degradation | Abbreviation in tables |
|---|---:|---|---|
| SOTS (indoor) | 492 | haze | SOTS |
| Rain1400 | 1400 | rain streaks | Rain1400 |
| RainDrop | 58 | raindrops on the lens | RainDrop |
| Snow100K-L | 504 | snow | Snow100K |
| Our mixed set | 358 | haze / rain / raindrops / snow, mixed | Mix |

## 2. Ground truth (pseudo-labels)

The five benchmarks ship with clean targets but no detection annotations, so the ground truth is
obtained by running the **frozen YOLOv8x** on the clean targets:

```
conf = 0.25, IoU (NMS) = 0.45, classes = [0, 2, 3, 5, 7, 9, 11]   # COCO-80 indices
```

and stored as YOLO `txt` files (`class cx cy w h`, normalised).

Three properties of this choice are worth stating explicitly:

* **Generated once per set and reused by every method.** If the labels were regenerated on each
  restored image, a method would be scored against its own detections and the mAP would be inflated to
  ≈0.9 for any method, restored or not.
* **The detector that defines the GT is the same one that scores the predictions.** This makes the
  comparison *internally* consistent (a perfect restoration would score 1.0), but it also means the
  absolute value is not comparable to numbers obtained with a different detector — see
  [`multi_detector.md`](multi_detector.md).
* **Most images contain few or no objects.** Roughly half of the images in each set have no
  annotation at all; AP is therefore dominated by a subset of the images. This is a property of the
  benchmarks, not of the protocol, and it is the same for every method.

## 3. Metrics

Predictions are evaluated with `ultralytics.YOLO.val`:

```python
model.val(data=yaml, split="val", conf=0.25, iou=0.45, classes=[0, 2, 3, 5, 7, 9, 11])
```

| Column | Definition |
|---|---|
| `mAP@0.5:0.95` | COCO-style AP over IoU 0.50:0.05:0.95, computed on the detections that survive NMS at **conf 0.25 / IoU 0.45** |
| `P`, `R` | reported at the per-class confidence that maximises F1 (`ultralytics` convention) |
| Retention | `mean(mAP over the five sets) / mean(mAP of the degraded input) × 100` |

Two consequences worth stating explicitly:

* Passing `conf=0.25` to `val` means the confidence threshold is applied **before** AP is accumulated, so
  `mAP@0.5:0.95` here is *not* the stock pycocotools value (which keeps detections down to 0.001). The filter
  is identical for every row in the table, so the ranking is unaffected, but the absolute numbers are **not**
  comparable with papers that report stock-COCO AP.
* `P` and `R` depend on the operating point and should only be compared inside this repository.

## 4. Caveats that must accompany the table

1. **Rain1400's ground truth contains only 5 of the 7 classes** (no `motorcycle`, no `stop sign`),
   while the other four sets contain all 7. Its mAP therefore averages 5 classes and the others 7.
   The numbers are valid, but *per-class counts are not comparable across sets*.
2. **RainDrop is tiny**: 58 images, 61 boxes, 29 images with at least one box. Differences below
   ≈0.03 are within noise; the set is reported for completeness, not for ranking. If one number has to
   carry an argument, use the other four.
3. **Retention is a ratio of means, not a mean of ratios.** The two differ by several points on these
   sets, and the mean of per-set ratios is easily dominated by RainDrop.
4. **Do not mix runners.** All numbers in this repository come from the same script, the same labels
   and the same detector. A number produced by a different evaluation script (e.g. a custom
   `pycocotools` loop with its own NMS and its own label thresholds) is systematically offset by 0.02–0.07
   mAP and must not be placed in the same column.

## 5. Regenerating the numbers

```bash
# predictions must be YOLO-format label files, one per image, named like the GT
python scripts/eval_map.py \
    --labels  path/to/pseudo_labels \
    --pred    path/to/method_predictions \
    --datasets SOTS,Rain1400,RainDrop,Snow100K,Mix \
    --out     results.csv
```

`scripts/eval_map.py` rebuilds a YOLO dataset folder per set (symlinks or copies), calls
`ultralytics.val` with the settings above, and writes one row per set with P / R / mAP@0.5 / mAP@0.5:0.95.
See [`reproduction.md`](reproduction.md) for the full pipeline.
