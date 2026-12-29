# -*- coding: utf-8 -*-
"""席云家·简奢 无字幕净画面批量生成（YZ金鱼 v2 / MiniMax H3 本地链路）。

蒸馏自 2026-12-29 实测通过的 make_37days_v4.py：
- 描述式口播要点（不带引号台词）→ 杜绝 H3 原生字幕烧录
- 固定机位中近景 + 首帧服装与描述一致 → 杜绝崩脸/溶解
- SingularityV3 ref2va + int8 CLIP + 6步/transition_step=3 → 约 6 分钟/条
- 只交付干净画面 + 音轨（1080×1920）：**店铺实景金字招牌「席云家·简奢」保留，无台词字幕、无结尾卡**
  （默认由 H3 实景生成店招；如需贴片兜底可 --logo <透明图>）
- 串行执行、自动等队列空闲、可续跑补条、抽帧质检、写日志

用法：
  python batch_clean.py --schedule schedule.json --out <输出目录>
  python batch_clean.py --schedule schedule.json --out <输出目录> --only 1,3
  python batch_clean.py --schedule schedule.json --dry-run
  python batch_clean.py --schedule schedule.json --test --only 1
"""
import argparse
import copy
import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_GRAPH = os.path.join(SKILL_DIR, "templates", "api_graph.json")
DEF_PROMPT = os.path.join(SKILL_DIR, "templates", "prompt_shopname.txt")
DEF_LOGO = ""  # 默认由 H3 生成店铺实景招牌；贴片logo仅作可选兜底
BASE_DEFAULT = "http://127.0.0.1:8200"

UNET = "Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors"
CLIP = "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"
LORA_DMAD = "H3\\minimax_h3_dmad_full_dareties_v4_step600_comfy_fro.safetensors"
LORA_MYSTIC = "H3\\MysticXXX_MMH3-V1.safetensors"

# 云端子图在本机校验不通过的占位节点与输入
DROP_NODES = ("14", "15", "48", "27")
DROP_REF_INPUTS = ("ref_videos.ref_video_0", "ref_audios.ref_audio_0",
                   "ref_audios.ref_audio_1", "ref_audios.ref_audio_2")

urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))


def get(base, path, timeout=30):
    return json.loads(urllib.request.urlopen(base + path, timeout=timeout).read().decode())


def run(cmd, check=True):
    print("RUN:", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=check)


def validate_beats(beats):
    """防回归：逐字台词/对话标签会触发 H3 原生字幕烧录，必须拒绝。"""
    if len(beats) != 3:
        raise ValueError("beats 必须恰好 3 条（问候 / 推荐 / 邀请）")
    banned = ["「", "」", '"', "\u201c", "\u201d", "<d>", "</d>", "字幕文本", "画面出现"]
    for i, b in enumerate(beats, 1):
        if not b or not b.strip():
            raise ValueError("beat%d 为空" % i)
        for token in banned:
            if token in b:
                raise ValueError("beat%d 含禁用的引号/对话标记 %r —— 逐字台词会让 H3 烧录字幕，"
                                 "请改成不带引号的描述式口播要点" % (i, token))
    return beats


def make_prompt(tpl, item):
    days = str(item["days"])
    beats = validate_beats([b.replace("{days}", days) for b in item["beats"]])
    text = tpl
    repl = {
        "{days}": days,
        "{outfit}": item["outfit"],
        "{shop}": item.get("shop_desc", "席云家简奢店铺明亮整洁的真实现场"),
        "{beat2}": beats[0],
        "{beat3}": beats[1],
        "{beat4}": beats[2],
    }
    for k, v in repl.items():
        text = text.replace(k, v)
    if "{" in text or "}" in text:
        raise ValueError("提示词仍有未替换的占位符，请检查排期字段")
    return text


def prep_image(src, dst, crop=None):
    """可选裁切，再等比放大裁边到 768x1344（不变形）。"""
    vf = []
    if crop:
        vf.append("crop=" + crop)
    vf.append("scale=768:1344:force_original_aspect_ratio=increase:flags=lanczos,crop=768:1344")
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", ",".join(vf), dst])


def upload(base, path, prefix):
    name = "%s_%s.png" % (prefix, uuid.uuid4().hex[:8])
    boundary = "----wb" + uuid.uuid4().hex
    body = b""
    body += ("--%s\r\n" % boundary).encode()
    body += ('Content-Disposition: form-data; name="image"; filename="%s"\r\n' % name).encode()
    body += b"Content-Type: image/png\r\n\r\n"
    with open(path, "rb") as f:
        body += f.read()
    body += ("\r\n--%s\r\n" % boundary).encode()
    body += b'Content-Disposition: form-data; name="type"\r\n\r\ninput\r\n'
    body += ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request(base + "/upload/image", data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary})
    return json.loads(urllib.request.urlopen(req, timeout=90).read().decode())["name"]


def build_graph(graph_tpl, prompt, seed, name, test=False, steps=6, transition_step=3,
                img_ref=None, img_shop=None):
    w = copy.deepcopy(graph_tpl)
    w["192"]["inputs"]["unet_name"] = UNET
    w["38"]["inputs"]["clip_name"] = CLIP
    w["53"]["inputs"]["lora_name"] = LORA_DMAD
    w["400"]["inputs"]["lora_name"] = LORA_MYSTIC
    if img_ref:
        w["51"]["inputs"]["image"] = img_ref
    if img_shop:
        w["49"]["inputs"]["image"] = img_shop
    for k in DROP_REF_INPUTS:
        w["265"]["inputs"].pop(k, None)
    for k in DROP_NODES:
        w.pop(k, None)
    w["263"]["inputs"]["text"] = prompt
    w["397"]["inputs"]["seed"] = int(seed)
    w["364"]["inputs"]["filename_prefix"] = "yz_clean/" + (name + "_test" if test else name)
    w["259"]["inputs"]["value"] = 5.0 if test else 10.0
    w["252"]["inputs"]["megapixels"] = 0.3 if test else 1.0
    w["261"]["inputs"]["steps"] = int(steps)
    w["397"]["inputs"]["transition_step"] = int(transition_step)
    return w


def verify_classes(base, w):
    info = get(base, "/object_info", timeout=30)
    missing = sorted({v["class_type"] for v in w.values()} - set(info.keys()))
    if missing:
        raise RuntimeError("本机 ComfyUI 缺少节点: %s" % ", ".join(missing))


def wait_queue(base, max_wait=1800, poll=15):
    t0 = time.time()
    while time.time() - t0 < max_wait:
        q = get(base, "/queue")
        busy = len(q.get("queue_running", [])) + len(q.get("queue_pending", []))
        if not busy:
            return True
        print("队列占用中 (%d)，等待 %ds ..." % (busy, poll), flush=True)
        time.sleep(poll)
    return False


def submit_and_wait(base, w, timeout=2400, poll=6):
    req = urllib.request.Request(base + "/prompt",
                                 data=json.dumps({"prompt": w}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=90).read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError("提交失败: " + e.read().decode("utf-8", "replace")[:2000])
    if r.get("node_errors"):
        raise RuntimeError("节点错误: " + json.dumps(r["node_errors"], ensure_ascii=False)[:2000])
    pid = r["prompt_id"]
    print("已提交 prompt_id=%s" % pid, flush=True)
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = get(base, "/history/" + pid)
        if pid not in h:
            time.sleep(poll)
            continue
        bad = [m for m in h[pid].get("status", {}).get("messages", []) if m[0] == "execution_error"]
        if bad:
            raise RuntimeError("执行错误: " + json.dumps(bad, ensure_ascii=False)[:2000])
        found = []
        for o in h[pid].get("outputs", {}).values():
            for key in ("gifs", "videos"):
                for item in o.get(key, []):
                    fp = item.get("fullpath")
                    if fp and os.path.isfile(fp):
                        found.append(fp)
        if not found:
            raise RuntimeError("任务结束但未找到视频输出")
        return found[0], time.time() - t0
    raise RuntimeError("渲染超时 %ds" % timeout)


def finish(raw, pub, qc, logo=None, logo_width=460, logo_y=10, logo_alpha=0.92):
    """等比放大到 1080×1920；若给定透明品牌标识则叠在顶部居中（不叠台词字幕/结尾卡）。"""
    base_vf = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"
    if logo and os.path.isfile(logo):
        wh = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                      "-show_entries", "stream=width,height", "-of", "csv=p=0",
                                      logo], text=True, encoding="utf-8").strip().split(",")
        h = int(round(logo_width * int(wh[1]) / int(wh[0])))
        vf = ("[0:v]%s[bg];[1:v]scale=%d:%d,format=rgba,colorchannelmixer=aa=%s[lg];"
              "[bg][lg]overlay=(W-w)/2:%d:format=auto[v]"
              % (base_vf, logo_width, h, logo_alpha, logo_y))
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-i", logo,
             "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
             "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
             "-c:a", "copy", "-movflags", "+faststart", pub])
    else:
        run(["ffmpeg", "-v", "error", "-y", "-i", raw,
             "-vf", base_vf,
             "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
             "-c:a", "copy", "-movflags", "+faststart", pub])
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json",
                                            "-show_format", "-show_streams", pub],
                                           text=True, encoding="utf-8"))
    dur = float(d["format"]["duration"])
    times = [t for t in (0.5, 3.5, 6.5, 9.0) if t < dur - 0.15]
    if len(times) < 2:
        times = [0.2, max(0.4, dur * 0.6)]
    frames = []
    for i, t in enumerate(times):
        fp = qc + ".%d.png" % i
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", pub, "-frames:v", "1",
             "-vf", "scale=360:640", fp])
        frames.append(fp)
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for fp in frames:
        cmd += ["-i", fp]
    if len(frames) == 4:
        fc = "[0:v][1:v]hstack[a];[2:v][3:v]hstack[b];[a][b]vstack"
    else:
        fc = "".join("[%d:v]" % i for i in range(len(frames))) + "hstack=inputs=%d" % len(frames)
    cmd += ["-filter_complex", fc, qc]
    run(cmd)
    for fp in frames:
        os.remove(fp)
    v = [s for s in d["streams"] if s["codec_type"] == "video"][0]
    a = [s for s in d["streams"] if s["codec_type"] == "audio"][0]
    return {"width": v["width"], "height": v["height"], "frames": v.get("nb_frames"),
            "duration": v.get("duration"), "audio": a["codec_name"], "size": os.path.getsize(pub)}


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--schedule", required=True, help="排期 JSON 路径")
    ap.add_argument("--out", default="", help="输出目录（默认排期同级的 out_clean）")
    ap.add_argument("--only", default="", help="只跑指定条目，如 1,3 或名称")
    ap.add_argument("--test", action="store_true", help="5秒 0.3MP 短测，用于验画面/无字幕")
    ap.add_argument("--dry-run", action="store_true", help="只校验提示词与图结构，不提交")
    ap.add_argument("--no-wait", action="store_true", help="队列忙时直接退出，不等待")
    ap.add_argument("--overwrite", action="store_true", help="已存在成片时也重跑")
    ap.add_argument("--steps", type=int, default=0, help="覆盖采样步数（默认 6）")
    ap.add_argument("--transition", type=int, default=0, help="覆盖 SelfLift 过渡步数（默认 3）")
    ap.add_argument("--comfy", default=BASE_DEFAULT, help="ComfyUI 地址")
    ap.add_argument("--graph", default=DEF_GRAPH, help="基础 API 图")
    ap.add_argument("--prompt", default=DEF_PROMPT, help="无字幕提示词模板")
    ap.add_argument("--logo", default=DEF_LOGO, help="可选：叠加透明店名贴片（默认不用，由 H3 生成实景招牌）")
    ap.add_argument("--no-logo", action="store_true", help="不叠加品牌店名，输出完全无文字画面")
    ap.add_argument("--logo-width", type=int, default=460, help="店名宽度 px（默认 460）")
    ap.add_argument("--logo-y", type=int, default=10, help="店名顶部边距 px（默认 10）")
    a = ap.parse_args()
    logo = None if a.no_logo else a.logo
    if logo and not os.path.isfile(logo):
        print("品牌店名图不存在，跳过叠加:", logo, flush=True)
        logo = None

    sched = json.load(open(a.schedule, encoding="utf-8"))
    defaults = sched.get("defaults", {})
    graph_tpl = json.load(open(a.graph, encoding="utf-8"))
    tpl = open(a.prompt, encoding="utf-8").read()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.schedule)), "out_clean")
    if not a.dry_run:
        for sub in ("raw", "qc"):
            os.makedirs(os.path.join(out, sub), exist_ok=True)
    log_path = os.path.join(out, "batch_log.jsonl")

    items = sched["items"]
    if a.only:
        keys = [x.strip() for x in a.only.split(",")]
        picked = []
        for k in keys:
            if k.isdigit():
                picked.append(items[int(k) - 1])
            else:
                picked.append(next(x for x in items if x["name"] == k))
        items = picked

    ok, fail = [], []
    print("共 %d 条 -> %s  test=%s dry=%s" % (len(items), out, a.test, a.dry_run), flush=True)
    for idx, item in enumerate(items, 1):
        name = item["name"]
        pub = os.path.join(out, name + ("_test" if a.test else "") + "_1080x1920.mp4")
        qc = os.path.join(out, "qc", name + ("_test" if a.test else "") + "_qc.png")
        if os.path.isfile(pub) and not a.overwrite:
            print("[%d/%d] 跳过已存在: %s" % (idx, len(items), os.path.basename(pub)), flush=True)
            ok.append(name)
            continue
        try:
            prompt = make_prompt(tpl, item)
            steps = a.steps or int(item.get("steps", defaults.get("steps", 6)))
            trans = a.transition or int(item.get("transition_step", defaults.get("transition_step", 3)))
            seed = int(item.get("seed", defaults.get("seed_base", 37000000)) + (0 if a.test else idx))
            w = build_graph(graph_tpl, prompt, seed, name, test=a.test,
                            steps=steps, transition_step=trans)
            verify_classes(a.comfy, w)
            if a.dry_run:
                print("[%d/%d] 校验通过 %s | seed=%d steps=%d/%d | 提示词 %d 字"
                      % (idx, len(items), name, seed, steps, trans, len(prompt)), flush=True)
                ok.append(name)
                continue

            if not a.no_wait and not wait_queue(a.comfy):
                raise RuntimeError("等待队列超时")
            q = get(a.comfy, "/queue")
            if q.get("queue_running") or q.get("queue_pending"):
                raise RuntimeError("ComfyUI 队列非空，停止以免抢占")

            tmpdir = os.path.join(out, "raw", "_tmp")
            os.makedirs(tmpdir, exist_ok=True)
            first = os.path.join(tmpdir, name + "_first.png")
            prep_image(item["first"], first, item.get("crop"))
            shop = os.path.join(tmpdir, name + "_shop.png")
            prep_image(item.get("shop", defaults.get("shop")), shop)
            img_ref = upload(a.comfy, first, name + "_face")
            img_shop = upload(a.comfy, shop, name + "_shop")
            w = build_graph(graph_tpl, prompt, seed, name, test=a.test,
                            steps=steps, transition_step=trans,
                            img_ref=img_ref, img_shop=img_shop)
            print("[%d/%d] %s 参考图=%s,%s" % (idx, len(items), name, img_ref, img_shop), flush=True)
            src, elapsed = submit_and_wait(a.comfy, w)
            raw = os.path.join(out, "raw", name + ("_test" if a.test else "") + "_raw.mp4")
            run(["ffmpeg", "-v", "error", "-y", "-i", src, "-c", "copy", raw])
            meta = finish(raw, pub, qc, logo=logo, logo_width=a.logo_width, logo_y=a.logo_y)
            rec = {"name": name, "days": item["days"], "seed": seed, "test": a.test,
                   "logo": logo, "render_sec": round(elapsed, 1), "pub": pub, "qc": qc, "meta": meta,
                   "status": "ok", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print("[%d/%d] 完成 %s 渲染 %.1fs -> %s" % (idx, len(items), name, elapsed, pub), flush=True)
            ok.append(name)
        except Exception as e:
            msg = "%s: %s" % (name, e)
            print("[%d/%d] 失败 %s" % (idx, len(items), msg), flush=True)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"name": name, "status": "fail", "error": str(e),
                                    "ts": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False) + "\n")
            fail.append(msg)

    print("汇总: 成功 %d, 失败 %d" % (len(ok), len(fail)), flush=True)
    for m in fail:
        print("  FAIL", m, flush=True)
    if fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
