"""人物参考图生成脚本（与背景图分开）

Xmax 2.0 架构：
- 输入源（connectMedia source）= 纯背景图 game_bg.png（场景基底）
- refImageUrl = 本脚本生成的人物设定图 char_refs.png（身份锚定，独立于背景）

人物设定图：林悦（女）照片在左、陈远（男）照片在右，并排拼接。
模型参考它生成画面中的人物，prompt 里指定两人的起始位置。
这样人物图是"活的"（模型基于它生成人物），而不是被贴在背景上当静态贴图。

用法: python make_char_refs.py [照片目录]
  - 目录需含 man_full.jpg（陈远/男）和 woman_full.jpg（林悦/女）
  - 默认 /tmp/char_refs
"""
import os
import sys

from PIL import Image

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets")
CHAR_REFS_PATH = os.path.join(ASSETS_DIR, "char_refs.jpg")  # 人物设定图（refImageUrl，JPEG 更小）

PAD = 24          # 左右留白
GAP = 48          # 两人之间留白
TARGET_H = 520    # 人物照片高度（px）


def _fit_person(photo_path: str, target_h: int) -> Image.Image:
    """等比缩放人物照片到目标高度"""
    img = Image.open(photo_path).convert("RGB")
    w, h = img.size
    scale = target_h / h
    return img.resize((int(w * scale), target_h), Image.LANCZOS)


def main():
    refs_dir = sys.argv[1] if len(sys.argv) > 1 else "/tmp/char_refs"
    woman = _fit_person(os.path.join(refs_dir, "woman_full.jpg"), TARGET_H)
    man = _fit_person(os.path.join(refs_dir, "man_full.jpg"), TARGET_H)

    total_w = PAD + woman.width + GAP + man.width + PAD
    canvas = Image.new("RGB", (total_w, TARGET_H + PAD * 2), (30, 32, 40))
    canvas.paste(woman, (PAD, PAD))
    canvas.paste(man, (PAD + woman.width + GAP, PAD))

    canvas.convert("RGB").save(CHAR_REFS_PATH, "JPEG", quality=88)
    print(f"✅ 人物设定图已生成: {CHAR_REFS_PATH} ({canvas.size})")
    print("   输入源仍为 game_bg.png（背景），refImageUrl 指向此图")


if __name__ == "__main__":
    main()
