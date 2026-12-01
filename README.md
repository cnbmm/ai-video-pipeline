# AI 视频生成流水线 —— 双 Agent 协作（导演 + 执行者）

> 由两个 AI Agent 端到端完成的 3 分钟成片：**导演 Agent**（DSH / DeepSeek Harness）负责创意分镜与声音设计，**执行者 Agent**（ZCode）负责 API 落地、批量生成、响度统一与拼接成片。
>
> 最终成片 `final_video_with_sound.mp4`（3 分 04 秒 · 720P · AAC 立体声，112MB）因体积原因未随本公开仓库迁移，完整生成流程见下文，可一键复现。

## 成片

| 文件 | 说明 |
| --- | --- |
| `videos/final_video_with_sound.mp4` | **交付版**：15 段带原生音轨，响度统一 -14 LUFS，段首尾淡化（112MB，未随公开仓迁移） |
| `videos/final_video_silent_reference.mp4` | 无声对照版（首跑产出，画面相同） |

故事：数字城市中，粒子光点智能体与光鲸相遇、协作建桥、共渡"错误风暴"、迎来黎明——片尾两者并肩俯瞰整座光之城。

## 工作流架构

```
用户需求 ──► T0 计时
   │
   ├─► 导演 Agent（DSH）
   │     · 角色互换出题/出创意：分镜表、逐段提示词、声音设计方案
   │
   └─► 执行者 Agent（ZCode）
         ① API 探测：模型能力 / 参数 / 限流节奏          （config/）
         ② 分镜落地：storyboard.json（画面+音效+全局基线）
         ③ 批量提交：submit_audio.py（限流退避，任务ID落盘）
         ④ 轮询下载：poll_audio.py（/v1/videos/{id} → /content）
         ⑤ 终剪合成：final_cut_audio.py（ffmpeg loudnorm + fade + concat）
         ▼
      final_video_with_sound.mp4 ──► 时长/响度/音轨校验 ──► 交付
```

## AGNES 视频 API 要点（agnes-video-2.5 系列 · 2026-10 官方文档勘误版）

> 2026-10-13 按官方文档全网整理勘误升级；完整参数/提示词工程/缺陷台账见 [`docs/agnes-video-2.5/`](docs/agnes-video-2.5/)（5 篇喂料包）。

| 事项 | 结论 |
| --- | --- |
| 端点 | `POST https://apihub.agnes-ai.com/v1/videos`（官方 .com 基址；本仓首跑实测 .cn 亦可用，但 **.cn / .com 是两套独立账户体系**，key 不通用） |
| mode | **`text`**（文生视频）；`keyframe` / `reference` 为图生视频与引用模式，三模式互斥 |
| 时长 | `seconds` 为**字符串**，`"4"`~`"12"`，单段上限 12 秒 |
| size | 2.5-flash **仅 `720P`**（16:9 → 1280×704）；`1080P`/`1K`/`2K` 仅 2.5 标准版支持。**不是** `1280x720` 像素写法，会 400 |
| 轮询 ⚠️ | 2.5 系列（含 flash）官方查询通道：`GET /agnesapi?video_id=<VIDEO_ID>&model_name=agnes-video-2.5-flash`——**keyframe / reference 模式必带 model_name**，否则查不到；`GET /v1/videos/{task_id}` 是 **v2.0 系列**通道（本仓 2026-09 在 .cn 端点 mode:text 下实测可用，属双通道并存；新项目优先 /agnesapi，轮询器静默漏收多因通道用错） |
| 判定 | 完成与否以 `status` + 顶层 `url` 为准；`internal_status` / `internal_progress` 是内部字段，不作判据 |
| 限流 | 免费档实测约 **60~90 秒放行一个任务**，429 指数退避；503 = `video_queue_full` 队列拥堵（官方 issue #142，2.5-flash 持续性拥堵），错峰或降级 v2.0 通道 |
| **原生音轨** | 无显式音频参数：`Audio: ...` 写进 prompt 出环境音（实测 4.6MB → 9.4MB 出 `soun` 轨）；**中文台词人声**写 `speaks clearly in Mandarin Chinese: "台词"`，2026-10 实证可口型同步生成 |
| 计费 | flash **$0/s 限时免费**；2.5 标准版 720P $0.025/s、1080P/1K $0.040/s、2K $0.055/s（输入视频秒数计入计费时长） |

3 分钟成片 = 15 段 × 12 秒。服务端**并行生成**：15 段全部提交后约 15~20 分钟全部出炉，瓶颈在免费档的提交限流（约 20 分钟）。

## 拼接工艺

- **响度统一**：每段 `loudnorm=I=-14:TP=-1.5:LRA=11`（终检 mean_volume -14.6dB）
- **防爆音**：段首 0.15s 淡入、段尾 0.4s 淡出（用首尾淡化替代跨段 xfade，**保证声画零漂移**）
- **无损拼接**：同参数重编码后 `concat demuxer -c copy`
- **为什么不用 OpenCV 拼有声版**：cv2 只重写画面帧、会**丢掉音轨**；cv2 版分块拼接器保留在 `scripts/stitch.py`（用于无声版，顺带解决单进程大内存累积 OOM 问题——每块 4 段独立子进程 + 两两归并）

## 快速开始

```bash
export AGNES_API_KEY=sk-xxxx        # 密钥从环境变量读取，仓库内无任何硬编码密钥
pip install imageio-ffmpeg          # 提供静态 ffmpeg（响度/淡化/拼接用）
pip install opencv-python           # 仅无声版 cv2 拼接器需要

python scripts/submit_audio.py      # 提交 15 段生成任务（限流退避，可中断续跑）
python scripts/poll_audio.py        # 轮询并下载（反复执行直到 ALL_CLIPS_READY）
python scripts/final_cut_audio.py   # 响度统一 + 淡化 + 拼接 + 校验
```

## 踩坑记录

1. **文生视频默认静音**：不写 `Audio:` 提示就是无声视频——声音设计必须显式进 prompt。
2. `seconds` 是字符串：传数字直接 400（`cannot unmarshal number ... of type string`）。
3. mode 参数无效值报 `invalid mode`，但网关限流 429 会抢在参数校验前返回，容易误判有效值——以官方 swagger 为准。
4. cv2 单进程长拼接会累积内存直至 OOM（5.0.0 实测 2.7MB 分配失败）：分块 + 子进程隔离解决。
5. concat `-c copy` 要求各段编码参数严格一致：统一用同一 ffmpeg、同一编码参数重编码后再拼。

## 目录结构

```
├── videos/                 # 成片（交付版 + 无声对照版；未随公开仓迁移）
├── scripts/                # 全流程脚本（密钥走环境变量）
├── config/                 # 两版分镜（无声版 / 有声版）
├── docs/                   # Agnes Video 2.5 API 参考文档（官方口径 × 实战，5 篇）
├── results/                # 拼接校验报告
└── README.md
```

## 耗时构成（首跑实测，总 176 分钟）

| 环节 | 耗时 | 备注 |
| --- | --- | --- |
| API 参数摸索 | ~40 min | 文档与 .cn 端点参数有出入，靠 swagger 定位 |
| 批量提交（免费限流） | ~45 min | 硬瓶颈：~90s/任务 |
| 模型生成 | ~45 min | 服务端并行，与提交重叠 |
| 下载 + 拼接 | ~15 min | 含一次 OOM 修复 |
| 执行方工具故障 | ~30 min | 与流水线无关，如实记录 |

> 参数熟练后复跑：**约 35~40 分钟**（限流为下限）；付费档放开限流预计 **10 分钟内**。
