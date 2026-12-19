"""Unit tests for ASR I/O; real faster-whisper behavior is tested through its CLI."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("transcribe", Path(__file__).with_name("transcribe.py"))
transcribe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(transcribe)


class TranscribeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.audio = Path(self.tmp.name) / "audio sample.ogg"
        self.audio.write_bytes(b"ogg")

    def test_markdown_has_real_segment_timestamp_and_speaker_limit(self):
        result = transcribe.transcript_markdown({
            "source_audio": str(self.audio), "model": "small", "engine": "local",
            "language": "zh", "segments": [{"start": 0.0, "end": 1.25, "text": " 中文測試。"}],
        })
        self.assertIn("[00:00:00 --> 00:00:01]", result)
        self.assertIn("中文測試。", result)
        self.assertIn(str(self.audio), result)
        self.assertIn("講者區分未執行", result)
        self.assertIn("small", result)

    def test_cloud_requires_explicit_upload_consent_and_key(self):
        with self.assertRaisesRegex(ValueError, "upload|GROQ_API_KEY"):
            transcribe.main([str(self.audio), "--engine", "groq"], {})

    def test_refuses_output_collision_before_loading_model(self):
        prefix = Path(self.tmp.name) / "done"
        prefix.with_name(prefix.name + "-transcript.md").write_text("existing", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "already exists"):
            transcribe.main([str(self.audio), "--engine", "local", "--output-prefix", str(prefix)], {})

    def test_local_parameters_use_cpu_int8_and_vad(self):
        calls = {}

        class FakeModel:
            def __init__(self, model, device, compute_type, cpu_threads):
                calls["model"] = (model, device, compute_type, cpu_threads)

            def transcribe(self, audio, **kwargs):
                calls["transcribe"] = (audio, kwargs)
                def segments():
                    yield types.SimpleNamespace(start=0.0, end=1.25, text=" 中文測試。", words=[])
                    yield types.SimpleNamespace(start=1.25, end=3.0, text=" 下一句。", words=[])
                return segments(), types.SimpleNamespace(language="zh", duration=3.0)

        with patch.dict("sys.modules", {"faster_whisper": types.SimpleNamespace(WhisperModel=FakeModel)}):
            transcribe.main([str(self.audio), "--engine", "local", "--language", "zh", "--threads", "6", "--output-prefix", str(Path(self.tmp.name) / "result")], {})
        self.assertEqual(calls["model"], ("small", "cpu", "int8", 6))
        self.assertEqual(calls["transcribe"][1]["language"], "zh")
        self.assertTrue(calls["transcribe"][1]["vad_filter"])
        output = Path(self.tmp.name, "result-transcript.json").read_text(encoding="utf-8")
        self.assertIn('"segments"', output)
        self.assertTrue(Path(self.tmp.name, "result-transcript.md").is_file())

    def test_engine_default_is_local(self):
        self.assertEqual(transcribe.make_parser().parse_args([str(self.audio)]).engine, "local")


if __name__ == "__main__":
    import types
    unittest.main()
