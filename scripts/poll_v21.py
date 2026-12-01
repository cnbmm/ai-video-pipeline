# -*- coding: utf-8 -*-
"""v2.1：轮询下载 6 段新素材到 clips_v21/"""
import json, time, subprocess, io, os

BASE = r"C:\Users\17306\Desktop\astar-task\brand"
OUT = BASE + r"\tasks_v21.json"
CLIPS = BASE + r"\clips_v21"
os.makedirs(CLIPS, exist_ok=True)
_kd = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = [open(os.path.join(_kd, k), encoding="utf-8").read().strip() for k in ("agnes_a.key", "agnes.key")]

def curl_json(url, key):
    r = subprocess.run(["curl", "-s", "-m", "30", url, "-H", "Authorization: Bearer " + key],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}

def download(key, tid, path):
    r = subprocess.run(["curl", "-s", "-m", "180", "-L",
                        f"https://apihub.agnes-ai.cn/v1/videos/{tid}/content",
                        "-H", "Authorization: Bearer " + key, "-o", path],
                       capture_output=True, text=True, timeout=220)
    return os.path.exists(path) and os.path.getsize(path) > 300000

with io.open(OUT, encoding="utf-8") as f:
    tasks = json.load(f)

deadline = time.time() + 110
while time.time() < deadline:
    pending = False
    changed = False
    for sid in sorted(tasks):
        t = tasks[sid]
        path = CLIPS + f"\\{sid}.mp4"
        if t.get("downloaded") or os.path.exists(path):
            continue
        pending = True
        tid = t.get("id")
        if not tid:
            continue
        key = KEYS[t.get("key_index", 0)]
        d = curl_json(f"https://apihub.agnes-ai.cn/v1/videos/{tid}", key)
        st = d.get("status", "?")
        if st == "completed":
            if download(key, tid, path):
                t["downloaded"] = True
                changed = True
                print(f"{sid}: downloaded ({os.path.getsize(path)//1024}KB)", flush=True)
            else:
                print(f"{sid}: download failed", flush=True)
        elif st == "failed":
            t["status"] = "failed"
            changed = True
            print(f"{sid}: FAILED", flush=True)
        else:
            print(f"{sid}: {st} {d.get('progress')}%", flush=True)
        time.sleep(2)
    if changed:
        with io.open(OUT, "w", encoding="utf-8") as f:
            json.dump(tasks, f, ensure_ascii=False, indent=1)
    if not pending:
        print("V21_CLIPS_READY", flush=True)
        break
    time.sleep(15)
