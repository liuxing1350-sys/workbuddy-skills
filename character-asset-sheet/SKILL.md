---
name: character-asset-sheet
description: 用本地 ComfyUI + Qwen-Image-2.1 一次生成一张 16:9 纯白底「人物资产表」成图：左侧三格等高全身（正面/侧面/背面）+ 右侧铺满的大面部特写，同一张脸同一套服装，不拼图、不多角度分别生成。两种模式：默认挂席云身份 LoRA 锁脸；--no-lora / --identity 可不挂任何 LoRA、纯靠提示词生成任意其他角色。适用于席云家简奢数字人物资产、短视频/电商人物资产、角色转面参考表（turnaround / character sheet）；用户说「人物资产表」「多角度图」「四视图一张出」「按 A-1-席云 那个格式」「不用 LoRA 生成别的角色」「换套衣服再出一张」时使用。
agent_created: true
---

# 人物资产表（Character Asset Sheet）

## Overview

一套服装 = 一次生成 = 一张成图。用一句中文短提示词让模型在同一张图里画出「头部正面特写 + 全身正面 / 侧面 / 背面」，**不拼图、不四张分生、不做后期裁切拼接**。身份可用 LoRA 锁死，也可完全不挂 LoRA 只靠提示词描述任意角色。用于批量产出短视频/电商人物资产。

## 两种模式

| 模式 | 触发 | 身份来源 | 适用 |
|---|---|---|---|
| LoRA 模式（默认） | 不加参数 | `xiyun Qwen-image-2.1.safetensors` @0.9 + restore @0.6 | 席云家简奢老板娘，需跨套严格同一张脸 |
| 通用角色模式 | `--no-lora` 或 `--identity "..."` | 完全由 `--identity` 身份描述决定；不生成任何 LoraLoaderModelOnly 节点，`KSampler.model` 直连 `UNETLoader` | 任意其他角色：男性、不同年龄、不同风格、不同品牌 |

通用模式会把版式句里的 `the same woman` / `the SAME woman` 替换为 `the same person` / `the SAME person`；**两种模式都强制「exactly THREE full-body + exactly ONE portrait + NO duplicate side/back/front view」**，这是防止多画一个人的关键约束，不能删。

## 何时使用

- 用户要「人物多角度图 / 四视图 / 角色资产表 / turnaround sheet」，并强调一张图完成、不要拼图。
- 需要在同一张脸、同一套服装下换多套服装，只改提示词中的服装描述。
- 席云家简奢（XIYUNJIA）数字人物资产、新中式女装上身展示图。
- 不适用：需要单角度高精度大图、需要 3D/视频、需要真实参考照作为身份输入（本链路身份只由 LoRA 或文字描述决定）。

## 核心约束（不可省）

| 项 | 定值 |
|---|---|
| 画幅 | **16:9，1920×1080（定稿）**；追极限微细节可 `--width 2304 --height 1296`，但耗时约翻倍 |
| 背景 | 纯白无缝底 |
| 布局 | 四列：左侧三格等宽（各约 21.7%，合计 65%）为三全身（正面 / 90°侧面 / 背面），等高、脚完整；右侧约 35% 为**头肩至胸像特写**——脸大小适中（约占格宽一半），含立领、盘扣与上衣刺绣，不铺满、不越界、不挤占左三格 |
| 成像 | 一次生成，禁止拼图 / 分生四张再合成 |
| 底模 | `qwen_image_2.1_int8_convrot.safetensors` |
| CLIP / VAE | `qwen3vl_8b_int8_convrot.safetensors` (type=qwen_image) / `qwen_image_2.1_vae_bf16.safetensors` |
| LoRA | `Qwen-image-2.1\xiyun Qwen-image-2.1.safetensors` @0.9 + `Qwen-image-2.1\qwen-image-2.1-restore.safetensors` @0.6 |
| 采样 | 25 steps, cfg 1.0, euler / simple, denoise 1.0 |
| ComfyUI | `http://127.0.0.1:8200`（本机端口是 8200，不是 8188） |
| 耗时 | 约 130–150 秒 / 张（1920×1080）；2304×1296 约 195–275 秒 / 张 |

**跨套人物一致性的三个必锁项（2026-12-12 踩坑定稿）**：
1. **发型必须在身份句写死**：`黑色长发整齐地向后梳成一个低发髻盘发，无刘海，露出完整额头与面部轮廓，发髻圆润服帖，四个形象必须是完全相同的盘发发型`。只写「黑色中长发」时，20 套里会分裂成盘发 / 披发 / 短发三种（8/20 不一致），这是人物一致性失败的主因。
2. **数量必须在正向版式句写死**：`exactly THREE full-body figures + exactly ONE portrait + NO fourth full-body / NO duplicate side/back/front view`。cfg 1.0 下负面词不生效，只写「Exactly FOUR figures」仍会偶发多画一个全身。
3. **服装描述要具体**：只写「提花马甲」可能被画成长袖外套，换 seed 时会漂移。

**不加载 `mva_qwen21_multiple_angles_v2_1500`**：它是「输入一张图 → 输出指定单一角度」的角度变换 LoRA，会与单图多视图冲突，把整图拉回单一正面。Moss / Krea2 也能直出这类图，但它们是独立底模，**不能挂载席云 Qwen-image-2.1 身份 LoRA**（架构不匹配），换过去脸就不是席云了。

## 提示词模板

```
一张纯白底人物多角度图，要求有人物头部的正面特写、全身正面、全身侧面和全身背面。
{版式比例句：完整英文长句见 references/config.md，内容为左侧三格等宽各约21.7%、右侧约35% 头肩至胸像（脸适中、含领口刺绣）、恰好四个人物、互不挤占}
{身份描述}，穿着{服装描述}，脚穿{鞋履搭配}高定尖头细高跟鞋（约8cm细跟）…。
同一位人物，同一套服装，四个形象的脸、发型、身材、服装颜色与刺绣细节完全一致，纯白无缝背景，柔和均匀影棚光，真实商业服装摄影质感，高清细节，从头到脚完整不裁切，一次成像，不拼接不贴图
```

> 版式比例句**必须保留**：实测只用第一句原句会漏掉特写；中文「平均分四格」会让第一格头大、挤占甚至多出第五个人；「特写非常大」过头，「头像缩小」又太小。按参考图拆解 65% / 35% 比例 + 「特写铺满整格、只留头颈肩、脸部放大为主角、无上身服装」这一版（T3）为最终定稿，完整内容见 `references/config.md`。

**鞋履搭配（用户 2026-12-12 定稿要求）**：每套服装都追加一句高定高跟鞋描述，按该套色系/风格选缎面、丝绒、麂皮、漆皮或小牛皮，约 8cm 细跟，与服装配色呼应，并要求三个全身角度里鞋尖鞋跟完整可见。20 套完整搭配表见项目 `23_ComfyUI工作流/scripts/gen_sheet.py` 的 `HEELS`，工作流里也存在 `_高跟鞋搭配` 字段。

全身细节靠三点共同保证：足够分辨率（1920×1080 够用，2304×1296 更锐）、版式句里的「三全身填满格高、少留白」以及末尾的 micro-detail 细节强化句；单靠其中一项改善有限。负面词用 `references/config.md` 中的定稿负面串。

## 通用角色模式（无 LoRA）

```bash
python scripts/generate_sheet.py --no-lora \
  --identity "林砚，一位42岁左右的中国男性，短黑发，轮廓分明的方脸，浓眉，鼻梁挺直，小麦色皮肤，沉稳内敛，身材挺拔，身高180cm" \
  --outfit "藏青色亚麻衬衫与深灰色西裤，黑色皮质乐福鞋，简约高级" \
  --out <目录>/XY_01_藏青衬衫.png --seed 20261241
```
- `--identity` 与 `--no-lora` 任一出现即自动启用中性版式措辞（`--generic` 可显式指定）。
- `--identity` 换成任何角色描述，`--outfit` 换成该角色服装；版式句、负面词、采样、seed 规则全不变。
- 无 LoRA 时**版式约束比 LoRA 模式稍弱**，实测曾把背面画成两格（N1 用例：4 个全身 + 1 个特写）。已在通用版式句里写死「exactly THREE full-body figures / exactly ONE portrait / NO fourth full-body figure / NO duplicate back view」；若仍出现，换 seed 即可。identity 与服装一致性本身不受影响。
- 可直接用 `--write-workflow` 导出无 LoRA 版工作流，或复制 `assets/workflow_template_no_lora.json`。

## 工作流

1. 检查 ComfyUI：`curl -s http://127.0.0.1:8200/system_stats` 与 `/queue`，确认空闲后串行提交。
2. 单张测试：`python scripts/generate_sheet.py --outfit "奶油米白色新中式马甲…" --out <目录>/XY_01_米白刺绣马甲.png --seed 20261231`
3. 目视验收：四个形象是否为同一人同一套衣服、三全身是否等高不裁脚、特写是否够大、纯白底、无文字/边框/拼接痕迹/多余肢体。
4. 批量：用 `--batch` 指向每行 `编号|名称|服装描述` 的 txt，脚本自动跳过已存在文件（断电/中断可直接续跑），固定 seed = `20261230 + 套号`。
5. 换角色：`--no-lora --identity "..."`；换服装仍只改「穿着…」一段。`--width/--height` 可切换分辨率。
6. 出总览页（可选）：`python scripts/make_overview.py --dir <目录>`，仅把独立成图并排展示查看，不做图片拼接。
7. 需要 API 工作流 json 时用 `--write-workflow <路径>`，或直接用 `assets/workflow_template.json`；换服装只改 `_提示词模板` 里「穿着…」一段。

依赖仅 Python 标准库，无需 pip 安装。提交前查队列、提交后等 `/history/{prompt_id}` 再取 `/view` 存盘，全程串行。

## 资源

- `scripts/generate_sheet.py` — 自包含生成脚本（单张 / 批量 / 导出工作流 / 跳过已有）。
- `scripts/make_overview.py` — 生成 HTML 总览页。
- `references/config.md` — 完整提示词、负面串、API 工作流节点、实测对照结论与踩坑。
- `assets/workflow_template.json` — 16:9 席云 LoRA 模式定稿 ComfyUI API 工作流。
- `assets/workflow_template_no_lora.json` — 通用角色（无 LoRA）模式工作流模板。
- `assets/格式参考.png` — 目标版式样例（三全身 + 右侧头肩胸像特写，纯白底，16:9）。
