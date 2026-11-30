from job_shortlist.profile import choose_cv, load_profile, posting_language


def test_language_and_cv_follow_the_posting():
    assert posting_language("Beágyazott szoftver fejlesztő, feladatok") == "hu"
    assert posting_language("Embedded software engineer, responsibilities") == "en"
    assert choose_cv("hu", "hardware") == "villamosmernok"
    assert choose_cv("hu", "software") == "oneletrajz"
    assert choose_cv("en", "hardware") == "ee"
    assert choose_cv("en", "software") == "resume"
    assert "Mészáros" in load_profile("resume") or load_profile("resume").strip() != ""