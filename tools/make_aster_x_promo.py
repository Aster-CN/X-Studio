"""Render the 89.3-second AsterAI × X Studio promo film.

The film is generated locally from real project screenshots, original vector-like
typography and an original procedural score. No network, stock footage, TTS or
third-party runtime package is used. Pillow, numpy and ffmpeg are build helpers.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import random
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".tmp" / "promo"
W, H, FPS = 1920, 1080, 30
FFMPEG = Path(r"D:\office\_diag\ffmpeg\package\ffmpeg.exe")
ASTER_LOGO = Path(r"D:\office\AsterAI\assets\AsterAI-transparent.png")
X_LOGO = ROOT / "assets" / "xstudio-256.png"
X_SHOT = ROOT / "docs" / "evidence" / "assets" / "X-v0.1.1-M-0.1.1-自携运行时-启动-2026-12-20.png"

WHITE = (241, 246, 250)
SOFT = (203, 216, 227)
MUTED = (153, 172, 188)
DIM = (102, 125, 145)
GOLD = (246, 190, 89)
GOLD_HI = (255, 220, 128)
CREAM = (255, 242, 204)
TEAL = (45, 212, 191)
TEAL_HI = (94, 234, 212)
BLUE = (125, 166, 255)
BLUE_HI = (159, 197, 255)
CORAL = (251, 146, 92)
ROSE = (244, 154, 171)


def rgb(value, alpha=255):
    return (value[0], value[1], value[2], alpha)


@lru_cache(maxsize=128)
def font(name: str, size: int):
    path = {
        "cn": r"C:\Windows\Fonts\msyh.ttc",
        "bold": r"C:\Windows\Fonts\msyhbd.ttc",
        "ui": r"C:\Windows\Fonts\segoeui.ttf",
        "uib": r"C:\Windows\Fonts\segoeuib.ttf",
        "mono": r"C:\Windows\Fonts\consola.ttf",
        "monob": r"C:\Windows\Fonts\consolab.ttf",
    }[name]
    return ImageFont.truetype(path, size=size)


def gradient(top, bottom):
    import numpy as np

    a = np.array(top, dtype=np.float32)
    b = np.array(bottom, dtype=np.float32)
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    row = np.rint(a[None, :] * (1.0 - y) + b[None, :] * y).astype(np.uint8)
    arr = np.repeat(row[:, None, :], W, axis=1)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def add_glow(img, center, radius, color, strength=55, blur=150):
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    x, y = center
    d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=strength)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    color_layer = Image.new("RGB", (W, H), color)
    return Image.composite(color_layer, img.convert("RGB"), mask).convert("RGBA")


def add_stars(img, seed, color, count=52):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(count):
        x = rng.randrange(40, W - 40)
        y = rng.randrange(40, H - 85)
        r = rng.choice([1, 1, 1, 2, 2, 3])
        alpha = rng.randrange(18, 65)
        d.ellipse((x - r, y - r, x + r, y + r), fill=rgb(color, alpha))
    return img


def add_card(img, box, radius, accent=None, fill=(14, 28, 46, 220), outline_alpha=64, width=2):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    outline = rgb(accent, outline_alpha) if accent else None
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    return Image.alpha_composite(img, layer)


@lru_cache(maxsize=32)
def _badge(diameter):
    # Oversample the vector shapes and downsample for clean curves.
    big = diameter * 3
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((3, 3, big - 4, big - 4), fill=(255, 243, 203, 255))
    d.ellipse((12, 12, big - 13, big - 13), outline=(255, 255, 255, 170), width=max(4, big // 68))
    icon = Image.open(ASTER_LOGO).convert("RGBA").resize((int(big * 0.82), int(big * 0.82)), Image.Resampling.LANCZOS)
    layer.alpha_composite(icon, ((big - icon.width) // 2, (big - icon.height) // 2))
    return layer.resize((diameter, diameter), Image.Resampling.LANCZOS)


def add_aster_logo(img, center, diameter, glow=105):
    x, y = center
    img = add_glow(img, center, int(diameter * 0.68), GOLD, strength=glow, blur=max(35, diameter // 4))
    badge = _badge(diameter)
    img.alpha_composite(badge, (x - diameter // 2, y - diameter // 2))
    return img


@lru_cache(maxsize=32)
def _x_logo(diameter):
    return Image.open(X_LOGO).convert("RGBA").resize((diameter, diameter), Image.Resampling.LANCZOS)


def add_x_logo(img, center, diameter, glow=100):
    x, y = center
    img = add_glow(img, center, int(diameter * 0.68), TEAL, strength=glow, blur=max(35, diameter // 4))
    icon = _x_logo(diameter)
    img.alpha_composite(icon, (x - diameter // 2, y - diameter // 2))
    return img


def pill_width(draw, text, fnt, padx=28, pady=12):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0] + 2 * padx, box[3] - box[1] + 2 * pady


def draw_pill(img, x, y, text, fnt, color, fill_alpha=24, outline_alpha=160, padx=28, pady=12):
    d = ImageDraw.Draw(img)
    w, h = pill_width(d, text, fnt, padx, pady)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=rgb(color, fill_alpha), outline=rgb(color, outline_alpha), width=2)
    img = Image.alpha_composite(img, layer)
    ImageDraw.Draw(img).text((x + w // 2, y + h // 2), text, font=fnt, fill=color, anchor="mm")
    return img, w, h


def draw_pill_row(img, center_x, y, labels, fnt, color, gap=20, **kwargs):
    d = ImageDraw.Draw(img)
    widths = [pill_width(d, label, fnt, kwargs.get("padx", 28), kwargs.get("pady", 12))[0] for label in labels]
    total = sum(widths) + gap * (len(labels) - 1)
    x = center_x - total // 2
    for label, w in zip(labels, widths):
        img, _, _ = draw_pill(img, x, y, label, fnt, color, **kwargs)
        x += w + gap
    return img


def add_footer(img, accent, right="PROMO FILM  ·  2026.12"):
    d = ImageDraw.Draw(img)
    d.text((130, 1003), "ASTER 开源计划   /   AsterAI × X Studio", font=font("cn", 23), fill=DIM)
    d.text((1790, 1003), right, font=font("uib", 22), fill=DIM, anchor="ra")
    d.line((130, 1050, 1790, 1050), fill=(72, 94, 112, 105), width=3)
    return img


def lines(draw, x, y, texts, fnt, fill, leading, anchor=None):
    for i, text in enumerate(texts):
        draw.text((x, y + i * leading), text, font=fnt, fill=fill, anchor=anchor)


# ---------------------------------------------------------------------------
# Scene 1 — cold open
# ---------------------------------------------------------------------------


def scene_open():
    img = gradient((4, 10, 21), (9, 22, 39))
    img = add_glow(img, (510, 425), 340, GOLD, strength=68, blur=140)
    img = add_glow(img, (1410, 425), 340, TEAL, strength=74, blur=140)
    img = add_stars(img, 101, GOLD, 48)
    img = add_stars(img, 102, TEAL_HI, 48)
    d = ImageDraw.Draw(img)
    d.text((960, 118), "ASTER 开源计划   ·   PROMO 2026", font=font("bold", 30), fill=(205, 181, 127), anchor="mm")
    # Thin horizon rules leave air around the two emblems.
    d.line((240, 118, 610, 118), fill=(125, 105, 77, 170), width=2)
    d.line((1310, 118, 1680, 118), fill=(58, 131, 130, 185), width=2)
    img = add_aster_logo(img, (505, 412), 310)
    img = add_x_logo(img, (1415, 412), 302)
    d = ImageDraw.Draw(img)
    d.text((960, 412), "×", font=font("ui", 70), fill=(142, 160, 176), anchor="mm")
    d.text((960, 659), "从一颗自己的 AI，", font=font("bold", 92), fill=WHITE, anchor="mm")
    d.text((960, 790), "到一门自己的语言。", font=font("bold", 92), fill=WHITE, anchor="mm")
    d.text((960, 928), "两项正在生长的开源实践   ·   一份把想法写进现实的耐心", font=font("cn", 34), fill=SOFT, anchor="mm")
    return add_footer(img, GOLD, "OPENING  ·  01")


# ---------------------------------------------------------------------------
# Scene 2 — AsterAI, the first spark
# ---------------------------------------------------------------------------


def scene_aster():
    img = gradient((13, 14, 21), (26, 20, 16))
    img = add_glow(img, (430, 488), 390, GOLD, strength=84, blur=170)
    img = add_glow(img, (1500, 870), 320, CORAL, strength=26, blur=170)
    img = add_stars(img, 201, GOLD, 44)
    img = add_aster_logo(img, (425, 438), 390)
    d = ImageDraw.Draw(img)
    d.text((425, 718), "AsterAI", font=font("uib", 92), fill=GOLD_HI, anchor="mm")
    d.text((425, 808), "自己的火种  ·  自己的路", font=font("cn", 34), fill=(222, 201, 165), anchor="mm")
    d.line((717, 215, 717, 863), fill=(166, 132, 78, 115), width=2)
    d.text((760, 170), "01   /   ASTERAI  ·  早期预览", font=font("bold", 30), fill=GOLD)
    d.text((752, 242), "先是一颗", font=font("bold", 100), fill=WHITE)
    d.text((752, 368), "自己的火种。", font=font("bold", 100), fill=GOLD_HI)
    lines(d, 758, 545, ["不是只接入别人的模型。", "从自有模型火种出发，继续训练。"], font("cn", 42), SOFT, 66)
    img2, _, _ = draw_pill(img, 756, 714, "NEXT Me Q4", font("monob", 34), GOLD_HI)
    img2, _, _ = draw_pill(img2, 1058, 714, "本地运行", font("bold", 34), GOLD_HI)
    img2, _, _ = draw_pill(img2, 1268, 714, "持续训练", font("bold", 34), GOLD_HI)
    d = ImageDraw.Draw(img2)
    d.text((758, 864), "AsterAI 1.0.10 早期预览   ·   推理借用 llama.cpp", font=font("cn", 32), fill=(175, 161, 140))
    return add_footer(img2, GOLD, "ASTERAI  ·  02")


# ---------------------------------------------------------------------------
# Scene 3 — NEXT Me Q4 in three numbers
# ---------------------------------------------------------------------------


def scene_numbers():
    img = gradient((16, 15, 22), (8, 17, 29))
    img = add_glow(img, (1590, 360), 420, GOLD, strength=64, blur=170)
    img = add_glow(img, (260, 850), 320, TEAL, strength=30, blur=170)
    img = add_stars(img, 301, GOLD, 46)
    d = ImageDraw.Draw(img)
    d.text((130, 118), "02   /   NEXT ME Q4  ·  从火种出发", font=font("bold", 30), fill=GOLD)
    d.text((130, 178), "一个更小、更自主的起点。", font=font("bold", 82), fill=WHITE)
    d.text((133, 291), "AsterAI 1.0.10 早期预览的模型组合", font=font("cn", 34), fill=MUTED)
    cards = [
        (130, "34.7亿", "可训练参数", "NEXT Me 架构", GOLD),
        (699, "41 层", "Transformer 网络层", "Q4 量化 · 本机推理", GOLD),
        (1268, "Q4", "4-bit 量化权重", "约 1.26 GB · 借 llama.cpp 运行", GOLD),
    ]
    for x, big, label, sub, accent in cards:
        img = add_card(img, (x, 370, x + 522, 842), 30, accent, fill=(24, 23, 30, 222), outline_alpha=74)
    d = ImageDraw.Draw(img)
    for x, big, label, sub, accent in cards:
        cx = x + 261
        # A small decorative gold rule above each figure.
        d.rounded_rectangle((cx - 27, 414, cx + 27, 421), radius=3, fill=rgb(GOLD, 200))
        big_font = font("bold", 136) if big != "41 层" else font("bold", 138)
        d.text((cx, 530), big, font=big_font, fill=GOLD_HI, anchor="mm")
        d.line((x + 68, 640, x + 454, 640), fill=(105, 93, 77, 135), width=2)
        d.text((cx, 692), label, font=font("bold", 40), fill=WHITE, anchor="mm")
        d.text((cx, 757), sub, font=font("cn", 28), fill=SOFT, anchor="mm")
    d.text((960, 901), "从 AsterAI 火种继续训练，再把推理借给 llama.cpp。", font=font("bold", 39), fill=WHITE, anchor="mm")
    d.text((960, 955), "模型权重与运行方式仍可能继续变化  ·  不将早期预览描述为最终形态", font=font("cn", 28), fill=DIM, anchor="mm")
    return add_footer(img, GOLD, "NEXT ME Q4  ·  03")


# ---------------------------------------------------------------------------
# Scene 4 — AsterAI 121Pro experimental memory & safety
# ---------------------------------------------------------------------------


def scene_memory():
    img = gradient((7, 15, 27), (15, 17, 30))
    img = add_glow(img, (230, 260), 370, GOLD, strength=36, blur=170)
    img = add_glow(img, (1630, 440), 360, BLUE, strength=40, blur=170)
    img = add_stars(img, 401, TEAL_HI, 40)
    d = ImageDraw.Draw(img)
    d.text((130, 120), "03   /   ASTERAI 121PRO  ·  试验版", font=font("bold", 30), fill=GOLD)
    d.text((130, 177), "记住事实，也记住如何陪你。", font=font("bold", 82), fill=WHITE)
    d.text((132, 290), "两套记忆   ·   一条本地检索   ·   一道规则式安全边界", font=font("cn", 34), fill=SOFT)
    cards = [
        ("01", "JSON 记忆", "事实 · 结构化留存", ["把重要的事实", "留在身边。"], GOLD, GOLD_HI),
        ("02", "SQL 记忆", "记忆归档 · 检索", ["让记忆有迹可循，", "让上下文接得上。"], BLUE, BLUE_HI),
        ("03", "本地检索", "TF-IDF · 本地关键词", ["不必事事问云端，", "先在自己的记忆里找。"], TEAL, TEAL_HI),
        ("04", "危机闸", "规则式安全边界", ["先识别风险，", "再决定如何回应。"], CORAL, (255, 180, 123)),
    ]
    for i, (num, title, sub, body, accent, accent_hi) in enumerate(cards):
        x = 130 + i * 434
        img = add_card(img, (x, 350, x + 396, 822), 28, accent, fill=(15, 28, 46, 226), outline_alpha=86)
    d = ImageDraw.Draw(img)
    for i, (num, title, sub, body, accent, accent_hi) in enumerate(cards):
        x = 130 + i * 434
        d.text((x + 38, 382), num, font=font("monob", 28), fill=accent)
        d.text((x + 38, 441), title, font=font("bold", 55 if title != "JSON 记忆" else 50), fill=accent_hi)
        d.text((x + 38, 528), sub, font=font("bold", 27), fill=accent)
        lines(d, x + 38, 620, body, font("cn", 35), WHITE, 59)
        # Small motif: a soft active dot at the bottom of each card.
        d.ellipse((x + 38, 765, x + 50, 777), fill=accent)
        d.line((x + 64, 771, x + 160, 771), fill=rgb(accent, 120), width=2)
    d.text((960, 879), "另有可开关的 MOD 权限声明  ·  权限与状态，应交还给使用者", font=font("cn", 35), fill=SOFT, anchor="mm")
    d.text((960, 946), "早期 Demo：记住状态，不等于真正理解你。", font=font("bold", 43), fill=GOLD_HI, anchor="mm")
    return add_footer(img, GOLD, "ASTERAI 121PRO  ·  04")


# ---------------------------------------------------------------------------
# Scene 5 — bridge from AsterAI to X
# ---------------------------------------------------------------------------


def scene_bridge():
    img = gradient((7, 13, 26), (12, 25, 38))
    img = add_glow(img, (470, 420), 390, GOLD, strength=52, blur=170)
    img = add_glow(img, (1450, 420), 390, TEAL, strength=68, blur=170)
    img = add_stars(img, 501, GOLD, 42)
    img = add_stars(img, 502, TEAL_HI, 44)
    d = ImageDraw.Draw(img)
    d.text((960, 117), "ASTER 开源计划   /   第二项目", font=font("bold", 31), fill=(199, 211, 223), anchor="mm")
    d.line((610, 117, 746, 117), fill=(145, 120, 78, 160), width=2)
    d.line((1174, 117, 1310, 117), fill=(50, 144, 142, 180), width=2)
    img = add_aster_logo(img, (780, 300), 156)
    img = add_x_logo(img, (1140, 300), 162)
    d = ImageDraw.Draw(img)
    d.line((872, 300, 1028, 300), fill=(150, 170, 186, 175), width=3)
    d.polygon([(1028, 300), (1010, 289), (1010, 311)], fill=(150, 170, 186, 220))
    d.text((960, 496), "从陪伴的探索，", font=font("bold", 100), fill=WHITE, anchor="mm")
    d.text((960, 621), "到创造的起点。", font=font("bold", 100), fill=TEAL_HI, anchor="mm")
    d.text((960, 777), "“简单易懂；下可到底层开发，上可到 AI 编程。”", font=font("cn", 45), fill=(223, 233, 240), anchor="mm")
    d.text((960, 889), "X 编程语言   ·   X Studio", font=font("bold", 52), fill=TEAL_HI, anchor="mm")
    d.text((960, 954), "同一份开源计划，两条并行的实践   →   下一章，把想法写进工具", font=font("cn", 31), fill=MUTED, anchor="mm")
    return add_footer(img, TEAL, "BRIDGE  ·  05")


# ---------------------------------------------------------------------------
# Scene 6 — X Studio, with a real screenshot
# ---------------------------------------------------------------------------


@lru_cache(maxsize=4)
def _shot(width):
    source = Image.open(X_SHOT).convert("RGB")
    height = round(width * source.height / source.width)
    return source.resize((width, height), Image.Resampling.LANCZOS)


def scene_xstudio():
    img = gradient((5, 14, 26), (6, 27, 36))
    img = add_glow(img, (1540, 500), 440, TEAL, strength=68, blur=165)
    img = add_glow(img, (220, 880), 300, GOLD, strength=22, blur=170)
    img = add_stars(img, 601, TEAL_HI, 42)
    d = ImageDraw.Draw(img)
    d.text((130, 132), "X 编程语言   /   X STUDIO", font=font("bold", 30), fill=TEAL_HI)
    d.text((125, 200), "第一块", font=font("bold", 96), fill=WHITE)
    d.text((125, 320), "自有的土壤。", font=font("bold", 96), fill=WHITE)
    img, w1, _ = draw_pill(img, 130, 474, "X v0.1.1 Beta", font("monob", 33), TEAL_HI, fill_alpha=22)
    img, _, _ = draw_pill(img, 130 + w1 + 16, 474, "M-0.1.1", font("monob", 33), GOLD_HI, fill_alpha=20)
    d = ImageDraw.Draw(img)
    features = [
        "自有前端、静态检查与类型化 IR",
        "借 C 族后端，生成原生 PE",
        "dif：有界数值、条件、循环与递归",
        "字符串与多种数值返回值",
    ]
    y0 = 597
    for i, line in enumerate(features):
        yy = y0 + i * 59
        d.ellipse((133, yy + 16, 145, yy + 28), fill=TEAL_HI if i != 1 else GOLD)
        d.text((166, yy), line, font=font("cn", 37), fill=WHITE)
    d.text((130, 881), "语法代 X-0.1.3   ·   IR xcf-ir/0.2   ·   仍是早期子集", font=font("cn", 28), fill=DIM)
    # Frame the screenshot with a restrained dark-glass mat and teal glow.
    x, y, sw = 824, 175, 992
    shot = _shot(sw)
    sh = shot.height
    mat = 13
    img = add_glow(img, (x + sw // 2, y + sh // 2), 390, TEAL, strength=34, blur=80)
    img = add_card(img, (x - mat, y - mat, x + sw + mat, y + sh + mat), 24, TEAL, fill=(8, 22, 34, 255), outline_alpha=152, width=2)
    img.paste(shot, (x, y))
    # Rounded-clipping is unnecessary for the almost-flat interior screenshot.
    d = ImageDraw.Draw(img)
    d.text((x + 4, y + sh + 38), "真实运行截图   ·   X Studio v0.1.1 Beta   ·   X 有头示例", font=font("cn", 29), fill=MUTED)
    return add_footer(img, TEAL, "X STUDIO  ·  06")


# ---------------------------------------------------------------------------
# Scene 7 — one workbench, three routes
# ---------------------------------------------------------------------------


def scene_three():
    img = gradient((6, 15, 30), (12, 24, 38))
    img = add_glow(img, (240, 390), 330, TEAL, strength=38, blur=160)
    img = add_glow(img, (1660, 560), 350, BLUE, strength=42, blur=170)
    img = add_stars(img, 701, TEAL_HI, 39)
    img = add_stars(img, 702, GOLD, 28)
    d = ImageDraw.Draw(img)
    d.text((960, 108), "ONE WORKBENCH   /   THREE LANGUAGES", font=font("uib", 28), fill=TEAL_HI, anchor="mm")
    d.text((960, 195), "三种语言，各走各的路。", font=font("bold", 86), fill=WHITE, anchor="mm")
    d.text((960, 278), "同一个 X Studio   ·   兼容代 M-0.1.1   ·   语法代 X-0.1.3", font=font("cn", 33), fill=SOFT, anchor="mm")
    cards = [
        ("X", "X 编程语言", "自有前端  →  类型化 IR", ["从词法、AST 到 IR，", "自有前端与静态检查。", "再借 C 族后端发射。"], TEAL, TEAL_HI, "自有前端  /  借用后端"),
        ("C", "C11 · 借用 GCC", "独立宿主模式", ["不经过 X 前端与 IR，", "由本机 GCC 直接编译。", "仍需要本机工具链。"], GOLD, GOLD_HI, "借用宿主  /  系统工具"),
        ("Py", "Python", "CPython 3.14.2 + Tk", ["便携包自带解释器、", "常用标准库与 Tk。", "仍是借用宿主。"], BLUE, BLUE_HI, "随包附带  /  仍是借用"),
    ]
    for i, (_, _, _, _, accent, _, _) in enumerate(cards):
        x = 130 + i * 570
        img = add_card(img, (x, 337, x + 520, 804), 30, accent, fill=(13, 28, 47, 230), outline_alpha=86)
    d = ImageDraw.Draw(img)
    for i, (big, title, sub, body, accent, accent_hi, footer) in enumerate(cards):
        x = 130 + i * 570
        # Top accent bar.
        d.rounded_rectangle((x + 42, 377, x + 138, 385), radius=4, fill=accent)
        # Oversized letter as quiet background texture.
        tex = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        td = ImageDraw.Draw(tex)
        td.text((x + 472, 754), big, font=font("uib", 150 if len(big) < 3 else 116), fill=rgb(accent, 24), anchor="rs")
        img = Image.alpha_composite(img, tex)
        d = ImageDraw.Draw(img)
        d.text((x + 42, 419), title, font=font("bold", 58), fill=accent_hi)
        d.text((x + 44, 506), sub, font=font("bold", 30), fill=accent)
        lines(d, x + 44, 588, body, font("cn", 34), WHITE, 57)
        d.text((x + 44, 752), footer, font=font("cn", 25), fill=MUTED)
    d = ImageDraw.Draw(img)
    d.text((960, 852), "便携包不再依赖另装 Python；C 与 X 的生成仍需本机 GCC。", font=font("bold", 38), fill=WHITE, anchor="mm")
    d.text((960, 912), "统一工作台  ≠  统一 ABI，也不等于自动互操作。", font=font("bold", 35), fill=GOLD_HI, anchor="mm")
    d.text((960, 964), "X 的后端与宿主运行时仍是借用件   ·   不称 G4 / 自举完成", font=font("cn", 29), fill=MUTED, anchor="mm")
    return add_footer(img, TEAL, "THREE ROUTES  ·  07")


# ---------------------------------------------------------------------------
# Scene 8 — honest ending / invitation
# ---------------------------------------------------------------------------


def scene_close():
    img = gradient((6, 10, 20), (10, 20, 32))
    img = add_glow(img, (230, 230), 380, GOLD, strength=42, blur=175)
    img = add_glow(img, (1640, 860), 400, TEAL, strength=48, blur=175)
    img = add_stars(img, 801, GOLD, 36)
    img = add_stars(img, 802, TEAL_HI, 38)
    d = ImageDraw.Draw(img)
    d.text((960, 96), "写在最后   /   HONESTY & INVITATION", font=font("bold", 29), fill=GOLD)
    d.text((960, 171), "早期版本，不是完成时。", font=font("bold", 91), fill=WHITE, anchor="mm")
    img = draw_pill_row(img, 960, 250, ["AsterAI 1.0.10  ·  早期预览", "X Studio v0.1.1 Beta  ·  早期版本"], font("bold", 31), GOLD_HI, gap=26, fill_alpha=19)
    img = add_card(img, (130, 368, 1790, 747), 30, GOLD, fill=(12, 25, 40, 220), outline_alpha=86)
    d = ImageDraw.Draw(img)
    statements = [
        ("AsterAI 1.0.10 仍是早期预览；X Studio v0.1.1 Beta 仍是早期版本。", GOLD_HI),
        ("X Studio 是可执行程序；我们没有数字证书，Windows 可能提示“未知发布者”。", GOLD_HI),
        ("请核对官方 SHA-256；不要为了运行程序而关闭安全防护。", TEAL_HI),
        ("自举原始时代已经宣告，但真正的自举还未完成。", TEAL_HI),
    ]
    for i, (text, accent) in enumerate(statements):
        yy = 414 + i * 77
        d.ellipse((172, yy + 18, 186, yy + 32), fill=accent)
        d.text((211, yy), text, font=font("cn", 38), fill=WHITE)
    d.text((960, 820), "从一颗火种，到自己的工具。", font=font("bold", 68), fill=TEAL_HI, anchor="mm")
    d.text((960, 905), "下一步：继续走向自己的编译器、自己的库与自己的标准函数。", font=font("cn", 38), fill=GOLD_HI, anchor="mm")
    d.text((960, 966), "github.com/Aster-CN/X-Studio     ·     gitee.com/Aster-home/X-Studio", font=font("uib", 29), fill=SOFT, anchor="mm")
    return add_footer(img, TEAL, "THANK YOU  ·  08")


# name, duration, accent, zoom-start, zoom-end
SCENES = [
    ("open", 6.5, GOLD, 1.000, 1.028),
    ("aster", 11.0, GOLD, 1.026, 1.000),
    ("numbers", 12.0, GOLD, 1.000, 1.026),
    ("memory", 14.0, GOLD, 1.026, 1.000),
    ("bridge", 8.5, TEAL, 1.000, 1.026),
    ("xstudio", 15.0, TEAL, 1.026, 1.000),
    ("three", 13.0, TEAL, 1.000, 1.026),
    ("close", 9.3, TEAL, 1.026, 1.000),
]
TOTAL = sum(s[1] for s in SCENES)
BUILDERS = {
    "open": scene_open, "aster": scene_aster, "numbers": scene_numbers, "memory": scene_memory,
    "bridge": scene_bridge, "xstudio": scene_xstudio, "three": scene_three, "close": scene_close,
}


@lru_cache(maxsize=8)
def base_scene(index):
    return BUILDERS[SCENES[index][0]]()


def render_base(index, p):
    _, _, _, z0, z1 = SCENES[index]
    z = z0 + (z1 - z0) * p
    cw, ch = W / z, H / z
    left = (W - cw) / 2.0
    top = (H - ch) / 2.0
    return base_scene(index).resize((W, H), Image.Resampling.LANCZOS, box=(left, top, left + cw, top + ch))


_rng = random.Random(4150)
PARTICLES = [
    (_rng.randrange(30, W - 30), _rng.uniform(0, H + 90), _rng.uniform(5, 22), _rng.uniform(0.6, 2.4), _rng.uniform(0, math.tau), _rng.uniform(4, 14))
    for _ in range(34)
]


def render_frame(frame_index):
    t = frame_index / FPS
    elapsed = 0.0
    index = 0
    for i, (_, dur, _, _, _) in enumerate(SCENES):
        if t < elapsed + dur or i == len(SCENES) - 1:
            index = i
            break
        elapsed += dur
    dur = SCENES[index][1]
    local = max(0.0, min(dur, t - elapsed))
    p = local / dur
    img = render_base(index, p)
    accent = SCENES[index][2]
    # Slow rising sparks, with soft twinkle. Kept sparse to avoid distracting
    # from the typography and actual product screenshot.
    particles = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(particles)
    for x0, y0, speed, radius, phase, wobble in PARTICLES:
        y = (y0 - speed * t) % (H + 90) - 45
        x = x0 + math.sin(phase + t * 0.62) * wobble
        tw = 0.5 + 0.5 * math.sin(phase + t * 1.3)
        alpha = int(25 + 72 * tw)
        r = radius
        pd.ellipse((x - r, y - r, x + r, y + r), fill=rgb(accent, alpha))
        if r > 1.7:
            pd.ellipse((x - r * 2.6, y - r * 2.6, x + r * 2.6, y + r * 2.6), fill=rgb(accent, int(alpha * 0.15)))
    img = Image.alpha_composite(img, particles)
    # Global timeline rail.
    d = ImageDraw.Draw(img, "RGBA")
    x0, x1, yy = 130, 1790, 1050
    progress = min(1.0, max(0.0, t / TOTAL))
    xp = int(x0 + (x1 - x0) * progress)
    d.line((x0, yy, x1, yy), fill=(72, 94, 112, 135), width=3)
    d.rounded_rectangle((x0, yy - 2, xp, yy + 2), radius=2, fill=rgb(accent, 235))
    if xp > x0 + 4:
        d.ellipse((xp - 5, yy - 5, xp + 5, yy + 5), fill=rgb(accent, 255))
    # Gentle fade on both sides of every cut; no sudden white flash.
    fade = min(1.0, local / 0.34, (dur - local) / 0.34)
    fade = max(0.0, fade)
    fade = fade * fade * (3 - 2 * fade)
    frame = img.convert("RGB")
    if fade < 0.999:
        frame = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), frame, fade)
    return frame


def make_preview():
    target = TMP / "preview"
    target.mkdir(parents=True, exist_ok=True)
    start = 0.0
    for i, (name, dur, _, _, _) in enumerate(SCENES):
        img = render_frame(int((start + dur * 0.55) * FPS))
        path = target / f"{i + 1:02d}_{name}.png"
        img.save(path)
        print(path)
        start += dur


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def render_film(out: Path, music: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    log_path = TMP / "ffmpeg-render.log"
    log = open(log_path, "wb")
    total_frames = round(TOTAL * FPS)
    cmd = [
        str(FFMPEG), "-hide_banner", "-y", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(music),
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-tune", "animation",
        "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart",
        "-metadata", "title=AsterAI × X Studio · 从一颗火种，到自己的工具",
        "-metadata", "artist=Aster 开源计划 / Aster-ded (Aster) + DSH Agent",
        "-metadata", "comment=早期预览宣传片；X Studio 是可执行程序，我们没有数字证书。画面为真实运行截图与原创排版，配乐程序化成声，无旁白。",
        str(out),
    ]
    started = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
    try:
        for i in range(total_frames):
            frame = render_frame(i)
            proc.stdin.write(frame.tobytes())
            if i % 150 == 0:
                print(f"frame {i}/{total_frames}  t={i / FPS:5.1f}s  render elapsed={time.time() - started:5.1f}s", flush=True)
        proc.stdin.close()
        code = proc.wait()
    except Exception:
        proc.kill()
        raise
    finally:
        log.close()
    if code != 0:
        sys.stderr.write(log_path.read_text(errors="replace"))
        raise SystemExit(f"ffmpeg failed: {code}")
    print(f"DONE {out} {out.stat().st_size} bytes in {time.time() - started:.1f}s sha256={sha256(out)}", flush=True)
    print(log_path.read_text(errors="replace")[-1800:])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "dist" / "AsterAI-x-XStudio-promo-2026-12-20.mp4"))
    ap.add_argument("--music", default=str(TMP / "music.wav"))
    args = ap.parse_args()
    if args.preview:
        make_preview()
    if args.render:
        render_film(Path(args.out), Path(args.music))
