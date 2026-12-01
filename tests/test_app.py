import threading

from job_shortlist.app import App
from job_shortlist.models import Draft, Match, Posting
from job_shortlist.store import Store

MISSING_LETTER = "It isn\u2019t written yet."
EMPTY_LIST = "There are no strong matches yet."


def test_page_lists_only_the_strong_match(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    store.save_posting(Posting("weak", "linkedin", "https://www.linkedin.com/jobs/view/9", "Weak role", "Skip Co", "ignore"))
    store.save_match(Match("weak", 20, False, "software", "resume", "no"))
    store.save_posting(Posting("p1", "profession", "https://www.profession.hu/1", "Embedded engineer", "A", "áramkör"))
    store.save_match(Match("p1", 88, True, "hardware", "villamosmernok", "circuit work"))
    store.save_draft(Draft("p1", "hu", "villamosmernok", "Tisztelt!", {"city": "Budapest"}))
    status, html = App(store, llm=None).handle("GET", "/", None)
    assert status == 200
    assert 'class="split"' in html
    assert html.index('class="list"') < html.index('class="job"')
    assert "@media (min-width:1024px)" in html
    assert "grid-template-columns:1fr" in html
    assert "grid-template-columns:minmax(16rem,1fr) minmax(0,2fr)" in html
    assert "Embedded engineer" in html
    assert '<span class="company">A</span>' in html
    assert "profession" in html
    assert 'class="score">88' in html
    assert "áramkör" in html
    assert "Tisztelt!" in html
    assert "Weak role" not in html
    assert 'aria-current="true"' in html
    assert ">Fill</button>" in html
    assert ">I sent this</button>" in html
    assert 'action="/jobs/p1/fill"' in html
    assert 'action="/jobs/p1/applied"' in html
    assert "Submit application" not in html
    assert "chip" not in html


def test_first_strong_match_is_selected_without_a_new_page(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    store.save_posting(Posting("low", "linkedin", "https://www.linkedin.com/jobs/view/2", "Later role", "Later Co", "later text"))
    store.save_match(Match("low", 70, True, "software", "resume", "later"))
    store.save_draft(Draft("low", "en", "resume", "Dear later,", {}))
    store.save_posting(Posting("high", "profession", "https://www.profession.hu/2", "First role", "First Co", "first text"))
    store.save_match(Match("high", 95, True, "hardware", "villamosmernok", "first"))
    store.save_draft(Draft("high", "hu", "villamosmernok", "", {}))
    _, html = App(store, llm=None).handle("GET", "/", None)
    selected = html.index('aria-current="true"')
    assert "First role" in html[selected:selected + 400]
    assert html.count('aria-current="true"') == 1
    assert 'data-id="low"' in html
    assert "hidden" in html
    assert MISSING_LETTER in html
    assert "Dear later," in html
    assert 'type="button"' in html
    assert 'href="/jobs/' not in html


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
    assert EMPTY_LIST in html


def test_empty_list_says_there_are_no_strong_matches(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    _, html = App(store, llm=None).handle("GET", "/", None)
    assert EMPTY_LIST in html
    assert 'class="job"' not in html
