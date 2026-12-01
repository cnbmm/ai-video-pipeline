# -*- coding: utf-8 -*-
"""带声音版：批量提交 15 段（prompt = 画面 + 音效 + 全局音频基线）"""
import json, time, subprocess, io

API = "https://apihub.agnes-ai.cn/v1/videos"
KEY = os.environ.get("AGNES_API_KEY", "")  # 从环境变量读取，勿硬编码
OUT = r"C:\Users\17306\Desktop\astar-task\tasks_audio.json"

with io.open(r"C:\Users\17306\Desktop\astar-task\storyboard_audio.json", encoding="utf-8") as f:
    sb = json.load(f)

style = sb["style_suffix"]
baseline = sb["audio_baseline"]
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
    r = subprocess.run(["curl", "-s", "-m", "60", "-X", "POST", API,
                        "-H", "Authorization: Bearer " + KEY,
                        "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True, encoding="utf-8", timeout=90)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"code": "curl_error", "message": r.stdout[:200]}

for seg in sb["segments"]:
    sid = str(seg["id"])
    if sid in tasks and tasks[sid].get("id"):
        print(f"seg {sid}: already submitted", flush=True)
        continue
    prompt = seg["prompt"].rstrip(".") + ", " + style + ". " + seg["audio"] + ". " + baseline
    for attempt in range(10):
        resp = curl_post(prompt)
        if resp.get("id"):
            tasks[sid] = {"id": resp["id"], "status": "queued"}
            print(f"seg {sid}: submitted {resp['id']}", flush=True)
            break
        low = str(resp).lower()
        print(f"seg {sid}: attempt {attempt} failed: {str(resp)[:110]}", flush=True)
        time.sleep(50 if "rate" in low else 20)
    else:
        tasks[sid] = {"id": None, "status": "failed_to_submit"}
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=1)
    time.sleep(12)

print("ALL SUBMITTED", flush=True)
