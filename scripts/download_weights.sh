#!/usr/bin/env bash
# 下载并校验 TDIR 基线权重（GitHub Release 资产，不进 git 仓库）
#
#   bash scripts/download_weights.sh                 # 全部三个，约 580 MB
#   bash scripts/download_weights.sh lora_unet_009.pt
#   DEST=/data/weights bash scripts/download_weights.sh
set -euo pipefail

BASE=${BASE:-https://github.com/BJUTsipl/EDDP-IR/releases/download/tdir-weights-v1}
DEST=${DEST:-weights}
mkdir -p "$DEST"

declare -A SHA=(
  [res_model_last.pt]="2b73c375231057f66dfa0d2b1c96497cc05902af83f950fc252a2675522fc24e"
  [lora_unet_009.pt]="de650340f3c3243ff4e812a57a0d032febc9056b8b9ba39317d12a797bc2c109"
  [lora_unet_009yolodet.pt]="7bdf8af68ea1d1a27ad7875beaf110362997a13400eb6b4466783e71103b5d62"
)

FILES=("$@")
if [ ${#FILES[@]} -eq 0 ]; then
  FILES=(res_model_last.pt lora_unet_009.pt lora_unet_009yolodet.pt)
fi

for f in "${FILES[@]}"; do
  want=${SHA[$f]:-}
  if [ -z "$want" ]; then
    echo "✗ 未知文件：$f（可选：${!SHA[@]}）"
    exit 1
  fi
  if [ -f "$DEST/$f" ] && echo "$want  $DEST/$f" | sha256sum -c --status -; then
    echo "✓ 已存在且校验通过：$f"
    continue
  fi
  echo "↓ $f"
  curl -L --fail --retry 3 --retry-delay 2 -o "$DEST/$f.part" "$BASE/$f"
  if ! echo "$want  $DEST/$f.part" | sha256sum -c --status -; then
    echo "✗ SHA-256 不匹配，已删除 $DEST/$f.part"
    rm -f "$DEST/$f.part"
    exit 1
  fi
  mv "$DEST/$f.part" "$DEST/$f"
  echo "✓ $f"
done

echo
echo "完成。放入 <exp_dir>/checkpoints/ 时，lora_unet_*.pt 需改名为 lora_unet_last.pt。"
echo "说明见 docs/weights.md"
