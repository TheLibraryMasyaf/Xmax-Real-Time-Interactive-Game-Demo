"""生成一张游戏画面预览图（场景 + 顶栏 + 对话气泡 + 状态卡 + 输入栏）。

这是对前端 index.html 实际 UI 的静态还原，用于在不启动浏览器/不连 Xmax 时
直观展示"游戏长什么样"。输出 game_preview.png（项目根目录）。
"""

import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCENE = os.path.join(ROOT, "frontend", "assets", "game_scene.png")
OUT = os.path.join(ROOT, "game_preview.png")

W, H = 1280, 720

# 颜色（与 index.html 的 CSS 变量一致）
AMBER = (212, 168, 83)
AMBER_GLOW = (240, 201, 109)
GREEN = (90, 171, 122)
BLUE = (107, 155, 210)
ROSE = (201, 122, 138)
TEXT = (232, 230, 227)
TEXT2 = (160, 158, 154)
DARK_BAR = (22, 22, 30)
DARK_CARD = (20, 20, 30)
BORDER = (42, 42, 58)


def load_font(size):
    candidates = [
        ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
        ("/System/Library/Fonts/STHeiti Light.ttc", 0),
        ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 0),
    ]
    for path, idx in candidates:
        try:
            return ImageFont.truetype(path, size, index=idx)
        except Exception:
            continue
    return ImageFont.load_default()


def wrap_text(text, font, max_width):
    """按像素宽度换行（近似，逐字累加）。"""
    lines = []
    cur = ""
    for ch in text:
        test = cur + ch
        if draw_text_width(test, font) <= max_width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_text_width(text, font):
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0]


def draw_text(d, xy, text, font, fill, anchor="la"):
    d.text(xy, text, font=font, fill=fill, anchor=anchor)


def main():
    scene = Image.open(SCENE).convert("RGBA")
    base = scene.copy()

    # 字体
    f_logo = load_font(18)
    f_small = load_font(12)
    f_tiny = load_font(11)
    f_btn = load_font(14)
    f_bubble = load_font(14)

    # 用一个 RGBA 层画所有 UI，最后 alpha 合成
    ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)

    # ===== 顶栏 =====
    bar_h = 46
    d.rectangle([0, 0, W, bar_h], fill=(*DARK_BAR, 230))
    d.line([0, bar_h, W, bar_h], fill=(*BORDER, 255), width=1)
    draw_text(d, (24, bar_h // 2), "交互式戏剧", f_logo, TEXT, anchor="lm")

    # 戏剧张力
    tens_x, tens_w = 560, 200
    draw_text(d, (tens_x, 12), "戏剧张力  0%", f_small, TEXT2, anchor="lm")
    bar_y = 30
    d.rounded_rectangle([tens_x, bar_y, tens_x + tens_w, bar_y + 5], radius=3, fill=(*BORDER, 255))
    # 渐变张力条（当前 0%，画一个微小的起点）
    d.rounded_rectangle([tens_x, bar_y, tens_x + 4, bar_y + 5], radius=2, fill=(*AMBER, 255))

    # 阶段徽章
    d.rounded_rectangle([930, 12, 990, 34], radius=10, fill=(26, 26, 38, 255))
    draw_text(d, (960, 23), "开场", f_small, AMBER, anchor="mm")

    # Xmax 状态
    d.rounded_rectangle([1000, 12, 1100, 34], radius=10, fill=(26, 26, 38, 255))
    draw_text(d, (1050, 23), "Xmax 在线", f_small, GREEN, anchor="mm")

    # ===== 舞台指导（顶部中央） =====
    sd_text = "陈远打开公寓大门，面带微笑但眼神略显紧张。他做了个夸张的欢迎手势……"
    sd_box = (W // 2 - 320, 58, W // 2 + 320, 86)
    d.rounded_rectangle(sd_box, radius=18, fill=(0, 0, 0, 120))
    draw_text(d, (W // 2, 72), sd_text, f_small, (200, 196, 188), anchor="mm")

    # ===== 对话气泡（陈远，右侧） =====
    bubble_w = 280
    bubble_x1 = W - 40 - bubble_w
    bubble_x2 = W - 40
    name = "陈远"
    lines = wrap_text(
        "哎呀！你可算来了！快进来快进来——呃，悦悦今天心情不太好，你懂的。",
        f_bubble, bubble_w - 28,
    )
    line_h = 22
    bubble_y1 = 130
    bubble_y2 = bubble_y1 + 30 + len(lines) * line_h

    d.rounded_rectangle([bubble_x1, bubble_y1, bubble_x2, bubble_y2], radius=12,
                        fill=(*DARK_CARD, 220), outline=(*AMBER, 90), width=1)
    draw_text(d, (bubble_x1 + 14, bubble_y1 + 12), name, f_small, AMBER)
    ty = bubble_y1 + 30
    for ln in lines:
        draw_text(d, (bubble_x1 + 14, ty), ln, f_bubble, TEXT)
        ty += line_h
    # 气泡尾巴
    d.polygon([(bubble_x1 + bubble_w // 2 - 8, bubble_y2), (bubble_x1 + bubble_w // 2 + 8, bubble_y2),
               (bubble_x1 + bubble_w // 2, bubble_y2 + 10)], fill=(*DARK_CARD, 220))

    # ===== 角色状态卡（右下角） =====
    card_w = 200
    card_x1 = W - 20 - card_w
    card_x2 = W - 20

    def draw_card(y, name, emo, affinity, awareness):
        c = DARK_CARD
        d.rounded_rectangle([card_x1, y, card_x2, y + 84], radius=12,
                            fill=(*c, 210), outline=(*BORDER, 255), width=1)
        draw_text(d, (card_x1 + 12, y + 14), name, f_small, TEXT)
        # 情绪 pill
        d.rounded_rectangle([card_x1 + card_w - 66, y + 10, card_x1 + card_w - 12, y + 26],
                            radius=8, fill=(*AMBER, 40))
        draw_text(d, (card_x1 + card_w - 39, y + 18), emo, f_tiny, AMBER, anchor="mm")
        # 好感
        draw_text(d, (card_x1 + 12, y + 36), "好感", f_tiny, TEXT2)
        draw_text(d, (card_x1 + card_w - 12, y + 36), f"{affinity}", f_tiny, TEXT2, anchor="ra")
        d.rounded_rectangle([card_x1 + 12, y + 50, card_x1 + card_w - 12, y + 54], radius=2, fill=(*BORDER, 255))
        d.rounded_rectangle([card_x1 + 12, y + 50, card_x1 + 12 + int((card_w - 24) * affinity / 100), y + 54],
                            radius=2, fill=(*AMBER, 255))
        # 认知
        draw_text(d, (card_x1 + 12, y + 62), "认知", f_tiny, TEXT2)
        draw_text(d, (card_x1 + card_w - 12, y + 62), f"{awareness}", f_tiny, TEXT2, anchor="ra")
        d.rounded_rectangle([card_x1 + 12, y + 76, card_x1 + card_w - 12, y + 80], radius=2, fill=(*BORDER, 255))
        d.rounded_rectangle([card_x1 + 12, y + 76, card_x1 + 12 + int((card_w - 24) * awareness / 100), y + 80],
                            radius=2, fill=(*BLUE, 255))

    draw_card(H - 204, "林悦", "平静", 50, 0)
    draw_card(H - 112, "陈远", "平静", 50, 0)

    # ===== 底部输入栏 =====
    inp_w = 560
    inp_x1 = W // 2 - inp_w // 2
    inp_y1 = H - 68
    inp_y2 = H - 20
    d.rounded_rectangle([inp_x1, inp_y1, inp_x1 + inp_w, inp_y2], radius=24,
                        fill=(10, 10, 16, 180), outline=(*AMBER, 64), width=1)
    draw_text(d, (inp_x1 + 18, (inp_y1 + inp_y2) // 2), "输入你想说的话...", f_btn, (107, 105, 112), anchor="lm")
    # 发送按钮
    d.rounded_rectangle([inp_x1 + inp_w - 86, inp_y1 + 6, inp_x1 + inp_w - 8, inp_y2 - 6],
                        radius=20, fill=(*AMBER, 255))
    draw_text(d, (inp_x1 + inp_w - 47, (inp_y1 + inp_y2) // 2), "发送", f_btn, (13, 13, 18), anchor="mm")

    # 合成
    out = Image.alpha_composite(base, ui)
    out.convert("RGB").save(OUT, "PNG")
    print(f"✅ 预览图已生成: {OUT} ({out.size})")


if __name__ == "__main__":
    main()
