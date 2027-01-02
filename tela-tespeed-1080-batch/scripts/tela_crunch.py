# -*- coding: utf-8 -*-
"""用 Tela Studio (AnyFlow2 4步) 生成「新雪踩雪嘎吱」同款提示词样片。
用法: python tela_crunch.py [条数] [起始idx]
"""
import sys, os, time, json, urllib.request, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_crunch_snow as G

BASE = "http://127.0.0.1:17860"
NEG = ("subtitles, captions, on-screen text, Chinese characters, English letters, words, "
       "watermark, title card, lower-third text, typography, logo, 5-second knowledge sticker")
NO_TEXT = (" IMPORTANT: no text of any kind on screen — no subtitles, no captions, no Chinese characters, "
           "no English words, no watermarks, no title cards. The spoken line is audio only; "
           "subtitles will be added in post-production.")


def post(path, payload):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def build_prompt(idx):
    wf, tag = G.build(idx, (idx - 54) % len(G.SCENES))
    p = wf["9"]["inputs"]["prompt"]
    p = p.replace("integrated_multimodal_description: ", "")
    p = p.rstrip() + NO_TEXT
    return p, tag


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 54
    extra_args = sys.argv[3] if len(sys.argv) > 3 else "--te-speed on"
    size = sys.argv[4] if len(sys.argv) > 4 else ""
    prefix = "Tela1080" if size else ("TelaTE踩雪" if extra_args else "Tela踩雪")
    outdir = r"N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920"
    os.makedirs(outdir, exist_ok=True)
    for i in range(n):
        idx = start + i
        p, tag = build_prompt(idx)
        payload = {
            "prompt": p,
            "prompt_neg": NEG,
            "aspect": "custom" if size else "9:16",
            "size": size,
            "mp": "0.98",
            "seconds": 5,
            "audio_mode": "generate",
            "lora": "auto_anyflow2",
            "lora_strength": 1.0,
            "sampler": "euler",
            "steps": 4,
            "cfg": 1.0,
            "shift": "12/3",
            "spark_mode": "on",
            "extra_args": extra_args,
        }
        r = post("/api/generate/video", payload)
        print("SUBMIT", idx, json.dumps(r, ensure_ascii=False)[:300], flush=True)
        t0 = time.time()
        while time.time() - t0 < 600:
            time.sleep(4)
            s = get("/api/task")
            if not s.get("running"):
                lr = s.get("last_result") or {}
                if lr.get("path"):
                    src = lr["path"]
                    dst = os.path.join(outdir, f"{prefix}_{i+1:05d}_.mp4")
                    shutil.copy2(src, dst)
                    print("DONE", idx, "elapsed", round(time.time() - t0), "s", src, "->", dst, flush=True)
                    break
                if s.get("last_error"):
                    print("FAILED", idx, s.get("last_error"), flush=True)
                    break
        else:
            print("TIMEOUT", idx, flush=True)


if __name__ == "__main__":
    main()
