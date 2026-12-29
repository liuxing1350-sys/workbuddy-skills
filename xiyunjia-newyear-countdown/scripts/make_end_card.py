# -*- coding: utf-8 -*-
"""席云家·简奢 品牌结尾卡（红色卷轴横幅版 = 旧 compose.py 用户确认样式）。
布局（1080×1920）：卷轴横幅 y1130-1380（品牌名+口号）→ 地址 y1490/1570 → CTA y1670-1772。
用法: python make_end_card.py <输出png>   （如需改文字，编辑下方常量后重跑）
"""
from PIL import Image, ImageDraw, ImageFont
import sys

W, H = 1080, 1920
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
def f(sz): return ImageFont.truetype(FONT_BOLD, sz)

BRAND  = "席云家 · 简奢"
SLOGAN = "新年穿新衣，漂亮过大年！"
ADDR1  = "内蒙古巴彦淖尔市临河区"
ADDR2  = "蓝宇大厦三楼"
CTA    = "私信老板娘，预约到店试穿"

def make(path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 底部渐暗
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for yy in range(1100, H):
        t = (yy - 1050) / (H - 1050)
        gd.line([(0, yy), (W, yy)], fill=(40, 8, 5, int(175 * min(1, t * 1.4))))
    img.alpha_composite(grad)

    # 红色卷轴横幅（胸口以下，不挡脸）
    bx0, by0, bx1, by1 = 250, 1130, 830, 1380
    for cx in (bx0, bx1):
        d.rounded_rectangle([cx - 26, by0 - 22, cx + 26, by1 + 22], radius=22,
                            fill=(178, 32, 26, 255), outline=(238, 196, 120, 255), width=4)
        d.ellipse([cx - 15, by0 - 14, cx + 15, by0 + 14], fill=(240, 204, 130, 255))
        d.ellipse([cx - 15, by1 - 14, cx + 15, by1 + 14], fill=(240, 204, 130, 255))
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=14,
                        fill=(176, 30, 26, 255), outline=(238, 196, 120, 255), width=5)
    d.rounded_rectangle([bx0 + 16, by0 + 16, bx1 - 16, by1 - 16], radius=8,
                        outline=(238, 196, 120, 150), width=2)
    for i in range(9):
        tx = bx0 + 30 + i * ((bx1 - bx0 - 60) / 8)
        d.line([(tx, by1 + 5), (tx, by1 + 26)], fill=(238, 196, 120, 220), width=3)

    # 品牌名 + 口号
    d.text((W // 2, by0 + 82), BRAND, font=f(74), fill=(255, 236, 190, 255), anchor="mm")
    d.text((W // 2, by0 + 186), SLOGAN, font=f(46), fill=(255, 228, 170, 255), anchor="mm")

    # 地址
    d.text((W // 2, 1490), ADDR1, font=f(52), fill=(255, 226, 160, 255), anchor="mm",
           stroke_width=2, stroke_fill=(70, 20, 10, 255))
    d.text((W // 2, 1570), ADDR2, font=f(58), fill=(255, 226, 160, 255), anchor="mm",
           stroke_width=2, stroke_fill=(70, 20, 10, 255))

    # CTA 按钮
    cx0, cy0, cx1, cy1 = 160, 1670, 920, 1772
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=51,
                        fill=(250, 226, 190, 245), outline=(238, 190, 110, 255), width=4)
    d.text((W // 2, (cy0 + cy1) // 2 - 3), CTA, font=f(50),
           fill=(168, 36, 26, 255), anchor="mm")

    img.save(path)
    return path

if __name__ == "__main__":
    make(sys.argv[1])
    print("saved", sys.argv[1])
