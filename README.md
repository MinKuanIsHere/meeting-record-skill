# meeting-record-skill

**English** · [繁體中文](README.zh-TW.md)

An agent skill that turns meeting audio (or an existing transcript) into **traceable, timestamped Obsidian minutes**: summary, discussion topics, decisions, action items, categories and a searchable index. Transcription runs **locally on CPU** by default; audio is never uploaded unless you explicitly opt in.

Built for [Hermes Agent](https://github.com/NousResearch/hermes-agent); the scripts also work from Claude Code or any agent that can run Python.

**Live demo:** https://minkuanishere.github.io/meeting-record-skill/

## Architecture

![meeting-record pipeline: input → optional local ASR → timestamped transcript → evidence-based draft → archive → Obsidian vault → human review](assets/architecture.svg)

1. **Input**: an audio file or an existing transcript. Existing transcripts skip ASR.
2. **Local ASR**: `scripts/transcribe.py` with faster-whisper (CPU int8, VAD, segment + word timestamps). Groq cloud ASR is a separate, opt-in route that requires `--allow-upload` and explicit consent.
3. **Draft**: the agent fills `templates/minutes.md`, citing transcript timestamps for every decision and action item. Missing owners, dates or deadlines are marked as unknown, never invented.
4. **Archive**: `scripts/meeting_vault.py archive` names the note, files it into a category, links the transcript and rebuilds the indexes.
5. **Review**: notes stay `status: draft` until a human approves them. Search reads the README indexes first.

## Quick start

```bash
# 1. Local ASR environment (Python 3.11 venv via uv)
bash scripts/setup_asr.sh

# 2. Create or reuse a vault
python3 scripts/meeting_vault.py init --vault /path/to/vault

# 3. Transcribe locally
"${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv/bin/python" \
  scripts/transcribe.py /path/to/audio.m4a \
  --engine local --model small --language zh --threads 4 \
  --output-prefix /path/to/work/meeting

# 4. Draft minutes from templates/minutes.md, then archive
python3 scripts/meeting_vault.py archive --vault /path/to/vault \
  --minutes draft.md --transcript /path/to/work/meeting-transcript.md \
  --audio /path/to/audio.m4a --date 2026-12-19 \
  --title 'Weekly sync' --category '實驗室週會' --summary 'One-line summary'

# 5. Search the index
python3 scripts/meeting_vault.py search --vault /path/to/vault --query 'rag'
```

`--date` must be the real meeting date or `undated`, never a file's modified time. See `references/OUTPUT.md` for every option.

### Install as a Hermes skill

```bash
git clone https://github.com/MinKuanIsHere/meeting-record-skill.git \
  ~/.hermes/skills/productivity/meeting-record
```

Restart the agent session so the loader picks up the skill.

## Repository layout

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Full agent procedure for Hermes or compatible loaders ([繁體中文](SKILL.zh-TW.md)) |
| `scripts/transcribe.py` | Local / opt-in cloud ASR → `*-transcript.md` + `.json` |
| `scripts/meeting_vault.py` | `init`, `archive`, `rebuild-index`, `search` (stdlib only) |
| `templates/minutes.md` | Minutes structure the agent fills in |
| `references/OUTPUT.md` | Vault CLI contract |
| `examples/` | Four public samples: sources, ASR output, drafts |
| `vault-example/` | Read-only vault snapshot used by the demo site |
| `docs/` | Static demo site (GitHub Pages, no build step, no CDN) |

## Demo site

`docs/` is a static, Obsidian-style viewer: a file tree plus Markdown reader over `vault-example/`, and one page per public sample with its source, transcript and draft. It works offline (`docs/index.html`), with `python3 -m http.server 8000 --directory docs`, or on GitHub Pages (`main` branch, `/docs`).

After editing `vault-example/` or `examples/`, regenerate with `python3 scripts/build_site.py`. To build from your own vault: `python3 scripts/build_site.py --vault /absolute/path` (read-only; only home-directory paths are redacted, so review for personal data before publishing).

## Samples, data and licensing

All four samples ran `faster-whisper small` 1.2.1 (CTranslate2 4.9.4, CPU int8, 4 threads, VAD). Timings are single runs on short clips, not benchmarks. Every sample note is a `status: draft` pipeline check, not approved minutes: ASR contains errors, no speaker diarization was run, and undecided discussion is not recorded as a decision.

- **AISHELL-4** (Apache-2.0): three Mandarin meetings, first 240 s each. https://huggingface.co/datasets/AISHELL/AISHELL-4
- **WIKITONGUES** (CC BY-SA 4.0, VerifiedCactus / Wikimedia Commons): ~90 s Guiyang dialect conversation. https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga

Audio is not included in this repo. The skill code and site generator are MIT (`LICENSE`); sample Markdown/JSON derived from the corpora keep their original licenses (the WIKITONGUES derivatives stay CC BY-SA 4.0).

## Requirements

- `python3` (stdlib) for the vault tool, site builder and tests
- `uv` + Python 3.11 venv for local ASR (`setup_asr.sh`)
- `ffmpeg` only for downloading, converting or trimming audio
- Groq: only with explicit consent, `GROQ_API_KEY` and `--allow-upload`
- pyannote is **not** used; no speaker diarization is claimed

## Tests

```bash
python3 scripts/test_meeting_vault.py -v
python3 scripts/test_transcribe.py -v
python3 scripts/build_site.py --check
python3 tests/test_site.py -v
```

Unit tests run no neural inference and no cloud upload.
