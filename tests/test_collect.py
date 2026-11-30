import pytest

from job_shortlist.collect import PageError, collect_html, parse_posting
from job_shortlist.store import Store


def _read(name: str) -> str:
    from pathlib import Path
    return Path("fixtures", name).read_text(encoding="utf-8")


def test_parse_three_boards():
    profession = parse_posting("profession", "https://www.profession.hu/1", _read("profession-job.html"))
    linkedin = parse_posting("linkedin", "https://www.linkedin.com/jobs/view/2", _read("linkedin-job.html"))
    schonherz = parse_posting("schonherz", "https://schonherz.hu/1", _read("schonherz-job.html"))
    assert profession.title == "Embedded engineer"
    assert profession.company == "Kontroll"
    assert "firmware" in profession.text
    assert linkedin.board == "linkedin"
    assert schonherz.title.startswith("Villamosmérnök")


def test_login_wall_and_missing_title():
    with pytest.raises(PageError) as login:
        parse_posting("linkedin", "https://www.linkedin.com/login", _read("login-wall.html"))
    assert login.value.kind == "login_wall"
    with pytest.raises(PageError) as changed:
        parse_posting("profession", "https://www.profession.hu/x", "<html><p>no job here</p></html>")
    assert changed.value.kind == "changed_form"


def test_one_board_error_does_not_drop_the_other(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    saved = []
    for board, url, html in [
        ("linkedin", "https://www.linkedin.com/login", _read("login-wall.html")),
        ("profession", "https://www.profession.hu/1", _read("profession-job.html")),
    ]:
        try:
            saved.append(collect_html(board, url, html, store))
        except PageError:
            continue
    assert [item.board for item in saved] == ["profession"]
    assert store.get(saved[0].id)["title"] == "Embedded engineer"