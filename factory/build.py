"""Build one story video from a story JSON.  usage: python3 -I build.py story.json outdir"""
import json, math, os, re, subprocess, sys, wave
sys.path.insert(0, "/home/claude/factory")
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
import art

MODEL = "/home/claude/models/kokoro/kokoro-v1.0.int8.onnx"
VOICES = "/home/claude/models/kokoro/voices-v1.0.bin"
SR = 24000
FPS = 30
OW, OH = 1280, 720
SHORT = False
CAP_FONT, CAP_MAXW, CAP_Y, CARD_Y, TITLE_FONT, LH = 40, 1020, 30, 190, 76, 56
LANG_CODE = {"en": "en-us", "hi": "hi", "mr": "mr"}
DEFAULT_VOICE = {"en": "af_heart", "hi": "hf_alpha", "mr": "hf_alpha"}
FONT_B = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FONT_M = "/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("cmd failed: %s\n%s" % (" ".join(cmd[:6]), r.stderr[-1500:]))


# ---------- narration ----------
_kokoro = None


def narrate(text, voice, speed, cache_dir, lang="en"):
    global _kokoro
    import hashlib
    key = re.sub(r"[^a-z0-9]+", "_", text.lower())[:40] + "_" + hashlib.md5(("%s|%s|%s|%s" % (text, voice, speed, lang)).encode()).hexdigest()[:10]
    path = os.path.join(cache_dir, key + ".npy")
    if os.path.exists(path):
        return np.load(path)
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(MODEL, VOICES)
    samples, sr = _kokoro.create(text, voice=voice, speed=speed, lang=LANG_CODE[lang])
    assert sr == SR
    samples = samples.astype(np.float32)
    np.save(path, samples)
    return samples


def trim_silence(x, thr=0.01, keep=int(0.08 * SR)):
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0:
        return x
    return x[max(0, idx[0] - keep): idx[-1] + keep]


# ---------- music-box lullaby ----------
def lullaby(duration, seed=7):
    rnd = np.random.RandomState(seed)
    n = int(duration * SR)
    out = np.zeros(n, dtype=np.float32)
    bpm = 66
    beat = 60.0 / bpm
    freq = lambda m: 440.0 * 2 ** ((m - 69) / 12.0)
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]  # C Am F G
    scale = [72, 74, 76, 79, 81, 84]  # pentatonic-ish, C major
    t = 0.0
    bar = 0
    while t < duration:
        ch = chords[bar % 4]
        # soft pad
        for m in ch:
            add_tone(out, t, beat * 4, freq(m - 12), 0.05, pad=True)
        # arpeggio + melody
        for b in range(8):
            tt = t + b * beat / 2
            add_tone(out, tt, 1.6, freq(ch[b % 3] + 12), 0.10)
        for b in range(4):
            if rnd.rand() < 0.75:
                note = scale[rnd.randint(0, len(scale))]
                add_tone(out, t + b * beat, 2.0, freq(note), 0.12)
        t += beat * 4
        bar += 1
    # fade in/out
    f = int(2.5 * SR)
    out[:f] *= np.linspace(0, 1, f)
    out[-f:] *= np.linspace(1, 0, f)
    return out


def add_tone(buf, start, dur, f, amp, pad=False):
    i0 = int(start * SR)
    if i0 >= len(buf):
        return
    n = min(int(dur * SR), len(buf) - i0)
    t = np.arange(n) / SR
    if pad:
        env = np.minimum(1, t / 0.8) * np.exp(-0.25 * t)
        w = np.sin(2 * np.pi * f * t) * env
    else:
        env = np.exp(-3.2 * t) * np.minimum(1, t / 0.004)
        w = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-2 * t)
             + 0.12 * np.sin(2 * np.pi * 3 * f * t)) * env
    buf[i0:i0 + n] += (amp * w).astype(np.float32)


# ---------- captions / cards ----------
def wrap(text, font, maxw, draw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def caption_png(text, path):
    im = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(FONT_M, CAP_FONT)
    lines = wrap(text, font, CAP_MAXW, d)
    lh = LH
    bh = lh * len(lines) + 30
    y0 = CAP_Y  # captions sit in the sky so they never cover the characters
    wmax = max(d.textlength(l, font=font) for l in lines)
    x0, x1 = (OW - wmax) / 2 - 34, (OW + wmax) / 2 + 34
    d.rounded_rectangle([x0, y0, x1, y0 + bh], radius=30, fill=(20, 18, 48, 190))
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=font)
        d.text(((OW - tw) / 2, y0 + 14 + i * lh), l, font=font, fill=(255, 255, 255, 255))
    im.save(path)


def card_png(lines, path, big=True):
    """title / end card: transparent overlay with centered text block."""
    im = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(FONT_B, TITLE_FONT)
    f2 = ImageFont.truetype(FONT_M, 38 if not SHORT else 34)
    blocks = []
    for kind, text in lines:
        f = f1 if kind == "h" else f2
        ls = wrap(text, f, OW - 100 if SHORT else 1000, d)
        blocks.append((f, ls, int(TITLE_FONT * 1.2) + (14 if LH > 60 else 0) if kind == "h" else LH - 2))
    total = sum(len(ls) * lh for f, ls, lh in blocks) + 60
    wmax = max(d.textlength(l, font=f) for f, ls, lh in blocks for l in ls)
    cy = CARD_Y
    d.rounded_rectangle([(OW - wmax) / 2 - 56, cy - 36, (OW + wmax) / 2 + 56, cy - 36 + total + 40],
                        radius=44, fill=(20, 18, 48, 175))
    y = cy
    for f, ls, lh in blocks:
        for l in ls:
            tw = d.textlength(l, font=f)
            d.text(((OW - tw) / 2, y), l, font=f, fill=(255, 236, 160, 255) if f is f1 else (255, 255, 255, 255))
            y += lh
    im.save(path)


# ---------- video ----------
MOTIONS = [
    "z='min(1.0+0.00042*on,1.14)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    "z='max(1.14-0.00042*on,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    "z='1.10':x='(iw-iw/zoom)*on/{N}':y='ih/2-(ih/zoom/2)'",
    "z='1.10':x='(iw-iw/zoom)*(1-on/{N})':y='ih/2-(ih/zoom/2)'",
]


def render_scene(png, overlays, dur, motion_idx, out_path, crop_x=None):
    """overlays: list of (png, t0, t1)."""
    N = max(2, int(round(dur * FPS)))
    dur = N / FPS
    motion = MOTIONS[motion_idx % 4].replace("{N}", str(N))
    pre = "crop=810:1440:%d:0," % crop_x if crop_x is not None else ""
    chains = ["[0:v]%szoompan=%s:d=%d:s=%dx%d:fps=%d,format=yuv420p[v0]" % (pre, motion, N, OW, OH, FPS)]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", png]
    last = "v0"
    for i, (op, t0, t1) in enumerate(overlays):
        cmd += ["-i", op]
        chains.append("[%s][%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[v%d]" % (last, i + 1, t0, t1, i + 1))
        last = "v%d" % (i + 1)
    chains.append("[%s]fade=t=in:st=0:d=0.45,fade=t=out:st=%.3f:d=0.5[vout]" % (last, dur - 0.5))
    tmp = out_path + ".tmp.mp4"
    cmd += ["-filter_complex", ";".join(chains), "-map", "[vout]", "-an", "-r", str(FPS),
            "-c:v", "libx264", "-crf", "23", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-t", "%.3f" % dur, tmp]
    run(cmd)
    os.rename(tmp, out_path)
    return dur


def focal_x(art_spec):
    xs = [c[1] for c in art_spec.get("chars", [])]
    fx = art_spec.get("focus", sum(xs) / len(xs) if xs else 0.5) * 2560  # "focus" overrides for wide tails / kites
    return int(max(0, min(2560 - 810, fx - 405)))


def main(story_path, outdir):
    global OW, OH, SHORT, CAP_FONT, CAP_MAXW, CAP_Y, CARD_Y, TITLE_FONT, LH
    story = json.load(open(story_path))
    lang = story.get("lang", "en")
    SHORT = story.get("format", "long") == "short"
    if SHORT:
        OW, OH, CAP_FONT, CAP_MAXW, CAP_Y, CARD_Y, TITLE_FONT, LH = 720, 1280, 38, 620, 150, 260, 58, 62
    else:
        OW, OH, CAP_FONT, CAP_MAXW, CAP_Y, CARD_Y, TITLE_FONT, LH = 1280, 720, 40, 1020, 30, 190, 76, 56
    if lang in ("hi", "mr"):
        LH += 10
    LEAD, TAIL, T_LEAD, T_TRAIL, END_DUR, GAP = (0.4, 0.7, 0.5, 0.8, 2.6, 0.35) if SHORT else (0.7, 1.4, 0.9, 1.6, 5.5, 0.45)
    MAXCH = 56 if SHORT else 72
    os.makedirs(outdir, exist_ok=True)
    work = os.path.join(outdir, "work")
    os.makedirs(work, exist_ok=True)
    voice, speed = story.get("voice", DEFAULT_VOICE[lang]), story.get("speed", 0.9)
    gap_s = int(GAP * SR)

    segs = []  # per scene: dict(png, overlays, dur)
    audio = []
    cursor = 0.0  # seconds

    def silence(sec):
        return np.zeros(int(sec * SR), dtype=np.float32)

    # ---- title card
    title_art = story.get("title_art", story["scenes"][0]["art"])
    art.build(title_art, seed=1).save(os.path.join(work, "title.png"))
    card_png([("h", story["title"]), ("p", story.get("card_sub", "A bedtime story"))], os.path.join(work, "title_card.png"))
    tn = trim_silence(narrate(story["title"] + ".", voice, speed * 0.95, work, lang))
    tdur = T_LEAD + len(tn) / SR + T_TRAIL
    audio += [silence(T_LEAD), tn, silence(T_TRAIL)]
    segs.append(dict(png=os.path.join(work, "title.png"), overlays=[(os.path.join(work, "title_card.png"), 0.3, tdur - 0.2)], dur=tdur,
                     fx=focal_x(title_art)))
    cursor += tdur

    # ---- story scenes
    for si, sc in enumerate(story["scenes"]):
        png = os.path.join(work, "scene%02d.png" % si)
        art.build(sc["art"], seed=si + 11).save(png)
        t = LEAD
        parts = [silence(LEAD)]
        overlays = []
        for ti, sentence in enumerate(sc["text"]):
            a = trim_silence(narrate(sentence, voice, speed, work, lang))
            # caption chunks (<= ~76 chars each) share the sentence time by length
            n_ch = max(1, math.ceil(len(sentence) / MAXCH))
            target = len(sentence) / n_ch
            chunks, cur = [], ""
            for w in sentence.split():
                trial = (cur + " " + w).strip()
                if cur and len(trial) > target * 1.12 and len(chunks) < n_ch - 1:
                    chunks.append(cur)
                    cur = w
                else:
                    cur = trial
            chunks.append(cur)
            total_chars = sum(len(c) for c in chunks)
            dur_a = len(a) / SR
            tt = t
            for ci, ch in enumerate(chunks):
                share = dur_a * len(ch) / total_chars
                cp = os.path.join(work, "cap_%02d_%02d_%02d.png" % (si, ti, ci))
                caption_png(ch, cp)
                overlays.append((cp, tt, tt + share + (0.25 if ci == len(chunks) - 1 else 0)))
                tt += share
            parts += [a, silence(gap_s / SR)]
            t += dur_a + gap_s / SR
        parts.append(silence(TAIL))
        dur = t + TAIL
        audio += parts
        segs.append(dict(png=png, overlays=overlays, dur=dur, fx=focal_x(sc["art"])))

    # ---- end card
    art.build(story.get("end_art", story["scenes"][-1]["art"]), seed=99).save(os.path.join(work, "end.png"))
    card_png([("h", story.get("end_title", "The End")), ("p", story.get("end_line", "Sweet dreams, little one."))], os.path.join(work, "end_card.png"))
    edur = END_DUR
    audio.append(silence(edur))
    segs.append(dict(png=os.path.join(work, "end.png"), overlays=[(os.path.join(work, "end_card.png"), 0.4, edur - 0.2)], dur=edur,
                     fx=focal_x(story.get("end_art", story["scenes"][-1]["art"]))))

    # ---- audio mix
    narr = np.concatenate(audio)
    peak = np.max(np.abs(narr)) or 1
    narr = narr / peak * 0.85
    music = lullaby(len(narr) / SR + 1)[: len(narr)]
    mix = narr + music * 0.45
    mix = np.clip(mix, -0.98, 0.98)
    wav = os.path.join(outdir, "audio.wav")
    sf.write(wav, mix, SR)

    # ---- video scenes
    files = []
    for i, sg in enumerate(segs):
        f = os.path.join(work, "seg%02d.mp4" % i)
        sg["dur"] = render_scene(sg["png"], sg["overlays"], sg["dur"], i, f, crop_x=sg["fx"] if SHORT else None)
        files.append(f)
        print("scene", i + 1, "of", len(segs), "done", flush=True)
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join("file '%s'\n" % f for f in files))
    silent = os.path.join(outdir, "silent.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
    final = os.path.join(outdir, story["slug"] + ".mp4")
    tmp = final + ".tmp.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
         "-shortest", "-movflags", "+faststart", tmp])
    os.rename(tmp, final)
    total = sum(s["dur"] for s in segs)
    print("FINAL", final, os.path.getsize(final) // 1024, "KB", round(total, 1), "s", "(SHORT over 60s!)" if SHORT and total > 60 else "")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
