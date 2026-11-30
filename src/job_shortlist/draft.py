import json

from job_shortlist.llm import LLM
from job_shortlist.models import Draft, Match, Posting
from job_shortlist.profile import load_profile, posting_language


def draft_application(posting: Posting, match: Match, llm: LLM) -> Draft:
    language = posting_language(posting.text)
    tongue = "Hungarian" if language == "hu" else "English"
    prompt = "\n".join(
        [
            f"Write the letter in {tongue}.",
            "do not invent employers, dates, or skills",
            'Reply with JSON only: {"letter": "...", "answers": {"field": "value"}}.',
            f"profile:\n{load_profile(match.cv)}",
            f"title: {posting.title}",
            f"company: {posting.company}",
            f"text: {posting.text}",
        ]
    )
    data = json.loads(llm.complete(prompt))
    return Draft(posting.id, language, match.cv, data["letter"], data["answers"])