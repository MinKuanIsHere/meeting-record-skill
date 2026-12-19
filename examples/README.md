# 公開語料範例

四組實際產物：三組 AISHELL-4 中文會議／討論，及一組 WIKITONGUES 貴陽話生活對話。HTML 展示入口是 `../docs/index.html`。音訊不隨 repo 提供，需從下列來源取得並可自行裁切重現。

## 一覽

| # | 範例 | 使用片段 | ASR segments | Elapsed / 單次本機執行 | 內容性質 |
|---|---|---|---|---|---|
| 01 | `aishell4-test-L-prop/` | 前 240 秒 | 66 | 95.738 秒 | 小區物業目標與車輛管理 |
| 02 | `aishell4-trainM-realestate/` | 前 240 秒 | 93 | 96.341 秒 | 房產銷售、疫情房市、降價方向 |
| 03 | `aishell4-trainS-flowers/` | 前 240 秒 | 79 | 144.764 秒 | 花期與直播銷售問答 |
| 04 | `wikitongues/` | 89.997 秒 | 35 | 33.592 秒 | 貴陽話端午與童年回憶；非正式會議 |

## 檔案說明

每個範例子資料夾包含 `minutes.md`、`transcript.md`、`transcript.json`。`transcript.json` 保留實際 ASR 文字與 timestamps，公開版的 `source_audio` 與 `publication_note` 已替換為公開來源並移除開發機路徑。AISHELL-4 三組的 `reference-textgrid.md` 由原始 TextGrid 解析前 240 秒非靜音區段，用來核對錯字。網站唯一 metadata 來源是本資料夾的 `manifest.json`。

在 **repo 根目錄**（不是本資料夾）執行 `python3 scripts/build_site.py` 重建 HTML，`python3 scripts/build_site.py --check` 確認檔案無陳舊差異。其他 user 不需複製本機 vault，即可純以本資料夾重建網站。

## 模型與執行設定

- faster-whisper `1.2.1`，本地 `small`，由 OpenAI Whisper 經 CTranslate2 執行
- CTranslate2 `4.9.4`
- CPU int8、4 threads、中文 `zh`、`vad_filter=True`、`word_timestamps=True`
- 沒有實測 medium / large-v3、沒有 pyannote、沒有 Groq 雲端上傳
- elapsed 是短音檔本機單次執行時間，不是完整語料基準

## AISHELL-4 三組音訊取得

來源：https://huggingface.co/datasets/AISHELL/AISHELL-4

本次透過 `huggingface_hub` 取原始 `.flac`、相對應的 `.TextGrid` 與 `.rttm`。在 Python 3.9+ 環境：

```bash
uv venv .download-venv --python 3.11
uv pip install --python .download-venv/bin/python huggingface_hub
```

```python
from huggingface_hub import hf_hub_download

path = hf_hub_download(
    repo_id="AISHELL/AISHELL-4",
    filename="test/wav/L_R003S01C02.flac",
    repo_type="dataset",
)
textgrid = hf_hub_download(
    repo_id="AISHELL/AISHELL-4",
    filename="test/TextGrid/L_R003S01C02.TextGrid",
    repo_type="dataset",
)
rttm = hf_hub_download(
    repo_id="AISHELL/AISHELL-4",
    filename="test/TextGrid/L_R003S01C02.rttm",
    repo_type="dataset",
)
```

三組各取下表任一條：

| 樣本 | wav / flac 路徑 | TextGrid / rttm 路徑（去副檔名） |
|---|---|---|
| test-L | `test/wav/L_R003S01C02.flac` | `test/TextGrid/L_R003S01C02` |
| train-M | `train_M/wav/20200616_M_R001S02C01.flac` | `train_M/TextGrid/20200616_M_R001S02C01` |
| train-S | `train_S/wav/20200807_S_R001S02C01.flac` | `train_S/TextGrid/20200807_S_R001S02C01` |

接著裁切前 240 秒：

```bash
ffmpeg -y -i input.flac -t 240 -ar 16000 -ac 1 -sample_fmt s16 meeting.wav
```

音檔名中的 `20200616` / `20200807` 是 AISHELL-4 的檔名內容，不在本展示中確認為會議日期。

> 本次三場完整 `.flac` 分別約 168–305 MB；全資料集很大。請只下載這三筆，不需下整包 50 GB。

AISHELL-4 頁面目前列示 Apache-2.0，資料集詳細說明頁則為空。公開音檔各自之著作權與使用條件應以原始來源和公告為準。此處引用與作為 ASR 測試的衍生文稿，不等於替所有人保證任何用途均合法。

## WIKITONGUES

- 來源頁：https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga
- 原始音檔 URL 用 `%28` / `%29` 編碼處理括號；`manifest.json` 與 HTML 頁面皆保留正確 URL
- 原始音檔長 4 分 41 秒，本次僅取前 89.997 秒 OGG Opus
- 原始對話是貴陽話／西南官話，不是繁體中文實驗室或公司會議
- 原作者／發音人辨識資訊依來源頁，不把 ASR 字形的「黃曹芬」、「王長舊」視為正式姓名
- 來源頁原始維基碼 `self|cc-by-sa-4.0` 的 CC BY-SA 4.0 授權（已查核）；本衍生紀錄亦須保留來源、授權標示與相同分享方式，**非 MIT**

```bash
ffmpeg -y -i 'https://upload.wikimedia.org/wikipedia/commons/3/37/WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_%28Southwestern_Mandarin%29.oga' \
  -map 0:a:0 -vn -sn -dn -t 89.997 -ac 1 -ar 16000 \
  -c:a libopus -b:a 32k sample.ogg
```

`.oga` 原始 URL 後綴請按 manifest 與 HTML 頁所提供的實際網址。若 ffmpeg 取遠端失敗，先用瀏覽器或 curl 下載，再將 `-i` 換成本地音檔路徑。

## 限用說明

四組資料都不可直接當作正確摘要或準確引述公開。草稿列出若干「待釐清事項」，其中有依原始 reference 才判斷出 ASR 不正確項。回到語音與原始標註是人工核准的必要步驟。從生活對話、問答與討論中，我們沒有隨便補出真實負責人、時間、下次會議與決議。
