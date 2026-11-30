from playwright.sync_api import sync_playwright

from job_shortlist.models import Draft, FillResult


def fill_html(html: str, draft: Draft) -> FillResult:
    lowered = html.lower()
    if "<input" not in lowered and "<textarea" not in lowered:
        return FillResult(draft.posting_id, "unknown_form", "unrecognized form")
    filled = []
    for name in draft.answers:
        if f'name="{name}"' in html:
            filled.append(name)
    if 'name="letter"' in html:
        filled.append("letter")
    if not filled:
        return FillResult(draft.posting_id, "unknown_form", "unrecognized form")
    return FillResult(draft.posting_id, "filled", None)


def fill_live(url: str, draft: Draft) -> FillResult:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(url)
        html = page.content()
        result = fill_html(html, draft)
        if result.status == "filled":
            for name, value in draft.answers.items():
                field = page.locator(f"[name='{name}']")
                if field.count():
                    field.fill(value)
            letter = page.locator("[name='letter']")
            if letter.count():
                letter.fill(draft.letter)
            page.pause()
        browser.close()
        return result