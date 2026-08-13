"""游戏场景基底图生成器

生成两张图：
1. game_bg.png — 纯背景图（客厅，无人物）→ 作为 Xmax 输入源 + refImageUrl
2. game_scene.png — 背景+人物合图（仅供内部参考/调试）

关键设计：Xmax 2.0 从纯背景图生成人物，避免背景中出现多余人影。
人物由 prompt 描述生成（林悦左、陈远右）。
"""

from PIL import Image, ImageDraw, ImageFilter
import os

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets")
BG_OUTPUT_PATH = os.path.join(ASSETS_DIR, "game_bg.png")
SCENE_OUTPUT_PATH = os.path.join(ASSETS_DIR, "game_scene.png")


def _gradient_background(width: int, height: int, top: tuple, bottom: tuple) -> Image.Image:
    """垂直渐变背景"""
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)
    return img


def _draw_room(img: Image.Image):
    """绘制客厅环境：墙、地板、窗、沙发、茶几、装饰画、落地灯"""
    w, h = img.size
    draw = ImageDraw.Draw(img)

    # 地板
    draw.rectangle([0, int(h * 0.62), w, h], fill=(92, 66, 48))
    # 地板线条
    for x in range(0, w, 90):
        draw.line([(x, int(h * 0.62)), (x, h)], fill=(78, 56, 40), width=2)
    # 地毯
    draw.ellipse([int(w * 0.35), int(h * 0.66), int(w * 0.68), int(h * 0.95)], fill=(140, 92, 66))

    # 窗户（左侧）
    wx0, wy0, wx1, wy1 = int(w * 0.05), int(h * 0.10), int(w * 0.24), int(h * 0.46)
    draw.rectangle([wx0, wy0, wx1, wy1], fill=(30, 45, 70))
    draw.rectangle([wx0, wy0, wx1, wy1], outline=(60, 70, 90), width=4)
    # 窗框
    draw.line([(wx0 + (wx1 - wx0) // 2, wy0), (wx0 + (wx1 - wx0) // 2, wy1)], fill=(60, 70, 90), width=3)
    draw.line([(wx0, wy0 + (wy1 - wy0) // 2), (wx1, wy0 + (wy1 - wy0) // 2)], fill=(60, 70, 90), width=3)
    # 月亮
    draw.ellipse([int(w * 0.13), int(h * 0.15), int(w * 0.17), int(h * 0.19)], fill=(230, 220, 180))

    # 装饰画（右侧墙）
    px0, py0, px1, py1 = int(w * 0.76), int(h * 0.08), int(w * 0.88), int(h * 0.22)
    draw.rectangle([px0, py0, px1, py1], fill=(150, 118, 78))
    draw.rectangle([px0 + 6, py0 + 6, px1 - 6, py1 - 6], fill=(190, 150, 100))
    # 画的内容：抽象山景
    draw.ellipse([px0 + 10, py0 + 10, px0 + 30, py0 + 30], fill=(200, 90, 70))
    draw.line([(px0 + 20, py1 - 8), (px0 + 50, py0 + 20), (px0 + 80, py1 - 8)], fill=(120, 80, 50), width=4)

    # 沙发（中部）
    sx0, sy0, sx1, sy1 = int(w * 0.28), int(h * 0.50), int(w * 0.72), int(h * 0.70)
    draw.rounded_rectangle([sx0, sy0, sx1, sy1], radius=18, fill=(60, 70, 90))
    # 坐垫
    draw.rounded_rectangle([sx0 + 12, sy0 + 24, sx1 - 12, sy1 - 10], radius=14, fill=(72, 84, 106))
    # 靠垫
    draw.rounded_rectangle([sx0 + 20, sy0 - 6, sx0 + 70, sy0 + 34], radius=10, fill=(200, 150, 90))
    draw.rounded_rectangle([sx1 - 70, sy0 - 6, sx1 - 20, sy0 + 34], radius=10, fill=(150, 90, 90))

    # 茶几
    tx0, ty0, tx1, ty1 = int(w * 0.40), int(h * 0.72), int(w * 0.60), int(h * 0.78)
    draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=6, fill=(70, 52, 38))
    # 茶杯
    draw.ellipse([int(w * 0.44), int(h * 0.685), int(w * 0.48), int(h * 0.715)], fill=(220, 220, 220))
    draw.ellipse([int(w * 0.52), int(h * 0.685), int(w * 0.56), int(h * 0.715)], fill=(220, 220, 220))

    # ===== 吧台（右侧，角色可以走过去拿酒） =====
    bx0, by0, bx1, by1 = int(w * 0.72), int(h * 0.42), int(w * 0.99), int(h * 0.72)
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=(58, 42, 32))
    draw.rounded_rectangle([bx0 + 6, by0 + 6, bx1 - 6, by0 + 20], radius=4, fill=(80, 60, 44))  # 台面
    # 吧台前柜
    draw.rounded_rectangle([bx0 + 6, int(h * 0.55), bx1 - 6, int(h * 0.72)], radius=6, fill=(46, 34, 26))

    # 酒瓶（吧台上）
    bottle_colors = [(40, 90, 50), (90, 40, 40), (60, 60, 100)]
    for i, bc in enumerate(bottle_colors):
        bx = bx0 + int(28 + i * 34)
        # 瓶身
        draw.rounded_rectangle([bx - 7, int(h * 0.44), bx + 7, int(h * 0.52)], radius=3, fill=bc)
        # 瓶颈
        draw.rectangle([bx - 3, int(h * 0.42), bx + 3, int(h * 0.44)], fill=bc)
        # 酒标
        draw.rounded_rectangle([bx - 5, int(h * 0.465), bx + 5, int(h * 0.50)], radius=1, fill=(230, 220, 190))

    # 酒杯（吧台上）
    glass_x = bx1 - int(30)
    draw.ellipse([glass_x - 6, int(h * 0.45), glass_x + 6, int(h * 0.47)], fill=(200, 220, 230))
    draw.rectangle([glass_x - 4, int(h * 0.47), glass_x + 4, int(h * 0.50)], fill=(180, 200, 210))
    # 杯中酒（红色）
    draw.ellipse([glass_x - 6, int(h * 0.45), glass_x + 6, int(h * 0.465)], fill=(150, 40, 40))

    # 吧台灯光
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([bx0 + int(0.15 * (bx1 - bx0)), int(h * 0.40), bx1 - int(0.15 * (bx1 - bx0)), int(h * 0.55)],
               fill=(255, 200, 120, 22))
    img.paste(glow, (0, 0), glow)

    # 落地灯（最右侧角落）
    lx = int(w * 0.98)
    draw.line([(lx, int(h * 0.28)), (lx, int(h * 0.60))], fill=(50, 45, 40), width=5)
    draw.ellipse([lx - 25, int(h * 0.24), lx + 25, int(h * 0.34)], fill=(220, 180, 90))
    # 灯光光晕
    glow2 = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd2 = ImageDraw.Draw(glow2)
    gd2.ellipse([lx - 80, int(h * 0.20), lx + 80, int(h * 0.58)], fill=(255, 200, 100, 26))
    img.paste(glow2, (0, 0), glow2)


def _draw_person(draw: ImageDraw.ImageDraw, cx: int, feet_y: int, scale: float,
                 skin: tuple, hair: tuple, shirt: tuple, is_female: bool, emotion: str = "neutral"):
    """绘制一个站立的人物角色"""
    head_r = int(26 * scale)
    head_y = feet_y - int(150 * scale)

    # 身体
    draw.rounded_rectangle(
        [cx - int(30 * scale), head_y + head_r - int(4 * scale),
         cx + int(30 * scale), feet_y],
        radius=12, fill=shirt
    )
    # 腿（裤）
    draw.rounded_rectangle(
        [cx - int(26 * scale), feet_y - int(38 * scale),
         cx - int(4 * scale), feet_y],
        radius=6, fill=(55, 52, 60)
    )
    draw.rounded_rectangle(
        [cx + int(4 * scale), feet_y - int(38 * scale),
         cx + int(26 * scale), feet_y],
        radius=6, fill=(55, 52, 60)
    )
    # 手臂
    draw.rounded_rectangle(
        [cx - int(38 * scale), head_y + head_r - int(6 * scale),
         cx - int(24 * scale), head_y + head_r + int(58 * scale)],
        radius=8, fill=shirt
    )
    draw.rounded_rectangle(
        [cx + int(24 * scale), head_y + head_r - int(6 * scale),
         cx + int(38 * scale), head_y + head_r + int(58 * scale)],
        radius=8, fill=shirt
    )
    # 手
    draw.ellipse(
        [cx - int(39 * scale), head_y + head_r + int(54 * scale),
         cx - int(23 * scale), head_y + head_r + int(70 * scale)],
        fill=skin
    )
    draw.ellipse(
        [cx + int(23 * scale), head_y + head_r + int(54 * scale),
         cx + int(39 * scale), head_y + head_r + int(70 * scale)],
        fill=skin
    )

    # 头
    draw.ellipse(
        [cx - head_r, head_y, cx + head_r, head_y + head_r * 2],
        fill=skin
    )
    # 头发
    if is_female:
        # 长发
        draw.ellipse(
            [cx - head_r - 4, head_y - 6, cx + head_r + 4, head_y + head_r * 2 + 10],
            fill=hair
        )
        draw.rounded_rectangle(
            [cx - head_r - 4, head_y + head_r * 2 - 2, cx - int(8 * scale), head_y + head_r * 2 + int(44 * scale)],
            radius=10, fill=hair
        )
        draw.rounded_rectangle(
            [cx + int(8 * scale), head_y + head_r * 2 - 2, cx + head_r + 4, head_y + head_r * 2 + int(44 * scale)],
            radius=10, fill=hair
        )
        # 刘海
        draw.arc([cx - head_r - 2, head_y - 4, cx + head_r + 2, head_y + head_r + 6],
                 start=180, end=360, fill=hair, width=10)
    else:
        # 短发
        draw.arc([cx - head_r - 2, head_y - 6, cx + head_r + 2, head_y + head_r + 6],
                 start=180, end=360, fill=hair, width=12)

    # 表情
    eye_y = head_y + int(head_r * 0.9)
    left_eye = cx - int(10 * scale)
    right_eye = cx + int(10 * scale)
    if emotion == "angry":
        # 皱眉
        draw.line([(left_eye - 8, eye_y - 6), (left_eye + 6, eye_y - 1)], fill=(40, 30, 30), width=3)
        draw.line([(right_eye + 8, eye_y - 6), (right_eye - 6, eye_y - 1)], fill=(40, 30, 30), width=3)
    else:
        draw.line([(left_eye - 8, eye_y - 2), (left_eye + 8, eye_y - 2)], fill=(40, 30, 30), width=3)
        draw.line([(right_eye - 8, eye_y - 2), (right_eye + 8, eye_y - 2)], fill=(40, 30, 30), width=3)
    draw.ellipse([left_eye - 3, eye_y + 2, left_eye + 3, eye_y + 8], fill=(40, 30, 30))
    draw.ellipse([right_eye - 3, eye_y + 2, right_eye + 3, eye_y + 8], fill=(40, 30, 30))

    # 嘴
    mouth_y = head_y + int(head_r * 1.55)
    if emotion == "angry":
        draw.line([(cx - 8, mouth_y + 3), (cx + 8, mouth_y - 2)], fill=(120, 60, 60), width=3)
    elif emotion == "happy":
        draw.arc([cx - 8, mouth_y - 4, cx + 8, mouth_y + 6], start=0, end=180, fill=(120, 60, 60), width=3)
    elif emotion == "sad":
        draw.arc([cx - 8, mouth_y - 2, cx + 8, mouth_y + 8], start=180, end=360, fill=(120, 60, 60), width=3)
    else:
        draw.line([(cx - 8, mouth_y), (cx + 8, mouth_y)], fill=(120, 60, 60), width=3)


def generate_scene() -> str:
    """生成两张图：
    1. game_bg.png — 纯背景图（无人物）→ 作为 Xmax 输入源
    2. game_scene.png — 背景+人物合图（调试参考）
    返回背景图路径。
    """
    W, H = 1280, 720

    # ===== 纯背景图（无人物）=====
    bg = _gradient_background(W, H, (70, 58, 48), (42, 36, 34))
    _draw_room(bg)
    bg = bg.filter(ImageFilter.SMOOTH)
    os.makedirs(ASSETS_DIR, exist_ok=True)
    bg.save(BG_OUTPUT_PATH)

    # ===== 合图（背景+人物，调试参考）=====
    img = bg.copy()
    draw = ImageDraw.Draw(img)
    _draw_person(draw, cx=int(W * 0.33), feet_y=int(H * 0.90), scale=1.0,
                 skin=(232, 190, 160), hair=(30, 24, 20), shirt=(200, 150, 130),
                 is_female=True, emotion="neutral")
    _draw_person(draw, cx=int(W * 0.60), feet_y=int(H * 0.90), scale=1.0,
                 skin=(210, 170, 140), hair=(20, 20, 24), shirt=(70, 80, 100),
                 is_female=False, emotion="neutral")
    img.save(SCENE_OUTPUT_PATH)

    return BG_OUTPUT_PATH


# ===== 场景中关键位置坐标（1280x720 背景图坐标系） =====
# 供前端轨迹控制（sendTracks）使用——角色移动、走向吧台等
# 与 compose_scene.py 的合成人物位置一致（林悦 x=380、陈远 x=800，脚底 y=670）
SCENE_POINTS = {
    "林悦初始": (int(1280 * 0.30), int(720 * 0.65)),   # ≈(384, 468) 林悦身体中心
    "陈远初始": (int(1280 * 0.625), int(720 * 0.63)),  # ≈(800, 454) 陈远身体中心
    "画面中央": (int(1280 * 0.50), int(720 * 0.66)),
    "吧台位置": (int(1280 * 0.82), int(720 * 0.60)),
    "沙发左": (int(1280 * 0.30), int(720 * 0.68)),
    "沙发右": (int(1280 * 0.70), int(720 * 0.68)),
}


def get_scene_points() -> dict:
    """返回场景关键位置坐标（供 API 返回给前端）"""
    return {k: list(v) for k, v in SCENE_POINTS.items()}


if __name__ == "__main__":
    path = generate_scene()
    print(f"✅ 纯背景图已生成: {BG_OUTPUT_PATH}")
    print(f"✅ 合图已生成: {SCENE_OUTPUT_PATH}")
    print(f"📍 场景关键位置: {SCENE_POINTS}")
