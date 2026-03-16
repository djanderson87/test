import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from app.models import BlogPost, JobStatus

jobs: dict[str, "Job"] = {}


@dataclass
class Job:
    id: str
    status: JobStatus
    video_path: Path | None = None
    audio_path: Path | None = None
    transcript: str | None = None
    blog_post: BlogPost | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)


def create_job(video_path: Path) -> Job:
    job_id = str(uuid.uuid4())
    job = Job(id=job_id, status=JobStatus.PENDING, video_path=video_path)
    jobs[job_id] = job
    return job


def get_job(job_id: str) -> Job | None:
    return jobs.get(job_id)


def update_job(job_id: str, **kwargs) -> None:
    job = jobs.get(job_id)
    if job:
        for key, value in kwargs.items():
            setattr(job, key, value)
