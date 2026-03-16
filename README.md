# Video2Blog

Convert video presentations and webinars into SEO-optimized blog posts.

Upload a video, and Video2Blog will:
1. Extract the audio track
2. Transcribe speech to text using OpenAI Whisper
3. Generate a structured, SEO-friendly blog post using Claude

The output includes an optimized title, meta description, tagged keywords, key takeaways, and a FAQ section — all ready to publish.

## Prerequisites

- **Python 3.10+**
- **ffmpeg** installed on your system
  - Linux: `sudo apt install ffmpeg`
  - macOS: `brew install ffmpeg`
  - Windows: [ffmpeg.org/download](https://ffmpeg.org/download.html)
- **OpenAI API key** (for Whisper transcription)
- **Anthropic API key** (for Claude blog generation)

## Setup

```bash
# Clone and enter the project
git clone <repo-url>
cd video2blog

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env and add your API keys
```

## Run

```bash
python -m app.main
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

API docs are available at [http://localhost:8000/docs](http://localhost:8000/docs).

## Configuration

Edit `.env` to customize:

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | Your OpenAI API key |
| `ANTHROPIC_API_KEY` | — | Your Anthropic API key |
| `UPLOAD_DIR` | `uploads` | Directory for temporary video files |
| `MAX_FILE_SIZE_MB` | `500` | Maximum upload size in MB |

## How It Works

1. **Upload** — Drop a video file (MP4, WebM, MKV, AVI, MOV) into the web UI
2. **Audio Extraction** — ffmpeg strips the audio track from the video
3. **Transcription** — Audio is sent to OpenAI's Whisper API (large files are automatically chunked)
4. **Blog Generation** — The transcript is sent to Claude with an SEO-focused prompt that produces a structured blog post with proper headings, key takeaways, and FAQ
5. **Download** — Preview the result and download as Markdown with front matter
