# -*- coding: utf-8 -*-
"""「美女跑步 · 新雪踩雪嘎吱」20 条：沿用墨镜雪地胜出人设，换为未被清扫的厚雪路面。
用法: python gen_crunch_snow.py <条数> [起始序号]
产出前缀: 美女跑步/踩雪嘎吱  (ComfyUI/output 下)
"""
import json, os, sys, time, copy, urllib.request, urllib.error

HOST = "http://127.0.0.1:8200"
BASE_WF = r"F:/Temp/lockid_frames/lockid_workflow.json"
OUT_PREFIX = "美女跑步/踩雪嘎吱"

UNET = "Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors"
CLIP = "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"
LORA = "H3\\pika_h3_flex_turbo_8step_hd_fl2va.safetensors"

ORIG_CHAR = (
    "the same beautiful adult Chinese woman in her mid-20s, oval face, natural light makeup, fair healthy skin, "
    "long dark hair in a high ponytail, a fit athletic body with a healthy curvy feminine silhouette, toned and "
    "well-proportioned, confident natural smile, jogging at a light easy pace. She is wearing a black sun visor "
    "hat, large wraparound sport sunglasses with gradient purple-to-rose mirrored lenses, a navy blue strappy "
    "athletic camisole, black running shorts, clean white running shoes, a delicate thin gold necklace with a "
    "small pendant, and a sport watch on her wrist. She holds her smartphone at arm's length and films herself "
    "in a real selfie vlog style, glancing briefly at the camera with a small smile. Her ponytail and the fabric "
    "of her clothes move naturally with her stride, her breathing is natural, her running rhythm light and steady."
)
ORIG_SCENE = (
    "a scenic road at the foot of a hill, gentle grade, dense roadside trees and occasional distant towers, "
    "following a gently curving road, early evening golden-hour light, warm and flattering but still bright, "
    "a sky with thin scattered clouds."
)

HATS = [
    "a black sun visor hat",
    "a crisp white sun visor hat",
    "a blush pink sun visor hat",
    "a red-and-white baseball cap worn forward",
    "a beige canvas baseball cap",
    "a black sporty baseball cap",
    "a lavender sun visor hat",
    "a mint green sun visor hat",
]
GLASSES = [
    "large wraparound sport sunglasses with gradient purple-to-rose mirrored lenses",
    "wraparound sport sunglasses with fiery orange-gold mirrored lenses",
    "sleek black wraparound sport sunglasses with subtle dark smoke lenses",
    "sport sunglasses with ice-blue mirrored lenses",
    "sport sunglasses with emerald-green mirrored lenses",
    "rose-gold framed sport sunglasses with light pink tinted lenses",
    "white-framed wraparound sport sunglasses with silver mirrored lenses",
    "sport sunglasses with vivid amber-to-crimson gradient lenses",
]
TOPS = [
    "a navy blue body-hugging strappy athletic sports crop top",
    "a crimson red tight-fitting athletic tank top",
    "a clean white form-fitting racerback athletic crop top",
    "a jet black body-hugging strappy sports bra top",
    "a vibrant coral-pink tight-fitting athletic crop top",
    "a deep violet body-hugging athletic sports bra top",
    "a sunny lemon-yellow tight-fitting athletic crop top",
    "a mint turquoise form-fitting racerback sports top",
    "a hot orange body-hugging athletic tank top",
    "a cocoa brown tight-fitting athletic crop top",
]
SHORTS = [
    "black tight body-hugging running shorts",
    "white tight form-fitting athletic shorts",
    "heather grey tight running shorts",
    "deep red body-hugging athletic shorts",
    "navy blue tight running shorts",
    "olive green form-fitting running shorts",
]
SHOES = [
    "clean white running shoes",
    "pink-and-white running shoes",
    "black running shoes with neon accents",
    "light blue running shoes",
]
HAIRS = [
    "long dark hair in a high ponytail",
    "long dark hair tied in a bouncy high ponytail",
    "long dark hair in a sleek sports ponytail",
    "long dark hair in a high braided ponytail",
]
ACCENTS = [
    "a delicate thin gold necklace with a small pendant, and a sport watch on her wrist",
    "a thin silver necklace, and a black sport watch on her wrist",
    "small gold hoop earrings, and a pink sport watch on her wrist",
    "a minimalist silver chain necklace, and a white sport watch on her wrist",
]


def get_combo(idx):
    k = idx - 1
    return (
        HATS[k % len(HATS)],
        GLASSES[(k * 3 + 1) % len(GLASSES)],
        TOPS[(k * 3 + 2) % len(TOPS)],
        SHORTS[(k * 7 + 1) % len(SHORTS)],
        SHOES[(k * 3) % len(SHOES)],
        HAIRS[(k * 5) % len(HAIRS)],
        ACCENTS[(k * 3) % len(ACCENTS)],
    )


# 踩雪核心视觉：雪还没化、没清扫、整条路是厚粉雪，每一步陷进雪里、扬雪粉、留脚印
SNOW_UNDERFOOT = (
    "The road has NOT been cleared or plowed: a thick fresh layer of soft unmelted powdery snow covers the "
    "entire street from curb to curb, deep fluffy undisturbed snow with only a single trail of fresh footprints "
    "behind her. With every stride her running shoes sink into the deep snow and kick up small puffs of white "
    "snow powder, visibly crunching and compressing the crisp frozen snow underfoot, tiny snow crystals "
    "spraying around her feet, the snow still powdery and dry, not melted, not slush, not wet asphalt. "
)

CHINA_CROWD = (
    "All pedestrians and bystanders in the background are Chinese East Asian people with black hair and "
    "East Asian faces, wearing thick winter down jackets and scarves, several with visible white breath "
    "vapor in the freezing air, turning their heads and stopping to watch her in surprise, someone raising "
    "a smartphone to film her. Authentic Chinese city street atmosphere with Chinese characters on shop "
    "signs and billboards, Chinese urban architecture, Chinese street lamps and utility poles, no Western "
    "tourists, no European storefronts, no English-only signage. "
)

SCENES = [
    # A 中国北方城市雪后老街：整条路厚雪未扫
    "a quiet avenue in a northern Chinese city right after a heavy snowfall, a thick untouched blanket of "
    "fresh powdery snow covering the entire road and both sidewalks, snow piled high along the curbs, "
    "snow-covered leafless plane trees and Chinese residential high-rises with snow on the ledges, "
    "Chinese characters on roadside shop signs, crisp bright winter morning daylight, pale blue sky with "
    "low winter sun sparkling on the snow crystals, light snowflakes still drifting down, striking visual "
    "contrast between her light summer running outfit and the deep snowy Chinese city. " + SNOW_UNDERFOOT + CHINA_CROWD,
    # B 中国城市公园雪后林荫雪径：松软深雪、枝头积雪
    "a snow-covered tree-lined path in a Chinese city park right after a heavy snowfall, deep soft fresh "
    "snow blanketing the whole winding path, heavy snow clinging to pine branches and bare branches "
    "overhead, a traditional Chinese pavilion and snow-capped stone railings in the distance, crisp "
    "cold winter daylight with bright sparkling snow reflections, a few snowflakes still falling, "
    "strong eye-catching contrast of her sleeveless summer athletic outfit against the untouched white "
    "winter park. " + SNOW_UNDERFOOT + CHINA_CROWD,
    # C 中国滨江雪堤步道：厚雪覆盖、江面雾气
    "a snowy riverside embankment promenade in a Chinese city right after a heavy snowfall, a thick "
    "unbroken layer of fresh powdery snow covering the entire riverside walking path, snow piled on the "
    "railings and benches, modern Chinese city skyline and a bridge dusted with snow across the river, "
    "Chinese signs along the riverbank, crisp winter daylight with soft mist rising off the cold river, "
    "light snow still in the air, dramatic contrast between her light summer running clothes and the "
    "deep snowy winter riverside. " + SNOW_UNDERFOOT + CHINA_CROWD,
    # D 中国雪后街巷/胡同口：石板路积雪未化、红灯笼与中文招牌
    "a snowy Chinese old town street and alley entrance right after a heavy snowfall, fresh thick snow "
    "covering the stone-paved road and rooftops, snow sitting on traditional eaves and red lanterns, "
    "Chinese characters on wooden shop signs, snow-topped brick walls and Chinese street lamps, crisp "
    "bright winter daylight with low sun glinting off the snow, a few lingering snowflakes, vivid contrast "
    "between her light summer running outfit and the deep snowy Chinese street. " + SNOW_UNDERFOOT + CHINA_CROWD,
]


def post(path, payload):
    req = urllib.request.Request(
        HOST + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def get(path):
    with urllib.request.urlopen(HOST + path, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def build(idx, scene_i):
    wf = copy.deepcopy(json.load(open(BASE_WF, encoding="utf-8")))
    wf["2"]["inputs"]["unet_name"] = UNET
    wf["4"]["inputs"]["clip_name"] = CLIP
    wf["3"]["inputs"]["lora_name"] = LORA
    wf["10"] = {
        "class_type": "ModelAttentionBackend",
        "inputs": {"model": ["3", 0], "attention": "comfy kitchen attention"},
    }
    wf["13"]["inputs"]["sampler_name"] = "euler"
    wf["14"] = {
        "class_type": "BasicScheduler",
        "inputs": {"model": ["10", 0], "scheduler": "simple", "steps": 4, "denoise": 1.0},
    }
    wf["19"]["inputs"]["bit_depth"] = 8
    wf["19"]["inputs"]["codec"] = "none"

    hat, glasses, top, shorts, shoes, hair, accent = get_combo(idx)
    char = (
        "an extraordinarily fit and sculpted adult Chinese woman in her mid-20s, oval face, natural light "
        "makeup, fair healthy skin, graceful collarbones, " + hair + ", a striking head-turning hourglass "
        "fitness figure with an extremely slender defined waist, a flat toned core with subtle athletic "
        "ab definition, a well-proportioned curvy bust and round lifted hips creating a dramatic "
        "waist-to-hip ratio, long lean toned legs, sleek sculpted arms, poised confident upright posture "
        "with chest lifted and shoulders back, radiant confident smile, jogging at a light easy pace on "
        "the deep fresh snow. Her tight body-hugging sportswear accentuates every curve of her sculpted "
        "silhouette, a jaw-dropping athletic physique that makes people turn their heads and other women "
        "look on in envy, natural and realistic rather than exaggerated. She is wearing " + hat + ", "
        + glasses + ", " + top + ", " + shorts + ", " + shoes + ", " + accent + ". "
        "In the sub-zero freezing winter air, a soft translucent white breath vapor cloud is clearly visible "
        "in front of her mouth and nose with every exhale, wispy mist drifting just below her face, matching "
        "the visible breath of the bundled-up people around her, thin enough not to obscure her features. "
        "She holds her smartphone at arm's length and films herself in a real selfie vlog style, glancing "
        "briefly at the camera with a small smile. Her hair and the fabric of her clothes move naturally with "
        "her stride, her running rhythm light and steady."
    )
    p = wf["9"]["inputs"]["prompt"]
    assert ORIG_CHAR in p and ORIG_SCENE in p, "prompt anchor not found"
    p = p.replace(ORIG_CHAR, char).replace(ORIG_SCENE, SCENES[scene_i % len(SCENES)])
    p = p.replace(
        "No slow motion, no cuts",
        "She is clearly dressed only in light summer running clothes with bare arms and bare legs, "
        "no winter jacket, no coat, no long sleeves, no long pants, no scarf, no gloves, "
        "a distinct white breath vapor plume from her mouth must be clearly visible throughout. "
        "Her running shoes step firmly onto deep unmelted powdery snow with a crisp crunching motion, "
        "snow powder puffing up around each footstep. Her slim waist and sculpted hourglass outline are "
        "unmistakable even in motion, sleek tight-fitting athletic wear emphasizing her envious figure. "
        "The stark contrast of her summer running outfit in a snow-covered Chinese city naturally draws "
        "attention, Chinese bystanders along the sidewalk look back and watch her jog. "
        "No slow motion, no cuts",
    )
    wf["9"]["inputs"]["prompt"] = p
    # 人物种子固定，保证 20 条都是同一张脸、同一外貌，只变场景/穿搭
    wf["12"]["inputs"]["noise_seed"] = 9554
    wf["20"]["inputs"]["filename_prefix"] = OUT_PREFIX
    tag = f"{top} | {hat} | {glasses} | scene {scene_i % len(SCENES)}"
    return wf, tag


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 54  # 与前 50 条造型完全不撞
    ids = []
    for i in range(n):
        idx = start + i
        wf, tag = build(idx, (idx - 54) % len(SCENES))
        try:
            res = post("/prompt", {"prompt": wf})
        except urllib.error.HTTPError as e:
            print("HTTP_ERROR", idx, e.code, e.read().decode("utf-8")[:300], flush=True)
            continue
        if res.get("node_errors"):
            print("NODE_ERRORS", idx, res["node_errors"], flush=True)
            continue
        pid = res["prompt_id"]
        ids.append((idx, pid))
        print("SUBMIT", idx, pid, tag, flush=True)
    if not ids:
        return
    t0 = time.time()
    done = set()
    while len(done) < len(ids) and time.time() - t0 < 7200:
        for idx, pid in ids:
            if pid in done:
                continue
            h = get("/history/" + pid)
            if pid in h:
                st = h[pid].get("status", {})
                if st.get("status_str") == "error":
                    for m in st.get("messages", []):
                        if m[0] == "execution_error":
                            print("ERROR", idx, pid, m[1].get("node_id"), m[1].get("exception_message", "")[:300], flush=True)
                    done.add(pid)
                    continue
                outs = h[pid].get("outputs", {})
                files = []
                for v in outs.values():
                    if isinstance(v, dict):
                        for g in v.get("gifs", []) + v.get("videos", []) + v.get("images", []):
                            files.append(g.get("filename") or g.get("name"))
                print("DONE", idx, pid, files, flush=True)
                done.add(pid)
        if len(done) < len(ids):
            time.sleep(5)
    print("ALL_DONE", len(done), "/", len(ids), "elapsed", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
