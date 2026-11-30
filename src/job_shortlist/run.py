from job_shortlist.collect import PageError, collect_html
from job_shortlist.draft import draft_application
from job_shortlist.match import match_posting
from job_shortlist.store import Store


def run_html(pages: list[tuple[str, str, str]], store: Store, llm) -> dict[str, str]:
    report: dict[str, str] = {}
    for board, url, html in pages:
        try:
            posting = collect_html(board, url, html, store)
        except PageError as error:
            report[board] = error.kind
            continue
        match = match_posting(posting, llm)
        store.save_match(match)
        if match.strong:
            store.save_draft(draft_application(posting, match, llm))
        report[board] = "ok"
    return report