# 席云家·简奢 新年倒计时视频生成方案 · 全量交接文档

> **版本**：2026-12-30 定稿（经 12-29 / 12-30 两日多轮实测蒸馏）
> **用途**：直接交给任意其他智能体复现、批量出片或二次改造，无任何保留
> **配套资产**：`C:\Users\YaoJY\.workbuddy\skills\xiyunjia-newyear-countdown\`（同步于私有仓库 `https://github.com/liuxing1350-sys/workbuddy-skills`，commit `8514e77`）
> **一句话结论**：真人正脸首帧 + 店铺实景参考图 → 本机 ComfyUI(8200) MiniMax H3 34 节点图 → 描述式无引号口播 + 正向手势 + 固定中近景 → 6 步 SelfLift → 等比放大 1080×1920 → 顶部实景金字店招、底部零台词字幕、手势端庄。

---

## 0. 给其他智能体的执行协议（先读这里）

### 最短可执行路径

```bash
export PATH="/usr/bin:/bin:/c/Windows/System32:/c/Windows:$PATH"
SK="C:/Users/YaoJY/.workbuddy/skills/xiyunjia-newyear-countdown"

# ① 若 ComfyUI 8200 未启动，先启动（后台常驻），并确认 /queue 可访问
"N:/ComfyUI_portable_TE_v260619/python_embeded/python.exe" -s \
  "N:/ComfyUI_portable_TE_v260619/ComfyUI/main.py" --listen 127.0.0.1 --port 8200

# ② 复制排期模板，改 days / first / crop / outfit / beats / seed
cp "$SK/templates/schedule.example.json" ./my_schedule.json

# ③ 干跑校验（纯 CPU，不占 GPU）
python -u "$SK/scripts/batch_clean.py" --schedule ./my_schedule.json --dry-run

# ④ 首条 5 秒短测（约 108 秒），看 qc/<name>_test_qc.png 确认零字幕/手势/店招
python -u "$SK/scripts/batch_clean.py" --schedule ./my_schedule.json --out ./out --test --only 1

# ⑤ 全量串行批量（约 6 分钟/条，自动等队列空闲、断点可补跑）
python -u "$SK/scripts/batch_clean.py" --schedule ./my_schedule.json --out ./out

# ⑥ 若用户仍嫌画面偏油，CPU 层补一层去油调色（见第 7 节），不占 GPU
```

### 六条绝对不能改的红线

1. **不改默认链路**：H3 生成端只用本机 ComfyUI SelfLift 6 步，不用 TELA 生成端（实测更慢 30% 且服装串味，第 9 节）。
2. **口播不写引号逐字台词、不写 `<d>` 标签**：一旦出现，H3 必然把口播烧成底部字幕。
3. **手势只写正向姿势**：提示词中绝不出现「衣襟／拉扯／内搭／整理／严禁拉扯」等词，负面动作词会反向激活扯衣。
4. **不叠加后期透明 logo 贴片**：用户明确否决（生硬）；店名必须由 H3 依店铺参考图生成实景金字招牌。
5. **不做 AI 超分、不硬 scale 变形**：只用等比 `increase + crop` 到 1080×1920。
6. **同一 GPU 严格串行**：提交前查 `/queue`，用户自己提交的任务优先，绝不抢占；`batch_clean.py` 已内置等待逻辑。

### 什么时候必须停下来问用户

- 用户要求「逐字精确台词」**同时**「零字幕」：二者在本链路上不可兼得，需说明只能「净画面 + 后期替换配音」。
- 要切换生成端（云端 RunningHub / TELA / 换 UNET 权重）：先给出实测偏差与成本再确认。
- 要改品牌文案、地址、首帧人物身份：涉及品牌与肖像一致性，须确认。

---

## 1. 业务背景与交付标准

| 项 | 内容 |
|---|---|
| 品牌 | **席云家 · 简奢**（绝不用「轻奢」）；口号「新年穿新衣，漂亮过大年！」 |
| 门店地址 | 内蒙古巴彦淖尔市临河区 · 蓝宇大厦三楼 |
| 调性 | 新中式 / 重磅桑蚕丝 / 阿拉善羊绒 / 高级感·清冷感·东方美学；客群 30–50 岁高知女性 |
| 出镜人 | 老板娘「席云」本人，真人实拍参考图驱动 |
| 交付规格 | 竖屏 **1080×1920** / 24fps / **10.125 秒**（243 帧）/ H.264 + AAC 双声道 |
| 画面要求 | **无台词字幕、无倒计时大字、无结尾卡**；**顶部保留店铺实景「席云家·简奢」金字招牌**；清透不油腻；固定机位中近景；手势端庄 |
| 用户习惯 | 交付物必须能直接用（mp4），过程文件按用户要求及时清理；结构化输出 + 诚实报告（已做/未做/偏差/待修） |

---

## 2. 环境与依赖（精确路径）

### 硬件与服务

| 项 | 值 |
|---|---|
| GPU | RTX 5060 Ti **16GB**（12 步全分辨率会显存不足崩溃，6 步是稳定上限） |
| ComfyUI | `N:/ComfyUI_portable_TE_v260619/ComfyUI`，API 端口 **8200**（非 8188） |
| 启动命令 | `"N:/ComfyUI_portable_TE_v260619/python_embeded/python.exe" -s "N:/ComfyUI_portable_TE_v260619/ComfyUI/main.py" --listen 127.0.0.1 --port 8200` |
| 日志 | `N:/ComfyUI_portable_TE_v260619/ComfyUI/user/comfyui_8200.log` |
| 模型共享库 | `L:/AI/models`（`extra_model_paths.yaml` 已指向） |
| 素材目录 | `G:/席云家简奢 新年宣传/图片/`（席云形象 (1)-(13).png、店铺形象 (1)(2).png、店铺logo  2.png 等） |
| TELA（仅作对照，不用于生成） | `D:/tela-windows-x86_64/bin/tela.exe`；ComfyUI 节点 `MieTelaRender` 默认找不到它（需设 `TELA_EXECUTABLE` 并重启） |
| Bash PATH 修复 | `export PATH="/usr/bin:/bin:/c/Windows/System32:/c/Windows:$PATH";` |

### 权重文件精确清单（全部已核实存在）

| 节点 ID | 类型 | 精确文件名 | 所在目录 | 大小 |
|---|---|---|---|---|
| `192` | UNETLoader | `Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors` | `L:/AI/models/diffusion_models/` | 21.05 GB |
| `38` | CLIPLoader | `qwen3vl_32b_minimax_h3_int8_convrot.safetensors` | `L:/AI/models/text_encoders/` | 15.69 GB |
| `36` | VAELoader (video) | `minimax_h3_video_vae_int8_convrot.safetensors` | `L:/AI/models/vae/` | 3.17 GB |
| `37` | VAELoader (audio) | `minimax_h3_audio_vae_fp32.safetensors` | `L:/AI/models/vae/` | 605 MB |
| `53` | LoraLoaderModelOnly | `H3\minimax_h3_dmad_full_dareties_v4_step600_comfy_fro.safetensors`（strength 0.75） | `L:/AI/models/loras/` | 957 MB |
| `400` | LoraLoaderModelOnly | `H3\MysticXXX_MMH3-V1.safetensors`（strength 0.4） | `L:/AI/models/loras/` | 155 MB |
| `397` | SelfLiftH3Sampler | `h3_upscaler_lms_v0.1.safetensors` | `L:/AI/models/latent_upscale_models/` | — |
| `329` | ModelPreviewOverrideKJ | `taeh3_full.safetensors` | `L:/AI/models/vae_approx/` | — |

**权重踩坑**：绝对不要用 `minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors`（云端原版权重，本机没有）、Cobijada 系列（旧 skill 依赖，已失效），也不要用 `local-nvfp4` / `nvfp4` 编码器（报维度错）。唯一验证通过的配对是上表 `SingularityV3 + qwen3vl_32b...int8_convrot`。

---

## 3. 核心技术链路与 API 图结构

`templates/api_graph.json` 是从此前 RunningHub 云端成片的 `comment` 元数据标签里提取的 **34 节点可执行 ComfyUI API 图**，仅作结构骨架，运行时由 `batch_clean.py` 注入本机权重、提示词和参考图。

### 关键节点映射表（ID 固定，改图时务必对照）

| ID | class_type | 作用 / 运行时注入 |
|---|---|---|
| `192` | UNETLoader | 主权重 → 注入 `SingularityV3` |
| `38` | CLIPLoader | 文本编码器 → 注入 `qwen3vl_32b...int8_convrot`（type=minimax） |
| `36` / `37` | VAELoader | 视频 VAE / 音频 VAE |
| `53` / `400` | LoraLoaderModelOnly | DMAD LoRA (0.75) + Mystic LoRA (0.4) |
| `51` | LoadImage | **人物正脸近景首帧** → uuid 上传名动态注入 |
| `49` | LoadImage | **店铺实景参考图** → uuid 上传名动态注入 |
| `263` | Text | **提示词全文** → 动态注入 |
| `265` | MiniMaxH3ReferenceToVideo | 参考图生视频核心节点，`ref_image_size="match"`；删除 `ref_videos/ref_audios` 占位输入 |
| `259` | PrimitiveFloat | 视频秒数：短测 `5.0` / 全量 `10.0` |
| `252` | ResolutionSelector | `9:16 (Portrait)`，megapixels 短测 `0.3` / 全量 `1.0`，multiple=32 → 原生 768×1344 |
| `250` | ComfyMathExpression | 帧数 `max(5, round(a * 24)) + (5 - (max(5, round(a * 24)) % 17)) % 17` → 10 秒 243 帧 |
| `261` | BasicScheduler | `simple` / denoise 1.0 / **steps=6**（短测同 6） |
| `255` | KSamplerSelect | `euler` |
| `397` | SelfLiftH3Sampler | **低分辨率 3 步 + 高分辨率 3 步**两段采样；`transition_step=3`、`cfg=1.0`、`lowres_scale=0.6`、`seed` 动态注入 |
| `333` | MiniMaxH3SigmaShift | `shift_video=12.0`、`shift_audio=3.0` |
| `331` / `332` / `401` | ModelAttentionBackend / BlockSparseAttention / MiniMaxChunkFeedForward | comfy kitchen attention、sol-attn、chunks=2 |
| `328` | ConditioningZeroOut | **负面条件为空（没有字幕开关）**——这是字幕必须靠提示词规避的根因 |
| `364` | VHS_VideoCombine | `video/h264-mp4`、`crf=19`、`yuv420p`、`filename_prefix="yz_clean/<name>"` 动态注入 |
| `14, 15, 48, 27` | LoadAudio ×3 / VHS_LoadVideo ×1 | **云端占位空节点，本地必须删除**，否则校验报错 |

### 为什么 6 步比 12 步更优

SelfLift 6 步（低清 3 + 高清 3）实测 372–378 秒/条，12 步约 688 秒且本机 16GB 显存跑到 2 分 41 秒时崩溃断连（`WinError 10054`）；6 步提速 47%，人物五官、刺绣纹理、珍珠盘扣与店铺细节无明显降级。

---

## 4. 完整提示词（逐字全文）

### 4.1 定稿模板 `templates/prompt_shopname.txt`（默认在用）

注意：**店铺名「席云家·简奢」在提示词里用引号是允许的**（它要求的是门头固定招牌，不是台词）；禁止的是 `beats` 里出现引号逐字台词。

```
制作一条10秒真人商业宣传短视频，9:16竖屏，使用输入图片作为唯一人物和场景参考。

严格保持图片中席云本人的面部五官、发型、身材比例、{outfit}完全一致，不换脸不变装。保持{shop}的真实环境，不改变人物身份和店铺装修。

【店铺实景招牌：必须保留】
画面上方店铺门头与背景中原有的金色发光品牌招牌「席云家·简奢」必须自然、清晰地可见，像真实店铺里的固定灯箱一样融入店内灯光与装修（与店铺参考图一致）。这是店铺实景的一部分，不是后期叠加的字幕。

【除店铺固定招牌外，严禁任何字幕和文字】
这是一条纯画面口播素材，供后期自行加台词字幕。全程画面干净：严禁渲染任何台词字幕、对白字幕、金色倒计时大字、倒计时数字、标题、标语、贴纸、水印或乱码字符。即使人物在说话，也绝对不要在画面上显示说话内容的文字。唯一允许出现的文字是店铺门头固定的「席云家·简奢」品牌招牌。

【镜头与构图·最高优先级】
全程固定机位，中近景半身特写（腰部以上）。席云始终位于画面中央，人物位置、大小、景别保持稳定不变。严禁人物走近、走远、走动或转身，严禁出现全身远景，严禁镜头推进、拉远、跟随或移动。

【仪态与手势·只写正向姿势】
全程姿态端庄，以微笑、眼神和面部表情为主要表现。双手始终自然垂放于身体两侧，不抬到胸前，不与躯干前方接触。全片手势仅有两种：①单手在肩旁向镜头轻轻挥手打招呼；②单手臂自然前伸、掌心向上向店铺方向做邀请手势。除此之外不做任何其他手部动作。

【0—2.5秒：音乐前奏】
保持中近景固定机位，席云在明亮的女装店内，面带微笑自然站立，双手自然垂放身体两侧，背景是整齐陈列的新款服装，上方店铺固定品牌招牌清晰可见。
背景音乐立即响起，欢快的新年流行电子舞曲，融合喜庆中国风打击乐、现代电子鼓点、轻快贝斯和明亮合成器旋律，约120—125 BPM，有明显节奏感，伴随清脆的鼓点开场。此段不出现任何台词字幕或倒计时文字。

【2.5—5秒：老板娘问候】
保持中近景固定机位，席云带着亲切笑容单手在肩旁向镜头轻轻挥手打招呼，另一只手始终自然垂放身体两侧，{beat2}，画面不显示台词字幕。

【5—8秒：新款推荐】
保持中近景固定机位，席云保持端庄站姿，双手自然垂放身体两侧，仅以微笑、眼神和轻微的头部姿态与镜头交流，{beat3}，画面不显示台词字幕。

【8—10秒：邀请到店】
保持中近景固定机位，音乐进入欢快高潮，席云单手臂自然前伸、掌心向上向店铺方向做出优雅邀请手势，露出灿烂亲切的笑容，另一只手自然垂放身体两侧，{beat4}，画面不显示台词字幕。

【声音要求】
使用自然、清亮、亲切的女性普通话，尽量参考输入音色，口型与说话准确同步，声音有感染力，不能像机械播音。背景音乐必须贯穿全片，不能只有环境音；音乐与人物动作踩点，人声清晰突出，背景音乐音量适当降低。

【摄影要求】
9:16竖屏，10秒。真实真人商业广告质感，店铺明亮，服装细节清晰，人物面部五官稳定不变形，店铺门头金色招牌自然融入环境，画面无叠字字幕。

【严格限制】
人物面部不能变化，服装款式与穿着状态全程一致，人物姿态端庄，不能出现人物分身、肢体畸形和多余手指。
口语中提到的倒计时数字必须是{days}。
除店铺门头固定品牌招牌外，任何时刻都不得在画面上生成台词字幕或其他文字，不得出现乱码字符。
保持真实店铺环境与固定中近景机位，不要突然切换场景或景别。

最终效果：像老板娘亲自拍摄的一条干净的新年倒计时口播素材，店铺门头品牌招牌自然可见，无台词字幕包装，方便后期自行添加字幕与营销元素。
```

### 4.2 去油实验模板 `templates/prompt_mat.txt`（已写入，**尚未 GPU 实测验证**）

与定稿版的完整差异如下，其余段落逐字相同：

1. 在「【除店铺固定招牌外，严禁任何字幕和文字】」之后插入高优先级段：

```
【清透哑光质感·去油（高优先级）】
整体画面清透、柔和、哑光、干净，像自然柔光下的高清实拍：人物皮肤呈自然哑光质感，保留真实细腻纹理，不反光、不出油光、不磨皮成塑料蜡像，面部高光柔和克制；妆容清透淡雅，唇色自然红润哑光，不涂亮面唇釉或油润高光；服装面料呈真实丝线与珠光哑光质感，不要缎面反光、不要塑料亮面、不要过饱和发亮；整体低饱和、低对比、中间调柔和，不要浓艳调色、不要强高光斑与硬阴影。仅店铺门头固定灯箱允许发光，人物与服装不得出现反光高光。
```

2. 「【8—10秒：邀请到店】」中：`露出灿烂亲切的笑容` → `露出温和亲切的微笑、不夸张露齿`
3. 「【摄影要求】」中：`店铺明亮，服装细节清晰` → `店铺光线柔和均匀，服装丝线细节清晰自然`

调用方式：`--prompt "$SK/templates/prompt_mat.txt" --steps 8 --transition 4`。**该模板 + 8 步组合尚未实测，未经短测验收不要设为默认。**

### 4.3 描述式口播要点写法规范

| ✅ 正确（描述式要点，不带引号） | ❌ 错误（触发烧录字幕 / 触发扯衣 / 串数字） |
|---|---|
| `用热情亲切的口语像和老顾客打招呼一样问候大家，并提到离过年只剩 {days} 天` | `她说：「姐妹们，还有37天就过年啦！」` |
| `用真实老板娘热情的口语介绍这件新中式重工刺绣上身显白又出彩` | `<d>[Chinese] 新中式重工刺绣显白又出彩</d>` |
| `用口语热情邀请本地姐妹到蓝宇三楼席云家简奢慢慢挑、试穿新年新衣` | `轻轻整理衣襟，展示珍珠盘扣` / `严禁拉扯衣襟` |

`validate_beats()` 自动拦截 `「`、`」`、`"`、`“`、`”`、`<d>`、`</d>`、`字幕文本`、`画面出现`，且要求 `beats` 恰好 3 条。

### 4.4 占位符全表

| 占位符 | 来源 | 说明 |
|---|---|---|
| `{days}` | `item["days"]` | 全片统一（金色大字、字幕、口播），历史曾出现主题 47 天但台词 49 天的串号事故 |
| `{outfit}` | `item["outfit"]` | 必须与首帧实穿逐项一致（颜色、领型、盘扣、耳环） |
| `{shop}` | `item["shop_desc"]` 或默认 | 店铺环境描述 |
| `{beat2}` / `{beat3}` / `{beat4}` | `item["beats"][0..2]` | 依次对应问候(含天数) / 推荐 / 邀请到店，已替换 `{days}` |

---

## 5. 排期 JSON 规范与完整示例

`templates/schedule.example.json` 全文：

```json
{
  "notes": "无字幕批量排期示例。每项 = 一条10秒1080x1920净画面。beat2/beat3/beat4 必须是描述式口播要点，严禁带引号逐字台词或 <d> 标签，否则 H3 会把台词烧成字幕。可用占位符 {days}。",
  "defaults": {
    "shop": "G:/席云家简奢 新年宣传/图片/店铺形象 (1).png",
    "steps": 6,
    "transition_step": 3,
    "seed_base": 37000000
  },
  "items": [
    {
      "name": "Day37_形象12",
      "days": 37,
      "first": "G:/席云家简奢 新年宣传/图片/席云形象 (12).png",
      "crop": "545:941:0:0",
      "outfit": "粉彩渐变新中式刺绣立领马甲、珍珠盘扣、珍珠花朵耳环",
      "shop_desc": "席云家简奢店铺明亮整洁的真实现场",
      "beats": [
        "用热情亲切的口语像和老顾客打招呼一样问候大家，并提到离过年只剩 {days} 天",
        "用真实老板娘热情的口语介绍这件新中式重工刺绣上身显白又出彩",
        "用口语热情邀请本地姐妹到蓝宇三楼席云家简奢慢慢挑、试穿新年新衣"
      ],
      "seed": 37000041
    },
    {
      "name": "Day36_红衣新中式",
      "days": 36,
      "first": "N:/workbuddy/2026-12-16-15-42-41/倒数视频/real_frames/day05_real.png",
      "outfit": "红色新中式刺绣服装及配套配饰（与首帧一致）",
      "shop_desc": "席云家简奢店铺明亮整洁的真实现场",
      "beats": [
        "用热情亲切的口语像和老顾客打招呼一样问候大家，并提到离过年只剩 {days} 天",
        "用真实老板娘热情的口语介绍在新年穿红色新中式显气色又喜庆",
        "用口语热情邀请本地姐妹到蓝宇三楼席云家简奢慢慢挑、试穿新年新衣"
      ],
      "seed": 37000036
    }
  ]
}
```

**字段说明**：`crop` 为 ffmpeg `crop=w:h:x:y` 参数，用于从多视图/拼图中裁出正脸近景（形象12 是四视图，取左侧 `545:941:0:0`）；无 `crop` 则直接等比放大裁边到 768×1344。`seed` 缺省为 `seed_base + 条目序号`（短测序号恒为 0）。**最终手势定稿用的 seed 是 `37000107`**，换 seed 会影响手势与画质波动，新条建议先短测再全量。

---

## 6. 批量引擎 `scripts/batch_clean.py` 全解析

完整源码见**附录 A**。核心设计：

| 步骤 | 实现 | 目的 |
|---|---|---|
| 参数解析 | `--schedule` `--out` `--only` `--test` `--dry-run` `--no-wait` `--overwrite` `--steps` `--transition` `--comfy` `--graph` `--prompt` `--logo` `--no-logo` `--logo-width` `--logo-y` | 支持干跑、短测、补跑、调步数、换提示词 |
| 防回归 | `validate_beats()` | 拦截引号/`<d>`，从源头杜绝字幕 |
| 图片预处理 | `prep_image()`：可选 crop → `scale=768:1344:force_original_aspect_ratio=increase:flags=lanczos,crop=768:1344` | 不变形对齐 4:7 原生分辨率 |
| 上传 | `upload()`：POST `/upload/image`，uuid 前 8 位文件名 | 绕开 ComfyUI `LoadImage` 同名缓存导致换首帧不生效 |
| 构图 | `build_graph()`：注入权重/提示词/seed/秒数/megapixels/steps/transition_step，删除 `14/15/48/27` 与 4 个占位输入 | 适配本机节点 |
| 校验 | `verify_classes()` 比对 `/object_info`；`wait_queue()` 轮询 `/queue` 最多 1800s | 不抢占 GPU、提前发现缺节点 |
| 提交 | `submit_and_wait()`：POST `/prompt` → 轮询 `/history/<pid>`，检测 `execution_error`，取 `gifs/videos` 的 `fullpath` | 稳拿原生输出 |
| 后处理 | `finish()`：`ffmpeg` 等比放大 1080×1920 + crf18 + `+faststart`，抽 0.5/3.5/6.5/9.0s 四帧拼质检图 | 发布规格 + 视觉验收 |
| 日志 | `<输出目录>/batch_log.jsonl` 逐条记录耗时/规格/成功失败 | 断点补跑与复盘 |

输出目录结构：`<name>_1080x1920.mp4`（成片）、`raw/<name>_raw.mp4`（原生 768×1344）、`qc/<name>_qc.png`（四帧拼图）、`batch_log.jsonl`。

断点补跑：`--only 1,3` 或 `--only Day37_形象12 --overwrite`。已存在成片默认跳过。

---

## 7. 后处理与画质控制

### 放大（必做，不变形）

```
-vf "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"
-c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a copy -movflags +faststart
```
原生 768×1344（4:7）与 9:16 差约 1.6%，硬 `scale=1080:1920` 会把人物压变形。

### 去油调色（CPU，实测有效，缓解而非根治）

```
-vf "eq=saturation=0.85:contrast=0.92:brightness=0.015:gamma=0.97,colorbalance=rs=-0.02:gs=0.0:bs=0.02,noise=alls=2:allf=t"
```
实测脸部饱和 0.378→0.269、对比 65.5→60.7，观感更清透；救不回已生成的油光分布与蜡像肤质，根治须靠 `prompt_mat.txt` + 8 步（待实测）。

### 明确否决的方案（不要再用）

- **后期贴片 logo**：用户评价「太差、生硬」，要求店名像截图里那样自然融入店铺灯带。已固化 `--logo` 默认空（`DEF_LOGO=""`），`assets/brand_logo.png` 与 `scripts/make_brand_logo.py` 仅留兜底。
- **AI 超分（SeedVR2 / 超分模型）**：同显示尺寸肉眼无差、文件涨 6 倍，且生成端形变救不回来。
- **TELA 做 H3 生成端**：见第 9 节实测。

### 旧版带字幕 / 卷轴结尾卡（仅用户明确要求才启用）

```
ffmpeg -i <发布版>.mp4 -loop 1 -t 2.6 -i <skill>/assets/end_overlay.png \
  -filter_complex "[1:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1[ov];[0:v][ov]overlay=0:0:enable='gte(t,7.5)'[v]" \
  -map "[v]" -map 0:a -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a copy -t 10.125 <成片>.mp4
```
旧脚本 `batch_countdown.py` / `yz_engine.py` 依赖已失效的 Cobijada 权重，**不要直接复用**。

---

## 8. 五条硬约束与全部踩坑实录

### 约束 ① 无台词字幕 + 顶部实景店招（2026-12-29）

- **根因**：工作流 `328 ConditioningZeroOut` 负面条件为空，没有字幕开关；只要出现带引号逐字台词或 `<d>` 标签，H3 就把口播烧成字幕。
- **只删金色倒计时大字 + 写「禁止字幕」无效**（v3 实测仍有台词字幕）。
- **解法**：`beats` 改不带引号的描述式要点 + 单列「店铺实景招牌：必须保留」段 + `店铺形象 (1).png` 双参考图；实测顶部「席云家·简奢」自然落在灯带上、底部零字幕。
- **权衡**：口播措辞略叙述化，大意准（天数/卖点/蓝宇三楼）但不逐字锁定。

### 约束 ② 固定机位中近景

H3 在人物由远及近时远景小脸必崩。必写「全程固定机位，中近景半身特写（腰部以上）……严禁走近走远/全身远景/镜头推拉」，禁 gimbal push-in / walks toward camera。

### 约束 ③ 首帧服装与 `outfit` 逐项一致

首帧粉彩马甲而提示词写红衣会触发长交叉溶解、出现双重脸。排期 `outfit` 必须逐项对应实穿（颜色/领型/盘扣/耳环）。

### 约束 ④ 等比放大

见第 7 节。

### 约束 ⑤ 手势只写正向姿势（2026-12-30）

- **根因**：首帧 `xiyun12_first.png` 裁自四视图左侧头肩特写，**没有手**，H3 自行补手部动作。
- 写「指刺绣／展示盘扣／轻轻整理衣襟」→ 诱发双手向两侧扯开马甲、露内搭；
- 写「严禁拉扯、扯开、掰开衣襟、露出内搭」等**负面动作词反而激活手碰衣服**，短测 0.5s 仍捏着衣襟；
- **定稿**：全片只写「双手始终自然垂放于身体两侧，不抬到胸前」，仅允许「单手肩旁轻挥手」「单手臂前伸掌心向上邀请」，**全片提示词不出现「衣襟／拉扯／内搭／整理」任何一字**，换 seed `37000107`；
- **验收**：短测看 0.5s / 3.5s；全片密集抽 0.5 / 1.5 / 2.5 / 3.5 / 5.5 / 6.5 / 8.5 / 9.0s 共 8 帧核手。

### 其他踩坑清单

| 现象 | 原因 | 处置 |
|---|---|---|
| 本地节点校验报错 | 云端子图含 3 个 `LoadAudio(audio="None")` 和空 `VHS_LoadVideo` | 删除 `14/15/48/27` 及 `265` 的 `ref_videos/ref_audios` |
| 换首帧不生效 | ComfyUI `LoadImage` 同名缓存 | `/upload/image` + uuid 文件名 |
| 权重维度错 | 换 nvfp4 / local-nvfp4 编码器 | 只用 SingularityV3 + `qwen3vl_32b...int8_convrot` |
| 12 步渲染中断 `WinError 10054` | 16GB 显存不足 | 固定 6 步 / transition 3；重启 ComfyUI |
| 后台任务中断 | 进程被杀 | 查 `raw/` 已有文件，`--only` 补跑 |
| ComfyUI 进程消失 | 崩溃 / 被关 | 按第 2 节命令重启，查 `user/comfyui_8200.log` |
| 队列被用户任务占用 | 同一 GPU | `batch_clean.py` 默认等待，不要并行 |

---

## 9. 全部实测数据（无保留）

### 9.1 本地四版演进（同 37 天、同形象12 系列）

| 版本 | 耗时 | 采样 | 字幕 / 文字 | 全帧锐度* | 人物区锐度* | 口播 |
|---|---|---|---|---|---|---|
| v1 红衣 | 688.5s (11.5分) | 12步 / 过渡6 | 金色大字 + 台词字幕 + 卷轴卡 | 3432 | 1426 | 逐字准确，数字全 37 |
| v2 形象12 | 366.4s (6.1分) | 6步 / 过渡3 | 金色大字 + 台词字幕 + 店招金字 | 2522 | 1106 | 逐字准确，数字全 37 |
| v3 仅去大字 | 384.4s (6.4分) | 6步 / 过渡3 | 无大字，**仍有台词字幕 + 店招** | 2928 | 1089 | 逐字准确 |
| v4 彻底无字幕 | 372.3s (6.2分) | 6步 / 过渡3 | **零字幕、零文字** | 1098 | 1028 | 大意准、措辞略叙述化 |
| 定稿手势版 | 378.3s (6.3分) | 6步 / 过渡3 | **零台词字幕 + 实景店招 + 零扯衣** | — | — | 37 天 / 刺绣 / 蓝宇三楼准确 |

\* 拉普拉斯方差，1.5/3.5/6.5/9.0s 四帧均值；「人物区」裁掉顶部店招与底部字幕。四版均 1080×1920 / 243 帧 / 10.125s / AAC / 13.2–18.7 MB / 10.3–14.6 Mbps。全帧锐度差异主要来自白色字幕边缘，人物区四版相差不到 7%。

### 9.2 RunningHub 云端 5 条 vs 本地（基准片：`G:/席云家简奢 新年宣传/YZ_H3__00001_*`）

云端为 768×1376 / 10.125s / 24fps / 4–6MB，`AIGC` 含 `RH_` 标识，内嵌 34 节点图用原版 `minimax_h3_hybrid_fl2va_ref2va_b25-49-int8` + 12 步 / 过渡 6，云端耗时约 3 分钟多。

| 维度 | 云端 5 条 | 本地 12 步 v1 | 本地定稿 6 步 |
|---|---|---|---|
| 人物区锐度 | 2463–3172 | 2784（同级） | ~1640（低 35–48%） |
| 镜头/人物 | 走动、转身、全身远景、景别跳变 | 固定中近景 | 固定中近景，全程稳 |
| 字幕/店招 | 5 条全带烧录台词字幕，店招时有时无 | 带字幕 + 店招 | **零台词字幕 + 实景店招** |
| 数字准确 | 主题 47 天、口播 49 天串号 | 37 准确 | 37 准确 |

**结论**：纯细节锐度云端并不优于本地 12 步；云端快是靠更强 GPU，不是模型/提示词更优；综合可发布性本地定稿明显更好。

### 9.3 TELA 原生内核同配方对照（本机 `tela.exe`，已否决）

同 SingularityV3 权重 + 同定稿提示词 + 同双参考图 + 768×1344 / 6 步 Ref2VA：

| 链路 | 实测 | 折算每输出秒 | 10 秒推算 |
|---|---|---|---|
| 本地 ComfyUI SelfLift 6 步 | 378.3s / 10.125s | **37.4 s** | 6.3 分钟（实测） |
| TELA 原生内核 | 156.3s / 3.04s（73 帧） | **51.1 s** | 约 8.5–9 分钟 |

TELA 日志：`DiT 110.3s + encode 1.3s + decode 14.0s + other 29.6s`，峰值 14.33 GiB，`streamed_blocks 24/50`、`cuda_graph=OFF`。**效果退步**：凭空长出米白长袖内搭、袖口变形、手势像展示袖子，破坏首帧无袖马甲身份；店招与零字幕保持 OK。TELA 优势仅在 SeedVR2 超分（12-17 已验证），不在 H3 生成端。

### 9.4 画面「发油」量化诊断（2026-12-30）

360×640 抽帧，脸部区域（x125–235, y140–280）：

| 样本 | 亮度 | 对比度 | 肤色饱和度 |
|---|---|---|---|
| 首帧原图（席云形象12） | 187.4 | 48.2 | 0.291 |
| 本地定稿成品 | 112.3 | **65.5 (+36%)** | **0.378 (+30%)** |
| TELA 片 | 103.4 | 65.5 | **0.400 (+37%)** |
| 本地定稿 + 去油调色 | 114.8 | 60.7 | 0.269 |

**根因**：H3 把对比度与饱和度同时拉高，叠加 6 步低采样 + int8 视频 VAE 的磨皮蜡像感；首帧白底柔光与店铺强灯带/大理石反光冲突、「店铺明亮/金色发光/灿烂露齿笑」措辞均为诱因。放大环节（lanczos + crf18）已排除。

---

## 10. 质检清单（每条必须逐项打勾）

- [ ] `ffprobe`：1080×1920 / 24fps / 243 帧 / 10.125s / H.264 + AAC
- [ ] `qc/<name>_qc.png`（0.5 / 3.5 / 6.5 / 9.0s）：**除顶部实景「席云家·简奢」外全片零台词字幕、零大字、零数字**
- [ ] 顶部店名全程清晰稳定、无错字变形、自然融入灯带
- [ ] 密集抽 8 帧（0.5/1.5/2.5/3.5/5.5/6.5/8.5/9.0s）：**双手自然垂放，仅肩旁轻挥手 / 掌心向上邀请，零扯衣、零捏衣襟、衣服平整扣合**
- [ ] 人物五官、发型、粉彩刺绣马甲、珍珠盘扣、珍珠花朵耳环与首帧全程一致，无崩脸、无双重脸溶解、无多指
- [ ] 固定中近景，无走近/走远/全身远景/景别跳变
- [ ] 音频转录（`AudioTranscribe`）核对应含 `{days}`、卖点、蓝宇三楼席云家简奢，无串号
- [ ] 观感清透度：若偏油，套第 7 节去油调色；若要根治，等 GPU 空闲后按 `prompt_mat.txt` + 8 步短测验证
- [ ] 交付后按用户要求清理过程文件（raw / 短测 / 质检拼图 / 中间脚本），只保留最终成品

---

## 11. 未验证项、已知权衡与边界

1. **`prompt_mat.txt` + 8 步 / transition 4 尚未 GPU 实测**：因 2026-12-30 08:11 后 GPU 被用户另一 TELA 任务占满（100% / 14.6 GiB），按串行原则未抢占。下次 GPU 空闲时先用 `--test --only 1` 验「清爽且不回退手势/店招/零字幕」，通过再切默认。
2. **精确台词 vs 零字幕不可兼得**：描述式要点保证画面纯净，但口播措辞略叙述化；若需逐字精确台词，只能用净画面后期替换配音。
3. **6 步是当前 16GB 机器的稳定上限**：12 步必崩，不要再试。
4. **TELA 否决结论基于本机 5060Ti 16GB + 当前 `tela.exe` 版本**，换更强 GPU 或 TELA 版本应重测。
5. **H3 手部动作偶发模糊、不同 seed 有亮度波动**：属模型固有噪声，密集抽帧发现即换 seed 重跑。
6. **店招金字由 H3 生成，存在极小概率掉字/错字**：质检必须逐帧确认；若极端情况失败，才启用 `--logo assets/brand_logo.png` 兜底并向用户说明。

---

## 附录 A：`scripts/batch_clean.py` 完整源码

```python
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
```

## 附录 B：交接包文件索引

| 文件 | 说明 |
|---|---|
| `SKILL.md` | WorkBuddy 技能说明（含硬约束、流程、常见坑） |
| `HANDOFF.md` | 本文档（全量交接，自包含） |
| `scripts/batch_clean.py` | 核心批量引擎（附录 A 原文） |
| `scripts/make_brand_logo.py` | 官方 logo 抠透明底（仅兜底用） |
| `scripts/make_end_card.py` | 旧版卷轴结尾卡生成（仅旧版附录用） |
| `scripts/batch_countdown.py` / `yz_engine.py` | 旧版脚本，依赖失效权重，**勿直接复用** |
| `templates/api_graph.json` | 34 节点可执行 API 图骨架 |
| `templates/prompt_shopname.txt` | 定稿提示词（实景店招 + 零台词字幕 + 正向手势） |
| `templates/prompt_mat.txt` | 去油实验提示词（待 GPU 验证） |
| `templates/prompt_nosub.txt` | 早期彻底无字模板（无店名，已被 shopname 取代） |
| `templates/schedule.example.json` | 排期示例（2 条：形象12 37天 + 红衣 36天） |
| `assets/brand_logo.png` | 「席云家·简奢」透明店名（贴片兜底，默认不用） |
| `assets/end_overlay.png` | 旧版卷轴结尾卡（默认不用） |

## 附录 C：常用检查命令

```bash
# 查队列（提交前必做）
curl -s --max-time 5 "http://127.0.0.1:8200/queue"

# 查显存
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader

# 查本机权重/节点是否齐全
curl -s "http://127.0.0.1:8200/object_info" | python -c "import sys,json; d=json.load(sys.stdin); print(len(d))"

# 核对成片规格
ffprobe -v error -show_entries stream=width,height,nb_frames,codec_name -show_entries format=duration,size -of default=nw=1 <成片>.mp4

# 单帧抽帧质检
ffmpeg -v error -y -ss 3.5 -i <成片>.mp4 -frames:v 1 -vf "scale=360:640" frame.png
```
