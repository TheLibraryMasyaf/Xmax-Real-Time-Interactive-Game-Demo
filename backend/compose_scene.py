"""客厅全身人物场景合成器

用 rembg 抠出的全身人物照合成到客厅背景 → game_scene.png
作为 Xmax 2.0 的输入源（图生视频：让画面中的两个人动起来）。

- 林悦（女）在左，陈远（男）在右，全身站立，脚底对齐地板
- 边缘 alpha 收缩+羽化去毛边，脚下加柔和阴影，色调统一暖光
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFilter

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets")
BG_PATH = os.path.join(ASSETS_DIR, "game_bg.png")
SCENE_PATH = os.path.join(ASSETS_DIR, "game_scene.png")

# 场景尺寸与角色脚底位置（1280x720，与 generate_scene 一致）
# 沙发区 x 358~922, y 360~504；人物站沙发前方地板（y>600），透视上在沙发前
LIN_FEET = (380, 670)    # 林悦（女）左前地板
CHEN_FEET = (800, 670)   # 陈远（男）右前地板
LIN_H = 400              # 女身高 px（约 56% 画面高）
CHEN_H = 430             # 男身高 px（略高）


def clean_edges(img: Image.Image, erode: int = 3, blur: int = 2) -> Image.Image:
    """收缩 alpha 去毛边 + 羽化"""
    alpha = img.getchannel("A")
    if erode > 0:
        # 用 MinFilter 收缩 alpha（去半透明毛边）
        alpha = alpha.filter(ImageFilter.MinFilter(erode * 2 + 1))
    alpha = alpha.filter(ImageFilter.GaussianBlur(blur))
    img = img.copy()
    img.putalpha(alpha)
    return img


def place_person(canvas: Image.Image, person: Image.Image, feet: tuple, target_h: int):
    """把人物贴到 canvas，脚底对齐 feet"""
    w, h = person.size
    scale = target_h / h
    nw, nh = int(w * scale), int(h * scale)
    person = person.resize((nw, nh), Image.LANCZOS)
    x = int(feet[0] - nw / 2)
    y = int(feet[1] - nh)

    # 阴影（脚下椭圆）
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([feet[0] - int(nw * 0.45), feet[1] - 6,
                feet[0] + int(nw * 0.45), feet[1] + 14], fill=(0, 0, 0, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    canvas.paste(shadow, (0, 0), shadow)

    canvas.paste(person, (x, y), person)
    print(f"  放置: ({x},{y}) {nw}x{nh}")


def main():
    man_png = sys.argv[1] if len(sys.argv) > 1 else "/tmp/cutout/man_fullbody.png"
    woman_png = sys.argv[2] if len(sys.argv) > 2 else "/tmp/cutout/woman_fullbody.png"

    bg = Image.open(BG_PATH).convert("RGB")
    canvas = bg.convert("RGBA")

    print("处理林悦（女，左）...")
    woman = Image.open(woman_png).convert("RGBA")
    woman = clean_edges(woman)
    place_person(canvas, woman, LIN_FEET, LIN_H)

    print("处理陈远（男，右）...")
    man = Image.open(man_png).convert("RGBA")
    man = clean_edges(man)
    place_person(canvas, man, CHEN_FEET, CHEN_H)

    # 暖光色调统一（轻微暖色覆盖，模拟客厅灯光）
    warm = Image.new("RGBA", canvas.size, (255, 200, 140, 22))
    canvas = Image.alpha_composite(canvas, warm)

    canvas.convert("RGB").save(SCENE_PATH)
    print(f"\n✅ 合成完成: {SCENE_PATH} ({Image.open(SCENE_PATH).size})")


if __name__ == "__main__":
    main()
