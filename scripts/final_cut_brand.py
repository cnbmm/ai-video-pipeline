# -*- coding: utf-8 -*-
"""品牌片终剪：loudnorm -14 LUFS + 淡化 + 48kHz AAC + concat，按导演工艺"""
import json, os, glob, subprocess, io

BASE = r"C:\Users\17306\Desktop\astar-task\brand"
FF = r"C:\Users\17306\AppData\Local\Programs\Python\Python312\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
CLIPS = sorted(glob.glob(BASE + r"\clips_brand\seg*.mp4"))
NORM = BASE + r"\norm_brand"
FINAL = BASE + r"\final_brand_film.mp4"
os.makedirs(NORM, exist_ok=True)

if not CLIPS:
    raise SystemExit("no clips yet")

# 1) 每段：响度 -14 LUFS + 淡入淡出 + 统一重编码（48kHz AAC，导演工艺要求）
list_file = BASE + r"\concat_brand.txt"
with io.open(list_file, "w", encoding="ascii") as lf:
    for p in CLIPS:
        out = NORM + "\\n_" + os.path.basename(p)
        if not os.path.exists(out):
            # S28 是 10s 段，淡出起点 9.6s；其余 8s 段为 7.6s
            fade_out_st = "9.6" if "seg28" in p else "7.6"
            cmd = [FF, "-y", "-i", p,
                   "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.15,afade=t=out:st={fade_out_st}:d=0.4",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                   "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                   "-video_track_timescale", "24000", out]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=300)
            if r.returncode != 0:
                print(r.stderr[-500:], flush=True)
                raise SystemExit("ffmpeg norm failed on " + p)
            print("norm ok:", os.path.basename(p), flush=True)
        lf.write("file '" + out.replace("\\", "/") + "'\n")

# 2) concat 无损拼接
r = subprocess.run([FF, "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", FINAL],
                   capture_output=True, text=True, encoding="utf-8", timeout=300)
if r.returncode != 0:
    print(r.stderr[-800:], flush=True)
    raise SystemExit("concat failed")

# 3) 校验
size = os.path.getsize(FINAL)
with open(FINAL, "rb") as f:
    data = f.read(4 * 1024 * 1024)
    f.seek(-2 * 1024 * 1024, 2)
    data += f.read()
has_audio = b"soun" in data
r = subprocess.run([FF, "-i", FINAL, "-af", "volumedetect", "-f", "null", "-"],
                   capture_output=True, text=True, encoding="utf-8", timeout=600)
info = [l for l in r.stderr.splitlines() if ("time=" in l or "mean_volume" in l or "Duration" in l)]
print(f"FINAL: {FINAL}", flush=True)
print(f"size={size/1e6:.1f}MB has_audio={has_audio}", flush=True)
for l in info:
    print(" ", l.strip()[:160], flush=True)
with open(BASE + r"\final_report.json", "w", encoding="utf-8") as f:
    json.dump({"final": FINAL, "size_mb": round(size / 1e6, 1), "has_audio": has_audio,
               "clips": len(CLIPS), "log": info}, f, ensure_ascii=False, indent=1)
