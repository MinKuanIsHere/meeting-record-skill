# meeting-record-skill

An agent skill that turns meeting audio (or an existing transcript) into **traceable, timestamped Obsidian minutes**: summary, discussion topics, decisions, action items, categories and a searchable index. Transcription runs **locally on CPU** by default; audio is never uploaded unless you explicitly opt in.

> 將會議錄音或既有逐字稿整理成**可追溯、帶時間戳**的 Obsidian 會議紀錄：摘要、討論主題、決議、待辦、分類與可搜尋索引。預設以**本機 CPU** 轉錄，除非明確同意，否則不上傳音訊。

Built for [Hermes Agent](https://github.com/NousResearch/hermes-agent); the scripts also work from Claude Code or any agent that can run Python.
主要為 Hermes Agent 設計，腳本同樣可由 Claude Code 或其他能執行 Python 的 agent 使用。

**Live demo · 線上展示：** https://minkuanishere.github.io/meeting-record-skill/

## Architecture · 架構流程

![meeting-record pipeline: input → optional local ASR → timestamped transcript → evidence-based draft → archive → Obsidian vault → human review](assets/architecture.svg)

1. **Input** — an audio file or an existing transcript. Existing transcripts skip ASR.
   輸入音檔或既有逐字稿；已有逐字稿就不重新轉錄。
2. **Local ASR** — `scripts/transcribe.py` with faster-whisper (CPU int8, VAD, segment + word timestamps). Groq cloud ASR is a separate, opt-in route that requires `--allow-upload` and explicit consent.
   本地 faster-whisper 轉錄；Groq 雲端是需明確同意的獨立選項，不是自動備援。
3. **Draft** — the agent fills `templates/minutes.md`, citing transcript timestamps for every decision and action item. Missing owners, dates or deadlines are marked as unknown, never invented.
   依模板整理草稿，每項決議與待辦附時間戳；缺漏標示「需確認」，不捏造。
4. **Archive** — `scripts/meeting_vault.py archive` names the note, files it into a category, links the transcript and rebuilds the indexes.
   歸檔工具負責命名、分類、連結逐字稿並重建索引。
5. **Review** — notes stay `status: draft` until a human approves them. Search reads the README indexes first.
   紀錄維持草稿狀態，人工確認後才改為 approved。

## Quick start · 快速開始

```bash
# 1. Local ASR environment (Python 3.11 venv via uv) · 建立本地 ASR 環境
bash scripts/setup_asr.sh

# 2. Create or reuse a vault · 建立或沿用 vault
python3 scripts/meeting_vault.py init --vault /path/to/vault

# 3. Transcribe locally · 本地轉錄
"${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv/bin/python" \
  scripts/transcribe.py /path/to/audio.m4a \
  --engine local --model small --language zh --threads 4 \
  --output-prefix /path/to/work/meeting

# 4. Draft minutes from templates/minutes.md, then archive · 整理草稿後歸檔
python3 scripts/meeting_vault.py archive --vault /path/to/vault \
  --minutes draft.md --transcript /path/to/work/meeting-transcript.md \
  --audio /path/to/audio.m4a --date 2026-12-19 \
  --title 'Weekly sync' --category '實驗室週會' --summary 'One-line summary'

# 5. Search the index · 搜尋索引
python3 scripts/meeting_vault.py search --vault /path/to/vault --query 'rag'
```

`--date` must be the real meeting date or `undated`, never a file's modified time. See `references/OUTPUT.md` for every option.
`--date` 必須是真實會議日期或 `undated`，不可用檔案修改時間代替。完整參數見 `references/OUTPUT.md`。

### Install as a Hermes skill · 安裝為 Hermes skill

```bash
git clone https://github.com/MinKuanIsHere/meeting-record-skill.git \
  ~/.hermes/skills/productivity/meeting-record
```

Restart the agent session so the loader picks up the skill. 重新開啟 session 讓 loader 載入。

## Repository layout · 目錄結構

| Path | Purpose · 用途 |
| --- | --- |
| `SKILL.md` | Full agent procedure for Hermes or compatible loaders · 給 agent 的完整作業流程 |
| `scripts/transcribe.py` | Local / opt-in cloud ASR → `*-transcript.md` + `.json` · 轉錄 |
| `scripts/meeting_vault.py` | `init`, `archive`, `rebuild-index`, `search` (stdlib only) · vault 工具 |
| `templates/minutes.md` | Minutes structure the agent fills in · 會議紀錄模板 |
| `references/OUTPUT.md` | Vault CLI contract · 歸檔 CLI 規格 |
| `examples/` | Four public samples: sources, ASR output, drafts · 四組公開樣本 |
| `vault-example/` | Read-only vault snapshot used by the demo site · 展示用 vault 快照 |
| `docs/` | Static demo site (GitHub Pages, no build step, no CDN) · 靜態展示網站 |

## Demo site · 展示網站

`docs/` is a static, Obsidian-style viewer: a file tree plus Markdown reader over `vault-example/`, and one page per public sample with its source, transcript and draft. It works offline (`docs/index.html`), with `python3 -m http.server 8000 --directory docs`, or on GitHub Pages (`main` branch, `/docs`).

After editing `vault-example/` or `examples/`, regenerate with `python3 scripts/build_site.py`. To build from your own vault: `python3 scripts/build_site.py --vault /absolute/path` (read-only; only home-directory paths are redacted, so review for personal data before publishing).

> `docs/` 是仿 Obsidian 的靜態檢視器，可離線開啟或部署到 GitHub Pages。修改範例後以 `build_site.py` 重新產生；用私人 vault 產生網站前，請自行檢查個資，工具只會遮蔽家目錄路徑。

## Samples, data and licensing · 樣本與授權

All four samples ran `faster-whisper small` 1.2.1 (CTranslate2 4.9.4, CPU int8, 4 threads, VAD). Timings are single runs on short clips, not benchmarks. Every sample note is a `status: draft` pipeline check, not approved minutes: ASR contains errors, no speaker diarization was run, and undecided discussion is not recorded as a decision.

- **AISHELL-4** (Apache-2.0) — three Mandarin meetings, first 240 s each: https://huggingface.co/datasets/AISHELL/AISHELL-4
- **WIKITONGUES** (CC BY-SA 4.0, VerifiedCactus / Wikimedia Commons) — ~90 s Guiyang dialect conversation: https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga

Audio is not included in this repo. The skill code and site generator are MIT (`LICENSE`); sample Markdown/JSON derived from the corpora keep their original licenses (the WIKITONGUES derivatives stay CC BY-SA 4.0).

> 四組樣本皆為流程驗證草稿，非正式會議紀錄；未執行講者分離。音檔不包含在 repo 中。程式碼採 MIT；樣本衍生內容沿用原始語料授權（WIKITONGUES 為 CC BY-SA 4.0）。

## Requirements · 環境需求

- `python3` (stdlib) for the vault tool, site builder and tests · vault、網站與測試只需標準函式庫
- `uv` + Python 3.11 venv for local ASR (`setup_asr.sh`) · 本地 ASR
- `ffmpeg` only for downloading, converting or trimming audio · 只在音訊前處理時需要
- Groq: only with explicit consent, `GROQ_API_KEY` and `--allow-upload` · 雲端僅在明確同意時使用
- pyannote is **not** used; no speaker diarization is claimed · 未使用 pyannote，不宣稱講者分離

## Tests · 測試

```bash
python3 scripts/test_meeting_vault.py -v
python3 scripts/test_transcribe.py -v
python3 scripts/build_site.py --check
python3 tests/test_site.py -v
```

Unit tests run no neural inference and no cloud upload. 單元測試不執行模型推論，也不上傳。
