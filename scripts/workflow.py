"""Editable homepage content: purpose, owner/repo state and correctly mapped artifacts.

Keep command strings truthful to scripts in this repo. This file is imported by
scripts/build_site.py; no runtime website dependency or external JS is needed.

The AGENT minute drafting item templates and all four Markdown drafts are kept
out of this file. Edit this file to update how the workflow is taught to users.
Closing </ol> is included outside the item list exactly once.
"""

PROJECT_REPO = None
OWNER = 'MinKuanIsHere'
OWNER_URL = 'https://github.com/MinKuanIsHere'


def workflow_items() -> str:
    return '''<li id="step-input" class="workflow-step">
      <div class="step-marker">01</div><div class="step-body"><h3>確認輸入與輸出位置</h3>
      <p>輸入可以是本地音檔、可取得的音訊 URL，或現有的 transcript。先確認檔案存在、來源可追溯、有使用權限；音訊 URL 要先取得本地音檔，不能直接交給本地 ASR。也必須先決定成果要存的 vault。</p>
      <div class="step-artifact"><div><span>對應工具／動作</span><strong>檔案確認＋初始化 vault</strong><code>meeting_vault.py init --vault /path/to/vault</code></div><div><span>產出／得到什麼</span><strong>準備好的輸入＋vault 索引容器</strong><code>vault/ · vault/README.md</code></div></div>
      <p class="step-note"><strong>分流：</strong>已有逐字稿 → 直接跳到步驟 03；只有音檔 → 再執行步驟 02 的取得、轉檔、ASR。</p></div>
    </li>
    <li id="step-asr" class="workflow-step">
      <div class="step-marker">02</div><div class="step-body"><h3>音訊前處理 → 本機 ASR 轉錄</h3>
      <p><strong>cURL / huggingface_hub</strong> 只用來取得音訊；<strong>ffmpeg</strong> 只在要裁切、調整聲道／格式時選用。真正把語音變成文字的是 <code>transcribe.py</code>，本次使用 faster-whisper small、CPU int8、4 threads，啟用 VAD 與 word timestamps。</p>
      <div class="step-artifact half"><div><strong>選用：取得音檔／前處理</strong><code>cURL / huggingface_hub → ffmpeg</code><span>得到適合 next step 使用的音檔，如 meeting.wav</span></div><div><strong>音檔輸入：本機 ASR</strong><code>transcribe.py --engine local</code><span>得到 transcript.md + transcript.json</span></div></div>
      <div class="command-block"><span>核心指令</span><code>transcribe.py input.wav --engine local --model small --language zh --threads 4 --output-prefix /path/to/work/meeting</code></div>
      <p class="step-note"><strong>此處不做摘要、決議或講者分離：</strong>沒有逐次同意上傳與 API key，就不送雲端 Groq；沒有執行 pyannote，就沒有 speaker diarization 主張。</p></div>
    </li>
    <li id="step-draft" class="workflow-step">
      <div class="step-marker">03</div><div class="step-body"><h3>讀逐字稿 → 依模板整理草稿</h3>
      <p>由人類或 AI agent 閱讀 transcript 的時間戳和文字，找得到支持的摘要、議程、討論主題、決議和 action items，再套用 <code>templates/minutes.md</code>。其中證據保留含糊缺漏；沒有證據的人名、日期、期限、負責人都不可以補造。普通談話或提案不會僅因排版就變成正式決議。</p>
      <div class="step-artifact"><div><span>對應工具／動作</span><strong>模板＋逐字稿閱讀整理</strong><code>templates/minutes.md + read_file / agent</code><span class="not-asr">此步是證據與內容整理，不是 ASR 推論。</span></div><div><span>產出／得到什麼</span><strong>可回查時間戳與待補資料的草稿</strong><code>work/meeting-minutes.md</code></div></div>
      <p class="step-note"><strong>附件紀錄原則：</strong>PDF／PPTX／DOCX 及原錄音只保存路徑；未明確要求閱讀附件時，不把附件當成已讀取證據。</p></div>
    </li>
    <li id="step-archive" class="workflow-step">
      <div class="step-marker">04</div><div class="step-body"><h3>歸檔 → 建立 Obsidian 索引</h3>
      <p>把整理好的 minutes、真實 transcript 與本地來源路徑交給 vault CLI。音檔及附件只記錄位置而不複製或搬走，分類、標籤和未解決事項也都會寫進 metadata。文件拒絕覆蓋；重複或衝突要先人工判斷。</p>
      <div class="step-artifact"><div><span>對應工具／動作</span><strong>歸檔至已選 vault</strong><code>meeting_vault.py archive</code><span>日期──議題──分類都會納入 main note metadata。</span></div><div><span>產出／得到什麼</span><strong>主檔、逐字稿、分類索引與全站索引</strong><code>category/DATE-topic.md</code><code>DATE-topic-transcript.md</code><code>vault/README.md · category/README.md</code></div></div>
      <p class="step-note"><strong>metadata：</strong>確定日期才放 YYYY-MM-DD；未知用 undated。此時仍固定 <code>status: draft</code>，沒有自動核准或決議捏造。</p></div>
    </li>
    <li id="step-review" class="workflow-step">
      <div class="step-marker">05</div><div class="step-body"><h3>回讀、查尋 → 人工審核</h3>
      <p>讀回實際 minutes、transcript 與分類 README，核對原始語音。搜尋使用 title/category/tags/summary 篩出可能項目，再讀正式文件正文；不是 transcript 全文的向量檢索，也不會「搜不到就當作不存在」。只有人類修訂與審核完成才可改 metadata 為 approved 並重建索引。</p>
      <div class="step-artifact"><div><span>對應工具／動作</span><strong>回讀成果＋篩選索引＋人審</strong><code>search / read_file / rebuild-index</code><span>開 Action / 補遺以實際 MD 內容及人工修訂為準。</span></div><div><span>產出／得到什麼</span><strong>可日後查詢與核准的紀錄</strong><code>search results → approved minutes</code></div></div>
      <p class="step-note"><strong>另外展示的產物：</strong>build_site.py 將已保存的 examples 轉成 docs/index.html 與四個會議 HTML，並不會替草稿轉正或篩出決議。</p></div>
    </li>'''
