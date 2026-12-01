# -*- coding: utf-8 -*-
"""品牌片：轮询任务并下载到 clips_brand/segNN.mp4"""
import json, time, subprocess, io, os

BASE = r"C:\Users\17306\Desktop\astar-task\brand"
OUT = BASE + r"\tasks_brand.json"
CLIPS = BASE + r"\clips_brand"
os.makedirs(CLIPS, exist_ok=True)
KEY = open(r"C:\Users\17306\Desktop\astar-task\agnes.key", encoding="utf-8").read().strip()

def curl_json(url):
    r = subprocess.run(["curl", "-s", "-m", "30", url, "-H", "Authorization: Bearer " + KEY],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}

def download(tid, path):
    r = subprocess.run(["curl", "-s", "-m", "180", "-L",
                        f"https://apihub.agnes-ai.cn/v1/videos/{tid}/content",
                        "-H", "Authorization: Bearer " + KEY, "-o", path],
                       capture_output=True, text=True, timeout=220)
    return os.path.exists(path) and os.path.getsize(path) > 500000

with io.open(OUT, encoding="utf-8") as f:
    tasks = json.load(f)

deadline = time.time() + 110
while time.time() < deadline:
    pending = False
    changed = False
    for sid in sorted(tasks, key=int):
        t = tasks[sid]
        path = CLIPS + f"\\seg{int(sid):02d}.mp4"
        if t.get("downloaded") or os.path.exists(path):
            continue
        pending = True
        tid = t.get("id")
        if not tid:
            continue
        d = curl_json(f"https://apihub.agnes-ai.cn/v1/videos/{tid}")
        st = d.get("status", "?")
        if st == "completed":
            if download(tid, path):
                t["downloaded"] = True
                changed = True
                print(f"seg {sid}: downloaded", flush=True)
            else:
                print(f"seg {sid}: download failed, retry later", flush=True)
        elif st == "failed":
            t["status"] = "failed"
            changed = True
            print(f"seg {sid}: FAILED: {str(d.get('error'))[:100]}", flush=True)
        else:
            print(f"seg {sid}: {st} {d.get('progress')}%", flush=True)
        time.sleep(2)
    if changed:
        with io.open(OUT, "w", encoding="utf-8") as f:
            json.dump(tasks, f, ensure_ascii=False, indent=1)
    if not pending:
        print("ALL_CLIPS_READY", flush=True)
        break
    time.sleep(15)
