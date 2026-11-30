import json

from job_shortlist.llm import LLM
from job_shortlist.models import Match, Posting
from job_shortlist.profile import choose_cv, load_profile, posting_language

_RULE = "software roles only when the English resume supports them"


def match_posting(posting: Posting, llm: LLM) -> Match:
    prompt = "\n".join(
        [
            "Score this job from 0 to 100 for Bálint Mészáros.",
            "Tracks: hardware (electrical, embedded, hardware) or software.",
            _RULE,
            "Reply with JSON only: {\"score\": number, \"track\": \"hardware\"|\"software\", \"reason\": \"...\"}.",
            f"resume:\n{load_profile('resume')}",
            f"ee:\n{load_profile('ee')}",
            f"oneletrajz:\n{load_profile('oneletrajz')}",
            f"villamosmernok:\n{load_profile('villamosmernok')}",
            f"title: {posting.title}",
            f"text: {posting.text}",
        ]
    )
    data = json.loads(llm.complete(prompt))
    track = data["track"]
    language = posting_language(posting.text)
    score = int(data["score"])
    return Match(posting.id, score, score >= 70, track, choose_cv(language, track), data["reason"])