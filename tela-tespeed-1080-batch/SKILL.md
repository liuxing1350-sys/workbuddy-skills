---
name: tela-tespeed-1080-batch
description: 用本地 Tela Studio（127.0.0.1:17860）TE-Speed 三件套直出 1080 竖屏（实际 1088×1920）批量生成短视频，或走 ComfyUI 基础片 + ffmpeg 放大锐化 + 踩雪嘎吱音效混音后处理。当用户要"批量跑 Tela 1080 直出""复现新雪踩雪嘎吱 50 条 / ComfyUI 20 条""用 SingularityV3 int8_convrot 出片""给视频混踩雪音效或做 1080×1920 放大锐化"时使用。包含已实测配方、固定人物种子、可执行脚本、TE-Speed 参数透传避坑与禁止嘴前贴片等硬约束。
agent_created: true
---

# Tela TE-Speed 1080 直出与踩雪嘎吱批量生产线

## 用途

可复现地批量生产 9:16 竖屏短视频（2027-01-01 实测 70 条成品：Tela 直出 50 条 + ComfyUI 放大 20 条）。
两条路线共享同一人物设定、种子与踩雪音效后处理，差异只在基础片来源与放大方式。

## 何时使用

- 按固定人设批量跑 Tela 1080 直出（指定 SingularityV3 TurboFusion8s 模型）
- 复现或续跑「新雪踩雪嘎吱」50 条 / ComfyUI 20 条批次
- 合成踩雪嘎吱 WAV 并混入视频，或对 736×1312 基础片做 1080×1920 放大锐化
- 排查 `--spectral` 与 `window-frames` 参数冲突、1088 vs 1080 统计口径问题

## 硬约束（违背即返工）

1. **固定人物种子 `9554`** 贯穿全流程；外貌描述段保持逐字不变，只替换场景、穿搭、动作、配饰。
2. **TE-Speed 三件套必须由 `extra_args` 手动完整透传**：`--te-speed on --spectral speed --window-frames 0`。
   禁止把 `window_mode` 设为 `"off"`——Studio 会自动补 `--window-frames 141`，与 `--spectral` 互斥导致 `FAIL`。
3. **严禁 `[mist]overlay` 嘴前白雾贴片**（用户明确否定，造假感）；呼气只靠提示词自然描述。
   `scripts/post_crunch_snow.py` 顶部 docstring 与 `MIST` 常量是历史残留，复用时确认 `filter_complex` 中不含该操作。
4. **Tela 1080 直出实际输出 1088×1920**（内部对齐），统计与验收一律注明「1088×1920」，不要写成 1080×1920。
5. **ComfyUI UNETLoader 下拉是启动缓存**，删库后仍显示；核对模型用文件名/哈希或 `/system_stats`，不要用下拉列表证明存在。
6. **同 GPU 任务串行**，并行提交不超过 5；批次是否完成以日志 `ALL_DONE` 且 `ok=` 计数为准，不是看是否发出请求。
7. 出片默认不烧录台词字幕、倒计时大字或品牌结尾卡；提示词与 `prompt_neg` 中禁止画面文字（负向词见 `scripts/tela_crunch.py` 的 `NEG`）。

## 开工前置检查

```bash
# 1) Tela 服务（注意端口 17860，非 ComfyUI 的 8200）
curl -s http://127.0.0.1:17860/api/status          # 确认 running: True
curl -s http://127.0.0.1:17860/api/recipes         # 确认 rec_beautyrun_te_1080 存在

# 2) 模型文件（Tela 1080 专用）
ls -l "L:/AI/models/diffusion_models/Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors"

# 3) ComfyUI 路线才查（本机实测端口 8200）
curl -s http://127.0.0.1:8200/queue                 # 非空先等，勿并发提交
```

## 关键参数速查

| 项目 | 值 |
|---|---|
| 固定种子 | `9554` |
| LoRA | `auto_anyflow2`（AnyFlow2 4-step），`lora_strength=1.0` |
| 采样 | `euler` / 4 步（Tela）/ `cfg=1.0` / `shift=12/3` / `spark_mode=on` |
| 模型 | `Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors`，`prefer_role=ref2va` |
| 画幅/时长 | `aspect=custom`、`size=1080x1920`、`mp=0.98`、`seconds=5`；实际 1088×1920 / 5.17 s / 24 fps |
| TE-Speed | `--te-speed on --spectral speed --window-frames 0`（全部走 `extra_args`） |
| 音频 | 踩雪 WAV 32 kHz 立体声；`amix=inputs=2:duration=first:normalize=0`，主音 1.0，副音 0.85 |
| 放大锐化 | `scale=1080:1920:flags=lanczos,unsharp=3:3:0.35:3:3:0,format=yuv420p` |
| 编码 | `libx264 -crf 18 -preset fast`、`aac -b:a 128k -ar 32000`、`-movflags +faststart` |

## 路线 A：Tela 直出 1080 批量（50 条，约 208 s/条）

```bash
python scripts/tela_batch50_1080.py 50 74 1
# 参数：<条数> [起始idx] [输出起始序号]
# 流程：GET /api/recipes → POST /api/generate/video → 轮询 GET /api/task 至 running=False
#       → GET /api/last_result 取 path → make_crunch_audio.py → 混音输出（视频流 copy）
```

产出：`N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920/新雪1080_00001_.mp4` ~ `00050_.mp4`
原始无音效留存：`F:/Temp/tela_1080_raw/`（供重混音用）。

## 路线 B：ComfyUI 基础片 + 后处理放大（20 条）

```bash
# 1) 基础片 736×1312，noise_seed=9554，4 场景轮换
python scripts/gen_crunch_snow.py 20 1

# 2) 放大到 1080×1920 + 锐化 + 踩雪音效
python scripts/post_crunch_snow.py 20 1
```

后处理核心命令（不使用 `[mist]overlay`）：

```bash
ffmpeg -y -v error -i src.mp4 -i audio.wav \
  -filter_complex "[0:v]scale=1080:1920:flags=lanczos,unsharp=3:3:0.35:3:3:0,format=yuv420p[v];[0:a]volume=1.0[a0];[1:a]volume=0.85[c];[a0][c]amix=inputs=2:duration=first:normalize=0[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset fast -crf 18 \
  -c:a aac -b:a 128k -ar 32000 -movflags +faststart dst.mp4
```

踩雪音效单独合成：`python scripts/make_crunch_audio.py <输出.wav> <秒数> <种子>`（32 kHz 立体声，左右脚交替声像）。
路线 B 码率略高（19.67 Mbps vs 17.78 Mbps），画面更干净。

## 换主题 / 换机须知

`scripts/` 内为 2027-01-01 实测原版，含本机硬编码路径，复用前先改常量：

| 脚本 | 需改的常量 |
|---|---|
| `tela_batch50_1080.py` | `REPO`、`DST`、`RAW`、`FF`、`FFPROBE`、`PY`、`CHECKPOINT` |
| `tela_crunch.py` | `BASE`（17860）、`NEG`、`NO_TEXT` |
| `gen_crunch_snow.py` | `HOST`（8200）、`BASE_WF`（基础工作流 JSON）、`UNET`/`CLIP`/`LORA`、`ORIG_CHAR` 人物段、`SCENES` |
| `post_crunch_snow.py` | `SRC`、`DST`、`FF`、`FFPROBE`、`PY`（`MIST` 为残留，勿启用） |
| `make_crunch_audio.py` | 无需改（`SR=32000`，步频约 2.7 步/秒） |

改动配方后先单条验证再跑整批；同一 GPU 上不要并发两条产线。

## 溯源与统计

完整蒸馏原文（含 50/20 条逐类统计快照、陷阱成因、修订历史）：`references/distillation-20270101.md`。
逐条统计 CSV 原件：`N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920/今日视频统计清单.csv`。
