"""Offline regression tests for site generation; live ASR/network is never called."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
import vault_viewer  # noqa: E402
import markdown_site as md  # noqa: E402


class MarkupAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open_tags = []
        self.class_stack = []
        self.transcript_nesting = 0
        self.transcript_count = 0
        self.ids = set()
        self.duplicate_ids = []
        self.urls = []
        self.event_attrs = []
        self.script_srcs = []
        self.script_types = []

    def handle_starttag(self, tag, attrs):
        if tag not in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}:
            self.open_tags.append(tag)
        self.class_stack.append([])
        for key, value in attrs:
            if key == "class":
                self.class_stack[-1] = value.split()
            if key == "id":
                if value in self.ids:
                    self.duplicate_ids.append(value)
                self.ids.add(value)
            if key in {"href","src"}:
                self.urls.append(value or "")
            if tag == "script":
                if key == "src": self.script_srcs.append(value or "")
                if key == "type": self.script_types.append(value or "")
            if key.startswith("on"):
                self.event_attrs.append(key)
            if key == "class" and "transcript-content" in value.split():
                self.transcript_nesting += 1
            elif key == "class" and "transcript-row" in value.split() and self.transcript_nesting:
                self.transcript_count += 1

    def handle_endtag(self, tag):
        if tag in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}:
            self.class_stack.pop()
            return
        classes = self.class_stack.pop()
        if not self.open_tags or self.open_tags[-1] != tag:
            raise AssertionError(f"Mismatched closing {tag}: {self.open_tags[-5:]}")
        self.open_tags.pop()
        if tag == "div" and "transcript-content" in classes:
            self.transcript_nesting -= 1

    def finish(self):
        self.close()
        if self.open_tags:
            raise AssertionError(f"Unclosed: {self.open_tags[-5:]}")


class MarkdownTest(unittest.TestCase):
    def test_short_stamp_combine_and_bold(self):
        t = '# t\n\n> [!warning] status: draft\n\n[00:00:01 --> 00:00:02]\nshort spoken text\n\n[00:00:03 --> 00:00:05] SPK-X: hello'
        out = md.render(t)
        self.assertGreater(out.index("short spoken text"), out.index("timestamp"))
        self.assertNotIn('</span></p><p>short spoken text', out)
        self.assertEqual(out.count('class="transcript-row"'), 2)
        self.assertIn('class="speaker"', out)

    def test_nested_list_fence_link_table_and_xss(self):
        t = '''## items

Parent **bold** `code`
  - nested one
  - nested two

| name | value |
|---|---|
| <b>unsafe</b> | [target](https://example.com?q=1) |

```bash
python3 <private-script>
```

[[foo-transcript|word]]'''
        out = md.render(t)
        self.assertIn('<table', out)
        self.assertIn('href="https://example.com?q=1"', out)
        self.assertIn('class="language-bash"', out)
        self.assertIn('&lt;private-script&gt;', out)
        self.assertNotIn('<b>unsafe', out)
        self.assertIn('href="#transcript"', out)
        self.assertNotIn('href="javascript:', md.render('[x](javascript:alert(1))').lower())
        self.assertNotIn('href=" javascript:', md.render('[x](JavaScript:alert(1))').lower())
        self.assertIn('href="../a.md"', md.render('[x](../a.md)'))
        with self.assertRaises(ValueError):
            md.render('```bash\nnot closed')

    def test_privacy_is_transformed_from_minutes_only(self):
        raw = '---\none: 1\n---\n# T\n- 會議錄音：/home/other/a.wav\n'
        self.assertNotIn('/home/other/a.wav', md.show_copy(raw))
        meta, body = md.frontmatter(raw)
        self.assertEqual(meta, {'one':1})
        self.assertIn('# T', body)


class OutputTest(unittest.TestCase):
    def test_all_public_documents_and_local_resources(self):
        all_html = list((ROOT/'docs').rglob('*.html'))
        labelled = [f.name for f in (ROOT/'docs'/'meetings').glob('*.html')]
        self.assertEqual(len(labelled), 4)
        self.assertEqual(len(list((ROOT/'docs'/'vault-docs').rglob('*.html'))), 10)
        note_documents = list((ROOT/'docs'/'vault-docs').rglob('*.html'))
        self.assertEqual(len(note_documents), 10)
        # Five HTML pages + ten Markdown-named, HTML-content offline displays.
        for path in all_html + note_documents:
            with self.subTest(path=str(path.relative_to(ROOT))):
                parser = MarkupAudit()
                content = path.read_text(encoding='utf-8')
                parser.feed(content)
                parser.finish()
                self.assertFalse(parser.duplicate_ids, path.name)
                self.assertFalse(parser.event_attrs, path.name)
                self.assertFalse([s for s in parser.script_srcs if s.startswith(('https:','http:','//'))], path.name)
                self.assertNotIn('src="https://', content)
                self.assertIn('Meeting Record', content)
                for url in parser.urls:
                    if not url:continue
                    u = urlsplit(url)
                    if u.scheme or not u.path: continue
                    target = (path.parent / unquote(u.path))
                    if target.suffix in ('', '.html', '.css', '.js', '.svg', '.md'):
                        self.assertTrue(target.exists(), f'{path.name} -> {url}; target={target}')
        index = (ROOT/'docs'/'index.html').read_text()
        self.assertIn('id="vault-demo"', index)
        self.assertIn('id="workflow"', index)
        self.assertEqual(index.count('class="workflow-step"'), 5)
        self.assertIn('src="assets/explorer.js"', index)
        self.assertNotIn('/home/kuan', index)
        expected_repo = json.loads((ROOT / 'site.json').read_text()).get('repository_url')
        if expected_repo:
            self.assertIn(f'href="{expected_repo}"', index)
            self.assertNotIn('專案 repo 尚未發布', index)
        else:
            self.assertIn('尚未發布', index)

    def test_vault_content_order_and_per_file_links(self):
        data = vault_viewer.build_data(ROOT/'vault-example', ROOT/'examples', build_site.SAMPLES)
        self.assertEqual(data['counts'], {'index':2,'minutes':4,'transcript':4,'markdown':10})
        # primary readme ordering has four visible wiki table rows, not a token split
        opening = next(n for n in data['files'] if n['path']=='README.md')
        self.assertEqual(opening['html_body'].count('class="wiki"'),4)
        self.assertNotIn('train-S]]', opening['html_body'])
        for note in data['files']:
            with self.subTest(file=note['path']):
                if note['kind']=='minutes':
                    self.assertTrue(note['related'], note['path'])
                    self.assertTrue(note['html_meta'])
        # multiple READMEs retain folder-local names; all four transcript IDs checked for APIs
        relationtypes = Counter(f['kind'] for f in data['tree'])
        self.assertEqual(relationtypes['minutes'],4)
        self.assertEqual(sum('child' in f for f in data['tree']),4)
        for file in data['tree']:
            if 'child' in file:
                self.assertEqual(file['related'],file['child']['path'])

        # Per-note maps: resolve against category, not root first
        source_notes = vault_viewer.read_vault(ROOT/'vault-example')
        expected_subfolder = next(n for n in source_notes if n['path']=='其他/README.md')
        maps = vault_viewer.wikilinks_in_current(expected_subfolder, {n['path'] for n in data['files']})
        for k,v in maps.items():self.assertTrue(v.startswith('其他/'), (k,v))
        self.assertEqual(len(list(data['files'])),10)

    def test_each_snapshot_is_fresh_and_surjective(self):
        subprocess.run([sys.executable, str(ROOT/'scripts'/'build_site.py')], cwd=ROOT, check=True, capture_output=True)
        self.assertEqual(sum(json.loads((ROOT/'examples'/s['id']/'transcript.json').read_text())['segments'].__len__() for s in build_site.SAMPLES),273)
        d=vault_viewer.build_data(ROOT/'vault-example',ROOT/'examples', build_site.SAMPLES)
        for note in d['files']:
            self.assertTrue((ROOT/'docs'/'vault-docs'/(note['path']+'.html')).is_file(), note['path'])
    def test_exact_asr_count_stamp_text_and_references(self):
        for sample in build_site.SAMPLES:
            name = sample['id']
            raw = json.loads((ROOT/'examples'/name/'transcript.json').read_text())
            content = (ROOT/'docs'/'meetings'/f'{name}.html').read_text()
            parser = MarkupAudit()
            parser.feed(content)
            parser.finish()
            self.assertEqual(len(raw['segments']), parser.transcript_count, name)
            self.assertIn('publication_note', raw)
            for segment in raw['segments']:
                # It may be represented once visibly and once in the raw JSON.
                self.assertIn(md.esc(segment['text'].strip()), content)
            if name == 'wikitongues':
                self.assertNotIn('TextGrid 參考文字', content)
                self.assertIn('CC BY-SA 4.0', content)
            else:
                self.assertIn('TextGrid 參考文字', content)

    def test_source_license_and_no_local_home_in_examples(self):
        for path in (ROOT/'examples').rglob('*'):
            if path.is_file() and path.suffix in {'.md','.json'}:
                text = path.read_text(encoding='utf-8')
                self.assertIsNone(re.search(r'(?:^|[\s"\'\[(])(?:/home/|/Users/|[A-Za-z]:[/\\]Users[/\\])', text), str(path))
        self.assertIsNone(build_site.SAMPLES[0].get('raw_audio_url'))

    def test_stale_rebuild_and_reject_private_home_path(self):
        r = subprocess.run([sys.executable, str(ROOT/'scripts'/'build_site.py'), '--check'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        sample = build_site.SAMPLES[0]
        source = ROOT/'examples'/sample['id']/'transcript.md'
        old = source.read_text()
        try:
            source.write_text(old + '\n/home/anotheruser/private.wav\n')
            with self.assertRaises(ValueError):
                build_site.build()
        finally:
            source.write_text(old)
        # The on-disk transcript is restored before generating any output.
        self.assertEqual(source.read_text(), old)

    def test_original_skill_unit_scripts_exist(self):
        for path in ['scripts/meeting_vault.py','scripts/transcribe.py','templates/minutes.md']:
            self.assertTrue((ROOT/path).is_file())
        for path in (ROOT/'docs').rglob('*.html'):
            self.assertTrue(path.stat().st_size > 1000, str(path))


if __name__ == '__main__':
    unittest.main()
