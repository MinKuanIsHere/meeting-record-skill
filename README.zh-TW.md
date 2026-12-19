# meeting-record-skill

[English](README.md) · **繁體中文**

將會議錄音或既有逐字稿整理成**可追溯、帶時間戳**的 Obsidian 會議紀錄：摘要、討論主題、決議、待辦、分類與可搜尋索引。預設以**本機 CPU** 轉錄，除非你明確同意，否則不會上傳音訊。

主要為 [Hermes Agent](https://github.com/NousResearch/hermes-agent) 設計；腳本同樣可由 Claude Code 或其他能執行 Python 的 agent 使用。

**線上展示：** https://minkuanishere.github.io/meeting-record-skill/

## 架構流程

![meeting-record 流程：輸入 → 本地轉錄（可略過）→ 帶時間戳逐字稿 → 依證據整理草稿 → 歸檔 → Obsidian vault → 人工審核](assets/architecture.zh-TW.svg)

1. **輸入**：音檔或既有逐字稿。已有逐字稿就略過轉錄。
2. **本地轉錄**：`scripts/transcribe.py` 使用 faster-whisper（CPU int8、VAD、段落與逐字時間戳）。Groq 雲端是獨立選項，必須加 `--allow-upload` 並取得明確同意，不是自動備援。
3. **整理草稿**：agent 依 `templates/minutes.md` 填寫，每項決議與待辦都附逐字稿時間戳。負責人、日期、期限不明時標示待確認，不捏造。
4. **歸檔**：`scripts/meeting_vault.py archive` 負責命名、歸入分類、連結逐字稿並重建索引。
5. **審核**：紀錄維持 `status: draft`，經人工確認後才改為 approved。搜尋時先讀 README 索引。

## 快速開始

```bash
# 1. 建立本地 ASR 環境（透過 uv 建立 Python 3.11 venv）
bash scripts/setup_asr.sh

# 2. 建立或沿用 vault
python3 scripts/meeting_vault.py init --vault /path/to/vault

# 3. 本地轉錄
"${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv/bin/python" \
  scripts/transcribe.py /path/to/audio.m4a \
  --engine local --model small --language zh --threads 4 \
  --output-prefix /path/to/work/meeting

# 4. 依 templates/minutes.md 整理草稿後歸檔
python3 scripts/meeting_vault.py archive --vault /path/to/vault \
  --minutes draft.md --transcript /path/to/work/meeting-transcript.md \
  --audio /path/to/audio.m4a --date 2026-12-19 \
  --title '週會' --category '實驗室週會' --summary '一句話摘要'

# 5. 搜尋索引
python3 scripts/meeting_vault.py search --vault /path/to/vault --query 'rag'
```

`--date` 必須是真實會議日期或 `undated`，不可用檔案修改時間代替。完整參數見 `references/OUTPUT.md`。

### 安裝為 Hermes skill

```bash
git clone https://github.com/MinKuanIsHere/meeting-record-skill.git \
  ~/.hermes/skills/productivity/meeting-record
```

重新開啟 agent session，讓 loader 載入此 skill。

## 目錄結構

| 路徑 | 用途 |
| --- | --- |
| `SKILL.md` | 給 Hermes 或相容 loader 的完整作業流程（[繁體中文版](SKILL.zh-TW.md)） |
| `scripts/transcribe.py` | 本地／需同意的雲端轉錄 → `*-transcript.md` + `.json` |
| `scripts/meeting_vault.py` | `init`、`archive`、`rebuild-index`、`search`（僅用標準函式庫） |
| `templates/minutes.md` | agent 填寫的會議紀錄模板 |
| `references/OUTPUT.md` | vault CLI 規格 |
| `examples/` | 四組公開樣本：來源、ASR 輸出、草稿 |
| `vault-example/` | 展示網站使用的唯讀 vault 快照 |
| `docs/` | 靜態展示網站（GitHub Pages，免建置、無 CDN） |

## 展示網站

`docs/` 是仿 Obsidian 的靜態檢視器：左側檔案樹、右側 Markdown 閱讀器，內容來自 `vault-example/`；每組公開樣本另有一頁，包含來源、逐字稿與草稿。可直接離線開啟 `docs/index.html`、用 `python3 -m http.server 8000 --directory docs` 預覽，或部署到 GitHub Pages（`main` 分支、`/docs`）。

修改 `vault-example/` 或 `examples/` 後，執行 `python3 scripts/build_site.py` 重新產生。要用自己的 vault 產生網站：`python3 scripts/build_site.py --vault /absolute/path`（唯讀；工具只會遮蔽家目錄路徑，公開前請自行檢查個資）。

## 樣本、資料與授權

四組樣本皆使用 `faster-whisper small` 1.2.1（CTranslate2 4.9.4、CPU int8、4 threads、VAD）。耗時為短音訊的單次執行結果，不是效能基準。所有樣本紀錄都是 `status: draft` 的流程驗證，不是正式會議紀錄：ASR 有錯字、未執行講者分離，未定案的討論也不記為決議。

- **AISHELL-4**（Apache-2.0）：三場中文會議，各取前 240 秒。https://huggingface.co/datasets/AISHELL/AISHELL-4
- **WIKITONGUES**（CC BY-SA 4.0，VerifiedCactus / Wikimedia Commons）：約 90 秒貴陽話生活對話。https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga

音檔不包含在 repo 中。skill 程式與網站產生器採 MIT（`LICENSE`）；樣本衍生的 Markdown/JSON 沿用原始語料授權（WIKITONGUES 衍生內容維持 CC BY-SA 4.0）。

## 環境需求

- `python3`（標準函式庫）：vault 工具、網站產生器與測試
- `uv` + Python 3.11 venv：本地 ASR（`setup_asr.sh`）
- `ffmpeg`：只在下載、轉檔或裁切音訊時需要
- Groq：僅在明確同意、設定 `GROQ_API_KEY` 並加 `--allow-upload` 時使用
- **未**使用 pyannote，不宣稱有講者分離

## 測試

```bash
python3 scripts/test_meeting_vault.py -v
python3 scripts/test_transcribe.py -v
python3 scripts/build_site.py --check
python3 tests/test_site.py -v
```

單元測試不執行模型推論，也不上傳任何資料。
