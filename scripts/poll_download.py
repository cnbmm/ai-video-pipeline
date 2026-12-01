# -*- coding: utf-8 -*-
"""轮询所有任务，下载完成的片段到 clips/segNN.mp4"""
import json, time, subprocess, io, os

BASE = r"C:\Users\17306\Desktop\astar-task"
OUT = BASE + r"\tasks.json"
PROBE_ID = "task_bniPBx15M0pJv2NeW2W1Y3lmwmo5l6r3"

def curl_json(url):
    r = subprocess.run(["curl", "-s", "-m", "30", url,
                        "-H", "Authorization: Bearer " + os.environ.get("AGNES_API_KEY", "") + ""],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}

def download(task_id, path):
    url = f"https://apihub.agnes-ai.cn/v1/videos/{task_id}/content"
    r = subprocess.run(["curl", "-s", "-m", "180", "-L", url,
                        "-H", "Authorization: Bearer " + os.environ.get("AGNES_API_KEY", "") + "",
                        "-o", path], capture_output=True, text=True, timeout=220)
    return os.path.exists(path) and os.path.getsize(path) > 100000

with io.open(OUT, encoding="utf-8") as f:
    tasks = json.load(f)

# 探针作为 seg00
if not os.path.exists(BASE + r"\clips\seg00.mp4"):
    if download(PROBE_ID, BASE + r"\clips\seg00.mp4"):
        print("seg00 downloaded (probe)", flush=True)

deadline = time.time() + 110  # 单轮最长约110秒，由外层反复调用
while time.time() < deadline:
    all_done = True
    changed = False
    for sid in sorted(tasks, key=int):
        t = tasks[sid]
        path = BASE + f"\\clips\\seg{int(sid):02d}.mp4"
        if t.get("downloaded") or os.path.exists(path):
            continue
        all_done = False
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
            print(f"seg {sid}: FAILED upstream: {str(d.get('error'))[:100]}", flush=True)
        else:
            print(f"seg {sid}: {st} {d.get('progress')}%", flush=True)
        time.sleep(2)
    if changed:
        with io.open(OUT, "w", encoding="utf-8") as f:
            json.dump(tasks, f, ensure_ascii=False, indent=1)
    if all_done:
        print("ALL_CLIPS_READY", flush=True)
        break
    time.sleep(15)
