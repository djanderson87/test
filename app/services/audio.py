import subprocess
from pathlib import Path


def extract_audio(video_path: Path, output_path: Path) -> Path:
    """Extract audio from a video file using ffmpeg."""
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-i", str(video_path),
                "-vn",
                "-acodec", "libmp3lame",
                "-q:a", "4",
                "-y",
                str(output_path),
            ],
            capture_output=True,
            check=True,
        )
    except FileNotFoundError:
        raise RuntimeError(
            "ffmpeg is not installed. Install it with: "
            "sudo apt install ffmpeg (Linux) or brew install ffmpeg (macOS)"
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"ffmpeg failed: {e.stderr.decode()}")

    return output_path
