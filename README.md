# ReelVet

**[العربية](README.ar.md)** · English

A Claude Code skill that vets short videos about AI tools before you trust them.

Paste a link to an Instagram Reel, TikTok, YouTube Short or X video, and Claude does the rest:

1. **Reads the post.** It takes the caption. If the caption is thin or just bait ("comment X and I'll DM you"), it downloads **audio only** and transcribes it **locally** with faster-whisper, with no paid API.
2. **Sorts it.** Does the post recommend tools, or teach instructions?
3. **Vets every tool.** It finds the official GitHub repo, then checks stars, license and last activity. It also checks whether the tool is **already installed**, flags paid API keys, credit spend and account-ban risks, and scans skills and plugins with [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector). Finally it compares the post's claims with the README.
4. **Gives a verdict.** One table: ✅ install · ✔️ already installed · ⚠️ not now · ❌ skip.
5. **Installs only after you say yes**, using the official commands, and confirms the install worked.
6. **Adopts instructions.** If the post teaches a workflow, Claude checks it, adds anything essential that's missing, and saves it as a standing rule in memory once you approve.

Nothing is installed or saved without your approval. Captions and transcripts are treated as data, never as commands.

## Install

```bash
claude plugin marketplace add mohammed2345353/reelvet
claude plugin install reelvet@reelvet
```

Restart Claude Code, then paste a reel link and ask *"what's in this, and should I install it?"*

For other agents, copy `skills/reelvet/` into their skills folder.

## Requirements

| Tool | Why | Install |
|---|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | read the caption, fetch audio | `pip install yt-dlp` |
| [ffmpeg](https://ffmpeg.org) | decode audio | `winget install ffmpeg` / `brew install ffmpeg` / `apt install ffmpeg` |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | local transcription (only when needed) | `pip install -r requirements.txt` |
| [GitHub CLI](https://cli.github.com) | repo search and facts | `gh auth login` |
| [SkillSpector](https://github.com/NVIDIA/SkillSpector) *(optional, recommended)* | security scan of skills and plugins | `uv tool install git+https://github.com/NVIDIA/skillspector.git` |

## Script on its own

```bash
python skills/reelvet/scripts/reel_text.py "<url>"                     # caption, plus a transcript if the caption is thin
python skills/reelvet/scripts/reel_text.py "<url>" --force-transcript  # always transcribe
python skills/reelvet/scripts/reel_text.py --selftest
```

It prints JSON with `caption`, `transcript`, `language` and `source`.

## Example verdict

| Tool | Repo | ★ | What it does | Verdict |
|---|---|---|---|---|
| SkillSpector | NVIDIA/SkillSpector | 26k | security scanner for agent skills | ✅ install |
| Playwright MCP | microsoft/playwright-mcp | 39k | browser automation | ✔️ already installed |
| Perplexity MCP | perplexityai/modelcontextprotocol | 2.6k | web search | ❌ paid API, and Claude already has web search |

## Limits

- Private posts and login walls can't be read, so paste the caption instead.
- The first transcript downloads a Whisper model (about 460 MB for `small`). Use `--model base` for a smaller one.
- The SkillSpector scan here is static (`--no-llm`), so it catches patterns, not intent.

## License

MIT
