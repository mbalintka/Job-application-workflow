import json
import sqlite3

from job_shortlist.models import Draft, FillResult, Match, Posting


class Store:
    def __init__(self, path: str) -> None:
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute(
            """
            create table if not exists jobs (
              id text primary key,
              board text not null,
              url text not null,
              title text not null,
              company text not null,
              text text not null,
              score integer,
              strong integer,
              track text,
              cv text,
              reason text,
              language text,
              letter text,
              answers text,
              fill_status text,
              fill_error text,
              applied integer not null default 0
            )
            """
        )

    def save_posting(self, posting: Posting) -> None:
        self._db.execute(
            """
            insert into jobs (id, board, url, title, company, text)
            values (?, ?, ?, ?, ?, ?)
            on conflict(id) do update set
              board=excluded.board, url=excluded.url, title=excluded.title,
              company=excluded.company, text=excluded.text
            """,
            (posting.id, posting.board, posting.url, posting.title, posting.company, posting.text),
        )
        self._db.commit()

    def save_match(self, match: Match) -> None:
        self._db.execute(
            "update jobs set score=?, strong=?, track=?, cv=?, reason=? where id=?",
            (match.score, int(match.strong), match.track, match.cv, match.reason, match.posting_id),
        )
        self._db.commit()

    def save_draft(self, draft: Draft) -> None:
        self._db.execute(
            "update jobs set language=?, cv=?, letter=?, answers=? where id=?",
            (draft.language, draft.cv, draft.letter, json.dumps(draft.answers), draft.posting_id),
        )
        self._db.commit()

    def save_fill(self, result: FillResult) -> None:
        self._db.execute(
            "update jobs set fill_status=?, fill_error=? where id=?",
            (result.status, result.error, result.posting_id),
        )
        self._db.commit()

    def mark_applied(self, posting_id: str) -> None:
        self._db.execute("update jobs set applied=1 where id=?", (posting_id,))
        self._db.commit()

    def shortlist(self) -> list[dict]:
        rows = self._db.execute(
            "select * from jobs where strong=1 and applied=0 order by score desc"
        ).fetchall()
        return [dict(row) for row in rows]

    def get(self, posting_id: str) -> dict:
        return dict(self._db.execute("select * from jobs where id=?", (posting_id,)).fetchone())