import asyncio
import shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile
from fastapi.responses import Response

from app.config import settings
from app.jobs import create_job, get_job, update_job
from app.models import JobResponse, JobStatus
from app.services.audio import extract_audio
from app.services.blog_generator import generate_blog_post
from app.services.transcription import transcribe_audio

router = APIRouter(prefix="/api")

ALLOWED_EXTENSIONS = {".mp4", ".webm", ".mkv", ".avi", ".mov"}


async def process_video(job_id: str) -> None:
    """Background task: extract audio, transcribe, and generate blog post."""
    job = get_job(job_id)
    if not job or not job.video_path:
        return

    audio_path = job.video_path.with_suffix(".mp3")

    try:
        # Step 1: Extract audio
        update_job(job_id, status=JobStatus.EXTRACTING_AUDIO)
        await asyncio.to_thread(extract_audio, job.video_path, audio_path)
        update_job(job_id, audio_path=audio_path)

        # Step 2: Transcribe
        update_job(job_id, status=JobStatus.TRANSCRIBING)
        transcript = await asyncio.to_thread(transcribe_audio, audio_path)
        update_job(job_id, transcript=transcript)

        # Step 3: Generate blog post
        update_job(job_id, status=JobStatus.GENERATING)
        blog_post = await asyncio.to_thread(generate_blog_post, transcript)

        update_job(job_id, status=JobStatus.COMPLETED, blog_post=blog_post)

    except Exception as e:
        update_job(job_id, status=JobStatus.FAILED, error=str(e))

    finally:
        # Clean up temp files
        for path in [job.video_path, audio_path]:
            if path and path.exists():
                path.unlink(missing_ok=True)


@router.post("/upload")
async def upload_video(file: UploadFile, background_tasks: BackgroundTasks):
    """Upload a video file and start processing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    # Save uploaded file to disk
    import uuid
    video_path = upload_dir / f"{uuid.uuid4()}{ext}"
    with open(video_path, "wb") as dest:
        shutil.copyfileobj(file.file, dest)

    # Check file size
    file_size_mb = video_path.stat().st_size / (1024 * 1024)
    if file_size_mb > settings.max_file_size_mb:
        video_path.unlink()
        raise HTTPException(
            status_code=400,
            detail=f"File too large ({file_size_mb:.0f}MB). Max: {settings.max_file_size_mb}MB.",
        )

    job = create_job(video_path)
    background_tasks.add_task(process_video, job.id)

    return {"job_id": job.id}


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    """Get the current status of a processing job."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    return JobResponse(
        job_id=job.id,
        status=job.status,
        error=job.error,
        blog_post=job.blog_post,
    )


@router.get("/jobs/{job_id}/download")
async def download_blog_post(job_id: str):
    """Download the generated blog post as a Markdown file."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status != JobStatus.COMPLETED or not job.blog_post:
        raise HTTPException(status_code=400, detail="Blog post not ready yet.")

    post = job.blog_post
    tags_str = ", ".join(post.tags)
    date_str = datetime.utcnow().strftime("%Y-%m-%d")

    markdown = f"""---
title: "{post.title}"
description: "{post.meta_description}"
tags: [{tags_str}]
date: {date_str}
---

# {post.title}

{post.content}
"""

    filename = post.title.lower().replace(" ", "-")[:60] + ".md"

    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
