import threading

from job_shortlist.app import App
from job_shortlist.models import Draft, Match, Posting
from job_shortlist.store import Store


def test_page_lists_only_the_strong_match(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    store.save_posting(Posting("p1", "profession", "https://www.profession.hu/1", "Embedded engineer", "A", "áramkör"))
    store.save_match(Match("p1", 88, True, "hardware", "villamosmernok", "circuit work"))
    store.save_draft(Draft("p1", "hu", "villamosmernok", "Tisztelt!", {"city": "Budapest"}))
    status, html = App(store, llm=None).handle("GET", "/", None)
    assert status == 200
    assert "Embedded engineer" in html
    assert "circuit work" in html
    assert "villamosmernok" in html
    assert "Tisztelt!" in html
    assert "Submit application" not in html


def test_handle_from_another_thread(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    store.save_posting(Posting("p1", "profession", "https://www.profession.hu/1", "Thread-safe job", "A", "áramkör"))
    store.save_match(Match("p1", 80, True, "hardware", "villamosmernok", "ok"))
    store.save_draft(Draft("p1", "hu", "villamosmernok", "Szia", {}))
    result: dict = {}

    def worker() -> None:
        status, html = App(store, llm=None).handle("GET", "/", None)
        result["status"] = status
        result["html"] = html

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert result["status"] == 200
    assert "Thread-safe job" in result["html"]


def test_mark_applied_removes_it_from_the_page(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    store.save_posting(Posting("p1", "linkedin", "https://www.linkedin.com/jobs/view/1", "Backend engineer", "B", "Python"))
    store.save_match(Match("p1", 75, True, "software", "resume", "python"))
    store.save_draft(Draft("p1", "en", "resume", "Dear team,", {}))
    app = App(store, llm=None)
    app.handle("POST", "/jobs/p1/applied", None)
    _, html = app.handle("GET", "/", None)
    assert "Backend engineer" not in html