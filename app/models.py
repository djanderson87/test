from enum import Enum

from pydantic import BaseModel


class JobStatus(str, Enum):
    PENDING = "pending"
    EXTRACTING_AUDIO = "extracting_audio"
    TRANSCRIBING = "transcribing"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class FAQItem(BaseModel):
    question: str
    answer: str


class BlogPost(BaseModel):
    title: str
    meta_description: str
    content: str
    tags: list[str]
    faq: list[FAQItem]
    key_takeaways: list[str]


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    error: str | None = None
    blog_post: BlogPost | None = None
