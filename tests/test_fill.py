from pathlib import Path

from job_shortlist.fill import fill_html
from job_shortlist.models import Draft, Posting
from job_shortlist.store import Store


def test_fill_known_fields_and_do_not_mark_applied(tmp_path):
    html = Path("fixtures/application-form.html").read_text(encoding="utf-8")
    draft = Draft("p1", "en", "ee", "Dear team,", {"city": "Budapest"})
    result = fill_html(html, draft)
    assert result.status == "filled"
    assert result.error is None
    store = Store(str(tmp_path / "jobs.db"))
    store.save_posting(Posting("p1", "profession", "https://www.profession.hu/1", "Embedded engineer", "A", "text"))
    store.save_fill(result)
    assert store.get("p1")["applied"] == 0
    assert store.get("p1")["fill_status"] == "filled"


def test_unknown_form_stays_unfilled():
    html = Path("fixtures/unknown-form.html").read_text(encoding="utf-8")
    draft = Draft("p2", "hu", "villamosmernok", "Tisztelt!", {})
    result = fill_html(html, draft)
    assert result.status == "unknown_form"
    assert result.error == "unrecognized form"