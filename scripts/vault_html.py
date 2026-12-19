"""Markup for a read-only Obsidian-like file tree and rendered Markdown mirror."""
from __future__ import annotations

import html
import json


def fallback_tree(notes):
    rows = []
    for note in notes:
        kind = html.escape(note["kind"])
        path = html.escape(note["path"], quote=True)
        label = html.escape(note["stem"] + (".md" if note["kind"] == "index" else ""))
        indent = " transcript-child" if note["kind"] == "transcript" else ""
        rows.append(f'<li class="fallback-file{indent}"><a href="vault-docs/{path}.html" title="{path}"><span class="tree-file-kind">{kind}</span>{label}</a></li>')
    return '<ul class="tree-root fallback-tree">' + ''.join(rows) + '</ul>'


def dataset_authored(data):
    if not data.get("site", {}).get("repository_url"):
        return '<div class="repo-note"><span>專案原始碼 / REPOSITORY</span><strong>尚未發布 repo</strong><p>現在僅整理 local 文件；未放置無效 / 尚未建立的 repo 連結。</p></div>'


def embed_json(data):
    # Restricted application/json data island, never executable script body.
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('&','\\u0026').replace('<','\\u003C').replace('>','\\u003E')


def render_vault(data):
    count = data['counts']
    initial = next(n for n in data['files'] if n['path']==data['default'])
    return f'''<section class="vault-browser-heading" id="vault-demo">
  <div class="vault-browser-heading-copy"><p class="eyebrow">OBSIDIAN / PUBLIC READ-ONLY MIRROR</p>
    <h2>上方是方法，底下直接開 vault。</h2>
    <p>網頁將現有 <strong>meeting-record</strong> vault 的 10 份 Markdown 公開鏡映呈現成近似文件閱讀畫面：先開根 <code>README.md</code>，再依照實際路徑閱讀分類索引、主文與逐字稿。</p>
    <p class="small-note">這是一個供 clone demo 的唯讀前端，不是真正 Obsidian 桌面應用程式，亦不會同步 Windows／個人檔案、修正 ASR 內容或把 draft 變 approved。</p>
  </div>
  <div class="vault-counts" aria-label="真實資料個數"><span><strong>{count['markdown']}</strong> 份 Markdown</span><span>2 份 README</span><span>4 筆草稿</span><span>4 份 transcript</span></div>
</section>
<div class="vault-usage-note" role="note"><span class="key">Explorer / Reader</span><p>由左側檔案樹或 README 標題點入。主文與逐字稿都保留自己的檔名及 metadata；左側保留沒有 JavaScript 也可讀的靜態 HTML 路徑。</p></div>
<div id="vault-workspace" class="vault-workspace">
  <aside class="vault-sidebar" aria-label="Obsidian 檔案樹">
    <div class="vault-sidebar-title"><span>VAULT EXPLORER</span><button id="toggle-tree" type="button" aria-expanded="false" aria-controls="vault-tree-list">檔案樹</button></div>
    <p class="vault-position">meeting-record/ <span>公開 mirror · 非同步目錄</span></p>
    <nav id="vault-tree-list" aria-label="Obsidian 資料夾與 Markdown">{fallback_tree(data['files'])}</nav>
    <div class="vault-law"><strong>status: draft</strong><p>主文尚未經人審。術語、人名與發言者 mapping 不能靠模型自動斷定。</p></div>
  </aside>
  <div class="vault-read-pane">
    <div class="current-file-top"><span class="vault-tab-label">Markdown / Read-only <span id="viewer-state">索引目錄</span></span><span class="obsidian-tab-active"></span></div>
    <div class="file-navigation"><nav id="file-tabs" aria-label="主文與逐字稿" hidden></nav><h2 id="current-file-title">README.md</h2><dl id="file-meta" class="note-frontmatter" hidden></dl></div>
    <article id="markdown-pane" class="vault-markdown">{initial['html_body']}</article>
    <section id="auxiliary-pane" class="auxiliary-pane" aria-label="來源與參考補充資料" hidden></section>
    <nav class="back-to-index"><a href="index.html?file=README.md">返回 vault 根 README</a> · <a href="#vault-demo">回 explorer 標頭 ↑</a></nav>
  </div>
</div>
<details class="vault-source-build"><summary>怎麼從 vault 生成這個 demo？</summary>
  <p>repo 內的 <code>vault-example/</code> 保存公開 Markdown mirror，<code>scripts/vault_viewer.py</code> 逐篇讀取、檢驗 wikilink、render markdown、assemble JSON。下方腳本不 fetch 個人路徑，只是切換既有畫面資料。</p>
  <p>指定自己的 vault 用 <code>python3 scripts/build_site.py --vault /path/to/vault</code>。只有讀取．未寫回原 vault；若要公開私人檔案，另先處理敏感資訊。</p>
</details>
<script id="vault-data" type="application/json">{embed_json(data)}</script>
<script src="assets/explorer.js" defer></script>
<noscript><p class="small-note">JavaScript 關閉：仍可讀根 README 並由左方實際目錄連到每篇 Markdown 的靜態版本。</p></noscript>
'''

def render_sources_section():
    return """<section id="sources" class="sources-section"><div class="side-heading"><p class="eyebrow">DATA / PROVENANCE</p><h2>公開語料、授權與取得方式。</h2><p>每份 case 的公開語料 metadata、原始網址與取得命令，保留在 examples；音檔不打包。</p></div><div class="source-notes"><article><h3>AISHELL-4 / Apache-2.0 metadata</h3><p>三筆中文討論 test-L、train-M、train-S 的前 240 秒樣本。TextGrid 是原始參考，不是這次 ASR 的輸出。</p><a href="https://huggingface.co/datasets/AISHELL/AISHELL-4" target="_blank" rel="noopener noreferrer">Hugging Face 語料頁 ↗</a></article><article><h3>WIKITONGUES / WikiCommons</h3><p>貴陽話／西南官話生活對話取約 90 秒。原音檔為 VerifiedCactus 上傳 WIKITONGUES，原始維基碼標示 CC BY-SA 4.0；相關衍生物保留共享與署名，非 MIT。</p><a href="https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga" target="_blank" rel="noopener noreferrer">Wikimedia 語料頁 ↗</a></article></div></section>"""
