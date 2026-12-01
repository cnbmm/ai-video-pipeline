# Agnes Video 生态动态与已知缺陷台账

> 来源：官方 GitHub issues（2026-10-13 抓取）+ 社区仓库扫描（7 个仓库）+ 第三方页面
> 定位：制片厂选型与排期风控依据。所有缺陷条目均带来源与状态。

## 一、官方 GitHub Issues 视频相关动态（agnes-ai/agnes-api）

| Issue | 日期 | 状态 | 内容 | 对制片厂的影响 |
|---|---|---|---|---|
| #142 | 2026-10-10 | **open** | agnes-video-2.5-flash 持续 503 video_queue_full | 拥堵是系统性已知问题，非我方 key 问题；深夜窗口可达 2h+（与我们 10-12 实测吻合）；排期预留换通道余量 |
| #126 | 2026-08-28 | open | 2.5 画质：模糊、噪点、波纹条状、远景人脸崩坏 | 大远景人脸镜头高风险；抽帧 QC 必查 |
| #121 | 2026-08-23 | open | ti2vid 人脸漂移；identity-lock 参数被静默丢弃；表情自发突变 | 角色一致性靠 prompt+参考图双保险，不能依赖参数 |
| #124 | 2026-08-26 | open | negative_prompt 反向吸引被排除元素（图像模型实证） | 全系提示词不写负面词 |
| #139 | 2026-09-17 | closed | TokenPlan key 401 回归（写通道） | 已修复；遇 401 先查平台状态再查自己 key |
| #137 | 2026-09-11 | — | token plan tps 问题 | 大批量生产注意吞吐 |

## 二、社区仓库盘点（2026-10 扫描）

| 仓库 | 定位 | 关键增量 |
|---|---|---|
| kangarooking/agnes-free-model-skills | 三件套（text/image/video skill，Codex 目录规范） | v2.0 参数体系权威复述：num_frames 必须 8n+1 且 ≤441，推荐 81/121/161/241/441；默认 1152x768@24fps；**v2.0 存在 keyframes 模式**（双图首尾过渡） |
| Yacey/agnes-ai-generation-skill | 全能封装（text/image/video 统一 CLI + smoke-test） | video 子命令四模式：text/image/multi-image/keyframes；凭据环境变量三选一 AGNES_API_KEY/AGNES_TOKEN/APIHUB_AGNES_API_KEY |
| 16nic/comfyui-agnes-ai | ComfyUI 节点 | 节点层 quality 参数 1K/2K 独立暴露；视频模型多选 |
| smithwhere/xfg-skills-agnes | v2.0 ti2vid 参数体系 | 与官方 v2.0 口径一致，无新增 |
| fengtai227-hash/agnes-multimodal | 双引擎设计（v2.0 免费 + 2.5-flash 限时免费） | 明确 2.5 **不接受** num_frames/width/height/fps/negative_prompt（传即 400）——与官方文档互证 |
| 1038lab/Agnes-AI | API 汇总 | 出现第 4 种 mode `img2video`——与官方三模式矛盾，疑混入旧版口径，**不采信** |
| Ryderey/agnes-media-skill | 官方提示词最佳实践搬运 | 六要素模板同源 |

## 三、第三方页面过时信息（不采信清单）

| 信息 | 来源 | 裁决 |
|---|---|---|
| 960P 档位（$0.04/s，输出 1706x960） | glbgpt.com、piax.org 等中转页 | **已取消**：官方现行档位仅 720P/1080P/1K/2K，传 960P 报 400。第三方页面未更新 |
| 免费 RPM 20 | 官方 QA wiki（2026-07-16 修订） | 与 2026-09-23 公告"免费文本降 RPM 10"并存——文本按 10 保守规划，视频按 20 试探，实测为准 |
| img2video 模式 | 1038lab | 官方三模式之外，不采信 |

## 四、端点体系梳理（两代并存）

| 通道 | 提交 | 查询 | 适用 |
|---|---|---|---|
| v2.0 | POST /v1/videos（num_frames 体系） | GET /v1/videos/{task_id} | 免费档主力（制片厂现行） |
| 2.5 系列 | POST /v1/videos（seconds 体系） | GET /agnesapi?video_id=&model_name= | Flash 免费 + 标准版付费 |

注意：2.5 的 keyframe/reference 模式查询**必须带 model_name**，纯 video_id 查询仅 text 模式有效——排查"任务查不到"先检查查询通道是否用对。

## 五、域名与账户体系（制片厂既有实测，本次再确认）

- `apihub.agnes-ai.com`（TokenPlan 组）与 `apihub.agnes-ai.cn` 是**独立账户体系**，key 不通用
- `api.agnes-ai.cn` 官方端点为另一体系（PythonAnywhere 免费档出站白名单外）
- 任务按 key 账户隔离：A key 提交的任务 B key 查询报 task_not_exist——轮询器必须携带与提交一致的 key
