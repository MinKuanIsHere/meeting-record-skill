"""Static homepage renderer. See workflow.py for explicit tools/artifacts map."""
from __future__ import annotations


def repository_panel(site, h) -> str:
    owner = site['owner_label']
    if site.get('repository_url'):
        return (
            '<div class="project-repo"><span>原始碼 / SOURCE</span>'
            f'<a class="github-link" href="{h(site["repository_url"])}" '
            'target="_blank" rel="noopener noreferrer">'
            f'GitHub / {h(owner)}/{h(site["project_name"])} <span class="arrow">↗</span>'
            '</a><p>發布目標；首次開啟 GitHub Pages 後才成為線上網站。clone、閱讀 SKILL.md、取得四個實際樣本。</p></div>'
        )
    return (
        '<div class="project-repo"><span>專案原始碼 / REPOSITORY</span>'
        '<strong>專案 repo 尚未發布</strong>'
        '<p>目前僅有本地整備版，因此不放不存在的 repo 連結。'
        '你的 GitHub 帳號可先驗證；repo 建立並設定後，這裡才顯示專案原始碼。</p>'
        f'<a class="owner-link" href="{h(site["owner_github_url"])}" '
        'target="_blank" rel="noopener noreferrer">'
        f'GitHub @{h(owner)} <span class="arrow">↗</span></a>'
        '<p class="small-note">發布後：在 repo 根目錄 site.json 的 repository_url '
        '填入真正網址，再執行 rebuild，即可替換此狀態。</p></div>'
    )


def render_home(site, cards_fn, workflow_fn, h):
    repo = repository_panel(site, h)
    parts = [
        '''<main id="content">
    <section class="intro" aria-labelledby="intro-title">
      <p class="project-kicker">MEETING RECORD / OPEN-SOURCE SKILL</p>
      <h1 id="intro-title">可回查的<br>Obsidian <em>會議草稿。</em></h1>
      <div class="intro-summary">
        <h2>用錄音或逐字稿，留下每一步的依據。</h2>
        <p class="intro-lead"><strong>meeting-record-skill</strong> 是一個本地優先的會議整理流程：輸入音訊或現成逐字稿，先保存帶時間戳的文字，再整理摘要、議程、決議與 action items，最後存到能搜尋的 Obsidian vault。</p>
        <p class="intro-purpose"><strong>目的不是只得到一段摘要。</strong>要能沿著逐字稿、來源與索引回查每一項內容；在人工核對前保持草稿，不把 AI 推定當成事實。</p>
      </div>''',
        repo,
        '''<div class="intro-actions"><a class="main-cta" href="#workflow">用什麼工具、交付什麼？看 5 個步驟 <span>↓</span></a><a class="sample-cta" href="#vault-demo">看完成的 4 個範例 <span>↗</span></a></div>
      <p class="intro-nature">本機 ASR · timestamp Markdown / JSON · Obsidian index · draft → 人審核准</p>
    </section>
    <section class="at-a-glance" aria-label="用途、輸入與產出">
      <article><span>誰適合使用</span><h2>需要整理會議的人</h2><p>把中文會議、研究討論或業務會談整理成 Markdown，並能回查決議與待辦，不只拿到難以驗證的摘要。</p></article>
      <article><span>輸入什麼</span><h2>音訊或現有逐字稿</h2><p>本地音檔、可取得的音訊，或已經有的逐字稿文字；不必一開始就掌握議程與講者姓名。</p></article>
      <article><span>交付什麼</span><h2>可回讀的草稿與原始資料</h2><p>會議 Markdown、時間戳 JSON、Obsidian 分類索引與 draft 狀態。網站將四個公開語料成果做成可閱讀的 HTML。</p></article>
    </section>
    <section id="workflow" class="workflow-section">
      <div class="section-heading"><p class="eyebrow">INPUT → TOOLS → ARTIFACTS</p><h2>五步拆解：每一步用什麼，交付什麼。</h2><p>前端音檔取得、ASR、初稿整理、歸檔、人工審核分別是不同工具／階段；不要視為一個黑盒。</p><p class="workflow-map"><strong>音訊</strong><span>→</span><strong>transcript</strong><span>→</span><strong>minutes</strong><span>→</span><strong>vault</strong><span>→</span><strong>人審</strong></p></div>
      <ol class="workflow">''',
        workflow_fn(),
        '''</ol>
      <div class="workflow-note"><strong>哪些步驟可以省略？</strong>已有逐字稿：從步驟 01 → 直接到 03，略過 02。無需裁切或轉檔：省略 ffmpeg。音訊已在本機：略過下載工具。HTML 只是展示成果，不是核准會議的必要環節。</div>
    </section>
    <p class="examples-note">下方是模擬 Obsidian 資料夾的實際 vault 瀏覽：根與分類索引是開口頁，不必透過卡片一張張認識所有檔案。</p>
    <section id="tools" class="tools-section"><div class="section-heading"><p class="eyebrow">TOOL / ENVIRONMENT</p><h2>各自負責一段，不互相冒充。</h2></div><dl class="tool-list">
      <div><dt>faster-whisper</dt><dd><strong>v1.2.1 · small</strong><span>本地 Whisper，CTranslate2 4.9.4、CPU int8；本例不是 medium / large-v3 對照</span><a href="https://github.com/SYSTRAN/faster-whisper" target="_blank" rel="noopener noreferrer">GitHub ↗</a></dd></div>
      <div><dt>ffmpeg</dt><dd><strong>前處理選用</strong><span>裁切、格式／聲道轉換；vault 工具不依賴它</span><a href="https://ffmpeg.org/documentation.html" target="_blank" rel="noopener noreferrer">官方文件 ↗</a></dd></div>
      <div><dt>huggingface_hub</dt><dd><strong>語料取回</strong><span>只下載需要的 AISHELL-4 音訊與對應原始標註</span><a href="https://huggingface.co/docs/huggingface_hub/guides/download" target="_blank" rel="noopener noreferrer">下載指南 ↗</a></dd></div>
      <div><dt>meeting_vault.py</dt><dd><strong>純 Python stdlib</strong><span>init、archive、分類索引與 metadata search</span><a href="#step-archive">對應步驟04 ↗</a></dd></div>
      <div><dt>Groq / pyannote</dt><dd><strong>本次未使用</strong><span>前者需明確同意上傳；後者未執行，不能說有 speaker diarization</span><a href="https://console.groq.com/docs/speech-text" target="_blank" rel="noopener noreferrer">Groq 文件 ↗</a></dd></div>
    </dl></section>
    <section id="sources" class="sources-section"><div class="side-heading"><p class="eyebrow">SOURCES / DATA</p><h2>公開語料，不附音檔。</h2><p>只提供 Markdown、JSON 與生成的網頁。音源按來源取得，不必為三個 AISHELL 試驗下載整套資料。</p></div><div class="source-notes"><article><p class="eyebrow">01 / AISHELL-4</p><h3>三筆中文會議與討論</h3><p>test-L、train-M、train-S 各取前 240 秒。三個完整音檔約 168–305 MB，API metadata 列 Apache-2.0；原始 TextGrid 與 ASR 輸出分開呈現。</p><a href="https://huggingface.co/datasets/AISHELL/AISHELL-4" target="_blank" rel="noopener noreferrer">AISHELL / AISHELL-4 資料來源 ↗</a><p class="small-note">音訊權利與後續用途以原始來源為準；不附原始音檔。</p></article><article><p class="eyebrow">02 / WIKITONGUES</p><h3>一筆貴陽話生活對話</h3><p>VerifiedCactus 原創上傳，後續交予 WIKITONGUES。取前 89.997 秒；原音檔為 4 分 41 秒，為生活對話而非正式會議。</p><a href="https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga" target="_blank" rel="noopener noreferrer">Wikimedia Commons 原始頁與音訊 ↗</a><p class="small-note">原始維基碼列 CC BY-SA 4.0；衍生物保留標示與相同分享方式，非 MIT。</p></article></div></section>
    <section id="limits" class="limits-section"><div class="limit-mark">DRAFT</div><div><h2>可以讀草稿，請勿把草稿當成已核准的事實。</h2><p>所有文稿都是 <code>status: draft</code>，須人工回聽、核對才能核准。ASR 有錯字，未執行講者分離；不能補造姓名、日期、期限或負責人。</p><p>四篇草稿保留的空白 template checkbox 也不是已確認待辦。實測數據只限本次短音訊與當時本機環境，不是效能、品質保證。</p></div></section>
    <section class="implementation"><div><p class="eyebrow">REPRODUCE THE SITE</p><h2>重建網站，不必重跑模型。</h2><p>網站從 <code>examples/</code> 生成，不需音檔、npm 或外部 CDN；互動使用 repo 內附的本地 JavaScript。</p></div><pre><code>python3 scripts/build_site.py
python3 scripts/build_site.py --check
python3 -m http.server 8000 --directory docs</code></pre></section>
    </main>'''
    ]
    return ''.join(parts)
