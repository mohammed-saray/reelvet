#!/usr/bin/env python3
"""Get the text of a short video post: its caption, or a local transcript when the caption is too thin.

Usage:  python reel_text.py <url> [--caption-only | --force-transcript] [--out DIR] [--model small]
Prints one JSON object: {url, uploader, caption, source, bait, transcript, language, transcript_needed}.
Needs yt-dlp on PATH; ffmpeg and faster-whisper only when a local transcript is made.
This reads caption metadata and, optionally, speech audio. It does not analyse the picture.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit

MAX_DURATION = 300  # seconds; short-video transcription only
MAX_AUDIO_BYTES = 32 * 1024 * 1024
COMMAND_TIMEOUT = 180
ALLOWED_HOSTS = {
    "instagram.com", "www.instagram.com", "m.instagram.com",
    "tiktok.com", "www.tiktok.com", "m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com",
    "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
    "x.com", "www.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com",
}

MIN_CAPTION_WORDS = 25  # below this, a caption rarely carries the actual instructions
# "comment X and I'll DM you the link": the real steps are in the audio, not the caption
BAIT = re.compile(
    r"\bcomment\b|\blink in (my )?bio\b|\bDM\b|\bsend you\b|\bin the comments\b"
    # whole-word "comment" imperative only: a bare substring also matches "يتعلق" (relates to)
    r"|كومنت|كومينت|بالتعليق|(?<!\w)[وف]?علّ?ق(?:وا)?(?!\w)|اكتب\s*«?\S+»?\s*(بال|في ال)?(كومنت|تعليق)"
    r"|على الخاص|بالخاص|بالبايو|ببعتلك|ابعتلك|أرسلك|ارسلك|اترك تعليق",
    re.IGNORECASE)


def is_bait(caption: str) -> bool:
    return bool(BAIT.search(caption or ""))


def needs_transcript(caption: str) -> bool:
    words = re.sub(r"#\S+|@\S+|https?://\S+", " ", caption or "").split()
    return len(words) < MIN_CAPTION_WORDS or is_bait(caption)


def validate_url(url: str) -> None:
    """Restrict input to explicit HTTPS public-video platforms."""
    try:
        parsed = urlsplit(url)
        valid = (
            len(url) <= 2048
            and not any(ord(c) < 33 or c == "\\" for c in url)
            and parsed.scheme == "https"
            and parsed.hostname in ALLOWED_HOSTS
            and parsed.username is None and parsed.password is None
            and parsed.port in (None, 443)
        )
    except ValueError:
        valid = False
    if not valid:
        sys.exit("Provide a public HTTPS video URL from Instagram, TikTok, YouTube, or X.")


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=COMMAND_TIMEOUT)
    except subprocess.TimeoutExpired:
        sys.exit(f"{Path(cmd[0]).name} timed out; use a caption or transcript instead.")


def validate_metadata(metadata):
    if not isinstance(metadata, dict) or metadata.get("_type") in {"playlist", "multi_video"} or "entries" in metadata:
        sys.exit("Expected one public video, not a playlist. Provide a direct video link.")


def meta(url):
    validate_url(url)
    r = run(["yt-dlp", "--ignore-config", "--no-playlist", "--skip-download", "--encoding", "utf-8", "-J", "--", url])
    if r.returncode != 0:
        sys.exit(f"yt-dlp failed: {r.stderr.strip()[-400:]}")
    try:
        metadata = json.loads(r.stdout)
    except json.JSONDecodeError:
        sys.exit("yt-dlp returned invalid metadata. Paste the caption or transcript instead.")
    validate_metadata(metadata)
    return metadata


def transcribe(url, out: Path, model: str):
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed: pip install faster-whisper")
    out.mkdir(parents=True, exist_ok=True)
    validate_url(url)
    r = run(["yt-dlp", "--ignore-config", "--no-playlist", "-q", "-f", "ba",
             "--max-filesize", "32M", "-x", "--audio-format", "mp3",
             "-o", str(out / "audio.%(ext)s"), "--", url])
    audio = out / "audio.mp3"
    if r.returncode != 0 or not audio.exists():
        sys.exit(f"audio download failed: {r.stderr.strip()[-400:]}")
    if audio.stat().st_size > MAX_AUDIO_BYTES:
        sys.exit("Audio exceeds the 32 MiB working limit; provide a transcript instead.")
    raw = out / "audio.f32"
    # decode with ffmpeg ourselves: some PyAV builds break faster-whisper's own decoder
    r = run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(audio), "-t", str(MAX_DURATION), "-ac", "1", "-ar", "16000", "-f", "f32le", str(raw)])
    if r.returncode != 0:
        sys.exit(f"ffmpeg failed: {r.stderr.strip()[-400:]}")
    segs, info = WhisperModel(model, device="cpu", compute_type="int8").transcribe(np.fromfile(raw, dtype=np.float32))
    return " ".join(s.text.strip() for s in segs), info.language


def main():
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--out", help="parent folder for an isolated temporary audio workspace")
    p.add_argument("--model", choices=("tiny", "base", "small", "medium"), default="small", help="local faster-whisper model")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--force-transcript", action="store_true")
    mode.add_argument("--caption-only", action="store_true", help="never download audio")
    a = p.parse_args()
    validate_url(a.url)
    if not shutil.which("yt-dlp"):
        sys.exit("yt-dlp not found on PATH")
    m = meta(a.url)
    validate_metadata(m)
    caption = m.get("description") or ""
    if not isinstance(caption, str):
        caption = ""
    need = needs_transcript(caption)
    res = {"url": a.url, "uploader": m.get("uploader"), "caption": caption,
           "source": "caption", "bait": is_bait(caption), "transcript": None,
           "language": None, "transcript_needed": need}
    if not a.caption_only and (a.force_transcript or need):
        duration = m.get("duration")
        if not isinstance(duration, (int, float)) or isinstance(duration, bool) or not 0 < duration <= MAX_DURATION:
            sys.exit("Video duration is unavailable or exceeds five minutes; provide the transcript manually.")
        if not shutil.which("ffmpeg"):
            sys.exit("ffmpeg not found on PATH; use --caption-only or provide a transcript.")
        parent = Path(a.out) if a.out else None
        if parent:
            parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="reelvet-", dir=parent) as scratch:
            res["transcript"], res["language"] = transcribe(a.url, Path(scratch), a.model)
        res["source"] = "caption+transcript"
        # an empty transcript (music only, silence) is not evidence; keep asking for text
        res["transcript_needed"] = not (res["transcript"] or "").strip()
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
        assert not is_bait("فيما يتعلق بالأدوات") and is_bait("علق بكلمة دليل")
        print("selftest ok")
    else:
        main()
