# ReelVet 1.2 candidate — review handoff

Base commit: 2f985a171419eab8cd89844b8b3994682b028136
Work branch: develop/reelvet-v1.2
Rollback: backup/reelvet-before-v1.2-2026-12-25

## Changes from Codex
- Public HTTPS platform allowlist and explicit URL argument boundary; reject playlists/invalid metadata.
- Caption-only mode without ffmpeg or Whisper; report when transcript is needed.
- Bound external command time, known short-video duration and audio size; use audio-only formats and isolated temporary workspaces.
- Revised bilingual guidance, source-evidence classification, safe install gate, and cross-host adaptation instructions.
- Offline regression tests on Python and Windows/Linux CI; retain existing selftest.

## Evidence (2026-12-25)
- Baseline tests reproduced missing cleanup, timeout, URL/playlist/length validation, and unnecessary ffmpeg requirement.
- Final local Windows Python 3.13: 11 unittest cases passed; original selftest passed; git diff --check passed.
- Actual caption-only smoke: Instagram https://www.instagram.com/reel/DhW9gDpMKUp/ returned exit 0, 645 caption characters, transcript_needed=true; official Anthropic YouTube https://www.youtube.com/watch?v=6eBSHbLKuN0 returned exit 0, 82 caption characters, transcript_needed=true. Neither test downloaded audio or used cookies. yt-dlp 2026.12.12 was installed in an isolated test venv, not globally.
- No real transcription, security scanner, native Claude plugin behavior or Codex skill discovery tested. No claim that the external videos' factual content was validated; caption-only extraction was tested.

## Claude Code final review
Review the actual branch diff and test coverage. Verify downloader argument handling, external process and disk bounds, metadata parsing, cleanup including failure, platform/redirect limitations, evidence categories, install authorization and documentation consistency. Improve only bounded necessary defects, add offline tests, and keep the MIT license/attribution. Verify supported skill conventions for Claude Code and Codex from official documentation; do not claim cross-host compatibility beyond actual verified behavior. Review all README sections in English and Arabic for accuracy and call out unresolved issues.
After review, if appropriate, set consistent candidate version metadata for v1.2; do not release, tag, publish, merge or edit main/backup. Commit and push only develop/reelvet-v1.2. Return Arabic summary, SHA, exact tests, limitations, and any blockers.

## Claude Code review result (2026-12-25, uncommitted local changes on top of 00d3ddd)
Scope: static read of every tracked file; no shell, no tests run, no network, no Git operations.
- Fixed: Arabic bait pattern matched the substring `علق` inside `يتعلق`/`المتعلقة` (common "relates to"), falsely flagging normal captions as bait. Now whole-word `[وف]?علّ?قوا?`.
- Fixed: an empty transcript (music/silence) set `transcript_needed=false`; it now stays true.
- Added offline tests: Arabic bait word boundary, yt-dlp metadata argv (`--ignore-config`, `--no-playlist`, `--skip-download`, `--` before URL), invalid/non-object/multi_video metadata, URL rejected before any process runs, empty transcript, non-string caption, missing ffmpeg skips transcription.
- SKILL.md: ordered text routes (pasted transcript, optional verified host tool, authorized local transcription) and an optional host transcript/video-understanding section with authorization, cost, citation and limitation rules; HyperFrames explicitly excluded.
- README EN/AR: removed overclaims (automatic audio download, README-as-proof, "verifies install worked"), marked ffmpeg/Whisper/gh optional, stated no full video understanding and metadata-only smoke tests, linked MIT LICENSE.
- Manifests: plugin.json and marketplace.json both 1.2.0 (candidate, not released).
Not verified: tests (must be run by ASNA), Claude Code/Codex skill discovery, real transcription, audio-only format availability per platform, grandchild-process cleanup on timeout (yt-dlp may spawn ffmpeg).

## Final verification by ASNA
- Claude review completed; 7 additional tests added. Initial re-test caught a plural-suffix regression in Arabic bait detection; corrected the optional suffix and re-ran all tests.
- Windows Python 3.13: 18/18 unit tests passed, original selftest passed, diff check passed. The earlier two live trials were caption-only; real speech transcription, host-specific video understanding, and plugin installation remain untested.
- Candidate plugin manifests both 1.2.0. Main and rollback unchanged; no release or deployment.
