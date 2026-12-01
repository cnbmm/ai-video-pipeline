# -*- coding: utf-8 -*-
"""品牌片批量提交：28 段，prompt = 画面 + 全局配器前缀 + 逐段音效 + 基线"""
import json, time, subprocess, io, os

API = "https://apihub.agnes-ai.cn/v1/videos"
_keyfile = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agnes.key")
KEY = os.environ.get("AGNES_API_KEY") or open(_keyfile, encoding="utf-8").read().strip()
BASE = r"C:\Users\17306\Desktop\astar-task\brand"
OUT = BASE + r"\tasks_brand.json"

with io.open(BASE + r"\storyboard_brand.json", encoding="utf-8") as f:
    sb = json.load(f)
prefix = sb["audio_prefix"]
baseline = sb["audio_baseline"]

try:
    with io.open(OUT, encoding="utf-8") as f:
        tasks = json.load(f)
except Exception:
    tasks = {}

def curl_post(prompt, seconds):
    body = json.dumps({
        "model": "agnes-video-2.5-flash",
        "prompt": prompt,
        "seconds": seconds,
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
    prompt = (seg["visual"].rstrip(".") + ". "
              + "Audio: " + prefix + ", " + seg["audio"] + ", " + baseline + ".")
    for attempt in range(10):
        resp = curl_post(prompt, seg["seconds"])
        if resp.get("id"):
            tasks[sid] = {"id": resp["id"], "status": "queued", "seconds": seg["seconds"]}
            print(f"seg {sid}: submitted {resp['id']} ({seg['seconds']}s)", flush=True)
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
