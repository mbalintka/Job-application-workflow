from pathlib import Path

_HUNGARIAN = set("áéíóöőúüűÁÉÍÓÖŐÚÜŰ")
_ROOT = Path(__file__).resolve().parents[2] / "profiles"
_CV = {
    ("hu", "hardware"): "villamosmernok",
    ("hu", "software"): "oneletrajz",
    ("en", "hardware"): "ee",
    ("en", "software"): "resume",
}


def posting_language(text: str) -> str:
    return "hu" if any(char in _HUNGARIAN for char in text) else "en"


def choose_cv(language: str, track: str) -> str:
    return _CV[(language, track)]


def load_profile(cv: str) -> str:
    text = (_ROOT / f"{cv}.txt").read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"empty profile: {cv}")
    return text