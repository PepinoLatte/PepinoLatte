#!/usr/bin/env python3
"""生成 README.md 使用的 assets/hero.png 与 assets/carousel.gif（固定画布零裁剪、零模糊背景）"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import urllib.request

BASE = Path(__file__).resolve().parent
BG_DIR = BASE / "BG"
ASSETS = BASE / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

# 1. 生成 hero.png (1280x720, 严格 16:9，按用户调节的参数合成)
def build_hero(lang: str = "zh") -> None:
    W, H = 1280, 720
    bg = ImageOps.exif_transpose(Image.open(BG_DIR / "main.png")).convert("RGBA")
    bg = bg.resize((W, H), Image.Resampling.LANCZOS)

    # 下载/复用 GitHub 头像
    avatar_cache = ASSETS / "avatar.png"
    if not avatar_cache.exists():
        urllib.request.urlretrieve("https://github.com/PepinoLatte.png", avatar_cache)
    av_size = round(112 * (W / 856))  # 按预览页 ~856px 宽度等比放大
    av = Image.open(avatar_cache).convert("RGBA").resize((av_size, av_size), Image.Resampling.LANCZOS)

    mask = Image.new("L", (av_size, av_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, av_size - 1, av_size - 1), fill=255)
    ring = Image.new("RGBA", (av_size + 8, av_size + 8), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, av_size + 7, av_size + 7), fill=(230, 237, 243, 220))
    ring.paste(av, (4, 4), mask)

    ax, ay = int(W * 0.50), int(H * 0.26)
    bg.alpha_composite(ring, (ax - ring.width // 2, ay - ring.height // 2))

    # 绘制名字与简介（透明底 + 投影）
    draw = ImageDraw.Draw(bg)
    name_size = round(38 * (W / 856))
    desc_size = round(15 * (W / 856))

    font_candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    font_path = next((p for p in font_candidates if Path(p).exists()), None)
    name_font = ImageFont.truetype(font_path, name_size) if font_path else ImageFont.load_default()
    desc_font = ImageFont.truetype(font_path, desc_size) if font_path else ImageFont.load_default()

    name_text = "PepinoLatte"
    desc_text = (
        "总拿开发当借口摸鱼的网安混子，造轮子造烦了就开摆"
        if lang == "zh"
        else "Security tinkerer who writes tools as an excuse to slack off"
    )
    tx, ty = int(W * 0.50), int(H * 0.55)

    nb = draw.textbbox((0, 0), name_text, font=name_font)
    nw, nh = nb[2] - nb[0], nb[3] - nb[1]
    db = draw.textbbox((0, 0), desc_text, font=desc_font)
    dw, dh = db[2] - db[0], db[3] - db[1]

    nx, ny = tx - nw // 2, ty - (nh + 12 + dh) // 2
    dx, dy = tx - dw // 2, ny + nh + 12

    # 柔和阴影增强可读性
    for ox, oy in [(0, 2), (1, 3), (-1, 3), (0, 4)]:
        draw.text((nx + ox, ny + oy), name_text, font=name_font, fill=(0, 0, 0, 170))
        draw.text((dx + ox, dy + oy), desc_text, font=desc_font, fill=(0, 0, 0, 190))
    draw.text((nx, ny), name_text, font=name_font, fill=(255, 255, 255, 255))
    draw.text((dx, dy), desc_text, font=desc_font, fill=(255, 255, 255, 245))

    out = ASSETS / ("hero.png" if lang == "zh" else "hero-en.png")
    bg.convert("RGB").save(out, optimize=True)
    print(f"已生成 {out} ({out.stat().st_size / 1024:.0f} KB)")

# 2. 生成 carousel.gif (固定 860x538 16:10，纯深色 #090c10 底，零模糊框、零裁剪)
def build_carousel() -> None:
    W, H = 860, 538
    BG_COLOR = (9, 12, 16)
    BORDER = (48, 54, 61)
    EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

    images = sorted(
        p for p in BG_DIR.iterdir()
        if p.suffix.lower() in EXTS and p.name.lower() != "main.png"
    )
    slides = []
    for i, p in enumerate(images):
        raw = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        canvas = Image.new("RGB", (W, H), BG_COLOR)
        fg = ImageOps.contain(raw, (W, H), method=Image.Resampling.LANCZOS)
        canvas.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, W - 1, H - 1], outline=BORDER, width=1)
        dot_r, gap = 4, 14
        sx = (W - (len(images) - 1) * gap) // 2
        dy = H - 14
        for j in range(len(images)):
            cx = sx + j * gap
            color = (230, 237, 243) if j == i else (110, 118, 129)
            draw.ellipse([cx - dot_r, dy - dot_r, cx + dot_r, dy + dot_r], fill=color)
        slides.append(canvas)

    frames, durations = [], []
    for i, cur in enumerate(slides):
        frames.append(cur)
        durations.append(3000)
        nxt = slides[(i + 1) % len(slides)]
        for s in range(1, 7):
            frames.append(Image.blend(cur, nxt, s / 7))
            durations.append(60)

    pal = [f.quantize(colors=96, method=Image.Quantize.MEDIANCUT) for f in frames]
    out = ASSETS / "carousel.gif"
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=durations, loop=0, optimize=True)
    print(f"已生成 {out} ({len(images)} 张, {out.stat().st_size / (1024*1024):.2f} MB)")

if __name__ == "__main__":
    build_hero("zh")
    build_hero("en")
    build_carousel()
