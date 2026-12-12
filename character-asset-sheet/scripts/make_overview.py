# -*- coding: utf-8 -*-
"""生成人物资产表总览页：仅把独立成图并排展示查看，不做任何图片拼接。"""
import os, sys, html, argparse, glob

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>人物资产表 · 总览</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f6f3;color:#222;font-family:"PingFang SC","Microsoft YaHei",system-ui,sans-serif}
header{padding:34px 40px 20px;background:#fff;border-bottom:1px solid #e5e2db}
header h1{margin:0 0 8px;font-size:25px;font-weight:600;letter-spacing:1px}
header p{margin:0;color:#777;font-size:13px;line-height:1.9}
.wrap{padding:26px 40px 60px;display:grid;grid-template-columns:repeat(auto-fill,minmax(480px,1fr));gap:22px}
.card{background:#fff;border:1px solid #e8e5de;border-radius:10px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.04)}
.img{background:#fafafa;aspect-ratio:16/9;display:flex;align-items:center;justify-content:center;overflow:hidden}
.img img{width:100%;height:100%;object-fit:contain;display:block}
.meta{padding:13px 18px 17px}.meta h3{margin:0;font-size:15px;font-weight:600}
footer{padding:0 40px 50px;color:#999;font-size:12px}
</style></head><body>
<header><h1>人物资产表 · 总览</h1>
<p>16:9 纯白底 · 头部大特写 + 全身正面 / 侧面 / 背面 · 一次成像，无拼图<br>
主角 LoRA：xiyun Qwen-image-2.1 @0.9 + restore @0.6｜1920×1080｜25 steps｜cfg 1.0</p></header>
<div class="wrap">__CARDS__</div>
<footer>共 __N__ 张独立成图 · 点击可单独打开原图</footer></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    a = ap.parse_args()
    cards = []
    for p in sorted(glob.glob(os.path.join(a.dir, "*.png"))):
        fn = os.path.basename(p)
        cards.append('<article class="card"><div class="img"><img loading="lazy" src="%s"></div>'
                     '<div class="meta"><h3>%s</h3></div></article>'
                     % (html.escape(fn), html.escape(os.path.splitext(fn)[0])))
    dest = os.path.join(a.dir, "总览.html")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(TPL.replace("__CARDS__", "\n".join(cards)).replace("__N__", str(len(cards))))
    print("saved", dest, "cards", len(cards))


if __name__ == "__main__":
    main()
