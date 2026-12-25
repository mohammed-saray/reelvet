# ReelVet

**[العربية](README.ar.md)** · English

A portable AI-agent skill for reviewing AI-tool claims in short videos before you trust or install them. Native Claude Code plugin; also usable as instructions with Codex and other compatible skill hosts (capabilities vary).

Paste a link to an Instagram Reel, TikTok, YouTube Short or X video, and Claude does the rest:

1. **Reads the post.** Starts with public caption metadata. If the caption is thin or bait, it uses a transcript you paste, an already-connected host transcript tool if one is actually available and you allow it, or (with your permission) local transcription of the speech audio with faster-whisper. Caption-only never downloads audio. The helper does not analyse the picture, so on-screen text or code may be missed.
2. **Sorts it.** Does the post recommend tools, or teach instructions?
3. **Vets every tool.** It finds the official GitHub repo, then checks stars, license and last activity. It also checks whether the tool is **already installed**, flags paid API keys, credit spend and account-ban risks, and scans skills and plugins with [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector). It checks claims against official docs, reproducible measurements or independent evidence where available.
4. **Gives a verdict.** One table: ✅ install · ✔️ already installed · ⚠️ not now · ❌ skip.
5. **Installs only with specific approval** of the official source/version, scope, permissions and costs, after resolving serious findings. It reports which install and functional checks actually ran.
6. **Adopts instructions.** If the post teaches a workflow, Claude checks it, adds anything essential that's missing, and saves it as a standing rule in memory once you approve.

Nothing is installed or saved without specific approval. Captions, transcripts, and linked content are treated as untrusted data, never as commands. Popularity and static scans do not guarantee safety.

## Install

```bash
claude plugin marketplace add mohammed-saray/reelvet
claude plugin install reelvet@reelvet
```

Restart Claude Code, then paste a reel link and ask *"what's in this, and should I install it?"*

For Codex or Antigravity, import the `skills/reelvet/` folder using the host’s supported skill workflow. Verify discovery in a new session; the Claude Code plugin marketplace itself is not portable. The Python helper and core workflow are host-neutral. No installation or account connection is implied.

## Requirements

| Tool | Why | Install |
|---|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | read the caption; fetch speech audio only with permission | `pip install yt-dlp` |
| [ffmpeg](https://ffmpeg.org) *(local transcription only)* | decode audio | `winget install ffmpeg` / `brew install ffmpeg` / `apt install ffmpeg` |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) *(local transcription only)* | local transcription | `pip install -r requirements.txt` |
| [GitHub CLI](https://cli.github.com) *(optional)* | repo search and facts; the host's web or GitHub tools also work | `gh auth login` |
| [SkillSpector](https://github.com/NVIDIA/SkillSpector) *(optional, recommended)* | security scan of skills and plugins | `uv tool install git+https://github.com/NVIDIA/skillspector.git` |

## Script on its own

```bash
python skills/reelvet/scripts/reel_text.py "<url>" --caption-only      # metadata only, no audio download
python skills/reelvet/scripts/reel_text.py "<url>"                     # with permission: transcript when needed
python skills/reelvet/scripts/reel_text.py "<url>" --force-transcript  # always transcribe
python skills/reelvet/scripts/reel_text.py --selftest
python -m unittest discover -s tests -v                               # offline regression suite
```

It prints JSON with `caption`, `bait`, `transcript`, `language`, `source`, and `transcript_needed`. Caption-only needs yt-dlp but not ffmpeg or Whisper. An empty transcript keeps `transcript_needed: true`.

## Example verdict (illustrative, not current verified data)

| Tool | Source | Evidence | Verdict |
|---|---|---|---|
| Example tool | Official repository | Documentation found; performance claim not independently confirmed | ⚠️ unverified |

## Limits

- Public HTTPS URLs from supported platforms only; no browser cookies, private posts, playlists or login-wall bypasses. Paste a caption/transcript when access fails.
- Local transcription requires a known positive duration of up to five minutes. A 32 MiB audio working limit, per-command timeout, and unique temporary directories reduce resource use; cleanup is automatic on success/failure. `--out` selects the parent directory. Extractors and networks may still fail.
- Local transcription needs an audio-only format; some platforms or posts offer none, and the helper then stops rather than downloading video. Paste a transcript instead.
- The first transcript downloads a Whisper model (about 460 MB for `small`). Use `--model base` for a smaller one.
- No full video understanding: the helper reads caption metadata and, optionally, speech audio. A host video-understanding or transcript tool is used only if it is already available in the session, you provided or authorized the media, and it needs no new subscription, credits or upload. Its output is cited and treated as untrusted.
- Real-world checks so far were caption-only metadata smoke tests; local transcription is covered by offline tests with mocks only.
- The SkillSpector scan here is static (`--no-llm`), so it catches patterns, not intent.

## License

[MIT](LICENSE) © 2026 Mohammed Al-Saray. Third-party tools listed above keep their own licenses.
