import json
from html import escape

from job_shortlist.collect import PageError
from job_shortlist.fill import fill_live
from job_shortlist.models import Draft, FillResult
from job_shortlist.store import Store

EMPTY_LIST = "There are no strong matches yet."
MISSING_LETTER = "It isn\u2019t written yet."

PAGE_CSS = """
:root {
  --bg: #FDFBF7;
  --fg: #1A1A1A;
  --muted: #4A4A4A;
  --rule: #E0E0E0;
  --mark: #1A1A1A;
  --focus: #1A1A1A;
  --font-display: "Playfair Display", "Iowan Old Style", Palatino, "Palatino Linotype", Georgia, serif;
  --font-body: "Source Serif 4", "Iowan Old Style", Palatino, Georgia, serif;
  --font-score: "JetBrains Mono", ui-monospace, "SF Mono", Menlo, monospace;
  color-scheme: light;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #1C1B19;
    --fg: #F4F0E6;
    --muted: #C8C2B8;
    --rule: #3F3C38;
    --mark: #F4F0E6;
    --focus: #F4F0E6;
    color-scheme: dark;
  }
}
*, *::before, *::after { box-sizing: border-box; }
html { font-size: 100%; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--fg);
  font-family: var(--font-body);
  font-size: 1rem;
  line-height: 1.6;
  padding-left: env(safe-area-inset-left);
  padding-right: env(safe-area-inset-right);
}
.skip {
  position: absolute;
  left: 1rem;
  top: 0;
  transform: translateY(-120%);
  background: var(--fg);
  color: var(--bg);
  padding: 0.5rem 0.75rem;
  min-height: 44px;
  z-index: 10;
}
.skip:focus { transform: none; }
.split {
  display: grid;
  grid-template-columns:1fr;
  min-height: 100dvh;
}
.list, .detail { min-width: 0; }
.list { padding: 2rem max(1.5rem, env(safe-area-inset-right)) 3rem max(1.5rem, env(safe-area-inset-left)); }
.detail { padding: 2rem 1.5rem 4rem; border-top: 1px solid var(--rule); }
.list h1 {
  margin: 0 0 1.5rem;
  font-family: var(--font-display);
  font-weight: 500;
  font-size: 1.5rem;
  line-height: 1.2;
  letter-spacing: -0.02em;
}
.empty {
  margin: 0;
  max-width: 14em;
  font-family: var(--font-display);
  font-size: 1.75rem;
  line-height: 1.25;
}
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { margin-top: 0.5rem; }
.row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  column-gap: 1rem;
  row-gap: 0.125rem;
  width: 100%;
  min-height: 44px;
  margin: 0;
  padding: 0.75rem 0.75rem 0.75rem 0.875rem;
  border: 0;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
  touch-action: manipulation;
  transition: background-color 180ms ease-out, color 180ms ease-out;
}
.row .title { grid-column: 1; grid-row: 1; font-family: var(--font-display); font-size: 1.125rem; line-height: 1.3; overflow-wrap: anywhere; }
.row .company, .row .board { grid-column: 1; font-size: 0.875rem; line-height: 1.4; color: var(--muted); overflow-wrap: anywhere; }
.row .company { grid-row: 2; }
.row .board { grid-row: 3; }
.row .score {
  grid-column: 2;
  grid-row: 1;
  align-self: start;
  font-family: var(--font-score);
  font-size: 1rem;
  font-variant-numeric: tabular-nums;
  background: none;
  border: 0;
  padding: 0;
}
.row:hover { background: color-mix(in srgb, var(--fg) 5%, transparent); }
.row:active { background: color-mix(in srgb, var(--fg) 9%, transparent); }
.row.is-selected { background: var(--fg); color: var(--bg); }
.row.is-selected .company,
.row.is-selected .board,
.row.is-selected .score { color: var(--bg); background: none; }
.row.is-selected:hover,
.row.is-selected:active { background: var(--fg); }
.job h2 {
  margin: 0;
  max-width: 18ch;
  font-family: var(--font-display);
  font-weight: 500;
  font-size: clamp(2.25rem, 5vw, 3.75rem);
  line-height: 1.05;
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}
.byline { margin: 0.75rem 0 0; font-size: 0.875rem; line-height: 1.4; color: var(--muted); }
.job .score {
  margin: 1.25rem 0 0;
  font-family: var(--font-score);
  font-size: 1.25rem;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
  background: none;
  border: 0;
  padding: 0;
  width: fit-content;
}
.posting, .letter { margin-top: 2.5rem; }
.kicker {
  margin: 0 0 0.5rem;
  font-family: var(--font-score);
  font-size: 0.8125rem;
  font-weight: 500;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--muted);
}
.posting p, .letter p {
  margin: 0;
  max-width: 65ch;
  font-size: 1.0625rem;
  line-height: 1.7;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.missing { color: var(--muted); font-style: italic; }
.actions { display: flex; flex-wrap: wrap; gap: 0.5rem 1.5rem; margin-top: 2.5rem; align-items: center; }
.actions form { margin: 0; }
.text-button {
  min-height: 44px;
  min-width: 44px;
  padding: 0.5rem 0.25rem;
  border: 0;
  background: none;
  color: inherit;
  font-family: var(--font-display);
  font-size: 1.125rem;
  line-height: 1.2;
  text-decoration: underline;
  text-underline-offset: 0.22em;
  cursor: pointer;
  touch-action: manipulation;
  transition: color 180ms ease-out;
}
.text-button:hover { color: var(--muted); }
.text-button:active { opacity: 0.72; }
.row:focus-visible, .text-button:focus-visible, .skip:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 3px;
}
.status { margin: 1rem 0 0; max-width: 65ch; font-size: 0.875rem; line-height: 1.5; color: var(--muted); }
[hidden] { display: none !important; }
@media (min-width:1024px) {
  .split {
    grid-template-columns:minmax(16rem,1fr) minmax(0,2fr);
    align-items: start;
  }
  .list {
    position: sticky;
    top: 0;
    max-height: 100dvh;
    overflow: auto;
    padding: 2.5rem 1.5rem 2.5rem 2rem;
    border-right: 1px solid var(--rule);
  }
  .detail { padding: 3rem 3rem 4rem; border-top: 0; }
}
@media (prefers-reduced-motion: reduce) {
  .row, .text-button, .skip { transition: none; }
}
""".strip()

PAGE_SCRIPT = """
<script>
(function () {
  var rows = Array.prototype.slice.call(document.querySelectorAll(".row"));
  function show(id) {
    rows.forEach(function (row) {
      var on = row.getAttribute("data-id") === id;
      row.setAttribute("aria-current", on ? "true" : "false");
      row.classList.toggle("is-selected", on);
    });
    Array.prototype.forEach.call(document.querySelectorAll(".job"), function (job) {
      job.hidden = job.getAttribute("data-id") !== id;
    });
  }
  rows.forEach(function (row) {
    row.addEventListener("click", function () {
      show(row.getAttribute("data-id"));
      if (window.matchMedia("(max-width: 1023px)").matches) {
        var opened = document.getElementById("job");
        if (opened) opened.scrollIntoView({ block: "start", behavior: "auto" });
      }
    });
  });
  var list = document.querySelector(".list");
  if (!list) return;
  list.addEventListener("keydown", function (event) {
    var index = rows.indexOf(document.activeElement);
    if (index < 0) return;
    var next = index;
    if (event.key === "ArrowDown") next = Math.min(index + 1, rows.length - 1);
    else if (event.key === "ArrowUp") next = Math.max(index - 1, 0);
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = rows.length - 1;
    else return;
    event.preventDefault();
    rows[next].focus();
    show(rows[next].getAttribute("data-id"));
  });
})();
</script>
""".strip()


class App:
    def __init__(self, store: Store, llm) -> None:
        self.store = store
        self.llm = llm

    def handle(self, method: str, path: str, body: dict | None) -> tuple[int, str]:
        selected_id = None
        parts = path.strip("/").split("/")
        if method == "POST" and len(parts) == 3 and parts[0] == "jobs":
            posting_id = parts[1]
            selected_id = posting_id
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
        jobs = self.store.shortlist()
        if selected_id not in {job["id"] for job in jobs}:
            selected_id = jobs[0]["id"] if jobs else None
        return 200, render_shortlist(jobs, selected_id)


def render_shortlist(jobs: list[dict], selected_id: str | None) -> str:
    if not jobs:
        body = f'<p class="empty">{EMPTY_LIST}</p>'
        detail = ""
        script = ""
        skip = ""
    else:
        body = "<ul class=\"rows\">" + "".join(_row(job, job["id"] == selected_id) for job in jobs) + "</ul>"
        detail = '<div id="job" class="detail">' + "".join(
            _job(job, job["id"] == selected_id) for job in jobs
        ) + "</div>"
        script = PAGE_SCRIPT
        skip = '<a class="skip" href="#job">Skip to job</a>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shortlist</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&amp;family=Playfair+Display:wght@500;600&amp;family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&amp;display=swap">
<style>
{PAGE_CSS}
</style>
</head>
<body>
{skip}
<main class="split">
<section class="list" aria-label="Strong matches">
<h1>Shortlist</h1>
{body}
</section>
{detail}
</main>
{script}
</body>
</html>
"""


def _row(job: dict, selected: bool) -> str:
    job_id = escape(job["id"])
    current = "true" if selected else "false"
    marked = " is-selected" if selected else ""
    return (
        "<li>"
        f'<button type="button" class="row{marked}" data-id="{job_id}" '
        f'aria-controls="job-{job_id}" aria-current="{current}">'
        f'<span class="title">{escape(job["title"])}</span>'
        f'<span class="company">{escape(job["company"])}</span>'
        f'<span class="board">{escape(job["board"])}</span>'
        f'<span class="score">{_score(job)}</span>'
        "</button></li>"
    )


def _job(job: dict, selected: bool) -> str:
    job_id = escape(job["id"])
    hidden = "" if selected else " hidden"
    letter = (job["letter"] or "").strip()
    letter_html = (
        f"<p>{escape(letter)}</p>" if letter else f'<p class="missing">{MISSING_LETTER}</p>'
    )
    status = " ".join(part for part in ((job["fill_status"] or "").strip(), (job["fill_error"] or "").strip()) if part)
    status_html = f'<p class="status">{escape(status)}</p>' if status else ""
    return (
        f'<article class="job" id="job-{job_id}" data-id="{job_id}"{hidden}>'
        "<header>"
        f"<h2>{escape(job['title'])}</h2>"
        f'<p class="byline"><span class="company">{escape(job["company"])}</span>'
        f' · <span class="board">{escape(job["board"])}</span></p>'
        f'<p class="score">{_score(job)}</p>'
        "</header>"
        f'<section class="posting" aria-labelledby="posting-{job_id}">'
        f'<h3 class="kicker" id="posting-{job_id}">Posting</h3>'
        f"<p>{escape(job['text'] or '')}</p>"
        "</section>"
        f'<section class="letter" aria-labelledby="letter-{job_id}">'
        f'<h3 class="kicker" id="letter-{job_id}">Letter</h3>'
        f"{letter_html}"
        "</section>"
        '<div class="actions">'
        f'<form method="post" action="/jobs/{job_id}/fill"><button type="submit" class="text-button">Fill</button></form>'
        f'<form method="post" action="/jobs/{job_id}/applied"><button type="submit" class="text-button">I sent this</button></form>'
        "</div>"
        f"{status_html}"
        "</article>"
    )


def _score(job: dict) -> str:
    score = job["score"]
    return "" if score is None else escape(str(score))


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
            self._send(*app.handle("GET", self.path.split("?", 1)[0], None))

        def do_POST(self) -> None:
            self._send(*app.handle("POST", self.path.split("?", 1)[0], None))

    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
