from job_shortlist.models import Draft, FillResult, Match, Posting
from job_shortlist.store import Store


def test_shortlist_hides_weak_and_applied_and_keeps_errors(tmp_path):
    store = Store(str(tmp_path / "jobs.db"))
    strong = Posting("p1", "profession", "https://www.profession.hu/1", "Embedded engineer", "A", "beágyazott")
    weak = Posting("p2", "linkedin", "https://www.linkedin.com/jobs/view/2", "Chef", "B", "kitchen")
    store.save_posting(strong)
    store.save_posting(weak)
    store.save_match(Match("p1", 80, True, "hardware", "villamosmernok", "embedded match"))
    store.save_match(Match("p2", 10, False, "software", "resume", "not a fit"))
    store.save_draft(Draft("p1", "hu", "villamosmernok", "Tisztelt Hölgyem/Uram!", {"phone": "+36"}))
    store.save_fill(FillResult("p1", "blocked", "login wall"))

    rows = store.shortlist()
    assert [row["id"] for row in rows] == ["p1"]
    assert rows[0]["applied"] == 0
    assert rows[0]["fill_status"] == "blocked"
    assert rows[0]["letter"].startswith("Tisztelt")

    store.mark_applied("p1")
    assert store.shortlist() == []
    assert store.get("p1")["applied"] == 1