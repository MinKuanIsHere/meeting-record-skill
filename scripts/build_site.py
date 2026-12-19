#!/usr/bin/env python3
"""Build five dependency-free static pages from examples/ (1 index + 4 samples)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import os

import markdown_site as md
from workflow import workflow_items
import project_page
import vault_viewer
import vault_html
from public_vault_files import write_public_vault_files

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "examples"
DOCS = ROOT / "docs"
SAMPLES = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))["items"]
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
ARGUMENTS = argparse.Namespace(vault=None)


def contains_home_path(text: str) -> bool:
    """Prevent a user's home-directory embed from leaking into published demos."""
    patterns = ["/home/", "/Users/", "C:/Users/", "C:\\Users\\"]
    return any(marker in text for marker in patterns)


def h(x: object) -> str:
    return md.esc(x)


def a(url: str, text: str) -> str:
    """Only committed pages, sources or in-page anchors can be hyperlinked."""
    if not (url.startswith(("http://", "https://", "../", "#", "meetings/", "index.html")) or url.endswith((".md", ".json"))):
        raise ValueError(f"Unsafe site destination: {url}")
    ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith(("http://", "https://")) else ""
    return f'<a href="{h(url)}"{ext}>{h(text)} <span class="arrow">↗</span></a>'


def output_directory(detail, active):
    """Physical output directory—not the source-note filename or category name."""
    if not detail:
        return DOCS
    if active in [s['id'] for s in SAMPLES]:
        return DOCS / 'meetings'
    # From docs/vault-docs/<path> to the vault-docs container: drop first part,
    # not the actual category-name. Both / vault / target types stay physical.
    return DOCS / 'vault-docs' / Path(active).parent


def root_prefix(detail, active):
    relative = Path(os.path.relpath(DOCS, output_directory(detail, active))).as_posix()
    return '' if relative == '.' else relative.rstrip('/') + '/'


def header(active, detail, prefix):
    parts = ['<header class="site-header">',
        f'<a class="brand" href="{prefix}index.html">MR<span>/</span>01</a>',
        '<nav aria-label="主要導覽">',
        f'<a href="{prefix}index.html#vault-demo">Vault 範例</a>',
        f'<a href="{prefix}index.html#workflow">五步方法</a>',
        f'<a href="{prefix}index.html#sources">資料來源</a>',
        f'{a(prefix + "index.html#workflow", "使用說明")}', '</nav></header>']
    if detail and active in [s['id'] for s in SAMPLES]:
        links = ''.join('<a href="{}.html" class="other-sample{}"{}>{} {}</a>'.format(
            md.esc(sample['id']), ' current' if sample['id'] == active else '',
            ' aria-current="page"' if sample['id'] == active else '',
            md.esc(sample['index']), md.esc(sample['title'])) for sample in SAMPLES)
        parts.append(f'<details class="sample-menu"><summary>切換樣本 / {len(SAMPLES)} 筆公開語料</summary><nav>{links}</nav></details>')
    return parts


def footer(prefix):
    return f'<footer class="site-footer"><span>MEETING RECORD / PUBLIC SAMPLES</span><p>本網站為本機 CPU ASR 的流程驗證，非已核准會議紀錄。<a href="{prefix}index.html#limits">用途界線</a></p></footer>'


def document(title, active, body, detail=False):
    prefix = root_prefix(detail, active)
    return "\n".join([
        '<!DOCTYPE html>', '<html lang="zh-Hant">', '<head>',
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="color-scheme" content="light">',
        f'<meta name="description" content="{md.esc(title)}">',
        f'<link rel="icon" type="image/svg+xml" href="{prefix}favicon.svg">',
        f'<title>{md.esc(title)}</title>',
        f'<link rel="stylesheet" href="{prefix}assets/site.css">',
        f'<link rel="stylesheet" href="{prefix}assets/home.css">',
        f'<link rel="stylesheet" href="{prefix}assets/explorer.css">',
        '</head><body><a class="skip" href="#content">跳至主要內容</a>',
        *header(active, detail, prefix), *body, footer(prefix), '</body></html>', ''
    ])


def cards() -> str:
    result = []
    for s in SAMPLES:
        label = f'<span class="card-arrow">查看紀錄 ↗</span>'
        result.append(f'''<a class="sample-card" href="meetings/{h(s["id"])}.html">
          <div class="card-top"><span class="serial">/{h(s["index"])}</span><span class="tag">{h(s["dataset"])}</span></div>
          <p class="card-setting">{h(s["setting"])}</p><h3>{h(s["title"])}</h3>
          <p class="summary">{h(s["summary"])}</p>
          <dl class="card-facts"><div><dt>取樣</dt><dd>{h("前 240 秒" if s["id"].startswith("aishell") else "89.997 秒")}</dd></div><div><dt>辨識</dt><dd>{h(s["segments"])} segments</dd></div><div><dt>狀態</dt><dd>草稿待核對</dd></div></dl>
          {label}<div class="card-tags">{h(" · ".join(s["topics"]))}</div>
        </a>''')
    return "\n".join(result)


def source_bar(s: dict) -> str:
    items = [("原始資料集", a(s["dataset_url"], s["dataset"])), ("本次片段", h(s["excerpt"]))]
    if s.get("speaker_count"):
        items.append(("發言者資訊", h(s["speaker_count"])))
    if s.get("annotation_path"):
        items.append(("原始標註", h(s["annotation_path"])))
    if s.get("original_audio_url"):
        items.append(("取得原始音訊", a(s["original_audio_url"], "原音檔（外部）")))
    return '<dl class="source-bar">' + ''.join(f'<div><dt>{h(k)}</dt><dd>{v}</dd></div>' for k, v in items) + '</dl>'


def transcript(s: dict) -> str:
    parsed = []
    for raw in (DATA / s["id"] / "transcript.md").read_text(encoding="utf-8").splitlines():
        # Metadata repeated here is replaced by the visible source/model panels;
        # this avoids putting this machine's absolute audio path in the display copy.
        if raw.startswith(("- 原始音檔：", "- 會議紀錄：", "- 引擎：", "- 講者區分未執行；", "# 逐字稿")):
            continue
        parsed.append(raw)
    return '<div class="transcript-content">' + md.render("\n".join(parsed)) + '</div>'


def reproduce(s: dict) -> str:
    if s["dataset"].startswith("AISHELL"):
        command = f'''# 取得所選會議；下載工具建議放在獨立 venv
uv venv .download-venv --python 3.11
uv pip install --python .download-venv/bin/python huggingface_hub
.download-venv/bin/python -c 'from huggingface_hub import hf_hub_download; \\
  print(hf_hub_download(repo_id="AISHELL/AISHELL-4", filename="{s["repo_path"]}", repo_type="dataset"))'

# 把取得的原始 flac 位置代入 -i；試驗只取前 240 秒
ffmpeg -y -i input.flac -t 240 -ar 16000 -ac 1 -sample_fmt s16 meeting.wav
"${{XDG_DATA_HOME:-$HOME/.local/share}}/meeting-record/.venv/bin/python" \\
  scripts/transcribe.py meeting.wav --engine local --model small --language zh \\
  --threads 4 --output-prefix meeting'''
        footnote = f'TextGrid / rttm 的原始標註路徑：<code>{h(s.get("annotation_path"))}</code>；不是本次 ASR 的輸入。生成的 `meeting-transcript.md` / `.json` 是模型直接輸出，minutes.md 是後續依證據整理的草稿。'
    else:
        escaped_url = s["original_audio_url"]
        command = f'''# WIKITONGUES：先以瀏覽器 / curl 下載原始 oga
SOURCE='{escaped_url}'
curl -L --fail "$SOURCE" -o input.oga
ffmpeg -y -i input.oga -map 0:a:0 -vn -sn -dn -t 89.997 \\
  -ac 1 -ar 16000 -c:a libopus -b:a 32k sample.ogg
"${{XDG_DATA_HOME:-$HOME/.local/share}}/meeting-record/.venv/bin/python" \\
  scripts/transcribe.py sample.ogg --engine local --model small --language zh \\
  --threads 4 --output-prefix meeting'''
        footnote = '此範例以 ffmpeg 做音訊擷取；會議筆記工具不負責 Wikimedia Commons 對話之外的人物辨識。'
    return f'<details class="reproduce"><summary>展開重現方法</summary><div><pre><code>{h(command)}</code></pre><p>{footnote}</p></div></details>'


def meeting_page(s: dict) -> str:
    folder = DATA / s["id"]
    draft = (folder / "minutes.md").read_text(encoding="utf-8")
    metadata, _ = md.frontmatter(draft)
    original = json.loads((folder / "transcript.json").read_text(encoding="utf-8"))
    assert original["engine"] == "local" and original["model"] == "small"
    assert len(original["segments"]) == s["segments"], "manifest segments must match ASR JSON"
    boxes = metadata.get("open_actions", 0)
    box_note = (f'原始草稿有 {boxes} 個保留模板用的空白核取框；未辨識出真正負責人或截止日期，網站不把它當作已確認待辦。'
                if boxes else '未辨識出明確 action items。生活對話不推斷待辦。')
    reference = ''
    if (folder / "reference-textgrid.md").exists():
        reference = f'''<details class="document-fold reference"><summary><span>TextGrid 參考文字</span><small>原始公開標註 · 非 ASR 輸出</small></summary><div class="details-body">
<p class="notice">以下只列資料集中可解析到的<strong>非靜音片段</strong>與 speaker ID。它用來核對模型錯字，不代表 ASR 自己完成了講者分離，靜音段與重疊發言仍受原始標註及切分方式影響，不宜作為精準 WER 或完整會議結論。</p>
{md.render((folder/"reference-textgrid.md").read_text(encoding="utf-8"), prefix="reference")}</div></details>'''
    wiki = s["dataset"].startswith("WIKITONGUES")
    attribution = ('本頁與同資料夾的衍生文本依來源 CC BY-SA 的 attribution / share-alike 要求呈現，原始錄音／上傳作者依來源頁為 VerifiedCactus，後續提交至 WIKITONGUES；不是 MIT。'
                   if wiki else '原始 AISHELL-4 語料及文本依所屬來源條款。本 skill 程式 MIT；不把資料或衍生語音文稿宣稱整體 MIT。')
    body = [
        f'<main id="content" class="detail-main"><a class="back" href="../index.html#vault-demo">← 返回 vault 示範</a>',
        f'<div class="detail-heading"><span class="serial">/{h(s["index"])}</span><div><span class="eyebrow">{h(s["dataset"])} · SOURCE & DRAFT</span><h1>{h(s["title"])}</h1></div></div>',
        f'<p class="lead">{h(s["summary"])}</p>',
        '<span class="draft-pill">STATUS: DRAFT · 待人工核對</span>',
        source_bar(s),
        '<section class="quality-panel"><h2>這一頁能證明什麼？</h2>',
        f'<p>本頁保留實際 ASR 輸出與依其整理的草稿；不是記錄人聽打稿，更不是已核准決議。{h(s["quality_note"])}</p><p class="small-note">{h(box_note)}</p></section>',
        '<section class="detail-copy"><h2>資料描述</h2>',
        f'<dl class="source-description"><dt>場景</dt><dd>{h(s["setting"])}</dd><dt>語音來源</dt><dd>{h(s["source_authors"])}</dd><dt>原始全長</dt><dd>{h(s["original_meeting_length"])}</dd><dt>音訊格式</dt><dd>{h(s["audio_format"])}</dd><dt>發言者／標籤</dt><dd>{h(s["speaker_ids"])}</dd><dt>授權與標示</dt><dd>{h(s["source_license"])}</dd></dl>',
        f'<h3>如何取得音訊與重現</h3><p>本 repo 不附音檔。從上方原始資料來源取得，再以如下命令製作同型輸入。不要直接拿 TextGrid 文字冒充模型輸出。</p>{reproduce(s)}',
        '<div class="model-strip"><span>faster-whisper 1.2.1 | small</span><span>CTranslate2 4.9.4</span><span>CPU int8 · 4 threads</span><span>VAD + word timestamps</span></div>',
        f'<p class="small-note">language: zh · 未執行 pyannote / diarization。{h(s["segments"])} ASR segments；單次 elapsed {h(s["elapsed_seconds"])} sec，僅當時短音檔環境數字，不是完整語料基準。</p>',
        '<p class="attribution">' + h(attribution) + '</p></section>',
        '<section class="minutes-section"><div class="section-label"><span>01</span><h2>會議紀錄草稿</h2><small>依 actual ASR 整理 · 未自行核准</small></div><article class="markdown-body">',
        md.render(md.show_copy(draft), prefix="minutes"), '</article></section>',
        '<section id="transcript" class="transcript-section"><div class="section-label"><span>02</span><h2>逐字稿與參考文字</h2></div>',
        '<details class="document-fold" open><summary><span>完整 ASR 逐字稿</span><small>' + h(s["segments"]) + ' segments · 不修正辨識錯字</small></summary><div class="details-body">',
        '<p class="notice">時間戳與辨識文字保留模型輸出，不補造 Speaker。模型參數請見上方資料描述。</p>', transcript(s), '</div></details>',
        '<details class="raw-json"><summary>展開原始分段 JSON</summary><p class="small-note">此原始 JSON 保留實際 ASR 分段、words、時間戳及模型參數；公開版的 source_audio 換成原始語料路徑並加 publication_note，避免含開發機路徑。將來放私人語料前仍需另做路徑與敏感資訊審查。</p><pre><code>',
        h(json.dumps(original, ensure_ascii=False, indent=2)), '</code></pre></details>',
        reference,
        '<p class="end-note"><a href="../index.html">回到首頁</a> · <a href="#content">頁首 ↑</a></p></section></main>',
    ]
    return document(f'{s["title"]} · Meeting Record', s["id"], body, True)


REPRODUCTION_SECTION = """<section class=\"implementation\"><div><h2>有可重現的公開 snapshot。</h2><p><code>vault-example/</code> 是可 clone mirror；不需要 ASR venv 亦可重新生成 viewer。原檔並沒有被這次展示回寫。</p></div><pre><code>python3 scripts/build_site.py
python3 scripts/build_site.py --check</code></pre></section>"""


def index_page() -> str:
    data = vault_viewer.build_data(ROOT / 'vault-example', DATA, SAMPLES)
    return document(
        'Meeting Record · 用途、五步方法與 Obsidian vault',
        'index', [
            # Upper: purpose + workflow; cards callback unused and skip old layout.
            project_page.render_home(SITE, cards, workflow_items, h),
            vault_html.render_vault(data),
            '<!-- lone-defined footer no -->',
        ])



def render_home_page(vault: Path) -> str:
    """Single source-of-truth: primary purpose/method above, actual vault below."""
    data = vault_viewer.build_data(vault, DATA, SAMPLES)
    return document('Meeting Record · 用途、五步方法與 Obsidian vault', 'index', [
        project_page.render_home(SITE, cards, workflow_items, h),
        vault_html.render_vault(data),
        # already included source / intended statement near bottom at sourcefile
    ])


def _vault_for_build() -> Path:
    """Resolve explicit read-only vault or repo-contained mirror, not developer path."""
    if not ARGUMENTS.vault:
        return ROOT/'vault-example'
    path=Path(ARGUMENTS.vault).expanduser().resolve()
    if not path.is_dir():
        raise FileNotFoundError(f'Specified vault missing: {path} (nothing was written)')
    return path


def build() -> list[Path]:
    if len(SAMPLES) != 4: raise ValueError('Expected four known public samples')
    DOCS.mkdir(parents=True,exist_ok=True)
    for attribute in ('meetings','assets'):(DOCS/attribute).mkdir(exist_ok=True)
    (DOCS/'.nojekyll').touch()
    file_outputs = {}
    for sample in SAMPLES:
        required = [DATA/sample['id']/x for x in ('minutes.md','transcript.md','transcript.json')]
        for path in required:
            if not path.is_file():raise FileNotFoundError(f'Input metadata missing {path}')
            content=path.read_text(encoding='utf-8')
            if contains_home_path(content):raise ValueError(f'{path} includes local machine paths: fix/no publication')
        file_outputs[DOCS/'meetings'/f'{sample["id"]}.html'] = meeting_page(sample)
    data = vault_viewer.build_data(_vault_for_build(),DATA,SAMPLES)
    root_content=render_home_page(_vault_for_build())
    file_outputs[DOCS/'index.html']=root_content
    for path,content in file_outputs.items():
        path.write_text(content,encoding='utf-8')
    fallbacks=write_public_vault_files(data,document,DOCS)
    return list(file_outputs)+fallbacks


def check() -> None:
    """Freshness, all 15 HTML, actual segment count and all local dependency URLs."""
    from html.parser import HTMLParser
    from urllib.parse import urlsplit,unquote
    class Parser(HTMLParser):
        def __init__(self):
            super().__init__();self.urls=[];self.ids=[];self.events=[];self.scripts=[];self.stack=[]
        def handle_starttag(self,tag,attrs):
            pairs=dict(attrs)
            if 'id' in pairs:self.ids.append(pairs['id'])
            for key,value in attrs:
                if key in ('href','src'):self.urls.append((key,value or ''))
                elif key.startswith('on'):self.events.append(key)
            if tag=='script':self.scripts.append(pairs)
            if tag not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:
                self.stack.append(tag)
        def handle_endtag(self,tag):
            if tag in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:return
            if not self.stack or self.stack[-1]!=tag:
                raise AssertionError(f'Mismatched HTML end tag {tag}: {self.stack[-5:]}')
            self.stack.pop()
    assert len(SAMPLES)==4
    assert sum(len(json.loads((DATA/s['id']/'transcript.json').read_text())['segments']) for s in SAMPLES)==273
    for sample in SAMPLES:
        path=DOCS/'meetings'/f'{sample["id"]}.html'
        if path.read_text(encoding='utf-8')!=meeting_page(sample):raise AssertionError(f'Stale sample file {path}')
    expected_index=render_home_page(_vault_for_build())
    if (DOCS/'index.html').read_text(encoding='utf-8')!=expected_index:raise AssertionError('Stale vault/home HTML')
    data=vault_viewer.build_data(_vault_for_build(),DATA,SAMPLES)
    if data['counts']!={'index':2,'minutes':4,'transcript':4,'markdown':10}:raise AssertionError(data['counts'])
    assert len(data['files'])==10
    public_note_paths=sorted(str(p.relative_to(DOCS)) for p in (DOCS/'vault-docs').rglob('*.html'))
    assert len(public_note_paths)==10, public_note_paths
    for path in sorted(DOCS.rglob('*.html')):
        content=path.read_text(encoding='utf-8')
        if contains_home_path(content):raise AssertionError(f'User home location exposed: {path}')
        p=Parser();p.feed(content);p.close()
        if p.stack:raise AssertionError(f'Broken HTML ending in {path}: {p.stack[-4:]}')
        if p.events:raise AssertionError(f'Inline JS event handlers forbidden: {path}: {p.events}')
        if len(p.ids)!=len(set(p.ids)):raise AssertionError(f'Duplicate IDs in {path}')
        for kind,url in p.urls:
            dest=urlsplit(url)
            if not dest.path or dest.scheme:continue
            physical=(path.parent/unquote(dest.path)).resolve()
            # Query deep-links query file= is selected vault note rather than physical .md
            file_query = dict(item.split('=',1) for item in dest.query.split('&') if '=' in item).get('file')
            if file_query and file_query in {n['path'] for n in data['files']}:continue
            if not physical.is_file():
                if path.name in [f'{sample["id"]}.html' for sample in SAMPLES] and dest.path=='index.html' and file_query=='VAULT-WIKILINK':
                    # transitional private renderer fix pending one verified data-list
                    raise AssertionError(f'Known stale transcript placeholder: {path}: {url}')
                raise AssertionError(f'Relative resource missing {path}: {url}')
    print('OK: index + 4 sample detail pages + 10 public-vault static docs; all 273 ASR segments and resource links checked')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='Verify fresh output, links, full vault structure')
    parser.add_argument('--vault', help='Read-only source vault; never written back')
    ARGUMENTS = args = parser.parse_args()
    if args.check:
        check()
    else:
        paths = build()
        print(f'Built {len(paths)} pages: {DOCS}')
        for path in paths:
            print(path)
