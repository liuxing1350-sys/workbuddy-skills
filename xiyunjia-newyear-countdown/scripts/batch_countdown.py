# -*- coding: utf-8 -*-
"""10天批量 v2：真人首帧 + YZ金鱼链路 + 全程固定机位中近景提示词。
修复由远及近导致的远景人脸变形。默认不关机，输出到独立目录，不覆盖原片。
"""
import json, sys, io, os, time, argparse, urllib.request, urllib.error, subprocess, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yz_onepass as yz

ROOT = "N:/workbuddy/2026-12-16-15-42-41/倒数视频"
FINAL_DIR = ROOT + "/final_yz_v2"

# 10天排期：(天数, 倒数, 主题, 台词, 近景动作描述)
DAYS = [
    (1,  52, "挑新衣迎新年", "时间过得真快呀，转眼就剩52天过年啦！新年的漂亮衣服，咱们可得早点挑起来！欢迎来蓝宇三楼席云家简奢，慢慢挑！",
     "stays in a fixed medium close-up, smiling gently, waving one hand, then showing the embroidery on her silk top with warm inviting hand gestures, no walking, no camera movement"),
    (2,  51, "重磅桑蚕丝", "还剩51天就过年啦！重磅桑蚕丝，垂坠有光泽，上身就是高级感。来蓝宇三楼席云家简奢试试！",
     "stays in a fixed medium close-up, smiling gently, lifting one side of her silk collar to show the fabric sheen, warm inviting gesture, no walking, no camera movement"),
    (3,  50, "阿拉善羊绒", "转眼就剩50天过年了！阿拉善羊绒大衣，又轻又暖，过年走亲访友最体面。来席云家简奢试穿！",
     "stays in a fixed medium close-up, smiling gently, waving one hand, smoothing her coat collar, open hand invite, no walking, no camera movement"),
    (4,  49, "新中式套装", "还有49天过年！新中式套装，上班拜年都能穿，显瘦又气质。来蓝宇三楼席云家简奢挑！",
     "stays in a fixed medium close-up, smiling gently, turning shoulders slightly to show outfit details then facing camera, inviting gesture, no walking, no camera movement"),
    (5,  48, "过年穿红", "只剩48天过年啦！过年就得穿点红，咱家红色系上身特别显白。快来席云家简奢挑！",
     "stays in a fixed medium close-up, smiling gently, waving one hand, adjusting her red outfit collar, warm invite, no walking, no camera movement"),
    (6,  47, "显瘦气质", "还有47天过年！不管什么身材，咱们都能帮你穿出气质。来蓝宇三楼席云家简奢试试！",
     "stays in a fixed medium close-up, smiling gently, smoothing her outfit to show the flattering fit, inviting with open arms, no walking, no camera movement"),
    (7,  46, "送礼有面子", "时间过得真快呀，转眼就剩46天过年啦！新年的漂亮衣服，咱们可得早点挑起来！欢迎来蓝宇三楼席云家简奢，慢慢挑！",
     "stays in a fixed medium close-up, smiling gently, waving one hand, adjusting her collar to show outfit details, warm invite, no walking, no camera movement"),
    (8,  45, "聚会出彩", "还有45天过年！聚会聚餐穿席云家简奢，一出场就赢！来蓝宇三楼挑件压轴的！",
     "stays in a fixed medium close-up, smiling gently, waving one hand, turning slightly to show outfit, warm invite, no walking, no camera movement"),
    (9,  44, "老板娘帮搭", "只剩44天过年啦！不会搭配？来席云家简奢，老板娘亲自帮你搭！蓝宇三楼等你！",
     "stays in a fixed medium close-up, smiling gently, offering-help hand gesture, warm invite with open hand, no walking, no camera movement"),
    (10, 43, "年前最后一批", "还有43天过年！年前最后一波新衣到了，款式齐、尺码全，快来席云家简奢，手慢无！",
     "stays in a fixed medium close-up, smiling gently, waving one hand, showing outfit details, enthusiastic inviting gesture, no walking, no camera movement"),
]

def make_prompt(days, line, motion):
    return f"""TELA 单图图生视频｜新年倒计时{days}天
严格以输入图片中的席云为唯一人物参考，保持面部五官、发型、身材比例、服装和气质一致，不换脸不变装。

【镜头与构图·最高优先级】全程固定机位，中近景半身特写（腰部以上）。席云始终位于画面中央，人物的位置、大小、景别保持稳定不变。严禁人物走近、走远或走动，严禁出现全身远景，严禁镜头推进、拉远、跟随或移动。全程只有面部表情和上半身手势的变化。

0—2.5秒 近景前奏：席云在明亮的女装店内，以中近景半身出镜，面带微笑自然站立，背景是整齐陈列的新款服装，画面出现醒目金色文字「距离过年还有{days}天！」。
2.5—5秒 微笑招手：保持中近景固定机位，席云面带笑容，轻轻招手，动作跟随音乐节拍。
5—8秒 展示服装：保持中近景固定机位，席云轻轻整理衣襟，展示服装的刺绣和面料细节，随后微笑看向镜头。
8—10秒 邀请到店：保持中近景固定机位，席云向镜头做出热情邀请的手势，音乐进入高潮。

台词（自然亲切的中文普通话女声，像和顾客面对面聊天，口型准确同步）："{line}"

动作要求：席云{motion}，动作跟随音乐节拍，自然流畅。
声音：欢快喜庆的新年流行音乐全程贯穿，120-125 BPM，音量低于口播。
画质：真实高品质女装店商业短视频质感，店铺明亮，服装细节清晰，人物面部五官稳定不变形，手部自然无畸形。"""


def upload_first(path, day):
    import uuid
    img_name = "v2batch%02d_%s.png" % (day, uuid.uuid4().hex[:8])
    boundary = "----wb" + uuid.uuid4().hex
    body = b""
    body += ("--%s\r\n" % boundary).encode()
    body += ('Content-Disposition: form-data; name="image"; filename="%s"\r\n' % img_name).encode()
    body += b"Content-Type: image/png\r\n\r\n"
    body += open(path, "rb").read()
    body += ("\r\n--%s\r\n" % boundary).encode()
    body += b'Content-Disposition: form-data; name="type"\r\n\r\ninput\r\n'
    body += ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request(yz.BASE + "/upload/image", data=body,
        headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary})
    up = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
    return up["name"]


def wait_queue():
    while True:
        q = yz.get("/queue", timeout=15)
        busy = len(q.get("queue_running", [])) + len(q.get("queue_pending", []))
        if busy == 0:
            return
        time.sleep(6)


def main(only=None, out_dir=None, tag_suffix="v2"):
    global FINAL_DIR
    if out_dir:
        FINAL_DIR = out_dir
    os.makedirs(FINAL_DIR, exist_ok=True)
    results = []
    todo = [d for d in DAYS if only is None or d[0] in only]
    for day, days, topic, line, motion in todo:
        print("\n===== Day%02d (还有%d天) %s =====" % (day, days, topic), flush=True)
        wait_queue()
        first = "%s/real_frames/day%02d_real.png" % (ROOT, day)
        img_name = upload_first(first, day)
        print("首帧上传:", img_name, flush=True)
        prompt = make_prompt(days, line, motion)
        p = yz.build(img_name, prompt, frames=yz.FRAMES, seed=500000 + day, tag="day%02d_%s" % (day, tag_suffix))
        r = yz.post(p)
        if not r or "prompt_id" not in r:
            print("Day%02d 提交失败" % day, flush=True)
            results.append((day, "提交失败")); continue
        pid = r["prompt_id"]
        print("Day%02d 提交 %s 渲染中..." % (day, pid), flush=True)
        t0 = time.time()
        done = False
        while time.time() - t0 < 1800:
            h = yz.get("/history/" + pid)
            if pid in h:
                bad = [m for m in h[pid].get("status", {}).get("messages", []) if m[0] == "execution_error"]
                if bad:
                    print("Day%02d 执行错误" % day, flush=True)
                    results.append((day, "执行错误")); done = True; break
                for nid, o in h[pid].get("outputs", {}).items():
                    for key in ("gifs", "videos"):
                        for item in o.get(key, []):
                            fp = item.get("fullpath")
                            if fp and os.path.isfile(fp):
                                dst = "%s/Day%02d_还有%d天_近景版.mp4" % (FINAL_DIR, day, days)
                                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fp, "-c", "copy", dst], check=False)
                                print("Day%02d 完成 %.1fs -> %s" % (day, time.time()-t0, dst), flush=True)
                                results.append((day, "OK")); done = True; break
                        if done: break
                    if done: break
                break
            time.sleep(5)
        if not done:
            results.append((day, "超时/未完成"))
        with open((out_dir or FINAL_DIR) + "/progress.txt", "a", encoding="utf-8") as f:
            f.write("Day%02d %s %s\n" % (day, results[-1][1], time.strftime("%H:%M:%S")))

    print("\n===== 汇总 =====", flush=True)
    for day, st in results:
        print("Day%02d: %s" % (day, st), flush=True)
    ok = sum(1 for _, st in results if st == "OK")
    print("成功 %d/%d" % (ok, len(results)), flush=True)


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="只跑指定天，逗号分隔，如 1,2,3")
    ap.add_argument("--out", default="", help="输出目录")
    a = ap.parse_args()
    only = [int(x) for x in a.only.split(",")] if a.only else None
    main(only=only, out_dir=(a.out or None))
