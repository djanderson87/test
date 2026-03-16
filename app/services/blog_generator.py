import json
import re

import anthropic

from app.config import settings
from app.models import BlogPost

SYSTEM_PROMPT = """You are an expert SEO content writer. Convert the following transcript from a \
video presentation into a well-structured, SEO-optimized blog post.

Output ONLY valid JSON with this exact structure:
{
  "title": "SEO-optimized title, 50-60 characters",
  "meta_description": "Compelling meta description, 150-160 characters with primary keyword",
  "content": "Full markdown blog post body (see guidelines below)",
  "tags": ["keyword1", "keyword2", "..."],
  "faq": [{"question": "...", "answer": "..."}, ...],
  "key_takeaways": ["takeaway 1", "takeaway 2", "..."]
}

Guidelines for the content field:
- Start with an engaging introduction paragraph (no H1 — the title serves as H1)
- Use H2 (##) for major sections, H3 (###) for subsections
- Include a "Key Takeaways" section near the top with bullet points
- Include a "Frequently Asked Questions" section at the bottom using H3 for each question
- Write in a clear, professional tone
- Naturally incorporate keywords — do not keyword-stuff
- Aim for 1000-2000 words depending on transcript length
- Add transition sentences between sections
- Structure content for featured snippets: use lists, short definitive paragraphs
- Do not fabricate information not present in the transcript

Guidelines for tags:
- Provide 5-8 relevant keywords/phrases
- Mix broad and specific terms

Guidelines for FAQ:
- Extract 3-5 genuine questions that the presentation answers
- Write clear, concise answers (2-3 sentences each)
- These should work as Google featured snippet answers"""


def _parse_json_response(text: str) -> dict:
    """Parse JSON from Claude's response, handling code fences."""
    cleaned = text.strip()
    # Strip markdown code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
    cleaned = re.sub(r"\n?```\s*$", "", cleaned)
    return json.loads(cleaned)


def generate_blog_post(transcript: str) -> BlogPost:
    """Generate an SEO-optimized blog post from a transcript using Claude."""
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    message = client.messages.create(
        model=settings.claude_model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Here is the transcript to convert into a blog post:\n\n{transcript}",
            }
        ],
    )

    response_text = message.content[0].text
    data = _parse_json_response(response_text)
    return BlogPost(**data)
