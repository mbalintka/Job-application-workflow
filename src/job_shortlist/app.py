import json
from html import escape

from job_shortlist.collect import PageError
from job_shortlist.fill import fill_live
from job_shortlist.models import Draft, FillResult
from job_shortlist.store import Store


class App:
    def __init__(self, store: Store, llm) -> None:
        self.store = store
        self.llm = llm

    def handle(self, method: str, path: str, body: dict | None) -> tuple[int, str]:
        parts = path.strip("/").split("/")
        if method == "POST" and len(parts) == 3 and parts[0] == "jobs":
            posting_id = parts[1]
            job = self.store.get(posting_id)
            if parts[2] == "applied":
                self.store.mark_applied(posting_id)
            elif parts[2] == "fill":
                draft = Draft(
                    posting_id,
                    job["language"] or "en",
                    job["cv"] or "resume",
                    job["letter"] or "",
                    json.loads(job["answers"] or "{}"),
                )
                try:
                    self.store.save_fill(fill_live(job["url"], draft))
                except PageError as error:
                    self.store.save_fill(FillResult(posting_id, "blocked", error.kind))
        page = ["<html><body><h1>Shortlist</h1>"]
        for job in self.store.shortlist():
            page.append(f"<article><h2>{escape(job['title'])}</h2>")
            page.append(f"<p>{escape(job['board'])} · {job['score']} · {escape(job['cv'] or '')}</p>")
            page.append(f"<p>{escape(job['reason'] or '')}</p>")
            page.append(f"<pre>{escape(job['letter'] or '')}</pre>")
            if job["fill_status"]:
                page.append(f"<p>{escape(job['fill_status'])} {escape(job['fill_error'] or '')}</p>")
            page.append(f"<form method='post' action='/jobs/{escape(job['id'])}/fill'><button>Start fill</button></form>")
            page.append(f"<form method='post' action='/jobs/{escape(job['id'])}/applied'><button>I sent this</button></form>")
            page.append("</article>")
        page.append("</body></html>")
        return 200, "".join(page)


def make_app() -> App:
    import os

    from job_shortlist.llm import live_llm

    return App(Store(os.environ.get("JOB_DB", "jobs.db")), live_llm())


if __name__ == "__main__":
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    app = make_app()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, html: str) -> None:
            body = html.encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            self._send(*app.handle("GET", self.path, None))

        def do_POST(self) -> None:
            self._send(*app.handle("POST", self.path, None))

    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()