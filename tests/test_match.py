import json

from job_shortlist.match import match_posting
from job_shortlist.models import Posting


class FakeLLM:
    def __init__(self, payload: dict):
        self.payload = payload
        self.prompt = ""

    def complete(self, prompt: str) -> str:
        self.prompt = prompt
        return json.dumps(self.payload)


def test_match_uses_model_score_and_local_cv_choice():
    posting = Posting("p1", "profession", "https://www.profession.hu/1", "Villamosmérnök", "A", "áramkör tervezés")
    llm = FakeLLM({"score": 84, "track": "hardware", "reason": "circuit design"})
    match = match_posting(posting, llm)
    assert match.score == 84
    assert match.strong is True
    assert match.track == "hardware"
    assert match.cv == "villamosmernok"
    assert match.reason == "circuit design"
    assert "software roles only when the English resume supports them" in llm.prompt


def test_weak_score_is_not_strong():
    posting = Posting("p2", "linkedin", "https://www.linkedin.com/jobs/view/2", "Chef", "B", "kitchen work")
    match = match_posting(posting, FakeLLM({"score": 12, "track": "software", "reason": "no overlap"}))
    assert match.strong is False
    assert match.cv == "resume"