#!/usr/bin/env python3
"""The Car Designer tool, for the car-designer skills.

Plain Python 3.9 or newer, with nothing to install. The design board and the commercial use ffmpeg
(free).

  garage.py doctor                               what this computer has: ffmpeg, fonts, a free voice
  garage.py new "Aurora" --sketch napkin.jpg     a folder for a new car, from a sketch (or --photo car.jpg)
  garage.py prompts concept|interior|angles      the prompts for the pictures, and what to attach to each
  garage.py add concept|interior|front|... FILE  puts a picture you made in its place in the car's folder
  garage.py describe "a low two-door coupe..."   the car in words: every later prompt uses it
  garage.py name "Aurora" [--maker M] [--tagline T]  the car's name, its maker and its line
  garage.py logo [--pick 3]                      six logo designs from the name; --pick makes the logo files
  garage.py board                                the design board, and a viewer to spin the car round
  garage.py looks [coast]                        the commercial's settings: coast at sunset, city at night...
  garage.py commercial [--look coast]            writes the commercial, shot by shot (commercial.json)
  garage.py script                               checks it: the timeline, the storyboard, the music brief
  garage.py shots                                every still, clip, voice line and the music to make
  garage.py check                                what's made and what's missing, and a contact sheet
  garage.py voice --say                          a free draft of the voiceover in the Mac's own voice
  garage.py cut                                  the commercial: every shot, the cards, the logo, the sound
  garage.py status                               the car you're on, and what's next
  garage.py list                                 every car

Add --car FOLDER to any command to work on another car.
"""

import argparse
import base64
import datetime
import glob
import html
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import unicodedata
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 24
SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920)}
TYPES = ("shot", "card", "title", "end")
DEFAULT_SEC = {"card": 2.0, "shot": 3.0, "title": 3.5, "end": 4.5}
LIMITS = {"card": (1.0, 6.0), "shot": (1.0, 15.0), "title": (2.0, 8.0), "end": (2.5, 10.0)}
RESOLUTIONS = ("480p", "720p", "1080p")
WPS = 2.3          # car-ad narration: words a second
VO_AT = 0.3        # a voice line starts this long into its scene
CLIP_MIN, CLIP_MAX = 4, 15
AUDIO_EXT = (".wav", ".mp3", ".m4a", ".aac", ".aiff", ".aif", ".caf", ".ogg", ".opus", ".flac")
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
STILL_EXT = (".png", ".jpg", ".jpeg", ".webp")
PHOTO_EXT = STILL_EXT + (".heic", ".heif", ".gif", ".bmp", ".tif", ".tiff", ".avif")
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]

# Every picture of the car has a place: pictures/<role>.jpg
ANGLES = ("front", "front-3q", "side", "rear-3q", "rear", "top")
ROLES = ("sketch", "photo-1", "photo-2", "photo-3", "concept", "interior-1", "interior-2", "interior-3") + ANGLES
ROLE_WORDS = {
    "sketch": "the sketch", "photo-1": "a photo of the car", "photo-2": "a second photo of the car",
    "photo-3": "a third photo of the car", "concept": "the concept car", "interior-1": "the dashboard",
    "interior-2": "the seats", "interior-3": "an interior detail", "front": "the front",
    "front-3q": "the front three-quarter", "side": "the side", "rear-3q": "the rear three-quarter",
    "rear": "the back", "top": "the top",
}
ANGLE_LABELS = {"front": "FRONT", "front-3q": "FRONT 3/4", "side": "SIDE", "rear-3q": "REAR 3/4", "rear": "REAR",
                "top": "TOP"}

NO_FFMPEG = ("The design board and the commercial need ffmpeg, a free video tool, and it isn't on this computer. "
             "Mac with Homebrew: brew install ffmpeg. Windows: winget install --id Gyan.FFmpeg. "
             "Linux: sudo apt install ffmpeg. Then run doctor again.")


# ---------------------------------------------------------------- small helpers

def out(tag, msg=""):
    print(f"{tag:<10} {msg}".rstrip())


def die(msg):
    print(f"STOP       {msg}")
    sys.exit(1)


def read_json(path):
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"There's no {path.name} in {path.parent}.")
    except json.JSONDecodeError as e:
        die(f"{path.name} isn't valid JSON (line {e.lineno}, column {e.colno}): {e.msg}.")


def dumps(o, ind=0):
    """JSON with two-space indents that keeps short lists on one line."""
    sp = "  " * ind
    if isinstance(o, dict):
        if not o:
            return "{}"
        return "{\n" + ",\n".join(f"{sp}  {json.dumps(str(k), ensure_ascii=False)}: {dumps(v, ind + 1)}"
                                  for k, v in o.items()) + "\n" + sp + "}"
    if isinstance(o, list):
        if not o:
            return "[]"
        flat = json.dumps(o, ensure_ascii=False)
        if all(not isinstance(x, (dict, list)) for x in o) and len(flat) <= 72:
            return flat
        return "[\n" + ",\n".join(f"{sp}  {dumps(x, ind + 1)}" for x in o) + "\n" + sp + "]"
    return json.dumps(o, ensure_ascii=False)


def write_json(path, data):
    Path(path).write_text(dumps(data) + "\n", encoding="utf-8")


def ascii_id(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def slugify(s):
    return ascii_id(re.sub(r"[’'`]", "", str(s)))[:48].strip("-") or "car"


def mmss(t):
    m, s = divmod(int(round(max(0.0, t))), 60)
    return f"{m}:{s:02d}"


def mmss_f(t):
    """Like mmss, with the half second kept (0:08.5) when the music needs to hit it."""
    t = max(0.0, t)
    if abs(t - round(t)) < 0.05:
        return mmss(t)
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:04.1f}"


def sentence(s):
    s = str(s or "").strip()
    if s and s[-1] not in ".!?\"'":
        s += "."
    return s


def cap(s):
    s = str(s or "").strip()
    return s[:1].upper() + s[1:]


def words(s):
    return len(re.findall(r"[A-Za-z0-9']+", str(s or "")))


def col(c, alpha=None):
    c = str(c or "#FFFFFF").strip()
    v = "0x" + c.lstrip("#").upper() if c.startswith("#") else c
    return f"{v}@{alpha}" if alpha is not None else v


def rgb(c):
    c = str(c or "#FFFFFF").lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def q(expr):
    s = str(expr)
    return f"'{s}'" if any(ch in s for ch in ",;[]") else s


def rel(folder, p):
    try:
        return Path(p).resolve().relative_to(folder.resolve()).as_posix()
    except ValueError:
        return str(p)


def resolve_path(folder, p):
    pp = Path(str(p)).expanduser()
    if pp.is_absolute():
        return pp
    a = folder / pp
    return a if a.exists() else (Path.cwd() / pp)


def newest(folder, stem, exts):
    """The newest file called stem.<any of exts> in folder: the last one you made wins."""
    best = None
    for p in Path(folder).glob(stem + ".*"):
        if p.suffix.lower() in exts and p.is_file():
            if best is None or p.stat().st_mtime > best.stat().st_mtime:
                best = p
    return best


def next_year():
    return datetime.date.today().year + 1


_LOOKS = None


def looks():
    global _LOOKS
    if _LOOKS is None:
        _LOOKS = read_json(HERE / "looks.json")
    return _LOOKS


# ---------------------------------------------------------------- where cars live

def garage_home():
    env = os.environ.get("GARAGE_HOME")
    if env:
        return Path(env).expanduser()
    docs = Path.home() / "Documents"
    return (docs if docs.is_dir() else Path.home()) / "Car Designer"


def set_current(folder):
    h = garage_home()
    h.mkdir(parents=True, exist_ok=True)
    (h / ".current").write_text(str(Path(folder).resolve()), encoding="utf-8")


def find_car(name):
    """A car by its folder, its folder's name, or the car's own name ("Dad's Mustang")."""
    home = garage_home()
    p = Path(name).expanduser()
    for cand in ([p] if p.is_absolute() else [home / p, Path.cwd() / p]):
        cand = cand.parent if cand.is_file() else cand
        if (cand / "car.json").exists():
            return cand.resolve()
    want = slugify(name)
    if (home / want / "car.json").exists():
        return (home / want).resolve()
    if home.is_dir():
        for cj in sorted(home.glob("*/car.json")):
            try:
                n = json.loads(cj.read_text(encoding="utf-8")).get("name", "")
            except (OSError, ValueError):
                continue
            if slugify(n) == want:
                return cj.parent.resolve()
    return None


def resolve_car(args, must=True):
    if getattr(args, "car", None):
        p = find_car(args.car)
        if not p:
            die(f'There\'s no car called "{args.car}". garage.py list shows every car: use its name or its folder.')
        return p
    cwd = Path.cwd()
    if (cwd / "car.json").exists():
        return cwd
    cur = garage_home() / ".current"
    if cur.exists():
        p = Path(cur.read_text(encoding="utf-8").strip())
        if (p / "car.json").exists():
            return p
    # the car you were on is gone (moved or deleted): go on with the newest one
    cars = sorted((c.parent for c in garage_home().glob("*/car.json")), key=lambda c: c.stat().st_mtime,
                  reverse=True) if garage_home().is_dir() else []
    if cars:
        set_current(cars[0])
        out("CAR", f"the newest one, {cars[0].name} (garage.py list shows every car)")
        return cars[0]
    if must:
        die('There\'s no car yet. Start one: garage.py new "Aurora" --sketch napkin.jpg (or --photo car.jpg)')
    return None


def fresh_work(folder, name=".garage-work"):
    w = folder / name
    if w.exists():
        shutil.rmtree(w, ignore_errors=True)
    w.mkdir(parents=True)
    return w


# ---------------------------------------------------------------- ffmpeg

_FF = None


def ffmpeg(required=True):
    global _FF
    if _FF:
        return _FF
    cands = [os.environ.get("GARAGE_FFMPEG"), shutil.which("ffmpeg")]
    try:
        import imageio_ffmpeg  # optional: pip install imageio-ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands += ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]
    cands += sorted(glob.glob(str(Path.home() / ".nvm/versions/node/*/bin/ffmpeg")), reverse=True)
    for c in cands:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            _FF = c
            return c
    if required:
        die(NO_FFMPEG)
    return None


def run_ff(args, what, cwd=None):
    cmd = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y"] + [str(a) for a in args]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        tail = "\n".join(r.stderr.strip().splitlines()[-6:])
        die(f"ffmpeg couldn't {what}.\n{tail}")
    return r


_PROBES = {}


def probe(path):
    key = (str(path), Path(path).stat().st_mtime if Path(path).exists() else 0)
    if key in _PROBES:
        return _PROBES[key]
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="replace")
    s = r.stderr
    info = {"duration": 0.0, "width": 0, "height": 0, "video": False, "audio": False}
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", s)
    if m:
        info["duration"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    for line in s.splitlines():
        if "Stream #" not in line:
            continue
        if "Video:" in line and not info["video"] and "attached pic" not in line:
            m2 = re.search(r"[ ,](\d{2,5})x(\d{2,5})(?=[ ,\[]|$)", line)
            if m2:
                info["width"], info["height"] = int(m2.group(1)), int(m2.group(2))
                info["video"] = True
        elif "Audio:" in line:
            info["audio"] = True
    rot = re.search(r"rotation of (-?\d+(?:\.\d+)?) degrees", s)
    if rot and round(abs(float(rot.group(1)))) % 180 == 90:
        info["width"], info["height"] = info["height"], info["width"]
    _PROBES[key] = info
    return info


_SPANS = {}


def speech_span(path):
    """Where the talking starts and stops in a voice file, in seconds. AI voices and voice memos often come
    with silence before and after the words (Higgsfield's voice lines do): that silence doesn't count."""
    key = (str(path), Path(path).stat().st_mtime if Path(path).exists() else 0)
    if key in _SPANS:
        return _SPANS[key]
    d = probe(path)["duration"]
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-af", "silencedetect=n=-45dB:d=0.12",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    gaps, start = [], None
    for m in re.finditer(r"silence_(start|end): (-?\d+(?:\.\d+)?)", r.stderr):
        if m.group(1) == "start":
            start = max(0.0, float(m.group(2)))
        elif start is not None:
            gaps.append((start, float(m.group(2))))
            start = None
    if start is not None:
        gaps.append((start, d))
    lead, last = 0.0, d
    if gaps and gaps[0][0] <= 0.1:
        lead = gaps[0][1]
    if gaps and gaps[-1][1] >= d - 0.3 and gaps[-1][0] > lead:
        last = gaps[-1][0]
    span = (lead, last) if last - lead >= 0.2 else (0.0, d)
    _SPANS[key] = span
    return span


def voice_event(path):
    """A voice line for the mix, from just before its first word to just after its last, so it starts on
    its cue whatever silence the file starts with."""
    lead, last = speech_span(path)
    ss = max(0.0, lead - 0.05)
    return {"path": path, "vol": 1.0, "kind": "voice", "ss": ss, "dur": last - ss + 0.15}


_LOUD = {}


def loudness(path, ss=None, dur=None):
    """Integrated loudness (LUFS) of a sound, or of the part of a clip that's used. None if it's silent."""
    p = Path(path)
    key = (str(p), p.stat().st_mtime if p.exists() else 0, ss, dur)
    if key in _LOUD:
        return _LOUD[key]
    cmd = [ffmpeg(), "-hide_banner", "-nostats"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", str(p), "-vn", "-af", "ebur128=framelog=quiet", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", r.stderr)
    v = float(m[-1]) if m and m[-1] != "-inf" else None
    if v is not None and v < -60:
        v = None
    _LOUD[key] = v
    return v


def level_to(path, target, ss=None, dur=None):
    """The gain in dB that brings a sound to the target loudness (never more than 20 dB either way)."""
    v = loudness(path, ss, dur)
    if v is None:
        return 0.0
    return max(-20.0, min(20.0, target - v))


def ff_features():
    ff = ffmpeg(required=False)
    if not ff:
        return None
    v = subprocess.run([ff, "-hide_banner", "-version"], capture_output=True, text=True, errors="replace").stdout
    f = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, errors="replace").stdout
    e = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, errors="replace").stdout
    m = re.search(r"ffmpeg version (\S+)", v)
    ver = m.group(1) if m else "?"
    major = re.match(r"n?(\d+)", ver)
    return {
        "path": ff, "version": ver, "major": int(major.group(1)) if major else 0,
        "drawtext": " drawtext " in f, "sidechain": " sidechaincompress " in f, "loudnorm": " loudnorm " in f,
        "x264": "libx264" in e, "aac": re.search(r"\baac\b", e) is not None,
    }


# ---------------------------------------------------------------- pictures

def image_size(path):
    """Width and height of a PNG, JPEG, GIF or WebP, read from the file itself."""
    try:
        with open(path, "rb") as f:
            d = f.read(4 * 1024 * 1024)
    except OSError:
        return None
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", d[16:24])
    if d[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", d[6:10])
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        kind = d[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(d[24:27], "little"), 1 + int.from_bytes(d[27:30], "little")
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", d[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            b = int.from_bytes(d[21:25], "little")
            return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
        return None
    if d[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(d):
            if d[i] != 0xFF:
                i += 1
                continue
            mk = d[i + 1]
            if mk in (0xD8, 0x01) or 0xD0 <= mk <= 0xD7 or mk == 0xFF:
                i += 1 if mk == 0xFF else 2
                continue
            seg = struct.unpack(">H", d[i + 2:i + 4])[0]
            if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", d[i + 5:i + 9])
                return w, h
            i += 2 + seg
    return None


def jpeg_turned(path):
    """True if a JPEG's EXIF says to turn it a quarter turn (a phone photo taken sideways)."""
    try:
        d = Path(path).read_bytes()[:131072]
    except OSError:
        return False
    i = d.find(b"Exif\x00\x00")
    if d[:2] != b"\xff\xd8" or i < 0:
        return False
    t = i + 6
    le = d[t:t + 2] == b"II"
    u16 = (lambda o: struct.unpack("<H" if le else ">H", d[o:o + 2])[0])
    u32 = (lambda o: struct.unpack("<I" if le else ">I", d[o:o + 4])[0])
    try:
        ifd = t + u32(t + 4)
        for k in range(u16(ifd)):
            e = ifd + 2 + 12 * k
            if u16(e) == 0x0112:
                return u16(e + 8) in (5, 6, 7, 8)
    except struct.error:
        return False
    return False


def any_image_size(path):
    s = image_size(path)
    if s:
        if jpeg_turned(path):
            s = (s[1], s[0])
        return s
    if shutil.which("sips"):
        r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)], capture_output=True, text=True)
        w = re.search(r"pixelWidth: (\d+)", r.stdout)
        h = re.search(r"pixelHeight: (\d+)", r.stdout)
        if w and h:
            return int(w.group(1)), int(h.group(1))
    if ffmpeg(required=False):
        i = probe(path)
        if i["width"]:
            return i["width"], i["height"]
    return None


def cut_short(path):
    """True when a JPG or PNG stops part of the way through (a download that didn't finish)."""
    try:
        with open(path, "rb") as f:
            head = f.read(8)
            if head.startswith(b"\xff\xd8"):
                f.seek(0)
                data = f.read()
                return data.rfind(b"\xff\xd9") < data.rfind(b"\xff\xda")
            if head == b"\x89PNG\r\n\x1a\n":
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 64))
                return b"IEND" not in f.read()
    except OSError:
        return True
    return False


def listing(xs):
    xs = [str(x) for x in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def convert_photo(src, dst, max_side=2048):
    """Copies a picture to dst as an upright JPEG no bigger than max_side (iPhone HEIC too, on a Mac)."""
    if cut_short(src):
        die(f"{src.name} stops part of the way through (a download that didn't finish?). Download or save it again.")
    dst.parent.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    size = image_size(src)
    big = (max(size) > max_side) if size else True
    if ext in (".jpg", ".jpeg") and size and not big and not jpeg_turned(src):
        if src.resolve() != dst.resolve():
            shutil.copyfile(src, dst)
        return
    tmp = dst.with_name(dst.stem + ".tmp.jpg")
    if shutil.which("sips"):
        # sips turns a phone photo the right way up, and only shrinks: it never blows a small one up
        cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "90"]
        s2 = any_image_size(src)
        if s2 and max(s2) > max_side:
            cmd += ["-Z", str(max_side)]
        r = subprocess.run(cmd + [str(src), "--out", str(tmp)], capture_output=True, text=True)
        if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
            os.replace(tmp, dst)
            return
    if ffmpeg(required=False):
        r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-frames:v", "1",
                            "-vf", f"scale='min({max_side},iw)':'min({max_side},ih)':force_original_aspect_ratio=decrease",
                            "-q:v", "3", str(tmp)], capture_output=True, text=True, errors="replace")
        if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
            os.replace(tmp, dst)
            return
    if tmp.exists():
        tmp.unlink()
    die(f"Couldn't read the picture {src.name}. Save it as a JPG or PNG and try again"
        + ("." if shutil.which("sips") or ffmpeg(required=False) else " (or install ffmpeg: doctor says how)."))


# ---------------------------------------------------------------- fonts

_WIN = os.environ.get("WINDIR", "C:/Windows").replace("\\", "/") + "/Fonts/"
_MAC = "/System/Library/Fonts/Supplemental/"
_MACS = "/System/Library/Fonts/"
# For the commercial's cards and the board (ffmpeg draws them): face 0 of a .ttc collection is used.
FONT_FILES = {
    "wide": [_MAC + "Futura.ttc", _WIN + "GOTHICB.TTF", _WIN + "GOTHIC.TTF", _WIN + "arialbd.ttf"],
    "bold": [_MACS + "Avenir Next.ttc", _MAC + "Arial Bold.ttf", _WIN + "arialbd.ttf"],
    "serif": [_MAC + "Didot.ttc", _MAC + "Georgia Bold.ttf", _WIN + "georgiab.ttf", _WIN + "timesbd.ttf"],
    "engraved": [_MAC + "Copperplate.ttc", _WIN + "COPRGTB.TTF", _MAC + "Georgia Bold.ttf", _WIN + "georgiab.ttf"],
    "condensed": [_MAC + "DIN Condensed Bold.ttf", _MAC + "Arial Narrow Bold.ttf", _WIN + "ARIALNB.TTF", _WIN + "arialnb.ttf"],
    "impact": [_MAC + "Impact.ttf", _WIN + "impact.ttf"],
    "sans": [_MAC + "Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf", _WIN + "arialbd.ttf"],
    "light": [_MAC + "Arial.ttf", "/Library/Fonts/Arial.ttf", _WIN + "arial.ttf"],
}
FONT_NAMES = {  # looked for anywhere in the usual font folders (Linux, and fonts you've installed)
    "wide": ["URWGothic-Book.otf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"],
    "bold": ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "serif": ["LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
    "engraved": ["LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
    "condensed": ["LiberationSansNarrow-Bold.ttf", "DejaVuSansCondensed-Bold.ttf"],
    "impact": ["Anton-Regular.ttf", "LiberationSansNarrow-Bold.ttf", "DejaVuSansCondensed-Bold.ttf"],
    "sans": ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "light": ["LiberationSans-Regular.ttf", "DejaVuSans.ttf"],
}
FONT_NEXT = {"wide": "bold", "bold": "sans", "serif": "sans", "engraved": "serif", "condensed": "sans",
             "impact": "condensed", "light": "sans", "sans": None}
_FONT_INDEX = None
_FONT_FOUND = {}


def _font_index():
    global _FONT_INDEX
    if _FONT_INDEX is None:
        _FONT_INDEX = {}
        roots = ["/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts"),
                 str(Path.home() / ".local/share/fonts"), str(Path.home() / "Library/Fonts"), "/Library/Fonts"]
        for root in roots:
            for dp, _dn, fn in os.walk(root):
                for f in fn:
                    if f.lower().endswith((".ttf", ".otf", ".ttc")):
                        _FONT_INDEX.setdefault(f.lower(), os.path.join(dp, f))
    return _FONT_INDEX


def find_font(kind, quiet=False):
    if kind in _FONT_FOUND:
        return _FONT_FOUND[kind]
    k = kind
    while k:
        for p in FONT_FILES.get(k, []):
            if Path(p).is_file():
                _FONT_FOUND[kind] = Path(p)
                return Path(p)
        idx = _font_index()
        for n in FONT_NAMES.get(k, []):
            if n.lower() in idx:
                _FONT_FOUND[kind] = Path(idx[n.lower()])
                return _FONT_FOUND[kind]
        k = FONT_NEXT.get(k)
    idx = _font_index()
    ttfs = sorted(v for v in idx.values() if v.lower().endswith(".ttf"))
    if ttfs:
        _FONT_FOUND[kind] = Path(ttfs[0])
        return _FONT_FOUND[kind]
    if quiet:
        return None
    die("There are no fonts this tool can use (.ttf). Install one (DejaVu or Liberation fonts are free).")


class TTF:
    """Enough of a TrueType font to measure text and, for the logos, to read each letter's outline.
    In a .ttc collection, face picks the font by part of its name ("Bold")."""

    def __init__(self, path, face=None):
        self.upm, self.adv, self.cmap, self.ok = 1000, [], {}, False
        self.name, self.glyf, self.loca = "", None, None
        try:
            self._load(Path(path).read_bytes(), face)
            self.ok = bool(self.adv and self.cmap)
        except Exception:
            self.ok = False

    @staticmethod
    def _tables(d, base):
        n = struct.unpack(">H", d[base + 4:base + 6])[0]
        t = {}
        for i in range(n):
            r = base + 12 + 16 * i
            t[d[r:r + 4].decode("latin-1")] = struct.unpack(">II", d[r + 8:r + 16])
        return t

    @staticmethod
    def _fullname(d, t):
        if "name" not in t:
            return ""
        no = t["name"][0]
        cnt, so = struct.unpack(">HH", d[no + 2:no + 6])
        found = ""
        for k in range(cnt):
            pid, _eid, _lid, nid, ln, of = struct.unpack(">6H", d[no + 6 + 12 * k:no + 18 + 12 * k])
            if nid != 4:
                continue
            raw = d[no + so + of:no + so + of + ln]
            if pid == 3:
                return raw.decode("utf-16-be", "replace")
            if pid == 1 and not found:
                found = raw.decode("latin-1")
        return found

    def _load(self, d, face):
        bases = [0]
        if d[:4] == b"ttcf":
            n = struct.unpack(">I", d[8:12])[0]
            bases = list(struct.unpack(f">{n}I", d[12:12 + 4 * n]))
        base, t = bases[0], self._tables(d, bases[0])
        if face and len(bases) > 1:
            want = [w.lower() for w in str(face).split()]
            best = None
            for b in bases:
                tb = self._tables(d, b)
                nm = self._fullname(d, tb).lower()
                parts = nm.replace("-", " ").split()
                if all(w in parts for w in want):
                    extra = len(parts) - len(want)
                    if best is None or extra < best[0]:
                        best = (extra, b, tb)
            if best:
                _e, base, t = best
        self.name = self._fullname(d, t)
        ho = t["head"][0]
        self.upm = struct.unpack(">H", d[ho + 18:ho + 20])[0] or 1000
        loc_long = struct.unpack(">h", d[ho + 50:ho + 52])[0] == 1
        hh = t["hhea"][0]
        nh = struct.unpack(">H", d[hh + 34:hh + 36])[0]
        mo = t["hmtx"][0]
        self.adv = [struct.unpack(">H", d[mo + 4 * i:mo + 4 * i + 2])[0] for i in range(nh)]
        if "glyf" in t and "loca" in t and "maxp" in t:
            ng = struct.unpack(">H", d[t["maxp"][0] + 4:t["maxp"][0] + 6])[0]
            lo = t["loca"][0]
            if loc_long:
                self.loca = list(struct.unpack(f">{ng + 1}I", d[lo:lo + 4 * (ng + 1)]))
            else:
                self.loca = [2 * x for x in struct.unpack(f">{ng + 1}H", d[lo:lo + 2 * (ng + 1)])]
            self.glyf = (d, t["glyf"][0])
        co = t["cmap"][0]
        nsub = struct.unpack(">H", d[co + 2:co + 4])[0]
        best = None
        for i in range(nsub):
            pid, eid, off = struct.unpack(">HHI", d[co + 4 + 8 * i:co + 12 + 8 * i])
            fmt = struct.unpack(">H", d[co + off:co + off + 2])[0]
            score = {(3, 10): 4, (0, 4): 4, (3, 1): 3, (0, 3): 3}.get((pid, eid), 1 if pid == 0 else 0)
            if fmt in (4, 12) and (best is None or score > best[0]):
                best = (score, co + off, fmt)
        if not best:
            return
        _s, so, fmt = best
        if fmt == 4:
            segx2 = struct.unpack(">H", d[so + 6:so + 8])[0]
            seg = segx2 // 2
            ends = struct.unpack(f">{seg}H", d[so + 14:so + 14 + segx2])
            starts = struct.unpack(f">{seg}H", d[so + 16 + segx2:so + 16 + 2 * segx2])
            deltas = struct.unpack(f">{seg}h", d[so + 16 + 2 * segx2:so + 16 + 3 * segx2])
            rpos = so + 16 + 3 * segx2
            ros = struct.unpack(f">{seg}H", d[rpos:rpos + segx2])
            for k in range(seg):
                s, e, dl, ro = starts[k], ends[k], deltas[k], ros[k]
                if s == 0xFFFF:
                    continue
                for c in range(s, min(e, 0x2FFF) + 1):
                    if ro == 0:
                        g = (c + dl) & 0xFFFF
                    else:
                        gp = rpos + 2 * k + ro + 2 * (c - s)
                        g = struct.unpack(">H", d[gp:gp + 2])[0]
                        if g:
                            g = (g + dl) & 0xFFFF
                    if g:
                        self.cmap[c] = g
        else:
            ng = struct.unpack(">I", d[so + 12:so + 16])[0]
            for k in range(ng):
                s, e, g0 = struct.unpack(">III", d[so + 16 + 12 * k:so + 28 + 12 * k])
                for c in range(s, min(e, 0x2FFF) + 1):
                    self.cmap[c] = g0 + (c - s)

    def advance(self, g):
        return self.adv[g] if g < len(self.adv) else self.adv[-1]

    def width(self, text, size):
        if not self.ok:
            return len(text) * size * 0.56
        tot = 0.0
        for ch in text:
            g = self.cmap.get(ord(ch))
            tot += self.upm * 0.5 if g is None else self.advance(g)
        return tot * size / self.upm

    def outline(self, g, depth=0):
        """A glyph's contours in font units (y up): lists of (x, y, on_curve) points."""
        if not self.glyf or g + 1 >= len(self.loca) or depth > 6:
            return []
        d, go = self.glyf
        a, b = go + self.loca[g], go + self.loca[g + 1]
        if b <= a:
            return []
        nc = struct.unpack(">h", d[a:a + 2])[0]
        p = a + 10
        if nc >= 0:
            ends = struct.unpack(f">{nc}H", d[p:p + 2 * nc])
            p += 2 * nc
            ilen = struct.unpack(">H", d[p:p + 2])[0]
            p += 2 + ilen
            npts = (ends[-1] + 1) if nc else 0
            flags = []
            while len(flags) < npts:
                f = d[p]
                p += 1
                flags.append(f)
                if f & 8:
                    r = d[p]
                    p += 1
                    flags += [f] * r
            xs, ys = [], []
            for arr, short, same in ((xs, 2, 16), (ys, 4, 32)):
                v = 0
                for f in flags[:npts]:
                    if f & short:
                        dv = d[p]
                        p += 1
                        v += dv if f & same else -dv
                    elif not f & same:
                        v += struct.unpack(">h", d[p:p + 2])[0]
                        p += 2
                    arr.append(v)
            cons, s = [], 0
            for e in ends:
                cons.append([(xs[i], ys[i], bool(flags[i] & 1)) for i in range(s, e + 1)])
                s = e + 1
            return cons
        cons = []  # a composite glyph: other glyphs moved (and scaled) into place
        while True:
            fl, gi = struct.unpack(">HH", d[p:p + 4])
            p += 4
            if fl & 1:
                dx, dy = struct.unpack(">hh", d[p:p + 4])
                p += 4
            else:
                dx, dy = struct.unpack(">bb", d[p:p + 2])
                p += 2
            sx = sy = 1.0
            if fl & 8:
                sx = sy = struct.unpack(">h", d[p:p + 2])[0] / 16384
                p += 2
            elif fl & 0x40:
                sx, sy = (v / 16384 for v in struct.unpack(">hh", d[p:p + 4]))
                p += 4
            elif fl & 0x80:
                sx, _b, _c, sy = (v / 16384 for v in struct.unpack(">hhhh", d[p:p + 8]))
                p += 8
            if not fl & 2:
                dx = dy = 0  # matched points: rare in Latin letters, so the part stays where it is
            for c in self.outline(gi, depth + 1):
                cons.append([(x * sx + dx, y * sy + dy, on) for x, y, on in c])
            if not fl & 0x20:
                break
        return cons


_TTFS = {}


def ttf(path, face=None):
    key = (str(path), face)
    if key not in _TTFS:
        _TTFS[key] = TTF(path, face)
    return _TTFS[key]


def fit(font, lines, max_w, max_size, min_size=10):
    w1 = max((ttf(font).width(drawable(l, squeeze=False), 100) for l in lines if l), default=0) / 100
    if w1 <= 0:
        return int(max_size)
    return int(max(min_size, min(max_size, max_w / (w1 * 1.03))))


def wrap(font, text, size, max_w):
    lines, cur = [], ""
    for gap, w in re.findall(r"( *)(\S+)", drawable(text, squeeze=False)):
        t = (cur + (gap or " ") + w) if cur else w
        if cur and ttf(font).width(t, size) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def drawable(s, squeeze=True):
    """What the board and card fonts can draw: letters, numbers and everyday punctuation (no emoji)."""
    keep = "".join(ch for ch in str(s) if ord(ch) < 0x250 or 0x2010 <= ord(ch) <= 0x205E
                   or 0x20A0 <= ord(ch) <= 0x20BF or 0x2100 <= ord(ch) <= 0x214F)
    return re.sub(r"[ \t]+", " ", keep).strip() if squeeze else keep.strip()


def has_letters(s):
    return bool(re.search(r"[0-9A-Za-z\u00C0-\u024F]", str(s)))


def spaced(s):
    """Wide letter spacing, the way car names are set."""
    return "   ".join(" ".join(list(w)) for w in drawable(s).split())


class Ink:
    """Writes the text and fonts drawtext reads into the work folder, so no path needs escaping."""

    def __init__(self, work):
        self.work = Path(work)
        self.n = 0
        self.fonts = {}
        (self.work / "f").mkdir(parents=True, exist_ok=True)

    def font(self, path):
        key = str(path)
        if key not in self.fonts:
            name = f"f/{len(self.fonts) + 1}{Path(key).suffix.lower() or '.ttf'}"
            shutil.copyfile(key, self.work / name)
            self.fonts[key] = name
        return self.fonts[key]

    def draw(self, text, font, size, color, x, y, alpha=None, shadow=0, box=False):
        self.n += 1
        tf = f"t{self.n:03d}.txt"
        (self.work / tf).write_text(drawable(text, squeeze=False), encoding="utf-8")
        parts = [f"fontfile={self.font(font)}", f"textfile={tf}", "expansion=none", f"fontsize={q(size)}",
                 f"fontcolor={color}", f"x={q(x)}", f"y={q(y)}"]
        if shadow:
            parts += ["shadowcolor=black@0.65", f"shadowx={shadow}", f"shadowy={shadow}"]
        if alpha is not None:
            parts.append(f"alpha={q(alpha)}")
        if box:
            parts += ["box=1", "boxcolor=black@0.6", "boxborderw=6"]
        return "drawtext=" + ":".join(parts)


# ---------------------------------------------------------------- logos: shapes and letters as outlines

# The fonts the logos are drawn in, best first. A logo's letters are turned into shapes, so the SVG and
# the PNGs look the same on any computer.
LOGO_FONTS = {
    "geometric": [(_MAC + "Futura.ttc", "Medium"), (_MACS + "Avenir Next.ttc", "Medium"), (_WIN + "GOTHIC.TTF", None),
                  (_WIN + "arial.ttf", None), ("DejaVuSans.ttf", None), ("LiberationSans-Regular.ttf", None)],
    "geometric-bold": [(_MAC + "Futura.ttc", "Bold"), (_MACS + "Avenir Next.ttc", "Bold"), (_WIN + "GOTHICB.TTF", None),
                       (_WIN + "arialbd.ttf", None), ("DejaVuSans-Bold.ttf", None), ("LiberationSans-Bold.ttf", None)],
    "classic": [(_MACS + "Optima.ttc", "Bold"), (_MAC + "GillSans.ttc", "SemiBold"), (_WIN + "palabd.ttf", None),
                (_WIN + "georgiab.ttf", None), ("DejaVuSerif-Bold.ttf", None), ("LiberationSerif-Bold.ttf", None)],
    "luxury": [(_MAC + "Didot.ttc", "Bold"), (_MAC + "Bodoni 72.ttc", "Bold"), (_WIN + "BOD_B.TTF", None),
               (_WIN + "timesbd.ttf", None), ("DejaVuSerif-Bold.ttf", None), ("LiberationSerif-Bold.ttf", None)],
    "heavy": [(_MACS + "Avenir Next.ttc", "Heavy"), (_MAC + "Arial Black.ttf", None), (_WIN + "ariblk.ttf", None),
              ("DejaVuSans-Bold.ttf", None), ("LiberationSans-Bold.ttf", None)],
    "script": [(_MAC + "Brush Script.ttf", None), (_WIN + "BRUSHSCI.TTF", None), (_MAC + "Georgia Bold Italic.ttf", None),
               (_WIN + "georgiaz.ttf", None), ("DejaVuSerif-BoldItalic.ttf", None), ("LiberationSerif-BoldItalic.ttf", None)],
}

LOGO_DESIGNS = (
    ("wordmark", "the name in wide-spaced capitals, with a fine line under it"),
    ("ring", "the first letter inside a thin ring"),
    ("shield", "a crest: the letter cut out of a solid shield"),
    ("wings", "the letter in a small diamond, with swept wings"),
    ("hexagon", "the letter inside a hexagon"),
    ("script", "the name in flowing script, with a swept line under it"),
)


def logo_font(kind):
    for path, face in LOGO_FONTS[kind]:
        p = Path(path)
        if not p.is_absolute():
            found = _font_index().get(path.lower())
            if not found:
                continue
            p = Path(found)
        if p.is_file():
            f = ttf(p, face)
            if f.ok and f.glyf:
                return f
    for v in sorted(_font_index().values()):
        if v.lower().endswith(".ttf"):
            f = ttf(v)
            if f.ok and f.glyf:
                return f
    die("There's no font this tool can draw a logo with (a TrueType .ttf). Install one (DejaVu fonts are free).")


def area(c):
    return 0.5 * sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c)))


def bbox(cons):
    xs = [p[0] for c in cons for p in c]
    ys = [p[1] for c in cons for p in c]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 1, 1)


def move(cons, dx=0.0, dy=0.0, s=1.0, sy=None):
    sy = s if sy is None else sy
    return [[(x * s + dx, y * sy + dy) for x, y in c] for c in cons]


def flip(cons):
    """The same shapes the other way round: a filled shape becomes a hole (and a hole is filled)."""
    return [list(reversed(c)) for c in cons]


def filled(cons):
    """Turns shapes so the biggest one is filled (positive area); the rest keep their turn relative to it."""
    if not cons:
        return cons
    big = max(cons, key=lambda c: abs(area(c)))
    return flip(cons) if area(big) < 0 else cons


def ellipse(cx, cy, rx, ry, n=200):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def quad(p0, p1, p2, n=16):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (k / n for k in range(1, n + 1))]


def glyph_contours(font, g):
    """A glyph as flat outlines (y down, font units): the curves split into short straight pieces."""
    res = []
    for c in font.outline(g):
        if len(c) < 2:
            continue
        pts = list(c)
        if not any(on for _x, _y, on in pts):  # all off-curve: start between the first two
            x0, y0, _ = pts[0]
            x1, y1, _ = pts[1]
            pts.insert(0, ((x0 + x1) / 2, (y0 + y1) / 2, True))
        k = next(i for i, p in enumerate(pts) if p[2])
        pts = pts[k:] + pts[:k] + [pts[k]]
        poly = [(pts[0][0], -pts[0][1])]
        ctrl = None
        for x, y, on in pts[1:]:
            pt = (x, -y)
            if on:
                if ctrl is None:
                    poly.append(pt)
                else:
                    poly += quad(poly[-1], ctrl, pt, max(4, int(math.hypot(pt[0] - poly[-1][0], pt[1] - poly[-1][1]) / 25)))
                    ctrl = None
            else:
                if ctrl is not None:
                    mid = ((ctrl[0] + pt[0]) / 2, (ctrl[1] + pt[1]) / 2)
                    poly += quad(poly[-1], ctrl, mid, max(4, int(math.hypot(mid[0] - poly[-1][0], mid[1] - poly[-1][1]) / 25)))
                ctrl = pt
        if len(poly) > 2 and poly[0] == poly[-1]:
            poly.pop()
        if len(poly) > 2:
            res.append(poly)
    return filled(res)


def text_shapes(font, text, height, tracking=0.0):
    """The text as shapes, its capital letters `height` tall, starting at x 0 with the baseline at y 0.
    tracking adds space between letters, as a share of the height."""
    capg = font.cmap.get(ord("H"))
    cap_h = font.upm * 0.7
    if capg is not None:
        bb = bbox(glyph_contours(font, capg))
        if bb[3] > bb[1]:
            cap_h = bb[3] - bb[1]
    s = height / cap_h
    cons, x = [], 0.0
    chars = [ch for ch in text if ch.strip() or ch == " "]
    for i, ch in enumerate(chars):
        g = font.cmap.get(ord(ch))
        if g is None:
            x += font.upm * 0.5 * s + (tracking * height if i < len(chars) - 1 else 0)
            continue
        cons += move(glyph_contours(font, g), x, 0, s)
        x += font.advance(g) * s + (tracking * height if i < len(chars) - 1 else 0)
    return cons


def centred(cons, cx=0.0, cy=0.0):
    if not cons:
        return cons
    x0, y0, x1, y1 = bbox(cons)
    return move(cons, cx - (x0 + x1) / 2, cy - (y0 + y1) / 2)


def fit_in(cons, w, h, cx=0.0, cy=0.0):
    """Scales the shapes to fit inside a w by h box, centred on (cx, cy)."""
    if not cons:
        return cons
    x0, y0, x1, y1 = bbox(cons)
    s = min(w / max(1e-6, x1 - x0), h / max(1e-6, y1 - y0))
    return centred(move(cons, 0, 0, s), cx, cy)


def logo_letters(car_name):
    m = re.search(r"[^\W_]", str(car_name), re.UNICODE)
    return m.group(0).upper() if m else "A"


def feather(root, tip, lift, w0, n=28):
    p1 = ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2 - lift)
    top, bot = [], []
    for k in range(n + 1):
        t = k / n
        x = (1 - t) ** 2 * root[0] + 2 * (1 - t) * t * p1[0] + t * t * tip[0]
        y = (1 - t) ** 2 * root[1] + 2 * (1 - t) * t * p1[1] + t * t * tip[1]
        tx = 2 * (1 - t) * (p1[0] - root[0]) + 2 * t * (tip[0] - p1[0])
        ty = 2 * (1 - t) * (p1[1] - root[1]) + 2 * t * (tip[1] - p1[1])
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / ln, tx / ln
        h = w0 / 2 * (1 - t) ** 0.75
        top.append((x + nx * h, y + ny * h))
        bot.append((x - nx * h, y - ny * h))
    c = top + bot[::-1]
    return c if area(c) > 0 else c[::-1]


def shield(s=1.0, cy=0.0):
    pts = [(-380, -420)] + quad((-380, -420), (0, -372), (380, -420), 24)
    pts += [(380, 40)] + quad((380, 40), (380, 330), (0, 480), 28) + quad((0, 480), (-380, 330), (-380, 40), 28)
    c = [(x * s, (y - 30) * s + cy + 30) for x, y in pts]
    return c if area(c) > 0 else c[::-1]


def clip_half(poly, a, b, c):
    """The part of a shape where a*x + b*y >= c."""
    kept = []
    for i in range(len(poly)):
        p, q_ = poly[i], poly[(i + 1) % len(poly)]
        fp, fq = a * p[0] + b * p[1] - c, a * q_[0] + b * q_[1] - c
        if fp >= 0:
            kept.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            kept.append((p[0] + (q_[0] - p[0]) * t, p[1] + (q_[1] - p[1]) * t))
    return kept


def script_words(text, most=20):
    """The script design fits about 20 letters: whole words from the start."""
    if len(text) <= most:
        return text
    kept = ""
    for w in text.split():
        if len(kept) + len(w) + (1 if kept else 0) > most:
            break
        kept = (kept + " " + w).strip()
    return kept or text[:most]


def design(kind, text, letters):
    """One logo design, as shapes."""
    if kind == "wordmark":
        f = logo_font("geometric")
        t = text_shapes(f, text.upper(), 200, tracking=0.42)
        x0, y0, x1, y1 = bbox(t)
        line = [(x0, 60), (x1, 60), (x1, 70), (x0, 70)]
        return t + [line]
    if kind == "ring":
        f = logo_font("classic")
        return [ellipse(0, 0, 480, 480), ellipse(0, 0, 446, 446)[::-1]] + \
            fit_in(text_shapes(f, letters, 400), 560, 470)
    if kind == "shield":
        f = logo_font("geometric-bold")
        out_ = shield()
        gap = shield(0.9, 0)[::-1]
        inner = shield(0.86, 0)
        letter = flip(fit_in(text_shapes(f, letters, 360), 430, 380, 0, 10))
        return [out_, gap, inner] + letter
    if kind == "wings":
        f = logo_font("geometric-bold")
        dia = lambda r: [(0, -r), (r, 0), (0, r), (-r, 0)]
        cons = [dia(232), dia(204)[::-1]]
        cons += fit_in(text_shapes(f, letters, 190), 200, 176)
        for sgn in (1, -1):
            for root, tip, lift, w0 in (((150, -70), (720, -178), 46, 40), ((196, -24), (650, -82), 34, 36),
                                         ((196, 24), (580, 14), 22, 32), ((150, 70), (500, 104), 14, 28)):
                f_ = feather((sgn * root[0], root[1]), (sgn * tip[0], tip[1]), lift, w0)
                # trim the root where it would poke into the hollow middle of the diamond
                f_ = clip_half(f_, sgn, 1 if root[1] > 0 else -1, 206)
                cons.append(f_ if area(f_) > 0 else f_[::-1])
        return cons
    if kind == "hexagon":
        f = logo_font("heavy")
        hexo = [(480 * math.cos(math.radians(-90 + 60 * k)), 480 * math.sin(math.radians(-90 + 60 * k))) for k in range(6)]
        hexi = [(436 * math.cos(math.radians(-90 + 60 * k)), 436 * math.sin(math.radians(-90 + 60 * k))) for k in range(6)]
        return [hexo, hexi[::-1]] + fit_in(text_shapes(f, letters, 380), 500, 380)
    if kind == "script":
        f = logo_font("script")
        word = script_words(text)
        name = fit_in(text_shapes(f, word[:1].upper() + word[1:].lower() if word.isupper() else word, 300), 900, 300,
                      0, -40)
        x0, y0, x1, y1 = bbox(name)
        # a swept line under the name: thick in the middle, tapering to points, curving up at the right
        n = 40
        top, bot = [], []
        for k in range(n + 1):
            s = k / n
            x = x0 + 40 + (x1 - x0 - 40) * s
            y = y1 + 46 - 60 * s * s
            w = 13 * math.sin(math.pi * s) ** 0.8 + 0.5
            top.append((x, y - w))
            bot.append((x, y + w))
        swash = top + bot[::-1]
        return name + [swash if area(swash) > 0 else swash[::-1]]
    die(f'"{kind}" isn\'t one of the logo designs.')


def raster(cons, W, H, ss=4):
    """How much of each pixel the shapes cover (0 to 1), row by row: nonzero winding, ss samples a row."""
    buckets = [[] for _ in range(H * ss)]
    for c in cons:
        n = len(c)
        for i in range(n):
            x0, y0 = c[i]
            x1, y1 = c[(i + 1) % n]
            if y0 == y1:
                continue
            d = 1
            if y0 > y1:
                x0, y0, x1, y1, d = x1, y1, x0, y0, -1
            k0 = max(0, math.ceil(y0 * ss - 0.5))
            k1 = min(H * ss - 1, math.ceil(y1 * ss - 0.5) - 1)
            if k1 < k0:
                continue
            sl = (x1 - x0) / (y1 - y0)
            for k in range(k0, k1 + 1):
                buckets[k].append((x0 + ((k + 0.5) / ss - y0) * sl, d))
    w = 1.0 / ss
    rows = []
    for r in range(H):
        full = [0.0] * (W + 1)
        part = [0.0] * (W + 1)
        hit = False
        for s in range(ss):
            xs = buckets[r * ss + s]
            if len(xs) < 2:
                continue
            xs.sort()
            wind = 0
            for i in range(len(xs) - 1):
                wind += xs[i][1]
                if wind == 0:
                    continue
                a, b = max(0.0, xs[i][0]), min(float(W), xs[i + 1][0])
                if b <= a:
                    continue
                hit = True
                ia, ib = int(a), int(b)
                if ia == ib:
                    part[ia] += (b - a) * w
                else:
                    part[ia] += (ia + 1 - a) * w
                    full[ia + 1] += w
                    full[ib] -= w
                    if ib < W:
                        part[ib] += (b - ib) * w
        if not hit:
            rows.append(bytes(W))
            continue
        acc, row = 0.0, bytearray(W)
        for x in range(W):
            acc += full[x]
            v = acc + part[x]
            row[x] = 255 if v >= 1 else (int(v * 255 + 0.5) if v > 0 else 0)
        rows.append(bytes(row))
    return rows


def write_png(path, W, H, alpha_rows, colour_of_row):
    raw = bytearray()
    for y, a in enumerate(alpha_rows):
        r, g, b = colour_of_row(y)
        row = bytearray(4 * W)
        row[0::4] = bytes([r]) * W
        row[1::4] = bytes([g]) * W
        row[2::4] = bytes([b]) * W
        row[3::4] = a
        raw += b"\x00" + row

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def chrome(H):
    """A polished-metal look: light at the top, a dark band below the middle, light again at the bottom."""
    stops = [(0.0, (250, 251, 252)), (0.42, (196, 201, 207)), (0.52, (110, 116, 124)), (0.62, (170, 176, 183)),
             (1.0, (236, 238, 240))]

    def at(y):
        t = y / max(1, H - 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                return tuple(int(c0[i] + (c1[i] - c0[i]) * u) for i in range(3))
        return stops[-1][1]
    return at


def placed(cons, long_side=None, box=None, pad=0.07):
    """The shapes moved and scaled onto a canvas: long_side pixels on the long side, or to fit a box."""
    x0, y0, x1, y1 = bbox(cons)
    w, h = x1 - x0, y1 - y0
    p = pad * max(w, h)
    if box:
        s = min(box[0] / (w + 2 * p), box[1] / (h + 2 * p))
    else:
        s = long_side / (max(w, h) + 2 * p)
    W, H = max(1, int(math.ceil((w + 2 * p) * s))), max(1, int(math.ceil((h + 2 * p) * s)))
    return move(cons, (p - x0) * s, (p - y0) * s, s), W, H


def write_svg(path, cons, colour, W, H):
    d = []
    for c in cons:
        d.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in c) + " Z")
    Path(path).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
        f'<path fill="{colour}" fill-rule="nonzero" d="{" ".join(d)}"/>\n</svg>\n', encoding="utf-8")


# ---------------------------------------------------------------- the car

def load_car(folder):
    raw = read_json(folder / "car.json")
    if not isinstance(raw, dict):
        die("car.json should be an object with the car's name in it.")
    car = {
        "name": str(raw.get("name") or folder.name).strip(),
        "maker": str(raw.get("maker") or "").strip(),
        "tagline": str(raw.get("tagline") or "").strip(),
        "kind": "real" if str(raw.get("kind") or "").strip().lower() == "real" else "concept",
        "brief": str(raw.get("brief") or "").strip(),
        "description": str(raw.get("description") or "").strip(),
        "colour": str(raw.get("colour") or raw.get("color") or "").strip(),
        "inside": str(raw.get("inside") or "").strip(),
        "logo": raw.get("logo") if isinstance(raw.get("logo"), dict) else None,
    }
    return car, raw


def pic(folder, role):
    """The car's picture for a role: pictures/front.jpg (or .png, .webp: the newest one wins)."""
    return newest(folder / "pictures", role, STILL_EXT)


def all_pics(folder):
    return {r: pic(folder, r) for r in ROLES if pic(folder, r)}


def the_car(car):
    """How a sentence names the car: "the Aurora", or "Dad's Mustang" as it is."""
    n = car["name"]
    if re.match(r"(?i)^(the|a|an|my|our|your)\s", n) or re.search(r"[’']s\b", n):
        return n
    return f"the {n}"


def car_refs(folder, car, view=None, most=3):
    """The pictures of the car to attach, best first: a real car's photos, or the concept and the
    angle that matches the view."""
    pics = all_pics(folder)
    order = []
    if view == "interior":
        order += ["interior-1", "interior-2"] + (["interior-3"] if car["kind"] != "real" else [])
    elif view in ANGLES:
        order.append(view)
    if car["kind"] == "real":
        order += ["photo-1", "photo-2", "photo-3"]
    else:
        order += ["concept", "front-3q", "side", "rear-3q", "front", "rear"]
    refs = []
    for r in order:
        if r in pics and pics[r] not in refs:
            refs.append(pics[r])
    return refs[:most]


def ref_words(n):
    return {1: "reference image 1", 2: "reference images 1 and 2"}.get(n, f"reference images 1 to {n}")


def car_line(car):
    """One line about the car: its name, maker and what it is."""
    bits = [car["name"]]
    if car["maker"]:
        bits.append(f"by {car['maker']}")
    bits.append("(a real car, from photos)" if car["kind"] == "real" else "(a concept car)")
    return " ".join(bits)


# ---------------------------------------------------------------- commands: setup

def take_picture(src, dst):
    convert_photo(src, dst)
    s = any_image_size(dst)
    return s


def flip_picture(path):
    """Mirrors a picture left to right, in place."""
    tmp = path.with_name(path.stem + ".flip.jpg")
    if shutil.which("sips"):
        r = subprocess.run(["sips", "-f", "horizontal", str(path), "--out", str(tmp)], capture_output=True, text=True)
        if r.returncode == 0 and tmp.exists():
            os.replace(tmp, path)
            return
    if ffmpeg(required=False):
        run_ff(["-i", str(path), "-vf", "hflip", "-q:v", "2", str(tmp)], "flip the picture")
        os.replace(tmp, path)
        return
    die("Flipping a picture needs a Mac or ffmpeg (doctor says how to get it).")


def check_picture(path, what):
    p = Path(path).expanduser()
    if not p.is_file():
        die(f"There's no {what} at {p}.")
    if p.suffix.lower() not in PHOTO_EXT:
        die(f"{p.name} isn't a picture. Use a JPG, PNG or HEIC.")
    return p


def maker_note(kind):
    out("NOTE", "The maker goes on the end card. " + (
        "If it's a real car maker, leave it off (--maker \"\"): a fan-made ad shouldn't look like the maker's own."
        if kind == "real" else "Make one up: never a real car maker's name on a concept car."))


NAME_MAX = 40
TOO_LONG = ("That name is {n} letters long, and the cards and the logo fit up to 40. Car names are one to three words: "
            "a longer line can be the tagline (--tagline).")


def cmd_new(args):
    name = " ".join(args.name).strip()
    if not name:
        die('Give the car a name (you can change it later): garage.py new "Aurora" --sketch napkin.jpg')
    if not has_letters(name):
        die(f'"{name}" has no letters or numbers in it, and the logo and the cards can only draw those. '
            'Give it a name like "Aurora" (you can change it later).')
    if len(name) > NAME_MAX:
        die(TOO_LONG.format(n=len(name)))
    if args.sketch and args.photo:
        die("A car starts from a sketch (a new design) or from photos (a car that's real): pick one.")
    photos = args.photo or []
    if len(photos) > 3:
        die("Up to 3 photos of the car: the best side, then two more angles.")
    # every picture is checked first, so a wrong one leaves no empty car behind
    sketch = check_picture(args.sketch, "sketch") if args.sketch else None
    photos = [check_picture(p, "photo") for p in photos]
    fmt = args.format or "16:9"
    if fmt not in SIZES:
        die('The format is "16:9" (a TV, YouTube) or "9:16" (phones: Reels, TikTok, Shorts).')
    home = garage_home()
    home.mkdir(parents=True, exist_ok=True)
    base = slugify(name)
    folder, n = home / base, 2
    while folder.exists():
        folder, n = home / f"{base}-{n}", n + 1
    (folder / "pictures").mkdir(parents=True)
    kind = "real" if photos else "concept"
    if (args.maker or "").strip():
        maker_note(kind)
    raw = {"name": name, "maker": args.maker or "", "tagline": "", "kind": kind, "brief": args.brief or "",
           "description": "", "colour": "", "inside": "", "format": fmt,
           "made": datetime.date.today().isoformat()}
    try:
        if sketch:
            s = take_picture(sketch, folder / "pictures" / "sketch.jpg")
            out("SKETCH", f"pictures/sketch.jpg ({s[0]}x{s[1]})" if s else "pictures/sketch.jpg")
        for i, p in enumerate(photos, 1):
            s = take_picture(p, folder / "pictures" / f"photo-{i}.jpg")
            out("PHOTO", f"pictures/photo-{i}.jpg ({s[0]}x{s[1]})" if s else f"pictures/photo-{i}.jpg")
            if s and min(s) < 700:
                out("NOTE", f"photo {i} is small ({s[0]}x{s[1]}): a bigger one keeps the car's details sharper.")
    except SystemExit:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    write_json(folder / "car.json", raw)
    set_current(folder)
    out("NEW", f"{name}: " + ("a real car, from photos" if kind == "real" else
                              "a concept car" + (", from a sketch" if sketch else ", from words")))
    if folder.name != base:
        out("NOTE", f"There's already a car called {base}, so this one is {folder.name}.")
    out("FOLDER", str(folder))
    if kind == "real":
        out("NEXT", 'describe it (garage.py describe "a red 1990s hatchback..."), then name it, then the commercial')
    else:
        out("NEXT", 'describe it (garage.py describe "a low two-door electric coupe..."), then prompts concept')


def cmd_describe(args):
    folder = resolve_car(args)
    car, raw = load_car(folder)
    text = " ".join(args.text).strip()
    if not (text or args.colour or args.inside or args.brief):
        out("CAR", car_line(car))
        out("BRIEF", car["brief"] or "(not set)")
        out("WORDS", car["description"] or "(nothing yet)")
        out("COLOUR", car["colour"] or "(not set)")
        out("INSIDE", car["inside"] or "(not set)")
        return
    if text:
        raw["description"] = text
    if args.colour:
        raw["colour"] = args.colour.strip()
    if args.inside:
        raw["inside"] = args.inside.strip()
    if args.brief:
        raw["brief"] = args.brief.strip()
    write_json(folder / "car.json", raw)
    car, raw = load_car(folder)
    out("CAR", car_line(car))
    if text:
        out("WORDS", car["description"])
        n = words(text)
        if n > 70:
            out("NOTE", f"That's {n} words. Every prompt carries it: 20 to 60 words works best.")
    if args.colour:
        out("COLOUR", car["colour"])
    if args.inside:
        out("INSIDE", car["inside"])
    if args.brief:
        out("BRIEF", car["brief"])
    out("SAVED", str(folder / "car.json"))


def cmd_name(args):
    folder = resolve_car(args)
    car, raw = load_car(folder)
    name = " ".join(args.name).strip()
    if not (name or args.maker is not None or args.tagline is not None):
        out("NAME", car["name"])
        out("MAKER", car["maker"] or "(none)")
        out("TAGLINE", car["tagline"] or "(none)")
        return
    old, old_car = car["name"], dict(car)
    if name and not has_letters(name):
        die(f'"{name}" has no letters or numbers in it, and the logo and the cards can only draw those.')
    if len(name) > NAME_MAX:
        die(TOO_LONG.format(n=len(name)))
    if name:
        raw["name"] = name
    if args.maker is not None:
        raw["maker"] = args.maker.strip()
        if raw["maker"]:
            maker_note(car["kind"])
    if args.tagline is not None:
        raw["tagline"] = args.tagline.strip()
    write_json(folder / "car.json", raw)
    car, raw = load_car(folder)
    out("NAME", car["name"] + (f", by {car['maker']}" if car["maker"] else ""))
    if car["tagline"]:
        out("TAGLINE", car["tagline"])
        if words(car["tagline"]) > 7:
            out("NOTE", "Taglines land best at 2 to 6 words.")
    if name and name != old and car["logo"] and car["logo"].get("text", "").lower() == old.lower():
        out("NOTE", f'The logo still says "{old}": make it again with garage.py logo.')
    out("SAVED", str(folder / "car.json"))
    cj = folder / "commercial.json"
    before, now = last_line(old_car), last_line(car)
    if cj.exists() and before != now:
        try:
            cm = json.loads(cj.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cm = None
        hits = [sc for sc in (cm.get("scenes") if isinstance(cm, dict) else None) or []
                if isinstance(sc, dict) and str(sc.get("vo") or "").strip() == before]
        if hits:
            for sc in hits:
                sc["vo"] = now
            write_json(cj, cm)
            out("COMMERCIAL", f'the narrator\'s last line now says: "{now}"')
            for sc in hits:
                if isinstance(sc.get("id"), int) and newest(folder / "sound", f"vo-{sc['id']:02d}", AUDIO_EXT):
                    out("NOTE", f"Record that voice line again (sound/vo-{sc['id']:02d}): it still says the old words.")
        elif cm is not None:
            out("NOTE", f'The narrator\'s lines in commercial.json were changed by hand, so they\'re left alone. '
                f'With the new name, the last line would be: "{now}"')


ROLE_ALIASES = {"photo": "photo", "interior": "interior", "dashboard": "interior-1", "seats": "interior-2",
                "detail": "interior-3", "inside": "interior", "front3q": "front-3q", "front-34": "front-3q",
                "front-three-quarter": "front-3q", "rear3q": "rear-3q", "rear-34": "rear-3q",
                "rear-three-quarter": "rear-3q", "back": "rear", "profile": "side", "above": "top",
                "drawing": "sketch", "render": "concept"}


def cmd_add(args):
    folder = resolve_car(args)
    car, raw = load_car(folder)
    role = ROLE_ALIASES.get(args.role.lower(), args.role.lower())
    src = check_picture(args.file, "picture")
    pics = all_pics(folder)
    if role in ("photo", "interior"):
        slots = [f"{role}-{i}" for i in (1, 2, 3)]
        role = next((s for s in slots if s not in pics), None)
        if not role:
            die(f"All three {args.role} pictures are there. To replace one, name it: add {slots[0]} FILE")
    if role not in ROLES:
        die(f'"{args.role}" isn\'t a picture this car has. Use one of: sketch, photo, concept, interior '
            f'(or interior-1 to 3), {", ".join(ANGLES)}.')
    dst = folder / "pictures" / f"{role}.jpg"
    old = pic(folder, role)
    had = old is not None
    s = take_picture(src, dst)
    for o in (folder / "pictures").glob(f"{role}.*"):
        if o.resolve() != dst.resolve() and o.suffix.lower() in STILL_EXT:
            o.unlink()   # the picture this one replaces
    if args.flip:
        flip_picture(dst)
    out("ADDED", f"{ROLE_WORDS[role]}: pictures/{role}.jpg" + (f" ({s[0]}x{s[1]})" if s else "")
        + (", flipped" if args.flip else "") + (", in place of the old one" if had else ""))
    if s and role in ANGLES + ("concept",) and s[0] < s[1]:
        out("NOTE", "It's a tall picture: car pictures work best wide (16:9), with the whole car in frame.")
    if role == "concept" and had and any(r in pics for r in ANGLES + ("interior-1",)):
        out("NOTE", "The angles and the inside were made from the old concept: make them again if it changed much.")
    if role.startswith("photo") and car["kind"] != "real":
        raw["kind"] = "real"
        write_json(folder / "car.json", raw)
        out("NOTE", "With a photo of the car, it's a real car now: the commercial is made from its photos.")
    pics = all_pics(folder)
    out("PICTURES", ", ".join(r for r in ROLES if r in pics))
    left = [v for v in ANGLES if v not in pics]
    n_in = sum(1 for r in pics if r.startswith("interior"))
    if role == "sketch":
        nxt = "prompts concept"
    elif role == "concept":
        nxt = "prompts interior, prompts angles, or the name and logo"
    elif role in ANGLES and left:
        nxt = f"the other views ({', '.join(left)}), then board"
    elif role.startswith("interior") and n_in < 3:
        nxt = "the other inside pictures" + (", or prompts angles" if len(left) == len(ANGLES) else "")
    elif role.startswith("photo"):
        nxt = ("describe it, then the commercial" if not car["description"] else
               "the commercial" if not (folder / "commercial.json").exists() else "board, or cut the commercial again")
    else:
        nxt = "board"
    out("NEXT", nxt)


# ---------------------------------------------------------------- the pictures to make

STUDIO = ("A clean design-studio setting: a smooth pale grey floor, a seamless grey backdrop, big soft lights and "
          "gentle reflections in the paint.")
NO_BADGES = "No text, no watermarks, and no badges or logos of real car makers."
KEEP_REAL = ("Keep the car exactly as in the photos, with nothing added: no text, captions, watermarks or new logos, "
             "and a blank number plate.")


def keep_words(car):
    """A concept car gets no real maker's badge; a real car stays exactly as it is, plate blanked."""
    return KEEP_REAL if car["kind"] == "real" else NO_BADGES
VIEW_WORDS = {
    "front": "a straight-on front view, the car facing you, from headlight height",
    "front-3q": "a front three-quarter view: the front of the car toward the left of the picture, angled toward you, "
                "from headlight height",
    "side": "a side view (the profile), the front of the car pointing to the left of the picture, from door height",
    "rear-3q": "a rear three-quarter view: the back of the car toward the right of the picture, angled toward you, "
               "the front pointing away to the left, from headlight height",
    "rear": "a straight-on rear view, from tail-light height",
    "top": "a view from directly above, the front of the car pointing to the top of the picture",
}
INSIDE_VIEWS = {
    "interior-1": ("the dashboard", "The view from just behind the front seats, looking forward: the dashboard, the "
                   "steering wheel, the screens and the windscreen, with daylight coming in."),
    "interior-2": ("the seats", "The view through the open driver's door: the front seats, the back seats, the door "
                   "trim and the centre console."),
    "interior-3": ("a detail", "A close-up detail: the steering wheel and the controls, showing the materials "
                   "(stitching, metal, glass) up close."),
}


def picture_params(prompt):
    return {"model": "auto", "use_case": "product", "aspect_ratio": "16:9", "prompt": prompt}


def concept_item(folder, car):
    sketch = pic(folder, "sketch")
    if not sketch and not car["description"] and not car["brief"]:
        return None, "Say what the car is like first (garage.py describe ...), or add a sketch."
    p = ["A professional automotive design render of a brand-new concept car, wide 16:9 frame."]
    if sketch:
        p.append("Turn the sketch in reference image 1 into the finished car: keep its exact shape, proportions, "
                 "stance and lines, and every feature drawn in it (the lights, the grille, the windows, the wheels, "
                 "any wings or vents), made real.")
    if car["brief"]:
        p.append(f"What it's for: {sentence(car['brief'])}")
    if car["description"]:
        p.append(f"The car: {sentence(car['description'])}")
    if car["colour"]:
        p.append(f"Paint: {sentence(car['colour'])}")
    p.append(f"The view: {VIEW_WORDS['front-3q']}, the whole car in frame with space around it.")
    p.append(STUDIO)
    p.append("Photorealistic, like a car maker's official concept-car reveal photo. " + NO_BADGES)
    refs = [sketch] if sketch else []
    return {"role": "concept", "what": "the concept car", "refs": [rel(folder, r) for r in refs],
            "params": picture_params(" ".join(p))}, None


def inside_items(folder, car):
    refs = car_refs(folder, car)
    if not refs:
        return [], ("Make the concept car first (prompts concept)." if car["kind"] == "concept"
                    else "Add a photo of the car first (garage.py add photo FILE).")
    items = []
    for role, (what, view) in INSIDE_VIEWS.items():
        p = [f"The inside of the car in {ref_words(len(refs))}, designed to match its outside: the same style, shapes "
             "and colours, wide 16:9 frame.", view]
        if car["inside"]:
            p.append(f"The inside: {sentence(car['inside'])}")
        elif car["description"]:
            p.append(f"The car: {sentence(car['description'])}")
        p.append("Photorealistic, like a car maker's official interior photo, soft natural light. No people. "
                 + keep_words(car))
        items.append({"role": role, "what": f"the inside: {what}", "refs": [rel(folder, r) for r in refs],
                      "params": picture_params(" ".join(p))})
    return items, None


def angle_items(folder, car):
    pics = all_pics(folder)
    base = [pics[r] for r in (("photo-1", "photo-2", "photo-3") if car["kind"] == "real" else ("concept",)) if r in pics]
    if not base:
        return [], ("Make the concept car first (prompts concept)." if car["kind"] == "concept"
                    else "Add a photo of the car first (garage.py add photo FILE).")
    items = []
    for view in ANGLES:
        refs = base[:3]
        p = [f"The exact same car as in {ref_words(len(refs))}: the same shape, proportions, lights, wheels and "
             f"paint{' (' + car['colour'] + ')' if car['colour'] else ''}, wide 16:9 frame.",
             f"The view: {VIEW_WORDS[view]}."]
        if car["description"] and view in ("rear", "rear-3q", "top"):
            p.append(f"The sides the picture doesn't show follow the design: {sentence(car['description'])}")
        p += ["The whole car in frame and centred, filling about four-fifths of the width, at the same distance and "
             "with the same lens as the other views.",
             STUDIO, "Photorealistic, like a car maker's press photo. " + keep_words(car)]
        items.append({"role": view, "what": f"{ANGLE_LABELS[view].lower()} view", "refs": [rel(folder, r) for r in refs],
                      "params": picture_params(" ".join(p))})
    return items, None


def cmd_prompts(args):
    folder = resolve_car(args)
    car, raw = load_car(folder)
    kinds = ["concept", "interior", "angles"] if args.kind == "all" else [args.kind]
    if car["kind"] == "real" and "concept" in kinds:
        if args.kind == "concept":
            die("This car is real (it has photos), so there's no concept to make: prompts interior or angles.")
        kinds.remove("concept")
    plan = read_json(folder / "pictures.json") if (folder / "pictures.json").exists() else {}
    plan = plan if isinstance(plan, dict) else {}
    plan.update({"car": car["name"], "folder": str(folder)})
    have = plan.get("pictures") if isinstance(plan.get("pictures"), list) else []
    made = []
    for k in kinds:
        if k == "concept":
            it, why = concept_item(folder, car)
            items = [it] if it else []
        elif k == "interior":
            items, why = inside_items(folder, car)
        else:
            items, why = angle_items(folder, car)
        if not items:
            out("NOT YET", f"{k}: {why}")
            continue
        made += items
    if not made:
        die("Nothing to make yet: see above.")
    roles = {i["role"] for i in made}
    plan["pictures"] = [i for i in have if isinstance(i, dict) and i.get("role") not in roles] + made
    write_json(folder / "pictures.json", plan)
    for i in made:
        att = (", attach: " + ", ".join(i["refs"])) if i["refs"] else ", nothing to attach"
        out("PICTURE", f"{i['role']}: {i['what']}{att}")
        out("PROMPT", i["params"]["prompt"])
    out("SAVED", f"{folder / 'pictures.json'} (every prompt, with what to attach)")
    out("NEXT", "make each picture, then: garage.py add ROLE FILE")


# ---------------------------------------------------------------- commands: the logo

def write_png_on(path, W, H, alpha_rows, fg, bg=(255, 255, 255)):
    """A flat picture (no see-through): fg shapes on a bg colour."""
    raw = bytearray()
    lut = [bytes(int(bg[c] + (fg[c] - bg[c]) * a / 255 + 0.5) for c in range(3)) for a in range(256)]
    for a in alpha_rows:
        raw += b"\x00" + b"".join(lut[v] for v in a)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def logo_text(car, args):
    text = (args.text or car["name"]).strip()
    if not re.search(r"[^\W_]", text):
        die("The logo needs a name with letters or numbers in it: --text \"AURORA\"")
    return text


def cmd_logo(args):
    folder = resolve_car(args)
    car, raw = load_car(folder)
    text = logo_text(car, args)
    letter = (args.letter or logo_letters(text)).strip()
    if not letter or len(letter) > 2:
        die("--letter is one or two letters, like A or AX.")
    colour = (args.colour or (car["logo"] or {}).get("colour") or "#1C1F24").strip()
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", colour):
        die('--colour is a colour like "#1C1F24".')
    dest = folder / "logo"
    dest.mkdir(exist_ok=True)
    t0 = datetime.datetime.now()
    dropped = [ch for ch in text if ch.strip() and logo_font("geometric").cmap.get(ord(ch)) is None]
    if dropped:
        out("NOTE", f"The logo fonts have no {''.join(dropped)}, so those are left out.")
    short = script_words(text)
    if short != text and (args.pick is None or LOGO_DESIGNS[min(max(args.pick, 1), len(LOGO_DESIGNS)) - 1][0] == "script"):
        out("NOTE", f'The script design fits about 20 letters, so it says "{short}". --text "..." sets other words.')
    if args.pick is None:
        cw, ch_, cols = 620, 470, 3
        W, H = cw * cols, ch_ * 2
        cons, labf = [], logo_font("geometric")
        for i, (kind, _what) in enumerate(LOGO_DESIGNS):
            cx, cy = cw * (i % cols) + cw / 2, ch_ * (i // cols) + ch_ / 2 - 24
            cons += fit_in(design(kind, text, letter), cw * 0.72, ch_ * 0.6, cx, cy)
            lab = text_shapes(labf, f"{i + 1}  {kind.upper()}", 20, tracking=0.25)
            x0, y0, x1, y1 = bbox(lab)
            cons += move(lab, cx - (x0 + x1) / 2, ch_ * (i // cols) + ch_ - 34)
        rows = raster(cons, W, H, ss=3)
        sheet = dest / "logo-options.png"
        write_png_on(sheet, W, H, rows, rgb(colour))
        out("LOGOS", f"{sheet}  (six designs for {text.upper()}: look at it)")
        for i, (kind, what) in enumerate(LOGO_DESIGNS, 1):
            out(f"  {i}", f"{kind}: {what}")
        out("TIME", f"{(datetime.datetime.now() - t0).total_seconds():.0f} s")
        out("NEXT", "pick one: garage.py logo --pick 3")
        return
    if not 1 <= args.pick <= len(LOGO_DESIGNS):
        die(f"--pick is a number from 1 to {len(LOGO_DESIGNS)}.")
    kind = LOGO_DESIGNS[args.pick - 1][0]
    cons = design(kind, text, letter)
    pc, W, H = placed(cons, long_side=1200)
    write_svg(dest / "logo.svg", pc, colour, W, H)
    rows = raster(pc, W, H, ss=4)
    write_png(dest / "logo.png", W, H, rows, lambda y: rgb(colour))
    write_png(dest / "logo-white.png", W, H, rows, lambda y: (255, 255, 255))
    write_png(dest / "logo-chrome.png", W, H, rows, chrome(H))
    write_png_on(dest / "logo-preview.png", W, H, rows, rgb(colour))
    raw["logo"] = {"design": kind, "text": text, "letter": letter, "colour": colour}
    write_json(folder / "car.json", raw)
    out("LOGO", f"{kind} for {text.upper()}: {W}x{H}")
    out("FILES", f"{dest / 'logo.svg'}  (sharp at any size: for print, stickers, the web)")
    out("", f"{dest / 'logo.png'}  (see-through, in {colour})")
    out("", f"{dest / 'logo-white.png'}  (for dark backgrounds)")
    out("", f"{dest / 'logo-chrome.png'}  (polished metal: the commercial uses it)")
    out("PICTURE", f"{dest / 'logo-preview.png'}  (on white: look at it)")
    out("TIME", f"{(datetime.datetime.now() - t0).total_seconds():.0f} s")
    out("NEXT", "board, or the commercial")


# ---------------------------------------------------------------- commands: the board and the spin viewer

SPIN = (("front", False), ("front-3q", False), ("side", False), ("rear-3q", False), ("rear", False),
        ("rear-3q", True), ("side", True), ("front-3q", True))


def small_jpeg(src, work, name, side=1280):
    dst = work / f"{name}.jpg"
    convert_photo(src, dst, max_side=side)
    return base64.b64encode(dst.read_bytes()).decode()


def write_spin(folder, car, pics, work):
    have = [v for v in ("front", "front-3q", "side", "rear-3q", "rear") if v in pics]
    if len(have) < 3:
        return None, have
    data = {v: small_jpeg(pics[v], work, f"spin-{v}") for v in have}
    imgs = "".join(f'<img src="data:image/jpeg;base64,{data[v]}" alt="{ANGLE_LABELS[v]}"'
                   + (' class="m"' if m else "") + ">" for v, m in SPIN if v in data)
    title = html.escape(car["name"])
    sub = html.escape(car["tagline"] or (car["maker"] or ""))
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}: every angle</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;
background:radial-gradient(ellipse at 50% 40%,#2b3038,#0c0e11 72%);color:#eef0f3;user-select:none;-webkit-user-select:none;
font:15px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
h1{{font-weight:300;letter-spacing:.34em;margin:18px 0 2px;text-transform:uppercase;font-size:clamp(22px,4vw,40px);text-align:center}}
.sub{{color:#9aa1ab;margin-bottom:12px;letter-spacing:.06em}}
#stage{{position:relative;width:min(94vw,1200px);aspect-ratio:16/9;cursor:grab;touch-action:none}}
#stage.drag{{cursor:grabbing}}
#stage img{{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;opacity:0;pointer-events:none;-webkit-user-drag:none}}
#stage img.m{{transform:scaleX(-1)}}
.hint{{color:#7f8690;margin:12px 0 18px;font-size:13px;letter-spacing:.04em}}
</style></head><body>
<h1>{title}</h1>{f'<div class="sub">{sub}</div>' if sub else ''}
<div id="stage" tabindex="0" aria-label="The car: drag to turn it round">{imgs}</div>
<div class="hint">Drag to turn it round. The arrow keys work too.</div>
<script>
(function () {{
  var stage = document.getElementById('stage');
  var imgs = Array.prototype.slice.call(stage.querySelectorAll('img'));
  var n = imgs.length, pos = 0, auto = true, drag = null, last = null;
  function show() {{
    var p = ((pos % n) + n) % n, i = Math.floor(p), f = p - i, j = (i + 1) % n;
    for (var k = 0; k < n; k++) {{
      var im = imgs[k];
      if (k === i) {{ im.style.opacity = 1; im.style.zIndex = 1; }}
      else if (k === j) {{ im.style.opacity = f; im.style.zIndex = 2; }}
      else {{ im.style.opacity = 0; im.style.zIndex = 0; }}
    }}
  }}
  function tick(t) {{
    if (last !== null && auto) pos += (t - last) / 1000 * 0.45;
    last = t; show(); requestAnimationFrame(tick);
  }}
  stage.addEventListener('pointerdown', function (e) {{
    auto = false; drag = {{x: e.clientX, p: pos}}; stage.classList.add('drag');
    if (stage.setPointerCapture) stage.setPointerCapture(e.pointerId);
  }});
  stage.addEventListener('pointermove', function (e) {{
    if (!drag) return;
    pos = drag.p - (e.clientX - drag.x) / stage.clientWidth * n * 0.9;
  }});
  function up() {{ drag = null; stage.classList.remove('drag'); pos = Math.round(pos * 4) / 4; }}
  stage.addEventListener('pointerup', up);
  stage.addEventListener('pointercancel', up);
  document.addEventListener('keydown', function (e) {{
    if (e.key === 'ArrowLeft') {{ auto = false; pos = Math.round(pos) - 1; }}
    if (e.key === 'ArrowRight') {{ auto = false; pos = Math.round(pos) + 1; }}
  }});
  show(); requestAnimationFrame(tick);
}})();
</script>
</body></html>"""
    dest = folder / "spin.html"
    dest.write_text(page, encoding="utf-8")
    return dest, have


def cmd_board(args):
    folder = resolve_car(args)
    car, raw = load_car(folder)
    pics = all_pics(folder)
    bad = [rel(folder, p) for p in pics.values() if cut_short(p)]
    if bad:
        one = len(bad) == 1
        die(f"{listing(bad)} stop{'s' if one else ''} part of the way through (a download that didn't finish?). "
            f"Make or download {'it' if one else 'them'} again, or delete {'it' if one else 'them'}, then run board again.")
    hero_role = "photo-1" if car["kind"] == "real" else "concept"
    if hero_role not in pics:
        die("The board needs " + ("a photo of the car (add photo FILE)." if car["kind"] == "real"
                                  else "the concept car first (prompts concept, then add concept FILE)."))
    ffmpeg()
    W, H = 1920, 1080
    work = fresh_work(folder, ".garage-board")
    ink = Ink(work)
    wide, light, bold = find_font("wide"), find_font("light"), find_font("bold")
    accent = col("#D9B27C")
    side_a = ("sketch", "THE SKETCH") if car["kind"] == "concept" else ("photo-2", "ANOTHER PHOTO")
    if side_a[0] not in pics and "top" in pics:
        side_a = ("top", "TOP")
    tiles = [(48, 150, 1200, 675, hero_role, "THE CONCEPT" if car["kind"] == "concept" else "THE CAR"),
             (1272, 150, 600, 333, side_a[0], side_a[1]),
             (1272, 492, 600, 333, "interior-1", "INSIDE")]
    tw = (W - 96 - 5 * 12) // 6
    th = int(tw * 9 / 16)
    for k, v in enumerate(ANGLES):
        tiles.append((48 + k * (tw + 12), 864, tw, th, v, ANGLE_LABELS[v]))
    args_ = ["-f", "lavfi", "-i", f"color=c=0x101216:s={W}x{H}:d=1"]
    fc, last, k, draws = [], "0:v", 1, []
    for (x, y, w, h, role, label) in tiles:
        if role in pics:
            args_ += ["-i", str(pics[role])]
            fc.append(f"[{k}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[t{k}]")
            fc.append(f"[{last}][t{k}]overlay={x}:{y}[o{k}]")
            last, k = f"o{k}", k + 1
            ls = 15 if w < 400 else 18
            draws.append(ink.draw(label, bold, ls, "white", x + 10, y + h - ls - 12, box=True))
        else:
            draws.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=0x1A1D23:t=fill")
            ls = 15 if w < 400 else 20
            draws.append(ink.draw(label, bold, ls, col("#6E7580"), f"{x}+({w}-text_w)/2", int(y + h / 2 - ls * 1.1)))
            draws.append(ink.draw("not added yet" if role.startswith("photo") else "not made yet", light, ls - 3,
                                  col("#555B64"), f"{x}+({w}-text_w)/2", int(y + h / 2 + 4)))
    logo = folder / "logo" / "logo-white.png"
    tx = 48
    if logo.is_file():
        lw, lh = image_size(logo) or (1, 1)
        h_ = 84
        w_ = max(1, int(lw * h_ / lh))
        if w_ > 360:
            w_, h_ = 360, max(1, int(lh * 360 / lw))
        args_ += ["-i", str(logo)]
        fc.append(f"[{k}:v]scale={w_}:{h_}[lg]")
        fc.append(f"[{last}][lg]overlay=48:{int(24 + (84 - h_) / 2)}[o{k}]")
        last, k = f"o{k}", k + 1
        tx = 48 + w_ + 30
    name = spaced(car["name"].upper())
    ns = fit(wide, [name], W - tx - 520, 50, 24)
    draws.append(ink.draw(name, wide, ns, "white", tx, 30))
    line2 = " · ".join(x for x in (car["maker"], car["tagline"]) if x)
    if line2:
        draws.append(ink.draw(line2, light, 24, col("#AAB0B8"), tx, 30 + ns + 14))
    draws.append(ink.draw(spaced("DESIGN BOARD"), bold, 18, accent, "w-text_w-48", 38))
    draws.append(ink.draw(datetime.date.today().strftime("%B %Y"), light, 18, col("#8A9099"), "w-text_w-48", 66))
    words_ = cap(car["description"] or car["brief"])
    if words_:
        ws = 17
        lines = wrap(light, words_, ws, 1120)[:1]
        if lines and lines[0] != words_.strip():
            lines[0] = lines[0].rstrip(".,;: ") + "…"
        draws.append(ink.draw(lines[0], light, ws, col("#8A9099"), 48, 836))
    draws.append(ink.draw("Made with AI · The Car Designer skill", light, 15, col("#5E646D"), "w-text_w-48", 1050))
    fc.append(f"[{last}]{','.join(draws)},format=rgb24[v]")
    dest = folder / "board.png"
    run_ff(args_ + ["-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", "1", str(dest)], "make the board",
           cwd=work)
    out("BOARD", f"{dest}  (look at it)")
    missing = [lab for (_x, _y, _w, _h, r, lab) in tiles if r not in pics]
    if missing:
        out("NOT YET", ", ".join(m.lower() for m in missing))
    spin, have = write_spin(folder, car, pics, work)
    if spin:
        gone = [ANGLE_LABELS[v].lower() for v in ("front", "front-3q", "side", "rear-3q", "rear") if v not in have]
        out("SPIN", f"{spin}  (drag to turn it round)" + (f". Missing: {', '.join(gone)}" if gone else ""))
    else:
        out("SPIN", "needs at least 3 of the angles (front, front 3/4, side, rear 3/4, rear): prompts angles")
    shutil.rmtree(work, ignore_errors=True)
    out("NEXT", "cut the commercial again, if the pictures changed" if (folder / "commercial.json").exists()
        else "the commercial: garage.py commercial")


# ---------------------------------------------------------------- the commercial

VIEWS = ANGLES + ("interior", "any")
MOVES = ("push", "pull", "left", "right", "up", "down", "none")
SHOT_PLAN = (
    {"view": "front-3q", "seconds": 4.0, "vo": 0, "move": "right", "camera": "a drone shot, slowly following the car",
     "action": "A sweeping aerial shot from high above: {car} drives along {road}, {light}."},
    {"view": "front", "seconds": 2.5, "move": "push", "camera": "a slow macro close-up, shallow depth of field",
     "action": "Close-up of {car}'s headlights as they switch on and glow.",
     "sfx": "a soft click and a rising hum as the lights come on"},
    {"view": "side", "seconds": 3.5, "vo": 1, "move": "left",
     "camera": "low, from a tracking car alongside, motion blur on the road",
     "action": "A low tracking shot alongside {car} at speed on {road}, {scenery} behind it."},
    {"view": "side", "seconds": 2.0, "move": "push", "camera": "a low close-up on the wheel, motion blur",
     "action": "Close-up of {car}'s front wheel turning fast, the road blurring past."},
    {"view": "interior", "seconds": 3.0, "vo": 2, "move": "push",
     "camera": "from the back seat, looking forward over the driver's shoulder",
     "action": "Inside {car}: hands on the steering wheel, {scenery} through the windscreen."},
    {"view": "rear-3q", "seconds": 2.5, "move": "right", "camera": "low and wide, the car passing close",
     "action": "{car} sweeps past the camera, {sun} flaring across its paint.", "sfx": "a fast whoosh as it passes"},
    {"view": "front-3q", "seconds": 4.0, "vo": 3, "move": "pull",
     "camera": "a slow circling shot that ends on the car's front three-quarter view",
     "action": "{car} slows to a stop at {viewpoint}, {finale}."},
)
SMALL_PRINT = {"concept": "Concept car. Made with AI.",
               "real": "A fan-made commercial, not an official ad. Made with AI."}


def last_line(car):
    name = car["name"]
    line = (f"The all-new {name}." if car["kind"] == "concept" else sentence(name))
    if car["tagline"]:
        line += " " + sentence(car["tagline"])
    return line


def fill(text, car, L):
    s = text.format(car=the_car(car), road=L["road"], light=L["light"], scenery=L["scenery"],
                    viewpoint=L["viewpoint"], sun=L["sun"], finale=L["finale"])
    return cap(s)


def new_commercial(car, look, fmt):
    L = looks()[look]
    lines = list(L["vo_lines"]) + [last_line(car)]
    scenes = []
    for i, sp in enumerate(SHOT_PLAN, 1):
        s = {"id": i, "type": "shot", "view": sp["view"], "seconds": sp["seconds"],
             "action": fill(sp["action"], car, L), "camera": sp["camera"], "move": sp["move"]}
        if "vo" in sp and sp["vo"] < len(lines):
            s["vo"] = lines[sp["vo"]] if sp["vo"] < 3 else lines[-1]
        if sp.get("sfx"):
            s["sfx"] = sp["sfx"]
        scenes.append(s)
    n = len(scenes)
    scenes.append({"id": n + 1, "type": "title", "text": "THE ALL-NEW" if car["kind"] == "concept" else "INTRODUCING",
                   "seconds": 3.5})
    scenes.append({"id": n + 2, "type": "end", "text": f"COMING {next_year()}" if car["kind"] == "concept" else "",
                   "seconds": 4.5})
    return {"look": look, "format": fmt, "resolution": "720p", "bars": fmt == "16:9",
            "small_print": SMALL_PRINT[car["kind"]], "music": "", "music_from": 0, "music_volume": 1.0,
            "scene_sound": 0.6, "scenes": scenes}


def load_commercial(folder, car, fix_ids=True):
    path = folder / "commercial.json"
    raw = read_json(path)
    if not isinstance(raw, dict):
        die("commercial.json should be an object with the scenes in it.")
    errors, warns = [], []
    c = {
        "look": str(raw.get("look") or "coast").strip().lower(),
        "format": str(raw.get("format") or "16:9").strip(),
        "resolution": str(raw.get("resolution") or "720p").strip().lower(),
        "bars": bool(raw.get("bars", True)),
        "small_print": str(raw.get("small_print") if raw.get("small_print") is not None
                           else SMALL_PRINT[car["kind"]]).strip(),
        "accent": str(raw.get("accent") or "").strip(),
        "music": str(raw.get("music") or "").strip(),
    }
    if c["look"] not in looks():
        errors.append(f'"{c["look"]}" isn\'t one of the looks. Pick one of: {", ".join(looks())}.')
        c["look"] = "coast"
    if c["format"] not in SIZES:
        errors.append('"format" is "16:9" (a TV, YouTube) or "9:16" (phones: Reels, TikTok, Shorts).')
        c["format"] = "16:9"
    if c["resolution"] not in RESOLUTIONS:
        errors.append('"resolution" is "480p" (a cheap draft), "720p" or "1080p".')
    if c["accent"] and not re.fullmatch(r"#[0-9A-Fa-f]{6}", c["accent"]):
        errors.append('"accent" is a colour like "#F2B56B".')
    if c["music"] and not resolve_path(folder, c["music"]).is_file():
        warns.append(f'Can\'t find the music "{c["music"]}". Check the path: until then it has no music.')
    for key, lo, hi, default in (("scene_sound", 0.0, 1.0, 0.6), ("music_volume", 0.0, 2.0, 1.0),
                                 ("music_from", 0.0, 600.0, 0.0)):
        v = raw.get(key, default)
        try:
            v = float(v)
            if not lo <= v <= hi:
                raise ValueError
        except (TypeError, ValueError):
            errors.append(f'"{key}" is a number from {lo:g} to {hi:g}.')
            v = default
        c[key] = v
    rs = raw.get("scenes") or []
    if not isinstance(rs, list):
        errors.append('"scenes" should be a list.')
        rs = []
    used = set()
    for s in rs:
        if isinstance(s, dict) and s.get("id") is not None:
            try:
                used.add(int(s["id"]))
            except (TypeError, ValueError):
                pass
    nxt = max(used, default=0) + 1
    changed, seen, scenes = False, set(), []
    for i, s in enumerate(rs, 1):
        if not isinstance(s, dict):
            errors.append(f"Scene {i} should be an object.")
            continue
        sid = s.get("id")
        if sid is None:
            sid = nxt
            nxt += 1
            s["id"] = sid
            changed = True
        try:
            if isinstance(sid, bool):
                raise ValueError
            sid = int(sid)
            if sid < 1:
                raise ValueError
        except (TypeError, ValueError):
            errors.append(f'Scene {i}: "id" should be a whole number.')
            continue
        if sid in seen:
            errors.append(f"Two scenes have the id {sid}. Each scene needs its own.")
            continue
        seen.add(sid)
        typ = str(s.get("type") or ("shot" if s.get("action") else "")).strip().lower()
        if typ not in TYPES:
            errors.append(f'Scene {sid}: "type" is one of {", ".join(TYPES)}.')
            continue
        try:
            sec = float(s.get("seconds", DEFAULT_SEC[typ]))
        except (TypeError, ValueError):
            errors.append(f'Scene {sid}: "seconds" should be a number.')
            continue
        lo, hi = LIMITS[typ]
        if not lo <= sec <= hi:
            errors.append(f"Scene {sid}: {sec:g} seconds is outside {lo:g} to {hi:g} for a {typ}.")
        sc = {"id": sid, "type": typ, "seconds": sec, "vo": str(s.get("vo") or "").strip(),
              "hush": bool(s.get("hush")), "beat": str(s.get("beat") or "").strip().lower(),
              "text": str(s.get("text") if s.get("text") is not None else "").strip(),
              "sub": str(s.get("sub") or "").strip()}
        try:
            sc["vo_at"] = float(s.get("vo_at", VO_AT))
        except (TypeError, ValueError):
            sc["vo_at"] = VO_AT
        if typ == "shot":
            sc["action"] = str(s.get("action") or "").strip()
            if not sc["action"]:
                errors.append(f'Scene {sid}: a shot needs an "action": what happens in it.')
            sc["view"] = str(s.get("view") or "any").strip().lower()
            if sc["view"] not in VIEWS:
                errors.append(f'Scene {sid}: "view" is one of {", ".join(VIEWS)} (which picture of the car to '
                              "show the AI).")
                sc["view"] = "any"
            sc["move"] = str(s.get("move") or "push").strip().lower()
            if sc["move"] not in MOVES:
                errors.append(f'Scene {sid}: "move" is one of {", ".join(MOVES)} (how a still moves when '
                              "there's no clip).")
                sc["move"] = "push"
            sc["place"] = str(s.get("place") or "").strip()
            sc["camera"] = str(s.get("camera") or "").strip()
            sc["sfx"] = str(s.get("sfx") or "").strip()
            try:
                sc["from"] = max(0.0, float(s.get("from", 0) or 0))
            except (TypeError, ValueError):
                errors.append(f'Scene {sid}: "from" is the second the clip starts at.')
                sc["from"] = 0.0
            snd = s.get("sound")
            if snd is True:
                snd = 1.0
            elif snd is False:
                snd = 0.0
            if snd is not None:
                try:
                    snd = float(snd)
                    if not 0 <= snd <= 2:
                        raise ValueError
                except (TypeError, ValueError):
                    errors.append(f'Scene {sid}: "sound" is a level from 0 (none) to 1 (full).')
                    snd = None
            sc["sound"] = snd
            sc["clip"] = str(s.get("clip") or "").strip()
            if sc["clip"] and not resolve_path(folder, sc["clip"]).is_file():
                warns.append(f'Scene {sid}: can\'t find the clip "{sc["clip"]}". Check the path: until then '
                             "the scene uses its still.")
        elif typ == "card" and not sc["text"]:
            errors.append(f'Scene {sid}: a card needs "text", like "BUILT FOR THE COAST".')
        scenes.append(sc)
    if changed and fix_ids:
        write_json(path, raw)
    total = timeline(scenes)
    return c, scenes, errors, warns, total


def timeline(scenes):
    t = 0.0
    for sc in scenes:
        n = max(1, int(round(sc["seconds"] * FPS)))
        sc["frames"], sc["dur"], sc["start"] = n, n / FPS, t
        t += n / FPS
    return t


def vo_wps(L):
    try:
        return max(1.8, min(3.2, float(L.get("say", {}).get("rate", WPS * 60)) / 60))
    except (TypeError, ValueError, AttributeError):
        return WPS


def vo_room(s, vos, scenes, total):
    st = s["start"] + s["vo_at"]
    ends = [(total, "the end")]
    i = vos.index(s)
    if i + 1 < len(vos):
        ends.append((vos[i + 1]["start"] + vos[i + 1]["vo_at"], "the next line"))
    for x in scenes:
        if x["start"] <= st + 0.05:
            continue
        if x["hush"]:
            ends.append((x["start"], f"the quiet moment in scene {x['id']}"))
        if x["type"] == "end":
            ends.append((x["start"] + 0.3, "the end card"))
    return st, min(ends, key=lambda e: e[0])


def review(c, scenes, total, car):
    w = []
    shots = [s for s in scenes if s["type"] == "shot"]
    if total < 12:
        w.append(f"It's {total:.0f} seconds: short for a commercial. Most are 30 (or 15 for social).")
    elif total > 75:
        w.append(f"It's {mmss(total)}: long. Most car commercials are 30 or 60 seconds.")
    n_title = sum(1 for s in scenes if s["type"] == "title")
    n_end = sum(1 for s in scenes if s["type"] == "end")
    if n_title == 0 and n_end == 0:
        w.append('There\'s no title or end card, so the name never shows. Add {"type": "end"} at the end.')
    if not shots:
        w.append("There are no shots of the car.")
    wps = vo_wps(looks()[c["look"]])
    vos = [s for s in scenes if s["vo"]]
    for s in vos:
        st, (end, what) = vo_room(s, vos, scenes, total)
        room = end - st - 0.2
        est = words(s["vo"]) / wps + 0.3
        if est > room:
            w.append(f"Scene {s['id']}: the voiceover takes about {est:.1f} s but there's {max(room, 0):.1f} s "
                     f"before {what}. Cut it to about {max(1, min(12, int(room * wps)))} words, or give the scene "
                     "more time.")
        if words(s["vo"]) > 14:
            w.append(f"Scene {s['id']}: the voiceover is {words(s['vo'])} words. Ad lines land hardest at about "
                     "3 to 10: split it over two scenes.")
    for s in shots:
        if s["seconds"] > 8:
            w.append(f"Scene {s['id']}: {s['seconds']:g} s is long for a commercial shot (most are 2 to 4).")
        if s["from"] + s["seconds"] > CLIP_MAX:
            w.append(f"Scene {s['id']}: starts {s['from']:g} s in and runs {s['seconds']:g} s, past the "
                     f"{CLIP_MAX} s a clip is made at.")
    for s in scenes:
        if s["type"] == "card" and (len(s["text"]) > 40 or words(s["text"]) > 6):
            w.append(f"Scene {s['id']}: cards land best at 2 to 5 words. \"{s['text']}\" is long.")
    if car["kind"] == "real" and car["maker"]:
        w.append(f'The cards show "{car["maker"]}". If that\'s a real car maker, take it out (garage.py name '
                 '--maker ""): a fan-made ad shouldn\'t look like the maker\'s own.')
    return w


def music_plan(c, scenes, total, L):
    shots = [s for s in scenes if s["type"] == "shot"]
    drop = next((s["start"] for s in scenes if s["beat"] == "drop"), None)
    if drop is None:
        drop = shots[-1]["start"] if len(shots) > 1 else total * 0.6
    hush = [(s["start"], s["start"] + s["dur"]) for s in scenes if s["hush"]]
    title_t = next((s["start"] for s in scenes if s["type"] == "title"), None)
    if title_t is None:
        title_t = next((s["start"] for s in scenes if s["type"] == "end"), None)
    length = int(math.ceil(total + 1))
    p = [f"Instrumental music for a car commercial, {length} seconds long: {L['music']}.",
         f"0:00 to {mmss_f(drop)}: it opens gently and builds with a steady, driving pulse."]
    at = 0.0
    for a, b in hush:
        if a > at:
            p.append(f"At {mmss_f(a)}: it drops to near silence for about {max(1, round(b - a))} seconds.")
            at = b
    p.append(f"At {mmss_f(drop)}: it lifts, and the full track comes in for the reveal.")
    if title_t is not None and title_t > drop + 0.5:
        p.append(f"At {mmss_f(title_t)}: one big, warm final hit as the name appears, then it settles.")
    p.append(f"It ends cleanly at {mmss(length)}. No vocals, no lyrics.")
    return {"seconds": length, "drop": round(drop, 2), "hush": [[round(a, 2), round(b, 2)] for a, b in hush],
            "title": round(title_t, 2) if title_t is not None else None, "brief": " ".join(p)}


def load_all(args, need_scenes=True):
    folder = resolve_car(args)
    car, _raw = load_car(folder)
    if not (folder / "commercial.json").exists():
        die("There's no commercial yet. Write it first: garage.py commercial")
    c, scenes, errors, warns, total = load_commercial(folder, car)
    if errors:
        for e in errors:
            out("FIX", e)
        die("Fix commercial.json and run it again.")
    if need_scenes and not scenes:
        die("commercial.json has no scenes yet.")
    return folder, car, c, scenes, total, looks()[c["look"]], warns


def shot_clip(folder, sc):
    if sc.get("clip"):
        p = resolve_path(folder, sc["clip"])
        return p if p.is_file() else None
    return newest(folder / "scenes", f"shot-{sc['id']:02d}", VIDEO_EXT)


def shot_still(folder, sc):
    return newest(folder / "stills", f"shot-{sc['id']:02d}", STILL_EXT)


def music_file(folder, c):
    if c["music"]:
        p = resolve_path(folder, c["music"])
        return p if p.is_file() else None
    return newest(folder / "sound", "music", AUDIO_EXT)


def logo_file(folder, kind="chrome"):
    p = folder / "logo" / f"logo-{kind}.png"
    return p if p.is_file() else None


PAGE_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#0c0d10;color:#eceef1;font:16px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
header{padding:40px 24px 16px;text-align:center}
header img.logo{max-height:90px;max-width:300px;margin-bottom:10px}
.kicker{letter-spacing:.32em;font-size:12px;color:var(--a);text-transform:uppercase}
h1{font-weight:300;font-size:clamp(34px,6vw,64px);letter-spacing:.28em;margin:8px 0 0;text-transform:uppercase;line-height:1.1}
.tag{color:#b9bec6;margin-top:8px}
.meta{color:#8a9099;font-size:13px;margin-top:10px}
main{max-width:1080px;margin:0 auto;padding:8px 18px}
footer{color:#7a8089;text-align:center;font-size:13px;padding:18px 24px 48px;max-width:900px;margin:0 auto}
"""


def write_storyboard(folder, car, c, scenes, total, L, mplan):
    accent = c["accent"] or L["accent"]
    rows = []
    for s in scenes:
        if s["type"] == "shot":
            clip, still = shot_clip(folder, s), shot_still(folder, s)
            poster = f' poster="{html.escape(rel(folder, still))}"' if still else ""
            if clip:
                at = s.get("from", 0) + min(0.5, s["dur"] / 2)
                media = (f'<video src="{html.escape(rel(folder, clip))}#t={at:.2f}"{poster} controls muted playsinline '
                         'preload="metadata"></video>')
            elif still:
                media = f'<img src="{html.escape(rel(folder, still))}" alt="">'
            else:
                media = f'<div class="ph">shot {s["id"]}<br><small>not made yet</small></div>'
            body = (f'<div class="type">Shot {s["id"]} &middot; {html.escape(s["view"])} view</div>'
                    f'<div class="act">{html.escape(s["action"])}</div>')
            bits = [x for x in (s["place"], s["camera"]) if x]
            if bits:
                body += f'<div class="sm">{html.escape(" · ".join(bits))}</div>'
        else:
            label = {"card": s["text"], "title": (s["text"] + " " if s["text"] else "") + car["name"],
                     "end": " · ".join(x for x in (car["name"], car["tagline"], s["text"]) if x)}[s["type"]]
            media = f'<div class="cardbox">{html.escape(label.upper())}</div>'
            kind = {"card": "Card", "title": "Title card", "end": "End card"}[s["type"]]
            body = f'<div class="type">{kind} &middot; scene {s["id"]}</div>'
            if s["type"] == "end" and c["small_print"]:
                body += f'<div class="sm">{html.escape(c["small_print"])}</div>'
        if s["vo"]:
            body += f'<div class="vo">VOICEOVER: &ldquo;{html.escape(s["vo"])}&rdquo;</div>'
        if s["hush"]:
            body += '<div class="sm">The music drops out here.</div>'
        rows.append(f'<div class="row"><div class="tc">{mmss(s["start"])}<small>{s["dur"]:.1f} s</small></div>'
                    f'<div class="media">{media}</div><div class="txt">{body}</div></div>')
    ratio = "16/9" if c["format"] == "16:9" else "9/16"
    width = "300px" if c["format"] == "16:9" else "150px"
    logo = folder / "logo" / "logo-white.png"
    css = PAGE_CSS + f"""
.row{{display:grid;grid-template-columns:64px {width} 1fr;gap:18px;align-items:start;padding:14px 0;border-bottom:1px solid #1e2026}}
.tc{{font-variant-numeric:tabular-nums;color:var(--a);font-weight:700}}
.tc small{{display:block;color:#777;font-weight:400}}
.media video,.media img,.ph,.cardbox{{width:100%;aspect-ratio:{ratio};object-fit:cover;border-radius:8px;background:#000;display:block}}
.ph{{display:flex;flex-direction:column;align-items:center;justify-content:center;color:#666;background:#15171b;border:1px dashed #333}}
.cardbox{{display:flex;align-items:center;justify-content:center;text-align:center;padding:10px;font-size:17px;letter-spacing:.18em;color:#fff;border:1px solid #23262c}}
.type{{color:#8d939b;font-size:12px;text-transform:uppercase;letter-spacing:.12em}}
.act{{font-size:17px;margin-top:4px}}
.sm{{color:#a9aeb6;font-size:13px;margin-top:4px}}
.vo{{margin-top:8px;color:#fff;font-style:italic}}
@media(max-width:640px){{.row{{grid-template-columns:52px 1fr}}.txt{{grid-column:1/3}}}}
"""
    title = car["name"]
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}: the commercial, shot by shot</title>
<style>:root{{--a:{html.escape(accent)}}}{css}</style></head><body>
<header>{f'<img class="logo" src="{html.escape(rel(folder, logo))}" alt="">' if logo.is_file() else ''}
<div class="kicker">{html.escape(L['name'])} &middot; the commercial, shot by shot</div><h1>{html.escape(title)}</h1>
{f'<div class="tag">{html.escape(car["tagline"])}</div>' if car["tagline"] else ""}
<div class="meta">{mmss(total)} &middot; {len(scenes)} scenes &middot; {c['format']}</div></header>
<main>{''.join(rows)}</main>
<footer><b>The music:</b> {html.escape(mplan['brief'])}<br><br>Written by Claude. Made with AI.</footer>
</body></html>"""
    (folder / "storyboard.html").write_text(page, encoding="utf-8")
    return folder / "storyboard.html"


def show_timeline(scenes):
    for s in scenes:
        if s["type"] == "shot":
            what = f"shot, {s['view']}: {s['action']}"
        elif s["type"] == "title":
            what = f"title card: {s['text']}".rstrip(": ")
        elif s["type"] == "end":
            what = "end card" + (f": {s['text']}" if s["text"] else "")
        else:
            what = f"card: {s['text']}"
        out(f"{mmss(s['start'])} #{s['id']}", f"{s['dur']:.1f} s  {what}")
        if s["vo"]:
            out("", f'VO: "{s["vo"]}"')


def cmd_looks(args):
    L = looks()
    if args.name:
        g = L.get(args.name.lower())
        if not g:
            die(f'"{args.name}" isn\'t one of the looks. Pick one of: {", ".join(L)}.')
        out("LOOK", f"{args.name.lower()}: {g['name']}")
        for k in ("road", "light", "viewpoint", "look", "music", "vo"):
            out(k.upper(), g[k])
        out("LINES", " / ".join(g["vo_lines"]))
        return
    for k, g in L.items():
        out(k.upper(), f"{g['name']}: {g['road']}, {g['light']}")


def unused(path):
    """path, or path-2, path-3... if it's taken: nothing put away ever overwrites something already there."""
    path = Path(path)
    k = 2
    while path.exists():
        path = path.with_name(f"{path.stem.rsplit('~', 1)[0]}~{k}{path.suffix}")
        k += 1
    return path


def put_away(folder, kinds, why):
    """Moves what was made for the old commercial into old/<time>/, so nothing paid for is ever lost."""
    dest = unused(folder / "old" / datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S"))
    moved = []
    for sub, pattern in kinds:
        d = folder / sub
        for p in sorted(d.glob(pattern)) if d.is_dir() else []:
            if p.is_file():
                (dest / sub).mkdir(parents=True, exist_ok=True)
                os.replace(p, unused(dest / sub / p.name))
                moved.append(p)
    if moved:
        out("MOVED", f"the {len(moved)} file{'s' if len(moved) != 1 else ''} made for the old commercial ({why}) into "
            f"{rel(folder, dest)}/, because {'they don' if len(moved) != 1 else 'it doesn'}'t fit the new one. "
            "Move any back if you want it.")
    return moved


def keep_old_commercial(folder):
    (folder / "old").mkdir(exist_ok=True)
    dest = unused(folder / "old" / f"commercial-{datetime.datetime.now().strftime('%Y-%m-%d-%H%M%S')}.json")
    shutil.copyfile(folder / "commercial.json", dest)
    out("KEPT", f"the old one, with any changes you made, as {rel(folder, dest)}")


def picture_notes(folder, car, scenes):
    """What the shots will have to guess, because there's no picture of it."""
    pics = all_pics(folder)
    shots = [s for s in scenes if s["type"] == "shot"]
    notes = []
    inside = [s["id"] for s in shots if s["view"] == "interior"]
    if inside and not any(r.startswith("interior") for r in pics):
        what = f"Shot{'s' if len(inside) > 1 else ''} {listing(inside)} show{'' if len(inside) > 1 else 's'} the inside"
        notes.append(f"{what}, and there's no picture of it: add a photo of the real dashboard (garage.py add interior "
                     "photo.jpg), or the AI makes up an inside to match the car." if car["kind"] == "real" else
                     f"{what}, and it isn't designed yet: garage.py prompts interior designs it, or the AI makes one up "
                     "to match the outside.")
    back = [s["id"] for s in shots if s["view"] in ("side", "rear-3q", "rear", "top") and s["view"] not in pics]
    if back and car["kind"] == "real":
        notes.append(f"Shot{'s' if len(back) > 1 else ''} {listing(back)} show{'' if len(back) > 1 else 's'} the car's "
                     "side and back. If your photos don't show those sides, add them (garage.py add side FILE) or "
                     "make them from your photo (garage.py prompts angles), so it's your car from every side.")
    elif back and not any(v in pics for v in ANGLES):
        notes.append("The shots are made from the concept picture alone. The six views (garage.py prompts angles) keep "
                     "it the same car from every side.")
    return notes


def cmd_commercial(args):
    folder = resolve_car(args)
    car, raw = load_car(folder)
    path = folder / "commercial.json"
    look = (args.look or "").lower()
    if look and look not in looks():
        die(f'"{args.look}" isn\'t one of the looks. Pick one of: {", ".join(looks())}.')
    if args.format and args.format not in SIZES:
        die('The format is "16:9" (a TV, YouTube) or "9:16" (phones: Reels, TikTok, Shorts).')
    have = None
    if path.exists():
        try:
            have = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            have = {}
        have = have if isinstance(have, dict) else {}
    have_look = str(have.get("look") or "coast").lower() if have is not None else None
    have_fmt = str(have.get("format") or "16:9") if have is not None else None
    if have is not None and not args.redo:
        if look and look != have_look:
            die(f"It's written for {have_look} already, with any changes you made. To start again from {look}: "
                f"garage.py commercial --look {look} --redo (the old one is kept in old/)")
        if args.format and args.format != have_fmt:
            have["format"] = args.format
            have["bars"] = args.format == "16:9"
            write_json(path, have)
            out("FORMAT", f"{have_fmt} to {args.format}, with your changes kept")
            put_away(folder, [("stills", "shot-*"), ("scenes", "shot-*")], f"at {have_fmt}")
        else:
            out("OPENED", f"the commercial for {car['name']} ({have_look}): edit commercial.json, or --redo to start "
                "again")
    else:
        look = look or have_look or "coast"
        fmt = args.format or have_fmt or str(raw.get("format") or "16:9")
        if have is not None:
            keep_old_commercial(folder)
            if look != have_look:
                put_away(folder, [("stills", "shot-*"), ("scenes", "shot-*"), ("sound", "vo-*")],
                         f"{have_look}, {have_fmt}")
            elif fmt != have_fmt:
                put_away(folder, [("stills", "shot-*"), ("scenes", "shot-*")], f"at {have_fmt}")
        if not car_refs(folder, car):
            out("NOTE", "There's no picture of the car yet: the shots need one (the concept, or a photo).")
        write_json(path, new_commercial(car, look, fmt))
        out("WROTE", f"{path}")
    folder, car, c, scenes, total, L, warns = load_all(args)
    out("COMMERCIAL", f"{car['name']}: {L['name']}, {mmss(total)}, {c['format']}")
    show_timeline(scenes)
    for w in warns + review(c, scenes, total, car):
        out("WARN", w)
    for n in picture_notes(folder, car, scenes):
        out("NOTE", n)
    mp = music_plan(c, scenes, total, L)
    sb = write_storyboard(folder, car, c, scenes, total, L, mp)
    out("STORYBOARD", str(sb))
    out("NEXT", "change any line in commercial.json, then: garage.py shots")


def cmd_script(args):
    folder, car, c, scenes, total, L, warns = load_all(args)
    out("COMMERCIAL", f"{car['name']}: {L['name']}, {mmss(total)}, {len(scenes)} scenes, {c['format']}")
    show_timeline(scenes)
    for w in warns + review(c, scenes, total, car):
        out("WARN", w)
    mp = music_plan(c, scenes, total, L)
    out("MUSIC", mp["brief"])
    out("STORYBOARD", str(write_storyboard(folder, car, c, scenes, total, L, mp)))
    out("NEXT", "garage.py shots")


ELECTRIC = re.compile(r"(?i)\b(electric|ev|battery|e-?motor|zero[- ]emissions?)\b")
ENGINE_WORDS = (("the engine screaming", "the electric motor whining hard"), ("the engine roaring", "the electric motor surging"),
                ("the engine climbing", "the electric motor humming as it climbs"),
                ("the engine echoing off buildings", "the electric motor's hum echoing off buildings"),
                ("the engine", "the soft hum of the electric motor"))


def car_sound(car, sfx):
    """An electric car hums: no engine roar in its sound."""
    if not ELECTRIC.search(" ".join((car["description"], car["brief"]))):
        return sfx
    for a, b in ENGINE_WORDS:
        if a in sfx:
            return sfx.replace(a, b)
    return sfx


MOVING = re.compile(r"(?i)\b(drives?|driving|speed|sweeps?|passes|passing|races?|racing|glides?|gliding|turning|turns|"
                    r"slows?|slowing|cruis\w*|rolls?|rolling|drifts?|drifting|accelerat\w*|moving|moves)\b")


def build_plan(folder, car, c, scenes, total, L):
    fmt = c["format"]
    aspect_words = "wide 16:9" if fmt == "16:9" else "tall 9:16 vertical"
    plan = {"car": car["name"], "folder": str(folder), "format": fmt, "resolution": c["resolution"],
            "stills": [], "clips": [], "voice": [], "music": None}
    keep = keep_words(car)
    for s in scenes:
        if s["type"] != "shot":
            continue
        refs = car_refs(folder, car, s["view"])
        rr = [rel(folder, r) for r in refs]
        tag = f"shot-{s['id']:02d}"
        inside = s["view"] == "interior"
        n_in = sum(1 for r in rr if "interior" in r)
        if not rr:
            same = ""
        elif inside and n_in:
            same = (f"The inside is exactly as in {ref_words(n_in)}: the same dashboard, seats, materials and colours"
                    + (f"; the car is the one in the other reference image{'s' if len(rr) - n_in > 1 else ''}."
                       if len(rr) > n_in else "."))
        elif inside:
            same = (f"The car is the one in {ref_words(len(rr))}, and its inside matches it: the same style, era and "
                    "colours.")
        else:
            same = (f"The car is exactly the one in {ref_words(len(rr))}: the same shape, proportions, lights, wheels "
                    "and paint.")
        sp = [f"A frame from a premium TV commercial for a car, {aspect_words} frame.", sentence(s["action"])]
        if s["place"]:
            sp.append(f"Setting: {sentence(s['place'])}")
        if s["camera"]:
            sp.append(f"Camera: {sentence(s['camera'])}")
        if same:
            sp.append(same)
        if inside and car["inside"]:
            sp.append(f"The inside: {sentence(car['inside'])}")
        elif car["description"]:
            sp.append(f"The car: {sentence(car['description'])}")
        if c["bars"] and fmt == "16:9" and not inside and "close" not in (s["camera"] or "").lower():
            sp.append("The whole car is in the middle of the frame, with space above and below it.")
        sp.append(f"Look: {L['look']}.")
        sp.append("Photorealistic, like a frame from a real car advert. " + keep)
        vp = [sentence(s["action"])]
        if s["camera"]:
            vp.append(f"Camera: {sentence(s['camera'])}")
        if s["place"]:
            vp.append(f"Setting: {sentence(s['place'])}")
        if not rr:
            vp.append("Start from the first frame exactly.")
        elif inside:
            vp.append("Start from the first frame exactly. The inside stays exactly as in the "
                      + ("reference images" if n_in else "first frame") + ": the same dashboard, seats, materials and "
                      "colours.")
        else:
            vp.append("Start from the first frame exactly. The car stays exactly as in the reference images from every "
                      "side: the same shape, lights, wheels and paint.")
        vp.append(f"Look: {L['look']}. Smooth, cinematic motion with real-world physics"
                  + (": the car glides along the road." if inside else
                     ": the wheels turn as it moves." if MOVING.search(s["action"]) else "."))
        vp.append(f"Sound: {s['sfx'] or car_sound(car, L['sfx'])}. No music, no voices. No on-screen text.")
        gen = max(CLIP_MIN, min(CLIP_MAX, int(math.ceil(s["from"] + s["seconds"] + 0.3))))
        plan["stills"].append({"shot": s["id"], "save_as": f"stills/{tag}.png", "refs": rr,
                               "params": {"model": "auto", "use_case": "product", "aspect_ratio": fmt,
                                          "prompt": " ".join(sp)}})
        plan["clips"].append({"shot": s["id"], "save_as": f"scenes/{tag}.mp4", "seconds_used": s["seconds"],
                              "from": s["from"], "start_image": f"stills/{tag}.png", "refs": rr,
                              "params": {"model": "seedance_2_5", "mode": "omni_reference", "duration": gen,
                                         "resolution": c["resolution"], "aspect_ratio": fmt, "generate_audio": True,
                                         "prompt": " ".join(vp)}})
    for s in scenes:
        if s["vo"]:
            plan["voice"].append({"scene": s["id"], "text": s["vo"], "save_as": f"sound/vo-{s['id']:02d}.mp3",
                                  "voice_wanted": L["vo"],
                                  "params": {"model": "seed_audio", "prompt": s["vo"], "voice_type": "preset",
                                             "voice_id": "PICK ONE WITH list_voices", "speech_rate": -5,
                                             "format": "mp3"}})
    mp = music_plan(c, scenes, total, L)
    plan["music"] = {"save_as": "sound/music.mp3", "plan": mp,
                     "params": {"model": "elevenlabs_music_v2_5", "prompt": mp["brief"], "duration": mp["seconds"],
                                "force_instrumental": True}}
    secs = sum(x["params"]["duration"] for x in plan["clips"])
    plan["totals"] = {"stills": len(plan["stills"]), "clips": len(plan["clips"]), "clip_seconds": secs,
                      "voice_lines": len(plan["voice"]), "music_seconds": mp["seconds"]}
    return plan


def cmd_shots(args):
    folder, car, c, scenes, total, L, warns = load_all(args)
    if not car_refs(folder, car):
        die("The shots need a picture of the car first: " + ("add photo FILE." if car["kind"] == "real"
                                                              else "the concept (prompts concept, then add concept FILE)."))
    plan = build_plan(folder, car, c, scenes, total, L)
    write_json(folder / "shots.json", plan)
    for x in plan["clips"]:
        n = len(x["refs"])
        out(f"SHOT {x['shot']}", f"{x['params']['duration']} s clip ({x['seconds_used']:g} s used), a still first, "
            f"{n} picture{'s' if n != 1 else ''} of the car")
    tt = plan["totals"]
    out("TO MAKE", f"{tt['stills']} stills, {tt['clips']} clips ({tt['clip_seconds']} s of video at {c['resolution']}, "
        f"{c['format']}), {tt['voice_lines']} voice lines, {tt['music_seconds']} s of music")
    out("PROMPTS", str(folder / "shots.json"))
    for n in picture_notes(folder, car, scenes):
        out("NOTE", n)
    out("NEXT", "the stills first (they're cheap, and a free image app makes them too), then the clips")


# ---------------------------------------------------------------- commands: check and voice

def contact_sheet(folder, items, fmt, dest, font):
    if not items:
        return None
    work = fresh_work(folder, ".garage-sheet")
    ink = Ink(work)
    tw, th = (384, 216) if fmt == "16:9" else (216, 384)
    for i, (label, src, at) in enumerate(items, 1):
        pre = ["-ss", f"{at:.2f}"] if at is not None else []
        vf = (f"scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},setsar=1,"
              + ink.draw(label, font, 20, "white", 8, 8, box=True))
        run_ff(pre + ["-i", str(src), "-frames:v", "1", "-vf", vf, f"c-{i:03d}.png"], f"grab a frame of {label}", cwd=work)
    cols = min(len(items), 4 if fmt == "16:9" else 6)
    rows = int(math.ceil(len(items) / cols))
    run_ff(["-i", "c-%03d.png", "-vf", f"tile={cols}x{rows}:padding=6:margin=6:color=0x111111", "-frames:v", "1",
            "-q:v", "3", str(dest)], "make the contact sheet", cwd=work)
    shutil.rmtree(work, ignore_errors=True)
    return dest


def cmd_check(args):
    folder, car, c, scenes, total, L, warns = load_all(args)
    W, H = SIZES[c["format"]]
    want = W / H
    shots = [s for s in scenes if s["type"] == "shot"]
    stills = clips = 0
    items, no_clip, no_still = [], [], []
    for w in warns:
        out("WARN", w)
    for s in shots:
        clip, still = shot_clip(folder, s), shot_still(folder, s)
        stills += bool(still)
        if still and not clip:
            sz = any_image_size(still)
            if sz and sz[1] and abs(sz[0] / sz[1] - want) > 0.08:
                out(f"SHOT {s['id']}", f"{still.name} is {sz[0]}x{sz[1]}, not {c['format']}: it gets cropped to fit, "
                    f"and the car can end up out of frame. Make it again at {c['format']}.")
        if not clip:
            no_clip.append(s["id"])
            if still:
                items.append((f"{s['id']} still", still, None))
            else:
                no_still.append(s["id"])
            continue
        clips += 1
        info = probe(clip)
        need = s["from"] + s["dur"]
        notes = []
        if not info["video"]:
            out(f"SHOT {s['id']}", f"{clip.name} has no picture in it.")
            continue
        if info["duration"] + 0.05 < need:
            notes.append(f"it's {info['duration']:.1f} s but needs {need:.1f} s (from {s['from']:g} s + {s['dur']:.1f} s): "
                         f"the last {need - info['duration']:.1f} s freeze")
        if info["height"] and abs(info["width"] / info["height"] - want) > 0.08:
            notes.append(f"it's {info['width']}x{info['height']}, not {c['format']}: it gets cropped to fit")
        out(f"SHOT {s['id']}", f"{clip.name}: {info['duration']:.1f} s, {info['width']}x{info['height']}"
            + (", sound" if info["audio"] else ", no sound") + ("" if notes else ": fine"))
        for n in notes:
            out("", n)
        items.append((str(s["id"]), clip, min(max(0.0, info["duration"] - 0.1), s["from"] + s["dur"] / 2)))
    out("STILLS", f"{stills} of {len(shots)}" + (f". No clip and no still yet: shot {', '.join(map(str, no_still))}"
                                                 if no_still else ""))
    out("CLIPS", f"{clips} of {len(shots)}" + (f". Moving stills for now: shot {', '.join(map(str, [i for i in no_clip if i not in no_still]))}"
                                               if [i for i in no_clip if i not in no_still] else ""))
    vos = [s for s in scenes if s["vo"]]
    have = 0
    for s in vos:
        f = newest(folder / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
        if not f:
            continue
        have += 1
        lead, last = speech_span(f)
        d = last - lead
        st, (end, what) = vo_room(s, vos, scenes, total)
        if st + d > end + 0.05:
            out("VOICE", f"{f.name} talks for {d:.1f} s and runs {st + d - end:.1f} s into {what}. "
                "Make it shorter or faster, or give the scene more time.")
    gone = [f"vo-{s['id']:02d}" for s in vos if not newest(folder / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)]
    out("VOICE", f"{have} of {len(vos)} lines" + (f". Missing: {', '.join(gone)}" if gone else ""))
    m = music_file(folder, c)
    if m:
        md = probe(m)["duration"] - c["music_from"]
        out("MUSIC", f"{m.name}, {md:.0f} s" + ("" if md + 0.5 >= total else
            f": the commercial is {total:.0f} s, so the music ends at {mmss(md)}"))
    else:
        out("MUSIC", "none yet (sound/music.mp3)")
    out("LOGO", "logo-chrome.png, on the title card" if logo_file(folder) else
        "none yet: the cards show the name only (garage.py logo)")
    sheet = contact_sheet(folder, items, c["format"], folder / "contact.jpg", find_font("sans")) if items else None
    write_storyboard(folder, car, c, scenes, total, L, music_plan(c, scenes, total, L))
    if sheet:
        out("CONTACT", f"{sheet}  (every shot made so far in one picture: look at it)")
    if no_still:
        out("NEXT", "make the missing stills (or cut a preview now: a card stands in for each one)")
    elif have < len(vos) or not m:
        todo = [w for w, missing in (("the voice lines", have < len(vos)), ("the music", not m)) if missing]
        out("NEXT", f"{' and '.join(todo)}, then cut (or cut now without {'them' if len(todo) > 1 else 'it'})")
    else:
        out("NEXT", "cut")


def say_voices():
    r = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, errors="replace")
    names = []
    for line in r.stdout.splitlines():
        m = re.match(r"^(.+?)\s+([a-z]{2}_[A-Z]{2})\s+#", line)
        if m:
            names.append((m.group(1).strip(), m.group(2)))
    return names


def cmd_voice(args):
    folder, car, c, scenes, total, L, warns = load_all(args)
    vos = [s for s in scenes if s["vo"]]
    if not vos:
        die('There\'s no voiceover in commercial.json: add "vo" to the shots that have narration.')
    if not args.say:
        for s in vos:
            f = newest(folder / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
            out(f"VO {s['id']:02d}", f"{'HAVE ' + f.name if f else 'missing'}  \"{s['vo']}\"")
        out("NEXT", "make them with Higgsfield, record them (sound/vo-01.m4a), or run voice --say for a free draft")
        return
    if not shutil.which("say"):
        die("The free draft voice needs a Mac. Record the lines yourself, or make them with Higgsfield.")
    have = say_voices()
    names = [n for n, _ in have]
    want = args.voice or L["say"]["voice"]
    voice = next((n for n in [want, "Daniel", "Alex", "Fred", "Ralph"] if n in names), None)
    if not voice:
        voice = next((n for n, loc in have if loc.startswith("en_")), names[0] if names else None)
    if not voice:
        die("The Mac's say command has no voices installed.")
    if args.voice and voice != args.voice:
        out("NOTE", f'There\'s no voice "{args.voice}" on this Mac, so {voice} reads it.')
    rate = int(args.rate or L["say"]["rate"])
    pitch = float(L["say"]["pitch"])
    wps = max(1.5, min(4.0, rate / 60))
    work = fresh_work(folder)
    (folder / "sound").mkdir(exist_ok=True)
    made = 0
    for s in vos:
        old = newest(folder / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
        if old and not args.redo:
            out("KEPT", f"{old.name} (add --redo to replace it)")
            continue
        txt = work / f"vo-{s['id']:02d}.txt"
        txt.write_text(s["vo"], encoding="utf-8")
        aiff = work / f"vo-{s['id']:02d}.aiff"
        r = subprocess.run(["say", "-v", voice, "-r", str(rate), "-o", str(aiff), "-f", str(txt)],
                           capture_output=True, text=True)
        if r.returncode != 0 or not aiff.exists():
            die(f"The Mac couldn't read line {s['id']} aloud: {r.stderr.strip()[:200]}")
        dst = folder / "sound" / f"vo-{s['id']:02d}.wav"
        said = probe(aiff)["duration"] or 1.0
        target = words(s["vo"]) / wps + 0.15
        tempo = max(0.6, min(1.1, said / target))
        af = (f"aresample=44100,asetrate={int(44100 * pitch)},aresample=44100,atempo={tempo / pitch:.4f},"
              "highpass=f=70,aecho=0.8:0.4:30:0.1,alimiter=limit=0.9:level=0")
        run_ff(["-i", str(aiff), "-af", af, "-ac", "2", str(dst)], f"make line {s['id']} warmer")
        lead, last = speech_span(dst)
        d = last - lead
        out(f"VO {s['id']:02d}", f"{dst.name}, {d:.1f} s  \"{s['vo']}\"")
        st, (end, what) = vo_room(s, vos, scenes, total)
        if st + d > end + 0.05:
            out("TOO LONG", f"it runs {st + d - end:.1f} s into {what}: shorten the line, or give the shot more time")
        made += 1
    shutil.rmtree(work, ignore_errors=True)
    out("VOICE", f"{made} line{'s' if made != 1 else ''} in {voice}'s voice. It's a free draft: a Higgsfield voice "
        "or your own recording sounds far more like a real advert.")
    out("NEXT", "check, then cut")


# ---------------------------------------------------------------- commands: the cut

def even(v):
    return int(v) // 2 * 2


def still_move(move, W, H, dur):
    """How a still moves when there's no clip yet: a slow push in or pull out, or a pan."""
    cover = [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}", "setsar=1"]
    if move == "push":
        return cover + [f"scale=w='trunc({W}*(1+0.07*t/{dur:.3f})/2)*2':h=-2:eval=frame", f"crop={W}:{H}"]
    if move == "pull":
        return cover + [f"scale=w='trunc({W}*(1.07-0.07*t/{dur:.3f})/2)*2':h=-2:eval=frame", f"crop={W}:{H}"]
    if move in ("left", "right", "up", "down"):
        SW, SH = even(W * 1.1), even(H * 1.1)
        f = f"t/{dur:.3f}"
        x = {"right": f"(iw-{W})*{f}", "left": f"(iw-{W})*(1-{f})"}.get(move, f"(iw-{W})/2")
        y = {"down": f"(ih-{H})*{f}", "up": f"(ih-{H})*(1-{f})"}.get(move, f"(ih-{H})/2")
        return [f"scale={SW}:{SH}:force_original_aspect_ratio=increase", f"crop={SW}:{SH}", "setsar=1",
                f"crop={W}:{H}:{q(x)}:{q(y)}"]
    return cover


def render_card(work, dest, W, H, frames, draws=(), post=(), logo=None, logo_h=0, logo_y=0, logo_in=0.15,
                bg="0x17191D"):
    """A card: a dark background, maybe a logo fading in, and text."""
    dur = frames / FPS + 0.5
    args = ["-f", "lavfi", "-i", f"color=c={bg}:s={W}x{H}:r={FPS}:d={dur:.3f}"]
    fc = []
    if logo:
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(logo)]
        fc.append(f"[1:v]scale=-2:{int(logo_h)},format=rgba,fade=t=in:st={logo_in:.2f}:d=0.9:alpha=1[lg]")
        fc.append(f"[0:v]vignette=angle=PI/3.2[bg];[bg][lg]overlay=x=(W-w)/2:y={int(logo_y)}:shortest=1[b0]")
    else:
        fc.append("[0:v]vignette=angle=PI/3.2[b0]")
    chain = list(draws) + list(post)
    fc.append(f"[b0]{','.join(chain) if chain else 'null'},format=yuv420p[v]")
    run_ff(args + ["-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", str(frames)] + ENC + [dest.name],
           f"draw {dest.stem}", cwd=work)


def logo_fit(logo, want_h, max_w):
    lw, lh = image_size(logo) or (1, 1)
    h = want_h
    if lw * h / lh > max_w:
        h = max_w * lh / lw
    return max(8, even(h))


def name_logo(car):
    """True when the logo is the name written out (a wordmark or a script): the cards show it in the name's place."""
    lg = car["logo"] or {}
    name = car["name"].strip()
    return (lg.get("design") in ("wordmark", "script") and str(lg.get("text", "")).strip().lower() == name.lower()
            and (lg.get("design") != "script" or script_words(name) == name))


def fade_in(at, d=0.6):
    return f"if(lt(t,{at:.2f}),0,if(lt(t,{at + d:.2f}),(t-{at:.2f})/{d:.2f},1))"


def cmd_cut(args):
    folder, car, c, scenes, total, L, warns = load_all(args)
    for w in warns:
        out("WARN", w)
    W, H = SIZES[c["format"]]
    base = min(W, H)
    wide, light, bold = find_font("wide"), find_font("light"), find_font("bold")
    accent = col(c["accent"] or L["accent"])
    bars = c["bars"] and c["format"] == "16:9"
    barh = int((H - W / 2.39) / 2) if bars else 0
    work = fresh_work(folder)
    ink = Ink(work)
    segs, notes, missing, moving = [], [], [], []
    for i, s in enumerate(scenes):
        seg = work / f"s{i + 1:03d}.mp4"
        segs.append(seg.name)
        prev_card = i > 0 and scenes[i - 1]["type"] != "shot"
        next_card = i + 1 < len(scenes) and scenes[i + 1]["type"] != "shot"
        dur, frames = s["dur"], s["frames"]
        if s["type"] == "shot":
            over = []
            if bars:
                over += [f"drawbox=x=0:y=0:w=iw:h={barh}:color=black:t=fill",
                         f"drawbox=x=0:y=ih-{barh}:w=iw:h={barh}:color=black:t=fill"]
            fades = []
            if i == 0:
                fades.append("fade=t=in:st=0:d=0.5")
            elif prev_card:
                fades.append("fade=t=in:st=0:d=0.25")
            if next_card:
                fades.append(f"fade=t=out:st={max(0.0, dur - 0.35):.3f}:d=0.35")
            clip, still = shot_clip(folder, s), shot_still(folder, s)
            if clip and not probe(clip)["video"]:
                notes.append(f"Shot {s['id']}: {rel(folder, clip)} won't play (a download that didn't finish?), so "
                             + ("its still stands in" if still else "a card stands in")
                             + ". Make or download it again, or delete it.")
                clip = None
            if still and cut_short(still):
                notes.append(f"Shot {s['id']}: {rel(folder, still)} stops part of the way through (a download that "
                             "didn't finish?), so a card stands in. Make or download it again.")
                still = None
            if clip:
                info = probe(clip)
                start = s["from"]
                if info["duration"] and start >= info["duration"] - 0.2:
                    notes.append(f"Shot {s['id']}: the clip is only {info['duration']:.1f} s, so it starts at 0.")
                    start = 0.0
                avail = (info["duration"] or dur) - start
                vf = [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}", "setsar=1", f"fps={FPS}"]
                if avail < dur - 0.02:
                    vf.append(f"tpad=stop_mode=clone:stop_duration={dur - avail + 0.5:.2f}")
                    notes.append(f"Shot {s['id']}: the clip runs out {dur - avail:.1f} s early, so its last frame holds.")
                run_ff(["-ss", f"{start:.3f}", "-i", str(clip), "-vf", ",".join(vf + over + fades), "-an",
                        "-frames:v", str(frames)] + ENC + [seg.name], f"cut shot {s['id']}", cwd=work)
            elif still:
                vf = still_move(s["move"], W, H, dur)
                run_ff(["-loop", "1", "-framerate", str(FPS), "-i", str(still), "-vf", ",".join(vf + over + fades),
                        "-frames:v", str(frames)] + ENC + [seg.name], f"cut shot {s['id']} from its still", cwd=work)
                moving.append(s["id"])
            else:
                sz = int(base * 0.04)
                lines = wrap(light, s["action"], sz, W * 0.78)[:4]
                d = [ink.draw(f"SHOT {s['id']}  ·  NOT MADE YET", bold, int(base * 0.026), col("#8A8A8A"),
                              "(w-text_w)/2", int(H * 0.32))]
                y = H * 0.42
                for ln in lines:
                    d.append(ink.draw(ln, light, sz, col("#D8D8D8"), "(w-text_w)/2", int(y)))
                    y += sz * 1.35
                render_card(work, seg, W, H, frames, draws=d + over, post=fades, bg="0x15171C")
                missing.append(s["id"])
            continue
        fin = "fade=t=in:st=0:d=0.4"
        fout = f"fade=t=out:st={max(0.0, dur - 0.5):.3f}:d=0.5"
        if s["type"] == "card":
            txt = s["text"].upper()
            lines = wrap(wide, spaced(txt), int(base * 0.06), W * 0.84)[:3]
            s1 = fit(wide, lines, W * 0.84, int(base * 0.06), 18)
            top = H / 2 - len(lines) * s1 * 1.3 / 2
            d = [ink.draw(ln, wide, s1, "white", "(w-text_w)/2", int(top + k * s1 * 1.3), alpha=fade_in(0.1))
                 for k, ln in enumerate(lines)]
            if s["sub"]:
                s2 = fit(light, [s["sub"]], W * 0.8, int(base * 0.032))
                d.append(ink.draw(s["sub"], light, s2, accent, "(w-text_w)/2", int(top + len(lines) * s1 * 1.3 + s2),
                                  alpha=fade_in(0.4)))
            render_card(work, seg, W, H, frames, draws=d, post=[fin, fout])
        elif s["type"] == "title":
            logo = logo_file(folder, "chrome")
            kicker = spaced(s["text"].upper()) if s["text"] else ""
            name = spaced(car["name"].upper())
            s_name = fit(wide, [name], W * 0.86, int(base * 0.1), 20)
            s_kick = fit(light, [kicker], W * 0.8, int(base * 0.03), 12) if kicker else 0
            word_logo = bool(logo) and name_logo(car)
            d = []
            if word_logo:   # the logo is the name: it takes the name's place, big
                lh = logo_fit(logo, base * 0.2, W * 0.8)
                y = H / 2 - ((s_kick + base * 0.05 if kicker else 0) + lh) / 2
                if kicker:
                    d.append(ink.draw(kicker, light, s_kick, accent, "(w-text_w)/2", int(y), alpha=fade_in(0.4)))
                    y += s_kick + base * 0.05
                logo_y = y
            else:
                lh = logo_fit(logo, base * 0.24, W * 0.6) if logo else 0
                gap = base * 0.055
                block = (lh + gap if logo else 0) + (s_kick + base * 0.03 if kicker else 0) + s_name
                y = H / 2 - block / 2
                logo_y = y
                if logo:
                    y += lh + gap
                if kicker:
                    d.append(ink.draw(kicker, light, s_kick, accent, "(w-text_w)/2", int(y), alpha=fade_in(0.7)))
                    y += s_kick + base * 0.03
                d.append(ink.draw(name, wide, s_name, "white", "(w-text_w)/2", int(y), alpha=fade_in(1.0, 0.7)))
            zoom = [f"scale=w='trunc({W}*(1+0.035*t/{dur:.3f})/2)*2':h=-2:eval=frame", f"crop={W}:{H}"]
            render_card(work, seg, W, H, frames, draws=d, post=zoom + [fin, f"fade=t=out:st={max(0.0, dur - 0.6):.3f}:d=0.6"],
                        logo=logo, logo_h=lh, logo_y=logo_y, logo_in=0.8 if word_logo else 0.15)
        else:  # end
            logo = logo_file(folder, "white")
            maker = spaced(car["maker"].upper()) if car["maker"] else ""
            name = spaced(car["name"].upper())
            tag = car["tagline"]
            when = s["text"].upper()
            s_name = fit(wide, [name], W * 0.8, int(base * 0.075), 18)
            s_maker = fit(light, [maker], W * 0.7, int(base * 0.026), 12) if maker else 0
            s_tag = fit(light, [tag], W * 0.8, int(base * 0.036), 14) if tag else 0
            s_when = fit(bold, [spaced(when)], W * 0.8, int(base * 0.034), 14) if when else 0
            word_logo = bool(logo) and name_logo(car)
            if word_logo:   # the logo is the name: it takes the name's place
                lh = logo_fit(logo, base * 0.14, W * 0.7)
                parts = [s_maker + base * 0.03 if maker else 0, lh]
            else:
                lh = logo_fit(logo, base * 0.13, W * 0.4) if logo else 0
                parts = [lh + base * 0.045 if logo else 0, s_maker + base * 0.02 if maker else 0, s_name]
            parts += [base * 0.035 + s_tag if tag else 0, base * 0.05 + s_when if when else 0]
            y = H * 0.46 - sum(parts) / 2
            d = []
            if word_logo:
                if maker:
                    d.append(ink.draw(maker, light, s_maker, col("#B8BEC6"), "(w-text_w)/2", int(y), alpha=fade_in(0.3)))
                    y += s_maker + base * 0.03
                logo_y = y
                y += lh
            else:
                logo_y = y
                if logo:
                    y += lh + base * 0.045
                if maker:
                    d.append(ink.draw(maker, light, s_maker, col("#B8BEC6"), "(w-text_w)/2", int(y), alpha=fade_in(0.3)))
                    y += s_maker + base * 0.02
                d.append(ink.draw(name, wide, s_name, "white", "(w-text_w)/2", int(y), alpha=fade_in(0.3)))
                y += s_name
            if tag:
                y += base * 0.035
                d.append(ink.draw(tag, light, s_tag, col("#D6DAE0"), "(w-text_w)/2", int(y), alpha=fade_in(0.8)))
                y += s_tag
            if when:
                y += base * 0.05
                d.append(ink.draw(spaced(when), bold, s_when, accent, "(w-text_w)/2", int(y), alpha=fade_in(1.3)))
            if c["small_print"]:
                s3 = fit(light, [c["small_print"]], W * 0.9, int(base * 0.022), 10)
                d.append(ink.draw(c["small_print"], light, s3, col("#FFFFFF", 0.8), "(w-text_w)/2", int(H * 0.92)))
            render_card(work, seg, W, H, frames, draws=d, post=[fin, f"fade=t=out:st={max(0.0, dur - 0.7):.3f}:d=0.7"],
                        logo=logo, logo_h=lh, logo_y=logo_y, logo_in=0.0)
    (work / "list.txt").write_text("".join(f"file '{n}'\n" for n in segs), encoding="utf-8")
    run_ff(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "video.mp4"], "join the shots", cwd=work)
    sound = mix_sound(folder, c, scenes, total, work)
    name = "commercial-preview.mp4" if missing else "commercial.mp4"
    dest = folder / name
    run_ff(["-i", str(work / "video.mp4"), "-i", str(work / "sound.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(dest)], "put it together")
    if not missing and (folder / "commercial-preview.mp4").exists():
        (folder / "commercial-preview.mp4").unlink()
    info = probe(dest)
    for n in notes:
        out("NOTE", n)
    out("SOUND", sound)
    if missing:
        out("PREVIEW", f"no still yet for shot {', '.join(map(str, missing))}, so a card stands in. Make those stills "
            "and cut again: then it saves commercial.mp4.")
    elif moving:
        out("STILLS", f"shot {', '.join(map(str, moving))} {'is a still' if len(moving) == 1 else 'are stills'}, moving "
            "slowly. Make the clips (shots.json) and cut again for a commercial where the car really drives.")
    out("COMMERCIAL", f"{dest}  ({mmss(info['duration'])}, {info['width']}x{info['height']})")
    items = []
    for s in scenes:
        at = s["start"] + s["dur"] * (0.5 if s["type"] == "shot" else 0.75)
        items.append((f"{mmss(s['start'])} #{s['id']}", dest, min(at, max(0.0, info["duration"] - 0.05))))
    sheet = contact_sheet(folder, items, c["format"], folder / "commercial-frames.jpg", find_font("sans"))
    shutil.rmtree(work, ignore_errors=True)
    out("FRAMES", f"{sheet}  (a frame from every scene of the cut: look at it before you show it)")
    out("OPEN IT", dest.as_uri())


VOICE_LUFS, FX_LUFS, MUSIC_LUFS, MASTER_LUFS = -16.0, -21.0, -17.0, -14.0


def mix_sound(folder, c, scenes, total, work):
    """Every sound at the right level: each is measured and set to a standard loudness, the music dips
    under the voice, and the whole mix is brought to streaming loudness (-14 LUFS) without clipping."""
    events = []
    for s in scenes:
        vo = newest(folder / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
        if vo:
            events.append(dict(voice_event(vo), at=s["start"] + s["vo_at"]))
        if s["type"] != "shot":
            continue
        clip = shot_clip(folder, s)
        if clip and probe(clip)["audio"]:
            lvl = s["sound"] if s["sound"] is not None else c["scene_sound"]
            if lvl > 0:
                info = probe(clip)
                start = s["from"] if s["from"] < info["duration"] - 0.2 else 0.0
                events.append({"path": clip, "at": s["start"], "vol": lvl, "kind": "fx", "ss": start,
                               "dur": min(s["dur"], max(0.1, info["duration"] - start))})
    music = music_file(folder, c)
    args, fc, voice, fx = [], [], [], []
    for k, e in enumerate(events):
        if "ss" in e:
            args += ["-ss", f"{e['ss']:.3f}", "-t", f"{e['dur']:.3f}"]
        args += ["-i", str(e["path"])]
        target = VOICE_LUFS if e["kind"] == "voice" else FX_LUFS
        gain = level_to(e["path"], target, e.get("ss"), e.get("dur")) + 20 * math.log10(e["vol"])
        ms = int(round(e["at"] * 1000))
        ch = f"[{k}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={gain:.2f}dB"
        if "ss" in e:
            ch += f",afade=t=in:d=0.04,afade=t=out:st={max(0.0, e['dur'] - 0.08):.3f}:d=0.08"
        ch += f",adelay={ms}|{ms}[e{k}]"
        fc.append(ch)
        (voice if e["kind"] == "voice" else fx).append(f"[e{k}]")

    def mixdown(labels, name):
        if len(labels) == 1:
            fc.append(f"{labels[0]}anull[{name}]")
        else:
            fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:dropout_transition=0[{name}]")

    parts, desc = [], []
    if voice:
        mixdown(voice, "vox0")
        desc.append(f"{len(voice)} voiceover line{'s' if len(voice) != 1 else ''}")
    if fx:
        mixdown(fx, "fx")
        desc.append(f"the sound from {len(fx)} clip{'s' if len(fx) != 1 else ''} at {round(c['scene_sound'] * 100)}%")
    if music:
        mi = len(events)
        args += ["-i", str(music)]
        mlen = probe(music)["duration"] - c["music_from"]
        end = min(total, max(0.5, mlen))
        mgain = level_to(music, MUSIC_LUFS) + 20 * math.log10(max(c["music_volume"], 0.001))
        ch = (f"[{mi}:a]atrim=start={c['music_from']:.3f},asetpts=PTS-STARTPTS,"
              f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={mgain:.2f}dB")
        for s in scenes:
            if s["hush"]:
                ch += f",volume=enable='between(t,{s['start']:.3f},{s['start'] + s['dur']:.3f})':volume=0.08"
        ch += f",afade=t=in:d=0.3,afade=t=out:st={max(0.0, end - 2.0):.3f}:d=2.0,apad=whole_dur={total:.3f}[mus]"
        fc.append(ch)
        if voice:
            fc.append(f"[vox0]apad=whole_dur={total:.3f},asplit=2[vox][key]")
            fc.append("[mus][key]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=450:makeup=1[musd]")
            parts += ["[vox]", "[musd]"]
        else:
            parts.append("[mus]")
        desc.append(f"music ({music.name}" + (f" from {mmss_f(c['music_from'])}" if c["music_from"] else "")
                    + (", dipping under the voice" if voice else "") + ")")
    elif voice:
        parts.append("[vox0]")
    if fx:
        parts.append("[fx]")
    if not parts:
        run_ff(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total:.3f}", str(work / "sound.wav")],
               "make the silent sound track")
        return "none yet: no voice, music or sound from the clips, so it's silent"
    mixdown(parts, "mix")
    fc.append(f"[mix]apad=whole_dur={total:.3f},atrim=0:{total:.3f}[aout]")
    raw = work / "sound-raw.wav"
    run_ff(args + ["-filter_complex", ";".join(fc), "-map", "[aout]", "-ac", "2", "-c:a", "pcm_f32le", str(raw)],
           "mix the sound")
    have = loudness(raw)
    gain = max(-20.0, min(20.0, MASTER_LUFS - have)) if have is not None else 0.0
    run_ff(["-i", str(raw), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.79:attack=4:release=60:level=0:latency=1",
            "-c:a", "pcm_s16le", str(work / "sound.wav")], "even out the volume")
    final = loudness(work / "sound.wav")
    return ", ".join(desc) + (f"; loudness {final:.1f} LUFS (streaming apps play at -14)" if final is not None else "")


# ---------------------------------------------------------------- commands: status, list, doctor

def cmd_status(args):
    folder = resolve_car(args, must=False)
    if not folder:
        out("CAR", "none yet")
        out("NEXT", 'garage.py new "Aurora" --sketch napkin.jpg (or --photo car.jpg)')
        return
    car, raw = load_car(folder)
    out("CAR", car_line(car))
    out("FOLDER", str(folder))
    if car["tagline"]:
        out("TAGLINE", car["tagline"])
    pics = all_pics(folder)
    out("PICTURES", ", ".join(r for r in ROLES if r in pics) or "none yet")
    lg = folder / "logo"
    if car["logo"] and (lg / "logo.png").exists():
        out("LOGO", f"{car['logo'].get('design')} for {str(car['logo'].get('text', '')).upper()}")
    else:
        out("LOGO", "six designs made: pick one" if (lg / "logo-options.png").exists() else "none yet")
    out("BOARD", "board.png" + (" and spin.html" if (folder / "spin.html").exists() else "")
        if (folder / "board.png").exists() else "not made yet")
    nxt = None
    if (folder / "commercial.json").exists():
        cc, scenes, errors, warns, total = load_commercial(folder, car, fix_ids=False)
        if errors:
            out("COMMERCIAL", "commercial.json has something to fix: run garage.py script")
            nxt = "garage.py script"
        else:
            shots = [s for s in scenes if s["type"] == "shot"]
            st = sum(1 for s in shots if shot_still(folder, s))
            cl = sum(1 for s in shots if shot_clip(folder, s))
            vos = [s for s in scenes if s["vo"]]
            vh = sum(1 for s in vos if newest(folder / "sound", f"vo-{s['id']:02d}", AUDIO_EXT))
            m = music_file(folder, cc)
            out("COMMERCIAL", f"{looks()[cc['look']]['name']}, {mmss(total)}: {st} of {len(shots)} stills, {cl} clips, "
                f"{vh} of {len(vos)} voice lines, " + ("music" if m else "no music yet"))
            cut = folder / "commercial.mp4"
            prev = folder / "commercial-preview.mp4"
            out("CUT", str(cut) if cut.exists() else (str(prev) + " (a preview)" if prev.exists() else "not cut yet"))
            if st < len(shots):
                nxt = "make the stills (shots.json), or cut a preview"
            elif not cut.exists():
                nxt = "cut"
            else:
                nxt = "make clips for the moving stills, or share it"
    else:
        out("COMMERCIAL", "not written yet")
    if not nxt and car["kind"] == "real":
        nxt = "commercial" if not (folder / "commercial.json").exists() else "board"
    if not nxt:
        if car["kind"] == "concept" and "concept" not in pics:
            nxt = "prompts concept"
        elif not car["logo"]:
            nxt = "logo"
        elif not any(v in pics for v in ANGLES):
            nxt = "prompts angles"
        elif not (folder / "commercial.json").exists():
            nxt = "commercial"
        else:
            nxt = "board"
    out("NEXT", nxt)


def cmd_list(args):
    home = garage_home()
    cars = sorted((p.parent for p in home.glob("*/car.json")), key=lambda p: p.stat().st_mtime, reverse=True) \
        if home.is_dir() else []
    if not cars:
        out("CARS", f"none yet in {home}")
        return
    cur = resolve_car(argparse.Namespace(car=None), must=False)
    for p in cars:
        try:
            car, _ = load_car(p)
            line = car_line(car)
        except SystemExit:
            line = "(car.json can't be read)"
        mark = "  <- the one you're on" if cur and p.resolve() == cur.resolve() else ""
        out("CAR", f"{line}  (--car {p.name}){mark}")
    out("FOLDER", str(home))


def cmd_doctor(args):
    feats = ff_features()
    ready = True
    if not feats:
        out("FFMPEG", "missing. " + NO_FFMPEG)
        out("", "Without it, everything but the board and the commercial still works (the logos too).")
        ready = False
    else:
        out("FFMPEG", f"{feats['version']} at {feats['path']}")
        need = [("drawtext", "draws the board and the cards"), ("sidechain", "dips the music under the voice"),
                ("x264", "makes the MP4"), ("aac", "makes the sound")]
        for k, what in need:
            if not feats[k]:
                out("MISSING", f"this ffmpeg has no {k}, which {what}. Homebrew's ffmpeg has it all.")
                ready = False
        if feats["major"] and feats["major"] < 5:
            out("OLD", f"ffmpeg {feats['version']} is old; 5 or newer is needed for the sound mix.")
            ready = False
    for kind, use in (("wide", "the car's name on the cards"), ("light", "the small words"), ("bold", "the headings"),
                      ("sans", "the contact sheets")):
        p = find_font(kind, quiet=True)
        out("FONT", f"{use}: {p.name if p else 'none found'}")
        if not p:
            ready = False
    t0 = datetime.datetime.now()
    try:
        for kind, _ in LOGO_DESIGNS:
            design(kind, "AURORA", "A")
        pc, W, H = placed(design("shield", "AURORA", "A"), long_side=300)
        rows = raster(pc, W, H)
        ok = any(any(r) for r in rows)
        out("LOGOS", f"all six designs draw ({(datetime.datetime.now() - t0).total_seconds():.1f} s)" if ok
            else "the test logo came out empty")
        ready = ready and ok
    except SystemExit:
        out("LOGOS", "no font to draw logos with: install DejaVu or Liberation fonts (free)")
        ready = False
    if shutil.which("say"):
        out("VOICE", "a free draft voice is here (the Mac's say)")
    else:
        out("VOICE", "no free draft voice here: record the lines, or make them with Higgsfield")
    out("PHOTOS", "iPhone HEIC photos convert by themselves" if shutil.which("sips") else
        "send photos as JPG or PNG (this computer can't read HEIC)")
    out("CARS", str(garage_home()))
    out("READY" if ready else "NOT READY", "everything's here" if ready else "fix the lines above first")


# ---------------------------------------------------------------- main

class Parser(argparse.ArgumentParser):
    """argparse, but a mistake gets a plain sentence instead of a usage dump."""

    def error(self, message):
        m = re.search(r"argument (\S+): invalid choice: '([^']*)' \(choose from (.*)\)", message)
        if m and "'doctor'" in m.group(3):
            die(f'"{m.group(2)}" isn\'t a command. garage.py on its own lists them all.')
        if m:
            die(f'{m.group(1)} is one of {m.group(3).replace(chr(39), "")}, not "{m.group(2)}".')
        m = re.search(r"argument (\S+): invalid int value: '([^']*)'", message)
        if m:
            die(f'{m.group(1)} needs a whole number, like 3, not "{m.group(2)}".')
        m = re.search(r"unrecognized arguments: (.*)", message)
        if m:
            die(f"garage.py doesn't know {m.group(1)}. Put quotes round anything with spaces: "
                'garage.py describe "a low two-door coupe".')
        die(f"{message[:1].upper()}{message[1:]}. garage.py on its own lists every command.")


def main():
    ap = Parser(prog="garage.py", description="The Car Designer tool.")
    ap.add_argument("--car", dest="car_first", help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", parser_class=Parser)

    def add(name, fn, help_):
        p = sub.add_parser(name, help=help_)
        p.add_argument("--car", help="the car's folder or name (default: the one you're on)")
        p.set_defaults(fn=fn)
        return p

    add("doctor", cmd_doctor, "what this computer has")
    p = add("new", cmd_new, "a folder for a new car")
    p.add_argument("name", nargs="*")
    p.add_argument("--sketch")
    p.add_argument("--photo", action="append")
    p.add_argument("--maker")
    p.add_argument("--brief")
    p.add_argument("--format", choices=list(SIZES))
    p = add("describe", cmd_describe, "the car in words")
    p.add_argument("text", nargs="*")
    p.add_argument("--colour", "--color", dest="colour")
    p.add_argument("--inside")
    p.add_argument("--brief")
    p = add("name", cmd_name, "the car's name, maker and tagline")
    p.add_argument("name", nargs="*")
    p.add_argument("--maker")
    p.add_argument("--tagline")
    p = add("prompts", cmd_prompts, "the prompts for the pictures")
    p.add_argument("kind", nargs="?", default="all", choices=["concept", "interior", "angles", "all"])
    p = add("add", cmd_add, "put a picture in its place")
    p.add_argument("role")
    p.add_argument("file")
    p.add_argument("--flip", action="store_true", help="mirror it left to right (a view facing the wrong way)")
    p = add("logo", cmd_logo, "six logo designs, then the logo files")
    p.add_argument("--pick", type=int)
    p.add_argument("--letter")
    p.add_argument("--text")
    p.add_argument("--colour", "--color", dest="colour")
    add("board", cmd_board, "the design board and the spin viewer")
    p = add("looks", cmd_looks, "the commercial's settings")
    p.add_argument("name", nargs="?")
    p = add("commercial", cmd_commercial, "write the commercial")
    p.add_argument("--look")
    p.add_argument("--format", choices=list(SIZES))
    p.add_argument("--redo", action="store_true")
    add("script", cmd_script, "check the commercial")
    add("shots", cmd_shots, "every still, clip, voice line and the music to make")
    add("check", cmd_check, "what's made and what's missing")
    p = add("voice", cmd_voice, "the voiceover")
    p.add_argument("--say", action="store_true")
    p.add_argument("--voice")
    p.add_argument("--rate", type=int)
    p.add_argument("--redo", action="store_true")
    add("cut", cmd_cut, "cut the commercial")
    add("status", cmd_status, "the car you're on, and what's next")
    add("list", cmd_list, "every car")
    a = ap.parse_args()
    if not getattr(a, "fn", None):
        print(__doc__)
        return
    if not getattr(a, "car", None) and getattr(a, "car_first", None):
        a.car = a.car_first
    a.fn(a)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        sys.exit(130)
