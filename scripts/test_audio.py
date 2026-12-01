# -*- coding: utf-8 -*-
"""等待音频测试段完成 → 下载 → 检查是否含音轨"""
import json, time, subprocess, io, os

BASE = r"C:\Users\17306\Desktop\astar-task"
TID = "task_YDcu12KACmOtNV4HdFOy26i3ZRHxlIYC"
KEY = os.environ.get("AGNES_API_KEY", "")  # 从环境变量读取，勿硬编码

def poll():
    r = subprocess.run(["curl", "-s", "-m", "30",
                        f"https://apihub.agnes-ai.cn/v1/videos/{TID}",
                        "-H", "Authorization: Bearer " + KEY],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    return json.loads(r.stdout)

for i in range(40):
    d = poll()
    st, pr = d.get("status"), d.get("progress")
    print(f"[{i}] {st} {pr}%", flush=True)
    if st == "completed":
        break
    if st == "failed":
        print("FAILED:", str(d.get("error"))[:200], flush=True)
        raise SystemExit(1)
    time.sleep(15)

path = BASE + r"\clips\audio_test.mp4"
r = subprocess.run(["curl", "-s", "-m", "180", "-L",
                    f"https://apihub.agnes-ai.cn/v1/videos/{TID}/content",
                    "-H", "Authorization: Bearer " + KEY, "-o", path],
                   capture_output=True, text=True, timeout=220)
print("size:", os.path.getsize(path), flush=True)

# 检查 mp4 是否含音轨（扫描 handler type 'soun'）
with open(path, "rb") as f:
    data = f.read()
has_audio = b"soun" in data
has_video = b"vide" in data
print(f"audio track: {has_audio}, video track: {has_video}", flush=True)
