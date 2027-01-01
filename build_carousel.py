#!/usr/bin/env python3
"""
根据 ./BG/ 目录下的图片生成高清轻量的 GitHub 主页资源：
- assets/hero.jpg & assets/hero-en.jpg (1920x1080 高清，带真实毛玻璃文字背景)
- assets/carousel.webp (1280x800 真彩色动态轮播图，画质远高于 GIF 且体积更小)

以后往 BG/ 加新图（按 06.jpg、07.png... 顺序命名），重新运行：
    python3 build_carousel.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import urllib.request

BASE = Path(__file__).resolve().parent
BG_DIR = BASE / "BG"
ASSETS = BASE / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def build_hero(lang: str = "zh") -> None:
    W, H = 1920, 1080
    bg = ImageOps.exif_transpose(Image.open(BG_DIR / "mainBG.png")).convert("RGBA")
    bg = bg.resize((W, H), Image.Resampling.LANCZOS)

    # 头像（按预览页 ~856px 宽度等比放大，保持清晰）
    scale = W / 856.0
    avatar_cache = ASSETS / "avatar.png"
    if not avatar_cache.exists():
        urllib.request.urlretrieve("https://github.com/PepinoLatte.png", avatar_cache)
    av_size = round(112 * scale)
    av = Image.open(avatar_cache).convert("RGBA").resize((av_size, av_size), Image.Resampling.LANCZOS)

    mask = Image.new("L", (av_size, av_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, av_size - 1, av_size - 1), fill=255)
    ring_pad = round(3 * scale)
    ring = Image.new("RGBA", (av_size + ring_pad * 2, av_size + ring_pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, ring.width - 1, ring.height - 1), fill=(230, 237, 243, 225))
    ring.paste(av, (ring_pad, ring_pad), mask)

    # 柔和阴影
    shadow = Image.new("RGBA", (ring.width + 40, ring.height + 40), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((20, 26, 20 + ring.width - 1, 26 + ring.height - 1), fill=(0, 0, 0, 130))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=14))

    ax, ay = int(W * 0.50), int(H * 0.26)
    bg.alpha_composite(shadow, (ax - shadow.width // 2, ay - shadow.height // 2))
    bg.alpha_composite(ring, (ax - ring.width // 2, ay - ring.height // 2))

    # 字体与文字测量
    draw = ImageDraw.Draw(bg)
    name_size = round(38 * scale)
    desc_size = round(14 * scale)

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

    gap_y = round(10 * scale)
    pad_x, pad_y = round(26 * scale), round(14 * scale)
    box_w = max(nw, dw) + pad_x * 2
    box_h = nh + gap_y + dh + pad_y * 2
    bx0, by0 = tx - box_w // 2, ty - box_h // 2
    bx1, by1 = bx0 + box_w, by0 + box_h
    radius = round(12 * scale)

    # 真实毛玻璃效果：裁切底层区域 → 高斯模糊 → 圆角蒙版贴回 + 细描边
    glass_crop = bg.crop((bx0, by0, bx1, by1)).filter(ImageFilter.GaussianBlur(radius=round(3 * scale)))
    # 极轻微透明提暗，不改变原图观感但让白字更稳
    tint = Image.new("RGBA", glass_crop.size, (13, 17, 23, 28))
    glass_crop = Image.alpha_composite(glass_crop, tint)
    glass_mask = Image.new("L", glass_crop.size, 0)
    ImageDraw.Draw(glass_mask).rounded_rectangle((0, 0, box_w - 1, box_h - 1), radius=radius, fill=255)
    bg.paste(glass_crop, (bx0, by0), glass_mask)
    draw = ImageDraw.Draw(bg)
    draw.rounded_rectangle((bx0, by0, bx1, by1), radius=radius, outline=(230, 237, 243, 55), width=2)

    # 绘制文字 + 柔和阴影
    nx = tx - nw // 2 - nb[0]
    ny = by0 + pad_y - nb[1]
    dx = tx - dw // 2 - db[0]
    dy = by0 + pad_y + nh + gap_y - db[1]

    txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    td.text((nx, ny + 4), name_text, font=name_font, fill=(0, 0, 0, 190))
    td.text((dx, dy + 3), desc_text, font=desc_font, fill=(0, 0, 0, 200))
    txt_layer = txt_layer.filter(ImageFilter.GaussianBlur(radius=4))
    bg.alpha_composite(txt_layer)

    draw = ImageDraw.Draw(bg)
    draw.text((nx, ny), name_text, font=name_font, fill=(255, 255, 255, 255))
    draw.text((dx, dy), desc_text, font=desc_font, fill=(255, 255, 255, 248))

    out = ASSETS / ("hero.jpg" if lang == "zh" else "hero-en.jpg")
    bg.convert("RGB").save(out, quality=92, optimize=True)
    print(f"已生成 {out} ({out.stat().st_size / 1024:.0f} KB)")


def build_carousel() -> None:
    W, H = 1280, 800
    BG_COLOR = (9, 12, 16)
    BORDER = (48, 54, 61)
    EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

    images = sorted(
        p for p in BG_DIR.iterdir()
        if p.suffix.lower() in EXTS and p.name.lower() != "mainbg.png"
    )
    slides = []
    for i, p in enumerate(images):
        raw = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        canvas = Image.new("RGB", (W, H), BG_COLOR)
        fg = ImageOps.contain(raw, (W, H), method=Image.Resampling.LANCZOS)
        canvas.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, W - 1, H - 1], outline=BORDER, width=2)
        dot_r, gap = 6, 20
        sx = (W - (len(images) - 1) * gap) // 2
        dy = H - 22
        for j in range(len(images)):
            cx = sx + j * gap
            color = (230, 237, 243) if j == i else (110, 118, 129)
            draw.ellipse([cx - dot_r, dy - dot_r, cx + dot_r, dy + dot_r], fill=color)
        slides.append(canvas)

    # 动态 WebP：24 位真彩色、锐利无色带、体积比 GIF 小很多
    frames, durations = [], []
    for i, cur in enumerate(slides):
        frames.append(cur)
        durations.append(3200)
        nxt = slides[(i + 1) % len(slides)]
        for s in range(1, 5):
            frames.append(Image.blend(cur, nxt, s / 5))
            durations.append(55)

    out = ASSETS / "carousel.webp"
    frames[0].save(
        out,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        quality=82,
        method=4,
    )
    print(f"已生成 {out} ({len(images)} 张, {out.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_hero("zh")
    build_hero("en")
    build_carousel()
