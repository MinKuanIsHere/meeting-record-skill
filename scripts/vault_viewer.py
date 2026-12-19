"""Read-only Markdown vault to serialized HTML for the static public viewer.

Only explicit .md regular files are read. No source vault, audio, or attachment
is written into the public mirror. Link resolution is per source file folder.
Source-like auxiliary JSON / TextGrid remain outside the actual vault tree.
"""
from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from typing import Any
from collections import Counter
import markdown_site as md
WIKI = re.compile(r"\[\[([^[\]\n]+)]]")
KINDS = ('path', 'folder', 'stem', 'kind', 'related', 'title', 'meta')


def read_vault(vault: Path) -> list[dict[str, Any]]:
    if not vault.is_dir():
        raise FileNotFoundError(f'Vault missing: {vault}')
    vault = vault.resolve()
    notes = []
    for file in sorted(vault.rglob('*.md')):
        if file.is_symlink() or not file.is_file():
            continue
        relative = file.relative_to(vault)
        if any(part.startswith('.') for part in relative.parts):
            continue
        if file.suffix != '.md':
            raise ValueError(f'Non-Markdown suffix: {file}')
        try:
            file.resolve().relative_to(vault)
        except ValueError as e:
            raise ValueError(f'Note path escaped the specified vault: {file}') from e
        path = relative.as_posix()
        content = md.sanitize_public_paths(file.read_text(encoding='utf-8'))
        if not content.strip():
            raise ValueError(f'Blank vault note: {path}')
        meta, _ = md.frontmatter(content)
        is_transcript = relative.stem.endswith('-transcript')
        kind = 'index' if relative.stem == 'README' else 'transcript' if is_transcript else 'minutes'
        folder = relative.parent.as_posix() if str(relative.parent) != '.' else ''
        related = None
        if kind != 'index':
            stem = relative.stem.removesuffix('-transcript') if is_transcript else relative.stem
            if is_transcript and isinstance(meta.get('transcript-for'), str):
                stem = meta['transcript-for']
            candidate = str(PurePosixPath(relative.parent, stem + ('.md' if is_transcript else '-transcript.md')))
            if (vault / candidate).is_file():
                related = candidate
        notes.append(dict(path=path, folder=folder, stem=relative.stem, kind=kind,
                          related=related, meta=meta, source=content,
                          title=meta.get('title', path) if kind == 'index' else meta.get('title', relative.stem)))
    if not notes:
        raise FileNotFoundError(f'No public Markdown until {vault}')
    if 'README.md' not in {n['path'] for n in notes}:
        raise ValueError('Root index is required: README.md')
    if len({n['path'].lower() for n in notes}) != len(notes):
        raise ValueError('Vault note names are ambiguous ignoring case')
    for note in notes:
        if note['kind'] == 'minutes' and not note['related']:
            raise ValueError(f'Missing matching transcript for {note["path"]}')
    return notes


def wikilinks_in_current(note, paths):
    """Resolve full paths, same-directory stems, then unique NoteIDs."""
    result = {}
    current_folder = PurePosixPath(note['path']).parent
    for token in WIKI.findall(note['source']):
        target = token.split('|', 1)[0]
        candidates = [target if target.endswith('.md') else target + '.md']
        if '/' not in target:
            candidates.append(str(current_folder / candidates[0]))
        matches = sorted(p for p in paths if PurePosixPath(p).stem == target)
        if len(matches) == 1:
            candidates.extend(matches)
        known = next((x for x in candidates if x in paths), None)
        if not known:
            raise ValueError(f'Unresolved wikilink in {note["path"]}: {token}')
        result[target] = known
    return result


def main_case(path: str) -> str:
    return path.removesuffix('.md').removesuffix('-transcript')


def _case_order(notes) -> dict[str, int]:
    root = next(note for note in notes if note['path'] == 'README.md')
    root_paths = {note['path'] for note in notes}
    ordering = []
    for token in WIKI.findall(root['source']):
        target = token.split('|', 1)[0]
        if '/' not in target:
            continue
        full = target if target.endswith('.md') else target + '.md'
        if full in root_paths:
            ordering.append(main_case(full))
    return dict((value, i) for i, value in enumerate(ordering))


def build_data(vault: Path, examples: Path, samples: list[dict[str, Any]]):
    """Build safe repeat-execute model, reading public metadata and real files."""
    notes = read_vault(vault)
    paths = {n['path'] for n in notes}
    links = {n['path']: wikilinks_in_current(n, paths) for n in notes}
    metadata_manifest = {s['archive_prefix']: s for s in samples}
    extras = {}
    for note in notes:
        prefix = note['meta'].get('transcript-for') if note['kind']=='transcript' else main_case(note['stem'])
        found = metadata_manifest.get(prefix)
        if found:
            note['sample_id'] = found['id']
            note['sample_meta'] = found
            data = {
                'asrJSON': (examples / found['id'] / 'transcript.json').read_text(encoding='utf-8'),
                'dataset': found,
                'mainSampleId': found['id'],
            }
            ref = examples / found['id'] / 'reference-textgrid.md'
            if ref.is_file():
                data['referenceTitle'] = 'TextGrid（原始語料參考；不是 ASR speaker diarization）'
                data['referenceHTML'] = md.render(ref.read_text(encoding='utf-8'), prefix='reference')
            extras[note['path']] = data
    # First root README, then folder/group READMEs, cases in README sequence and tx nested.
    order = _case_order(notes)
    def key(n):
        return (
            0 if n['path'] == 'README.md' else 1 if n['kind'] == 'index' else 2,
            n['folder'], order.get(main_case(n['path']), len(order)),
            1 if n['kind'] == 'transcript' else 0, n['path']
        )
    notes.sort(key=key)
    public_notes = []
    for note in notes:
        md.WIKI_MAP = links[note['path']]
        public = {k: note[k] for k in KINDS}
        source = md.clean_presentation(note.pop('source'))
        public['html_body'] = md.render(source, prefix='doc')
        public['html_meta'] = md.render_frontmatter(source)
        if note.get('sample_id'):
            public['sample_id'] = note['sample_id']
            public['sample_meta'] = note['sample_meta']
        public_notes.append(public)
    # Tree does not pretend that any transcripts were reparented. It only groups
    # the two reciprocal note paths for easier reading of public cases.
    seen_tree = set()
    tree = []
    for note in public_notes:
        if note['path'] in seen_tree:
            continue
        seen_tree.add(note['path'])
        entry = {k: note[k] for k in ('path','stem','folder','kind','related','title')}
        pair = next((n for n in public_notes if n['path'] == note['related']),None)
        if note['kind']=='minutes' and pair:
            entry['child']={k:pair[k] for k in ('path','stem','folder','kind')}
            seen_tree.add(pair['path'])
        tree.append(entry)
    result = {
        'version':1, 'title':'meeting-record','default':'README.md',
        'files':public_notes,'tree':tree,'extras':extras,
        'wikis':{key:dest for mapping in links.values() for key,dest in mapping.items()},
        'counts':dict(Counter(n['kind'] for n in public_notes)),
        'status':'read-only public mirror; no write-back','audio':'not bundled',
    }
    result['counts']['markdown']=len(public_notes)
    if md.contains_home_path(json.dumps(result,ensure_ascii=False)):
        raise ValueError('Cannot embed private home directories in public payload')
    return result
