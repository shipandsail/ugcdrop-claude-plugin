#!/usr/bin/env python3
"""Split-screen maker: a person working on one half, an app demo on the other.

    python split.py doctor
    python split.py steps video.json [more.json]     title, then face + timer + changing step text + demo
    python split.py make --demo demo.mp4 --face face.mp4 --hook "I stopped paying for UGC"
    python split.py make --demo d1.mp4 d2.mp4 --face f1.mp4 f2.mp4 --hook "One" "Two" --count 4

Needs ffmpeg and Pillow only. No speech to text, nothing is uploaded.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path

W, H, FPS = 1080, 1920, 30
MAX_TEXT_W = 720                      # safe zone x 180..900
HOOK_SIZE, HOOK_MIN_SIZE = 60, 44
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
FONTS = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


HEAVY_FONTS = ["/System/Library/Fonts/Supplemental/Arial Black.ttf", "C:/Windows/Fonts/ariblk.ttf"] + FONTS
TIMER_FONTS = [
    "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
    "C:/Windows/Fonts/courbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
] + FONTS
WHITE, YELLOW = (255, 255, 255, 255), (255, 255, 0, 255)
# Step layout, top to bottom: face, timer on its lower edge, step text, demo. All on black.
FACE_Y, FACE_H, BAND_Y, BAND_H, DEMO_Y, DEMO_H = 120, 800, 820, 220, 1050, 760
STEP_KEYS = {"text", "from", "to", "speed", "crop"}
VIDEO_KEYS = {"demo", "face", "title", "steps", "audio", "intro_seconds", "face_y", "face_from", "timer"}


def die(msg):
    sys.exit(f"ERROR: {msg}")


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        die(f"{cmd[0]} failed:\n{r.stderr[-2000:]}")
    return r


def probe(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        die(f"no video in {path}")
    w, h = v["width"], v["height"]
    turn = next((x["rotation"] for x in v.get("side_data_list", []) if "rotation" in x), 0)
    if abs(int(turn)) % 180 == 90:    # phones store upright video sideways
        w, h = h, w
    hdr = {"arib-std-b67": "hlg", "smpte2084": "pq"}.get(v.get("color_transfer"))
    has_audio = any(s["codec_type"] == "audio" for s in d["streams"])
    return {"w": w, "h": h, "dur": float(d["format"]["duration"]), "hdr": hdr,
            "audio": has_audio and audible(path)}


def audible(path):
    err = run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"]).stderr
    m = re.search(r"max_volume:\s*(-?[\d.]+|-inf)", err)
    return bool(m) and m.group(1) != "-inf" and float(m.group(1)) > -50


def videos(paths):
    out = []
    for p in map(Path, paths):
        if p.is_dir():
            out += sorted(x for x in p.iterdir() if x.suffix.lower() in VIDEO_EXT)
        elif p.exists():
            out.append(p)
        else:
            die(f"file not found: {p}")
    return out or die("no videos found")


def wrap(text, font):
    """Fewest lines that fit, most even widths, no word left alone. '|' forces a break."""
    lines = []
    for part in text.split("|"):
        words = part.split()
        if not words:
            continue
        best = None
        for n in range(1, min(3, len(words)) + 1):
            for cuts in combinations(range(1, len(words)), n - 1):
                idx = (0, *cuts, len(words))
                ls = [" ".join(words[idx[i]:idx[i + 1]]) for i in range(n)]
                ws = [font.getlength(x) for x in ls]
                orphan = len(words) >= 2 * n and any(" " not in x for x in ls)
                score = (max(ws) > MAX_TEXT_W, orphan, max(ws) - min(ws))
                if best is None or score < best[0]:
                    best = (score, ls)
            if not best[0][0]:
                break
        lines += best[1]
    return lines


def hook_png(text, path, font_file):
    """The hook is drawn here, not by ffmpeg: Homebrew's ffmpeg has no text filters."""
    from PIL import Image, ImageDraw, ImageFont
    if any(ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF for c in text):
        die(f"emojis don't render, take them out of the hook: {text}")
    size = HOOK_SIZE
    while True:
        font = ImageFont.truetype(font_file, size)
        lines = wrap(text, font)
        fits = all(font.getlength(x) <= MAX_TEXT_W for x in lines)
        if fits or size <= HOOK_MIN_SIZE:
            break
        size -= 2
    if not fits:
        die(f"hook is too long for the safe zone, shorten it: {text}")
    img = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(img)
    step = int(size * 1.18)
    for i, line in enumerate(lines):
        y = H / 2 + (i - (len(lines) - 1) / 2) * step
        draw.text((W / 2, y), line, font=font, fill="white", anchor="mm", stroke_width=5, stroke_fill="black")
    img.save(path)
    return lines


def hdr_lut(kind, path, n=33):
    """HDR (iPhone HLG, or PQ) to normal colors, as a LUT: many ffmpeg builds have no tone mapping."""
    def light(v):                     # signal to linear, 1.0 = 500 nits
        if kind == "pq":
            x = v ** (1 / 78.84375)
            return (max(x - 0.8359375, 0) / (18.8515625 - 18.6875 * x)) ** (1 / 0.1593017578125) * 10000 / 500
        return v * v / 3 if v <= 0.5 else (math.exp((v - 0.55991073) / 0.17883277) + 0.28466892) / 12

    def squeeze(x, knee=0.2):        # leave dark tones alone, roll off the rest
        return x if x <= knee else knee + (1 - knee) * (1 - math.exp(-(x - knee) / (1 - knee)))

    rows = [f"LUT_3D_SIZE {n}"]
    for b in range(n):
        for g in range(n):
            for r in range(n):
                R, G, B = (light(c / (n - 1)) for c in (r, g, b))
                if kind == "hlg":     # system gamma, fitted to Apple's own HDR to SDR conversion
                    gain = (0.2627 * R + 0.678 * G + 0.0593 * B) ** 0.1 * 1000 / 500
                    R, G, B = R * gain, G * gain, B * gain
                rgb = (1.6605 * R - 0.5876 * G - 0.0728 * B,      # BT.2020 to BT.709
                       -0.1246 * R + 1.1329 * G - 0.0083 * B,
                       -0.0182 * R - 0.1006 * G + 1.1187 * B)
                rgb = [max(c, 0) for c in rgb]
                top = max(rgb)
                k = squeeze(top) / top if top else 0
                rows.append(" ".join(f"{min(c * k, 1) ** (1 / 2.2):.6f}" for c in rgb))
    Path(path).write_text("\n".join(rows) + "\n")


def cover(h, y):
    return f"scale={W}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{h}:(iw-ow)/2:(ih-oh)*{y}"


def source(src, lut=None):
    base = f"[{src}:v]fps={FPS},setpts=PTS-STARTPTS"
    if lut:
        base += (f",scale=in_color_matrix=bt2020:in_range=tv,format=gbrp10le,lut3d={lut},"
                 "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
                 "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
    return base


def panel(src, tag, info, h, fit, y, lut=None):
    """Fill a W x h half. 'crop' fills it; 'fit' shows everything over a blurred copy."""
    if fit == "auto":
        a, b = info["w"] / info["h"], W / h
        fit = "fit" if min(a, b) / max(a, b) < 0.7 else "crop"
    base = source(src, lut)
    fill = cover(h, y)
    if fit == "crop":
        return f"{base},{fill},setsar=1[{tag}]"
    return (f"{base},split[{tag}a][{tag}b];[{tag}a]{fill},gblur=sigma=30,eq=brightness=-0.15[{tag}bg];"
            f"[{tag}b]scale={W}:{h}:force_original_aspect_ratio=decrease:flags=lanczos[{tag}fg];"
            f"[{tag}bg][{tag}fg]overlay=(W-w)/2:(H-h)/2,setsar=1[{tag}]")


def render(demo, face, hook, out, a, info, font_file):
    d, f = info[demo], info[face]
    total = min(d["dur"], a.seconds) if a.seconds else d["dur"]
    demo_h = int(H * a.demo_size / 2) * 2
    demo_fit, face_y = a.demo_fit, a.face_y
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(demo.resolve()), "-stream_loop", "-1", "-i", str(face.resolve())]
    video, n = "[stack]", 2
    with tempfile.TemporaryDirectory() as tmp:
        luts = {}
        for kind in {d["hdr"], f["hdr"]} - {None}:
            luts[kind] = f"{kind}.cube"
            hdr_lut(kind, Path(tmp) / luts[kind])
        graph = [panel(0, "demo", d, demo_h, demo_fit, 0.5, luts.get(d["hdr"])),
                 panel(1, "face", f, H - demo_h, "crop", face_y, luts.get(f["hdr"]))]
        order = "[face][demo]" if a.face_on == "top" else "[demo][face]"
        graph.append(f"{order}vstack[stack]")
        if hook:
            png = Path(tmp) / "hook.png"
            hook_png(hook, png, font_file)
            cmd += ["-i", str(png)]
            seam = (H - demo_h if a.face_on == "top" else demo_h) - H // 2
            until = f":enable='lt(t,{a.hook_seconds})'" if a.hook_seconds else ""
            graph.append(f"[stack][{n}:v]overlay=0:{seam}{until}[titled]")
            video, n = "[titled]", n + 1
        graph.append(f"{video}format=yuv420p[v]")

        sound = a.audio
        if sound == "auto":
            sound = "demo" if d["audio"] else "face" if f["audio"] else "none"
        if sound in ("demo", "face") and not info[demo if sound == "demo" else face]["audio"]:
            die(f"--audio {sound}: that clip has no sound")
        if sound == "none":
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            graph.append(f"[{n}:a]anull[a]")
        else:
            if sound in ("demo", "face"):
                idx = 0 if sound == "demo" else 1
            else:
                cmd += ["-stream_loop", "-1", "-i", str(Path(sound).resolve())]
                idx = n
            graph.append(f"[{idx}:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad[a]")
        out.parent.mkdir(parents=True, exist_ok=True)
        run(cmd + ["-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
                   "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
                   "-ac", "2", "-movflags", "+faststart", str(out.resolve())], cwd=tmp)   # cwd: LUT paths stay simple on Windows
    print(f"{out}  {total:.1f}s  demo={demo.name}  face={face.name}  sound={Path(sound).name}  hook={hook or '-'}")


def cmd_make(a):
    demos, faces, hooks = videos(a.demo), videos(a.face), a.hook or [""]
    if a.audio not in ("auto", "demo", "face", "none") and not Path(a.audio).is_file():
        die(f"--audio must be auto, demo, face, none or a sound file: {a.audio}")
    font_file = a.font or next((x for x in FONTS if os.path.exists(x)), None)
    if a.hook and not font_file:
        die("no font found, pass --font file.ttf")
    # Walk diagonally so the first few videos already use different clips.
    pairs = [(demos[i % len(demos)], faces[(i + i // len(demos)) % len(faces)]) for i in range(len(demos) * len(faces) * 2)]
    pairs = list(dict.fromkeys(pairs + [(d, f) for d in demos for f in faces]))
    count = a.count or max(1, len(hooks))
    jobs = [(*pairs[i % len(pairs)], hooks[i % len(hooks)]) for i in range(count)]
    if len(set(jobs)) < len(jobs):
        jobs = list(dict.fromkeys(jobs + [(*p, h) for h in hooks for p in pairs]))[:count]
        if len(jobs) < count:
            print(f"These clips and hooks only make {len(jobs)} different video(s).")
    info = {p: probe(p) for p in dict.fromkeys(x for j in jobs for x in j[:2])}
    out, n = Path(a.out), 1
    for demo, face, hook in jobs:
        while (out / f"split-{n:02d}.mp4").exists():   # never overwrite an earlier video
            n += 1
        render(demo, face, hook, out / f"split-{n:02d}.mp4", a, info, font_file)


def first_font(paths):
    return next((x for x in paths if os.path.exists(x)), None) or die("no font found, pass --font file.ttf")


def fitted(text, path, size, smallest, width):
    from PIL import ImageFont
    if any(ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF for c in text):
        die(f"emojis don't render, take them out: {text}")
    while size >= smallest:
        font = ImageFont.truetype(path, size)
        if font.getlength(text) <= width:
            return font
        size -= 2
    die(f"too long for one line, shorten it: {text}")


def load_steps(path):
    path = Path(path)
    try:
        c = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        die(f"{path}: {e}")
    extra = set(c) - VIDEO_KEYS | {k for x in c.get("steps", []) for k in set(x) - STEP_KEYS}
    if extra:
        die(f"{path.name}: unknown key {', '.join(sorted(extra))}")
    for key in ("demo", "face", "title", "steps"):
        if not c.get(key):
            die(f'{path.name}: needs "{key}"')
    c["title"] = [c["title"]] if isinstance(c["title"], str) else c["title"]
    if len(c["title"]) > 2:
        die(f"{path.name}: the title is one or two lines")
    for key in ("demo", "face"):
        c[key] = (path.parent / c[key]).resolve()
    if c.get("audio", "none") not in ("none", "demo", "face"):
        c["audio"] = (path.parent / c["audio"]).resolve()
    for f in (c["demo"], c["face"], c.get("audio")):
        if isinstance(f, Path) and not f.is_file():
            die(f"file not found: {f}")
    return c


def render_steps(path, a):
    from PIL import Image, ImageDraw, ImageFont
    c = load_steps(path)
    d, f = probe(c["demo"]), probe(c["face"])
    intro, face_y, steps = float(c.get("intro_seconds", 1.5)), float(c.get("face_y", 0.45)), c["steps"]
    lengths = []
    for x in steps:
        start, end, speed = float(x.get("from", 0)), float(x.get("to", d["dur"])), float(x.get("speed", 1))
        if not 0 <= start < end <= d["dur"] + 0.1 or speed <= 0:
            die(f"step \"{x.get('text')}\": from/to must be inside the demo (0 to {d['dur']:.1f}) and speed above 0")
        box = x.get("crop")
        if box and (box["x"] < 0 or box["y"] < 0 or box["x"] + box["w"] > d["w"] or box["y"] + box["h"] > d["h"]):
            die(f"step \"{x.get('text')}\": crop is outside the demo ({d['w']}x{d['h']})")
        lengths.append(max(1, round((end - start) / speed * FPS)) / FPS)
    total = round((intro + sum(lengths)) * FPS) / FPS
    timer_stop = sum(lengths[:-1]) if len(steps) > 1 else sum(lengths)   # the last step is the result
    heavy = a.font or first_font(HEAVY_FONTS)
    timer_font = ImageFont.truetype(first_font(TIMER_FONTS), 78)
    # Middle steps are yellow, the result line is white.
    labels = [(x["text"], fitted(x["text"], heavy, 56, 40, 920), WHITE if i and i == len(steps) - 1 else YELLOW)
              for i, x in enumerate(steps)]

    def band(t):
        i = 0
        while i < len(steps) - 1 and t >= sum(lengths[:i + 1]) - 1e-6:
            i += 1
        img = Image.new("RGBA", (W, BAND_H))
        draw = ImageDraw.Draw(img)
        text, font, color = labels[i]
        draw.text((W / 2, 165), text, font=font, fill=color, anchor="mm")
        if c.get("timer", True):
            now = min(t, timer_stop)
            draw.rectangle((300, 12, 780, 104), fill=(0, 0, 0, 255))
            draw.text((W / 2, 58), f"{int(now // 60):02d}:{now % 60:05.2f}", font=timer_font, fill=WHITE, anchor="mm")
        return img.tobytes()

    out = Path(a.out) / f"{Path(path).stem}.mp4"
    n = 2
    while out.exists():      # never overwrite an earlier video
        out, n = Path(a.out) / f"{Path(path).stem}-{n}.mp4", n + 1
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        luts = {}
        for kind in {d["hdr"], f["hdr"]} - {None}:
            luts[kind] = f"{kind}.cube"
            hdr_lut(kind, Path(tmp) / luts[kind])
        title = Image.new("RGBA", (W, H))
        draw = ImageDraw.Draw(title)
        for i, line in enumerate(c["title"]):
            draw.text((W / 2, 300 + i * 82), line, font=fitted(line, heavy, 62, 44, 920), anchor="mm",
                      fill=YELLOW if i or len(c["title"]) == 1 else WHITE)
        title.save(Path(tmp) / "title.png")
        g = [f"color=black:s={W}x{H}:r={FPS}:d={total}[bg]",
             f"{source(1, luts.get(f['hdr']))},split[f0][f1]",
             f"[f0]trim=0:{intro},{cover(W, face_y)},setsar=1[big]",
             f"[f1]trim={intro}:{total},{cover(FACE_H, face_y)},setsar=1[small]",
             f"{source(0, luts.get(d['hdr']))},split={len(steps)}" + "".join(f"[s{i}]" for i in range(len(steps)))]
        for i, x in enumerate(steps):
            box = x.get("crop")
            crop = f"crop={box['w']}:{box['h']}:{box['x']}:{box['y']}," if box else ""
            g.append(f"[s{i}]trim={x.get('from', 0)}:{x.get('to', d['dur'])},setpts=(PTS-STARTPTS)/{x.get('speed', 1)},"
                     f"fps={FPS},{crop}scale={W}:{DEMO_H}:force_original_aspect_ratio=decrease:flags=lanczos,"
                     f"pad={W}:{DEMO_H}:(ow-iw)/2:0:black,setsar=1,tpad=stop_mode=clone:stop_duration=1,"
                     f"trim=0:{lengths[i]},setpts=PTS-STARTPTS[p{i}]")
        g += ["".join(f"[p{i}]" for i in range(len(steps))) + f"concat=n={len(steps)}:v=1:a=0,setpts=PTS+{intro}/TB[demo]",
              f"[bg][big]overlay=0:440:enable='lt(t,{intro})'[a]",
              f"[a][2:v]overlay=0:0:enable='lt(t,{intro})'[b]",
              f"[b][small]overlay=0:{FACE_Y}:enable='gte(t,{intro})'[c]",
              f"[c][demo]overlay=0:{DEMO_Y}:enable='gte(t,{intro})'[d]",
              f"[3:v]setpts=PTS+{intro}/TB[text]",
              f"[d][text]overlay=0:{BAND_Y}:enable='gte(t,{intro})',format=yuv420p[v]"]
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(c["demo"]), "-stream_loop", "-1"]
        cmd += (["-ss", str(c["face_from"])] if c.get("face_from") else []) + ["-i", str(c["face"]), "-i", "title.png",
                "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{BAND_H}", "-r", str(FPS), "-i", "-"]
        sound = c.get("audio", "none")
        if sound == "none":
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            g.append("[4:a]anull[snd]")
        else:
            if sound in ("demo", "face") and not (d if sound == "demo" else f)["audio"]:
                die(f'"audio": "{sound}": that clip has no sound')
            if isinstance(sound, Path):
                cmd += ["-stream_loop", "-1", "-i", str(sound)]
            idx = {"demo": 0, "face": 1}.get(sound, 4) if isinstance(sound, str) else 4
            g.append(f"[{idx}:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad,afade=t=out:st={total - 0.5}:d=0.5[snd]")
        cmd += ["-filter_complex", ";".join(g), "-map", "[v]", "-map", "[snd]", "-t", f"{total:.3f}", "-r", str(FPS),
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                "-movflags", "+faststart", str(out.resolve())]
        with open(Path(tmp) / "log.txt", "w+", encoding="utf-8", errors="replace") as log:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log, cwd=tmp)
            try:
                for i in range(round(sum(lengths) * FPS)):
                    proc.stdin.write(band(i / FPS))
                proc.stdin.close()
            except (BrokenPipeError, OSError):
                pass                          # ffmpeg stopped early: its own message is below
            if proc.wait():
                log.seek(0)
                die(f"ffmpeg failed:\n{log.read()[-2000:]}")
    print(f"{out}  {total:.1f}s")
    if f["dur"] - float(c.get("face_from", 0)) < total:
        print(f"  note: the face clip is {f['dur']:.0f}s, so it repeats. A longer clip looks better.")


def cmd_steps(a):
    for path in a.configs:
        render_steps(path, a)


def cmd_doctor(_):
    ok = True
    for tool in ("ffmpeg", "ffprobe"):
        found = shutil.which(tool)
        ok &= bool(found)
        print(f"{'ok     ' if found else 'MISSING'} {tool}")
    try:
        import PIL
        print(f"ok      pillow {PIL.__version__}")
    except ImportError:
        ok = False
        print("MISSING pillow")
    font = next((x for x in FONTS if os.path.exists(x)), None)
    print(f"ok      font {font}" if font else "note    no default font, pass --font file.ttf")
    print("Ready." if ok else "Install what is missing, then run doctor again.")
    sys.exit(not ok)


def fraction(lo, hi):
    def parse(x):
        v = float(x)
        if not lo <= v <= hi:
            raise argparse.ArgumentTypeError(f"must be between {lo} and {hi}")
        return v
    return parse


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    t = sub.add_parser("steps")
    t.add_argument("configs", nargs="+", help="one JSON file per video")
    t.add_argument("--font", help="a heavy .ttf file for the title and steps")
    t.add_argument("--out", default="edited")
    t.set_defaults(fn=cmd_steps)
    m = sub.add_parser("make")
    m.add_argument("--demo", nargs="+", required=True, help="screen recordings (files or folders)")
    m.add_argument("--face", nargs="+", required=True, help="face clips (files or folders)")
    m.add_argument("--hook", nargs="+", help="one text hook per video; '|' forces a line break")
    m.add_argument("--count", type=int, help="how many videos (default: one per hook)")
    m.add_argument("--face-on", choices=["bottom", "top"], default="bottom")
    m.add_argument("--demo-size", type=fraction(0.3, 0.7), default=0.5, help="demo's share of the height")
    m.add_argument("--demo-fit", choices=["auto", "crop", "fit"], default="auto")
    m.add_argument("--face-y", type=fraction(0, 1), default=0.25, help="face crop: 0 top, 1 bottom")
    m.add_argument("--seconds", type=float, help="shorten to this length (default: the demo's length)")
    m.add_argument("--hook-seconds", type=float, help="hide the hook after this long (default: stays)")
    m.add_argument("--audio", default="auto", help="auto, demo, face, none or a sound file")
    m.add_argument("--font", help="a .ttf file")
    m.add_argument("--out", default="edited")
    m.set_defaults(fn=cmd_make)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
