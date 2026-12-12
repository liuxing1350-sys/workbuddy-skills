# 人物资产表 · 配置与实测结论

## 定稿参数（2026-12-12）

| 项 | 值 |
|---|---|
| ComfyUI | 0.48.0，`http://127.0.0.1:8200`（本机端口 8200，非 8188） |
| UNET | `qwen_image_2.1_int8_convrot.safetensors` |
| CLIP | `qwen3vl_8b_int8_convrot.safetensors`，`type=qwen_image`，`device=default` |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` |
| LoRA 链 | `Qwen-image-2.1\xiyun Qwen-image-2.1.safetensors` @0.9 → `Qwen-image-2.1\qwen-image-2.1-restore.safetensors` @0.6（LoraLoaderModelOnly 串联） |
| 采样 | 25 steps, cfg 1.0, euler / simple, denoise 1.0 |
| 画幅 | **1920×1080（16:9，定稿，够用且更快）**；`--width 2304 --height 1296` 可追极限微细节但耗时约翻倍；1536×1024 为早期 3:2 版 |
| 耗时 | 约 130–150 秒 / 张（1920×1080）；2304×1296 约 195–275 秒 / 张（RTX 5060 Ti 16GB） |

## 两种模式

| 模式 | 命令 | 工作流差异 |
|---|---|---|
| LoRA 模式（默认） | 不加参数 | 两个 `LoraLoaderModelOnly` 串联到 `KSampler.model` |
| 通用角色模式 | `--no-lora` 或 `--identity "..."` | **无任何 Lora 节点**，`KSampler.model` 直连 `UNETLoader`；版式句 `the same woman`/`the SAME woman` → `the same person`/`the SAME person` |

`--identity` 或 `--no-lora` 出现时自动启用中性措辞，也可用 `--generic` 显式指定。`--width` / `--height` 覆盖画幅，`--write-workflow` 导出对应工作流；模板见 `assets/workflow_template_no_lora.json`。

主角 LoRA 是新版 `xiyun Qwen-image-2.1.safetensors`（rank32，10000 步终版，约 152MB，无触发词），区别于旧版 `qwen-image-2-1 xiyun.safetensors`（rank16）。权重窗口 0.8–1.0，@1.2 易刺绣乱变/角度失败，@0.6 身份变弱；不要叠加多个身份 LoRA。

## 完整提示词

基础句（用户给的原句，逐字保留）：
```
一张纯白底人物多角度图，要求有人物头部的正面特写、全身正面、全身侧面和全身背面。
```

版式比例句（必加，英文；65% / 35% 比例，右侧头肩至胸像、脸适中、含领口刺绣；两种模式都强制「恰好 3 全身 + 1 特写」）：
```
16:9 landscape, ONE single image. Split the image into FOUR columns: THREE equal-width full-body columns on the LEFT occupying about 65 percent of the total width (about 21.7 percent each), and ONE wider portrait column on the RIGHT occupying about 35 percent of the total width. Left column 1: full-body FRONT view facing the camera. Left column 2: strict 90-degree RIGHT SIDE full-body view, only the side profile visible. Left column 3: full BACK full-body view, facing completely away from the camera. The three full-body figures have the same height, filling most of their column height, minimal white padding around them, head to toe fully visible, feet not cropped, standing naturally. Right column: a head-and-shoulders to upper-chest PORTRAIT of the same woman, shoulders spanning most of the column width, cropped near the bottom of the frame, showing the collar, placket buttons and upper-garment embroidery; the face is moderately sized, about half of the column width, NOT enlarged to fill the column, facial features clear and natural. Exactly FOUR figures in total: exactly THREE full-body figures (one in each of the left three columns) and exactly ONE portrait in the right column. There must be NO fourth full-body figure, NO duplicate back view, NO duplicate front view, NO duplicate side view, NO fifth figure, NO extra persons, NO duplicate figures. No column may overlap, cover or squeeze another. Pure white seamless background, NO borders, NO dividing lines, NO grid, NO frames, NO text, NO labels. All four depictions show the SAME woman with the SAME face, SAME hairstyle, SAME skin tone, SAME age, SAME body proportions, and EXACTLY the same outfit with identical fabric, embroidery, beadwork and colors. Commercial fashion lookbook photography, photorealistic, soft even studio lighting, sharp fabric texture, 8k. Sharp focus on ALL THREE full-body figures: crisp embroidery stitches, sharp fabric weave, clearly defined placket buttons, individual hair strands and clean shoe edges, high micro-detail, high contrast edges against the white background, NO soft focus, NO blur, NO washed-out pale tones.
```

身份 + 服装 + 一致性收尾：
```
席云，一位35岁左右的中国女性，鹅蛋形脸，额头饱满，眉形清晰略带弧度，眼睛较大且保持原始眼型与眼距，鼻梁自然挺直，鼻头鼻翼比例自然，唇形自然饱满，白皙自然的肤色，面部轮廓柔和，成熟优雅知性，黑色长发整齐地向后梳成一个低发髻盘发，无刘海，露出完整额头与面部轮廓，发髻圆润服帖，四个形象必须是完全相同的盘发发型，身材匀称自然，身高165cm，体重约100斤，穿着{服装描述}，脚穿{该套搭配}高定尖头细高跟鞋（约8cm细跟），鞋型修长优雅、衬出挺拔气质，与整套服装配色呼应，三个全身角度中鞋尖与鞋跟完整可见。
同一位人物，同一套服装，四个形象的脸、发型、身材、服装颜色与刺绣细节完全一致，纯白无缝背景，柔和均匀影棚光，真实商业服装摄影质感，高清细节，从头到脚完整不裁切，一次成像，不拼接不贴图
```

负面串：
```
不同人物，换脸，五官变化，脸型变化，年轻化，网红脸，过度美颜，过度磨皮，塑料皮肤，服装不一致，颜色变化，刺绣变化，发型不一致，多余人物，多余手臂，多余手指，手指畸形，文字，标签，水印，logo，边框，分隔线，格子线，拼图痕迹，人物重叠，头顶裁切，脚部裁切，模糊，低清晰度
```

## 实测对照结论（26_单图四视图测试/）

| 用例 | 结果 |
|---|---|
| 只用基础句原句（P1） | **漏掉头部特写**，画成 4 个全身并排 → 必须加特写放大句 |
| 原句 + 特写放大（P2，定稿） | 三全身（正面/90°侧/背面）+ 右侧约 40% 巨大特写，头肩+胸口盘扣刺绣，纯白底，一次成像 |
| 同样提示词方版 1344×1344（P3） | 成立但三全身偏小、角度区分度略弱 |
| 纯主角 LoRA 不加 restore（P4） | 成立，质感略逊，定稿保留 restore @0.6 |
| 长英文布局描述（S1） | 也能成立，但属于过度工程，已弃用 |
| 3:2 1536×1024 连出 10 套 | 版式稳定、跨套脸一致、服装区分度好；用户后改 16:9 |
| 16:9 1920×1080 | 版式与参考图一致，三全身等高、特写含服装细节，无拼接痕迹 |
| Q1 中文「右侧约 1/3 头肩胸像、脸适中」 | 三全身等高 + 右侧约 40% 胸像，4 个人物，方向正确 |
| Q2 中文「四等分、只留肩部以上」 | 第一格头仍大、多出第 5 个人物 |
| Q3 英文四等分 | 正好 4 个人物，但第一格画成半身大胸像、脸偏大 |
| Q4 英文四等分 + 第一格小头像（cfg 1.0 / 3.0） | 第一格头像太小、只剩面部与肩，用户判定「小了」 |
| Q5 按参考图拆解比例（定稿） | 左侧三格各 21.7%（合计 65%）三全身等高脚完整，右侧 35% 头肩至胸像、脸约占格宽一半；恰好 4 人，纯白底，版式舒服 |
| Q6a 1920×1080 + 细节提示词 | 略有改善，全身仍偏淡 |
| Q6b **2304×1296 + 细节提示词（定稿）** | 刺绣、盘扣、发丝、鞋边缘明显锐利，花卉纹样有层次，全身清晰度显著提升；4 个人物与 65/35 比例不变 |
| T1/T2 试图改「特写铺满、只留头肩」 | **替换没生效**：字符串带引号匹配不上；相同 prompt + seed 被 ComfyUI 缓存，3 秒返回旧图 |
| T3 **特写铺满 + 只到肩部以上 + 脸放大为主角（最终定稿）** | 右侧 35% 格内脸部明显放大铺满、格内无留白，只留头颈肩；左三格全身不变，恰好 4 人，不越界不挤占。同步把服装一致约束收窄为「The THREE full-body depictions」，避免把服装带进特写格 |
| 20 套全部追加高定高跟鞋 | 按各套色系配缎面/丝绒/麂皮/漆皮/小牛皮，约 8cm 细跟，显气质 |
| N1 **无 LoRA + --identity 42岁中国男性** | 身份完全变成另一个人（短黑发、方脸、小麦色皮肤）、藏青衬衫西裤一致、特写铺满，链路成立；但左侧多出第 4 个全身（两个背面，共 5 人）；已据此在通用版式句加入「exactly THREE full-body / NO duplicate back view」，仍出现则换 seed |
| 18:09 用户截图比对：铺满大脸 vs 头肩胸像 | **用户选下面那张**（sheet_o04_00001_ 格式）：右侧头肩至胸像、脸约占格宽一半、含立领盘扣与刺绣；铺满大脸版（T3）全部归档弃用 |
| 18:09 定稿重跑 | 1920×1080 + 回退版式 + 20 套高跟鞋 + seed 固定；旧 5 张 T3 版归档 `_T3铺满大脸旧版备份/` |
| 18:30 全量验收发现 04/20 多出一个全身 | LoRA 模式下 Q6b 版「Exactly FOUR figures」也会执行偏弱，重复侧面 → 收紧为 `NO fourth full-body / NO duplicate side/back/front view`，两种模式共用 |
| 18:32 加强约束重跑 | 20 张归档 `_多一人旧版备份/`，按加强版式句重出 |

## API 工作流节点

`UNETLoader` → `CLIPLoader` / `VAELoader`；两个 `LoraLoaderModelOnly` 串联到 `KSampler.model`；
`CLIPTextEncode` 出 positive/negative；`EmptyLatentImage`(1920×1080，默认) → `KSampler` → `VAEDecode` → `SaveImage`（`filename_prefix=asset_sheet/...`）。
完整 json 见 `assets/workflow_template.json`。

提交流程：`/queue` 查空闲 → `POST /prompt`（带 `client_id`）→ 轮询 `/history/{prompt_id}` → `/view?filename=&subfolder=&type=` 取图存盘。同一 GPU 上任务必须串行；脚本对已存在文件 SKIP，断电/中断可直接续跑。

## 踩坑

- **改提示词后必须断言替换生效**：`assert "关键新句" in core`。ComfyUI 对相同 prompt + seed 会走缓存，替换没生效时会在几秒内返回上一张旧图，看起来像「改了没效果」。T1/T2 就是这样白试两轮。

- **发型不统一是人物一致性失败的主因**：身份句只写「黑色中长发」时，20 套里 8 套变成披发/短发。必须写死「低发髻盘发、无刘海、四格完全相同」，锁后三套验证（05/10/19）全部盘发一致。
- **「多一个人」是头肩胸像版的通病**：不挂 LoRA（N1 重复背面）和挂 LoRA（18:30 全量里 04/20 重复侧面）都会出现。根因是特写格画成半身时，模型容易把第 4 列也画成全身。解法只有一条：在正向版式句里把数量写成 `exactly THREE full-body figures + exactly ONE portrait + NO fourth full-body / NO duplicate side/back/front view`。`layout()` 已对两种模式统一加强；仍出现时换 seed。
- **全身不够清晰的根因**：一张图里 4 个实例分摊细节预算，三个全身人物各自只有约 1/5 画幅宽，1920×1080 下承载不了刺绣/盘扣/发丝等微纹理；`int8` 量化底模与 cfg 1.0 蒸馏进一步压低上限。实测把画幅提到 2304×1296 + 减少留白 + 细节强化句后明显改善，其中**分辨率是主因**；用户最终权衡速度后定回 1920×1080，用 `--width/--height` 保留升级通道。
- **cfg 1.0 时负面提示词实际不生效**（无分类器引导），布局靠正向描述硬控，不要把「不多余人、不挤占」只写进负面词，必须写进正向版式句。cfg 3.0 实测对版式帮助有限（Q4 对照）。

- **不要加载 `mva_qwen21_multiple_angles_v2_1500`**：元数据说明它是「输入一张图 → 输出指定单一角度」的角度变换 LoRA（预览图为 IN/OUT 对比，触发词 `<mva>` + 12 个方位词选其一），会把单图多视图拉回单一正面。`QI2.1_AnyAngle`、`qma_qwen21_camera_angles` 同属编辑类，需源图，纯文生图无效。
- **Moss / Krea2 / Ideogram 能直出多角度图，但不能挂席云 LoRA**：席云 LoRA 是 `qwen_image_2` 架构（`diffusion_model.transformer_blocks` 前缀），换独立底模即失去身份。`lora_unet_` 2511 系权重不兼容。
- 不要走「四张分别生成 + 拼图」：80 次生成 + 拼图脚本，费事且跨张一致性靠角度 LoRA 硬控；单图一次成像天然一致。
- 提交前查 `/queue` 避免占用算力；Bash PATH 损坏时命令前加 `export PATH="/usr/bin:/bin:/c/Windows/System32:/c/Windows:$PATH";`。
- 服装描述 + 高跟鞋搭配直接替换「穿着…」一段，其余提示词全部固定；seed 固定 `20261230 + 套号`，保证可复现。
