---
name: meeting-record
description: Transcribe meeting audio (or use an existing transcript) into traceable, timestamped Obsidian minutes with decisions, action items, categories and a searchable index. Use for 會議紀錄、逐字稿、會議摘要、action items, or searching archived meetings.
version: 0.2.0
author: User, Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Meetings, Transcription, Obsidian, Markdown, Action-Items]
    related_skills: []
---

# Meeting Record

將語音或既有逐字稿整理為可追溯的 Obsidian Markdown：語音路徑、帶時間戳逐字稿、摘要、討論主題、決議、action items、分類與索引。共享的 ASR 和 vault 工具也能由 Claude Code 執行。

本 repo 的人類快速導覽是 `README.md`。已生成的四個公開樣本靜態網站位於 `docs/index.html`，開啟不需要任何前端伺服器或外部 CDN；也可部署為 GitHub Pages。

## Pipeline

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

雲端 Groq 是由使用者明確同意的獨立路線，並非 diagram 上的自動備援。Audio / PDF 等附件只保存本地來源路徑，不放入 Markdown 內文分析。

### Interpreter Resolution

- **透過 Hermes loader 使用（本機現況）：** 本文件的 `${HERMES_SKILL_DIR}` 會由 loader 替換成該 agent 的實際 skill 資料夾。此類命令會在每次載入時展開，而不是公開文件寫死的 home 路徑。
- **直接在任一個 GitHub clone 的人工作業環境：** 先切換到 repo root，執行 `export HERMES_SKILL_DIR="$PWD"`，讓下方所有 `${HERMES_SKILL_DIR}/scripts/...` 解析到本 repo 的 `scripts/`。
- 不確定 loader 是否會展開變數時，將 `${HERMES_SKILL_DIR}` 直接換成目前已安裝 skill 的實際 folder；不可擅自把範例路徑當成通用安裝路徑。

## When to Use

- 使用者提供 mp3、m4a、wav、mp4、ogg、webm 或音訊 URL，要整理會議紀錄／逐字稿。
- 使用者已有逐字稿，要摘要、分類、存到 Obsidian，或建立行動項目。
- 使用者詢問、搜尋、回顧已歸檔的會議／待辦／決議。

只有需要另外讀取文件內容時才使用文件 PDF、DOCX、PPTX 等 skill；本流程**不擷取 PDF/PPTX/DOCX 的內容**，只在紀錄中保存來源。若使用者明確要求逐篇閱讀附件，另行取得同意，不將其混入本流程證據。

## Prerequisites

- Vault 工具與腳本位於 `${HERMES_SKILL_DIR}/scripts/meeting_vault.py`，Python 標準函式庫即可，通常在 WSL/Linux 用 `python3` 執行。
- 本地 ASR 已獨立安裝於 `${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv`；須用此 venv 的 `python` 執行 `transcribe.py`，不可用系統 Python 3.14 臨時代替。
- `setup_asr.sh` 用 `uv` 建立 Python 3.11 環境並安裝 faster-whisper。ffmpeg 只有在下載／壓縮／分割音檔時需要；更快取得高速音訊時先使用 ffmpeg。
- Claude Code 若使用的系統 Python 缺套件，仍可用這個共用 venv；腳本不是綁定在 Hermes 常駐伺服器。
- 只在本機處理音訊為預設；Groq 是可選備援，並不會自動使用。語音 URL 需先取得音訊，不能將 URL 當檔案交給本地 ASR。

## How to Run

先計畫輸出 vault：使用者指定位置優先；沒有指定時**當前 agent 工作目錄**。

```bash
python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" init
```

上述裸指令實際執行時加 `workdir` 指向使用者的當前工作目錄，或傳 `--cwd <目前工作目錄>`。使用者給定 vault 時使用 `--vault <完整路徑>`，不要自己拼接重複的 `meeting-record`。這會檢查父層 `.obsidian`、新建入口 README 並避免巢狀 vault。

若已有文字逐字稿：略過 ASR，直接使用，不要額外轉錄。

首次安裝本地模型／套件：

```bash
bash "${HERMES_SKILL_DIR}/scripts/setup_asr.sh"
```

實際本地轉錄（首次模型需另外下載；應使用背景程序運行長音檔）：

```bash
"${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv/bin/python" \
  "${HERMES_SKILL_DIR}/scripts/transcribe.py" '/完整路徑/meeting.m4a' \
  --engine local --model small --language zh --threads 4 \
  --output-prefix '<工作資料夾>/meeting'
```

- small 是低記憶體試驗起點；中文、中英夾雜與專名應以真實音檔比較模型後再選用。medium 會更慢、更吃資源；不要為 8 GB 級別設備預設 large-v3。
- 語言不明時省略 `--language`，保留辨識結果；不要翻譯為英語。
- `--prompt` 只提供人名或術語等詞彙，不輸入捏造的議程。
- ASR 會產生 `<prefix>-transcript.md` 與 `.json`，只處理音訊，不做會議決議、分類或雲端上傳。

雲端只有在使用者針對該音訊明確同意上傳，且已設定 `GROQ_API_KEY` 才能執行：

```bash
python3 "${HERMES_SKILL_DIR}/scripts/transcribe.py" '<已壓縮的小於25MB音檔>' \
  --engine groq --allow-upload --language zh --output-prefix '<工作資料夾>/meeting'
```

雲端預設模型 `whisper-large-v3`，目前腳本單次門檻 25 MB；真正的額度以帳號為準，遇到配額／網路失敗應停止並回報，不可自動逃到另一個雲端。長錄音切片合併目前不是此版本驗證的能力。

## Procedure

1. **建立來源清單與取得音訊。**區分音檔、已轉逐字稿、PDF/PPTX/DOCX/其他附件、網址與使用者文字。驗證本地檔案存在。語音為 URL 時只下載使用者提供、可取得的來源；保留原網址於來源。取得授權或使用權由使用者確認，錄製前應先取得必要同意。完成：指明實際處理的音訊、已有 transcript 位置與輸出 vault。
2. **初始化 vault。**按照 How to Run。如果已是 vault 中的 `meeting-record`，直接傳 `--vault <該目錄>`。不對已有 README 全文覆寫。完成：回讀 `README.md`，確定路徑，不是僅看 exit code。
3. **只在需要時轉錄。**有逐字稿就略過；否則預設 local，small、CPU int8、VAD、segment/word JSON。沒人同意上傳時不可接觸雲端 ASR。長任務用 `terminal(background=true, notify_on_complete=true)`，完成後用回傳的 Markdown/JSON 路徑讀取。完成：存在真實 transcript，時間戳區間非空且由模型輸出，不得任意寫上場景、發言者或決議。
4. **讀逐字稿並整理草稿。**複製 `templates/minutes.md` 的段落架構到工作檔，再逐一填寫；沒有證據保留「未提供／不清楚／需確認」，不要靜靜刪掉重要缺漏。人數、講者與身分不能從 Speaker 號碼推測。若已有 `obsidian-markdown` skill，參照其 wikilink、properties 與 callout 寫法。
5. **個別列出證據。**把實際決議、尚未決定的提案、明確承諾、問題／阻礙分開。每項決議、重點與 action 儘量附逐字稿時間戳或使用者筆記章節。沒有 action 就寫「未辨識出明確 action items」，不從普通敘事捏造任務。不清楚的負責人／期限標「未指派」「未提供，需確認」，不改寫為「團隊處理，下週完成」。
6. **分類與命名。**使用者明確分類最高優先；相關系列先前紀錄的分類次之；再依內容建議既有類型（如實驗室週會、論文紀錄、公司記錄）。主體仍屬週會時，即使談碩論也只附 `碩論` 標籤，不重複新增一份。信心不足使用「待分類」，不能擴建大量分類；對可能產生新分類的判斷在草稿及回報明示。完成：使用安全的中文或英文短主題、會議確實日期，配合 `--date YYYY-MM-DD` 或明示 `--date undated`；不使用匯入日或原始檔修改時間取代。
7. **寫入並讓工具建索引。**常用命令和全部參數見 `references/OUTPUT.md`。核心：

```bash
python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" archive \
  --vault '<既有或剛初始化的vault>' --minutes '<草稿.md>' \
  --transcript '<轉錄.md>' --audio '<原音檔>' \
  --attachment '<只記錄路徑.pdf>' --date YYYY-MM-DD \
  --title '主題' --category '分類' --summary '索引用摘要' \
  --tags '主題標籤' --unresolved '需要使用者補充的項目' --slug '短中文主題'
```

可重複 `--attachment` 和 `--unresolved`。`--audio` 必須指向本地實際音檔；URL 另於內文記載，才下載過的則記錄實際音檔路徑。如果實在沒有音訊，不要假造占位附件；流程可以歸檔筆記但工具會顯示缺漏。完成：實際讀回 minutes、transcript、總/分類 README。
8. **回報與待補。**完成針對本次範圍的審校／除錯；列出最後儲存路徑、分類、決議數、待辦數、索引情況，再用簡潔清單列出待補人名／日期／期限及音訊品質限制。

## Search and Index Maintenance

- 搜尋歷史時，先讀 vault 與相關分類的 `README.md`，取得命中摘要、日期、tags 再讀匹配會議內容；不要逐一掃所有 transcript。可用 `python3 "${HERMES_SKILL_DIR}/scripts/meeting_vault.py" search --vault '<vault>' --query 'rag'` 查索引欄位。
- 目前 `search` 查的是 title/category/tags/summary，不是逐字稿全文或向量語意檢索。問非常特定的發言／決議字詞時，仍以 `search_files` 搜相關主紀錄正文為輔，別宣稱搜到就代表全部最新結果。
- 使用者手改既有會議 metadata、移動分類或刪類或刪檔後，執行 `rebuild-index`。若直接編輯自動索引區塊，下次 rebuild 會覆寫它；區塊外的說明文字保留。索引間的 open action 計數以主文核取方塊當下的數量為準。
- 人工修訂並完成審核後，才可把 YAML `status: draft` 改為 `approved`，並重整索引；不要在產生初稿當下自行核准。

## Verification

```bash
python3 "${HERMES_SKILL_DIR}/scripts/test_meeting_vault.py" -v
python3 "${HERMES_SKILL_DIR}/scripts/test_transcribe.py" -v
```

- 每項決議／action 保留證據或標明缺漏；不能缺位就填假資料。
- 音檔中沒有講者辨識時，就不聲稱有 speaker diarization；未執行 pyannote 時保持原始時間戳文字。
- 音檔與 PDF、PPTX、DOCX 只留下路徑且原檔未被修改、搬移或複製。
- 新增／調整的會議都出現在 README 與分類 README，main/transcript 的 wikilink 能按名稱找到，原始路徑可追溯。
- 檔案重複或命令失敗非零時停止補寫報告，不說已完成。即使 metadata 看似成功，仍需 read_file 驗證存放位置及實際內容。

## Pitfalls

- `transcribe.py` 的本地 ASR 要用 3.11 venv；否則會因 ImportError 走提醒，不要用 PEP 668 系統環境強制 pip install。
- faster-whisper 第一次從 Hugging Face 取模型，Stated model download ≠ transcription；要讀 segment 後才算執行完成。國語、繁中用語、方言結果可能混簡繁有錯字，請以原始語音為準。
- 長音檔的自動切片續傳是此版缺口；用 background=true 並定期 poll，不要在程序失敗或逾時後盲目再重跑整場。超過 25 MB 的 Groq 檔案請先評估本地，或手工確認壓縮／分段方法，無官方驗證之前別承諾續傳。
- pyannote 必須另行安裝較重的 CPU pipeline、接受 Hugging Face 模型條款並下載，不應聲稱 current engine 自動支援。匿名 Speaker 與真實姓名不同。
- archive 拒絕覆寫不表示「已智能去重」；已出現同次會議時先讀舊紀錄、由 agent 決定是否補修，避免迴避拒絕而用批次重複檔案。
- 其他 agent 的 skill loader 位置不同。Hermes 用 `~/.hermes/skills/productivity/meeting-record/`；Claude Code 的共享目錄是獨立入口，可複用相同工具而非安裝第二個 ASR 模型／venv。改完技能須重開 session 才保證新 loader 看見；舊 transcript 的耗時不等同完整長音檔效能基準。

## Data and Models

| Item | 本專案實際用途 | 邊界 |
| --- | --- | --- |
| AISHELL-4（Hugging Face AISHELL/AISHELL-4） | 三場中文會議／討論各取前 240 秒；真實 ASR 產物 | Audio 不在 repo；TextGrid 僅作參考，不是 ASR 已完成 diarization |
| WIKITONGUES（Wikimedia Commons） | 貴陽話／西南官話生活對話取 89.997 秒 | 不是正式會議，也不是一般國語／繁中 ASR 的品質保證 |
| faster-whisper v1.2.1 + CTranslate2 v4.9.4 | 本地 Whisper small、CPU int8、VAD、segment / word timestamps | Model / checkpoints 要另下載；此 single-run elapsed 僅對短樣本，不當品質基準；不是 medium / large-v3 基準 |
| ffmpeg | 下載後截取、聲道轉為單聲道、16 kHz WAV 或 OGG Opus | 非 vault 必要依賴，只有音訊前處理才使用 |
| Obsidian Markdown | Vault 草稿、雙向連結與分類索引 | 靜態 HTML 是額外展示，不會替 AI 草稿批准或同步 |
| Groq whisper-large-v3（optional） | 只有明確允許上傳且設 API key 才可用的雲端引擎 | 本 repo 範例沒有用它，也沒有上傳聲音 |

更完整的公開來源、語音尺寸、各樣本單次執行秒數、下載與裁切命令見 `examples/README.md`。原始語料授權各自保留，本倉庫的 MIT 僅適用於 skill 與網站生成工具。

## Published Examples and Site

- `docs/index.html`：上方為用途、目的、架構與五步「工具／產出」，下方為仿 Obsidian 的檔案樹＋Markdown reader；由 `scripts/build_site.py` 從 repo 內的 `vault-example/` 與 `examples/` 生成。
- `vault-example/`：公開 read-only snapshot，為兩份 README、四份主草稿、四份相關逐字稿；沒有原 `.obsidian/` 或錄音資料夾，也不會回寫 Windows vault。
- `docs/vault-docs/<原始 vault 路徑>.html`：十份每篇對應的靜態 HTML，供停用 JavaScript 或 file:// 直接開啟，「.html」為輸出型別而非 vault 檔名變動；檔案樹及 Wikilink 依實際路徑解析。
- `docs/meetings/<sample-id>.html`：每組公開語料一頁，包含資料描述、原始來源、會議草稿與 ASR 逐字稿；AISHELL-4 範例另有 TextGrid 對照。
- `examples/<id>/`：minutes.md、transcript.md/json，以及可得的 reference-textgrid.md；音訊不打包。
- viewer 檔案樹與 tab 使用 `docs/assets/explorer.js`（本地 static JS、no CDN），停用 JS 仍能由 `vault-docs/` 中 per-note HTML 閱讀。由原 ASR 分段與 TextGrid 不同來源所 render 的派生文字不混算。
- 修改 manifest 或 Markdown 後在 repo root 執行 `python3 scripts/build_site.py`；只驗證生成與 git diff 時執行 `python3 scripts/build_site.py --check`。自訂 vault 需明示 `--vault` 路徑，只有讀取不寫回，若欲公開私人 vault 請先取得權限並整理敏感資料，sanitizer 僅隱去 user-home paths，不等于 PII 清理。
- Python 單元測試 `tests/test_site.py` 使用合成短 Markdown、實際 public sample JSON 與 snapshot、alias、counter、resource URL、全部生成文件，不重跑神經推理。
- WIKITONGUES 的來源授權是 CC BY-SA 4.0，衍生展示頁保留相同共享與 attribution；不把範例文字宣稱為 MIT。
