"""
gui/gen_stones.py — 生成棋子图片资源并输出为 base64 常量

运行一次生成 gui/stone_images.py，之后 BoardCanvas 直接 import 使用。
棋子使用 PIL 绘制：径向渐变球形 + 高光 + 阴影，无需外部图片文件。
"""

import base64, io, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFilter


def _lerp(a, b, t):
    return a + (b - a) * t


def _clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(v)))


def make_stone_image(size: int, color: str) -> Image.Image:
    """
    生成单枚棋子的 RGBA 图像。
    color: 'black' | 'white'
    size: 像素边长（含透明边距，棋子占约 90%）
    """
    scale = 4                         # 超采样倍率，最后缩小以抗锯齿
    S = size * scale
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cx, cy, r = S / 2, S / 2, S * 0.44

    # ── 阴影（模糊圆） ────────────────────────
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sr = r * 0.95
    sdraw.ellipse(
        [cx - sr + S*0.04, cy - sr + S*0.05,
         cx + sr + S*0.04, cy + sr + S*0.05],
        fill=(0, 0, 0, 80)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=S * 0.04))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    # ── 主体（逐像素径向渐变） ────────────────
    # 光源在左上 (0.35, 0.3)
    lx, ly = cx - r * 0.35, cy - r * 0.30

    # 基础色
    if color == "black":
        base = (20, 20, 20)
        hi_color = (120, 120, 130)
        rim_color = (50, 50, 55)
    else:
        base = (242, 242, 247)
        hi_color = (255, 255, 255)
        rim_color = (200, 200, 205)

    # 用 numpy-free 方式逐像素绘制（size 不大，可接受）
    pixels = img.load()
    for py in range(S):
        for px in range(S):
            dx, dy = px - cx, py - cy
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > r:
                continue
            # 归一化
            nx, ny = dx / r, dy / r
            # 漫反射（从光源方向）
            ldx, ldy = (lx - px) / r, (ly - py) / r
            ll = math.sqrt(ldx*ldx + ldy*ldy)
            diff = max(0.0, 1.0 - ll * 0.6)
            # 高光（Phong）
            spec = max(0.0, 1.0 - math.sqrt((px-lx)**2+(py-ly)**2) / (r*0.7))
            spec = spec ** 3 * 0.9
            # 边缘暗化
            edge = 1.0 - (dist / r) ** 2.5 * 0.5

            r_c = _clamp(base[0] * diff * edge + hi_color[0] * spec)
            g_c = _clamp(base[1] * diff * edge + hi_color[1] * spec)
            b_c = _clamp(base[2] * diff * edge + hi_color[2] * spec)

            # alpha：边缘软化
            alpha = _clamp(255 * max(0.0, min(1.0, (r - dist) / (r * 0.07))))
            old = pixels[px, py]
            pixels[px, py] = (r_c, g_c, b_c, alpha)

    # ── 缩小到目标尺寸（抗锯齿） ─────────────
    result = img.resize((size, size), Image.LANCZOS)
    return result


def stone_to_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def generate(sizes=(28, 30, 32, 34, 36, 38, 40, 42, 44, 46)):
    """为每个格距生成黑白棋子 base64，写入 stone_images.py"""
    out_path = os.path.join(os.path.dirname(__file__), "stone_images.py")

    lines = [
        '"""',
        'gui/stone_images.py — 棋子图片资源（自动生成，勿手动修改）',
        '',
        '包含不同尺寸的黑白棋子 PNG base64 字符串。',
        'BoardCanvas 通过 get_stone_b64(size, color) 获取对应图片。',
        '"""',
        '',
        'from __future__ import annotations',
        '',
        '# size -> {black: b64str, white: b64str}',
        '_STONES: dict[int, dict[str, str]] = {',
    ]

    for sz in sizes:
        print(f"  生成 {sz}px 棋子...", end=" ", flush=True)
        black_b64 = stone_to_b64(make_stone_image(sz, "black"))
        white_b64 = stone_to_b64(make_stone_image(sz, "white"))
        lines.append(f'    {sz}: {{')
        lines.append(f'        "black": "{black_b64}",')
        lines.append(f'        "white": "{white_b64}",')
        lines.append(f'    }},')
        print("done")

    lines += [
        '}',
        '',
        '',
        'def get_stone_b64(size: int, color: str) -> str:',
        '    """',
        '    返回最接近 size 的棋子图片 base64 字符串。',
        '    color: "black" | "white"',
        '    """',
        '    available = sorted(_STONES.keys())',
        '    best = min(available, key=lambda s: abs(s - size))',
        '    return _STONES[best][color]',
    ]

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"\n已写入 {out_path}  ({os.path.getsize(out_path)//1024} KB)")


if __name__ == "__main__":
    generate()
