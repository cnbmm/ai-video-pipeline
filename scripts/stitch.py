# -*- coding: utf-8 -*-
"""cv2 拼接 16 段（探针 + 15 段）成 3 分钟成片，并校验时长
分块策略：每块 4 段在独立子进程内拼接（绕开单进程内存累积），
随后两两合并块，同样每个合并步骤独立子进程。
"""
import cv2, os, glob, json, subprocess, sys

BASE = r"C:\Users\17306\Desktop\astar-task"
CLIPS = sorted(glob.glob(BASE + r"\clips\seg*.mp4"))
FINAL = BASE + r"\final_video.mp4"
TMP = BASE + r"\tmp_parts"
os.makedirs(TMP, exist_ok=True)

if not CLIPS:
    raise SystemExit("no clips yet")

def probe_meta(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return fps, w, h

FPS, W, H = probe_meta(CLIPS[0])

def stitch_chunk(clip_list, out_path):
    """单个子进程内执行：拼接若干段为一个 part"""
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    vw = cv2.VideoWriter(out_path, fourcc, FPS, (W, H))
    assert vw.isOpened(), "VideoWriter open failed: " + out_path
    import gc
    for p in clip_list:
        cap = cv2.VideoCapture(p)
        n = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame.shape[1] != W or frame.shape[0] != H:
                frame = cv2.resize(frame, (W, H))
            vw.write(frame)
            n += 1
            if n % 60 == 0:
                gc.collect()
        cap.release()
        gc.collect()
        print(f"  {os.path.basename(p)} -> {n} frames", flush=True)
    vw.release()

def merge_two(a, b, out_path):
    """单个子进程内执行：把两个 part 首尾相接"""
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    vw = cv2.VideoWriter(out_path, fourcc, FPS, (W, H))
    assert vw.isOpened(), "merge VideoWriter open failed"
    import gc
    for src in (a, b):
        cap = cv2.VideoCapture(src)
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            vw.write(frame)
        cap.release()
        gc.collect()
        print(f"  merged {os.path.basename(src)}", flush=True)
    vw.release()

def run_py(code):
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        raise SystemExit("subprocess stitch failed")

if __name__ != "__main__":
    # 被 stitch_helper 导入时只暴露函数，不执行主流程
    sys.modules[__name__].__dict__.setdefault("_imported", True)
else:
    # 第一轮：4 段一块
    CHUNK = 4
    parts = []
    for i in range(0, len(CLIPS), CHUNK):
        chunk = CLIPS[i:i + CHUNK]
        out = rf"{TMP}\part{i // CHUNK:02d}.mp4"
        code = (
            "import stitch_helper\n"
            f"stitch_helper.stitch_chunk({chunk!r}, {out!r})\n"
        )
        run_py(code)
        parts.append(out)
        print(f"chunk {i // CHUNK}: {len(chunk)} clips -> {os.path.basename(out)}", flush=True)

    # 第二轮：两两合并
    while len(parts) > 1:
        nxt = []
        for i in range(0, len(parts), 2):
            if i + 1 == len(parts):
                nxt.append(parts[i])
                continue
            out = rf"{TMP}\merge_{len(parts):02d}_{i:02d}.mp4"
            code = (
                "import stitch_helper\n"
                f"stitch_helper.merge_two({parts[i]!r}, {parts[i + 1]!r}, {out!r})\n"
            )
            run_py(code)
            nxt.append(out)
            print(f"merged round -> {os.path.basename(out)}", flush=True)
        parts = nxt

    os.replace(parts[0], FINAL)

    # 校验
    cap = cv2.VideoCapture(FINAL)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    dur = frames / fps
    print(f"FINAL: {FINAL}", flush=True)
    print(f"duration={dur:.1f}s frames={int(frames)} fps={fps:.1f} size={w}x{h}", flush=True)
    with open(BASE + r"\stitch_report.json", "w", encoding="utf-8") as f:
        json.dump({"clips": len(CLIPS), "fps": fps, "duration_s": round(dur, 1),
                   "size": f"{w}x{h}", "final": FINAL}, f, ensure_ascii=False, indent=1)

