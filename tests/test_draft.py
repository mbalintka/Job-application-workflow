import json

from job_shortlist.draft import draft_application
from job_shortlist.models import Match, Posting


class FakeLLM:
    def __init__(self):
        self.prompt = ""

    def complete(self, prompt: str) -> str:
        self.prompt = prompt
        return json.dumps({"letter": "Tisztelt Hölgyem/Uram! Beágyazott tapasztalat.", "answers": {"city": "Budapest"}})


def test_draft_keeps_posting_language_and_match_cv():
    posting = Posting("p1", "schonherz", "https://schonherz.hu/1", "Beágyazott fejlesztő", "C", "feladat: áramkör")
    match = Match("p1", 90, True, "hardware", "villamosmernok", "hardware")
    llm = FakeLLM()
    draft = draft_application(posting, match, llm)
    assert draft.language == "hu"
    assert draft.cv == "villamosmernok"
    assert draft.letter.startswith("Tisztelt")
    assert draft.answers["city"] == "Budapest"
    assert "do not invent employers, dates, or skills" in llm.prompt
    assert "Write the letter in Hungarian." in llm.prompt