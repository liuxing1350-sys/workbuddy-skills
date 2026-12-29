---
name: xiyunjia-newyear-countdown
description: |
  为「席云家·简奢」女装品牌批量生产新年倒计时竖屏口播短视频（真人出镜、每天不同服装与口播要点）。
  默认交付**无台词字幕 + 店铺实景金字招牌**：1080×1920 干净画面 + 音轨，不烧录任何
  台词字幕/倒计时大字/结尾卡，但画面上方店铺门头自然保留「席云家·简奢」金色实景招牌，
  让观众知道店名；由用户后期自行加台词字幕包装。链路：真人近景首帧 + 店铺参考图 →
  本地 ComfyUI(8200) YZ金鱼 v2（MiniMax H3 / SingularityV3）一次出片 → 等比 increase+crop
  放大 1080×1920 → 四帧质检。
  串行批处理、自动等队列空闲、可续跑补条。仅当用户明确要求时才走旧版带字幕/卷轴结尾卡流程。
  触发词：新年倒计时视频、倒数视频、距离过年还有X天、席云家简奢、批量净画面、每天一条口播、
  同城引流视频、真人出镜口播、H3倒计时、无字幕口播。
agent_created: true
---

# 席云家·简奢 新年倒计时视频流水线（无字幕净画面标准版）

> 本版为 2026-12-29 实测蒸馏结果：`Day37_形象12_彻底无字幕_1080x1920.mp4` 四帧零文字、人物服装稳定；
> 6 步提速全片约 372 秒/条。旧版带字幕流程已降级至文末附录。

## 核心配方（照抄即可，勿凭印象改动）

| 环节 | 定稿参数 |
|---|---|
| 基础 API 图 | `templates/api_graph.json`（从云端成片 comment 标签提取的 34 节点可执行图） |
| 提示词模板 | `templates/prompt_shopname.txt`（描述式口播要点 + 要求店铺固定金色招牌，禁引号台词） |
| 批量脚本 | `scripts/batch_clean.py`（读排期 JSON，串行出片+放大+抽帧+日志） |
| UNET | `Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors` |
| CLIP | `qwen3vl_32b_minimax_h3_int8_convrot.safetensors` |
| LoRA | `H3\minimax_h3_dmad_full_dareties_v4_step600_comfy_fro.safetensors` + `H3\MysticXXX_MMH3-V1.safetensors` |
| 采样 | `BasicScheduler.steps=6` + `SelfLiftH3Sampler.transition_step=3`，10 秒 / 243 帧 / 1.0 MP |
| 参考图 | 人物正脸近景 `xiyun12_first.png` 类 768×1344 + 店铺形象(1) 768×1344，uuid 文件名上传 |
| 放大 | `scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920` |
| 品牌店名 | 由 H3 依店铺参考图与提示词自然生成顶部实景金字招牌（**用户明确否决后期贴片 logo**，效果生硬）；`--logo` 仅留作极端情况兜底 |
| 交付 | 1080×1920 / 24fps / 10.125s / AAC，**无台词字幕、无结尾卡、不做 AI 超分，保留店铺实景招牌** |

## 五条硬约束（违反必出废片）

### ① 口播用「描述式要点」，但显式要求店铺实景金字招牌
用户要求：**不要台词字幕，但要让观众看到店铺名称**，且必须是画面里店铺自带的实景招牌，
不要后期贴片 logo（贴片太生硬）。做法：
- 逐字台词（引号 / `<d>`）一律禁止 → 杜绝底部台词字幕；
- 口播写成不带引号的描述式要点 → 不触发字幕；
- 提示词单独开一段「店铺实景招牌：必须保留」，明确要求上方门头金色发光「席云家·简奢」
  融入店内灯光，并配 `店铺形象 (1).png` 双参考图 → 实测 5 秒短测招牌清晰自然、零台词字幕。
**这是无字幕的关键。** 工作流负面条件是 `ConditioningZeroOut`（空），没有字幕开关；
只要提示词里出现 `「……」`、`"..."` 或 `<d>[Chinese] ...</d>`，H3 就会把口播文字烧到画面上。
写「禁止字幕」本身不够——必须把台词改写成不带引号的口播描述：
- ✅「用热情亲切的口语像和老顾客打招呼一样问候大家，并提到离过年只剩 37 天」
- ❌「她说：「姐妹们，还有37天就过年啦！」」

`batch_clean.py` 的 `validate_beats()` 会自动拦截引号与 `<d>` 标签，防止回归。
代价：口播措辞不逐字锁定，大意准确（天数/卖点/地址）但更口语化；若要精确台词+干净画面，用净画面后期替换配音。

### ② 提示词锁死「固定机位中近景」
H3 在人物由远及近时远景小脸必崩。必须写「全程固定机位，中近景半身特写（腰部以上），
人物位置大小景别稳定，严禁走近走远/全身远景/镜头推拉」，不能写 gimbal push-in / walks toward camera。

### ③ 首帧服装必须与提示词服装描述一致
若首帧是粉彩马甲、提示词写红衣，H3 首帧锁定会做长交叉溶解，出现双重脸。
排期里 `outfit` 字段必须逐项对应首帧实穿（含颜色、领型、盘扣、耳环）。

### ④ 放大到 1080×1920 用等比 increase + crop
原生出片 768×1344（4:7）与目标 9:16 差约 1.6%，硬 `scale=1080:1920` 会把人物压变形。

### ⑤ 手势只写正向姿势，绝不罗列负面动作词（2026-12-30 实测）
用户明确否决「把衣服扯开／捏衣襟」等不雅动作。首帧为头肩特写（无手）时，H3 会自行补手部动作：
- 写「指刺绣／展示珍珠盘扣／整理衣襟」→ 诱发双手向两侧扯开马甲、露出内搭；
- 写「严禁拉扯、扯开、掰开衣襟、露出内搭」等**负面词反而激活手碰衣服画面**，实测 0.5s 帧仍捏着衣襟；
- **定稿做法**：只写正向姿势——「双手始终自然垂放于身体两侧，不抬到胸前」，手势仅允许「单手在肩旁轻挥手打招呼」「单手臂自然前伸掌心向上邀请」，全片提示词不出现「衣襟／拉扯／内搭／整理」等词；
- 5 秒短测必须看 0.5s 与 3.5s 两帧手部，全片出片后再密集抽 0.5/1.5/2.5/3.5/5.5/6.5/8.5/9.0s 复核。

## 环境（本机路径）

- ComfyUI：`N:/ComfyUI_portable_TE_v260619/ComfyUI`，API 端口 **8200**（非 8188）
- 模型共享库：`L:/AI/models`，GPU RTX 5060 Ti 16GB
- 真人素材：`G:/席云家简奢 新年宣传/图片`（席云形象 (1)-(13).png、店铺形象 (1)(2).png 等）
- 提交前先查 `http://127.0.0.1:8200/queue`，同一 GPU 任务必须串行；`batch_clean.py` 默认自动等队列空闲
- **TELA 生成端已实测否决（2026-12-30）**：`D:/tela-windows-x86_64/bin/tela.exe` 原生 C++ 内核跑同款 SingularityV3 + 双参考 + 6 步 Ref2VA 为 53.4 s/输出秒（10 秒约 540s），比本地 ComfyUI SelfLift 6 步（37.4 s/输出秒、378s/条）慢约 30%，且会凭空生成长袖内搭、破坏首帧无袖马甲一致性；店招与零字幕虽正常，也不作默认链路。TELA 优势仅在 SeedVR2 超分，不在 H3 生成端。
- Bash PATH 损坏时：`export PATH="/usr/bin:/bin:/c/Windows/System32:/c/Windows:$PATH";`

## 标准批量流程

### Step 1：写排期 JSON
复制 `templates/schedule.example.json` 为本次排期。每项字段：

| 字段 | 说明 |
|---|---|
| `name` | 输出文件名前缀，如 `Day37_形象12` |
| `days` | 倒计时天数（口播中 `{days}` 自动替换，全片统一） |
| `first` | 首帧原图路径（拼图可配 `crop="x:w:h:h"` 先裁正脸近景） |
| `crop` | 可选，ffmpeg crop 参数；无则直接等比裁到 768×1344 |
| `shop` / `shop_desc` | 店铺参考图与描述（默认取 `defaults.shop`） |
| `outfit` | 首帧实穿描述，必须与图一致 |
| `beats` | 恰好 3 条描述式口播要点：问候(含{days}) / 推荐 / 邀请到店，**禁引号** |
| `seed` | 可选；默认 `seed_base + 序号` |

### Step 2：干跑校验（不占 GPU）
```bash
python -u <skill>/scripts/batch_clean.py --schedule <排期.json> --dry-run
```
校验：引号防回归、占位符全替换、本机节点齐全、图结构合法。

### Step 3：首条短测（5 秒 / 0.3MP，约 108 秒）
```bash
python -u <skill>/scripts/batch_clean.py --schedule <排期.json> --out <输出目录> --test --only 1
```
看 `<输出目录>/qc/<name>_test_qc.png`：确认**除顶部品牌店名外零字幕/零文字**、人物与服装稳定，再跑全量。

### Step 4：全量批量（串行，约 6 分钟/条）
```bash
python -u <skill>/scripts/batch_clean.py --schedule <排期.json> --out <输出目录> > batch.log 2>&1
```
- 自动等队列空闲（用户自己提交的任务优先，不抢占）
- 已存在同名的 `_1080x1920.mp4` 会跳过；补跑指定条：`--only 1,3` 或 `--only Day37_形象12`
- 失败条目记录到 `<输出目录>/batch_log.jsonl` 并继续下一条，末尾汇总；重跑失败条用 `--only <条目> --overwrite`
- 输出结构：`<name>_1080x1920.mp4`（成片）、`raw/<name>_raw.mp4`（原生）、`qc/<name>_qc.png`（四帧拼图）

### Step 5：质检与交付
- 看 `qc/<name>_qc.png`（0.5 / 3.5 / 6.5 / 9.0s）：**除顶部「席云家·简奢」店名外，全片无任何台词字幕/文字/数字**、店名全程稳定清晰、无崩脸无双重脸、中近景稳定、服装与店铺一致
- `ffprobe` 核对 1080×1920 / 243 帧 / 10.125s / AAC
- 可选 `AudioTranscribe` 核对口播天数与地址要点
- 用 `present_files` 交付成片与质检图，并明确文件名

## 性能与成本（本机实测）

- 6 步 + transition_step=3：短测 108 秒，全量 372 秒（12 步约 688 秒，提速 47%，画质无明显下降）
- 放大 + 抽帧拼图：约 10 秒/条
- 不要做 AI 超分：同显示尺寸肉眼无差、文件涨 6 倍，且生成端形变救不回来

## 常见坑

- **H3 烧出台词字幕** → 必是提示词里留了引号台词或 `<d>` 标签；用描述式要点重写
- **顶部店名消失** → 提示词缺「店铺实景招牌：必须保留」段或禁字写得太绝对（把店招一起禁掉了）；按 `templates/prompt_shopname.txt` 写「唯一允许出现的文字是店铺门头固定的品牌招牌」，并保留店铺参考图 `店铺形象 (1).png`
- **LoadImage 缓存导致换首帧不生效** → 脚本用 `/upload/image` + uuid 图名绕开
- **本地节点校验报错** → 云端子图含 3 个 `LoadAudio(audio="None")` 和空 `VHS_LoadVideo`；脚本已删除 `14/15/48/27` 及 `265` 的 `ref_videos/ref_audios` 输入
- **权重维度错** → 不要用 local-nvfp4 / nvfp4 编码器，只用上表 SingularityV3 + int8_convrot 组合
- **后台任务中断** → 查 `<输出目录>/raw/` 已有文件，用 `--only` 补缺
- **GPU 被占用** → 等队列为空再提交，不要并行抢算力

## 品牌信息（写死在文案里）

- 品牌名：**席云家 · 简奢**（绝不用"轻奢"）
- 口号：新年穿新衣，漂亮过大年！
- 地址：内蒙古巴彦淖尔市临河区 · 蓝宇大厦三楼
- 调性：新中式 / 重磅桑蚕丝 / 阿拉善羊绒 / 高级感·清冷感·东方美学

---

## 附录：旧版带字幕 / 卷轴结尾卡（仅用户明确要求时）

仅当用户明确说「要字幕」「要结尾卡」时才启用：
- 提示词使用逐字台词与金色倒计时大字；结尾卡用 `assets/end_overlay.png` 淡入 2.6s（7.5s 起播）：
```bash
ffmpeg -i <发布版>.mp4 -loop 1 -t 2.6 -i <skill>/assets/end_overlay.png \
  -filter_complex "[1:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1[ov];[0:v][ov]overlay=0:0:enable='gte(t,7.5)'[v]" \
  -map "[v]" -map 0:a -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a copy -t 10.125 <成片>.mp4
```
旧脚本 `scripts/batch_countdown.py` / `scripts/yz_engine.py` 依赖已失效的 Cobijada 权重，**不要直接复用**，需先换成上述 UNET/CLIP/LoRA。
