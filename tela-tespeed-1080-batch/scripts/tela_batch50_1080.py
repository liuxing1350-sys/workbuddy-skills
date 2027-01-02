# -*- coding: utf-8 -*-
"""Tela TE-Speed 直出 1080x1920（1088x1920）批量 50 条，指定 SingularityV3 TurboFusion8s 模型。
每条生成后直接混踩雪嘎吱音效（不做放大、不加嘴前贴片）。
用法: python tela_batch50_1080.py <条数> [起始idx] [输出起始序号]
"""
import sys, os, json, time, shutil, subprocess, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tela_crunch import build_prompt, NEG, post, get
import gen_crunch_snow as G

REPO = r"N:/workbuddy ai/spaces/2026_11_28_21-08-24"
DST = r"N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920"
RAW = r"F:/Temp/tela_1080_raw"
CHECKPOINT = "Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors"
FF = shutil.which("ffmpeg") or r"N:/ffmpeg/bin/ffmpeg.exe"
FFPROBE = shutil.which("ffprobe") or r"N:/ffmpeg/bin/ffprobe.exe"
PY = r"N:/Python 3.13.13/python.exe"

os.makedirs(DST, exist_ok=True)
os.makedirs(RAW, exist_ok=True)


def recipe_params():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:17860/api/recipes"))
    r = [x for x in d["recipes"] if x["id"] == "rec_beautyrun_te_1080"][0]
    p = dict(r["params"])
    p["checkpoint"] = CHECKPOINT
    p["prefer_role"] = "ref2va"
    return p


def duration(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip() or 5.17)


def mix_crunch(src, dst, seq):
    wav = rf"F:/Temp/crunch_1080_{seq:05d}.wav"
    subprocess.run([PY, os.path.join(REPO, "make_crunch_audio.py"), wav, f"{duration(src):.3f}", str(2000 + seq)],
                   check=True, capture_output=True)
    cmd = [FF, "-y", "-v", "error", "-i", src, "-i", wav,
           "-filter_complex", "[0:a]volume=1.0[a0];[1:a]volume=0.85[c];[a0][c]amix=inputs=2:duration=first:normalize=0[a]",
           "-map", "0:v:0", "-map", "[a]", "-c:v", "copy",
           "-c:a", "aac", "-b:a", "128k", "-ar", "32000", "-movflags", "+faststart", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    start_idx = int(sys.argv[2]) if len(sys.argv) > 2 else 74
    start_seq = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    base = recipe_params()
    print("CHECKPOINT:", CHECKPOINT, flush=True)
    t0 = time.time()
    ok = 0
    for i in range(n):
        idx = start_idx + i
        seq = start_seq + i
        scene = (idx - 54) % len(G.SCENES)
        prompt, tag = build_prompt(idx)
        p = dict(base)
        p.update({"prompt": prompt, "prompt_neg": NEG})
        r = post("/api/generate/video", p)
        if not r.get("ok"):
            print("SUBMIT_FAIL", idx, str(r)[:200], flush=True)
            continue
        t1 = time.time()
        while time.time() - t1 < 600:
            time.sleep(4)
            s = get("/api/task")
            if not s.get("running"):
                lr = s.get("last_result") or {}
                if lr.get("path"):
                    raw = os.path.join(RAW, f"新雪1080_{seq:05d}_.mp4")
                    shutil.copy2(lr["path"], raw)
                    dst = os.path.join(DST, f"新雪1080_{seq:05d}_.mp4")
                    good = mix_crunch(raw, dst, seq)
                    if good: ok += 1
                    print("DONE", seq, "idx", idx, "scene", scene, "gen", round(time.time() - t1), "s",
                          "ok=", good, "|", tag[:70], flush=True)
                else:
                    print("FAILED", seq, "idx", idx, s.get("last_error"), flush=True)
                break
        else:
            print("TIMEOUT", seq, "idx", idx, flush=True)
        print("PROGRESS", i + 1, "/", n, "ok=", ok, "elapsed", round(time.time() - t0), "s", flush=True)
    print("ALL_DONE", ok, "/", n, "elapsed", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
