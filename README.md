# Job shortlist

Local Mac tool that lists strong job matches from Profession.hu, LinkedIn, and Schönherz Iskolaszövetkezet, drafts application letters in the posting language, and types them into real forms without submitting.

## Setup

1. Copy the four CV texts into `profiles/` (`resume.txt`, `ee.txt`, `oneletrajz.txt`, `villamosmernok.txt`).
2. Set `OPENROUTER_API_KEY` in your environment.
3. Install dependencies: `uv sync` (or use the project venv).

## Run tests

```bash
python -m pytest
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