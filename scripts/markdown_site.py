"""Dependency-free Markdown rendering for the published meeting examples.

Supports the subset used by this repo, escapes raw HTML and never executes
scripts. It is intentionally not a general CommonMark implementation.
"""
from __future__ import annotations

import html
import json
import re
from typing import Any
from urllib.parse import quote

WIKI_MAP = None

TABLE_DIVIDER = re.compile(r"^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?\s*$")
TIMESTAMP = re.compile(r"\[(\d{2}:\d{2}:\d{2})\s+-->\s+(\d{2}:\d{2}:\d{2})\](?:\s+(\S+):)?\s*(.*)")


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    match = re.match(r"^---\n(.*?)\n---\n?", text, re.DOTALL)
    if not match:
        return {}, text
    result = {}
    for line in match.group(1).splitlines():
        if ":" in line and not line[:1].isspace() and not line.startswith("#"):
            key, raw = line.split(":", 1)
            raw = raw.strip()
            try:
                value = json.loads(raw) if raw else ""
            except json.JSONDecodeError:
                value = raw
            result[key.strip()] = value
    return result, text[match.end():]


def inline(text: str) -> str:
    """Escape first and replace specific inline patterns with safe fragments."""
    held: list[str] = []

    def hold(fragment: str) -> str:
        held.append(fragment)
        return f"\x00{len(held)-1}\x00"

    text = re.sub(r"`([^`\n]+)`", lambda m: hold(f"<code>{esc(m.group(1))}</code>"), text)
    # Only http(s) and relative links become hrefs; javascript:/data: etc. stay plain text.
    text = re.sub(r"\[([^]]+)\]\(([^ )]+)\)", lambda m: hold(
        f'<a href="{esc(m.group(2))}">{esc(m.group(1))}</a>'
        if not re.match(r"[a-z][a-z0-9+.-]*:", m.group(2).strip(), re.I) or re.match(r"https?://", m.group(2).strip(), re.I)
        else esc(m.group(1))), text)

    def wiki(match: re.Match) -> str:
        pair = match.group(1).split("|",1)
        target, label = pair[0], pair[-1]
        # The builder fills in an exact vault map. Until then keep links
        # inert and visibly unresolved rather than manufacturing a URL.
        if WIKI_MAP is not None:
            href = WIKI_MAP.get(target)
            if not href:
                return hold(f'<span class="unresolved-wiki">{esc(label)}</span>')
            return hold(f'<a class="wiki" data-file="{esc(target)}" href="index.html?file={esc(href)}">{esc(label)}</a>')
        href = "#transcript" if target.endswith("transcript") else "wikitongues.html"
        return hold(f'<a class="wiki" href="{href}">{esc(label)}</a>')

    text = re.sub(r"\[\[([^]\n]+)\]\]", wiki, text)
    text = re.sub(r"\*\*([^*\n]+)\*\*", lambda m: hold(f"<strong>{esc(m.group(1))}</strong>"), text)
    text = re.sub(r"(?<![\"'=])(https?://[^\s<>「」]+)", lambda m: hold(
        f'<a href="{esc(m.group(1))}">{esc(m.group(1))}</a>'), text)
    text = esc(text)
    for i, fragment in enumerate(held):
        text = text.replace(f"\x00{i}\x00", fragment)
    return text


def table_row(line: str) -> list[str]:
    """A table cell may contain an Obsidian wikilink | text; keep its pipe protected."""
    links = []
    def preserve_wikilink(match):
        links.append(match.group(0))
        return "[[WIKI-PROTECTED-" + str(len(links)-1) + "]]"
    text = re.sub(r"\[\[(?:[^\[\]])+\]\]", preserve_wikilink, line.strip())
    cells = text.strip("|").split("|")
    restored = []
    for cell in cells:
        cell = cell.strip()
        for index, original_link in enumerate(links):
            cell = cell.replace("[[WIKI-PROTECTED-" + str(index) + "]]", original_link)
        restored.append(cell)
    return restored



def resolve_wiki_urls(rendered: str, link_map: dict[str, str]) -> str:
    """Resolve bracket-aware link map generated after Markdown render.

    The full title template's separator is a target '|', so inline() holds
    deeper tokens intact. Query strings are encoded as actual relative query
    URLs rather than unsafe raw .md paths under 'docs/'.
    """
    for target, mapped in link_map.items():
        rendered = rendered.replace(f'?file=[{target}]', '?file='+mapped)
    return rendered


def render(source: str, prefix: str = "h") -> str:
    _, body = frontmatter(source)
    lines = body.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            language = stripped[3:].strip().split()[0] if stripped[3:].strip() else ""
            block: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            if i == len(lines):
                raise ValueError("Unclosed fenced code block")
            i += 1
            cls = f' class="language-{esc(language)}"' if language else ""
            out.append(f"<pre><code{cls}>{esc(chr(10).join(block))}</code></pre>")
            continue
        heading = re.match(r"^(#{1,4})\s+(.+?)\s*$", line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2).strip()
            identifier = f"{prefix}-{i}"
            out.append(f'<h{level} id="{identifier}">{inline(title)}</h{level}>')
            i += 1
            continue
        if stripped.startswith(">"):
            while i < len(lines) and lines[i].strip().startswith(">"):
                content = lines[i].strip()[1:].lstrip()
                if re.match(r"^\[![^]]+\]", content):
                    content = re.sub(r"^\[![^]]+\]\s*", "", content)
                out.append(f'<aside class="note">{inline(content)}</aside>')
                i += 1
            continue
        timestamp = TIMESTAMP.fullmatch(stripped)
        if timestamp:
            # Each source segment has a stamp line and one text line. Keep them
            # together, but never concatenate the next segment's timestamp.
            utterance_text = timestamp.group(4)
            if not utterance_text and i + 1 < len(lines) and not TIMESTAMP.fullmatch(lines[i+1].strip()):
                utterance_text = lines[i+1].strip()
                i += 1
            speaker = f'<span class="speaker">{esc(timestamp.group(3))}</span>' if timestamp.group(3) else ""
            out.append('<div class="transcript-row"><span class="timestamp">' +
                       f'{timestamp.group(1)} <span class="range">→</span> {timestamp.group(2)}</span>' +
                       f'<span class="utterance">{speaker}{inline(utterance_text)}</span></div>')
            i += 1
            continue
        if i+1 < len(lines) and stripped.startswith("|") and TABLE_DIVIDER.fullmatch(lines[i+1]):
            headers = table_row(line)
            i += 2
            out.append('<div class="table-wrap"><table><thead><tr>' +
                       "".join(f"<th>{inline(c)}</th>" for c in headers) + "</tr></thead><tbody>")
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = (table_row(lines[i]) + [""]*len(headers))[:len(headers)]
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>")
                i += 1
            out.append("</tbody></table></div>")
            continue
        bullet = re.match(r"^(\s*)[-*+]\s+(.+)$", line)
        ordered = re.match(r"^(\s*)\d+[.)]\s+(.+)$", line)
        if bullet or ordered:
            match = bullet or ordered
            depth = len(match.group(1)) // 2
            content = match.group(2)
            checked = re.match(r"^\[([ xX])\]\s+(.*)$", content)
            if checked:
                is_checked = " checked" if checked.group(1).lower() == "x" else ""
                content = (f'<label class="task-placeholder"><input type="checkbox"{is_checked} disabled>' +
                           f'{inline(checked.group(2))}</label>')
                out.append(f'<p class="task depth-{min(depth,3)}">{content}</p>')
            else:
                out.append(f'<p class="list-item depth-{min(depth,3)}">{inline(content)}</p>')
            i += 1
            continue
        # A continuation of an indented bullet explainer. Keep it as a small
        # paragraph rather than accidentally joining the next list item.
        if line[:1].isspace() and out and (out[-1].startswith('<p class="list-item')):
            out.append(f'<p class="list-continuation">{inline(stripped)}</p>')
            i += 1
            continue
        paragraph: list[str] = []
        while i < len(lines) and lines[i].strip():
            current = lines[i]
            if re.match(r"^(#{1,4})\s", current) or current.strip().startswith((">", "```", "|", "[")):
                break
            if re.match(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)", current):
                break
            if i+1 < len(lines) and TABLE_DIVIDER.fullmatch(lines[i+1]):
                break
            paragraph.append(current.strip())
            i += 1
        if paragraph:
            out.append(f'<p>{inline(" ".join(paragraph))}</p>')
        else:
            # A standalone divider or unknown Markdown token is text, never raw HTML.
            out.append(f'<p>{inline(stripped)}</p>')
            i += 1
    return "\n".join(out)


def contains_home_path(text: str) -> bool:
    """Conservative detect Windows / POSIX user-home locations for public build."""
    return bool(re.search(r"(?:/home/|/Users/|[A-Za-z]:[/\\]Users[/\\])", text))


def sanitize_public_paths(source: str) -> str:
    """Replace private audio/attachment references without editing substantive MD.

    This runs only during publishing of an existing vault. Its original files
    never get written back. Wikiline wording remains complete where it isn't a
    local filepath. Public corpus source paths and titles are not stripped.
    """
    public_lines = []
    for line in source.splitlines():
        # Transcript's first title can be retained; wikilinks resolve by builder.
        if contains_home_path(line):
            public_lines.append('- 本機音訊／附件路徑：已於公開 demo 隱去；請依公開來源與重現說明取得原語料。')
        else:
            public_lines.append(line)
    return "\n".join(public_lines)


def clean_presentation(source: str) -> str:
    """Suppress machine-managed Obsidian comments, not the actual README/table."""
    return re.sub(r"<!--\s*(?:BEGIN|END)\s+MEETING-RECORD AUTOMATED INDEX\s+-->\n?", "", source)


def render_frontmatter(source: str) -> str:
    meta, body = frontmatter(source)
    if not meta:
        return ""
    pieces = []
    for key, value in meta.items():
        text = "、".join(value) if isinstance(value, list) else str(value)
        if key == "unresolved":
            value_text = "<br>".join(f"待補：{esc(v)}" for v in (value or []))
        elif key == "tags":
            value_text = " ".join(f'<span class="metadata-tag">{esc(v)}</span>' for v in (value or []))
        elif key == "status":
            value_text = f'<span class="metadata-status">{esc(text)}</span>'
        elif key == "open_actions":
            value_text = f'{esc(text)}（依 MD checkbox 計數，空白模板不代表已確認待辦）'
        else:
            value_text = esc(text)
        pieces.append(f'<div><dt>{esc(key)}</dt><dd>{value_text}</dd></div>')
    return '<details class="frontmatter-details" open><summary>Frontmatter metadata</summary><dl>' + ''.join(pieces) + '</dl></details>'


def show_copy(source: str) -> str:
    """Remove only verdicts strip... omit without changing body semantics."""
    _, body = frontmatter(source)
    body = re.sub(r"^.*逐字稿：\[\[.*$", "- 逐字稿：[本頁下方完整 ASR 逐字稿](#transcript)。", body, flags=re.MULTILINE)
    body = re.sub(r"^.*會議錄音：.*$", "- 會議錄音：公開 demo 僅提供原始語料來源與取樣說明，未內嵌音訊。", body, flags=re.MULTILINE)
    body = re.sub(r"^.*附件 \d+：.*$", "- 附件：先前測試的位置引用不進入本文，也未當成已讀取證據。", body, flags=re.MULTILINE)
    return sanitize_public_paths(body)
