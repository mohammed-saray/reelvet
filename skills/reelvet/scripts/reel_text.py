#!/usr/bin/env python3
"""Get the text of a short video post: its caption, or a local transcript when the caption is too thin.

Usage:  python reel_text.py <url> [--out DIR] [--model small] [--force-transcript]
Prints one JSON object: {url, uploader, caption, source, transcript, language}.
Needs yt-dlp and ffmpeg on PATH; faster-whisper only when a transcript is needed.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

MIN_CAPTION_WORDS = 25  # below this, a caption rarely carries the actual instructions
# "comment X and I'll DM you the link": the real steps are in the audio, not the caption
BAIT = re.compile(
    r"\bcomment\b|\blink in (my )?bio\b|\bDM\b|\bsend you\b|\bin the comments\b"
    r"|كومنت|كومينت|بالتعليق|علّق|علق|اكتب\s*«?\S+»?\s*(بال|في ال)?(كومنت|تعليق)"
    r"|على الخاص|بالخاص|بالبايو|ببعتلك|ابعتلك|أرسلك|ارسلك|اترك تعليق",
    re.IGNORECASE)


def is_bait(caption: str) -> bool:
    return bool(BAIT.search(caption or ""))


def needs_transcript(caption: str) -> bool:
    words = re.sub(r"#\S+|@\S+|https?://\S+", " ", caption or "").split()
    return len(words) < MIN_CAPTION_WORDS or is_bait(caption)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def meta(url):
    r = run(["yt-dlp", "--skip-download", "--encoding", "utf-8", "-J", url])
    if r.returncode != 0:
        sys.exit(f"yt-dlp failed: {r.stderr.strip()[-400:]}")
    return json.loads(r.stdout)


def transcribe(url, out: Path, model: str):
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed: pip install faster-whisper")
    out.mkdir(parents=True, exist_ok=True)
    r = run(["yt-dlp", "-q", "-f", "ba/b", "-x", "--audio-format", "mp3", "-o", str(out / "audio.%(ext)s"), url])
    audio = out / "audio.mp3"
    if r.returncode != 0 or not audio.exists():
        sys.exit(f"audio download failed: {r.stderr.strip()[-400:]}")
    raw = out / "audio.f32"
    # decode with ffmpeg ourselves: some PyAV builds break faster-whisper's own decoder
    r = run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(audio), "-ac", "1", "-ar", "16000", "-f", "f32le", str(raw)])
    if r.returncode != 0:
        sys.exit(f"ffmpeg failed: {r.stderr.strip()[-400:]}")
    segs, info = WhisperModel(model, device="cpu", compute_type="int8").transcribe(np.fromfile(raw, dtype=np.float32))
    return " ".join(s.text.strip() for s in segs), info.language


def main():
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--out", help="working folder for audio (default: a temp folder)")
    p.add_argument("--model", default="small", help="faster-whisper model: tiny/base/small/medium")
    p.add_argument("--force-transcript", action="store_true")
    a = p.parse_args()
    for tool in ("yt-dlp", "ffmpeg"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found on PATH")
    m = meta(a.url)
    caption = m.get("description") or ""
    res = {"url": a.url, "uploader": m.get("uploader"), "caption": caption,
           "source": "caption", "bait": is_bait(caption), "transcript": None, "language": None}
    if a.force_transcript or needs_transcript(caption):
        out = Path(a.out) if a.out else Path(tempfile.mkdtemp(prefix="reelvet-"))
        res["transcript"], res["language"] = transcribe(a.url, out, a.model)
        res["source"] = "caption+transcript"
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        assert needs_transcript("")
        assert needs_transcript("Great tip! #ai #website @someone https://x.y")
        assert not needs_transcript(" ".join(["word"] * 30))
        long_text = " ".join(["word"] * 30)
        assert needs_transcript(long_text + " Comment WEBSITE and I'll send you the link")
        assert needs_transcript("اكتب دليل بالكومنت وببعتلك كل خطوات الإعداد " + long_text)
        assert needs_transcript(long_text + " اكتب «website» بالكومنتات")
        assert not is_bait("Install it with npm and restart the editor")
        print("selftest ok")
    else:
        main()
