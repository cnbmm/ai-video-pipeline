# -*- coding: utf-8 -*-
"""v2.1 终剪（final_cut_v3）：
1) 全部片段统一重编码（淡入淡出 + 48kHz，先不做响度）
2) 拼出 A/B 两版母带
3) 对母带做双 pass loudnorm（I=-14 TP=-1.5 LRA=7）+ alimiter 硬限 —— 视频流 copy，只重编码音频
"""
import json, os, glob, subprocess, io

BASE = r"C:\Users\17306\Desktop\astar-task\brand"
FF = r"C:\Users\17306\AppData\Local\Programs\Python\Python312\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
OLD = BASE + r"\clips_brand"      # 原 28 段（seg01..seg28）
NEW = BASE + r"\clips_v21"        # 新 6 段（OP/S09b/S14b/S24b/ED1/ED2）
NORM = BASE + r"\norm_v21"
os.makedirs(NORM, exist_ok=True)

def run(cmd, timeout=600):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    if r.returncode != 0:
        print(r.stderr[-600:], flush=True)
        raise SystemExit("ffmpeg failed")
    return r

def fade_out_start(path, nominal):
    # 文件实际时长可能漂移，按实际时长减 0.4s 更稳
    r = subprocess.run([FF, "-i", path, "-f", "null", "-"], capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    dur = 0.0
    import re
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    if m:
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return max(0.1, round(dur - 0.4, 2))

# 1) 统一预处理（所有用到的片段）：淡入淡出 + 48kHz + 统一编码，不做响度
def prepare(src, dst):
    if os.path.exists(dst):
        return
    st = fade_out_start(src, None)
    run([FF, "-y", "-i", src,
         "-af", f"afade=t=in:st=0:d=0.15,afade=t=out:st={st}:d=0.4,aresample=48000",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-video_track_timescale", "24000", dst])
    print("prepared:", os.path.basename(dst), flush=True)

need = []
order_A = (["OP"] + [f"seg{i:02d}" for i in range(1, 9)] + ["S09b"]
           + [f"seg{i:02d}" for i in range(10, 14)] + ["S14b"]
           + [f"seg{i:02d}" for i in range(15, 24)] + ["S24b"]
           + [f"seg{i:02d}" for i in range(25, 29)] + ["ED1", "ED2"])
order_B = (["OP"] + [f"seg{i:02d}" for i in range(1, 7)]          # 删 S07
           + [f"seg{i:02d}" for i in range(8, 14)]                 # seg08..seg13（seg09 换 S09b 在后面处理）
           )
# B 方案：删 S07/S22/S23；换芯同 A
order_B = (["OP"] + [f"seg{i:02d}" for i in range(1, 7)] + [f"seg{i:02d}" for i in range(8, 9)]
           + ["S09b"] + [f"seg{i:02d}" for i in range(10, 14)] + ["S14b"]
           + [f"seg{i:02d}" for i in range(15, 22)] + ["S24b"]
           + [f"seg{i:02d}" for i in range(25, 29)] + ["ED1", "ED2"])

def src_of(name):
    if name in ("OP", "ED1", "ED2", "S09b", "S14b", "S24b"):
        return NEW + f"\\{name}.mp4"
    return OLD + f"\\{name}.mp4"

for name in order_A + [n for n in order_B if n not in order_A]:
    prepare(src_of(name), NORM + f"\\p_{name}.mp4")

# 2) 拼母带（concat copy）
def assemble(order, tag):
    lst = BASE + f"\\concat_{tag}.txt"
    with io.open(lst, "w", encoding="ascii") as lf:
        for name in order:
            lf.write("file '" + (NORM + f"\\p_{name}.mp4").replace("\\", "/") + "'\n")
    master = BASE + f"\\master_{tag}.mp4"
    run([FF, "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", master], timeout=300)
    print(f"master_{tag} assembled", flush=True)
    return master

# seg09 原段在 A/B 中都被 S09b 替换；B 中 seg07/seg22/seg23 已剔除（见 order_B）
masterA = assemble(order_A, "A")
masterB = assemble(order_B, "B")

# 3) 双 pass loudnorm + alimiter（视频 copy）
def two_pass(master, out):
    # pass1: 测量
    r = subprocess.run([FF, "-y", "-i", master,
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", timeout=600)
    import re
    m = re.search(r"\{[\s\S]*?\}", r.stderr[r.stderr.find("Parsed_loudnorm"):] if "Parsed_loudnorm" in r.stderr else r.stderr)
    # 稳妥：取 stderr 中最后一个 JSON 块
    j = r.stderr
    idx = j.rfind("{")
    measured = json.loads(j[idx:j.rfind("}") + 1])
    ln = ("loudnorm=I=-14:TP=-1.5:LRA=7"
          f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
          f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
          f":offset={measured['target_offset']}"
          ":linear=true,alimiter=limit=0.84")
    run([FF, "-y", "-i", master, "-af", ln,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out], timeout=600)
    print("final:", os.path.basename(out), flush=True)

finalA = BASE + r"\final_brand_film_v21_A.mp4"
finalB = BASE + r"\final_brand_film_v21_B.mp4"
two_pass(masterA, finalA)
two_pass(masterB, finalB)

# 4) 校验
report = {}
for tag, f in (("A", finalA), ("B", finalB)):
    r = subprocess.run([FF, "-i", f, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", timeout=600)
    import re
    dur = re.search(r"Duration: ([\d:.]+)", r.stderr)
    mean = re.search(r"mean_volume: ([\-\d.]+) dB", r.stderr)
    mx = re.search(r"max_volume: ([\-\d.]+) dB", r.stderr)
    has_audio = False
    with open(f, "rb") as fh:
        fh.read(2 * 1024 * 1024); fh.seek(-1024 * 1024, 2)
        has_audio = b"soun" in fh.read()
    report[tag] = {"file": f, "duration": dur.group(1) if dur else "?",
                   "mean_db": mean.group(1) if mean else "?",
                   "max_db": mx.group(1) if mx else "?", "audio": has_audio,
                   "size_mb": round(os.path.getsize(f) / 1e6, 1)}
    print(tag, report[tag], flush=True)

with open(BASE + r"\final_report_v21.json", "w", encoding="utf-8") as f:
    json.dump({"planA_order": order_A, "planB_order": order_B, "verify": report,
               "process": "fade+48k per clip -> concat copy -> 2pass loudnorm I=-14 TP=-1.5 LRA=7 linear + alimiter 0.84"},
              f, ensure_ascii=False, indent=1)
print("V21 DONE", flush=True)
