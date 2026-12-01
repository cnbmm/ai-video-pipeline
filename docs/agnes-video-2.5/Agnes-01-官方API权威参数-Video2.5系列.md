# Agnes Video 2.5 系列权威参数手册（官方口径）

> 来源：官方文档站 agnes-ai.com/zh-Hans/docs/agnes-video-25 及 agnes-video-25-flash（2026-10-13 抓取全文）
> 定位：制片厂调用 2.5 系列的唯一权威参数依据。与 v2.0 参数体系完全不同，混用即 400。

## 一、两代参数体系对照（最重要）

| 维度 | agnes-video-v2.0（免费档） | agnes-video-2.5 / 2.5-flash |
|---|---|---|
| 时长 | `num_frames`（8n+1，≤441，241帧=10s@24fps） | `seconds`（字符串 `"4"`–`"12"`，默认 `"5"`） |
| 分辨率 | `width`/`height` 像素（须 64 倍数） | `size` 档位字符串：`"720P"/"1080P"/"1K"/"2K"`（Flash 仅 720P） |
| 画幅 | 由 width/height 隐含 | `aspect_ratio`：`21:9/16:9/4:3/1:1/3:4/9:16`，默认 16:9 |
| 模式 | `mode: text/ti2vid/keyframes` | `mode: text/keyframe/reference` |
| 帧率 | `frame_rate` 可传 | 不支持（传 fps 报 400） |
| 负面词 | `negative_prompt` 部分通道接受 | 不支持（传即 400） |
| 提交端点 | POST /v1/videos | POST /v1/videos（同名） |
| 查询端点 | GET /v1/videos/{task_id} | **GET /agnesapi?video_id=&model_name=**（专用通道，见第四节） |

**铁律**：给 2.5 传 `num_frames/width/height/fps/negative_prompt/quality` 任一字段 → 400 拒绝。给 v2.0 传 `seconds/size/aspect_ratio` → 不生效或 400。

## 二、agnes-video-2.5 标准版参数

### 公共参数
| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| model | string | 是 | `agnes-video-2.5` |
| prompt | string | 是 | 参考模式可用 `<Picture N>`/`<Audio N>`/`<Video N>` 占位符 |
| mode | string | 是 | `text` / `keyframe` / `reference` |
| seconds | string | 否 | `"4"`–`"12"`，默认 `"5"` |
| size | string | 否 | `"720P"/"1080P"/"1K"/"2K"` |
| aspect_ratio | string | 否 | 默认 `16:9` |
| seed | integer | 否 | 同种子可提高复现性 |
| n | integer | 否 | 仅支持 1 |

### 模式专用参数与互斥规则
| mode | 用途 | 必需 | 不允许 |
|---|---|---|---|
| text | 纯文生视频 | 无 | first_frame/last_frame/images/audios/videos 全部禁止 |
| keyframe | 首尾帧控制 | first_frame 与 last_frame 至少一个 | images/audios/videos 禁止 |
| reference | 图/音/视频参考生成 | images/audios/videos 至少一类非空 | first_frame/last_frame 禁止 |

- `keyframe` 语义：尽量保持输入图为真实首帧/尾帧（控制起止构图）
- `reference` 语义：素材作为内容/风格/动作/节奏参考，可能重新构图
- 参考视频对象字段：`url`（必填）、`start_seconds`（从参考视频第 N 秒读取）、`require_audio`（true 时片源必须带音轨否则请求失败）

### 不支持参数（传入返回 400）
`video_url`/`video_path`/`video_reference`（应改用 `videos[].url`）、`input_reference`/`reference_url`、`width`/`height`/`fps`/`num_frames`/`quality`/`num_inference_steps`、像素尺寸写法（如 `1280x720`）、`aspect_ratio: "auto"`、`n≠1`、mode 与媒体字段不匹配。

## 三、Flash 与标准版差异（校验在创建时执行，失败不建任务不扣费）

| 校验项 | Flash 规则 | 400 报错文案 |
|---|---|---|
| size | 仅 `"720P"` | `size must be 720P` |
| images | 最多 **5 张**（标准版 8 张） | `images length must not exceed 5` |
| audios | 最多 **3 段**（与标准版同） | `audios length must not exceed 3` |
| videos | **不支持**参考视频 | `videos is not supported` |

- 多错误并存时按 `size → images → audios → videos` 顺序返回首个错误
- Flash 复用 2.5 模型能力与异步接口，其余参数一致
- 价格：原价 $0.025/s，现 **$0/s 限时免费**

### Flash 输出像素表（size 固定 720P，由 aspect_ratio 决定）
| aspect_ratio | Flash 720P 输出 |
|---|---|
| 21:9 | **1680x720** |
| 16:9 | **1280x704**（注意是 704 不是 720！与 v2.0 同规格） |
| 4:3 | 960x720 |
| 1:1 | 720x720 |
| 3:4 | 720x960 |
| 9:16 | 720x1280 |

### 标准版输出像素表
| aspect_ratio | 720P | 1080P | 2K | 1K |
|---|---|---|---|---|
| 21:9 | 1470x630 | 2206x946 | 2940x1260 | — |
| 16:9 | 1280x720 | 1920x1080 | 2560x1440 | 1024x1024（固定） |
| 4:3 | 1112x834 | 1664x1248 | 2224x1668 | — |
| 1:1 | 960x960 | 1440x1440 | 1920x1920 | — |
| 3:4 | 834x1112 | 1248x1664 | 1668x2224 | — |
| 9:16 | 720x1280 | 1080x1920 | 1440x2560 | — |

（2K = 720P 宽高×2；1K 固定 1024x1024；实际以 API 响应为准）

## 四、任务查询通道（重大变化，与 v2.0 不同）

**推荐方式（全部模式适用）**：
```
GET https://apihub.agnes-ai.com/agnesapi?video_id=<VIDEO_ID>&model_name=agnes-video-2.5
GET https://apihub.agnes-ai.com/agnesapi?video_id=<VIDEO_ID>&model_name=agnes-video-2.5-flash
```

**仅 `mode:"text"` 可用**：`GET /agnesapi?video_id=<VIDEO_ID>`（不带 model_name）。
keyframe 和 reference 模式必须带 model_name，否则查不到。

- 状态流转：`queued → in_progress → completed / failed`，`progress` 0–100
- 判定标准：**以 `status` + 顶层 `url` 为准**；`internal_status`/`internal_progress` 是内部字段，不用于判断完成（即使是 pending/0）
- 建议 1–2 秒轮询一次；生产设最大轮询时长；429 用指数退避
- 创建响应保存 `video_id`（用于查询）；`id`/`task_id` 仅标识异步任务
- 完成响应字段：`url`（顶层）、`created_at/started_at/completed_at`、`expires_at`、`quality`（如 standard）、`error`（成功为 null）

## 五、参考素材硬限制

| 媒体 | 标准版 2.5 限制 | Flash 限制 |
|---|---|---|
| 图片 | ≤8 张；单张 <15MB；请求总大小 <50MB；宽高 256–5760px | ≤5 张 |
| 视频 | ≤1 个；时长 2–12s；单个 <50MB；帧率 24–60FPS | 不支持 |
| 音频 | ≤3 段；总时长 2–12s；单个 <15MB；总大小 <64MB | ≤3 段（同） |
| 总数 | 单次请求参考媒体总数 ≤12 个 | — |

所有媒体 URL 须可公开访问（Agnes 服务端要拉取），任务完成前保持有效。

## 六、计费规则（标准版）

**公式**：
```
总费用 = (输出秒数 + 输入视频秒数) × 分辨率单价
       + max(0, 图片数 - 5) × $0.005/张
```

| 档位 | 刊例价 |
|---|---|
| 720P | $0.025/秒 |
| 1080P | $0.040/秒 |
| 1K | $0.040/秒 |
| 2K | $0.055/秒 |

- 输入视频秒数**计入计费时长**（与输出秒数相加后按输出分辨率单价算）
- 输入图片前 5 张免费，第 6 张起 $0.005/张
- 官方示例：8s 720P + 3s 输入视频 + 7 张图 = (8+3)×0.025 + 2×0.005 = **$0.285**
- 积分计费结构相同，单价以平台展示为准
- Flash 限时免费期间输出秒数/输入秒数/参考图片均按 $0 计

## 七、错误码速查

| HTTP | 常见原因 | 处理 |
|---|---|---|
| 400 | 参数缺失/模式不匹配/时长画幅非法/不支持字段 | 对照第二节参数表 |
| 401/403 | Key 无效/过期/无权限 | 检查密钥（注意 issue #139 曾有 TokenPlan 写通道 401 回归） |
| 404 | video_id 不存在 | 用创建响应中的 video_id |
| 429 | RPM 超限（免费账号维度） | 指数退避 |
| 500 | 服务端错误 | 重试 |
| 502 | 本地网络问题（官方 QA wiki 口径） | 换网络重试 |
| 503 | 模型名错误（QA wiki）；video_queue_full 队列拥堵（issue #142：2.5-flash 持续性拥堵，系统性问题） | 换通道/错峰重试 |

## 八、账号维度限额（官方 QA wiki，2026-07-16 修订口径）

- 免费用户 RPM 20（按账号统计，非按 key）；4K 图片 RPM 1
- 网友 skill 记录 2026-09-23 公告称免费文本降为 RPM 10 —— 两个口径并存，以实测为准，生产按 10 保守规划
- 视频时长上限（v2.0 帧率口径）：24FPS ≤15s / 30FPS ≤10s / 60FPS ≤5s
- 尺寸倍数：图片模型边长须 16 倍数，视频模型边长须 64 倍数（500 报错常见根因）
- 输出无水印；免费与付费会员区别仅在 RPM
