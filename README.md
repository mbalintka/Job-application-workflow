# Job shortlist

Local Mac tool that lists strong job matches from Profession.hu, LinkedIn, and Schönherz Iskolaszövetkezet, drafts application letters in the posting language, and types them into real forms without submitting.

## Setup

1. Copy the four CV texts into `profiles/` (`resume.txt`, `ee.txt`, `oneletrajz.txt`, `villamosmernok.txt`).
2. Use AWS profile `personal` in Region `eu-north-1`. The default live model is the Claude Haiku inference profile `eu.anthropic.claude-haiku-5-5` (Bedrock does not offer on-demand Haiku in this Region). OpenRouter is no longer required for the default path. Optional overrides: `AWS_PROFILE`, `AWS_REGION` (or `AWS_DEFAULT_REGION`), and `BEDROCK_MODEL_ID`. Set `LLM_PROVIDER=openrouter` plus `OPENROUTER_API_KEY` only if you want the old client.
3. Install dependencies: `uv sync --all-groups` (editable install; `python -m job_shortlist.app` works without setting `PYTHONPATH`).

Claude Haiku has to be invocable on this AWS project before a live letter or score will succeed. In the Bedrock console for `eu-north-1`, open the Haiku model and submit Anthropic's one-time use-case form if it asks. A `ValidationException: Operation not allowed` on every model, including Amazon models, is a project-level Bedrock runtime hold: confirm a payment method in AWS Settings, then open a free Account and billing support case if the playground still refuses.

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
from job_shortlist.llm import live_llm

pages = [
    ('profession', 'https://www.profession.hu/1', Path('fixtures/profession-job.html').read_text()),
    ('linkedin', 'https://www.linkedin.com/jobs/view/1', Path('fixtures/linkedin-job.html').read_text()),
    ('schonherz', 'https://schonherz.hu/1', Path('fixtures/schonherz-job.html').read_text()),
]
print(run_html(pages, Store('jobs.db'), live_llm()))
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