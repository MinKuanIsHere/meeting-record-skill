---
name: meeting-record
description: Transcribe meeting audio (or use an existing transcript) into traceable, timestamped Obsidian minutes with decisions, action items, categories and a searchable index. Use for 會議紀錄、逐字稿、會議摘要、action items, or searching archived meetings.
version: 0.2.0
author: MinKuanIsHere, Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Meetings, Transcription, Obsidian, Markdown, Action-Items]
    related_skills: []
---

# Meeting Record

Turn audio or an existing transcript into traceable Obsidian Markdown: audio source path, timestamped transcript, summary, discussion topics, decisions, action items, category and index. The ASR and vault scripts are agent-agnostic and also run from Claude Code.

> 將語音或既有逐字稿整理為可追溯的 Obsidian Markdown：音檔路徑、帶時間戳逐字稿、摘要、討論主題、決議、待辦、分類與索引。**會議紀錄內文以繁體中文撰寫**，除非使用者另有要求。

Human overview: `README.md`. Architecture diagram: `assets/architecture.svg`. Static demo of four public samples: `docs/index.html`.

## Pipeline · 流程

```mermaid
flowchart LR
    S[Audio / existing transcript] --> C{Transcript exists?}
    C -- yes --> M[Draft from minutes template]
    C -- no --> A[faster-whisper<br/>local CPU int8]
    A --> T[Timestamped transcript .md / .json]
    T --> M
    M --> V[meeting_vault.py archive]
    V --> O[Obsidian note / transcript / category index]
    O --> R[Readback · search · human approval]
```

Groq cloud ASR is a separate route that needs explicit user consent; it is **not** an automatic fallback. Audio and attachments (PDF, PPTX, DOCX) are recorded by local path only; their content is never read into the minutes.

### Resolving `${HERMES_SKILL_DIR}` · 路徑解析

- **Via the Hermes loader:** `${HERMES_SKILL_DIR}` is replaced with this skill's installed folder each time the skill loads.
- **From a plain clone:** `cd` to the repo root and run `export HERMES_SKILL_DIR="$PWD"`.
- If unsure whether the loader expanded it, substitute the real installed folder. Never assume an example path is the universal install path.

## When to Use · 使用時機

- The user provides mp3, m4a, wav, mp4, ogg, webm or an audio URL and wants minutes or a transcript. 使用者提供音檔，要整理會議紀錄／逐字稿。
- The user already has a transcript and wants a summary, categorisation, Obsidian archiving or action items. 已有逐字稿，要摘要、分類、歸檔或列出待辦。
- The user asks to look up past meetings, decisions or to-dos. 查詢、回顧已歸檔的會議／決議／待辦。

This skill does **not** extract content from PDF/PPTX/DOCX; it only records their paths. Use a document skill only if the user explicitly asks to read an attachment, and keep that separate from the meeting evidence.

## Prerequisites · 前置需求

- Vault tool: `${HERMES_SKILL_DIR}/scripts/meeting_vault.py`, Python stdlib only; run with `python3`.
- Local ASR lives in its own venv at `${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv`. Run `transcribe.py` with **that** venv's `python`, not the system Python.
- `setup_asr.sh` uses `uv` to create a Python 3.11 venv and install faster-whisper. `ffmpeg` is only needed to download, convert, trim or split audio.
- Claude Code can reuse the same venv; nothing is tied to a running Hermes server.
- Local processing is the default. Groq is opt-in and never used automatically. An audio URL must be downloaded first; local ASR does not accept URLs.

## How to Run · 執行方式

Pick the output vault: the user's stated location first; otherwise the **current agent working directory**.

```bash
python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" init
```

When running it, set `workdir` to the user's current directory or pass `--cwd <dir>`. If the user names a vault, pass `--vault <absolute path>` and do not append another `meeting-record`. `init` detects a parent `.obsidian`, creates the entry README and avoids nested vaults.

If a text transcript already exists, skip ASR and use it.

First-time local ASR setup:

```bash
bash "${HERMES_SKILL_DIR}/scripts/setup_asr.sh"
```

Local transcription (the first run downloads the model; run long audio as a background process):

```bash
"${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv/bin/python" \
  "${HERMES_SKILL_DIR}/scripts/transcribe.py" '/abs/path/meeting.m4a' \
  --engine local --model small --language zh --threads 4 \
  --output-prefix '<work dir>/meeting'
```

- `small` is the low-memory starting point. Compare models on real audio before choosing one for Mandarin, code-switching or proper nouns. `medium` is slower and heavier; do not default to `large-v3` on ~8 GB machines.
- If the language is unclear, omit `--language`. Never translate the transcript into English.
- `--prompt` is only for names and terms, never an invented agenda.
- Output: `<prefix>-transcript.md` and `.json`. ASR does not decide anything, categorise or upload.

Cloud ASR only when the user explicitly consents to uploading **this** audio and `GROQ_API_KEY` is set:

```bash
python3 "${HERMES_SKILL_DIR}/scripts/transcribe.py" '<compressed audio under 25 MB>' \
  --engine groq --allow-upload --language zh --output-prefix '<work dir>/meeting'
```

Default cloud model is `whisper-large-v3`; the script rejects files over 25 MB. On quota or network errors, stop and report. Never switch to another cloud service. Chunked long-audio upload is not supported in this version.

## Procedure · 作業步驟

1. **Inventory sources.** Separate audio, existing transcripts, PDF/PPTX/DOCX/other attachments, URLs and user notes. Verify local files exist. For an audio URL, download only what the user provided and keep the original URL as the source. The user is responsible for recording consent and usage rights. *Done when:* the audio, any transcript, and the output vault are named. 確認實際處理的音檔、逐字稿與輸出 vault。
2. **Initialise the vault** as in How to Run. If the target is already a `meeting-record` folder inside a vault, pass `--vault <that folder>`. Never overwrite an existing README. *Done when:* you have read back `README.md`, not just checked the exit code.
3. **Transcribe only if needed.** Skip when a transcript exists; otherwise local, `small`, CPU int8, VAD, segment/word JSON. No cloud ASR without consent. Run long jobs with `terminal(background=true, notify_on_complete=true)` and read the returned Markdown/JSON. *Done when:* a real transcript exists with non-empty, model-produced timestamps. Do not add scenes, speakers or decisions.
4. **Draft the minutes.** Copy the section structure of `templates/minutes.md` into a work file and fill it in. Where evidence is missing, write 「未提供／不清楚／需確認」 instead of silently dropping the field. Never infer headcount, names or roles from Speaker numbers. If an `obsidian-markdown` skill is available, follow its wikilink, property and callout conventions.
5. **Keep evidence itemised.** Separate confirmed decisions, open proposals, explicit commitments and problems/blockers. Cite a transcript timestamp (or the user's note section) for each decision, key point and action item. With no action items, write 「未辨識出明確 action items」; do not turn narrative into tasks. Unknown owner/deadline → 「未指派」/「未提供，需確認」; never rewrite as "the team, next week".
6. **Categorise and name.** Priority: the user's explicit category → the category used by earlier meetings in the same series → a content-based suggestion from existing types (e.g. 實驗室週會, 論文紀錄, 公司記錄). If a weekly meeting discusses the thesis, add a `碩論` tag rather than filing a second copy. Low confidence → 「待分類」; do not proliferate categories, and flag any new category in the draft and the report. *Done when:* the title is a short, safe Chinese or English topic and the date is the real meeting date via `--date YYYY-MM-DD`, or explicitly `--date undated`. Never use the import date or file mtime.
7. **Archive and let the tool index.** All options: `references/OUTPUT.md`. Core command:

```bash
python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" archive \
  --vault '<vault>' --minutes '<draft.md>' \
  --transcript '<transcript.md>' --audio '<original audio>' \
  --attachment '<path-only attachment.pdf>' --date YYYY-MM-DD \
  --title '主題' --category '分類' --summary '索引用摘要' \
  --tags '主題標籤' --unresolved '需要使用者補充的項目' --slug '短中文主題'
```

`--attachment` and `--unresolved` can repeat. `--audio` must be a real local file; record a URL in the body, or the downloaded file's path. With no audio, do not fake a placeholder; the tool records the gap. *Done when:* you have read back the note, the transcript, and both the root and category README.

8. **Report.** Give the saved path, category, number of decisions and action items and index status, then a short list of what the user must fill in (names, dates, deadlines) and any audio-quality limits. 回報存放路徑、分類、決議數、待辦數，並列出待補資料。

## Search and Index Maintenance · 搜尋與索引維護

- To search history, read the vault and category `README.md` indexes first, then open matching notes. Do not scan every transcript. `python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" search --vault '<vault>' --query 'rag'` searches the index fields.
- `search` covers title/category/tags/summary only, not transcript full text or semantic search. For specific quotes or decisions, also grep the note bodies, and do not claim a hit means the result set is complete.
- After the user edits metadata, moves or deletes notes or categories, run `rebuild-index`. Edits inside the automated index block are overwritten on rebuild; text outside it is kept. Open-action counts come from the unchecked boxes in each note.
- Only after human review may `status: draft` become `approved` (then rebuild the index). Never self-approve a fresh draft. 未經人工確認不得自行改為 approved。

## Verification · 驗證

```bash
python3 "${HERMES_SKILL_DIR}/scripts/test_meeting_vault.py" -v
python3 "${HERMES_SKILL_DIR}/scripts/test_transcribe.py" -v
```

- Every decision and action item has evidence or an explicit gap marker; never fill gaps with made-up data.
- No speaker diarization is claimed unless it ran; without pyannote, keep the raw timestamped text.
- Audio and PDF/PPTX/DOCX files are only referenced: never modified, moved or copied.
- New or edited meetings appear in the root and category README, wikilinks between note and transcript resolve, and source paths are traceable.
- On a duplicate file or a non-zero exit, stop; do not report success. Even when metadata looks right, read the saved files to confirm location and content.

## Pitfalls · 常見陷阱

- Local ASR needs the 3.11 venv; otherwise `transcribe.py` reports an ImportError. Do not force `pip install` into a PEP 668 system Python.
- faster-whisper downloads its model from Hugging Face on first use; a finished download is not a finished transcription. Only reading segments confirms completion. Mandarin output may mix Simplified/Traditional characters and contain typos; the audio is the source of truth. 中文結果可能簡繁混雜或有錯字，以原始語音為準。
- Automatic chunking/resume for long audio is not implemented. Run in the background and poll; do not blindly rerun a whole meeting after a failure or timeout. For Groq files over 25 MB, prefer local ASR or a confirmed manual split.
- pyannote is not bundled: it needs a heavier install, Hugging Face model terms and a download. Anonymous speakers are not real names.
- `archive` refusing to overwrite is not deduplication. If the meeting already exists, read the old note and decide whether to amend it; never work around the refusal by creating duplicates.
- Loader paths differ per agent. Hermes uses `~/.hermes/skills/productivity/meeting-record/`; Claude Code can reuse the same scripts and ASR venv. Restart the session after editing the skill. Past transcript timings are not a benchmark for long recordings.

## Data and Models · 資料與模型

| Item | Use in this project | Limits |
| --- | --- | --- |
| AISHELL-4 (Hugging Face AISHELL/AISHELL-4) | First 240 s of three Mandarin meetings; real ASR output | Audio not in repo; TextGrid is reference only, not diarization output |
| WIKITONGUES (Wikimedia Commons) | 89.997 s of Guiyang dialect / Southwestern Mandarin conversation | Not a formal meeting; no quality claim for standard Mandarin / zh-TW |
| faster-whisper v1.2.1 + CTranslate2 v4.9.4 | Local Whisper small, CPU int8, VAD, segment/word timestamps | Models download separately; single-run timings on short clips, not medium/large-v3 benchmarks |
| ffmpeg | Trim, downmix to mono, 16 kHz WAV or OGG Opus | Only for audio preprocessing, not needed by the vault tool |
| Obsidian Markdown | Drafts, wikilinks, category indexes | The static HTML is a showcase; it neither approves nor syncs drafts |
| Groq whisper-large-v3 (optional) | Cloud engine, only with consent + API key | Not used for the repo samples; no audio was uploaded |

Sources, clip sizes, timings and download/trim commands: `examples/README.md`. Corpus licenses stay with their owners; this repo's MIT license covers only the skill and site tooling.

## Published Examples and Site · 公開範例與網站

- `docs/index.html`: project overview and five-step tools/outputs, followed by an Obsidian-style file tree + Markdown reader, generated by `scripts/build_site.py` from `vault-example/` and `examples/`.
- `vault-example/`: read-only public snapshot (two READMEs, four drafts, four transcripts); no `.obsidian/` or audio, never written back.
- `docs/vault-docs/<vault path>.html`: per-note static HTML for no-JS / `file://` viewing; `.html` is the output type, not a renamed note.
- `docs/meetings/<sample-id>.html`: one page per sample with description, source, draft and ASR transcript; AISHELL-4 pages also show the TextGrid reference.
- `examples/<id>/`: `minutes.md`, `transcript.md/.json`, and `reference-textgrid.md` where available; no audio.
- The viewer uses local `docs/assets/explorer.js` (no CDN); `vault-docs/` still works without JavaScript.
- After editing the manifest or Markdown, run `python3 scripts/build_site.py`; `--check` verifies the output is fresh. A custom `--vault` is read-only. Before publishing a private vault, get permission and clean sensitive data: the sanitizer only redacts home-directory paths, it does not remove PII.
- `tests/test_site.py` covers synthetic Markdown, the public sample JSON and snapshot, aliases, counters, resource URLs and every generated page, without neural inference.
- WIKITONGUES material is CC BY-SA 4.0; derived pages keep share-alike and attribution, and are not MIT.
