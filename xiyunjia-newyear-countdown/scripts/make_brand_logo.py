# -*- coding: utf-8 -*-
"""把官方金色品牌标识抠成透明 PNG，供无字幕净画面批量叠加店名。"""
import subprocess, sys, io

SRC = "G:/席云家简奢 新年宣传/图片/店铺logo  2.png"
OUT = "C:/Users/YaoJY/.workbuddy/skills/xiyunjia-newyear-countdown/assets/brand_logo.png"
W, H = 1672, 941

raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", SRC,
                               "-vf", "scale=%d:%d" % (W, H),
                               "-pix_fmt", "rgba", "-f", "rawvideo", "-"])
px = bytearray(raw)
alpha = bytearray(W * H)

for i in range(W * H):
    j = i * 4
    r, g, b = px[j], px[j + 1], px[j + 2]
    # 金色字：R-B 色差大；暗描边：整体亮度低。背景米色与射灯高光两者都低。
    warm = r - b
    bright = (r + g + b) / 3.0
    a1 = (warm - 52) / 38.0
    a2 = (195 - bright) / 55.0
    a = max(a1, a2)
    a = 0.0 if a < 0 else (1.0 if a > 1 else a)
    alpha[i] = int(a * 255)

# 3x3 羽化，消除锯齿硬边
blur = bytearray(W * H)
for y in range(1, H - 1):
    row = y * W
    for x in range(1, W - 1):
        k = row + x
        blur[k] = (alpha[k - W - 1] + alpha[k - W] + alpha[k - W + 1] +
                   alpha[k - 1] + alpha[k] + alpha[k + 1] +
                   alpha[k + W - 1] + alpha[k + W] + alpha[k + W + 1]) // 9
blur[:W] = alpha[:W]
blur[(H - 1) * W:] = alpha[(H - 1) * W:]

for i in range(W * H):
    px[i * 4 + 3] = blur[i]

p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                      "-s", "%dx%d" % (W, H), "-i", "-", "-frames:v", "1", OUT],
                     stdin=subprocess.PIPE)
p.communicate(bytes(px))
if p.returncode:
    raise SystemExit("ffmpeg 输出失败")
print("透明品牌标识已生成:", OUT, flush=True)
