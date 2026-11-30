from dataclasses import dataclass


@dataclass(frozen=True)
class Posting:
    id: str
    board: str
    url: str
    title: str
    company: str
    text: str


@dataclass(frozen=True)
class Match:
    posting_id: str
    score: int
    strong: bool
    track: str
    cv: str
    reason: str


@dataclass(frozen=True)
class Draft:
    posting_id: str
    language: str
    cv: str
    letter: str
    answers: dict[str, str]


@dataclass(frozen=True)
class FillResult:
    posting_id: str
    status: str
    error: str | None