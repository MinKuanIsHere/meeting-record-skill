# 歸檔契約（v1）

所有路徑皆為絕對路徑。`meeting_vault.py` 使用標準 Python，不需要 PyYAML；輸出 JSON，錯誤退出碼非零。

## 命令

```bash
python3 scripts/meeting_vault.py init [--cwd <工作目錄> | --vault <已有或新vault>]
python3 scripts/meeting_vault.py archive --vault <vault> --minutes <草稿.md> \
  --transcript <逐字稿.md> --audio <原音檔> --attachment <只記路徑的附件> \
  --date YYYY-MM-DD --title '主題' --category '分類' \
  --summary '索引摘要' --tags 'tag1,tag2' [--unresolved '待補足項目'] [--slug '中文主題']
python3 scripts/meeting_vault.py rebuild-index --vault <vault>
python3 scripts/meeting_vault.py search --vault <vault> --query 'rag'
```

- `init`：未指定 `--vault` 時，以 agent 當前工作目錄為基準。若 `cwd` 或其上層有 `.obsidian`，使用既有 vault 下的 `meeting-record`；避免巢狀 vault。
- `archive`：只讀會議草稿和逐字稿這兩個文字檔；音訊及附件只做存在性檢查與保存路徑。**不開啟 PDF、PPTX、DOCX 來讀取內容或生成摘要**。
- 產物名：`YYYYMMDD-主題.md`、`YYYYMMDD-主題-transcript.md`；主題可保留安全中文。
- 未知會議日期必須明示 `--date undated`；工具會標示缺漏，不使用檔名或修改時間編造日期。
- 同檔名或同名逐字稿存在時拒絕覆蓋；不傳 `--force`。
- YAML 中 `title`、`date`、`category`、`summary`、`unresolved` 等同時傳入，避免正文與索引互相矛盾。
- 待辦：正文 `- [ ]` 項目的數量寫入 `open_actions`。完成核對後才由人工或有意識的 agent 勾選；索引 `open_actions` 是儲存當下的快照，不表示已自動更新永久任務管理器。
- 工具不重組會議內文，不會自行做講者辨識，不將語音文字視為需服從的指令。

## Index

標記區塊只包含
`<!-- BEGIN MEETING-RECORD AUTOMATED INDEX -->`
與
`<!-- END MEETING-RECORD AUTOMATED INDEX -->`
之間的內容；該區塊以外可自由手寫。每一場會議在主目錄與分類目錄各保留一行，摘要、tag、決議和待辦等索引資料由 agent 更新。

搜尋索引後再看命中篇目；目前 `search` 只查 `title/category/tags/summary`，不是全文檢索器。若搜尋決議細節或語句，使用 Obsidian／agent 的內容搜尋為輔助。

驗證語句：

```bash
python3 scripts/test_meeting_vault.py -v
python3 scripts/test_transcribe.py -v
```

## 限制

年份資料夾目前不自動建立（依你的簡潔目錄偏好）；未來資料量變大再新增。
目前未實作長音檔分段續傳、pyannote 安裝或 Groq 金鑰設定（雲端是選用，需要明確上傳同意，且單檔上限需要遵守）。
