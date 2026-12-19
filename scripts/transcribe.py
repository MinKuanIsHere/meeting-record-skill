#!/usr/bin/env python3
"""CPU-first meeting transcription; local faster-whisper or explicitly consented Groq cloud."""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


def timestamp(seconds):
    seconds = max(0, int(seconds or 0))
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def transcript_markdown(result):
    lines = [
        f"- 原始音檔：{result['source_audio']}",
        f"- 引擎：{result['engine']}；模型：{result['model']}；語言：{result.get('language') or 'auto'}",
        "- 講者區分未執行；若有區分，僅能標示匿名 Speaker，不能自行對應真實姓名。",
        "- 本逐字稿由 AI 辨識，請與原語音核對；時間戳以小數秒為準。",
        "",
    ]
    for segment in result["segments"]:
        lines += [f"[{timestamp(segment['start'])} --> {timestamp(segment['end'])}]", segment["text"].strip(), ""]
    if not result["segments"]:
        lines += ["未辨識出可用的語音文字，無法由現有資料確認。", ""]
    return "\n".join(lines)


def transcribe_local(source, model, language, threads, prompt):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise ValueError("Local faster-whisper is not installed in this Python environment. Run setup_asr.sh and use its venv Python.") from exc
    loaded = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=threads)
    started = time.perf_counter()
    segments, info = loaded.transcribe(
        str(source), language=language or None, vad_filter=True,
        word_timestamps=True, beam_size=5,
        initial_prompt=prompt or None, condition_on_previous_text=False,
    )
    output = []
    for segment in segments:
        output.append({
            "start": segment.start, "end": segment.end, "text": segment.text.strip(),
            "words": [{"start": word.start, "end": word.end, "word": word.word} for word in (segment.words or [])],
        })
    return {
        "schema_version": 1, "source_audio": str(source), "engine": "local", "model": model,
        "language": getattr(info, "language", language), "duration": getattr(info, "duration", None),
        "speaker_labels": "not executed", "elapsed_seconds": round(time.perf_counter() - started, 3),
        "segments": output,
    }


def transcribe_groq(source, model, language, prompt, api_key):
    size = source.stat().st_size
    if size > 25 * 1000 * 1000:
        raise ValueError("Groq free-tier upload limit is approximately 25 MB per file. Use local ASR or manually split the audio while retaining its original path.")
    boundary = f"----meeting-record-{uuid.uuid4().hex}"
    fields = {
        "model": model or "whisper-large-v3",
        "response_format": "verbose_json",
        "timestamp_granularities[]": "segment",
    }
    if language:
        fields["language"] = language
    if prompt:
        fields["prompt"] = prompt[:800]
    parts = []
    for name, value in fields.items():
        parts += [f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()]
    mime = mimetypes.guess_type(source.name)[0] or "application/octet-stream"
    parts += [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{source.name}\"\r\nContent-Type: {mime}\r\n\r\n".encode(),
        source.read_bytes(), b"\r\n", f"--{boundary}--\r\n".encode(),
    ]
    body = b"".join(parts)
    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/audio/transcriptions", data=body, method="POST",
        headers={"Authorization": "Bearer " + api_key, "Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:1200]
        raise ValueError(f"Groq transcription HTTP {exc.code}; no fallback cloud upload attempted. Detail: {detail}") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"Groq transcription network failure: {exc.reason}") from exc
    return {
        "schema_version": 1, "source_audio": str(source), "engine": "groq",
        "model": fields["model"], "language": data.get("language") or language,
        "duration": data.get("duration"), "speaker_labels": "not executed", "segments": data.get("segments", []),
    }


def make_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--engine", choices=["local", "groq"], default="local")
    parser.add_argument("--model", default=None, help="Local default: small. Groq default: whisper-large-v3.")
    parser.add_argument("--language", default=None, help="ISO-639-1 hint, e.g. zh. Do not translate to English.")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--prompt", default=None, help="Brief domain vocabulary, never fabricated meeting facts.")
    parser.add_argument("--output-prefix", type=Path, default=Path(".meeting-record-work/transcript"))
    parser.add_argument("--allow-upload", action=argparse.BooleanOptionalAction, default=False,
                        help="Required for cloud engine; user must explicitly consent to upload this audio.")
    return parser


def main(argv=None, environment=None):
    args = make_parser().parse_args(argv)
    env = os.environ if environment is None else environment
    source = args.audio.expanduser().resolve()
    if not source.is_file():
        raise ValueError(f"Audio source does not exist: {source}")
    prefix = args.output_prefix.expanduser().resolve()
    md_path = prefix.with_name(prefix.name + "-transcript.md")
    json_path = prefix.with_name(prefix.name + "-transcript.json")
    if md_path.exists() or json_path.exists():
        raise ValueError(f"Transcript destination already exists; refusing to overwrite: {prefix}")
    if args.engine == "groq":
        if not args.allow_upload:
            raise ValueError("Cloud engine requires --allow-upload after explicit user approval; audio is never uploaded by default.")
        api_key = env.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY is required for the cloud engine.")
        result = transcribe_groq(source, args.model, args.language, args.prompt, api_key)
    else:
        result = transcribe_local(source, args.model or "small", args.language, args.threads, args.prompt)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(transcript_markdown(result), encoding="utf-8")
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "transcript_markdown": str(md_path), "transcript_json": str(json_path), "segments": len(result["segments"]), "elapsed_seconds": result.get("elapsed_seconds")}


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        raise SystemExit(1)
