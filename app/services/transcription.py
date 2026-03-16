import math
import subprocess
import tempfile
from pathlib import Path

from openai import OpenAI

from app.config import settings

MAX_FILE_SIZE = 24 * 1024 * 1024  # 24MB (Whisper limit is 25MB, leave margin)
CHUNK_DURATION_SECONDS = 600  # 10 minutes per chunk


def _get_audio_duration(audio_path: Path) -> float:
    """Get duration of an audio file in seconds using ffprobe."""
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
    )
    return float(result.stdout.strip())


def _split_audio(audio_path: Path, chunk_dir: Path) -> list[Path]:
    """Split audio into chunks if it exceeds the Whisper file size limit."""
    duration = _get_audio_duration(audio_path)
    num_chunks = math.ceil(duration / CHUNK_DURATION_SECONDS)

    chunks = []
    for i in range(num_chunks):
        start = i * CHUNK_DURATION_SECONDS
        chunk_path = chunk_dir / f"chunk_{i:03d}.mp3"
        subprocess.run(
            [
                "ffmpeg",
                "-i", str(audio_path),
                "-ss", str(start),
                "-t", str(CHUNK_DURATION_SECONDS),
                "-acodec", "libmp3lame",
                "-q:a", "4",
                "-y",
                str(chunk_path),
            ],
            capture_output=True,
            check=True,
        )
        chunks.append(chunk_path)

    return chunks


def transcribe_audio(audio_path: Path) -> str:
    """Transcribe audio to text using OpenAI Whisper API.

    Automatically splits large files into chunks.
    """
    client = OpenAI(api_key=settings.openai_api_key)
    file_size = audio_path.stat().st_size

    if file_size <= MAX_FILE_SIZE:
        with open(audio_path, "rb") as f:
            response = client.audio.transcriptions.create(
                model=settings.whisper_model,
                file=f,
                response_format="text",
            )
        return response

    # File too large — split into chunks and transcribe each
    with tempfile.TemporaryDirectory() as chunk_dir:
        chunks = _split_audio(audio_path, Path(chunk_dir))
        transcripts = []
        for chunk_path in chunks:
            with open(chunk_path, "rb") as f:
                response = client.audio.transcriptions.create(
                    model=settings.whisper_model,
                    file=f,
                    response_format="text",
                )
            transcripts.append(response)

    return " ".join(transcripts)
