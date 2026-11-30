import json
from pathlib import Path

from job_shortlist.run import run_html
from job_shortlist.store import Store


class ScriptedLLM:
    def complete(self, prompt: str) -> str:
        if "Score this job" in prompt:
            hardware = "áramkör" in prompt or "beágyazott" in prompt
            return json.dumps(
                {"score": 90 if hardware else 20, "track": "hardware" if hardware else "software", "reason": "scripted"}
            )
        return json.dumps({"letter": "Tisztelt!", "answers": {"city": "Budapest"}})


def test_run_keeps_going_after_a_login_wall(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    pages = [
        ("linkedin", "https://www.linkedin.com/login", Path("fixtures/login-wall.html").read_text()),
        ("profession", "https://www.profession.hu/1", Path("fixtures/profession-job.html").read_text()),
        ("schonherz", "https://schonherz.hu/1", Path("fixtures/schonherz-job.html").read_text()),
    ]
    report = run_html(pages, store, ScriptedLLM())
    assert report["linkedin"] == "login_wall"
    assert report["profession"] == "ok"
    assert report["schonherz"] == "ok"
    titles = [job["title"] for job in store.shortlist()]
    assert "Embedded engineer" in titles
    assert "Villamosmérnök gyakornok" in titles
    assert all(job["letter"] == "Tisztelt!" for job in store.shortlist())