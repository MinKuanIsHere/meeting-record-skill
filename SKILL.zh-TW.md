# Meeting Record（繁體中文版）

> 本文件為 `SKILL.md` 的繁體中文對照版，供人閱讀。Agent loader 只載入英文的 `SKILL.md`；兩者內容不一致時以 `SKILL.md` 為準。

將語音或既有逐字稿整理為可追溯的 Obsidian Markdown：音檔來源路徑、帶時間戳逐字稿、摘要、討論主題、決議、action items、分類與索引。ASR 與 vault 腳本不綁定特定 agent，也能由 Claude Code 執行。

會議紀錄內文以繁體中文撰寫，除非使用者要求其他語言。下文引用的缺漏標記（如「需確認」）是 vault 的固定用語，請原樣使用。

人類導覽：`README.zh-TW.md`。架構圖：`assets/architecture.zh-TW.svg`。四個公開樣本的靜態展示：`docs/index.html`。

## 流程

```mermaid
flowchart LR
    S[本地音訊 / 既有逐字稿] --> C{已有逐字稿?}
    C -- 是 --> M[以 minutes 模板整理草稿]
    C -- 否 --> A[faster-whisper<br/>本地 CPU int8]
    A --> T[時間戳 transcript.md / .json]
    T --> M
    M --> V[meeting_vault.py archive]
    V --> O[Obsidian 主文 / transcript / 分類索引]
    O --> R[Readback · 搜尋 · 人工核准]
```

Groq 雲端轉錄是需要使用者明確同意的獨立路線，**不是**自動備援。音檔與附件（PDF、PPTX、DOCX）只記錄本地路徑，內容不會讀進會議紀錄。

### `${HERMES_SKILL_DIR}` 路徑解析

- **透過 Hermes loader：** 每次載入 skill 時，`${HERMES_SKILL_DIR}` 會被替換成此 skill 的實際安裝資料夾。
- **直接使用 clone 下來的 repo：** 切換到 repo 根目錄後執行 `export HERMES_SKILL_DIR="$PWD"`。
- 不確定 loader 是否展開變數時，直接換成實際安裝資料夾；不可把範例路徑當成通用安裝路徑。

## 使用時機

- 使用者提供 mp3、m4a、wav、mp4、ogg、webm 或音訊網址，要整理會議紀錄或逐字稿。
- 使用者已有逐字稿，要摘要、分類、存入 Obsidian 或建立 action items。
- 使用者要查詢、回顧已歸檔的會議、決議或待辦。

本 skill **不擷取** PDF/PPTX/DOCX 的內容，只記錄路徑。只有使用者明確要求閱讀附件時才另用文件類 skill，且不得混入會議證據。

## 前置需求

- Vault 工具：`${HERMES_SKILL_DIR}/scripts/meeting_vault.py`，只用 Python 標準函式庫，以 `python3` 執行。
- 本地 ASR 安裝在獨立 venv：`${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv`。執行 `transcribe.py` 必須用**這個** venv 的 `python`，不可用系統 Python。
- `setup_asr.sh` 以 `uv` 建立 Python 3.11 venv 並安裝 faster-whisper。`ffmpeg` 只在下載、轉檔、裁切或分割音訊時需要。
- Claude Code 可共用同一個 venv，不依賴常駐的 Hermes 伺服器。
- 預設本機處理。Groq 需主動選用，絕不自動使用。音訊網址必須先下載，本地 ASR 不接受網址。

## 執行方式

先決定輸出 vault：使用者指定的位置優先；沒有指定時使用**當前 agent 工作目錄**。

```bash
python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" init
```

實際執行時把 `workdir` 設為使用者的當前目錄，或傳入 `--cwd <目錄>`。使用者指定 vault 時傳 `--vault <絕對路徑>`，不要再自行加上一層 `meeting-record`。`init` 會偵測上層 `.obsidian`、建立入口 README 並避免巢狀 vault。

已有文字逐字稿時略過 ASR，直接使用。

首次安裝本地 ASR：

```bash
bash "${HERMES_SKILL_DIR}/scripts/setup_asr.sh"
```

本地轉錄（第一次會下載模型；長音檔請以背景程序執行）：

```bash
"${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv/bin/python" \
  "${HERMES_SKILL_DIR}/scripts/transcribe.py" '/完整路徑/meeting.m4a' \
  --engine local --model small --language zh --threads 4 \
  --output-prefix '<工作資料夾>/meeting'
```

- `small` 是低記憶體的起點。中文、中英夾雜與專有名詞應先以真實音檔比較模型再選用。`medium` 較慢、較吃資源；8 GB 等級的設備不要預設 `large-v3`。
- 語言不明時省略 `--language`。不要把逐字稿翻譯成英文。
- `--prompt` 只放人名或術語，不可放捏造的議程。
- 輸出為 `<prefix>-transcript.md` 與 `.json`。ASR 不做決議判斷、不分類、不上傳。

只有使用者明確同意上傳**這份**音檔，且已設定 `GROQ_API_KEY` 時才可使用雲端：

```bash
python3 "${HERMES_SKILL_DIR}/scripts/transcribe.py" '<已壓縮、小於 25 MB 的音檔>' \
  --engine groq --allow-upload --language zh --output-prefix '<工作資料夾>/meeting'
```

雲端預設模型為 `whisper-large-v3`；腳本會拒絕超過 25 MB 的檔案。遇到額度或網路錯誤時停止並回報，絕不改用其他雲端服務。此版本不支援長錄音分段上傳。

## 作業步驟

1. **盤點來源。** 區分音檔、既有逐字稿、PDF/PPTX/DOCX/其他附件、網址與使用者筆記，並確認本地檔案存在。音訊為網址時只下載使用者提供的來源，並保留原網址。錄音同意與使用權由使用者負責。*完成條件：* 已指明實際處理的音訊、逐字稿位置與輸出 vault。
2. **初始化 vault。** 依「執行方式」操作。若目標已是 vault 內的 `meeting-record` 資料夾，傳 `--vault <該資料夾>`。不可覆寫既有 README。*完成條件：* 實際讀回 `README.md`，而不只是看 exit code。
3. **必要時才轉錄。** 已有逐字稿就略過；否則用本地、`small`、CPU int8、VAD、segment/word JSON。未經同意不得使用雲端 ASR。長任務用 `terminal(background=true, notify_on_complete=true)`，完成後讀取回傳的 Markdown/JSON。*完成條件：* 存在真實逐字稿，時間戳非空且由模型產生；不得自行加入場景、講者或決議。
4. **整理草稿。** 把 `templates/minutes.md` 的段落架構複製到工作檔後逐項填寫。沒有證據時寫「未提供／不清楚／需確認」，不可默默刪掉欄位。不可從 Speaker 編號推測人數、姓名或身分。若有 `obsidian-markdown` skill，依其 wikilink、properties 與 callout 寫法。
5. **逐項列出證據。** 把確定的決議、未定的提案、明確承諾、問題／阻礙分開。每項決議、重點與 action item 附逐字稿時間戳（或使用者筆記段落）。沒有 action items 就寫「未辨識出明確 action items」，不可從一般敘述捏造任務。負責人／期限不明時標「未指派」／「未提供，需確認」，不可改寫成「團隊處理，下週完成」。
6. **分類與命名。** 優先順序：使用者明確指定的分類 → 同系列先前會議的分類 → 依內容從既有類型建議（如實驗室週會、論文紀錄、公司記錄）。週會中談到碩論時，只加 `碩論` 標籤，不另存一份。信心不足用「待分類」；不要大量新增分類，可能新增的分類須在草稿與回報中標明。*完成條件：* 標題為簡短安全的中文或英文主題，日期為真實會議日期（`--date YYYY-MM-DD`）或明示 `--date undated`；絕不使用匯入日或檔案修改時間。
7. **歸檔並由工具建立索引。** 完整參數見 `references/OUTPUT.md`。核心命令：

```bash
python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" archive \
  --vault '<vault>' --minutes '<草稿.md>' \
  --transcript '<逐字稿.md>' --audio '<原音檔>' \
  --attachment '<只記錄路徑的附件.pdf>' --date YYYY-MM-DD \
  --title '主題' --category '分類' --summary '索引用摘要' \
  --tags '主題標籤' --unresolved '需要使用者補充的項目' --slug '短中文主題'
```

`--attachment` 與 `--unresolved` 可重複使用。`--audio` 必須指向實際存在的本地檔案；網址記在內文，下載過的則記錄實際檔案路徑。沒有音訊時不要假造佔位檔，工具會自動標示缺漏。*完成條件：* 實際讀回主文、逐字稿，以及總 README 與分類 README。

8. **回報。** 列出存放路徑、分類、決議數、待辦數與索引狀況，再用簡短清單列出待補資料（人名、日期、期限）與音訊品質限制。

## 搜尋與索引維護

- 搜尋歷史時先讀 vault 與相關分類的 `README.md` 索引，再開啟符合的紀錄；不要逐一掃描所有逐字稿。`python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" search --vault '<vault>' --query 'rag'` 可搜尋索引欄位。
- `search` 只查 title/category/tags/summary，不是逐字稿全文或語意搜尋。查特定發言或決議時，另外搜尋紀錄正文，且不可宣稱搜到即代表結果完整。
- 使用者手動修改 metadata、移動或刪除紀錄或分類後，執行 `rebuild-index`。自動索引區塊內的修改會在重建時被覆寫，區塊外的文字會保留。未結待辦數以各篇紀錄中未勾選的核取方塊為準。
- 只有經過人工審核後，才可把 `status: draft` 改為 `approved`（之後重建索引）。不可在產生初稿時自行核准。

## 驗證

```bash
python3 "${HERMES_SKILL_DIR}/scripts/test_meeting_vault.py" -v
python3 "${HERMES_SKILL_DIR}/scripts/test_transcribe.py" -v
```

- 每項決議與 action item 都有證據或明確的缺漏標記；不可用假資料填補。
- 沒有執行講者分離就不聲稱有；未執行 pyannote 時保留原始時間戳文字。
- 音檔與 PDF/PPTX/DOCX 只被引用：不修改、不搬移、不複製。
- 新增或修改的會議出現在總 README 與分類 README，主文與逐字稿的 wikilink 能互相連結，來源路徑可追溯。
- 遇到檔案重複或命令非零退出時停止，不回報完成。即使 metadata 看似正確，仍要讀取已儲存的檔案確認位置與內容。

## 常見陷阱

- 本地 ASR 需要 3.11 venv，否則 `transcribe.py` 會回報 ImportError。不要對 PEP 668 系統 Python 強制 `pip install`。
- faster-whisper 第一次使用時會從 Hugging Face 下載模型；下載完成不等於轉錄完成，讀到 segment 才算完成。中文結果可能簡繁混雜或有錯字，以原始語音為準。
- 長音檔的自動切片與續傳尚未實作。請以背景執行並定期查看；失敗或逾時後不要盲目重跑整場。超過 25 MB 的 Groq 檔案，優先改用本地 ASR，或經確認後手動分割。
- 未內建 pyannote：它需要較重的安裝、接受 Hugging Face 模型條款並下載。匿名 Speaker 不等於真實姓名。
- `archive` 拒絕覆寫不等於去重。會議已存在時先讀舊紀錄，再決定是否補修；不可為了繞過拒絕而建立重複檔案。
- 各 agent 的 loader 路徑不同。Hermes 使用 `~/.hermes/skills/productivity/meeting-record/`；Claude Code 可共用相同腳本與 ASR venv。修改 skill 後須重開 session。過去逐字稿的耗時不能作為長錄音的效能基準。

## 資料與模型

| 項目 | 本專案用途 | 邊界 |
| --- | --- | --- |
| AISHELL-4（Hugging Face AISHELL/AISHELL-4） | 三場中文會議各取前 240 秒；真實 ASR 產物 | 音檔不在 repo；TextGrid 僅供參考，不是講者分離結果 |
| WIKITONGUES（Wikimedia Commons） | 貴陽話／西南官話生活對話 89.997 秒 | 不是正式會議，不代表一般國語／繁中 ASR 品質 |
| faster-whisper v1.2.1 + CTranslate2 v4.9.4 | 本地 Whisper small、CPU int8、VAD、segment/word 時間戳 | 模型需另外下載；短樣本單次耗時，不是 medium/large-v3 基準 |
| ffmpeg | 裁切、轉單聲道、16 kHz WAV 或 OGG Opus | 只用於音訊前處理，vault 工具不需要 |
| Obsidian Markdown | 草稿、wikilink、分類索引 | 靜態 HTML 只是展示，不會核准或同步草稿 |
| Groq whisper-large-v3（選用） | 經同意並設定 API key 才可用的雲端引擎 | repo 範例未使用，未上傳任何音訊 |

來源、音訊大小、耗時與下載／裁切命令見 `examples/README.md`。語料授權歸原所有人；本 repo 的 MIT 授權只涵蓋 skill 與網站工具。

## 公開範例與網站

- `docs/index.html`：專案概覽與五步驟工具／產出，下方是仿 Obsidian 的檔案樹與 Markdown 閱讀器，由 `scripts/build_site.py` 從 `vault-example/` 與 `examples/` 產生。
- `vault-example/`：唯讀公開快照（兩份 README、四份草稿、四份逐字稿）；沒有 `.obsidian/` 或音檔，不會回寫。
- `docs/vault-docs/<vault 路徑>.html`：每篇紀錄的靜態 HTML，可在停用 JavaScript 或 `file://` 下閱讀；`.html` 是輸出格式，不是改名。
- `docs/meetings/<sample-id>.html`：每組樣本一頁，含說明、來源、草稿與 ASR 逐字稿；AISHELL-4 頁面另有 TextGrid 參照。
- `examples/<id>/`：`minutes.md`、`transcript.md/.json`，以及可取得的 `reference-textgrid.md`；不含音檔。
- 檢視器使用本地 `docs/assets/explorer.js`（無 CDN）；停用 JavaScript 時仍可透過 `vault-docs/` 閱讀。
- 修改 manifest 或 Markdown 後執行 `python3 scripts/build_site.py`；`--check` 檢查輸出是否為最新。自訂 `--vault` 為唯讀。公開私人 vault 前須取得同意並清理敏感資料：sanitizer 只遮蔽家目錄路徑，不會移除個資。
- `tests/test_site.py` 涵蓋合成 Markdown、公開樣本 JSON 與快照、alias、計數、資源網址與所有產生的頁面，不執行模型推論。
- WIKITONGUES 素材為 CC BY-SA 4.0；衍生頁面保留相同方式分享與署名，不屬於 MIT。
