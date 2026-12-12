# -*- coding: utf-8 -*-
"""人物资产表生成器：一次生成一张 16:9 纯白底成图
（头部大特写 + 全身正面/侧面/背面），不拼图、不多角度分生。

两种模式：
1. LoRA 模式（默认）：挂席云 Qwen-image-2.1 身份 LoRA，锁死老板娘的脸。
2. 通用角色模式（--no-lora / --identity）：不挂任何 LoRA，身份完全由提示词描述决定，
   可生成任意角色（男性、不同年龄、不同风格），版式与链路不变。

仅依赖 Python 标准库。ComfyUI API 默认 http://127.0.0.1:8200。
"""
import os, sys, json, time, argparse, urllib.request, urllib.parse, urllib.error

API = "http://127.0.0.1:8200"
CLIENT_ID = "character-asset-sheet"

UNET = "qwen_image_2.1_int8_convrot.safetensors"
CLIP = "qwen3vl_8b_int8_convrot.safetensors"
VAE = "qwen_image_2.1_vae_bf16.safetensors"
LORAS = [("Qwen-image-2.1\\xiyun Qwen-image-2.1.safetensors", 0.9),
         ("Qwen-image-2.1\\qwen-image-2.1-restore.safetensors", 0.6)]
STEPS, CFG, SAMPLER, SCHED = 25, 1.0, "euler", "simple"
W, H = 1920, 1080  # 16:9（定稿：够用且更快；--width/--height 可覆盖为 2304×1296 追求极限细节）
SEED_BASE = 20261230

IDENTITY = ("席云，一位35岁左右的中国女性，鹅蛋形脸，额头饱满，眉形清晰略带弧度，"
            "眼睛较大且保持原始眼型与眼距，鼻梁自然挺直，鼻头鼻翼比例自然，"
            "唇形自然饱满，白皙自然的肤色，面部轮廓柔和，成熟优雅知性，"
            "黑色中长发，身材匀称自然，身高165cm，体重约100斤")

BASE = "一张纯白底人物多角度图，要求有人物头部的正面特写、全身正面、全身侧面和全身背面。"
BIG = (
    "16:9 landscape, ONE single image. "
    "Split the image into FOUR columns: THREE equal-width full-body columns on the LEFT "
    "occupying about 65 percent of the total width (about 21.7 percent each), "
    "and ONE wider portrait column on the RIGHT occupying about 35 percent of the total width. "
    "Left column 1: full-body FRONT view facing the camera. "
    "Left column 2: strict 90-degree RIGHT SIDE full-body view, only the side profile visible. "
    "Left column 3: full BACK full-body view, facing completely away from the camera. "
    "The three full-body figures have the same height, filling most of their column height, minimal white padding around them, "
    "head to toe fully visible, feet not cropped, standing naturally. "
    "Right column: a LARGE front FACIAL PORTRAIT of the same woman FILLING the entire column "
    "edge to edge, with NO white space around it inside the column. Show ONLY the head, the neck "
    "and the area ABOVE the shoulders, cropped exactly at the shoulder line. The FACE is the main "
    "subject, large and sharp, occupying most of the column, facial features perfectly clear and "
    "natural, realistic skin texture. ABSOLUTELY NO garment, NO collar, NO placket buttons, "
    "NO embroidery, NO jacket, NO outfit visible anywhere in this column: only head, neck and "
    "bare shoulder line. This portrait stays strictly INSIDE its own column: it must NOT extend "
    "beyond the column, must NOT overlap, cover or squeeze the three full-body columns on the left. "
    "Exactly FOUR figures in total, one per column, NO fifth figure, NO extra persons, NO duplicate figures. "
    "No column may overlap, cover or squeeze another. "
    "Pure white seamless background, NO borders, NO dividing lines, NO grid, NO frames, NO text, NO labels. "
    "The THREE full-body depictions show the SAME woman with the SAME face, SAME hairstyle, SAME skin tone, "
    "SAME age, SAME body proportions, and EXACTLY the same outfit with identical fabric, "
    "embroidery, beadwork and colors. "
    "Commercial fashion lookbook photography, photorealistic, soft even studio lighting, "
    "sharp fabric texture, 8k. Sharp focus on ALL THREE full-body figures: crisp embroidery stitches, sharp fabric weave, clearly defined placket buttons, individual hair strands and clean shoe edges, high micro-detail, high contrast edges against the white background, NO soft focus, NO blur, NO washed-out pale tones."
)

TAIL = ("同一位人物，同一套服装，四个形象的脸、发型、身材、服装颜色与刺绣细节完全一致，"
        "纯白无缝背景，柔和均匀影棚光，真实商业服装摄影质感，高清细节，从头到脚完整不裁切，一次成像，不拼接不贴图")
NEG = ("不同人物，换脸，五官变化，脸型变化，年轻化，网红脸，过度美颜，过度磨皮，塑料皮肤，"
       "服装不一致，颜色变化，刺绣变化，发型不一致，多余人物，多余手臂，多余手指，手指畸形，"
       "文字，标签，水印，logo，边框，分隔线，格子线，拼图痕迹，人物重叠，头顶裁切，脚部裁切，模糊，低清晰度")


def layout(generic=False):
    """版式句。通用角色模式把性别措辞中性化，并加强「恰好 3 个全身」约束。

    无 LoRA 时模型对 `Exactly FOUR figures` 执行偏弱，实测会把背面画成两格（N1 用例：
    4 个全身 + 1 个特写）。故通用版额外点名 THREE full-body / ONE portrait / NO duplicate back view。
    """
    if not generic:
        return BIG
    s = BIG.replace("the same woman", "the same person").replace("the SAME woman", "the SAME person")
    return s.replace(
        "Exactly FOUR figures in total, one per column, NO fifth figure, NO extra persons, NO duplicate figures. ",
        "Exactly FOUR figures in total: exactly THREE full-body figures (one in each of the left three columns) "
        "and exactly ONE portrait in the right column. There must be NO fourth full-body figure, "
        "NO duplicate back view, NO duplicate front view, NO duplicate side view, "
        "NO fifth figure, NO extra persons, NO duplicate figures. ")


def prompt(outfit_desc, identity=IDENTITY, generic=False):
    return BASE + layout(generic) + " " + identity + "，穿着" + outfit_desc + "。" + TAIL


def build(outfit_desc, seed, prefix, width=W, height=H,
          identity=IDENTITY, loras=LORAS, generic=False):
    core = prompt(outfit_desc, identity, generic)
    wf = {
        "UNETLoader": {"class_type": "UNETLoader",
                       "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "CLIPLoader": {"class_type": "CLIPLoader",
                       "inputs": {"clip_name": CLIP, "type": "qwen_image", "device": "default"}},
        "VAELoader": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
    }
    ref = ["UNETLoader", 0]
    for i, (name, st) in enumerate(loras or []):
        nid = "Lora%d" % i
        wf[nid] = {"class_type": "LoraLoaderModelOnly",
                   "inputs": {"model": ref, "lora_name": name, "strength_model": st}}
        ref = [nid, 0]
    wf["pos"] = {"class_type": "CLIPTextEncode", "inputs": {"text": core, "clip": ["CLIPLoader", 0]}}
    wf["neg"] = {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["CLIPLoader", 0]}}
    wf["Latent"] = {"class_type": "EmptyLatentImage",
                    "inputs": {"width": width, "height": height, "batch_size": 1}}
    wf["KSampler"] = {"class_type": "KSampler",
                      "inputs": {"model": ref, "seed": seed, "steps": STEPS, "cfg": CFG,
                                 "sampler_name": SAMPLER, "scheduler": SCHED, "denoise": 1.0,
                                 "positive": ["pos", 0], "negative": ["neg", 0],
                                 "latent_image": ["Latent", 0]}}
    wf["VAEDecode"] = {"class_type": "VAEDecode",
                      "inputs": {"samples": ["KSampler", 0], "vae": ["VAELoader", 0]}}
    wf["SaveImage"] = {"class_type": "SaveImage",
                      "inputs": {"images": ["VAEDecode", 0], "filename_prefix": "asset_sheet/" + prefix}}
    return wf, core


def http_json(path, data=None, timeout=90):
    req = urllib.request.Request(API + path)
    if data is not None:
        req = urllib.request.Request(API + path, data=json.dumps(data).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def wait_queue(max_wait=900):
    t0 = time.time()
    while time.time() - t0 < max_wait:
        q = http_json("/queue", timeout=20)
        if not q["queue_running"] and not q["queue_pending"]:
            return True
        time.sleep(4)
    return False


def wait_done(pid, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            h = http_json("/history/" + pid, timeout=30)
            if pid in h:
                return h[pid]
        except Exception:
            pass
        time.sleep(3)
    return None


def save_output(hist, dest):
    for v in (hist.get("outputs") or {}).values():
        for im in v.get("images", []):
            q = urllib.parse.urlencode({"filename": im.get("filename"),
                                        "subfolder": im.get("subfolder", ""),
                                        "type": im.get("type", "output")})
            with urllib.request.urlopen(API + "/view?" + q, timeout=120) as r:
                open(dest, "wb").write(r.read())
            return True
    return False


def run_one(dest, outfit_desc, seed, width=W, height=H, record=None,
            identity=IDENTITY, loras=LORAS, generic=False, quiet=False):
    if os.path.exists(dest):
        print("SKIP", dest, flush=True)
        return True
    wf, core = build(outfit_desc, seed, os.path.splitext(os.path.basename(dest))[0],
                     width, height, identity, loras, generic)
    if not wait_queue():
        print("QUEUE BUSY ABORT", dest, flush=True)
        return False
    try:
        r = http_json("/prompt", {"prompt": wf, "client_id": CLIENT_ID}, timeout=90)
        pid = r["prompt_id"]
        if r.get("node_errors"):
            print("  node_errors", json.dumps(r["node_errors"], ensure_ascii=False)[:600], flush=True)
    except urllib.error.HTTPError as e:
        print("SUBMIT FAIL", dest, e.read().decode("utf-8", "replace")[:800], flush=True)
        return False
    t0 = time.time()
    hist = wait_done(pid)
    ok = bool(hist and save_output(hist, dest))
    print("%-46s %s  %.0fs" % (os.path.basename(dest), "ok" if ok else "FAIL", time.time() - t0), flush=True)
    if record:
        os.makedirs(os.path.dirname(record), exist_ok=True)
        with open(record, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(file=os.path.basename(dest), status="ok" if ok else "fail",
                                    pid=pid, seed=seed, width=width, height=height,
                                    prompt=core, negative=NEG, steps=STEPS, cfg=CFG,
                                    mode="generic-no-lora" if generic else "lora",
                                    identity=identity,
                                    loras=[dict(name=n, strength=s) for n, s in (loras or [])],
                                    route="单图角色资产表·一次成像·无拼图"), ensure_ascii=False) + "\n")
    return ok


def write_workflow(path, outfit_desc, seed, identity=IDENTITY, loras=LORAS, generic=False):
    wf, core = build(outfit_desc, seed, "o01", W, H, identity, loras, generic)
    obj = dict(_说明="16:9 人物资产表：一次生成一张成图，左侧三全身 + 右侧铺满的大面部特写；换角色改 _身份描述、换服装改「穿着…」一段；一次成像，不拼图",
               _模式="通用角色（无 LoRA，身份由提示词决定）" if generic else "席云 LoRA 锁定身份",
               _提示词基础句=BASE, _版式比例句=layout(generic), _身份描述=identity,
               _一致性收尾=TAIL, _提示词模板=core, _负面=NEG,
               _LoRA=[dict(name=n, strength=s) for n, s in (loras or [])],
               _底模=UNET, _CLIP=CLIP, _VAE=VAE,
               _采样=dict(steps=STEPS, cfg=CFG, sampler=SAMPLER, scheduler=SCHED,
                          width=W, height=H, seed=seed),
               _API工作流=wf)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    print("saved", path)


def main():
    global API
    ap = argparse.ArgumentParser()
    ap.add_argument("--outfit", help="单套服装描述")
    ap.add_argument("--out", help="单张输出 png 路径")
    ap.add_argument("--identity", default="", help="自定义身份描述；留空用席云默认身份句")
    ap.add_argument("--no-lora", action="store_true", help="不挂任何 LoRA，身份完全由提示词决定（生成其他角色）")
    ap.add_argument("--generic", action="store_true", help="版式句改用中性措辞；--identity / --no-lora 时自动开启")
    ap.add_argument("--batch", help="批量 txt：每行 编号|名称|服装描述")
    ap.add_argument("--dir", help="批量输出目录")
    ap.add_argument("--seed", type=int, default=0, help="单张 seed；批量为 20261230+编号")
    ap.add_argument("--width", type=int, default=W)
    ap.add_argument("--height", type=int, default=H)
    ap.add_argument("--api", default=API)
    ap.add_argument("--record", default="", help="参数记录 jsonl 路径")
    ap.add_argument("--write-workflow", default="")
    a = ap.parse_args()
    API = a.api.rstrip("/")
    identity = a.identity or IDENTITY
    loras = [] if a.no_lora else LORAS
    generic = a.generic or bool(a.identity) or a.no_lora
    kw = dict(identity=identity, loras=loras, generic=generic)
    if a.write_workflow:
        write_workflow(a.write_workflow, a.outfit or "米白色新中式套装", a.seed or SEED_BASE + 1, **kw)
        return
    if a.batch:
        assert a.dir, "批量需 --dir"
        os.makedirs(a.dir, exist_ok=True)
        with open(a.batch, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                oid, name, desc = [x.strip() for x in line.split("|", 2)]
                dest = os.path.join(a.dir, "XY_%s_%s.png" % (oid, name))
                run_one(dest, desc, SEED_BASE + int(oid), a.width, a.height, a.record or None, **kw)
        return
    assert a.outfit and a.out, "单张需 --outfit 与 --out"
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    run_one(a.out, a.outfit, a.seed or SEED_BASE + 1, a.width, a.height, a.record or None, **kw)


if __name__ == "__main__":
    main()
