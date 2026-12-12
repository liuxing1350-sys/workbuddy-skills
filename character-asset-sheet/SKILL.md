---
name: character-asset-sheet
description: 用本地 ComfyUI + Qwen-Image-2.1 身份 LoRA，一次生成一张 16:9 纯白底「人物资产表」成图：放大的头部正面特写 + 全身正面 / 全身侧面 / 全身背面，四个形象同一张脸同一套服装，不拼图、不多角度分别生成。适用于席云家简奢老板娘数字人物资产、短视频人物资产、电商服装上身四视图、角色转面参考表（turnaround / character sheet）；用户说「人物资产表」「多角度图」「四视图一张出」「按 A-1-席云 那个格式」「换套衣服再出一张」时使用。
agent_created: true
---

# 人物资产表（Character Asset Sheet）

## Overview

一套服装 = 一次生成 = 一张成图。用一句中文短提示词让模型在同一张图里画出「头部正面特写 + 全身正面 / 侧面 / 背面」，靠身份 LoRA 锁脸，**不拼图、不四张分生、不做后期裁切拼接**。用于批量产出短视频/电商人物资产。

## 何时使用

- 用户要「人物多角度图 / 四视图 / 角色资产表 / turnaround sheet」，并强调一张图完成、不要拼图。
- 需要在同一张脸、同一套服装下换多套服装，只改提示词中的服装描述。
- 席云家简奢（XIYUNJIA）数字人物资产、新中式女装上身展示图。
- 不适用：需要单角度高精度大图、需要 3D/视频、需要真实参考照作为身份输入（本链路身份只由 LoRA 决定）。

## 核心约束（不可省）

| 项 | 定值 |
|---|---|
| 画幅 | **16:9**，1920×1080 |
| 背景 | 纯白无缝底 |
| 布局 | 四列：左侧三格等宽（各约 21.7%，合计 65%）为三全身（正面 / 90°侧面 / 背面），等高、脚完整、留白充足；右侧约 35% 为头肩至胸像，脸约占该格宽一半，不放大、不越界、不挤占 |
| 成像 | 一次生成，禁止拼图 / 分生四张再合成 |
| 底模 | `qwen_image_2.1_int8_convrot.safetensors` |
| CLIP / VAE | `qwen3vl_8b_int8_convrot.safetensors` (type=qwen_image) / `qwen_image_2.1_vae_bf16.safetensors` |
| LoRA | `Qwen-image-2.1\xiyun Qwen-image-2.1.safetensors` @0.9 + `Qwen-image-2.1\qwen-image-2.1-restore.safetensors` @0.6 |
| 采样 | 25 steps, cfg 1.0, euler / simple, denoise 1.0 |
| ComfyUI | `http://127.0.0.1:8200`（本机端口是 8200，不是 8188） |
| 耗时 | 约 40–60 秒 / 张 |

**不加载 `mva_qwen21_multiple_angles_v2_1500`**：它是「输入一张图 → 输出指定单一角度」的角度变换 LoRA，会与单图多视图冲突，把整图拉回单一正面。Moss / Krea2 也能直出这类图，但它们是独立底模，**不能挂载席云 Qwen-image-2.1 身份 LoRA**（架构不匹配），换过去脸就不是席云了。

## 提示词模板

```
一张纯白底人物多角度图，要求有人物头部的正面特写、全身正面、全身侧面和全身背面。
{版式比例句：完整英文长句见 references/config.md，内容为左侧三格等宽各约21.7%、右侧约35% 头肩至胸像、恰好四个人物、互不挤占}
{身份描述}，穿着{服装描述}。
同一位人物，同一套服装，四个形象的脸、发型、身材、服装颜色与刺绣细节完全一致，纯白无缝背景，柔和均匀影棚光，真实商业服装摄影质感，高清细节，从头到脚完整不裁切，一次成像，不拼接不贴图
```

> 版式比例句**必须保留**：实测只用第一句原句会漏掉特写（画成 4 个全身）；中文「平均分四格」会让第一格头大、挤占甚至多出第五个人；「特写非常大」同样过头。按参考图拆解出的 65% / 35% 比例句最稳，完整内容见 `references/config.md`。

负面词用 `references/config.md` 中的定稿负面串。

## 工作流

1. 检查 ComfyUI：`curl -s http://127.0.0.1:8200/system_stats` 与 `/queue`，确认空闲后串行提交。
2. 单张测试：`python scripts/generate_sheet.py --outfit "奶油米白色新中式马甲…" --out <目录>/XY_01_米白刺绣马甲.png --seed 20261231`
3. 目视验收：四个形象是否为同一人同一套衣服、三全身是否等高不裁脚、特写是否够大、纯白底、无文字/边框/拼接痕迹/多余肢体。
4. 批量：用 `--batch` 指向每行 `编号|名称|服装描述` 的 txt，脚本自动跳过已存在文件（断电/中断可直接续跑），固定 seed = `20261230 + 套号`。
5. 出总览页（可选）：`python scripts/make_overview.py --dir <目录>`，仅把独立成图并排展示查看，不做图片拼接。
6. 需要 API 工作流 json 时用 `--write-workflow <路径>`，或直接用 `assets/workflow_template.json`；换服装只改 `_提示词模板` 里「穿着…」一段。

依赖仅 Python 标准库，无需 pip 安装。提交前查队列、提交后等 `/history/{prompt_id}` 再取 `/view` 存盘，全程串行。

## 资源

- `scripts/generate_sheet.py` — 自包含生成脚本（单张 / 批量 / 导出工作流 / 跳过已有）。
- `scripts/make_overview.py` — 生成 HTML 总览页。
- `references/config.md` — 完整提示词、负面串、API 工作流节点、实测对照结论与踩坑。
- `assets/workflow_template.json` — 16:9 定稿 ComfyUI API 工作流。
- `assets/格式参考.png` — 目标版式样例（三全身 + 右侧巨大特写，纯白底，16:9）。
