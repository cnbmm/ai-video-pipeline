# -*- coding: utf-8 -*-
"""v2.1 迭代：6 段新素材提交（OP / S09'/S14'/S24' / ED1 / ED2），双令牌轮换"""
import json, time, subprocess, io, os

BASE = r"C:\Users\17306\Desktop\astar-task\brand"
_kd = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = [open(os.path.join(_kd, k), encoding="utf-8").read().strip() for k in ("agnes_a.key", "agnes.key")]
API = "https://apihub.agnes-ai.cn/v1/videos"
OUT = BASE + r"\tasks_v21.json"

SEGS = [
  {"id": "OP", "seconds": "10", "prompt": "Over the dark-teal digital void ocean, a storm of molten-gold particles spirals upward and forges a giant glowing claw-print emblem in the sky; a majestic swan-goose made of golden particles streaks through the emblem leaving a light trail; lightning traces the claw shape, then everything settles into calm darkness with generous empty margins, slow push-in then stillness, cinematic brand-film CGI, snow-white and ink-blue palette with molten-gold accents, Song-dynasty Chinese aesthetic fused with holographic futurism, volumetric god rays, ultra-detailed, elegant epic mood. Audio: thunder crack, guzheng sweep, brand theme intro, no dialogue"},
  {"id": "S09b", "seconds": "8", "prompt": "The golden stardust whale touches the main spire and it becomes a golden radar sweeping a glowing map of China, light rings expanding as beacons ignite across nineteen provinces; behind the map a giant translucent claw-print emblem rotates slowly like a guardian watermark, each beacon flaring brighter as the radar arm passes; top-down camera tilting up to reveal the emblem, cinematic brand-film CGI, snow-white and ink-blue palette with molten-gold accents, Song-dynasty futurism, volumetric god rays, elegant epic mood. Audio: sonar ping rhythm, radar sweep shimmer, mounting discovery motif"},
  {"id": "S14b", "seconds": "6", "prompt": "A swarm of tiny boxy firefly drones arrives, each shell now marked with a tiny glowing claw-print insignia, settling into the crystal towers like birds into nests as windows light up one by one in warm gold; gentle lateral dolly past the lit windows, cinematic brand-film CGI, snow-white and ink-blue palette with molten-gold accents, holographic futurism, volumetric god rays, elegant warm mood. Audio: tiny swarm buzz-chirps, window chimes, cozy warm pad"},
  {"id": "S24b", "seconds": "6", "prompt": "God-view over the dark land dotted with countless tiny glowing workbenches; overhead, the natural stars slowly rearrange into a faint golden claw-print constellation watching over the galaxy of lights; slow majestic descent, cinematic brand-film CGI, ink-blue land molten-gold workbench galaxy, Song-dynasty futurism, volumetric god rays, elegant epic mood. Audio: thousands of tiny desk chimes merging into one chord, celestial shimmer"},
  {"id": "ED1", "seconds": "6", "prompt": "A formation of golden particle geese glides across a dusk sky above the finished crystal city, trailing ribbons of light that dissolve into drifting gold dust, calm wide frame with open sky reserved above the flock, gentle lateral tracking, cinematic brand-film CGI, ink-blue dusk with molten-gold flock, volumetric god rays, elegant serene mood. Audio: soft wing beats, peaceful theme reprise, wind"},
  {"id": "ED2", "seconds": "10", "prompt": "On black, streams of molten-gold particles converge into the claw-print emblem, the golden goose circles it once and dissolves into the emblem, which pulses once like a heartbeat and settles into elegant stillness with wide empty margins, cinematic brand-film CGI, molten-gold emblem on ink-black, volumetric glow, ultra-detailed, monumental elegant mood. Audio: single heartbeat, final guzheng chord, long fade-out hum"},
]

try:
    with io.open(OUT, encoding="utf-8") as f:
        tasks = json.load(f)
except Exception:
    tasks = {}

def curl_post(key, prompt, seconds):
    body = json.dumps({"model": "agnes-video-2.5-flash", "prompt": prompt,
                       "seconds": seconds, "mode": "text", "size": "720P", "aspect_ratio": "16:9"})
    r = subprocess.run(["curl", "-s", "-m", "60", "-X", "POST", API,
                        "-H", "Authorization: Bearer " + key,
                        "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True, encoding="utf-8", timeout=90)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"code": "curl_error", "message": r.stdout[:200]}

ki = 0
for seg in SEGS:
    sid = seg["id"]
    if sid in tasks and tasks[sid].get("id"):
        print(f"{sid}: already submitted", flush=True)
        continue
    ok = False
    for attempt in range(12):
        key = KEYS[ki % len(KEYS)]
        resp = curl_post(key, seg["prompt"], seg["seconds"])
        if resp.get("id"):
            tasks[sid] = {"id": resp["id"], "key_index": ki % len(KEYS), "seconds": seg["seconds"]}
            print(f"{sid}: submitted via key{ki % len(KEYS)} {resp['id']}", flush=True)
            ok = True
            ki += 1
            break
        low = str(resp).lower()
        if "rate" in low:
            ki += 1
        print(f"{sid}: attempt {attempt} failed: {str(resp)[:90]}", flush=True)
        time.sleep(35 if "rate" in low else 15)
    if not ok:
        tasks[sid] = {"id": None, "status": "failed_to_submit"}
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=1)
    time.sleep(8)
print("V21 ALL SUBMITTED", flush=True)
