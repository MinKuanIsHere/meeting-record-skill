"""Integration tests for the stdlib meeting-record vault tool."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOOL = ROOT / "meeting_vault.py"


def run(*args):
    result = subprocess.run(
        [sys.executable, str(TOOL), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8",
    )
    return result, result.stdout + result.stderr


class MeetingVaultTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = Path(tempfile.mkdtemp(prefix="meeting-record-test-"))
        self.addCleanup(shutil.rmtree, self.tempdir, ignore_errors=True)
        self.workspace = self.tempdir / "workspace with spaces"
        self.workspace.mkdir()

    def test_init_defaults_to_cwd_and_is_idempotent(self):
        result, output = run("init", "--cwd", self.workspace)
        self.assertEqual(result.returncode, 0, output)
        data = json.loads(result.stdout)
        vault = self.workspace / "meeting-record"
        self.assertEqual(Path(data["vault"]), vault)
        self.assertTrue((vault / ".obsidian").is_dir())
        self.assertIn("分類管理", (vault / "README.md").read_text(encoding="utf-8"))
        result, output = run("init", "--cwd", self.workspace)
        self.assertEqual(result.returncode, 0, output)
        self.assertEqual(len(list(vault.rglob("README.md"))), 1)

    def test_init_does_not_overwrite_existing_readme(self):
        vault = self.workspace / "meeting-record"
        vault.mkdir()
        (vault / "README.md").write_text("使用者說明\n", encoding="utf-8")
        result, output = run("init", "--cwd", self.workspace)
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("使用者說明", (vault / "README.md").read_text(encoding="utf-8"))
        self.assertIn("最近會議", (vault / "README.md").read_text(encoding="utf-8"))

    def test_init_uses_explicit_vault_without_nesting(self):
        explicit = self.tempdir / "My Vault"
        result, output = run("init", "--vault", explicit)
        self.assertEqual(result.returncode, 0, output)
        self.assertTrue((explicit / "README.md").is_file())
        self.assertFalse((explicit / "meeting-record").exists())

    def test_init_explicit_subdirectory_of_obsidian_vault_is_a_folder_not_nested_vault(self):
        outer = self.tempdir / "Existing Vault"
        (outer / ".obsidian").mkdir(parents=True)
        result, output = run("init", "--vault", outer / "meeting-record")
        self.assertEqual(result.returncode, 0, output)
        self.assertFalse((outer / "meeting-record" / ".obsidian").exists())

    def test_init_rejects_managed_root_named_obsidian_config(self):
        result, output = run("init", "--vault", self.tempdir / "unsafe" / ".obsidian")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(".obsidian", output)

    def test_init_uses_existing_parent_obsidian_vault(self):
        (self.workspace / ".obsidian").mkdir()
        result, output = run("init", "--cwd", self.workspace / "subfolder")
        self.assertEqual(result.returncode, 0, output)
        self.assertEqual(json.loads(result.stdout)["vault"],
                         str(self.workspace / "meeting-record"))

    def test_archive_preserves_only_attachment_references_and_builds_index(self):
        vault = self.tempdir / "vault"
        audio = self.workspace / "meeting audio.m4a"
        audio.write_bytes(b"audio")
        attachment = self.workspace / "slides.pdf"
        attachment.write_bytes(b"not read")
        transcript = self.workspace / "transcript.md"
        transcript.write_text("# 逐字稿\n\n[00:00:00]\n測試逐字稿。\n", encoding="utf-8")
        minutes = self.workspace / "minutes.md"
        minutes.write_text(
            "# RAG 研究週會\n\n- 日期：2026年6月7日（星期日）\n\n"
            "## 摘要\n\n討論檢索。\n\n## 決議事項\n\n尚無決議。\n\n"
            "## Action items\n\n尚無待辦事項。\n", encoding="utf-8")
        result, output = run(
            "archive", "--vault", vault, "--minutes", minutes,
            "--transcript", transcript, "--attachment", audio,
            "--attachment", attachment, "--date", "2026-06-07",
            "--title", "RAG 研究進度", "--category", "實驗室週會",
            "--summary", "評估 RAG 檢索。", "--tags", "rag,研究",
        )
        self.assertEqual(result.returncode, 0, output)
        data = json.loads(result.stdout)
        target = vault / "實驗室週會" / "20260607-rag-研究進度.md"
        self.assertTrue(target.is_file())
        body = target.read_text(encoding="utf-8")
        self.assertNotIn(b"not read".decode(), body)
        self.assertIn(str(attachment.resolve()), body)
        self.assertIn(str(audio.resolve()), body)
        self.assertIn("草稿，待人工確認", body)
        self.assertIn("[[20260607-rag-研究進度-transcript|", body)
        index = (vault / "README.md").read_text(encoding="utf-8")
        self.assertIn("評估 RAG 檢索。", index)
        self.assertIn("[[實驗室週會/20260607-rag-研究進度|RAG 研究進度]]", index)
        self.assertIn("[[20260607-rag-研究進度|", (vault / "實驗室週會" / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(attachment.read_bytes(), b"not read")
        self.assertIn("draft", body)
        self.assertIn("open_actions: 0", body)
        self.assertIn("unresolved: [\"會議錄音來源未提供\"]", body)

    def test_transcript_can_include_external_original_audio(self):
        vault = self.tempdir / "vault"
        minutes = self.workspace / "m.md"
        minutes.write_text("# 中文會議\n", encoding="utf-8")
        transcript = self.workspace / "t.md"
        transcript.write_text("# 逐字稿\n\n這是測試。\n", encoding="utf-8")
        audio = self.workspace / "音檔.wav"
        audio.write_bytes(b"audio")
        result, output = run("archive", "--vault", vault, "--minutes", minutes,
                            "--transcript", transcript, "--audio", audio,
                            "--date", "2026-06-07", "--title", "測試", "--category", "其他")
        self.assertEqual(result.returncode, 0, output)
        saved = vault / "其他" / "20260607-測試-transcript.md"
        self.assertIn(str(audio.resolve()), saved.read_text(encoding="utf-8"))

    def test_missing_attachment_aborts_without_partial_minutes(self):
        vault = self.tempdir / "vault"
        vault.mkdir()
        minutes = self.workspace / "minutes.md"
        minutes.write_text("# 議程", encoding="utf-8")
        (vault / "README.md").write_text("原始內容\n", encoding="utf-8")
        result, output = run("archive", "--vault", vault, "--minutes", minutes,
                            "--attachment", self.workspace / "missing.pdf",
                            "--date", "2026-01-01", "--title", "測試", "--category", "其他")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((vault / "其他").exists())
        self.assertNotIn("BEGIN", (vault / "README.md").read_text(encoding="utf-8"))

    def test_missing_audio_and_transcript_gaps_are_explicit(self):
        vault = self.tempdir / "vault"
        minutes = self.workspace / "m.md"
        minutes.write_text("# Test\n", encoding="utf-8")
        result, output = run("archive", "--vault", vault, "--minutes", minutes,
                            "--date", "2026-06-07", "--title", "missing", "--category", "其他")
        self.assertEqual(result.returncode, 0, output)
        body = (vault / "其他" / "20260607-missing.md").read_text(encoding="utf-8")
        self.assertIn("逐字稿：未提供，無法由現有資料確認", body)
        self.assertIn("會議錄音：未提供，無法由現有資料確認", body)

    def test_archive_refuses_duplicate_or_overwrite(self):
        vault = self.tempdir / "vault"
        minutes = self.workspace / "m.md"
        minutes.write_text("# 測試\n", encoding="utf-8")
        args = ("archive", "--vault", vault, "--minutes", minutes,
                "--date", "2026-06-07", "--title", "測試", "--category", "其他")
        result, output = run(*args)
        self.assertEqual(result.returncode, 0, output)
        result, output = run(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", output)

    def test_archive_rejects_unsafe_category(self):
        minutes = self.workspace / "m.md"
        minutes.write_text("# test", encoding="utf-8")
        result, output = run(
            "archive", "--vault", self.tempdir / "vault", "--minutes", minutes,
            "--category", "../escape", "--date", "2026-06-07", "--title", "x")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.tempdir / "escape").exists())

    def test_explicit_undated_gets_explicit_filename(self):
        minutes = self.workspace / "m.md"
        minutes.write_text("# Test", encoding="utf-8")
        vault = self.tempdir / "vault"
        result, output = run("archive", "--vault", vault, "--minutes", minutes,
                             "--date", "undated", "--title", "未定期會議", "--category", "其他")
        self.assertEqual(result.returncode, 0, output)
        self.assertTrue((vault / "其他" / "undated-未定期會議.md").exists())
        result, output = run("rebuild-index", "--vault", vault)
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("undated", (vault / "README.md").read_text(encoding="utf-8"))

    def test_rebuild_index_and_search_use_yaml(self):
        vault = self.tempdir / "vault"
        category = vault / "實驗室週會"
        category.mkdir(parents=True)
        (category / "20260607-rag.md").write_text("""---
title: RAG 研究進度
date: 2026-06-07
category: 實驗室週會
tags: [rag, 研究]
summary: 評估 RAG 檢索。
status: draft
open_actions: 2
unresolved: [發言者不明]
---
# RAG 研究進度
""", encoding="utf-8")
        result, output = run("rebuild-index", "--vault", vault)
        self.assertEqual(result.returncode, 0, output)
        index = (vault / "README.md").read_text(encoding="utf-8")
        self.assertIn("評估 RAG 檢索。", index)
        self.assertIn("[[實驗室週會/20260607-rag|RAG 研究進度]]", index)
        self.assertIn("| 2 |", index)
        result, output = run("search", "--vault", vault, "--query", "RAG")
        self.assertEqual(result.returncode, 0, output)
        self.assertEqual(len(json.loads(result.stdout)["results"]), 1)
        result, output = run("search", "--vault", vault, "--query", "無關內容")
        self.assertEqual(len(json.loads(result.stdout)["results"]), 0)

    def test_search_query_matches_all_terms_quality(self):
        vault = self.tempdir / "vault"
        category = vault / "實驗室週會"
        category.mkdir(parents=True)
        (category / "20260607-rag.md").write_text("---\ntitle: RAG 檢索\ndate: 2026-06-07\ncategory: 實驗室週會\ntags: [rag]\nsummary: RAG retrieval ---\n", encoding="utf-8")
        result, output = run("search", "--vault", vault, "--query", "rag retrieval")
        self.assertEqual(result.returncode, 0, output)
        self.assertEqual(json.loads(result.stdout)["results"], [])

    def test_rebuild_rejects_root_symlink_outside_vault(self):
        vault = self.tempdir / "vault"
        vault.mkdir()
        (vault / "outside").symlink_to(self.workspace, target_is_directory=True)
        result, output = run("rebuild-index", "--vault", vault)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("outside", output)


if __name__ == "__main__":
    unittest.main()
