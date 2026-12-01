# Agnes Video 2.5 提示词工程与实战经验

> 来源：官方文档提示词章节 + 官方提示词最佳实践（社区搬运版） + CSDN/hqwc.cn 实战帖
> 定位：制片厂写 2.5 系列 prompt 时的操作规范。

## 一、官方提示词六要素（按此顺序写）

1. **主体与场景**：谁、在哪里、外观细节（年龄/服饰/材质）
2. **动作与变化**：主体做什么、随时间的连续变化
3. **镜头语言**：景别（wide/close-up）、运动（dolly-in、pan、aerial）、构图
4. **视觉风格**：电影感、光照、色调、质感（如 golden-hour lighting、cinematic realism）
5. **声音与节奏**：台词（标注说话人）、环境音、背景音乐、节奏变化
6. **一致性要求**：固定身份/风格/光照的显式约束（identity lock）

官方标准长模板结构示例（1975 蒙特利尔 NHL 之夜，蓝色西装记者 Alex）——已验证可生成稳定人物+环境音+英文台词：
- `A 1975 news reporter in a powder-blue suit (Alex) stands...`（主体+服饰锚点）
- `Alex speaks clearly to the camera in English: "..."`（台词+说话人）
- `camera slowly dollies in`（镜头）
- `1970s broadcast look, slightly grainy`（风格）
- `consistent appearance throughout`（一致性）

## 二、reference 模式占位符规范（官方）

在 prompt 中用占位符显式声明每份素材的用途，数组各自从 1 编号：

| 占位符 | 指代 | 示例 |
|---|---|---|
| `<Picture N>` | images[N-1] | `Use <Picture 1> as the character's face and <Picture 2> as the outfit.` |
| `<Audio N>` | audios[N-1] | `Use <Audio 1> as the background music.` |
| `<Video N>` | videos[N-1] | `The character performs the same dance as <Video 1>.` |

要点：
- 每份素材**必须**说明用途（身份参考/风格参考/动作模仿/配乐），不能只传不写
- `first_frame`/`last_frame` 是独立字段，**不要**用占位符指代首尾帧图

## 三、keyframe vs reference 选型（官方语义）

| 需求 | 选 | 理由 |
|---|---|---|
| 精确控制第一帧/最后一帧构图 | keyframe（first_frame/last_frame） | 模型尽量保持输入图为真实首尾帧 |
| 人脸/画风/服装/舞蹈参考 | reference（images/audios/videos） | 素材作为特征源，画面会重新构图 |
| 台词生成 | text 或 reference+audios | 音色可参考 |
| 首尾帧中间过程失控 | 加强 prompt 对中段动作的描述 | keyframe 只锁两端 |

## 四、中文台词实战（制片厂《不打烊的灯》v2 验证 + CSDN 交叉）

**已实证可用句式**：
- 角色开口：`speaks softly in Mandarin Chinese: "台词内容"`
- 画外音：`a gentle female voice narrates softly in Mandarin Chinese: "台词内容"`

**CSDN liuzi511 多角色对话经验**（与我们的实测互补）：
- 多人对话场景用**服装特征代替位置描述**（"穿白色卫衣的男生说…"而不是"左边的人说…"）——位置理解不可靠
- 明确写"嘴在动"（mouth moving）保证口型
- 台词用中文引号包裹 + 强调 `NO English speech` 防串语言
- 一镜一句，单句 5s 内说完（我们实测语速 1.0–3.4s/句，5.17s 窗口安全）

**Agnes 原声轨特性**（制片厂实测）：人声窗外近全静音（约 -77dBFS），无环境底噪；口型与音轨天然对齐——后期混音可直接分段增益，无需降噪。

## 五、角色一致性策略（结合 issue #121 教训）

**官方 issue #121（2026-08-23，open）报告**：短剧生产用例中 ti2vid 人脸漂移、identity-lock 类参数被静默丢弃、面部表情自发突变。

**hqwc.cn 实战补充**：2.5 keyframe 模式生成中角色会消失——推荐**先合成角色图再 img2vid**（reference 模式用角色图锚定），而非直接 keyframe。

**制片厂对策**（V0 已沉淀 + 本次校准）：
1. 提示词层：显式 identity lock 描述（年龄/发型/服饰三锚点），每镜重复
2. 素材层：优先 reference 模式 + 角色参考图（`<Picture N>` 声明用途）
3. 验收层：角色一致性 QC 四查（角色档案查/跨镜同一性查/性别漂移查/视角声明查）
4. 台词镜与非台词镜分离设计，降低单镜复杂度

## 六、已知质量雷区（写 prompt 前看）

| 雷区 | 证据 | 规避 |
|---|---|---|
| 2.5 画质：模糊/噪点/波纹条状/远景人脸崩坏 | issue #126（open） | 避免大远景人脸关键帧；近中景为主；验收抽帧放大查 |
| negative_prompt 反向吸引禁列元素 | issue #124（图像 2.1-flash 实证） | **不写负面词**，用正向描述排除（"a clean sky" 代替 "no clouds"） |
| 水面+光斑类画面出规则几何星形 | 制片厂 2026-10-06 实测（月光邮局 V09） | 换画面语言，Avoid 负面词拦不住 |
| 长镜头动作漂移 | issue #121 | 5s 短镜拼接为主，单镜单一动作 |
