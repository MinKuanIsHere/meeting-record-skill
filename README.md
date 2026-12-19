# meeting-record-skill

將語音或現有逐字稿整理成可追溯的 Obsidian Markdown 會議草稿：包含時間戳、摘要、討論重點、決議與 action items 欄位、分類及索引。預設本地 CPU 轉錄，不上傳音訊。

## 查看已完成的展示網站

靜態網站位於 `docs/`。同一份主頁先摘要技能用途與「工具／產出對照」五步方法，再提供仿 Obsidian vault 的檔案樹及 Markdown reader；下半部是 demo，不取代替 workflow 頁面。根目錄 README／分類 README／四份草稿和四份對應逐字稿都可在同一個 viewer 讀取，保留未審的 draft 狀態與 metadata。

- `vault-example/`：repo 內可直接重建的公開 vault mirror，共 10 份 Markdown，讀取時不寫回原 vault。
- `docs/index.html`：主要用途與檔案閱讀入口。檔案樹可展開、主文／逐字稿 tab 互相切換、README 的 Wikilink 可直接進入主文。
- `docs/vault-docs/<原始相對路徑>.html`：十份沒有 JavaScript 也能開啟的靜態 HTML 鏡映，保留實際檔名 path 僅附加輸出用 `.html`。
- `docs/meetings/<sample-id>.html`： four public sample details，保留資料說明、ASR 和 audio 取得方法；這不是額外一層 vault 資料夾。
- `examples/`：公開語料來源、原始 ASR 片段 Markdown 與不可混為講者辨識的 TextGrid 參考。

- 離線閱讀：直接用 Windows 或 Mac 瀏覽器開啟 `docs/index.html`
- 本機預覽：`python3 -m http.server 8000 --directory docs`，再開啟 `http://localhost:8000`
- GitHub Pages：Settings → Pages → Deploy from a branch → 選擇分支與 `/docs`
- 不需要 npm、前端框架或外部 CDN；GitHub Pages 的 `.nojekyll` 已包含
- 首次發布請用 `main` 分支的 `/docs`，網站入口會根目錄對應 `docs/index.html`；詳細手動步驟見 `PUBLISHING.md`。
- 修改 `vault-example/` 的 Markdown 或 `examples/` 後，執行 `python3 scripts/build_site.py` 重新生成網站；修改資料清單 `examples/manifest.json` 也使用同一步驟
- 指定 read-only vault：`python3 scripts/build_site.py --vault /absolute/path/to/vault`。不會同步／移動／核准原 vault，公開私人資料前先審查 PII。
- 不需 ASR venv 或神經模型即可重建 viewer；DOM 互動採本地 `assets/explorer.js`，停用時可以照 fallback 閱讀不同檔案。

## 文件

- `SKILL.md`：給 Hermes Agent 或相容 skill loader 使用的完整作業流程
- `references/OUTPUT.md`：Obsidian vault CLI 的完整輸入與輸出
- `examples/README.md`：四組公開樣本的來源、授權注意、重現方法與結果
- `docs/`：可直接查看的靜態 HTML 成果。音訊不納入 repo，使用者須從各原始來源自行取得

## 流程概覽

```mermaid
flowchart LR
    S[本地音訊 / 既有逐字稿] --> C{已有逐字稿?}
    C -- 是 --> M[依模板生成會議草稿]
    C -- 否 --> A[faster-whisper<br/>本地 CPU int8]
    A --> T[時間戳逐字稿 Markdown + JSON]
    T --> M
    M --> V[meeting_vault.py archive]
    V --> O[Obsidian vault 索引與草稿]
    O --> R[Readback / 搜尋 / 人工核准]
```

四個範例均使用 `faster-whisper small`（本機 `1.2.1`）、`CTranslate2 4.9.4`、CPU int8、4 threads、中文提示、VAD、segment / word timestamps。測得單次耗時只代表當時環境與短音訊樣本，不是基準測試宣告。

## 樣本與授權界線

本 repo 的 skill 程式與網站生成腳本採 MIT（見 `LICENSE`）。範例 Markdown 及 JSON 是公開語料的衍生記錄，原始音檔的著作權屬各來源所有人；它們不自動改採 MIT。WIKITONGUES 為 Creative Commons Attribution-ShareAlike (來源頁原始維基碼 CC BY-SA 4.0; VerifiedCactus / Wikimedia Commons)，衍生展示與 minutes 保留相同授權/署名條件。

- AISHELL-4（Apache-2.0）：https://huggingface.co/datasets/AISHELL/AISHELL-4
- WIKITONGUES sample：https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga

**所有會議頁都是 `status: draft` 的流程驗證成果，不是已核准的正式會議紀錄。** ASR 有錯字，不執行講者分離，不把未表決討論當成決議，也不將空白 checkbox 計為真實待辦。

## 核心工具與環境

- Python：vault、網站生成與單元測試用系統 `python3`；本地 ASR 使用 `setup_asr.sh` 建立的 Python 3.11 venv
- `uv`：供安裝腳本建立 ASR venv
- `faster-whisper` / CTranslate2：本地 ASR
- `ffmpeg`：只有下載、轉碼、切片或壓縮時需要
- 雲端 Groq：只有使用者明確同意上傳、`GROQ_API_KEY` 存在且命令加 `--allow-upload` 才會使用
- 本專案未執行 pyannote，不能宣稱已完成 speaker diarization

## 驗證

```bash
python3 scripts/test_meeting_vault.py -v
python3 scripts/test_transcribe.py -v
python3 scripts/build_site.py --check
python3 tests/test_site.py -v
```

兩套 skill 單元測試不進行實際神經推理或雲端上傳；實際短音訊 ASR 產物則保存於 `examples/`。

## 直接試用

```bash
bash scripts/setup_asr.sh
python3 scripts/meeting_vault.py init --vault /path/to/vault
"${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv/bin/python" \
  scripts/transcribe.py /path/to/audio.m4a \
  --engine local --model small --language zh --threads 4 \
  --output-prefix /path/to/work/meeting
```

接著依 `templates/minutes.md` 與 `SKILL.md` 的流程整理草稿，再使用 `scripts/meeting_vault.py archive` 歸檔。`--date` 必須真實已知或使用 `undated`，不能用檔案時間或匯入日冒稱會議日期。
