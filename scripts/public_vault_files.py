"""One HTML page per vault Markdown path for non-JS browsing.

All hrefs below are relative to this physical nested document. Source-level
wikilink URLs contain only the resolved vault mapping, so @data-file can be
removed while full target path gets the sibling directory context applied.
"""
from pathlib import Path
import html
import re


def public_href(note, path):
    prefix = '../' * (len(Path(note['path']).parts) - 1)
    # Input path is a real Markdown vault file; physical preview requires.html.
    return prefix + path + '.html'


def index_href(note):
    return '../' * len(Path(note['path']).parts) + 'index.html#vault-demo'


def rewrite_wikis(note, content, data):
    # Escape-token's origin is a source directory grouping. Absolute name can
    # be unique by basename; source builder already validated actual paths.
    mapping = {
        n['stem']: n['path'] for n in data['files']
    }
    paths = {f['path'] for f in data['files']}
    def url(match):
        token = match.group(1)
        if token in paths:
            path = token
        else:
            folder = note['folder']
            candidate = folder + '/' + token if folder else token
            if candidate not in paths:
                if not token.endswith('.md'):
                    bare = token.removesuffix('.md')
                    if bare in mapping:
                        candidate = mapping[bare]
            if candidate not in paths and not token.endswith('.md'):
                candidate += '.md'
            path = candidate
        if path not in paths:
            # The read-only fallback is aborted on malformed index mapping;
            # main runtime builder fails earlier; do not silently ship a 404.
            raise ValueError(f'Local HTML wikilink missing for {note["path"]}: {token}')
        return f'href="{html.escape(public_href(note,path),quote=True)}"'
    return re.sub(r'href="index\.html\?file=([^"]+)"', url, content)


def write_public_vault_files(data, document, docs):
    outputs=[]
    for legacy_markdown_named_html in (docs / 'vault-docs').rglob('*.md'):
        # Public fallback retains full original path + the actual output type.
        legacy_markdown_named_html.unlink()
    for note in data['files']:
        path = docs / 'vault-docs' / (note['path'] + '.html')
        path.parent.mkdir(parents=True,exist_ok=True)
        note_body = rewrite_wikis(note,note['html_body'],data)
        left=[]
        for other in data['files']:
            url=html.escape(public_href(note,other['path']),quote=True)
            left.append(f'<li><a href="{url}">{html.escape(other["path"])}</a></li>')
        related=''
        if note['related']:
            pair=html.escape(public_href(note,note['related']),quote=True)
            related=f'<p><a class="related-note" href="{pair}">↔ 開啟對應主文／逐字稿</a></p>'
        content=[
            '<main id="content" class="detail-main vault-fallback-page">',
            f'<p><a href="{index_href(note)}">← 返回 vault 首頁索引</a></p>',
            f'<h1>{html.escape(note["path"])}</h1>',
            '<p class="footnote">以下是公開 vault 的 read-only Markdown 鏡映。原始 git 檔不會被同步／修改，內容仍限草稿用途。</p>',
            related,note['html_meta'],
            '<article class="markdown-body vault-markdown">'+note_body+'</article>',
            '<section class="browser-static-note"><h2>真實 markdown 目錄</h2>',
            '<p>此為沒有 JavaScript 的離線可讀版；同一份原始 Markdown 資料在自動產生的 HTML 中呈現，並不表示額外建立文件夾。</p>',
            f'<details><summary>全部 {len(data["files"])} 份 Markdown</summary><ul>',
            ''.join(left),'</ul></details></section>',
            f'<p><a href="{index_href(note)}">返回 vault 根索引 ↑</a></p></main>'
        ]
        outputs.append(path)
        path.write_text(document(note['title']+" · Meeting Record",note['path'],content,True),encoding='utf-8')
    return outputs
