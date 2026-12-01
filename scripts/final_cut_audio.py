# -*- coding: utf-8 -*-
"""有声版终剪：每段响度统一 -14 LUFS + 首尾淡化 → concat 拼接 → 校验"""
import json, os, glob, subprocess, io

BASE = r"C:\Users\17306\Desktop\astar-task"
FF = r"C:\Users\17306\AppData\Local\Programs\Python\Python312\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
CLIPS = sorted(glob.glob(BASE + r"\clips_audio\seg*.mp4"))
NORM = BASE + r"\norm_audio"
FINAL = BASE + r"\final_video_with_sound.mp4"
os.makedirs(NORM, exist_ok=True)

if not CLIPS:
    raise SystemExit("no audio clips yet")

# 1) 每段：响度归一 + 开头 0.15s 淡入 + 结尾 0.3s 淡出（防爆音），重编码统一参数
list_file = BASE + r"\concat_audio.txt"
with io.open(list_file, "w", encoding="ascii") as lf:
    for p in CLIPS:
        out = NORM + "\\n_" + os.path.basename(p)
        if not os.path.exists(out):
            cmd = [FF, "-y", "-i", p,
                   "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.15,afade=t=out:st=11.8:d=0.4",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                   "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                   "-video_track_timescale", "24000", out]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=300)
            if r.returncode != 0:
                print(r.stderr[-500:], flush=True)
                raise SystemExit("ffmpeg norm failed on " + p)
            print("norm ok:", os.path.basename(p), flush=True)
        lf.write("file '" + out.replace("\\", "/") + "'\n")

# 2) concat（同参数编码，流复制零损耗）
r = subprocess.run([FF, "-y", "-f", "concat", "-safe", "0", "-i", list_file,
                    "-c", "copy", FINAL],
                   capture_output=True, text=True, encoding="utf-8", timeout=300)
if r.returncode != 0:
    print(r.stderr[-800:], flush=True)
    raise SystemExit("concat failed")

# 3) 校验：时长 + 是否含音轨
size = os.path.getsize(FINAL)
with open(FINAL, "rb") as f:
    head = f.read(4 * 1024 * 1024)
    f.seek(-2 * 1024 * 1024, 2)
    tail = f.read()
has_audio = (b"soun" in head) or (b"soun" in tail)

r = subprocess.run([FF, "-i", FINAL, "-f", "null", "-"],
                   capture_output=True, text=True, encoding="utf-8", timeout=600)
dur_line = [l for l in r.stderr.splitlines() if "time=" in l]
final_time = dur_line[-1].split("time=")[-1].split(" ")[0] if dur_line else "?"
print(f"FINAL: {FINAL}", flush=True)
print(f"size={size/1e6:.1f}MB duration={final_time} has_audio={has_audio}", flush=True)
with open(BASE + r"\stitch_report_audio.json", "w", encoding="utf-8") as f:
    json.dump({"final": FINAL, "size_mb": round(size / 1e6, 1),
               "duration": final_time, "has_audio": bool(has_audio),
               "clips": len(CLIPS)}, f, ensure_ascii=False, indent=1)
