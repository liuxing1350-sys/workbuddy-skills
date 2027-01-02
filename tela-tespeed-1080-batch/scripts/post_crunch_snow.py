# -*- coding: utf-8 -*-
"""新雪踩雪嘎吱后期：补哈气 + 放大 1080×1920 + 混入踩雪嘎吱音效。
用法: python post_crunch_snow.py <条数> [起始序号]
输入: N:/ComfyUI_portable_TE_v260619/ComfyUI/output/美女跑步/踩雪嘎吱_00001_.mp4 ...
输出: N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920/踩雪嘎吱_00001_.mp4 ...
"""
import os, sys, subprocess, shutil, time, json

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"N:/ComfyUI_portable_TE_v260619/ComfyUI/output/美女跑步"
DST = r"N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920"
MIST = r"F:/Temp/breath_frames/breath_%03d.png"
FF = shutil.which("ffmpeg") or r"N:/ffmpeg/bin/ffmpeg.exe"
FFPROBE = shutil.which("ffprobe") or r"N:/ffmpeg/bin/ffprobe.exe"
PY = r"N:/Python 3.13.13/python.exe"

os.makedirs(DST, exist_ok=True)


def duration(path):
    r = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True,
    )
    return float(r.stdout.strip() or 5.17)


def process(seq):
    name = f"踩雪嘎吱_{seq:05d}_.mp4"
    inp = os.path.join(SRC, name)
    out = os.path.join(DST, name)
    wav = rf"F:/Temp/crunch_{seq:05d}.wav"
    if not os.path.exists(inp):
        print("MISS", name, flush=True)
        return False
    dur = duration(inp)
    subprocess.run([PY, os.path.join(HERE, "make_crunch_audio.py"), wav, f"{dur:.3f}", str(1000 + seq)],
                   check=True, capture_output=True)
    cmd = [
        FF, "-y", "-v", "error",
        "-i", inp,
        "-i", wav,
        "-filter_complex",
        "[0:v]scale=1080:1920:flags=lanczos,unsharp=3:3:0.35:3:3:0,format=yuv420p[v];"
        "[0:a]volume=1.0[a0];[1:a]volume=0.85[c];"
        "[a0][c]amix=inputs=2:duration=first:normalize=0[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-b:a", "128k", "-ar", "32000",
        "-movflags", "+faststart",
        out,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL", name, r.stderr[:300], flush=True)
        return False
    return True


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    t0 = time.time()
    ok = 0
    for i, seq in enumerate(range(start, start + n), 1):
        if process(seq):
            ok += 1
        print(f"PROGRESS {i}/{n} ok={ok} elapsed={time.time()-t0:.0f}s", flush=True)
    print("ALL_DONE", ok, "/", n, flush=True)
