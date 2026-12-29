# -*- coding: utf-8 -*-
"""YZ金鱼 文武双全v2 链路 单图一次出片：真人首帧 + 用户完整提示词，不后期拼接。
基于 compare3.py 中已验证跑通的 build_yz 链路（DMAD 4step + lowvram + sigshift + BlockSparse + 6步）。
支持 --dry 干跑验证结构。
"""
import json, sys, io, os, time, argparse, urllib.request, urllib.error, subprocess

urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))
BASE = "http://127.0.0.1:8200"
ROOT = "N:/workbuddy/2026-12-16-15-42-41/倒数视频"
INP = "N:/ComfyUI_portable_TE_v260619/ComfyUI/input/daoshu_frames"

W, H, FPS = 768, 1344, 24
FRAMES = 243  # 17*14+5 = 10.12s

UNET = "Cobijada_H3_Hybrid_Uncensored_pruned_hybrid_int8_convrot_pruned.safetensors"
CLIP = "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"
VAE_V = "minimax_h3_video_vae_int8_convrot.safetensors"
VAE_A = "minimax_h3_audio_vae_fp32.safetensors"
LORA = "H3\\minimax_h3_DMAD_4step_full_lora_avg_rank_39_bf16.safetensors"

# 用户提供的完整提示词（46天，原样）
PROMPT_46 = """TELA 单图图生视频｜新年倒计时46天
严格以输入图片中的席云为唯一人物参考，保持面部五官、发型、身材比例、服装和气质一致，不换脸不变装。

0—2.5秒 新年氛围前奏：镜头从店铺漂亮的新款服装缓缓推进，欢快的新年流行音乐前奏，画面出现醒目金色文字「距离过年还有46天！」。
2.5—5秒 老板娘微笑出场：席云自然走向镜头，面带笑容，轻轻招手，动作跟随音乐节拍。她说："时间过得真快呀，转眼就剩46天过年啦！"
5—8秒 展示新款服装：席云自然侧身，轻轻整理衣襟，展示服装的刺绣和细节，随后微笑看向镜头。她说："新年的漂亮衣服，咱们可得早点挑起来！"
8—10秒 邀请到店：席云向镜头做出热情邀请的手势，音乐进入高潮，镜头自然推进。她说："欢迎来蓝宇三楼席云家简奢，慢慢挑！"

声音：自然亲切热情的中文普通话女声，像老板娘和顾客面对面聊天，不要播音腔。口型与台词准确同步。全程欢快喜庆的新年流行音乐贯穿，120-125 BPM，音量低于口播。
画质：真实高品质女装店商业短视频质感，人物动作自然流畅，店铺明亮，服装细节清晰，人物面部身材服装稳定，无畸形手指。"""


def build(img_name, prompt, frames=FRAMES, seed=424242, tag="yz_day07"):
    # YZ金鱼验证链路：UNET -> DMAD LoRA -> ModelAttention -> LowVRAM -> ChunkFFN -> SigmaShift -> BlockSparse
    p = {}
    p["1"] = {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}}
    p["2"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": LORA, "strength_model": 1.0}}
    p["3"] = {"class_type": "ModelAttentionBackend", "inputs": {"model": ["2", 0], "attention": "comfy kitchen attention"}}
    p["4"] = {"class_type": "MiniMaxLowVRAMAttention", "inputs": {"model": ["3", 0], "head_chunks": 4}}
    p["5"] = {"class_type": "MiniMaxChunkFeedForward", "inputs": {"model": ["4", 0], "chunks": 2, "seq_threshold": 4096}}
    p["6"] = {"class_type": "MiniMaxH3SigmaShift", "inputs": {"model": ["5", 0], "shift_video": 12.0, "shift_audio": 3.0}}
    p["7"] = {"class_type": "BlockSparseAttention", "inputs": {
        "selection": "sol-attn", "selection.tau": 1.3, "start_percent": 0.2, "end_percent": 1,
        "dense_blocks": "", "min_tokens": 12288, "extra_tokens": 256,
        "sink_conditioning": "exact_kv_and_rows", "verbose": False, "model": ["6", 0]}}
    p["clip"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "minimax", "device": "default"}}
    p["vae"] = {"class_type": "VAELoader", "inputs": {"vae_name": VAE_V}}
    p["avae"] = {"class_type": "VAELoader", "inputs": {"vae_name": VAE_A}}
    p["img"] = {"class_type": "LoadImage", "inputs": {"image": img_name}}
    p["10"] = {"class_type": "MiniMaxH3ImageToVideo", "inputs": {
        "clip": ["clip", 0], "vae": ["vae", 0], "prompt": prompt,
        "width": W, "height": H, "length": frames, "first_frame": ["img", 0]}}
    p["guider"] = {"class_type": "BasicGuider", "inputs": {"model": ["7", 0], "conditioning": ["10", 0]}}
    p["sigmas"] = {"class_type": "BasicScheduler", "inputs": {"model": ["7", 0], "scheduler": "simple", "steps": 6, "denoise": 1}}
    p["sampler"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
    p["noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": seed, "control_after_generate": "fixed"}}
    p["15"] = {"class_type": "SamplerCustomAdvanced", "inputs": {
        "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0],
        "sigmas": ["sigmas", 0], "latent_image": ["10", 1]}}
    p["16"] = {"class_type": "VAEDecode", "inputs": {"samples": ["15", 0], "vae": ["vae", 0]}}
    p["17"] = {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["15", 0], "vae": ["avae", 0]}}
    p["out"] = {"class_type": "VHS_VideoCombine", "inputs": {
        "images": ["16", 0], "audio": ["17", 0], "frame_rate": FPS,
        "loop_count": 0, "filename_prefix": "yz_onepass/" + tag,
        "format": "video/h264-mp4", "pix_fmt": "yuv420p", "crf": 19,
        "save_metadata": False, "trim_to_audio": False, "pingpong": False, "save_output": True}}
    return p


def get(path, timeout=20):
    return json.loads(urllib.request.urlopen(BASE + path, timeout=timeout).read().decode())


def post(prompt):
    req = urllib.request.Request(BASE + "/prompt",
        data=json.dumps({"prompt": prompt}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
    except urllib.error.HTTPError as e:
        print("[提交失败]", e.read().decode("utf-8", "replace")[:2000])
        return None


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", type=int, default=7)
    ap.add_argument("--first", default="")
    ap.add_argument("--prompt", default=PROMPT_46)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--frames", type=int, default=FRAMES)
    a = ap.parse_args()

    src = a.first or ("%s/day%02d/first_frame_real_candidate.png" % (ROOT, a.day))
    # 先缩放成临时文件，再通过 upload API 上传到 input 根目录（绕开 LoadImage 列表缓存）
    tmp = "%s/day%02d_yz_tmp.png" % (ROOT, a.day)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src,
                    "-vf", "scale=%d:%d:flags=lanczos" % (W, H), tmp], check=True)
    import uuid
    img_name = "day%02d_yz_%s.png" % (a.day, uuid.uuid4().hex[:8])
    boundary = "----wb" + uuid.uuid4().hex
    body = b""
    body += ("--%s\r\n" % boundary).encode()
    body += ('Content-Disposition: form-data; name="image"; filename="%s"\r\n' % img_name).encode()
    body += b"Content-Type: image/png\r\n\r\n"
    body += open(tmp, "rb").read()
    body += ("\r\n--%s\r\n" % boundary).encode()
    body += b'Content-Disposition: form-data; name="type"\r\n\r\ninput\r\n'
    body += ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request(BASE + "/upload/image", data=body,
        headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary})
    up = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
    img_name = up["name"]
    print("首帧已上传:", img_name, flush=True)

    tag = "day%02d_yz" % a.day
    p = build(img_name, a.prompt, frames=a.frames, seed=424242 + a.day, tag=tag)
    r = post(p)
    if not r or "prompt_id" not in r:
        print("提交失败", flush=True); sys.exit(1)
    pid = r["prompt_id"]
    print("提交成功 prompt_id=%s node_errors=%s" % (pid, bool(r.get("node_errors"))), flush=True)
    if r.get("node_errors"):
        print(json.dumps(r["node_errors"], ensure_ascii=False)[:2000], flush=True)

    if a.dry:
        urllib.request.urlopen(urllib.request.Request(BASE + "/interrupt", data=b"", method="POST"), timeout=10)
        print("[干跑] 已中断，仅验证结构", flush=True); sys.exit(0)

    t0 = time.time()
    print("开始计时，%d帧 %.2f秒..." % (a.frames, a.frames / FPS), flush=True)
    while time.time() - t0 < 1800:
        h = get("/history/" + pid)
        if pid in h:
            elapsed = time.time() - t0
            bad = [m for m in h[pid].get("status", {}).get("messages", []) if m[0] == "execution_error"]
            if bad:
                print("执行错误:", json.dumps(bad, ensure_ascii=False)[:2000], flush=True); sys.exit(2)
            found = []
            for nid, o in h[pid].get("outputs", {}).items():
                for key in ("gifs", "videos"):
                    for item in o.get(key, []):
                        fp = item.get("fullpath") or item.get("filename")
                        if fp: found.append(fp)
            print("完成 耗时=%.1f秒 -> %s" % (elapsed, found), flush=True)
            open("yz_day%02d_time.txt" % a.day, "w").write("%.1f" % elapsed)
            sys.exit(0)
        time.sleep(5)
    print("超时", flush=True)
