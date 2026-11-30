# Job shortlist

Local Mac tool that lists strong job matches from Profession.hu, LinkedIn, and Schönherz Iskolaszövetkezet, drafts application letters in the posting language, and types them into real forms without submitting.

## Setup

1. Copy the four CV texts into `profiles/` (`resume.txt`, `ee.txt`, `oneletrajz.txt`, `villamosmernok.txt`).
2. Set `OPENROUTER_API_KEY` in your environment.
3. Install dependencies: `uv sync --all-groups` (editable install; `python -m job_shortlist.app` works without setting `PYTHONPATH`).

Before any command that launches a real browser (`fill_live`, `collect_live`):

```bash
python -m playwright install chromium
```

## Run tests

```bash
python -m pytest
```

## Load saved HTML into the shortlist

`parse_posting` only reads elements with `id="title"`, `id="company"`, and `id="description"`. It does not parse live Profession.hu, LinkedIn, or Schönherz page markup. Saved HTML must match that shape (see `fixtures/*.html`). Login chrome containing `sign in` or `bejelentkezés` is classified as `login_wall`; missing `id="title"` text becomes `changed_form`.

Example that scores the three board fixtures and writes strong matches to `jobs.db`:

```bash
python -c "
from pathlib import Path
from job_shortlist.run import run_html
from job_shortlist.store import Store
from job_shortlist.llm import OpenRouter

pages = [
    ('profession', 'https://www.profession.hu/1', Path('fixtures/profession-job.html').read_text()),
    ('linkedin', 'https://www.linkedin.com/jobs/view/1', Path('fixtures/linkedin-job.html').read_text()),
    ('schonherz', 'https://schonherz.hu/1', Path('fixtures/schonherz-job.html').read_text()),
]
print(run_html(pages, Store('jobs.db'), OpenRouter()))
"
```

## Start the shortlist page

```bash
python -m job_shortlist.app
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Optional: set `JOB_DB` to choose the SQLite file (default `jobs.db`).

## Manual check (one posting per board)

Use one saved or live posting on each of Profession.hu, LinkedIn, and Schönherz. Pass means:

- The match score picks the right CV variant.
- The draft letter language matches the posting (Hungarian vs English).
- The visible browser fills known fields and stops before submit.
- A login wall or unknown form stops that fill cleanly without marking the job applied.
- A failed fill never sets applied; only **I sent this** on the shortlist page does.