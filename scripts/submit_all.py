# -*- coding: utf-8 -*-
"""批量提交视频生成任务：15 段 x 12s，带限流退避，任务ID落盘"""
import json, time, subprocess, sys, io

API = "https://apihub.agnes-ai.cn/v1/videos"
KEY = os.environ.get("AGNES_API_KEY", "")  # 从环境变量读取，勿硬编码
OUT = r"C:\Users\17306\Desktop\astar-task\tasks.json"

with io.open(r"C:\Users\17306\Desktop\astar-task\storyboard.json", encoding="utf-8") as f:
    sb = json.load(f)

style = sb["style_suffix"]
try:
    with io.open(OUT, encoding="utf-8") as f:
        tasks = json.load(f)
except Exception:
    tasks = {}

def curl_post(prompt):
    body = json.dumps({
        "model": "agnes-video-2.5-flash",
        "prompt": prompt,
        "seconds": "12",
        "mode": "text",
        "size": "720P",
        "aspect_ratio": "16:9",
    })
    r = subprocess.run([
        "curl", "-s", "-m", "60", "-X", "POST", API,
        "-H", "Authorization: Bearer " + KEY,
        "-H", "Content-Type: application/json",
        "-d", body,
    ], capture_output=True, text=True, encoding="utf-8", timeout=90)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"code": "curl_error", "message": r.stdout[:200]}

for seg in sb["segments"]:
    sid = str(seg["id"])
    if sid in tasks and tasks[sid].get("id"):
        print(f"seg {sid}: already submitted", flush=True)
        continue
    prompt = seg["prompt"].rstrip(".") + ", " + style
    for attempt in range(8):
        resp = curl_post(prompt)
        if resp.get("id"):
            tasks[sid] = {"id": resp["id"], "status": resp.get("status", "queued")}
            print(f"seg {sid}: submitted {resp['id']}", flush=True)
            break
        code = resp.get("code") or resp.get("error", {}).get("code", "")
        print(f"seg {sid}: attempt {attempt} failed: {code} {str(resp)[:120]}", flush=True)
        time.sleep(45 if "rate" in str(resp).lower() else 20)
    else:
        tasks[sid] = {"id": None, "status": "failed_to_submit"}
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=1)
    time.sleep(12)  # 段间节奏，避免网关限流

print("ALL DONE", flush=True)
