# WorkBuddy AI | 视频生成工作蒸馏（2027-01-01）

> 目的：将 2027 年 1 月 1 日完成的 Tela 50 条 + ComfyUI 20 条雪后踩雪短视频生成全流程提炼，供后续智能体直接复用或审计。所有关键路径、参数、陷阱均已标记。

> **生成时间**：2027-01-02 09:44 GMT+8（基于当天产出回溯）

---

## 目录

1. [生成路线概览](#1-生成路线概览)
2. [Tela 50 条批次核心脚本](#2-tela-50-条批次核心脚本)
3. [ComfyUI 20 条踩雪嘎吱路线](#3-comfyui-20-条踩雪嘎吱路线)
4. [关键参数速查卡](#4-关键参数速查卡)
5. [陷阱与避坑](#5-陷阱与避坑)
6. [给后续智能体的使用说明](#6-给后续智能体的使用说明)
7. [今日统计快照](#7-今日统计快照)
8. [文件已产出](#8-文件已产出)

---

## 1. 生成路线概览

| 路线 | 条数 | 目标分辨率 | 关键配方 | 耗时/条 | 产出路径 |
|---|---|---|---|---|---|
| **Tela 直出 1080 + 指定模型** | 50 | 1088×1920（Tela 对齐后） | `rec_beautyrun_te_1080`：SingularityV3 + int8_convrot，TE-Speed 三件套，固定种子 9554 | 5.17 s（124 帧）+ 后处理 | `N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920/新雪1080_XXXXX_.mp4` |
| **Tela 4步 TE-Speed 极速（9:16）** | — | 736×1312 → 1088×1920 放大 | `rec_beautyrun_te_fast`：无指定模型 | 96 s | 放大后 `UP_96s.mp4` |
| **ComfyUI 放大 + 后处理** | 20 | 1080×1920 | `post_crunch_snow.py`：`scale=lanczos,unsharp` + 踩雪音效混音 | 5.17 s | 踩雪嘎吱 `踩雪嘎吱_XXXXX_.mp4` |

---

## 2. Tela 50 条批次核心脚本

**文件**：`N:/workbuddy ai/spaces/2026_11_28_21-08-24/tela_batch50_1080.py`

### 关键配方 `rec_beautyrun_te_1080`

```json
{
  "aspect": "custom",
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
  "seed": 9554,
  "extra_args": "--te-speed on --spectral speed --window-frames 0",
  "checkpoint": "Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors",
  "prefer_role": "ref2va",
  "size": "1080x1920"
}
```

### 主要流程

1. **读取配方**：`http://127.0.0.1:17860/api/recipes` → 找 `rec_beautyrun_te_1080`
2. **逐条提交**：`POST /api/generate/video`，带 `prompt`、`prompt_neg`、`checkpoint`、`extra_args`、`seed`
3. **轮询任务状态**：`GET /api/task`，等待 `running` 为 `False`
4. **下载原始视频**：`GET /api/last_result` → 拉取 `path`
5. **后处理**（可选）：
   - `make_crunch_audio.py` 生成踩雪嘎吱 WAV
   - `post_crunch_snow.py`：`ffmpeg -i src.mp4 -i audio.wav` → `scale=1080:1920:flags=lanczos,unsharp=3:3:0.35:3:3:0` + `amix`，输出 1080×1920
   - **注意**：用户明确否定“嘴前贴片”，新线已移除 `[mist]overlay` 步骤

### 产出目录

```text
N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920/
- 新雪1080_00001_.mp4 ~ 新雪1080_00050_.mp4    ← 50 条主力成品
- 新雪1080_00001_.miora  ~ 新雪1080_00050_.miora  ← 原始无音效（供混音用）
```

### 批次统计（已完成 50/50）

- 总耗时：约 2.9 小时（18:30 ~ 21:22）
- 平均/最短/最长/条：208.0 s / 197 s / 229 s
- 分辨率：全 1088×1920，帧率 24 fps
- 体积：均 11.03 MB，范围 10.4 ~ 11.6 MB
- 码率：平均 17.78 Mbps
- 音频：全带踩雪音效（32 kHz）

### 已知坑

- `--spectral` 与 `--window-frames`（分窗滑窗）互斥，配方里 `window_mode: "off"` 会让 Studio 自动加 `--window-frames 141` → 改为 `extra_args` 全部由用户自行透传
- `window_mode="off"` 触发的自动补帧会导致参数冲突，主力改为 `extra_args="--te-speed on --spectral speed --window-frames 0"`
- 1080 直出 Tela 输出实际为 1088×1920（对齐后），需按此分辨率理解体积/码率

---

## 3. ComfyUI 20 条踩雪嘎吱路线

### 脚本

- `gen_crunch_snow.py`：生成 736×1312 基础片，固定 `noise_seed = 9554`，4 场景轮换
- `post_crunch_snow.py`：后处理

### 后处理 `post_crunch_snow.py` 关键 ffmpeg 命令

```bash
ffmpeg -y -v error -i src.mp4 -i audio.wav \
  -filter_complex "[0:v]scale=1080:1920:flags=lanczos,unsharp=3:3:0.35:3:3:0,format=yuv420p[v]" \
  -map "[v]" -map "0:a" -map "[a]" \
  -c:v libx264 -crf 18 -preset fast \
  -c:a aac -b:a 128k -ar 32000 \
  -movflags +faststart \
  dst.mp4
```

### 注意事项

- **用户明确否定**“嘴前白雾贴片”，后续脚本已移除 `[mist]overlay` 相关操作
- 直接 1080×1920 缩放（不经过 ComfyUI 内部放大），码率略高（19.67 Mbps vs 17.78 Mbps），画面更干净

---

## 4. 关键参数速查卡

| 项目 | 值 / 说明 |
|---|---|
| **固定人物种子** | `9554`（贯穿全流程） |
| **外貌描述段** | 固定不变，仅换场景/穿搭/动作/配饰 |
| **Lora** | `auto_anyflow2`（AnyFlow2 4-step LoRA） |
| **采样器** | `euler` |
| **步数** | 4（Tela）/ 20步（ComfyUI 基础→后处理放大） |
| **CFG** | 1.0 |
| **Shift** | `12/3` |
| **Spark mode** | `on` |
| **模型** | `SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors`（Tela 1080 专用） |
| **TE-Speed 三件套** | `--te-speed on --spectral speed --window-frames 0`（全部由 `extra_args` 透传） |
| **1080 直出实际尺寸** | 1088×1920（Tela 内部对齐） |
| **音频采样率** | 32 kHz（踩雪音效） |
| **音频混音** | `amix=inputs=2:duration=first:normalize=0`，主音 1.0，副音 0.85 |
| **放大锐化** | `unsharp=3:3:0.35:3:3:0`（ffmpeg） |
| **每条时长** | 5.17 s（124 帧 @ 24 fps） |

---

## 5. 陷阱与避坑

| 问题 | 成因 | 对策 |
|---|---|---|
| `FAIL: --spectral 与 window-frames 冲突` | `window_mode="off"` 导致 Studio 自动加 `--window-frames 141` | 改为 `extra_args` 全部手动透传，`window_mode` 保持默认或显式 `"auto"` |
| 1080 直出首次种子不公平 | 之前测试用了不同种子 | **始终使用同种子 9554 复测**，确认直出清晰度是 96s 放大的 2.37 倍 |
| 模型列表显示不当 | ComfyUI UNETLoader 下拉是启动时扫描缓存，删库仍显示 | 靠文件名/哈希核对，别用下拉列表证明存在 |
| 嘴前白雾不真实 | 用户反馈 `[mist]overlay` 造假感 | 新线直接移除，仅靠提示词自然呼气 |
| 50 条批次未完成 | 日志 `ALL_DONE` 前确认 `ok= True` 计数 | 监控 `POST /api/generate/video` 返回 `ok`，`GET /api/task` `running=False`，并行最多不超 5 个 |
| 1088 vs 1080 体积混淆 | Tela 1088×1920 实际文件体积更小（因码率更低） | 统计时必须注明“实际输出分辨率 1088×1920”而非 1080×1920 |

---

## 6. 给后续智能体的使用说明

1. **先检查 Tela 本地服务**：`http://127.0.0.1:17860/api/status`，确保 `running: True`
2. **确认模型文件存在**：
   - `L:\AI\models\diffusion_models\Minimax-h3_SingularityV3_x_10ErosMaxRaw_ref2va_TurboFusion8s_pruned_int8_convrot.safetensors`
   - 或通过 `GET /system_stats` 查可用 checkpoint
3. **提交任务时**：
   - `POST /api/generate/video`，`extra_args` 必须包含 `--te-speed on --spectral speed --window-frames 0`，否则会因冲突失败或走错误路线
   - `seed` 设为 `9554` 以保证人物一致
   - `checkpoint` 填上述 SingularityV3 模型路径（或留空使用默认模型，直出清晰度对比见表 217s vs 184s）
4. **后处理**：如果需要踩雪音效，先跑 `make_crunch_audio.py <wav> <秒数> <序号>`，再用 `post_crunch_snow.py <mp4> <wav>`，或手动 ffmpeg 上列出的 filter_complex
5. **禁掉“嘴前贴片”**：确保后处理脚本/ffmpeg filter 中**不含** `[mist]overlay` 相关操作

---

## 7. 今日统计快照（CSV 见 `今日视频统计清单.csv`）

| 类别 | 条数 | 总时长 | 总体积 | 平均/条 | 分辨率 | 帧率 | 音频 |
|---|---|---|---|---|---|---|---|
| Tela 直出1080·指定模型 | 50 | 258.33 s（4'18”） | 551.7 MB | 5.17 s | 1088×1920 | 24 fps | 踩雪音效 50/50 |
| ComfyUI 放大·踩雪嘎吱 | 20 | 103.33 s（1'43”） | 244.0 MB | 5.17 s | 1080×1920 | 24 fps | 踩雪音效 20/20 |
| **合计** | **70** | **361.66 s（6'02”）** | **795.7 MB** | — | — | — | **70/70** |

今日 mp4 合计 127 个、约 1.39 GB（含原始无音效 50 条 553.7 MB + 测试片 7 条 72.9 MB）。

---

## 8. 文件已产出

- `N:/output/美女跑步_总库/04_新雪踩雪嘎吱_1080x1920/今日视频统计清单.csv` - 逐条统计（70 条成品 + 过程文件）
- `N:/workbuddy ai/spaces/2026_11_28_21-08-24/compare_1080_worth.py` - 画质/耗时对比分析脚本
- `N:/workbuddy ai/spaces/2026_11_28_21-08-24/compare_1080_multiframe.py` - 多帧平均锐度复测脚本

> **蒸馏完成**。其他智能体只需照上表参数、脚本路径、要点操作即可复现全流程或按需替换子步骤（如换种子、换模型、换后处理路线）。

---

## 修订历史

| 日期 | 版本 | 变更 |
|---|---|---|
| 2027-01-02 | v1.0 | 初版发布，包含 2027-01-01 所有产出的蒸馏 |
