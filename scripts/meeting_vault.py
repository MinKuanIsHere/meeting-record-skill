#!/usr/bin/env python3
"""File-native Obsidian meeting vault; Python stdlib only, JSON stdout."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date as Date
from pathlib import Path

BEGIN = "<!-- BEGIN MEETING-RECORD AUTOMATED INDEX -->"
END = "<!-- END MEETING-RECORD AUTOMATED INDEX -->"
INTRO = """# 會議紀錄目錄

Markdown 會議紀錄以分類資料夾管理。`README.md` 與各分類索引可供 agent 先查詢，不必逐篇搜尋。

## 分類管理

- **實驗室週會**：研究進度、指導討論、實驗規劃。
- **論文紀錄**：碩論架構、文獻、實驗與寫作。
- **公司記錄**：公司內部會議、專案與協作。
- **其他／待分類**：無法可靠判斷的新主題。
- 使用者指定分類優先；其次沿用同系列會議，再依逐字稿判斷。不要因單一關鍵字無限建立分類。
- 跨領域內容使用標籤，不重複建立會議紀錄。分類信心不足時使用「待分類」。

## 使用與維護

- 紀錄預設為草稿；不清楚的資訊保留待確認，不虛構出席者、決議、負責人或期限。
- 每篇包含語音、逐字稿、摘要、討論主題、決議與 action items（如資料可辨識）。
- 檔名為 `YYYYMMDD-主題.md`；日期不明時為 `undated-主題.md`。
- 語音與 PDF、PPTX、DOCX 等附件只記錄來源路徑，不複製、不讀取其內容。
- 自動區塊內的索引由工具更新，其他手寫內容會保留。
- 以 Obsidian「開啟資料夾作為 vault」開啟此目錄；若此目錄已位於現有 vault，直接使用原 vault 即可。
"""


def json_output(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def yaml_string(value):
    return json.dumps(str(value), ensure_ascii=False)


def scalar(value, default=""):
    if value is None:
        return default
    return str(value).strip()


def as_list(value):
    if not value:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    return [str(part).strip() for part in value if str(part).strip()]


def clean_category(text):
    value = scalar(text, "待分類").strip()
    if not value or len(value) > 80 or value in {".", ".."}:
        raise ValueError("Category must be a nonempty folder name of at most 80 characters.")
    if any(ord(char) < 32 for char in value) or re.search(r'[\\/:*?"<>|\[\]#^]', value):
        raise ValueError("Category must be a single safe folder name, without path separators or link syntax.")
    return value


def slugify(text):
    value = re.sub(r"[^\w\s-]", "", scalar(text), flags=re.UNICODE).strip().lower()
    value = re.sub(r"[\s_]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    if not value:
        raise ValueError("Title must contain at least one letter, number, or CJK character.")
    return value[:60].rstrip("-")


def checked_date(text):
    value = scalar(text)
    if not value:
        raise ValueError("Use --date YYYY-MM-DD, or --date undated when the meeting date is genuinely unknown.")
    if value == "undated":
        return None
    try:
        return Date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Date must be YYYY-MM-DD or undated; never infer a meeting date from a source filename.") from exc


def relative_reference(path, root):
    """Stable vault-relative links; external sources retain their absolute path."""
    absolute = Path(path).expanduser().resolve()
    try:
        return absolute.relative_to(root).as_posix()
    except ValueError:
        return str(absolute)


def source_path(value):
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f"Source file does not exist or is not a regular file: {path}")
    if path.suffix.lower() == ".md" and not value.lower().endswith(".md"):
        raise ValueError("Source paths must be honest filenames.")
    return path


def existing_vault_parent(start):
    start = start.resolve()
    for parent in (start, *start.parents):
        if (parent / ".obsidian").is_dir() and not (parent / ".obsidian").is_symlink():
            return parent
    return None


def init_vault(args):
    if args.vault:
        vault = Path(args.vault).expanduser().resolve()
        # An explicit target may itself be a vault or a folder inside an existing vault.
        # Stop only at that target, or at the nearest *existing ancestor*, never at self.
        parent_vault = existing_vault_parent(vault.parent)
    else:
        cwd = Path(args.cwd or os.getcwd()).expanduser().resolve()
        parent_vault = existing_vault_parent(cwd)
        base = parent_vault or cwd
        vault = (base / "meeting-record").resolve()
    if vault.name == ".obsidian":
        raise ValueError("Do not initialize a meeting-record root directly inside the .obsidian configuration folder.")
    if vault.exists() and not vault.is_dir():
        raise ValueError(f"Vault location is not a directory: {vault}")
    vault.mkdir(parents=True, exist_ok=True)
    if not existing_vault_parent(vault):
        (vault / ".obsidian").mkdir(exist_ok=True)
    readme = vault / "README.md"
    if readme.exists():
        update_managed(readme, INTRO, "")
    else:
        readme.write_text(INTRO, encoding="utf-8")
    rebuild(vault)
    return {"ok": True, "vault": str(vault), "existing_parent_vault": str(parent_vault) if parent_vault else None}


def update_managed(path, prefix, block):
    """Append managed index or replace only its marked block; retain manual prose."""
    text = path.read_text(encoding="utf-8") if path.exists() else prefix
    managed = f"{BEGIN}\n{block.rstrip()}\n{END}\n"
    if BEGIN in text and END in text:
        start = text.index(BEGIN)
        finish = text.index(END, start) + len(END)
        text = text[:start] + managed.rstrip("\n") + text[finish:]
    else:
        text = text.rstrip() + "\n\n" + managed
    if not text.endswith("\n"):
        text += "\n"
    temporary = path.with_suffix(".md.tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def frontmatter(text):
    if not text.startswith("---\n"):
        return {}
    try:
        closing = text.index("\n---\n", 4)
    except ValueError:
        return {}
    result = {}
    for line in text[4:closing].splitlines():
        if ":" not in line or line[:1].isspace() or line.lstrip().startswith("#"):
            continue
        key, raw = line.split(":", 1)
        raw = raw.strip()
        value = raw
        try:
            value = json.loads(raw) if raw else ""
        except (json.JSONDecodeError, TypeError):
            if raw.lower() == "null":
                value = None
            elif raw.startswith("[") and raw.endswith("]"):
                value = [entry.strip().strip("'\"") for entry in raw[1:-1].split(",") if entry.strip()]
        result[key.strip()] = value
    return result


def markdown_escape(value):
    return scalar(value).replace("|", "\\|").replace("\n", " ")


def meeting_files(vault, allowed_category=None):
    if not vault.is_dir():
        raise ValueError(f"Vault is not initialized: {vault}")
    files = []
    for directory in vault.iterdir():
        if not directory.is_dir() or directory.name.startswith("."):
            continue
        if directory.is_symlink():
            raise ValueError(f"Refusing to index a symlinked category folder: {directory}")
        category = clean_category(directory.name)
        if allowed_category is not None and category != allowed_category:
            continue
        for source in directory.glob("*.md"):
            if source.is_symlink() or not source.is_file():
                continue
            if source.name == "README.md" or source.stem.endswith("-transcript"):
                continue
            item = {"file": source, "metadata": frontmatter(source.read_text(encoding="utf-8"))}
            item["metadata"].setdefault("category", category)
            item["metadata"].setdefault("title", source.stem)
            files.append(item)
    files.sort(key=lambda item: (scalar(item["metadata"].get("date")), item["metadata"].get("title", "")), reverse=True)
    return files


def rows(items, category=None):
    lines = ["## 最近會議", "", "| 日期 | 會議 | 分類 | 摘要 | 標籤 | 未結待辦 | 待補資料 |", "|---|---|---|---|---|---:|---|"]
    if not items:
        lines.extend(["| — | 尚無會議紀錄 | — | 等待匯入第一場會議。 | — | 0 | — |"])
    for item in sorted(items, key=lambda entry: (bool(scalar(entry["metadata"].get("date"))), scalar(entry["metadata"].get("date")), scalar(entry["metadata"].get("title"))), reverse=True):
        metadata = item["metadata"]
        title = scalar(metadata.get("title"), item["file"].stem)
        safe_title = title.replace("|", "\\|")
        link = item["file"].relative_to(vault_for(item)).with_suffix("").as_posix()
        link = f"[[{link}|{safe_title}]]" if category is None else f"[[{item['file'].stem}|{safe_title}]]"
        unresolved = as_list(metadata.get("unresolved"))
        lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            markdown_escape(metadata.get("date") or "undated"), link,
            markdown_escape(metadata.get("category")), markdown_escape(metadata.get("summary") or "未提供摘要"),
            markdown_escape("、".join(as_list(metadata.get("tags"))) or "—"),
            markdown_escape(metadata.get("open_actions") or 0),
            markdown_escape("；".join(unresolved) if unresolved else "—")))
    return "\n".join(lines)


def vault_for(item):
    return item["file"].parent.parent


def rebuild(vault, category=None):
    items = meeting_files(vault)
    if category is not None:
        subset = [item for item in items if item["metadata"]["category"] == category]
        (vault / category).mkdir(exist_ok=True)
        update_managed(vault / category / "README.md", f"# {category}\n", rows(subset, category))
        return
    update_managed(vault / "README.md", INTRO, rows(items))
    categories = sorted({item["file"].parent.name for item in items})
    for folder in [directory for directory in vault.iterdir() if directory.is_dir() and not directory.name.startswith(".") and not directory.is_symlink()]:
        subset = [item for item in items if item["file"].parent == folder]
        update_managed(folder / "README.md", f"# {folder.name}\n", rows(subset, folder.name))
    return {"ok": True, "vault": str(vault), "meeting_count": len(items), "categories": categories}


def archive(args):
    vault = Path(args.vault).expanduser().resolve()
    meeting_date = checked_date(args.date)
    category = clean_category(args.category)
    title = scalar(args.title)
    if not title or len(title) > 160 or "\n" in title:
        raise ValueError("Title must be a single nonempty line of at most 160 characters.")
    slug = slugify(args.slug or title)
    prefix = f"{meeting_date:%Y%m%d}" if meeting_date else "undated"
    target = vault / category / f"{prefix}-{slug}.md"
    transcript_target = target.with_name(f"{prefix}-{slug}-transcript.md")
    if target.exists() or transcript_target.exists():
        raise ValueError(f"Meeting already exists; refusing to overwrite: {target}")
    minutes = source_path(args.minutes)
    transcript = source_path(args.transcript) if args.transcript else None
    audio = source_path(args.audio) if args.audio else None
    attachments = [source_path(value) for value in args.attachment]
    tags = as_list(args.tags)
    unresolved = args.unresolved.copy()
    if not transcript:
        unresolved.append("逐字稿未提供")
    if not audio:
        unresolved.append("會議錄音來源未提供")
    if not meeting_date:
        unresolved.append("會議日期不明")
    vault.mkdir(parents=True, exist_ok=True)
    if not vault.is_symlink() and not existing_vault_parent(vault):
        (vault / ".obsidian").mkdir(exist_ok=True)
    minutes_text = minutes.read_text(encoding="utf-8").strip()
    if minutes_text.startswith("---\n"):
        # Do not duplicate untrusted frontmatter; retain the actual minutes body.
        try:
            minutes_text = minutes_text[minutes_text.index("\n---\n", 4) + 5:].strip()
        except ValueError:
            raise ValueError("Input minutes have an unclosed YAML frontmatter block.")
    if not minutes_text:
        raise ValueError("Input minutes are empty; no content will be fabricated.")
    body = """---
meeting-record-schema: 1
title: {title}
date: {date}
category: {category}
tags: [{tags}]
status: draft
summary: {summary}
open_actions: {actions}
unresolved: [{unresolved}]
---
> [!warning] 草稿，待人工確認
> 本紀錄由 AI 整理；不清楚或缺乏證據的欄位不可當作已確認事實。

{minutes}

## 來源與原始資料

- 逐字稿：{transcript}
- 會議錄音：{audio}
""".format(
        title=yaml_string(title), date=meeting_date.isoformat() if meeting_date else "null",
        category=yaml_string(category), tags=", ".join(yaml_string(tag) for tag in tags),
        summary=yaml_string(scalar(args.summary, title)),
        actions=len(re.findall(r"^\s*- \[ \]", minutes_text, re.MULTILINE)),
        unresolved=", ".join(yaml_string(value) for value in unresolved),
        minutes=minutes_text,
        transcript=f"[[{transcript_target.stem}|逐字稿]]" if transcript else "未提供，無法由現有資料確認",
        audio=relative_reference(audio, vault) if audio else "未提供，無法由現有資料確認")
    for number, attachment in enumerate(attachments, 1):
        body += f"- 附件 {number}：{relative_reference(attachment, vault)}\n"
    body += "\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        target.write_text(body, encoding="utf-8")
        if transcript:
            transcript_text = transcript.read_text(encoding="utf-8")
            transcript_text = f"---\ntranscript-for: {yaml_string(target.stem)}\n---\n\n# 逐字稿\n\n- 原始音檔：{relative_reference(audio, vault) if audio else '未提供，無法由現有資料確認'}\n- 會議紀錄：[[{target.stem}|{title}]]\n\n{transcript_text}\n"
            transcript_target.write_text(transcript_text, encoding="utf-8")
        rebuild(vault)
    except Exception:
        target.unlink(missing_ok=True)
        if transcript:
            transcript_target.unlink(missing_ok=True)
        raise
    return {"ok": True, "minutes": str(target), "transcript": str(transcript_target) if transcript else None, "category": category, "unresolved": unresolved}


def search(vault, query):
    original_query = query.strip()
    terms = original_query.casefold().split()
    if not terms:
        raise ValueError("Search query cannot be empty.")
    matches = []
    for item in meeting_files(vault):
        metadata = item["metadata"]
        haystack = " ".join(str(metadata.get(key, "")) for key in ("title", "category", "tags", "summary")).casefold()
        if all(term in haystack for term in terms):
            matches.append({"title": scalar(metadata.get("title")), "date": metadata.get("date") or "undated", "category": metadata.get("category"), "tags": as_list(metadata.get("tags")), "summary": metadata.get("summary"), "path": str(item["file"]), "unresolved": as_list(metadata.get("unresolved"))})
    return {"ok": True, "query": original_query, "results": matches}


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Initialize using an explicit vault or the agent working directory.")
    init.add_argument("--cwd", type=Path)
    init.add_argument("--vault")
    archive_parser = commands.add_parser("archive", help="Archive LLM-reviewed Markdown and transcript without reading attachments.")
    archive_parser.add_argument("--vault", required=True)
    archive_parser.add_argument("--minutes", required=True)
    archive_parser.add_argument("--transcript")
    archive_parser.add_argument("--audio")
    archive_parser.add_argument("--attachment", action="append", default=[])
    archive_parser.add_argument("--date", required=True, help="YYYY-MM-DD or undated; never substituted from filename/mtime.")
    archive_parser.add_argument("--title", required=True)
    archive_parser.add_argument("--category", default="待分類")
    archive_parser.add_argument("--summary", default="")
    archive_parser.add_argument("--tags", default="")
    archive_parser.add_argument("--unresolved", action="append", default=[])
    archive_parser.add_argument("--slug")
    for name in ("rebuild-index", "search"):
        sub = commands.add_parser(name)
        sub.add_argument("--vault", required=True)
        if name == "search":
            sub.add_argument("--query", required=True)
    return root


def main():
    args = parser().parse_args()
    try:
        if args.command == "init":
            result = init_vault(args)
        elif args.command == "archive":
            result = archive(args)
        elif args.command == "rebuild-index":
            result = rebuild(Path(args.vault).expanduser().resolve())
        elif args.command == "search":
            result = search(Path(args.vault).expanduser().resolve(), args.query)
        json_output(result)
        return 0
    except (ValueError, OSError) as exc:
        json_output({"ok": False, "error": str(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
